# ASSUMPTIONS.md — loop 无监督假设记录

- A1（2026-12-25 08:3x）：bucket_status 的 b2 `STALLED?` 是误报——那 4 块是 v3 前旧 256MB 残块（设计内自然淘汰），b2 尚未轮到传输。验收=chain 顺序推进后 b2 出现新 96MB 块。
- A2：b1_062 0B 占位自愈机制实锤（watch_chain3.ps1 L58-70）：stall 按 J: 快照未变计数，≥30 → STICK unstick（外科杀卡死 ssh，wpush 自动 try 重推）。预期 ~08:53 前后自动解卡；>40min 无新满块才提醒 π-A。
- A3：codex pane 会遵守「六桶验收前禁艾尔下载」约束（邮件已发，无回执=未拒绝）；若其开始下载导致链速暴跌，π-A 的 stall 数据会先暴露。
- A4：verify_buckets.py 远端基线（.sha/.stat）可信度高于本地静态值，故静态值只作第三重交叉校验，不一致时以 FAIL 呈现人工复核。
- A5：J: 六桶完成后才喊 owner 清艾尔；在此之前艾尔侧任何清理动作都视为违序。
- A6（08:4x）：不开盖线默认走盲操作路线（VNC 键鼠注入+进程侧证据验收），破解 lid sensor 否决；若输入注入无 UI session 接收则该线 BLOCKED 回退等 owner。已 dispatch codex（msg_8bff04e66b1a）。
- A6 实验结论（08:5x，msg_030d6c2a）：输入注入通但画面全黑（合盖=内屏 framebuffer 物理关）→ 验收需画面 → BLOCKED 等 owner，A6 假设周期结束。

- [2026-12-26] goal check `acceptance_run.ps1`(无-Full) 在 b2/b3/b4 整文件落地前必然 FAIL(NOT-READY)，属预期守候态而非故障；streak 计数不代表退化。六桶齐后才 meaningful。

## 2026-12-27 operator 两道指令（本 loop 收到）
- 「赶紧进air干呀」+「给你驾驶权，干就完事了」：艾尔 CUA 联调与游戏驾驶授权由 operator 口头放开；本 loop 铁律仍以 GOAL.md 为准——驾驶动作要落在产线管道（AutoGrind60 + 驱动层），先建尺子（阶段2）再谈驾驶；游戏未在跑（Wow.exe 实测 None），驾驶暂无可执行对象。
