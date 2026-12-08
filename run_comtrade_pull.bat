@echo off
REM Pulls UN Comtrade data for the Iran, Japan and China cases, all goods, into data\comtrade_all_goods\
REM Double-click to run. Leave the window open: the free access has an hourly limit, so it pauses and continues on its own.
cd /d "%~dp0"
set PY=python
if exist "%USERPROFILE%\anaconda3\python.exe" set PY="%USERPROFILE%\anaconda3\python.exe"
%PY% -c "import requests" 2>nul || %PY% -m pip install requests
%PY% scripts\pull_comtrade_all_goods.py all
echo.
echo Finished. Files are in data\comtrade_all_goods\ and the completeness check is in data\comtrade_all_goods\pull_log.csv
pause
