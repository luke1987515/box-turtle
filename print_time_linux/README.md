# print_time_linux

SHA512 前置零搜尋實驗腳本（Linux）。

## 檔案

- `print_time.sh`：無窮迴圈對計數器 `i` 算 `sha512sum`，若雜湊前 4 字元為 `0000` 則輸出 FOUND＋完整雜湊值。檔內保留多組已註解的變體（`date -u -Ins`、`date +%s.%N`、sleep 0.992 等）——本質是時間/雜湊行為的實驗場，非生產工具。

## 使用

```bash
chmod +x print_time.sh
./print_time.sh
```

Ctrl+C 停止。找到目標字首會持續刷（break 被註解掉）。

## 注意

- 純 CPU 迴圈，長時間跑會吃滿一個核心。
- 字首 `0000`（16 bit）平均要 65536 次迴圈才命中一次，屬正常。