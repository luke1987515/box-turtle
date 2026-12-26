# AIC JBOD 風扇管理與調速工具

此資料夾包含用於管理與設定 **AIC JBOD 擴充晶片 (Expander Controller)** 風扇控制模式與手動轉速的批次檔工具。

---

## 🛠️ 主要工具

### 📌 JBOD_Fan_Control.bat (2026-12 整合版，推薦使用)

整合所有風扇控制功能的單一批次檔，**同時支援互動式選單與命令列參數**兩種模式：

**互動式選單**（雙擊執行，跑完可留在選單連續操作）：
1. `[1] Disable Smart FAN` — 停用智慧調速
2. `[2] Set Fan duty` — 設定手動轉速（1–7，7 為全速）
3. `[3] Enable Smart FAN` — 恢復智慧自動調速
4. `[0] Exit` — 離開

**命令列模式**（供自動化腳本使用，執行完不暫停）：
```
JBOD_Fan_Control.bat disable
JBOD_Fan_Control.bat enable
JBOD_Fan_Control.bat duty 5
JBOD_Fan_Control.bat help
```

**功能與修正**（相較於舊腳本）：
* **多 expander 完整處理**：以 `sg_scan` 自動偵測所有 AIC 擴充器並**逐台全部設定**（舊版 `JBOD_Set Fan duty.bat` 只對掃描到的最後一台動作）。
* **冷卻元素自動偵測**：以 `sg_ses -p ed` 偵測每台機箱實際存在的 descriptor — 支援 `CoolingElement00`、`SysCoolingElement00`、`HubCoolingElement00`；存在的才設定並讀回驗證，不存在的跳過並明確標示，新舊 JBOD 機箱皆相容。
* **Smart FAN 逐元素驗證**：Sys 與 Hub 各自讀回 `--get=1:7:1` 驗證（舊版兩結果寫入同一暫檔、只驗證到 Hub）。
* **不使用暫檔**：移除舊版 `del /Q *.tmp` 萬用字元刪除的誤刪風險。
* **輸入驗證**：Fan duty 僅接受 1–7，其他輸入直接拒绝並提示。
* **Exit codes**：`0`=成功、`1`=輸入/用法錯誤、`2`=未偵測到 AIC expander、`3`=有 expander 但無支援的冷卻元素。

---

## 💾 舊版腳本 (已保留備用)

* **JBOD_Fan_Controller_Tool.bat**：前一代整合工具（選單：Enable / Disable+Set duty / Exit），亦具自動偵測；已被 JBOD_Fan_Control.bat 取代。
* **JBOD_Enable_Disable Smart FAN.bat**：舊版自動啟用/停用智慧風扇選單（注意：驗證只讀回 Hub，且使用萬用字元暫檔刪除）。
* **JBOD_Set Fan duty.bat**：舊版設定轉速（注意：只對最後一台掃描到的 expander 動作）。
* **Enable_Smart_FAN.bat / Disable_Smart _FAN.bat**：最早期版本，需手動輸入 SCSI 裝置位址。

---

## 📋 系統需求與依賴

這些批次檔依賴 SCSI Enclosure Services (SES) 工具包（`sg3_utils`）：
* **`sg_scan`**：掃描與發現 SAS/SCSI 拓撲中的 AIC 擴充器裝置。
* **`sg_ses`**：對 Enclosure Services 的冷卻元素發送控制指令（`-p ed` 讀取元素 descriptor、`--descriptor=` 指定目標元素）。
* *請將 `sg3_utils` 執行檔與批次檔放在同一資料夾，或已加入系統 PATH。*

---

## ⚠️ 注意事項

1. **設定手動轉速前，務必先停用智慧調速**（選單 `[1]` 或 `disable` 命令），否則手動設定值會立刻被機箱溫控韌體覆蓋而失效。
2. 調整至低轉速時，請密切注意硬碟與系統溫度，避免散熱不足導致硬體損壞。
