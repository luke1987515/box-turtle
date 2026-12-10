# AGENTS.md — Expander Uptime Logger

## What this is

A single-file PowerShell logger that polls SAS expander **uptime** (via Broadcom ScrutinyCLI `cli date`) during long stress tests and appends to a CSV, flagging `status=RESET` when an expander's uptime drops vs its last valid reading. Built for catching power-induced expander resets that the Windows storage stack absorbs via I/O retries — in that case IOMeter error counters stay 0 and I/O data cannot attribute the event, but per-expander uptime can. Read-only w.r.t. the rig; runs as a foreground loop in the user's session (deliberately NOT a scheduled task — see invariants).

## How to run

On the rig under test (as Administrator), with ScrutinyCLI present:

- Set `SCRUTINYCLI_DIR` to the ScrutinyCLI `windows` folder (or edit the config lines) → `.\Expander_Uptime_Logger.ps1 [-DurationHours 96] [-IntervalMin 10]`
- `$expanders` maps ScrutinyCLI device id → chassis label. Discover: `scrtnycli_x64.exe --list` (DeviceIds), `scrtnycli_x64.exe -i <id> cli sensor` (`Current Model:` → chassis).
- Output: `uptime_log.csv` in `$logDir` (env `UPTIME_LOG_DIR`, default `C:\temp\expander_uptime_log`).
- Under I/O load the expander CLI succeeds only ~1 in 3 — the script retries ≤5× per interval; occasional `fail` rows are expected.

## Invariants — do NOT break

1. **CSV schema is fixed**: `machine_time, device_id, chassis, uptime_sec, uptime_raw, iometer_alive, dynamo_alive, status` — analysis and RESET detection depend on the column order. `uptime_raw` must stay comma-free (sanitized) or the CSV breaks.
2. **RESET detection compares against the last VALID (`uptime_sec >= 0`) reading for that device** — `fail` rows (-1) must never become the comparison baseline.
3. **Keep the retry loop** — without it the log is mostly `fail` under load.
4. **AUTO-STOP by wall-clock endTime is a feature.** The user prefers this single-file loop over a scheduled task (to avoid leftover tasks he might forget to disable). Do not make the loop infinite and do not convert it to a scheduled task/service without the user's explicit say-so.
5. **Uptime parsing regex** must keep matching the exact phrase "Current expander uptime is" and tolerate singular/plural units (`days?`, `hours?`, `minutes?`, `seconds?`).
6. **Read-only**: the logger may only run `cli date` queries and append the CSV — never modify disks, expander config, or system state.
7. **Session-loop caveats are documented on purpose** (log-off stops it; reboot does not auto-resume) — keep them in the README; do not "fix" silently.

## Layout

- `Expander_Uptime_Logger.ps1` — the tool (single file; ASCII, no BOM needed).
- `README.md` / `README.zh-TW.md` — user docs (EN / zh-TW).
- `AGENTS.md` — this file.

## Provenance

```yaml
generated_by: Hermes Agent (Nous Research)
designed_by: luke1987515
model: self-hosted Qwen family (backing model varies by session)
verified: 2026-12-10 real-hardware smoke (2-chassis daisy-chain JBOD rig): polling cycles PASS — both expanders read, CSV schema correct, liveness detection + auto-stop verified, FAIL_COUNT=0
```

Human designs and validates; AI assists. Not "AI-generated".