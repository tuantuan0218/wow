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

## 验收脚本

- `verify_cd.py` —— CD 通道（探针数据版；含 build=v1.1 版本门）
- `verify_tgtname.py [截图]` —— 名字通道（同上 + overlay 裁切）
- `tools/probe_cd_parse.py` —— 主解析器（真 Lua parser，SV 路径待修一行）
- `archive/probes/pbcd_parse.py` —— v0.2 格式专用（v1.1 数据落地后可删）
