#!/bin/bash
# cz-discovery.sh — Phase B boot-1 READ-ONLY inventory for the target DUT (Clonezilla live 3.3.5-7)
# Fetched+run via ocs_prerun from the PXE host. ZERO writes to any disk:
# everything lands in tmpfs (/tmp). Report is scp'd back to the PXE host, then poweroff.
# Failure-safe by design: trap guarantees poweroff even on errors; no report within
# ~10 min of boot = fetch/prerun failed -> diagnose via nginx/dnsmasq logs on the PXE host.
# All potentially-hanging probes are wrapped in `timeout` so the poweroff always comes.

SRV=__PXE_IP__
HTTP="http://${SRV}/clonezilla"
REPORT="/tmp/cz-discovery-$(date -u +%Y%m%dT%H%M%SZ)-$(cat /sys/class/net/*/address 2>/dev/null | head -1 | tr -d ':').txt"
KEYTMP=/tmp/cz-temp-key

poweroff_now() {
    sync; sleep 1
    poweroff -f 2>/dev/null || poweroff 2>/dev/null || busybox poweroff -f 2>/dev/null || echo o > /proc/sysrq-trigger
}
trap 'poweroff_now' EXIT
trap 'poweroff_now' HUP INT TERM

section() { echo; echo "===== $* ====="; }

# ---------- sections 0..6 -> report ----------
{
section "0. IDENTITY"
date -u; hostname 2>&1; uname -a
head -3 /etc/os-release 2>/dev/null
echo "uptime: $(uptime 2>&1)"
echo "kernel cmdline: $(cat /proc/cmdline 2>/dev/null)"

section "1. MEMORY / CPU"
free -m 2>&1
echo "cpus: $(nproc 2>&1)"

section "2. NETWORK"
ip -br link 2>&1
ip -br addr 2>&1
echo "--- ping ${SRV} ---"
ping -c 2 -W 2 "$SRV" 2>&1 | tail -2

section "3. BLOCK DEVICE INVENTORY (read-only)"
echo "--- /proc/partitions ---"
cat /proc/partitions 2>&1
echo "--- lsblk ---"
timeout 30 lsblk -e 7,11 -o NAME,PATH,SIZE,TYPE,FSTYPE,MOUNTPOINT,MODEL,SERIAL,TRAN,ROTA,VENDOR 2>&1
echo "--- blkid ---"
timeout 30 blkid 2>&1; echo "(blkid rc=$?)"
echo "--- /dev/disk/by-id ---"
ls -la /dev/disk/by-id/ 2>&1
echo "--- /dev/disk/by-path ---"
ls -la /dev/disk/by-path/ 2>&1
echo "--- sysfs per-device ---"
for d in /sys/block/*; do
    n=$(basename "$d")
    case "$n" in loop*|ram*|zram*|dm-*|sr*) continue ;; esac
    sz=$(cat "$d/size" 2>/dev/null)
    echo "## $n  size=${sz} sectors (~$(( ${sz:-0} * 512 / 1024 / 1024 / 1024 )) GiB)"
    for f in device/vendor device/model device/serial serial; do
        [ -e "$d/$f" ] && echo "   $f = $(cat "$d/$f" 2>/dev/null)"
    done
done
echo "--- NVMe controller attrs ---"
for f in /sys/class/nvme/*/serial /sys/class/nvme/*/model /sys/class/nvme/*/firmware_rev; do
    [ -e "$f" ] && echo "$f = $(cat "$f" 2>/dev/null)"
done
echo "--- smartctl -i (identify only) ---"
if command -v smartctl >/dev/null 2>&1; then
    for d in /dev/sd? /dev/nvme?n1; do
        [ -e "$d" ] || continue
        echo "## $d"
        timeout 20 smartctl -i "$d" 2>&1 | grep -E "Device Model|Serial Number|User Capacity|Product|Firmware Version|Rotation Rate|Form Factor" | head -8
    done
else
    echo "smartctl ABSENT"
fi

section "4. PARTITION TABLES (read-only)"
if command -v sfdisk >/dev/null 2>&1; then timeout 20 sfdisk -l 2>&1 | head -60; fi
echo "--- fdisk -l summary ---"
timeout 20 fdisk -l 2>&1 | grep -E "^Disk /|^Device |sectors" | head -30

section "5. USED-SPACE ESTIMATE (read-only mounts)"
mkdir -p /tmp/czmount
for p in $(timeout 30 blkid -o device 2>/dev/null | sort -u); do
    case "$p" in /dev/loop*|/dev/ram*|/dev/zram*|/dev/dm-*|/dev/sr*) continue ;; esac
    fstype=$(blkid -o value -s TYPE "$p" 2>/dev/null)
    [ -z "$fstype" ] && continue
    echo "## $p (fstype=$fstype)"
    if timeout 15 mount -o ro "$p" /tmp/czmount 2>/tmp/mnterr; then
        df -h /tmp/czmount 2>&1 | tail -1
        umount /tmp/czmount 2>/dev/null
    else
        echo "   ro-mount failed: $(head -1 /tmp/mnterr 2>/dev/null)"
    fi
done
rm -f /tmp/mnterr

section "6. NETWORK TOOL INVENTORY"
for t in ssh scp sftp sshpass curl wget nc busybox bash timeout ping ip; do
    printf "%-10s: %s\n" "$t" "$(command -v "$t" 2>/dev/null || echo ABSENT)"
done
ssh -V 2>&1
curl --version 2>/dev/null | head -1
} > "$REPORT" 2>&1

# ---------- section 7: delivery (appended after report is closed) ----------
{
section "7. REPORT DELIVERY"
echo "report: $REPORT ($(wc -c < "$REPORT" 2>/dev/null) bytes)"
} >> "$REPORT" 2>&1

DELIV="skipped"
if curl -fsS -o "$KEYTMP" "${HTTP}/cz-temp-key" 2>/dev/null || wget -q -O "$KEYTMP" "${HTTP}/cz-temp-key" 2>/dev/null; then
    chmod 600 "$KEYTMP"
    echo "temp key fetched: $(wc -c < "$KEYTMP" 2>/dev/null) bytes" >> "$REPORT"
    # scp output goes to a separate log file (never append to the file being transferred)
    timeout 90 scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
        -o ConnectTimeout=10 -i "$KEYTMP" \
        "$REPORT" "dqa@${SRV}:/srv/images/clonezilla/reports/" >/tmp/cz-scp1.log 2>&1
    RC=$?
    { echo "scp rc=$RC"; cat /tmp/cz-scp1.log 2>/dev/null; } >> "$REPORT"
    DELIV="scp rc=$RC"
    if [ "$RC" -ne 0 ]; then
        # one retry under a different name so a partial first copy is not clobbered blindly
        timeout 90 scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
            -o ConnectTimeout=10 -i "$KEYTMP" \
            "$REPORT" "dqa@${SRV}:/srv/images/clonezilla/reports/retry-" >/tmp/cz-scp2.log 2>&1
        RC2=$?
        { echo "retry scp rc=$RC2"; cat /tmp/cz-scp2.log 2>/dev/null; } >> "$REPORT"
    fi
    rm -f "$KEYTMP"
else
    echo "KEY FETCH FAILED — report not delivered (lost on poweroff)" >> "$REPORT"
    DELIV="keyfetch-failed"
fi

echo "discovery done; delivery=${DELIV}; powering off" >> "$REPORT" 2>&1
echo "DISCOVERY SCRIPT COMPLETE rc=0"
exit 0