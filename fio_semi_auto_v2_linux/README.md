# fio_semi_auto_v2_linux

fio 半自動 2.0：互動選參數→自動產生 fio.cfg→對全碟跑 fio（Linux）。

## 檔案

- `fio 半自動2.0/使用方式.txt`：各腳本差異說明（**先讀這個**）。
- `fio_new_CH.sh` / `fio_new_CH_log.sh`：中文版半自動——選測試模式（write/read/randwrite/randread/rw/readwrite/randrw）、IO 大小、時間，可指定跳過系統碟；_log 版會存 LOG。
- `fio_new_EN.sh`：英文版同上。
- `fio_CH.sh` / `fio_EN.sh`：較早版半自動（4 種模式）。
- `fio_EMI.sh` / `fio_EMI_2.sh`：全碟自動循序讀（EMI 版排除 sda；_2 版排除 lsblk 第一顆、5 秒後直接跑）；跑前顯示碟清單要求 yes/no 確認。
- `fio_new_CH_multipath.sh`：對 multipath（dm-）裝置做寫入壓力測試；需 root，要求輸入 `DESTROY` 才算確認（會抹資料）。
- `fio.cfg` / `設定檔參考.cfg`：產出範本與註解參考（NVMe 23 碟 read 128k 100h 範例）。
- `stress_mpath.fio`：multipath 22 碟寫入 180s 範例。
- `HD_list.dat`：碟清單暫存檔（腳本執行時自動產生）。

## 使用

```bash
cd "fio 半自動2.0"
chmod +x fio_new_CH.sh
./fio_new_CH.sh
```

## 注意

- 全部對裸裝置讀寫，執行前看清碟清單確認，系統碟絕對不能入列。
- multipath 版具破壞性（DESTROY 確認機制）。