# BattleRun 注入分支实弹测试记录（2026-12-14 01:28）

## 命令

```text
C:\Windows\SysWOW64\rundll32.exe D:\sio_analysis\runtime\data\nv.dat,BattleRun D:\Battle.net\Battle.net.exe D:\sio_analysis\runtime\data\eg --launch-mode=engine --cur_var_path=D:\sio_analysis\runtime\vars
```

## 结果

- `rundll32` PID=35268，45 秒内退出码 `0`
- 实测前已结束 7 个旧战网实例，消除单实例转发混淆
- 新建 Battle.net 主进程 `pid=20500`，父进程即本次 `rundll32`
- 主进程与 3 个 renderer 子进程都检测到 `D:\sio_analysis\runtime\data\nv.dat` 已载入
- 未观察到 `D:\sio_analysis\runtime\logs` 出现新增/变更日志

## 进程证据

| PID | 角色 | 父进程 | nv.dat 载入 |
|---|---|---:|---|
| 20500 | Battle.net 主进程 | 35268 | 是 |
| 43120 | renderer | 20500 | 是 |
| 19348 | renderer | 20500 | 是 |
| 42836 | renderer | 20500 | 是 |
| 1792 | utility / storage | 20500 | 否 |
| 14156 | utility / network | 20500 | 否 |
| 40464 | gpu-process | 20500 | 否 |

## 边界

- 本轮为本地注入实测，未结束 WoW / 生产产线进程。
- 结果原始 JSON：`.longtask/tmp/sio_battlerun_live_result.json`。
- 测试脚本：`.longtask/tmp/sio_battlerun_live_test.py`。
