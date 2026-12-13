# lab_clonezilla_imaging

Unattended **Clonezilla whole-disk imaging (discovery / save / restore)** driven
from the PXE menu of the AIC lab PXE netboot host, with an NFS image repository.
Sibling of [`lab_pxe_215_rebuild`](../lab_pxe_215_rebuild): that directory
rebuilds the PXE host itself; this is the disk-imaging layer that runs on top
of it.

> Security note: this repo contains **no credentials**. Site addressing, MACs,
> disk serials and hostnames are all **placeholder tokens** (`__PXE_IP__`,
> `__CLIENT_MAC__`, `__TARGET_SN__`, `__IMAGE_NAME__`, …); real values live in
> internal records. Replace tokens at deploy time.

## Provenance

Designed and validated by luke1987515 (AIC/DQA); developed with the assistance
of an AI agent (Hermes Agent by Nous Research; self-hosted Qwen-family model —
earlier development sessions may have used other models).

Verification record (2026-12-13, FAIL_COUNT=0):

- **QEMU sandbox** — positive: whole-disk restore onto a fresh virtual NVMe
  (matching serial) → partition table sector-identical to the pre-save
  baseline, file sha256 identical on p1/p3/p4/p5, `End of restoredisk job`
  marker present, rc=0. Negative: wrong serial → guard refuses BEFORE any
  write, disk sha256 untouched.
- **Real hardware, save** — 1 TB dual-boot disk (Windows Server 2022 + Ubuntu)
  → 25 GB zstd image (32 files), chkimg-restorable, ~11 min, success decided
  by the image tag on NFS.
- **Real hardware, restore** — full PXE chain (ProxyDHCP → iPXE → menu
  auto-jump → Clonezilla live → NFS): marker + rc=0 + clean power-off; reboot
  lands in Windows; partition layout, C: free space (437.5 GiB — exact match
  to the pre-save discovery report) and UEFI NVRAM (Windows Boot Manager
  first + Ubuntu shim preserved) all verified. ocs-sr ≈ 11 min; power-on →
  power-off ≈ 14.5 min.

## What's in here

| File | Role |
|---|---|
| `cz-discovery.sh` | Read-only disk/network inventory via `ocs_prerun`; report scp'd back to the PXE host; poweroff. Zero writes to any disk. |
| `cz-save.sh` | Unattended whole-disk savedisk: serial guard → NFS mount → free-space check → refuse-if-exists → `ocs-sr -b -q2 -z9 -p poweroff savedisk`. Success = image tag on NFS. |
| `cz-restore.sh` | Unattended whole-disk restoredisk: serial guard → NFS mount → image+tag+parts validation → target-size check → `ocs-sr -b -q2 -p poweroff restoredisk`. Success = "End of restoredisk job" marker. DESTRUCTIVE. |
| `cz-save-test.sh`, `cz-restore-test.sh` | QEMU-validated variants (differ from the main scripts by the `IMG=` line only). |
| `menu.ipxe` | iPXE menu template: Ubuntu netboot, MemTest86+, Clonezilla live, unattended `:cz_batch` / `:cz_save` / `:cz_restore` labels, and the MAC-keyed `iseq` auto-jump switch. |
| `RUNBOOK.md` | Step-by-step restore runbook: prechecks → guarded trigger → monitoring → post-run verification → cleanup, with failure triage and hard-won quirks. |

## How the chain works

1. Firmware PXE → dnsmasq proxyDHCP → TFTP first-stage iPXE → this menu over HTTP.
2. The `iseq` line auto-jumps the target DUT (matched by OS-NIC MAC) straight
   to the unattended label; every other MAC lands on the normal menu.
3. The label boots Clonezilla live with a QEMU-validated headless parameter
   set (`live-getty`, `keyboard-layouts=NONE`, `console=ttyS0` last, quoted
   `ocs_prerun1/2`), fetches the matching `cz-*.sh` from the PXE host, and
   runs it.
4. The script enforces its guards (disk serial FIRST, fail-closed), mounts the
   NFS repo, and drives `ocs-sr` in batch mode; logs tee to the NFS repo in
   real time; the EXIT trap guarantees power-off on every path.

## Deploy notes

- Replace every `__TOKEN__` in the shipped copies (scripts + menu) with site
  values. The menu's `__PXE_IP__` follows the same placeholder convention
  `rebuild_pxe_host.sh` seds into its generated menu.
- The `iseq` line's trailing `||` is MANDATORY (iPXE aborts the whole script
  on any failed line otherwise).
- Keep the auto-jump ENABLED window as short as possible: while it is live,
  every PXE boot of that MAC performs the imaging operation unattended.
  Disable (comment out) immediately after the run — RUNBOOK.md §7.
- UEFI one-time boot override: `chassis bootdev pxe options=efiboot` (bare
  `pxe` is the legacy-flag trap on CSM-off UEFI boxes).
- NEVER BMC power-pull: graceful OS shutdown first (WinRM/SSH); BMC only for
  the one-time boot override and power-state reads.
- `rebuild_pxe_host.sh` (sibling directory) regenerates the BASE menu (Ubuntu
  + MemTest86 only); after a host rebuild, re-apply the Clonezilla labels
  from `menu.ipxe` here.

## Success criteria (never trust the exit code alone)

- **save**: image tag `<repo>/<IMG>/clonezilla-img` present on NFS (ocs-sr
  writes it BEFORE the restorability check; chkimg rc can be non-zero on a
  completed save).
- **restore**: `End of restoredisk job for image <IMG>.` in the NFS-teed
  ocs-sr log + rc=0 + machine powered off cleanly.
- Post-run: one-time boot override consumed (BMC bootparam zeroed), the
  restored OS boots, disk layout/free space matches the discovery report,
  UEFI NVRAM entries written back from `efi-nvram.dat` (UEFI boxes only).

## License

CC0 1.0 Universal — same as the box-turtle repository root `LICENSE`.
