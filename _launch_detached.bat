@echo off
set PLAYWRIGHT_BROWSERS_PATH=%LOCALAPPDATA%\ms-playwright
cd /d .
"C:\Users\Administrator\python-sdk\python3.13.2\python.exe" "_launch_all_sup.py" > "_launch_all.log" 2>&1
