# j2026_nvme_info_linux

J2026 平臺：經 BMC 取得 PCIe switch 上 add-on card NVMe 裝置資訊（Linux，sshpass）。

## 檔案

- `J2026_get_NVMe_info.sh`：兩段流程——
  1. SSH 到 BMC（預設 sysadmin@192.168.1.235）以 `gpiotool` 對 GPIO 128/129/137/138 操作（set-dir-low→set-dir-high→set-dir-input），重置/恢復 add-on card 的 GPIO 狀態。
  2. 把 `run_picocom.sh` scp 到 BMC /tmp 執行，經 picocom 對 serial console 下指令（rev、pcieportprop 等）取 PCIe switch 資訊。
- 腳本頭部註解保留舊版 while-read＋picocom 直接執行的寫法供參考。

## 使用

1. **`run_picocom.sh` 必須放在同資料夾**（腳本依賴它，檔頭註解有說明）。
2. 修改腳本內 BMC IP / 密碼（預設 CHANGE_ME 佔位符）。
3. 需安裝 sshpass。

## 注意

- BMC AC cycle 後 /tmp 會被清空，腳本每次會重新 scp run_picocom.sh。
- GPIO 操作有時序要求（low→high→input 各段間 sleep 1），勿任意修改順序。