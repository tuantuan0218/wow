@echo off
rem [uncensor] one-click WoW launcher: suspended birth + dual write ring + watcher
cd /d D:\tdsh\wow\tools
echo [1/3] 启动魔兽世界（挂起出生双写环）...
I:\Python314\python.exe -X utf8 launch_uncensor_suspended.py > _prod_logs\launch_cmd_latest.log 2>&1
set RC=%ERRORLEVEL%
type _prod_logs\launch_cmd_latest.log
if not "%RC%"=="0" (
  echo.
  echo [失败] 启动返回码 %RC%。若上方提示 Wow 已在运行，请先完全退出旧游戏再双击。
  pause
  exit /b %RC%
)
echo [2/3] 接管 watcher（写环换代/死亡自动补链）...
I:\Python314\python.exe -X utf8 _ensure_uncensor_watch.py
echo [3/3] 完成：反和谐魔兽世界已启动。本窗口 5 秒后自动关闭。
timeout /t 5 >nul
