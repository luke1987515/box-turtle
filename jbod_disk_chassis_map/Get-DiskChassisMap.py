#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Provenance: designed & validated by luke1987515; AI-assisted development
# (Hermes Agent by Nous Research; self-hosted Qwen model family - the backing
# model may vary between sessions). Verified on real hardware 2026-12-09 on a
# 36-disk / 2-chassis (dual-ESM) JBOD rig: 35/35 HDDs mapped to
# chassis+bay (SAS and SATA-tunneled), matching the physical layout.
"""
Get-DiskChassisMap (Linux) - map every disk to its JBOD chassis / bay, with
vendor, model, capacity (TB) and serial number. Read-only inventory/topology
diagnostic for JBOD test rigs. Linux counterpart of the Windows
Get-DiskChassisMap.ps1.

Run as root (needs smartctl + sg_ses):
    sudo python3 Get-DiskChassisMap.py [-o out.csv] [--no-csv] [--no-smartctl]

Method
------
- Disks:        lsblk -d -P (dedup multipath by Serial Number).
- Full model:   smartctl -i (auto-detect; fallback to lsblk MODEL).
- Chassis/bay:  lsscsi -t transport SAS address  <->  sg_ses --join slot
                "SAS address". For SATA-tunneled disks the transport address is
                the expander-assigned SAS address, which is exactly what the SES
                slot reports - so SAS and SATA disks both match. The enclosure
                the address is found in gives the chassis.
"""
import subprocess, sys, os, re, csv, argparse, shutil
from collections import OrderedDict

def run(cmd, timeout=180):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.stdout or ""
    except Exception:
        return ""

def kv_parse(line):
    return dict(re.findall(r'(\w+)="([^"]*)"', line))

def norm_chassis(name):
    # "J2024-08 P0" -> "J2024-08"  (collapse dual-ESM P0/P1)
    return re.sub(r'\s+P[01]$', '', name.strip())

def tb(size_b):
    try:
        return round(int(size_b) / 1e12, 2)
    except Exception:
        return ""

def full_model(dev, no_smartctl):
    if no_smartctl:
        return None, "lsblk"
    out = run(["smartctl", "-i", "/dev/" + dev])
    for pat in (r'Device Model:\s*(.+)', r'Product Name:\s*(.+)', r'^\s*Product:\s*(.+)'):
        m = re.search(pat, out, re.M)
        if m and m.group(1).strip():
            return m.group(1).strip(), "smartctl"
    return None, "none"

def main():
    ap = argparse.ArgumentParser(description="Map Linux disks to JBOD chassis/bay")
    ap.add_argument("-o", "--out", help="CSV output path (default: <host>_disk_chassis_bay_map.csv)")
    ap.add_argument("--no-csv", action="store_true", help="print table only")
    ap.add_argument("--no-smartctl", action="store_true", help="skip smartctl (use lsblk model)")
    a = ap.parse_args()

    if os.geteuid() != 0:
        print("[!] not root - smartctl/sg_ses may fail. Try:  sudo python3 " + " ".join(sys.argv))
    for t in ("lsblk", "lsscsi", "sg_ses"):
        if not shutil.which(t):
            print("[!] missing required tool: " + t); sys.exit(1)
    if not shutil.which("smartctl") and not a.no_smartctl:
        print("[!] smartctl not found; falling back to lsblk model")

    # ---- 1) disks (lsblk -P, dedup by SN) ----
    ls = run(["lsblk", "-d", "-b", "-P", "-o", "NAME,SERIAL,WWN,VENDOR,MODEL,TRAN,SIZE,TYPE,MOUNTPOINT"])
    disk_names, sn_of, info = [], {}, {}
    mounted_root = set()
    for line in ls.splitlines():
        kv = kv_parse(line)
        if kv.get("TYPE") != "disk":
            continue
        name = kv.get("NAME", "")
        if not re.match(r'^(sd[a-z]+|nvme\d+n\d+|vd[a-z]+|xvd[a-z]+|hd[a-z])$', name):
            continue
        disk_names.append(name)
        sn = (kv.get("SERIAL") or "").strip()
        sn_of[name] = sn
        info[name] = {"vendor": (kv.get("VENDOR") or "").strip(),
                      "lsblk_model": (kv.get("MODEL") or "").strip(),
                      "tran": (kv.get("TRAN") or "").strip(),
                      "size": kv.get("SIZE", "0")}
    # partitions mounted at / -> identify boot disk
    lsmp = run(["lsblk", "-l", "-o", "NAME,MOUNTPOINT"])
    cur = None
    for line in lsmp.splitlines()[1:]:
        p = line.split(None, 1)
        if not p: continue
        nm = p[0].strip("├┤└─│┌ ")
        base = re.sub(r'\d+$', '', nm)
        if len(p) > 1 and p[1].strip() == "/":
            mounted_root.add(base)

    # ---- 2) transport SAS addresses (lsscsi -t -g) ----
    addr_of = {}
    for line in run(["lsscsi", "-t", "-g"]).splitlines():
        md = re.search(r'/dev/(sd[a-z]+|nvme\d+n\d+)\b', line)
        ma = re.search(r'\b(sas:0x[0-9a-fA-F]+|sata:[0-9a-fA-F]+)\b', line)
        if md:
            addr_of[md.group(1)] = ma.group(1) if ma else None

    # ---- 3) SES slots: sas_addr -> (chassis, Disk, slot) ----
    ses_map = {}
    enc_lines = [l for l in run(["lsscsi", "-g"]).splitlines() if "enclosu" in l]
    for line in enc_lines:
        me = re.search(r'/dev/(sg\d+)', line)
        # product = fields after type; e.g. "enclosu AIC J2024-08 P0 1806 - /dev/sg21"
        mp = re.search(r'enclosu\s+(\S+)\s+(.*?)\s+\S+\s+-\s+/dev/sg\d+', line)
        product = mp.group(2) if mp else "?"
        chassis = norm_chassis(product)
        sg = me.group(1) if me else None
        if not sg:
            continue
        out = run(["sg_ses", "/dev/" + sg, "--join"])
        cur_disk, slot = None, None
        for l2 in out.splitlines():
            mdk = re.match(r'\s*(Disk\d+)\s+\[', l2)
            if mdk: cur_disk = mdk.group(1)
            msn = re.search(r'device slot number: (\d+)', l2)
            if msn: slot = msn.group(1)
            msa = re.search(r'(?<!attached )SAS address: (0x[0-9a-fA-F]+)', l2)
            if msa and cur_disk and msa.group(1).lower() != "0x0":
                ses_map[msa.group(1).lower()] = (chassis, cur_disk, slot)
    print(f"[i] disks={len(disk_names)}  enclosures={len(enc_lines)}  ses_slots={len(ses_map)}", file=sys.stderr)

    # ---- 4) dedup by SN, keep representative + chassis match ----
    by_sn = OrderedDict()
    for nm in disk_names:
        sn = sn_of[nm] or ("NOWWN:" + nm)
        by_sn.setdefault(sn, []).append(nm)

    rows = []
    for sn, names in by_sn.items():
        rep = names[0]
        mdl, src = full_model(rep, a.no_smartctl)
        if not mdl:
            mdl, src = info[rep]["lsblk_model"], "lsblk"
        # chassis/bay: try each path's transport addr
        chassis, bay = "", ""
        for nm in names:
            ad = addr_of.get(nm)
            if not ad: continue
            key = ad.split(":", 1)[1].lower()
            if key in ses_map:
                chassis, disk, bay = ses_map[key]
                break
        if not chassis:
            chassis = "-(system)" if rep in mounted_root else "-(direct)"
            bay = "-"
        rows.append({"device": rep, "vendor": info[rep]["vendor"], "model": mdl,
                     "tb": tb(info[rep]["size"]), "chassis": chassis, "bay": bay,
                     "sn": sn if not sn.startswith("NOWWN:") else "", "src": src,
                     "paths": len(names)})

    # ---- 5) output ----
    hdr = ["裝置", "廠牌", "型號", "容量(TB)", "機箱", "bay", "SN", "型號來源", "路徑數"]
    def fmt(r):
        return [r["device"], r["vendor"], r["model"], r["tb"], r["chassis"], r["bay"], r["sn"], r["src"], r["paths"]]
    w = [max(len(hdr[i]), *(len(str(fmt(r)[i])) for r in rows)) for i in range(len(hdr))]
    print("  ".join(h.ljust(w[i]) for i, h in enumerate(hdr)))
    for r in rows:
        print("  ".join(str(v).ljust(w[i]) for i, v in enumerate(fmt(r))))

    if not a.no_csv:
        out_path = a.out or f"{os.uname().nodename}_disk_chassis_bay_map.csv"
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            wr = csv.writer(f); wr.writerow(hdr)
            for r in rows: wr.writerow(fmt(r))
        print(f"\n[i] CSV written: {out_path}  ({len(rows)} rows)", file=sys.stderr)

if __name__ == "__main__":
    main()
