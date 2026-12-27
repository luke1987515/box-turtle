
# Install Chocolatey
```
Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))
```
# Install python
```
choco install python
```
```
choco install git
```
```
choco install vscode
```
# pip upgrade pip
```
python -m pip install --upgrade pip
```
# pip upgrade all
Windows
```
pip freeze | %{$_.split('==')[0]} | %{pip install --upgrade $_}
```
linux
```
pip --disable-pip-version-check list --outdated --format=json | python -c "import json, sys; print('\n'.join([x['name'] for x in json.load(sys.stdin)]))" | xargs -n1 pip install -U

```

# Install 
```
pip install robotframework
```
```
pip install robotframework-seleniumlibrary
```
```
pip install selenium
```
```
pip install rpa
```
# Install Chrome 
```
wget -c https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
```
```
sudo dpkg -i google-chrome-stable_current_amd64.deb
```

---

# 工具下載（2026-12-27 第十回合起：工具本體不再隨 repo 附帶）

## Tera Term（serial 擷取：3.01 Redundant Power Module 等 suite 使用）

- 官方下載（OSDN 專案頁）：https://osdn.net/projects/ttssh2/releases/
  （專案站：http://teraterm.org ；GitHub 鏡像：https://github.com/TeraTermProject/teraterm/releases ）
- 或 Chocolatey：`choco install teraterm`（community 套件，版本可能落後官方）
- 本 repo 過去隨附 4.106；目前官方為 5.x。若 `exp_sensor.ttl` 擷取行為異常，
  可自 OSDN 歷史 release 改裝 4.106。
- 安裝後設定環境變數 `TERATERM_DIR` 指向安裝目錄（例：`C:\Program Files (x86)\Tera Term`）；
  robot suite 以此定位 `ttermpro.exe`，未設定時改用 PATH 中的 `ttermpro.exe`。
- 注意：`tool/teraterm-4.106/` 目錄現僅保留自製資產——`script/exp_sensor.ttl`
  （sensor 擷取 TTL script）與 `Collector/`（日誌收集器）。

## ipmitool（Windows）

- 官方（https://github.com/ipmitool/ipmitool ）只提供原始碼，**無 Windows 二進位**。
- 方式 A（建議）：以 Cygwin 自建。安裝 Cygwin 時選 devel 套件（gcc、make、autoconf、
  automake、libtool、openssl-devel、zlib-devel、libreadline-devel、libncurses-devel），
  下載原始碼後：

```
./bootstrap
./configure --enable-intf-lanplus
make
```

  將 `src/.libs/ipmitool.exe` 與 Cygwin `/bin` 的 `cygwin1.dll`、`cygcrypto*.dll`、
  `cyggcc_s-1.dll`、`cygz.dll`、`cygreadline*.dll`、`cygncursesw-*.dll` 放同一目錄。
- 方式 B：第三方預編譯版（非官方，自行評估風險），例如 1.8.18 Cygwin 建置：
  https://www.dannynieuwenhuis.nl/download-windows-ipmitool-exe-version-1-8-18/
- 取得 `ipmitool.exe` 後置於 PATH，或與腳本／robot suite 同目錄。
- Linux 端使用發行版套件（`yum install ipmitool`／`apt install ipmitool`），不受此次更動影響。
