# minicom_exp_info_linux

minicom .script 自動擷取 expander 版本/製造資訊（Linux，serial console）。

## 檔案

- `minicom_get_exp_info.script`：minicom capture script——連線後自動送 `rev`（韌體版本）與 `showmfg`（製造資訊），等待 `cmd >` prompt，最後 `killall -15 minicom` 結束。

## 使用

檔頭註解即用法：

```bash
minicom -b 38400 -D /dev/ttyS0 -S minicom_get_exp_info.script -C exp_info.log
```

（38400bps、/dev/ttyS0 依實際串列埠調整；輸出存 `exp_info.log`）

## 注意

- 需要 minicom 與串列埠連線（EXP console 通常走 BMC SOL 或直連 serial）。
- prompt 字串 `cmd >` 若機型不同要修改 script 內 expect 內容。