#!/bin/bash
# cz-restore.sh — Phase D: unattended whole-disk restoredisk for the target DUT
# Clonezilla live 3.3.5-7. Fetched via ocs_prerun1, started via ocs_live_run
# from the :cz_restore menu entry (see README.md for the verified run record).
#
# Site values — placeholder tokens; replace at deploy time (see README):
#   disk  : /dev/nvme0n1  Samsung SSD 970 PRO 1TB  serial __TARGET_SN__
#   image : __IMAGE_NAME__
#   repo  : NFS __PXE_IP__:/srv/images/clonezilla -> /home/partimag
#           (/home/partimag = ocsroot default in drbl.conf)
#   restore: ocs-sr -b -q2 -p poweroff restoredisk <image> nvme0n1
#           Flags verified against deployed 3.3.5-7 source (2026-12-13):
#           -b  = batch (no interactive prompts on the given img+dev path;
#                 check_input_target_image's read-prompt is skipped in batch)
#           -q2 = --use-partclone (global flag, ocs-sr:610). The image is all
#                 partclone (*-ptcl-img.zst), so the restore side uses
#                 partclone.restore regardless; kept for symmetry with cz-save.sh.
#           -p poweroff => run_post_cmd_when_clone_end: ocs-park-disks ->
#                 countdown 5 -> systemctl poweroff. On success ocs-sr powers
#                 the machine off ITSELF (this script's post-ocs-sr lines then
#                 never run); the trap below is the failure/anomaly backstop.
#                 NOTE: POSTACTION_DEF in drbl-ocs.conf is "reboot" — the
#                 explicit -p poweroff is mandatory.
#
# Differences vs cz-save.sh (restore is DESTRUCTIVE):
#   - serial guard matters most: refuse BEFORE any write on any mismatch
#   - the image must EXIST (inverse of save's refuse-if-exists): dir +
#     clonezilla-img tag + parts file checked here; ocs-sr additionally
#     re-verifies restorability via chkimg first (chk_img_restoreable_mod_
#     restore_def="yes", ocs-sr:50 -> task_processing_after_parameters_checked)
#   - target disk size check: refuse if /dev/nvme0n1 is SMALLER than the
#     image's recorded source disk (pt.sf (last-lba+1)*sector-size)
#   - success: NO tag is produced on restore. Ground truth =
#     "End of restoredisk job for image <img>." in the ocs-sr log
#     (final line of task_restoredisk, ocs-functions) + machine powers off.
#     Post-run verification (runbook): power on -> Windows boots -> WinRM
#     responds -> disk layout matches the discovery report.
#   - EFI NVRAM: update_efi_nvram defaults to "yes" for restoredisk
#     (ocs-sr:1910-1914); ocs-functions writes back boot entries from
#     <image>/efi-nvram.dat guarded by GPT + /sys/firmware/efi/efivars
#     (UEFI only — skipped on BIOS boxes like the QEMU harness). The
#     set-netboot-1st-efi-nvram branch needs ocs_server on the cmdline or
#     an ocs-live parent process — NOT our iPXE->bash chain, so no PXE
#     boot-order side effects.
#
# Failure-safe contract (same as cz-save.sh / cz-discovery.sh):
#   - trap guarantees poweroff on EVERY exit path (4-level fallback)
#   - serial guard runs FIRST: wrong disk => refuse, never write
#   - logs: /tmp local + shipped to NFS logs/ at milestones; ocs-sr console
#     output teed to NFS logs/ocs-sr-<stamp>.log (live progress)
#   - pre-mount failures: temp-key scp is best-effort — the key was REVOKED
#     at Phase C close (2026-12-13), so the note will NOT be delivered; the
#     serial log is the record (QEMU captures it; real run: BMC power state
#     + absent logs/ = early failure)
#   - "powered off without completion marker" = failed; triage via reports/
#     + logs/ + nginx/dnsmasq journal on the PXE host

SRV=__PXE_IP__
HTTP="http://${SRV}/clonezilla"
IMG=qemu-test-restore-1213
DISK=nvme0n1
EXPECT_SN=__TARGET_SN__
NFS_SRC="${SRV}:/srv/images/clonezilla"
MPT=/home/partimag
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
LOG="/tmp/cz-restore-${STAMP}.log"
KEYTMP=/tmp/cz-temp-key
SNFILE=/sys/class/nvme/nvme0/serial
NFSDIR=""

poweroff_now() {
    sync; sleep 1
    poweroff -f 2>/dev/null || poweroff 2>/dev/null || busybox poweroff -f 2>/dev/null || echo o > /proc/sysrq-trigger
}
trap 'poweroff_now' EXIT
trap 'poweroff_now' HUP INT TERM

log() { echo "[cz-restore $(date -u +%H:%M:%S)] $*" | tee -a "$LOG"; }

ship_log() {
    [ -n "$NFSDIR" ] && cp -f "$LOG" "${NFSDIR}/cz-restore-${STAMP}.log" 2>/dev/null
    return 0
}

fail_now() {
    log "FATAL: $*"
    if [ -n "$NFSDIR" ]; then
        ship_log
        cp -f /var/log/clonezilla/*.log "$NFSDIR/" 2>/dev/null
    else
        # NFS not up yet: best-effort scp via temp key — REVOKED 2026-12-13
        # (Phase C close), so this 404s; serial log is the only record.
        if curl -fsS -o "$KEYTMP" "${HTTP}/cz-temp-key" 2>/dev/null || wget -q -O "$KEYTMP" "${HTTP}/cz-temp-key" 2>/dev/null; then
            chmod 600 "$KEYTMP"
            timeout 60 scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
                -o ConnectTimeout=10 -i "$KEYTMP" \
                "$LOG" "dqa@${SRV}:/srv/images/clonezilla/reports/" >/tmp/cz-restore-scp.log 2>&1
            log "pre-mount failure scp rc=$? -> reports/cz-restore-${STAMP}.log"
            rm -f "$KEYTMP"
        else
            log "temp key unavailable (revoked 2026-12-13) — failure note NOT delivered; serial log is the record"
        fi
    fi
    poweroff_now
    exit 1
}

log "=== cz-restore.sh start (PID $$, stamp ${STAMP}) ==="
log "kernel cmdline: $(cat /proc/cmdline 2>/dev/null)"

# ---------- (1) SERIAL GUARD — never restore the wrong disk (destructive!) ----------
if [ ! -e "$SNFILE" ]; then
    fail_now "serial guard: $SNFILE not found — no NVMe controller? wrong machine?"
fi
SN=$(tr -d '[:space:]' < "$SNFILE" 2>/dev/null)
log "nvme0 serial: '$SN'  (expected: '$EXPECT_SN')"
if [ "$SN" != "$EXPECT_SN" ]; then
    fail_now "SERIAL GUARD MISMATCH — refusing to restore anything. Got '$SN', expected '$EXPECT_SN'."
fi
if [ ! -b "/dev/$DISK" ]; then
    fail_now "/dev/$DISK does not exist — refusing to restore"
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

# ---------- (3) image presence validation (inverse of save's refuse-if-exists) ----------
if [ ! -d "${MPT}/${IMG}" ]; then
    fail_now "image dir ${MPT}/${IMG} not found — nothing to restore"
fi
if [ ! -f "${MPT}/${IMG}/clonezilla-img" ] || ! grep -q "Image created time" "${MPT}/${IMG}/clonezilla-img" 2>/dev/null; then
    fail_now "image tag missing/corrupt at ${MPT}/${IMG}/clonezilla-img — refusing to restore a partial image"
fi
if [ ! -s "${MPT}/${IMG}/parts" ]; then
    fail_now "parts file empty/missing at ${MPT}/${IMG}/parts — refusing"
fi
log "image validated: ${IMG} (tag + parts present). ocs-sr will re-run chkimg on it first (mod_restore default=yes)."
if [ -f "${MPT}/${IMG}/efi-nvram.dat" ]; then
    log "efi-nvram.dat present in image — ocs-sr will write back NVRAM boot entries on UEFI boxes (skipped on BIOS)."
    ls -la "${MPT}/${IMG}/efi-nvram.dat" 2>/dev/null | tee -a "$LOG"
else
    log "(no efi-nvram.dat in image — NVRAM write-back is a no-op)"
fi

# ---------- (4) target disk size sanity ----------
SRC_BYTES=$(awk '/^last-lba:/{lb=$2} /^sector-size:/{ss=$2} END{if(lb!="" && ss!="")print (lb+1)*ss}' "${MPT}/${IMG}/nvme0n1-pt.sf" 2>/dev/null)
TGT_BYTES=$(blockdev --getsize64 "/dev/$DISK" 2>/dev/null)
log "image source disk size: ${SRC_BYTES:-unknown} bytes (pt.sf); target /dev/$DISK: ${TGT_BYTES:-unknown} bytes"
if [ -n "$SRC_BYTES" ] && [ -n "$TGT_BYTES" ] && [ "$TGT_BYTES" -lt "$SRC_BYTES" ]; then
    fail_now "target disk ${TGT_BYTES}B < image source disk ${SRC_BYTES}B — would not fit, refusing"
fi

# ---------- (5) THE RESTORE (destructive) ----------
log "launching: ocs-sr -b -q2 -p poweroff restoredisk ${IMG} ${DISK}"
log "(on success ocs-sr powers the machine off itself after sync+park-disks; the"
log "lines below only run on failure / no-poweroff paths. Success ground truth ="
log "the 'End of restoredisk job' marker in the log — NO tag is produced on restore.)"
ocs-sr -b -q2 -p poweroff restoredisk "$IMG" "$DISK" 2>&1 | tee -a "${NFSDIR}/ocs-sr-${STAMP}.log"
RC=${PIPESTATUS[0]}
log "ocs-sr returned rc=$RC — machine did NOT auto-poweroff (anomaly path)"
ship_log
cp -f /var/log/clonezilla/*.log "$NFSDIR/" 2>/dev/null

# ---------- (6) success decision (no-tag world) ----------
if grep -q "End of restoredisk job for image ${IMG}" "${NFSDIR}/ocs-sr-${STAMP}.log" 2>/dev/null; then
    log "RESULT=SUCCESS restore completed (ocs-sr rc=$RC) but NO auto poweroff — powering off now."
    log "Runbook next steps: power on -> verify Windows boots -> WinRM responds -> disk"
    log "layout matches discovery report (p1 100M EFI / p2 16M MSR / p3 ~40G used NTFS / p4 ext4 / p5 WinRE)."
    ship_log
    poweroff_now
    exit 0
fi
fail_now "no 'End of restoredisk job' marker (ocs-sr rc=$RC) — restore incomplete/failed; see ${NFSDIR}/ocs-sr-${STAMP}.log (shipped) + /var/log/clonezilla/"
