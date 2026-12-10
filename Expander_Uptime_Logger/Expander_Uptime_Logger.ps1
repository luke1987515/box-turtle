param(
    [double]$DurationHours = 96,
    [int]$IntervalMin     = 10
)
# Provenance: designed & validated by luke1987515 (AIC/DQA); script developed with the
# assistance of an AI agent (Hermes Agent by Nous Research; self-hosted Qwen model family).
# Real-hardware smoke test 1/1 polling cycles PASS 2026-12-10 (2-chassis daisy-chain JBOD rig), FAIL_COUNT=0.
# Expander Uptime Logger -- SINGLE FILE, self-contained loop (NO Task Scheduler).
#
# How to run: open PowerShell in the folder, then:
#     .\Expander_Uptime_Logger.ps1
# It polls both expanders every $IntervalMin minutes, appends to uptime_log.csv,
# and AUTO-STOPS after $DurationHours (default 96) -- nothing to remember to turn off.
# Stop early: Ctrl+C, or just close the window.
#
# CAVEATS (since it is NOT a scheduled task/service):
#   - It runs in YOUR session. Do NOT log off during the test (RDP-disconnect is fine;
#     the process keeps running). If you close the window or log off, it stops.
#   - If the machine reboots, it will NOT auto-resume -- just run it again; it appends
#     to the same CSV and reset-detection keeps working across the gap.

# ScrutinyCLI (Broadcom) "windows" folder -- set env SCRUTINYCLI_DIR or edit here
$scrtnycliDir = $env:SCRUTINYCLI_DIR
if (-not $scrtnycliDir) { $scrtnycliDir = "C:\Tools\ScrutinyCLI8\windows" }
$scrtnycli    = Join-Path $scrtnycliDir "scrtnycli_x64.exe"
# Output folder for uptime_log.csv -- set env UPTIME_LOG_DIR or edit here
$logDir = $env:UPTIME_LOG_DIR
if (-not $logDir) { $logDir = "C:\temp\expander_uptime_log" }
$csvPath      = Join-Path $logDir "uptime_log.csv"
$maxRetry     = 5
$retrySleepSec = 2
$expanders    = @(@{ id = "2"; chassis = "4U24" }, @{ id = "3"; chassis = "2U12" })

if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
if (-not (Test-Path $csvPath)) {
    Set-Content -Path $csvPath -Value "machine_time,device_id,chassis,uptime_sec,uptime_raw,iometer_alive,dynamo_alive,status" -Encoding ASCII
}

function Get-LastUptime([string]$devId, [string]$path) {
    try {
        $lines = Get-Content $path -ErrorAction Stop
        for ($i = $lines.Count - 1; $i -ge 0; $i--) {
            $f = $lines[$i] -split ","
            if ($f.Count -ge 8 -and $f[1] -eq $devId) {
                $v = -1
                if ([int]::TryParse($f[3], [ref]$v) -and $v -ge 0) { return $v }
            }
        }
    } catch {}
    return -1
}

$endTime    = (Get-Date).AddHours($DurationHours)
$exeMissing = -not (Test-Path $scrtnycli)

Write-Host "=== Expander uptime logger ==="
Write-Host "Started   : $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
Write-Host "Auto-stop : $($endTime.ToString('yyyy-MM-dd HH:mm:ss'))  (after $DurationHours h)"
Write-Host "Interval  : every $IntervalMin min    CSV: $csvPath"
Write-Host "Stop early: Ctrl+C or close window.   Do NOT log off during the test."
Write-Host ""

while ((Get-Date) -lt $endTime) {
    $now = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    $iometerAlive = "no"; if (Get-Process -Name "IOmeter" -ErrorAction SilentlyContinue) { $iometerAlive = "yes" }
    $dynamoAlive  = "no"; if (Get-Process -Name "Dynamo"  -ErrorAction SilentlyContinue) { $dynamoAlive  = "yes" }

    foreach ($exp in $expanders) {
        $id = $exp.id; $chassis = $exp.chassis
        $uptimeSec = -1; $uptimeRaw = ""; $status = "fail"
        if (-not $exeMissing) {
            Push-Location $scrtnycliDir
            for ($a = 1; $a -le $maxRetry; $a++) {
                $out = (& $scrtnycli -i $id cli date 2>&1 | Out-String)
                if ($out -match "Current expander uptime is\s+(\d+)\s+days?,\s*(\d+)\s+hours?,\s*(\d+)\s+minutes?,\s*(\d+)\s+seconds?") {
                    $d = [int]$Matches[1]; $h = [int]$Matches[2]; $m = [int]$Matches[3]; $s = [int]$Matches[4]
                    $uptimeSec = $d * 86400 + $h * 3600 + $m * 60 + $s
                    $uptimeRaw = (($Matches[0] -replace ",", " ") -replace "\s+", " ").Trim()
                    $status = "ok"; break
                }
                if ($a -lt $maxRetry) { Start-Sleep -Seconds $retrySleepSec }
            }
            Pop-Location
        } else { $uptimeRaw = "scrtnycli_not_found" }

        if ($status -eq "ok") {
            $last = Get-LastUptime $id $csvPath
            if ($last -ge 0 -and $uptimeSec -lt $last) { $status = "RESET" }
        }
        Add-Content -Path $csvPath -Value "$now,$id,$chassis,$uptimeSec,$uptimeRaw,$iometerAlive,$dynamoAlive,$status" -Encoding ASCII
        Write-Host "[$now] $chassis (-i $id): uptime=${uptimeSec}s status=$status IOMeter=$iometerAlive Dynamo=$dynamoAlive"
    }

    $target = (Get-Date).AddMinutes($IntervalMin)
    if ($target -gt $endTime) { $target = $endTime }
    $wait = ($target - (Get-Date)).TotalSeconds
    if ($wait -gt 0) { Start-Sleep -Seconds ([int]$wait) }
}
Write-Host "=== Done: ran $DurationHours h. Log: $csvPath ==="