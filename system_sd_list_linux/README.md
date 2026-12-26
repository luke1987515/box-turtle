# system_sd_list_linux

列出系統可用硬碟（自動排除 OS 碟，Linux）。

## 檔案

- `get_system_sd_list.sh`：從 lsblk 找含 boot 的裝置判斷 OS 碟→紅字顯示→列出系統內其餘所有 sd* 碟（排除 OS 碟本體與其分割區）。檔內保留註解掉的 dd 批次抹除示範（標記 DO NOT DO IT）。

## 使用

```bash
chmod +x get_system_sd_list.sh
./get_system_sd_list.sh
```

## 注意

- 純查詢不寫碟，安全；常做破壞性操作（dd/fio）前的第一步確認。
- 只列 sd* 碟；NVMe 碟需自行 `lsblk` 補充（腳本設計針對 SATA/SAS JBOD 環境）。