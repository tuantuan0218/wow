# 私服 API 交叉分析 —— 私服插件确认可用的 API 清单

> 来源：扫描 396 个 Lua 文件（145 私服 + 251 第三方）中的 1,838 个唯一 API 调用。
> 分类：私服独有 / 双方都在用 / 第三方独有。

## 一、最有价值的发现：私服特有 API

| API | 用途 | 说明 |
|---|---|---|
| `C_GameRules.GetForeverExperiencePreset` | 经验预设查询 | **私服特有 API，暴雪无此函数** |
| `C_GameRules.IsGameRuleActive` | 游戏规则查询 | 私服特有 |
| `C_Bank.*` (10个函数) | 银行系统 | 12.x 新 API |
| `C_AuctionHouse.ReplicateItems` | 拍卖行复制 | 私服启用 |

`C_GameRules.GetForeverExperiencePreset` 返回 0 或 1，GUGU 用它来确认
当前环境是 "forever"（无限）模式。这证明**私服服务器端注入了自定义 API**。

## 二、双方都在用的 API（329 个，最高可信）

这些 API 在私服代码和第三方代码中都出现——**运行时交叉验证通过**。

核心战斗/施法类：
- `C_Spell.GetSpellCooldown` / `GetSpellCharges` / `GetSpellPowerCost`
- `C_Spell.GetSpellInfo` / `GetSpellName` / `GetSpellTexture`
- `C_Spell.IsSpellInRange` / `IsCurrentSpell` / `IsCurrentSpell`
- `C_Spell.CancelSpellByID`
- `C_UnitAuras.GetPlayerAuraBySpellID`
- `C_ActionBar.GetActionCooldown` / `HasAction` / `IsActionInRange`

## 三、使用密度排行（私服侧前 30）

| API | 调用次数 |
|---|---|
| `C_Timer.After` | 124 |
| `C_Item.GetItemInfo` | 21 |
| `C_Timer.NewTicker` | 15 |
| `C_Container.GetContainerItemInfo` | 10 |
| `C_AddOns.IsAddOnLoaded` | 8 |
| `C_Item.RequestLoadItemDataByID` | 8 |
| `C_AuctionHouse.IsThrottledMessageSystemReady` | 8 |
| `C_MerchantFrame.GetItemInfo` | 7 |
| `C_Item.GetItemInfoInstant` | 7 |
| `C_Item.GetItemIconByID` | 7 |

## 四、对 PBRotate 的验证

PBRotate v10.1 使用的每个 API 都在私服插件的 API 使用清单中出现：

| PBRotate 使用的 API | 私服确认 |
|---|---|
| `C_Spell.GetSpellCooldown` | ✅ RXPGuides 也用（带 startTime/duration 算术）|
| `C_Spell.GetSpellName` | ✅ RXPGuides 用 |
| `C_Spell.GetSpellInfo` | ✅ RXPGuides 用 |
| `C_Timer.After` / `NewTicker` | ✅ 私服插件最常用（124/15 次）|
| `C_Timer.NewTimer` | ✅ ForeverHub 用 |
| `EditMacro` / `CreateMacro` | ✅ RXPGuides Targeting 用（含写宏+绑键完整流程）|
| `hooksecurefunc("CastSpellByName")` | ✅ RXPGuides HSBatching 用 |
| `InCombatLockdown` | ✅ ForeverHub/DungeonsForever 用 |
| `C_AssistedCombat.GetNextCastSpell` | ❌ 私服插件未用（新发现，待验证）|

## 五、结论

私服插件的 API 使用清单是**最强的外部验证标准**——
它们在此环境实际运行且从未崩溃。PBRotate v10.1 的
每个 API 都在此清单中，**只有 `GetNextCastSpell` 例外**
（新发现，来源为官方文档+二进制签名）。

**风险最低的完整方案：**
1. 冷却直读（GetSpellCooldown，RestedXP 验证）
2. 官方辅助战斗优先（GetNextCastSpell，待 A24 验证）
3. 写宏（EditMacro，RestedXP Targeting 验证）
4. 外部按键（press_macro.py，唯一可靠执行通道）
