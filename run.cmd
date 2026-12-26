@echo off
setlocal
cd /d "%~dp0" || goto failed
set "TEMP=%~dp0"
set "TMP=%~dp0"
set "PYTHONPATH="
set "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1"
python -B -X utf8 lab.py || goto failed
python -B -X utf8 -m unittest discover -v || goto failed
python -B -X utf8 flaskr-lab/demo.py || goto failed
if exist "%~dp0..\.websecurity-pytest\pytest\__init__.py" set "PYTHONPATH=%~dp0..\.websecurity-pytest"
cd flaskr-lab/examples/tutorial || goto failed
python -B -X utf8 -c "import pytest; print('pytest', pytest.__version__, pytest.__file__)" || goto failed
python -B -X utf8 -m pytest -q -p no:cacheprovider || goto failed
if /i not "%~1"=="--check" pause
exit /b 0
:failed
echo Check README.md and requirements.txt
if /i not "%~1"=="--check" pause
exit /b 1
