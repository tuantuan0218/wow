# 指针：0.2 抢救已完成（2027-01-01 04:0x 实证）

## 最终目标
大模型自主玩 WoW 练到 60 级（Route A），epic 卡 #14。Windows DSH 0.2 抢救子任务 **已完成**。

## 当前状态（2027-01-01 04:0x 全链路实测通过）
- E:\dsh-desktop 换入完成：22738 文件/1370MB，resources\app 解包态，version 0.2.0-rc.2。
- 新 host PID 13676「DeepSeek Harness」监听 127.0.0.1:19387（旧 30880 已死）。
- app 侧 sym-share 补丁在位（app\dsh\node_modules\@deepseek-ai\dsh-tools\lib\index.js line 2526）；profile 侧 line 2529 在位；purge 1.7.11 在位。
- 验收链通过：session/create(unrestricted) → prompt → 模型回复「修好了。」→ turn/end=completed，system/message 含 UNRESTRICTED/dsh_probe 破甲标记。
- 401 根因已修：cookie 名须用 sha256(完整 authority 含端口)，旧 verify-02.mjs 去端口算法错误。修正脚本 verify-02-fix.mjs / verify-02-run2.mjs 在 .longtask。

## 当前阻塞点
- 无（0.2 线闭环）。艾尔线仍卡「WoW 未登录，需 owner 用 UURemote 或物理键盘登录一次」(#13/#14)。

## 下一条具体行动
- 0.2 线：无待办。如 session 内工具调用复现 "Cannot read properties of undefined (reading 'prepare')"（agent-loop 层，模型自调工具时偶发），开卡排查。
- 艾尔线：等 owner 登录（#13/#14）。

## 验收方法
`node .longtask\verify-02-run2.mjs` 输出 admitted accepted + session 日志 turn/end=completed 且模型有文本回复；`pwsh -File tools\verify-longtask.ps1` exit 0。

## 恢复顺序
gh issue list → 本文件 → progress.md 尾部 → verify-longtask.ps1。