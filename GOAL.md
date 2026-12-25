# Loop 目标（wow 长程任务，endless）

最终目标 = .longtask/current.md ①②③。本 loop 逐轮推进，每轮一小批。

## 里程碑
- M1: 六桶 chain3 全部落 J:（b0/b5 ✅；b1 61/71 块 86.5%；b2/b3/b4 排队；余 ~34GB，b1 余 10 块 ETA 0.8-4h）
- M2: verify_buckets.py 全绿（四重校验已备）+ RUNBOOK_verify.md 就绪 → 报 owner 可清艾尔
- M3: 不开盖子跑 WoW：owner 授权 π-B 决策 → **选 3 纯盲操作**（msg_92edb7702bad 定案）。验收=进程侧证据链
  （游戏日志/存档变化任一）。codex 执行：先探明游戏是否收到注入键，再规划任务步骤。
- M4: 收尾例行：verify-longtask 9/9 ✅ + pytest 234 绿 ✅ + git 净 ✅ + vault 交接同步 ✅（12-25 08:4x 已同步）

## 硬约束（违者返工）
- 艾尔 Wi-Fi 瓶颈：air_ssh 探测只 π-A 发；本 loop 不直连艾尔，只看 J: 落盘 + 邮件。
- 六桶验收前禁艾尔侧任何下载（Battle.net/WoW）。
- 合盖不休眠已解（disablesleep 1 + AppleClamshellCausesSleep=No），勿重做。VNC 密码在 vnc_grab.py，勿外贴。
- 不写 C 盘；commit 每批；verify-longtask.ps1 exit 0。

## 分工
- π-A（term_c6f7b056）：盯链。Codex（term_1ea23079）：不开盖子线（BLOCKED，待 owner）。本 pane：验收+补救+协调。omp（term_5c2e24de）：产线+Lumine2+tests。
