# Loop 目标（wow 长程任务，endless）

最终目标 = .longtask/current.md ①②③。本 loop 逐轮推进，每轮一小批。

## 里程碑
- M1: 六桶 chain3 全部落 J:（DONE=6，b0-b5 字节数=期望）
- M2: verify_buckets.py 全绿 + 老六项 sha256 复扫 → 报 owner 可清艾尔
- M3: 不开盖子跑 WoW（codex pane 线）：VNC 5900 通、裸 RFB 已验真像素（vnc_probe.py 45696B）；
  卡点=vnc_grab.py(vncdotool) connected 后挂；备选裸 RFB 自绘 / vnc_rfb2.py。验收=游戏里完成任意一任务。
- M4: 收尾例行：verify-longtask 9/9 + pytest + git 净 + vault 交接同步

## 硬约束（违者返工）
- 艾尔 Wi-Fi 瓶颈：air_ssh 探测只 π-A 发；本 loop 不直连艾尔，只看 J: 落盘 + 邮件。
- 六桶验收前禁艾尔侧任何下载（Battle.net/WoW）。
- 合盖不休眠已解（disablesleep 1 + AppleClamshellCausesSleep=No），勿重做。VNC 密码在 vnc_grab.py，勿外贴。
- 不写 C 盘；commit 每批；verify-longtask.ps1 exit 0。

## 分工
- π-A（term_c6f7b056）：盯链。Codex（term_1ea23079）：不开盖子线。本 pane：验收+补救+协调。
