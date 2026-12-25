# Loop 目标（wow 长程任务，endless）

最终目标 = .longtask/current.md ①②③。本 loop 逐轮推进，每轮一小批。

## 里程碑
- M1: 六桶 chain3 全落 J:（**b0/b5/b1 ✅双验过**；b2 35/113 块 31%；b3 83 块、b4 144 块排队；余 305 块 ≈31GB → ETA ≈55h（12-27晚~12-28）；本 pane 12-25 晚接管盯守，看守 v3.2 自动续传）
- M2: verify_buckets.py 全绿（四重校验已备）+ RUNBOOK_verify.md 就绪 → 报 owner 可清艾尔
- M3: 不开盖子跑 WoW：**已解阻**（09:43）——锁屏盲打密码 kl;' 成功登录；asuser 501 osascript 可驱（TCC 放行）；
  WoW 新起 Logs 就绪。codex 续跑：注入可达性→登录→完成任务（验收=进程侧证据链）。
- M4: 收尾例行：verify-longtask 9/9 ✅ + pytest 234 绿 ✅ + git 净 ✅ + vault 交接同步 ✅（12-25 08:4x 已同步）

## 硬约束（违者返工）
- 艾尔 Wi-Fi 瓶颈：air_ssh 探测只 π-A 发；本 loop 不直连艾尔，只看 J: 落盘 + 邮件。
- 六桶验收前禁艾尔侧任何下载（Battle.net/WoW）。
- 合盖不休眠已解（disablesleep 1 + AppleClamshellCausesSleep=No），勿重做。VNC 密码在 vnc_grab.py，勿外贴。
- 不写 C 盘；commit 每批；verify-longtask.ps1 exit 0。

## 分工
- π-A（term_c6f7b056）：盯链。Codex（term_1ea23079）：不开盖子线（BLOCKED，待 owner）。本 pane：验收+补救+协调。omp（term_5c2e24de）：产线+Lumine2+tests。
