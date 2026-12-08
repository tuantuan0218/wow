# 当前长程任务：71309 产线自动循环（CD 真值 → 施法决策 → 零空按）

> 快照式 current.md（v2.2，2026-12-08 23:0x 重写）。单活节=本文件全部；
> 历史见 `.longtask/archive/` 与 progress.md——旧节指令一概作废勿照走。

## 最终目标
WoW 71309 客户端自动循环产线稳定：CD 真值 → PBRotate 决策 → dot_autopress
施法 → keeper 补 buff，用户零空按；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-09 00:5x：反和谐崩溃根因已修+写环常驻，等用户重登验收）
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
- **已落地**：pin.cs 三缺陷修复+12s 自闸+`--force`（13312B，活体 err=0）；
  watcher 重写（发现即挂防错过首读 + startup_covered 改按 General.log
  LoadGameCVars 真证据 + screen_ok=ok∧cov∧pin_alive）；deploy_prod 摘掉
  UNCENSOR_ALLOW_BIRTH 门槛；stop 旗标已清（备份 .longtask/backups/）。
- **实测（当前 11092，写环常驻）**：`_uncensor_check.py` **exit 0**（字节 00 +
  4 槽位全 "0"，0x118 20/20 采样稳定持有我们的指针）；pytest 165 绿 /
  preflight 6 绿 / prod_status uncensor **如实红**（本局读发生在挂载前 → 需重登，
  红是对的）。重登后 startup_covered 应自动转 True。
- **CD 真值主线（上一批次成果，仍在效）**：帧通道结构性缺个人 CD（OOC 实证）+
  战斗中全通道断供 → 唯一真值=施法回执账；心爆已接 v17-mblearn 自标定；
  灭已接入自动循环（规则C v3，[键=VK 0xDB 用户拖定）。
- **已知遗留（未修）**：战斗中补 buff 瞎——reader sweep 签名对不上 reload 后 Lua 态，
  probe 战斗中 GetAuraDataByIndex 被封锁 → 需专门内存考古会话（castts-38 批次待办）。

## 当前阻塞点
**等用户重登**（登出到选人界面 → 再进世界；写环常驻，重登的 LoadGameCVars 会被覆盖）。
重登=reload，会打瞎 probe/reader，事后必须复查产线。
另：**游戏每次重启后跑一次 `prod_status.py`**（517d8fa 后 uncensor_state 有新鲜度门，
无人跑它就裸奔——00:14~00:26 的 12 分钟空窗即此因）。

## 下一条具体行动
1. 用户重登后：`python tools/_uncensor_check.py` 应 exit 0，且
   `tools/uncensor_state.json` 的 `startup_covered`/`screen_ok` 转 True
   （watcher 按 General.log LoadGameCVars 自动判，无需手动）
2. 用户视觉确认画面不和谐恢复 → `python tools/uncensor_watch.py --confirm <pid>` 盖章
3. 重登打瞎 probe/reader → `python tools/deploy_prod.py buffprobe reader` +
   `prod_status.py` 复查（按 06:4x 先例）
4. 若重登后画面仍和谐 → escalation：`tools/launch_game_safe.py`（无 watcher！
   旧 relaunch_game.py 已删）→ watcher 无参模式会在 12s 过闸后自动挂；
   保险手动 `pin.exe --any <pid>`（15 分钟窗口内进世界）→ 产线重建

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
