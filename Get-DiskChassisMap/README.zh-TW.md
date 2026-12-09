# Get-DiskChassisMap

把每一顆硬碟——**Windows（PowerShell）或 Linux（Python）**——對應到它的 JBOD 機箱 / bay，含廠牌、型號、容量（TB）、序號，一次掃描完成。這是給 JBOD 測試機用的唯讀盤點／拓撲診斷工具。

## 做什麼

直接在 Windows 主機上跑（不需要 SSH、除內建 Storage 模組外沒有依賴）。用**序號（SN）**串接三個 WMI/CIM 資料來源：

- `Get-Disk` → Disk#、SN、容量
- `MSFT_PhysicalDisk` → SN、bay（SlotNumber）、Windows 型號
- `MSFT_StorageEnclosureToPhysicalDisk` → SN → 機箱（enclosure）

機箱關聯是用 **PD/SE GUID 配對**解出來的：關聯參考資料用的 GUID 空間與 `MSFT_PhysicalDisk.ObjectId` 不同，所以直接用 ObjectId 配是配不到的（0 筆）。

- **型號：** 如果主機上有 `smartctl`（smartmontools），就用它逐碟讀取完整未截斷型號（再用 SN 配對回來）；否則 fallback 到 Windows 型號（SATA 碟經 SAS HBA/expander 時會被截斷）。每碟用哪個來源顯示在 `Src` 欄。
- **機箱：** enclosure 的 FriendlyName 脫掉尾部 ` P0`/` P1`，所以雙 ESM／雙 expander 機箱（兩個 SES 裝置）會併成一台。沒有機箱關聯的碟就是直連：開機碟標 `-(<system>)`、其他直連碟標 `-(direct)`。

## 輸出

控制台表格 + CSV：`Disk#、廠牌、型號、容量(TB)、機箱、bay、SN、Src`。容量是十進位 TB（跟碟標一致），不是 TiB。

## 用法

系統管理員權限跑（Windows Server 2016+ / Windows 10+，PowerShell 5.1+）：

```powershell
.\Get-DiskChassisMap.ps1                 # 控制台表格 + CSV（存腳本相鄰目錄）
.\Get-DiskChassisMap.ps1 -OutPath C:\temp\map.csv
.\Get-DiskChassisMap.ps1 -NoSmartctl     # 跳過 smartctl（只用 Windows 型號）
.\Get-DiskChassisMap.ps1 -NoCsv          # 只印表格
```

## Linux（Python）

`Get-DiskChassisMap.py`——Linux 版本，純 Python 3 標準函式庫（不用 pip）。輸出欄位相同。在主機上跑；需要 **root**（因為 `smartctl` + `sg_ses`）。

**怎麼對應碟：** `lsscsi -t` 的 transport SAS 位址 ↔ `sg_ses --join` slot 的「SAS address」。
- 碟用 `lsblk -d` 列舉，按序號（SN）去重（雙 ESM 的 SAS 碟會顯示兩條路徑→併成一顆）。
- 把每個 SES slot 的「SAS address」跟每顆碟的 transport SAS 位址（`lsscsi -t -g`）比對。SATA 碟經 tunneling 後，transport 位址就是 expander 核配的 SAS 位址——正好是 SES slot 回報的那個——所以 SAS **和** SATA 碟都能 1:1 精確對應。位址在哪台 enclosure 找到，就決定機箱（脫掉尾部 ` P0`/` P1`）。
- 完整型號 + SN 用 `smartctl -i`（自動偵測）；沒有 smartctl 就 fallback 到（截斷的）lsblk 型號。

**用法（root）：**
```bash
sudo python3 Get-DiskChassisMap.py               # 表格 + CSV（<hostname>_disk_chassis_bay_map.csv）
sudo python3 Get-DiskChassisMap.py -o out.csv    # 指定 CSV 路徑
sudo python3 Get-DiskChassisMap.py --no-csv      # 只印表格
sudo python3 Get-DiskChassisMap.py --no-smartctl # 跳過 smartctl（用 lsblk 型號）
```
需要 `lsblk`、`lsscsi`、`sg_ses`（sg3_utils）及 `smartctl`（smartmontools，建議裝）。Ubuntu 24.04 自帶 lsblk/sg3_utils/lsscsi；完整型號要 `sudo apt install smartmontools`。

## 注意

- **Disk# 是當下快照。** Windows 在開機／列舉時分配 Disk 0–N；經 expander + MPIO 時，重開機／rescan／熱插入後編號可能洗牌。長期識別請用 **SN** 或 **機箱+bay**。
- **`.ps1` 必須保持 UTF-8 with BOM。** PowerShell 5.1 把無 BOM 的 `.ps1` 當 ANSI 讀，非 ASCII 的 CSV 表頭會壞掉。不要另存成無 BOM。
- **唯讀：** 只查詢 WMI/CIM（選配 `smartctl -i`），不會更動碟、機箱或系統狀態。
- **Linux：`sdX` 會漂移**（像 Disk#）——長期識別請用 SN / 機箱+bay。Python 版需要 root、且唯讀（只查詢 `lsblk`/`lsscsi`/`sg_ses`/`smartctl`）。

## Provenance

由 luke1987515（AIC/DQA）設計與驗證；在 AI agent 協助下開發（Hermes Agent by Nous Research；self-hosted Qwen model family——其他開發階段可能用過其他模型）。人類設計與驗證、AI 協助。

**驗證記錄：** Windows 於 2026-12-08、Linux（Python）於 2026-12-09 驗證，皆在 36-disk／2-chassis（雙 ESM）JBOD 測試機。Windows：36/36 碟正確對應（Disk#、機箱、bay、SN、型號），smartctl 完整型號 36/36。Linux：35/35 HDD 正確對應到機箱+bay（SAS 與 SATA-tunneled）+ 1 顆系統碟 = 36 列，multipath 去重正確（57 路徑→36 個唯一 SN），smartctl 完整型號解析，FAIL_COUNT=0。公開副本不放實機 IP 或主機特定識別；腳本映射它跑的那台主機。
