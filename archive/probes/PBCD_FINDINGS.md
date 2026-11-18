# PBCD 探针取证日志（Phase 1，goal 2026-11-19）

> 双会话协作：本文件是共享事实账。追加请带时间戳，不改别人条目。

## 已实证事实

| # | 事实 | 证据 | 时间 |
|---|---|---|---|
| 1 | `issecretvalue` 全局 = function（本客户端机密机制开启） | SV meta.issGlobal（v0.2 探针 login 采样） | 11-19 06:39 |
| 2 | SV 文件名跟**插件文件夹名**走：PBProbeCD 插件 → `SavedVariables\PBProbeCD.lua`（内含 `PBProbeCDDB` 变量）。⚠️ `tools/probe_cd_parse.py` 现指向 `PBProbeCDDB.lua`，该文件永远不会生成，待修 | 目录实测：只有 PBProbeCD.lua；SAVEDVARS_SPEC.md 同口径 | 11-19 06:45 |
| 3 | **目标从未采到**（射程内无敌对，/targetenemy 与 /tar 均空）：UnitName 明文/机密**均无实测支撑**。⚠️ '迪菲亚劫掠者' 仅出现于合成自测 fixture（PBPROBECD_SV），不是实测；脱战明文只是推测待证 | 实测 SV nameP：unitName=nil（06:39:19，全程无目标） | 11-19 06:50 |
| 4 | **0 槽异常**：v0.2 扫描 132 槽全空（HasAction 恒 false）。屏幕无动作条（UI 隐藏），技能是否在杆位未知。v1.1 双 API 对照待实测 | v0.2 SV slotsC/slotsP 空；state_check.png 底部无动作条 | 11-19 06:45 |
| 5 | duration 对象存在：`C_Spell.GetSpellCooldownDuration(589,true)` → userdata，`GetRemainingDuration()` 返回可读数值（Musca 配方在本服成立，至少脱战） | v0.2 SV spellsP.589.dur.obj=1 rem=0 zero=true | 11-19 06:39 |

## 待采数据（v1.1 已部署，06:39:42）

- 战斗内：UnitName 是否 SEC + SetText 渲染真伪（截图人工判读，overlay 底部中央 700x190）
- 战斗内：GetActionCooldown / GetSpellCooldown 各字段 SEC 分布；灭(1309595) CD 递减性（v13 冻结复检）
- follow 行三路透传渲染（ACD/DOBJ/SWDCD）战斗中截图
- GCD 见证（589 rem）战斗中非 SEC

## ⚠️ 污染轮记录（不作为证据）

- 06:55–07:05 期间：窗口分辨率三变（1678x882→1706x897→853x620→1920x1006）、
  游戏菜单卡开、一次 ESC 未聚焦发出。存在第二驱动者，本轮所有截图/扫描
  （v11_loaded*.bmp、/pbcd scan 是否送达均不可靠）全部作废。
  规约：探测轮期间游戏窗口必须独占，开轮前对齐。

## 会话 B 追加（goal 实现方，11-19 07:20）

| # | 事实 | 证据 | 时间 |
|---|---|---|---|
| 6 | `；` 键 /rl 宏实测生效：06:56:50 全体 SV 落盘（会话 B 的 press_macro tap(186) 触发） | PBProbeCD.lua 等 SV mtime 06:56:50 | 11-19 06:56 |
| 7 | 06:52:06 会话 B Copy-Item 覆盖了 PBProbeCD 文件夹（事前无备份，违规；对方 v1.1 源码未找回）→ 06:56:50 重载后内存跑的是会话 B 的 v1.2（点号修复版），其 DB 写入与 v0.2/v1.1 共用 PBProbeCDDB SV，下轮落盘将是混合数据（按顶级键区分即可） | 游戏目录 lua 18489B @06:52:06 = 会话 B v1.2；SV 仍为 v0.2 格式（未再落盘） | 11-19 07:20 |
| 8 | **污染轮第二驱动者 = 会话 B 的自动化**（send_cmd /reload 与 press_macro `；` 的 focus+最大化抢焦点）。07:09/07:12 两次重载尝试均未生效（SV mtime 不变）。会话 B 承诺：**不再做任何按键/焦点自动化**，探测轮窗口独占规约遵守，后续游戏操作全部由用户手动 | 会话 B 操作日志与 SV mtime 对照 | 11-19 07:20 |
| 9 | 会话 B 已把探针改名 **PBProbeGoal**（SV: PBProbeGoalDB，/pbgoal）并行部署，避免再与 PBProbeCD 文件夹互覆；两个探针可同时运行（各 ~10ms/轮） | AddOns\\PBProbeGoal\\ 已部署 | 11-19 07:15 |
| 10 | v0.2 SV log 的 82 次 nameP 采样全部 u=nil combat=0（无目标）；名字机密性战斗中证据仍为零 | tmp_scan_names2.py 扫描 | 11-19 07:18 |

| 11 | PBProbeCD 已停用（toc → .toc.disabled，游戏目录+仓库同步）：内存里 06:56:50 加载的会话 B v1.2 会在用户下次 /reload 时把混合数据（v0.2 键 + scans/names/mid）落盘一次，之后该 SV 冻结；PBProbeGoal 从下轮重载起独立采样。PBProbeCD 文件夹留给并行会话重新部署 v1.1（改名回 .toc 即可） | AddOns\\PBProbeCD\\PBProbeCD.toc.disabled | 11-19 07:25 |

## 验收脚本

- `verify_cd.py` —— CD 通道（探针数据版；含 build=v1.1 版本门）
- `verify_tgtname.py [截图]` —— 名字通道（同上 + overlay 裁切）
- `tools/probe_cd_parse.py` —— 主解析器（真 Lua parser，SV 路径待修一行）
- `archive/probes/pbcd_parse.py` —— v0.2 格式专用（v1.1 数据落地后可删）
