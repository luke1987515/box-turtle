# Get-DiskChassisMap

把 Windows 上每一顆硬碟對應到它的 JBOD 機箱 / bay——含廠牌、型號、容量（TB）、序號——一次掃描完成。這是給 JBOD 測試機用的唯讀盤點／拓撲診斷工具。

## 做什麼

直接在 Windows 主机上跑（不需要 SSH、除內建 Storage 模組外沒有依賴）。用**序號（SN）**串接三個 WMI/CIM 資料來源：

- `Get-Disk` → Disk#、SN、容量
- `MSFT_PhysicalDisk` → SN、bay（SlotNumber）、Windows 型號
- `MSFT_StorageEnclosureToPhysicalDisk` → SN → 機箱（enclosure）

機箱关联是用 **PD/SE GUID 配對**解出來的：关联参考资料用的 GUID 空間與 `MSFT_PhysicalDisk.ObjectId` 不同，所以直接用 ObjectId 配是配不到的（0 笔）。

- **型號：** 如果主机上有 `smartctl`（smartmontools），就用它逐碟讀取完整未截斷型號（再用 SN 配對回來）；否則 fallback 到 Windows 型號（SATA 碟經 SAS HBA/expander 時會被截斷）。每碟用哪個來源顯示在 `Src` 欄。
- **機箱：** enclosure 的 FriendlyName 脱掉尾部 ` P0`/` P1`，所以雙 ESM／雙 expander 機箱（兩個 SES 裝置）會併成一台。没有機箱关联的碟就是直连：开机碟标 `-(<system>)`、其他直连碟标 `-(direct)`。

## 输出

控制台表格 + CSV：`Disk#、廠牌、型號、容量(TB)、機箱、bay、SN、Src`。容量是十進位 TB（跟碟標一致），不是 TiB。

## 用法

系统管理员权限跑（Windows Server 2016+ / Windows 10+，PowerShell 5.1+）：

```powershell
.\Get-DiskChassisMap.ps1                 # 控制台表格 + CSV（存腳本相鄰目錄）
.\Get-DiskChassisMap.ps1 -OutPath C:\temp\map.csv
.\Get-DiskChassisMap.ps1 -NoSmartctl     # 跳過 smartctl（只用 Windows 型號）
.\Get-DiskChassisMap.ps1 -NoCsv          # 只印表格
```

## 注意

- **Disk# 是當下快照。** Windows 在開機／列舉時分配 Disk 0–N；經 expander + MPIO 時，重開機／rescan／热插入後編號可能洗牌。長期識別請用 **SN** 或 **機箱+bay**。
- **`.ps1` 必須保持 UTF-8 with BOM。** PowerShell 5.1 把無 BOM 的 `.ps1` 當 ANSI 讀，非 ASCII 的 CSV 表頭會坏掉。不要另存成無 BOM。
- **唯讀：** 只查詢 WMI/CIM（選配 `smartctl -i`），不會更動碟、機箱或系统状态。

## Provenance

由 luke1987515（AIC/DQA）設計與驗證；在 AI agent 协助下開發（Hermes Agent by Nous Research；self-hosted Qwen model family——其他開發階段可能用過其他模型）。人类設計與驗證、AI 协助。

**驗證記錄：** 2026-12-08 在 real hardware 的 36-disk／2-chassis（雙 ESM）JBOD 測試機驗證——36/36 碟正確对应（Disk#、機箱、bay、SN、型號），smartctl 完整型號解析 36/36，FAIL_COUNT=0。公開副本不放实机 IP 或主机特定識別；腳本映射它跑的那台主机。
