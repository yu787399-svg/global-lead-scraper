@echo off
cd /d "."
python _crawl_fast.py --process-id 0 --total-processes 2 --concurrency 5 2>&1 | tee _test_output.txt
echo.
echo ===== DONE =====
echo Output saved to _test_output.txt
pause
