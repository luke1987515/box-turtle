# bmc_time_set

以 Host 端 UTC 時間校正 BMC 時間（Windows＋Linux 成對）。

## 檔案

- `Set_BMC_Time.bat`：Windows 版。先讀 BMC 目前時間顯示，再經 PowerShell 取本機 UTC，最後 `ipmitool sel time set` 將 BMC 設為 UTC。
- `set_bmc_time.sh`：Linux 版。直接以 `date -u` 結果設定 BMC 時間。

## 使用

1. 修改腳本頂部 BMC_IP / BMC_USER / BMC_PASS（預設 192.168.11.11 / admin / CHANGE_ME 為佔位符）。
2. Windows 需 ipmitool.exe 在 PATH；Linux 需 ipmitool 且腳本加執行許可權。

## 注意

- 校正前確認 Host 時間本身正確（NTP 已同步），否則錯誤會傳給 BMC。
- 常搭配 `bmc_time_compare_linux` 做校正前後的量測。