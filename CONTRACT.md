# PixelBridge v2 契约（攻击层）

> **Lua 插件端** 与 **Python 解码端** 的唯一事实来源。
> 改格位/颜色/编码必须同时改本文件 + 两侧代码，并跑 `python pixelbridge.py contract`。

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

## 1. 几何

| 量 | 值 |
|---|---|
| `CW, CH, GAP` | `64, 22, 4` |
| `COLS, ROWS` | `5, 5` |
| host 尺寸 | `344 × 134` |
| host 锚点 | `TOPLEFT, UIParent, TOPLEFT, 16, -16` |
| 第 i 格 | `row=(i-1)//5, col=(i-1)%5` |
| 字号 | 数据格 15pt / CAL 9pt，无 OUTLINE |

Python 截屏区：`ANCHOR_DX=24, ANCHOR_DY=24, ANCHOR_W=760, ANCHOR_H=320`。

## 2. 格位表（25 格）

| # | id | bg RGB | 类型 | 输出 |
|---|---|---|---|---|
| 1 | `CAL` | 255,0,255 | 校准 | `"0123456789"` |
| 2 | `HP` | 200,30,30 | 数值 | 整数 / `--`（玩家血量，**明文**）|
| 3 | `HPMAX` | 30,200,30 | 数值 | 整数 / `--`（明文）|
| 4 | `COMBAT` | 25,25,25 | 布尔 | `1/0/--` |
| 5 | `CASTING` | 90,0,90 | 布尔 | `1/0/--` |
| 6 | `CASTLEFT` | 120,20,60 | 数值 | 整数秒 / `--` |
| 7 | `BUFFMISS` | 0,160,160 | 数值 | `0..15` / `--` |
| 8 | `WS` | 200,120,0 | 布尔 | `1/0/--` |
| 9 | `PWFDUR` | 180,90,0 | 数值 | 整数秒 / `0` / `--` |
| 10 | `IFDUR` | 90,180,0 | 数值 | 整数秒 / `0` / `--` |
| 11 | `TGTEXIST` | 60,190,60 | 布尔 | `1/0/--` |
| 12 | `TGTDOT` | 190,60,60 | 数值 | `0..7` / `0` / `--`（见 §3）|
| 13 | `TGTHPMAX` | 60,60,190 | 数值 | 目标等级 / `--`（`UnitLevel`，**明文**）|
| 14 | `TGTDEAD` | 40,40,80 | 布尔 | `1/0/--` |
| 15 | `TGTHOSTILE` | 190,120,60 | 布尔 | `1/0/--`（`UnitCanAttack`，**明文**）|
| 16 | `RNGMELEE` | 90,90,90 | 布尔 | `1/0/--` |
| 17 | `RNGSPELL` | 120,60,120 | 布尔 | `1/0/--` |
| 18 | `MBCD` | 40,120,200 | 数值 | 震爆剩余冷却整秒 |
| 19 | `PWRMAX` | 40,200,120 | 数值 | 整数 / `--`（**明文**）|
| 20 | `GCDLEFT` | 200,200,40 | 数值 | `0..3` |
| 21 | `FAILCODE` | 220,80,80 | 数值 | `0..9`（见 §4）|
| 22 | `FAILSEQ` | 80,220,80 | 数值 | 单调递增 |
| 23 | `DMGSEQ` | 80,80,220 | 数值 | 单调递增 |
| 24 | `KILLSEQ` | 220,220,80 | 数值 | 单调递增 |
| 25 | `TGTSEQ` | 220,80,220 | 数值 | 单调递增 |

布尔格：`COMBAT, CASTING, WS, TGTEXIST, TGTDEAD, TGTHOSTILE, RNGMELEE, RNGSPELL`

## 3. `TGTDOT` 的双通道语义

DoT 位：`bit0=暗言术：痛`、`bit1=噬灵瘟疫`、`bit2=吸血鬼拥抱`。

插件端**只在能真正读到目标光环时**才输出数字：
- 非机密态 + `GetAuraDataByIndex` 字段可读 → 输出 `0..7` 的真实值
- 机密态（战斗）或字段不可读 → 输出 `--`（Python 得到 `None`）
- 无目标 → 输出 `0`

**为什么不能在战斗中输出事件维护值**：CLEU 的 `spellId` 也是 secret，
事件累积的位恒为 0，而 0 会被 Python 当成"目标身上什么都没有"的有效结果
→ 每 1.6 秒重按一次痛，无限循环（2026-11-11 真机实测）。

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

严格按优先级，首条条件成立即发，每拍最多一条技能键：

| 优先级 | 键 | 技能 | 条件 |
|---|---|---|---|
| 1 | **5** | 暗言术：痛 | 目标**没有**痛 |
| 2 | **6** | 噬灵瘟疫 | 目标**没有**噬灵瘟疫 |
| 3 | **7** | 吸血鬼拥抱 | 目标**没有**吸血鬼拥抱 |
| 4 | **8** | 心灵震爆 | 震爆**不在**冷却（`MBCD == 0`）|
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
python pixelbridge.py test         # 合成图 24 格解码（CAL 单列）
python pixelbridge.py selftest     # buff 门控 + 攻击层矩阵
python pixelbridge.py replay LOG   # 历史回放 + 攻击场景
```

真机截屏必须用 `PrintWindow(PW_RENDERFULLCONTENT)`，不能用 `mss`：
MT4 / 宿主窗口会抢前台，`mss` 抓到的是别人的窗口。
