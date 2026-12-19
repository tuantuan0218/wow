KeyRepeat - 单键连发辅助（绿色版）

用法：
  F8  = 开启/停止连发（重复发送 RepeatKey 键）
  F12 = 紧急停止并退出（PanicKey）
  托盘悬停看状态；右键可 Toggle / Exit
  目标窗口（TargetExe）失焦自动停止

配置：同目录 config.ini（改完重启程序生效）
  TargetExe     : 只在该进程前台时发送，如 Wow.exe
  RepeatKey     : 被重复发送的键，如 1 / q / NumpadAdd
  IntervalMs    : 发送间隔毫秒（20-500）
  ShowTray      : 托盘显隐
  FocusLossStop : 失焦自动停止（建议保持 1）

边界：无网络、无持久化、无需管理员、退出即消失。
卸载：退出程序后直接删除本目录。
