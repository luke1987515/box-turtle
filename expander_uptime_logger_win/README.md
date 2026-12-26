# Expander Uptime Logger

Polls SAS expander **uptime** during long stress tests (IOMeter/fio, often at temperature) and logs it to a CSV — so a power-induced expander **RESET** is caught even when the Windows storage stack absorbs it. Single PowerShell file, read-only, no Task Scheduler needed; auto-stops after the run length. **v2** hardens the logger against the two ways a monitoring loop silently stalls (hung CLI calls, console click-freeze) — see the v2 hardening section below.

## Why uptime (and not IOMeter error counters)

- An expander reset is usually absorbed by storage-stack retries (Event 153 "IO operation ... was retried"): I/O completes LATE instead of failing, so IOMeter's error counters stay **0** — you only see IOPS stalls / latency spikes in the I/O data.
- On a daisy-chained JBOD (HBA → chassis A → chassis B), a reset in chassis A drags chassis B's disks down too, so I/O data cannot attribute the event to a chassis.
- Per-expander **uptime** is the clean metric AND the attribution: whichever expander's uptime DROPPED is the one that got reset. This logger flags `status=RESET` the moment it sees a drop.

## What it logs

Every `$IntervalMin` minutes (default 10), for each configured expander:

- `scrtnycli_x64.exe -i <id> cli date` → "Current expander uptime is X days, Y hours, Z minutes, W seconds" → parsed to `uptime_sec`. Retried up to 5× — under I/O load the expander CLI succeeds only ~1 in 3. Each attempt runs under a hard timeout (`-CliTimeoutSec`, default 15 s) and is killed if it hangs.
- IOMeter / Dynamo process liveness (`iometer_alive` / `dynamo_alive`) — catches a stress test that died mid-run (false-PASS guard).
- `status`: `ok` / `RESET` (uptime dropped vs the last valid reading) / `timeout` (CLI didn't return within `-CliTimeoutSec`; killed, loop continues) / `unparsed:<snippet>` (CLI returned something unrecognized — snippet stored sanitized for diagnosis) / `not_found` (ScrutinyCLI exe missing). A failed read still appends its row (`uptime_sec=-1`) — the round is never lost, and `-1` rows never become the RESET baseline.
- `logger_events.log` (sidecar, same folder): `START` / `STOP` / `ERROR` markers so restarts and stalls are traceable without touching the CSV schema.

CSV (`uptime_log.csv`): `machine_time, device_id, chassis, uptime_sec, uptime_raw, iometer_alive, dynamo_alive, status`

It **auto-stops** after `$DurationHours` (default 96) — nothing to remember to disable.

## v2 hardening (2026-12-11)

The original (v1) logger stalled silently once in the field (process alive, CSV frozen for ~14 h). v2 addresses both plausible causes and adds traceability:

1. **CLI hard timeout** (`-CliTimeoutSec`, default 15): every `scrtnycli` call runs via `Process.Start` + `WaitForExit(ms)` + `Kill`. A wedged call can no longer freeze the loop; the row is logged as `timeout` and the next round proceeds.
2. **QuickEdit disabled at startup, then verified**: clicking the console window while QuickEdit mode is on blocks `Write-Host` forever (the classic silent freeze). v2 clears the bit via `SetConsoleMode` and re-reads it; startup prints `QuickEdit disabled+verified` (or a WARNING).
3. **Event sidecar** `logger_events.log`: START/STOP markers plus an error `trap` that logs and CONTINUES (never exits on transient errors) — a 96 h unattended run survives glitches.
4. **Diagnosable failures**: unparseable CLI output is stored sanitized (≤70 chars, commas → `;`) in `uptime_raw`, so bogus readings can be told apart from real resets after the fact.
5. **`-SmokeTest` switch**: exercises the QuickEdit block, one real CLI read, and the forced-timeout kill path, then exits without logging. Run it once after deploying to a new rig.

## Requirements

- Broadcom **ScrutinyCLI** for Windows (`scrtnycli_x64.exe`) — point `SCRUTINYCLI_DIR` at its `windows` folder (or edit the config lines in the script).
- Run **as Administrator** on the rig under test. PowerShell 5.1+ (built-in; no modules needed).

## Usage

```powershell
# option A: env var
$env:SCRUTINYCLI_DIR = "C:\path\to\ScrutinyCLI8\windows"
.\Expander_Uptime_Logger.ps1

# option B: edit the config lines at the top of the script, then
.\Expander_Uptime_Logger.ps1 -DurationHours 96 -IntervalMin 10 -CliTimeoutSec 15

# verify a fresh deployment (logs nothing, exits):
.\Expander_Uptime_Logger.ps1 -SmokeTest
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
- Occasional `timeout`/`unparsed` rows are normal under heavy I/O (expander CLI busy); the retry loop covers most gaps, and the round is still recorded either way.
- **Don't open `uptime_log.csv` in Excel while the logger runs** — Excel's file lock blocks appends (rows for the locked window are lost). Copy the file elsewhere if you need to peek.

## PASS / FAIL

After the run: every expander's `uptime_sec` **monotonically increasing** (no drops, no `RESET`; skip `-1` failed-read rows — they are not readings) AND `iometer_alive=yes` throughout = **PASS**. Any drop / `RESET` = that expander was power-reset (**FAIL**) — the log pinpoints chassis + time. An upward jump in `uptime_sec` between adjacent rows is a bogus CLI reading, not a reset — `uptime_raw` (and the `unparsed:` snippets) let you spot and exclude those.

## Provenance

Designed and validated by luke1987515 (AIC/DQA); developed with the assistance of an AI agent (Hermes Agent by Nous Research; self-hosted Qwen model family — other development sessions may have used other models). Human designs and validates; AI assists.

**Verification record:** Real-hardware smoke validation 2026-12-10 on a 36-disk / 2-chassis daisy-chain JBOD rig: polling cycles PASS — both expanders read (uptime parsed correctly), CSV schema correct, IOMeter/Dynamo liveness detected, auto-stop verified, FAIL_COUNT=0. v2 hardening smoke-validated on the same rig 2026-12-11: QuickEdit-disable verified, live expander CLI read OK under I/O load, forced-timeout kill OK — 3/3 PASS, FAIL_COUNT=0; in continuous field recording since 2026-12-11. No lab IP or host-specific identifiers are embedded; the logger monitors whatever rig it is pointed at.
