# box-turtle
# This project just for test.
git link: [https://github.com/luke1987515/box-turtle.git](https://github.com/luke1987515/box-turtle.git)

## 專案說明

AIC/DQA 相關測試腳本與工具集合。最早是 2018 年練習 Git 用的倉庫（當時只有
`iometer_runner_win` 與 `jbod_led_behavior` 兩個子專案），之後陸續把各測試環境
用到的 Batch / Bash / PowerShell / Python / Robot Framework 腳本放了進來。

> 部分目錄內附帶工具本體（`sg_*.exe`、`lxRW_x64` 等），僅供自己的測試機使用。
> Tera Term／ipmitool 等第三方工具本體已於 2026-12-27（第十回合）移除，改由測試人員
> 自行下載，安裝說明見 `robot_dqa/tool/README.md`。

> 2026-12-26：整併 8 個獨立 repo 為子目錄（AIC 筆記、SES 燈號、JBOD 磁碟電源
> 控制、Smart FAN、HDD RVI、兩個 BOM AI 工具、python-docx 工具集）；來源與
> history 狀態見各目錄 `MIGRATED_FROM.md`。
>
> 2026-12-26（第二回合整理）：刪除 `__pycache__`／`*.bak`／無引用實驗複本（copy.robot、copy2.robot）等垃圾；根目錄 6 支散檔移入 `misc_scripts/`。
>
> 2026-12-26（第三回合整理）：練習／個人目錄（抽獎、WASM、Sphinx、Tkinter、選單示例、樂趣優先文件）移入 `archive/`；刪除與 `exp_console_linux` 內容完全相同重複的 `get_EXP_console/`。
>
> 2026-12-26（小修）：`Windos_fio_Stress_HDD_PowerShell` 更正拼字為 `Windows_…`；刪除 python_word 5 個大 json（2 個可再生产物＋3 個與輸入樣本 byte-identical 的冗餘副本；3 個 `output.json` 為工具輸入樣本、保留）。
>
> 2026-12-26（第四回合：命名統一）：59 個目錄改名為全小寫 snake_case＋範圍前綴＋平台後綴（`_win`／`_linux`，跨平台不加、py 工具預設不加）；`run_vastdata` 整併入 `misc_scripts/`。索引同步更新，舊名見文末「舊名→新名對照表」。目錄內檔案名稱維持原樣（如 `Get-DiskChassisMap.py`）；各目錄 `MIGRATED_FROM.md` 屬歷史紀錄不改。
>
> 2026-12-26（第五回合：去重 phase 1）：刪除 19 個 byte 相同冗餘複本（`Template_change_*`、`Template_bak.docx`、`sample_back.docx`、`README_bak.md`、Office `~$` 暫存档、日期版生成產物、teraterm 重複 `cygterm.exe`、`archive/bash_menu_list_example` 側重複 cygwin ipmitool 二進位——正本在 `robot_dqa/tool/`）；`docx_report_tools/gui_app/0903_old_date/` 與 `rvi_icf_run_win` 3 支日期版 bat 移入 `archive/`；`sg_hdd_off_win/` 整併入 `jbod_disk_power_ctrl_win/sg_HDD_off.bat`（目錄刪除）。各工具目錄自包含樣本（sample.docx、Template.doc 等）因腳本以相對路徑引用，維持原狀；功能整併（phase 2）待定。
>
> 2026-12-26（第六回合：小家族整併，phase 2）：四組純搬運（零腳本改動）——`ipmi_sdr_info_win`／`ipmi_sdr_loop_win`／`ipmi_sdr_analysis_linux` → `ipmi_sdr_tools`；`rvi_icf_capture_win`／`rvi_icf_run_win` → `rvi_icf_win`；`exp_console_counters_linux` 併入 `exp_console_linux`；`jbod_dual_exp_ac_cycle_win`／`_linux`／`_gpiod7_linux` → `jbod_dual_exp_ac_cycle`（gpiod7 版腳本改名 `ac_cycle_loop_gpiod7.sh` 避免與 linux 版同名衝突）。docx 兩工具箱（`docx_json_tools`／`docx_report_tools`）決議暫不合併（腳本相對路徑引用樣本，合併成本＞收益）。舊名見文末對照表。
>
> 2026-12-26（第七回合：disk_cache 家族整併）：`disk_cache_off_win`／`disk_online_toggle_win` 的 3 支快速 bat（`make_cache_off.bat`、`make_disk_offline.bat`、`make_disk_online.bat`）搬入 `disk_cache_ctrl_win` ps1 全套目錄，`disk_cache_off_win` 內 byte 相同 `dskcache.zip` 刪除（正本在 ctrl 目錄），兩目錄刪除。純搬運、零腳本改動。
>
> 2026-12-26（第八回合：generate_word_from_json 血統清理）：`generate_word_from_json_3`（與 `_4` 93% 相似、被取代）與 `generate_word_from_json/1/` 舊子目錄（py 與上層相同）搬入 `archive/generate_word_from_json_iterations/`；保留 original、`_2`（schema A：讀 `output.json`）與 `_4`（schema B：讀 `detailed_output.json`、唯一有執行產物）。注意：`_4` 程式讀 `detailed_output.json` 但目錄僅有 `output.json`，執行前需先改輸入檔名。另：BOM 兩目錄（`dqa_bom_classifier_rules`／`dqa_bom_sorter_gemini`）查證為零重複（不同技術路線、無共享檔案、無互相引用），不整併。
>
> 2026-12-27（第九回合：測試人員瘦身＋去重＋客戶報告移除）：①`archive/` 整包搬出 repo（練習／舊快照／個人文件，74 檔；本地留存 `~/repos/box-turtle-archive/`，同日另建 repo `luke1987515/box-turtle-archive` 收存——**公開**；原內含的客戶報告樣本已移除，history 重寫為單一 commit、舊物件已清除）——文末舊名對照表中「移入 archive」項目屬歷史紀錄；②刪 byte 相同純重複：`jbod_bmc_dc_cycle_win/ipmitool.zip`（與 `robot_dqa/tool/ipmitool-1.8.18-cygwin-binary/` 七檔逐一驗證相同）、`jbod_onoff_win/LCUS-1_CH340T_USB_powered_relay/`（與 `lcus1_ch340t_relay_win/` 相同；`JBOD ONOFF2.bat` 用的是桌機絕對路徑，不受影響）；③移除客戶報告樣本：`docx_report_tools/` 內 `RD/RE260326A11-PSG_SB204-SU DVT Test Report` 三份、`final_report_with_cover.docx`、含實際型號的 `cover_data.csv`（已換成 `gui_app/` 佔位符版）、`Doc. Number-PSG_{Model_Name}_REPORT….docx`。注意：各 `Template.doc/docx` 仍含型號識別字（SB202-SU／XP1-…），屬腳本相對路徑引用的功能模板，暫留；去識別化另行決定。**git history 仍含已刪檔，徹底移除需 history 重寫（待定）。**
>
> 2026-12-27（第十回合：第三方工具二進位移除）：`robot_dqa/tool/` 不再隨附工具本體——
> cygwin 版 ipmitool 1.8.18 目錄全刪；Teraterm 4.106 僅保留自製資產 `script/exp_sensor.ttl` 與
> `Collector/`（日誌收集器），程式檔刪除（共 82 檔）。3 支 .robot 檔同步修改：ttermpro 改經
> `TERATERM_DIR` 環境變數定位（未設則用 PATH 的 `ttermpro.exe`）；6 處 active 的
> `tool/ipmitool-…/ipmitool.exe` 寫死路徑改用 PATH 的 `ipmitool.exe`（2.2／3.01／6.2.04 各 2 處；
> 已註解的歷史行未動）。下載／自建說明寫入 `robot_dqa/tool/README.md`：Tera Term 走官方 OSDN 或
> `choco install teraterm`；ipmitool 官方無 Windows 二進位，附 Cygwin 自建步驟與第三方預編譯連結。
> **git history 仍含這些二進位，與第九回合殘留一併待 history 重寫（待定）。**

## 結構總覽

（2026-12-27 第十回合整理，60 個子目錄、557 檔；主要語言：Batch、Robot Framework、
Bash、PowerShell、Python）

### JBOD 機櫃 / 磁碟控制

| 目錄 | 說明 |
|---|---|
| `jbod_smart_fan_duty_win` | Smart FAN 啟用/停用、fan duty 設定（2026-12-26 自獨立 repo 整併；舊 2 檔快照目錄退役） |
| `jbod_led_behavior` | LED 行為測試（4U24、J4078-01 等） |
| `jbod_ses_led_test_win` | SES 燈號測試（HA201-TP 自動＋24pcs 手動 bat；batch 時代原版，Robot Framework 版見 `robot_dqa`） |
| `jbod_onoff_win` | 機櫃開關機（relay 控制腳本見 `lcus1_ch340t_relay_win`；內嵌副本已於第九回合刪除） |
| `lcus1_ch340t_relay_win` | CH340T USB 供電 relay：driver 資訊、com port 取得 |
| `jbod_hdd_power_ipmitool_win` | 用 ipmitool 控制磁碟電源 on/off |
| `jbod_disk_power_ctrl_win` | JBOD 磁碟電源控制工具（bat 選單；sg_HDD on/off，含 78/108 機箱變體與通用版 `sg_HDD_off.bat`，2026-12-26 第五回合自 `sg_hdd_off_win` 整併） |
| `disk_led_v10_4_linux` | 磁碟 LED 工具（10.4 版） |
| `disk_cache_ctrl_win` | 磁碟 write cache 檢查/設定＋disk online/offline 控制（ps1 全套；第七回合整併 3 支快速 bat：`make_cache_off.bat`／`make_disk_offline.bat`／`make_disk_online.bat`；含 dskcache.zip） |
| `jbod_disk_chassis_map` | Disk→JBOD chassis/bay 對應工具（Disk#/廠牌/型號/容量/機箱/bay/SN），smartctl 完整型號自動偵測（Windows ps1 / Linux py） |
| `jbod_compat_test_win` | 相容性測試 bat（write caching、156HDD offline/online） |
| `scsi_device_scan_win` | SCSI 設備掃描 bat |
| `system_sd_list_linux` | 系統 SD 清單（linux） |

### AC / DC 上下電循環

| 目錄 | 說明 |
|---|---|
| `jbod_dual_exp_ac_cycle` | 雙 EXP AC cycle loop（跨平台，第六回合整併：Windows bat Pri/Sec＋Linux `ac_cycle_loop.sh`；GPIOD7 relay 版 `ac_cycle_loop_gpiod7.sh` 附 lxRW_x64；win 的 `off.bat`／`on.bat` 為 CH340T relay 控制，與 `lcus1_ch340t_relay_win` 同內容） |
| `jbod_bmc_dc_cycle_win` | BMC DC cycle（PowerShell，帶 retry） |
| `ac_loop_sel_elist_win` | AC loop + SEL/elist 擷取（CH340T relay，Windows） |
| `zv2_temp_ac_cycle_loop_linux` | ZV2 溫度保護 AC cycle loop（BMC SEL mark 方案） |
| `ac_temp_protect_linux` | BMC 入口溫度保護：持續高溫切 AC、**不自動回電**（status / power-on / clean；雙語 README） |
| `os_rebooter_win` | OS 重啟腳本（含 HDD 數量檢查） |
| `rc_count_linux` | AIC_start.sh rc count 腳本 |

### RVI / 儲存壓力測試

| 目錄 | 說明 |
|---|---|
| `ebod_rvi_linux` | EBOD FIO RVI linux 腳本 |
| `ebod_4u88_vib_fio_linux` | eBOD 4U88 88 顆碟同時整碟順序寫入 fio（raw block device、mount 守衛、背景執行＋每秒 BW 監控） |
| `hdd_rvi_test_win` | HDD RVI 測試（PowerShell：掃描排除系統碟、關 write cache、FIO 隨機寫入與基準 IOPS 比較判定 Pass/Fail、CSV 報告） |
| `rvi_fan_sweep_iometer_linux` | 風扇掃頻＋IOMeter RVI 分段自動化（preflight→13 階 PWM→4K/256K 雙場景→報告；Ubuntu 原生 IOMeter，含 icf 集） |
| `zelus_fan_lock_iometer_win` | 風扇鎖速＋IOMeter（Windows bat；OEM raw 指令鎖 chassis 風扇、13 階 PWM×雙場景、記錄 chassis/PSU 風扇轉速） |
| `rvi_icf_win` | RVI icf 自動化（第六回合整併：擷取 `get_RVI_icf_auto.bat`＋執行 `run_RVI_icf_auto.bat`；日期版快照移入 `archive/rvi_icf_run_win_20260616/`） |
| `fio_script` | fio 腳本（bat/sh 雙版本） |
| `fio_semi_auto_v2_linux` | fio 半自動工具 2.0（cfg/sh，多國語） |
| `fio_hdd_stress_win` | Windows HDD fio 壓力測試（ps1；原名 Windos 拼字錯誤，2026-12-26 更正） |
| `iometer_runner_win` | IOmeter 自動執行 bat 工具 |
| `expander_uptime_logger_win` | 壓力測試中輪詢 SAS expander uptime→CSV、下降自動標 RESET（expander reset 監控、單檔 ps1、96h 自動停） |
| `dd_file_gen_linux` | dd 檔案產生 + HDD wipe（`dd_Disk.sh`、`hdd_status.sh`） |

### BMC / IPMI / 偵測

| 目錄 | 說明 |
|---|---|
| `ipmi_sdr_tools` | IPMI SDR 工具族（第六回合整併：擷取 `get_IPMI_SDR_info.bat`／循環讀 `loop_ipmi_sdr.bat`——Windows；分析 `ipmi_sdr_analysis_241226.sh`——Linux） |
| `bmc_time_set` / `bmc_time_compare_linux` | BMC 時間設定 / 比對 |
| `sol_screen_all_exp_linux` | SOL 截圖（all EXP） |
| `minicom_exp_info_linux` | minicom 抓 EXP 資訊 |
| `exp_console_linux` | EXP console 擷取（Linux；counter 檢查版 `get_EXP_console_with_check_counters.sh` 第六回合併入；內容完全相同重複的 `get_EXP_console/` 已刪） |
| `e1s_temp_read_linux` | 讀 E1S 溫度 |
| `misc_scripts/127_BMC_data_reading_for_30_times` | BMC 讀值 30 次（bat） |
| `host_info_win` | 主機資訊（ps1） |
| `misc_scripts/ipmitool_reboot.sh` | ipmitool 循環讀 sel time / 資訊（bash） |
| `misc_scripts/minicom_script_counters.txt` | minicom 腳本範例：定時送 counters 並記錄輸出 |

### DQA / 測試自動化

| 目錄 | 說明 |
|---|---|
| `robot_dqa` | DQA Robot Framework 測試（Functionality Test、DUT image、環境配置等；最大子專案） |
| `docx_json_tools` | 自動產生 Word 測試文件 |
| `xlsx_to_pdf_report` | xlsx → PDF 測試報告（Jinja2） |
| `merge_excel_by_column` | Excel 按欄合併（py） |
| `os_flip` | 雙 OS 翻轉循環測試（Windows Server＋Ubuntu 同碟、UEFI Boot Override 一次切 OS；profile 驅動，含 sandbox 模擬與 ac_cycle） |
| `functional_test_catalog` | 功能測試目錄（catalog.json 80 項＋curation xlsx 303 項決定紀錄＋schema README） |
| `docx_report_tools` | python-docx 工具集（封面報告 GUI、分頁統計、重複節偵測、大綱層級、DOCX→JSON、標題萃取、封面標籤掃描） |
| `dqa_bom_classifier_rules` | DQA BOM AI＋專家規則混合分類（notebook＋規則引擎 py＋樣本 xlsx） |
| `dqa_bom_sorter_gemini` | Gemini BOM 分類排序（Colab notebook＋build 腳本） |
| `lab_pxe_215_rebuild` | PXE 網路開機主機重建（dnsmasq ProxyDHCP 兩階段＋iPXE＋Ubuntu/MemTest86+ netboot；災難恢復一鍵腳本，雙語 README，含實機驗證記錄） |
| `lab_clonezilla_imaging` | PXE 全磁碟 Clonezilla 精靈（發現／保存／還原無人值守預檢腳本＋磁碟序號守衛＋QEMU 正反驗證＋實機 save/restore 全綠；含還原 RUNBOOK 與 iPXE 選單模板；雙語 README；零憑證、現場值全部佔位符） |

### 其他工具 / 學習

| 目錄 | 說明 |
|---|---|
| `md5_verify` | MD5 驗證（ps1 + sh 雙版本） |
| `se_tarball_4u60_4u90_linux` | 4U60/4U90 SE tarball 產生腳本 |
| `pdf_reader2` | PDF 讀取（py） |
| `system_info_checker` | 系統資訊檢查（py） |
| `aic_notes` | AIC 實驗室筆記（DQA_Host_MAC、機台記錄 j4u78-01／j4u108-01／sb201-vg、aic_login.sh；2026-12-26 自獨立 repo「AIC 筆記」整併） |
| `j2026_nvme_info_linux` | J2026 NVMe 資訊擷取（sh） |
| `misc_scripts/vastdata.txt` | vastdata 相關（2026-12-26 自 `run_vastdata/` 整併） |
| `print_time_linux` | 顯示時間（sh） |
| `misc_scripts/run.bash` | JBOF NVMe SSD 數量記錄 loop（bash，含時間戳） |
| `misc_scripts/set_1920x1080.sh` | CentOS 7.4 解析度設定（xrandr/gtf，放 /etc/profile.d） |
| `local_datetime_win` | 取本機日期時間 ISO 格式（bat，wmic） |
| `misc_scripts/interactive_console_output.xml` | Robot Framework Interactive Console 輸出範例（vscode extension 產） |

> 練習／個人文件（抽獎、WASM、Sphinx、Tkinter、選單示例、樂趣優先、舊快照）原在 `archive/`，2026-12-27 第九回合整包搬出 repo，改由 repo `luke1987515/box-turtle-archive` 收存（公開；客戶報告樣本已移除、history 重寫），不隨本 repo 發布。

## 環境說明

腳本對應的測試環境不固定（Windows Server + CentOS 機台，會隨測試案遷移）。
目錄名已於 2026-12-26 統一為小寫 snake_case＋範圍前綴＋平台後綴（對照表見文末）；**腳本內的 IP / BMC 位址可能是舊的，使用前請先確認**。

## 舊名→新名對照表（2026-12-26 命名統一）

| 舊名 | 新名 |
|---|---|
| `AIC` | `aic_notes` |
| `DQA_BOM_AI_Classifier_With_Expert_Rules` | `dqa_bom_classifier_rules` |
| `EBOD_4U88_VIB_fio` | `ebod_4u88_vib_fio_linux` |
| `EBOD_RVI` | `ebod_rvi_linux` |
| `Expander_Uptime_Logger` | `expander_uptime_logger_win` |
| `Get-DiskChassisMap` | `jbod_disk_chassis_map` |
| `Get-HostInfo` | `host_info_win` |
| `HDD_RVI_Test_PowerShell` | `hdd_rvi_test_win` |
| `IOmeter_bat_tool` | `iometer_runner_win` |
| `J2026-01-G5` | `j2026_nvme_info_linux` |
| `JBOD_BMC_DC_Cycle_PowerShell_Script` | `jbod_bmc_dc_cycle_win` |
| `JBOD_DUAL_EXP_AC_cycle` | 整併入 `jbod_dual_exp_ac_cycle`（第六回合） |
| `JBOD_DUAL_EXP_AC_cycle_Linux` | 整併入 `jbod_dual_exp_ac_cycle`（第六回合） |
| `JBOD_DUAL_EXP_AC_cycle_Linux(GPIOD7)` | 整併入 `jbod_dual_exp_ac_cycle/ac_cycle_loop_gpiod7.sh`（第六回合） |
| `JBOD_Disk_Power_Controller_Tool` | `jbod_disk_power_ctrl_win` |
| `JBOD_Enable_Disable_Smart_FAN_Set_duty` | `jbod_smart_fan_duty_win` |
| `JBOD_LED_Behavior` | `jbod_led_behavior` |
| `JBOD_ONOFF` | `jbod_onoff_win` |
| `LCUS-1_CH340T_USB_powered_relay` | `lcus1_ch340t_relay_win` |
| `OS_rebooter_script` | `os_rebooter_win` |
| `RVI_fan_sweep_iometer` | `rvi_fan_sweep_iometer_linux` |
| `Read_E1S_Temp` | `e1s_temp_read_linux` |
| `SES_Lighting_Signal_Test_AIC-DQA` | `jbod_ses_led_test_win` |
| `Scsi_Device_Scan` | `scsi_device_scan_win` |
| `Set_JBOD_HDD_Power_Off_On_ipmitool` | `jbod_hdd_power_ipmitool_win` |
| `Verify-MD5_PowerShell_LinuxBash` | `md5_verify` |
| `Windows_fio_Stress_HDD_PowerShell` | `fio_hdd_stress_win` |
| `Zelus_fan_lock_iometer_bat` | `zelus_fan_lock_iometer_win` |
| `___rc_count_Script` | `rc_count_linux` |
| `ac_temp_protect_Linux_Bash` | `ac_temp_protect_linux` |
| `compare_bmc_time` | `bmc_time_compare_linux` |
| `disk_ctrl_script_PowerShell` | `disk_cache_ctrl_win` |
| `disk_led_tool_10_4` | `disk_led_v10_4_linux` |
| `fio 半自動2.0` | `fio_semi_auto_v2_linux` |
| `gemini-bom-sorter` | `dqa_bom_sorter_gemini` |
| `generate_dd_file` | `dd_file_gen_linux` |
| `get_EXP_console_linux` | `exp_console_linux` |
| `get_EXP_console_with_check_counters_linux` | 整併入 `exp_console_linux/`（第六回合） |
| `get_IPMI_SDR_info` | 整併入 `ipmi_sdr_tools/`（第六回合） |
| `get_RVI_icf_auto` | 整併入 `rvi_icf_win/`（第六回合） |
| `get_local_date_time_win` | `local_datetime_win` |
| `get_system_sd_list_linux` | `system_sd_list_linux` |
| `ipmi_sdr_analysis` | 整併入 `ipmi_sdr_tools/`（第六回合） |
| `loop_AC_get_sel_elist_win` | `ac_loop_sel_elist_win` |
| `loop_ipmi_sdr` | 整併入 `ipmi_sdr_tools/`（第六回合） |
| `make_4U60_SE_4U90_SE_tarball_script` | `se_tarball_4u60_4u90_linux` |
| `make_cache_off` | 整併入 `disk_cache_ctrl_win/`（第七回合） |
| `make_disk_online` | 整併入 `disk_cache_ctrl_win/`（第七回合） |
| `minicom_get_exp_info` | `minicom_exp_info_linux` |
| `print_time` | `print_time_linux` |
| `pydocx_docx` | `docx_report_tools` |
| `python_word` | `docx_json_tools` |
| `python_xlsx_to_pdf_good_to_go` | `xlsx_to_pdf_report` |
| `run_RVI_icf_auto` | 整併入 `rvi_icf_win/`（第六回合） |
| `set_bmc_time` | `bmc_time_set` |
| `sg_HDD_off` | 整併入 `jbod_disk_power_ctrl_win/sg_HDD_off.bat`（第五回合目錄刪除） |
| `sol_screen_all_EXP` | `sol_screen_all_exp_linux` |
| `zv2_temp_ac_cycle_loop_Linux_Bash` | `zv2_temp_ac_cycle_loop_linux` |
| `相容性測試_bat_檔` | `jbod_compat_test_win` |
| `run_vastdata/` | （整併入 `misc_scripts/`，目錄刪除） |

未列出的目錄名稱未變。`MIGRATED_FROM.md` 等歷史紀錄檔內的舊 repo 名不改；目錄內檔案名稱維持原樣。
