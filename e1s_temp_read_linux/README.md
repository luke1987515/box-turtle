# e1s_temp_read_linux

迴圈讀取 BMC 溫度 sensor 並記錄 PASS/FAIL（Linux，ipmitool）。

## 檔案

- `Read_E1S_Temp.sh`：每 `SleepTime`（預設 2 秒）執行一次 `ipmitool sensor`，檢查指定 sensor（`Sensor_ID` 預設 `Temp_PSU1`，可改）狀態是否 ok：
  - ok → `Summary.log` 記 PASS（含計數與時間戳）
  - 非 ok → 記 FAIL 並顯示 sensor 資訊
  - 完整 sensor 表同步寫入 `All_sensor.log`；舊 log 自動改名 `.bak` 保留。

## 使用

1. 修改腳本頂部 IP / UserName / PassWord / Sensor_ID / SleepTime。
2. `chmod +x Read_E1S_Temp.sh && ./Read_E1S_Temp.sh`

## 注意

- 需要 ipmitool（lanplus）。
- 適合長時間掛機觀察溫度走勢（搭配風扇/環境變化測試）。
- 作者 luke.chen，CC0，2021 初版。