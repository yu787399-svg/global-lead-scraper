@echo off
chcp 65001 >nul
echo ================================================
echo   📱 WhatsApp 号码验证器
echo   检查哪些号码有 WhatsApp
echo   结果写到 _whatsapp_validated.csv
echo ================================================
echo.
cd /d "%~dp0"

REM === 检查 whatsapp 验证脚本是否存在 ===
if not exist "_wa_check.py" (
    echo ❌ _wa_check.py 不存在！先让 AI 帮你生成。
    pause
    exit /b
)

echo [1/2] 启动 WhatsApp 验证器 (后台运行, 5并发)...
echo [2/2] 实时输出到当前窗口...
echo.

python _wa_check.py --concurrency 5

echo.
echo ✅ WhatsApp 验证完成！
echo 查看结果: _whatsapp_validated.csv (全部)
echo           _whatsapp_valid_only.csv (只含有效)
echo.
pause
