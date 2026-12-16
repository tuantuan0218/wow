@echo off
REM ============================================================
REM M5-B2 纯后台发射（切会话后由代理跑，不弹窗不抢前台）
REM 前置：Wow(pid 32344) 在世界；tools\m5_three_legs.py 已 CAPTURE_OK
REM 停止：代理侧 Stop-Process 客户端 pid；会话内 Ctrl+F12 也可
REM ============================================================
set MODEL_API_URL=http://127.0.0.1:8765
set LUMINE_BG_CAPTURE=1
set LUMINE_BG_INPUT=0
set LUMINE_BG_BACKEND=printwindow
set PYTHONPATH=D:\tdsh\lumine2\client;D:\tdsh\lumine2\client\.venv314\Lib\site-packages
cd /d D:\tdsh\lumine2\client
if "%1"=="" (
  echo usage: m5_launch_bot.cmd ^<max-steps^> [client-pid-out-file]
  exit /b 2
)
set /a STEPS=%1
I:\Python314\python.exe run.py --process-name Wow.exe --game wow_test_cn --start-delay 5 --max-steps %STEPS% --execution-data-path execution_data\hangrun_m5bg.jsonl > D:\tdsh\lumine2\tools_stub\m5bg_client_out.log 2> D:\tdsh\lumine2\tools_stub\m5bg_client_err.log
echo CLIENT_EXIT=%ERRORLEVEL%
I:\Python314\python.exe D:\tdsh\wow\tools\m5_bg_check.py D:\tdsh\lumine2\client\execution_data\hangrun_m5bg.jsonl

