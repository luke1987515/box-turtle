# box-turtle
# This project just for test.
git link: [https://github.com/luke1987515/box-turtle.git](https://github.com/luke1987515/box-turtle.git)

## 專案說明

AIC/DQA 相關測試腳本與工具集合。最早是 2018 年練習 Git 用的倉庫（當時只有
`IOmeter_bat_tool` 與 `JBOD_LED_Behavior` 兩個子專案），之後陸續把各測試環境
用到的 Batch / Bash / PowerShell / Python / Robot Framework 腳本放了進來。

> 部分目錄內附帶工具本體（`ipmitool.exe`、`sg_*.exe`、cygwin dll、`lxRW_x64`
> 等），僅供自己的測試機使用。

> 2026-12-26：整併 8 個獨立 repo 為子目錄（AIC 筆記、SES 燈號、JBOD 磁碟電源
> 控制、Smart FAN、HDD RVI、兩個 BOM AI 工具、python-docx 工具集）；來源與
> history 狀態見各目錄 `MIGRATED_FROM.md`。
>
> 2026-12-26（第二回合整理）：刪除 `__pycache__`／`*.bak`／無引用實驗複本（copy.robot、copy2.robot）等垃圾；根目錄 6 支散檔移入 `misc_scripts/`。
>
> 2026-12-26（第三回合整理）：練習／個人目錄（抽獎、WASM、Sphinx、Tkinter、選單示例、樂趣優先文件）移入 `archive/`；刪除與 `get_EXP_console_linux` 內容完全相同重複的 `get_EXP_console/`。
>
> 2026-12-26（小修）：`Windos_fio_Stress_HDD_PowerShell` 更正拼字為 `Windows_…`；刪除 python_word 5 個大 json（2 個可再生产物＋3 個與輸入樣本 byte-identical 的冗餘副本；3 個 `output.json` 為工具輸入樣本、保留）。

## 結構總覽

（2026-12-26 整理，71 個子目錄、713 檔；主要語言：Batch、Robot Framework、
Bash、PowerShell、Python）

### JBOD 機櫃 / 磁碟控制

| 目錄 | 說明 |
|---|---|
| `JBOD_Enable_Disable_Smart_FAN_Set_duty` | Smart FAN 啟用/停用、fan duty 設定（2026-12-26 自獨立 repo 整併；舊 2 檔快照目錄退役） |
| `JBOD_LED_Behavior` | LED 行為測試（4U24、J4078-01 等） |
| `SES_Lighting_Signal_Test_AIC-DQA` | SES 燈號測試（HA201-TP 自動＋24pcs 手動 bat；batch 時代原版，Robot Framework 版見 `robot_dqa`） |
| `JBOD_ONOFF` | 機櫃開關機（搭配 LCUS-1 relay） |
| `LCUS-1_CH340T_USB_powered_relay` | CH340T USB 供電 relay：driver 資訊、com port 取得 |
| `Set_JBOD_HDD_Power_Off_On_ipmitool` | 用 ipmitool 控制磁碟電源 on/off |
| `JBOD_Disk_Power_Controller_Tool` | JBOD 磁碟電源控制工具（bat 選單；sg_HDD on/off，含 78/108 機箱變體） |
| `disk_led_tool_10_4` | 磁碟 LED 工具（10.4 版） |
| `disk_ctrl_script_PowerShell` | 磁碟 write cache 檢查/設定（ps1） |
| `Get-DiskChassisMap` | Disk→JBOD chassis/bay 對應工具（Disk#/廠牌/型號/容量/機箱/bay/SN），smartctl 完整型號自動偵測（Windows ps1 / Linux py） |
| `make_cache_off` / `make_disk_online` | 快速切換 write cache / disk online-offline |
| `相容性測試_bat_檔` | 相容性測試 bat（write caching、156HDD offline/online） |
| `sg_HDD_off` | 用 sg 工具讓 HDD offline |
| `Scsi_Device_Scan` | SCSI 設備掃描 bat |
| `get_system_sd_list_linux` | 系統 SD 清單（linux） |

### AC / DC 上下電循環

| 目錄 | 說明 |
|---|---|
| `JBOD_DUAL_EXP_AC_cycle` | 雙 EXP AC cycle loop（Windows bat，Pri/Sec） |
| `JBOD_DUAL_EXP_AC_cycle_Linux` | 同上，Linux 版 |
| `JBOD_DUAL_EXP_AC_cycle_Linux(GPIOD7)` | GPIOD7 relay 版（附 lxRW_x64） |
| `JBOD_BMC_DC_Cycle_PowerShell_Script` | BMC DC cycle（PowerShell，帶 retry） |
| `loop_AC_get_sel_elist_win` | AC loop + SEL/elist 擷取（CH340T relay，Windows） |
| `zv2_temp_ac_cycle_loop_Linux_Bash` | ZV2 溫度保護 AC cycle loop（BMC SEL mark 方案） |
| `ac_temp_protect_Linux_Bash` | BMC 入口溫度保護：持續高溫切 AC、**不自動回電**（status / power-on / clean；雙語 README） |
| `OS_rebooter_script` | OS 重啟腳本（含 HDD 數量檢查） |
| `___rc_count_Script` | AIC_start.sh rc count 腳本 |

### RVI / 儲存壓力測試

| 目錄 | 說明 |
|---|---|
| `EBOD_RVI` | EBOD FIO RVI linux 腳本 |
| `EBOD_4U88_VIB_fio` | eBOD 4U88 88 顆碟同時整碟順序寫入 fio（raw block device、mount 守衛、背景執行＋每秒 BW 監控） |
| `HDD_RVI_Test_PowerShell` | HDD RVI 測試（PowerShell：掃描排除系統碟、關 write cache、FIO 隨機寫入與基準 IOPS 比較判定 Pass/Fail、CSV 報告） |
| `RVI_fan_sweep_iometer` | 風扇掃頻＋IOMeter RVI 分段自動化（preflight→13 階 PWM→4K/256K 雙場景→報告；Ubuntu 原生 IOMeter，含 icf 集） |
| `Zelus_fan_lock_iometer_bat` | 風扇鎖速＋IOMeter（Windows bat；OEM raw 指令鎖 chassis 風扇、13 階 PWM×雙場景、記錄 chassis/PSU 風扇轉速） |
| `get_RVI_icf_auto` | 擷取 RVI icf（bat） |
| `run_RVI_icf_auto` | 自動執行 RVI icf（bat，多版本） |
| `fio_script` | fio 腳本（bat/sh 雙版本） |
| `fio 半自動2.0` | fio 半自動工具 2.0（cfg/sh，多國語） |
| `Windows_fio_Stress_HDD_PowerShell` | Windows HDD fio 壓力測試（ps1；原名 Windos 拼字錯誤，2026-12-26 更正） |
| `IOmeter_bat_tool` | IOmeter 自動執行 bat 工具 |
| `Expander_Uptime_Logger` | 壓力測試中輪詢 SAS expander uptime→CSV、下降自動標 RESET（expander reset 監控、單檔 ps1、96h 自動停） |
| `generate_dd_file` | dd 檔案產生 + HDD wipe（`dd_Disk.sh`、`hdd_status.sh`） |

### BMC / IPMI / 偵測

| 目錄 | 說明 |
|---|---|
| `get_IPMI_SDR_info` | 擷取 IPMI SDR（bat） |
| `loop_ipmi_sdr` | 循環讀 IPMI SDR（bat） |
| `ipmi_sdr_analysis` | SDR 分析腳本 |
| `set_bmc_time` / `compare_bmc_time` | BMC 時間設定 / 比對 |
| `sol_screen_all_EXP` | SOL 截圖（all EXP） |
| `minicom_get_exp_info` | minicom 抓 EXP 資訊 |
| `get_EXP_console_linux` / `_with_check_counters_linux` | EXP console 擷取（Linux，含 counter 檢查版；內容完全相同重複的 `get_EXP_console/` 已刪） |
| `Read_E1S_Temp` | 讀 E1S 溫度 |
| `misc_scripts/127_BMC_data_reading_for_30_times` | BMC 讀值 30 次（bat） |
| `archive/bash_menu_list_example` / `archive/linux_bash_menu_list_example` | bash 選單示例（內含 ipmitool/sg 工具、BMC 密碼/時間 bat） |
| `Get-HostInfo` | 主機資訊（ps1） |
| `misc_scripts/ipmitool_reboot.sh` | ipmitool 循環讀 sel time / 資訊（bash） |
| `misc_scripts/minicom_script_counters.txt` | minicom 腳本範例：定時送 counters 並記錄輸出 |

### DQA / 測試自動化

| 目錄 | 說明 |
|---|---|
| `robot_dqa` | DQA Robot Framework 測試（Functionality Test、DUT image、環境配置等；最大子專案） |
| `python_word` | 自動產生 Word 測試文件 |
| `python_xlsx_to_pdf_good_to_go` | xlsx → PDF 測試報告（Jinja2） |
| `merge_excel_by_column` | Excel 按欄合併（py） |
| `os_flip` | 雙 OS 翻轉循環測試（Windows Server＋Ubuntu 同碟、UEFI Boot Override 一次切 OS；profile 驅動，含 sandbox 模擬與 ac_cycle） |
| `functional_test_catalog` | 功能測試目錄（catalog.json 80 項＋curation xlsx 303 項決定紀錄＋schema README） |
| `pydocx_docx` | python-docx 工具集（封面報告 GUI、分頁統計、重複節偵測、大綱層級、DOCX→JSON、標題萃取、封面標籤掃描） |
| `DQA_BOM_AI_Classifier_With_Expert_Rules` | DQA BOM AI＋專家規則混合分類（notebook＋規則引擎 py＋樣本 xlsx） |
| `gemini-bom-sorter` | Gemini BOM 分類排序（Colab notebook＋build 腳本） |
| `lab_pxe_215_rebuild` | PXE 網路開機主機重建（dnsmasq ProxyDHCP 兩階段＋iPXE＋Ubuntu/MemTest86+ netboot；災難恢復一鍵腳本，雙語 README，含實機驗證記錄） |
| `lab_clonezilla_imaging` | PXE 全磁碟 Clonezilla 精靈（發現／保存／還原無人值守預檢腳本＋磁碟序號守衛＋QEMU 正反驗證＋實機 save/restore 全綠；含還原 RUNBOOK 與 iPXE 選單模板；雙語 README；零憑證、現場值全部佔位符） |

### 其他工具 / 學習

| 目錄 | 說明 |
|---|---|
| `Verify-MD5_PowerShell_LinuxBash` | MD5 驗證（ps1 + sh 雙版本） |
| `make_4U60_SE_4U90_SE_tarball_script` | 4U60/4U90 SE tarball 產生腳本 |
| `pdf_reader2` | PDF 讀取（py） |
| `system_info_checker` | 系統資訊檢查（py） |
| `archive/simple_tkinter_gui` | Tkinter GUI 練習（py） |
| `J2026-01-G5` | J2026 NVMe 資訊擷取（sh） |
| `run_vastdata` | vastdata 相關 |
| `print_time` | 顯示時間（sh） |
| `misc_scripts/run.bash` | JBOF NVMe SSD 數量記錄 loop（bash，含時間戳） |
| `misc_scripts/set_1920x1080.sh` | CentOS 7.4 解析度設定（xrandr/gtf，放 /etc/profile.d） |
| `get_local_date_time_win` | 取本機日期時間 ISO 格式（bat，wmic） |
| `misc_scripts/interactive_console_output.xml` | Robot Framework Interactive Console 輸出範例（vscode extension 產） |
| `archive/luke8` / `archive/luke9` | WebAssembly helloworld 練習 |
| `archive/Ofun(樂趣優先)` | 「樂趣優先」文件 |
| `archive/新增資料夾` | 抽獎 bat |
| `archive/sphinx` | Sphinx 文件練習 |

## 環境說明

腳本對應的測試環境不固定（Windows Server + CentOS 機台，會隨測試案遷移）。
目錄名保留當時的命名；**腳本內的 IP / BMC 位址可能是舊的，使用前請先確認**。
