# jbod_compat_test_win

JBOD 相容性測試前置：大量 HDD online/offline/clean/MBR 初始化（Windows，diskpart 批次）。

## 檔案

- `disk_online.bat`：自動偵測 diskpart 磁碟總數，逐碟 offline→清 readonly→online→convert MBR（2020-12 版會偵測開機碟並跳過，避免清到系統碟）。
- `disk_online_24HDD.bat` / `disk_online_60HDD.bat` / `disk_online_84HDD.bat` / `disk_online_156HDD.bat`：固定數量的 online 版本（24/60/84/156 碟機型用）。
- `disk_offline_156HDD.bat`：156 碟全數 offline→清 readonly→online→clean→convert MBR。
- `disk_online_with_partition_24HDD.bat`：24 碟含分割區的 online 版。
- `ChangeWriteCaching/`：write cache 控制子工具——`dskcache.exe`、`read_cache_status.bat`（讀 cache 狀態）、`disk_online_with_cache_off.bat` / `disk_online_with_cache_on.bat`（online 時一併設 cache off/on）。

## 使用

1. 以系統管理員執行；固定數量版需確認碟數與檔名相符（24/60/84/156）。
2. 相容性測試典型流程：清碟（本工具）→ Iometer 跑測試（舊版腳本內有註解掉的 `iometer.exe /c "60HDD_test.icf"` 範例）。

## 注意

- `clean` 會清除磁碟分割區資料，確認目標機臺無系統碟在內。
- diskpart 逐碟操作耗時長（156 碟要跑一下子），屬正常。