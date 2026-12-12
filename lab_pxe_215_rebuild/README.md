# lab_pxe_215_rebuild

Build record + disaster-recovery rebuild for the **AIC lab PXE netboot host**
(215.x lab segment): dnsmasq **ProxyDHCP** + TFTP first-stage iPXE + nginx HTTP
payloads. If the host's Ubuntu dies, reinstall Ubuntu and run the bundled
script — it reproduces the entire server from pinned, hash-verified artifacts.

> Security note: this repo contains **no credentials**. Lab LAN addressing is
> kept as placeholders/variables; actual values live in internal records.

## Provenance

Designed and validated by luke1987515 (AIC/DQA); developed with the assistance
of an AI agent (Hermes Agent by Nous Research; self-hosted Qwen-family model —
earlier development sessions may have used other models).

Verification record (2026-12-12): probe-level suite **13/13 PASS** (7 client
variants on UDP 67, 6 boot-server cases on UDP 4011, 4/4 TFTP artifact fetches,
HTTP 200/206 on every payload) + **real-client PXE boot 1/1 PASS** (UEFI server,
Intel I210: full chain ProxyDHCP → TFTP → iPXE → option-175 menu handoff →
Ubuntu netboot → 3.8 GB ISO fetched → installer live). FAIL_COUNT=0. Key
invariants intact: proxy mode never assigns addresses (yiaddr=0.0.0.0 by
construction); the lab's main DHCP was never touched.

## Architecture — two-stage ProxyDHCP (source-verified in dnsmasq 2.92)

The lab router stays the **only IP address issuer**. The PXE host only adds
boot information; every proxy reply carries `yiaddr=0.0.0.0` (the dnsmasq
proxy path zeroes it unconditionally — it cannot assign an IP by code).

- **Stage 1 — UDP 67**: BIOS PXE (option 93 arch < 6) → opt43 menu (server IP
  + prompt). UEFI PXE (arch ≥ 6) → **no** opt43; instead `siaddr` = PXE host
  (dnsmasq's intentional `redirect4011` branch).
- **Stage 2 — UDP 4011 (PXE_PORT)**: firmware sends a Boot Server Request
  (DHCPREQUEST with opt60 `PXEClient` + opt93 + ciaddr, or BIS form
  opt43/sub71) → host returns the **boot FILE**: UEFI → `snponly.efi`
  (`pxe_uefi_workaround`), BIOS/BIS → `undionly.kpxe`. One-time IPMI/Redfish
  boot overrides are consumed by the firmware automatically.
- **Stage 3 — iPXE 2nd request**: real iPXE carries option-175 feature
  sub-options (19/20/39/33/24/17/36) → `dhcp-match` + `tag-if` set `ipxe-ok`
  → stage-1 `pxe-service` entries (guarded `tag:!ipxe-ok`) are excluded →
  `dhcp-boot=tag:ipxe-ok,<menu URL>` (must stay the LAST dhcp-boot line —
  this ordering is the self-load loop guard) → iPXE fetches the menu over
  HTTP → menu items load kernels/initrd/ISO over HTTP → boot.
- Non-PXE clients get **no reply** from the PXE host (coexistence proven with
  the main DHCP issuing real leases in parallel).

## Pinned artifacts (sha256)

| Artifact | Version | Source | sha256 |
|---|---|---|---|
| ipxe.efi | 2.0.0+ (g53685) | boot.ipxe.org/x86_64-efi/ | `8d7b9d358b7ca4327d11cac197b9e5e21d65163947fefe6965c33370b86ad7b9` |
| undionly.kpxe | 2.0.0+ (g53685) | boot.ipxe.org/x86_64-pcbios/ | `3cbebdef1abb6f6d844a9f348e4e2c041108404962341005ebe678dd2c93b50c` |
| snponly.efi | 2.0.0+ (g53685) | boot.ipxe.org/x86_64-efi/ | `cde5e8105411c008eb2833c51cd43caaa689399976378204c667ce05eaafaf7c` |
| snponlyx32.efi | 2.0.0+ (g53685) | boot.ipxe.org/i386-efi/snponly.efi | `734c121f5aabde781e84b9715baceeaac964ecdd27eb0d02aedc76a78d8c4d00` |
| mt86p_910_x86_64 | 9.10 | memtest.org binaries.zip | `5b473f70b4751aedbe73b4315d2f7b5034e32fd595ae21d61667e48e70a48dfe` |
| mt86p_910_x86_64_unsigned | 9.10 | " | `e976c0a3fdd30742eefabaf1355bcf72acf431eaefbb3f9c204b08d4fafe8e32` |
| mt86p_910_i586 | 9.10 | " | `ceb96bb43367159e7afa6af93e3ebe6085641cb87abc2ab7d5d7da9cee6298dd` |
| (binaries.zip) | 9.10 | memtest.org/download/v9.10/ | `a82fbb992639190fa489bf20b2aff79193616fa5ac4637efdc293f7d759f2a93` |
| ubuntu-24.04.5-live-server-amd64.iso | 24.04.5 | releases.ubuntu.com/noble/ | `97f3d7ffb032c3eb3b23d2c8be9cc76e60c2c1f2c0146ba5ba9fe01cafae0fd8` |
| casper/vmlinuz, casper/initrd | extracted from ISO | — | `0066409132868538bc0c9076f60131025775d5bbd8617df074d059f91b584918` / `62b1e77d0ff5ddeb292a712119eda81981a11a75b657a84ee569be35a51865ac` |

Packages: dnsmasq 2.92, nginx 1.28.3 (Ubuntu repos). iPXE 2.0 folded Intel NICs
into the unified `intel` driver — I210 (8086:1533) is covered (boot.ipxe.org
`niclist.txt` is authoritative; grepping binaries for `e1000` is the wrong check).

## Server layout

```
/srv/tftp/            ipxe.efi, undionly.kpxe, snponly.efi, snponlyx32.efi
/srv/http/pxe/        menu.ipxe            (iPXE menu script)
/srv/http/memtest/    mt86p_910_{x86_64,x86_64_unsigned,i586}
/srv/http/ubuntu/     <ISO> + casper/{vmlinuz,initrd}
/etc/dnsmasq.d/pxe.conf   fragment only (main config untouched)
/etc/nginx/sites-available/default   root /srv/http + autoindex
```

## Rebuild (disaster recovery)

```bash
# on a fresh Ubuntu Server 24.04/26.04 (amd64), with internet + root:
sudo bash rebuild_pxe_host.sh
# optional overrides:
sudo PXE_IP=<addr> IFACE=<nic> PXE_NET=<net> bash rebuild_pxe_host.sh
```

The script: preflights (root, OS, ≥8 GiB free, ports 69/80 free, internet,
auto-detects IFACE/PXE_IP) → installs packages → downloads and **sha256-verifies**
all pinned artifacts → extracts casper kernel/initrd from the ISO → writes
menu.ipxe + the dnsmasq fragment + the nginx site (backs up any existing
config) → enables/restarts services → runs an 8-point verification (listeners,
HTTP 200/206, TFTP fetch). Exit code 0 = ALL CHECKS PASSED.

Menu kernel line (Ubuntu netboot, zero internet dependency at boot time):
`kernel http://<PXE_IP>/ubuntu/casper/vmlinuz ip=dhcp url=http://<PXE_IP>/ubuntu/<ISO> root=/dev/ram0 ramdisk_size=1500000 cloud-config-url=/dev/null`
— `url=` points at the local ISO copy; client RAM must cover the whole ISO
(tmpfs); the menu auto-selects Ubuntu after a 20 s timeout (unattended).

## Configuration reference

`/etc/dnsmasq.d/pxe.conf` (v4 pattern — embedded identically in the script,
placeholders `__IFACE__`/`__PXE_IP__`/`__PXE_NET__` substituted at rebuild):

- `port=0` — mandatory: systemd-resolved owns :53; without it dnsmasq fail-starts.
- `dhcp-range=<net>,proxy` — proxy mode; `pxe-service` lines are **required**
  (proxy replies are built around option 43; boot files ride UDP 4011).
- Numeric CSA = raw option-93 value: 0→undionly.kpxe, 6→snponlyx32.efi,
  7/9→snponly.efi. dnsmasq keyword labels are misleading (`x86-64_EFI=7`,
  `BC_EFI=9` — swapped vs PXE-spec naming); use numeric. Cover both 7 and 9 —
  real UEFI x64 firmware sends either.
- `tag:!ipxe-ok` on stage-1 services + option-175 feature-detect `dhcp-match`
  lines + `tag-if` → `ipxe-ok`; `dhcp-boot=tag:ipxe-ok,<menu URL>` LAST = loop guard.
- `pxe-prompt="PXE boot",0` — timeout 0 = unattended auto-select.
- `interface=<nic>` + `dhcp-no-override` + `log-dhcp` + `log-debug`.
- Any `pxe-service`/`pxe-prompt` sets `enable_pxe` → dnsmasq binds **UDP 4011** too.

## Field notes / pitfalls (hard-won, 2026-12-12)

- **DHCP magic cookie**: probes must use `63:82:53:63` (99.130.83.99) at offset
  236. A digit-swapped cookie makes servers drop packets **silently** — zero
  responses, zero log lines. Verify the cookie before blaming the server.
- **BOOTP header = 240 bytes** (op/htype/hlen/hops/xid/secs/flags/ciaddr/
  yiaddr/saddr/**giaddr**/chaddr[16]/sname[64]/file[128]/cookie[4]); options
  start at 240. A missing giaddr field shifts everything.
- **`ipmitool chassis bootdev pxe` defaults to a LEGACY flag** — a UEFI box with
  CSM off consumes the flag but never attempts PXE (silent disk fallback).
  Use `options=efiboot`; verify with `chassis bootparam get 5` ("BIOS EFI boot"
  + Force PXE + one-time). One-time overrides auto-consume → zero residue.
- **Redfish Boot override is read-only** on this AMI MegaRAC (PATCH → 400 for
  BootSourceOverrideEnabled/Target; empty BootOptions; 428 without If-Match;
  503 while the host is POSTing). Use ipmitool.
- **Always write full dotted IPs** in URLs/configs — bare trailing-segment
  shorthand resolves to a different host (the bare tail gets mis-parsed as zero-padded octets).
- **Real-client DHCP identity changes across boot stages**: the iPXE stage keeps
  the OS lease; the Ubuntu kernel's `ip=dhcp` re-DHCP may get a different lease
  and hostname (`ubuntu-server`). Source IPs changing mid-chain is normal.
- **subiquity netboot fetches the ISO with a single full GET** (wget UA, HTTP
  200, ~4 GB continuous) — not range requests.
- iPXE probes `autoexec.ipxe` via TFTP after loading (absent → continues; normal).
  A transient TFTP "error 8 User aborted" during iPXE blocksize negotiation is
  followed by a successful retry — not a failure.
- Memtest86+ ≥ v9: binaries.zip ships `mt86p_910_<arch>` names; `mt86p_910_x86_64`
  is a **hybrid bzImage** (legacy + 64-bit EFI handoff) → one `kernel` line
  boots it on BIOS and UEFI; never `chain` a bzImage.
- dnsmasq logging: default → syslog; foreground debugging needs
  `--log-facility=-`. `journalctl` without `-u` shows non-systemd instances.
- For silent-drop debugging: `strace -f -e trace=recvmsg,sendto -p <pid>` —
  recvmsg proves arrival, missing sendto proves an internal drop.

## Roadmap (next, not in this repo yet)

1. Linux autoinstall seed for the Ubuntu menu entry (unattended installs).
2. Windows deployment (wimboot/sanboot; WinPE needs NIC drivers injected).
3. Custom test initramfs.

## License

CC0 1.0 Universal — same as the box-turtle repository root `LICENSE`.
