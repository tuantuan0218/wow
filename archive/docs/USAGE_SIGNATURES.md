# Usage 签名 —— 从二进制错误消息提取的本 build 真实签名

> 提取源：`Wow.exe` 内 5,541 条 `Usage:` 消息
> 解析成功：**4,203** 个函数（参数名 + 返回名 + 可选性）

## 一、为什么这是一级材料

这些消息是机密拦截/参数校验时游戏自己抛的，
签名写在客户端二进制里 —— 反映**本 build 真实契约**，
而非零售 live 分支的文档。例：

```
Usage: local achievementID, storyMapID = C_QuestLog.GetZoneStoryInfo(uiMapID)
Usage: local accountInfo = C_BattleNet.GetAccountInfoByGUID(guid)
```

## 二、覆盖统计

| 指标 | 值 |
|---|---|
| Usage 消息 | 5,541 |
| 解析出函数 | **4,203** |
| 命名空间 | 249 |
| 运行期已暴露 | 3,649 (86.8%) |
| 签名有但运行期无（按需加载/内部）| 554 |

## 三、决定性发现：官方辅助战斗 API

```lua
C_AssistedCombat.GetNextCastSpell([checkForVisibleButton]) → spellID
```

**暴雪官方的轮询助手接口：直接返回下一个该施放的技能 ID。**
这是官方设计给 UI 用的「下一步该按什么」查询——输出循环问题的官方解法入口。

## 四、核心战斗签名

```
C_AssistedCombat.GetNextCastSpell([checkForVisibleButton]) → spellID
C_CooldownViewer.GetCooldownViewerCategorySet(category [, allowUnlearned) → cooldownIDs
C_CooldownViewer.GetCooldownViewerCooldownInfo(cooldownID) → cooldownInfo
C_CooldownViewer.GetValidAlertTypes(cooldownID) → validAlertTypes
C_CooldownViewer.SetLayoutData(data) → -
C_Spell.CancelItemTempEnchantment(weaponSlot, enchantmentType) → -
C_Spell.CancelSpellByID(spellID) → -
C_Spell.DoesSpellExist(spellIdentifier) → spellExists
C_Spell.EnableSpellRangeCheck(spellIdentifier, enable) → -
C_Spell.GetAuraStatChanges(spellID) → healthChange, powerTypeChanges
C_Spell.GetBaseSpell(spellIdentifier [, spec) → baseSpellID
C_Spell.GetDeadlyDebuffInfo(spellIdentifier) → deadlyDebuffInfo
C_Spell.GetItemCooldown(itemID) → spellCooldownInfo
C_Spell.GetItemModifiedAppearancesApplied(spellID) → itemModifiedAppearanceIDs
C_Spell.GetLastCategoryCooldownSource(spellCategory) → spellID, itemID
C_Spell.GetMawPowerLinkBySpellID(spellID) → link
C_Spell.GetMawPowerRarityInfoBySpellID(spellID) → rarityID, rarityBorderAtlas
C_Spell.GetOverrideSpell(spellIdentifier [, spec, onlyKnown, ignoreOverrideSpellID) → overrideSpellID
C_Spell.GetSchoolString(schoolMask) → result
C_Spell.GetSpellAutoCast(spellIdentifier) → autoCastAllowed, autoCastEnabled
C_Spell.GetSpellCastCount(spellIdentifier) → castCount
C_Spell.GetSpellChargeDuration(spellIdentifier) → duration
C_Spell.GetSpellCharges(spellIdentifier) → chargeInfo
C_Spell.GetSpellCooldown(spellIdentifier) → spellCooldownInfo
C_Spell.GetSpellCooldownDuration(spellIdentifier [, ignoreGCD) → duration
C_Spell.GetSpellDescription(spellIdentifier) → description
C_Spell.GetSpellDescriptionForItemLocation(spellIdentifier, itemLocation) → description
C_Spell.GetSpellDisplayCount(spellIdentifier [, maxDisplayCount, replacementString) → displayCount
C_Spell.GetSpellIDForSpellIdentifier(spellIdentifier) → spellID
C_Spell.GetSpellInfo(spellIdentifier) → spellInfo
C_Spell.GetSpellLevelLearned(spellIdentifier) → levelLearned
C_Spell.GetSpellLink(spellIdentifier [, glyphID) → spellLink
C_Spell.GetSpellLossOfControlCooldownDuration(spellIdentifier) → duration
C_Spell.GetSpellLossOfControlCooldownInfo(spellIdentifier) → lossOfControlInfo
C_Spell.GetSpellMaxCumulativeAuraApplications(spellID) → cumulativeAura
C_Spell.GetSpellName(spellIdentifier) → name
C_Spell.GetSpellPowerCost(spellIdentifier) → powerCosts
C_Spell.GetSpellSkillLineAbilityRank(spellIdentifier) → rank
C_Spell.GetSpellSubtext(spellIdentifier) → subtext
C_Spell.GetSpellTexture(spellIdentifier) → iconID, originalIconID, conditionalIconID
C_Spell.GetSpellTradeSkillLink(spellIdentifier) → spellLink
C_Spell.GetVisibilityInfo(spellID, visibilityType) → hasCustom, alwaysShowMine, showForMySpec
C_Spell.IsActiveSpell(spellIdentifier [, targetUnit) → isActiveSpell
C_Spell.IsAutoAttackSpell(spellIdentifier) → isAutoAttack
C_Spell.IsAutoRepeatSpell(spellIdentifier) → isAutoRepeat
C_Spell.IsClassTalentSpell(spellIdentifier) → isAutoRepeat
C_Spell.IsConsumableSpell(spellIdentifier) → consumable
C_Spell.IsCurrentSpell(spellIdentifier) → isCurrentSpell
C_Spell.IsExternalDefensive(spellID) → isExternalDefensive
C_Spell.IsPressHoldReleaseSpell(spellIdentifier) → isPressHoldRelease
C_Spell.IsPriorityAura(spellID) → isHighPriority
C_Spell.IsPvPTalentSpell(spellIdentifier) → isAutoRepeat
C_Spell.IsRangedAutoAttackSpell(spellIdentifier) → isRangedAutoAttack
C_Spell.IsSelfBuff(spellID) → hasSelfEffectsOnly
C_Spell.IsSpellCrowdControl(spellIdentifier) → isCrowdControl
C_Spell.IsSpellDataCached(spellIdentifier) → isCached
C_Spell.IsSpellDisabled(spellIdentifier) → disabled
C_Spell.IsSpellHarmful(spellIdentifier) → isHarmful
C_Spell.IsSpellHelpful(spellIdentifier) → isHelpful
C_Spell.IsSpellImportant(spellIdentifier) → isImportant
C_Spell.IsSpellInRange(spellIdentifier [, targetUnit) → inRange
C_Spell.IsSpellPassive(spellIdentifier) → isPassive
C_Spell.IsSpellUsable(spellIdentifier) → isUsable, insufficientPower
C_Spell.PickupSpell(spellIdentifier) → -
C_Spell.RequestLoadSpellData(spellIdentifier) → -
C_Spell.SetSpellAutoCastEnabled(spellIdentifier, enabled) → -
C_Spell.SpellHasRange(spellIdentifier) → hasRange
C_Spell.ToggleSpellAutoCast(spellIdentifier) → -
C_UnitAuras.AddAuraSound(trigger, sound) → auraSoundID
C_UnitAuras.AddBlockedAura(unit, auraInstanceID) → -
C_UnitAuras.AddPrivateAuraAnchor(args) → anchorID
C_UnitAuras.AuraIsBigDefensive(spellID) → isBigDefensive
C_UnitAuras.AuraIsPrivate(spellID) → isPrivate
C_UnitAuras.CancelAuraByInstanceID(unit, auraInstanceID) → -
C_UnitAuras.ClearBlockedAuras(unit) → -
C_UnitAuras.DoesAuraHaveExpirationTime(auraInstance) → hasExpirationTime
C_UnitAuras.GetAuraApplicationDisplayCount(auraInstance [, minDisplayCount, maxDisplayCount) → count
C_UnitAuras.GetAuraBaseDuration(auraInstance [, spellID) → newDuration
C_UnitAuras.GetAuraCasterGUID(auraInstance) → casterGUID
C_UnitAuras.GetAuraDataByAuraInstanceID(unit, auraInstanceID) → aura
C_UnitAuras.GetAuraDataByIndex(unit, index [, filter) → aura
C_UnitAuras.GetAuraDataBySlot(unit, slot) → aura
C_UnitAuras.GetAuraDataBySpellName(unit, spellName [, filter) → aura
C_UnitAuras.GetAuraDispelTypeColor(auraInstance, curve) → dispelTypeColor
C_UnitAuras.GetAuraDuration(auraInstance) → duration
C_UnitAuras.GetAuraSlots(unit [, filter, maxSlots, continuationToken) → outContinuationToken, slots
C_UnitAuras.GetBuffDataByIndex(unit, index [, filter) → aura
C_UnitAuras.GetCooldownAuraBySpellID(spellID) → cooldownSpellID
C_UnitAuras.GetDebuffDataByIndex(unit, index [, filter) → aura
C_UnitAuras.GetPlayerAuraBySpellID(spellID) → aura
C_UnitAuras.GetRefreshCarryOverDuration(auraInstance [, spellID) → newDuration
C_UnitAuras.GetRefreshExtendedDuration(auraInstance [, spellID) → newDuration
C_UnitAuras.GetUnitAuraBySpellID(unit, spellID) → aura
C_UnitAuras.GetUnitAuraInstanceIDs(unit, filter [, maxCount, sortRule, sortDirection) → auraInstanceIDs
C_UnitAuras.GetUnitAuras(unit, filter [, maxCount, sortRule, sortDirection) → auras
C_UnitAuras.IsAuraFilteredOutByInstanceID(unit, auraInstanceID, filter) → isFiltered
C_UnitAuras.RemoveAuraSound(auraSoundID) → -
C_UnitAuras.RemovePrivateAuraAnchor(anchorID) → -
C_UnitAuras.SetGroupBuffVisualAlerts(visualAlerts) → -
C_UnitAuras.SetHiddenGroupBuffs(spellIDs) → -
C_UnitAuras.SetPrivateWarningTextAnchor(parent [, anchor) → -
C_UnitAuras.WantsAlteredForm(unit) → wantsAlteredForm
```

(C_Spell/C_UnitAuras/C_CooldownViewer/C_AssistedCombat 共 102 个签名)

## 五、运行期缺口（签名有但 `_G` 上无，前 30）

- `AcceptInvite`
- `AddAchievementComparisonUnit`
- `AllowMissionStartAboveSoftCap`
- `ApplyToGroup`
- `AreMissionFollowerRequirementsMet`
- `AssignFollowerToBuilding`
- `BNRequestFOF`
- `C_CharacterCreation.ClearPreviewChoices`
- `C_CharacterCreation.CreateAuxModel`
- `C_CharacterCreation.CreateCharacter`
- `C_CharacterCreation.CustomizeExistingCharacter`
- `C_CharacterCreation.DestroyAuxModel`
- `C_CharacterCreation.EquipWeaponsOnAuxModel`
- `C_CharacterCreation.GetAlliedRaceAchievementRequirements`
- `C_CharacterCreation.GetAlliedRaceCreationRequirements`
- `C_CharacterCreation.GetCharacterTemplateInfo`
- `C_CharacterCreation.GetClassAchievementRequirements`
- `C_CharacterCreation.GetClassDataByID`
- `C_CharacterCreation.GetClassIDFromName`
- `C_CharacterCreation.GetCreateBackgroundModel`
- `C_CharacterCreation.GetFactionForRace`
- `C_CharacterCreation.GetNameForRace`
- `C_CharacterCreation.GetRaceDataByID`
- `C_CharacterCreation.GetRaceIDFromName`
- `C_CharacterCreation.GetValidRacesForClass`
- `C_CharacterCreation.IsCharacterNameValid`
- `C_CharacterCreation.IsFullNameValid`
- `C_CharacterCreation.IsGuildNameValid`
- `C_CharacterCreation.IsHeroClass`
- `C_CharacterCreation.IsRaceClassValid`
