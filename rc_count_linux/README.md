# rc_count_linux

開機自動記錄硬體狀態（rc.local 型啟動腳本，AC cycle/重開測試用）。

## 檔案

- `AIC_start.sh`：開機 sleep 20 秒後→讀 `/root/FILE` 計數並 +1 回寫→把以下資訊追加到 `/root/start.log`（每輪帶分隔線與日期）：
  - Memory：`dmidecode 17` 的 Range Size
  - HDD：`lsblk`
  - PCIe：固定 BDF（43:00.0、44:00.0、c1:00.0、c2:00.0、81:00.0 等）的 `lspci` 詳情＋`LnkCap/LnkSta`（連結速率/寬度協商結果）

## 使用

1. 放到目標機（如 initramfs hook 或 rc.local 鏈路），賦予執行許可權。
2. **BDF 位址是特定機型硬編碼**，換平臺要先 `lspci` 確認修改。
3. 計數檔 `/root/FILE` 不存在時首次執行會報錯，先 `echo 0 > /root/FILE`。

## 注意

- 用途：反覆 AC cycle 後比對每輪 log，確認 PCIe 裝置都回來、連結速率沒降級。
- 與 `rc_count` 類測試搭配：跑 N 輪 cycle→diff start.log 各輪區段。