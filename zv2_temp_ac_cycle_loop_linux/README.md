# zv2_temp_ac_cycle_loop_linux

ZV2 溫控 AC cycle 長測（Linux，在 AC ON/OFF server 上執行，遠端控制 DUT 電源＋chamber 溫度連動）。

## 流程（腳本檔頭註解有完整版本，以腳本為準）

0. AC ON→等 TEMP_Sys_Inlet ≤ 10°C（chamber 低溫段 0°C）
1. 跑低溫迴圈 LOW_CYCLES 次（開關迴圈＋PCIe/NVMe 檢查＋SDR 記錄）
2. 保持 AC ON→等 TEMP_Sys_Inlet ≥ 35°C（chamber 高溫段）
3. 跑高溫迴圈 HIGH_CYCLES 次（編號重新從 1 起）
4. 收尾：AC ON→抓 SEL（依 record ID 分段：low 檔=低溫段、high 檔=高溫段）→終態預設 AC ON 供看機（END_AC=off 則斷電）

單段測試：LOW_CYCLES=0 跳過低溫段；HIGH_CYCLES=0 跳過高溫段。

## Log

- 低/高溫段各一份：`ZV2_temp_low_<開始時間>.txt` / `ZV2_temp_high_<開始時間>.txt`，同一時間戳配對。
- SEL 只在收尾抓一次（BMC 全量），依 record ID mark 分段寫入兩檔；跑前對每臺 BMC 做一次 `sel clear`（清他人殘留），測試期間不再清；mark 讀取失敗的 BMC fallback 全量 dump（log 有 WARN）。

## 保護機制（背景 watchdog，每 30s 輪詢兩臺 BMC 溫度）

- 任一 ≥ 50°C→警告 log（邊緣觸發不重複刷屏）
- 任一 ≥ 55°C→立即 AC OFF＋中止全場
- 讀不到溫度（BMC 未上線）=unknown：等待不算達標，保護不動作

## SSH bootstrap（開跑前自動）

金鑰對不存在→ssh-keygen 建（SSH_REKEY=1 強制重建，舊鑰備份 .bak）；每臺 DUT 先試免密，不在則 expect＋DUT_PASS 裝公鑰；失敗→互動詢問重試（SSH_RETRY_MAX 次）；全部成功才進測試。

## Degraded mode

DEGRADED_MODE=on（預設）：某臺 BMC 未上線時 per-machine 判定——OS 可達→DEGRADED 照跑 OS 腳本；OS 不可達→跳過該臺。

## 使用

在 AC server 上執行（需 ssh/expect/ipmitool）；參數（LOW_CYCLES/HIGH_CYCLES/DUT_PASS 等）見腳本頂部區塊。相關 skill：`zv2-ac-cycle`（部署/探測/坑）。

## 注意

- ZV2  fleet 已知：DUT RTC 慢 16~35 秒、server 時間 UTC——比對 log 時間軸時留意。
- 本腳本 43KB 為單檔完整實做，修改前先讀檔頭註解區塊。