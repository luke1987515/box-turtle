# jbod_led_behavior

JBOD 定位燈（Identify/LED）行為測試（Windows sg_ses＋Linux sg_map/sg_ses）。

## 檔案

- `4U24_LED_test.bat`：4U24 機型——對 enclosure `SCSI2:1,31,0` 的 Disk 元素逐一 `sg_ses --set` 點燈（1→24，Descriptor 補零格式 Disk001~Disk024），每燈停 1 秒後 `--clear` 熄燈；STATUS_LIST 含 16 組 element 位置定義。
- `J4078-01_LED_red_1sec_off_1sec.bat`：J4078-01——enclosure `SCSI3:6,16,0`，對 Disk001~Disk078 做「紅燈亮 1 秒→熄 1 秒」迴圈（:loop 無窮覆），每次 set/clear 後用 `sg_ses <enc> --descriptor=...` 回讀確認。
- `JBOD_LED.sh`：Linux 版——`sg_map -i | grep Edge` 找 expander 節點後做同樣 LED 測試（需 sg3_utils）。

## 使用

1. Windows 需 sg3_utils for Windows（sg_ses.exe 在 PATH）；Linux 需 sg3_utils（yum/apt install）。
2. enclosure ID 與 disk 數量依機型修改（4U24=24 顆、J4078-01=78 顆）。

## 注意

- LED 測試用於驗證定位燈與 SES element 對應關係，跑團前先用單顆確認 enclosure ID 正確。
- J4078 版是無間迴圈，要手動 Ctrl+C 停。