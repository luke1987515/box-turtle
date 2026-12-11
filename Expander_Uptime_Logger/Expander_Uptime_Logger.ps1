param(
    [double]$DurationHours = 96,
    [int]$IntervalMin     = 10,
    [int]$CliTimeoutSec   = 15,
    [switch]$SmokeTest
)
# Provenance: designed & validated by luke1987515 (AIC/DQA); script developed with the
# assistance of an AI agent (Hermes Agent by Nous Research; self-hosted Qwen model family).
# Real-hardware smoke test 3/3 checks PASS 2026-12-11 (2-chassis daisy-chain JBOD rig):
# QuickEdit-disable verified, live expander CLI read OK under I/O load, forced-timeout
# kill OK. FAIL_COUNT=0. In continuous field recording since 2026-12-11.
# Expander Uptime Logger -- v2, SINGLE FILE, self-contained loop (NO Task Scheduler).
#
# v2 hardening (over the original single-loop logger):
#   FIX 1  scrtnycli calls run under a hard timeout (default 15 s). A hung
#          call is killed, the row is logged (status=timeout / unparsed:<snip>)
#          and the loop continues -- no permanent freeze on a wedged CLI call.
#   FIX 2  QuickEdit mode disabled at startup and verified. Clicking the console
#          window while QuickEdit is on blocks Write-Host forever (process alive,
#          no output, no CSV rows) -- now prevented.
#   NEW    start/stop/error markers appended to logger_events.log (sidecar;
#          uptime_log.csv schema untouched) so restarts/stalls are traceable.
#   NEW    unparseable CLI output is stored (sanitized) in uptime_raw, so
#          bogus readings are diagnosable after the fact.
#   NEW    -SmokeTest switch: exercises both fixes and exits (no logging).
#
# Same job as before: poll every configured expander every $IntervalMin minutes,
# append to uptime_log.csv, flag status=RESET when an expander's uptime drops,
# auto-stop after $DurationHours. CSV format UNCHANGED.
#
# How to run:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\Expander_Uptime_Logger.ps1
# It APPENDS to the existing uptime_log.csv; reset detection continues across
# gaps. Do NOT log off during the test (RDP-disconnect is fine).

# ScrutinyCLI (Broadcom) "windows" folder -- set env SCRUTINYCLI_DIR or edit here
$scrtnycliDir = $env:SCRUTINYCLI_DIR
if (-not $scrtnycliDir) { $scrtnycliDir = "C:\Tools\ScrutinyCLI8\windows" }
$scrtnycli    = Join-Path $scrtnycliDir "scrtnycli_x64.exe"
# Output folder for uptime_log.csv -- set env UPTIME_LOG_DIR or edit here
$logDir       = $env:UPTIME_LOG_DIR
if (-not $logDir) { $logDir = "C:\temp\expander_uptime_log" }
$csvPath      = Join-Path $logDir "uptime_log.csv"
$eventsPath   = Join-Path $logDir "logger_events.log"
$maxRetry     = 5
$retrySleepSec = 2
# device id -> chassis (confirmed via: cli sensor -> Current Model)
$expanders    = @(@{ id = "2"; chassis = "4U24" }, @{ id = "3"; chassis = "2U12" })

# Leave a trace of any error instead of dying silent. NOTE: no exit here --
# trap also fires on non-terminating errors; we log and keep running so a
# transient glitch can't kill a 96h unattended run. (Terminating errors stop
# the script anyway, and this line is then the last trace.)
trap {
    Add-Content -Path $eventsPath -Value ("{0} ERROR line={1} {2}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), ($_.InvocationInfo.ScriptLineNumber), ($_.Exception.Message)) -Encoding ASCII
}

# ---------- FIX 2: disable QuickEdit (click-freeze protection) ----------
try {
    Add-Type -Namespace Native -Name ConsoleMode -MemberDefinition @'
[DllImport("kernel32.dll", SetLastError=true)]
public static extern IntPtr GetStdHandle(int nStdHandle);
[DllImport("kernel32.dll", SetLastError=true)]
[return: MarshalAs(UnmanagedType.Bool)]
public static extern bool GetConsoleMode(IntPtr h, out uint mode);
[DllImport("kernel32.dll", SetLastError=true)]
[return: MarshalAs(UnmanagedType.Bool)]
public static extern bool SetConsoleMode(IntPtr h, uint mode);
'@
    $hOut  = [Native.ConsoleMode]::GetStdHandle(-11)   # STD_OUTPUT_HANDLE
    $cMode = [uint32]0
    if ([Native.ConsoleMode]::GetConsoleMode($hOut, [ref]$cMode)) {
        # 0xFFFFFFBF = all console mode bits except ENABLE_QUICK_EDIT_MODE (0x0040);
        # also force ENABLE_EXTENDED_FLAGS (0x0080) so the setting sticks.
        $maskNoQuickEdit = [uint32]0xFFFFFFBF
        $newMode = [uint32](($cMode -band $maskNoQuickEdit) -bor 0x0080)
        [void][Native.ConsoleMode]::SetConsoleMode($hOut, $newMode)
        $vMode = [uint32]0
        if ([Native.ConsoleMode]::GetConsoleMode($hOut, [ref]$vMode)) {
            if (($vMode -band 0x0040) -ne 0) {
                Write-Host "WARNING: QuickEdit bit STILL SET after change (non-fatal; click-freeze protection may not be active)."
            } else {
                Write-Host "QuickEdit disabled+verified: clicking this window can no longer freeze the logger."
            }
        }
    }
} catch {
    Write-Host "WARNING: QuickEdit-disable block failed (non-fatal): $_"
}

# ---------- FIX 1: run an exe under a hard timeout ----------
function Invoke-CliWithTimeout {
    param(
        [string]$Exe,
        [string]$Arguments,
        [string]$WorkDir,
        [int]$TimeoutSec
    )
    # Returns combined stdout+stderr as a string, or $null if the process did
    # not exit within TimeoutSec (it is then killed). Never blocks forever.
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName               = $Exe
    $psi.Arguments              = $Arguments
    $psi.WorkingDirectory       = $WorkDir
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError  = $true
    $psi.UseShellExecute        = $false
    $psi.CreateNoWindow         = $true
    $p = New-Object System.Diagnostics.Process
    $p.StartInfo = $psi
    try { [void]$p.Start() } catch { return $null }
    $outTask = $p.StandardOutput.ReadToEndAsync()
    $errTask = $p.StandardError.ReadToEndAsync()
    if (-not $p.WaitForExit($TimeoutSec * 1000)) {
        try { $p.Kill() } catch { }
        $null = $p.WaitForExit(5000)
        return $null
    }
    $null = $outTask.Wait(3000)
    $null = $errTask.Wait(3000)
    $res = ''
    if ($outTask.IsCompleted) { $res += $outTask.Result }
    if ($errTask.IsCompleted) { $res += $errTask.Result }
    return $res
}

# ---------- smoke test mode: verify both fixes, then exit ----------
if ($SmokeTest) {
    Write-Host "=== v2 smoke test (nothing will be logged) ==="
    Write-Host "[1] QuickEdit-disable block: executed (see warning above if it failed)."
    Write-Host "[2] Real CLI call, ${CliTimeoutSec}s timeout: scrtnycli -i 2 cli date"
    $r = Invoke-CliWithTimeout -Exe $scrtnycli -Arguments "-i 2 cli date" -WorkDir $scrtnycliDir -TimeoutSec $CliTimeoutSec
    if ($null -eq $r) {
        Write-Host "    -> timed out / killed (expander busy under load, or hung call; timeout mechanism works)"
    } else {
        Write-Host ("    -> returned: " + ((($r -replace '\s+', ' ') -replace ',', ' ').Trim()))
    }
    Write-Host "[3] Forced-timeout path: cmd /c ping ~12s with a 2s timeout"
    $r2 = Invoke-CliWithTimeout -Exe "$env:SystemRoot\System32\cmd.exe" -Arguments "/c ping -n 13 127.0.0.1 >nul" -WorkDir $env:TEMP -TimeoutSec 2
    if ($null -eq $r2) { Write-Host "    -> correctly timed out and killed (FIX 1 verified)" }
    else               { Write-Host "    -> UNEXPECTED: returned output" }
    Write-Host "=== smoke done ==="
    return
}

if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
if (-not (Test-Path $csvPath)) {
    Set-Content -Path $csvPath -Value "machine_time,device_id,chassis,uptime_sec,uptime_raw,iometer_alive,dynamo_alive,status" -Encoding ASCII
}
Add-Content -Path $eventsPath -Value ("{0} START v2 pid={1} duration={2}h interval={3}min cliTimeout={4}s" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $PID, $DurationHours, $IntervalMin, $CliTimeoutSec) -Encoding ASCII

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

Write-Host "=== Expander uptime logger v2 ==="
Write-Host "Started   : $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  (pid $PID)"
Write-Host "Auto-stop : $($endTime.ToString('yyyy-MM-dd HH:mm:ss'))  (after $DurationHours h)"
Write-Host "Interval  : every $IntervalMin min | CLI timeout ${CliTimeoutSec}s | retry $maxRetry x"
Write-Host "CSV       : $csvPath"
Write-Host "Events    : $eventsPath"
Write-Host "Stop early: Ctrl+C or close window. Do NOT log off during the test."
Write-Host ""

while ((Get-Date) -lt $endTime) {
    $now = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    $iometerAlive = "no"; if (Get-Process -Name "IOmeter" -ErrorAction SilentlyContinue) { $iometerAlive = "yes" }
    $dynamoAlive  = "no"; if (Get-Process -Name "Dynamo"  -ErrorAction SilentlyContinue) { $dynamoAlive  = "yes" }

    foreach ($exp in $expanders) {
        $id = $exp.id; $chassis = $exp.chassis
        $uptimeSec = -1; $uptimeRaw = ""; $status = "fail"; $failKind = "unparsed"
        if ($exeMissing) {
            $uptimeRaw = "scrtnycli_not_found"; $failKind = "not_found"
        } else {
            for ($a = 1; $a -le $maxRetry; $a++) {
                $out = Invoke-CliWithTimeout -Exe $scrtnycli -Arguments ("-i {0} cli date" -f $id) -WorkDir $scrtnycliDir -TimeoutSec $CliTimeoutSec
                if ($null -eq $out) {
                    $failKind  = "timeout"
                    $uptimeRaw = "timeout_${CliTimeoutSec}s"
                    if ($a -lt $maxRetry) { Start-Sleep -Seconds $retrySleepSec }
                    continue
                }
                $outStr = ($out | Out-String)
                if ($outStr -match "Current expander uptime is\s+(\d+)\s+days?,\s*(\d+)\s+hours?,\s*(\d+)\s+minutes?,\s*(\d+)\s+seconds?") {
                    $d = [int]$Matches[1]; $h = [int]$Matches[2]; $m = [int]$Matches[3]; $s = [int]$Matches[4]
                    $uptimeSec = $d * 86400 + $h * 3600 + $m * 60 + $s
                    $uptimeRaw = (($Matches[0] -replace ",", " ") -replace "\s+", " ").Trim()
                    $status = "ok"
                    break
                }
                # Unrecognized output: keep a short sanitized snippet for diagnosis.
                $snip = ((($outStr -replace '\s+', ' ') -replace ',', ';')).Trim()
                if ($snip.Length -gt 70) { $snip = $snip.Substring(0, 70) }
                $failKind  = "unparsed"
                $uptimeRaw = "unparsed: $snip"
                if ($a -lt $maxRetry) { Start-Sleep -Seconds $retrySleepSec }
            }
        }

        if ($status -eq "ok") {
            $last = Get-LastUptime $id $csvPath
            if ($last -ge 0 -and $uptimeSec -lt $last) { $status = "RESET" }
        } elseif ($status -eq "fail") {
            $status = $failKind    # timeout | unparsed | not_found
        }
        Add-Content -Path $csvPath -Value "$now,$id,$chassis,$uptimeSec,$uptimeRaw,$iometerAlive,$dynamoAlive,$status" -Encoding ASCII
        Write-Host "[$now] $chassis (-i $id): uptime=${uptimeSec}s status=$status IOMeter=$iometerAlive Dynamo=$dynamoAlive"
    }

    $target = (Get-Date).AddMinutes($IntervalMin)
    if ($target -gt $endTime) { $target = $endTime }
    $wait = ($target - (Get-Date)).TotalSeconds
    if ($wait -gt 0) { Start-Sleep -Seconds ([int]$wait) }
}
Add-Content -Path $eventsPath -Value ("{0} STOP done duration={1}h" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $DurationHours) -Encoding ASCII
Write-Host "=== Done: ran $DurationHours h. Log: $csvPath ==="
