# deep-research 报告：toc 16001 私服客户端 aura 枚举失败考古（2026-11-28）

> 研究问题：BuffProbe 插件在 forever 私服客户端上 C_UnitAuras/UnitAura 双路径枚举 buff 全空（err=noAPI），实际可用的读取方式是什么？

## 核心结论（按置信度排序）

### 1.【高置信·本机实锤】不是 API 版本问题，是执行环境差异

同一条 `C_UnitAuras.GetAuraDataByIndex`，两种环境结果相反：

| 环境 | 结果 | 证据 |
|---|---|---|
| ForeverHub 手动 `/run` | ✅ 成功读到心火 1006、暗影形态 15473、神圣 14818、韧 2791 等 7 个 buff | HANDOFF.md:322 |
| 插件 OnUpdate（BuffProbe v8） | ❌ 40 个 index 全 nil，err=noAPI，seen 空 | BuffProbe.lua 落盘 SV |
| 插件 PureApiTest | ❌ `aura_count=0`、`aura_588_exists=false`、`UnitBuff("player",1)` 空 | PureApiTest.lua 落盘 |

且 HANDOFF.md:291 记录：globals 里 `C_UnitAuras` 键的 val 曾是**假 TString "GetTime"**（Secret 系统把函数/表类全局值替换成假字符串）。

**推论**：插件沙箱 env 与 ForeverHub 执行器 env 不同。插件 env 里的 `C_UnitAuras`/`UnitAura` 大概率被 Secret 层拦截成空壳/空返回（对应已有记忆「插件 env 沙箱：读穿写不穿」）。网页 API 文档解释不了这个差异——换 API 写法（UnitBuff 老签名等）在插件 env 里大概率同样拿不到数据。

### 2.【高置信·网页 wiki 交叉验证】各代 aura API 签名（供沙箱验证后选型）

来源：warcraft.wiki.gg（API_UnitAura、API_GetPlayerBuff）、wowpedia.fandom.com。

- **C_UnitAuras.GetAuraDataByIndex(unit, index[, filter])**：10.2.5 引入，返回 AuraData table 或 nil；字段 name/duration/expirationTime。toc 16001 客户端自带该函数（PBAPI 枚举到 `C_UnitAuras` 表含此成员），ForeverHub /run 也验证可用。
- **UnitAura/UnitBuff 多返回值**：retail 签名 `name, icon, count, dispelType, duration, expirationTime, ...`——duration 第 5 位、expirationTime 第 6 位；UnitBuff ≡ UnitAura(unit, index, "HELPFUL")。10.2.5 弃用、11.0.2 移除。3.3.5 旧签名多一个 rank（第 2 位），duration/expirationTime 顺延到第 6/7 位。
- **GetPlayerBuff 系（1.x~3.0.2）**：`buffIndex, untilCancelled = GetPlayerBuff(buffId, filter)`，buffId 1..16，0=无；剩余时间走 `GetPlayerBuffTimeLeft(buffIndex)`。4.0.1 移除，toc 16001 现代客户端不应存在。
- **UnitAuraSlots/UnitAuraBySlot**（8.2.5~10.2.5）：slot 式枚举备胎，UnitAura 异常时的 feature-detect 支撑。

### 3.【中置信·推断】务实的修复路径

网页检索（5 角度）+ 15 源抓取中 13 个源失效，但 2 篇 wiki 全文与本机三份落盘证据互相印证。给出降级顺序：

1. **首选：不走插件**——已有 aura_reader 内存读真值（10Hz，回退版 keeper 验收通过），BuffProbe/`;` reload 通道整个放弃。本次事故正是它引入的。
2. 若仍要游戏内读真值：在**ForeverHub /run 执行器**里跑扫描循环，把结果经 PB 通道（PBAPI/PBChan 已有先例）导出——因为 /run env 已证明能读 aura，插件 env 不能。
3. 仅在需要插件兼容时才做 feature-detect 链：`C_UnitAuras.GetAuraDataByIndex` → UnitAura(table 检测) → UnitAuraSlots → GetPlayerBuff——但在本客户端插件 env 里，这条链大概率全空（PureApiTest 已实测后两条为空）。

## 本次事故教训（写进 keeper 的门槛条件）

任何外部状态通道接入 keeper 前，必须先校验「健康标志」：BuffProbe 的 `err` 字段非空时整条通道按 None 处理（数据不可信），绝不把 0 当真空。快照 `fire=spirit=fort=0` + `err=noAPI` 的组合本应直接判废。

## 引用来源

- warcraft.wiki.gg/wiki/API_UnitAura（多返回值签名、10.2.5/11.0.2 移除节点）
- warcraft.wiki.gg/wiki/API_GetPlayerBuff（1.x~3.0.2 老 API 全签名）
- warcraft.wiki.gg/wiki/API_UnitAuraBySlot（slot 枚举备胎）
- wowpedia.fandom.com/wiki/API_GetPlayerBuff、API_UnitBuff（3.3.5 视角交叉）
- 本机：PureApiTest.lua / PBAPI.lua（SavedVariables 落盘实测）、HANDOFF.md:291/322、BuffProbe.lua SV
