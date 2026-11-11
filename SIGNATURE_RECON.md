# 签名级对账：官方文档 vs 二进制 Usage

> 两个独立来源：① 官方 APIDocumentation（live 分支）
> ② Wow.exe 内嵌 Usage 错误消息（本 build）

## 总体

| 类别 | 数量 |
|---|---|
| full_match | 318 |
| argc_diff | 103 |
| only_official | 57 |
| args_match_ret_diff | 1 |
| 合计 | 479 |

## 各类别明细（每类最多 15 条）

### only_official

- `C_AssistedCombat.GetActionSpell` 参数: -（Usage 无此函数）
- `C_AssistedCombat.GetRotationSpells` 参数: -（Usage 无此函数）
- `C_AssistedCombat.IsAvailable` 参数: -（Usage 无此函数）
- `C_CombatLog.AreFilteredEventsEnabled` 参数: -（Usage 无此函数）
- `C_CombatLog.ClearEntries` 参数: -（Usage 无此函数）
- `C_CombatLog.GetEntryRetentionTime` 参数: -（Usage 无此函数）
- `C_CombatLog.GetMessageLimit` 参数: -（Usage 无此函数）
- `C_CombatLog.IsCombatLogRestricted` 参数: -（Usage 无此函数）
- `C_CombatLog.RefilterEntries` 参数: -（Usage 无此函数）
- `C_CombatLogSecure.AddEventFilter` 参数: -（Usage 无此函数）
- `C_CombatLogSecure.ClearEventFilters` 参数: -（Usage 无此函数）
- `C_CombatLogSecure.GetCurrentEntryInfo` 参数: -（Usage 无此函数）
- `C_CombatLogSecure.GetCurrentEventInfo` 参数: -（Usage 无此函数）
- `C_CombatLogSecure.ShouldShowCurrentEntry` 参数: -（Usage 无此函数）
- `C_CooldownViewer.GetGroupBuffItems` 参数: -（Usage 无此函数）

### full_match

- `C_AssistedCombat.GetNextCastSpell`
  - 官方参数: checkForVisibleButton
  - Usage参数: checkForVisibleButton
  - Usage返回: spellID
- `C_AuraContainerUtil.ProcessAuraTooltipBackdropOptions`
  - 官方参数: options
  - Usage参数: options
  - Usage返回: result
- `C_AuraContainerUtil.ProcessAuraTooltipNineSliceOptions`
  - 官方参数: options
  - Usage参数: options
  - Usage返回: result
- `C_AuraContainerUtil.ProcessAuraTooltipTextureSliceOptions`
  - 官方参数: options
  - Usage参数: options
  - Usage返回: result
- `C_AuraContainerUtil.ProcessCustomAuraButtonApplicationBarOptions`
  - 官方参数: options
  - Usage参数: options
  - Usage返回: result
- `C_AuraContainerUtil.ProcessCustomAuraButtonApplicationCountOptions`
  - 官方参数: options
  - Usage参数: options
  - Usage返回: result
- `C_AuraContainerUtil.ProcessCustomAuraButtonCasterNameOptions`
  - 官方参数: options
  - Usage参数: options
  - Usage返回: result
- `C_AuraContainerUtil.ProcessCustomAuraButtonDispelTypeTextOptions`
  - 官方参数: options
  - Usage参数: options
  - Usage返回: result
- `C_AuraContainerUtil.ProcessCustomAuraButtonDispelTypeTextureOptions`
  - 官方参数: options
  - Usage参数: options
  - Usage返回: result
- `C_AuraContainerUtil.ProcessCustomAuraButtonDurationBarOptions`
  - 官方参数: options
  - Usage参数: options
  - Usage返回: result
- `C_AuraContainerUtil.ProcessCustomAuraButtonDurationTextOptions`
  - 官方参数: options
  - Usage参数: options
  - Usage返回: result
- `C_CombatLog.ApplyFilterSettings`
  - 官方参数: filterSettings
  - Usage参数: filterSettings
- `C_CombatLog.DoesObjectMatchFilter`
  - 官方参数: mask, flags
  - Usage参数: mask, flags
  - Usage返回: matches
- `C_CombatLog.SetEntryRetentionTime`
  - 官方参数: retentionTime
  - Usage参数: retentionTime
- `C_CombatLog.SetFilteredEventsEnabled`
  - 官方参数: enabled
  - Usage参数: enabled

### argc_diff

- `C_CombatLogSecure.CreateCombatLogMessage`
  - 官方参数: message, colorR, colorG, colorB, order
  - Usage参数: message, color, order
- `C_CooldownViewer.GetCooldownViewerCategorySet`
  - 官方参数: category, allowUnlearned
  - Usage参数: category [, allowUnlearned
  - Usage返回: cooldownIDs
- `C_DamageMeter.GetCombatSessionSourceFromID`
  - 官方参数: sessionID, type, sourceGUID, sourceCreatureID
  - Usage参数: sessionID, type [, sourceGUID, sourceCreatureID
  - Usage返回: sessionSource
- `C_DamageMeter.GetCombatSessionSourceFromType`
  - 官方参数: sessionType, type, sourceGUID, sourceCreatureID
  - Usage参数: sessionType, type [, sourceGUID, sourceCreatureID
  - Usage返回: sessionSource
- `C_EncounterTimeline.GetEventColor`
  - 官方参数: eventID, overrideTrigger
  - Usage参数: eventID [, overrideTrigger
  - Usage返回: color
- `C_EncounterTimeline.GetSortedEventList`
  - 官方参数: maxEventCount, maxEventDuration, excludeTerminalStates, excludeHiddenEvents
  - Usage参数: filter
  - Usage返回: events
- `C_RestrictedActions.CheckAllowProtectedFunctions`
  - 官方参数: object, silent
  - Usage参数: object [, silent
  - Usage返回: protectedFunctionsAllowed
- `C_Secrets.ShouldSpellBookItemCooldownBeSecret`
  - 官方参数: spellBookItemSlotIndex, spellBookItemSpellBank
  - Usage参数: spellBookItem
  - Usage返回: isCooldownSecret
- `C_Secrets.ShouldUnitAuraIndexBeSecret`
  - 官方参数: unit, index, filter
  - Usage参数: unit, index [, filter
  - Usage返回: isAuraSecret
- `C_Secrets.ShouldUnitPowerBeSecret`
  - 官方参数: unit, powerType
  - Usage参数: unit [, powerType
  - Usage返回: isUnitPowerSecret
- `C_Secrets.ShouldUnitPowerMaxBeSecret`
  - 官方参数: unit, powerType
  - Usage参数: unit [, powerType
  - Usage返回: isUnitPowerMaxSecret
- `C_Secrets.ShouldUnitThreatStateBeSecret`
  - 官方参数: unit, mobUnit
  - Usage参数: unit [, mobUnit
  - Usage返回: isUnitThreatSecret
- `C_SpellBook.CastSpellBookItem`
  - 官方参数: spellBookItemSlotIndex, spellBookItemSpellBank, targetSelf
  - Usage参数: spellBookItem [, targetSelf
- `C_SpellBook.FindSpellBookSlotForSpell`
  - 官方参数: spellIdentifier, includeHidden, includeFlyouts, includeFutureSpells, includeOffSpec
  - Usage参数: spellIdentifier [, includeHidden, includeFlyouts, includeFutureSpells, includeOffSpec
  - Usage返回: spellBookItemSlotIndex, spellBookItemSpellBank
- `C_SpellBook.GetSpellBookItemAutoCast`
  - 官方参数: spellBookItemSlotIndex, spellBookItemSpellBank
  - Usage参数: spellBookItem
  - Usage返回: autoCastAllowed, autoCastEnabled

### args_match_ret_diff

- `UnitAttackSpeed`
  - 官方参数: unit
  - Usage参数: unit
  - Usage返回: attackSpeed, offhandAttackSpeed, rangedAttackSpeed
