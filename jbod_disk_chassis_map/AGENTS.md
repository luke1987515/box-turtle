# AGENTS.md — Get-DiskChassisMap

## What this is

A standalone diagnostic that maps every disk to its JBOD chassis/bay (+ vendor/model/capacity/SN). Two implementations: **Windows PowerShell** (`Get-DiskChassisMap.ps1`, joins WMI/CIM sources) and **Linux Python** (`Get-DiskChassisMap.py`, `lsblk`/`lsscsi`/`sg_ses`). Run on the host itself; read-only; no SSH. `smartctl` is optional (auto-detected) for full, untruncated model names.

## How to run

**Windows** (as Administrator): `.\Get-DiskChassisMap.ps1` — params `-OutPath <csv>`, `-NoSmartctl`, `-NoCsv`.

**Linux** (as root): `sudo python3 Get-DiskChassisMap.py` — params `-o <csv>`, `--no-smartctl`, `--no-csv`. Needs `lsblk`/`lsscsi`/`sg_ses` (sg3_utils) + `smartctl` (smartmontools, recommended).

- Read-only: both query disk/enclosure info and (optionally) `smartctl -i`, and write only the CSV you point them at. Safe on a live rig.

## Invariants — do NOT break

1. **The `.ps1` MUST stay UTF-8 with BOM** (`ef bb bf`). PowerShell 5.1 reads a BOM-less `.ps1` as ANSI → the Chinese CSV headers get double-encoded and corrupted. Preserve the BOM on every edit.
2. **Join key = Serial Number (SN).** The enclosure association is resolved by PD/SE GUID matching (association refs use a different GUID space than `MSFT_PhysicalDisk.ObjectId`). Do not "simplify" it to a direct ObjectId match — that returns 0 hits.
3. **Disk# is volatile** (assigned at boot/enumeration). Never treat it as a durable key; SN / chassis+bay are stable.
4. **Read-only.** The script must not modify disks, enclosures, partitions or system state.
5. **Chassis label** strips the trailing ` P0`/` P1` so a dual-ESM chassis collapses to one — keep this.
6. **Linux matching key = transport SAS address.** `Get-DiskChassisMap.py` matches each disk's `lsscsi -t` transport SAS address to the SES slot's **"SAS address"** field — NOT "attached SAS address" (the enclosure's own constant address), and NOT the disk's native WWN/SN (SES does not expose those). For SATA-tunneled disks the transport address is the expander-assigned SAS address, which is exactly what the SES slot reports — so SAS and SATA both match 1:1.
7. **Linux: dedup multipath by SN.** Dual-ESM SAS disks appear as two `sdX` paths; collapse by Serial Number (57 paths → 36 unique). Never count paths as disks.

## Layout

- `Get-DiskChassisMap.ps1` — the Windows tool (UTF-8 BOM).
- `Get-DiskChassisMap.py` — the Linux tool (Python 3 stdlib, UTF-8).
- `README.md` / `README.zh-TW.md` — user docs (EN / zh-TW).
- `AGENTS.md` — this file.

## Provenance

```yaml
generated_by: Hermes Agent (Nous Research)
designed_by: luke1987515
model: self-hosted Qwen family (backing model varies by session)
verified: 2026-12-08 (Windows, 36/36) + 2026-12-09 (Linux, 35/35 HDD + system = 36 rows) — real-hardware 36-disk / 2-chassis JBOD rig, FAIL_COUNT=0
```

Human designs and validates; AI assists. Not "AI-generated".
