# exp_console_linux

擷取 Expander（g4Xdiagnostics）CLI error counters 並判定 PASS/FAIL（Linux，需 root）。

## 檔案

- `get_EXP_console.sh`：列出所有 WWID 開頭 50015b 的 expander，逐臺 reset counters→讀 counters→存 `counters_<WWID>.log`。
- `get_EXP_console_with_check_counters.sh`：同上但自動判定——清掉空白/非數字行後，逐 PHYID 檢查 4 個 error counter 是否全為 `00000000`：全零 → 綠字 PASS，否則紅字 FAIL 並列出數值。開頭會檢查是否 root、g4Xdiagnostics.x86_64 是否存在（來源路徑 `\\192.168.1.22\dqa-tools\G4XTOOLS`）。

## 使用

1. 把 `g4Xdiagnostics.x86_64` 放在腳本同資料夾。
2. `sudo su` 後執行對應腳本。

## 注意

- counter 需先 reset 再讀才有意義（第一支腳本有做，第二支直接讀現值判定）。
- 適合掛在長期壓力測試中定期檢查 PHY 錯誤成長。