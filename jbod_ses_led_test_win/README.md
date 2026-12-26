# SES Lighting Signal Test Scripts（自 AIC-DQA 搬入）

- **來源**：[luke1987515/AIC-DQA](https://github.com/luke1987515/AIC-DQA)（已封存），腳本年份 2019–2020（最後更新 2020-11-17）；原 repo 的 14 個 commits history 留在原處
- **搬遷日期**：2026-12-26
- **與 robot_dqa 的關係**：`robot_dqa/Functionality Test/3. JBOD Functional Test/3.09 SES Lighting Signal.robot` 是後來的 Robot Framework 版本；本目錄為 batch 時代原版

## 檔案
| 檔案 | 說明 |
|---|---|
| `SES Lighting Signal HA201-TP -TEST - automatic.bat` | 自動版：sg_scan 偵測 AIC 卡 SCSI 號後執行 SES lighting signal（host control bit → 檢查 Blue LED ON / Red LED OFF） |
| `SES Lighting Signal(24pcs)-TEST.bat` | 24pcs 機箱版：硬編碼 AIC=121 的 lighting signal 測試 |
| `get_AIC_SCSI_num.ps1` | PowerShell 版抓取 AIC SCSI 序号（sg_scan） |
| `BF_SOP.TXT.md` | 早期 SOP 筆記：kernel 4.11.3 編譯、NVMe .config 檢查、minicom/screen/htop 安裝 |
| `gold.txt` / `test.txt` | 磁盘 Model/Name 清單樣本輸出 |

原 repo 的 LICENSE 未搬入（box-turtle 頂層已有）；原 README.md 僅兩行人名、由本檔取代。
