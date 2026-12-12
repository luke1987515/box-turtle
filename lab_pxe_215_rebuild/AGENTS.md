# AGENTS.md — lab_pxe_215_rebuild

## What this is
Build record + disaster-recovery rebuild tooling for the AIC lab PXE netboot
host (dnsmasq ProxyDHCP + TFTP iPXE + nginx HTTP payloads, 215.x lab segment).
`rebuild_pxe_host.sh` reproduces the whole server on a fresh Ubuntu from
pinned, sha256-verified artifacts. README.md (EN) / README.zh-TW.md hold the
full record: architecture, verification record, pitfalls.

## How to run
- Rebuild: `sudo bash rebuild_pxe_host.sh` on fresh Ubuntu Server 24.04/26.04
  amd64 with internet + root. Optional overrides: `PXE_IP= IFACE= PXE_NET=`.
- Verify after run: exit 0 and "ALL CHECKS PASSED" (the script self-verifies
  listeners, HTTP 200/206, TFTP fetch). Re-running is safe: existing configs
  are backed up first; all downloads are hash-pinned.
- Do NOT run this on a host that already serves other DHCP/TFTP roles without
  reviewing the backups and port preflight first.

## Invariants (never break)
- dnsmasq stays in PROXY mode (`dhcp-range=...,proxy`): it must never assign
  addresses — every proxy reply carries yiaddr=0.0.0.0 by construction.
- The lab router's main DHCP remains the only address issuer; never add a
  second assigning DHCP server on the segment.
- `/etc/dnsmasq.d/pxe.conf` is a fragment only; never edit the main
  /etc/dnsmasq.conf. `port=0` must stay (systemd-resolved owns :53).
- `dhcp-boot=tag:ipxe-ok,<menu URL>` must remain the LAST dhcp-boot line
  (self-load loop guard).
- Full dotted IPs in every URL/config; never shorthand.
- Artifact hashes are pinned; a mismatch = stop and re-verify the source, do
  not silently accept a new hash.

## Layout
- `rebuild_pxe_host.sh` — the recovery script (self-contained, no credentials)
- `README.md` / `README.zh-TW.md` — build record + verification + pitfalls
- `AGENTS.md` — this file

```yaml
provenance:
  generated_by: "Hermes Agent (Nous Research), with AI assistance"
  designed_by: "luke1987515 (AIC/DQA)"
  model: "self-hosted Qwen family (may vary by session)"
  verified: "2026-12-12 — probe suite 13/13 PASS + real-client PXE boot 1/1 PASS, FAIL_COUNT=0"
```
