# jbod_hdd_power_ipmitool_win

經 BMC IPMI OEM 指令控制 JBOD 內 HDD 電源開/關（Windows，4U60 JBOD）。

## 檔案

- `Set_JBOD_HDD_Power_Off.bat`：先 `raw 0x3C 0x31` 讀 HDD status 存 `HDD_status.txt` 並顯示→統計狀態為 `01`（在位/上電）的 slot 數→逐 slot 下 `raw 0x3C 0x32 <slot> 0`（off）。
- `Set_JBOD_HDD_Power_On.bat`：同流程，統計 `04` 狀態後逐 slot 下 action=1（on）。

指令格式參考 BMC Release Note（ReleaseNote_JBOD_4U60_BMC.pdf）§1.2 IPMI OEM Command：0x3C/0x31 = Get HDD Status、0x3C/0x32 = HDD Power control（slot_num + action 0:off 1:on）。

## 使用

1. 修改腳本頂部 BMC_IP / BMC_Password（預設 192.168.11.11 / CHANGE_ME 佔位符）。
2. 需 ipmitool.exe 在 PATH。
3. 直接執行；執行前腳本會先顯示目前 HDD status 扇出核對。

## 注意

- slot 數量是從 status 輸出自動 count 的，換機型（非 4U60）先核對 status 格式。
- HDD 電源操作會影響正在進行的 IO，測試中程使用須先確認。