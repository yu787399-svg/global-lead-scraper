@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================================
echo   内存安全爬虫 - 3 进程 x 12 并发 = 36 标签页 (~7GB, 32GB RAM)
echo   已修复: consent同意页 / 队列单次加载 / 页面防泄漏 / 内存守卫
echo   推荐用可视化控制台: 启动 _dashboard\server.py 后访问
echo   http://127.0.0.1:8899
echo   停止: taskkill /f /im python.exe
echo ============================================================
echo.

set PY=C:\Users\Administrator\python-sdk\python3.13.2\python.exe

echo [1/3] 启动 Maps PID 0 ...
start "CRAWLER-0" %PY% _crawl_fast.py --process-id 0 --total-processes 3 --concurrency 12
timeout /t 5 /nobreak >nul

echo [2/3] 启动 Maps PID 1 ...
start "CRAWLER-1" %PY% _crawl_fast.py --process-id 1 --total-processes 3 --concurrency 12
timeout /t 5 /nobreak >nul

echo [3/3] 启动 Maps PID 2 ...
start "CRAWLER-2" %PY% _crawl_fast.py --process-id 2 --total-processes 3 --concurrency 12
timeout /t 3 /nobreak >nul

echo.
echo 已启动 3 进程. 停止: taskkill /f /im python.exe
echo.
pause
