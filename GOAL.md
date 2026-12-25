# Loop 目标（六桶备份 chain3 值守，--until-done）

唯一目标 = 艾尔六桶备份完整落 J:\AirBackup\b20261223 并通过 sha256 正式验收。
**只做本文件写的事，禁止 WoW 线/协调/清理等任何其他动作**（历史版 M3 WoW 线已废）。

## 每轮动作（巡检，只测不写）
1. `pwsh -File tools\airbak\chain_health.ps1` 看结论行：
   - "OK：一切正常，保持守候" → 只记录，不写不动。严禁因看着卡/慢就 kill ssh/重启链；
     处置必须先读 tools\airbak\INCIDENT_PLAYBOOK.md 且命中其触发条件
     （历史教训：08:23/08:41 三看守叠跑误杀 chain3 → b5 白重推）。
2. 速率 <50KB/s 持续 >1h → 只记 .longtask/progress.md，不干预（夜间 Wi-Fi 弱相常态）。
3. 单看守原则：本 loop 绝不另启 watch_chain3 实例。

## goal check 语义（tools\airbak\goal_check_transfer.ps1，零 ssh）
- exit 0 ⇔ J:\AirBackup\b20261223\VERIFY_REPORT.md 含 ALL_PASS（= 验收已过，loop 才停）
- NOT-READY：链还在传，继续巡检。
- **SIX_READY_NOT_VERIFIED = 六桶传完但没验收**，此时：
  a) `pwsh -File tools\airbak\bucket_status.ps1` 确认链空闲（无 TRANSFERRING 且最新块龄>10min）
  b) 知会 π-A 停探测窗口，然后 `python tools\airbak\verify_buckets.py`（四重校验，ssh 艾尔拉基线）
  c) FAIL → 按 tools\airbak\RUNBOOK_verify.md 决策树（salvage_merge.ps1 先 -DryRun）修完重跑
- 六桶齐之前（NOT-READY 期）**严禁跑 verify_buckets.py**（ssh 抢带宽）。

## 全过后收尾
.longtask/current.md ①线标完成 + progress.md 记验收 + git commit → 输出
`LOOP_DONE: 六桶 ALL_PASS 艾尔可清`。

## 硬约束（违者返工）
- 网络冻结令（2026-12-26）：只许只读诊断，禁动本机任何网络环境，子 agent 同受约束。
- 不写 C 盘；不改 $exp 期望字节表；每批 commit；不使用 Windows 计划任务/服务/WMI。
- 六桶验收前禁艾尔侧任何下载（Battle.net/WoW）。

## 分工
- π-A（term_c6f7b056）：盯链+对艾尔侧探测（本 loop 不直连艾尔，只看 J: 落盘）。
- 本 loop：巡检 + 六桶齐后组织验收。omp/codex 各自产线与不开盖线与本目标无关。
