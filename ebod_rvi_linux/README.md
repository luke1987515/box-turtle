# ebod_rvi_linux

eBOD HDD RVI（隨機讀 IOPS）測試腳本（Linux，fio）。

## 檔案

- `FIO_RVI_linux_1205.sh`：主腳本。流程：掃描系統碟（自動排除 OS 碟、USB、NVMe/mmcblk）→ 依介面關閉 write cache（SATA 用 `hdparm -W0`、SAS 用 `sdparm`）→ 對目標 HDD 跑 fio RVI 測試。
- `HDD_base.csv`：各 SN 的基準 IOPS 對照表（目前含 ST1000NX0423=128.8、ST1000NX0313=60.2），量測結果與此比較判定。

## 使用

1. 確認 fio、hdparm、sdparm 已安裝。
2. 修改腳本內 BMC/fio 參數（如有需要）後執行：`./FIO_RVI_linux_1205.sh`

## 注意

- 直接對_block 裝置讀寫，確認目標碟無資料需求。
- 新碟型量測後請把基準值補進 `HDD_base.csv`。
- 相關工具：`hdd_rvi_test_win`（Windows 版）、`rvi_fan_sweep_iometer_linux`（Iometer RVI sweep）、`fio_hdd_stress_win`。