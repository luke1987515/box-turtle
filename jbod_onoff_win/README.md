# jbod_onoff_win

JBOD 雙機 AC 開關機迴圈測試（Windows，CH340T USB 繼電器，互動參數版）。

## 檔案

- `JBOD ONOFF2.bat`：主腳本——執行前互動輸入：測試迴圈數（預設 300）、IP_PRI/IP_SEC（預設 192.168.11.50/51）、首次等待時間（預設 43200s）、AC ON 時間（120s）、AC OFF 時間（60s）；之後迴圈：call 繼電器 on.bat 上電→等待→記錄→off.bat 斷電→等待；錯誤寫 `error.log`。
- 繼電器控制腳本（on.bat/off.bat/get_CH340_com_port.bat）：見本 repo `lcus1_ch340t_relay_win/`（2026-12-27 第九回合：原本內嵌的 `LCUS-1_CH340T_USB_powered_relay/` 副本與之 byte 相同，已刪除；`JBOD ONOFF2.bat` 內 call 的是桌機絕對路徑 `C:\Users\Administrator\Desktop\JBOD ONOFF\...`，部署時需自行指向 relay 腳本位置）。
- `putty/download_weblink.txt`：Putty 下載連結參考。

## 使用

1. 裝 CH341SER 驅動，確認繼電器接對機器。
2. **注意路徑硬編碼**：腳本內 call 的是 `C:\Users\Administrator\Desktop\JBOD ONOFF\LCUS-1_CH340T_USB_powered_relay\on.bat`，換機器時要改路徑或保持相同目錄結構。
3. 直接執行，按提示輸入參數（空白=用預設值）。

## 注意

- 首次等待預設 43200s（12 小時）是長穩測試前的間隔，一般測試請改小。
- 雙機（PRI/SEC）分別控制，確認 IP 與繼電器對應關係。