# system_info_checker

跨平臺系統資訊快速查詢（Python，demo 層級）。

## 檔案

- `system_info_checker.py`：印出作業系統（platform.system）、系統版本、處理器、當前目錄。

## 使用

```bash
python system_info_checker.py
```

## 注意

- 無第三方依賴，純標準庫；屬跨平臺腳本測試/示範性質。
- 需要完整硬體清單的話 Windows 用 `host_info_win`、Linux 用 `rc_count_linux` 的 lspci/dmidecode 組合。