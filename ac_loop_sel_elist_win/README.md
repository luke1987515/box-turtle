# ac_loop_sel_elist_win

JBOD AC 迴圈＋每輪擷取 SEL elist（Windows，CH340T USB 繼電器控制電源）。

## 檔案

- `loop_AC_get_sel_elist.bat`：主迴圈。初始化（JBOD Power ON→BMC Power Restore Policy 設 always-off→always-on→sel clear）後迴圈：繼電器 on→等 120 秒 JBOD -ready→`ipmitool sel elist`→連同時間與計數寫入 `AC_Log`→sel clear→繼電器 off→等 30 秒。
- `CH340T_AC_on.bat` / `CH340T_AC_off.bat`：單發繼電器開/關電（hex 指令經 `certutil -decodehex` 轉二進位後 copy 到 COM 口），自動偵測 CH340 的 COM 埠。

## 使用

1. 裝 CH341SER 驅動、ipmitool.exe。
2. 修改 `loop_AC_get_sel_elist.bat` 頂部的 BMC_IP / BMC_Password（預設 192.168.11.11 / CHANGE_ME 為佔位符）。
3. 直接執行主迴圈 bat；單發開關電用兩支 CH340T bat。

## 注意

- 繼電器指令格式參考 `lcus1_ch340t_relay_win`（本資料夾兩支 CH340T bat 為其單發版副本）。
- 迴圈會反覆AC斷電，確認 BMC Power Restore Policy 設定正確再跑。