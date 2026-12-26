# Expander Uptime Logger

在長時間壓力測試（IOMeter/fio、常伴隨高溫環境）期間，輪詢 SAS expander 的 **uptime** 並記錄成 CSV——即使 Windows 儲存堆積把 I/O 重試吸收掉（IOMeter 錯誤計數保持 0），也能抓到供電異常導致的 expander **RESET**。單一 PowerShell 檔案、唯讀、不需要工作排程器；跑滿時長會自動停止。**v2** 針對監控迴圈無聲停擺的兩大成因（CLI 呼叫卡死、主控台點按凍結）加固——見下文「v2 加固」段。

## 為什麼記 uptime（而非 IOMeter 錯誤計數）

- expander reset 通常被儲存堆積的重試機制吸收（Event 153「IO operation ... was retried」）：I/O 是「延遲完成」而不是「失敗」，IOMeter 的錯誤計數保持 **0**——I/O 資料裡只會看到 IOPS 停擺／延遲飆高。
- daisy-chain 的 JBOD（HBA → 機箱 A → 機箱 B）下，機箱 A 的 reset 會連帶拖垮機箱 B 的碟，I/O 資料分不清事件歸屬哪片機箱。
- 各 expander 的 **uptime** 才是乾淨的指標＋歸因：哪一片的 uptime 掉了，就是那片被 reset。本 logger 在偵測到下降的瞬間標記 `status=RESET`。

## 記錄什麼

每 `$IntervalMin` 分鐘（預設 10），對每片設定的 expander：

- `scrtnycli_x64.exe -i <id> cli date` → 「Current expander uptime is X days, Y hours, Z minutes, W seconds」→ 解析成 `uptime_sec`。最多重試 5 次——高 I/O 負載下 expander CLI 大約 3 次中 1 次成功。每次嘗試都受硬超時（`-CliTimeoutSec`，預設 15 秒）約束，卡住會直接 kill。
- IOMeter／Dynamo 程序存活（`iometer_alive` / `dynamo_alive`）——防止壓力測試中途死掉造成假 PASS。
- `status`：`ok`／`RESET`（uptime 比上一筆有效值下降）／`timeout`（CLI 超過 `-CliTimeoutSec` 沒返回；已 kill、迴圈繼續）／`unparsed:<片段>`（CLI 有返回但無法辨識——片段清洗後存入供診斷）／`not_found`（找不到 ScrutinyCLI 程式）。讀值失敗的輪次照樣會記錄（`uptime_sec=-1`）——輪次不會遺失，且 `-1` 列永遠不會成為 RESET 比較基準。
- `logger_events.log`（側錄檔，同一資料夾）：`START`／`STOP`／`ERROR` 標記，讓重啟與停擺可追溯、又不動 CSV 欄位。

CSV（`uptime_log.csv`）：`machine_time, device_id, chassis, uptime_sec, uptime_raw, iometer_alive, dynamo_alive, status`

跑滿 `$DurationHours`（預設 96）會**自動停止**——不需要記得關它。

## v2 加固（2026-12-11）

原版（v1）logger 在實機上曾無聲停擺一次（程序活著、CSV 凍結約 14 小時）。v2 針對兩個最可能的成因加固，並提升可追溯性：

1. **CLI 硬超時**（`-CliTimeoutSec`，預設 15 秒）：每次 `scrtnycli` 呼叫都走 `Process.Start`＋`WaitForExit(ms)`＋`Kill`。卡死的呼叫再也凍不住迴圈；該列記為 `timeout`，下一輪繼續。
2. **啟動時關閉 QuickEdit 並回讀驗證**：QuickEdit 模式下點按主控台視窗會永久阻塞 `Write-Host`（經典的無聲凍結）。v2 用 `SetConsoleMode` 清掉該旗標並回讀確認；啟動時印出 `QuickEdit disabled+verified`（否則印 WARNING）。
3. **事件側錄** `logger_events.log`：START／STOP 標記＋錯誤 `trap` 記錄後**繼續執行**（瞬時錯誤永不結束程式）——96 小時無人值守跑得下去。
4. **失敗可診斷**：無法解析的 CLI 輸出會清洗後（≤70 字元、逗號換成 `;`）存入 `uptime_raw`，事後能把亂讀值與真正的 reset 區分開來。
5. **`-SmokeTest` 開關**：執行 QuickEdit 區塊、一次真實 CLI 讀值、以及強制超時 kill 路徑，然後不寫入任何記錄就結束。部署到新測試機後先跑一次。

## 需求

- Broadcom **ScrutinyCLI**（Windows 版 `scrtnycli_x64.exe`）——設定 `SCRUTINYCLI_DIR` 指向它的 `windows` 資料夾（或改腳本頂部的設定行）。
- 在受測主機上以 **Administrator** 執行。PowerShell 5.1+（內建；不需要模組）。

## 用法

```powershell
# 方式 A：環境變數
$env:SCRUTINYCLI_DIR = "C:\path\to\ScrutinyCLI8\windows"
.\Expander_Uptime_Logger.ps1

# 方式 B：改腳本頂部的設定行，然後
.\Expander_Uptime_Logger.ps1 -DurationHours 96 -IntervalMin 10 -CliTimeoutSec 15

# 驗證新部署（不寫入記錄、直接結束）：
.\Expander_Uptime_Logger.ps1 -SmokeTest
```

Log 資料夾：`UPTIME_LOG_DIR` 環境變數（預設 `C:\temp\expander_uptime_log`）。
提前停止：Ctrl+C 或關窗口。

## 設定 expander 對應

修改 `$expanders` 陣列——`device id → 機箱標籤` 的配對。找你的 expander DeviceId：

```powershell
scrtnycli_x64.exe --list              # DeviceId / Type (Expander) / WWID
scrtnycli_x64.exe -i <id> cli sensor  # 「Current Model:」告訴你是哪片機箱
```

## 注意事項（它跑在你的 session、不是服務）

- 測試期間**不要登出**——RDP 斷線 OK（process 會繼續跑）；關窗口或登出就會停。
- 重開機後不會自動復活——再跑一次即可；它 append 到同一份 CSV，RESET 判斷會接續。
- 高 I/O 負載下偶發 `timeout`／`unparsed` 列屬正常（expander CLI 忙）；重試迴圈會補掉大部分空檔，且無論如何該輪照樣記錄。
- **logger 執行中別用 Excel 開 `uptime_log.csv`**——Excel 的檔案鎖會擋掉 append（被鎖期間的列會遺失）。要看就先複製一份到別處。

## PASS / FAIL 判定

跑完後：每片 expander 的 `uptime_sec` **全程單調上升**（沒下降、沒 `RESET`；`-1` 讀值失敗列跳過不計——它們不是讀值）＋ `iometer_alive` 全程 `yes` ＝ **PASS**。任何下降／`RESET` ＝ 那片被供電 reset（**FAIL**）——log 精確指出哪片、何時。相鄰兩列 `uptime_sec` 忽然向上跳是 CLI 亂讀值、不是 reset——靠 `uptime_raw`（與 `unparsed:` 片段）就能辨識並剔除。

## Provenance

由 luke1987515（AIC/DQA）設計與驗證；在 AI agent 協助下開發（Hermes Agent by Nous Research；self-hosted Qwen model family——其他開發階段可能用過其他模型）。人類設計與驗證、AI 協助。

**驗證記錄：** 2026-12-10 於 36-disk／2-chassis daisy-chain JBOD 測試機進行實機 smoke 驗證：輪詢循環 PASS——兩片 expander 皆正確讀取（uptime 解析無誤）、CSV 欄位正確、IOMeter/Dynamo 存活偵測正常、自動停止驗證通過，FAIL_COUNT=0。v2 加固已於 2026-12-11 在同一台測試機上 smoke 驗證：QuickEdit 關閉驗證通過、負載中真實 expander CLI 讀值正常、強制超時 kill 正常——3/3 PASS，FAIL_COUNT=0；自 2026-12-11 起實機連續記錄中。公開副本不放實機 IP 或主機特定識別；logger 監控它所指向的那台測試機。
