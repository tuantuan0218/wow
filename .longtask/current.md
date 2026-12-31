# 指针：0.2 UI 已复原（2027-01-01 04:5x 实证）；记忆主入口=GitHub 任务板

## 最终目标
大模型自主玩 WoW 练到 60 级（Route A），epic 卡 #14。本轮子任务：Windows DSH 0.2 抢救 + UI 复原（已完成）。

## 当前状态（2027-01-01 04:52 实测）
- 0.2 磁盘=原装 asar 形态：E:\dsh-desktop 9769 文件/1014.7MB，resources = app.asar(121MB, SHA256 983CA711…B23BC2 == 备份) + app.asar.unpacked(1497) + runtime(8194，含 primary-runtime 7736)。
- 坏的解包目录已隔离（零删除）：E:\dsh_quarantine_app_corrupt_20270101（12969 文件/355.3MB，解包脚本 base=16+hdrLen 错 4 字节致全文件错位）。
- 进程：0.2 主进程 7032（03:51:55 起）→ renderer 12784 / host 13676 / gpu 8684 / net 12308，全部从 app.asar 加载。
- 端口：127.0.0.1:19387 监听（host 13676）。
- UI 实测：AX 树完整（侧栏/输入框/会话列表/状态条建议/轮次进度推进），无新 crash log（最新仍是 02:25 旧日志）。
- 验收脚本：pwsh -File tools\verify-longtask.ps1 → PASS (9/9) exit 0。
- 艾尔（192.168.1.5）：仍卡未登录（#13/#14），与 0.2 线无关。

## 当前阻塞点
- 无（0.2 线闭环）。艾尔线仍卡「WoW 未登录，需 owner 用 UURemote 或物理键盘登录一次」（#13/#14）。

## 下一条具体行动
- 0.2 线：无待办。若 operator 窗口仍显旧渲染残影：Ctrl+R 重载或重启 0.2（安全，读同一干净 asar）。
- 遗留可清（待 operator 确认）：E:\dsh_quarantine_app_corrupt_20270101、E:\dsh-desktop-020-restored\_extract_probe。
- 艾尔线：等 owner 登录（#13/#14）。

## 验收方法
- 0.2：127.0.0.1:19387 监听 + UI AX 树完整 + 无新 crash log + verify-longtask.ps1 exit 0。
- 代码/游戏侧：pytest tests 全绿 + preflight（涉及时）。

## 恢复顺序
gh issue list → 本文件 → progress.md 尾部(2027-01-01 04:1x-04:5x 节) → verify-longtask.ps1。
