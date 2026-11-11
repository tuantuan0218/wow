# 可用 API 分类指南（魔兽世界 1.60.1 / 无限）

> 从 93,248 条枚举结果中提炼，聚焦战斗与输出循环。
> 可读性标记来自插件实测（本客户端有 Secret 机密机制）。

## 可读性实测汇总

| API | 可用 | 实测返回 |
|---|---|---|
| `UnitAffectingCombat` | ✅ | boolean: true/false |
| `UnitExists` | ✅ | boolean |
| `UnitIsDead` | ✅ | boolean |
| `UnitIsDeadOrGhost` | ? | 未测 |
| `UnitHealth` | ? | 未测（PBAPI 报 THROW 或 secret） |
| `UnitHealthMax` | ? | 未测 |
| `UnitPower` | ? | 未测 |
| `UnitPowerMax` | ? | 未测 |
| `UnitLevel` | ✅ | number: 27 |
| `UnitClass` | ✅ | string: 牧师 |
| `UnitName` | ✅ | string |
| `UnitGUID` | ✅ | string: Player-6746-... |
| `UnitCanAttack` | ✅ | boolean |
| `UnitThreatSituation` | ✅ | number: 3 |
| `C_Spell.IsSpellInRange` | ✅ | boolean |
| `C_Spell.GetSpellName` | ✅ | string: 暗言术：痛 |
| `C_Spell.GetSpellTexture` | ✅ | number: 136207 |
| `C_Spell.GetSpellInfo` | ✅ | table |
| `C_Spell.GetSpellCooldown` | ⚠️ | isActive 可读；startTime/duration 是 secret |
| `C_UnitAuras.GetPlayerAuraBySpellID` | ❌ | 返回 nil |
| `C_UnitAuras.GetAuraDataByIndex` | ❌ | THROW: Auras cannot be accessed |

> ⚠️ 关键：`C_Spell.GetSpellCooldown` 只有 `isActive`（布尔）可读，
> `startTime` / `duration` 是 secret 数值，**任何数值比较都会抛错**。

## 按功能分类

### 战斗 / 目标状态

- ✅ `UnitAffectingCombat`
- ✅ `UnitExists`
- ✅ `UnitIsDead`
- ? `UnitIsDeadOrGhost`
- ✅ `UnitCanAttack`
- · `UnitCanAssist`
- · `UnitIsEnemy`
- · `UnitIsFriend`
- · `UnitIsUnit`
- · `UnitIsPlayer`
- · `UnitReaction`
- ✅ `UnitThreatSituation`
- · `UnitDetailedThreatSituation`
- · `UnitInRange`
- · `UnitIsVisible`
- · `UnitIsCharmed`
- · `UnitIsPossessed`
- · `UnitIsAFK`
- · `UnitIsConnected`
- · `UnitClassification`
- · `UnitCreatureType`
- · `UnitEffectiveLevel`
- · `UnitPhaseReason`
- · `UnitIsPVP`

### 属性 / 资源

- ? `UnitHealth`
- ? `UnitHealthMax`
- ? `UnitPower`
- ? `UnitPowerMax`
- · `UnitPowerType`
- · `UnitGetTotalAbsorbs`
- · `UnitGetIncomingHeals`
- · `UnitStagger`
- · `UnitArmor`
- · `UnitAttackPower`
- · `UnitRangedDamage`
- · `UnitSpellHaste`
- · `UnitStat`
- · `UnitXP`
- · `UnitXPMax`
- ✅ `UnitLevel`
- ✅ `UnitClass`
- · `UnitClassBase`

*该客户端不存在：* `UnitCriticalHitChance`

### 施法 / 冷却

- · `UnitCastingInfo`
- · `UnitChannelInfo`

*该客户端不存在：* `UnitIsCasting`, `GetSpellCooldown`, `GetSpellCharges`, `GetSpellPowerCost`, `GetSpellInfo`, `IsSpellInRange`, `GetSpellAutocast`, `SetSpellAutocast`, `ToggleSpellAutocast`

### 动作条

- · `GetActionInfo`
- · `GetActionCooldown`
- · `GetActionCharges`
- · `GetActionTexture`
- · `GetActionText`
- · `IsActionInRange`
- · `IsUsableAction`
- · `HasAction`
- · `GetActionBarPage`
- · `GetBindingAction`
- · `GetBindingKey`
- · `GetNumMacros`
- · `GetMacroInfo`
- · `GetMacroIndexByName`
- · `GetMacroBody`
- · `EditMacro`
- · `CreateMacro`

### 光环（多被机密拦截）


*该客户端不存在：* `UnitAura`, `UnitBuff`, `UnitDebuff`, `UnitAuraSlots`, `C_UnitAuras.GetPlayerAuraBySpellID`, `C_UnitAuras.GetAuraDataByIndex`

### 日志 / 输出通道

- · `LoggingChat`
- · `LoggingCombat`
- · `ConsoleExec`
- · `ReloadUI`
- · `SetCVar`
- · `GetCVar`

### 身份 / 信息

- ✅ `UnitName`
- ✅ `UnitGUID`
- · `GetTime`
- · `GetMoney`
- · `IsInInstance`
- · `GetInstanceInfo`
- · `IsMounted`
- · `InCombatLockdown`

## 相关 C_* 命名空间（含函数数）

### C_Spell  (73 个函数)

- `CancelAutoRepeatSpell`  `CancelItemTempEnchantment`  `CancelSpellByID`
- `DoesSpellExist`  `EnableSpellRangeCheck`  `GetAuraStatChanges`
- `GetBaseSpell`  `GetDeadlyDebuffInfo`  `GetItemCooldown`
- `GetItemModifiedAppearancesApplied`  `GetLastCategoryCooldownSource`  `GetMawPowerBorderAtlasBySpellID`
- `GetMawPowerLinkBySpellID`  `GetMawPowerRarityInfoBySpellID`  `GetOverrideSpell`
- `GetSchoolString`  `GetSpellAutoCast`  `GetSpellCastCount`
- `GetSpellChargeDuration`  `GetSpellCharges`  `GetSpellCooldown`
- `GetSpellCooldownDuration`  `GetSpellDescription`  `GetSpellDescriptionForItemLocation`
- `GetSpellDisplayCount`  `GetSpellIDForSpellIdentifier`  `GetSpellInfo`
- `GetSpellLevelLearned`  `GetSpellLink`  `GetSpellLossOfControlCooldown`
- `GetSpellLossOfControlCooldownDuration`  `GetSpellLossOfControlCooldownInfo`  `GetSpellMaxCumulativeAuraApplications`
- `GetSpellName`  `GetSpellPowerCost`  `GetSpellQueueWindow`
- `GetSpellSkillLineAbilityRank`  `GetSpellSubtext`  `GetSpellTexture`
- `GetSpellTradeSkillLink`  `GetTargetSpellID`  `GetVisibilityInfo`
- `IsActiveSpell`  `IsAutoAttackSpell`  `IsAutoRepeatSpell`
- `IsClassTalentSpell`  `IsConsumableSpell`  `IsCurrentSpell`
- `IsExternalDefensive`  `IsPressHoldReleaseSpell`  `IsPriorityAura`
- `IsPvPTalentSpell`  `IsRangedAutoAttackSpell`  `IsSelfBuff`
- `IsSpellCrowdControl`  `IsSpellDataCached`  `IsSpellDisabled`
- `IsSpellHarmful`  `IsSpellHelpful`  `IsSpellImportant`
- `IsSpellInRange`  `IsSpellPassive`  `IsSpellUsable`
- `PickupSpell`  `PlaceTargetingSpellAtCursor`  `RequestLoadSpellData`
- `SetSpellAutoCastEnabled`  `SpellHasRange`  `TargetSpellChecksItemCondition`
- `TargetSpellIsEnchanting`  `TargetSpellJumpsUpgradeTrack`  `TargetSpellReplacesBonusTree`
- `ToggleSpellAutoCast`

### C_SpellBook  (52 个函数)

- `AbortSpellIntro`  `CastSpellBookItem`  `ContainsAnyDisenchantSpell`
- `FindBaseSpellByID`  `FindFlyoutSlotBySpellID`  `FindSpellBookSlotForSpell`
- `FindSpellOverrideByID`  `GetClassSkillLineInfo`  `GetCurrentLevelSpells`
- `GetNumSpellBookSkillLines`  `GetSkillLineIndexByID`  `GetSpellBookItemAutoCast`
- `GetSpellBookItemCastCount`  `GetSpellBookItemChargeDuration`  `GetSpellBookItemCharges`
- `GetSpellBookItemCooldown`  `GetSpellBookItemCooldownDuration`  `GetSpellBookItemDescription`
- `GetSpellBookItemInfo`  `GetSpellBookItemLevelLearned`  `GetSpellBookItemLink`
- `GetSpellBookItemLossOfControlCooldown`  `GetSpellBookItemLossOfControlCooldownDuration`  `GetSpellBookItemLossOfControlCooldownInfo`
- `GetSpellBookItemName`  `GetSpellBookItemPowerCost`  `GetSpellBookItemSkillLineIndex`
- `GetSpellBookItemTexture`  `GetSpellBookItemTradeSkillLink`  `GetSpellBookItemType`
- `GetSpellBookSkillLineInfo`  `HasPetSpells`  `IsAutoAttackSpellBookItem`
- `IsClassTalentSpellBookItem`  `IsPvPTalentSpellBookItem`  `IsRangedAutoAttackSpellBookItem`
- `IsSpellBookItemHarmful`  `IsSpellBookItemHelpful`  `IsSpellBookItemInRange`
- `IsSpellBookItemLooseFlyoutMember`  `IsSpellBookItemLowRank`  `IsSpellBookItemOffSpec`
- `IsSpellBookItemPassive`  `IsSpellBookItemUsable`  `IsSpellInSpellBook`
- `IsSpellKnown`  `IsSpellKnownOrInSpellBook`  `PickupSpellBookItem`
- `SetBarSlotFromIntro`  `SetSpellBookItemAutoCastEnabled`  `SpellBookItemHasRange`
- `ToggleSpellBookItemAutoCast`

### C_UnitAuras  (40 个函数)

- `AddAuraSound`  `AddBlockedAura`  `AddPrivateAuraAnchor`
- `AddPrivateAuraAppliedSound`  `AuraIsBigDefensive`  `AuraIsPrivate`
- `CancelAuraByInstanceID`  `ClearBlockedAuras`  `DoesAuraHaveExpirationTime`
- `GetAuraApplicationDisplayCount`  `GetAuraBaseDuration`  `GetAuraCasterGUID`
- `GetAuraDataByAuraInstanceID`  `GetAuraDataByIndex`  `GetAuraDataBySlot`
- `GetAuraDataBySpellName`  `GetAuraDispelTypeColor`  `GetAuraDuration`
- `GetAuraSlots`  `GetBuffDataByIndex`  `GetCooldownAuraBySpellID`
- `GetDebuffDataByIndex`  `GetGroupBuffVisualAlerts`  `GetHiddenGroupBuffs`
- `GetPlayerAuraBySpellID`  `GetRefreshCarryOverDuration`  `GetRefreshExtendedDuration`
- `GetUnitAuraBySpellID`  `GetUnitAuraInstanceIDs`  `GetUnitAuras`
- `IsAuraFilteredOutByInstanceID`  `RemoveAuraSound`  `RemovePrivateAuraAnchor`
- `RemovePrivateAuraAppliedSound`  `ResetAuraDataProvider`  `SetGroupBuffVisualAlerts`
- `SetHiddenGroupBuffs`  `SetPrivateWarningTextAnchor`  `SwitchAuraDataProvider`
- `WantsAlteredForm`

### C_ActionBar  (74 个函数)

- `EnableActionRangeCheck`  `FindAssistedCombatActionButtons`  `FindFlyoutActionButtons`
- `FindPetActionButtons`  `FindSpellActionButtons`  `ForceUpdateAction`
- `GetActionAutocast`  `GetActionBarPage`  `GetActionChargeDuration`
- `GetActionCharges`  `GetActionCooldown`  `GetActionCooldownDuration`
- `GetActionDisplayCount`  `GetActionLossOfControlCooldown`  `GetActionLossOfControlCooldownDuration`
- `GetActionLossOfControlCooldownInfo`  `GetActionText`  `GetActionTexture`
- `GetActionUseCount`  `GetBonusBarIndex`  `GetBonusBarIndexForSlot`
- `GetBonusBarOffset`  `GetExtraBarIndex`  `GetItemActionOnEquipSpellID`
- `GetMultiCastBarIndex`  `GetOverrideBarIndex`  `GetOverrideBarSkin`
- `GetPetActionPetBarIndices`  `GetProfessionQuality`  `GetProfessionQualityInfo`
- `GetSpell`  `GetTempShapeshiftBarIndex`  `GetVehicleBarIndex`
- `HasAction`  `HasAssistedCombatActionButtons`  `HasBonusActionBar`
- `HasExtraActionBar`  `HasFlyoutActionButtons`  `HasOverrideActionBar`
- `HasPetActionButtons`  `HasPetActionPetBarIndices`  `HasRangeRequirements`
- `HasSpellActionButtons`  `HasTempShapeshiftActionBar`  `HasVehicleActionBar`
- `IsActionInRange`  `IsAssistedCombatAction`  `IsAttackAction`
- `IsAutoCastPetAction`  `IsAutoRepeatAction`  `IsConsumableAction`
- `IsCurrentAction`  `IsEnabledAutoCastPetAction`  `IsEquippedAction`
- `IsEquippedGearOutfitAction`  `IsHarmfulAction`  `IsHelpfulAction`
- `IsHighestSpellRank`  `IsInterruptAction`  `IsItemAction`
- `IsMacroActionWithShowTooltip`  `IsOnBarOrSpecialBar`  `IsPossessBarVisible`
- `IsStackableAction`  `IsUsableAction`  `PutActionInSlot`
- `RegisterActionUIButton`  `SetActionBarPage`  `ShouldOverrideBarShowHealthBar`
- `ShouldOverrideBarShowManaBar`  `ShouldShowKeyring`  `ToggleAutoCastPetAction`
- `UnregisterActionUIButton`  `UsesActionText`

### C_CooldownViewer  (7 个函数)

- `GetCooldownViewerCategorySet`  `GetCooldownViewerCooldownInfo`  `GetGroupBuffItems`
- `GetLayoutData`  `GetValidAlertTypes`  `IsCooldownViewerAvailable`
- `SetLayoutData`

### C_Secrets  (27 个函数)

- `CanCompareUnitTokens`  `GetPowerTypeSecrecy`  `GetSpellAuraSecrecy`
- `GetSpellCastSecrecy`  `GetSpellCooldownSecrecy`  `HasSecretRestrictions`
- `ShouldActionCooldownBeSecret`  `ShouldAurasBeSecret`  `ShouldCooldownsBeSecret`
- `ShouldSpellAuraBeSecret`  `ShouldSpellBookItemCooldownBeSecret`  `ShouldSpellCooldownBeSecret`
- `ShouldTotemSlotBeSecret`  `ShouldTotemSpellBeSecret`  `ShouldUnitAuraIndexBeSecret`
- `ShouldUnitAuraInstanceBeSecret`  `ShouldUnitAuraSlotBeSecret`  `ShouldUnitComparisonBeSecret`
- `ShouldUnitHealthMaxBeSecret`  `ShouldUnitIdentityBeSecret`  `ShouldUnitPowerBeSecret`
- `ShouldUnitPowerMaxBeSecret`  `ShouldUnitSpellCastBeSecret`  `ShouldUnitSpellCastingBeSecret`
- `ShouldUnitStatsBeSecret`  `ShouldUnitThreatStateBeSecret`  `ShouldUnitThreatValuesBeSecret`

### C_RestrictedActions  (3 个函数)

- `CheckAllowProtectedFunctions`  `GetAddOnRestrictionState`  `IsAddOnRestrictionActive`

### C_Log  (4 个函数)

- `LogErrorMessage`  `LogMessage`  `LogMessageWithPriority`
- `LogWarningMessage`

### C_ChatInfo  (45 个函数)

- `AreOutgoingAddonChatMessagesRestricted`  `CanPlayerSpeakLanguage`  `CancelEmote`
- `DropCautionaryChatMessage`  `GetChannelInfoFromIdentifier`  `GetChannelRosterInfo`
- `GetChannelRuleset`  `GetChannelRulesetForChannelID`  `GetChannelShortcut`
- `GetChannelShortcutForChannelID`  `GetChatLineSenderGUID`  `GetChatLineSenderName`
- `GetChatLineText`  `GetChatTypeName`  `GetClubStreamIDs`
- `GetColorForChatType`  `GetGeneralChannelID`  `GetGeneralChannelLocalID`
- `GetMentorChannelID`  `GetNumActiveChannels`  `GetNumReservedChatWindows`
- `GetRegisteredAddonMessagePrefixes`  `InChatMessagingLockdown`  `IsAddonMessagePrefixRegistered`
- `IsChannelRegional`  `IsChannelRegionalForChannelID`  `IsChatLineCensored`
- `IsLoggingChat`  `IsLoggingCombat`  `IsPartyChannelType`
- `IsRegionalServiceAvailable`  `IsTimerunningPlayer`  `IsValidChatLine`
- `IsValidCombatFilterName`  `PerformEmote`  `RegisterAddonMessagePrefix`
- `ReplaceIconAndGroupExpressions`  `RequestCanLocalWhisperTarget`  `ResetDefaultZoneChannels`
- `SendAddonMessage`  `SendAddonMessageLogged`  `SendCautionaryChatMessage`
- `SendChatMessage`  `SwapChatChannelsByChannelIndex`  `UncensorChatLine`

### C_PlayerInfo  (40 个函数)

- `CanPlayerEnterChromieTime`  `CanPlayerUseAreaLoot`  `CanPlayerUseMountEquipment`
- `CanUseItem`  `GUIDIsPlayer`  `GetAlternateFormInfo`
- `GetClass`  `GetContentDifficultyCreatureForPlayer`  `GetContentDifficultyQuestForPlayer`
- `GetDisplayID`  `GetGlidingInfo`  `GetInstancesUnlockedAtLevel`
- `GetName`  `GetNativeDisplayID`  `GetPetStableCreatureDisplayInfoID`
- `GetPlayerCharacterData`  `GetPlayerMythicPlusRatingSummary`  `GetRace`
- `GetSex`  `HasAccountInventoryLock`  `HasVisibleInvSlot`
- `IsAccountBankEnabled`  `IsCharacterBankEnabled`  `IsConnected`
- `IsDisplayRaceNative`  `IsExpansionLandingPageUnlockedForPlayer`  `IsMirrorImage`
- `IsPlayerEligibleForNPE`  `IsPlayerEligibleForNPEv2`  `IsPlayerInChromieTime`
- `IsPlayerInRPE`  `IsPlayerInTimerunningHeroicWorldTier`  `IsPlayerNPERestricted`
- `IsReturningCharacter`  `IsSelfFoundActive`  `IsTradingPostAvailable`
- `IsTravelersLogAvailable`  `IsTutorialsTabAvailable`  `ShouldDisplaySurname`
- `UnitIsSameServer`

### C_Item  (121 个函数)

- `ActionBindsItem`  `BindEnchant`  `CanBeRefunded`
- `CanItemTransmogAppearance`  `CanScrapItem`  `CanViewItemPowers`
- `ConfirmBindOnUse`  `ConfirmDeleteItem`  `ConfirmNoRefundOnUse`
- `ConfirmOnUse`  `DeleteItem`  `DoesItemContainSpec`
- `DoesItemExist`  `DoesItemExistByID`  `DoesItemMatchBonusTreeReplacement`
- `DoesItemMatchSpellItemCondition`  `DoesItemMatchTargetEnchantingSpell`  `DoesItemMatchTrackJump`
- `DropItemOnUnit`  `EndBoundTradeable`  `EndRefund`
- `EquipItemByName`  `GetAppliedItemTransmogInfo`  `GetBaseItemTransmogInfo`
- `GetCurrentItemLevel`  `GetCurrentItemTransmogInfo`  `GetDelvePreviewItemLink`
- `GetDelvePreviewItemQuality`  `GetDetailedItemLevelInfo`  `GetFirstTriggeredSpellForItem`
- `GetItemChildInfo`  `GetItemClassInfo`  `GetItemConversionOutputIcon`
- `GetItemCooldown`  `GetItemCount`  `GetItemCreationContext`
- `GetItemFamily`  `GetItemGUID`  `GetItemGem`
- `GetItemGemID`  `GetItemID`  `GetItemIDByGUID`
- `GetItemIDForItemInfo`  `GetItemIcon`  `GetItemIconByID`
- `GetItemInfo`  `GetItemInfoInstant`  `GetItemInventorySlotInfo`
- `GetItemInventorySlotKey`  `GetItemInventoryType`  `GetItemInventoryTypeByID`
- `GetItemLearnTransmogSet`  `GetItemLink`  `GetItemLinkByGUID`
- `GetItemLocation`  `GetItemMaxStackSize`  `GetItemMaxStackSizeByID`
- `GetItemName`  `GetItemNameByID`  `GetItemNumAddedSockets`
- `GetItemNumSockets`  `GetItemQuality`  `GetItemQualityByID`
- `GetItemQualityColor`  `GetItemSetInfo`  `GetItemSpecInfo`
- `GetItemSpell`  `GetItemStatDelta`  `GetItemStats`
- `GetItemSubClassInfo`  `GetItemUniqueness`  `GetItemUniquenessByID`
- `GetItemUpgradeInfo`  `GetLimitedCurrencyItemInfo`  `GetSetBonusesForSpecializationByItemID`
- `GetStackCount`  `GetWeaponEnchantInfo`  `IsAnimaItemByID`
- `IsArtifactPowerItem`  `IsBound`  `IsBoundToAccountUntilEquip`
- `IsConsumableItem`  `IsCorruptedItem`  `IsCosmeticItem`
- `IsCurioItem`  `IsCurrentItem`  `IsDecorItem`
- `IsDressableItemByID`  `IsEquippableItem`  `IsEquippedItem`
- `IsEquippedItemType`  `IsHarmfulItem`  `IsHelpfulItem`
- `IsItemBindToAccount`  `IsItemBindToAccountUntilEquip`  `IsItemConduit`
- `IsItemConvertibleAndValidForPlayer`  `IsItemCorrupted`  `IsItemCorruptionRelated`
- `IsItemCorruptionResistant`  `IsItemDataCached`  `IsItemDataCachedByID`
- `IsItemGUIDInInventory`  `IsItemInRange`  `IsItemKeystoneByID`
- `IsItemSpecificToPlayerClass`  `IsLocked`  `IsRelicItem`
- `IsUsableItem`  `ItemHasRange`  `LockItem`
- `LockItemByGUID`  `PickupItem`  `ReplaceEnchant`
- `ReplaceTradeEnchant`  `ReplaceTradeskillEnchant`  `RequestLoadItemData`
- `RequestLoadItemDataByID`  `UnlockItem`  `UnlockItemByGUID`
- `UseItemByName`

### C_Container  (47 个函数)

- `CalculateTotalNumberOfFreeBagSlots`  `ContainerIDToInventoryID`  `ContainerRefundItemPurchase`
- `GetBackpackAutosortDisabled`  `GetBackpackSellJunkDisabled`  `GetBagName`
- `GetBagSlotFlag`  `GetBankAutosortDisabled`  `GetContainerFreeSlots`
- `GetContainerItemCooldown`  `GetContainerItemDurability`  `GetContainerItemEquipmentSetInfo`
- `GetContainerItemID`  `GetContainerItemInfo`  `GetContainerItemLink`
- `GetContainerItemPurchaseCurrency`  `GetContainerItemPurchaseInfo`  `GetContainerItemPurchaseItem`
- `GetContainerItemQuestInfo`  `GetContainerNumFreeSlots`  `GetContainerNumSlots`
- `GetInsertItemsLeftToRight`  `GetItemCooldown`  `GetMaxArenaCurrency`
- `GetSortBagsRightToLeft`  `HasContainerItem`  `IsBattlePayItem`
- `IsContainerFiltered`  `PickupContainerItem`  `PlayerHasHearthstone`
- `SetBackpackAutosortDisabled`  `SetBackpackSellJunkDisabled`  `SetBagPortraitTexture`
- `SetBagSlotFlag`  `SetBankAutosortDisabled`  `SetInsertItemsLeftToRight`
- `SetItemSearch`  `SetSortBagsRightToLeft`  `ShowContainerSellCursor`
- `SocketContainerItem`  `SortAccountBankBags`  `SortBags`
- `SortBank`  `SortBankBags`  `SplitContainerItem`
- `UseContainerItem`  `UseHearthstone`

### C_Map  (40 个函数)

- `CanSetUserWaypointOnMap`  `ClearUserWaypoint`  `CloseWorldMapInteraction`
- `GetAreaInfo`  `GetBestMapForUnit`  `GetBountySetMaps`
- `GetFallbackWorldMapID`  `GetMapArtBackgroundAtlas`  `GetMapArtHelpTextPosition`
- `GetMapArtID`  `GetMapArtLayerTextures`  `GetMapArtLayers`
- `GetMapArtZoneTextPosition`  `GetMapBannersForMap`  `GetMapChildrenInfo`
- `GetMapDisplayInfo`  `GetMapGroupID`  `GetMapGroupMembersInfo`
- `GetMapHighlightInfoAtPosition`  `GetMapHighlightPulseInfo`  `GetMapInfo`
- `GetMapInfoAtPosition`  `GetMapLevels`  `GetMapLinksForMap`
- `GetMapPosFromWorldPos`  `GetMapRectOnMap`  `GetMapWorldSize`
- `GetPlayerMapPosition`  `GetUserWaypoint`  `GetUserWaypointFromHyperlink`
- `GetUserWaypointHyperlink`  `GetUserWaypointPositionForMap`  `GetWorldPosFromMapPos`
- `HasUserWaypoint`  `IsCityMap`  `IsMapValidForNavBarDropdown`
- `MapHasArt`  `OpenWorldMap`  `RequestPreloadMap`
- `SetUserWaypoint`

### C_QuestLog  (93 个函数)

- `AbandonQuest`  `AddQuestWatch`  `AddWorldQuestWatch`
- `CanAbandonQuest`  `DoesQuestAwardReputationWithFaction`  `GetAbandonQuest`
- `GetAbandonQuestItems`  `GetActivePreyQuest`  `GetActiveThreatMaps`
- `GetAllCompletedQuestIDs`  `GetBountiesForMapID`  `GetBountySetInfoForMapID`
- `GetDistanceSqToQuest`  `GetHeaderIndexForQuest`  `GetInfo`
- `GetLogIndexForQuestID`  `GetMapForQuestPOIs`  `GetMaxNumQuests`
- `GetMaxNumQuestsCanAccept`  `GetNextWaypoint`  `GetNextWaypointForMap`
- `GetNextWaypointText`  `GetNumQuestLogEntries`  `GetNumQuestObjectives`
- `GetNumQuestWatches`  `GetNumWorldQuestWatches`  `GetQuestAdditionalHighlights`
- `GetQuestDetailsTheme`  `GetQuestDifficultyLevel`  `GetQuestIDForLogIndex`
- `GetQuestIDForQuestWatchIndex`  `GetQuestIDForWorldQuestWatchIndex`  `GetQuestLogMajorFactionReputationRewards`
- `GetQuestLogPortraitGiver`  `GetQuestObjectives`  `GetQuestRewardCurrencies`
- `GetQuestRewardCurrencyInfo`  `GetQuestTagInfo`  `GetQuestTimers`
- `GetQuestType`  `GetQuestWatchType`  `GetQuestsOnMap`
- `GetRequiredMoney`  `GetSelectedQuest`  `GetSuggestedGroupSize`
- `GetTimeAllowed`  `GetTitleForLogIndex`  `GetTitleForQuestID`
- `GetTrivialRange`  `GetZoneStoryInfo`  `HasActiveThreats`
- `IsAccountQuest`  `IsComplete`  `IsEliteQuest`
- `IsFailed`  `IsImportantQuest`  `IsMetaQuest`
- `IsOnMap`  `IsOnQuest`  `IsPushableQuest`
- `IsQuestBounty`  `IsQuestCalling`  `IsQuestCriteriaForBounty`
- `IsQuestDisabledForSession`  `IsQuestFlaggedCompleted`  `IsQuestFlaggedCompletedOnAccount`
- `IsQuestFromContentPush`  `IsQuestInvasion`  `IsQuestReplayable`
- `IsQuestReplayedRecently`  `IsQuestTask`  `IsQuestTrivial`
- `IsRepeatableQuest`  `IsThreatQuest`  `IsUnitOnQuest`
- `IsWorldQuest`  `QuestCanHaveWarModeBonus`  `QuestContainsFirstTimeRepBonusForPlayer`
- `QuestHasQuestSessionBonus`  `QuestHasWarModeBonus`  `QuestIgnoresAccountCompletedFiltering`
- `ReadyForTurnIn`  `RemoveQuestWatch`  `RemoveWorldQuestWatch`
- `RequestLoadQuestByID`  `SetAbandonQuest`  `SetMapForQuestPOIs`
- `SetSelectedQuest`  `ShouldDisplayTimeRemaining`  `ShouldShowQuestRewards`
- `SortQuestWatches`  `UnitIsRelatedToActiveQuest`  `UpdateCampaignHeaders`

### C_PartyInfo  (55 个函数)

- `AllowedToDoPartyConversion`  `CanFormCrossFactionParties`  `CanInvite`
- `CanStartInstanceAbandonVote`  `ChallengeModeRestrictionsActive`  `ConfirmConvertToRaid`
- `ConfirmInviteTravelPass`  `ConfirmInviteUnit`  `ConfirmLeaveParty`
- `ConfirmReadyCheck`  `ConfirmRequestInviteFromUnit`  `ConvertToParty`
- `ConvertToRaid`  `DelveTeleportOut`  `DemoteAssistant`
- `DoCountdown`  `DoReadyCheck`  `GetActiveCategories`
- `GetAvailableLootMethods`  `GetInstanceAbandonShutdownTime`  `GetInstanceAbandonVoteCooldownTime`
- `GetInstanceAbandonVoteRequirements`  `GetInstanceAbandonVoteResponse`  `GetInstanceAbandonVoteTime`
- `GetInviteConfirmationInvalidQueues`  `GetInviteReferralInfo`  `GetLootMethod`
- `GetLootMethodStyle`  `GetMinItemLevel`  `GetMinLevel`
- `GetNumInstanceAbandonGroupVoteResponses`  `GetRestrictPings`  `InviteUnit`
- `IsChallengeModeActive`  `IsChallengeModeKeystoneOwner`  `IsCrossFactionParty`
- `IsDelveComplete`  `IsDelveInProgress`  `IsGUIDInGroup`
- `IsLootMethodAvailable`  `IsPartyFull`  `IsPartyInJailersTower`
- `IsPartyWalkIn`  `IsRaidListEnabled`  `IsRaidListSupported`
- `LeaveParty`  `PromoteToAssistant`  `PromoteToLeader`
- `RequestInviteFromUnit`  `SetEveryoneIsAssistant`  `SetInstanceAbandonVoteResponse`
- `SetLootMethod`  `SetRestrictPings`  `StartInstanceAbandonVote`
- `UninviteUnit`

### C_TooltipInfo  (82 个函数)

- `GetAchievementByID`  `GetAction`  `GetArtifactItem`
- `GetArtifactPowerByID`  `GetAzeriteEssence`  `GetAzeriteEssenceSlot`
- `GetAzeritePower`  `GetBackpackToken`  `GetBagItem`
- `GetBagItemChild`  `GetBuybackItem`  `GetCompanionPet`
- `GetConduit`  `GetCurrencyByID`  `GetCurrencyToken`
- `GetEnhancedConduit`  `GetEquipmentSet`  `GetExistingSocketGem`
- `GetGuildBankItem`  `GetHeirloomByItemID`  `GetHyperlink`
- `GetInboxItem`  `GetInstanceLockEncountersComplete`  `GetInventoryItem`
- `GetInventoryItemByID`  `GetItemByGUID`  `GetItemByID`
- `GetItemByItemModifiedAppearanceID`  `GetItemInteractionItem`  `GetItemKey`
- `GetLFGDungeonReward`  `GetLFGDungeonShortageReward`  `GetLootCurrency`
- `GetLootItem`  `GetLootRollItem`  `GetMerchantCostItem`
- `GetMerchantItem`  `GetMinimapMouseover`  `GetMountBySpellID`
- `GetOutfit`  `GetOwnedItemByID`  `GetPetAction`
- `GetPossession`  `GetPvpBrawl`  `GetPvpTalent`
- `GetQuestCurrency`  `GetQuestItem`  `GetQuestLogCurrency`
- `GetQuestLogItem`  `GetQuestLogSpecialItem`  `GetQuestPartyProgress`
- `GetRecipeRankInfo`  `GetRecipeReagentItem`  `GetRecipeResultItem`
- `GetRecipeResultItemForOrder`  `GetRuneforgeResultItem`  `GetSendMailItem`
- `GetShapeshift`  `GetSlottedKeystone`  `GetSocketGem`
- `GetSocketedItem`  `GetSocketedRelic`  `GetSpellBookItem`
- `GetSpellByID`  `GetTalent`  `GetTotem`
- `GetToyByItemID`  `GetTradePlayerItem`  `GetTradeTargetItem`
- `GetTrainerService`  `GetTraitEntry`  `GetUnit`
- `GetUnitAura`  `GetUnitAuraByAuraInstanceID`  `GetUnitBuff`
- `GetUnitBuffByAuraInstanceID`  `GetUnitDebuff`  `GetUnitDebuffByAuraInstanceID`
- `GetUpgradeItem`  `GetWeeklyReward`  `GetWorldCursor`
- `GetWorldLootObject`

### C_UIWidgetManager  (42 个函数)

- `GetAllWidgetsBySetID`  `GetBelowMinimapWidgetSetID`  `GetBulletTextListWidgetVisualizationInfo`
- `GetButtonHeaderWidgetVisualizationInfo`  `GetCaptureBarWidgetVisualizationInfo`  `GetCaptureZoneVisualizationInfo`
- `GetDiscreteProgressStepsVisualizationInfo`  `GetDoubleIconAndTextWidgetVisualizationInfo`  `GetDoubleStateIconRowVisualizationInfo`
- `GetDoubleStatusBarWidgetVisualizationInfo`  `GetFillUpFramesWidgetVisualizationInfo`  `GetHorizontalCurrenciesWidgetVisualizationInfo`
- `GetIconAndTextWidgetVisualizationInfo`  `GetIconTextAndBackgroundWidgetVisualizationInfo`  `GetIconTextAndCurrenciesWidgetVisualizationInfo`
- `GetItemDisplayVisualizationInfo`  `GetMapPinAnimationWidgetVisualizationInfo`  `GetObjectiveTrackerWidgetSetID`
- `GetPowerBarWidgetSetID`  `GetPreyHuntProgressWidgetVisualizationInfo`  `GetScenarioHeaderCurrenciesAndBackgroundWidgetVisualizationInfo`
- `GetScenarioHeaderDelvesWidgetVisualizationInfo`  `GetScenarioHeaderTimerWidgetVisualizationInfo`  `GetSpacerVisualizationInfo`
- `GetSpellDisplayVisualizationInfo`  `GetStackedResourceTrackerWidgetVisualizationInfo`  `GetStatusBarWidgetVisualizationInfo`
- `GetTextColumnRowVisualizationInfo`  `GetTextWithStateWidgetVisualizationInfo`  `GetTextWithSubtextWidgetVisualizationInfo`
- `GetTextureAndTextRowVisualizationInfo`  `GetTextureAndTextVisualizationInfo`  `GetTextureWithAnimationVisualizationInfo`
- `GetTopCenterWidgetSetID`  `GetTugOfWarWidgetVisualizationInfo`  `GetUnitPowerBarWidgetVisualizationInfo`
- `GetWidgetSetInfo`  `GetZoneControlVisualizationInfo`  `RegisterUnitForWidgetUpdates`
- `SetProcessingUnit`  `SetProcessingUnitGuid`  `UnregisterUnitForWidgetUpdates`

### C_SpellActivationOverlay  (1 个函数)

- `IsSpellOverlayed`

### C_NamePlate  (4 个函数)

- `GetNamePlateForUnit`  `GetNamePlateSize`  `GetNamePlates`
- `SetNamePlateSize`

### C_CombatLog  (11 个函数)

- `ApplyFilterSettings`  `AreFilteredEventsEnabled`  `ClearEntries`
- `DoesObjectMatchFilter`  `GetEntryRetentionTime`  `GetMessageLimit`
- `IsCombatLogRestricted`  `RefilterEntries`  `SetEntryRetentionTime`
- `SetFilteredEventsEnabled`  `SetMessageLimit`

## 机密机制开关（C_Secrets，27 个）

本客户端通过这组开关控制哪些数据被加密。实测：

| 开关 | 实测值 | 含义 |
|---|---|---|
| `HasSecretRestrictions` | **true** | 机密机制已启用 |
| `ShouldAurasBeSecret` | **true** | 光环被加密 |
| `ShouldCooldownsBeSecret` | **true** | 冷却被加密 |
| `ShouldUnitStatsBeSecret` | **true** | 单位属性被加密 |

其余 23 个为带参函数（`ShouldXxxBeSecret(isXxx)`），可精确查询某个单位/法术是否被加密：

- `ShouldSpellCooldownBeSecret(isCooldown)`
- `ShouldUnitHealthMaxBeSecret(isUnitHealthMax)`
- `ShouldUnitPowerBeSecret(isUnitPower)`
- `ShouldUnitIdentityBeSecret(isUnitIdentity)`
- `ShouldUnitThreatValuesBeSecret(isUnitThreat)`
- `CanCompareUnitTokens(isUnitCompare)`
- `GetSpellCastSecrecy` / `GetSpellAuraSecrecy` / `GetSpellCooldownSecrecy` / `GetPowerTypeSecrecy`

## 受限动作（C_RestrictedActions，3 个）

- `CheckAllowProtectedFunctions(isProtected)`
- `IsAddOnRestrictionActive(isActive)`
- `GetAddOnRestrictionState(isState)`

> 实测：`keybd_event` / `SendInput` 合成的按键**无法送达游戏**，
> 插件调用 `:Click()` 报 `ADDON_ACTION_FORBIDDEN`，
> `CastSpellByName` 报 `ADDON_ACTION_BLOCKED`。
> 这些都是该机制的体现。
