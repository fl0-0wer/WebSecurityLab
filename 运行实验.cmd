@echo off
cd /d "%~dp0"
python -B -X utf8 lab.py || goto failed
python -B -X utf8 -m unittest discover -v || goto failed
if /i not "%~1"=="--check" pause
exit /b 0
:failed
if /i not "%~1"=="--check" pause
exit /b 1
