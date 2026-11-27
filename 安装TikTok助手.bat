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

echo ============================================
echo    TikTok 直播助手 - 依赖安装
echo ============================================
echo 使用 Python: %PYTHON%
echo.

echo [1/2] 安装 Python 依赖...
"%PYTHON%" -m pip install -r requirements_tiktok.txt
if errorlevel 1 (
    echo 依赖安装失败，请检查网络。
    pause
    exit /b 1
)

echo.
echo [2/2] 安装 Playwright Chromium 浏览器...
"%PYTHON%" -m playwright install chromium
if errorlevel 1 (
    echo 浏览器安装失败，请重试。
    pause
    exit /b 1
)

echo.
echo ============================================
echo    安装完成！双击"启动TikTok助手.bat"运行
echo ============================================
pause
