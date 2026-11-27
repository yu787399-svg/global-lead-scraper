@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================
echo    OBS Studio 自动安装 + WebSocket 预配置
echo    版本: 32.2.2 (2026-08-14)
echo ============================================
echo.

REM 检查是否已安装 OBS
if exist "C:\Program Files\obs-studio\bin\64bit\obs64.exe" (
    echo [检测] 已安装 OBS Studio
    "C:\Program Files\obs-studio\bin\64bit\obs64.exe" --version
    echo.
    set /p REINSTALL="是否重新安装最新版? (y/n): "
    if /i not "%REINSTALL%"=="y" goto :configure
)

echo [1/4] 下载 OBS Studio 32.2.2 安装包...
set "OBS_URL=https://cdn-fastly.obsproject.com/downloads/OBS-Studio-32.2.2-Windows-x64-Installer.exe"
set "OBS_INSTALLER=%TEMP%\OBS-Studio-32.2.2-Installer.exe"

powershell -Command "try { (New-Object Net.WebClient).DownloadFile('%OBS_URL%', '%OBS_INSTALLER%') } catch { exit 1 }"
if errorlevel 1 (
    echo [错误] 下载失败，请检查网络连接
    pause
    exit /b 1
)
echo [完成] 下载成功

echo.
echo [2/4] 安装 OBS Studio（静默安装）...
"%OBS_INSTALLER%" /S
if errorlevel 1 (
    echo [错误] 安装失败
    pause
    exit /b 1
)
echo [完成] OBS Studio 安装成功

:configure
echo.
echo [3/4] 预配置 WebSocket（端口 4455，无密码，自动启用）...
powershell -Command "$wsDir=\"$env:APPDATA\obs-studio\plugin_config\obs-websocket\"; New-Item -ItemType Directory -Path $wsDir -Force | Out-Null; @{alerts_enabled=$false; auth_required=$false; first_load=$false; server_enabled=$true; server_password=''; server_port=4455} | ConvertTo-Json | Set-Content -Path \"$wsDir\config.json\" -Encoding utf8; Write-Output 'WebSocket 配置已写入'"

echo.
echo [4/4] 验证安装...
if exist "C:\Program Files\obs-studio\bin\64bit\obs64.exe" (
    echo [成功] OBS Studio 已安装
    "C:\Program Files\obs-studio\bin\64bit\obs64.exe" --version
) else (
    echo [警告] 未找到 OBS
)

echo.
echo ============================================
echo    安装 + 配置完成！
echo.
echo    启动方式（重要！需指定工作目录）:
echo    cd "C:\Program Files\obs-studio\bin\64bit"
echo    start "" obs64.exe --disable-updater
echo.
echo    WebSocket 已预配置: localhost:4455 无密码
echo    启动后即可被 TikTok 助手自动连接
echo ============================================
pause
