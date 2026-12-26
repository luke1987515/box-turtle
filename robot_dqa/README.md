# robot_dqa

Robot Framework DQA 功能測試套件（JBOD/BMC 功能自動化）＋隨附工具。

## 結構

- `Functionality Test/`：按編號分割槽的 .robot 關鍵字型檔——
  - `1. DUT Images/`：DUT 燒影像（含 input_timeout.py）
  - `2. Target Device Configuration and Environment/`：測試環境配置表、DUT 主硬體配置（2.1/2.2）
  - `3. JBOD Functional Test/`：30 支——冗餘電源、系統風扇、Expander、Burn-in、LED、Mute Button、韌體升級、溫度 sensor、SES 點燈、SES page2 Element Status 等
  - `6. BMC Function Test/`：Web UI 功能檢查（Login/Dashboard/Sensor/FRU&PSU/Logs&Reports/Setting/RemoteControl/ChassisIdentify/HDD Management/PowerControl 等 12 支）
  - `6.3 Redfish/`：Redfish API 檢查（AccountService/Chassis/ChassisExpander/Systems/Managers/JsonSchemas/UpdateService）
- `tool/`：隨附工具——Teraterm 4.106（含 `script/exp_sensor.ttl` sensor 擷取 script、Collector 日誌收集器）、cygwin 版 ipmitool 1.8.18。
- `tool/README.md`：環境安裝筆記——Chocolatey/Python/Git/VSCode 安裝、pip 升級、robotframework＋SeleniumLibrary＋selenium＋rpa 安裝、Chrome 安裝。（2026-12-26 由拼錯的 `READMD.md` 改名）

## 使用

1. 按 `tool/README.md` 建環境（Windows 用 Chocolatey 路線；Linux 用 pip＋Chrome）。
2. Robot Framework 執行對應 suite；BMC Web 檢查需 SeleniumLibrary＋瀏覽器驅動。
3. serial 擷取走 Teraterm（exp_sensor.ttl）。

## 注意

- suite 編號有跳號（無 4/5 區，6 拆 BMC 與 Redfish），屬歷史整理結果。
- 測試內容對應 functional test catalog（相關決策記錄見 generate_RT/FT_report repo issues）。