@echo off
chcp 65001 >nul
cd /d "%~dp0"

REM 自动查找 Python
set "PYTHON="
where python >nul 2>&1 && set "PYTHON=python"
if not defined PYTHON (
    if exist "C:\Users\Administrator\python-sdk\python3.13.2\python.exe" set "PYTHON=C:\Users\Administrator\python-sdk\python3.13.2\python.exe"
)
if not defined PYTHON (
    echo [错误] 未找到 Python，请先安装 Python 3.10+。
    pause
    exit /b 1
)

"%PYTHON%" tiktok_live_assistant.py
pause
