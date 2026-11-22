# 机密（Secret）机制权威规格

> 依据：暴雪官方生成的 `Blizzard_APIDocumentationGenerated`
> 来源：`Gethe/wow-ui-source @ live`
> 本文档不是推测，是官方注解的结构化整理。

## 一、机制总览

- 准入谓词（Predicates）：**34** 条
- 可机密化方面（SecretAspect）：**30** 个位标志
- 返回机密值的函数：**15** 个
- 允许机密参数的函数：**422** 个
- 受保护函数：**16** 个

## 二、触发条件（什么时候数据会变机密）

以下几类谓词的失败模式是 `None`，表示**不报错，只是返回值变成机密**：

### `SecretWhenInCombat`

    Guarded APIs and events produce secret values when combat addon restrictions are in effect.

### `SecretWhenAurasRestricted`

    Guarded APIs and events produce secret values when combat, encounter, challenge mode, or PvP match addon restrictions are in effect.

### `SecretWhenCooldownsRestricted`

    Guarded APIs and events produce secret values when combat, encounter, challenge mode, or PvP match addon restrictions are in effect.
    Individual spells may be flagged as never or always secret, which takes priority over restrictions.

### `SecretWhenUnitAuraRestricted`

    Guarded APIs and events produce secret values when combat, encounter, challenge mode, or PvP match addon restrictions are in effect.
    Individual spells may be flagged as never or always secret, which takes priority over restrictions.

### `SecretWhenUnitHealthMaxRestricted`

    Guarded APIs and events produce secret values when the unit isn't player-controlled.

### `SecretWhenUnitIdentityRestricted`

    Guarded APIs and events produce secret values when the unit isn't player-controlled or in the party/raid.
    For compound tokens (eg.
    'boss1target'), results are secret if any unit in the chain fails this.

### `SecretWhenUnitPowerRestricted`

    Guarded APIs and events produce secret values for power types not explicitly flagged as being never secret, unless the subject unit does not have a power of this type.

### `SecretWhenUnitPowerMaxRestricted`

    Guarded APIs and events produce secret values when the unit isn't player-controlled.
    Individual power types may be flagged as never or always secret, which takes priority.

### `SecretWhenUnitSpellCastRestricted`

    Guarded APIs and events produce secret values if the unit being queried for cast information is not the player or their pet.
    Individual spells may be flagged as never or always secret, which takes priority.

### `SecretWhenUnitComparisonRestricted`

    Guarded APIs and events produce secret values based upon supplied unit tokens.
    Comparisons involving compound unit tokens (eg.
    'boss1target') are always secret.
    This restriction only applies when the player is on an addon-restricted map.

### `SecretWhenUnitNameIdentityRestricted`

    Guarded APIs and events produce secret values under regular unit identity secrecy rules, except in PvP when the queried unit is a player.

### `SecretWhenUnitPossessionRestricted`

    Guarded APIs and events produce secret values based on aura secrecy, except for unit tokens under the player's direct control.

### `SecretWhenTotemSlotSecret`

    Guarded APIs and events produce secret values when combat, encounter, challenge mode, or PvP match addon restrictions are in effect.
    Individual totem spell auras may be flagged as never or always secret, which takes priority over restrictions.

### `SecretOnRestrictedMaps`

    Guarded APIs and events produce secret values when the player is on an addon-restricted map such as a dungeon or raid.

### `SecretInActivePvPMatch`

    Guarded APIs and events produce secret values when PvP match addon restrictions are in effect.

### `SecretInChatMessagingLockdown`

    Guarded APIs and events produce secret values when encounter, challenge mode, or PvP match addon restrictions are in effect, and when the player is on a communication-restricted map such as a dungeon or raid.

### `SecretWhenAnchoringSecret`

    Guarded APIs and events produce secret values when an object has secret anchoring information.

### `SecretWhenLossOfControlInfoRestricted`

    Guarded APIs and events produce secret values if the subject unit is not the active player, unless they are an active spectator or commentator of a PvP match.

### `SecretWhenEncounterEvent`


## 三、守卫条件（不满足时 API 的行为）

失败模式决定你看到的是「报错」还是「静默返回空」：

| 谓词 | 失败模式 | 后果 |
|---|---|---|
| `RequiresComparableUnitTokens` | ReturnNothing | 静默返回空值（不报错） |
| `RequiresDeclassifiedUnitIdentity` | ReturnWithError | 返回并报错 |
| `RequiresFontStringTextAccess` | ReturnNothing | 静默返回空值（不报错） |
| `RequiresNonSecretAura` | None | None |
| `RequiresScriptObjectAlphaAccess` | ReturnWithError | 返回并报错 |
| `RequiresScriptObjectDesaturationAccess` | ReturnWithError | 返回并报错 |
| `RequiresStatusBarDesaturationAccess` | ReturnWithError | 返回并报错 |
| `RequiresUnitAuraAccess` | Error | 抛错 |
| `RequiresUnitIdentityAccess` | ReturnWithError | 返回并报错 |
| `RequiresValidSpellIdentifier` | ReturnNothing | 静默返回空值（不报错） |
| `RequiresValidTimelineEvent` | ReturnNothing | 静默返回空值（不报错） |
| `RequiresValidUnitAuraInstance` | ReturnNothing | 静默返回空值（不报错） |
| `SecretInActivePvPMatch` | None | None |
| `SecretInChatMessagingLockdown` | None | None |
| `SecretOnRestrictedMaps` | None | None |
| `SecretWhenAnchoringSecret` | None | None |
| `SecretWhenAurasRestricted` | None | None |
| `SecretWhenCooldownsRestricted` | None | None |
| `SecretWhenEncounterEvent` | None | None |
| `SecretWhenInCombat` | None | None |
| `SecretWhenLossOfControlInfoRestricted` | None | None |
| `SecretWhenTotemSlotSecret` | None | None |
| `SecretWhenUnitAuraRestricted` | None | None |
| `SecretWhenUnitComparisonRestricted` | None | None |
| `SecretWhenUnitHealthMaxRestricted` | None | None |
| `SecretWhenUnitIdentityRestricted` | None | None |
| `SecretWhenUnitNameIdentityRestricted` | None | None |
| `SecretWhenUnitPossessionRestricted` | None | None |
| `SecretWhenUnitPowerMaxRestricted` | None | None |
| `SecretWhenUnitPowerRestricted` | None | None |
| `SecretWhenUnitSpellCastRestricted` | None | None |
| `SecretWhenUnitStatsRestricted` | None | None |
| `SecretWhenUnitThreatStateRestricted` | None | None |
| `SecretWhenUnitThreatValuesRestricted` | None | None |

### 关键结论

- `RequiresUnitAuraAccess` 的失败模式是 **Error** —— 这就是读目标光环会抛错的原因。
- `RequiresNonSecretAura` / `RequiresUnitIdentityAccess` 的失败模式是 **ReturnNothing/ReturnWithError** —— 表现是返回 nil 而不是崩溃。
- `RequiresComparableUnitTokens`：**任一方是 `player` 或 `target` 的比较是允许的**，但 `nameplate3` 与 `boss1` 之间不允许。

## 四、SecretAspect —— 可被机密化的 30 个方面

位标志枚举，用于标记一个对象的哪个方面被机密化：

| 名称 | 值 |
|---|---|
| `ObjectDebug` | 1 |
| `ObjectName` | 1 |
| `ObjectType` | 1 |
| `ObjectSecrets` | 1 |
| `ObjectSecurity` | 1 |
| `Attributes` | 1 |
| `Hierarchy` | 1 |
| `ID` | 2 |
| `Toplevel` | 4 |
| `Text` | 8 |
| `SecureText` | 16 |
| `Shown` | 32 |
| `Scale` | 64 |
| `Alpha` | 128 |
| `FrameLevel` | 256 |
| `ScrollRange` | 512 |
| `Cursor` | 1024 |
| `VertexColor` | 2048 |
| `Desaturation` | 4096 |
| `TexCoords` | 8192 |
| `BarValue` | 16384 |
| `Cooldown` | 32768 |
| `Rotation` | 65536 |
| `MinimumWidth` | 131072 |
| `Padding` | 262144 |
| `CooldownStyle` | 524288 |
| `TooltipTexture` | 1048576 |
| `ButtonState` | 2097152 |
| `ScrollOffset` | 4194304 |
| `RadialProgress` | 8388608 |

## 五、返回机密值的函数（读不到，或读到也是机密）

| 函数 | 返回 |
|---|---|
| `ClosestGameObjectPosition` | xPos:number, yPos:number, distance:number |
| `ClosestUnitPosition` | xPos:number, yPos:number, distance:number |
| `PlayerIsSpellTarget` | result:bool |
| `UnitCastingDuration` | duration:LuaDurationObject |
| `UnitGetIncomingHeals` | result:number |
| `UnitGetTotalAbsorbs` | result:number |
| `UnitGetTotalHealAbsorbs` | result:number |
| `UnitHealth` | result:number |
| `UnitHealthMissing` | result:number |
| `UnitHealthPercent` | result:LuaCurveEvaluatedResult |
| `UnitInRange` | inRange:bool, checkedRange:bool |
| `UnitPercentHealthFromGUID` | percentHealth:number |
| `UnitPowerBarTimerInfo` | duration:number, expiration:number, barID:number, auraID:number |
| `UnitSpellTargetClass` | classFilename:cstring |
| `UnitSpellTargetName` | targetName:cstring |

## 六、受保护函数（调用会被拦截）

| 函数 | 参数 |
|---|---|
| `C_CombatLog.ApplyFilterSettings` | filterSettings:LuaValueVariant |
| `C_CombatLogSecure.AddEventFilter` |  |
| `C_CombatLogSecure.ClearEventFilters` |  |
| `C_CombatLogSecure.CreateCombatLogMessage` | message:string, colorR:number, colorG:number, colorB:number, order:CombatLogMessageOrder |
| `C_CombatLogSecure.GetCurrentEntryInfo` |  |
| `C_CombatLogSecure.GetCurrentEventInfo` |  |
| `C_CombatLogSecure.GetEntryCount` | ignoreFilter:bool |
| `C_CombatLogSecure.SeekToNewestEntry` | ignoreFilter:bool |
| `C_CombatLogSecure.SeekToPreviousEntry` | ignoreFilter:bool |
| `C_CombatLogSecure.ShouldShowCurrentEntry` |  |
| `C_Spell.CancelSpellByID` | spellID:number |
| `C_UnitAuras.AddAuraSound` | trigger:UnitAuraSoundTrigger, sound:UnitAuraSoundInfo |
| `C_UnitAuras.CancelAuraByInstanceID` | unit:UnitTokenRestrictedForAddOns, auraInstanceID:number |
| `C_UnitAuras.SetGroupBuffVisualAlerts` | visualAlerts:table |
| `C_UnitAuras.SetHiddenGroupBuffs` | spellIDs:table |
| `ReportPlayerIsPVPAFK` | unit:UnitToken |

## 七、对实践的指导

1. **污染（taint）是核心**。`SecretArguments = AllowedWhenUntainted` 出现 422 次，说明未污染的调用方可以传递机密值。一旦被污染，任何涉及机密值的运算都会抛错。
2. **不要对机密值做运算**。比较、拼接、算术都会触发错误。只能原样传递，或用 `C_Secrets` 系列先查询是否机密。
3. **`player` 和 `target` 是特权单位**。涉及这两个单位令牌的比较被明确允许，这是唯一可用的比较通道。
4. **个别法术可被单独标记**。文档明确："Individual spells may be flagged as never or always secret, which takes priority over restrictions." —— 意味着某些法术的光环/冷却**永远可读**，值得逐法术排查。

---

机器可校验：`python archive/probes/verify_api.py`（12 项断言；2026-11-23 修正路径）