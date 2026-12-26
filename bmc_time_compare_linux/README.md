# bmc_time_compare_linux

比較 Host 系統 UTC 時間與 BMC 時間（單次比對，非迴圈）。

## 檔案

- `compare_bmc_time.sh`：取本機 `date -u` 與 BMC `ipmitool sel time get`（lanplus），兩者字串比對；不同時計算並輸出差距秒數。

## 使用

1. 修改腳本頂部 IP / 帳號 / 密碼（預設 192.168.11.11 / admin / CHANGE_ME 為佔位符）。
2. `./compare_bmc_time.sh`

## 注意

- 需要 ipmitool。
- 若要用於長期漂移觀察，請自行加迴圈（本腳本為單次快照）。