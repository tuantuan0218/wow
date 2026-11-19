# PixelBridge — 单文件闭环

截屏 → 解码 → 规则 → 后台发键。与游戏内 `PixelBridge` 插件配套
（插件把机密值 `SetText` 渲染到固定色块锚点，本程序只看屏幕）。

不读进程内存，`Secret` 机制免疫。

## 色块协议（2026-11-19 起 12 格 = 4×3）

| 格 | id | 编码 | 数据源 |
|---|---|---|---|
| 1 | CAL | 品红锚 "0123456789" | — |
| 2-4 | HP/HPMAX/COMBAT | 数字 | UnitHealth 等明文 |
| 5 | TGTEXIST | 0/1 | UnitExists |
| 6 | SKILLMASK | PBRotate 决策 | _G（1痛 2瘟 3拥 4爆 0待机） |
| 7-8 | TGTHPMAX/TGTHP | 数字 | 机密值 SetText 透传 |
| 9 | DOTSECS | "PPLLDD" 6 位 | PBRotate dotState 回执账 |
| 10 | CDMUX | "SSSCCC" 6 位 | GetActionCooldown 轮转 mux（每拍一槽，65 槽≈1.3s/轮；999=机密标记） |
| 11 | SWDCD | 3 位 | GetSpellCooldown(1309595) 直读（灭 CD 真值，999=机密→Python 回退本地记忆） |
| 12 | TGTHASH | 6 位 | UnitName("target") 明文名 byte×31 mod 1e6 哈希（机密名→--；仅日志/识别，不入控制流） |

CDMUX/SWDCD/TGTHASH 的 Lua 侧全在独立 OnUpdate（不碰 PBRotate decide()，
v13 冻结铁律）；机密值一律 pcall 包裹，读不出打 999/-- 标记。详见
`CD_CHANNEL_SPEC.md` 与探针账本 `archive/probes/PBCD_FINDINGS.md`。

## 文件

```
pixelbridge.py       唯一程序（50 KB，1036 行）
pb_log.jsonl         取证日志（每帧一行 JSON，20MB 轮转，只留 1 天）
```

## 命令

```bash
python pixelbridge.py test                # 合成图解码自检（无需游戏）
python pixelbridge.py selftest            # 规则门控矩阵全验证
python pixelbridge.py replay LOG...       # 历史 JSONL 回放验证
python pixelbridge.py once                # 截屏解码一次，打印 JSON
python pixelbridge.py run [--dry] [--quiet] [--log pb_log.jsonl] [--interval S] [--frames N]
python pixelbridge.py auto [--interval S] [--retry-gap S] [--frames N]
                                          # 全自动：PBRotate 决策 → 发键（End=紧急停止）

常驻运行：

```bash
I:\Python314\python.exe -X utf8 -u pixelbridge.py run --quiet --log pb_log.jsonl
```

## 规则

| 规则 | 条件 | 键 | 冷却 |
|---|---|---|---|
| `pwf` | `buffmiss & 1`（缺韧） | `.` | 3s |
| `innerfire` | `buffmiss & 2`（缺火） | `/` | 3s |
| `ds` | `buffmiss & 16`（缺神圣之灵）| `,` | 3s |
| `pwf_soon` | 韧剩余 `0<dur<60` | `.` | 3s |
| `innerfire_soon` | 火剩余 `0<dur<60` | `/` | 3s |
| `shield` | 战斗中 + 掉血 + 无虚弱灵魂 | `7` | 30s |


统一门控（`RULES` 之外）：

- `buffmiss & 8` 喝水 → 全部规则跳过（客户端会拒收）。~~`& 4` 骑乘~~
  骑乘门 2026-11-14 解除（韧/火/灵施放不下马，用户定案：脱战骑乘也要补）
- 刚脱战 `peace < 2` → buff 类规则跳过（会被吃掉）
- 刚见过战斗 5s 内 → `*_soon` 跳过
- 用户读条中（`CASTLEFT > 0`）→ 跳过；`CASTLEFT = 0` 卡死超 3s 放行
- `hp <= 1`（倒地）→ 跳过
- 补了没生效 → 退避 3→6→12→24→60s 递增，成功后清零

## 三次「无限拍 buff」事故与根治

### 事故一：截屏区宽度不足（11-09 03:12，连发 20 次）

`ANCHOR_W=520` 按 UI scale=1.5 估，本机实测 **1.75**（CAL 格 112px / 逻辑 64px）。
第 5 列 `IFDUR` 整格被裁在区外 → 走按色兜底，在 **20px 残片**上凑出
`1`/`11`/`27`，而 `0<ifdur<60` 恰好恒真 → 每 3s 补一发，补完仍是垃圾值 → 死循环。

现场日志（`03:12:23` → `03:13:21`）：

```
03:12:23  innerfire_soon->6  gap=3.0s  ifdur=59  bm=4
03:12:26  innerfire_soon->6  gap=3.0s  ifdur=56  bm=4
...
03:13:21  innerfire_soon->6  gap=3.0s  ifdur=2   bm=4
```

`ifdur` 一路从 59 掉到 2 却没被补满 —— 骑乘中客户端全拒收，规则层无退避。

**修复**：`ANCHOR_W/H` → `760×200`（覆盖 scale 1.0–2.0）；格子越出截屏区
直接判 `None`，不走残片兜底。

（2026-11-14 注：骑乘拒收的历史背景即本事故；后续实测韧/火/灵施放并不
下马，骑乘门已解除——统一门控只挡喝水，骑乘时照补。）

### 事故二：单帧字形误识（11-11 00:02:55）

已解锁状态下 `513 → 1 → 513`，`513` 的首字被认成 `1`，误发一发。

**修复**：速率门 —— 剩余时间一秒最多掉 1s，掉幅超过
`elapsed × 1.5 + 6` 判为野值。

### 事故三：补了没生效仍高频重发（11-11 00:25，连发 60+ 次）

`bm=3` 恒定不变、施法全被拒收，`pwf`/`innerfire` 每 3s 冷却到点就重发一轮，
2.5 分钟发了 60+ 次。冷却只看「距离上次按键多久」，不看「上次成没成」。

**修复**：失败退避 `BACKOFF_STEPS = (0, 3, 6, 12, 24, 60)`，
同规则连续失败次数越多退避越久，成功立即清零。实测 23 秒内从 40+ 次降到 6 次。

### 事故四：速率基准过期死锁（11-11 01:58，剩余 59s 却不补）

`ifdur` 从 600 真实递减，`01:58:08` 掉到 **59**（该补了），一路掉到 **8**，
**一次都没补**。

根因：`_DUR_BASE` 锁在一个旧大值上，每帧算出的「跌幅」都超过
`elapsed × 1.5 + 6`，判成暴跌 → `return False` 且**不更新基准** →
下一帧还是暴跌 → 死锁，永远不放行。

**修复**：加挂起确认（`_PEND`）。当前值与基准明显不符时先挂起，**同时**满足
「值一致」+「持续 ≥`CONFIRM_SEC=1.5s`」才认账、重设基准。

只看帧数不够：67fps 下 `CONFIRM_N=3` 帧仅 45ms，同一个字形误识值能连中 3 帧
（2026-11-11 02:08 实证：`ifdur` 从 411 单帧误识成 48，被"确认"后误补一次）。

验证：用真机 90 分钟日志回放，修复前 `01:29:18 ifdur=59` 放行 0 次，
修复后放行 1 次；`02:08:20` 的 411→48 误识被正确拦住。

## `_soon_ok` 双门控

「剩余 <1 分钟就补」必须**无条件成立**，所以不能要求「先见到满值」
（那会把"启动时只剩 55s"永久挡住）。判据只看**这个数字有没有在按物理规律走**：

```python
DUR_TOL = 6.0            # 秒：吸收采样抖动与整秒取整
MAX_DECAY_RATE = 1.5     # 秒/秒
ARM_DROP = 3.0           # 秒：累计观测到时间前进这么多才认这个数字
CONFIRM_N = 3            # 帧：基准不符时同值连续这么多帧
CONFIRM_SEC = 1.5        # 秒：且必须持续这么久才认账（防 67fps 下 3 帧仅 45ms）
```

| 判据 | 拦不住什么 |
|---|---|
| 只有「两帧一致」 | 残片解出恒定值，稳定反而更像真的 |
| 只有「递减证据」 | 已解锁后单帧误识（`513→1`） |
| 只有「速率」 | 恒定伪值掉幅为 0，速率永远合法 |
| 只有「速率」（无自愈） | **基准过期死锁**：一直判暴跌，永不更新基准 |
| 自愈只按帧数确认 | 67fps 下 3 帧 45ms，同一误识值连中 3 帧即被"确认" |
| **三者叠加 + 时间确认** | —— |

`_OK` 只回答「这个数字可不可信」，规则层再叠加 `0 < 值 < 60` 才真发键。


## 全自动打怪循环（`auto`，2026-11-13 初版 / 2026-11-19 翻页宏定案）

架构：PBRotate（游戏内，决策）→ `_G.PBRNextSpellID` → PixelBridge 渲染
SKILLMASK 序号（1=痛 2=瘟疫 3=拥抱 4=心爆 0=待机）→ 截屏解码 → `auto`
子命令 `keybd_event` **翻页**（5/6/7/8/9 = 纯翻页宏 `changeactionbar`）
→ **用户按 R 施法**（主动作条槽随页变化）。只读屏+模拟按键，零注入。

**2026-11-19 发键定案（根因修复）**：技能键全是纯翻页宏，施法键是 R ——
auto 只负责把正确的技能页翻到位，施法由用户按 R（「R 不用管了我自己按」）。
翻页锁 `PAGE_LOCK_S=2s`：翻页后 2s 内不翻别的页（给用户按 R 的窗口，
防灭 1s 内抢走痛页 → 痛从未被放出的实证根因）。buff 键（. / ,）是
直接施法宏，auto 直按不翻页。

**DoT 真值通道（非视觉，2026-11-19）**：PBRotate `dotState` 回执账
（SUCCEEDED 记 exp，spellID 明文实证；secret 时走「决策归因」兜底：
最近 2.5s 内的 DoT 决策当真值）→ `_G.PBRDotSecs` 6 位数字（痛/瘟/拥
各 2 位）→ DOTSECS 格（slot 9）→ Python 解码。取代 DoTimer 截图 OCR
（糊名误补根因）。战斗中目标光环 API 全机密（8 条途径实证全灭），
回执账是唯一合法非视觉通道。

决策规则（用户定案）：

> **v11 起判据全部在 Lua `decide()`**（`dotState` 是唯一真源，Python 只发键）。
> 服务器 CD 明文（`mbCdRaw` 实证 `durIsSecret=false`；**范围限定**：仅限零 CD 法术如心爆
> 8092 —— 真实运行中 CD 战斗中三路全 SEC，账本 #18），`REAL_CD_MIN=3s` 把 1.5s
> GCD 滤掉；GCD 期间 `decide` 返回 nil → 导出 0 → 一拍一法术。

| 技能 | 判据（`PBRotate.lua` `decide`） |
|---|---|
| 痛（按5） | 无真 CD（CD=0）。判据 = `dotState.dots[589]` 回执账：`UNIT_SPELLCAST_SUCCEEDED` 匹配到痛 → `exp=now+18`（天赋覆盖经描述解析）；到期/`FAILED`/`INTERRUPTED` 清账即补。脱战 `VerifyDotsOutOfCombat` 用明文光环对账 |
| 瘟疫（按6） | 真 CD 24s：`spellCdLeft > 0` 跳过；账本同样由 SUCCEEDED 写 |
| 拥抱（按7） | 真 CD 30s，同上 |
| 心爆（按8） | 本服无真 CD（`mbCdRaw` duration=0）→ 恒 ready；三 DoT 都「CD 中或在位」才轮到它；`decide` 返回 nil 时导出 0（日志记「CD待机」） |
| **灭（按9）** | **Python 侧规则**（决策首次离开 PBRotate）：TGTHP 格
  （27 格，机密值 SetText 透传实证通道）。斩杀线 = `20%×tgthpmax`
  （2026-11-14 用户定案「无脑灭」，原 `min(20%, SWD_KILL_HP=280)`
  必杀上限已删——20% 以下偶尔放空可接受）。灭有 CD（SWD_CD=10s）：
  发出后 CD 转好前不发 9，同目标 CD 好了可再补；换目标
  （killseq/tgtseq 变化）立即重装填但仍受 CD 门。保险：玩家半血以上、
  连续 2 帧确认 |
| GCD | **参与**：Lua `gcdActive()`（痛的 CD 表项 `isActive && duration<=3s`）期间 `decide` 返回 nil 冻结决策；Python 侧发键硬门心爆 1.5s（`MB_WIN_PY_MIN_GAP`）、全局 `GCD_LOCK_S=0` 已关（用户定案：节奏全交 Lua） |


发键节奏：决策变化立即按；同决策重按 `retry_gap×0.7~1.15` 随机
（默认 0.35s → 0.25-0.40s，全部 <0.5s）。安全：启动自动置前 +
3s 缓冲、前台非游戏暂停、**End 键紧急停止**。

> 注：上表「回执账/CD」均为 Lua 侧概念；Python 侧 `win['pain']/dp/ve/mb` 窗口
> 仅作通道死时兜底（2026-11-16 部分回退 7ea2a8d），正常时与 Lua 一致。

### 痛的原生容器真值判定（v7，2026-11-13，已证伪——仅存档）


挖透 Musca Auras（Forever 官方 WeakAuras 移植，GPL-2.0）源码后定案：
战斗中光环虽被 Secret Values 冻结，但**暴雪原生 AuraContainer 不受限**
——它和暴雪目标框同源，是"安全的显示代码"，Musca 的战斗中目标 debuff
HUD 全靠它。PBRotate v10.4 内置最小实现（PBRotate.lua painContInit）——驱散 = 光环被移除 = 按钮隐藏 = 旗标变缺 → 下一拍补痛（痛无 CD，这是驱散唯一真正咬人的 DoT；瘟疫/拥抱有 CD 兜着不做）：

```lua
cont = CreateFrame("AuraContainer", nil, UIParent,
  "CustomAuraContainerTemplate, DisableUntrustedLayoutScriptsTemplate")
cont:AddAuraSlot("PAIN", "HARMFUL", {
  candidateFilters = { includeSpellIDs = { [589]=true, ... } },  -- 痛12阶
  initializeFrame = function(button) painBtn = button end,
})
cont:SetAuraSlotFilterString / SetAuraSlotCandidateFilters
cont:SetAuraSlotSortMethod("PAIN", AuraContainerSortMethod.Default, ...)
cont:SetAuraSlotEnabled("PAIN", true)
cont:SetUnit("target"); cont:UpdateAllAuras()   -- 换目标重评
```

每 0.25s 轮询 `painBtn:IsShown()`（普通布尔）→ `_G.PBRPainSeen` →
PixelBridge 第 28 格 `PBRTGTPAIN` → Python 重映射。v2.5 同路失败的根因
（Musca 源码对照实证）：容器 SetAlpha(0)+屏幕外、缺 SetAuraSlotEnabled、
缺 UpdateAllAuras、includeSpellIDs 传数组非集合。容器不可用自动退回
v6 像素 → v5 回执窗口。

### 痛的像素真值判定（v6，已退役）

**本节机制已退役**：PBRTGTPAIN 格于 2026-11-17 协议裁撤（一行 7 格），
探针帧为 forbidden object（青探针 v8 方案同废），像素模板未标定不参与。
以下为历史设计：

**v7 容器旗标可用（PBRTGTPAIN 格可读出 1/0）时本节机制不参与，仅兜底。**

背景：战斗中光环 API 全被 Secret Values 加密（痛全 rank 保密级=2），
名字/GUID 也机密 → 同名怪无法区分，按目标记忆失效。（更正：此前写
"Musca 亦止步冻结值挂锁"是错的——Musca 恰恰靠原生 AuraContainer 在
战斗中精确显示光环，v7 就是移植它的配方。）当时唯一加密不了的是客户端
渲染出来的像素：**目标框 debuff 区的痛图标**。目标框显示的就是"当前
目标"，身份问题（同名/组队/切回）自动消解。

实现（pixelbridge.py，全自动零人工）：

- **自标定**：首次按 5 前抓整帧，施法 1.5s 后再抓，差分找新出现的
  12~80px 紫色近方图块 = 痛图标 → 存 `pain_template.npz`（含搜索区，
  图标位置左右各放宽 2 倍宽防 debuff 增减平移）
- **运行**：每帧 `cv2.matchTemplate`（TM_CCOEFF_NORMED，阈值
  `PAIN_MATCH_TH=0.72`）在搜索区匹配 → 重映射 skillmask：
  像素在位 & sm=1 → sm=4（打心爆）；像素缺 & sm∈{0,4} → sm=1（补痛）
- **兜底链**：无模板/连续 10 次异常 → 自动退回插件 16s 窗口决策


脱战 buff 维护（**2026-11-18 用户定案：不补 buff，全部关闭**）：
`AUTO_BUFF=False`（`pixelbridge.py` + `PixelBridge.lua` 同名开关）统关
四层出键口——auto_buff_tick、缺即补（skillmask 5/6/7）、盲补兜底、
Lua keep_tick（插件内直接施法）。Lua 缺位码恒导 0。翻回：两侧同改
True + /rl。本功能三次反复（11-14 关→11-15 恢复→11-18 再关），
故留开关不删代码。

（历史设计：2026-11-17 OOC 定时保持，每 120s 按序重挂心火/韧/神圣；
更早 2026-11-13 `auto_buff_tick` 按位码缺什么补什么，2.5s 回验 +
`BACKOFF_STEPS` 退避。2026-11-15 曾定案"不补 buff"，同日撤销；
2026-11-18 二次定案，未再撤销。）


### 2026-11-16 修复包（战斗回执窗口回归 + 灭门对称 + 单实例锁）

- **回执窗口恢复（部分回退 7ea2a8d）**：夜战实际跑 v9.9g-ooc（v10
  04:04 部署、05:56 才加载），决策恒卡痛（242 按痛、SKILLMASK 卡
  1=痛 90s）；「v9.9g 决策不消费回执」经 git 99d890b 源码核对不成立
  ——其 SUCCEEDED 照写 painT(:74)、decide 照消费(:453→painActive:386；
  painSeen 恒 nil:376)，卡痛真因源码未定位；SUCCEEDED 匹配当晚 dot 28→88
  但发生时刻无法定位（战斗内到账会推进 v9.9g painT 而 hist 恒卡痛 ⇒
  判为脱战所记）；战斗中是否明文待 bf2ca42 实测定案（castAll 涨 dot
  不涨=机密）。fe6d813 式 Python 窗口（痛 16s / 瘟疫 24s /
  拥抱 30s / 心爆 8s，按 5/6/7/8 记账，换目标作废）保留为兜底，
  v10 正常时两源一致：Lua 指的 DoT 窗口还活着 → 按轮转序
  （1→2→3→1）补下一个；全活 → 心爆（8s 内 skip8）。Lua dotState
  保留（脱战对账真源）；痛的 cpain/像素真值仍优先。
- **灭门对称**：旧 `swd_hot` 漏血比 → 我方残血时灭发不出却全键让路
  → P6 连 20s 零按键（39%→6% 差点灭队）。现在 `swd_can_fire` 一次
  算清（含血比，留 1 HP 容差防 0.50 压线判死），streak 门与让路门
  共用；让路只拦心爆，痛/瘟疫/拥抱 upkeep 照发。
- **ks/ts 单调门**：ts 解码抖动（711→112→1111→93→99→101）不再清
  streak——只有 int 且严格大于存量才算换目标（重置 streak、重装填、
  清回执窗口）。
- **单实例锁**：当晚 01:06 旧进程未退 + 04:05 新进程 69324 双开，
  分摊 SWD 状态、双倍发键。现启动独占创建 `auto.lock`（含 pid），
  活 pid 拒启退出，死进程残留锁自动清掉；正常退出/End 紧停摘锁。
  重按等待日志不再谎称"等施法回执"，改为实报重按冷却。


## 2026-11-13 轮事故与经验（全自动决策链）

### 事故五：GetSpellCooldown 调不出可用 CD（三连败）

本服 `C_Spell.GetSpellCooldown` 五字段明文是**脱战**实证的；战斗中 GCD 期间
`duration` 就是 GCD 长度，且部分字段撞机密值。GCD 容差阈值 2000ms → 3000ms
→ 5000ms 三连改三连败：节奏仍卡 2-3s。**教训：这台服上 CD 判定禁止碰
GetSpellCooldown。** CD 全部改回执自记（`sp.cdUntil`，命中确认才启动），
提前按键交给施法容限，零成本。

### 事故六：UNIT_SPELLCAST_SUCCEEDED 在 miss 时也发

痛被 miss/抵抗，"成功"回执照发 → 18s 计时照常启动 → 目标裸奔 18s 不补。
**修复：双通道**——计时主通道用 SUCCEEDED（实证能跑），CLEU
`SPELL_MISSED`/`SPELL_ABSORBED` 到达时清零重补；CLEU 在这服若哑火，
自动退化为旧行为，不会更差。

### 事故七：CLEU sourceGUID 是机密值，比较即抛

`srcGUID == UnitGUID("player")` 一比较就抛 → 整个 CLEU 回执链报废
（命中确认永远不落地，"痛上了还按5"）。**实证可走的过滤：
`destGUID == UnitGUID("target")`**（PixelBridge TGTDOT 状态机同款），
pcall 包住。CLEU 解包注意 pcall 首位吃掉 ok：spellId 是 CLEU 第 12 参
→ pcall 返回第 13 位。

### 事故八：技能 ID 表只收低阶 → 反复挂痛

回执匹配硬编码 `{589,594,970,992}`（痛 1-4 阶），用户用高阶痛
（10953-10957）→ 回执对不上号 → 计时器永不启动 → 每 0.3s 重判缺痛。
**教训：所有技能 ID 表收全阶**（痛 12 个、瘟疫/拥抱/心爆同理）。

### 事故九：DoTimer 视觉读条五轮全灭（2026-11-17 凌晨，勿再挖）

动机：痛回执账已死（raw 恒 0/1，P2 定案）、目标框图标模板未激活，
想用 dotimer_reader 读 DoTimer Forever 渲染条做痛的真值源，
根治 16s 盲窗浪费的 2s。五轮实测死因（全部有数据）：

1. **锚点定位失效**：模块文档称锚点"CENTER,0,0"，SV 实际是
   relPoint=TOP 偏移 (-338.5,-12.66)——两口径矛盾，推算坐标全错，
   黑条检测抓到的全是游戏背景；
2. **静态紫色 UI 误报**：全帧条色扫描 2 万像素散布全屏，一个恒定
   紫色 UI（y≈221,x≈154-265,60 秒不衰减）抢走锁定，DoT 条反而漏记；
3. **图标均值区分不开**：三法术图标 BGR 均值两两差 <25，
   ICON_SIG_TOL=40 无法分离——签名匹配会把任意 DoT 条都当痛；
4. **采样节奏踩空**：条 18s 即消失，而"起后台进程+读文件+回复用户"
   的往返远慢于条存活期，三次窗口全空；
5. **无木桩+后台死帧**：无限服没有训练假人；游戏后台不渲染，
   mss 抓到静态死帧（右端恒定 849-864 不动），采到的 280 个
   "非零样本"是伤害线/血量线，不是 DoT 计时条。

**结论：DoTimer 视觉路线封存。** 痛判据唯一存活层 = Python 窗口
（PAIN_WIN_PY，2026-11-17 用户定案按真实时长 18s 判定，原 16s
每发浪费 2s）；回执账战斗中不可用（P2）。除非先解决采样节奏
（常驻观察哨而非按需抓帧），否则别再挖 DoTimer/目标框像素以外的
痛真值方案。本服无训练假人，实测一律用普通野怪。

### 运维陷阱：reload 时机

流水线里 `校准锚丢失` 一行 = /reload 时刻。用户**打完仗才 reload** 时，
那场战斗跑的还是旧代码——判"新代码没生效"前先对时间线，别急着改阈值。

## 验证

```
$ python pixelbridge.py test
[PASS] 9/9 格全部解码正确

$ python pixelbridge.py selftest
[PASS] 自检全通过：缺补命中 / 骑乘喝水零触发 / 剩余<60s 必补 /
       野值零连发 / 截屏区覆盖 / 裁切不产假值

$ python pixelbridge.py replay pb_log.jsonl
[PASS] 回放全通过
```

回放覆盖：

| 场景 | 期望 | 结果 |
|---|---|---|
| 历史原样回放 | —— | 发键均为真实 `<60s` 递减 |
| 恒定伪值 `ifdur=1` | 0 | 0 |
| 抖动伪值 `1/11` | 0 | 0 |
| 真实递减 → 补满 → 再递减 | 每周期 1 次 | 2 次 / 2 周期 |
| 启动即 55s 递减 | ≥1 | 1 |
| 启动即 30s 递减 | ≥1 | 1 |
| 满值 600 递减到 40 | ≥1 | 1 |
| 恒定 30（无递减证据） | 0 | 0 |
| 单帧暴跌 581→1→581 | 0 | 0 |

真机：重启后 95 秒 / 5722 帧，`note=''` 4913 帧（解出完整），
发键 1 次（真实 `shield`，战斗中掉血）。

## 关键常量

```python
ANCHOR_DX, ANCHOR_DY = 24, 24
ANCHOR_W, ANCHOR_H = 760, 200     # 覆盖 UI scale 1.0–2.0
CELL_W, CELL_H, CELL_GAP = 64, 22, 4   # 与插件 Lua 严格一致
BACKOFF_STEPS = (0, 3, 6, 12, 24, 60)
PENDING_VERIFY_DELAY = 2.5        # 施法后多久验证
```

键位（2026-11-13 定案）：灵 `，`、韧 `.`、火 `/`、盾 `7`、灭 `9`。
运维宏键位（2026-11-16 定案，用户已在游戏内建好宏，插件侧不注册）：
`；` = 重载 UI（`/rl`）、`、` = `/pbuff` 调试浮窗。
两者是中文标点，物理键分别为 `;`(VK 186) 与 `\`(VK 220)；
**已实测**：`pm.tap(VK['；'])` 触发 UI 重载（解码中断 → 1s 内恢复），
`pm.tap(VK['、'])` 触发 `/pbuff` 橙色浮窗。不依赖输入法/键盘布局转换 ——
游戏宏按扫描码匹配，故 `pixelbridge.VK` 里的 `'；'`/`'、'` 别名可用。
auto 发键走 keybd_event 真实 VK+扫描码，OEM 键（`.` `/` `,`）直投即可；
`_OEM_VK_TO_CHAR` 换 WM_CHAR 只服务于旧 WoWKeys(PostMessage) 通道。

## 已知限制

- **痛（DoT）真值在本客户端不可读**（2026-11-16 四条独立实测证据）：
  1. `PBRPainBeat` 心跳 —— 全文件**零赋值**，该通道从未存在
  2. `painProbe` 青探针 —— 引擎判定为 **forbidden object**，
     插件调 `GetWidth()` 直接抛 `Attempt to access forbidden object from
     code tainted by an AddOn`；且它不被绘制到可观察位置
     （全屏搜青色只在 (957,1064) 找到 97×95 的无关 UI 元素）
  3. `painBtn:IsShown/GetWidth/GetRect` —— 全返回 `nil --[[ secret value ]]`
  4. `painBtn:GetAlpha()` —— 明文但**恒为 1**（引擎靠 `SetShown` 控制显隐、
     从不改 alpha），无判别力
  5. **`C_UnitAuras` 全系 API 官方文档层面封死**（apibase/UnitAuraDocumentation.lua）：
     `GetAuraSlots` / `GetAuraDataByAuraInstanceID` / `GetAuraDataByIndex` /
     `GetAuraDataBySlot` 全部带 `RequiresUnitAuraAccess` 前置条件
     （`FailureMode = "Error"`，无权限直接抛错）+ `SecretWhenUnitAuraRestricted`
     （受限时返回机密值）。战斗中插件没有 unit aura data 权限 → 调用必抛。
     这是 API 设计层面的封死，任何插件都一样，与 Musca 官方口径
     "an addon can display them, but it can't read them to make a decision" 吻合
  6. 暴雪目标框 aura 容器
     （`TargetFrame.TargetFrameContent.TargetFrameContentContextual.Auras`）——
     可达、非 forbidden，但 `GetNumChildren()=0`：按钮池只在引擎评估出
     光环时惰性填充，插件侧永远看不到
  7. **`C_UnitAuras.GetUnitAuras("target","HARMFUL|PLAYER")` 计数法**
     （网上插件生态实证的最后一条 secret-safe 通道）—— 脱战可读
     （`aurasBeSecret=false` 时返回真实条数），**战斗中直接抛错**：
     `Auras cannot be accessed when secret while tainted by 'PBRotate'`
     （2026-11-16 02:25 实机战斗中实测）。与 ForeverPlusPlus 文档记录的
     实机行为一致（2026-10-14，149 次/会话）
  8. `nil→false` 强转（v9.8 已删）：旧 tickFunc 把 painSeen==nil 伪装成
     「确认无痛」，让 Python 端 v6 像素分支永不可达 —— 这是**我们的 bug**
     不是引擎限制，已修复（未知就导 "--"）

  v11 起（2026-11-16 定案）痛判定走 **Lua `dotState` 回执账**
  （`UNIT_SPELLCAST_SUCCEEDED` 匹配痛 spellID → `exp=now+18`；
  `FAILED`/`INTERRUPTED` 清账），Python 侧 `PAIN_WIN_PY=18s` 窗口仅作
  通道死时兜底（2026-11-16 部分回退 7ea2a8d）。这与官方生态一致
  （Musca Auras / DandersFrames 等全部只负责画给人看，读值一律在
  暴雪可信代码里执行）。
- **auto 只在游戏窗口处于前台时才发键**（最重要，最容易误解）。
  `run_auto` 每帧判 `fg_ok = pm.foreground_is_wow(hwnd)`，它只是
  `GetForegroundWindow() == hwnd`；`fg_ok` 又直接传给 `auto_buff_tick` 的
  `can_press`。所以**切出游戏（哪怕只是看终端/浏览器）就立刻停补**，
  日志写「前台不是游戏窗口，暂停发键」。切回游戏自动恢复，无需重启服务。
  根因：发键走 `keybd_event`（全局硬件输入），游戏不在前台时按键会打进
  别的窗口 —— 停发是保护，不是故障。要真正无人值守需改 `PostMessage`
  直投指定 hwnd（旧 `WoWKeys` 通道，本服未验证），目前未做。
- `pb_log.jsonl` 20MB 覆盖式轮转，只留一份历史
- **游戏窗口不能被其它窗口遮挡**：`mss` 抓的是屏幕像素，被遮挡时 `CAL` 全丢
  → 全帧 `CAL_MISSING`。实测被炉石传说盖住左上角时完全解不出，
  最小化遮挡窗口后立即恢复。长时间 `CAL_MISSING` 先查这个
- 战斗中 `BUFFMISS`/`PWFDUR`/`IFDUR` 显示 `--` → 判 `None`（Secret 遮罩，
  正确行为，不是 bug）。此时只能靠缺补层，soon 层静默
- `shield` 依赖 30s 冷却对齐持续时间，战斗中检测不到盾在位
- v2 新增的后 15 格（`TGT*`/`RNG*`/`PWR*`/`GCD*`/`*SEQ`）Lua 端在陆续上线，
  未上线时判 `None`，攻击层相应降级
