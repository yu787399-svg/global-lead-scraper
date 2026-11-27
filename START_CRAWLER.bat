@echo off
cd /d "%~dp0"

echo [1/4] Killing old processes...
taskkill /F /IM python.exe >nul 2>&1
timeout /t 2 /nobreak >nul

echo [2/4] Starting 4 crawler processes...
start "Crawler-0" "C:\Users\Administrator\python-sdk\python3.13.2\python.exe" "_v7.py" --process-id 0 --total-processes 4 --concurrency 8
timeout /t 1 /nobreak >nul
start "Crawler-1" "C:\Users\Administrator\python-sdk\python3.13.2\python.exe" "_v7.py" --process-id 1 --total-processes 4 --concurrency 8
timeout /t 1 /nobreak >nul
start "Crawler-2" "C:\Users\Administrator\python-sdk\python3.13.2\python.exe" "_v7.py" --process-id 2 --total-processes 4 --concurrency 8
timeout /t 1 /nobreak >nul
start "Crawler-3" "C:\Users\Administrator\python-sdk\python3.13.2\python.exe" "_v7.py" --process-id 3 --total-processes 4 --concurrency 8

echo [3/4] All started! Each window shows progress.
echo [4/4] Let them run! Don't close windows!
echo.
pause
