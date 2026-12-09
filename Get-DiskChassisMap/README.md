# Get-DiskChassisMap

Maps every Windows disk to its JBOD chassis / bay — with vendor, model, capacity (TB) and serial number — in one pass. A read-only inventory/topology diagnostic for JBOD test rigs.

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

## Caveats

- **Disk# is a session snapshot.** Windows assigns Disk 0–N at boot/enumeration; behind an expander + MPIO the numbers can shift across reboot/rescan/hotplug. For durable identification use **SN** or **chassis+bay**.
- **Keep the `.ps1` as UTF-8 with BOM.** PowerShell 5.1 reads a BOM-less `.ps1` as ANSI, which corrupts the non-ASCII CSV headers. Do not re-save without BOM.
- **Read-only:** it queries WMI/CIM and (optionally) `smartctl -i`; it never modifies disks, enclosures or system state.

## Provenance

Designed and validated by luke1987515 (AIC/DQA); developed with the assistance of an AI agent (Hermes Agent by Nous Research; self-hosted Qwen model family — other development sessions may have used other models). Human designs and validates; AI assists.

**Verification record:** validated on real hardware 2026-12-08 on a 36-disk / 2-chassis (dual-ESM) JBOD test rig — 36/36 disks mapped correctly (Disk#, chassis, bay, SN, model), smartctl full-model resolution 36/36, FAIL_COUNT=0. No lab IP or host-specific identifiers are embedded; the script maps whatever host it runs on.
