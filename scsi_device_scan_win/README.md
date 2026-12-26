# scsi_device_scan_win

SES enclosure 元素狀態掃描（Windows，sg3_utils）。

## 檔案

- `Scsi_Device_Scan.bat`：`sg_scan -ss` 找名稱含 "AIC" 的 SCSI enclosure→`sg_ses <dev>` 取輸出→檢查是否含 `Element Descriptor (SES) [ed] [0x7]`→對 STATUS_LIST 定義的 16 組 element 位置（1:7:1、1:6:1…3:4:1）逐一驗證狀態，DELAY_TIME=1 秒間隔。

## 使用

1. 需 sg3_utils for Windows（sg_scan.exe、sg_ses.exe 在 PATH，腳本會先檢查並報錯提示）。
2. 直接執行；輸出寫 `temp_output.txt`。

## 注意

- enclosure 篩選條件是名稱含 "AIC"，非 AIC 裝置掃不到。
- STATUS_LIST 的 element 位置對應特定機型背板，換機型要核對。