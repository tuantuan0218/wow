@echo off
rem 启动 WoW（反和谐版）：双击入口，底层走 launch_uncensor_suspended.py
rem 前置：必须先完全退出已有 Wow
cd /d D:\tdsh\wow\tools
I:\Python314\python.exe -X utf8 launch_uncensor_suspended.py
if errorlevel 1 (
  echo.
  echo [失败] 详见上方提示；常见原因：Wow 还在运行、pin 未抢到句柄
  pause
) else (
  timeout /t 3 >nul
)
