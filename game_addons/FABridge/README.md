# FABridge

ForeverAuras（游戏内光环状态）→ Lua 全局 → pbread 内存直读 → 外部产线。

## 架构定位（用户定案 2026-12-14「两个打通」）

```
ForeverAuras（眼睛：游戏内 aura 状态判断）
        ↓  FABridge（本插件：纯读+导出）
   _G.FADOTSECS / _G.FAMBCD / _G.FALINK / _G.FASTAT
        ↓  tools/pbread.py 内存直读（无需注册，全表走查）
cd_channel / auto_rotator / dot_autopress（外部产线）
```

- PBRotate（脑子）与 dot_autopress（手）不动；FABridge 先做并排导出
  对照（FADOTSECS vs PBRDotSecs），实证 FA 值战斗中可读性后再做决策
  旁证负校正（层次 2）。
- 本服 Secret API 战斗中大量机密值：所有读值走 isSecret/Ask 配方
  （PBRotate 同款）；机密时导出 "SS" 标记位，绝不冒充 0。

## 导出通道（pbread.read_string / read_number）

| 全局名 | 类型 | 含义 |
|---|---|---|
| FAVER | string | 桥版本探针（fa-bridge-4） |
| FALINK | string | `on:<aura数>`；存在=FABridge 已加载且 FA 在 |
| FADOTSECS | string | "PPLLDD" 痛/瘟疫/拥抱（见段语义） |
| FAMBCD | string | "MM" 心爆 CD（见段语义） |
| FASTAT | string | 诊断：scan/hit/sec 计数 |
| FASTAT2 | string | 诊断：S=show 计数，P/L/D/M=各家族映射 aura 数 |
| FADIAG | string | 诊断：map=映射总数 |
| FABEAT | number | GetTime() 心跳（判断桥循环活着） |

## 段语义（fa-bridge-4 定案）

- `00` = 不在位 / CD 就绪；`01..99` = 剩余秒（99 封顶）；
  `TT` = 在位但无计时；`SS` = 机密。
- **痛/瘟疫/拥抱（secretAura）**：暗牧包为 `showAlways`+native 容器绘制，
  `state.show` 与目标/光环在位无关（2026-12-14 实测 FA=TTTTTT 恒真）；
  计时明文在 native 层，**Lua 侧不可得**（私服反外挂设计）。战斗中值以实测为准。
- **心爆（spell/Cooldown Progress trigger）**：state 带 expirationTime/duration，
  脱战 CD 就绪=00；战斗中明文性待实弹验证（可能 SS）。

## fa-bridge-2→3 变更根因（2026-12-14 实测）

- secretAura 的 state 只有 show/changed/progressType/value/total/name/icon/unit，
  **无 spellId/expirationTime/duration**（fa-bridge-2 诊断：47 aura、17 show、P=0）；
  「state.spellId 匹配」路线是死路，改为 `WeakAuras.GetData` 配置硬映射
  （secretAura→auraRankSpellIDs/auraspellids；spell→spellName）。
- 暗牧包技能触发器全表：DoT/自身 buff=secretAura（native）；
  心爆/灭/CD 组=标准 spell trigger；施法条/血条=unit trigger。

## fa-bridge-3→4 变更（2026-12-14，战斗期防护三修）

- `st.show` 裸比较 `== true`：战斗中 show 一旦变机密值会直接抛错 → 外层
  `pcall(scanOnce)` 吞整拍 → 导出冻结失明（恰在最需要战斗数据时瞎掉）。
  改为 pcall 读值 + isSecret 先验；机密导出 SS，绝不冒充。
- `secretN` 计数器从未自增（FASTAT `sec=` 恒 0）；机密路径已补计数。
- `seg()` 的 SS 判据 `sflag and not shown` 是死代码（两者同时置位），
  机密会被错标成 TT；改为 SS 优先于 TT。

## fa-bridge-6→7 变更（2026-12-16，secret boolean 真值测试雷修复）

- 根因：本客户端 IsShown/region.visible 返回值可为 secret boolean；
  FAPROBE 指纹段 392/378 两处裸真值测试被拒（FAERR 392 每 tick 死亡，
  FASTAT hit=0 从未命中）。
- 修法（自家 isSecret 先验配方）：392 secret 标 's'，明文才测真值；
  378 pcall 取 it.visible + isSecret → 's'/'v'/'h' 降级。
- 语义变化：指纹 c 段与 i() 段可能出现新字符 's'（=secret，保密不可测）。
- 生效：/reload 后 FAVER=fa-bridge-7 + FAERR 应清零（handler 存活）。

## 铁律
- 纯读 + 导出：绝不施法、绝不改宏、绝不写 SavedVariables。
- aura 枚举用公开 API `ForeverAurasAPI:GetAuras()`；states 走
  `WeakAuras.GetTriggerStateForTrigger(id, n)`，不碰 Private.regions。
- 包未导入时 aura 数=0，导出全 00（合法：FA 判断 DoT 不在位）；包导入
  后自动出数，无需重载本插件。

## fa-bridge-4→5 变更（2026-12-14，secretAura 真值定向侦查探针）

新增三导出（fa_watch.py 同款 pbread 全表走查，无需注册）：
- `FAPROBE` 每映射 aura 段 `<fam>!l<rem>:<exp>:<dur>!i<n>(vh..)!c<n>:<bits>`：
  `l`=region.listSignature 尾三段 remaining/expirationTime/duration（spell list
  推来的计时若存在必为明文——SetAuraSpellList 有 tonumber 过滤，机密值存不进）；
  `i`=native.instances 数+显隐；`c`=首 instance AuraContainer 子帧数+IsShown 位
  （native 填充 DoT 时子帧状态可能变化 → 在位信号候选）。
- `FATRG` 每映射 aura trigger1 state 全字段 `名=值/类型`（机密→S）；
  心爆（fam4）附 `do=rem/end/tot`＝durationObject:GetRemainingDuration/
  GetEndTime/GetTotalDuration（CDM 原生对象，源码注释称战斗中可读 →
  FAMBCD 战斗明文性候选；脱战 spell trigger 的 expirationTime 本就明文）。
- `FALIST` hooksecurefunc(WeakAuras,"SetAuraSpellList") 环形捕获（后到 8 条）
  `key=rem:exp:dur:idsN`：DoT 家族 list 若在运行中被推计时会在此现形。
  纯观察不改行为。

源码考古定论（FA 1.4.60）：SetAuraSpellList 全插件仅 CDMGroupAuras.Publish
调用（Group Auras 目录，不带计时）；list 计时是武器附魔式「aura 自己读到的
明文」专用通道；DoT 家族 list=静态目录（spellIDs/name/icon）→ 计时不经此路。
最终定论待战斗实弹：打一场看 FAPROBE l 段/FALIST/FATRG do 段战斗表现。

## fa-bridge-5 定案（2026-12-14，源码级+60 aura 实测）

### ① TT 语义修正（fa-bridge-4 前提①落空）
- SecretAuraTrigger.lua:146-171/183-187：`IsActive = IsOptionsOpen() or
  Drawable(data) or not UnitMissing(trigger)`；`SetState` 只写
  show/changed/progressType/value/total 常量。**st.show 是纯 Lua 布尔，
  语义=「显示激活/unit 在」，与 DoT 在位无关，也不会变机密值**
  （fa-bridge-4 的战斗期 SS 前提落空；isSecret 防护保留作纵深，不再期待 SS）。
- 段语义改：TT=显示激活/unit 在；00=显示未激活。**TT/00 不是在位信号**，
  勿把 show 的 TT/00 翻转当 DoT 在位追（脱战 00TT00 vs 历史 TTTTTT 差异
  只是目标选择/状态表移除的机械现象）。

### ② fam1-3 与 spell CD 触发器分家（FASPCD）
- 实测（FAMAP 普查 + FATRG）：噬灵瘟疫(19279) spell CD 触发器
  show=b1/isReady=b1/do=0/0/0——它命中 DoT 家族 spellId，旧逻辑会把
  「CD 就绪」冒充成 DoT「在位」（战斗中无 CD 时恒 TT → 假阳性）。
- 修法：mapAura 返回 (fam, isSpellCD)；spell 命中家族 1-3 → `cdFamOf`
  单独导出 **FASPCD**（`fam=剩余秒!rS`，!rS=isReady 与 isReady_secret 同真，
  背离观察口）；主段 famOf 只留 secretAura DoT 显示 + fam4(心爆) CD。
- 修后脱战：FA=000000（主段干净）、spcd=2=00!rS、map=5。

### ③ 两条明文线索定论
- **Display.spellLists[key] 计时**：源码级——全插件仅 CDMGroupAuras.Publish
  调 SetAuraSpellList（Group Auras 目录，不带计时字段；list 计时是武器附魔式
  「aura 自己读到的明文」专用通道）；实测——新包 60 aura 无任何触发器引用
  secretSpellList（FAMAP 无 @key），FALIST hook 自 /reload 起零推送，
  `WeakAuras.GetRegion` 对 DoT sa 显示返回 nil（rtnil，脱战 region 未加载）
  → listSignature 通道当前不可达。战斗实弹若 sa region 加载可复测。
- **CDM 子系统（cdmGCDOnly/cdmNativePaused/durationObject）**：属 spell/CDM
  触发器（施法 CD 通道，非 DoT 在位）；实测 durationObject 三个方法
  （GetRemainingDuration/GetEndTime/GetTotalDuration）脱战可读明文（0/0/0）
  → **FAMBCD 战斗明文性候选**，待实弹（对照 spell trigger 的 expirationTime
  是否被加密）。

### ④ 在位/计时真值的候选通道（收敛后）
1. FATRG do=（durationObject，战斗实弹定明文性）——心爆 CD 首选；
2. FAPROBE l=（listSignature 尾段）——若战斗中 sa region 加载可复测；
3. sa 触发器战斗中 state 是否出现计时字段（FATRG t1-t4 实弹）；
4. fa_pix.py 像素通道（视觉兜底，与上面独立）。

### 探针字段（fa-bridge-5）
- FAMAP 全 aura 触发器类型普查（fam:type@listkey，. =未映射，sa/sp/cv/un…）
- FATRG 映射 aura 全触发器 state 显式字段转储（机密=S）+ do=rem/end/tot
- FAPROBE region 结构（l=listSignature 尾三段；rtnil=region nil；n0=无 native）
- FALIST SetAuraSpellList 环形捕获（后到 8 条，纯观察）
- FASPCD DoT 家族施法 CD（见②）；FAERR 探针错误口（ok=无错）
