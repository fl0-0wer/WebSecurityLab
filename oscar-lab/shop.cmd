@echo off
setlocal
cd /d "%~dp0"
set "UV_OFFLINE=1"
set "PIP_NO_INDEX=1"
set "TEMP=%~dp0"
set "TMP=%~dp0"
set "PY=..\..\.websecurity-oscar\Scripts\python.exe"
if not exist "%PY%" (
 echo Missing local environment. See README.md. No downloads.
 exit /b 1
)
"%PY%" -B -X utf8 shop.py
set "result=%errorlevel%"
if /i not "%~1"=="--check" pause
exit /b %result%
