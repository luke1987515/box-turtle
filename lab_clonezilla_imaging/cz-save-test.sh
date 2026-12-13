#!/bin/bash
# cz-save.sh — Phase C boot-2: unattended whole-disk savedisk for the target DUT
# Clonezilla live 3.3.5-7. Fetched via ocs_prerun1, started via ocs_live_run
# from the :cz_save menu entry (see README.md for the verified run record).
#
# Site values — placeholder tokens; replace at deploy time (see README):
#   disk  : /dev/nvme0n1  Samsung SSD 970 PRO 1TB  serial __TARGET_SN__
#   image : __IMAGE_NAME__
#   repo  : NFS __PXE_IP__:/srv/images/clonezilla -> /home/partimag
#           (/home/partimag = ocsroot default in drbl.conf; ocs-sr saves there)
#   save  : ocs-sr -b -q2 -z9 -p poweroff savedisk <image> nvme0n1
#           Flags verified against deployed 3.3.5-7 source (2026-12-13):
#           -b  = batch (suppresses interactive prompts)
#           -q2 = --use-partclone (sets USE_PARTCLONE=yes). REQUIRED: ocs-sr's
#                 default save tool is partimage, NOT partclone (the default
#                 block at ocs-sr:844 is dead code because USE_NTFSCLONE /
#                 FORCE_TO_USE_DD are pre-set to "no" at ocs-sr:62/64, so the
#                 -z test never fires; -q2 is the only way to enable partclone).
#                 Without -q2: vfat/ntfs -> partimage, ext4 -> partclone.dd RAW
#                 (reads the WHOLE partition), and -z9 silently downgrades to
#                 gzip ("zstd must be used with partclone or dd"). With -q2:
#                 every fs partition uses partclone.<fs> (used-blocks only) and
#                 -z9/zstd is honored. MSR/no-fs still falls to partclone.dd
#                 (dispatcher case 4). QEMU-verified 2026-12-13.
#           -z9 = zstd compression (effective only with -q2, see above)
#           -p poweroff => after job: sync;sync;sync -> ocs-park-disks ->
#                 countdown 5 -> systemctl -f poweroff. On success ocs-sr powers
#                 the machine off ITSELF (this script's post-ocs-sr lines then
#                 never run); the trap below is the failure/anomaly backstop.
#
# Failure-safe contract (same as cz-discovery.sh):
#   - trap guarantees poweroff on EVERY exit path (4-level fallback)
#   - serial guard runs FIRST: wrong disk => refuse, never save
#   - refuses if the image dir already exists (no clobber, no prompt risk)
#   - logs: /tmp local + shipped to NFS logs/ at milestones; ocs-sr console
#     output teed to NFS logs/ocs-sr-<stamp>.log (live progress); on success
#     ocs-sr itself writes the full log into <image>/clonezilla-img on NFS
#   - SUCCESS is decided by the image tag (clonezilla-img), NOT ocs-sr's exit
#     code: ocs-sr writes the tag at task_postprocessing step 7 BEFORE the
#     restorability check, and chkimg returns non-zero whenever it cannot
#     verify an image (e.g. any partimage-saved partition) even though the
#     save completed. Tag present = savedisk completed; rc is logged either way.
#   - pre-mount failures: best-effort scp of the log to reports/ (temp key)
#   - "power-off with no image tag" = failed; triage via reports/ + logs/ +
#     nginx/dnsmasq journal on the PXE host

SRV=__PXE_IP__
HTTP="http://${SRV}/clonezilla"
IMG=qemu-test-czsave
DISK=nvme0n1
EXPECT_SN=__TARGET_SN__
NFS_SRC="${SRV}:/srv/images/clonezilla"
MPT=/home/partimag
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
LOG="/tmp/cz-save-${STAMP}.log"
KEYTMP=/tmp/cz-temp-key
SNFILE=/sys/class/nvme/nvme0/serial
NFSDIR=""

poweroff_now() {
    sync; sleep 1
    poweroff -f 2>/dev/null || poweroff 2>/dev/null || busybox poweroff -f 2>/dev/null || echo o > /proc/sysrq-trigger
}
trap 'poweroff_now' EXIT
trap 'poweroff_now' HUP INT TERM

log() { echo "[cz-save $(date -u +%H:%M:%S)] $*" | tee -a "$LOG"; }

ship_log() {
    [ -n "$NFSDIR" ] && cp -f "$LOG" "${NFSDIR}/cz-save-${STAMP}.log" 2>/dev/null
    return 0
}

fail_now() {
    log "FATAL: $*"
    if [ -n "$NFSDIR" ]; then
        ship_log
        cp -f /var/log/clonezilla/*.log "$NFSDIR/" 2>/dev/null
    else
        # NFS not up yet: best-effort scp via temp key (cz-discovery pattern)
        if curl -fsS -o "$KEYTMP" "${HTTP}/cz-temp-key" 2>/dev/null || wget -q -O "$KEYTMP" "${HTTP}/cz-temp-key" 2>/dev/null; then
            chmod 600 "$KEYTMP"
            timeout 60 scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
                -o ConnectTimeout=10 -i "$KEYTMP" \
                "$LOG" "dqa@${SRV}:/srv/images/clonezilla/reports/" >/tmp/cz-save-scp.log 2>&1
            log "pre-mount failure scp rc=$? -> reports/cz-save-${STAMP}.log"
            rm -f "$KEYTMP"
        else
            log "temp key fetch failed — failure note NOT delivered (lost on poweroff)"
        fi
    fi
    poweroff_now
    exit 1
}

log "=== cz-save.sh start (PID $$, stamp ${STAMP}) ==="
log "kernel cmdline: $(cat /proc/cmdline 2>/dev/null)"

# ---------- (1) SERIAL GUARD — never save the wrong disk ----------
if [ ! -e "$SNFILE" ]; then
    fail_now "serial guard: $SNFILE not found — no NVMe controller? wrong machine?"
fi
SN=$(tr -d '[:space:]' < "$SNFILE" 2>/dev/null)
log "nvme0 serial: '$SN'  (expected: '$EXPECT_SN')"
if [ "$SN" != "$EXPECT_SN" ]; then
    fail_now "SERIAL GUARD MISMATCH — refusing to save anything. Got '$SN', expected '$EXPECT_SN'."
fi
if [ ! -b "/dev/$DISK" ]; then
    fail_now "/dev/$DISK does not exist — refusing to save"
fi
log "serial guard OK: /dev/$DISK is the expected disk."
lsblk -o NAME,SIZE,MODEL,SERIAL,TRAN "/dev/$DISK" 2>/dev/null | tee -a "$LOG"

# ---------- (2) NFS repo mount — direct, deterministic (NOT ocs-prep-repo) ----------
mkdir -p "$MPT"
if mount -t nfs -o vers=4,hard "$NFS_SRC" "$MPT" 2>>"$LOG"; then
    log "NFS mounted vers=4: $NFS_SRC -> $MPT"
elif mount -t nfs -o vers=3,hard "$NFS_SRC" "$MPT" 2>>"$LOG"; then
    log "NFS mounted vers=3 (fallback): $NFS_SRC -> $MPT"
else
    fail_now "NFS mount failed (vers=4 then vers=3): $NFS_SRC -> $MPT"
fi
NFSDIR="${MPT}/logs"
mkdir -p "$NFSDIR" 2>/dev/null
ship_log

# ---------- (3) free-space check: need > 100G on the repo ----------
AVAIL_KB=$(df -k "$MPT" 2>/dev/null | awk 'NR==2{print $4}')
AVAIL_GB=$(( ${AVAIL_KB:-0} / 1024 / 1024 ))
log "repo free space: ${AVAIL_GB}G (requirement: > 100G)"
if [ "$AVAIL_GB" -le 100 ]; then
    fail_now "free space ${AVAIL_GB}G <= 100G — refusing to start (expected image ~45-70G)"
fi

# ---------- (4) refuse to clobber an existing image ----------
if [ -e "${MPT}/${IMG}" ]; then
    fail_now "image dir ${MPT}/${IMG} already exists — refusing (remove/rename it on the PXE host first)"
fi

# ---------- (5) THE SAVE ----------
log "launching: ocs-sr -b -q2 -z9 -p poweroff savedisk ${IMG} ${DISK}"
log "(on success ocs-sr powers the machine off itself after sync+chkimg; the lines"
log " below only run on failure / no-poweroff paths. SUCCESS is decided by the"
log " image tag on NFS, not by ocs-sr's exit code — see header.)"
ocs-sr -b -q2 -z9 -p poweroff savedisk "$IMG" "$DISK" 2>&1 | tee -a "${NFSDIR}/ocs-sr-${STAMP}.log"
RC=${PIPESTATUS[0]}
log "ocs-sr exited rc=$RC"
ship_log
cp -f /var/log/clonezilla/*.log "$NFSDIR/" 2>/dev/null

# Ground-truth success = image tag landed on NFS (ocs-sr writes it BEFORE the
# restorability check). Do NOT trust ocs-sr's rc: chkimg returns non-zero when
# it cannot verify an image even though the save completed.
if [ -f "${MPT}/${IMG}/clonezilla-img" ] && grep -q "Image created time" "${MPT}/${IMG}/clonezilla-img" 2>/dev/null; then
    log "image tag present on NFS — savedisk COMPLETED (ocs-sr rc=$RC)."
    if [ "$RC" -ne 0 ]; then
        log "NOTE: ocs-sr rc=$RC — image data + tag are on NFS, but the post-save"
        log "      restorability check did not return 0. Review ${NFSDIR}/ocs-sr-${STAMP}.log"
        log "      and <image>/clonezilla-img before trusting this image."
    fi
    log "RESULT=SUCCESS image=${IMG} (ocs-sr rc=$RC)"
    ship_log
    poweroff_now
    exit 0
fi
fail_now "NO image tag at ${MPT}/${IMG}/clonezilla-img (ocs-sr rc=$RC) — save incomplete/failed; see ${NFSDIR}/ocs-sr-${STAMP}.log (shipped) and reports/"
