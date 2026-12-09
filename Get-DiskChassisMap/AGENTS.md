# AGENTS.md — Get-DiskChassisMap

## What this is

A standalone Windows PowerShell diagnostic that maps every disk to its JBOD chassis/bay (+ vendor/model/capacity/SN). Run on the host itself; read-only; no SSH; only the built-in Storage module is required. `smartctl` is optional (auto-detected) for full, untruncated model names.

## How to run

- On the Windows host, as Administrator: `.\Get-DiskChassisMap.ps1`
- Params: `-OutPath <csv path>`, `-NoSmartctl`, `-NoCsv`.
- Read-only: it queries WMI/CIM and (optionally) `smartctl -i`, and writes only the CSV you point it at. Safe on a live rig.

## Invariants — do NOT break

1. **The `.ps1` MUST stay UTF-8 with BOM** (`ef bb bf`). PowerShell 5.1 reads a BOM-less `.ps1` as ANSI → the Chinese CSV headers get double-encoded and corrupted. Preserve the BOM on every edit.
2. **Join key = Serial Number (SN).** The enclosure association is resolved by PD/SE GUID matching (association refs use a different GUID space than `MSFT_PhysicalDisk.ObjectId`). Do not "simplify" it to a direct ObjectId match — that returns 0 hits.
3. **Disk# is volatile** (assigned at boot/enumeration). Never treat it as a durable key; SN / chassis+bay are stable.
4. **Read-only.** The script must not modify disks, enclosures, partitions or system state.
5. **Chassis label** strips the trailing ` P0`/` P1` so a dual-ESM chassis collapses to one — keep this.

## Layout

- `Get-DiskChassisMap.ps1` — the tool (UTF-8 BOM).
- `README.md` / `README.zh-TW.md` — user docs (EN / zh-TW).
- `AGENTS.md` — this file.

## Provenance

```yaml
generated_by: Hermes Agent (Nous Research)
designed_by: luke1987515
model: self-hosted Qwen family (backing model varies by session)
verified: 2026-12-08 — real-hardware 36-disk / 2-chassis JBOD rig, 36/36 mapped, FAIL_COUNT=0
```

Human designs and validates; AI assists. Not "AI-generated".
