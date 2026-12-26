# local_datetime_win

每 3 秒列印本機時間（無窮迴圈，觀察時間飄移用）。

## 檔案

- `get_local_date_time.bat`：迴圈每 3 秒以 wmic 取 LocalDateTime 格式化為 `YYYY-MM-DD HH:MM:SS` 輸出（時間戳來源 superuser 經典寫法）。

## 使用

直接雙擊執行；Ctrl+C 停止。

## 注意

- 用途：長時間測試中觀察 Host 時間是否飄移/卡住，可配合 log 時間戳比對。
- 需要觀察 BMC 端時間的話用 `bmc_time_compare_linux`。