@echo off
setlocal
pushd "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
    python -X utf8 ddpai.py smoke
) else (
    py -3 -X utf8 ddpai.py smoke
)
set "result=%ERRORLEVEL%"
if not "%result%"=="0" echo Check README.md for installation and troubleshooting.
popd
pause
exit /b %result%
