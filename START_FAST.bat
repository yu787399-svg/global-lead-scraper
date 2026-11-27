@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================================
echo   3 Crawlers - Fast + Shows + Deep
echo   PID 1/2: Maps (10 each = 20 total)
echo   PID 3:   Shows enrich (6)
echo   PID 4:   Deep website (6) - Phase 2
echo   Stop: taskkill /f /im python.exe
echo ============================================================
echo.

echo [1/4] Starting Maps PID 0 ...
start "CRAWLER-0" python.exe _crawl_fast.py --process-id 0 --total-processes 2 --concurrency 10
timeout /t 3 /nobreak >nul

echo [2/4] Starting Maps PID 1 ...
start "CRAWLER-1" python.exe _crawl_fast.py --process-id 1 --total-processes 2 --concurrency 10
timeout /t 3 /nobreak >nul

echo [3/4] Starting Shows PID 2 ...
start "CRAWLER-SHOWS" python.exe _crawl_shows.py --concurrency 6
timeout /t 3 /nobreak >nul

echo [4/4] Starting Deep PID 3 ...
start "CRAWLER-DEEP" python.exe _crawl_deep.py --concurrency 6
timeout /t 3 /nobreak >nul

echo.
echo Done. 4 crawlers running.
echo Check: python _status_now.py
echo Stop:  taskkill /f /im python.exe
echo.
pause