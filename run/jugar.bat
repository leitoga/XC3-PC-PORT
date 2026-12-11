@echo off
setlocal
cd /d "%~dp0"
set "XC_EXE=..\build\boot-win\xc3_boot.exe"
if not exist "%XC_EXE%" set "XC_EXE=xc3_boot.exe"
if not exist "%XC_EXE%" (
  echo ERROR: xc3_boot.exe not found. Please run Xenoblade3-Installer.exe first.
  pause
  exit /b 1
)
if not exist "save" mkdir "save"
for %%I in ("..") do set "PORT_ROOT=%%~fI"
set "XC2_301_BOOTPARAM=1"
set "XC2_301_VAMM=1"
set "NXRT_FS_SAVE_DIR=%CD%\save"
set "NXRT_INI=%CD%\nxrt.ini"
if not defined NXRT_AUDIO_SINK set "NXRT_AUDIO_SINK=auto"
"%XC_EXE%" --exefs "%PORT_ROOT%\dump\exefs" --gfx window %*
if errorlevel 1 (
  echo.
  echo xc3_boot.exe exited with error code %ERRORLEVEL%. Check run\xc3_boot.log for details.
  pause
)
