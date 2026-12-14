
# AGENTS.md — lab_clonezilla_imaging

For AI agents working in this directory.

## What this is

Unattended Clonezilla whole-disk imaging (discovery / save / restore) driven
from the PXE menu — see README.md (EN) / README.zh-TW.md. The field copies
live on the lab PXE host under `/srv/http/clonezilla/`; this directory is the
DE-IDENTIFIED published copy (placeholder tokens; real values live in internal
records).

## Invariants — never break these

1. NEVER push real site values (LAN IPs, full MACs, disk serials, hostnames,
   credentials) — published copies use `__TOKEN__` placeholders only.
2. The serial guard runs FIRST in save/restore and fails CLOSED: the
   placeholder `__TARGET_SN__` never matches a real disk, so an unconfigured
   copy refuses instead of writing.
3. Success is decided by ARTIFACTS, not exit codes: save = image tag
   `clonezilla-img` on NFS; restore = `End of restoredisk job` marker in the
   NFS-teed ocs-sr log. ocs-sr's rc is logged, never trusted alone.
4. NEVER BMC power-pull. Graceful OS shutdown first; BMC only for the one-time
   boot override (`bootdev pxe options=efiboot`) and power-state reads.
5. The `iseq` auto-jump line's trailing `||` is mandatory; keep the enabled
   window short; disable (comment out) after every run (RUNBOOK.md §7).
6. On the PXE host, menu/scripts are root-owned: edit via sudo and ALWAYS
   verify the SERVED copy (`curl … | md5sum`) after editing.
7. Derive published copies from field-verified copies via asserted
   single-occurrence replacements + full diff review (de-identification hunks
   only, zero logic drift) — see the `github` skill's
   `references/pre-publish-audit.md`.

## How to run

- Field: deploy token-replaced copies to the PXE host's
  `/srv/http/clonezilla/`, retarget + uncomment the menu `iseq` line, then
  follow RUNBOOK.md (prechecks → guarded trigger → monitor → verify → cleanup).
- Sandbox: QEMU replication harness (internal skill `lab-pxe-215`,
  references/qemu-pxe-replication.md); use the `*-test.sh` variants with
  synthetic image names and a virtual NVMe presenting the guard serial.

## Layout

`cz-discovery.sh` / `cz-save.sh` / `cz-restore.sh` (+ `*-test.sh` QEMU
variants), `menu.ipxe` (menu template), `RUNBOOK.md` (restore SOP),
`README.md` / `README.zh-TW.md`.

## Provenance

    generated_by: AI agent (Hermes Agent) — documentation + de-identified
                  derivation of field-verified scripts
    designed_by:  luke1987515 (AIC/DQA)
    model:        self-hosted Qwen-family (agent backing model can change
                  between sessions)
    verified:     2026-12-13 — real-machine save + restore, QEMU
                  positive/negative, FAIL_COUNT=0