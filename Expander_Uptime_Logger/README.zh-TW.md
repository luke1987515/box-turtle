# Expander Uptime Logger

在長時間壓力測試（IOMeter/fio、常伴隨高溫環境）期間，輪詢 SAS expander 的 **uptime** 並記錄成 CSV——即使 Windows 儲存堆積把 I/O 重試吸收掉（IOMeter 錯誤計數保持 0），也能抓到供電異常導致的 expander **RESET**。單一 PowerShell 檔案、唯讀、不需要工作排程器；跑滿時長會自動停止。

## 為什麼記 uptime（而非 IOMeter 錯誤計數）

- expander reset 通常被儲存堆積的重試機制吸收（Event 153「IO operation ... was retried」）：I/O 是「延遲完成」而不是「失敗」，IOMeter 的錯誤計數保持 **0**——I/O 資料裡只會看到 IOPS 停擺／延遲飆高。
- daisy-chain 的 JBOD（HBA → 機箱 A → 機箱 B）下，機箱 A 的 reset 會連帶拖垮機箱 B 的碟，I/O 資料分不清事件歸屬哪片機箱。
- 各 expander 的 **uptime** 才是乾淨的指標＋歸因：哪一片的 uptime 掉了，就是那片被 reset。本 logger 在偵測到下降的瞬間標記 `status=RESET`。

## 記錄什麼

每 `$IntervalMin` 分鐘（預設 10），對每片設定的 expander：

- `scrtnycli_x64.exe -i <id> cli date` → 「Current expander uptime is X days, Y hours, Z minutes, W seconds」→ 解析成 `uptime_sec`。最多重試 5 次——高 I/O 負載下 expander CLI 大約 3 次中 1 次成功。
- IOMeter／Dynamo 程序存活（`iometer_alive` / `dynamo_alive`）——防止壓力測試中途死掉造成假 PASS。
- `status`：`ok`／`fail`（重試後仍讀不到 CLI——expander 忙）／`RESET`（uptime 比上一筆有效值下降）。

CSV（`uptime_log.csv`）：`machine_time, device_id, chassis, uptime_sec, uptime_raw, iometer_alive, dynamo_alive, status`

跑滿 `$DurationHours`（預設 96）會**自動停止**——不需要記得關它。

## 需求

- Broadcom **ScrutinyCLI**（Windows 版 `scrtnycli_x64.exe`）——設定 `SCRUTINYCLI_DIR` 指向它的 `windows` 資料夾（或改腳本頂部的設定行）。
- 在受測主機上以 **Administrator** 執行。PowerShell 5.1+（內建；不需要模組）。

## 用法

```powershell
# 方式 A：環境變數
$env:SCRUTINYCLI_DIR = "C:\path\to\ScrutinyCLI8\windows"
.\Expander_Uptime_Logger.ps1

# 方式 B：改腳本頂部的設定行，然後
.\Expander_Uptime_Logger.ps1 -DurationHours 96 -IntervalMin 10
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
- 高 I/O 負載下偶發 `fail` 列屬正常（expander CLI 忙）；重試迴圈會補掉大部分空檔。

## PASS / FAIL 判定

跑完後：每片 expander 的 `uptime_sec` **全程單調上升**（沒下降、沒 `RESET`）＋ `iometer_alive` 全程 `yes` ＝ **PASS**。任何下降／`RESET` ＝ 那片被供電 reset（**FAIL**）——log 精確指出哪片、何時。

## Provenance

由 luke1987515（AIC/DQA）設計與驗證；在 AI agent 協助下開發（Hermes Agent by Nous Research；self-hosted Qwen model family——其他開發階段可能用過其他模型）。人類設計與驗證、AI 協助。

**驗證記錄：** 2026-12-10 於 36-disk／2-chassis daisy-chain JBOD 測試機進行實機 smoke 驗證：輪詢循環 PASS——兩片 expander 皆正確讀取（uptime 解析無誤）、CSV 欄位正確、IOMeter/Dynamo 存活偵測正常、自動停止驗證通過，FAIL_COUNT=0。公開副本不放實機 IP 或主機特定識別；logger 監控它所指向的那台測試機。