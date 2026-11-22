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

| 12 | **07:35:41 用户 reload 落盘（混合 SV 已解析，归档 probe_mixed_2026-11-19-07-43-50.json）**：① 名字采样 5 条：两个 NPC 目标（瑟迪克·普罗斯、戈罗林·钢眉）**脱战明文** s:前缀，idSecret=b:false；无敌对/战斗样本。② special 探针：1309595/589/2944/15286/8092/17/7128/602/2791/14752 全部 cd=tbl + dobj=ud + rem 可读（脱战）；32379 返回 nil（本服灭确为 1309595）。③ **0 槽异常实锤：login 扫描 120 槽活槽=0**（HasAction 全 false，swdSlot=nil）——动作条枚举源对本角色不可用，Phase 2 枚举源需改技能书/白名单，或确认动作条是否被隐藏/未配置。④ build=None：06:56:50 加载的是点号 bug 版 v1.2（do 块崩，SLASH/build 未执行，但 OnEvent/OnUpdate 已挂故数据照采）；渲染无输出。⑤ PBProbeGoal SV 未生成（下次 unload 才落），推测已加载 | SV 解析 | 11-19 07:45 |

| 13 | **更正 #12-③："0 槽异常"是解析格式漂移不是事实**。login 扫描实际 has 分布 b:true×65 / b:false×55（用户确认技能都在）。根因：会话 B tag() 布尔产 `b:true`，而 probe_slot/mid/find_follow_slot 比较写死 `b:1` → 提前返回丢掉全部 info/acd，verify_tgtname 的 exists 判定同病（`b:True`）。已修：tag() 归一 `b:1`/`b:0`，PBProbeGoal v1.2.1 已部署，下次 /reload 生效后重采槽位表 | tmp_has_dist.py 实测分布 + 修复 diff | 11-19 07:55 |

| 14 | git add -A 把并行会话的 game_addons/PBDirect/（直施闭环 PoC，默认关）一并提交进 185009e——非会话 B 意图合入，仅顺手入库，未部署游戏目录；如需回滚单独 revert 该路径 | git log 185009e | 11-19 08:16 |

| 15 | **08:53 PBProbeGoal SV 落盘（v1.2.1，b:1 归一生效，解析 tools/probe_goal_parse.py）**：① 65 槽全量 info/acd/spell CD：灭=槽 55（spell 1309595）、拥抱=31/67（15286）、瘟疫阶=19（19277）、心爆=43（8105）、宏槽 18/54/66/78、物品/宠物槽若干；② **关键实锤：法术 CD 不映射槽位层**（灭槽 55 acd 恒 st=0/du=0）→ 纯槽层 mux 无效，已修：cd_final_sec 共用合并（法术层 duration 对象回退 + slot→spell 缓存 + uncertain→999），PixelBridge.lua 已部署；③ GetActionInfo **脱战**可用（info=spell:n:... 实证）；战斗中未知（唯一一条 OOC 证据，战斗扫描时看 info 是否变 THROW/SEC——已列待采）；④ OOC 全部 spell 层 rem 可读；⑤ mid=0 份（战斗采样仍缺，用户今天不方便）；⑥ login 扫描 2.5ms | SV 解析 | 11-19 09:10 |

## 待采数据（更新 11-19 09:15）

- 战斗中：GetActionInfo 是否仍明文（info 变 THROW/SEC = slot_spell 失效 →
  mux 该槽退化为 000 的静默失效路径，--live 已加战斗中 mux 活性检查）
- 战斗中：CDMUX/SWDCD 是否出 SEC/999；名字 SEC 与否
- 战斗中：灭 CD 递减性（v13 复检）

| 16 | **游戏目录 PixelBridge.lua 曾回退到 08:15 版**（09:15:50 写入，缺 cd_final_sec/slot_spell mux 修复；内容 = 185009e，非并行会话新改动，仅 2 行旧注释差异）。用户退出游戏后重新部署 ce2536a 最终版（MD5 校验一致，cd_final_sec 在位）。提醒：下轮登录前勿再从旧副本同步，以 repo 为准 | MD5 对比 + diff | 11-19 09:35 |

## 验收脚本

- `verify_cd.py` —— CD 通道（探针数据版；含 build=v1.1 版本门）
- `verify_tgtname.py [截图]` —— 名字通道（同上 + overlay 裁切）
- `tools/probe_cd_parse.py` —— 主解析器（真 Lua parser，SV 路径待修一行）
- `archive/probes/pbcd_parse.py` —— v0.2 格式专用（v1.1 数据落地后可删）

## 会话 B 编辑声明（11-19 08:00）

- 会话 B 即将实施 Phase 3：PixelBridge.lua 新增 3 格（slots 10-12：
  CDMUX/SWDCD/TGTHASH，4×3 网格恰好 12 容量，几何零改动）+ 独立 OnUpdate
  mux 导出器（不碰 PBRotate）。改前已备份 archive\tmp_ref\PixelBridge.lua.bak-20261119-cdmux。
- **并行会话请勿同时编辑 PixelBridge.lua / pixelbridge.py**，冲突请以账本协调。

## 会话 B：Phase 3 完成登记（11-19 08:20）

- PixelBridge.lua：CDMUX/SWDCD/TGTHASH 三格（slots 10-12）+ mux 导出器 +
  duration_sec 电池补 GetRemainingDuration。已部署游戏目录（146458B @08:15）。
- pixelbridge.py：CELLS 同步 + parse_cdmux/swdcd_left + selftest 单元断言 +
  run_auto 帧循环 cd_map 累积 + TGTHASH 变更日志 + SWD 消费接 SWDCD 真值 +
  HASH_NAMES 持久化（pb_hashnames.json，非 C 盘）。
- verify_cd.py 追加 --live 模式（生产通道采样验收，无游戏时正确 FAIL）。
- 回归：pixelbridge.py test 11/11 全绿，selftest 全绿。
- 待用户：/reload 装载新格 → verify_cd.py --live 实测；战斗采样（今天不方便，
  留待下次）。

## 判据规约（11-19 09:40，会话 B）

- 「新版 PixelBridge 是否真加载」唯一判据 = **下次登录后 verify_cd.py --live 能解出
  CDMUX 格 6 位数字**。SV 里的 diag/时间戳不可作准：用户 09:31 前退出时内存
  跑的是 185009e 旧版，退出落盘会留下旧版痕迹（mux 不写 SV，故 CD 通道本身
  无污染，但 diag 类字段是旧版语义）。

## 挂起清单（11-19 17:25，阻塞在用户操作——恢复时按此执行）

| # | 挂起项 | 完成判据 | 恢复后第一步 |
|---|---|---|---|
| H1 | 新网格装载验证 | SV 出现 host_visible/cells_n/cell_ids 三键且 cells_n=12、host_visible=T | 用户置前游戏窗口 → 跑 tools/two_reload.py（两轮 ；）→ python -X utf8 -c "parse PixelBridge SV 查五键" |
| H2 | 生产通道实测 | verify_cd.py --live 30：CDMUX ≥2 槽轮转 + SWDCD 在界 + （若有战斗帧）战斗 mux 活性 PASS | H1 完成后直接跑 python verify_cd.py --live 30 |
| H3 | 战斗中证据（用户说今天不方便） | 一场仗 + /reload 后：PBProbeGoal SV mid≥3 份、spellsC/nameC 非空 → CD 战斗中明文/机密、名字 SEC 与否、灭 CD 递减复检 | 打完仗 /reload 后跑 python tools/probe_goal_parse.py + python verify_cd.py |

注意：游戏会话 06:18 启动，内存版落后磁盘三个版本（08:15 三格/09:15 mux 修复/遥测版），
任何 reload 前的游戏内观察都不可信；磁盘部署已全部到位（MD5 校验过）。

| 17 | **战斗首批样本落地（18:33 reload 落盘，mid=6 份 t=43160-43175，用户放灭 1 次）**：① **战斗中法术层 `C_Spell.GetSpellCooldown(1309595)` 灭 = SEC/SEC**（st/du 双机密），isActive 布尔可读（b:0→b:1 @t=43163，与放灭时刻吻合）→ **SWDCD 格战斗中导 999**，Python 回退本地记忆 = 设计兜底路径确认；② gcd589=SEC（战斗中法术层 GCD 读数机密）；③ **槽层 acd 战斗中明文**（combat_start 全槽 GCD du=1.5 可读；combat_end 瘟疫槽19 du=24、sp_rem=7.134）；④ **GetActionInfo 战斗中可用**（info 全明文）→ slot_spell 缓存无静默失效；⑤ actives=0（光环不可读，与旧结论一致）；⑥ ⚠️ 与 mbCdRaw（11-16 #durIsSecret=false）矛盾——mbCdRaw 结论不能外推到本轮 API/法术；字段级分裂（布尔可读/数值 SEC）与 BEHAVIOR_MATRIX 一致；⑦ 名字战斗中 SEC 与否：**本轮未采**（mid 无 name 字段，SV 无 nameC 键），维持 HANDOFF_MAIN 记载（机密）+未复检；⑧ 灭 CD 递减复检（v13）：du/st 均 SEC，法术层无法观测递减，战斗中真值只能靠本地记忆 | SV 解析 + verify_cd --live PASS（17:39，CDMUX 11 槽轮转/SWDCD 在界/TGTHASH=274660） | 11-19 18:36 |

| 18 | **更正 #17-③ + 坑#1 改判 + 停止条件触发（源码复盘）**：① actives 语义 = 槽层 acd du 为明文 n: 且 >3s 的槽数（PBProbeGoal.lua:241-254）；瘟疫 24s（43158.152-43182）与灭 10s（43163 起）两个 >3s CD 覆盖全部 6 份采样窗口却 actives=0、slots 全空 → **战斗中段槽层真实 CD 也不可读**；#17-③「槽层明文」只在 combat_start/end 事件边缘成立（combat_end t≈43175.02 由 sp_rem=7.134 反推）。**战斗中段三路全 SEC**：法术层表（swd=SEC/SEC）、duration 对象（gcd589=SEC）、槽层真实 CD（actives=0）。② **坑#1 改判**：OOC 槽层可映射真实 CD（combat_end 槽19 acd du=24 实锤）；原「法术 CD 不映射槽位层」误判根因 = OOC 永远放不出灭，观察不到运行中 CD，0/0 是 CD 未运行的自然结果。③ mbCdRaw(8092) 与今日矛盾 reconcile：**零 CD 法术豁免机密化**假设（du=0 恒 ready 无可藏值）；README:178「服务器 CD 明文」需加范围限定。④ **goal 停止条件「CD 全机密」触发**：战斗中通道导 999 + OOC 通道 PASS 为终态，按规约不再挖战斗中读 CD 路线。⑤ 名字战斗中 SEC 仍零样本 | mid slots 字段原始值（6 份全空）+ 探针源码 241-254 行 | 11-19 18:50 |

| 19 | **H3 结案：战斗中 UnitName 明文（改判 #17-⑦，范围限定）**：探针 v1.3（mid 补 name 字段，commit 1699474）11-20 01:16 落盘 16 份：**15 份明文**（平原狼蛛 t=68725-68743 / 枯木掷斧者 t=68794-68815，两场仗）+ 1 份无目标空档（t=68746 exists=b:0，切目标瞬间），SEC 0，nmSec（ShouldUnitIdentityBeSecret）全 b:0。**判定「战斗中」依据**：mid_sample 仅在 UnitAffectingCombat("player")=b:1 时触发（OnUpdate 门控+3s 节流），且同批 gcd589=SEC、actives=0 与 #18 中段特征一致——非边缘误采。**改判范围限定**：仅 UnitName/GetUnitName 对当前目标、插件 OnUpdate 调用（无 PBRotate taint）；未验证多目标/特殊字符名/重选时机。**生产格旁证**：verify_tgtname --live 600s 43 帧战斗哈希（478007=山地秃鹰幼崽 / 703624=高地阔步龙，byte×31 反查 SV 脱战名一致）→ TGTHASH 生产格战斗中出真名哈希；口径缺陷：当时 --live 无逐帧时间戳，边缘/中段不可切，不作主证据（脚本已补逐帧落盘）。**边界**：nmSec=b:0 只对名字字段负责，同批 CD 字段仍 SEC（字段级分裂与 #17-⑥ 一致），不得拿 nmSec 推 CD 机密性。SV build 暂记 v1.2（旧标记位残留，PLAYER_LOGOUT 修复后下次落盘自愈） | PBProbeGoal SV mid.nm 明细 + archive/probes/_h3_live.log + 哈希反查 | 11-20 01:40 |

## 版本基线（11-19 17:30）

- 遥测版 PixelBridge.lua 已入库：commit e308cc7（host_visible/host_alpha/
  host_point/cells_n/cell_ids 5 条 rec 在 pb_diag_collect）。
- repo ↔ 游戏目录 MD5 一致：FCEE8F4D…（实测 True）。
- gitignore 已补 tmp_*/ *.bmp——诊断二进制不再入库（5.7MB bmp 已 git rm --cached）。

| 20 | **新通道发现 + 写入时机定性（/combatlog 引擎日志）**：① **内容真值**：引擎写日志不遮 Secret——自己的 589/19277/15286/1309595 全是明文 spellId + 目标 GUID/真名（"本地词元每天"，Player-6746-071489C8）+ 施法失败原因（"没有目标"），Secret 只遮 addon API 不遮引擎日志（WoWCombatLog-112026_014548.txt）。与 #19 名字通道独立交叉验证。② **写入时机**：战斗中零 flush——延迟采样 120 拍 size 恒 790903（lag 3.7→30s 单调增），采样结束后 01:55:59-01:56:08 才批量落盘（mtime 01:56:09）；无轮转（Logs 下仅一份新文件）。③ **定位**：脱战对账真值源（DoT 在否/CD 真实起手/目标身份/施法失败原因），**不能**支撑战斗中秒级决策——战斗中不读屏仍无解（色块/999 兜底仍是唯一实时通道），与 #18 停止条件方向一致。延迟判定标准：增长拍 lag P95≤2s（实测未达，样本全为无增长拍）。**脱战 flush 近即时**（末行 01:56:08.5758 / mtime 01:56:09 → <1s），战斗结束瞬间即可读日志补 DoT/CD 真值。 | archive/probes/_combatlog_lat.jsonl（120 拍，已入库）+ 日志留存副本 archive/probes/combatlog_112026_014548.txt | 11-20 02:00 |

| 21 | **一键宏（PBRNEXT = /run CastSpellByID(PBRNextSpellID)）战斗中被拦实锤**：用户 11-20 实机战斗中按宏键，ForeverHub 捕获 ADDON_ACTION_FORBIDDEN AddOn 'PBRotate' tried to call the protected function 'UNKNOWN()'，自诊断同时报「施放 100 成功 0 被拦 0」「tainted=false」。**成因未定位**（候选：宏体 /run 执行路径本身受保护 / CastSpellByID 在本服为 protected / 污染值——与 tainted=false 不符，待区分）。**操作性结论：一键宏（插件决策+单键施法）战斗中不可用**（实测按了无反应），维持翻页宏方案（changeactionbar 不受保护、R 放真实技能格可过，与 2026-11-19 翻页定案互证）。零视觉实时链路 = 手动翻页+R（人读插件提示）或 auto 截屏翻页，二选一 | 用户实测聊天日志（ADDON_ACTION_FORBIDDEN 捕获 + /pbrf 自诊断输出） | 11-20 02:30 |

| 22 | **后台发键（PostMessageW）实测成立 —— 无需前台/焦点/注入**：① **普通绑定可达**：游戏在后台（前端=Pi Web/微信，日志逐次记录 `[前台=bg:...]`）投 C → 角色面板弹出并关闭；② **宏执行路径可达**：后台投 5（changeactionbar 纯宏）→ 动作条翻页；③ **不抢焦点**：投递瞬间游戏未跳到前台（用户观察确认）；④ **投递方式对比**：PostMessageW 有效，SendMessageW 无效（与炉石 hsfix 相反——本客户端同步投递不被处理）；⑤ **边界**：本次验证的是"按键/宏无条件执行"路径，与 #21 的 ADDON_ACTION_FORBIDDEN 不矛盾（那次是插件污染值参与施法被保护）——**插件决策+直接施法仍被拦，可行形态仍是「外部读屏决策 + 后台投翻页键」**，与现有 auto 架构一致，仅把 keybd_event 换成 PostMessageW；⑥ **读值侧仍要求窗口不被遮挡**（mss 截屏，README 已知限制）。 | _postmsg2_out.log / _hotkey_out.log / _pagekey_out.log（逐次前台记录） | 11-20 03:10 |

| 23 | **用户显式授权只读进程内存（红线范围变更）+ 句柄层实测**：① **授权**：2026-11-20 用户在原话「我允许 去读」明确授权只读访问 Wow.exe 进程内存；**范围限定**：只读（ReadProcessMemory）、不修改、不注入 DLL、不挂钩；风险由用户承担（事先已完整告知：行为模式风控为主，非内存扫描；客户端更新后地址需重定位）。② **原文核查**：SECRET_SPEC.md / CONTRACT.md 中并无成文「禁止读内存」条款（仅 README:160 写「零注入」）——故非"改条款"而是新增授权记录。③ **句柄层实测**（_memprobe.py，pid 31436，64 位）：OpenProcess 的 QUERY_LIMITED(0x1000) / QUERY_INFORMATION(0x400) / VM_READ(0x10) / 组合(0x410) **全部成功**，IsWow64=False → **客户端未在句柄层拦截外部进程打开**；此前"反作弊会拒绝 OpenProcess"的推断被证伪。④ 风险口径修正：不因此断言"安全"——封号主因按同类项目定案为服务端行为模式判定，非内存扫描；但句柄可达意味着技术路径无阻碍。 | _memprobe.py 输出（四种权限全成功） | 11-20 03:30 |

| 24 | **决策记录：buff 真值走内存不走色块（防未来重挖）**：① **why 内存**：buff 判定需要「在场+剩余时间」10Hz 粒度（keeper 例行刷新 300s/1500s 节奏 + 点掉秒级识别）；内存端 aura 记录 +0x10=end_tick（GetTickCount 过期真值，探针实证）为明文，无 secret 问题（增量 24 实锤）。色块端 UnitAura 的 duration/expiration 在本服是否 SEC **未实证**，且每格仅 6 位编码，3 个 buff 的在场+剩余时间要新增 3-6 格——动 CONTRACT 双侧（铁律一）。② **why 不挤色块**：12 格（4×3）已服务 HP/SKILLMASK/CDMUX/SWDCD/TGTHASH 战斗决策流，格子资源紧张；且色块依赖 mss 截屏——**窗口被遮挡即瞎**（#22-⑥），keeper 是后台长驻，遮挡概率不可忽略；RPM 不受遮挡影响。③ **授权链**：只读 RPM = 账本 #23 用户显式授权（2026-11-20），血量层（增量 14）先行验证了该通道产线可行性，aura 层（增量 14-26）复用同一原语。④ **边界**：若未来想把 buff 并回色块（如内存地址因客户端更新失效且不想重锁），先实证 UnitAura 的 secret 边界 + 评估格子预算，再动 CONTRACT——不要默认「色块天然可行」。 | HANDOFF 增量 24-26 + aura_record 结构探针记录 + CONTRACT.md 12 格表 | 11-23 |
