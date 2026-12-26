# misc_scripts

零散工具集合（無統一主題，依檔案名辨識）。

## 檔案

- `127_BMC_data_reading_for_30_times`：批次檔（無副檔名）——迴圈 30 次讀 192.168.19.83 的 mc info＋sdr（ipmitool.exe），每次隔 1 秒。
- `ipmitool_reboot.sh`：無窮迴圈對 192.168.19.218（jdroot）讀 sel time/mc info/fru/sel list/power status 後 `power reset`——BMC 反覆重啟壓力觀察用。
- `run.bash`：JBOF NVMe SSD 數量監控——先存 base.txt（plink lspci），迴圈 300 次逐次 diff 比對，PASS/FAIL 寫 `log_<時間戳>.txt`；IP 經參數傳入（預設 192.168.0.41），需同資料夾有 plink。
- `minicom_script_counters.txt`：minicom script——每輪送 `counters` 讀 Phy Layer Error Counters，最長 360000 輪/36 萬秒逾時設計，輸出用 `-C` 指定。
- `set_1920x1080.sh`：CentOS 7.4 解析度/自動登入/GRUB timeout 設定筆記（大部分已註解，放 /etc/profile.d 用）。
- `vastdata.txt`：VastData Ceres 平臺指令備忘單（pcie_link_control、thermal_test、mlxconfig、MCU 更新等，純筆記非腳本）。
- `interactive_console_output.xml`：Robot Framework Interactive Console 的輸出樣本檔（參考用）。

## 注意

- 各檔案 IP/密碼多為舊環境殘留（CHANGE_ME 佔位），使用前逐一核對修改。
- `ipmitool_reboot.sh` 會不斷 power reset 目標 BMC，勿對正確執行的機器誤跑。