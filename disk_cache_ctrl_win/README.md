# disk_cache_ctrl_win

磁碟 Write Cache 開關/檢查＋磁碟 online/offline 工具組（Windows，PowerShell 為主）。

## 檔案

- `dskcache.zip`：內含 `dskcache.exe`（磁碟 write cache 查詢/設定工具），**使用前先解壓到本資料夾**。
- `make_cache_off.ps1`：對所有非系統碟（自動排除 AMI Virtual / Virtual Disk 虛擬裝置）關閉 write cache。
- `check_cache_off.ps1`：檢查所有非系統碟 cache 是否為 disabled，逐碟顯示 PASS/FAIL 與總結果。
- `make_disk_online.ps1`：非系統碟解除唯讀→上線→有分割區則 Clear-Disk→初始化 MBR。
- `make_disk_online_faster.ps1`：同上但已是乾淨 MBR 且無分割區的碟跳過清除。
- `make_disk_online_only.ps1`：只把離線碟上線，不清除。
- `make_disk_offline.ps1`：把線上非系統碟設為離線。
- `make_disk_online.bat` / `make_disk_offline.bat` / `make_cache_off.bat`：較舊的 wmic＋diskpart 版本（功能同.ps1，保留供參考）。
- `*.txt`（check_cache_off.txt、make_cache_off.txt、make_disk_online.txt、make_disk_offline.txt）：舊版腳本文字備份，**無虛擬碟排除_filter，僅供參考，勿直接執行**。

## 使用

1. 解壓 `dskcache.zip` 使 `dskcache.exe` 與 .ps1 同資料夾。
2. 以系統管理員許可權執行 PowerShell，直接跑對應 .ps1。

## 注意

- .ps1 會排除系統碟與虛擬磁碟，但操作前仍建議先 `Get-Disk` 目視確認。
- 若封鎖執行原則：`Set-ExecutionPolicy -Scope Process Bypass`。