# PixelBridge v2 契约（攻击层）

> **Lua 插件端** 与 **Python 解码端** 的唯一事实来源。
> 改格位/颜色/编码必须同时改本文件 + 两侧代码，并跑 `python pixelbridge.py contract`。

> ★★ 2026-12-11 色格退役（档2-1）：网格默认收起不上屏（PLAYER_LOGIN 即移出屏幕+全透明），
> Python 截屏解码端零消费（keeper 死亡门禁/unlocker read_combat 已换道 probe BPState）。
> **本文件 §1/§2 的 12 格协议降级为休眠协议**：Lua 端 CELLS 表与 `_G` 成品串导出保留
> （cd_channel/dot_autopress 走 pbread GT 直读，不依赖截屏），`/pixelbridge show` 可临时恢复上屏。
> 回滚 = 还原 PLAYER_LOGIN 处 hide 块（见 git 历史 grid-retire-1）。

## 0. 铁律

### 铁律一：secret 值不可参与任何比较
本服（wuxianwow）把大量战斗数值标成 secret：
`UnitPower("player")`、`UnitHealth("target")`、`UnitHealthMax("target")`、
CLEU 里的 `spellId`，全都是 secret 值。

**任何**比较、算术、tostring / format / tonumber 都会抛错，**连 `v ~= nil` 都会**。

实测过的翻车记录：
- `if ok and v ~= nil then` → OnUpdate 每秒抛 50 次错
- `math.floor(secret)` → `attempt to perform arithmetic on local 'n' (a secret number value)`
- `"x=" .. tostring(secret)` → `attempt to compare a secret string value`
- `StatusBar:SetValue(secret)` → 比例运算被拒，色条恒空

正确写法：**只用 `pcall` 的布尔返回值判成败**，绝不比较内容。

### 铁律二：`pcall(function() ... end)` 里不能用可变参数
匿名函数不是 vararg 函数，`...` 会直接**编译失败**：
`cannot use '...' outside a vararg function` → 整个文件加载中止、锚点全消失。
必须先在 vararg 作用域把参数打包成表，再交给闭包。

### 铁律三：`local` 必须在首次使用之前声明
Lua 的 `local` 只在其后的作用域生效。把 `local _diagAcc = 0` 写在文件末尾，
而 OnUpdate（在前面）里用它，读到的是**全局 nil**，每拍 `nil + tick` 抛错。

### 铁律四：ForeverHub 的令牌桶会被打爆
`!ForeverHub` 用 `seterrorhandler` 捕获错误，内部有令牌桶限流（每秒几个）。
本插件 OnUpdate 50Hz 只要每拍抛错，令牌瞬间耗尽，聊天框就刷：
> ForeverHub: 错误过多，捕获已暂停片刻

因此 OnUpdate / OnEvent 的**整个函数体**都包 `pcall`，异常只记到
`PB_TICK_ERR` / `PB_EVT_ERR`，绝不外泄。

### 铁律五：外部进程只读内存（2026-11-20 用户显式授权）

**授权来源**：2026-11-20 用户原话「我允许 去读」。在此之前项目实践为
「不注入 DLL / 不读进程内存」（仅 README:160 的「零注入」表述，无成文条款）。

**允许范围（API 级、可机检）**：
- ✅ **允许**：`OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, ...)`
  + `ReadProcessMemory`（含 `VirtualQueryEx` 枚举区域）
- ❌ **禁止**：`WriteProcessMemory` / `VirtualAllocEx` / `VirtualProtectEx`
  / `CreateRemoteThread` / `SetWindowsHookEx` 注入 / DLL 注入 / 任何 API hook
- ❌ 禁止修改游戏代码段、数据段、反作弊相关内存
**授权例外（2026-11-25/26 用户定案，勿再当矛盾报）**：施法链 `tools/flash_tap.py`
的 `VirtualAllocEx`（shellcode 页）+ `WriteProcessMemory`（c.f 换柱/参数槽/cmd block）
为产线解锁器核心手段，经用户 2026-11-25 施法落地验收（心火 141s→524s、511+ 次
零击杀）授权保留。范围**仅限**：tap 会话模型（arm→call→disarm，窗口 ~21ms，
每次 call 后还原）、哨兵过滤不变量、靶白名单门禁。其余模块仍受本条禁止清单约束；
新增写内存路径必须先入 HANDOFF 并过白名单流程。
- ✗ **不越界读取**：只读客户端结构体中光环 / CD / 目标身份相关字段；
  不遍历与决策无关的内存区域，不读账号/凭据/聊天内容

**判定口径**：某段代码只要出现禁止清单里的任一 API 调用即为越界；
「只读一个字节」也算读取，不需再区分「是否已修改」。

**风险留档**（非「安全」，不得省略）：
- 封号主因按同类项目定案为**服务端行为模式判定**，非内存扫描；
  但本客户端句柄层**未拦截**（实测四种权限全成功，账本 #23）不等于无风险
- 客户端更新后结构体偏移/地址会变，需重新定位（维护成本归本项目）
- 用户承担全部账号风险

**回退方式**：删除本条铁律 → 恢复原约束（不读进程内存）。
实现侧对应：`tools/pbread.py`（仅
`OpenProcess(VM_READ|QUERY)` + `ReadProcessMemory` 只读链，无写/注入 API）。
（2026-11-22 勘误：原稿引用的 `pixelbridge.py PB_MEM_READ` 开关并不存在。
2026-11-29 更新：原引用的 `hp_stream.py`/`aura_reader_v8.py` 已随旧代 reader 与零消费者血量层清理。
2026-12-11 更新：aura_reader_v12 熔断退役，现役只读链 = pbread.luaenv。）

## 1. 几何

| 量 | 值 |
|---|---|
| `CW, CH, GAP` | `64, 22, 4` |
| `COLS, ROWS` | `4, 3`（2026-11-30 勘误：现役 **12 格 4×3 满排**——CAL+8 数据格之外，第 3 行还有 CDMUX/SWDCD/TGTHASH 三格（2026-11-19 Phase 3 加，见 CD_CHANNEL_SPEC.md），两侧代码 CELLS 均为 12 项，`pixelbridge.py contract` 按此校验；旧「9 格第 3 行只有 1 格」表述过时）|
| 第 i 格 | `row=(i-1)//4, col=(i-1)%4` |
| 字号 | 数据格 15pt / CAL 9pt，无 OUTLINE |

Python 截屏区：`ANCHOR_DX=24, ANCHOR_DY=24`，阵列 4 格 × 68 − 4 = 268 逻辑 px
宽、3 行 × 26 − 4 = 74 高；`ANCHOR_W=580, ANCHOR_H=200`（覆盖 scale 1.0~2.0）。

## 2. 格位表（CAL + 11 数据格 = 12 格）

| # | id | bg RGB | 类型 | 输出 |
|---|---|---|---|---|
| 1 | `CAL` | 255,0,255 | 校准 | `"0123456789"` |
| 2 | `HP` | 200,30,30 | 数值 | 整数 / `--`（玩家血量，明文透传）|
| 3 | `HPMAX` | 30,200,30 | 数值 | 整数 / `--`（明文透传）|
| 4 | `COMBAT` | 25,25,25 | 布尔 | `1/0/--` |
| 5 | `TGTEXIST` | 60,190,60 | 布尔 | `1/0/--` |
| 6 | `SKILLMASK` | 40,120,200 | 数值 | PBRotate 决策序号：1=痛 2=瘟疫 3=拥抱 4=震爆 `0`=待机 `--`=未导出；脱战扩展 5=缺心火 6=缺韧 7=缺神圣（缺即补，**2026-11-18 用户定案关闭**：AUTO_BUFF=false 时 Lua 恒导 0，Python 缺即补/盲补/keeper 全关）|
| 7 | `TGTHPMAX` | 60,60,190 | 数值 | UnitHealthMax("target") 透传 / `--` |
| 8 | `TGTHP` | 160,40,220 | 数值 | `UnitHealth("target")` 机密值 SetText 透传上屏；斩杀灭（键9）判定数据源 |
| 9 | `DOTSECS` | 190,120,30 | 数值 | `"PPLLDD"` 6 位纯数字：痛/瘟疫/拥抱各 2 位剩余秒（00-99，前导零在 int() 后由 Python zfill(6) 补回）。源 = PBRotate `_G.PBRDotSecs` dotState 回执账（`exp-GetTime`；痛无真 CD 故不走 GetSpellCooldown；脱战 oocVerify 清账→全 00）。`--` = PBRotate 未运行。取代 DoTimer 截图 OCR（2026-11-19 用户定案）。教训：试过 8 位 +11pt 小字（第 4 段灭 CD），0 被列扫描切碎成 16 个 "1"；灭 CD 真值退回本地 SWD_CD 记忆，将来若再要，单独开第 10 格（2 位 15pt）。 |
| 10 | `CDMUX` | 30,160,160 | 数值 | `"SSSCCC"` 6 位：栏位 001-120 + 剩余秒 000-998（999=机密）。源 GetActionCooldown 独立 OnUpdate 轮转（v13 冻结铁律，不碰 PBRotate），详见 CD_CHANNEL_SPEC.md |
| 11 | `SWDCD` | 150,150,30 | 数值 | 灭(1309595) 剩余秒 3 位；999=机密不可读（消费端回退本地记忆） |
| 12 | `TGTHASH` | 120,60,180 | 数值 | 目标名哈希 6 位（byte×31 mod 1e6，明文名才可算，机密名→`--`，000000=无目标）。仅日志/识别不入控制流 |

2026-11-17 用户定案退役：`CASTING/CASTLEFT`（读条保护失效，空按由 GCD 锁
兜底）、`BUFFMISS/WS/PWFDUR/IFDUR`（脱战补 buff 改走 SKILLMASK 缺位码 +
120s 定时兜底）、`TGTDOT/TGTDEAD/TGTHOSTILE/RNG*/DOTCD/PWRMAX/GCDLEFT/
FAIL*/SEQ*/PBRTGTPAIN`（死代码消费或探针遗留）。回滚 = 恢复 `CELLS` 三格
+ 本表对应行 + selftest 段（见 `git log` 中「2行x4列」前一版）。

`SKILLMASK` 编码（2026-11-12 半自动 / 2026-11-13 全自动 / 2026-11-17 扩
buff 缺位码）：PBRotate 每 0.25s 导出 `_G.PBRNextSpellID`，PixelBridge
映射成序号上屏（`PB_SKILL_MAP`）。`PBRNextSpellID==0` 且
`C_Secrets.ShouldAurasBeSecret()==false` 时，`pb_skill_index` 再按
`has_inner_fire/has_pf/has_ds`（脱战明文，0.25s 节流缓存）输出缺位码
5/6/7；机密/未知一律 `0`（不猜）。全自动走 `python pixelbridge.py auto`
（run_auto：SKILLMASK 等值匹配 → keybd_event 发键，通道选型沿用
press_macro.py v2 实证，PostMessage 对本 DX 游戏无效）；半自动走 `hint`
（只打印）。旧 `run --attack` brain 对本格的位2/4 解释与 `mbcd` 格依赖
**已废弃**，勿再用 `run --attack` 驱动本循环。PBRotate 侧配套：决策不预写
DoT 计时（施法回执才写）、换目标清计时、cooldownState 把 ≤2s 的 GCD 视为
ready（施法容限，提前按键由服务器排队）。

**CELLS fn 书写约束**：`cmd_contract` 用正则解析 Lua 的 CELLS 表，
跨不了嵌套 `{}`。fn 体内需要表/字符串常量时（如光环名兜底表），
必须提为 CELLS 之前的 `local`（例：`PB_PF_NAMES` / `PB_IF_NAMES`）。
改完跑 `python pixelbridge.py contract`。

## 3. `TGTDOT` 的双通道语义

DoT 位：`bit0=暗言术：痛`、`bit1=噬灵瘟疫`、`bit2=吸血鬼拥抱`。

插件端**只在能真正读到目标光环时**才输出数字：
- 非机密态 + `GetAuraDataByIndex` 字段可读 → 输出 `0..7` 的真实值
- 机密态（战斗）或字段不可读 → 输出 `--`（Python 得到 `None`）
- 无目标 → 输出 `0`

**为什么不能在战斗中输出事件维护值**：CLEU 的 `spellId` 也是 secret，
事件累积的位恒为 0，而 0 会被 Python 当成"目标身上什么都没有"的有效结果
→ 每 1.6 秒重按一次痛，无限循环（2026-11-11 真机实测）。

> ⚠ 痛的在位真值以 **28 格 `PBRTGTPAIN`**（v7 原生 AuraContainer 旗标，
> battle-immune；`--`=容器不可用）为准。本节 `TGTDOT` 是 AuraSlot 旧路
> （11/10 服务器更新后战斗中恒 `--`），勿把它的 `--` 当真值消费。

Python 端拿到 `None` 时改用**本地推定**：
- 按下 DoT 技能 → 置位，按 `DOT_DUR_DEFAULT=18s` 登记到期
- 到期 → 清位
- 看到 `FAILSEQ` 增长 → 回滚刚按的那个位
- `KILLSEQ` / `TGTSEQ` 增长（换目标/击杀）→ 全部清位
- 一旦插件上报了数字 → 以插件为准重同步

## 4. `FAILCODE` 编码

数据源：`SPELL_CAST_FAILED` 的 `failType`（第 13 个返回值），
按子串匹配归类（zh/en 都收）：

| code | 含义 | 触发子串 |
|---|---|---|
| 0 | 无失败 / 3 秒内无新失败 | — |
| 1 | 距离太远 | `距离` / `out of range` / `too far` |
| 2 | 法力不足 | `法力` / `mana` |
| 3 | 目标无效 | `无效` / `invalid` / `no target` |
| 4 | 不在正面 | `正面` / `front` / `behind` / `facing` |
| 5 | 冷却中 | `冷却` / `cooldown` / `not ready` |
| 6 | 移动中 | `移动` / `moving` |
| 7 | 其它失败 | — |
| 8 | 不可读（机密） | tostring 抛错 |
| 9 | 未知 | failType 为 nil |

## 5. 输出循环（用户 2026-11-11 定案）

> **遗留语义**：本节与 §6 是旧 `run --attack` brain 的规则，**已被
> `python pixelbridge.py auto` 取代**（决策在 PBRotate 侧：变更即按、
> 不变每 1.6s 重按、目标选择归人 TAB、发键=keybd_event——PostMessage
> 对本 DX 游戏已证伪）。仅 `run --attack` 仍引用本节，勿据其改 auto。

严格按优先级，首条条件成立即发，每拍最多一条技能键：

| 优先级 | 键 | 技能 | 条件 |
|---|---|---|---|
| 1 | **5** | 暗言术：痛 | 目标**没有**痛 |
| 2 | **6** | 噬灵瘟疫 | 目标**没有**噬灵瘟疫 |
| 3 | **7** | 吸血鬼拥抱 | 目标**没有**吸血鬼拥抱 |
| 4 | **8** | 心灵震爆 | 震爆**不在**冷却（brain 本地 `mb_until` 推定；MBCD 格已裁）|
| 5 | **9** | 填充 | 有痛 且 瘟疫与拥抱**都在**冷却中 |

profile 事件条件键：
`dot_absent N` / `dot_present N` / `dot_cooling N` / `mb_ready True`

## 6. 门控（技能之外）

- **GCD 门**：`GCDLEFT > 0` 时除目标切换/自动攻击外一律不发
- **技能间隔**：`SKILL_MIN_GAP=1.6s`（GCD 1.5s + 抖动余量）
- **TAB 限速**：`TARGET_RETRY_S=1.5s`
- **法力门**：`PWR < cost × 1.05` 时跳过该技能
- **距离门**：`range=spell` 要求 `RNGSPELL==1`；未知时允许 `PROBE_TTL=5s` 盲试一次
- **失败自适应**：`FAILCODE==1` → 前进 400ms；`==2` → 停技能 3s；`==3` → TAB；`==4` → 前进 200ms；`==5` → 技能冷却 +2s
- **自动攻击**：每个目标只点一次（`T` 是开关，重复按会关掉）
- **stall**：`STALL_S=8s` 持续无伤害 → 轮换技能顺序（不停机）

## 7. 验收

```
python pixelbridge.py contract     # Lua ↔ Python 格位/常量一致性
python pixelbridge.py test         # 合成图 28 格解码（CAL 单列）
python pixelbridge.py selftest     # buff 门控 + 攻击层矩阵
python pixelbridge.py replay LOG   # 历史回放 + 攻击场景
```

真机截屏必须用 `PrintWindow(PW_RENDERFULLCONTENT)`，不能用 `mss`：
MT4 / 宿主窗口会抢前台，`mss` 抓到的是别人的窗口。
