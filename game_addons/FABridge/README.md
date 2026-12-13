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

## 铁律
- 纯读 + 导出：绝不施法、绝不改宏、绝不写 SavedVariables。
- aura 枚举用公开 API `ForeverAurasAPI:GetAuras()`；states 走
  `WeakAuras.GetTriggerStateForTrigger(id, n)`，不碰 Private.regions。
- 包未导入时 aura 数=0，导出全 00（合法：FA 判断 DoT 不在位）；包导入
  后自动出数，无需重载本插件。
