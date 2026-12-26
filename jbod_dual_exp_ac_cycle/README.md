# jbod_dual_exp_ac_cycle

JBOD AC cycle 迴圈（含雙 expander 機型；Windows .bat / Linux .sh）。

## 檔案

- `ac_cycle_loop_Pri.bat` / `ac_cycle_loop_Sec.bat`：Windows 主/從兩臺 JBOD 各跑一輪 300 迴圈：call `on.bat` 上電→`sg_scan -s` 找 "AIC" 確認 JBOD -ready（找不到就 1 秒重掃）→等 90 秒記錄→`diskpart /s list_disk.txt` 輸出磁碟狀態到 `log.txt`→call `off.bat` 斷電→等 60 秒→下一輪。Pri/Sec 差異在呼叫的繼電器連線/物件不同。
- `ac_cycle_loop.sh`：Linux 版——用 udevadm 找 pl2303/CH340 USB 串列埠，直接寫 `\xA0\x01\x00\xA1` 指令控制繼電器；`sg_scan -i`  grep "SAMo" 確認 JBOD -ready；計數 3 輪內記錄 log.txt。

## 使用

1. 依賴：`lcus1_ch340t_relay_win` 的 `on.bat`/`off.bat`（或 Linux 版 CH340 直控）、sg3_utils（sg_scan）、list_disk.txt（diskpart 指令檔，Windows 版）。
2. 修改迴圈次數/等待秒數直接編輯腳本（Pri/Sec 預設 301 輪、ON 等 90s、OFF 等 60s）。

## 注意

- 反覆AC斷電測試中，log.txt 逐輪追加，跑完記得收檔。
- 雙 expander 機型兩臺要分別跑 Pri/Sec，注意繼電器接的是哪一臺。