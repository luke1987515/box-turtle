<#
.SYNOPSIS
    Maps every Windows disk to its JBOD chassis / bay, with vendor, model,
    capacity (TB) and serial number. Standalone - run directly on the host.

.DESCRIPTION
    Joins three WMI/CIM sources by Serial Number (SN):
      1. Get-Disk                             -> Disk#, SN, Size
      2. MSFT_PhysicalDisk                   -> SN, bay (SlotNumber), Windows model
      3. MSFT_StorageEnclosureToPhysicalDisk -> SN, enclosure (chassis)
         resolved via PD/SE GUID matching, because the association references
         use a different GUID space than MSFT_PhysicalDisk.ObjectId.

    Model column: if smartmontools (smartctl) is found, the FULL untruncated
    model is read per disk (smartctl -i, matched back by SN); otherwise it falls
    back to the Windows model (which can be truncated for SATA behind a SAS
    HBA/expander). The source used per disk is shown in the "Src" column.

    Chassis: enclosure FriendlyName with a trailing " P0"/" P1" stripped, so a
    dual-ESM/dual-expander chassis (two SES devices) collapses to one chassis.
    Disks with no enclosure association are directly attached; the Windows boot
    disk is labelled "-(<system>)" and other direct disks "-(direct)".

.PARAMETER OutPath
    CSV path. Default: <script dir>\<COMPUTERNAME>_disk_chassis_bay_map.csv

.PARAMETER NoSmartctl
    Skip smartctl enrichment (always use the Windows model).

.PARAMETER NoCsv
    Print the console table only; do not write CSV.

.EXAMPLE
    .\Get-DiskChassisMap.ps1

.EXAMPLE
    .\Get-DiskChassisMap.ps1 -OutPath C:\temp\map.csv -NoSmartctl

.NOTES
    Run as Administrator. Windows Server 2016+ / Windows 10+ (PowerShell 5.1).
    Uses the built-in Storage module (Get-Disk); no modules to install.
#>
<#
Provenance: designed & validated by luke1987515; AI-assisted development
(Hermes Agent by Nous Research; self-hosted Qwen model family - the backing
model may vary between sessions). Verified on real hardware 2026-12-08:
36/36 disks mapped correctly (Disk#/chassis/bay/SN/model) on a 2-chassis
(dual-ESM) JBOD test rig, FAIL_COUNT=0.
#>
#Requires -Version 5.1
[CmdletBinding()]
param(
    [string]$OutPath = "",
    [switch]$NoSmartctl,
    [switch]$NoCsv
)

$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
$ns = 'root/microsoft/windows/storage'

function Write-Step($m) { Write-Host "`n[*] $m" -ForegroundColor Cyan }
function Write-Ok($m)   { Write-Host "    $m" -ForegroundColor Green }
function Write-Wrn($m)  { Write-Host "    [!] $m" -ForegroundColor Yellow }

# ---- identify the Windows boot disk (for the "-(system)" label) ----
$sysDiskNo = -1
try {
    $dl = $env:SystemDrive.TrimEnd('\')[0]
    $sysDiskNo = (Get-Partition -DriveLetter $dl -ErrorAction Stop |
                  Get-Disk -ErrorAction Stop | Select-Object -First 1).Number
} catch { $sysDiskNo = -1 }

# ---- 1. Get-Disk ----
Write-Step "Get-Disk  (Disk# / SN / size)"
$gd = @{}
Get-Disk | ForEach-Object {
    $gd[[int]$_.Number] = [PSCustomObject]@{
        SN   = "$($_.SerialNumber)".Trim()
        Size = [int64]$_.Size
    }
}
Write-Ok ("disks = " + $gd.Count + "  (boot disk #" + $sysDiskNo + ")")

# ---- 2. MSFT_PhysicalDisk ----
Write-Step "MSFT_PhysicalDisk  (SN / bay / Windows model)"
$pd = @{}
Get-CimInstance -Namespace $ns -ClassName MSFT_PhysicalDisk | ForEach-Object {
    $sn = "$($_.SerialNumber)".Trim()
    if ($sn) {
        $pd[$sn] = [PSCustomObject]@{
            Slot  = "$($_.SlotNumber)".Trim()
            Model = "$($_.Model)".Trim()
            Size  = if ($_.Size) { [int64]$_.Size } else { [int64]0 }
        }
    }
}
Write-Ok ("physical disks = " + $pd.Count)

# ---- 3. Enclosure association (SN -> chassis), via PD/SE GUID join ----
Write-Step "Enclosure associations  (SN -> chassis)"
$encBySn = @{}
try {
    $seByName = @{}
    Get-CimInstance -Namespace $ns -ClassName MSFT_StorageEnclosure | ForEach-Object {
        if ($_.ObjectId -match 'SE:\{([0-9a-fA-F\-]+)\}') {
            $seByName[$matches[1].ToLower()] = "$($_.FriendlyName)".Trim()
        }
    }
    $pdToEnc = @{}
    Get-CimInstance -Namespace $ns -ClassName MSFT_StorageEnclosureToPhysicalDisk | ForEach-Object {
        $po = "$($_.PhysicalDisk.ObjectId)"; $so = "$($_.StorageEnclosure.ObjectId)"
        $pg = ''; $sg = ''
        if ($po -match 'PD:\{([0-9a-fA-F\-]+)\}') { $pg = $matches[1].ToLower() }
        if ($so -match 'SE:\{([0-9a-fA-F\-]+)\}') { $sg = $matches[1].ToLower() }
        if ($pg -and $seByName.ContainsKey($sg)) { $pdToEnc[$pg] = $seByName[$sg] }
    }
    Get-CimInstance -Namespace $ns -ClassName MSFT_PhysicalDisk | ForEach-Object {
        $sn = "$($_.SerialNumber)".Trim()
        if ($sn -and $_.ObjectId -match 'PD:\{([0-9a-fA-F\-]+)\}') {
            $g = $matches[1].ToLower()
            if ($pdToEnc.ContainsKey($g)) { $encBySn[$sn] = $pdToEnc[$g] }
        }
    }
    Write-Ok ("enclosures = " + $seByName.Count + "  |  disks with chassis = " + $encBySn.Count)
} catch {
    Write-Wrn ("enclosure query failed (no JBOD / old OS?) -> all disks direct: " + $_.Exception.Message)
}

# ---- 4. smartctl enrichment (optional, best-effort) ----
$smartModel = @{}
if (-not $NoSmartctl) {
    Write-Step "smartctl  (full model names)"
    $smartctl = (Get-Command smartctl -ErrorAction SilentlyContinue).Source
    if (-not $smartctl) {
        foreach ($p in @("$env:ProgramFiles\smartmontools\bin\smartctl.exe",
                         "${env:ProgramFiles(x86)}\smartmontools\bin\smartctl.exe")) {
            if (Test-Path $p) { $smartctl = $p; break }
        }
    }
    if ($smartctl) {
        Write-Ok ("smartctl = " + $smartctl)
        try {
            $scan = & $smartctl --scan-open 2>$null
            $devs = @()
            foreach ($line in $scan) {
                $tok = ($line -split '\s+')[0]
                if ($tok -match '^[/\\]') {
                    $type = ''
                    if ($line -match '-d\s+(\S+)') { $type = $matches[1] }
                    $devs += [PSCustomObject]@{ Dev = $tok; Type = $type }
                }
            }
            Write-Ok ("scan-open devices = " + $devs.Count)
            foreach ($d in $devs) {
                try {
                    $a = @('-i'); if ($d.Type) { $a += @('-d', $d.Type) }; $a += $d.Dev
                    $info = & $smartctl @a 2>$null
                    $sn = ''; $model = ''
                    foreach ($l in $info) {
                        if ($l -match 'Serial\s+[Nn]umber\s*:\s*(.+)$') { $sn = $matches[1].Trim() }
                        if (-not $model) {
                            if     ($l -match 'Device\s+Model\s*:\s*(.+)$') { $model = $matches[1].Trim() }
                            elseif ($l -match 'Product\s*:\s*(.+)$')        { $model = $matches[1].Trim() }
                            elseif ($l -match 'Model\s+Name\s*:\s*(.+)$')   { $model = $matches[1].Trim() }
                        }
                    }
                    if ($sn -and $model) { $smartModel[$sn] = $model }
                } catch { }
            }
            Write-Ok ("full models resolved = " + $smartModel.Count)
        } catch {
            Write-Wrn ("smartctl scan failed -> Windows model fallback: " + $_.Exception.Message)
        }
    } else {
        Write-Wrn "smartctl not found -> Windows model (may be truncated for SATA)"
    }
}

# ---- 5. Build rows ----
function Get-Vendor($m) {
    $u = "$m".ToUpper()
    if ($u -match 'MICRON')        { return 'Micron' }
    if ($u -match '^ST|SEAGATE')  { return 'Seagate' }
    if ($u -match 'WDC|WUH|WESTERN') { return 'WDC' }
    if ($u -match 'TOSHIBA')      { return 'Toshiba' }
    return 'Unknown'
}
function Format-TB($b) {
    $t = [double]$b / 1e12
    if ($t -ge 1) { return ('{0:F1}' -f $t) } else { return ('{0:F2}' -f $t) }
}

$rows = @()
foreach ($dn in ($gd.Keys | Sort-Object)) {
    $rec = $gd[$dn]; $sn = $rec.SN; $size = $rec.Size
    $p = $pd[$sn]
    $slot     = if ($p) { $p.Slot } else { '' }
    $winModel = if ($p) { $p.Model } else { '' }
    if ($size -eq 0 -and $p -and $p.Size) { $size = $p.Size }

    if ($encBySn.ContainsKey($sn)) {
        $chassis = $encBySn[$sn] -replace '\s+P[01]$', ''
        $bay = if ($slot) { $slot } else { '-' }
    } elseif ($dn -eq $sysDiskNo) {
        $chassis = '-(<system>)'; $bay = '-'
    } else {
        $chassis = '-(direct)';   $bay = '-'
    }

    $model = $winModel; $src = 'win'
    if ($smartModel.ContainsKey($sn)) { $model = $smartModel[$sn]; $src = 'smartctl' }
    $model = ("$model" -replace '\s+', ' ').Trim()

    $rows += [PSCustomObject]@{
        DiskNo  = $dn
        Vendor  = Get-Vendor $model
        Model   = $model
        TB      = Format-TB $size
        Chassis = $chassis
        Bay     = $bay
        SN      = $sn
        Src     = $src
    }
}

# ---- 6. Console table ----
Write-Step "Result (sorted by Disk#)"
$rows | Sort-Object DiskNo |
    Format-Table -AutoSize DiskNo, Vendor, Model, TB, Chassis, Bay, SN, Src

$viaSmart = (@($rows | Where-Object { $_.Src -eq 'smartctl' })).Count
$viaWin   = (@($rows | Where-Object { $_.Src -eq 'win' })).Count
Write-Host ("Model source: {0} via smartctl, {1} via Windows model" -f $viaSmart, $viaWin)
Write-Host "Note: chassis '-(system)'/'-(direct)' = no JBOD association (direct-attached)."

# ---- 7. CSV ----
if (-not $NoCsv) {
    if (-not $OutPath) {
        $OutPath = Join-Path $PSScriptRoot ("{0}_disk_chassis_bay_map.csv" -f $env:COMPUTERNAME)
    }
    $rows | Sort-Object DiskNo | Select-Object `
        @{n='Disk編號'; e={$_.DiskNo}}, `
        @{n='廠牌';     e={$_.Vendor}}, `
        @{n='型號';     e={$_.Model}}, `
        @{n='容量(TB)'; e={$_.TB}}, `
        @{n='機箱';     e={$_.Chassis}}, `
        @{n='bay';      e={$_.Bay}}, `
        @{n='SN';       e={$_.SN}}, `
        @{n='型號來源'; e={$_.Src}} `
    | Export-Csv -Path $OutPath -NoTypeInformation -Encoding UTF8
    Write-Ok ("CSV written: " + $OutPath)
}
