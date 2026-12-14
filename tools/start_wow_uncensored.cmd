@echo off
rem 一键启动魔兽世界（反和谐）：挂起出生即挂写环（overrideArchive=0 + violenceLevel=2 双写）
rem 前置：必须先完全退出已有 Wow（launch 会 fail-closed 检查并提示）
rem 启动成功后自动接 uncensor_watch（pin 换代/死亡自动补链，重登不再掉反和谐）
cd /d D:\tdsh\wow\tools
I:\Python314\python.exe -X utf8 launch_uncensor_suspended.py
if errorlevel 1 (
  echo.
  echo [失败] 详见上方提示；常见原因：Wow 还在运行、pin 未抢到句柄
  pause
  exit /b 1
)
I:\Python314\python.exe -X utf8 _ensure_uncensor_watch.py
echo.
echo [完成] 反和谐魔兽世界已启动（双写环 + watcher 补链）。本窗口可关闭。
timeout /t 5 >nul
