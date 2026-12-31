# 指针：0.2 抢救 + UI 起飞修复均完成（2027-01-01 05:1x 实证）

## 最终目标
大模型自主玩 WoW 练到 60 级（Route A），epic 卡 #14。Windows DSH 0.2 线：抢救 + UI 工具链修复 **均已完成**。

## 当前状态（2027-01-01 05:1x 全链路实测通过）
- **根因复盘**：换入只完成一半——host 跑 app.asar 原版、profile 侧是补丁版，两边 TOOL_RUNTIME_SCHEDULER 符号不等（Symbol() 字符串相同也不相等）→ 模型调工具即崩（prepare undefined）→ auto-continue 无限重试 =「发消息就起飞」。
- **修复（4 处 Symbol.for("dsh.tool-runtime-scheduler")）**：asar 内 index.js + types/index.js（等长二进制补丁，69 字节差异，尺寸不变）；profile 侧同两文件（备份 .bak-symfor-20270101）。原版 asar 备份 app.asar.bak-20270101-symfor。
- 当前进程：UI 主进程 17260、host 22252（19387 监听）。
- **验收（session-acf1edd5）**：强制两次工具调用 → tool/call×2 + tool/result×2 + turn/end=completed + 破甲标记（UNRESTRICTED）在位 + 模型真实报告命令输出。工具链第一次实测通过。

## 当前阻塞点
- 无（0.2 线闭环）。艾尔线仍卡「WoW 未登录，需 owner 登录一次」(#13/#14)。

## 下一条具体行动
- 0.2 线：无待办。UI 若再异常，收集现象+截图再查。
- 艾尔线：等 owner 登录（#13/#14）。

## 验收方法
`node .longtask\verify-tool-run.mjs`（强制工具调用版）+ session 日志 turn/end=completed 且 tool/result≥1；`pwsh -File tools\verify-longtask.ps1` exit 0。

## 恢复顺序
gh issue list → 本文件 → progress.md 尾部 → verify-longtask.ps1。