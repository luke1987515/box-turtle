# sol_screen_all_exp_linux

經 BMC SOL 逐臺讀取所有 Expander console 資訊（Linux，screen＋ipmitool raw）。

## 檔案

- `sol_screen_all_EXP.sh`：適用 J4078-01 與 J4078-02-04X。流程：清舊 screen session→`ipmitool raw 0x3C 0x40 0x00` 把 BMC SOL 切到 EXP_hub（舊機型 J4078-01 用 `0x36 0x54`，2024-03-27 改版）→迴圈 num=0~4 逐臺（EXP_hub、Edge0~3）：sol deactivate→raw 切換 SOL 連線物件→screen 連線擷取→彙總寫 `zone.txt`（每輪先砍舊檔重建）。CmdDelayTime/ExpDelayTime 控制 ipmitool 與 EXP 反應間隔（預設各 1 秒）。

## 使用

1. 修改腳本內 BMC IP（預設 192.168.11.11）與 BMC_Passwd（CHANGE_ME 佔位）。
2. 需 ipmitool、screen。
3. `./sol_screen_all_EXP.sh`

## 注意

- SOL 切換 raw 指令機型相關：J4078-01=0x36/0x54、J4078-02-04X=0x3C/0x40，腳本內註解保留舊寫法。
- 擷取期間不要手動動 screen session，否則 zone.txt 內容會亂。
- 作者 luke.chen，CC0，2021 初版、2024 改版。