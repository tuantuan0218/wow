# CD / 名字 非视觉通道 — 交接文档（2026-11-19）

> 与 HANDOFF_MAIN.md（打怪循环）、HANDOFF_BUFFS.md（脱战 buff）并列。
> 本文只讲本轮 goal：**全动作条 CD 非视觉导出** + **目标名字非视觉识别**。
> 共享事实账：`D:\tdsh\wow\archive\probes\PBCD_FINDINGS.md`（18 条，带时间戳）。
>
> ⚠️ **本文取代 HANDOFF_MAIN.md 中关于格位/协议的部分**（旧文写 28 格、
> PBRotate v10.4；现状是 **12 格**、PBRotate **v11-gcd**）。旧文仅 v7 痛容器
> 那段（原生 AuraContainer 配方）仍有参考价值。**别按 28 格契约动手。**

## 文件地图（当下真实路径）

```
D:\tdsh\wow\
├─ game_addons\
│   ├─ PixelBridge\        12 格渲染 + 网格自证遥测   （主力，已部署）
│   ├─ PBProbeGoal\        CD/名字探针 v1.3（/pbgoal，SV=PBProbeGoalDB；
│   │                       v1.3 新增 mid 名字采样，PLAYER_LOGOUT 刷写 build）
│   ├─ PBProbeCD\          并行会话探针（.toc.disabled，已停用防 SV 冲突）
│   ├─ PBRotate\           决策（v11-gcd，本次未动）
│   └─ PBDirect\           并行会话直施 PoC（默认关，顺带入库）
├─ pixelbridge.py          12 格解码 + run_auto + parse_cdmux/swdcd_left
├─ verify_cd.py            CD 验收（探针版 + --live 生产版）
├─ verify_tgtname.py       名字通道验收
├─ tools\probe_cd_parse.py   真 Lua SV 解析器（PBProbeGoal/PBProbeCD 共用）
├─ tools\probe_goal_parse.py 槽位表/名字/特定 ID 解析
├─ tools\probe_cd_slots.py   活槽快捷列表
├─ tools\cal_diag.py         CAL_MISSING 三分诊断（双管线 + 逐格色普查）
├─ tools/two_reload.py         两轮 ；reload + SV mtime 轮询（H1 用）
├─ CD_CHANNEL_SPEC.md        协议设计稿
├─ README.md                 12 格协议表 + 事故史
└─ archive\
    ├─ probes\PBCD_FINDINGS.md  账本（权威事实源，17 条）
    └─ docs\HANDOFF_CD_CHANNEL.md 本文
```

部署目录 = `D:\World of Warcraft\_forever_\Interface\AddOns\{PixelBridge,PBProbeGoal}\`
SavedVariables = `D:\World of Warcraft\_forever_\WTF\Account\155878451#2\SavedVariables\`
（仅 /reload 或退出时落盘；**文件名跟插件名走**，不是 SV 变量名）

## 目标

两条"不使用视觉"的通道：
- **A. 全栏位 CD**：Lua 逐槽读动作条 1-120 冷却 → 色块格 mux 传输 → Python 解码入库；
  灭（SWD）CD 真值由该通道根治（替换 Python 本地 `SWD_CD=10s` 记忆）。
- **B. 目标名字**：`UnitName("target")` 机密值 SetText 透传渲染 → 目标名识别
  （仅日志/人看，**不入控制流**，糊名防线不拆）。
- 红线：**禁止使用视觉**（OCR/截图判读全部排除，easyocr 已弃用且 C 盘残留已清）。

## 当前状态（截至本文）

| 项 | 状态 |
|---|---|
| 代码实现 | ✅ 完成并提交（Phase 1-3 全落地） |
| 版本基线 | commit **2f93ab6**；PixelBridge.lua MD5 **FCEE8F4D…**，repo ↔ 游戏目录一致 |
| 部署状态 | ✅ 已部署到 `AddOns\PixelBridge\` ⚠️ **游戏内存未加载**（06:18 老会话，落后磁盘三个版本：08:15 三格 / 09:15 mux 修复 / 遥测版） |
| 合成图验收 | ✅ `pixelbridge.py test` 11/11、`selftest` 全绿（含新单元断言）、`replay` 全过 |
| 实机验收 | ✅ **PASS**（11-19 17:39 `--live 30`：CDMUX 11 槽轮转 + SWDCD 在界 + TGTHASH=274660） |
| 战斗证据 | ⚠️ **部分**（mid=6 份，账本 #17/#18）：战斗中 CD 三路全 SEC → **停止条件触发，通道判死**（999+本地记忆为终态）；名字战斗中零样本；GetActionInfo 仅边缘实证 |

## 判据规约（重要）

- **「新版是否加载」唯一判据** = `python verify_cd.py --live` 能解出 CDMUX 格 6 位数字。
  SV 里的 diag/时间戳**不作准**（退出时旧内存版会落旧语义痕迹）。
- 版本漂移排查先做 MD5 对比：`repo game_addons\PixelBridge\PixelBridge.lua` vs
  `D:\World of Warcraft\_forever_\Interface\AddOns\PixelBridge\PixelBridge.lua`。

## 交付物

### 1. 色块协议扩到 12 格（4×3 网格恰满，几何零改动）

| 格 | id | 编码 | 数据源 |
|---|---|---|---|
| 10 | CDMUX | `SSSCCC` 6 位 | GetActionCooldown 轮转 mux（每拍一槽，65 槽 ≈1.3s/轮；999=机密标记；000000=无活槽） |
| 11 | SWDCD | 3 位 | `C_Spell.GetSpellCooldown(1309595)` 直读，灭 CD 真值 |
| 12 | TGTHASH | 6 位 | `UnitName("target")` 明文名 `byte×31 mod 1e6` 哈希（机密名→`--`；仅日志） |

### 2. Lua 侧（PixelBridge.lua，独立 OnUpdate，**不碰 PBRotate**）

- `pb_cd_mux_step` / `pb_cd_mux` / `pb_swd_cd` / `pb_tgt_hash`
- `cd_final_sec`（共用合并语义）：法术层 duration 对象真值优先 → 对象在但读不出=999 → 两层无信息=0
- `slot_spell`：槽→法术缓存（10s 重建），`GetActionInfo` + `GetMacroSpell`
- `spell_rem_sec`：`C_Spell.GetSpellCooldownDuration(sid,true)` → `GetRemainingDuration()`
  （Musca `SecretRestrictions.lua:117` 实证方法名；旧电池漏了这个）
- 网格自证遥测（`pb_diag_collect`）：`host_visible` / `host_alpha` / `host_point` /
  `cells_n` / `cell_ids` —— **非视觉**判定网格在不在、几格

### 3. Python 侧（pixelbridge.py）

- `CELLS` 同步 +3；`parse_cdmux` / `swdcd_left` 解析器 + selftest 单元断言
- `run_auto`：`cd_map` 快照累积（slot→剩余秒，纯记录层）+ TGTHASH 变更日志
- SWD 消费改接 `SWDCD` 真值（999/None → 回退本地记忆）
- `HASH_NAMES` 映射表持久化（`pb_hashnames.json`，非 C 盘；**运行时生成，不在仓库**）

### 4. 探针与验收脚本

- `game_addons/PBProbeGoal/`（v1.3，`/pbgoal`，SV=PBProbeGoalDB；
  v1.3 新增：mid 名字采样 + PLAYER_LOGOUT 版本刷写）——
  独立部署避免与并行会话 PBProbeCD 的内存全局变量名冲突
  （SV 文件名本来就不同名，冲突风险在全局变量 PBProbeGoalDB/PBProbeCDDB）
- `tools/probe_cd_parse.py`（真 Lua parser）、`tools/probe_goal_parse.py`、
  `tools/probe_cd_slots.py`、`tools/cal_diag.py`（CAL_MISSING 三分诊断）
- `verify_cd.py`（探针数据版 + `--live` 生产版，含战斗中 mux 活性检查）
- `verify_tgtname.py`（名字通道）
- `CD_CHANNEL_SPEC.md`（协议设计稿）、README 12 格协议表

## 已实证事实（脱战）

| 事实 | 证据 |
|---|---|
| 65 个动作条槽有内容，灭=**槽 55**（spell 1309595）、拥抱 31/67、瘟疫阶 19、心爆 43 | PBProbeGoal SV login 扫描（2.5ms） |
| CD 五字段脱战明文（du/st/act/en） | spellsP 全 ID |
| duration 对象存在且 `GetRemainingDuration` 可读 | dobj=ud / rem=数值 |
| `GetActionInfo` **脱战**可用（info=spell:n:…） | login 扫描 |
| NPC 目标名脱战明文 | 瑟迪克·普罗斯 / 戈罗林·钢眉（s: 前缀） |
| `C_Secrets.ShouldCooldownsBeSecret()` = false | 扫描段 gcdSecret |

## ⚠️ 未实证 / 已结案（11-19 18:50 账本 #18 更正后）

1. **战斗中 CD 可读性：已结案（通道判死）**——战斗中段三路全 SEC：法术层表（swd=SEC/SEC）、duration 对象（gcd589=SEC）、槽层真实 CD（actives=0，源码语义复盘账本 #18）。明文仅存在于 combat_start/end 事件边缘。**goal 停止条件「CD 全机密」触发**：战斗中导 999 + 本地记忆兑底为终态，不再挖战斗中读 CD 路线
2. `GetActionInfo` 战斗中可用性：**仅边缘实证**（combat_start/end info 明文）；中段未采，若中段失效 → mux 退化 000，已被战斗中 999 判死盖过，无实际影响
3. `UnitName("target")` 战斗中是否 SEC：✅ **已复检改判（11-20 账本 #19）**——战斗中明文（15/16 份，探针 v1.3 mid.nm；范围限定：当前目标、插件 OnUpdate 调用；nmSec 只对名字字段负责，CD 字段仍 SEC）。HANDOFF_MAIN.md 旧判「机密」留痕不删
4. 灭 CD 战斗中递减性（v13）：du/st 均 SEC，法术层无法观测递减——同 1，终态即 999 + 本地记忆

## 今天踩过的四个坑（复现特征比结论更有价值）

1. **法术 CD 不映射到槽位层**：灭在槽 55，但 `GetActionCooldown(55)` 恒 `st=0/du=0`。
   纯槽层 mux 上线即全导 0（"有通道但没数据"）。→ 必须落法术层 duration 对象。
   ⚠️ **已被账本 #18-② 改判**：真实运行中 CD 会映射槽层（combat_end 槽19 du=24 实锤），
   误判根因 = OOC 永远放不出灭，0/0 只是 CD 未运行；但战斗中段槽层照样 SEC，
   不影响「战斗中 999 + 本地记忆」终态。
2. **tag 布尔格式漂移**：`tostring(true)` 产 `b:true`，消费端比较写死 `b:1`
   → `probe_slot` 提前返回，65 槽的 info/acd 全部丢失，且**看起来像"动作条全空"**。
   → 布尔统一归一 `b:1`/`b:0`。
3. **游戏目录被回退**：09:15 前部署副本曾变回 08:15 版（缺 mux 修复）。
   → 每次改完 MD5 比对；发现不一致先 diff 再覆盖（避免互相覆盖）。
4. **CAL_MISSING 的第一反应**：查遮挡 / 最小化 / 分辨率变化，**不是**怀疑实现。
   `tools/cal_diag.py` 做三分判定（PrintWindow vs mss 双管线 + 逐格色普查）。
5. **探针 build/buildAt 标记不可靠（11-20 实证）**：v1.3 实跑期间 SV 仍落
   v1.2 / 旧日期；可确定的事实 = 落盘值来自重载前旧内存、标记不反映实跑
   版本。成因未定位（候选：战斗中 reload 静默拦截 RegisterEvent / 落盘
   时序，均未验证）。**「新版是否加载」唯一判据 = SV 出现新字段**
   （v1.3 ⇔ mid 有 nm，已在 SV 实证），build 标记只作参考。

## 协作规约（双会话）

- 共享事实账 = `archive/probes/PBCD_FINDINGS.md`，追加带时间戳、不改别人的条目。
- `PixelBridge.lua` / `pixelbridge.py` 同一时刻只由一方编辑，动手前在账本声明。
- 并行会话的 `PBDirect/`（直施闭环 PoC，默认关）已被 `git add -A` 顺带入库，未部署。
- 本会话自我约束：**不做任何按键/焦点自动化**（今早 focus 抢焦点污染过一轮实测）。

## 挂起清单（恢复按此执行，判据见账本）

| # | 挂起项 | 状态 |
|---|---|---|
| **H1** | 新网格装载验证 | ✅ 11-19 17:39：SV 五键全出（`cells_n=12`/`host_visible=T`）+ `--live` 解出 CDMUX |
| **H2** | 生产通道实测 | ✅ 11-19 17:39：`--live 30` PASS（CDMUX 11 槽轮转 + SWDCD 在界 + TGTHASH） |
| **H3** | 战斗中证据 | ✅ 11-20 结案：CD 侧按停止条件判死（#17/#18）；名字侧 **改判**——探针 v1.3 mid.nm 15/16 明文（1 份无目标空档，SEC 0，nmSec 全 b:0）→ **战斗中 UnitName 明文**（范围限定见账本 #19），TGTHASH 生产格战斗中出真名哈希（--live 43 帧反查=真实怪名，**仅旁证，口径缺陷见账本 #19**） |

## 停止条件（goal 原文约定）

探针若实证通道死（渲染遮罩 / CD 全机密 / 名字战斗中 SEC 且无备选）：
记录证据 → 报告已尝试路径与阻塞点 → 不再挖同类路线。
特别地：名字通道若战斗中 SEC，因「禁止视觉」红线，**战斗部分判死**，
仅保留脱战明文哈希通道（日志用途）。
