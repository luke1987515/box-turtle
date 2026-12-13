# lab_clonezilla_imaging

PXE 選單驅動的 **Clonezilla 全磁碟精靈（發現／保存／還原）**，搭配 NFS 映像庫，
完全無人工介入。是 [`lab_pxe_215_rebuild`](../lab_pxe_215_rebuild) 的姊妹目錄：
該目錄重建 PXE 主機本身；這裡是跑在其上的磁碟映像層。

> 安全聲明：本目錄**不含任何憑證**。現場定址、MAC、磁碟序號與主機名稱全部以
> **佔位符記號**表示（`__PXE_IP__`、`__CLIENT_MAC__`、`__TARGET_SN__`、
> `__IMAGE_NAME__` 等）；實際值存於內部記錄。部署時再替換記號。

## 出處（Provenance）

由 luke1987515（AIC／DQA）設計與驗證；AI 代理（Nous Research 的 Hermes Agent；
自主部署的 Qwen 家族模型——早期開發階段可能使用其他模型）協助開發。

驗證記錄（2026-12-13，FAIL_COUNT=0）：

- **QEMU 沙箱**——正面：全磁碟還原至全新虛擬 NVMe（序號相符）→ 分割表與保存前
  基準 sector 級相同、p1/p3/p4/p5 檔案 sha256 相同、出現
  `End of restoredisk job` 標記、rc=0。反面：序號錯誤→ 守衛在任何寫入**之前**
  拒絕，磁碟 sha256 不變。
- **實機・保存**——1 TB 雙系統磁碟（Windows Server 2022 + Ubuntu）→ 25 GB zstd
  映像（32 檔）、chkimg 可還原、約 11 分鐘、以 NFS 上的映像標籤判定成功。
- **實機・還原**——完整 PXE 鏈（ProxyDHCP → iPXE → 選單自動跳轉 → Clonezilla
  live → NFS）：標記 + rc=0 + 乾淨斷電；重新開機後直入 Windows；分割區佈局、
  C: 剩餘空間（437.5 GiB——與保存前發現報告精確一致）與 UEFI NVRAM（Windows
  Boot Manager 排第一＋Ubuntu shim 保留）全部驗證通過。ocs-sr 約 11 分鐘；
  開機→斷電約 14.5 分鐘。

## 目錄內容

| 檔案 | 用途 |
|---|---|
| `cz-discovery.sh` | 唯讀磁碟／網路清單（經 `ocs_prerun` 執行）；報告 scp 回 PXE 主機；斷電。對任何磁碟零寫入。 |
| `cz-save.sh` | 無人值守全磁碟 savedisk：序號守衛 → NFS 掛載 → 空間檢查 → 存在即拒絕 → `ocs-sr -b -q2 -z9 -p poweroff savedisk`。成功＝NFS 上出現映像標籤。 |
| `cz-restore.sh` | 無人值守全磁碟 restoredisk：序號守衛 → NFS 掛載 → 映像＋標籤＋parts 驗證 → 目標碟大小檢查 → `ocs-sr -b -q2 -p poweroff restoredisk`。成功＝「End of restoredisk job」標記。破壞性操作。 |
| `cz-save-test.sh`、`cz-restore-test.sh` | QEMU 驗證變體（與主腳本僅差 `IMG=` 那一行）。 |
| `menu.ipxe` | iPXE 選單模板：Ubuntu netboot、MemTest86+、Clonezilla live、無人值守 `:cz_batch` / `:cz_save` / `:cz_restore` 標籤，以及以 MAC 為鍵的 `iseq` 自動跳轉開關。 |
| `RUNBOOK.md` | 逐步還原手冊：預檢 → 守衛觸發 → 監控 → 跑後驗證 → 清理，含失敗 triage 與實機得來的坑。 |

## 鏈路運作原理

1. 韌體 PXE → dnsmasq proxyDHCP → TFTP 第一階段 iPXE → 經 HTTP 取此選單。
2. `iseq` 行以 OS 網卡 MAC 比對目標 DUT，直接跳轉到對應的無人工標籤；其他
   MAC 進入一般選單。
3. 標籤以 QEMU 驗證過的 headless 參數集（`live-getty`、`keyboard-layouts=NONE`、
   `console=ttyS0` 放最後、`ocs_prerun1/2` 含引號）開機 Clonezilla live，從 PXE
   主機抓取對應 `cz-*.sh` 並執行。
4. 腳本先執行守衛（磁碟序號最優先、fail-closed），掛載 NFS 庫，以批次模式驅動
   `ocs-sr`；即時 tee 日誌到 NFS 庫；EXIT trap 保證每一條路徑都斷電。

## 部署注意事項

- 部署前將腳本與選單中所有 `__TOKEN__` 佔位符替換為現場值。選單的 `__PXE_IP__`
  與 `rebuild_pxe_host.sh` 用 sed 帶入其產生選單的佔位符慣例相同。
- `iseq` 行尾的 `||` 為必要（否則 iPXE 在任何一行失敗時會中止整個腳本）。
- 自動跳轉的「啟用視窗」要盡量短：啟用期間，該 MAC 的每次 PXE 開機都會自動
  執行映像操作。跑完立即停用（註解掉）——見 RUNBOOK.md §7。
- UEFI 一次性開機覆蓋：`chassis bootdev pxe options=efiboot`（CSM 關閉的 UEFI
  機器上，裸 `pxe` 是 legacy flag 陷阱）。
- 絕不 BMC 強迫斷電：先對 OS 走正規關機（WinRM/SSH）；BMC 只用於一次性開機覆蓋
  與讀取電源狀態。
- `rebuild_pxe_host.sh`（姊妹目錄）只會再生 BASE 選單（Ubuntu + MemTest86）；
  重建主機後需重新套用這裡的 `menu.ipxe` Clonezilla 標籤。

## 成功判準（永不只看結束代碼）

- **保存**：NFS 上出現映像標籤 `<repo>/<IMG>/clonezilla-img`（ocs-sr 在可還原性
  檢查**之前**就寫標籤；即使保存完成，chkimg 的 rc 也可能非零）。
- **還原**：tee 到 NFS 的 ocs-sr 日誌出現 `End of restoredisk job for image
  <IMG>.` + rc=0 + 機器乾淨斷電。
- 跑後：一次性開機覆蓋已消耗（BMC bootparam 歸零）、還原後的系統正常開機、
  磁碟佈局／剩餘空間與發現報告一致、UEFI NVRAM 開機條目由 `efi-nvram.dat`
  回寫（僅 UEFI 機器）。

## 授權

CC0 1.0 Universal（與 box-turtle 倉庫根目錄 `LICENSE` 相同）。
