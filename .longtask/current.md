# 当前长程任务：71309 产线自动循环（CD 真值 → 施法决策 → 零空按）

> 快照式 current.md（v2.2，2026-12-08 23:0x 重写）。单活节=本文件全部；
> 历史见 `.longtask/archive/` 与 progress.md——旧节指令一概作废勿照走。

## 最终目标
WoW 71309 客户端自动循环产线稳定：CD 真值 → PBRotate 决策 → dot_autopress
施法 → keeper 补 buff，用户零空按；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-09 01:1x：反和谐已修好，重登已由助手驱动完成，等用户视觉确认）
- **反和谐崩溃真因（pin.cs 三缺陷，已修+活体验证）**：
  ①NULL 槽位（必崩）：Main 先调 SvcNormalize 再填 zeroStrPtr，而 zeroStrPtr 初值
  =new byte[8]=NULL → 首轮把 NULL 写进 svc+0x08/0x50（overrideArchive 值指针），
  客户端读到就 AV@0x3904046。与 21616/12500 崩溃点相容；14304 有 Intel 弹窗混淆，
  因果不唯一 → 另加 12s 年龄闸纵深防御。
  ②哑巴接力（Bug#3）：槽位已被前任写成 "0" 时找不到 '1' 字面量且 `&&one!=0` 挡住
  分配 → SvcNormalize 永远早退，15min 接力链换代后静默失效。
  ③分配泄漏：Bug#3 修复后改为先扫四槽位复用已有 "0" 字面量，零分配。
- **模型更正（General.log 实测，推翻旧论）**：overrideArchive 生效读点=登录/重登的
  **LoadGameCVars**（出生后 ~26s，relog 会再读），非「出生 1-2µs 读走」。
  → ①重登会重读，已进世界进程挂写环+重登即可修；②写环只需在首读前就位；
  ③出生 0-9s 是崩溃区（3 次崩溃全在出生挂后 3-9s），别去。
- **已落地**：pin.cs 三缺陷修复+12s 自闸+`--force`（活体 err=0）；
  **01:2x 对齐上游 CNWoW_Patcher v1.24.1（12-08 官方修同一崩溃类）**：槽位/三元组
  写前校验（71309 的 +0x118/+0x160/+0x120 是相邻对象，活体 dump 实锤，不再写）+
  writer 硬化（64 连败退出+探活）+ 相邻对象按原字节精确还原；判据改为
  「byte=0 + 0x08/0x50="0" + 三元组 0x10=0」（20/20 采样稳定，不再碰相邻对象）；
  watcher 重写（发现即挂防错过首读 + startup_covered 改按 General.log
  LoadGameCVars 真证据 + screen_ok=ok∧cov∧pin_alive）；deploy_prod 摘掉
  UNCENSOR_ALLOW_BIRTH 门槛；stop 旗标已清（备份 .longtask/backups/）。
- **实测（重登已完成）**：助手用 `send_cmd.py "/logout"`（**MSYS_NO_PATHCONV=1**）
  驱动登出（ESC×2+Enter 开聊天+输入+回车，20s 计时 → char select，gx.log 01:06:10
  渲染器重建实锤）→ `_drive_login.py 11092` 2s 进世界 → **写环全程无空窗**
  （pin 写入 3.5M/10s err=0 连续，覆盖重登 LoadGameCVars）→
  `uncensor_state.json` **startup_covered=true / screen_ok=true**；
  `_uncensor_check.py` exit 0；**prod_status 全绿（8 组件含 uncensor）**；
  pytest 170 绿 / preflight 6 绿。
- ★新发现（12-09）：General.log 会长期停更（00:20 后 50min 不写，重登也不落行）
  → startup_covered 已加 gx.log 渲染器重建点回退（取 max(读点, 切换点) 防旧读点假红）。
- **CD 真值主线（上一批次成果，仍在效）**：帧通道结构性缺个人 CD（OOC 实证）+
  战斗中全通道断供 → 唯一真值=施法回执账；心爆已接 v17-mblearn 自标定；
  灭已接入自动循环（规则C v3，[键=VK 0xDB 用户拖定）。
- **已知遗留（未修）**：战斗中补 buff 瞎——reader sweep 签名对不上 reload 后 Lua 态，
  probe 战斗中 GetAuraDataByIndex 被封锁 → 需专门内存考古会话（castts-38 批次待办）。

## 当前阻塞点（03:1x 状态：全量写集恢复+重登完成，等用户视觉确认 9708）

**★铁律（03:0x 实测）**：pin 全量写集（4 槽 "0" + triple + **0x120..0x128 归零**）是
视觉生效的**必要条件**——01:2x 曾按「上游守卫」收窄成只写 0x08/0x50+0x10-0x18，
内存全 0 但画面和谐（用户实测打脸）。「0x118/0x120 是相邻对象」判读是进世界阶段
的内存形态假象，登录期它们就是值视图。**改写集必须过用户视觉确认，别再收窄。**

**等用户视觉确认本局**（9708，已完整重登从 0 一致加载）。确认后：
`python tools/uncensor_watch.py --confirm 9708` 盖章销红。
若仍和谐 → 立即回报勿盖章（另查机制）。

**02:2x 三条"替代路线"全部实测不可行（别再重试，已写进 progress.md）**：
①插件/Lua/控制台：overrideArchive 写保护（/console 实测零效果），插件晚于档案决定；
②portal 改 us：客户端启动强制改写回 CN（实测 Config.wtf 被复原）；
③第三方 CNWoW_Patcher v1.24.1（官方 release sha256 已验）：本机检测不到游戏——
3 实例/2 冷启动零 pin 日志，UI 恒"等待游戏启动…"（我的 FindNewWowPids 忠实复刻能
找到 Wow，但官方二进制在本机不工作，环境差异，未定位；用户已令删除）。
⇒ **唯一可行 = 自研 pin 补丁器**（已恢复，备份 self_uncensor_removed-20261209-020354）。
另：**游戏每次重启后跑一次 `prod_status.py`**（uncensor_state 有新鲜度门，无人跑就裸奔）。

## 下一条具体行动
1. 用户视觉确认画面不和谐 → `python tools/uncensor_watch.py --confirm 9708` 盖章销红
2. 若画面仍和谐 → 立即回报（和谐另有机制）；先复核 `uncensor_state.json` 的
   byte/slots/pin_ok 是否仍真，再回考古（勿盲改 pin）
3. 反和谐已闭环；下一场战斗按 CD 真值验收（cd_channel.log + dot_autopress.log）

## 验收方法
- 反和谐：`_uncensor_check.py` exit 0 + `uncensor_state.json.screen_ok=true` + 用户视觉确认
- 例行：`pytest tests` 全绿 / `tools/preflight.py --fast` 绿 / `prod_status.py` exit 0 /
  `verify-longtask.ps1` PASS
- CD 真值（下一场战斗对照，看 cd_channel.log + dot_autopress.log）：无 2s 心爆盲重试、
  星辰只在就绪+插件无技能≥1.6s 时按、keeper 友善目标打 ⏭ 跳过、CD 倒数无成对跳满

## 恢复顺序（新会话照做，勿依赖聊天记忆）
1. `D:\tdsh\wow\AGENTS.md` → 本文件
2. `Get-Content D:\tdsh\wow\.longtask\progress.md -Tail 120`
3. `pwsh -File D:\tdsh\wow\tools\verify-longtask.ps1`（期望 exit 0）
4. 执行「下一条具体行动」
- v1 全文：`.longtask/archive/`（考古；旧「下一步」一概作废）
- 第二大脑交接：`02-Projects/wow-CD真值根因修复-20261207.md`（vault 独立 git，改后单独 commit）

## 硬约束/铁律（违者返工）
- 不写 C 盘；不做 Windows 计划任务/启动项/服务/WMI；删除/覆盖前先备份。
- 改插件两步走：repo(game_addons) → 部署 Interface\AddOns（备份 tools/_bak/）
  → 升 PBVER → /reload 验证 PBVER。只改 repo 不部署 = 白改。
- 重启带日志的产线进程：用 tools/deploy_prod.py（已内建备份+防自杀+不弹终端）。
- 合成 /reload 已证伪（PostMessage/聊天框通道全死）——必须用户手动敲。
- 键盘注入前必须判前台==Wow；Git Bash 调 send_cmd 需 MSYS_NO_PATHCONV=1。
- 反和谐（12-09 实测更正，旧两条已证伪勿再引用）：生效读点=登录/重登的
  LoadGameCVars（~26s，relog 会重读）→ 写环只需在下次登录前就位；
  已进世界进程挂写环无实锤危害（21968 先例，161s 后挂未崩）；出生 0-9s 是
  崩溃区别抢挂（pin.cs 12s 自闸已兜底）；画面判据看 screen_ok（=ok∧cov∧pin_alive）
  不只看字节。
- 不信交接文字：用 verify 脚本/实测复核；每步 git commit；验收失败也记录。
- 判据口径：灭只看 CD 无血量门；enm 不能当门（用 frd）；键位口径以
  bindings-cache.wtf + 行为实锤为准，注释里的「翻页宏」说法已作废。
