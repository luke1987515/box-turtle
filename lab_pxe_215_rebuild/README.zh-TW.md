# lab_pxe_215_rebuild（繁體中文）

AIC 實驗室 **PXE 網路開機主機**（215.x 實驗室網段）的建置記錄＋災難重建工具：
dnsmasq **ProxyDHCP** ＋ TFTP 第一階段 iPXE ＋ nginx HTTP 載荷。如果這臺 Ubuntu
損壞，重灌後直接執行附帶腳本——它從固定版本、雜湊驗證的來源重現整臺伺服器。

> 安全聲明：本倉庫**不含任何憑證**。實驗室區域網路定址一律以佔位符/變數表示；
> 實際數值保存在內部記錄。

## 來源披露（Provenance）

由 luke1987515（AIC/DQA）設計與驗證；AI 代理協助開發（Nous Research 的
Hermes Agent；自主架設的 Qwen 家族模型——早期開發階段可能使用其他模型）。

驗證記錄（2026-12-12）：探針等級測試 **13/13 通過**（UDP 67 七種客戶端變體、
UDP 4011 六種開機伺服器請求案例、4/4 TFTP 檔案抓取、所有 HTTP 載荷 200/206）
＋ **實機 PXE 開機 1/1 通過**（UEFI 伺服器、Intel I210：完整鏈路
ProxyDHCP → TFTP → iPXE → option 175 選單交接 → Ubuntu 網路開機 → 3.8 GB ISO
下載完成 → installer 運行）。FAIL_COUNT=0。關鍵不變量 intact：proxy 模式永遠
不分配位址（yiaddr=0.0.0.0，由程式構造保證）；實驗室主 DHCP 全程未碰。

## 架構——兩階段 ProxyDHCP（已對照 dnsmasq 2.92 原始碼驗證）

實驗室路由器持續是**唯一的位址核發者**。PXE 主機只附加開機資訊；每個 proxy
回應都帶 `yiaddr=0.0.0.0`（dnsmasq proxy 路徑無條件歸零——程式碼上就不可能
分配 IP）。

- **階段 1——UDP 67**：BIOS PXE（option 93 arch < 6）→ opt43 選單（伺服器 IP
  ＋ prompt）。UEFI PXE（arch ≥ 6）→ **不帶** opt43；改為 `siaddr`＝PXE 主機
  （dnsmasq 刻意的 `redirect4011` 分支）。
- **階段 2——UDP 4011（PXE_PORT）**：韌體發出 Boot Server Request（DHCPREQUEST
  帶 opt60 `PXEClient`＋opt93＋ciaddr，或 BIS 形式 opt43/sub71）→ 主機回傳
  **開機檔案**：UEFI → `snponly.efi`（`pxe_uefi_workaround`）、BIOS/BIS →
  `undionly.kpxe`。一次性 IPMI/Redfish 開機 override 由韌體自動消費。
- **階段 3——iPXE 第二次請求**：真正的 iPXE 帶 option 175 特性子選項
  （19/20/39/33/24/17/36）→ `dhcp-match`＋`tag-if` 標記 `ipxe-ok` → 階段 1 的
  `pxe-service`（有 `tag:!ipxe-ok` 護衛）被排除 → `dhcp-boot=tag:ipxe-ok,<選單
  URL>`（必須是最後一行 dhcp-boot——這個順序就是自我載入迴路的護欄）→ iPXE
  經 HTTP 抓取選單 → 選單項經 HTTP 載入 kernel/initrd/ISO → 開機。
- 非 PXE 客戶端完全不會收到 PXE 主機的回應（與主 DHCP 並存已實證：主 DHCP
  同時核發真實租約）。

## 固定組件（sha256）

| 組件 | 版本 | 來源 | sha256 |
|---|---|---|---|
| ipxe.efi | 2.0.0+ (g53685) | boot.ipxe.org/x86_64-efi/ | `8d7b9d358b7ca4327d11cac197b9e5e21d65163947fefe6965c33370b86ad7b9` |
| undionly.kpxe | 2.0.0+ (g53685) | boot.ipxe.org/x86_64-pcbios/ | `3cbebdef1abb6f6d844a9f348e4e2c041108404962341005ebe678dd2c93b50c` |
| snponly.efi | 2.0.0+ (g53685) | boot.ipxe.org/x86_64-efi/ | `cde5e8105411c008eb2833c51cd43caaa689399976378204c667ce05eaafaf7c` |
| snponlyx32.efi | 2.0.0+ (g53685) | boot.ipxe.org/i386-efi/snponly.efi | `734c121f5aabde781e84b9715baceeaac964ecdd27eb0d02aedc76a78d8c4d00` |
| mt86p_910_x86_64 | 9.10 | memtest.org binaries.zip | `5b473f70b4751aedbe73b4315d2f7b5034e32fd595ae21d61667e48e70a48dfe` |
| mt86p_910_x86_64_unsigned | 9.10 | 同上 | `e976c0a3fdd30742eefabaf1355bcf72acf431eaefbb3f9c204b08d4fafe8e32` |
| mt86p_910_i586 | 9.10 | 同上 | `ceb96bb43367159e7afa6af93e3ebe6085641cb87abc2ab7d5d7da9cee6298dd` |
| （binaries.zip） | 9.10 | memtest.org/download/v9.10/ | `a82fbb992639190fa489bf20b2aff79193616fa5ac4637efdc293f7d759f2a93` |
| ubuntu-24.04.5-live-server-amd64.iso | 24.04.5 | releases.ubuntu.com/noble/ | `97f3d7ffb032c3eb3b23d2c8be9cc76e60c2c1f2c0146ba5ba9fe01cafae0fd8` |
| casper/vmlinuz、casper/initrd | 自 ISO 抽取 | — | `0066409132868538bc0c9076f60131025775d5bbd8617df074d059f91b584918` / `62b1e77d0ff5ddeb292a712119eda81981a11a75b657a84ee569be35a51865ac` |

套件：dnsmasq 2.92、nginx 1.28.3（Ubuntu 套件庫）。iPXE 2.0 已將 Intel 網卡
整併進統一 `intel` 驅動——I210（8086:1533）涵蓋（boot.ipxe.org `niclist.txt`
為權威；用 `e1000` 字串去 grep 二進位檔是錯誤的檢查方式）。

## 伺服器佈局

```
/srv/tftp/            ipxe.efi、undionly.kpxe、snponly.efi、snponlyx32.efi
/srv/http/pxe/        menu.ipxe            （iPXE 選單腳本）
/srv/http/memtest/    mt86p_910_{x86_64,x86_64_unsigned,i586}
/srv/http/ubuntu/     ISO ＋ casper/{vmlinuz,initrd}
/etc/dnsmasq.d/pxe.conf   僅片段（主設定檔不動）
/etc/nginx/sites-available/default   root /srv/http ＋ autoindex
```

## 重建（災難恢復）

```bash
# 在全新 Ubuntu Server 24.04/26.04（amd64）、有網路、root 之上：
sudo bash rebuild_pxe_host.sh
# 可選覆寫：
sudo PXE_IP=<位址> IFACE=<網卡> PXE_NET=<網段> bash rebuild_pxe_host.sh
```

腳本流程：前置檢查（root、OS、≥8 GiB 空間、69/80 連接埠空閒、網路連線、
自動偵測 IFACE/PXE_IP）→ 安裝套件 → 下載並**雜湊驗證**所有固定組件 → 自 ISO
抽取 casper kernel/initrd → 寫入 menu.ipxe＋dnsmasq 片段＋nginx 站臺（既有設定
先備份）→ 啟用並重啟服務 → 執行八項驗證（監聽、HTTP 200/206、TFTP 抓取）。
結束代碼 0＝全部檢查通過。

選單 kernel 行（Ubuntu 網路開機，開機時零網際網路依賴）：
`kernel http://<PXE_IP>/ubuntu/casper/vmlinuz ip=dhcp url=http://<PXE_IP>/ubuntu/<ISO> root=/dev/ram0 ramdisk_size=1500000 cloud-config-url=/dev/null`
——`url=` 指向本地 ISO 副本；客戶端 RAM 需能覆蓋整部 ISO（tmpfs）；選單 20 秒
倒數後自動選 Ubuntu（無人值守）。

## 設定參考

`/etc/dnsmasq.d/pxe.conf`（v4 型式——與腳本內嵌版本完全相同，佔位符
`__IFACE__`/`__PXE_IP__`/`__PXE_NET__` 於重建時代入）：

- `port=0` 必需要：systemd-resolved 佔 :53；沒有它 dnsmasq 會啟動失敗。
- `dhcp-range=<網段>,proxy`——proxy 模式；`pxe-service` 行是**必須的**（proxy
  回應圍繞 option 43 構造；開機檔案走 UDP 4011）。
- 數字 CSA＝option 93 原始值：0→undionly.kpxe、6→snponlyx32.efi、7/9→snponly.efi。
  dnsmasq 的關鍵字標籤會誤導（`x86-64_EFI=7`、`BC_EFI=9`——與 PXE 規格命名相反）；
  用數字。7 與 9 都要覆蓋——真實 UEFI x64 韌體可能傳任一個。
- 階段 1 服務掛 `tag:!ipxe-ok`＋option 175 特性偵測 `dhcp-match` 行＋`tag-if`
  →`ipxe-ok`；`dhcp-boot=tag:ipxe-ok,<選單 URL>` 放最後＝迴路護欄。
- `pxe-prompt="PXE boot",0`——逾時 0＝無人值守自動選取。
- `interface=<網卡>`＋`dhcp-no-override`＋`log-dhcp`＋`log-debug`。
- 任何 `pxe-service`/`pxe-prompt` 會觸發 `enable_pxe` → dnsmasq 也綁定 **UDP 4011**。

## 實戰筆記／陷阱（2026-12-12 親身驗證）

- **DHCP magic cookie**：探針必須用 `63:82:53:63`（99.130.83.99）在 offset 236。
  數字對調的 cookie 會讓伺服器**靜默丟棄**封包——零回應、零 log 行。懷疑伺服器
  之前先驗 cookie。
- **BOOTP 標頭＝240 位元組**（op/htype/hlen/hops/xid/secs/flags/ciaddr/yiaddr/
  siaddr/**giaddr**/chaddr[16]/sname[64]/file[128]/cookie[4]）；選項自 240 起算。
  少了一個 giaddr 欄位整個偏移就全錯。
- **`ipmitool chassis bootdev pxe` 預設是 LEGACY 旗標**——CSM 關閉的 UEFI 機器
  會吃掉旗標但從不嘗試 PXE（靜默掉磁碟開機）。要用 `options=efiboot`；以
  `chassis bootparam get 5` 驗證（"BIOS EFI boot"＋Force PXE＋一次性）。一次性
  override 會自動消費→零殘留。
- **Redfish Boot override 在這臺 AMI MegaRAC 是唯讀的**（PATCH 對
  BootSourceOverrideEnabled/Target 回 400；BootOptions 空集合；沒有 If-Match 回
  428；主機 POST 中回 503）。改用 ipmitool。
- **URL/設定一律寫完整點分 IP**——裸的尾段簡寫會被解析成另一臺主機
  （尾段簡寫會被誤解析成補零的八位組、指向另一臺主機）。
- **實機 DHCP 身份會跨開機階段改變**：iPXE 階段沿用 OS 租約；Ubuntu kernel 的
  `ip=dhcp` 重新 DHCP 可能拿到不同租約與主機名（`ubuntu-server`）。伺服器 log
  裡 source IP 中途改變是正常的。
- **subiquity 網路開機用單一完整 GET 抓 ISO**（wget UA、HTTP 200、約 4 GB
  continuous）——不是 range 請求。
- iPXE 載入後會經 TFTP 探測 `autoexec.ipxe`（不存在→繼續；正常）。iPXE 區塊大小
  協商期間短暫的 TFTP "error 8 User aborted" 之後會重試成功——不是失敗。
- Memtest86+ ≥ v9：binaries.zip 內裝 `mt86p_910_<arch>` 名稱；`mt86p_910_x86_64`
  是**混合 bzImage**（legacy＋64 位元 EFI handoff）→ 一條 `kernel` 行在 BIOS 與
  UEFI 都能開；絕不對 bzImage 用 `chain`。
- dnsmasq log：預設→syslog；前景除錯需要 `--log-facility=-`。`journalctl` 不加
  `-u` 才看得到非 systemd 實例。
- 除靜默丟棄用：`strace -f -e trace=recvmsg,sendto -p <pid>`——recvmsg 證明封包
  送達、缺少 sendto 證明內部丟棄。

## 路障（後續，尚未入本倉庫）

1. Linux autoinstall seed（選單 Ubuntu 項無人工 installs）。
2. Windows 部署（wimboot/sanboot；WinPE 需要注入網卡驅動）。
3. 自建測試 initramfs。

## 授權

CC0 1.0 Universal（與 box-turtle 倉庫根目錄 `LICENSE` 相同）。
