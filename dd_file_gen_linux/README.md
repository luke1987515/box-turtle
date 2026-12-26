# dd_file_gen_linux

批次 dd 抹除硬碟工具組（Linux）。⚠️ 具破壞性，對目標碟所有資料不可復原。

## 檔案

- `dd_Disk.sh`：主工具。自動偵測並排除系統碟與 USB 碟，對所有 `sd*` 碟平行 `dd if=/dev/zero` 抹除；每顆碟依 SN 命名 log 存於 `logs/`；背景保持 sudo 許可權避免中途跳密碼提示；Ctrl+C 會 trap 清除整個程序群組後安全退出。執行前列出目標清單（型號＋SN）並要求確認。
- `dd_Disk_2026-09-04.sh`：早期精簡版（無 log 資料夾、無 Ctrl+C trap），僅供參考。
- `hdd_status.sh`：逐碟 `smartctl -i` / `-H` 顯示型號與 self-assessment 健康狀態（需 smartmontools）。
- `read_line.sh` / `read_line_dd.sh`：小幫手——列出 lsblk 裝置／產生 dd 指令字串（不實際執行）。

## 使用

```bash
chmod +x dd_Disk.sh
sudo ./dd_Disk.sh
```

## 注意

- 抹除前務必用 `system_sd_list_linux` 或 lsblk 確認目標清單，防止誤殺系統碟。
- 抹除後建議接 `hdd_status.sh` 或 smartctl 確認健康狀態。