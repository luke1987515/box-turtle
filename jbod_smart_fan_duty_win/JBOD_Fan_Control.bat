@echo off
title AIC JBOD Fan Control Tool
setlocal EnableDelayedExpansion
cd /d "%~dp0"

:: ============================================================
::  AIC JBOD Fan Control Tool
::
::  Merged from:
::    - JBOD_Set Fan duty.bat
::    - JBOD_Enable_Disable Smart FAN.bat
::
::  Fixes vs. the two originals:
::    - Fan duty now applies to ALL AIC expanders found by
::      sg_scan (old script only acted on the last one)
::    - Smart FAN verification reads back each cooling element
::      separately (old script wrote both get results into one
::      temp file, so only Hub got verified)
::    - Removed the "del /Q *.tmp" wildcard delete - this tool
::      uses no temp files at all
::    - Typos fixed: Samrt to Smart, Seccess to Success
::    - Fan duty input is validated to be 1-7
::    - Added CLI mode for automation: disable / enable / duty N
::    - Auto-detects cooling elements per enclosure via
::      "sg_ses -p ed": CoolingElement00 / SysCoolingElement00 /
::      HubCoolingElement00 - only elements that exist are
::      configured, missing ones are reported as skipped
::
::  Usage:
::    JBOD_Fan_Control.bat             interactive menu
::    JBOD_Fan_Control.bat disable     disable Smart FAN on all enclosures
::    JBOD_Fan_Control.bat enable      enable Smart FAN on all enclosures
::    JBOD_Fan_Control.bat duty N      set fan duty N=1-7 on all enclosures
::
::  Exit codes: 0=OK   1=usage error   2=no AIC expander found
::              3=expanders found but no supported cooling element
:: ============================================================

:: Check dependencies (prefer local exe, fallback to PATH)
set "SG_SCAN=sg_scan"
set "SG_SES=sg_ses"
if exist "sg_scan.exe" set "SG_SCAN=.\sg_scan.exe"
if exist "sg_ses.exe" set "SG_SES=.\sg_ses.exe"

:: ---------------- mode dispatch ----------------
if not "%~1"=="" goto CLI

:MENU
cls
echo ===================================================
echo              AIC JBOD Fan Control Tool
echo ===================================================
echo   [1] Disable Smart FAN
echo   [2] Set Fan duty   7,6,5,4,3,2,1
echo   [3] Enable Smart FAN
echo   [0] Exit
echo ===================================================
set "Choice="
set /p Choice=Select action (0-3): 
if "%Choice%"=="1" goto SF_MENU_DISABLE
if "%Choice%"=="2" goto SF_MENU_DUTY
if "%Choice%"=="0" goto EXIT
if "%Choice%"=="3" goto SF_MENU_ENABLE
echo.
echo   Error: Please enter a number between 0 and 3.
pause
goto MENU

:SF_MENU_DISABLE
call :SMARTFAN_OP Disable set 1
echo.
pause
goto MENU

:SF_MENU_DUTY
set "DUTY="
set /p DUTY=Input Fan duty 1-7: 
call :CHECK_DUTY
if errorlevel 1 (
    echo.
    echo   Error: invalid duty. Please enter a number from 1 to 7.
    pause
    goto MENU
)
call :SET_FAN_DUTY
echo.
pause
goto MENU

:SF_MENU_ENABLE
call :SMARTFAN_OP Enable clear 0
echo.
pause
goto MENU

:EXIT
echo.
echo   Exiting Tool...
timeout /t 2 >nul
exit /b 0

:: ---------------- CLI mode ----------------
:CLI
if /i "%~1"=="disable" goto CLI_DISABLE
if /i "%~1"=="enable"  goto CLI_ENABLE
if /i "%~1"=="duty"    goto CLI_DUTY
if /i "%~1"=="help"    goto USAGE
if /i "%~1"=="/?"      goto USAGE
echo.
echo   Error: unknown command. Use "help" to see usage.
exit /b 1

:USAGE
echo.
echo   Usage:
echo     JBOD_Fan_Control.bat          interactive menu
echo     JBOD_Fan_Control.bat disable  disable Smart FAN on all enclosures
echo     JBOD_Fan_Control.bat enable   enable Smart FAN on all enclosures
echo     JBOD_Fan_Control.bat duty N   set fan duty N=1-7 on all enclosures
echo.
echo   Cooling elements are auto-detected per enclosure
echo   (CoolingElement00 / SysCoolingElement00 / HubCoolingElement00).
echo.
echo   Exit codes: 0=OK  1=usage error  2=no AIC expander found
echo               3=no supported cooling element on any expander
echo.
exit /b 0

:CLI_DISABLE
call :SMARTFAN_OP Disable set 1
set "RC=%errorlevel%"
exit /b %RC%

:CLI_ENABLE
call :SMARTFAN_OP Enable clear 0
set "RC=%errorlevel%"
exit /b %RC%

:CLI_DUTY
set "DUTY=%~2"
call :CHECK_DUTY
if errorlevel 1 (
    echo.
    echo   Error: duty requires a number from 1 to 7.
    echo   Example: JBOD_Fan_Control.bat duty 5
    exit /b 1
)
call :SET_FAN_DUTY
set "RC=%errorlevel%"
exit /b %RC%

:: ---------------- subroutines ----------------

:: CHECK_DUTY - errorlevel 0 when %DUTY% is 1-7, else 1
:: Uses delayed expansion (!DUTY!) so raw user input is never re-parsed.
:CHECK_DUTY
set "OK=0"
if not "!DUTY:~1!"=="" exit /b 1
for %%v in (1 2 3 4 5 6 7) do if "!DUTY!"=="%%v" set "OK=1"
if "%OK%"=="1" exit /b 0
exit /b 1

:: SET_FAN_DUTY - apply %DUTY% to every auto-detected cooling element
:: of ALL AIC expanders
:SET_FAN_DUTY
cls
echo ====================
echo   Set Fan duty = %DUTY%  (all AIC enclosures)
echo ====================
echo.
set "FOUND=0"
set "APPLIED_ANY=0"
for /f "tokens=1" %%i in ('%SG_SCAN% -s ^| findstr "AIC"') do (
    set "FOUND=1"
    call :DUTY_ONE_DEV "%%i"
)
if "!FOUND!"=="0" (
    echo.
    echo   [ERROR] No AIC expander detected. Please check the JBOD connection.
    echo.
    exit /b 2
)
if "!APPLIED_ANY!"=="0" (
    echo.
    echo   [WARNING] No supported cooling element found on any expander.
    echo.
    exit /b 3
)
exit /b 0

:: DUTY_ONE_DEV - %1=device token. Set fan duty on every cooling
:: element present on that device (auto-detect via "sg_ses -p ed").
:DUTY_ONE_DEV
set "DEV=%~1"
echo ====================
echo   Enclosure : "!DEV!"
echo --------------------
set "APPLIED=0"
for %%D in (CoolingElement00 SysCoolingElement00 HubCoolingElement00) do (
    %SG_SES% -p ed !DEV! 2>nul | findstr /C:"descriptor: %%D" >nul
    if not errorlevel 1 (
        set "APPLIED=1"
        set "APPLIED_ANY=1"
        echo   run: %SG_SES% --descriptor=%%D --set 3:2:3=%DUTY% !DEV!
        %SG_SES% --descriptor=%%D --set 3:2:3=%DUTY% !DEV!
    ) else (
        echo   [%%D] not present - skipped
    )
)
if "!APPLIED!"=="0" echo   [Warning] no matching cooling element found on !DEV!.
echo ====================
echo.
exit /b 0

:: SMARTFAN_OP - %1=Operation name  %2=operator clear/set  %3=expected get value
:: Auto-detects cooling elements per enclosure; only the ones that
:: exist are configured and verified.
:SMARTFAN_OP
set "OPERATION=%~1"
set "SF_OP=%~2"
set "SF_EXP=%~3"
cls
echo ====================
echo   %OPERATION% JBOD Smart FAN  (all AIC enclosures)
echo ====================
echo.
set "FOUND=0"
set "APPLIED_ANY=0"
for /f "tokens=1" %%i in ('%SG_SCAN% -s ^| findstr "AIC"') do (
    set "FOUND=1"
    call :SF_ONE_DEV "%%i"
)
if "!FOUND!"=="0" (
    echo.
    echo   [ERROR] No AIC expander detected. Please check the JBOD connection.
    echo.
    exit /b 2
)
if "!APPLIED_ANY!"=="0" (
    echo.
    echo   [WARNING] No supported cooling element found on any expander.
    echo.
    exit /b 3
)
exit /b 0

:: SF_ONE_DEV - %1=device token. Apply Smart FAN op to every cooling
:: element present on that device, then verify read-back.
:SF_ONE_DEV
set "DEV=%~1"
echo ====================
echo   Enclosure : "!DEV!"
echo --------------------
set "APPLIED=0"
for %%D in (CoolingElement00 SysCoolingElement00 HubCoolingElement00) do (
    %SG_SES% -p ed !DEV! 2>nul | findstr /C:"descriptor: %%D" >nul
    if not errorlevel 1 (
        set "APPLIED=1"
        set "APPLIED_ANY=1"
        echo   run: %SG_SES% --descriptor=%%D --!SF_OP!=1:7:1 !DEV!
        %SG_SES% --descriptor=%%D --!SF_OP!=1:7:1 !DEV!
        call :VERIFY_ELEM %%D %%D !DEV! !SF_EXP!
    ) else (
        echo   [%%D] not present - skipped
    )
)
if "!APPLIED!"=="0" echo   [Warning] no matching cooling element found on !DEV!.
echo ====================
echo.
exit /b 0

:: VERIFY_ELEM - %1=label %2=descriptor %3=device %4=expected value
:: Reads back 1:7:1 of one cooling element and reports Success/FAILED.
:VERIFY_ELEM
set "HIT=0"
for /f "tokens=1" %%a in ('%SG_SES% --descriptor=%~2 --get=1:7:1 %~3 2^>nul') do (
    if "%%a"=="0" set "HIT=1"
    if "%%a"=="1" set "HIT=1"
    if "%%a"=="%~4" echo   [%~1] GET 1:7:1 = %%a : %OPERATION% JBOD Smart FAN - Success
    if "%%a"=="0" if not "%%a"=="%~4" echo   [%~1] GET 1:7:1 = 0 : %OPERATION% JBOD Smart FAN - FAILED
    if "%%a"=="1" if not "%%a"=="%~4" echo   [%~1] GET 1:7:1 = 1 : %OPERATION% JBOD Smart FAN - FAILED
)
if "!HIT!"=="0" echo   [%~1] GET : no recognizable value in get output
exit /b 0