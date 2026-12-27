> STATUS: DESIGN-SNAPSHOT(2026-12-27 · 基于 main@a38d373 · 现役状态以 tools/README.md + .longtask/current.md 为准)
> OWNER: tuantuan0218
> DATE: 2026-12-27

# 纯视觉真值层架构方案（vision-arch）

> 版本：v1.0（2026-12-27）· 作者：vision-arch 研究员
> 目标：替代 `tools_pbread.py` 的 8 个硬编码 RVA 锚槽，建立「游戏内 Lua 插件编码 → 屏幕色块/数字格 → Python 截屏解码 → 真值事件总线 → auto 循环」的纯视觉真值层。
> 材料基线：`审查工作区`（仓库 github.com/tuantuan0218/wow，build 71542）。全文引用格式 `文件:行号` 或 `文件:§节`。

---

## 0. 执行摘要

1. **结论：走「协作式编码显示通道」而不是「识别游戏画面」。** 真值由游戏内插件 `PixelBridge.lua` 自己画出（它本来就能读 `_G.PBRNextSpellID`、`_G.PBRDotSecs`、按钮冷却框、施法事件计数等，并能用 `SetColorTexture`+`FontString` 在 TOOLTIP 层画固定物理像素的格子），Python 只做「按窗口抓帧 → 定位面板 → 颜色门 → 字形模板 → CRC 校验 → 发布真值」。这条路 S1–S3 走过、被证伪的是「战斗内读竞争状态 + 抓屏姿势错误 + 字形太细」，不是「插件画、Python 读」本身。
2. **必须直面的历史死穴（全部有据）**：① 战斗内 `UnitPower/UnitHealth("target")/CLEU spellId` 是 secret，比较/算术即抛错，唯一合法通道是 `SetText` 原样透传（CONTRACT.md:14-27、PixelBridge.lua:657-698）；② `mss` 抓全屏抢不到后台窗口，真机必须 `PrintWindow(PW_RENDERFULLCONTENT)`（CONTRACT.md:217-218）；③ CAL 锚被别的品红 UI 劫持、或网格被收起 → `CAL_MISSING`（pixelbridge.py:563-585、CONTRACT.md:6-10）；④ 字形太细会切碎（11pt 8 位把 `0` 解成 12 个 `1`，CONTRACT.md:106、PixelBridge.lua:2331-2336）；⑤ 视觉决策层在 `d039a05` 被判死、12-11 色格整体退役（网格移出屏幕 + alpha 0），**当前直接截屏必然看不到任何格子**（CONTRACT.md:6-10、PixelBridge.lua:2478-2500）；⑥ 真值链的工程教训：约 26% 提交是自我纠错、80% 返工来自缺本地快速验证回环（docs_代码库三分类:12、:313）。
3. **核心设计**：真值面板改成**独立、常显、不可拖、固定物理像素、TOOLTIP 最高层**的 `TruthPanel`（新帧，不再复用被退役的调试网格）；协议升为 **v2：定长数字帧 + 帧序号 + 时间戳 + CRC16 + 三态（值/不可用/缺失）**；颜色校准用面板自带的**黑白灰+三原色参考块**做逐通道拟合，抗 gamma/夜间模式/HDR 漂移；每个字段带年龄，过期即 fail-closed；用「动作后果 vs 解码真值」矛盾检测做运行时自检。
4. **带宽结论**：6 位 15pt 数字格 = 19.93 bit/格；v2 控制包（决策序号、3 个 DoT 剩余秒、GCD、3 个技能 CD、施法成功/失败计数、UI 错误码、buff 在位与剩余、旗标、序号、游戏时间）≈183 bit + CRC16 → 12 格；直通数值（HP/HPMAX/MANA/TGTHP/TGTHPMAX）→ 5 格；加 CAL 与 2 格备用 = 20 格（4×5）。**现有 12/13 格不够装，扩到 4×5 即可，不需要 bit-tile 也够用**；50Hz 渲染上限下原始 18.9 kbit/s，决策信息实际 4Hz 更新 → 带宽不是瓶颈，可靠性才是。
5. **端到端延迟预算（状态变化 → 真值总线可见）**：插件渲染 ≤25ms（OnUpdate 闸 acc<0.02s）+ 采集 PrintWindow p95 15ms + ROI 0.5ms + 解码 2ms + 总线 0.3ms ≈ **p95 ≤ 43ms，硬顶 150ms**；动作侧 keybd_event 落地约 10–35ms，总「状态变→键落地」p95 ≈ 80–95ms，满足 `.longtask_latency_goal.md` 的 ≤150ms 目标。
6. **纯视觉覆盖不了的**：战斗内 secret 值的**运算**（只能在 Python 侧对解出的数字做）、无任何 API/UI 表面的服务端真值、<20ms 级的 shellcode 时序（`flash_tap` 的 21ms 窗口/svc 30-60µs）、反和谐真值（`uncensor_truth.py` 内存线）。这些保留内存/Lua 侧，不纳入视觉层；视觉失效时降级为「停手 fail-closed」或「pbread 只读兜底（需先为 71542 重标锚槽）」。
7. **落地节奏**：M0 校准台（新帧 + PrintWindow + 色卡 + 模板 + 延迟计时，纯观察）→ M1 静态真值（脱战明文逐字段对拍，CRC 0 错）→ M2 动态真值（战斗内 0.25s 决策拍 + 施法回执，全字段可用性分级）→ M3 闭环（auto 循环消费总线，保留 probe fresh / combat / 前台 pid / 未知 nxt 四道安全门，压测 30 分钟 + 模拟遮挡恢复）。

---

## 1. 证据引用（文件:行号）

### 1.1 被替代对象：pbread 读什么、怎么坏

| 事实 | 证据 |
|---|---|
| 8 个硬编码 RVA 锚槽，注释自证只到 71427/71346/71309/71139/70959，**没有 71542 档** | tools_pbread.py:61-71 |
| `_ANCHOR_RVAS = (0x817f7b8, 0x7eef978, 0x80417f8, 0x60a55f8, 0x7ff1878, 0x65481b0, 0x65481e0, 0x828b6f8)` | tools_pbread.py:71 |
| 找 L 必须校验主 VM 标记键（UnitHealth/CastSpellByID/RunScript），否则拿到登录 glue VM 恒空 | tools_pbread.py:86-122 |
| 节点步长 56 字节、`read_table_fields` 供 BuffProbeDB 直读 | tools_pbread.py:53-59、:253-291 |
| 自测读取的全局名：`DoTimerForeverDB / SLASH_DOTIMERFOREVER2 / PBRNextSpellID / PBRDotSecs / FlashTapDriverDB / PixelBridgeDB` | tools_pbread.py:300-302 |
| 为什么当初换内存：该 boot 恒 `CAL_MISSING`（全屏品红仅 72 像素、CAL 块需 ~1400px）；且 mss 抓不到后台窗口、遮挡/缩放/锚丢失/OCR 切字任一环失败即停摆 | tools_pbread.py:4-9 |
| 内存路线决策语义：`PBRNextSpellID != 0 ⟺ 战斗中 + 有活目标 + 决策该打` | tools_pbread.py:11-19 |
| 客户端更新 = 全部硬编码偏移失效（pin 三 RVA + pbread 锚槽 + `.data` 偏移都要重标）；pbread 锚槽/build_anchors.json 71542 重标是产线启用前欠账 | .longtask_current.md:117、:94 |
| 体力活读的代价：单拍读 5.79ms、latency_probe 40.7~48.5 读/秒 | .longtask_latency_goal.md:15、:44-45 |

### 1.2 旧色块协议（S1–S3）

| 事实 | 证据 |
|---|---|
| 28 格 5×6 旧网格已过时，现行是 12 格 4×3（2026-11-17 定案） | 色块对照表.md:1、CONTRACT.md:87 |
| 旧网格在屏幕左上角 (16,16)，颜色=身份、数字=数据；CAL 品红写死 "0123456789" 供定位 | 色块对照表.md:7-15 |
| 旧 28 格字段：HP/HPMAX/COMBAT/CASTING/CASTLEFT/BUFFMISS/WS/PWFDUR/IFDUR/TGTEXIST/SKILLMASK/TGTDOT/TGTHPMAX/TGTDEAD/TGTHOSTILE/RNG*/DOTCD/PWRMAX/GCDLEFT/FAILCODE/FAILSEQ/DMGSEQ/KILLSEQ/TGTSEQ/TGTHP/PBRTGTPAIN | 色块对照表.md:15-52 |
| 三个星标：SKILLMASK（插件决策 0 待机 1 痛 2 瘟疫 3 拥抱 4 震爆）、TGTHP（斩杀灭判定）、PBRTGTPAIN（痛真值旗标，`--`=容器不可用） | 色块对照表.md:54-58 |
| 痛探针色块 v8.2：左下角 (204,760) 附近金黄小方块，亮=痛在 | 色块对照表.md:60-66 |
| 12 格现行几何：CW,CH,GAP=64,22,4；COLS,ROWS=4,3；第 i 格 row=(i-1)//4, col=(i-1)%4；数据格 15pt / CAL 9pt / 无 OUTLINE | CONTRACT.md:86-89 |
| 截屏区常数：ANCHOR_DX=24, ANCHOR_DY=24，ANCHOR_W=580, ANCHOR_H=200（覆盖 scale 1.0~2.0） | CONTRACT.md:91-92 |
| 12 格色表（bg RGB）：CAL 255,0,255 / HP 200,30,30 / HPMAX 30,200,30 / COMBAT 25,25,25 / TGTEXIST 60,190,60 / SKILLMASK 40,120,200 / TGTHPMAX 60,60,190 / TGTHP 160,40,220 / DOTSECS 190,120,30 / CDMUX 30,160,160 / SWDCD 150,150,30 / TGTHASH 120,60,180 | CONTRACT.md:94-109 |
| 2026-11-17 退役格：CASTING/CASTLEFT、BUFFMISS/WS/PWFDUR/IFDUR、TGTDOT/TGTDEAD/TGTHOSTILE/RNG*/DOTCD/PWRMAX/GCDLEFT/FAIL*/SEQ*/PBRTGTPAIN | CONTRACT.md:111-115 |
| 11pt 8 位的教训：`0` 的横笔丢、中空字形被列扫描切碎，`000000` 解成 12 个 `1` → 回 6 位 + 15pt | CONTRACT.md:106、PixelBridge.lua:2331-2336 |
| 字形模板从 CAL 条自建（免 OCR 库、免字体文件、自适应 UI 缩放） | PixelBridge.lua:1-7 |
| 战斗中 CLEU spellId 也是 secret → 事件累积位恒 0 → 每 1.6s 重按痛无限循环（2026-11-11 真机） | PixelBridge.lua:806-809、CONTRACT.md:144-146 |
| 色块死因总账：视觉决策 8271e78→d039a05「色块退出决策链」；DoTimer 视觉读条→事故九「五轮全灭」；DoT OCR→ab92732「OCR 全套永不启动」；战斗中 CD 2ce3c8b→301bee9「三路全 SEC 通道判死」；插件内施法 0de9dd9→账本#21 ADDON_ACTION_FORBIDDEN | docs_代码库三分类:124-143 |
| 色块消费矩阵：外部只消费 CAL/COMBAT/HP+MANA；其余 9 格潜在消费方全在 pixelbridge.py 内部 auto 链，该链 d039a05 判死但代码未删；run_auto 仍在读已退役格（`vals.get()` 恒 None），AttackBrain 把 SKILLMASK 当位掩码（协议已是决策序号）→ 退化成盲按 | docs_代码库三分类:75-85 |
| COMBAT 反否门禁双 bug：pixelbridge.py:527/536 写小写键、unlocker 读大写 `'COMBAT'`；布尔格解码返回 bool | docs_代码库三分类:56；pixelbridge.py:2072 |
| 2026-12-11 色格退役（档2-1）：PLAYER_LOGIN 即移出屏幕 + 全透明；`/pixelbridge show` 可临时恢复；Lua 端 CELLS 表与 `_G` 成品串导出保留 | CONTRACT.md:6-10、PixelBridge.lua:2478-2500、:3793-3820 |
| 改格位/颜色/编码必须同时改 CONTRACT + Lua + Python，并跑 `python pixelbridge.py contract` | CONTRACT.md:3-5、:130-133、:208-215 |

### 1.3 游戏内 Lua 插件能读什么、能画什么（PixelBridge.lua，~4400 行）

| 能力 | 证据 |
|---|---|
| secret 值唯一合法通道：`FontString:SetText` 原样透传；任何比较/算术/format 抛错 | PixelBridge.lua:1-7、:657-698；CONTRACT.md:14-27 |
| `UnitPower("player")` 是 secret，`UnitPowerMax` 是普通数字 | PixelBridge.lua:679-685 |
| CPU/铁律：pcall 内不能用 `...`；local 必须先声明；整个 OnUpdate/OnEvent 包 pcall 防 ForeverHub 令牌桶刷屏 | CONTRACT.md:29-44 |
| 战斗锁定期间 RegisterEvent 被禁 → 全 pcall 注册 + OnUpdate 重试 | PixelBridge.lua:605-607、:2444-2460 |
| 决策通道：`_G.PBRNextSpellID` 每 0.25s 导一次（脱战/无目标/目标死=0），映射到序号 1痛 2瘟疫 3拥抱 4震爆 0待机；GCD 期间保持上一决策 ≤1.4s | PixelBridge.lua:1729-1760、CONTRACT.md:117-128 |
| `_G.PBRDotSecs` 6 位 "PPLLDD"（痛/瘟疫/拥抱剩余秒，回执账） | PixelBridge.lua:1877-1888、CONTRACT.md:106 |
| DoT 在位检测另一路：`AddAuraSlot` 按钮 `IsShown()` 返回普通 boolean（只读图标画没画） | PixelBridge.lua:873-886、:945-975 |
| 技能可用性：`C_Spell.GetSpellCooldown` 五字段；`isActive=true` 表示正在冷却=刚放出去，是「施法成功」信号；`isEnabled` 只说明没被封锁 | PixelBridge.lua:981-1000、:1062-1092 |
| 战斗免疫 CD 真值：`SPELL_CAST_SUCCESS` 打时间戳自算（灭 28.007s、星辰 30.012s 实测）；按钮冷却框 `GetCooldownTimes()` 战斗中不遮罩，返回 (startTime_ms, duration_ms)，剩余由 Lua 算 `st+du-GetTime()*1000` | PixelBridge.lua:72-100、:119-156 |
| 每拍导出到 `_G`：PBRT_SWD/PBRT_STAR/PBRT_MB、PBRS_SWD/PLAGUE/EMBRACE/MB/STAR、PBRT_ALL、PBCT（槽位+剩余 原子串）、PBSLOT_* | PixelBridge.lua:1939-2110 |
| 事件：COMBAT_LOG_EVENT_UNFILTERED、UNIT_AURA、PLAYER_REGEN_*、PLAYER_TARGET_CHANGED、UNIT_DIED、UNIT_SPELLCAST_SUCCEEDED/FAILED、UI_ERROR_MESSAGE；失败环 `PBMBFAIL_N/PBMBFAIL`、报错文本 `PBUIERR_N/PBUIERR` | PixelBridge.lua:2446-2472、:2517-2560 |
| 画 UI：host 帧 `SetFrameStrata("TOOLTIP")`、`SetIgnoreParentScale(true)` 固定物理像素 1.0 缩放、可拖拽、位置存 SavedVariables（hostPoint/hostPos） | PixelBridge.lua:2245-2268 |
| 每格：`CreateFrame("Frame","PixelBridgeCell_"..id, host)`、背景 `CreateTexture BACKGROUND:SetColorTexture(bg/255,1)`、前景 `FontString OVERLAY FRIZQT__.TTF 15pt( CAL 9pt) 白 居中`、`SetAllPoints` | PixelBridge.lua:2288-2346 |
| 渲染：host OnUpdate，`acc<0.02` 才继续（上限 50Hz）；每格 `pcall(c.fn)` → `pcall(c.fs.SetText, v)`，失败回落 `"--"`；goto 节流 keep 1s / battery 2s / diag 60s | PixelBridge.lua:3725-3791 |
| 网格退役实现：不得 `Hide()`（隐藏帧 OnUpdate 停），只移出屏幕 `TOPLEFT UIParent -4000,-4000` + `SetAlpha(0)` + `EnableMouse(false)` | PixelBridge.lua:2478-2500、:3793-3820 |
| 调试浮窗底色 RGB(255,100,0)「不透明橙：唯一色，外部精确定位」 | PixelBridge.lua:3832-3836 |

### 1.4 主控 pixelbridge.py 怎么消费真值、动作层接口

| 事实 | 证据 |
|---|---|
| 结构：find_cell/find_cal_candidates/build_templates/_decode_crop/decode_cell/decode_screen/grab/read_dota_bars/read_buff_icons/AttackBrain/run_hint/PostSender/tap_skill/auto_key_due/auto_gcd_free/swd_kill_line/auto_buff_tick/run_auto/run_loop/selftest/replay/cmd_contract | pixelbridge.py 函数清单（L119-3829） |
| `decode_screen(img) -> (values, note)`：CAL 多候选（按品红像素数降序）逐个过 `build_templates` 10 字形终审，全不过→`CAL_MISSING`；values 为 `{小写格名: 值或 None}` | pixelbridge.py:481-543 |
| `wow_window_rect()`：`FindWindow('GxWindowClass'|'waApplication Window')` + GetClientRect + ClientToScreen | pixelbridge.py:544-561 |
| `grab()`：mss 抓主屏整帧再倒序成 RGB；**不是 PrintWindow**，与契约相反 | pixelbridge.py:563-585；CONTRACT.md:217-218 |
| 旧 `read_dota_bars`/`read_buff_icons`：官方倒计时条/图标颜色计数（历史视觉真值） | pixelbridge.py:587-720 |
| 动作层：`tap_skill(key, dry=False)`、`auto_key_due(...)`、`auto_gcd_free(...)`、`auto_buff_tick(vals, note, now, st, can_press=True)`、`swd_kill_line(hp_max, held, pct=None)`、`_stamp_press()` | pixelbridge.py:1649-1737、:1744-1833 |
| `run_auto(interval=0.2, frames=None, dry=False, ...)` 主循环（~610 行），`run_loop` 为旧 `run` 入口 | pixelbridge.py:1872-2483、:2490-2695 |
| 动作安全门（历史 9+1 项）：probe fresh / 非 BPState 兜底源 / 脱战 / 无目标 / 玩家死亡 / 友善 / frd 不可用 / state 陈旧 / 未知 nxt → 均 `skill=None` | .longtask_latency_goal.md:58-66 |
| 半自动自证：技能键 5/6/7/8/9 是翻页宏，施法键 R 由用户自按；auto 只负责翻到正确页 | docs_证据底账:42-47（pixelbridge.py:1660-1666） |
| 历史事故：selftest 曾把 '.' 真发进别的窗口（无 dry_run 守卫） | docs_证据底账:60（pixelbridge.py:1883-1890） |

### 1.5 历史死穴（为什么当年从视觉换到内存）与工程纪律

| 事实 | 证据 |
|---|---|
| 2026-11-29 体检：reader 三处真缺陷（rd() 全成全败 / 复核窗覆盖不到搬家 / 确认窗双向失真）；8 分钟连续失败根因是 reader 假缺失 + 假紧急；日志 ✓/✗ 不能当法律证据，要用 end_left 反推或 [T0] 排除法 | docs_系统体检:11-22、:41、:117-127 |
| 确认窗 0.8s 太短：真落地 150~200ms、reader 偶发慢于 0.8s → 真落地被记未确认（≥3 例）；例行刷新不确认 → 假成功温床 | docs_系统体检:90-127 |
| 死亡/蓝量/GCD 无门禁 → 空按风暴 37 次仅 1 次落地；候选死因 死亡>蓝量>读条/GCD>聊天框 | docs_系统体检:128-135 |
| 抢前台发键代价：22 次/76 秒，19 次 >200ms，合计 16.5s 焦点被占；后台 PostMessage 投递成功但不执行（四次翻转定案） | docs_系统体检:292-311；docs_代码库三分类:139、:168 |
| 游戏崩溃固有频率：ERROR #132、栈顶堆地址未知代码（注入 shellcode 路径）；11-25 九次~11-29 一次 | docs_系统体检:313-325 |
| 真值来源三次换代：视觉色块（S1-S3）→ 进程内存（S4-S7）→ 游戏内 UnitAura 真值（S8） | docs_代码库三分类:12、:112-122 |
| S6 11-25→26：色块退出决策链（d039a05）；S8 11-30：probe 赢 / reader 兜底；v12 reader 随后判据失效 | docs_代码库三分类:120-122、:48、:25-29 |
| 成本真相：约 26% 提交是自我纠错；80% 返工来自缺「快速确定性的本地验证回环」；每次改完直接挂游戏看效果 | docs_代码库三分类:12、:313 |
| preflight 存在理由：三天 21 次改动多个 bug 本可零进程拦住；内容=语法编译/wininput 40B/luaenv 继承自洽/selftest_buff_keeper/_verify_v46；任一失败退出码非 0 | tools_preflight.py:2-19、:38-94 |
| 延迟目标：用日志毫秒时间戳实测「nxt 决策变化→按键落地」端到端；安全门全保留；无漏按/双按/错按 | .longtask_latency_goal.md:3-7 |
| 延迟基线：Lua decide 拍 0.25s；dot_autopress poll 0.12s；单拍读 5.79ms；真实瓶颈是 pending 核账封锁 + 无差别失败计数（524 次 [?]） | .longtask_latency_goal.md:13-23 |
| 延迟改后：早退结案 p50=126ms；MB/DoT 落空 p50 从 2000/3000ms 降；无回执仍走 1.8s/3s 超时；nxt→按键端到端仍缺样本 | .longtask_latency_goal.md:30-49 |
| 硬约束：改插件两步走 repo → Interface\AddOns → 升版本串 → /reload；keybd_event 需前台；战斗中 PBGCD 派生信号不可靠→CD 以本地回执/拒绝文本/毫秒节拍为真值；不信交接文字，用 verify 实测 | .longtask_current.md:115-127 |
| 铁律五：外部进程只读内存（VM_READ|QUERY + ReadProcessMemory）；禁写/注入（施法链例外） | CONTRACT.md:46-80 |

---

## 2. 架构图（ASCII）

```
┌──────────────────────────── 游戏进程（Windows, build 71542）────────────────────────────┐
│  游戏状态（UnitHealth/UnitPower/C_Spell/CD 框/CLEU/UI_ERROR/GetTime …）                   │
│        │  pcall 读 + secret 透传                       ┌──────────────────────────────┐   │
│        ▼                                               │  PBRotate.lua（决策，0.25s 拍）│   │
│  ┌───────────────┐   _G.PBRNextSpellID/_G.PBRDotSecs   │  _G.PBRNextSpellID            │   │
│  │ PBRotate/既有 │◄────────────────────────────────────┼──────────────────────────────┘   │
│  │ 全局导出(PB*) │                                      │                              │   │
│  └──────┬────────┘                                      ▼                              │   │
│         │            ┌──────────────────────────────────────────────────────────────┐    │
│         └───────────►│  TruthPanel（新帧, TOOLTIP 层, SetIgnoreParentScale(true),   │    │
│                      │  固定物理像素, 不可拖, 常显不透明; 4×5 数字格 + 参考色卡行）     │    │
│                      │  OnUpdate 闸 0.02s: pack()→CRC16→逐格 SetText()              │    │
│                      │  参考块: 黑/深灰/中灰/浅灰/白/红/绿/蓝 (12×8px)                │    │
│                      └──────────────────────────────┬───────────────────────────────┘    │
│                                                     │ DWM 合成 → 窗口表面               │
└─────────────────────────────────────────────────────┼──────────────────────────────────┘
                                                      ▼
┌──────────────────────── Python: tools/vision 纯视觉真值层 ──────────────────────────────┐
│  L0 采集 capture.py   PrintWindow(hwnd, PW_RENDERFULLCONTENT) → 全窗 DIB → ROI BitBlt   │
│        │  预算 p50 8ms / p95 15ms / 上限 25ms                                          │
│        ▼                                                                                │
│  L1 ROI  geometry.py  client rect(DPI aware) → PanelRect(276×146 物理px) → 精定位 fiducial │
│        │  预算 p95 0.5ms / 上限 2ms                                                     │
│        ▼                                                                                │
│  L2 解码 codec.py     palette.ref(色卡→逐通道 LUT/gamma) → 背景色门 → 字形模板(CAL 自建)   │
│        │              → 逐格十进制 → 拼接 → CRC16 → 三态(值/--/缺) → seq 单调检查          │
│        │  预算 p95 2ms / 上限 5ms                                                        │
│        ▼                                                                                │
│  L3 总线 bus.py       TruthSnapshot(seq,t_mono,t_game_ms,fields,quality) + 变更事件        │
│        │  预算 p95 0.3ms / 上限 1ms                                                    │
│        ├──► 同进程：run_auto()/dot_autopress 决策循环（legacy vals 适配器）                │
│        ├──► 跨进程（UDP 127.0.0.1 / 共享内存 seqlock）：unlocker 战斗门 / keeper 死亡门 /  │
│        │      cd_channel / latency_probe                                              │
│        └──► health.py 矛盾检测（解码结果 vs 动作后果）→ GOOD/DEGRADED/STALE/INVALID      │
│                                                                                        │
│  calibrate.py 开机校准台：窗口定位→黑帧检测→色卡拟合→模板重建→回环→延迟→写 calibration.json │
└────────────────────────────────────────────────────────────────────────────────────────┘
                                                      │
                                                      ▼
┌──────────────────────────── 动作层（不属本层，接口不变）───────────────────────────────┐
│  tap_skill()/_stamp_press() → keybd_event（需前台）/ GCD 锁 / keymux；安全门 fail-closed   │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. 每模块设计

### 3.1 L0 采集层：窗口级 PrintWindow，不用 mss 整屏

**选型**：`PrintWindow(hwnd, hdcMem, PW_RENDERFULLCONTENT=0x2)` 为主路；`BitBlt` 从内存 DC 只拷面板 ROI 到小位图，`GetDIBits` 取 BGRA→numpy RGB。`mss` 只作「游戏确为前台且 PrintWindow 失败」时的兜底，并在快照里标注 `source="screen_fallback"`。

理由（有据）：CONTRACT.md:217-218 明确「真机截屏必须用 PrintWindow(PW_RENDERFULLCONTENT)，不能用 mss：MT4/宿主窗口会抢前台，mss 抓到的是别人的窗口」；pixelbridge.py:563-585 的 `grab()` 至今仍是 mss 整屏，与契约相反，**这就是历史上「色块时有时无、CAL_MISSING」的机制来源之一**。

要点：
- 进程启动即设 Per-Monitor V2 DPI 感知（`SetThreadDpiAwarenessContext`），早于任何窗口调用——bridge.ps1 曾因 `SetProcessDPIAware` 调用太晚无效（docs_证据底账 C4）。
- 窗口定位：按进程名 `Wow.exe` + 可见顶层窗口 + 客户区 ≥300×200 过滤（不要 `Get-Process | Select -First 1` 式取第一个，避免多开错窗）。
- 最小化/被遮挡：PrintWindow 对最小化窗口常返回黑帧 → 黑帧率 >5% 判 `CAPTURE_BLACK`，不重试刷屏，进入 DEGRADED。
- 采集候选：`PW_RENDERFULLCONTENT` 失败（返回 0 或黑）→ 试 `PW_CLIENTONLY=0x1` → 试全窗口→裁剪。M0 必须对 71542 实机出 A/B 数据（见附录 B）。
- ROI：先取全窗（客户区）一次 DIB 做校准/定位，稳态只 BitBlt 面板区（~276×146）——DIB 拷贝量从 ~1.4MB 降到 ~160KB。
- 单线程采集循环 50Hz（20ms 周期）；PrintWindow 本身 p95 约 10–20ms，50Hz 可行；若实测 >20ms 降到 25Hz（决策 0.25s 一拍，25Hz 仍有 ≥6 帧/决策）。

**延迟预算**：p50 8ms / p95 15ms / 上限 25ms。

### 3.2 L1 ROI 与几何层

- `PanelRect` 由常数决定（不依赖拖拽位置）：`PANEL_X=8, PANEL_Y=-8`（UIParent TOPLEFT 起），面板 = 4 列 × 5 行数字格 + 1 行参考色卡：宽 4×68+4 = 276px，高 5×26+4 + 色卡行 12 = 146px。
- 定位双保险：① 几何常数直算（`host:SetIgnoreParentScale(true)` ⇒ 有效缩放恒 1.0，位置为物理像素，`GetClientRect` 与 PrintWindow 输出同坐标系——需 M0 实测确认）；② fiducial 精定位：在角上用 8×8 品红/青/黄/黑/白 标记块做 `find_panel_rect`，纠正 ±1–2px 抖动（历史上面板有 ≤1.5px 的整体错位，pixelbridge.py:516-520 注释；旧解法 `_row_baselines` 逐行校准在 :402，v2 改为 fiducial 一次性定位，不再需要逐行 baseline）。
- 每格局部校验：按格背景色实测（对照校准 LUT）与期望 bg 比较，色差超阈 → 该格 `OCCLUDED/UNKNOWN`。这样别的 UI、鼠标提示、聊天框、害或加载遮罩压上来时能被发现，而不是解出错值。
- 有效缩放验证：校准阶段读 `TruthPanel:GetEffectiveScale()`（通过面板里一个只有校准时才写的诊断格或 SavedVariables 落盘），必须 == 1.0；否则重排坐标或报 `SCALE_MISMATCH`。

**延迟预算**：p95 0.5ms / 上限 2ms（纯 numpy 切片 + 4 个角点搜索）。

### 3.3 L2 解码层

三段式：

1. **色彩归一（抗 gamma/夜间模式/HDR）**：每帧先读参考色卡行（8 块：黑 0、深灰 64、中灰 128、浅灰 192、白 255、红 255,0,0、绿 0,255,0、蓝 0,0,255；12×8px 实心块）。测量值 → 逐通道拟合 `measured = a_c·v^γ + b_c`（单调 LM 或查表插值）；之后所有阈值判定都在归一化值上做。若白块任通道 <200、黑块 >40、原色块色差 <60、或拟合残差 >8 → `COLOR_UNICALIBRATED`（典型元凶：Windows 夜间模式/HDR/显示器 ICC 变换改了实际输出），拒绝 armed。校准通过的 LUT 持久化，运行期每 N 秒（如 10s）抽一帧复验，漂移即报警。
2. **逐格定位与背景门**：fiducial → 每格 `(x0+col·68, y0+row·26)`，裁剪 64×22；统计四边像素的中位色，与期望 bg（经 LUT 归一后）比较，Δ<阈；不符 → 该格失败（不是继续硬解）。
3. **字形模板解码**：CAL 格固定字符串 `"0123456789"`（9pt，品红底）→ `build_templates` 自建 0–9 模板（沿用 pixelbridge.py:219-245 的 10 字形终审思想）；数据格 15pt 白字（无 OUTLINE）→ 列投影切字 → 归一化 → 匹配 → 置信度 <阈判该格失败。**硬规则：15pt、每格 ≤6 位、只含 0–9 与 `--`**（CONTRACT.md:106 的教训：11pt/8 位/带 OUTLINE 都会切碎字形）。`--` 作显式「不可用」码解出（三态：`VALUE` / `UNAVAILABLE("--")` / `MISSING(格失败)`）。
4. **帧完整性**：拼接 15 个 6 位字段 = 90 位十进制串 → 末 5 位或独立 CRC 格做 CRC16（CCITT-FALSE，poly 0x1021）校验；另检查 seq 相对上一帧只增（模 256）或相等；任一失败 → 丢帧并计数。

**为什么不是 OCR**：模板来自同一帧 CAL，不需要字体文件/OCR 库；这是「已知字形模板匹配」而非开放识别，历史已证明 6 位/15pt 下稳定（CONTRACT.md:106 的 6 位定案）。

**延迟预算**：p95 2ms / 上限 5ms（ROI ~160KB RGB numpy，模板匹配 19×6 字）。

### 3.4 L3 真值事件总线

- `TruthSnapshot`（不可变）：`seq`（插件渲染序号 0-255）、`t_game_ms`（插件 GetTime()*1000 低 20 位）、`t_mono`（Python monotonic 接收时刻）、`fields: dict[str, TruthValue]`（每项 `{value, state: VALUE|UNAVAILABLE|MISSING, age_ms, raw}`）、`quality: GOOD|DEGRADED|STALE|INVALID`、`source: printwindow|bitblt|screen_fallback`、`crc_ok`。
- 事件：`UPDATE`（每帧）、`CHANGE(field, old, new, seq)`、`STALE(field)`、`INVALID(reason)`、`RECOVERED`。
- 字段年龄：每字段记录「上次 GOOD 时刻」；控制类字段 TTL=250ms（决策拍 0.25s + 余量）、状态类 500ms、准静态（HPMAX/名字哈希）5s。超过 TTL → `state=STALE`，消费方按 fail-closed 处理（不按未知 nxt、不据陈旧状态决策）。
- 分发：同进程直接回调（pixelbridge auto 内嵌 `TruthBus` 单例，`latest()` 读最新快照，`wait_change()` 阻塞/条件变量）；跨进程（unlocker/keeper/cd_channel）由 `truthd.py` 守护进程发布到 `127.0.0.1:UDP`（~200B JSON/帧，50Hz≈10KB/s，回环延迟 <0.1ms）并同时写 `mmap` 环形缓冲（seqlock）供高频读者。**一份采集服务所有消费者**，替代历史上 unlocker 与 keeper 各自 subprocess 截屏的重复开销（docs_代码库三分类:296）。
- 事件对应的兼容字段名（小写）：沿用旧 `decode_screen` 的键（`hp, hpmax, combat, tgtexist, skillmask, tgthpmax, tgthp, dotsecs, cdmux, swdcd, tgthash, mana …`），保证老代码 `vals.get('skillmask')` 等零改动可读。

**延迟预算**：p95 0.3ms / 上限 1ms。

### 3.5 色块协议 v2（相对旧版的改进）

**旧版（对照 色块对照表.md + CONTRACT.md:94-109）已做对的**：颜色=身份、数字=数据、CAL 条自建字形模板、每格独立 pcall、`--` 表不可用。**要改的**：

| 维度 | 旧版问题（证据） | v2 设计 |
|---|---|---|
| 独占 UI 区 | 网格挂在 UIParent 右侧可拖拽、可被其他品红 UI 劫持、12-11 被退役移出屏幕；mss 抓全屏靠品红像素多寡选锚（pixelbridge.py:563-585） | **插件独占面板**：新帧 `TruthPanel`，TOOLTIP 最高层 + `SetIgnoreParentScale(true)` + 固定物理像素 + 锚定左上 (8,-8) 常数、不可拖、不响应鼠标；面板四角 fiducial 彩色定位块；Python 只认窗口内该矩形，不再全屏搜品红 |
| 抗 gamma/叠加 | 无色彩校准；靠 RGB 硬阈值 | **参考色卡行**（黑/灰阶/白/三原色）→ 逐通道拟合 + LUT；运行期周期复验；超差 fail-closed |
| 抗遮挡 | 单格失败即 None 或读脏值 | 三重：①每格背景色门（被盖住→该格 MISSING，不硬解）；②**关键字段双份**：决策/DoT/CD 等控制字段在面板第二区域重绘一份（或隔帧重复），两份一致性比对取多数；③时间冗余：50Hz 连续帧，TTL 内多数投票（丢 1–2 帧无感） |
| 错误检测 | 无 CRC；错位/切字靠 note 字符串 | 帧级 **CRC16** + 8 位**帧序号 seq** + 单调检查；每格固定位宽；任一项失败整帧丢弃（≤20ms 后下一帧补上） |
| 三态语义 | `--` 与 None 混用；0 常被误当有效（CONTRACT.md:144-146 的 1.6s 无限重按） | 每字段 `VALUE / UNAVAILABLE("--") / MISSING` 三态；**0 只有显式渲染成数字 0 才是有效值**；`--` 永不换算成 0 |
| 语义一致 | 各格独立 fn，跨格可能差一拍；SKILLMASK 曾被当位掩码（三分类:85） | 一次 `pack()` 出**原子快照帧**（同拍同 seq）；字段语义写进 CONTRACT §8 表，Python 端生成常量，`contract` 子命令双向校验 |
| 字形稳定 | 11pt/8 位/OUTLINE 切碎 | 15pt / ≤6 位 / 无色描边 / 数字+`--`；模板来自 CAL |
| 面板常显 | 退役后默认不可见（CONTRACT.md:6-10） | TruthPanel 独立于调试网格：`PLAYER_LOGIN` 默认显示、永不自动隐藏；`/pbtruth off` 仅人工调试用；启动校验收不到面板 → 明确报 `PANEL_ABSENT` |

**v2 字段表（4×5=20 格：1 CAL + 19 数据 = 12 控制格（含 CRC 与 1 格预留）+ 5 直通 + 2 备用；每数据格 6 位十进制 = 19.93 bit）**

| 区块 | 字段（格内容） | 位宽 | 来源（Lua） | 更新拍 |
|---|---|---|---|---|
| 控制（12 格，含 CRC 与预留） | `seq`(3位) + `t_game_ms`(20位，GetTime()*1000 低 20 位) | 23 | GetTime() | 每渲染拍 |
| | `decision`: 决策序号 0-4 + 保留 (1 格) | 3 | `_G.PBRNextSpellID` → PB_SKILL_MAP | 0.25s |
| | `dotsecs`: PP LL DD（3×7 位）| 21 | `_G.PBRDotSecs` 6 位原样 | 0.25s |
| | `gcd_ms` 11 位 + `flags`（combat/target/dead/casting/hostile/incombat 猜测等 6 位）| 17 | 计时/UnitAffectingCombat 等（pcall） | 0.25s |
| | `swd_cd_ms`（5 位，0-28007）+ `star_cd_ms`（5 位，0-30012）+ `mb_cd_ms`（4 位，0-5500） | 48 | `_G.PBRT_*` / PBCT 串 / `GetCooldownTimes` | 0.25s |
| | `castok_n` 8 + `castfail_n` 8 + `uierr_code` 4 + `uierr_n` 8 + `mbfail_n` 8 | 36 | `_G.PBCASTN/B1` 类计数、`PBMBFAIL_N`、`PBUIERR_N` | 事件驱动 |
| | `buff_mask` 3 + `buff_left_s` 2×10（韧/心火剩余秒，脱战）| 23 | AuraSlot IsShown / aura_left_sec | 1s |
| | `crc16`（5 位）+ 1 位预留 | 16 | 帧 CRC | 每拍 |
| | （控制合计 ≈183 bit + CRC16 = 199 bit；12 格=239 bit，余量留作版本/子序号/预留） | | | |
| 直通（5 格） | `hp`、`hpmax`、`mana`、`tgthp`、`tgthpmax`（各 ≤6 位数字，secret 值由插件原样 SetText 透传；不可读时显式 `--`）| 5×~20 | `UnitHealth/UnitHealthMax/UnitPower` 透传 | 0.25s |
| 备用（2 格）| 可留给 `tgthash`/扩展/版本子序号 | | | |

> 说明：位宽是设计预算，落地时由 CONTRACT §8 把「格→字段→十进制打包规则」写成唯一事实来源，Lua 端 `pack()` 与 Python 端 `unpack()` 在 `contract` 子命令里对齐校验（沿用 CONTRACT.md:3-5 纪律）。7 位十进制字段放不进 6 位格时拆到 2 格（如 dotsecs 直接用 6 位 `PPLLDD` 字符串，正好 1 格，沿用旧语义）。

**带宽**：每数据格 6 位十进制 = 19.93 bit；19 格 ≈ 379 bit ≈ 47 字节/帧；渲染上限 50Hz（OnUpdate 闸 0.02s，PixelBridge.lua:3726）→ 原始 18.9 kbit/s；决策层实际 0.25s 才变一次（4Hz）→ 有效信息 ~1.5 kbit/s。**远低于任何瓶颈；瓶颈是可靠性与 secret 可取性。**

**若未来要更多字段**：v2.1 可选 bit-tile 块（4×4px 黑白模块，48×16=768 bit/帧，50Hz→38.4 kbit/s），但不进 M1/M2 关键路径——数字格路线已被历史验证（6 位/15pt 稳定）。

### 3.6 游戏内协作者（Lua）方案

**落点**：新建 `game_addons/PixelBridge/TruthPanel.lua`，由同目录 `.toc` 在 `PixelBridge.lua` 之后加载（同插件命名空间共享 `_G`）；不改动原 4200+ 行 PixelBridge.lua 的既有铁律与逻辑；独立 SavedVariables `PBTruthDB`（仅存校准诊断与自测开关，不参与控制）。也可做成独立 addon（`PBTruth`）——它只读 `_G.PBR*` 全局，二者等价；推荐同目录新文件，便于共用同一套版本串与 `/reload` 流程（.longtask_current.md:116）。

**它读什么（全部是已在生产用过的来源）**：
- `_G.PBRNextSpellID`（PBRotate 0.25s 写；决策）
- `_G.PBRDotSecs`（"PPLLDD" 回执账）
- `_G.PBRT_SWD/PBRT_STAR/PBRT_MB`、`_G.PBCT`、`_G.PBRS_*`、`_G.PBSLOT_*`（PixelBridge.lua:1939-2110 每拍导出）
- `_G.PBCASTN`（成功施放计数，PixelBridge.lua:1510）、`_G.PBMBFAIL_N/PBMBFAIL`、`_G.PBUIERR_N/PBUIERR`（:2517-2560）
- `UnitAffectingCombat/UnitExists/UnitIsDead`（pcall）、`C_Spell.GetSpellCooldown(61304)`（GCD）、`GetCooldownTimes`（按钮框）
- `GetTime()`

**它画什么**：`TruthPanel` 帧（TOOLTIP 层，`SetIgnoreParentScale(true)`）→ 20 个 64×22 子帧（`CreateTexture BACKGROUND SetColorTexture` 作底色身份证；`CreateFontString OVERLAY FRIZQT__.TTF 15pt 白 居中` 写数字）+ 1 行 8 块参考色卡（12×8px）+ 四角 fiducial（8×8 品红/青/黄/白）。每渲染拍：`pack()` 得定长十进制串（或 `--`）→ 逐格 `pcall(fs.SetText)`（secret 值原样透传；失败写 `--`）→ 更新 `PBTruthDB.seq`。

**为什么可行（而不重蹈 S1–S3 覆辙）**：
- 旧失败是「抓屏姿势 + 锚被劫持 + 字形太细 + 面板退役」，不是通道本身——本方案逐条对应修掉（§3.1/3.5）。
- 关键真值（决策、DoT 回执、CD 时间戳、施法计数、UI 错误文本）已被证明在战斗内可读或可从事件自算（PixelBridge.lua:72-100、:1729-1760、:1877-1888、:2517-2560）。
- 不需要任何外部进程读内存：secret 值只走 `SetText` 透传，算术全在 Python 侧对解码出的数字做。

**失效模式清单（必须内置检测）**：
1. 插件未加载/被禁用/`/reload` 未做 → `PANEL_ABSENT` → 校准拒 armed。
2. secret 让某格渲染失败 → 该格 `--`（`UNAVAILABLE`），不是 0。
3. 战斗锁定禁 `RegisterEvent` → 注册全 pcall + OnUpdate 重试（沿 PixelBridge.lua:2444-2460）。
4. 其他插件/系统 UI 压到面板 → 背景色门 → 该格 `MISSING`；双份比对识别单份被盖。
5. UI 缩放/分辨率变化 → `SetIgnoreParentScale(true)` 固定物理像素；但客户区尺寸变 → 需重新定位 fiducial；校准重跑。
6. 夜间模式/HDR/ICC → 色卡残差报警 `COLOR_UNICALIBRATED`。
7. FPS 过低 → OnUpdate 拍变慢（`acc<0.02` 才走）；`t_game_ms`/`seq` 停顿被 health 发现。
8. 窗口最小化/被遮挡 → PrintWindow 黑帧 → `CAPTURE_BLACK`（动作层本来就要前台，不冲突）。
9. pcall 抛错 → 只丢本拍，`PB_TICK_ERR` 记录（ForeverHub 令牌桶，CONTRACT.md:38-44）。
10. 面板坐标被用户拖走 → 生产模式不可拖；若 SavedVariables 残留旧 hostPos，v2 帧独立于 host，不受影响。

### 3.7 校准与自检

**M0 开机校准（`tools/truth_calibrate.py`，纯观察、零按键）**：
1. 进程启动即 DPI aware；`EnumWindows` 找 `Wow.exe` 的可见顶层窗口 → `{hwnd, pid, client_rect(屏幕坐标), foreground?}`。
2. PrintWindow 抓全窗 → 黑帧率、尺寸、色彩统计。
3. 找面板：fiducial 四角色块（或常数直算）→ `PanelRect`；验证 20 格期望底色 + 色卡行。
4. 色卡拟合：8 块实测 → 逐通道 `a·v^γ+b` 拟合 → 报告残差/饱和/串扰；超差 `COLOR_UNICALIBRATED`。
5. CAL 段字 → 建 0–9 模板 → 对 CAL 自身回解必须 10/10 匹配 → 模板置信度表。
6. 回环测试：插件自测模式 `PBTruthDB.selftest=true` 循环已知 pattern（0–9 交替、全 `--`、边界值 000000/999999）→ Python 解 200 帧，错解 0、CRC 失败率 <0.5%。
7. 延迟：帧内 `t_game_ms` 与 Python `time.monotonic()*1000` 做偏移估计（抓 100 帧取中位）→ 报告渲染→总线 p50/p95；`seq` 实测帧率。
8. 持久化 `tools/state/truth_calibration.json`：`{hwnd, pid, client_rect, panel_rect, palette LUT, gamma 参数, template hash, game build, measured latency, pass:true}`。校准失败写 `fail_reason`，truthd 拒绝启动 → 所有消费方 fail-closed。

**夜间模式/HDR 验证方法**：开/关 Windows 夜间模式、开/关 HDR、改 UI 缩放各跑一次校准，记录色卡测量值与白块三通道；验收标准：色卡拟合残差 ≤8/255 且白块 min 通道 ≥200（否则拒 armed），解码错误率不变。这些是 M0 的必过门，不是可选项。

**运行时失效检测（`health.py`）**：
- 传感器自身：CRC 失败率、单格 MISSING 计数、seq 停顿、`t_game_ms` 不前进、`source` 变化。
- 数值不变量（逐帧，便宜）：`hp ≤ hp_max`（两者皆 VALUE 时）；`gcd_ms ≤ 1500`；各 `*_cd_ms ≤ 上限`（灭 28007、星辰 30012、震爆 5500/0…按实测表）；`seq` 模 256 单步递增；`t_game_ms` 模 2^20 单调不回跳（允许 1 次回绕）；计数类（castok/castfail/uierr/mbfail）只增不减。
- **动作后果矛盾（核心）**：每次 `tap_skill(k)` / 翻页按键记录 `(t, kind, k)`；期望在 W=400ms 内看到「castok_n 增」或「uierr_n 增」或「对应 cd 启动」；超时未见 → 计一次 `NO_ACK`；连续 3 次 → `SUSPECT_SENSOR`（先怀疑解码/遮挡，再怀疑输入）。反向：真值说 `nxt=ready` 且 `gcd_ms=0`，但同一时刻 UI 错误计数在无按键时增长 → `PHANTOM_EVENT`。
- 复合判定：`BAD_FRAME_RATE>1%` 或 `STALE_ANY>0` → `DEGRADED`；连续 `STALE>500ms` 或 3 次 `NO_ACK` → `STALE/INVALID` → 停止发新键、保留已有按键释放、落盘诊断帧（最近 300 帧 PNG + 快照）→ 触发一次自动重校准；仍失败 → 停机告警。
- 与动作层安全门并存：probe fresh/combat/前台 pid/未知 nxt 四门仍由 run_auto 内部判（.longtask_latency_goal.md:58-66），视觉层只提供字段值+质量。

### 3.8 与现有 pixelbridge.py auto 循环的对接

**签名不变（保持外部/测试兼容）**：
- `grab() -> np.ndarray`：实现换 PrintWindow ROI（返回整窗或面板区 RGB 数组）。
- `decode_screen(img) -> (values: dict, note: str)`：内部改调 v2 codec；`values` 键集与旧一致（小写格名），值域仍为 int/bool/str/None（`--`→None，MISSING→None）；`note` 仍为 `''`/`'CAL_MISSING'`/`'unknown:...'`，新增 `'CRC_FAIL'/'PANEL_ABSENT'/'STALE'`。
- `wow_window_rect()`、`read_dota_bars()`、`read_buff_icons()`、`tap_skill(key, dry=False)`、`auto_key_due(...)`、`auto_gcd_free(...)`、`auto_buff_tick(vals, note, now, st, can_press=True)`、`swd_kill_line(hp_max, held, pct=None)`、`AttackBrain`/`run_hint`/`PostSender`/`_stamp_press`。
- `run_auto(interval=0.2, frames=None, dry=False, ...)`：签名不变；`frames=`（离线回放注入）语义保留——注入的 `frames` 继续走 legacy `decode_screen` 路径供 selftest/replay 用；在线路径改用 `TRUTH_BUS.latest()` + 变更事件唤醒（`interval` 仅作兜底轮询）。
- `python pixelbridge.py contract|test|selftest|replay` 子命令保留；`contract` 增加 v2 字段表校验。

**新增**：
- 模块 `tools/vision/`：`capture.py`、`geometry.py`、`palette.py`、`glyphs.py`、`codec.py`、`bus.py`、`health.py`、`calibrate.py`、`proto_v2.py`（字段表常量，唯一事实来源的 Python 侧）。
- `tools/truthd.py` 守护进程（采集→解码→发布 UDP/mmap；单实例；`--once` 诊断）。
- `tools/truth_calibrate.py`（M0 校准台 CLI，打印报告并写 state）。
- `tools/truth_selftest.py`（离线 golden-frame 回归；接进 `tools_preflight.py` 新步骤 `[6/6] vision`）。
- `pixelbridge.py` 新入口：`python pixelbridge.py truth-calibrate`、`python pixelbridge.py auto` 内部 `TRUTH_BUS = get_truth_bus()`；`auto` 启动时先跑校准，失败则拒绝发键并打印 `FAIL_CLOSED`。
- `TruthSnapshot.legacy_vals()`：把 v2 字段映射成旧 `vals` 小写键（供 run_auto 内 `vals.get('skillmask')` 等零改动读取）；修复历史 COMBAT 门禁大小写 bug 时统一键名（docs_代码库三分类:56）。
- `health.note_action/note_ack` 钩子插在 `tap_skill`/`_stamp_press` 与 `auto_key_due` 发送点（不改签名，仅加观测调用）。

**run_auto 内部替换点（旧→新）**：
- 旧：`img = grab(); vals, note = decode_screen(img)` → 新：`snap = TRUTH_BUS.latest(); vals, note = snap.legacy_vals()`
- 旧：`vals.get('skillmask')` 等直接判断 → 新：helper `truth.get('skillmask')` 带 `state`（VALUE/UNAVAILABLE/MISSING）与 `age_ms`
- 旧：本地推定（按 DoT→置位、18s 到期清位、FAILSEQ 回滚，CONTRACT.md:152-157）→ 新：优先用 v2 的 dotsecs/buff 真值，本地推定只在字段 UNAVAILABLE 时作降级并显式标记 `source=inferred`
- 旧：`self._stamp_press()` → 保留；新增 `HEALTH.note_action(...)`

### 3.9 纯视觉层覆盖不了、必须保留内存读或 Lua 直连的真值

| 类别 | 具体 | 为什么视觉不行 | 归属/降级 |
|---|---|---|---|
| 战斗内 secret 值的运算 | 血量比、斩杀线 `hp/hpmax<0.2`、蓝量够不够、距离 | 插件只能 SetText 原样透传，任何比较/算术抛错（CONTRACT.md:14-27） | **不是障碍**：v2 把数值原样数字上屏，Python 解码后做运算（数字在 Python 侧是普通数）；插件不做运算。`--` 时该字段 UNKNOWN → 该条决策跳过（fail-closed），绝不当 0 |
| 无 API/UI 表面的服务端真值 | 服务端真实 CD、内部状态、未选目标的血条 | 游戏内没有可渲染来源 | 不纳入；控制逻辑不依赖它（历史已如此：决策在 PBRotate 侧） |
| <20ms 级时序通道 | `flash_tap` 施法 shellcode 的 arm→call→disarm ~21ms 窗口、svc 通道 30-60µs、反和谐瞬时写 | 截屏+渲染物理上限（≥20ms 渲染闸 + 采集 8–15ms） | **保留内存/shellcode**（铁律五例外条款，CONTRACT.md:57-62）；视觉层不碰 |
| 反和谐/版本校验类真值 | `uncensor_truth.py`（内存 exit 0）、客户端 build 防闸 | 不是游戏 UI 状态 | 保留内存只读；build 可用文件版本/PE 哈希替代，不占视觉线 |
| 需要 Lua 内部结构的值 | `_G` 表、`FlashTapDriverDB`、`DoTimerForeverDB` 等 pbread 的 `read_table_fields` | 视觉只承载插件愿意上屏的字段；表结构不上屏 | 凡控制需要的值由插件折算成字段上屏；纯诊断表可继续 pbread（若 71542 重标）或下线 |
| 极小/低频备用 | buff 剩余秒（脱战明文）、目标名哈希 | 可上屏但优先级低 | v2 作可选字段；不读也行（历史 buff 决策已由 keeper 接管） |

**降级阶梯**（消费方统一读 `snap.quality`）：
- A 主路：TruthPanel v2（GOOD）→ 正常闭环。
- B 部分字段 UNAVAILABLE/MISSING：该字段相关决策停用（如目标血未知 → 不打灭；GCD 未知 → 按最保守等待），其余继续；`quality=DEGRADED` 时只允许已被证明安全的保守动作（或全停）。
- C 整层失效（CAPTURE_BLACK/PANEL_ABSENT/COLOR_UNICALIBRATED/STALE>阈值）：**fail-closed 停手**（不按未知 nxt），保留按键释放，告警 + 落盘诊断帧。
- D 可选备胎：仅当 owner 为 71542 重标了 pbread 锚槽（.longtask_current.md:94 欠账）才启用「pbread 只读」作为独立第二源做交叉核对（绝不与视觉混用做控制）；未重标则无 D。
- 明确不采用：Lua 直连（SavedVariables 只在 /reload、logout 落盘，不是实时通道；插件内施法被 ADDON_ACTION_FORBIDDEN 封死，账本#21）。

---

## 4. 接口定义（伪代码）

### 4.1 Lua 端（game_addons/PixelBridge/TruthPanel.lua）

```lua
-- 只读+绘制；不施法、不发聊天、不写他人全局
local PBT = { VER = "v2.0", seq = 0 }

local LAYOUT = { CW=64, CH=22, GAP=4, COLS=4, ROWS=5,
                 XPAD=8, YPAD=8, SWATCH_W=12, SWATCH_H=8 }
local FID = { {255,0,255}, {0,255,255}, {255,255,0}, {255,255,255} } -- 四角

-- 20 格：slot1=CAL；slot2..13 控制；slot14..18 直通；slot19..20 备用（见 §3.5 字段表）
local CELLS = {
  { id="CAL",  bg={255,0,255}, text="0123456789" },
  { id="F01",  bg={200,30,30}  }, -- seq + t_game_ms
  { id="F02",  bg={30,200,30}  }, -- decision
  -- ...
}

-- 每拍：组装定长十进制串（失败→"--"），带异常隔离
function PBT.build(now)        -- → table<id, string(6)>  (CAL 除外)
function PBT.crc16(str)        -- → 0..65535
function PBT.render(now)       -- 逐格 pcall(fs.SetText)；更新 seq；每 60s 落一次 PBTruthDB.diag
function PBT.selfTest(on)      -- 已知 pattern 循环（校准用）
function PBT.cover(on)         -- 测试遮挡：给一格盖灰纹理
function PBT.pack(now)         -- 纯函数：返回完整 payload 表（供离线测试）

local function onUpdate(_, dt) -- 挂在 TruthPanel 帧上；acc<0.02 才走（50Hz 上限）
  acc = acc + dt
  if acc < 0.02 then return end
  local ok, err = pcall(function() PBT.render(GetTime()) end)
  if not ok then PB_TRUTH_ERR = tostring(err) end
end

-- 登录：默认常显、TOOLTIP 层、固定物理像素、不可拖、不抢焦点
--   panel:SetFrameStrata("TOOLTIP"); panel:SetIgnoreParentScale(true)
--   panel:EnableMouse(false); panel:SetAlpha(1)
--   /pbtruth off|on|selftest|cover  (仅调试)
```

### 4.2 Python 端（tools/vision/）

```python
# ---- proto_v2.py：字段表唯一事实来源（CONTRACT §8 / Lua PACKING 三方同源） ----
# 每格 6 位十进制（0-9 字形，15pt）；"--" = 该格 UNAVAILABLE；一格打包多个子字段。
# 以下为 M1 期打包示例，定稿以 CONTRACT §8 为准（改任一侧必须过 contract 校验）：
PACKING = [  # (cell_id, [(field, digits)])，每格位数之和恒 = 6
    ("C01", [("seq", 3), ("t_game_ms_hi", 3)]),          # 渲染序号 + 游戏时间高 3 位
    ("C02", [("t_game_ms_lo", 3), ("decision", 1), ("flags", 2)]),  # flags 0-63
    ("C03", [("dotsecs", 6)]),                            # "PPLLDD" 原样
    ("C04", [("gcd_ms", 4), ("uierr_code", 1), ("rsv", 1)]),
    ("C05", [("swd_cd_ms", 5), ("rsv", 1)]),              # 0-28007
    ("C06", [("star_cd_ms", 5), ("rsv", 1)]),             # 0-30012
    ("C07", [("mb_cd_ms", 4), ("buff_mask", 1), ("rsv", 1)]),
    ("C08", [("castok_n", 3), ("castfail_n", 3)]),        # 8bit 计数
    ("C09", [("mbfail_n", 3), ("uierr_n", 3)]),
    ("C10", [("buff_left_pf_s", 3), ("buff_left_if_s", 3)]),  # 脱战剩余秒
    ("C11", [("rsv", 6)]),                                # 预留：版本/子序号
    ("C12", [("crc16", 5), ("rsv", 1)]),                  # CRC16 覆盖 C01..C11 数字串
    # C13..C17 直通 5 格：hp / hpmax / mana / tgthp / tgthpmax（各 6 位，"--" 合法）
    # C18..C20 备用 2 格 + tgthash（可留 1 格）
]

# ---- capture.py ----
@dataclass(frozen=True)
class WindowInfo: hwnd:int; pid:int; client_rect:tuple[int,int,int,int]; foreground:bool
def find_game_window(proc_name: str = "Wow.exe") -> WindowInfo | None: ...
def capture_client(win: WindowInfo, roi: tuple[int,int,int,int] | None = None) -> np.ndarray: ...
    # PrintWindow(PW_RENDERFULLCONTENT) -> DIB -> RGB ndarray; roi=(x0,y0,x1,y1) 客户区坐标
    # 返回 None/抛 CaptureError(reason) 供 bus 记 DEGRADED

# ---- geometry.py ----
@dataclass(frozen=True)
class GridGeometry: x:int; y:int; cw:int=64; ch:int=22; gap:int=4; cols:int=4; rows:int=5
def locate_panel(img: np.ndarray, geom_hint: GridGeometry | None) -> GridGeometry | None: ...
def cell_rect(geom: GridGeometry, idx: int) -> tuple[int,int,int,int]: ...

# ---- palette.py ----
@dataclass(frozen=True)
class ColorModel: gain: tuple[float,float,float]; gamma: tuple[float,float,float]; bias: tuple[float,float,float]; residual: float
def fit_swatches(img: np.ndarray, geom: GridGeometry) -> ColorModel | None: ...
def normalize(rgb: np.ndarray, cm: ColorModel) -> np.ndarray: ...

# ---- glyphs.py ----
def build_templates(cal_img: np.ndarray) -> dict[str, np.ndarray]: ...   # 0..9 自建
def decode_digits(crop: np.ndarray, templates, n_digits: int) -> tuple[str, float] | None: ...

# ---- codec.py ----
@dataclass(frozen=True)
class TruthValue: value: int|str|None; state: Literal["VALUE","UNAVAILABLE","MISSING"]; age_ms: float; raw: str
@dataclass(frozen=True)
class TruthSnapshot:
    seq:int; t_mono:float; t_game_ms:int; quality:str
    fields: dict[str, TruthValue]; crc_ok:bool; source:str
    def legacy_vals(self) -> dict: ...   # 小写键，与 decode_screen 旧键一致，None 表缺失/不可用
    def get(self, name: str, ttl_ms: float = 250) -> TruthValue: ...
def decode_frame(img: np.ndarray, cal: Calibration) -> tuple[TruthSnapshot | None, str]:
    # '' | 'PANEL_ABSENT' | 'COLOR_UNICALIBRATED' | 'OCCLUDED:<cell>' | 'CRC_FAIL' | 'SEQ_STALE' | 'GLYPH:<cell>'

# ---- bus.py ----
class TruthBus:
    def __init__(self, mode: Literal["inline","udp_pub","udp_sub"] = "inline", port: int = 47811): ...
    def start(self) -> None: ...
    def stop(self) -> None: ...
    def latest(self) -> TruthSnapshot: ...                 # 永不抛；无帧返回 quality=INVALID 的空快照
    def wait_change(self, field: str, timeout_ms: int) -> TruthSnapshot | None: ...
    def subscribe(self, cb: Callable[[TruthEvent], None]) -> None: ...
    def health(self) -> HealthReport: ...

# ---- health.py ----
class HealthMonitor:
    def observe(self, snap: TruthSnapshot, now: float) -> None: ...
    def note_action(self, kind: Literal["tap","page"], key: str, t: float) -> None: ...
    def verdict(self) -> tuple[str, str]: ...             # ("GOOD"|"DEGRADED"|"STALE"|"INVALID", reason)

# ---- calibrate.py ----
@dataclass(frozen=True)
class Calibration: geom: GridGeometry; cm: ColorModel; templates_hash: str; built_at: float
def run_calibration(win: WindowInfo, *, frames: int = 200) -> tuple[bool, str, dict]: ...
    # 跑 §3.7 八步；返回 (pass, fail_reason, report)；pass 时写 tools/state/truth_calibration.json
def load_calibration(path: str = "tools/state/truth_calibration.json") -> Calibration | None: ...
```

### 4.3 pixelbridge.py 对接（改动伪代码）

```python
# 顶部：唯一采集入口（单例）
from vision import TruthBus, TruthSnapshot
TRUTH = TruthBus(mode="inline")   # auto/truthd 进程各一份

def grab() -> np.ndarray:
    """签名不变；实现换 window-level PrintWindow ROI（vision.capture）。"""
    win = find_game_window()
    if win is None: raise CaptureError("NO_WINDOW")
    return capture_client(win, roi=panel_roi(win))

def decode_screen(img):
    """签名不变；返回 (values, note)，键集=旧小写格名。"""
    snap, note = vision.codec.decode_frame(img, load_calibration())
    if snap is None: return (None, note)
    return (snap.legacy_vals(), note)

def run_auto(interval=0.2, frames=None, dry=False):
    """签名不变。在线：读 TRUTH.latest()；frames 注入：仍走 legacy decode 供 selftest/replay。"""
    if frames is not None:
        for img in frames:                       # 离线路径原样
            vals, note = decode_screen(img); _tick(vals, note, ...)
        return
    TRUTH.start()
    while running:
        snap = TRUTH.latest()
        vals, note = snap.legacy_vals(), snap.quality_note()
        for ch in [f for f in ("decision","dotsecs","gcd_ms") if snap.changed(f)]:
            _on_truth_change(ch, snap)           # 事件驱动，取代固定 poll 睡
        _tick(vals, note, snap=snap, ...)        # 内部安全门不变：fresh/combat/foreground pid/unknown nxt

def tap_skill(key, dry=False):
    """签名不变；发送前后加健康钩子。"""
    ok = _send(key)                              # keybd_event / keymux._stamp_press 原样
    HEALTH.note_action("tap", key, time.monotonic())
    return ok

# 新增 CLI
#   python pixelbridge.py contract           # + 校验 proto_v2.PACKING ↔ Lua CELLS ↔ CONTRACT §8
#   python pixelbridge.py auto               # 内嵌 TruthBus（要求已校准，否则 FAIL_CLOSED）
#   python pixelbridge.py truth-calibrate    # 调 vision.calibrate.run_calibration
#   python pixelbridge.py truth-selftest     # golden frames
```

**下游签名不变**：`auto_key_due / auto_gcd_free / auto_buff_tick / swd_kill_line / run_hint / AttackBrain.tick / PostSender.tap / _stamp_press / wow_window_rect` 全部保持；新增只是 `snap` 参数可选传（默认 `TRUTH.latest()`）。

---

## 5. 里程碑与验收

> 总原则（来自 docs_代码库三分类:313 的根因）：每阶段先有「本地 2 秒可复现」的离线门（golden frames + selftest），再上活体；**任何一阶段不通过不进入下一阶段**。每阶段验收命令进 `tools_preflight.py`（新增 `[6/6] vision`：离线 codec/geometry/palette/health/codec 单元测试 + golden 回放）。

### M0 校准台（纯观察，零按键、零决策）
范围：新帧 `TruthPanel` 上屏（独立 addon 文件）+ `vision/` 骨架 + capture(PrintWindow) + 色卡/模板/解码 + `truth_calibrate.py` + `truth_selftest.py`；不改 run_auto。
验收：
- 离线：`truth_selftest.py` 合成帧（含 gamma 0.6/1.4、夜间色偏、单格被灰块遮挡、CRC 错位、缺帧、`--` 格）解码正确率 100%、遮挡/坏帧检出率 100%、退出码 0；`preflight` 全绿。
- 活体（启动游戏，只截屏）：`truth_calibrate.py` 八步全过，写 pass 的 `truth_calibration.json`；PrintWindow 对前台与**被其他窗口遮挡**两种情形都能拿到面板内容（与 BitBlt 前台截图逐像素对比一致）；黑帧率 0；`seq` 实测帧率 ≥20Hz（预期 ~50Hz）；渲染→总线延迟 p50 ≤20ms、p95 ≤35ms。
- 色彩：Windows 夜间模式 开/关、HDR 开/关、UI 缩放 1.0/1.5/2.0 各跑一次：通过时残差 ≤8/255，不通过时 `COLOR_UNICALIBRATED` 明确报错；不出现「错解成数字」。
- 安全：全程零 tap 调用（日志可 grep）；selftest 不会向任何窗口发键（历史事故 pixelbridge.py:1883-1890 的回归用例：注入 frames 路径不得触发真发送）。

### M1 静态真值（脱战明文对拍）
范围：v2 字段落表 + CRC16 + 三态 + `TruthBus`（inline/UDP）+ `legacy_vals()` 适配；`run_auto` 切到总线（dry/观察）；`contract` 双向校验。
验收：
- 开放世界脱战站桩 60s @ ≥20Hz：HP/HPMAX/MANA/TGTHP/TGTHPMAX/COMBAT/TGTEXIST/TGTHASH 等静态字段与「插件 SavedVariables 落盘的同一拍快照（退出时写 PBTruthDB.lastTruth）」逐拍一致率 100%；CRC 失败率 <0.1%；单格 MISSING 0 次。
- 三态正确：战斗内 secret 字段解出为 `UNAVAILABLE`（`--`）而不是数字或 0（构造用例：战斗外读得到、战斗内 `--`）；`0` 与 `--` 可区分。
- 延迟：注入已知变化（插件自测 pattern 跳变）到 `CHANGE` 事件可见：p50 ≤25ms、p95 ≤45ms、p99 ≤80ms、无 >150ms 事件（10000 次）。
- 接口：`decode_screen()` 旧调用方（unlocker/keeper 的 subprocess once 路径若仍在用）返回值键/类型不变；`python pixelbridge.py selftest`、`test`、`replay` 仍全绿。

### M2 动态真值（战斗内 0.25s 决策拍 + 施法回执）
范围：控制包全字段（decision/dotsecs/gcd/swd_cd/mb_cd/star_cd/castok_n/castfail_n/uierr/mbfail/buff）+ 双份冗余 + `health.py` 全规则；`truthd.py` 跨进程发布。
验收：
- 打木桩/一场普通怪 ≥120s：`decision` 每次变化相对 PBRotate 内部 `_G.PBRNextSpellID` 的 SavedVariables 回放（或 /pbdiag）一致；`dotsecs` 与 `_G.PBRDotSecs` 一致；`uierr_n/mbfail_n` 与 `_G.PBUIERR_N/PBMBFAIL_N` 一致（这些全局是普通数字，可由插件落盘对拍）。
- 可读性：控制字段 VALUE 占比 ≥95%；`--` 全部归因（哪个 API 在战斗内抛错），无「该有值却是 --」的未知。
- 失效注入（插件 `cover()`/自测开关）：单格被盖 → ≤3 帧内该格 MISSING 且 quality DEGRADED、双份冗余仍出真值；整板被盖 → ≤100ms 进 STALE 且 `verdict` 报因；恢复后 ≤200ms 回 GOOD。
- 矛盾检测：人工制造「按键被拒（聊天框开着/死亡）」→ 3 次 NO_ACK 内触发 `SUSPECT_SENSOR`/停手；误报 0。
- 延迟（动态）：状态变→总线 p95 ≤45ms；`CHANGE(decision)`→动作层调用 tap_skill ≤10ms。

### M3 闭环（auto 循环消费总线，真打）
范围：`run_auto` 全量切总线；安全门保留；HUD 可关；`truthd` 常驻 + watchdog；30 分钟 soak。
验收：
- 训练假人 20 场 + 野外 10 场：无漏按/双按/错按（对照 latency_press.jsonl 口径，双按 0、错按 0、nxt→键映射全对）；安全门用例 10/10（离线仿真，同 .longtask_latency_goal.md:60-66）。
- 延迟：nxt 决策变化→按键落地（日志毫秒戳）p50 ≤80ms、p95 ≤150ms；卡顿（p99 >150ms）事件 0 或全部根因可解释。
- 稳定性：30 分钟连续战斗中 CRC 失败率 <1%、无 >500ms STALE、无「解出错值被消费」（矛盾检测 0 漏报）；游戏崩溃/重登/切分辨率/夜间模式切换 4 种扰动后自恢复（重跑校准）≤10s 或明确 fail-closed 停手。
- 工程：`preflight`（含 vision 步）全绿；`contract` 双向一致；文档三处（CONTRACT §8 新增 + 现有 §1/§2 修订、game_addons README 补 TruthPanel、tools_README 补 vision/truthd）同步——避免历史「文档两小时过时」重演（三分类:310）。

---

## 6. 风险与对策

| # | 风险 | 证据/先例 | 对策 | 检测 |
|---|---|---|---|---|
| R1 | 战斗中 secret 致字段不可读，控制断流 | CONTRACT.md:14-27；战斗内 CLEU spellId secret（:144-146） | 关键控制真值改用「战斗免疫」源：PBRNextSpellID（决策层已判战斗）、PBRDotSecs 回执账、事件计数、按钮冷却框（PixelBridge.lua:72-100）；secret 数值只透传不运算；三态严格区分 `--` 与 0 | M2 可读性统计；`--` 占比阈值告警 |
| R2 | 字形/切字错解出假值 | 11pt/8 位切碎成 12 个 `1`（CONTRACT.md:106） | 15pt、≤6 位、无 OUTLINE、数字+`--`；模板来自同帧 CAL；帧 CRC16；置信度阈值；错帧整帧弃 | CRC 失败率、单格置信度、矛盾检测 |
| R3 | 被其他 UI/提示/遮罩压住 → 读脏或读不到 | 旧网格被品红图标劫持（pixelbridge.py:563-575）；色块退役后不可见 | 独占 TOOLTIP 层常显面板；背景色门；关键字段双份 + 时间多数；TTL fail-closed | 单格 MISSING、双份不一致计数、`OCCLUDED` |
| R4 | 夜间模式/HDR/ICC 改变颜色 → 阈值失准 | 无先例但属常识性显示管线风险 | 参考色卡逐通道拟合；运行期每 10s 复验；超差 `COLOR_UNICALIBRATED` 拒 armed；M0 开/关两态实测 | 拟合残差、白块 min 通道、原色色差 |
| R5 | PrintWindow 对该 DX 客户端返回黑/旧帧 | CONTRACT.md:217-218 指定 PrintWindow；bridge.ps1 用 CopyFromScreen 曾被指违规 | M0 首周 A/B 实测（PW_RENDERFULLCONTENT/PW_CLIENTONLY/BitBlt 兜底）；`source` 字段记录；失败 → DEGRADED 停手 | 黑帧率、帧率、seq 停顿 |
| R6 | 面板退役/不可见/未加载 → 回到 `CAL_MISSING` 死路 | tools_pbread.py:4-9；CONTRACT.md:6-10 | TruthPanel 独立常显帧，不随调试网格退役；启动自检 `PANEL_ABSENT` 明确报错；部署走两步（.longtask_current.md:116） | 校准第一步、fiducial 缺失 |
| R7 | 延迟超预算：FPS 低、PrintWindow 慢、UDP 排队 | Lua 拍 0.25s + poll 0.12s 已有基线（.longtask_latency_goal.md:13-15） | 渲染 50Hz 上限；采集 50Hz；ROI 小图；同进程直读最新快照（不等队列）；预算逐层打点 | p50/p95/p99 分位告警；`t_game_ms` 与 `t_mono` 差值 |
| R8 | 协议四侧漂移（CONTRACT/Lua/Python/selftest） | 12/13 格三次过时（三分类:65-68、:310） | proto_v2.py 为唯一字段表；`contract` 自动校验 Lua CELLS ↔ Python FIELDS ↔ CONTRACT §8 哈希；改一处跑 preflight | `python pixelbridge.py contract` |
| R9 | 反复「改完直接上游戏看效果」重演 | 26% 自纠、80% 返工缺本地回环（三分类:12、:313） | 每阶段先离线 golden 回归进 preflight；活体只做验收；失败先查工具链（体检:307 教训「先排除自己 bug」） | preflight 全绿才允许部署 |
| R10 | pbread 锚槽 71542 未重标 → 备胎不可用 | .longtask_current.md:94、117 | 不依赖备胎；D 级降级为可选；若 owner 要保留第二源需单独立项重标 | 启动自检打印「备胎=不可用」 |
| R11 | 动作层限制不变：后台发键无效、keybd_event 需前台、抢焦点打扰用户 | 体检:259-311；三分类:168 | 视觉层不解决输入问题；TruthPanel 常显不抢焦点；auto 仍走前台制（.longtask_current.md:49）；采集可在后台但发键需前台 | 前台 pid 门（安全门保留） |
| R12 | 插件内施法/发命令被禁（ADDON_ACTION_FORBIDDEN） | 三分类:132 账本#21 | TruthPanel 只读+画 UI，绝不 CastSpell/发消息/写他人全局 | 代码审查 + selftest 禁 API 列表 |
| R13 | 游戏崩溃/重登导致状态丢失或面板句柄变化 | 体检:313-325 崩溃固有频率 | truthd watchdog 重找窗口/重校准（≤10s）；状态全在插件内重建（PBRotate 重登清零）；消费方对 seq 重置做处理 | hwnd 变化、seq 回到 0、窗口消失 |
| R14 | 多重采集重复开销/进程争用 | 三分类:296（unlocker 与 keeper 各自 subprocess 截屏） | 单 `truthd` 采集、多消费者订阅（UDP/mmap）；pixelbridge auto 内嵌同一库避免二次采集 | 进程表 + 日志 |
| R15 | UDP/共享内存被本机其他进程伪造（本地安全） | — | 仅 127.0.0.1 绑定；载荷含会话 nonce（校准建立）；消费方只信本机端口；不涉外部网络 | 启动时校验 nonce |
| R16 | 面板影响正常游戏体验/挡 UI | 旧「一堆框和绿红小字」被用户投诉（PixelBridge.lua:2318-2324 注释） | 面板小（276×146）、固定左上角、可配置位置；调试用的 28 格/13 格旧网格继续退役；`/pbtruth off` 可关 | 用户反馈 |

---

## 附录 A：新增/修改文件清单（可直接开工）

| 文件 | 动作 | 说明 |
|---|---|---|
| `game_addons/PixelBridge/TruthPanel.lua` | 新增 | v2 真值面板（读 `_G.PBR*` + 少量 pcall API；画 20 格 + 色卡 + fiducial） |
| `game_addons/PixelBridge/PixelBridge.toc` | 修改 | 加载顺序：PixelBridge.lua → TruthPanel.lua |
| `tools/vision/__init__.py` | 新增 | 导出 TruthBus/TruthSnapshot/decode_frame |
| `tools/vision/proto_v2.py` | 新增 | 字段表（唯一事实来源 Python 侧） |
| `tools/vision/capture.py` | 新增 | find_game_window / capture_client（PrintWindow） |
| `tools/vision/geometry.py` | 新增 | locate_panel / cell_rect / fiducial |
| `tools/vision/palette.py` | 新增 | fit_swatches / normalize |
| `tools/vision/glyphs.py` | 新增 | build_templates / decode_digits（复用 pixelbridge.py 思路，代码迁入） |
| `tools/vision/codec.py` | 新增 | decode_frame / TruthSnapshot / TruthValue / CRC16 |
| `tools/vision/bus.py` | 新增 | TruthBus（inline + UDP + mmap） |
| `tools/vision/health.py` | 新增 | HealthMonitor（不变量 + 矛盾检测） |
| `tools/vision/calibrate.py` | 新增 | run_calibration / load_calibration |
| `tools/truthd.py` | 新增 | 采集守护进程（单实例） |
| `tools/truth_calibrate.py` | 新增 | M0 校准台 CLI |
| `tools/truth_selftest.py` | 新增 | golden frames 回归；preflight 接入 |
| `tools/pixelbridge.py` | 修改 | grab()→PrintWindow；decode_screen()→v2 适配；run_auto() 消费总线；tap_skill 加健康钩子；CLI 新子命令；修 COMBAT 键名大小写 bug |
| `tools/preflight.py` | 修改 | 新增 `[6/6] vision` 步（truth_selftest + contract v2 校验） |
| `CONTRACT.md` | 修改 | 新增 §8「真值面板协议 v2」：字段表/位宽/CRC/三态/面板几何/色卡；§1/§2 标注休眠旧协议 |
| `tools/state/truth_calibration.json` | 运行时产物 | 校准结果（不入库） |
| `docs/vision-arch-implementation-notes.md` | 可选 | 实施期偏差记录 |

## 附录 B：M0 必须先现场验证的假设（进附录不阻塞开工）

1. `PrintWindow(PW_RENDERFULLCONTENT)` 对 71542 的 DX 窗口在**被其他窗口遮挡**时返回真实面板内容（含/不含鼠标、半透明叠加）。
2. `SetIgnoreParentScale(true)` + UIParent 锚点下，面板在 UI 缩放 1.0/1.5/2.0 与不同分辨率下恒为 64×22 物理像素格（读回 `GetEffectiveScale()` 落盘确认）。
3. `_G.PBRNextSpellID`、`_G.PBRDotSecs`、`_G.PBRT_*`、`_G.PBUIERR_N/PBMBFAIL_N`、`_G.PBCASTN` 在 71542 的 PBRotate 仍按旧语义每 0.25s/事件写（插件未随客户端更新变化）。
4. 战斗内 `GetCooldownTimes()` 对动作条按钮框仍返回明文 ms；否则星级 CD 退化为本地回执推算并标 `source=inferred`。
5. TruthPanel 在 TOOLTIP 层不会被系统/名牌/其他插件常用帧（如 tooltip 自身）盖住；若偶发，背景色门与双份冗余可兜。
6. 50Hz PrintWindow 的 CPU 占用（目标 <10% 单核）；若 PrintWindow 实测 >20ms，则采集降至 25Hz，预算表相应更新（渲染仍 50Hz）。

## 附录 C：名词

- **TruthPanel**：v2 真值面板帧（游戏内 Lua 画、Python 读）。
- **真值事件总线（TruthBus）**：L3 输出；`TruthSnapshot` 为不可变快照，含每字段状态与年龄。
- **三态**：`VALUE`（有数字）/`UNAVAILABLE`（插件显式 `--`）/`MISSING`（解码失败或被遮挡）。
- **战斗免疫源**：不受 secret 遮罩影响、可在战斗内读或由事件自算的真值（决策全局、回执账、事件计数、按钮冷却框）。
- **fail-closed**：字段缺失或质量非 GOOD 时，不发不确定的按键（保留既有安全门语义）。
