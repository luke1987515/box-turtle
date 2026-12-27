# robot_dqa

Robot Framework DQA 功能測試套件（JBOD/BMC 功能自動化）＋隨附工具。

## 結構

- `Functionality Test/`：按編號分割槽的 .robot 關鍵字型檔——
  - `1. DUT Images/`：DUT 燒影像（含 input_timeout.py）
  - `2. Target Device Configuration and Environment/`：測試環境配置表、DUT 主硬體配置（2.1/2.2）
  - `3. JBOD Functional Test/`：30 支——冗餘電源、系統風扇、Expander、Burn-in、LED、Mute Button、韌體升級、溫度 sensor、SES 點燈、SES page2 Element Status 等
  - `6. BMC Function Test/`：Web UI 功能檢查（Login/Dashboard/Sensor/FRU&PSU/Logs&Reports/Setting/RemoteControl/ChassisIdentify/HDD Management/PowerControl 等 12 支）
  - `6.3 Redfish/`：Redfish API 檢查（AccountService/Chassis/ChassisExpander/Systems/Managers/JsonSchemas/UpdateService）
- `tool/`：自製擷取資產——`teraterm-4.106/script/exp_sensor.ttl`（sensor 擷取 TTL script）、`teraterm-4.106/Collector/`（日誌收集器）。工具本體（Tera Term、ipmitool）2026-12-27 起不再隨附，下載／安裝說明見 `tool/README.md`。
- `tool/README.md`：環境安裝筆記——Chocolatey/Python/Git/VSCode 安裝、pip 升級、robotframework＋SeleniumLibrary＋selenium＋rpa 安裝、Chrome 安裝、Tera Term／ipmitool 下載與自建（2026-12-27 第十回合補）。（2026-12-26 由拼錯的 `READMD.md` 改名）

## 使用

1. 按 `tool/README.md` 建環境（Windows 用 Chocolatey 路線；Linux 用 pip＋Chrome）。
2. Robot Framework 執行對應 suite；BMC Web 檢查需 SeleniumLibrary＋瀏覽器驅動。
3. serial 擷取走 Teraterm（exp_sensor.ttl）；Tera Term 自行安裝，安裝目錄以 `TERATERM_DIR` 環境變數指定（未設則用 PATH）。

## 注意

- suite 編號有跳號（無 4/5 區，6 拆 BMC 與 Redfish），屬歷史整理結果。
- 測試內容對應 functional test catalog（相關決策記錄見 generate_RT/FT_report repo issues）。