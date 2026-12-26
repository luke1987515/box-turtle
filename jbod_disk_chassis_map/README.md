# Get-DiskChassisMap

Maps every disk — **Windows (PowerShell) or Linux (Python)** — to its JBOD chassis / bay, with vendor, model, capacity (TB) and serial number, in one pass. A read-only inventory/topology diagnostic for JBOD test rigs.

## What it does

Run directly on the Windows host (no SSH; only the built-in Storage module). It joins three WMI/CIM sources by **Serial Number (SN)**:

- `Get-Disk` → Disk#, SN, size
- `MSFT_PhysicalDisk` → SN, bay (SlotNumber), Windows model
- `MSFT_StorageEnclosureToPhysicalDisk` → SN → enclosure (chassis)

The enclosure link is resolved by **PD/SE GUID matching**: the association references use a different GUID space than `MSFT_PhysicalDisk.ObjectId`, so a direct ObjectId match returns nothing.

- **Model:** if `smartctl` (smartmontools) is present, the FULL untruncated model is read per disk (matched back by SN); otherwise it falls back to the Windows model (truncated for SATA behind a SAS HBA/expander). The source used is shown per disk in the `Src` column.
- **Chassis:** the enclosure FriendlyName with a trailing ` P0`/` P1` stripped, so a dual-ESM / dual-expander chassis (two SES devices) collapses to one. Disks with no enclosure association are directly attached: the boot disk is `-(<system>)`, other direct disks `-(direct)`.

## Output

Console table + CSV: `Disk#, Vendor, Model, Capacity(TB), Chassis, Bay, SN, Src`. Capacity is decimal TB (matches drive labels), not TiB.

## Usage

Run as Administrator (Windows Server 2016+ / Windows 10+, PowerShell 5.1+):

```powershell
.\Get-DiskChassisMap.ps1                 # console table + CSV next to the script
.\Get-DiskChassisMap.ps1 -OutPath C:\temp\map.csv
.\Get-DiskChassisMap.ps1 -NoSmartctl     # skip smartctl (Windows model only)
.\Get-DiskChassisMap.ps1 -NoCsv          # console table only
```

## Linux (Python)

`Get-DiskChassisMap.py` — the Linux counterpart, pure Python 3 stdlib (no pip). Same output columns. Runs on the host; needs **root** (for `smartctl` + `sg_ses`).

**How it maps disks:** `lsscsi -t` transport SAS address ↔ `sg_ses --join` slot "SAS address".
- Disks via `lsblk -d`, deduped by Serial Number (dual-ESM SAS disks show two paths → collapse to one).
- Each SES slot's "SAS address" is matched against each disk's transport SAS address (`lsscsi -t -g`). For SATA-tunneled disks the transport address is the expander-assigned SAS address — exactly what the SES slot reports — so SAS **and** SATA disks both match 1:1. The enclosure the address is found in gives the chassis (trailing ` P0`/` P1` stripped).
- Full model + SN via `smartctl -i` (auto-detect); falls back to the (truncated) lsblk model if smartctl is missing.

**Usage (as root):**
```bash
sudo python3 Get-DiskChassisMap.py               # table + CSV (<hostname>_disk_chassis_bay_map.csv)
sudo python3 Get-DiskChassisMap.py -o out.csv    # explicit CSV path
sudo python3 Get-DiskChassisMap.py --no-csv      # table only
sudo python3 Get-DiskChassisMap.py --no-smartctl # skip smartctl (use lsblk model)
```
Needs `lsblk`, `lsscsi`, `sg_ses` (sg3_utils) and `smartctl` (smartmontools, recommended). Ubuntu 24.04 ships lsblk/sg3_utils/lsscsi; `sudo apt install smartmontools` for full model names.

## Caveats

- **Disk# is a session snapshot.** Windows assigns Disk 0–N at boot/enumeration; behind an expander + MPIO the numbers can shift across reboot/rescan/hotplug. For durable identification use **SN** or **chassis+bay**.
- **Keep the `.ps1` as UTF-8 with BOM.** PowerShell 5.1 reads a BOM-less `.ps1` as ANSI, which corrupts the non-ASCII CSV headers. Do not re-save without BOM.
- **Read-only:** it queries WMI/CIM and (optionally) `smartctl -i`; it never modifies disks, enclosures or system state.
- **Linux: `sdX` is volatile** (like Disk#) — use SN / chassis+bay for durable IDs. The Python version needs root and is read-only (it only queries `lsblk`/`lsscsi`/`sg_ses`/`smartctl`).

## Provenance

Designed and validated by luke1987515 (AIC/DQA); developed with the assistance of an AI agent (Hermes Agent by Nous Research; self-hosted Qwen model family — other development sessions may have used other models). Human designs and validates; AI assists.

**Verification record:** Windows validated 2026-12-08 and Linux (Python) validated 2026-12-09, both on a 36-disk / 2-chassis (dual-ESM) JBOD rig. Windows: 36/36 disks mapped (Disk#, chassis, bay, SN, model), smartctl full-model 36/36. Linux: 35/35 HDDs mapped to chassis+bay (SAS and SATA-tunneled) + 1 system disk = 36 rows, multipath dedup correct (57 paths → 36 unique SN), smartctl full-model resolution, FAIL_COUNT=0. No lab IP or host-specific identifiers are embedded; each script maps whatever host it runs on.
