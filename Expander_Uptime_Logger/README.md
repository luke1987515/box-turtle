# Expander Uptime Logger

Polls SAS expander **uptime** during long stress tests (IOMeter/fio, often at temperature) and logs it to a CSV — so a power-induced expander **RESET** is caught even when the Windows storage stack absorbs it. Single PowerShell file, read-only, no Task Scheduler needed; auto-stops after the run length.

## Why uptime (and not IOMeter error counters)

- An expander reset is usually absorbed by storage-stack retries (Event 153 "IO operation ... was retried"): I/O completes LATE instead of failing, so IOMeter's error counters stay **0** — you only see IOPS stalls / latency spikes in the I/O data.
- On a daisy-chained JBOD (HBA → chassis A → chassis B), a reset in chassis A drags chassis B's disks down too, so I/O data cannot attribute the event to a chassis.
- Per-expander **uptime** is the clean metric AND the attribution: whichever expander's uptime DROPPED is the one that got reset. This logger flags `status=RESET` the moment it sees a drop.

## What it logs

Every `$IntervalMin` minutes (default 10), for each configured expander:

- `scrtnycli_x64.exe -i <id> cli date` → "Current expander uptime is X days, Y hours, Z minutes, W seconds" → parsed to `uptime_sec`. Retried up to 5× — under I/O load the expander CLI succeeds only ~1 in 3.
- IOMeter / Dynamo process liveness (`iometer_alive` / `dynamo_alive`) — catches a stress test that died mid-run (false-PASS guard).
- `status`: `ok` / `fail` (CLI unreachable after retries — expander busy) / `RESET` (uptime dropped vs the last valid reading).

CSV (`uptime_log.csv`): `machine_time, device_id, chassis, uptime_sec, uptime_raw, iometer_alive, dynamo_alive, status`

It **auto-stops** after `$DurationHours` (default 96) — nothing to remember to disable.

## Requirements

- Broadcom **ScrutinyCLI** for Windows (`scrtnycli_x64.exe`) — point `SCRUTINYCLI_DIR` at its `windows` folder (or edit the config lines in the script).
- Run **as Administrator** on the rig under test. PowerShell 5.1+ (built-in; no modules needed).

## Usage

```powershell
# option A: env var
$env:SCRUTINYCLI_DIR = "C:\path\to\ScrutinyCLI8\windows"
.\Expander_Uptime_Logger.ps1

# option B: edit the config lines at the top of the script, then
.\Expander_Uptime_Logger.ps1 -DurationHours 96 -IntervalMin 10
```

Log folder: `UPTIME_LOG_DIR` env var (default `C:\temp\expander_uptime_log`).
Stop early: Ctrl+C or close the window.

## Configuring the expanders

Edit the `$expanders` array — `device id → chassis label` pairs. Find your expander DeviceIds:

```powershell
scrtnycli_x64.exe --list              # DeviceId / Type (Expander) / WWID
scrtnycli_x64.exe -i <id> cli sensor  # "Current Model:" tells you which chassis
```

## Caveats (it is a loop in your session, not a service)

- Do **NOT log off** during the test — RDP-disconnect is fine (the process keeps running); closing the window or logging off stops it.
- No auto-restart after a reboot — just run it again; it appends to the same CSV and RESET detection continues across the gap.
- Occasional `fail` rows are normal under heavy I/O (expander CLI busy); the retry loop covers most gaps.

## PASS / FAIL

After the run: every expander's `uptime_sec` **monotonically increasing** (no drops, no `RESET`) AND `iometer_alive=yes` throughout = **PASS**. Any drop / `RESET` = that expander was power-reset (**FAIL**) — the log pinpoints chassis + time.

## Provenance

Designed and validated by luke1987515 (AIC/DQA); developed with the assistance of an AI agent (Hermes Agent by Nous Research; self-hosted Qwen model family — other development sessions may have used other models). Human designs and validates; AI assists.

**Verification record:** Real-hardware smoke validation 2026-12-10 on a 36-disk / 2-chassis daisy-chain JBOD rig: polling cycles PASS — both expanders read (uptime parsed correctly), CSV schema correct, IOMeter/Dynamo liveness detected, auto-stop verified, FAIL_COUNT=0. No lab IP or host-specific identifiers are embedded; the logger monitors whatever rig it is pointed at.