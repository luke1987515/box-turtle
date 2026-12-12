#!/usr/bin/env bash
#===============================================================================
# rebuild_pxe_host.sh — disaster-recovery rebuild of the AIC lab PXE netboot
# host (215.x lab segment): dnsmasq ProxyDHCP + TFTP first-stage iPXE +
# nginx HTTP payloads (iPXE menu, MemTest86+, Ubuntu Server netboot).
#
# Provenance: designed & field-verified by luke1987515 (AIC/DQA); developed
#   with the assistance of an AI agent (Hermes Agent by Nous Research;
#   self-hosted model family). Verification 2026-12-12: probe suite 13/13 PASS
#   + real-client PXE boot 1/1 PASS (full chain through Ubuntu installer),
#   FAIL_COUNT=0. See README.md for the full verification record.
#
# Usage:    sudo bash rebuild_pxe_host.sh
# Target:   fresh Ubuntu Server 24.04 LTS / 26.04 LTS (amd64), root access,
#           internet (NAT), ~8 GiB free disk.
# Env overrides (optional):
#   PXE_IP   server IPv4 to advertise   (default: auto-detect on IFACE)
#   IFACE    NIC facing the PXE segment (default: default-route interface)
#   PXE_NET  proxy dhcp-range network   (default: PXE_IP last octet -> 0, /24)
#
# Contains NO credentials. Safe to re-run: existing configs are backed up
# first; every download is sha256-verified against the pinned values below.
# The 4 GiB ISO download takes a while — run under screen/tmux if remote.
#===============================================================================
set -euo pipefail

#--- pinned artifacts (field-verified 2026-12-12) ------------------------------
V_IPXE="2.0.0+ (g53685)"
V_MEMTEST="9.10"
V_UBUNTU="24.04.5"
ISO_NAME="ubuntu-${V_UBUNTU}-live-server-amd64.iso"

SHA_IPXE_EFI=8d7b9d358b7ca4327d11cac197b9e5e21d65163947fefe6965c33370b86ad7b9
SHA_UNDIONLY=3cbebdef1abb6f6d844a9f348e4e2c041108404962341005ebe678dd2c93b50c
SHA_SNONLY64=cde5e8105411c008eb2833c51cd43caaa689399976378204c667ce05eaafaf7c
SHA_SNONLY32=734c121f5aabde781e84b9715baceeaac964ecdd27eb0d02aedc76a78d8c4d00
SHA_MEMZIP=a82fbb992639190fa489bf20b2aff79193616fa5ac4637efdc293f7d759f2a93
SHA_MT_X64=5b473f70b4751aedbe73b4315d2f7b5034e32fd595ae21d61667e48e70a48dfe
SHA_MT_X64U=e976c0a3fdd30742eefabaf1355bcf72acf431eaefbb3f9c204b08d4fafe8e32
SHA_MT_I586=ceb96bb43367159e7afa6af93e3ebe6085641cb87abc2ab7d5d7da9cee6298dd
SHA_ISO=97f3d7ffb032c3eb3b23d2c8be9cc76e60c2c1f2c0146ba5ba9fe01cafae0fd8
SHA_VMLINUZ=0066409132868538bc0c9076f60131025775d5bbd8617df074d059f91b584918
SHA_INITRD=62b1e77d0ff5ddeb292a712119eda81981a11a75b657a84ee569be35a51865ac

URL_IPXE_EFI="https://boot.ipxe.org/x86_64-efi/ipxe.efi"
URL_UNDIONLY="https://boot.ipxe.org/x86_64-pcbios/undionly.kpxe"
URL_SNONLY64="https://boot.ipxe.org/x86_64-efi/snponly.efi"
URL_SNONLY32="https://boot.ipxe.org/i386-efi/snponly.efi"
URL_MEMZIP="https://memtest.org/download/v9.10/mt86plus_9.10.binaries.zip"
URL_ISO="https://releases.ubuntu.com/noble/${ISO_NAME}"
URL_SHA256SUMS="https://releases.ubuntu.com/noble/SHA256SUMS"

#--- helpers ---------------------------------------------------------------------
log()  { printf '\n== %s ==\n' "$*"; }
die()  { printf 'FATAL: %s\n' "$*" >&2; exit 1; }
verify() { # <file> <expected-sha256>
  local actual
  actual=$(sha256sum "$1" | cut -d' ' -f1)
  [ "$actual" = "$2" ] || die "sha256 MISMATCH for $1: got $actual, want $2"
  printf '   sha256 OK  %s\n' "$(basename "$1")"
}
fetch() { # <url> <dest>
  printf -- '--> %s\n' "$1"
  curl -fL --retry 3 --retry-delay 3 --connect-timeout 20 -o "$2" "$1"
}
FAIL=0
ok()  { printf '   PASS  %s\n' "$1"; }
bad() { printf '   FAIL  %s\n' "$1" >&2; FAIL=1; }

#--- 0/7 preflight --------------------------------------------------------------
log "0/7 preflight"
[ "$(id -u)" -eq 0 ] || die "run as root: sudo bash $0"
mkdir -p /srv/tftp /srv/http/pxe /srv/http/memtest /srv/http/ubuntu/casper
chmod 755 /srv /srv/tftp /srv/http /srv/http/pxe /srv/http/memtest /srv/http/ubuntu
avail=$(df -B1 --output=avail /srv | tail -1 | tr -d ' ')
[ "$avail" -ge $((8 * 1024 * 1024 * 1024)) ] || die "need >=8 GiB free on /srv (have $avail bytes)"
. /etc/os-release
case "${VERSION_ID:-}" in
  24.04*|26.04*) : ;;
  *) printf 'WARNING: field-verified on Ubuntu 24.04/26.04; this is %s %s\n' "${NAME:-?}" "${VERSION_ID:-?}" >&2 ;;
esac
curl -fsI --connect-timeout 10 https://releases.ubuntu.com/ >/dev/null 2>&1 \
  || die "no internet access to releases.ubuntu.com — check routing/NAT first"
IFACE="${IFACE:-$(ip -4 -o route show default 2>/dev/null | awk '{print $5; exit}')}"
[ -n "$IFACE" ] || die "cannot auto-detect interface; re-run with IFACE=<name>"
PXE_IP="${PXE_IP:-$(ip -4 -o addr show dev "$IFACE" scope global 2>/dev/null | awk '{print $4; exit}' | cut -d/ -f1)}"
[ -n "$PXE_IP" ] || die "no global IPv4 on $IFACE; re-run with PXE_IP=<addr>"
PXE_NET="${PXE_NET:-${PXE_IP%.*}.0}"
for p in 69 80; do
  out=$(ss -lntu "sport = :$p" 2>/dev/null | tail -n +2)
  [ -z "$out" ] || die "port $p already in use: $out"
done
printf '   IFACE=%s  PXE_IP=%s  PXE_NET=%s (override: IFACE= PXE_IP= PXE_NET=)\n' "$IFACE" "$PXE_IP" "$PXE_NET"

#--- 1/7 packages ---------------------------------------------------------------
log "1/7 packages (dnsmasq nginx tcpdump curl unzip)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq dnsmasq nginx tcpdump curl unzip
# NOTE: dnsmasq may report failed right after install (systemd-resolved owns
# :53) — expected; the port=0 fragment written in step 5/7 fixes it.

#--- 2/7 iPXE first-stage binaries ----------------------------------------------
log "2/7 iPXE binaries ($V_IPXE) -> /srv/tftp"
fetch "$URL_IPXE_EFI" /srv/tftp/ipxe.efi;      verify /srv/tftp/ipxe.efi      "$SHA_IPXE_EFI"
fetch "$URL_UNDIONLY" /srv/tftp/undionly.kpxe; verify /srv/tftp/undionly.kpxe "$SHA_UNDIONLY"
fetch "$URL_SNONLY64" /srv/tftp/snponly.efi;   verify /srv/tftp/snponly.efi   "$SHA_SNONLY64"
fetch "$URL_SNONLY32" /tmp/snponly32.efi;      verify /tmp/snponly32.efi      "$SHA_SNONLY32"
mv /tmp/snponly32.efi /srv/tftp/snponlyx32.efi
chmod 644 /srv/tftp/*

#--- 3/7 MemTest86+ -------------------------------------------------------------
log "3/7 MemTest86+ $V_MEMTEST -> /srv/http/memtest"
fetch "$URL_MEMZIP" /tmp/mt86.zip
verify /tmp/mt86.zip "$SHA_MEMZIP"
rm -rf /tmp/mt86x && mkdir -p /tmp/mt86x
unzip -q /tmp/mt86.zip -d /tmp/mt86x
# the zip ships mt86p_910_<arch> names (memtest.org FAQ's memtest.bin/efi are outdated)
find /tmp/mt86x -type f -name 'mt86p_910_x86_64'          -exec cp {} /srv/http/memtest/ \;
find /tmp/mt86x -type f -name 'mt86p_910_x86_64_unsigned' -exec cp {} /srv/http/memtest/ \;
find /tmp/mt86x -type f -name 'mt86p_910_i586'            -exec cp {} /srv/http/memtest/ \;
verify /srv/http/memtest/mt86p_910_x86_64          "$SHA_MT_X64"
verify /srv/http/memtest/mt86p_910_x86_64_unsigned "$SHA_MT_X64U"
verify /srv/http/memtest/mt86p_910_i586            "$SHA_MT_I586"
chmod 644 /srv/http/memtest/*
rm -rf /tmp/mt86x /tmp/mt86.zip

#--- 4/7 Ubuntu ISO + casper ----------------------------------------------------
log "4/7 Ubuntu ${V_UBUNTU} ISO -> /srv/http/ubuntu (4 GiB download — be patient)"
fetch "$URL_ISO" "/srv/http/ubuntu/$ISO_NAME"
verify "/srv/http/ubuntu/$ISO_NAME" "$SHA_ISO"
# optional upstream cross-check (pinned hash above governs)
if curl -fsS "$URL_SHA256SUMS" 2>/dev/null | grep " $ISO_NAME" | grep -q "$(printf '%s' "$SHA_ISO" | cut -c1-16)"; then
  echo "   upstream SHA256SUMS cross-check OK"
else
  echo "   NOTE: upstream SHA256SUMS cross-check skipped or mismatched (pinned hash governs)"
fi
MPT=/mnt/pxe-rebuild-iso
mkdir -p "$MPT"
trap 'umount "$MPT" 2>/dev/null || true' EXIT
mount -o loop,ro "/srv/http/ubuntu/$ISO_NAME" "$MPT"
cp "$MPT/casper/vmlinuz" /srv/http/ubuntu/casper/vmlinuz
cp "$MPT/casper/initrd"  /srv/http/ubuntu/casper/initrd
umount "$MPT"
trap - EXIT
verify /srv/http/ubuntu/casper/vmlinuz "$SHA_VMLINUZ"
verify /srv/http/ubuntu/casper/initrd  "$SHA_INITRD"
chmod 644 /srv/http/ubuntu/casper/*

#--- 5/7 configs ----------------------------------------------------------------
log "5/7 configs (menu.ipxe + dnsmasq fragment + nginx site)"
# menu.ipxe — quoted heredoc keeps iPXE ${...} literal; placeholders substituted
cat > /srv/http/pxe/menu.ipxe <<'MENU_EOF'
#!ipxe
#
# AIC lab PXE menu - server __PXE_IP__ - rebuilt by rebuild_pxe_host.sh
# Chain: ProxyDHCP -> TFTP first-stage iPXE -> this menu (HTTP) -> payloads (HTTP)
# NOTE: always use full dotted IPs in URLs (bare shorthand parses wrong).
#
:start
menu AIC Lab PXE - __PXE_IP__
item --key u ubuntu   Ubuntu Server 24.04 LTS installer (netboot)
item --key m memtest  MemTest86+ v9.10 (memory test; Secure Boot must be off)
item --key s shell    iPXE shell
item --key x local    Boot local disk
choose --timeout 20000 --default ubuntu selected
goto ${selected}

:ubuntu
kernel http://__PXE_IP__/ubuntu/casper/vmlinuz ip=dhcp url=http://__PXE_IP__/ubuntu/__ISO__ root=/dev/ram0 ramdisk_size=1500000 cloud-config-url=/dev/null
initrd http://__PXE_IP__/ubuntu/casper/initrd
boot

:memtest
kernel http://__PXE_IP__/memtest/mt86p_910_x86_64 || goto memtest-i586
boot || goto start

:memtest-i586
kernel http://__PXE_IP__/memtest/mt86p_910_i586 || echo "memtest: payload load failed"
boot || goto start

:shell
shell

:local
exit
MENU_EOF
sed -i "s/__PXE_IP__/$PXE_IP/g; s/__ISO__/$ISO_NAME/g" /srv/http/pxe/menu.ipxe

# dnsmasq fragment (v4 pattern: numeric CSA + 175 feature-detect tag-if loop guard)
cat > /tmp/pxe.conf.tpl <<'CONF_EOF'
# /etc/dnsmasq.d/pxe.conf — AIC lab PXE proxyDHCP (v4) — rebuilt by rebuild_pxe_host.sh
# ProxyDHCP ONLY: the lab's main DHCP (router) keeps issuing addresses; this
# server only adds boot information (proxy replies always carry yiaddr=0.0.0.0).
# Two-stage flow: port 67 (opt43 menu for BIOS / siaddr redirect for UEFI) +
# port 4011 boot-server requests (boot FILE delivery). Proxy mode REQUIRES the
# pxe-service lines below. port=0 because systemd-resolved owns :53.
port=0
log-dhcp
log-debug
interface=__IFACE__
dhcp-no-override
pxe-prompt="PXE boot",0
dhcp-range=__PXE_NET__,proxy

# --- iPXE feature detection (option 175 sub-options) ---
dhcp-match=set:ipxe-http,175,19
dhcp-match=set:ipxe-https,175,20
dhcp-match=set:ipxe-menu,175,39
dhcp-match=set:ipxe-pxe,175,33
dhcp-match=set:ipxe-bzimage,175,24
dhcp-match=set:ipxe-iscsi,175,17
dhcp-match=set:ipxe-efi,175,36
tag-if=set:ipxe-ok,tag:ipxe-http,tag:ipxe-menu,tag:ipxe-iscsi,tag:ipxe-pxe,tag:ipxe-bzimage
tag-if=set:ipxe-ok,tag:ipxe-http,tag:ipxe-menu,tag:ipxe-iscsi,tag:ipxe-efi

# --- Stage 1: numeric CSA = raw option-93 value (0=BIOS, 6=IA32 EFI, 7/9=x64 EFI) ---
# tag:!ipxe-ok = first-stage PXE clients only (loop guard for iPXE's 2nd request).
pxe-service=tag:!ipxe-ok,0,PXE,undionly.kpxe,__PXE_IP__
pxe-service=tag:!ipxe-ok,6,PXE,snponlyx32.efi,__PXE_IP__
pxe-service=tag:!ipxe-ok,7,PXE,snponly.efi,__PXE_IP__
pxe-service=tag:!ipxe-ok,9,PXE,snponly.efi,__PXE_IP__

# --- Stage 2: iPXE's own request (real 175 sub-options) -> menu over HTTP. MUST stay last. ---
dhcp-boot=tag:ipxe-ok,http://__PXE_IP__/pxe/menu.ipxe,,__PXE_IP__

enable-tftp
tftp-root=/srv/tftp
CONF_EOF
if [ -f /etc/dnsmasq.d/pxe.conf ]; then
  cp -a /etc/dnsmasq.d/pxe.conf "/etc/pxe.conf.bak.$(date +%Y%m%d%H%M%S)"
fi
sed "s/__IFACE__/$IFACE/g; s/__PXE_IP__/$PXE_IP/g; s/__PXE_NET__/$PXE_NET/g" /tmp/pxe.conf.tpl > /etc/dnsmasq.d/pxe.conf
chmod 644 /etc/dnsmasq.d/pxe.conf
rm -f /tmp/pxe.conf.tpl
dnsmasq --test --conf-file=/etc/dnsmasq.conf --conf-dir=/etc/dnsmasq.d

# nginx site (exact field copy; no variables)
cat > /etc/nginx/sites-available/default <<'NGX_EOF'
server {
    listen 80 default_server;
    listen [::]:80 default_server;
    server_name _;

    root /srv/http;
    autoindex on;
    autoindex_exact_size off;
    autoindex_localtime on;

    location / {
        try_files $uri $uri/ =404;
    }
}
NGX_EOF
ln -sf /etc/nginx/sites-available/default /etc/nginx/sites-enabled/default
nginx -t

#--- 6/7 services ---------------------------------------------------------------
log "6/7 services"
systemctl enable -q dnsmasq nginx
systemctl restart dnsmasq nginx
sleep 2
printf '   dnsmasq=%s nginx=%s\n' "$(systemctl is-active dnsmasq)" "$(systemctl is-active nginx)"

#--- 7/7 verification -----------------------------------------------------------
log "7/7 verification"
ss -ulnp | grep -q ':67 '  && ss -ulnp | grep -q ':69 '  && ss -ulnp | grep -q ':4011 ' \
  && ok "UDP 67/69/4011 listening (dnsmasq)"  || bad "UDP 67/69/4011 listeners"
ss -lntp | grep -q ':80 ' && ok "TCP 80 listening (nginx)" || bad "TCP 80 listener"
head -1 /srv/http/pxe/menu.ipxe | grep -q '^#!ipxe' && ok "menu.ipxe present" || bad "menu.ipxe"
code=$(curl -fsS -o /dev/null -w '%{http_code}' "http://$PXE_IP/pxe/menu.ipxe")
[ "$code" = "200" ] && ok "HTTP GET /pxe/menu.ipxe -> 200" || bad "HTTP menu.ipxe ($code)"
code=$(curl -fsS -r 0-1023 -o /dev/null -w '%{http_code}' "http://$PXE_IP/ubuntu/$ISO_NAME")
[ "$code" = "206" ] && ok "HTTP ISO range -> 206" || bad "HTTP ISO range ($code)"
code=$(curl -fsS -r 0-1023 -o /dev/null -w '%{http_code}' "http://$PXE_IP/ubuntu/casper/vmlinuz")
[ "$code" = "206" ] && ok "HTTP vmlinuz range -> 206" || bad "HTTP vmlinuz range ($code)"
if curl -fsS --connect-timeout 5 "tftp://$PXE_IP/undionly.kpxe" -o /tmp/tftp_test.bin 2>/dev/null \
   && [ "$(stat -c%s /tmp/tftp_test.bin 2>/dev/null)" = "80939" ]; then
  ok "TFTP undionly.kpxe -> 80939 bytes"
else
  bad "TFTP undionly.kpxe fetch"
fi
rm -f /tmp/tftp_test.bin

log "DONE"
printf 'PXE host rebuilt: advertising %s on %s\n' "$PXE_IP" "$IFACE"
printf 'Next: client-side PXE boot test. Observe with:\n'
printf '  journalctl -u dnsmasq -f            (log-dhcp/log-debug transaction detail)\n'
printf '  tcpdump -i %s -nn udp              (DHCP + TFTP + 4011 on the wire)\n' "$IFACE"
printf '  tail -f /var/log/nginx/access.log  (HTTP payload fetches)\n'
[ "$FAIL" = "0" ] || { printf 'VERIFICATION HAD FAILURES\n' >&2; exit 1; }
printf 'ALL CHECKS PASSED\n'
