# se_tarball_4u60_4u90_linux

4U60_SE/4U90_SE 韌體 tarball 打包腳本（Linux）。

## 檔案

- `make_4U60_SE_4U90_SE_tarball_script.sh`：把 `4U60_SE_4U90_SE_FW/` 內的 Edge/Hub 韌體檔檢查→重新命名（加 Edge0/Edge1/Edge2 字尾）→複製到 `NEW/`→打包成 `4U60_SE_4U90_SE.tar`。執行前檢查 Edge fw/mfg 檔是否存在（版本不符會報 Not found）。
- 頂部 `VER=3A63`（Edge FW）、`HUBVER=3A62`（Hub FW）——**換韌體版本時改這裡**。

## 來源

Sheirr 請峰哥製作之初版；Luke 2024-05-16 加防呆操作（資料夾不存在自動建、檔案存在性檢查）。

## 使用

1. 把韌體原始檔放進腳本同資料的 `4U60_SE_4U90_SE_FW/`。
2. 核對/修改 VER、HUBVER。
3. `./make_4U60_SE_4U90_SE_tarball_script.sh`

## 注意

- 輸出 tar 供 SE（Single Edge？）升級流程使用，打包前確認 Edge0/1/2 三份命名正確。