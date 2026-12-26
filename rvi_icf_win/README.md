# rvi_icf_win

Iometer ICF 自動產生＋執行（Windows，RVI 測試前置）。

## 檔案

- `get_RVI_icf_auto.bat`：自動產生 ICF——wmic 掃所有 diskdrive（FirmwareRevision/Index/InterfaceType/Model）→排除 USB 碟與 OS 開機碟→依介面分類（IDE/ATA→SATA_6K、其餘→SAS_2K）→每顆碟產出一份 `NN.icf`（內嵌 Worker/Target 設定模板，含碟型號與 FW 識別）。中間暫存檔 *.tmp 執行後自動清。
- `run_RVI_icf_auto.bat`：隨機取 1~9 顆碟（%RANDOM% % 10，0 則重抽）→產生對應編號 .icf→逐份讀取執行（Iometer run）。

## 使用

1. 需 Iometer（icfabort/executable 在 PATH 或同資料夾，舊版 iometer.exe）。
2. 先跑 `get_RVI_icf_auto.bat` 產生 ICF，再以 `run_RVI_icf_auto.bat` 執行。
3. 執行時會 PAUSE 等人按鍵。

## 注意

- OS 碟排除邏輯依賴 `BootPartition="TRUE"` 偵測，跑前確認系統碟 ID 正確。
- ICF 模板內容（Worker info）寫死在腳本內，換測試條件要改模板段。
- 相關：`hdd_rvi_test_win`、`iometer_runner_win`、`zelus_fan_lock_iometer_win`。