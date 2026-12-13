# Restore Runbook — unattended whole-disk restore via PXE (Clonezilla, 215.x lab)

> **Published (de-identified) copy.** Token map: `__PXE_IP__` = PXE/NFS host · `__DUT__` = target machine · `__BMC__` = its BMC · `__CLIENT_MAC__` = target OS-NIC MAC · `__TARGET_SN__` = target disk serial (guard value) · `__WIN_HOST__` = Windows hostname guard · `__IMAGE_NAME__` = repo image name · `__LAB_SUBNET__` = lab /24 segment. Real values live in internal records.

Codified from the REAL run of 2026-12-13 (~21:45–22:06 +08) on __DUT__ (__WIN_HOST__,
BMC __BMC__), image `__IMAGE_NAME__`. Use this to restore ANY 215.x DUT disk
from a Clonezilla NFS-repo image, remotely, with the same guard rails.

**Principle**: the restore is DESTRUCTIVE and UNATTENDED. Every step is either
(a) guarded (serial guard in cz-restore.sh, hostname guard in the trigger), or
(b) verified after the fact (marker + rc + BMC power + boot + layout + NVRAM), or
(c) reverted afterwards (menu iseq disabled again). Never BMC power-pull.

---

## 0. Prerequisites

- The PXE host (`__PXE_IP__`) up: dnsmasq + nginx + nfs-server (UDP 67/69/4011, TCP 80/2049);
  NFS export `/srv/images/clonezilla __LAB_SUBNET__/24(rw,sync,insecure,all_squash,...)`.
- Image present at `/srv/images/clonezilla/<img>/` with: `clonezilla-img` tag
  (contains "### Image created time:"), `<disk>-pt.sf`, `efi-nvram.dat` (UEFI images).
- `cz-restore.sh` deployed at `/srv/http/clonezilla/` (md5 a6ff84e3… as of 2026-12-13);
  menu.ipxe has the `:cz_restore` label.
- Target DUT known: disk name + serial (guard value), OS MAC (iseq value), BMC creds,
  WinRM creds + hostname guard string.
- All ops through the dual-homed relay host (operator → relay → lab target).
  The trigger runs ON the relay (has ipmitool + pywinrm).
- Temp SSH key NOT needed for restore (cz-restore.sh only attempts a key scp for failure
  notes; with the key revoked it logs "not delivered" — the NFS logs are the record).

## 1. Prechecks (read-only)

On the PXE host: services active; UDP 67/69/4011 + TCP 80/2049 listening; menu.ipxe md5 +
iseq state; cz-restore.sh md5; image dir + tag; `exportfs -v`; disk free on /srv/images.
On the relay host: DUT ping; `ipmitool … chassis power status`; `chassis bootparam get 5` (expect
0000000000 / No override = no residue); WinRM `hostname` == guard string.
Archive previous run logs so new files are unambiguous:
`mkdir logs/pre-<tag>; mv logs/* logs/pre-<tag>/` (keep the dir itself).

## 2. Enable the auto-jump (menu.ipxe) — SHORT WINDOW

```
sudo cp -p /srv/http/pxe/menu.ipxe /srv/http/pxe/menu.ipxe.bak-<tag>
# replace the commented iseq line with the LIVE line (exact-string replace, verify count==1):
iseq ${net0/mac} <DUT-OS-MAC> && goto cz_restore ||
```
- The trailing `||` is MANDATORY (failed iPXE script line without it aborts the whole
  script; iseq returns -ERANGE on mismatch).
- Verify: new md5; `curl http://__PXE_IP__/pxe/menu.ipxe | md5sum` == local md5
  (nginx serves from disk; this proves what iPXE will fetch).
- ⚠️ While this line is live, EVERY PXE boot of that MAC performs the destructive restore.
  Keep the window between power-on and post-run cleanup as short as possible.

## 3. Start monitors (BEFORE power-on)

Detached pollers (60 s loop, `setsid nohup … &`, logs to /tmp):
- **Poller A on the PXE host**: `ls logs/` + tail of newest `ocs-sr-*.log` + `journalctl -u dnsmasq`
  tail → /tmp/pollA.log.
- **Poller B on the relay host**: BMC `chassis power status` + DUT ping → /tmp/pollB.log.
(a 900 s watcher window is too short for a 15–30 min run.)

## 4. Trigger (on the relay host)

The gated trigger script (same sequence as the Phase B/C trigger — generic):
1. BMC power status precheck (if host already off, WinRM step auto-skips).
2. WinRM graceful shutdown with **hostname guard** (abort on mismatch; never power-pull).
3. Poll BMC until off (≤180 s).
4. `chassis bootdev pxe options=efiboot` (bare `pxe` = legacy flag trap on CSM-off UEFI).
5. `chassis bootparam get 5` → expect `a004000000` (Force PXE + one-time + EFI).
6. `chassis power on`.

## 5. Monitor the restore

Expected chain + real-run timings (power-on → power-off ≈ 14.5 min total):

| t (real run) | event |
|---|---|
| +0:30 | POST; firmware PXEClient:Arch:00007 → snponly.efi (transient TFTP "error 8" + retry = benign) |
| +1:45 | iPXE 2nd request → menu.ipxe → **iseq match → :cz_restore** → vmlinuz+initrd → squashfs (~20 s) |
| +2:30 | cz-restore.sh prerun fetch → serial guard PASS → NFS vers=4 mount → size check → ocs-sr launched |
| +3–7 | **ocs-chkimg pre-check** (ALL partitions must say "restorable") — ~4 min on the 25 G image, by design |
| +7:30 | mdadm --zero-superblock + dd wipes + `sfdisk --wipe always --force` (pt.sf) + ocs-restore-mbr |
| +8–10 | partclone.restore streams per partition (used-blocks only, ~18 GB/min) + ntfsfix + postprocess |
| +10–11 | `update-efi-nvram-boot-entry -r efi-nvram.dat` (UEFI only) → **marker** → rc=0 → poweroff |

**Success criteria (all required)**:
1. Marker in the NFS-teed ocs-sr log: `End of restoredisk job for image <img>.`
2. ocs-sr rc=0 (wrapper logs it).
3. BMC `chassis power status` = off (clean poweroff command, never a pull).
4. `chassis bootparam get 5` = 0000000000 afterwards (one-time override consumed, zero residue).

**Failure triage** (no marker / machine idling / powered off early):
- Did the client fetch cz-restore.sh? → nginx access log on the PXE host + cz-restore log on NFS.
- Guard refusal? → cz-restore log says "SERIAL GUARD MISMATCH" (disk untouched by design).
- Hang at a prompt? → headless param set broken (see Phase B pitfalls: live-getty +
  console=ttyS0 LAST + keyboard-layouts=NONE + ocs_lang). Machine idles harmlessly;
  BMC power cycle (soft) recovers; the image on NFS is untouched.
- Mid-restore failure? → re-running the trigger restores again (idempotent; refuse-if-exists
  guard does NOT apply to restore).

## 6. Post-run verification

1. `chassis power on` (normal disk boot — override already consumed).
2. Wait for ping (real run: t+120 s) then WinRM: hostname == guard; LastBootUpTime fresh.
3. Disk layout vs the discovery report: `Get-Disk` / `Get-Partition` / `Get-Volume`
   (real run: p1 100M System / p2 16M Reserved / p3 476.6G Basic=C: NTFS with
   **469,808,074,752 B free = 437.5 GiB** / p4 476.6G Basic ext4 / p5 573M Recovery;
   EFI 34.7 MiB used; WinRE 455.7 MiB used — all matched discovery exactly).
4. NVRAM: `bcdedit /enum firmware` → Windows Boot Manager FIRST in fwbootmgr displayorder;
   dual-boot shim entry present if the image had one.

## 7. Cleanup (back to safe state)

1. `sudo cp -p menu.ipxe.bak-<tag> menu.ipxe` → iseq disabled again; verify md5 + served copy.
2. Archive evidence to `/srv/images/clonezilla/reports/<run-tag>/`: as-run menu copy,
   `ocs-sr-*.log`, `cz-restore-*.log`, `partclone*.log`, RUN-NOTES.txt (timeline + numbers).
3. Stop both pollers (`pkill -f <poller-script>`), rm their /tmp scripts.

## Known quirks (hard-won, 2026-12-13 real run)

- **ocs-sr's own poweroff may not halt the machine** (rc=0 but still up; same anomaly as
  QEMU validation; Phase C savedisk DID power off via ocs-sr). The cz-restore.sh
  RESULT=SUCCESS backstop covers it. Never judge success by power state alone.
- `Error: /dev/nvme0n1: unrecognised disk label` right before the sfdisk wipe = benign
  pre-wipe probe output.
- **Client clock drifts ~1–2 min** during long runs (NFS log timestamps are client-made);
  BMC/journal server clocks are authoritative for timeline.
- partclone progress "Total block" = FULL partition size; used-blocks-only images finish
  with "Current block" far below total — don't panic at <100%.
- Windows may show a drive letter on the ext4 partition (real run: D: on p4) with
  size 0 / blank FS — Windows can't read ext4; the letter comes from the restored
  registry state (pre-existing). Cosmetic; not a restore defect.
- pywinrm `Session.run_cmd()` takes NO `timeout` kwarg (the relay's version) — don't pass it.
- menu.ipxe + cz-restore.sh are root-owned: edit via sudo; always verify the SERVED copy
  (curl md5) after editing, from the client-side leg if possible.
- `sudo -S` password pipe eats stdin — never combine with heredoc-fed commands; write the
  payload to a /tmp file first.

## Real-run record (2026-12-13)

- Image `__IMAGE_NAME__` (25 G, 32 files, tag 2026-1213-1017) → disk
  /dev/nvme0n1 (Samsung 970 PRO 1TB, serial __TARGET_SN__). Guard PASS, size check
  src 1024209526272 ≤ tgt 1024209543168.
- ocs-sr 21:47:53 → rc=0 ≈ 21:58 (+08); BMC off confirmed 21:59:58; power-on for
  verification ~22:03:45; Windows up (LastBootUpTime 22:05:50); all verification green.
- Evidence: `/srv/images/clonezilla/reports/phase-d-real-run-1213/` (RUN-NOTES.txt +
  ocs-sr/cz-restore/partclone logs + as-run menu e12ce4be).
- Post-state: menu.ipxe = f28b7e75 (iseq DISABLED, matches the published menu.ipxe template);
  machine ON, Windows running, zero BMC residue; adjacent lab machines untouched.
