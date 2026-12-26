# fio_script

全碟 fio 批次測試＋terse CSV 輸出（Windows .bat / Linux .sh 成對，2020 年舊版）。

## 檔案

- `fio_script.bat` / `fio_script.sh`：產生 fio job 對所有非開機碟跑測試，結果輸出為帶時間戳的 `results_<日期>.csv`（terse_version_3 分號欄位格式，可直接餵 Excel/分析腳本）。執行前會清掉舊 .fio/.log。
- `fio_script_find_disk.bat`：前置小工具——用 wmic 列出所有 diskdrive Index、排除 Bootable=True 的系統碟，產生待測清單（供確認目標碟用）。

## 使用

1. 確認 fio 在 PATH（Windows 需 fio.exe）。
2. 先跑 `fio_script_find_disk.bat` 確認目標碟清單，再跑主腳本。

## 注意

- 對_block 裝置寫入，目標碟資料會被覆蓋。
- 較新的半自動工具見 `fio_semi_auto_v2_linux`、`fio_hdd_stress_win`。