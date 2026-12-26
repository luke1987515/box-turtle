# ipmi_sdr_tools

ipmitool SDR 量測/分析工具組（Windows .bat＋Linux .sh）。

## 檔案

- `get_IPMI_SDR_info.bat`：迴圈每 `sleeptime`（預設 4 秒）擷取一次 SDR（含 elist），寫入 `log_<IP>_<日期時間>.txt`。參數：`%1`=BMC IP（預設 localhost，可本機）、`%2`=間隔秒數。
- `loop_ipmi_sdr.bat`：最簡迴圈版——每 3 秒印一次 `sdr` 到螢幕（IP 硬編碼在腳本內，用前修改）。
- `ipmi_sdr_analysis_241226.sh`：Linux 分析版——互動輸入 IPMI Host/User/Pass（各 10 秒逾時用預設 192.168.11.11/admin/CHANGE_ME），執行 `sdr` 後產生 `ipmi_sdr_output.txt` 與標籤檔 `ipmi_sdr_labels.txt` 供比對分析（執行前自動清舊檔）。

## 使用

- Windows：`get_IPMI_SDR_info.bat 192.168.x.x 5`（IP 留空則走本機 localhost）。
- Linux：`./ipmi_sdr_analysis_241226.sh`（需同資料夾有 ipmitool）。

## 注意

- 長時間量測 SDR 適合搭配溫度/風扇變化測試觀察 sensor 飄移。
- 密碼預設為佔位符 CHANGE_ME，實際環境請修改。