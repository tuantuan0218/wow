# 魔兽世界 1.60.1（无限）客户端 API 清单

> 由 PBAPI 插件枚举导出（SavedVariables 通道）

## 总览

- 全局条目：**49208**
- 全局函数：**6183**
- 全局表：**13916**
- 表成员：**40152**
- C_* 命名空间：**271**

## 关键 API 可读性实测

| API | 返回 | 值 | 可用 |
|---|---|---|---|
| `UnitAffectingCombat` | boolean | `true` | ✅ |
| `UnitExists` | boolean | `true` | ✅ |
| `UnitIsDead` | boolean | `false` | ✅ |
| `UnitLevel` | number | `27` | ✅ |
| `UnitClass` | string | `牧师` | ✅ |
| `UnitGUID` | string | `Player-6746-071489C8` | ✅ |
| `UnitName` | string | `本地词元每天` | ✅ |
| `UnitCanAttack` | boolean | `true` | ✅ |
| `UnitThreatSituation` | number | `3` | ✅ |
| `C_Spell.IsSpellInRange` | boolean | `true` | ✅ |
| `C_Spell.GetSpellInfo` | string | `table` | ✅ |
| `C_Spell.GetSpellCooldown` | string | `isActive=true` | ✅ |
| `C_Spell.GetSpellName` | string | `暗言术：痛` | ✅ |
| `C_Spell.GetSpellTexture` | number | `136207` | ✅ |
| `C_UnitAuras.GetPlayerAuraBySpellID` | nil | `nil` | ❌ |
| `C_UnitAuras.GetAuraDataByIndex(target)` | THROW | `GetAuraDataByIndex(): Auras cannot be ac` | ❌ |

## C_* 命名空间（共 271 个）

### C_AccountInfo  (3 个函数)

- `GetIDFromBattleNetAccountGUID`  `IsGUIDBattleNetAccountType`  `IsGUIDRelatedToLocalAccount`

### C_AccountServices  (10 个函数)

- `GetPreferredDatacenterLocalities`  `GetPreferredLocales`  `GetPreferredPlaySettings`  `GetPreferredPlaySettingsFeatures`
- `IsAccountLockedPostSave`  `IsAccountSaveEnabled`  `IsAccountSaveInProgress`  `RequestPreferredPlaySettings`
- `SaveAccountData`  `SetPreferredPlaySettings`

### C_AccountStore  (11 个函数)

- `BeginPurchase`  `GetCategories`  `GetCategoryInfo`  `GetCategoryItems`
- `GetCurrencyAvailable`  `GetCurrencyIDForStore`  `GetCurrencyInfo`  `GetItemInfo`
- `GetStoreFrontState`  `RefundItem`  `RequestStoreFrontInfoUpdate`

### C_AchievementInfo  (6 个函数)

- `AreGuildAchievementsEnabled`  `GetRewardItemID`  `GetSupercedingAchievements`  `IsGuildAchievement`
- `IsValidAchievement`  `SetPortraitTexture`

### C_AchievementTelemetry  (3 个函数)

- `LinkAchievementInClub`  `LinkAchievementInWhisper`  `ShowAchievements`

### C_ActionBar  (74 个函数)

- `EnableActionRangeCheck`  `FindAssistedCombatActionButtons`  `FindFlyoutActionButtons`  `FindPetActionButtons`
- `FindSpellActionButtons`  `ForceUpdateAction`  `GetActionAutocast`  `GetActionBarPage`
- `GetActionChargeDuration`  `GetActionCharges`  `GetActionCooldown`  `GetActionCooldownDuration`
- `GetActionDisplayCount`  `GetActionLossOfControlCooldown`  `GetActionLossOfControlCooldownDuration`  `GetActionLossOfControlCooldownInfo`
- `GetActionText`  `GetActionTexture`  `GetActionUseCount`  `GetBonusBarIndex`
- `GetBonusBarIndexForSlot`  `GetBonusBarOffset`  `GetExtraBarIndex`  `GetItemActionOnEquipSpellID`
- `GetMultiCastBarIndex`  `GetOverrideBarIndex`  `GetOverrideBarSkin`  `GetPetActionPetBarIndices`
- `GetProfessionQuality`  `GetProfessionQualityInfo`  `GetSpell`  `GetTempShapeshiftBarIndex`
- `GetVehicleBarIndex`  `HasAction`  `HasAssistedCombatActionButtons`  `HasBonusActionBar`
- `HasExtraActionBar`  `HasFlyoutActionButtons`  `HasOverrideActionBar`  `HasPetActionButtons`
- `HasPetActionPetBarIndices`  `HasRangeRequirements`  `HasSpellActionButtons`  `HasTempShapeshiftActionBar`
- `HasVehicleActionBar`  `IsActionInRange`  `IsAssistedCombatAction`  `IsAttackAction`
- `IsAutoCastPetAction`  `IsAutoRepeatAction`  `IsConsumableAction`  `IsCurrentAction`
- `IsEnabledAutoCastPetAction`  `IsEquippedAction`  `IsEquippedGearOutfitAction`  `IsHarmfulAction`
- `IsHelpfulAction`  `IsHighestSpellRank`  `IsInterruptAction`  `IsItemAction`
- `IsMacroActionWithShowTooltip`  `IsOnBarOrSpecialBar`  `IsPossessBarVisible`  `IsStackableAction`
- `IsUsableAction`  `PutActionInSlot`  `RegisterActionUIButton`  `SetActionBarPage`
- `ShouldOverrideBarShowHealthBar`  `ShouldOverrideBarShowManaBar`  `ShouldShowKeyring`  `ToggleAutoCastPetAction`
- `UnregisterActionUIButton`  `UsesActionText`

### C_AddOnProfiler  (10 个函数)

- `AddMeasuredCallEvent`  `AddPerformanceMessageShown`  `CheckForPerformanceMessage`  `GetAddOnMetric`
- `GetApplicationMetric`  `GetOverallMetric`  `GetTicksPerSecond`  `GetTopKAddOnsForMetric`
- `IsEnabled`  `MeasureCall`

### C_AddOns  (29 个函数)

- `DisableAddOn`  `DisableAllAddOns`  `DoesAddOnExist`  `DoesAddOnHaveLoadError`
- `EnableAddOn`  `EnableAllAddOns`  `GetAddOnDependencies`  `GetAddOnEnableState`
- `GetAddOnInfo`  `GetAddOnInterfaceVersion`  `GetAddOnLocalTable`  `GetAddOnMetadata`
- `GetAddOnName`  `GetAddOnNotes`  `GetAddOnOptionalDependencies`  `GetAddOnSecurity`
- `GetAddOnTitle`  `GetNumAddOns`  `GetScriptsDisallowedForBeta`  `IsAddOnDefaultEnabled`
- `IsAddOnLoadOnDemand`  `IsAddOnLoadable`  `IsAddOnLoaded`  `IsAddonVersionCheckEnabled`
- `LoadAddOn`  `ResetAddOns`  `ResetDisabledAddOns`  `SaveAddOns`
- `SetAddonVersionCheck`

### C_AdventureJournal  (8 个函数)

- `ActivateEntry`  `CanBeShown`  `GetNumAvailableSuggestions`  `GetPrimaryOffset`
- `GetReward`  `GetSuggestions`  `SetPrimaryOffset`  `UpdateSuggestions`

### C_AdventureMap  (13 个函数)

- `Close`  `GetAdventureMapTextureKit`  `GetMapID`  `GetMapInsetDetailTileInfo`
- `GetMapInsetInfo`  `GetNumMapInsets`  `GetNumQuestOffers`  `GetNumZoneChoices`
- `GetQuestInfo`  `GetQuestOfferInfo`  `GetQuestPortraitInfo`  `GetZoneChoiceInfo`
- `StartQuest`

### C_AlliedRaces  (2 个函数)

- `GetAllRacialAbilitiesFromID`  `GetRaceInfoByID`

### C_AnimaDiversion  (7 个函数)

- `CloseUI`  `GetAnimaDiversionNodes`  `GetOriginPosition`  `GetReinforceProgress`
- `GetTextureKit`  `OpenAnimaDiversionUI`  `SelectAnimaNode`

### C_ArdenwealdGardening  (2 个函数)

- `GetGardenData`  `IsGardenAccessible`

### C_AreaPoiInfo  (8 个函数)

- `GetAreaPOIForMap`  `GetAreaPOIInfo`  `GetAreaPOISecondsLeft`  `GetDelvesForMap`
- `GetDragonridingRacesForMap`  `GetEventsForMap`  `GetQuestHubsForMap`  `IsAreaPOITimed`

### C_ArrowCalloutManager  (2 个函数)

- `AcknowledgeCallout`  `HideCallout`

### C_ArtifactUI  (62 个函数)

- `AddPower`  `ApplyCursorRelicToSlot`  `CanApplyArtifactRelic`  `CanApplyCursorRelicToSlot`
- `CanApplyRelicItemIDToEquippedArtifactSlot`  `CanApplyRelicItemIDToSlot`  `CheckRespecNPC`  `Clear`
- `ClearForgeCamera`  `ConfirmRespec`  `DoesEquippedArtifactHaveAnyRelicsSlotted`  `GetAppearanceInfo`
- `GetAppearanceInfoByID`  `GetAppearanceSetInfo`  `GetArtifactArtInfo`  `GetArtifactInfo`
- `GetArtifactItemID`  `GetArtifactTier`  `GetArtifactXPRewardTargetInfo`  `GetCostForPointAtRank`
- `GetEquippedArtifactArtInfo`  `GetEquippedArtifactInfo`  `GetEquippedArtifactItemID`  `GetEquippedArtifactNumRelicSlots`
- `GetEquippedArtifactRelicInfo`  `GetEquippedRelicLockedReason`  `GetForgeRotation`  `GetItemLevelIncreaseProvidedByRelic`
- `GetMetaPowerInfo`  `GetNumAppearanceSets`  `GetNumObtainedArtifacts`  `GetNumRelicSlots`
- `GetPointsRemaining`  `GetPowerHyperlink`  `GetPowerInfo`  `GetPowerLinks`
- `GetPowers`  `GetPowersAffectedByRelic`  `GetPowersAffectedByRelicItemLink`  `GetPreviewAppearance`
- `GetRelicInfo`  `GetRelicInfoByItemID`  `GetRelicLockedReason`  `GetRelicSlotType`
- `GetRespecArtifactArtInfo`  `GetRespecArtifactInfo`  `GetRespecCost`  `GetTotalPowerCost`
- `GetTotalPurchasedRanks`  `IsArtifactDisabled`  `IsArtifactItem`  `IsAtForge`
- `IsEquippedArtifactDisabled`  `IsEquippedArtifactMaxed`  `IsMaxedByRulesOrEffect`  `IsPowerKnown`
- `IsViewedArtifactEquipped`  `SetAppearance`  `SetForgeCamera`  `SetForgeRotation`
- `SetPreviewAppearance`  `ShouldSuppressForgeRotation`

### C_AssistedCombat  (4 个函数)

- `GetActionSpell`  `GetNextCastSpell`  `GetRotationSpells`  `IsAvailable`

### C_AuctionHouse  (86 个函数)

- `CalculateCommodityDeposit`  `CalculateItemDeposit`  `CanCancelAuction`  `CancelAuction`
- `CancelCommoditiesPurchase`  `CancelSell`  `CloseAuctionHouse`  `ConfirmCommoditiesPurchase`
- `ConfirmPostCommodity`  `ConfirmPostItem`  `FavoritesAreAvailable`  `GetAuctionInfoByID`
- `GetAuctionItemSubClasses`  `GetAvailablePostCount`  `GetBidInfo`  `GetBidType`
- `GetBids`  `GetBrowseResults`  `GetCancelCost`  `GetCommoditySearchResultInfo`
- `GetCommoditySearchResultsQuantity`  `GetExtraBrowseInfo`  `GetFilterGroups`  `GetItemCommodityStatus`
- `GetItemKeyFromItem`  `GetItemKeyInfo`  `GetItemKeyRequiredLevel`  `GetItemKeySampleLink`
- `GetItemSearchResultInfo`  `GetItemSearchResultsQuantity`  `GetMaxBidItemBid`  `GetMaxBidItemBuyout`
- `GetMaxCommoditySearchResultPrice`  `GetMaxItemSearchResultBid`  `GetMaxItemSearchResultBuyout`  `GetMaxOwnedAuctionBid`
- `GetMaxOwnedAuctionBuyout`  `GetNumBidTypes`  `GetNumBids`  `GetNumCommoditySearchResults`
- `GetNumItemSearchResults`  `GetNumOwnedAuctionTypes`  `GetNumOwnedAuctions`  `GetNumReplicateItems`
- `GetOwnedAuctionInfo`  `GetOwnedAuctionType`  `GetOwnedAuctions`  `GetQuoteDurationRemaining`
- `GetReplicateItemBattlePetInfo`  `GetReplicateItemInfo`  `GetReplicateItemLink`  `GetReplicateItemTimeLeft`
- `GetTimeLeftBandInfo`  `HasFavorites`  `HasFullBidResults`  `HasFullBrowseResults`
- `HasFullCommoditySearchResults`  `HasFullItemSearchResults`  `HasFullOwnedAuctionResults`  `HasMaxFavorites`
- `HasSearchResults`  `IsFavoriteItem`  `IsSellItemValid`  `IsThrottledMessageSystemReady`
- `MakeItemKey`  `PlaceBid`  `PostCommodity`  `PostItem`
- `QueryBids`  `QueryOwnedAuctions`  `RefreshCommoditySearchResults`  `RefreshItemSearchResults`
- `ReplicateItems`  `RequestMoreBrowseResults`  `RequestMoreCommoditySearchResults`  `RequestMoreItemSearchResults`
- `RequestOwnedAuctionBidderInfo`  `SearchForFavorites`  `SearchForItemKeys`  `SendBrowseQuery`
- `SendSearchQuery`  `SendSellSearchQuery`  `SetFavoriteItem`  `ShouldAutoPopulatePrice`
- `StartCommoditiesPurchase`  `SupportsCopperValues`

### C_AuraContainerUtil  (10 个函数)

- `ProcessAuraTooltipBackdropOptions`  `ProcessAuraTooltipNineSliceOptions`  `ProcessAuraTooltipTextureSliceOptions`  `ProcessCustomAuraButtonApplicationBarOptions`
- `ProcessCustomAuraButtonApplicationCountOptions`  `ProcessCustomAuraButtonCasterNameOptions`  `ProcessCustomAuraButtonDispelTypeTextOptions`  `ProcessCustomAuraButtonDispelTypeTextureOptions`
- `ProcessCustomAuraButtonDurationBarOptions`  `ProcessCustomAuraButtonDurationTextOptions`

### C_AutoComplete  (4 个函数)

- `GetAutoCompletePresenceID`  `GetAutoCompleteRealms`  `GetAutoCompleteResults`  `IsRecognizedName`

### C_AutoLoot  (1 个函数)

- `SetUseAutoLootToggle`

### C_AzeriteEmpoweredItem  (18 个函数)

- `CanSelectPower`  `ConfirmAzeriteEmpoweredItemRespec`  `GetAllTierInfo`  `GetAllTierInfoByItemID`
- `GetAzeriteEmpoweredItemRespecCost`  `GetPowerInfo`  `GetPowerText`  `GetSpecsForPower`
- `HasAnyUnselectedPowers`  `HasBeenViewed`  `IsAzeriteEmpoweredItem`  `IsAzeriteEmpoweredItemByID`
- `IsAzeritePreviewSourceDisplayable`  `IsHeartOfAzerothEquipped`  `IsPowerAvailableForSpec`  `IsPowerSelected`
- `SelectPower`  `SetHasBeenViewed`

### C_AzeriteEssence  (21 个函数)

- `ActivateEssence`  `CanActivateEssence`  `CanDeactivateEssence`  `CanOpenUI`
- `ClearPendingActivationEssence`  `CloseForge`  `GetEssenceHyperlink`  `GetEssenceInfo`
- `GetEssences`  `GetMilestoneEssence`  `GetMilestoneInfo`  `GetMilestoneSpell`
- `GetMilestones`  `GetNumUnlockedEssences`  `GetNumUsableEssences`  `GetPendingActivationEssence`
- `HasNeverActivatedAnyEssences`  `HasPendingActivationEssence`  `IsAtForge`  `SetPendingActivationEssence`
- `UnlockMilestone`

### C_AzeriteItem  (10 个函数)

- `FindActiveAzeriteItem`  `GetAzeriteItemXPInfo`  `GetPowerLevel`  `GetUnlimitedPowerLevel`
- `HasActiveAzeriteItem`  `IsAzeriteItem`  `IsAzeriteItemAtMaxLevel`  `IsAzeriteItemByID`
- `IsAzeriteItemEnabled`  `IsUnlimitedLevelingUnlocked`

### C_Bank  (26 个函数)

- `AreAnyBankTypesViewable`  `AutoDepositItemsIntoBank`  `BankBagTypeAndIDToInvSlot`  `CanDepositMoney`
- `CanPurchaseBankTab`  `CanUseBank`  `CanViewBank`  `CanWithdrawMoney`
- `CloseBankFrame`  `DepositMoney`  `DoesBankTypeSupportAutoDeposit`  `DoesBankTypeSupportMoneyTransfer`
- `FetchBankLockedReason`  `FetchDepositedMoney`  `FetchMaxNumBankTabs`  `FetchNextPurchasableBankTabData`
- `FetchNumPurchasedBankTabs`  `FetchPurchasedBankTabData`  `FetchPurchasedBankTabIDs`  `FetchViewableBankTypes`
- `HasMaxBankTabs`  `IsItemAllowedInBankType`  `PurchaseBankTab`  `ShouldUsePlayerBagsInBank`
- `UpdateBankTabSettings`  `WithdrawMoney`

### C_BarberShop  (29 个函数)

- `ApplyCustomizationChoices`  `Cancel`  `ClearPreviewChoices`  `GetAvailableCustomizations`
- `GetCurrentCameraZoom`  `GetCurrentCharacterData`  `GetCurrentCost`  `GetViewingChrModel`
- `HasAlteredForm`  `HasAnyChanges`  `HasCustomizationFeature`  `IsViewingAlteredForm`
- `MarkCustomizationChoiceAsSeen`  `MarkCustomizationOptionAsSeen`  `PreviewCustomizationChoice`  `RandomizeCustomizationChoices`
- `ResetCameraRotation`  `ResetCustomizationChoices`  `RotateCamera`  `SaveSeenChoices`
- `SetCameraDistanceOffset`  `SetCameraZoomLevel`  `SetCustomizationChoice`  `SetModelDressState`
- `SetSelectedSex`  `SetViewingAlteredForm`  `SetViewingChrModel`  `SetViewingShapeshiftForm`
- `ZoomCamera`

### C_BattleNet  (36 个函数)

- `AreFriendTagsEnabled`  `AreHighResTexturesInstalled`  `AreRealIDFriendsEnabled`  `AreTitleFriendCustomNamesEnabled`
- `AreTitleFriendsEnabled`  `BNCheckBattleTagInviteToRecentAlly`  `BNCheckTitleFriendInviteToUnit`  `CanToggleHighResTexturesWithoutClientReload`
- `GetAccountInfoByGUID`  `GetAccountInfoByID`  `GetCustomTitleFriendName`  `GetDefaultTitleWhisperTarget`
- `GetFriendAccountInfo`  `GetFriendGameAccountInfo`  `GetFriendInviteInfo`  `GetFriendLevelFromInviteText`
- `GetFriendNumGameAccounts`  `GetGameAccountInfoByGUID`  `GetGameAccountInfoByID`  `InstallHighResTextures`
- `InviteFriend`  `IsBattleNetFriendsListEnabled`  `IsBattleNetFriendsListSupported`  `IsFriendTagSupportedForCurrentGameType`
- `SearchFriends`  `SendGameData`  `SendTitleFriendInviteByName`  `SendVerifiedBattleNetFriendInvite`
- `SendWhisper`  `SetAFK`  `SetAppearOffline`  `SetBlocked`
- `SetCustomMessage`  `SetCustomTitleFriendName`  `SetDND`  `SetFriendTags`

### C_BehavioralMessaging  (1 个函数)

- `SendNotificationReceipt`

### C_BlackMarket  (8 个函数)

- `Close`  `GetHotItem`  `GetItemInfoByID`  `GetItemInfoByIndex`
- `GetNumItems`  `IsViewOnly`  `ItemPlaceBid`  `RequestItems`

### C_BlizzCon2026  (4 个函数)

- `GetExperience`  `IsActive`  `IsColdSwapFeatureEnabled`  `SetExperience`

### C_Browser  (1 个函数)

- `CloseFullscreenBrowser`

### C_CVar  (12 个函数)

- `AreCVarsLoaded`  `GetCVar`  `GetCVarBitfield`  `GetCVarBool`
- `GetCVarDefault`  `GetCVarInfo`  `RegisterCVar`  `RemoveTempCVar`
- `ResetTestCVars`  `SetCVar`  `SetCVarBitfield`  `SetTempCVar`

### C_Calendar  (90 个函数)

- `AddEvent`  `AreNamesReady`  `CanAddEvent`  `CanSendInvite`
- `CloseEvent`  `ContextMenuEventCanComplain`  `ContextMenuEventCanEdit`  `ContextMenuEventCanRemove`
- `ContextMenuEventClipboard`  `ContextMenuEventCopy`  `ContextMenuEventGetCalendarType`  `ContextMenuEventPaste`
- `ContextMenuEventRemove`  `ContextMenuEventSignUp`  `ContextMenuGetEventIndex`  `ContextMenuInviteAvailable`
- `ContextMenuInviteDecline`  `ContextMenuInviteRemove`  `ContextMenuInviteTentative`  `ContextMenuSelectEvent`
- `CreateCommunitySignUpEvent`  `CreateGuildAnnouncementEvent`  `CreateGuildSignUpEvent`  `CreatePlayerEvent`
- `EventAvailable`  `EventCanEdit`  `EventClearAutoApprove`  `EventClearLocked`
- `EventClearModerator`  `EventDecline`  `EventGetCalendarType`  `EventGetClubId`
- `EventGetInvite`  `EventGetInviteResponseTime`  `EventGetInviteSortCriterion`  `EventGetSelectedInvite`
- `EventGetStatusOptions`  `EventGetTextures`  `EventGetTypes`  `EventGetTypesDisplayOrdered`
- `EventHasPendingInvite`  `EventHaveSettingsChanged`  `EventInvite`  `EventRemoveInvite`
- `EventRemoveInviteByGuid`  `EventSelectInvite`  `EventSetAutoApprove`  `EventSetClubId`
- `EventSetDate`  `EventSetDescription`  `EventSetInviteStatus`  `EventSetLocked`
- `EventSetModerator`  `EventSetTextureID`  `EventSetTime`  `EventSetTitle`
- `EventSetType`  `EventSignUp`  `EventSortInvites`  `EventTentative`
- `GetClubCalendarEvents`  `GetDayEvent`  `GetDefaultGuildFilter`  `GetEventIndex`
- `GetEventIndexInfo`  `GetEventInfo`  `GetFirstPendingInvite`  `GetGuildEventInfo`
- `GetGuildEventSelectionInfo`  `GetHolidayInfo`  `GetMaxCreateDate`  `GetMinDate`
- `GetMonthInfo`  `GetNextClubId`  `GetNumDayEvents`  `GetNumGuildEvents`
- `GetNumInvites`  `GetNumPendingInvites`  `GetRaidInfo`  `IsActionPending`
- `IsEventOpen`  `MassInviteCommunity`  `MassInviteGuild`  `OpenCalendar`
- `OpenEvent`  `RemoveEvent`  `SetAbsMonth`  `SetMonth`
- `SetNextClubId`  `UpdateEvent`

### C_CampaignInfo  (10 个函数)

- `GetAvailableCampaigns`  `GetCampaignChapterInfo`  `GetCampaignID`  `GetCampaignInfo`
- `GetChapterIDs`  `GetCurrentChapterID`  `GetFailureReason`  `GetState`
- `IsCampaignQuest`  `SortAsNormalQuest`

### C_CatalogShop  (38 个函数)

- `BulkPurchaseProducts`  `BulkRefundDecors`  `CloseCatalogShopInteraction`  `ConfirmHousingPurchase`
- `FindBestCurrencyProductForNeededAmount`  `GetAvailableCategoryIDs`  `GetAvailableTransmogRaceInfos`  `GetCatalogShopProductDisplayInfo`
- `GetCategoryInfo`  `GetCategorySectionInfo`  `GetFailureInfo`  `GetFirstCategoryByProductID`
- `GetNewProducts`  `GetProductAvailabilityTimeRemainingSecs`  `GetProductIDsForBundle`  `GetProductIDsForCategory`
- `GetProductIDsForCategorySection`  `GetProductInfo`  `GetProductSortOrder`  `GetRefundableDecors`
- `GetSectionIDsForCategory`  `GetSpellVisualInfoForMount`  `GetVCProductInfos`  `GetVirtualCurrencyBalance`
- `HasNewProducts`  `IsProductIncludedInAnyBundle`  `IsShop2Enabled`  `OnLegalDisclaimerClicked`
- `OnLegalPersonalizedOptOutClicked`  `OpenCatalogShopInteractionFromHouse`  `OpenCatalogShopInteractionFromShop`  `ProductDisplayedTelemetry`
- `ProductSelectedTelemetry`  `PurchaseProduct`  `RefreshRefundableDecors`  `RefreshVirtualCurrencyBalance`
- `ShouldShowHousingWarning`  `StartHousingVCPurchaseConfirmation`

### C_ChallengeMode  (29 个函数)

- `CanUseKeystoneInCurrentMap`  `ClearKeystone`  `CloseKeystoneFrame`  `GetActiveChallengeMapID`
- `GetActiveKeystoneInfo`  `GetAffixInfo`  `GetChallengeCompletionInfo`  `GetDeathCount`
- `GetDungeonScoreRarityColor`  `GetGuildLeaders`  `GetKeystoneLevelRarityColor`  `GetLeaverPenaltyWarningTimeLeft`
- `GetMapScoreInfo`  `GetMapTable`  `GetMapUIInfo`  `GetOverallDungeonScore`
- `GetPowerLevelDamageHealthMod`  `GetSlottedKeystoneInfo`  `GetSpecificDungeonOverallScoreRarityColor`  `GetSpecificDungeonScoreRarityColor`
- `GetStartTime`  `HasSlottedKeystone`  `IsChallengeModeActive`  `IsChallengeModeResettable`
- `RemoveKeystone`  `RequestLeaders`  `Reset`  `SlotKeystone`
- `StartChallengeMode`

### C_CharacterServices  (23 个函数)

- `ArePaidCharacterTransfersBetweenBnetAccountsEnabled`  `AssignFCMDistribution`  `AssignHCTDistribution`  `AssignNameChangeDistribution`
- `AssignPCTDistribution`  `AssignRaceOrFactionChangeDistribution`  `AssignUpgradeDistribution`  `CapitalizeCharName`
- `GetActiveCharacterUpgradeBoostType`  `GetActiveClassTrialBoostType`  `GetAutomaticBoost`  `GetAutomaticBoostCharacter`
- `GetCharacterServiceDisplayData`  `GetCharacterServiceDisplayDataByVASType`  `GetCharacterServiceDisplayInfo`  `GetHardcoreTransferSuperDistrictDestinations`
- `GetPaidCharacterTransferSuperDistrictDestinations`  `GetVASDistributions`  `HasRequiredBoostForClassTrial`  `HasRequiredBoostForUnrevoke`
- `IsRealmlessRealmSelectionEnabled`  `SetAutomaticBoost`  `SetAutomaticBoostCharacter`

### C_CharacterServicesPublic  (1 个函数)

- `ShouldSeeControlPopup`

### C_ChatBubbles  (1 个函数)

- `GetAllChatBubbles`

### C_ChatInfo  (45 个函数)

- `AreOutgoingAddonChatMessagesRestricted`  `CanPlayerSpeakLanguage`  `CancelEmote`  `DropCautionaryChatMessage`
- `GetChannelInfoFromIdentifier`  `GetChannelRosterInfo`  `GetChannelRuleset`  `GetChannelRulesetForChannelID`
- `GetChannelShortcut`  `GetChannelShortcutForChannelID`  `GetChatLineSenderGUID`  `GetChatLineSenderName`
- `GetChatLineText`  `GetChatTypeName`  `GetClubStreamIDs`  `GetColorForChatType`
- `GetGeneralChannelID`  `GetGeneralChannelLocalID`  `GetMentorChannelID`  `GetNumActiveChannels`
- `GetNumReservedChatWindows`  `GetRegisteredAddonMessagePrefixes`  `InChatMessagingLockdown`  `IsAddonMessagePrefixRegistered`
- `IsChannelRegional`  `IsChannelRegionalForChannelID`  `IsChatLineCensored`  `IsLoggingChat`
- `IsLoggingCombat`  `IsPartyChannelType`  `IsRegionalServiceAvailable`  `IsTimerunningPlayer`
- `IsValidChatLine`  `IsValidCombatFilterName`  `PerformEmote`  `RegisterAddonMessagePrefix`
- `ReplaceIconAndGroupExpressions`  `RequestCanLocalWhisperTarget`  `ResetDefaultZoneChannels`  `SendAddonMessage`
- `SendAddonMessageLogged`  `SendCautionaryChatMessage`  `SendChatMessage`  `SwapChatChannelsByChannelIndex`
- `UncensorChatLine`

### C_ChromieTime  (4 个函数)

- `CloseUI`  `GetChromieTimeExpansionOption`  `GetChromieTimeExpansionOptions`  `SelectChromieTimeOption`

### C_ClassColor  (1 个函数)

- `GetClassColor`

### C_ClassTalents  (31 个函数)

- `CanChangeTalents`  `CanCreateNewConfig`  `CanEditTalents`  `CommitConfig`
- `DeleteConfig`  `GetActiveConfigID`  `GetActiveHeroTalentSpec`  `GetConfigIDsBySpecID`
- `GetHasStarterBuild`  `GetHeroTalentSpecsForClassSpec`  `GetLastSelectedSavedConfigID`  `GetNextStarterBuildPurchase`
- `GetStarterBuildActive`  `GetTraitTreeForSpec`  `HasUnspentHeroTalentPoints`  `HasUnspentTalentPoints`
- `ImportLoadout`  `InitializeViewLoadout`  `IsConfigPopulated`  `LoadConfig`
- `RenameConfig`  `RequestNewConfig`  `SaveConfig`  `SetStarterBuildActive`
- `SetUsesSharedActionBars`  `SwitchToLoadoutByIndex`  `SwitchToLoadoutByName`  `SwitchToSpecializationByIndex`
- `SwitchToSpecializationByName`  `UpdateLastSelectedSavedConfigID`  `ViewLoadout`

### C_ClassTrial  (2 个函数)

- `GetClassTrialLogoutTimeSeconds`  `IsClassTrialCharacter`

### C_ClickBindings  (11 个函数)

- `CanSpellBeClickBound`  `ExecuteBinding`  `GetBindingType`  `GetEffectiveInteractionButton`
- `GetProfileInfo`  `GetStringFromModifiers`  `GetTutorialShown`  `MakeModifiers`
- `ResetCurrentProfile`  `SetProfileByInfo`  `SetTutorialShown`

### C_ClientScene  (1 个函数)

- `IsSceneTypeActive`

### C_Club  (84 个函数)

- `AcceptInvitation`  `AddClubStreamChatChannel`  `AdvanceStreamViewMarker`  `AreMembersReady`
- `AssignMemberRole`  `CanResolvePlayerLocationFromClubMessageData`  `ClearAutoAdvanceStreamViewMarker`  `ClearClubPresenceSubscription`
- `CompareBattleNetDisplayName`  `CreateClub`  `CreateStream`  `CreateTicket`
- `DeclineInvitation`  `DestroyClub`  `DestroyMessage`  `DestroyStream`
- `DestroyTicket`  `DoesAnyCommunityHaveUnreadMessages`  `DoesCommunityHaveMembersOfTheOppositeFaction`  `EditClub`
- `EditMessage`  `EditStream`  `Flush`  `FocusCommunityStreams`
- `FocusMembers`  `FocusStream`  `GetAssignableRoles`  `GetAvatarIdList`
- `GetClubCapacity`  `GetClubInfo`  `GetClubLimits`  `GetClubMembers`
- `GetClubPrivileges`  `GetClubStreamNotificationSettings`  `GetCommunityNameResultText`  `GetGuildClubId`
- `GetInfoFromLastCommunityChatLine`  `GetInvitationCandidates`  `GetInvitationInfo`  `GetInvitationsForClub`
- `GetInvitationsForSelf`  `GetLastTicketResponse`  `GetMemberInfo`  `GetMemberInfoForSelf`
- `GetMessageInfo`  `GetMessageRanges`  `GetMessagesBefore`  `GetMessagesInRange`
- `GetStreamInfo`  `GetStreamViewMarker`  `GetStreams`  `GetSubscribedClubs`
- `GetTickets`  `IsAccountMuted`  `IsBeginningOfStream`  `IsEnabled`
- `IsRestricted`  `IsSubscribedToStream`  `KickMember`  `LeaveClub`
- `RedeemTicket`  `RequestInvitationsForClub`  `RequestMoreMessagesBefore`  `RequestTicket`
- `RequestTickets`  `RevokeInvitation`  `SendBattleTagFriendRequest`  `SendCharacterInvitation`
- `SendInvitation`  `SendMessage`  `SendTitleFriendRequest`  `SetAutoAdvanceStreamViewMarker`
- `SetAvatarTexture`  `SetClubMemberNote`  `SetClubPresenceSubscription`  `SetClubStreamNotificationSettings`
- `SetCommunityID`  `SetFavorite`  `SetSocialQueueingEnabled`  `ShouldAllowClubType`
- `UnfocusAllStreams`  `UnfocusMembers`  `UnfocusStream`  `ValidateText`

### C_ClubFinder  (55 个函数)

- `ApplicantAcceptClubInvite`  `ApplicantDeclineClubInvite`  `CancelMembershipRequest`  `CheckAllPlayerApplicantSettings`
- `ClearAllFinderCache`  `ClearClubApplicantsCache`  `ClearClubFinderPostingsCache`  `DoesPlayerBelongToClubFromClubGUID`
- `GetClubFinderDisableReason`  `GetClubRecruitmentSettings`  `GetClubTypeFromFinderGUID`  `GetFocusIndexFromFlag`
- `GetPlayerApplicantLocaleFlags`  `GetPlayerApplicantSettings`  `GetPlayerClubApplicationStatus`  `GetPlayerSettingsFocusFlagsSelectedCount`
- `GetPostingIDFromClubFinderGUID`  `GetRecruitingClubInfoFromClubID`  `GetRecruitingClubInfoFromFinderGUID`  `GetStatusOfPostingFromClubId`
- `GetTotalMatchingCommunityListSize`  `GetTotalMatchingGuildListSize`  `HasAlreadyAppliedToLinkedPosting`  `HasPostingBeenDelisted`
- `IsCommunityFinderEnabled`  `IsEnabled`  `IsListingEnabledFromFlags`  `IsPostingBanned`
- `IsValidSearchString`  `LookupClubPostingFromClubFinderGUID`  `PlayerGetClubInvitationList`  `PlayerRequestPendingClubsList`
- `PlayerReturnPendingCommunitiesList`  `PlayerReturnPendingGuildsList`  `PostClub`  `RequestApplicantList`
- `RequestClubsList`  `RequestMembershipToClub`  `RequestNextCommunityPage`  `RequestNextGuildPage`
- `RequestPostingInformationFromClubId`  `RequestSubscribedClubPostingIDs`  `ResetClubPostingMapCache`  `RespondToApplicant`
- `ReturnClubApplicantList`  `ReturnMatchingCommunityList`  `ReturnMatchingGuildList`  `ReturnPendingClubApplicantList`
- `SendChatWhisper`  `SetAllRecruitmentSettings`  `SetPlayerApplicantLocaleFlags`  `SetPlayerApplicantSettings`
- `SetRecruitmentLocale`  `SetRecruitmentSettings`  `ShouldShowClubFinder`

### C_ColorOverrides  (6 个函数)

- `ClearColorOverrides`  `GetColorForQuality`  `GetColorOverrideInfo`  `GetDefaultColorForQuality`
- `RemoveColorOverride`  `SetColorOverride`

### C_ColorUtil  (7 个函数)

- `ConvertHSLToHSV`  `ConvertHSVToHSL`  `ConvertHSVToRGB`  `ConvertRGBToHSV`
- `GenerateTextColorCode`  `WrapTextInColor`  `WrapTextInColorCode`

### C_CombatAudioAlert  (16 个函数)

- `AddToKnownTargetingList`  `GetCategoryVoice`  `GetCategoryVolume`  `GetFormatSetting`
- `GetSpeakerSpeed`  `GetSpecSetting`  `GetThrottle`  `IsEnabled`
- `RemoveFromKnownTargetingList`  `SetCategoryVoice`  `SetCategoryVolume`  `SetFormatSetting`
- `SetSpeakerSpeed`  `SetSpecSetting`  `SetThrottle`  `SpeakText`

### C_CombatLog  (11 个函数)

- `ApplyFilterSettings`  `AreFilteredEventsEnabled`  `ClearEntries`  `DoesObjectMatchFilter`
- `GetEntryRetentionTime`  `GetMessageLimit`  `IsCombatLogRestricted`  `RefilterEntries`
- `SetEntryRetentionTime`  `SetFilteredEventsEnabled`  `SetMessageLimit`

### C_CombatText  (3 个函数)

- `GetActiveUnit`  `GetCurrentEventInfo`  `SetActiveUnit`

### C_Commentator  (144 个函数)

- `AddPlayerOverrideName`  `AddTrackedDefensiveAuras`  `AddTrackedOffensiveAuras`  `AreTeamsSwapped`
- `AssignPlayerToTeam`  `AssignPlayersToTeam`  `AssignPlayersToTeamInCurrentInstance`  `CanUseCommentatorCheats`
- `ClearCameraTarget`  `ClearFollowTarget`  `ClearLookAtTarget`  `EnterInstance`
- `ExitInstance`  `FindSpectatedUnit`  `FindTeamNameInCurrentInstance`  `FindTeamNameInDirectory`
- `FlushCommentatorHistory`  `FollowPlayer`  `FollowUnit`  `ForceFollowTransition`
- `GetAdditionalCameraWeight`  `GetAdditionalCameraWeightByToken`  `GetAllPlayerOverrideNames`  `GetCamera`
- `GetCameraCollision`  `GetCameraPosition`  `GetCombatEventInfo`  `GetCommentatorHistory`
- `GetCommentatorMatchDataState`  `GetCurrentMapID`  `GetDampeningPercent`  `GetDistanceBeforeForcedHorizontalConvergence`
- `GetDurationToForceHorizontalConvergence`  `GetExcludeDistance`  `GetHardlockWeight`  `GetHorizontalAngleThresholdToSmooth`
- `GetIndirectSpellID`  `GetInstanceInfo`  `GetLookAtLerpAmount`  `GetMapInfo`
- `GetMatchDuration`  `GetMaxNumPlayersPerTeam`  `GetMaxNumTeams`  `GetMode`
- `GetMsToHoldForHorizontalMovement`  `GetMsToHoldForVerticalMovement`  `GetMsToSmoothHorizontalChange`  `GetMsToSmoothVerticalChange`
- `GetNumMaps`  `GetNumPlayers`  `GetOrCreateSeries`  `GetPlayerAuraInfo`
- `GetPlayerAuraInfoByUnit`  `GetPlayerCooldownInfo`  `GetPlayerCooldownInfoByUnit`  `GetPlayerCrowdControlInfo`
- `GetPlayerCrowdControlInfoByUnit`  `GetPlayerData`  `GetPlayerFlagInfo`  `GetPlayerFlagInfoByUnit`
- `GetPlayerItemCooldownInfo`  `GetPlayerItemCooldownInfoByUnit`  `GetPlayerOverrideName`  `GetPlayerSpellCharges`
- `GetPlayerSpellChargesByUnit`  `GetPositionLerpAmount`  `GetSmoothFollowTransitioning`  `GetSoftlockWeight`
- `GetSpeedFactor`  `GetStartLocation`  `GetTeamColor`  `GetTeamColorByUnit`
- `GetTimeLeftInMatch`  `GetTrackedSpellID`  `GetTrackedSpells`  `GetTrackedSpellsByUnit`
- `GetUnitData`  `GetWargameInfo`  `HasTrackedAuras`  `IsSmartCameraLocked`
- `IsSpectating`  `IsTrackedDefensiveAura`  `IsTrackedOffensiveAura`  `IsTrackedSpell`
- `IsTrackedSpellByUnit`  `IsUsingSmartCamera`  `LookAtPlayer`  `RemoveAllOverrideNames`
- `RemovePlayerOverrideName`  `RequestPlayerCooldownInfo`  `ResetFoVTarget`  `ResetSeriesScores`
- `ResetSettings`  `ResetTrackedAuras`  `SendAddonMessage`  `SendAddonMessageLogged`
- `SetAdditionalCameraWeight`  `SetAdditionalCameraWeightByToken`  `SetBlocklistedAuras`  `SetBlocklistedCooldowns`
- `SetBlocklistedItemCooldowns`  `SetCamera`  `SetCameraCollision`  `SetCameraPosition`
- `SetCheatsEnabled`  `SetCommentatorHistory`  `SetDistanceBeforeForcedHorizontalConvergence`  `SetDurationToForceHorizontalConvergence`
- `SetExcludeDistance`  `SetFollowCameraSpeeds`  `SetHardlockWeight`  `SetHorizontalAngleThresholdToSmooth`
- `SetLookAtLerpAmount`  `SetMapAndInstanceIndex`  `SetMouseDisabled`  `SetMoveSpeed`
- `SetMsToHoldForHorizontalMovement`  `SetMsToHoldForVerticalMovement`  `SetMsToSmoothHorizontalChange`  `SetMsToSmoothVerticalChange`
- `SetPositionLerpAmount`  `SetRequestedDebuffCooldowns`  `SetRequestedDefensiveCooldowns`  `SetRequestedItemCooldowns`
- `SetRequestedOffensiveCooldowns`  `SetSeriesScore`  `SetSeriesScores`  `SetSmartCameraLocked`
- `SetSmoothFollowTransitioning`  `SetSoftlockWeight`  `SetSpeedFactor`  `SetTargetHeightOffset`
- `SetUseSmartCamera`  `SnapCameraLookAtPoint`  `SpellUsesItemCharges`  `StartWargame`
- `SwapTeamSides`  `ToggleCheats`  `UpdateMapInfo`  `UpdatePlayerInfo`
- `ZoomIn`  `ZoomIn_Position`  `ZoomOut`  `ZoomOut_Position`

### C_ConsoleScriptCollection  (4 个函数)

- `GetCollectionDataByID`  `GetCollectionDataByTag`  `GetElements`  `GetScriptData`

### C_Container  (47 个函数)

- `CalculateTotalNumberOfFreeBagSlots`  `ContainerIDToInventoryID`  `ContainerRefundItemPurchase`  `GetBackpackAutosortDisabled`
- `GetBackpackSellJunkDisabled`  `GetBagName`  `GetBagSlotFlag`  `GetBankAutosortDisabled`
- `GetContainerFreeSlots`  `GetContainerItemCooldown`  `GetContainerItemDurability`  `GetContainerItemEquipmentSetInfo`
- `GetContainerItemID`  `GetContainerItemInfo`  `GetContainerItemLink`  `GetContainerItemPurchaseCurrency`
- `GetContainerItemPurchaseInfo`  `GetContainerItemPurchaseItem`  `GetContainerItemQuestInfo`  `GetContainerNumFreeSlots`
- `GetContainerNumSlots`  `GetInsertItemsLeftToRight`  `GetItemCooldown`  `GetMaxArenaCurrency`
- `GetSortBagsRightToLeft`  `HasContainerItem`  `IsBattlePayItem`  `IsContainerFiltered`
- `PickupContainerItem`  `PlayerHasHearthstone`  `SetBackpackAutosortDisabled`  `SetBackpackSellJunkDisabled`
- `SetBagPortraitTexture`  `SetBagSlotFlag`  `SetBankAutosortDisabled`  `SetInsertItemsLeftToRight`
- `SetItemSearch`  `SetSortBagsRightToLeft`  `ShowContainerSellCursor`  `SocketContainerItem`
- `SortAccountBankBags`  `SortBags`  `SortBank`  `SortBankBags`
- `SplitContainerItem`  `UseContainerItem`  `UseHearthstone`

### C_ContentTracking  (18 个函数)

- `GetBestMapForTrackable`  `GetCollectableSourceTrackingEnabled`  `GetCollectableSourceTypes`  `GetCurrentTrackingTarget`
- `GetEncounterTrackingInfo`  `GetNextWaypointForTrackable`  `GetObjectiveText`  `GetTitle`
- `GetTrackablesOnMap`  `GetTrackedIDs`  `GetVendorTrackingInfo`  `GetWaypointText`
- `IsNavigable`  `IsTrackable`  `IsTracking`  `StartTracking`
- `StopTracking`  `ToggleTracking`

### C_ContributionCollector  (18 个函数)

- `Close`  `Contribute`  `GetActive`  `GetAtlases`
- `GetBuffs`  `GetContributionAppearance`  `GetContributionCollectorsForMap`  `GetContributionResult`
- `GetDescription`  `GetManagedContributionsForCreatureID`  `GetName`  `GetOrderIndex`
- `GetRequiredContributionCurrency`  `GetRequiredContributionItem`  `GetRewardQuestID`  `GetState`
- `HasPendingContribution`  `IsAwaitingRewardQuestData`

### C_CooldownViewer  (7 个函数)

- `GetCooldownViewerCategorySet`  `GetCooldownViewerCooldownInfo`  `GetGroupBuffItems`  `GetLayoutData`
- `GetValidAlertTypes`  `IsCooldownViewerAvailable`  `SetLayoutData`

### C_CovenantCallings  (2 个函数)

- `AreCallingsUnlocked`  `RequestCallings`

### C_CovenantPreview  (2 个函数)

- `CloseFromUI`  `GetCovenantInfoForPlayerChoiceResponseID`

### C_CovenantSanctumUI  (16 个函数)

- `CanAccessReservoir`  `CanDepositAnima`  `DepositAnima`  `EndInteraction`
- `GetAnimaInfo`  `GetCurrentTalentTreeID`  `GetFeatures`  `GetRenownLevel`
- `GetRenownLevels`  `GetRenownRewardsForLevel`  `GetSanctumType`  `GetSoulCurrencies`
- `HasMaximumRenown`  `IsPlayerInRenownCatchUpMode`  `IsWeeklyRenownCapped`  `RequestCatchUpState`

### C_Covenants  (3 个函数)

- `GetActiveCovenantID`  `GetCovenantData`  `GetCovenantIDs`

### C_CraftingOrders  (36 个函数)

- `AreOrderNotesDisabled`  `CalculateCraftingOrderPostingFee`  `CanOrderSkillAbility`  `CancelOrder`
- `ClaimOrder`  `CloseCrafterCraftingOrders`  `CloseCustomerCraftingOrders`  `FulfillOrder`
- `GetClaimedOrder`  `GetCrafterBuckets`  `GetCrafterOrders`  `GetCraftingOrderTime`
- `GetCustomerCategories`  `GetCustomerOptions`  `GetCustomerOrders`  `GetDefaultOrdersSkillLine`
- `GetMyOrders`  `GetNumFavoriteCustomerOptions`  `GetOrderClaimInfo`  `GetPersonalOrdersInfo`
- `HasFavoriteCustomerOptions`  `IsCustomerOptionFavorited`  `ListMyOrders`  `OpenCrafterCraftingOrders`
- `OpenCustomerCraftingOrders`  `OrderCanBeRecrafted`  `ParseCustomerOptions`  `PlaceNewOrder`
- `RejectOrder`  `ReleaseOrder`  `RequestCrafterOrders`  `RequestCustomerOrders`
- `SetCustomerOptionFavorited`  `ShouldShowCraftingOrderTab`  `SkillLineHasOrders`  `UpdateIgnoreList`

### C_CreatureInfo  (8 个函数)

- `GetClassInfo`  `GetCreatureFamilyIDs`  `GetCreatureFamilyInfo`  `GetCreatureID`
- `GetCreatureTypeIDs`  `GetCreatureTypeInfo`  `GetFactionInfo`  `GetRaceInfo`

### C_CurrencyInfo  (43 个函数)

- `CanTransferCurrency`  `DoesCurrentFilterRequireAccountCurrencyData`  `DoesWarModeBonusApply`  `ExpandCurrencyList`
- `FetchCurrencyDataFromAccountCharacters`  `FetchCurrencyTransferTransactions`  `GetAzeriteCurrencyID`  `GetBackpackCurrencyInfo`
- `GetBasicCurrencyInfo`  `GetCoinIcon`  `GetCoinText`  `GetCoinTextureString`
- `GetCostToTransferCurrency`  `GetCurrencyContainerInfo`  `GetCurrencyDescription`  `GetCurrencyFilter`
- `GetCurrencyIDFromLink`  `GetCurrencyInfo`  `GetCurrencyInfoFromLink`  `GetCurrencyLink`
- `GetCurrencyListInfo`  `GetCurrencyListLink`  `GetCurrencyListSize`  `GetDragonIslesSuppliesCurrencyID`
- `GetFactionGrantedByCurrency`  `GetMaxTransferableAmountFromQuantity`  `GetPlayerCurrencyCategoryInfo`  `GetWarResourcesCurrencyID`
- `IsAccountCharacterCurrencyDataReady`  `IsAccountTransferableCurrency`  `IsAccountWideCurrency`  `IsCurrencyContainer`
- `IsCurrencyTransferInProgress`  `IsCurrencyTransferTransactionDataReady`  `PickupCurrency`  `PlayerHasMaxQuantity`
- `PlayerHasMaxWeeklyQuantity`  `RequestCurrencyDataForAccountCharacters`  `RequestCurrencyFromAccountCharacter`  `SetCurrencyBackpack`
- `SetCurrencyBackpackByID`  `SetCurrencyFilter`  `SetCurrencyUnused`

### C_Cursor  (1 个函数)

- `GetCursorItem`

### C_CurveUtil  (5 个函数)

- `CreateColorCurve`  `CreateCurve`  `EvaluateColorFromBoolean`  `EvaluateColorValueFromBoolean`
- `EvaluateGameCurve`

### C_DamageMeter  (8 个函数)

- `GetAvailableCombatSessions`  `GetCombatSessionFromID`  `GetCombatSessionFromType`  `GetCombatSessionSourceFromID`
- `GetCombatSessionSourceFromType`  `GetSessionDurationSeconds`  `IsDamageMeterAvailable`  `ResetAllCombatSessions`

### C_DateAndTime  (11 个函数)

- `AdjustTimeByDays`  `AdjustTimeByMinutes`  `AdjustTimeByMonths`  `CompareCalendarTime`
- `GetCalendarTimeFromEpoch`  `GetCurrentCalendarTime`  `GetSecondsUntilDailyReset`  `GetSecondsUntilWeeklyReset`
- `GetServerTimeLocal`  `GetWeeklyResetStartTime`  `IsDayTime`

### C_DeathInfo  (5 个函数)

- `GetCorpseMapPosition`  `GetDeathReleasePosition`  `GetGraveyardsForMap`  `GetSelfResurrectOptions`
- `UseSelfResurrectOption`

### C_DeathRecap  (4 个函数)

- `GetRecapEvents`  `GetRecapLink`  `GetRecapMaxHealth`  `HasRecapEvents`

### C_Debug  (8 个函数)

- `DashboardIsEnabled`  `FrameXMLDebug`  `GetAllPortLocsForMap`  `GetMapDebugObjects`
- `TeleportToMapDebugObject`  `TeleportToMapLocation`  `ToggleDebugCharInfo`  `ToggleWindDebugMenu`

### C_DelvesUI  (40 个函数)

- `GetActiveDelveTier`  `GetCompanionInfoForActivePlayer`  `GetCreatureDisplayInfoForCompanion`  `GetCurioLink`
- `GetCurioNodeForCompanion`  `GetCurioRarityByTraitCondAccountElementID`  `GetCurrentDelvesSeasonNumber`  `GetDelveEntranceBackgroundWidgetSetID`
- `GetDelveEntranceDescriptionString`  `GetDelveEntranceHeaderString`  `GetDelveEntranceMapID`  `GetDelveEntranceTiers`
- `GetDelveEntranceTitleString`  `GetDelvesAffixSpellsForSeason`  `GetDelvesFactionForSeason`  `GetDelvesMinRequiredLevel`
- `GetFactionForCompanion`  `GetFlavorNodeForCompanion`  `GetFlavorNodeNameForCompanion`  `GetLockedTextForCompanion`
- `GetModelSceneForCompanion`  `GetPlayerCompanionPDEID`  `GetRoleNodeForCompanion`  `GetRoleSubtreeForCompanion`
- `GetTieredEntranceOptionalAffixTraitTreeID`  `GetTieredEntrancePDEID`  `GetTieredEntranceType`  `GetTraitTreeForCompanion`
- `GetUnseenCuriosBySlotType`  `GetWorldTierDifficultyForActivePlayer`  `HasActiveDelve`  `HasActiveLFGLair`
- `HasActiveLair`  `IsDelveEntranceTierEnabled`  `IsEligibleForActiveDelveRewards`  `IsInLair`
- `IsTraitTreeForCompanion`  `RequestPartyEligibilityForDelveTiers`  `SaveSeenCuriosBySlotType`  `SelectDelveEntranceTier`

### C_Discord  (21 个函数)

- `Authorize`  `GetDiscordChannelName`  `GetDiscordUserID`  `GetDiscordUserName`
- `GetDisplayNameType`  `GetGuildLinkStatus`  `GetNumDiscordChannels`  `GetNumDiscordServers`
- `GetServerLinkableChannels`  `GetServerName`  `GuildLink`  `GuildUnlink`
- `IsEnabled`  `IsGuildChannelLinked`  `IsGuildSettingSet`  `IsUserOAuthed`
- `IsVoiceEnabled`  `RefreshAuth`  `SetGuildSetting`  `UpdateDiscordServers`
- `UpdateGuildLobby`

### C_DurationUtil  (3 个函数)

- `CreateDuration`  `CreateDurationTextBinding`  `CreateManualClock`

### C_DyeColor  (10 个函数)

- `GetAllDyeColorCategories`  `GetAllDyeColors`  `GetDyeColorCategoryInfo`  `GetDyeColorForItem`
- `GetDyeColorForItemLocation`  `GetDyeColorInfo`  `GetDyeColorsForItem`  `GetDyeColorsForItemLocation`
- `GetDyeColorsInCategory`  `IsDyeColorOwned`

### C_EditMode  (12 个函数)

- `ConvertLayoutInfoToString`  `ConvertStringToLayoutInfo`  `GetAccountSettings`  `GetEditModeDefaultLayout`
- `GetLayouts`  `IsValidLayoutName`  `OnEditModeExit`  `OnLayoutAdded`
- `OnLayoutDeleted`  `SaveLayouts`  `SetAccountSetting`  `SetActiveLayout`

### C_EncodingUtil  (10 个函数)

- `CompressString`  `DecodeBase64`  `DecodeHex`  `DecompressString`
- `DeserializeCBOR`  `DeserializeJSON`  `EncodeBase64`  `EncodeHex`
- `SerializeCBOR`  `SerializeJSON`

### C_EncounterEvents  (8 个函数)

- `GetEventColor`  `GetEventInfo`  `GetEventList`  `GetEventSound`
- `HasEventInfo`  `PlayEventSound`  `SetEventColor`  `SetEventSound`

### C_EncounterJournal  (22 个函数)

- `GetBaseDifficultyID`  `GetDungeonEntrancesForMap`  `GetEncounterJournalLink`  `GetEncountersOnMap`
- `GetInstanceForGameMap`  `GetLootInfo`  `GetLootInfoByIndex`  `GetSectionIconFlags`
- `GetSectionInfo`  `GetSlotFilter`  `InitalizeSelectedTier`  `InstanceHasDifficultyID`
- `InstanceHasLoot`  `IsEncounterComplete`  `OnClose`  `OnOpen`
- `ResetSlotFilter`  `SetPreviewMythicPlusLevel`  `SetPreviewPvpTier`  `SetSlotFilter`
- `SetTab`  `StartArathiRPE`

### C_EncounterTimeline  (34 个函数)

- `AddEditModeEvents`  `AddScriptEvent`  `CancelAllScriptEvents`  `CancelEditModeEvents`
- `CancelScriptEvent`  `FinishScriptEvent`  `GetCurrentTime`  `GetEventColor`
- `GetEventCountBySource`  `GetEventHighlightTime`  `GetEventInfo`  `GetEventList`
- `GetEventState`  `GetEventTimeElapsed`  `GetEventTimeRemaining`  `GetEventTimer`
- `GetEventTrack`  `GetSortedEventList`  `GetTrackInfo`  `GetTrackList`
- `GetTrackMaxEventDuration`  `GetTrackType`  `GetViewType`  `HasActiveEvents`
- `HasAnyEvents`  `HasPausedEvents`  `HasVisibleEvents`  `IsEventBlocked`
- `IsFeatureAvailable`  `IsFeatureEnabled`  `PauseScriptEvent`  `ResumeScriptEvent`
- `SetEventIconTextures`  `SetViewType`

### C_EncounterWarnings  (10 个函数)

- `GetColorForSeverity`  `GetEditModeWarningInfo`  `GetPlayCustomSoundsWhenHidden`  `GetSoundKitForSeverity`
- `GetWarningsShown`  `IsFeatureAvailable`  `IsFeatureEnabled`  `PlaySound`
- `SetPlayCustomSoundsWhenHidden`  `SetWarningsShown`

### C_EndOfMatchUI  (1 个函数)

- `GetEndOfMatchDetails`

### C_EquipmentSet  (23 个函数)

- `AssignSpecToEquipmentSet`  `CanUseEquipmentSets`  `ClearIgnoredSlotsForSave`  `CreateEquipmentSet`
- `DeleteEquipmentSet`  `EquipmentSetContainsLockedItems`  `GetEquipmentSetAssignedSpec`  `GetEquipmentSetForSpec`
- `GetEquipmentSetID`  `GetEquipmentSetIDs`  `GetEquipmentSetInfo`  `GetIgnoredSlots`
- `GetItemIDs`  `GetItemLocations`  `GetNumEquipmentSets`  `IgnoreSlotForSave`
- `IsSlotIgnoredForSave`  `ModifyEquipmentSet`  `PickupEquipmentSet`  `SaveEquipmentSet`
- `UnassignEquipmentSetSpec`  `UnignoreSlotForSave`  `UseEquipmentSet`

### C_EventScheduler  (11 个函数)

- `CanShowEvents`  `ClearReminder`  `GetActiveContinentName`  `GetEventUiMapID`
- `GetEventZoneName`  `GetOngoingEvents`  `GetScheduledEvents`  `HasData`
- `HasSavedReminders`  `RequestEvents`  `SetReminder`

### C_EventToastManager  (3 个函数)

- `GetLevelUpDisplayToastsFromLevel`  `GetNextToastToDisplay`  `RemoveCurrentToast`

### C_EventUtils  (2 个函数)

- `IsCallbackEvent`  `IsEventValid`

### C_ExpansionTrial  (2 个函数)

- `OnTrialLevelUpDialogClicked`  `OnTrialLevelUpDialogShown`

### C_ExternalEventURL  (4 个函数)

- `CanShow`  `HasURL`  `IsNew`  `LaunchURL`

### C_Flyout  (6 个函数)

- `FlyoutHasSpell`  `GetFlyoutID`  `GetFlyoutInfo`  `GetFlyoutSlotInfo`
- `GetFlyoutTexture`  `GetNumFlyouts`

### C_FogOfWar  (2 个函数)

- `GetFogOfWarForMap`  `GetFogOfWarInfo`

### C_FrameManager  (1 个函数)

- `GetFrameVisibilityState`

### C_FriendList  (32 个函数)

- `AddFriend`  `AddIgnore`  `AddOrDelIgnore`  `AddOrRemoveFriend`
- `DelIgnore`  `DelIgnoreByIndex`  `GetFriendInfo`  `GetFriendInfoByIndex`
- `GetIgnoreName`  `GetNumFriends`  `GetNumIgnores`  `GetNumOnlineFriends`
- `GetNumWhoResults`  `GetSelectedFriend`  `GetSelectedIgnore`  `GetWhoInfo`
- `GetWhoRaceFilters`  `IsFriend`  `IsIgnored`  `IsIgnoredByGuid`
- `IsLegacyFriendSystemEnabled`  `IsOnIgnoredList`  `RemoveFriend`  `RemoveFriendByIndex`
- `SendWho`  `SetFriendNotes`  `SetFriendNotesByIndex`  `SetSelectedFriend`
- `SetSelectedIgnore`  `SetWhoToUi`  `ShowFriends`  `SortWho`

### C_FunctionContainers  (1 个函数)

- `CreateCallback`

### C_GamePad  (25 个函数)

- `AddSDLMapping`  `ApplyConfigs`  `AxisIndexToConfigName`  `ButtonBindingToIndex`
- `ButtonIndexToBinding`  `ButtonIndexToConfigName`  `ClearLedColor`  `DeleteConfig`
- `GetActiveDeviceID`  `GetAllConfigIDs`  `GetAllDeviceIDs`  `GetAllowHoverEventsWithFreeLook`
- `GetCombinedDeviceID`  `GetConfig`  `GetDeviceMappedState`  `GetDeviceRawState`
- `GetLedColor`  `GetPowerLevel`  `IsEnabled`  `SetAllowHoverEventsWithFreeLook`
- `SetConfig`  `SetLedColor`  `SetVibration`  `StickIndexToConfigName`
- `StopVibration`

### C_GameRules  (30 个函数)

- `AccountHasSDEnabled`  `AutoConnectToGameModeRealm`  `DoesGameModeHavePromo`  `GetActiveGameMode`
- `GetCurrentEventRealmQueues`  `GetCurrentGameModeDisplayInfo`  `GetCurrentGameModeRecordID`  `GetDisplayedGameModeRecordIDAtIndex`
- `GetForeverExperiencePreset`  `GetGameModeDisplayInfoByRecordID`  `GetGameModeGlueScreenName`  `GetGameModePromoGlobalString`
- `GetGameRuleAsFloat`  `GetGameRuleAsFrameStrata`  `GetNumDisplayedGameModes`  `IsCharacterlessLoginActive`
- `IsClassAllowedForGameMode`  `IsGameModeEnabled`  `IsGameRuleActive`  `IsHardcoreActive`
- `IsMultiActionBarVisibilityForced`  `IsPersonalResourceDisplayEnabled`  `IsPlunderstorm`  `IsSDHDToggleEnabled`
- `IsSelfFoundAllowed`  `IsStandard`  `IsWoWHack`  `SetForeverExperiencePresetPostLogin`
- `SetForeverExperiencePresetPreLogin`  `SetSDHDToggleValue`

### C_GamepadTargeting  (3 个函数)

- `Disable`  `Enable`  `SetFilter`

### C_GamepadUI  (5 个函数)

- `GetFirstGamepadActionBarStorageSlotIndexForActiveStance`  `GetFirstGamepadActionStorageSlotIndex`  `GetFirstGamepadPetActionStorageSlotIndex`  `IsValidGamepadActionStorageSlotIndex`
- `IsValidGamepadPossessBarStorageSlotIndex`

### C_Garrison  (227 个函数)

- `AddFollowerToMission`  `AllowMissionStartAboveSoftCap`  `AreMissionFollowerRequirementsMet`  `AssignFollowerToBuilding`
- `CanGenerateRecruits`  `CanOpenMissionChest`  `CanSetRecruitmentPreference`  `CanSpellTargetFollowerIDWithAddAbility`
- `CanUpgradeGarrison`  `CancelConstruction`  `CastItemSpellOnFollowerAbility`  `CastSpellOnFollower`
- `CastSpellOnFollowerAbility`  `CastSpellOnMission`  `ClearCompleteTalent`  `CloseArchitect`
- `CloseGarrisonTradeskillNPC`  `CloseMissionNPC`  `CloseRecruitmentNPC`  `CloseTalentNPC`
- `CloseTradeskillCrafter`  `GenerateRecruits`  `GetAllBonusAbilityEffects`  `GetAllEncounterThreats`
- `GetAutoCombatDamageClassValues`  `GetAutoMissionBoardState`  `GetAutoMissionEnvironmentEffect`  `GetAutoMissionTargetingInfo`
- `GetAutoMissionTargetingInfoForSpell`  `GetAutoTroops`  `GetAvailableMissions`  `GetAvailableRecruits`
- `GetBasicMissionInfo`  `GetBuffedFollowersForMission`  `GetBuildingInfo`  `GetBuildingLockInfo`
- `GetBuildingSizes`  `GetBuildingSpecInfo`  `GetBuildingTimeRemaining`  `GetBuildingTooltip`
- `GetBuildingUpgradeInfo`  `GetBuildings`  `GetBuildingsForPlot`  `GetBuildingsForSize`
- `GetClassSpecCategoryInfo`  `GetCombatAllyMission`  `GetCombatLogSpellInfo`  `GetCompleteMissions`
- `GetCompleteTalent`  `GetCurrencyTypes`  `GetCurrentCypherEquipmentLevel`  `GetCurrentGarrTalentTreeFriendshipFactionID`
- `GetCurrentGarrTalentTreeID`  `GetCyphersToNextEquipmentLevel`  `GetFollowerAbilities`  `GetFollowerAbilityAtIndex`
- `GetFollowerAbilityAtIndexByID`  `GetFollowerAbilityCounterMechanicInfo`  `GetFollowerAbilityCountersForMechanicTypes`  `GetFollowerAbilityDescription`
- `GetFollowerAbilityIcon`  `GetFollowerAbilityInfo`  `GetFollowerAbilityIsTrait`  `GetFollowerAbilityLink`
- `GetFollowerAbilityName`  `GetFollowerActivationCost`  `GetFollowerAutoCombatSpells`  `GetFollowerAutoCombatStats`
- `GetFollowerBiasForMission`  `GetFollowerClassSpec`  `GetFollowerClassSpecAtlas`  `GetFollowerClassSpecByID`
- `GetFollowerClassSpecName`  `GetFollowerDisplayID`  `GetFollowerInfo`  `GetFollowerInfoForBuilding`
- `GetFollowerIsTroop`  `GetFollowerItemLevelAverage`  `GetFollowerItems`  `GetFollowerLevel`
- `GetFollowerLevelXP`  `GetFollowerLink`  `GetFollowerLinkByID`  `GetFollowerMissionCompleteInfo`
- `GetFollowerMissionTimeLeft`  `GetFollowerMissionTimeLeftSeconds`  `GetFollowerModelItems`  `GetFollowerName`
- `GetFollowerNameByID`  `GetFollowerPortraitIconID`  `GetFollowerPortraitIconIDByID`  `GetFollowerQuality`
- `GetFollowerQualityTable`  `GetFollowerRecentlyGainedAbilityIDs`  `GetFollowerRecentlyGainedTraitIDs`  `GetFollowerShipments`
- `GetFollowerSoftCap`  `GetFollowerSourceTextByID`  `GetFollowerSpecializationAtIndex`  `GetFollowerStatus`
- `GetFollowerTraitAtIndex`  `GetFollowerTraitAtIndexByID`  `GetFollowerTypeByID`  `GetFollowerTypeByMissionID`
- `GetFollowerUnderBiasReason`  `GetFollowerXP`  `GetFollowerXPTable`  `GetFollowerZoneSupportAbilities`
- `GetFollowers`  `GetFollowersSpellsForMission`  `GetFollowersTraitsForMission`  `GetGarrisonInfo`
- `GetGarrisonPlotsInstancesForMap`  `GetGarrisonTalentTreeCurrencyTypes`  `GetGarrisonTalentTreeType`  `GetGarrisonUpgradeCost`
- `GetInProgressMissions`  `GetLandingPageGarrisonType`  `GetLandingPageItems`  `GetLandingPageShipmentCount`
- `GetLandingPageShipmentInfo`  `GetLandingPageShipmentInfoByContainerID`  `GetLooseShipments`  `GetMaxCypherEquipmentLevel`
- `GetMissionBonusAbilityEffects`  `GetMissionCompleteEncounters`  `GetMissionCost`  `GetMissionDeploymentInfo`
- `GetMissionDisplayIDs`  `GetMissionEncounterIconInfo`  `GetMissionLink`  `GetMissionMaxFollowers`
- `GetMissionName`  `GetMissionRewardInfo`  `GetMissionSuccessChance`  `GetMissionTexture`
- `GetMissionTimes`  `GetMissionUncounteredMechanics`  `GetNumActiveFollowers`  `GetNumFollowerActivationsRemaining`
- `GetNumFollowerDailyActivations`  `GetNumFollowers`  `GetNumFollowersForMechanic`  `GetNumFollowersOnMission`
- `GetNumPendingShipments`  `GetNumShipmentCurrencies`  `GetNumShipmentReagents`  `GetOwnedBuildingInfo`
- `GetOwnedBuildingInfoAbbrev`  `GetPartyBuffs`  `GetPartyMentorLevels`  `GetPartyMissionInfo`
- `GetPendingShipmentInfo`  `GetPlots`  `GetPlotsForBuilding`  `GetPossibleFollowersForBuilding`
- `GetRecruitAbilities`  `GetRecruiterAbilityCategories`  `GetRecruiterAbilityList`  `GetRecruitmentPreferences`
- `GetShipDeathAnimInfo`  `GetShipmentContainerInfo`  `GetShipmentItemInfo`  `GetShipmentReagentCurrencyInfo`
- `GetShipmentReagentInfo`  `GetShipmentReagentItemLink`  `GetSpecChangeCost`  `GetTabForPlot`
- `GetTalentInfo`  `GetTalentPointsSpentInTalentTree`  `GetTalentTreeIDsByClassID`  `GetTalentTreeInfo`
- `GetTalentTreeResetInfo`  `GetTalentTreeTalentPointResearchInfo`  `GetTalentUnlockWorldQuest`  `HasAdventures`
- `HasGarrison`  `HasShipyard`  `IsAboveFollowerSoftCap`  `IsAtGarrisonMissionNPC`
- `IsEnvironmentCountered`  `IsFollowerCollected`  `IsFollowerOnCompletedMission`  `IsInvasionAvailable`
- `IsLandingPageMinimapButtonVisible`  `IsMechanicFullyCountered`  `IsOnGarrisonMap`  `IsOnShipmentQuestForNPC`
- `IsOnShipyardMap`  `IsPlayerInGarrison`  `IsTalentConditionMet`  `IsUsingPartyGarrison`
- `IsVisitGarrisonAvailable`  `MarkMissionComplete`  `MissionBonusRoll`  `PlaceBuilding`
- `RecruitFollower`  `RegenerateCombatLog`  `RemoveFollower`  `RemoveFollowerFromBuilding`
- `RemoveFollowerFromMission`  `RenameFollower`  `RequestClassSpecCategoryInfo`  `RequestGarrisonUpgradeable`
- `RequestLandingPageShipmentInfo`  `RequestShipmentCreation`  `RequestShipmentInfo`  `ResearchTalent`
- `RushHealAllFollowers`  `RushHealFollower`  `SearchForFollower`  `SetAutoCombatSpellFastForward`
- `SetBuildingActive`  `SetBuildingSpecialization`  `SetFollowerFavorite`  `SetFollowerInactive`
- `SetRecruitmentPreferences`  `SetUsingPartyGarrison`  `ShouldShowMapTab`  `ShowFollowerNameInErrorMessage`
- `StartMission`  `SwapBuildings`  `TargetSpellHasFollowerItemLevelUpgrade`  `TargetSpellHasFollowerReroll`
- `TargetSpellHasFollowerTemporaryAbility`  `UpgradeBuilding`  `UpgradeGarrison`

### C_GenericWidgetDisplay  (2 个函数)

- `Acknowledge`  `Close`

### C_Glue  (2 个函数)

- `IsFirstLoadThisSession`  `IsOnGlueScreen`

### C_GossipInfo  (20 个函数)

- `CloseGossip`  `ForceGossip`  `GetActiveQuests`  `GetAvailableQuests`
- `GetCompletedOptionDescriptionString`  `GetCustomGossipDescriptionString`  `GetFriendshipReputation`  `GetFriendshipReputationRanks`
- `GetNumActiveQuests`  `GetNumAvailableQuests`  `GetOptionUIWidgetSetsAndTypesByOptionID`  `GetOptions`
- `GetPoiForUiMapID`  `GetPoiInfo`  `GetText`  `RefreshOptions`
- `SelectActiveQuest`  `SelectAvailableQuest`  `SelectOption`  `SelectOptionByIndex`

### C_GuildBank  (1 个函数)

- `IsGuildBankEnabled`

### C_GuildInfo  (39 个函数)

- `AreGuildEventsEnabled`  `CanEditOfficerNote`  `CanSpeakInGuildChat`  `CanViewOfficerNote`
- `Demote`  `Disband`  `GetGuildNewsInfo`  `GetGuildRankOrder`
- `GetGuildTabardInfo`  `GetInfoText`  `GetMOTD`  `GetPreferredPlaySettings`
- `GetPreferredPlaySettingsFeatures`  `GuildControlGetRankFlags`  `GuildRoster`  `Invite`
- `IsDiscordStreamSeparate`  `IsEncounterGuildNewsEnabled`  `IsGuildOfficer`  `IsGuildRankAssignmentAllowed`
- `IsGuildReputationEnabled`  `Leave`  `MemberExistsByName`  `Promote`
- `QueryGuildMemberRecipes`  `QueryGuildMembersForRecipe`  `RemoveFromGuild`  `RequestGuildRename`
- `RequestGuildRenameRefund`  `RequestPreferredPlaySettings`  `RequestRenameNameCheck`  `RequestRenameStatus`
- `SetGuildRankOrder`  `SetInfoText`  `SetLeader`  `SetMOTD`
- `SetNote`  `SetPreferredPlaySettings`  `Uninvite`

### C_Heirloom  (24 个函数)

- `CanHeirloomUpgradeFromPending`  `CreateHeirloom`  `GetClassAndSpecFilters`  `GetCollectedHeirloomFilter`
- `GetHeirloomInfo`  `GetHeirloomItemIDFromDisplayedIndex`  `GetHeirloomItemIDs`  `GetHeirloomLink`
- `GetHeirloomMaxUpgradeLevel`  `GetHeirloomSourceFilter`  `GetNumDisplayedHeirlooms`  `GetNumHeirlooms`
- `GetNumKnownHeirlooms`  `GetUncollectedHeirloomFilter`  `IsItemHeirloom`  `IsPendingHeirloomUpgrade`
- `PlayerHasHeirloom`  `SetClassAndSpecFilters`  `SetCollectedHeirloomFilter`  `SetHeirloomSourceFilter`
- `SetSearch`  `SetUncollectedHeirloomFilter`  `ShouldShowHeirloomHelp`  `UpgradeHeirloom`

### C_HeirloomInfo  (8 个函数)

- `AreAllCollectionFiltersChecked`  `AreAllSourceFiltersChecked`  `HeirloomsAvailable`  `IsHeirloomSourceValid`
- `IsUsingDefaultFilters`  `SetAllCollectionFilters`  `SetAllSourceFilters`  `SetDefaultFilters`

### C_HouseEditor  (10 个函数)

- `ActivateHouseEditorMode`  `EnterHouseEditor`  `GetActiveHouseEditorMode`  `GetHouseEditorAvailability`
- `GetHouseEditorModeAvailability`  `GetHouseEditorPlayerType`  `IsHouseEditorActive`  `IsHouseEditorModeActive`
- `IsHouseEditorStatusAvailable`  `LeaveHouseEditor`

### C_HouseExterior  (23 个函数)

- `CancelActiveExteriorEditing`  `GetCoreFixtureOptionsInfo`  `GetCurrentHouseExteriorSize`  `GetCurrentHouseExteriorType`
- `GetFixtureDebugInfoForGUID`  `GetHouseExteriorSizeOptions`  `GetHouseExteriorTypeOptions`  `GetHoveredFixtureDebugInfo`
- `GetSelectedFixtureDebugInfo`  `GetSelectedFixturePointInfo`  `HasHoveredFixture`  `HasSelectedFixturePoint`
- `IsAnyDecorAttachedToCoreFixture`  `IsAnyDecorAttachedToDoor`  `IsAnyDecorAttachedToHouseExterior`  `IsAnyDecorAttachedToSelectedFixturePoint`
- `IsExteriorDecorHidden`  `RemoveFixtureFromSelectedPoint`  `SelectCoreFixtureOption`  `SelectFixtureOption`
- `SetExteriorDecorHidden`  `SetHouseExteriorSize`  `SetHouseExteriorType`

### C_Housing  (63 个函数)

- `AcceptNeighborhoodOwnership`  `CanEditCharter`  `CanTakeReportScreenshot`  `CreateGuildNeighborhood`
- `CreateNeighborhoodCharter`  `DeclineNeighborhoodOwnership`  `DoesFactionMatchNeighborhood`  `EditNeighborhoodCharter`
- `GetCurrentHouseInfo`  `GetCurrentHouseLevelFavor`  `GetCurrentHouseRefundAmount`  `GetCurrentNeighborhoodGUID`
- `GetHouseLevelFavorForLevel`  `GetHouseLevelRewardsForLevel`  `GetHousingAccessFlags`  `GetMaxHouseLevel`
- `GetNeighborhoodTextureSuffix`  `GetOthersOwnedHouses`  `GetPlayerOwnedHouses`  `GetTrackedHouseGuid`
- `GetUIMapIDForNeighborhood`  `GetVisitCooldownInfo`  `HasHousingExpansionAccess`  `HouseFinderDeclineNeighborhoodInvitation`
- `HouseFinderIgnoreNeighborhood`  `HouseFinderRequestNeighborhoods`  `HouseFinderRequestReservationAndPort`  `IsHousingMarketCartFullRemoveEnabled`
- `IsHousingMarketEnabled`  `IsHousingMarketShopEnabled`  `IsHousingServiceEnabled`  `IsInsideHouse`
- `IsInsideHouseOrPlot`  `IsInsideOwnHouse`  `IsInsideOwnedHouse`  `IsInsideOwnedHouseOrPlot`
- `IsInsideOwnedPlot`  `IsInsidePlot`  `IsOnNeighborhoodMap`  `LeaveHouse`
- `OnCharterConfirmationAccepted`  `OnCharterConfirmationClosed`  `OnCreateCharterNeighborhoodClosed`  `OnCreateGuildNeighborhoodClosed`
- `OnHouseFinderClickPlot`  `OnRequestSignatureClicked`  `OnSignCharterClicked`  `RelinquishHouse`
- `RequestCurrentHouseInfo`  `RequestHouseFinderNeighborhoodData`  `RequestPlayerCharacterList`  `ResetHouse`
- `ReturnAfterVisitingHouse`  `SaveHouseSettings`  `SearchBNetFriendNeighborhoods`  `SearchBNetFriendNeighborhoodsByID`
- `SetTrackedHouseGuid`  `StartTutorial`  `TeleportHome`  `TryRenameNeighborhood`
- `ValidateCreateGuildNeighborhoodSize`  `ValidateNeighborhoodName`  `VisitHouse`

### C_HousingBasicMode  (22 个函数)

- `CancelActiveEditing`  `CommitDecorMovement`  `CommitHouseExteriorPosition`  `FinishPlacingNewDecor`
- `GetHoveredDecorInfo`  `GetSelectedDecorInfo`  `IsDecorSelected`  `IsFreePlaceEnabled`
- `IsGridSnapEnabled`  `IsGridVisible`  `IsHouseExteriorHovered`  `IsHouseExteriorSelected`
- `IsHoveringDecor`  `IsPlacingNewDecor`  `RemoveSelectedDecor`  `RotateDecor`
- `RotateHouseExterior`  `SetFreePlaceEnabled`  `SetGridSnapEnabled`  `SetGridVisible`
- `StartPlacingNewDecor`  `StartPlacingPreviewDecor`

### C_HousingBlueprint  (19 个函数)

- `CanExportRoom`  `CanExportTypeFromCurrentLocation`  `CanImportTypeFromCurrentLocation`  `DeleteBlueprint`
- `ExportBlueprint`  `ExportRoomBlueprint`  `GetBlueprintHyperlink`  `GetBlueprintTypeForCode`
- `GetExportAvailability`  `GetFeatureAvailability`  `GetImportAvailability`  `ImportBlueprint`
- `IsShareCodeValid`  `RenameBlueprint`  `RequestBlueprintCollection`  `RequestBlueprintContents`
- `RequestBlueprintContentsForContext`  `StartImportRoomBlueprint`  `UpdateBlueprintStringFromInput`

### C_HousingCatalog  (37 个函数)

- `CanDestroyEntry`  `CreateCatalogSearcher`  `DeletePreviewCartDecor`  `DestroyEntry`
- `GetAllFilterTagGroups`  `GetAllVariantInfosForEntry`  `GetBundleInfo`  `GetCartSizeLimit`
- `GetCatalogCategoryAndSubcategoryNames`  `GetCatalogCategoryInfo`  `GetCatalogEntryDebugInfoForID`  `GetCatalogEntryInfo`
- `GetCatalogEntryInfoByItem`  `GetCatalogEntryInfoByRecordID`  `GetCatalogEntryRefundTimeStampByRecordID`  `GetCatalogEntryVariantInfo`
- `GetCatalogSubcategoryInfo`  `GetDecorMaxOwnedCount`  `GetDecorTotalOwnedCount`  `GetDestroyableInstanceCount`
- `GetFeaturedBundles`  `GetFeaturedDecor`  `GetFeaturedSmallProducts`  `GetMarketInfoForDecor`
- `HasFeaturedEntries`  `HousingMarketActionAddToCart`  `HousingMarketActionClearCart`  `HousingMarketActionRemoveFromCart`
- `HousingMarketActionViewBundle`  `HousingMarketActionViewInStore`  `IsPreviewCartItemShown`  `PromotePreviewDecor`
- `RequestHousingMarketInfoRefresh`  `RequestHousingMarketRefundInfo`  `SearchCatalogCategories`  `SearchCatalogSubcategories`
- `SetPreviewCartItemShown`

### C_HousingCleanupMode  (3 个函数)

- `GetHoveredDecorInfo`  `IsHoveringDecor`  `RemoveSelectedDecor`

### C_HousingCustomizeMode  (32 个函数)

- `ApplyDyeToSelectedDecor`  `ApplyPetToSelectedDecor`  `ApplyThemeToRoom`  `ApplyThemeToSelectedRoomComponent`
- `ApplyWallpaperToAllWalls`  `ApplyWallpaperToSelectedRoomComponent`  `CancelActiveEditing`  `ClearDyesForSelectedDecor`
- `ClearTargetRoomComponent`  `CommitDyesForSelectedDecor`  `GetHoveredDecorInfo`  `GetHoveredRoomComponentInfo`
- `GetNumDyesToRemoveOnSelectedDecor`  `GetNumDyesToSpendOnSelectedDecor`  `GetPreviewDyesOnSelectedDecor`  `GetRecentlyUsedDyes`
- `GetRecentlyUsedThemeSets`  `GetRecentlyUsedWallpapers`  `GetSelectedDecorInfo`  `GetSelectedDecorPetInfo`
- `GetSelectedRoomComponentInfo`  `GetThemeSetInfo`  `GetWallpapersForRoomComponentType`  `IsDecorSelected`
- `IsHouseExteriorDoorHovered`  `IsHoveringDecor`  `IsHoveringRoomComponent`  `IsRoomComponentSelected`
- `RoomComponentSupportsVariant`  `RoomConnectionSupportsDoorType`  `SetRoomComponentCeilingType`  `SetRoomComponentDoorType`

### C_HousingDecor  (38 个函数)

- `AnyDecorPlacedInRoom`  `CancelActiveEditing`  `CommitDecorMovement`  `EnterPreviewState`
- `ExitPreviewState`  `GetAllMaxPlacementBudgets`  `GetAllPlacedDecor`  `GetAllSpentPlacementBudgets`
- `GetDecorAssignedPetName`  `GetDecorCanAttachPet`  `GetDecorDebugInfoForGUID`  `GetDecorHyperlink`
- `GetDecorIcon`  `GetDecorInstanceInfoForGUID`  `GetDecorName`  `GetHoveredDecorDebugInfo`
- `GetHoveredDecorInfo`  `GetMaxPetPlacementBudget`  `GetMaxPlacementBudget`  `GetNumDecorPlaced`
- `GetNumPreviewDecor`  `GetSelectedDecorDebugInfo`  `GetSelectedDecorInfo`  `GetSpentPetPlacementBudget`
- `GetSpentPlacementBudget`  `HasMaxPlacementBudget`  `IsDecorSelected`  `IsGridVisible`
- `IsHouseExteriorDoorHovered`  `IsHouseExteriorHovered`  `IsHoveringDecor`  `IsModeDisabledForPreviewState`
- `IsPreviewState`  `RemovePlacedDecorEntry`  `RemoveSelectedDecor`  `SetGridVisible`
- `SetPlacedDecorEntryHovered`  `SetPlacedDecorEntrySelected`

### C_HousingExpertMode  (18 个函数)

- `CancelActiveEditing`  `CommitDecorMovement`  `CommitHouseExteriorPosition`  `GetHoveredDecorInfo`
- `GetPrecisionSubmode`  `GetPrecisionSubmodeRestriction`  `GetSelectedDecorInfo`  `IsDecorSelected`
- `IsGridVisible`  `IsHouseExteriorHovered`  `IsHouseExteriorSelected`  `IsHoveringDecor`
- `RemoveSelectedDecor`  `ResetPrecisionChanges`  `SelectNextRotationAxis`  `SetGridVisible`
- `SetPrecisionIncrementingActive`  `SetPrecisionSubmode`

### C_HousingInspectMode  (5 个函数)

- `EnterInspectMode`  `ExitInspectMode`  `GetHoveredDecorGUID`  `IsHoveringDecor`
- `IsInInspectMode`

### C_HousingLayout  (42 个函数)

- `AnyRoomsOnFloor`  `CanSetViewedFloor`  `CancelActiveLayoutEditing`  `ConfirmStairChoice`
- `DeselectFloorplan`  `DeselectRoomOrDoor`  `GetBaseRoomFloor`  `GetHighestOccupiedFloorIndex`
- `GetLowestOccupiedFloorIndex`  `GetNumActiveRooms`  `GetNumFloors`  `GetRoomPlacementBudget`
- `GetRoomPlayerIsIn`  `GetSelectedBlueprintFloorplan`  `GetSelectedDoor`  `GetSelectedFloorplan`
- `GetSelectedRoom`  `GetSelectedStairwellRoomCount`  `GetSpentPlacementBudget`  `GetViewedFloor`
- `HasAnySelections`  `HasRoomPlacementBudget`  `HasSelectedBlueprintFloorplan`  `HasSelectedDoor`
- `HasSelectedFloorplan`  `HasSelectedRoom`  `HasStairs`  `HasValidConnection`
- `IsBaseRoom`  `IsDraggingRoom`  `MoveDraggedRoom`  `MoveLayoutCamera`
- `RemoveRoom`  `RoomHasStairs`  `RotateFocusedRoom`  `RotateRoom`
- `SelectFloorplan`  `SetViewedFloor`  `StartDrag`  `StopDrag`
- `StopDraggingRoom`  `ZoomLayoutCamera`

### C_HousingNeighborhood  (30 个函数)

- `CanReturnAfterVisitingHouse`  `CancelInviteToNeighborhood`  `DemoteToResident`  `GetCornerstoneHouseInfo`
- `GetCornerstoneNeighborhoodInfo`  `GetCornerstonePurchaseMode`  `GetCurrentNeighborhoodTextureSuffix`  `GetDiscountedMovePrice`
- `GetMoveCooldownTime`  `GetNeighborhoodMapData`  `GetNeighborhoodName`  `GetNeighborhoodPlotName`
- `GetPreviousHouseIdentifier`  `HasPermissionToPurchase`  `InvitePlayerToNeighborhood`  `IsNeighborhoodManager`
- `IsNeighborhoodOwner`  `IsPlayerInOtherPlayersPlot`  `IsPlotAvailableForPurchase`  `IsPlotOwnedByPlayer`
- `OnBulletinBoardClosed`  `OnCornerstoneClosed`  `PromoteToManager`  `RequestNeighborhoodInfo`
- `RequestNeighborhoodRoster`  `RequestPendingNeighborhoodInvites`  `TransferNeighborhoodOwnership`  `TryEvictPlayer`
- `TryMoveHouse`  `TryPurchasePlot`

### C_ImmersiveInteraction  (1 个函数)

- `HasImmersiveInteraction`

### C_IncomingSummon  (2 个函数)

- `HasIncomingSummon`  `IncomingSummonStatus`

### C_InputInterfaceStyle  (1 个函数)

- `GetCurrentStyle`

### C_InstanceEncounter  (4 个函数)

- `IsEncounterInProgress`  `IsEncounterLimitingResurrections`  `IsEncounterSuppressingRelease`  `ShouldShowTimelineForEncounter`

### C_InstanceLeaver  (1 个函数)

- `IsPlayerLeaver`

### C_InterfaceFileManifest  (1 个函数)

- `GetInterfaceArtFiles`

### C_Intl  (27 个函数)

- `CompareStrings`  `CreateLocaleContext`  `FindBreaks`  `FindStringMatches`
- `FoldCase`  `FormatCurrency`  `FormatDate`  `FormatDateTime`
- `FormatNumber`  `FormatTime`  `GetCharacterProperties`  `GetCurrencyFractionDigits`
- `GetCurrencyName`  `GetCurrentLocale`  `GetDisplayName`  `GetSortKey`
- `IsNormalized`  `Length`  `Normalize`  `ParseCurrency`
- `ParseNumber`  `SelectPlural`  `ToLower`  `ToTitle`
- `ToUpper`  `TransformLocale`  `Transliterate`

### C_InvasionInfo  (4 个函数)

- `AreInvasionsAvailable`  `GetInvasionForUiMapID`  `GetInvasionInfo`  `GetInvasionTimeLeft`

### C_IslandsQueue  (6 个函数)

- `CloseIslandsQueueScreen`  `GetIslandDifficultyInfo`  `GetIslandsMaxGroupSize`  `GetIslandsWeeklyQuestID`
- `QueueForIsland`  `RequestPreloadRewardData`

### C_Item  (121 个函数)

- `ActionBindsItem`  `BindEnchant`  `CanBeRefunded`  `CanItemTransmogAppearance`
- `CanScrapItem`  `CanViewItemPowers`  `ConfirmBindOnUse`  `ConfirmDeleteItem`
- `ConfirmNoRefundOnUse`  `ConfirmOnUse`  `DeleteItem`  `DoesItemContainSpec`
- `DoesItemExist`  `DoesItemExistByID`  `DoesItemMatchBonusTreeReplacement`  `DoesItemMatchSpellItemCondition`
- `DoesItemMatchTargetEnchantingSpell`  `DoesItemMatchTrackJump`  `DropItemOnUnit`  `EndBoundTradeable`
- `EndRefund`  `EquipItemByName`  `GetAppliedItemTransmogInfo`  `GetBaseItemTransmogInfo`
- `GetCurrentItemLevel`  `GetCurrentItemTransmogInfo`  `GetDelvePreviewItemLink`  `GetDelvePreviewItemQuality`
- `GetDetailedItemLevelInfo`  `GetFirstTriggeredSpellForItem`  `GetItemChildInfo`  `GetItemClassInfo`
- `GetItemConversionOutputIcon`  `GetItemCooldown`  `GetItemCount`  `GetItemCreationContext`
- `GetItemFamily`  `GetItemGUID`  `GetItemGem`  `GetItemGemID`
- `GetItemID`  `GetItemIDByGUID`  `GetItemIDForItemInfo`  `GetItemIcon`
- `GetItemIconByID`  `GetItemInfo`  `GetItemInfoInstant`  `GetItemInventorySlotInfo`
- `GetItemInventorySlotKey`  `GetItemInventoryType`  `GetItemInventoryTypeByID`  `GetItemLearnTransmogSet`
- `GetItemLink`  `GetItemLinkByGUID`  `GetItemLocation`  `GetItemMaxStackSize`
- `GetItemMaxStackSizeByID`  `GetItemName`  `GetItemNameByID`  `GetItemNumAddedSockets`
- `GetItemNumSockets`  `GetItemQuality`  `GetItemQualityByID`  `GetItemQualityColor`
- `GetItemSetInfo`  `GetItemSpecInfo`  `GetItemSpell`  `GetItemStatDelta`
- `GetItemStats`  `GetItemSubClassInfo`  `GetItemUniqueness`  `GetItemUniquenessByID`
- `GetItemUpgradeInfo`  `GetLimitedCurrencyItemInfo`  `GetSetBonusesForSpecializationByItemID`  `GetStackCount`
- `GetWeaponEnchantInfo`  `IsAnimaItemByID`  `IsArtifactPowerItem`  `IsBound`
- `IsBoundToAccountUntilEquip`  `IsConsumableItem`  `IsCorruptedItem`  `IsCosmeticItem`
- `IsCurioItem`  `IsCurrentItem`  `IsDecorItem`  `IsDressableItemByID`
- `IsEquippableItem`  `IsEquippedItem`  `IsEquippedItemType`  `IsHarmfulItem`
- `IsHelpfulItem`  `IsItemBindToAccount`  `IsItemBindToAccountUntilEquip`  `IsItemConduit`
- `IsItemConvertibleAndValidForPlayer`  `IsItemCorrupted`  `IsItemCorruptionRelated`  `IsItemCorruptionResistant`
- `IsItemDataCached`  `IsItemDataCachedByID`  `IsItemGUIDInInventory`  `IsItemInRange`
- `IsItemKeystoneByID`  `IsItemSpecificToPlayerClass`  `IsLocked`  `IsRelicItem`
- `IsUsableItem`  `ItemHasRange`  `LockItem`  `LockItemByGUID`
- `PickupItem`  `ReplaceEnchant`  `ReplaceTradeEnchant`  `ReplaceTradeskillEnchant`
- `RequestLoadItemData`  `RequestLoadItemDataByID`  `UnlockItem`  `UnlockItemByGUID`
- `UseItemByName`

### C_ItemInteraction  (10 个函数)

- `ClearPendingItem`  `CloseUI`  `GetChargeInfo`  `GetItemConversionCurrencyCost`
- `GetItemInteractionInfo`  `GetItemInteractionSpellId`  `InitializeFrame`  `PerformItemInteraction`
- `Reset`  `SetPendingItem`

### C_ItemSocketInfo  (16 个函数)

- `AcceptSockets`  `ClickSocketButton`  `CloseSocketInfo`  `CompleteSocketing`
- `GetCurrUIType`  `GetExistingSocketInfo`  `GetExistingSocketLink`  `GetNewSocketInfo`
- `GetNewSocketLink`  `GetNumSockets`  `GetSocketItemBoundTradeable`  `GetSocketItemInfo`
- `GetSocketItemRefundable`  `GetSocketTypes`  `HasBoundGemProposed`  `IsArtifactRelicItem`

### C_ItemUpgrade  (16 个函数)

- `CanUpgradeItem`  `ClearItemUpgrade`  `CloseItemUpgrade`  `GetHighWatermarkForItem`
- `GetHighWatermarkForSlot`  `GetHighWatermarkSlotForItem`  `GetItemHyperlink`  `GetItemUpgradeCurrentLevel`
- `GetItemUpgradeEffect`  `GetItemUpgradeItemInfo`  `GetItemUpgradePvpItemLevelDeltaValues`  `GetNumItemUpgradeEffects`
- `IsItemBound`  `SetItemUpgradeFromCursorItem`  `SetItemUpgradeFromLocation`  `UpgradeItem`

### C_KeyBindings  (11 个函数)

- `ActivateBindingContext`  `DeactivateBindingContext`  `GetBindingByKey`  `GetBindingContextForAction`
- `GetBindingIndex`  `GetCustomBindingType`  `GetSearchTagsForAction`  `GetTurnStrafeStyle`
- `IsBindingContextActive`  `SetTurnStrafeStyle`  `UpdateTurnStrafeBindingsForCharacter`

### C_LFGInfo  (23 个函数)

- `AreCrossFactionGroupQueuesAllowed`  `CanPlayerUseGroupFinder`  `CanPlayerUseLFD`  `CanPlayerUseLFR`
- `CanPlayerUsePVP`  `CanPlayerUsePremadeGroup`  `CanPlayerUseScenarioFinder`  `ConfirmLfgExpandSearch`
- `DoesActivePartyMeetPremadeLaunchCount`  `DoesCrossFactionQueueRequireFullPremade`  `GetActiveLFGDungeonName`  `GetAllEntriesForCategory`
- `GetDungeonInfo`  `GetLFDLockStates`  `GetLevelUpInstances`  `GetRoleCheckDifficultyDetails`
- `HideNameFromUI`  `IsGroupFinderEnabled`  `IsInLFGFollowerDungeon`  `IsInMatchmadeRaidWithoutRoleRequirements`
- `IsLFDEnabled`  `IsLFGFollowerDungeon`  `IsLFREnabled`

### C_LFGList  (88 个函数)

- `AcceptInvite`  `ApplyToGroup`  `CanActiveEntryUseAutoAccept`  `CanCreateQuestGroup`
- `CanCreateScenarioGroup`  `CancelApplication`  `ClearApplicationTextFields`  `ClearCreationTextFields`
- `ClearSearchResults`  `ClearSearchTextFields`  `ConfirmCensoredActiveEntry`  `CopyActiveEntryInfoToCreationFields`
- `CreateListing`  `CreateScenarioListing`  `DeclineApplicant`  `DeclineInvite`
- `DoesCensoredTextMatch`  `DoesEntryTitleMatchPrebuiltTitle`  `GetActiveEntryInfo`  `GetActivityFullName`
- `GetActivityGroupInfo`  `GetActivityIDForQuestID`  `GetActivityInfoExpensive`  `GetActivityInfoTable`
- `GetAdvancedFilter`  `GetApplicantBestDungeonScore`  `GetApplicantDungeonScoreForListing`  `GetApplicantInfo`
- `GetApplicantMemberInfo`  `GetApplicantMemberStats`  `GetApplicantPvpRatingInfoForListing`  `GetApplicants`
- `GetApplicationInfo`  `GetApplications`  `GetAvailableActivities`  `GetAvailableActivityGroups`
- `GetAvailableCategories`  `GetAvailableLanguageSearchFilter`  `GetAvailableRoles`  `GetDefaultLanguageSearchFilter`
- `GetFilteredSearchResults`  `GetGroupLeaverCountsByRole`  `GetKeystoneForActivity`  `GetLanguageSearchFilter`
- `GetLfgCategoryInfo`  `GetNumApplicants`  `GetNumApplications`  `GetNumInvitedApplicantMembers`
- `GetNumPendingApplicantMembers`  `GetOwnedKeystoneActivityAndGroupAndLevel`  `GetPlaystyleString`  `GetPremadeGroupFinderStyle`
- `GetRoleCheckInfo`  `GetSearchResultEncounterInfo`  `GetSearchResultFriends`  `GetSearchResultInfo`
- `GetSearchResultLeaderInfo`  `GetSearchResultMemberCounts`  `GetSearchResultPlayerInfo`  `GetSearchResults`
- `HasActiveEntryInfo`  `HasActivityList`  `HasSearchResultInfo`  `InviteApplicant`
- `IsCensoredActiveEntryUnresolved`  `IsCurrentlyApplying`  `IsPlayerAuthenticatedForLFG`  `IsPlayerValidForEndgameFieldEdits`
- `IsPremadeGroupFinderEnabled`  `ListingUsesEndgameEditRestrictions`  `RefreshApplicants`  `RemoveApplicant`
- `RemoveListing`  `ReportGroupAsAdvertisement`  `RequestAvailableActivities`  `RevealCensoredActiveEntry`
- `RevealCensoredSearchResult`  `SaveAdvancedFilter`  `SaveLanguageSearchFilter`  `Search`
- `SetApplicantMemberRole`  `SetEntryTitle`  `SetSearchToActivity`  `SetSearchToQuestID`
- `SetSearchToScenarioID`  `UpdateListing`  `ValidateRequiredDungeonScore`  `ValidateRequiredPvpRatingForActivity`

### C_LFGListRoles  (3 个函数)

- `GetRoles`  `GetSavedRoles`  `SetRoles`

### C_LegendaryCrafting  (20 个函数)

- `CloseRuneforgeInteraction`  `CraftRuneforgeLegendary`  `GetRuneforgeItemPreviewInfo`  `GetRuneforgeLegendaryComponentInfo`
- `GetRuneforgeLegendaryCost`  `GetRuneforgeLegendaryCraftSpellID`  `GetRuneforgeLegendaryCurrencies`  `GetRuneforgeLegendaryUpgradeCost`
- `GetRuneforgeModifierInfo`  `GetRuneforgeModifiers`  `GetRuneforgePowerInfo`  `GetRuneforgePowerSlots`
- `GetRuneforgePowers`  `GetRuneforgePowersByClassSpecAndCovenant`  `IsRuneforgeLegendary`  `IsRuneforgeLegendaryMaxLevel`
- `IsUpgradeItemValidForRuneforgeLegendary`  `IsValidRuneforgeBaseItem`  `MakeRuneforgeCraftDescription`  `UpgradeRuneforgeLegendary`

### C_LevelLink  (2 个函数)

- `IsActionLocked`  `IsSpellLocked`

### C_LevelSquish  (2 个函数)

- `ConvertFollowerLevel`  `ConvertPlayerLevel`

### C_LimitedInput  (1 个函数)

- `LimitedInputAllowed`

### C_LobbyMatchmakerInfo  (8 个函数)

- `AbandonQueue`  `EnterQueue`  `GetCurrQueuePlaylistEntry`  `GetCurrQueueState`
- `GetQueueFromMainlineEnabled`  `GetQueueStartTime`  `IsInQueue`  `RespondToQueuePop`

### C_Log  (4 个函数)

- `LogErrorMessage`  `LogMessage`  `LogMessageWithPriority`  `LogWarningMessage`

### C_Loot  (2 个函数)

- `GetLootRollDuration`  `IsLegacyLootModeEnabled`

### C_LootFrame  (1 个函数)

- `TryAutoLoot`

### C_LootHistory  (5 个函数)

- `GetAllEncounterInfos`  `GetInfoForEncounter`  `GetLootHistoryTime`  `GetSortedDropsForEncounter`
- `GetSortedInfoForDrop`

### C_LootJournal  (2 个函数)

- `GetItemSetItems`  `GetItemSets`

### C_LoreText  (1 个函数)

- `RequestLoreTextForCampaignID`

### C_LossOfControl  (5 个函数)

- `GetActiveLossOfControlData`  `GetActiveLossOfControlDataByUnit`  `GetActiveLossOfControlDataCount`  `GetActiveLossOfControlDataCountByUnit`
- `GetActiveLossOfControlDuration`

### C_Macro  (3 个函数)

- `GetMacroName`  `GetSelectedMacroIcon`  `RunMacroText`

### C_Mail  (5 个函数)

- `CanCheckInbox`  `GetCraftingOrderMailInfo`  `HasInboxMoney`  `IsCommandPending`
- `SetOpeningAll`

### C_MajorFactions  (14 个函数)

- `GetCurrentRenownLevel`  `GetMajorFactionData`  `GetMajorFactionIDs`  `GetMajorFactionProgressionInfo`
- `GetMajorFactionRenownInfo`  `GetRenownLevels`  `GetRenownNPCFactionID`  `GetRenownRewardsForLevel`
- `GetTotalReputationForRenownLevel`  `HasMaximumRenown`  `IsMajorFactionHiddenFromExpansionPage`  `IsWeeklyRenownCapped`
- `ShouldDisplayMajorFactionAsJourney`  `ShouldUseJourneyRewardTrack`

### C_Map  (40 个函数)

- `CanSetUserWaypointOnMap`  `ClearUserWaypoint`  `CloseWorldMapInteraction`  `GetAreaInfo`
- `GetBestMapForUnit`  `GetBountySetMaps`  `GetFallbackWorldMapID`  `GetMapArtBackgroundAtlas`
- `GetMapArtHelpTextPosition`  `GetMapArtID`  `GetMapArtLayerTextures`  `GetMapArtLayers`
- `GetMapArtZoneTextPosition`  `GetMapBannersForMap`  `GetMapChildrenInfo`  `GetMapDisplayInfo`
- `GetMapGroupID`  `GetMapGroupMembersInfo`  `GetMapHighlightInfoAtPosition`  `GetMapHighlightPulseInfo`
- `GetMapInfo`  `GetMapInfoAtPosition`  `GetMapLevels`  `GetMapLinksForMap`
- `GetMapPosFromWorldPos`  `GetMapRectOnMap`  `GetMapWorldSize`  `GetPlayerMapPosition`
- `GetUserWaypoint`  `GetUserWaypointFromHyperlink`  `GetUserWaypointHyperlink`  `GetUserWaypointPositionForMap`
- `GetWorldPosFromMapPos`  `HasUserWaypoint`  `IsCityMap`  `IsMapValidForNavBarDropdown`
- `MapHasArt`  `OpenWorldMap`  `RequestPreloadMap`  `SetUserWaypoint`

### C_MapExplorationInfo  (2 个函数)

- `GetExploredAreaIDsAtPosition`  `GetExploredMapTextures`

### C_MerchantFrame  (7 个函数)

- `GetBuybackItemID`  `GetItemInfo`  `GetMerchantCurrencies`  `GetNumJunkItems`
- `IsMerchantItemRefundable`  `IsSellAllJunkEnabled`  `SellAllJunkItems`

### C_Minimap  (23 个函数)

- `CanTrackBattlePets`  `ClearAllTracking`  `ClearMinimapInsetInfo`  `GetDefaultTrackingValue`
- `GetDrawGroundTextures`  `GetNumQuestPOIWorldEffects`  `GetNumTrackingTypes`  `GetPOITextureCoords`
- `GetTrackingFilter`  `GetTrackingInfo`  `GetUiMapID`  `GetViewRadius`
- `IsFilteredOut`  `IsInsideQuestBlob`  `IsRotateMinimapIgnored`  `IsTrackingAccountCompletedQuests`
- `IsTrackingBattlePets`  `IsTrackingHiddenQuests`  `SetDrawGroundTextures`  `SetIgnoreRotateMinimap`
- `SetMinimapInsetInfo`  `SetTracking`  `ShouldUseHybridMinimap`

### C_ModelInfo  (8 个函数)

- `AddActiveModelScene`  `AddActiveModelSceneActor`  `ClearActiveModelScene`  `ClearActiveModelSceneActor`
- `GetModelSceneActorDisplayInfoByID`  `GetModelSceneActorInfoByID`  `GetModelSceneCameraInfoByID`  `GetModelSceneInfoByID`

### C_ModifiedInstance  (1 个函数)

- `GetModifiedInstanceInfoFromMapID`

### C_MountJournal  (50 个函数)

- `ApplyMountEquipment`  `AreMountEquipmentEffectsSuppressed`  `ClearFanfare`  `ClearRecentFanfares`
- `Dismiss`  `GetAllCreatureDisplayIDsForMountID`  `GetAppliedMountEquipmentID`  `GetCollectedDragonridingMounts`
- `GetCollectedFilterSetting`  `GetDisplayedMountAllCreatureDisplayInfo`  `GetDisplayedMountID`  `GetDisplayedMountInfo`
- `GetDisplayedMountInfoExtra`  `GetDynamicFlightModeSpellID`  `GetIsFavorite`  `GetMountAllCreatureDisplayInfoByID`
- `GetMountEquipmentUnlockLevel`  `GetMountFromItem`  `GetMountFromSpell`  `GetMountIDs`
- `GetMountInfoByID`  `GetMountInfoExtraByID`  `GetMountLink`  `GetMountUsabilityByID`
- `GetNumDisplayedMounts`  `GetNumMounts`  `GetNumMountsNeedingFanfare`  `HasDisplayableMount`
- `IsDragonridingUnlocked`  `IsItemMountEquipment`  `IsMountEquipmentApplied`  `IsSourceChecked`
- `IsTypeChecked`  `IsUsingDefaultFilters`  `IsValidSourceFilter`  `IsValidTypeFilter`
- `MountEquipmentAvailable`  `NeedsFanfare`  `Pickup`  `PickupDynamicFlightMode`
- `SetAllSourceFilters`  `SetAllTypeFilters`  `SetCollectedFilterSetting`  `SetDefaultFilters`
- `SetIsFavorite`  `SetSearch`  `SetSourceFilter`  `SetTypeFilter`
- `SummonByID`  `SwapDynamicFlightMode`

### C_MythicPlus  (21 个函数)

- `GetCurrentAffixes`  `GetCurrentSeason`  `GetCurrentSeasonValues`  `GetCurrentUIDisplaySeason`
- `GetEndOfRunGearSequenceLevel`  `GetLastWeeklyBestInformation`  `GetOwnedKeystoneChallengeMapID`  `GetOwnedKeystoneLevel`
- `GetOwnedKeystoneMapID`  `GetRewardLevelForDifficultyLevel`  `GetRewardLevelFromKeystoneLevel`  `GetRunHistory`
- `GetSeasonBestAffixScoreInfoForMap`  `GetSeasonBestForMap`  `GetSeasonBestMythicRatingFromThisExpansion`  `GetWeeklyBestForMap`
- `GetWeeklyChestRewardLevel`  `IsMythicPlusActive`  `RequestCurrentAffixes`  `RequestMapInfo`
- `RequestRewards`

### C_NamePlate  (4 个函数)

- `GetNamePlateForUnit`  `GetNamePlateSize`  `GetNamePlates`  `SetNamePlateSize`

### C_NamePlateManager  (4 个函数)

- `GetNamePlateHitTestInsets`  `IsNamePlateUnitBehindCamera`  `SetNamePlateHitTestInsets`  `SetNamePlateSimplified`

### C_NameUtil  (1 个函数)

- `ReplaceSurnameSeparatorWithLinkSeparator`

### C_Navigation  (7 个函数)

- `GetDistance`  `GetFrame`  `GetNearestPartyMemberToken`  `GetNextWaypointForMap`
- `GetTargetState`  `HasValidScreenPosition`  `WasClampedToScreen`

### C_NeighborhoodInitiative  (20 个函数)

- `AddTrackedInitiativeTask`  `GetActiveNeighborhood`  `GetAvailableHouseXP`  `GetInitiativeActivityLogInfo`
- `GetInitiativeTaskChatLink`  `GetInitiativeTaskInfo`  `GetInitiativeTaskRewardScaling`  `GetNeighborhoodInitiativeInfo`
- `GetRequiredLevel`  `GetTrackedInitiativeTasks`  `IsInitiativeEnabled`  `IsPlayerInNeighborhoodGroup`
- `IsViewingActiveNeighborhood`  `PlayerHasInitiativeAccess`  `PlayerMeetsRequiredLevel`  `RemoveTrackedInitiativeTask`
- `RequestInitiativeActivityLog`  `RequestNeighborhoodInitiativeInfo`  `SetActiveNeighborhood`  `SetViewingNeighborhood`

### C_NewItems  (3 个函数)

- `ClearAll`  `IsNewItem`  `RemoveNewItem`

### C_PaperDollInfo  (21 个函数)

- `AmmoNeeded`  `CanAutoEquipCursorItem`  `CancelTemporaryEnchantment`  `CursorCanGoInSlot`
- `GetArmorEffectiveness`  `GetArmorEffectivenessAgainstTarget`  `GetInspectAzeriteItemEmpoweredChoices`  `GetInspectGuildInfo`
- `GetInspectItemLevel`  `GetInspectRatedBGBlitzData`  `GetInspectRatedBGData`  `GetInspectRatedSoloShuffleData`
- `GetInventorySlotInfo`  `GetInventorySlotInfoForInvSlot`  `GetMinItemLevel`  `GetStaggerPercentage`
- `GetTemporaryEnchantmentInfo`  `IsInventorySlotEnabled`  `IsRangedSlotShown`  `OffhandHasShield`
- `OffhandHasWeapon`

### C_PartyInfo  (55 个函数)

- `AllowedToDoPartyConversion`  `CanFormCrossFactionParties`  `CanInvite`  `CanStartInstanceAbandonVote`
- `ChallengeModeRestrictionsActive`  `ConfirmConvertToRaid`  `ConfirmInviteTravelPass`  `ConfirmInviteUnit`
- `ConfirmLeaveParty`  `ConfirmReadyCheck`  `ConfirmRequestInviteFromUnit`  `ConvertToParty`
- `ConvertToRaid`  `DelveTeleportOut`  `DemoteAssistant`  `DoCountdown`
- `DoReadyCheck`  `GetActiveCategories`  `GetAvailableLootMethods`  `GetInstanceAbandonShutdownTime`
- `GetInstanceAbandonVoteCooldownTime`  `GetInstanceAbandonVoteRequirements`  `GetInstanceAbandonVoteResponse`  `GetInstanceAbandonVoteTime`
- `GetInviteConfirmationInvalidQueues`  `GetInviteReferralInfo`  `GetLootMethod`  `GetLootMethodStyle`
- `GetMinItemLevel`  `GetMinLevel`  `GetNumInstanceAbandonGroupVoteResponses`  `GetRestrictPings`
- `InviteUnit`  `IsChallengeModeActive`  `IsChallengeModeKeystoneOwner`  `IsCrossFactionParty`
- `IsDelveComplete`  `IsDelveInProgress`  `IsGUIDInGroup`  `IsLootMethodAvailable`
- `IsPartyFull`  `IsPartyInJailersTower`  `IsPartyWalkIn`  `IsRaidListEnabled`
- `IsRaidListSupported`  `LeaveParty`  `PromoteToAssistant`  `PromoteToLeader`
- `RequestInviteFromUnit`  `SetEveryoneIsAssistant`  `SetInstanceAbandonVoteResponse`  `SetLootMethod`
- `SetRestrictPings`  `StartInstanceAbandonVote`  `UninviteUnit`

### C_PartyPose  (4 个函数)

- `ExtraAction`  `GetPartyPoseInfoByID`  `GetPartyPoseInfoByMapID`  `HasExtraAction`

### C_PerksActivities  (10 个函数)

- `AddTrackedPerksActivity`  `ClearPerksActivitiesPendingCompletion`  `GetAllPerksActivityTags`  `GetPerksActivitiesInfo`
- `GetPerksActivitiesPendingCompletion`  `GetPerksActivityChatLink`  `GetPerksActivityInfo`  `GetPerksUIThemePrefix`
- `GetTrackedPerksActivities`  `RemoveTrackedPerksActivity`

### C_PerksProgram  (24 个函数)

- `ClearFrozenPerksVendorItem`  `CloseInteraction`  `GetAvailableCategoryIDs`  `GetAvailableVendorItemIDs`
- `GetCategoryInfo`  `GetCurrencyAmount`  `GetDraggedPerksVendorItem`  `GetFrozenPerksVendorItemInfo`
- `GetPendingChestRewards`  `GetPerksProgramItemDisplayInfo`  `GetTimeRemaining`  `GetVendorItemInfo`
- `GetVendorItemInfoRefundTimeLeft`  `IsAttackAnimToggleEnabled`  `IsFrozenPerksVendorItem`  `IsMountSpecialAnimToggleEnabled`
- `ItemSelectedTelemetry`  `PickupPerksVendorItem`  `RequestCartCheckout`  `RequestPendingChestRewards`
- `RequestPurchase`  `RequestRefund`  `ResetHeldItemDragAndDrop`  `SetFrozenPerksVendorItem`

### C_PetBattles  (56 个函数)

- `AcceptPVPDuel`  `AcceptQueuedPVPMatch`  `CanAcceptQueuedPVPMatch`  `CanActivePetSwapOut`
- `CanPetSwapIn`  `CancelPVPDuel`  `ChangePet`  `DeclineQueuedPVPMatch`
- `ForfeitGame`  `GetAbilityEffectInfo`  `GetAbilityInfo`  `GetAbilityInfoByID`
- `GetAbilityProcTurnIndex`  `GetAbilityState`  `GetAbilityStateModification`  `GetActivePet`
- `GetAllEffectNames`  `GetAllStates`  `GetAttackModifier`  `GetAuraInfo`
- `GetBattleState`  `GetBreedQuality`  `GetDisplayID`  `GetForfeitPenalty`
- `GetHealth`  `GetIcon`  `GetLevel`  `GetMaxHealth`
- `GetName`  `GetNumAuras`  `GetNumPets`  `GetPVPMatchmakingInfo`
- `GetPetSpeciesID`  `GetPetType`  `GetPlayerTrapAbility`  `GetPower`
- `GetSelectedAction`  `GetSpeed`  `GetStateValue`  `GetTurnTimeInfo`
- `GetXP`  `IsInBattle`  `IsPlayerNPC`  `IsSkipAvailable`
- `IsTrapAvailable`  `IsWaitingOnOpponent`  `IsWildBattle`  `SetPendingReportBattlePetTarget`
- `SetPendingReportTargetFromUnit`  `ShouldShowPetSelect`  `SkipTurn`  `StartPVPDuel`
- `StartPVPMatchmaking`  `StopPVPMatchmaking`  `UseAbility`  `UseTrap`

### C_PetInfo  (14 个函数)

- `CanPetEatItem`  `GetPetFoodTypes`  `GetPetHappiness`  `GetPetLoyalty`
- `GetPetTalentTree`  `GetPetTamersForMap`  `GetPetTrainingPoints`  `GetPetUIModelSceneID`
- `GetSpellForPetAction`  `IsPetActionPassive`  `IsPetOrderMoveToPending`  `PetAbandon`
- `PetAssistMode`  `PetRename`

### C_PetJournal  (80 个函数)

- `CagePetByID`  `ClearFanfare`  `ClearHoveredBattlePet`  `ClearRecentFanfares`
- `ClearSearchFilter`  `DismissSummonedPet`  `FindPetIDByName`  `GetBattlePetLink`
- `GetDisplayIDByIndex`  `GetDisplayProbabilityByIndex`  `GetNonBattlePetLinkByIndex`  `GetNumCollectedInfo`
- `GetNumDisplays`  `GetNumPetSources`  `GetNumPetTypes`  `GetNumPets`
- `GetNumPetsInJournal`  `GetNumPetsNeedingFanfare`  `GetOwnedBattlePetString`  `GetOwnedPetIDs`
- `GetPetAbilityInfo`  `GetPetAbilityList`  `GetPetAbilityListTable`  `GetPetCooldownByGUID`
- `GetPetInfoByIndex`  `GetPetInfoByItemID`  `GetPetInfoByPetID`  `GetPetInfoBySpeciesID`
- `GetPetInfoTableByPetID`  `GetPetInfoTableBySpeciesID`  `GetPetLoadOutInfo`  `GetPetModelSceneInfoBySpeciesID`
- `GetPetSortParameter`  `GetPetStats`  `GetPetSummonInfo`  `GetPetTeamAverageLevel`
- `GetSearchFilter`  `GetSummonBattlePetCooldown`  `GetSummonRandomFavoritePetGUID`  `GetSummonedPetGUID`
- `HasFavoritePets`  `IsCurrentlySummoned`  `IsFilterChecked`  `IsFindBattleEnabled`
- `IsJournalReadOnly`  `IsJournalUnlocked`  `IsPetSourceChecked`  `IsPetTypeChecked`
- `IsUsingDefaultFilters`  `PetCanBeReleased`  `PetIsCapturable`  `PetIsFavorite`
- `PetIsHurt`  `PetIsLockedForConvert`  `PetIsRevoked`  `PetIsSlotted`
- `PetIsSummonable`  `PetIsTradable`  `PetIsUsable`  `PetNeedsFanfare`
- `PetUsesRandomDisplay`  `PickupPet`  `PickupSummonRandomPet`  `ReleasePetByID`
- `SetAbility`  `SetAllPetSourcesChecked`  `SetAllPetTypesChecked`  `SetCustomName`
- `SetDefaultFilters`  `SetFavorite`  `SetFilterChecked`  `SetHoveredBattlePet`
- `SetPetLoadOutInfo`  `SetPetSortParameter`  `SetPetSourceChecked`  `SetPetTypeFilter`
- `SetSearchFilter`  `SpellTargetBattlePet`  `SummonPetByGUID`  `SummonRandomPet`

### C_PhotoSharing  (11 个函数)

- `BeginAuthorizationFlow`  `ClearAuthorization`  `CompleteAuthorizationFlow`  `GetCropRatio`
- `GetPhotoSharingAuthURL`  `GetStatus`  `IsAuthorized`  `IsEnabled`
- `SetScreenshotPreviewTexture`  `TakePhoto`  `UploadPhotoToService`

### C_Ping  (6 个函数)

- `GetCooldownInfo`  `GetDefaultPingOptions`  `GetTextureKitForType`  `IsPingSystemEnabled`
- `SendMacroPing`  `TogglePingListener`

### C_PlayerChoice  (7 个函数)

- `GetCurrentPlayerChoiceInfo`  `GetNumRerolls`  `GetRemainingTime`  `IsWaitingForPlayerChoiceResponse`
- `OnUIClosed`  `RequestRerollPlayerChoice`  `SendPlayerChoiceResponse`

### C_PlayerInfo  (40 个函数)

- `CanPlayerEnterChromieTime`  `CanPlayerUseAreaLoot`  `CanPlayerUseMountEquipment`  `CanUseItem`
- `GUIDIsPlayer`  `GetAlternateFormInfo`  `GetClass`  `GetContentDifficultyCreatureForPlayer`
- `GetContentDifficultyQuestForPlayer`  `GetDisplayID`  `GetGlidingInfo`  `GetInstancesUnlockedAtLevel`
- `GetName`  `GetNativeDisplayID`  `GetPetStableCreatureDisplayInfoID`  `GetPlayerCharacterData`
- `GetPlayerMythicPlusRatingSummary`  `GetRace`  `GetSex`  `HasAccountInventoryLock`
- `HasVisibleInvSlot`  `IsAccountBankEnabled`  `IsCharacterBankEnabled`  `IsConnected`
- `IsDisplayRaceNative`  `IsExpansionLandingPageUnlockedForPlayer`  `IsMirrorImage`  `IsPlayerEligibleForNPE`
- `IsPlayerEligibleForNPEv2`  `IsPlayerInChromieTime`  `IsPlayerInRPE`  `IsPlayerInTimerunningHeroicWorldTier`
- `IsPlayerNPERestricted`  `IsReturningCharacter`  `IsSelfFoundActive`  `IsTradingPostAvailable`
- `IsTravelersLogAvailable`  `IsTutorialsTabAvailable`  `ShouldDisplaySurname`  `UnitIsSameServer`

### C_PlayerInteractionManager  (8 个函数)

- `ClearInteraction`  `ConfirmationInteraction`  `InteractUnit`  `IsInteractingWithNpcOfType`
- `IsReplacingUnit`  `IsValidNPCInteraction`  `ReopenInteraction`  `ShardTransferConfirm`

### C_PlayerMentorship  (5 个函数)

- `GetMentorLevelRequirement`  `GetMentorRequirements`  `GetMentorshipStatus`  `IsActivePlayerConsideredNewcomer`
- `IsMentorRestricted`

### C_ProfSpecs  (27 个函数)

- `CanRefundPath`  `CanUnlockTab`  `GetChildrenForPath`  `GetConfigIDForSkillLine`
- `GetCurrencyInfoForSkillLine`  `GetDefaultSpecSkillLine`  `GetDescriptionForPath`  `GetDescriptionForPerk`
- `GetEntryIDForPerk`  `GetNewSpecReminderProfName`  `GetPerksForPath`  `GetRootPathForTab`
- `GetSourceTextForPath`  `GetSpecTabIDsForSkillLine`  `GetSpecTabInfo`  `GetSpendCurrencyForPath`
- `GetSpendEntryForPath`  `GetStateForPath`  `GetStateForPerk`  `GetStateForTab`
- `GetTabInfo`  `GetUnlockEntryForPath`  `GetUnlockRankForPerk`  `ShouldShowPointsReminder`
- `ShouldShowPointsReminderForSkillLine`  `ShouldShowSpecTab`  `SkillLineHasSpecialization`

### C_PrototypeDialog  (2 个函数)

- `EnsureRemoved`  `SelectOption`

### C_PvP  (113 个函数)

- `ArePvpTalentsUnlocked`  `AreTrainingGroundsEnabled`  `CanDisplayDeaths`  `CanDisplayHonorableKills`
- `CanPlayerUseRatedPVPUI`  `CanPlayerUseTrainingGroundsUI`  `CanSurrenderArena`  `CanToggleWarMode`
- `CanToggleWarModeInArea`  `DoesMatchOutcomeAffectRating`  `GetActiveBrawlInfo`  `GetActiveMatchBracket`
- `GetActiveMatchDuration`  `GetActiveMatchState`  `GetActiveMatchWinner`  `GetArenaCrowdControlDuration`
- `GetArenaCrowdControlInfo`  `GetArenaRewards`  `GetArenaSkirmishRewards`  `GetAssignedSpecForBattlefieldQueue`
- `GetAvailableBrawlInfo`  `GetBattlefieldFlagPosition`  `GetBattlefieldVehicleInfo`  `GetBattlefieldVehicles`
- `GetBattlegroundInfo`  `GetBrawlRewards`  `GetBrawlSoloRBGMinItemLevel`  `GetCustomVictoryStatID`
- `GetGlobalPvpScalingInfoForSpecID`  `GetHonorRewardInfo`  `GetLevelUpBattlegrounds`  `GetMatchPVPStatColumn`
- `GetMatchPVPStatColumns`  `GetNextHonorLevelForReward`  `GetOutdoorPvPWaitTime`  `GetPVPActiveMatchPersonalRatedInfo`
- `GetPVPActiveRatedMatchDeserterPenalty`  `GetPVPSeasonRewardAchievementID`  `GetPersonalRatedBGBlitzSpecStats`  `GetPersonalRatedSoloShuffleSpecStats`
- `GetPostMatchCurrencyRewards`  `GetPostMatchItemRewards`  `GetPvpTalentsUnlockedLevel`  `GetPvpTierID`
- `GetPvpTierInfo`  `GetRandomBGInfo`  `GetRandomBGRewards`  `GetRandomEpicBGInfo`
- `GetRandomEpicBGRewards`  `GetRandomTrainingGroundArenaRewards`  `GetRandomTrainingGroundBGRewards`  `GetRatedBGRewards`
- `GetRatedSoloRBGMinItemLevel`  `GetRatedSoloRBGRewards`  `GetRatedSoloShuffleMinItemLevel`  `GetRatedSoloShuffleRewards`
- `GetRewardItemLevelsByTierEnum`  `GetScoreInfo`  `GetScoreInfoByPlayerGuid`  `GetSeasonBestInfo`
- `GetSkirmishInfo`  `GetSpecialEventBrawlInfo`  `GetTeamInfo`  `GetTrainingGrounds`
- `GetUIDisplaySeason`  `GetWarModeRewardBonus`  `GetWarModeRewardBonusDefault`  `GetWeeklyChestInfo`
- `GetZonePVPInfo`  `HasArenaSkirmishWinToday`  `HasMatchStarted`  `HasRandomTrainingGroundArenaWinToday`
- `HasRandomTrainingGroundBGWinToday`  `IsActiveBattlefield`  `IsActiveMatchRegistered`  `IsArena`
- `IsBattleground`  `IsBattlegroundEnlistmentBonusActive`  `IsBrawlSoloRBG`  `IsBrawlSoloShuffle`
- `IsInBrawl`  `IsInRatedMatchWithDeserterPenalty`  `IsMatchActive`  `IsMatchComplete`
- `IsMatchConsideredArena`  `IsMatchFactional`  `IsPVPMap`  `IsRatedArena`
- `IsRatedBattleground`  `IsRatedMap`  `IsRatedSoloRBG`  `IsRatedSoloShuffle`
- `IsSoloRBG`  `IsSoloShuffle`  `IsSubZonePVPPOI`  `IsTrainingGroundsArena`
- `IsTrainingGroundsBG`  `IsWarModeActive`  `IsWarModeDesired`  `IsWarModeFeatureEnabled`
- `JoinBattlefield`  `JoinBrawl`  `JoinRandomTrainingGroundArena`  `JoinRandomTrainingGroundBG`
- `JoinRatedBGBlitz`  `JoinTrainingGround`  `RequestCrowdControlSpell`  `SetPVP`
- `SetWarModeDesired`  `StartSoloRBGWarGameByName`  `StartSpectatorSoloRBGWarGame`  `TogglePVP`
- `ToggleWarMode`

### C_QuestHub  (2 个函数)

- `IsAreaPOICurrentlyRelatedToHub`  `IsQuestCurrentlyRelatedToHub`

### C_QuestInfoSystem  (9 个函数)

- `GetQuestClassification`  `GetQuestHasShortExpirationWarning`  `GetQuestLogRewardFavor`  `GetQuestRewardCurrencies`
- `GetQuestRewardSpellInfo`  `GetQuestRewardSpells`  `GetQuestShouldToastCompletion`  `HasQuestRewardCurrencies`
- `HasQuestRewardSpells`

### C_QuestItemUse  (1 个函数)

- `CanUseQuestItemOnObject`

### C_QuestLine  (7 个函数)

- `GetAvailableQuestLines`  `GetForceVisibleQuests`  `GetQuestLineInfo`  `GetQuestLineQuests`
- `IsComplete`  `QuestLineIgnoresAccountCompletedFiltering`  `RequestQuestLinesForMap`

### C_QuestLog  (93 个函数)

- `AbandonQuest`  `AddQuestWatch`  `AddWorldQuestWatch`  `CanAbandonQuest`
- `DoesQuestAwardReputationWithFaction`  `GetAbandonQuest`  `GetAbandonQuestItems`  `GetActivePreyQuest`
- `GetActiveThreatMaps`  `GetAllCompletedQuestIDs`  `GetBountiesForMapID`  `GetBountySetInfoForMapID`
- `GetDistanceSqToQuest`  `GetHeaderIndexForQuest`  `GetInfo`  `GetLogIndexForQuestID`
- `GetMapForQuestPOIs`  `GetMaxNumQuests`  `GetMaxNumQuestsCanAccept`  `GetNextWaypoint`
- `GetNextWaypointForMap`  `GetNextWaypointText`  `GetNumQuestLogEntries`  `GetNumQuestObjectives`
- `GetNumQuestWatches`  `GetNumWorldQuestWatches`  `GetQuestAdditionalHighlights`  `GetQuestDetailsTheme`
- `GetQuestDifficultyLevel`  `GetQuestIDForLogIndex`  `GetQuestIDForQuestWatchIndex`  `GetQuestIDForWorldQuestWatchIndex`
- `GetQuestLogMajorFactionReputationRewards`  `GetQuestLogPortraitGiver`  `GetQuestObjectives`  `GetQuestRewardCurrencies`
- `GetQuestRewardCurrencyInfo`  `GetQuestTagInfo`  `GetQuestTimers`  `GetQuestType`
- `GetQuestWatchType`  `GetQuestsOnMap`  `GetRequiredMoney`  `GetSelectedQuest`
- `GetSuggestedGroupSize`  `GetTimeAllowed`  `GetTitleForLogIndex`  `GetTitleForQuestID`
- `GetTrivialRange`  `GetZoneStoryInfo`  `HasActiveThreats`  `IsAccountQuest`
- `IsComplete`  `IsEliteQuest`  `IsFailed`  `IsImportantQuest`
- `IsMetaQuest`  `IsOnMap`  `IsOnQuest`  `IsPushableQuest`
- `IsQuestBounty`  `IsQuestCalling`  `IsQuestCriteriaForBounty`  `IsQuestDisabledForSession`
- `IsQuestFlaggedCompleted`  `IsQuestFlaggedCompletedOnAccount`  `IsQuestFromContentPush`  `IsQuestInvasion`
- `IsQuestReplayable`  `IsQuestReplayedRecently`  `IsQuestTask`  `IsQuestTrivial`
- `IsRepeatableQuest`  `IsThreatQuest`  `IsUnitOnQuest`  `IsWorldQuest`
- `QuestCanHaveWarModeBonus`  `QuestContainsFirstTimeRepBonusForPlayer`  `QuestHasQuestSessionBonus`  `QuestHasWarModeBonus`
- `QuestIgnoresAccountCompletedFiltering`  `ReadyForTurnIn`  `RemoveQuestWatch`  `RemoveWorldQuestWatch`
- `RequestLoadQuestByID`  `SetAbandonQuest`  `SetMapForQuestPOIs`  `SetSelectedQuest`
- `ShouldDisplayTimeRemaining`  `ShouldShowQuestRewards`  `SortQuestWatches`  `UnitIsRelatedToActiveQuest`
- `UpdateCampaignHeaders`

### C_QuestOffer  (4 个函数)

- `GetHideRequiredItems`  `GetQuestOfferMajorFactionReputationRewards`  `GetQuestRequiredCurrencyInfo`  `GetQuestRewardCurrencyInfo`

### C_QuestSession  (14 个函数)

- `CanStart`  `CanStop`  `Exists`  `GetAvailableSessionCommand`
- `GetPendingCommand`  `GetProposedMaxLevelForSession`  `GetSessionBeginDetails`  `GetSuperTrackedQuest`
- `HasJoined`  `HasPendingCommand`  `RequestSessionStart`  `RequestSessionStop`
- `SendSessionBeginResponse`  `SetQuestIsSuperTracked`

### C_RaidLocks  (4 个函数)

- `GetRedirectedDifficultyID`  `IsEncounterComplete`  `IsRaidLockExtendFeatureEnabled`  `IsRaidLockExtendFeatureSupported`

### C_RecentAllies  (15 个函数)

- `CanSetRecentAllyNote`  `GetRecentAllies`  `GetRecentAllyByFullName`  `GetRecentAllyByGUID`
- `IsInteractionCategoryFilterSupportedForCurrentGameType`  `IsRecentAllyByFullName`  `IsRecentAllyByGUID`  `IsRecentAllyDataReady`
- `IsRecentAllyPinned`  `IsSystemEnabled`  `IsSystemSupported`  `SearchRecentAllies`
- `SetRecentAllyNote`  `SetRecentAllyPinned`  `TryRequestRecentAlliesData`

### C_RecruitAFriend  (16 个函数)

- `CanSummonFriend`  `ClaimActivityReward`  `ClaimNextReward`  `GenerateRecruitmentLink`
- `GetRAFInfo`  `GetRAFSystemInfo`  `GetRecruitActivityRequirementsText`  `GetRecruitInfo`
- `GetSummonFriendCooldown`  `IsRecruitAFriendLinked`  `IsRecruitingEnabled`  `IsSystemEnabled`
- `IsSystemSupported`  `RemoveRAFRecruit`  `RequestUpdatedRecruitmentInfo`  `SummonFriend`

### C_Reincarnation  (4 个函数)

- `GetReincarnatingCharacter`  `IsReincarnating`  `StartReincarnation`  `StopReincarnation`

### C_RemixArtifactUI  (8 个函数)

- `ClearRemixArtifactItem`  `GetAppearanceInfoByID`  `GetArtifactArtInfo`  `GetArtifactItemInfo`
- `GetCurrArtifactItemID`  `GetCurrItemSpecIndex`  `GetCurrTraitTreeID`  `ItemInSlotIsRemixArtifact`

### C_ReportSystem  (12 个函数)

- `CanReportPlayer`  `CanReportPlayerForLanguage`  `GetMajorCategoriesForReportType`  `GetMajorCategoryString`
- `GetMinorCategoriesForReportTypeAndMajorCategory`  `GetMinorCategoryString`  `ReportServerLag`  `ReportStuckInCombat`
- `RequiresScreenshotForReportType`  `SendReport`  `SetScreenshotPreviewTexture`  `TakeReportScreenshot`

### C_Reputation  (27 个函数)

- `AreLegacyReputationsShown`  `CollapseAllFactionHeaders`  `CollapseFactionHeader`  `ExpandAllFactionHeaders`
- `ExpandFactionHeader`  `GetFactionDataByID`  `GetFactionDataByIndex`  `GetFactionParagonInfo`
- `GetGuildFactionData`  `GetGuildRepExpirationTime`  `GetNumFactions`  `GetReputationSortType`
- `GetSelectedFaction`  `GetWatchedFactionData`  `IsAccountWideReputation`  `IsFactionActive`
- `IsFactionParagon`  `IsFactionParagonForCurrentPlayer`  `IsMajorFaction`  `RequestFactionParagonPreloadRewardData`
- `SetFactionActive`  `SetLegacyReputationsShown`  `SetReputationSortType`  `SetSelectedFaction`
- `SetWatchedFactionByID`  `SetWatchedFactionByIndex`  `ToggleFactionAtWar`

### C_ResearchInfo  (1 个函数)

- `GetDigSitesForMap`

### C_RestrictedActions  (3 个函数)

- `CheckAllowProtectedFunctions`  `GetAddOnRestrictionState`  `IsAddOnRestrictionActive`

### C_Roleset  (3 个函数)

- `ApplyRolesetFilters`  `GetActiveAllowedRolesets`  `GetActiveBlockedRolesets`

### C_Scenario  (9 个函数)

- `GetBonusStepRewardQuestID`  `GetBonusSteps`  `GetInfo`  `GetProvingGroundsInfo`
- `GetStepInfo`  `GetSupersededObjectives`  `IsInScenario`  `ShouldShowCriteria`
- `TreatScenarioAsDungeon`

### C_ScenarioInfo  (10 个函数)

- `GetCriteriaInfo`  `GetCriteriaInfoByStep`  `GetDisplayInfo`  `GetJailersTowerTypeString`
- `GetScenarioIconInfo`  `GetScenarioInfo`  `GetScenarioStepInfo`  `GetTieredEntranceActiveSpells`
- `GetUnitCriteriaProgressValues`  `IsTieredEntranceScenario`

### C_ScrappingMachineUI  (11 个函数)

- `CloseScrappingMachine`  `DropPendingScrapItemFromCursor`  `GetCurrentPendingScrapItemLocationByIndex`  `GetScrapSpellID`
- `GetScrappingMachineName`  `HasScrappableItems`  `RemoveAllScrapItems`  `RemoveCurrentScrappingItem`
- `RemoveItemToScrap`  `ScrapItems`  `ValidateScrappingList`

### C_ScriptedAnimations  (1 个函数)

- `GetAllScriptedAnimationEffects`

### C_SeasonInfo  (3 个函数)

- `GetCurrentDisplaySeasonExpansion`  `GetCurrentDisplaySeasonID`  `GetTimeUntilCurrentPVPSeasonEnd`

### C_Secrets  (27 个函数)

- `CanCompareUnitTokens`  `GetPowerTypeSecrecy`  `GetSpellAuraSecrecy`  `GetSpellCastSecrecy`
- `GetSpellCooldownSecrecy`  `HasSecretRestrictions`  `ShouldActionCooldownBeSecret`  `ShouldAurasBeSecret`
- `ShouldCooldownsBeSecret`  `ShouldSpellAuraBeSecret`  `ShouldSpellBookItemCooldownBeSecret`  `ShouldSpellCooldownBeSecret`
- `ShouldTotemSlotBeSecret`  `ShouldTotemSpellBeSecret`  `ShouldUnitAuraIndexBeSecret`  `ShouldUnitAuraInstanceBeSecret`
- `ShouldUnitAuraSlotBeSecret`  `ShouldUnitComparisonBeSecret`  `ShouldUnitHealthMaxBeSecret`  `ShouldUnitIdentityBeSecret`
- `ShouldUnitPowerBeSecret`  `ShouldUnitPowerMaxBeSecret`  `ShouldUnitSpellCastBeSecret`  `ShouldUnitSpellCastingBeSecret`
- `ShouldUnitStatsBeSecret`  `ShouldUnitThreatStateBeSecret`  `ShouldUnitThreatValuesBeSecret`

### C_SettingsUtil  (2 个函数)

- `NotifySettingsLoaded`  `OpenSettingsPanel`

### C_SharedCharacterServices  (10 个函数)

- `GetLastSeenCharacterUpgradePopup`  `GetLastSeenExpansionTrialPopup`  `GetUpgradeDistributions`  `HasFreePromotionalUpgrade`
- `HasSeenFreePromotionalUpgradePopup`  `IsPurchaseIDPendingUpgrade`  `QueryClassTrialBoostResult`  `SetCharacterUpgradePopupSeen`
- `SetExpansionTrialPopupSeen`  `SetPromotionalPopupSeen`

### C_SkillInfo  (8 个函数)

- `AbandonSkill`  `CollapseSkillHeader`  `ExpandSkillHeader`  `GetNumSkillLines`
- `GetSelectedSkill`  `GetSkillLineInfo`  `GetSkillLineInfoByID`  `SetSelectedSkill`

### C_SocialQueue  (10 个函数)

- `GetAllGroups`  `GetConfig`  `GetGroupForPlayer`  `GetGroupInfo`
- `GetGroupMembers`  `GetGroupQueues`  `IsSystemEnabled`  `IsSystemSupported`
- `RequestToJoin`  `SignalToastDisplayed`

### C_SocialRestrictions  (12 个函数)

- `AcknowledgeAgeVerificationRestriction`  `AcknowledgeRegionalChatDisabled`  `CanReceiveChat`  `CanSendChat`
- `IsAgeVerificationRestricted`  `IsAgeVerificationRestrictedMinor`  `IsChatDisabled`  `IsFriendsDisabled`
- `IsMuted`  `IsSilenced`  `IsSquelched`  `SetChatDisabled`

### C_SocialUI  (1 个函数)

- `IsSystemEnabled`

### C_Soulbinds  (39 个函数)

- `ActivateSoulbind`  `CanActivateSoulbind`  `CanModifySoulbind`  `CanResetConduitsInSoulbind`
- `CanSwitchActiveSoulbindTreeBranch`  `CloseUI`  `CommitPendingConduitsInSoulbind`  `FindNodeIDActuallyInstalled`
- `FindNodeIDAppearingInstalled`  `FindNodeIDPendingInstall`  `FindNodeIDPendingUninstall`  `GetActiveSoulbindID`
- `GetConduitCollection`  `GetConduitCollectionCount`  `GetConduitCollectionData`  `GetConduitCollectionDataAtCursor`
- `GetConduitCollectionDataByVirtualID`  `GetConduitDisplayed`  `GetConduitHyperlink`  `GetConduitIDPendingInstall`
- `GetConduitQuality`  `GetConduitRank`  `GetConduitSpellID`  `GetInstalledConduitID`
- `GetNode`  `GetSoulbindData`  `GetSpecsAssignedToSoulbind`  `GetTree`
- `HasAnyInstalledConduitInSoulbind`  `HasAnyPendingConduits`  `HasPendingConduitsInSoulbind`  `IsConduitInstalled`
- `IsConduitInstalledInSoulbind`  `IsItemConduitByItemInfo`  `IsNodePendingModify`  `IsUnselectedConduitPendingInSoulbind`
- `ModifyNode`  `SelectNode`  `UnmodifyNode`

### C_Sound  (6 个函数)

- `GetSoundScaledVolume`  `IsPlaying`  `PlayItemSound`  `PlaySound`
- `PlaySoundWithOptions`  `PlayVocalErrorSound`

### C_SpecializationInfo  (31 个函数)

- `CanPlayerUsePVPTalentUI`  `CanPlayerUseTalentSpecUI`  `CanPlayerUseTalentUI`  `GetActiveSpecGroup`
- `GetAllClassIDs`  `GetAllSelectedPvpTalentIDs`  `GetClassIDFromSpecID`  `GetCombatConfigIDForSpecGroup`
- `GetInspectSelectedPvpTalent`  `GetInspectSpecialization`  `GetNumSpecializationsForClassID`  `GetPvpTalentAlertStatus`
- `GetPvpTalentInfo`  `GetPvpTalentSlotInfo`  `GetPvpTalentSlotUnlockLevel`  `GetPvpTalentUnlockLevel`
- `GetSpecIDs`  `GetSpecialization`  `GetSpecializationInfo`  `GetSpecializationMasterySpells`
- `GetSpellsDisplay`  `GetTalentInfo`  `HasPlayerEarnedATalentPoint`  `IsInitialized`
- `IsPvpTalentLocked`  `IsSpecSelectionEnabled`  `MatchesCurrentSpecSet`  `SetActiveSpecGroup`
- `SetPetSpecialization`  `SetPvpTalentLocked`  `SetSpecialization`

### C_SpectatingUI  (6 个函数)

- `GetSpectateTargetInfo`  `GetSpectatingPlayerSpellItemQuality`  `IsSpectating`  `LeaveSpectateMode`
- `SpectateChange`  `StartSpectating`

### C_Spell  (73 个函数)

- `CancelAutoRepeatSpell`  `CancelItemTempEnchantment`  `CancelSpellByID`  `DoesSpellExist`
- `EnableSpellRangeCheck`  `GetAuraStatChanges`  `GetBaseSpell`  `GetDeadlyDebuffInfo`
- `GetItemCooldown`  `GetItemModifiedAppearancesApplied`  `GetLastCategoryCooldownSource`  `GetMawPowerBorderAtlasBySpellID`
- `GetMawPowerLinkBySpellID`  `GetMawPowerRarityInfoBySpellID`  `GetOverrideSpell`  `GetSchoolString`
- `GetSpellAutoCast`  `GetSpellCastCount`  `GetSpellChargeDuration`  `GetSpellCharges`
- `GetSpellCooldown`  `GetSpellCooldownDuration`  `GetSpellDescription`  `GetSpellDescriptionForItemLocation`
- `GetSpellDisplayCount`  `GetSpellIDForSpellIdentifier`  `GetSpellInfo`  `GetSpellLevelLearned`
- `GetSpellLink`  `GetSpellLossOfControlCooldown`  `GetSpellLossOfControlCooldownDuration`  `GetSpellLossOfControlCooldownInfo`
- `GetSpellMaxCumulativeAuraApplications`  `GetSpellName`  `GetSpellPowerCost`  `GetSpellQueueWindow`
- `GetSpellSkillLineAbilityRank`  `GetSpellSubtext`  `GetSpellTexture`  `GetSpellTradeSkillLink`
- `GetTargetSpellID`  `GetVisibilityInfo`  `IsActiveSpell`  `IsAutoAttackSpell`
- `IsAutoRepeatSpell`  `IsClassTalentSpell`  `IsConsumableSpell`  `IsCurrentSpell`
- `IsExternalDefensive`  `IsPressHoldReleaseSpell`  `IsPriorityAura`  `IsPvPTalentSpell`
- `IsRangedAutoAttackSpell`  `IsSelfBuff`  `IsSpellCrowdControl`  `IsSpellDataCached`
- `IsSpellDisabled`  `IsSpellHarmful`  `IsSpellHelpful`  `IsSpellImportant`
- `IsSpellInRange`  `IsSpellPassive`  `IsSpellUsable`  `PickupSpell`
- `PlaceTargetingSpellAtCursor`  `RequestLoadSpellData`  `SetSpellAutoCastEnabled`  `SpellHasRange`
- `TargetSpellChecksItemCondition`  `TargetSpellIsEnchanting`  `TargetSpellJumpsUpgradeTrack`  `TargetSpellReplacesBonusTree`
- `ToggleSpellAutoCast`

### C_SpellActivationOverlay  (1 个函数)

- `IsSpellOverlayed`

### C_SpellBook  (52 个函数)

- `AbortSpellIntro`  `CastSpellBookItem`  `ContainsAnyDisenchantSpell`  `FindBaseSpellByID`
- `FindFlyoutSlotBySpellID`  `FindSpellBookSlotForSpell`  `FindSpellOverrideByID`  `GetClassSkillLineInfo`
- `GetCurrentLevelSpells`  `GetNumSpellBookSkillLines`  `GetSkillLineIndexByID`  `GetSpellBookItemAutoCast`
- `GetSpellBookItemCastCount`  `GetSpellBookItemChargeDuration`  `GetSpellBookItemCharges`  `GetSpellBookItemCooldown`
- `GetSpellBookItemCooldownDuration`  `GetSpellBookItemDescription`  `GetSpellBookItemInfo`  `GetSpellBookItemLevelLearned`
- `GetSpellBookItemLink`  `GetSpellBookItemLossOfControlCooldown`  `GetSpellBookItemLossOfControlCooldownDuration`  `GetSpellBookItemLossOfControlCooldownInfo`
- `GetSpellBookItemName`  `GetSpellBookItemPowerCost`  `GetSpellBookItemSkillLineIndex`  `GetSpellBookItemTexture`
- `GetSpellBookItemTradeSkillLink`  `GetSpellBookItemType`  `GetSpellBookSkillLineInfo`  `HasPetSpells`
- `IsAutoAttackSpellBookItem`  `IsClassTalentSpellBookItem`  `IsPvPTalentSpellBookItem`  `IsRangedAutoAttackSpellBookItem`
- `IsSpellBookItemHarmful`  `IsSpellBookItemHelpful`  `IsSpellBookItemInRange`  `IsSpellBookItemLooseFlyoutMember`
- `IsSpellBookItemLowRank`  `IsSpellBookItemOffSpec`  `IsSpellBookItemPassive`  `IsSpellBookItemUsable`
- `IsSpellInSpellBook`  `IsSpellKnown`  `IsSpellKnownOrInSpellBook`  `PickupSpellBookItem`
- `SetBarSlotFromIntro`  `SetSpellBookItemAutoCastEnabled`  `SpellBookItemHasRange`  `ToggleSpellBookItemAutoCast`

### C_SpellDiminish  (4 个函数)

- `GetAllSpellDiminishCategories`  `GetSpellDiminishCategoryInfo`  `IsSystemSupported`  `ShouldTrackSpellDiminishCategory`

### C_SplashScreen  (5 个函数)

- `AcknowledgeSplash`  `CanViewSplashScreen`  `RequestLatestSplashScreen`  `SendSplashScreenActionLaunchedTelem`
- `SendSplashScreenCloseTelem`

### C_StableInfo  (17 个函数)

- `BuyStableSlot`  `ClosePetStables`  `GetActivePetList`  `GetAvailablePetSpecInfos`
- `GetNextStableSlotCost`  `GetNumActivePets`  `GetNumStablePets`  `GetNumStableSlots`
- `GetStablePetFoodTypes`  `GetStablePetInfo`  `GetStabledPetList`  `IsAtStableMaster`
- `IsBonusPetSlotAvailable`  `IsPetFavorite`  `PickupStablePet`  `SetPetFavorite`
- `SetPetSlot`

### C_StorePublic  (3 个函数)

- `DoesGroupHavePurchaseableProducts`  `EventStoreUISetShown`  `IsEnabled`

### C_StringUtil  (15 个函数)

- `CreateAbbreviatedNumberFormatter`  `CreateNumericRuleFormatter`  `CreateSecondsFormatter`  `EscapeDecimalNonPrintables`
- `EscapeLuaFormatString`  `EscapeLuaPatterns`  `EscapeQuotedCodes`  `FloorToNearestString`
- `GetDefaultAbbreviationBreakpoints`  `RemoveContiguousSpaces`  `RoundToNearestString`  `StripHyperlinks`
- `StripTextureMarkupForLooseFiles`  `TruncateWhenZero`  `WrapString`

### C_SummonInfo  (7 个函数)

- `CancelSummon`  `ConfirmSummon`  `GetSummonConfirmAreaName`  `GetSummonConfirmSummoner`
- `GetSummonConfirmTimeLeft`  `GetSummonReason`  `IsSummonSkippingStartExperience`

### C_SuperTrack  (21 个函数)

- `ClearAllSuperTracked`  `ClearSuperTrackedContent`  `ClearSuperTrackedMapPin`  `GetHighestPrioritySuperTrackingType`
- `GetNextWaypointForMap`  `GetSuperTrackedContent`  `GetSuperTrackedItemName`  `GetSuperTrackedMapPin`
- `GetSuperTrackedQuestID`  `GetSuperTrackedVignette`  `IsSuperTrackingAnything`  `IsSuperTrackingContent`
- `IsSuperTrackingCorpse`  `IsSuperTrackingMapPin`  `IsSuperTrackingQuest`  `IsSuperTrackingUserWaypoint`
- `SetSuperTrackedContent`  `SetSuperTrackedMapPin`  `SetSuperTrackedQuestID`  `SetSuperTrackedUserWaypoint`
- `SetSuperTrackedVignette`

### C_SwingTimer  (2 个函数)

- `EnableRangeCheck`  `IsTargetWithinSwingRange`

### C_System  (1 个函数)

- `GetFrameStack`

### C_SystemVisibilityManager  (1 个函数)

- `IsSystemVisible`

### C_TTSSettings  (19 个函数)

- `GetChannelEnabled`  `GetCharacterSettingsSaved`  `GetChatTypeEnabled`  `GetSetting`
- `GetSpeechRate`  `GetSpeechVolume`  `GetVoiceOptionID`  `GetVoiceOptionName`
- `MarkCharacterSettingsSaved`  `SetChannelEnabled`  `SetChannelKeyEnabled`  `SetChatTypeEnabled`
- `SetDefaultSettings`  `SetSetting`  `SetSpeechRate`  `SetSpeechVolume`
- `SetVoiceOption`  `SetVoiceOptionName`  `ShouldOverrideMessage`

### C_TalkingHead  (6 个函数)

- `GetConversationsDeferred`  `GetCurrentLineAnimationInfo`  `GetCurrentLineInfo`  `IgnoreCurrentTalkingHead`
- `IsCurrentTalkingHeadIgnored`  `SetConversationsDeferred`

### C_TaskQuest  (12 个函数)

- `DoesMapShowTaskQuestObjectives`  `GetQuestInfoByQuestID`  `GetQuestLocation`  `GetQuestProgressBarInfo`
- `GetQuestTimeLeftMinutes`  `GetQuestTimeLeftSeconds`  `GetQuestUIWidgetSetByType`  `GetQuestZoneID`
- `GetQuestsOnMap`  `GetThreatQuests`  `IsActive`  `RequestPreloadRewardData`

### C_TaxiMap  (3 个函数)

- `GetAllTaxiNodes`  `GetTaxiNodesForMap`  `ShouldMapShowTaxiNodes`

### C_Texture  (11 个函数)

- `ClearTitleIconTexture`  `GetAtlasElementID`  `GetAtlasElements`  `GetAtlasExists`
- `GetAtlasID`  `GetAtlasInfo`  `GetFilenameFromFileDataID`  `GetTitleIconTexture`
- `IsTitleIconTextureReady`  `SetTitleIconTexture`  `SetURLTexture`

### C_Timer  (4 个函数)

- `After`  `NewTicker`  `NewTimedSignalMap`  `NewTimer`

### C_TimerunningUI  (1 个函数)

- `GetActiveTimerunningSeasonID`

### C_TooltipComparison  (3 个函数)

- `CompareItem`  `GetItemComparisonDelta`  `GetItemComparisonInfo`

### C_TooltipInfo  (82 个函数)

- `GetAchievementByID`  `GetAction`  `GetArtifactItem`  `GetArtifactPowerByID`
- `GetAzeriteEssence`  `GetAzeriteEssenceSlot`  `GetAzeritePower`  `GetBackpackToken`
- `GetBagItem`  `GetBagItemChild`  `GetBuybackItem`  `GetCompanionPet`
- `GetConduit`  `GetCurrencyByID`  `GetCurrencyToken`  `GetEnhancedConduit`
- `GetEquipmentSet`  `GetExistingSocketGem`  `GetGuildBankItem`  `GetHeirloomByItemID`
- `GetHyperlink`  `GetInboxItem`  `GetInstanceLockEncountersComplete`  `GetInventoryItem`
- `GetInventoryItemByID`  `GetItemByGUID`  `GetItemByID`  `GetItemByItemModifiedAppearanceID`
- `GetItemInteractionItem`  `GetItemKey`  `GetLFGDungeonReward`  `GetLFGDungeonShortageReward`
- `GetLootCurrency`  `GetLootItem`  `GetLootRollItem`  `GetMerchantCostItem`
- `GetMerchantItem`  `GetMinimapMouseover`  `GetMountBySpellID`  `GetOutfit`
- `GetOwnedItemByID`  `GetPetAction`  `GetPossession`  `GetPvpBrawl`
- `GetPvpTalent`  `GetQuestCurrency`  `GetQuestItem`  `GetQuestLogCurrency`
- `GetQuestLogItem`  `GetQuestLogSpecialItem`  `GetQuestPartyProgress`  `GetRecipeRankInfo`
- `GetRecipeReagentItem`  `GetRecipeResultItem`  `GetRecipeResultItemForOrder`  `GetRuneforgeResultItem`
- `GetSendMailItem`  `GetShapeshift`  `GetSlottedKeystone`  `GetSocketGem`
- `GetSocketedItem`  `GetSocketedRelic`  `GetSpellBookItem`  `GetSpellByID`
- `GetTalent`  `GetTotem`  `GetToyByItemID`  `GetTradePlayerItem`
- `GetTradeTargetItem`  `GetTrainerService`  `GetTraitEntry`  `GetUnit`
- `GetUnitAura`  `GetUnitAuraByAuraInstanceID`  `GetUnitBuff`  `GetUnitBuffByAuraInstanceID`
- `GetUnitDebuff`  `GetUnitDebuffByAuraInstanceID`  `GetUpgradeItem`  `GetWeeklyReward`
- `GetWorldCursor`  `GetWorldLootObject`

### C_ToyBox  (26 个函数)

- `ForceToyRefilter`  `GetCollectedShown`  `GetIsFavorite`  `GetNumFilteredToys`
- `GetNumLearnedDisplayedToys`  `GetNumTotalDisplayedToys`  `GetNumToys`  `GetToyFromIndex`
- `GetToyInfo`  `GetToyLink`  `GetUncollectedShown`  `GetUnusableShown`
- `HasFavorites`  `IsExpansionTypeFilterChecked`  `IsSourceTypeFilterChecked`  `IsToyUsable`
- `PickupToyBoxItem`  `SetAllExpansionTypeFilters`  `SetAllSourceTypeFilters`  `SetCollectedShown`
- `SetExpansionTypeFilter`  `SetFilterString`  `SetIsFavorite`  `SetSourceTypeFilter`
- `SetUncollectedShown`  `SetUnusableShown`

### C_ToyBoxInfo  (6 个函数)

- `ClearFanfare`  `HasAnyToy`  `IsToySourceValid`  `IsUsingDefaultFilters`
- `NeedsFanfare`  `SetDefaultFilters`

### C_TradeInfo  (4 个函数)

- `AddTradeMoney`  `PickupTradeMoney`  `SetTradeMoney`  `ShouldShowTradeOfferWarning`

### C_TradeSkillUI  (146 个函数)

- `AnyRecipeCategoriesFiltered`  `AreAnyInventorySlotsFiltered`  `CanObliterateCursorItem`  `CanStoreEnchantInItem`
- `CanTradeSkillListLink`  `CanTradeSkillShowCraftingUI`  `CancelProfessionRespec`  `CheckRespecNPC`
- `ClearInventorySlotFilter`  `ClearPendingObliterateItem`  `ClearRecipeCategoryFilter`  `ClearRecipeSourceTypeFilter`
- `CloseObliterumForge`  `CloseTradeSkill`  `ConfirmProfessionRespec`  `CraftEnchant`
- `CraftRecipe`  `CraftSalvage`  `DoesRecraftingRecipeAcceptItem`  `DropPendingObliterateItemFromCursor`
- `GetAllFilterableInventorySlots`  `GetAllFilterableInventorySlotsCount`  `GetAllProfessionTradeSkillLines`  `GetAllRecipeIDs`
- `GetBaseProfessionInfo`  `GetCategories`  `GetCategoryInfo`  `GetChildProfessionInfo`
- `GetChildProfessionInfos`  `GetConcentrationCurrencyID`  `GetCraftableCount`  `GetCraftingOperationInfo`
- `GetCraftingOperationInfoForOrder`  `GetCraftingReagentBonusText`  `GetCraftingTargetItems`  `GetDependentReagents`
- `GetEnchantItems`  `GetFactionSpecificOutputItem`  `GetFilterableInventorySlotName`  `GetFilterableInventorySlots`
- `GetFilteredRecipeIDs`  `GetGatheringOperationInfo`  `GetHideUnownedFlags`  `GetItemCraftedQualityByItemInfo`
- `GetItemCraftedQualityInfo`  `GetItemReagentQualityByItemInfo`  `GetItemReagentQualityInfo`  `GetItemSlotModifications`
- `GetItemSlotModificationsForOrder`  `GetObliterateSpellID`  `GetOnlyShowFirstCraftRecipes`  `GetOnlyShowMakeableRecipes`
- `GetOnlyShowSkillUpRecipes`  `GetOriginalCraftRecipeID`  `GetPendingObliterateItemID`  `GetPendingObliterateItemLink`
- `GetProfessionByInventorySlot`  `GetProfessionChildSkillLineID`  `GetProfessionForCursorItem`  `GetProfessionInfoByRecipeID`
- `GetProfessionInfoBySkillLineID`  `GetProfessionInventorySlots`  `GetProfessionNameForSkillLineAbility`  `GetProfessionSkillLineID`
- `GetProfessionSlots`  `GetProfessionSpells`  `GetQualitiesForRecipe`  `GetReagentDifficultyText`
- `GetReagentSlotStatus`  `GetRecipeCooldown`  `GetRecipeDescription`  `GetRecipeInfo`
- `GetRecipeInfoForSkillLineAbility`  `GetRecipeItemLevelFilter`  `GetRecipeItemLink`  `GetRecipeItemNameFilter`
- `GetRecipeItemQualityInfo`  `GetRecipeLink`  `GetRecipeOutputItemData`  `GetRecipeQualityItemIDs`
- `GetRecipeQualityReagentLink`  `GetRecipeRequirements`  `GetRecipeSchematic`  `GetRecipeSourceText`
- `GetRecipesTracked`  `GetRecraftItems`  `GetRecraftRemovalWarnings`  `GetRemainingRecasts`
- `GetSalvagableItemIDs`  `GetShowLearned`  `GetShowUnlearned`  `GetSkillLineForGear`
- `GetSourceTypeFilter`  `GetSubCategories`  `GetTradeSkillDisplayName`  `GetTradeSkillLineForRecipe`
- `GetTradeSkillListLink`  `GetTradeSkillTexture`  `HasFavoriteOrderRecipes`  `IsAnyRecipeFromSource`
- `IsDataSourceChanging`  `IsEnchantTargetValid`  `IsGuildTradeSkillsEnabled`  `IsInventorySlotFiltered`
- `IsNPCCrafting`  `IsNearProfessionSpellFocus`  `IsOriginalCraftRecipeLearned`  `IsRecipeCategoryFiltered`
- `IsRecipeFavorite`  `IsRecipeFirstCraft`  `IsRecipeInBaseSkillLine`  `IsRecipeInSkillLine`
- `IsRecipeProfessionLearned`  `IsRecipeRepeating`  `IsRecipeSearchInProgress`  `IsRecipeSourceTypeFiltered`
- `IsRecipeTracked`  `IsRecraftItemEquipped`  `IsRecraftReagentValid`  `IsRuneforging`
- `IsTradeSkillGuild`  `IsTradeSkillGuildMember`  `IsTradeSkillLinked`  `IsTradeSkillReady`
- `ObliterateItem`  `OpenRecipe`  `OpenTradeSkill`  `RecraftLimitCategoryValid`
- `RecraftRecipe`  `RecraftRecipeForOrder`  `SetInventorySlotFilter`  `SetOnlyShowAvailableForOrders`
- `SetOnlyShowFirstCraftRecipes`  `SetOnlyShowMakeableRecipes`  `SetOnlyShowSkillUpRecipes`  `SetProfessionChildSkillLineID`
- `SetRecipeCategoryFilter`  `SetRecipeFavorite`  `SetRecipeItemLevelFilter`  `SetRecipeItemNameFilter`
- `SetRecipeSourceTypeFilter`  `SetRecipeTracked`  `SetShowLearned`  `SetShowUnlearned`
- `SetSourceTypeFilter`  `StopRecipeRepeat`

### C_Trainer  (3 个函数)

- `GetCategorizeTrainerUI`  `GetTrainerType`  `SetCategorizeTrainerUI`

### C_Traits  (53 个函数)

- `CanEditConfig`  `CanPurchaseRank`  `CanRefundRank`  `CascadeRepurchaseRanks`
- `ClearCascadeRepurchaseHistory`  `CloseTraitSystemInteraction`  `CommitConfig`  `ConfigHasStagedChanges`
- `GenerateImportString`  `GenerateInspectImportString`  `GetConditionInfo`  `GetConfigIDBySystemID`
- `GetConfigIDByTreeID`  `GetConfigInfo`  `GetConfigVariationID`  `GetConfigsByType`
- `GetDefinitionInfo`  `GetEntryInfo`  `GetGroupCurrencyInfo`  `GetGroupDisplayInfoByTreeID`
- `GetIncreasedTraitData`  `GetLoadoutSerializationVersion`  `GetMaxAvailableTraitCurrency`  `GetNodeCost`
- `GetNodeInfo`  `GetStagedChanges`  `GetStagedChangesCost`  `GetSubTreeInfo`
- `GetSystemIDByTreeID`  `GetTraitCurrencyForAchievement`  `GetTraitCurrencyInfo`  `GetTraitDescription`
- `GetTraitSystemFlags`  `GetTraitSystemWidgetSetID`  `GetTreeCurrencyInfo`  `GetTreeHash`
- `GetTreeInfo`  `GetTreeNodes`  `HasValidInspectData`  `IsReadyForCommit`
- `PurchaseAllRanks`  `PurchaseRank`  `RefundAllRanks`  `RefundRank`
- `ResetTree`  `ResetTreeByCurrency`  `RollbackConfig`  `SetSelection`
- `StageConfig`  `TalentTestUnlearnSpells`  `TryPurchaseAllRanks`  `TryPurchaseToNode`
- `TryRefundToNode`

### C_Transmog  (7 个函数)

- `CanHaveSecondaryAppearanceForSlotID`  `ExtractTransmogIDList`  `GetAllSetAppearancesByID`  `GetItemIDForSource`
- `GetSlotForInventoryType`  `GetSlotVisualInfo`  `IsAtTransmogNPC`

### C_TransmogCollection  (84 个函数)

- `AccountCanCollectSource`  `AreAllCollectionTypeFiltersChecked`  `AreAllSourceTypeFiltersChecked`  `CanAppearanceHaveIllusion`
- `ClearNewAppearance`  `ClearSearch`  `DeleteCustomSet`  `EndSearch`
- `GetAllAppearanceSources`  `GetAllFactionsShown`  `GetAllRacesShown`  `GetAppearanceCameraID`
- `GetAppearanceCameraIDBySource`  `GetAppearanceInfoBySource`  `GetAppearanceSourceDrops`  `GetAppearanceSourceInfo`
- `GetAppearanceSources`  `GetArtifactAppearanceStrings`  `GetCategoryAppearances`  `GetCategoryCollectedCount`
- `GetCategoryForItem`  `GetCategoryInfo`  `GetCategoryTotal`  `GetClassFilter`
- `GetCollectedShown`  `GetCustomSetHyperlinkFromItemTransmogInfoList`  `GetCustomSetInfo`  `GetCustomSetItemTransmogInfoList`
- `GetCustomSets`  `GetFallbackWeaponAppearance`  `GetFilteredCategoryCollectedCount`  `GetFilteredCategoryTotal`
- `GetIllusionInfo`  `GetIllusionStrings`  `GetIllusions`  `GetInspectItemTransmogInfoList`
- `GetIsAppearanceFavorite`  `GetItemInfo`  `GetItemTransmogInfoListFromCustomSetHyperlink`  `GetLatestAppearance`
- `GetNumMaxCustomSets`  `GetNumTransmogSources`  `GetPairedArtifactAppearance`  `GetSourceIcon`
- `GetSourceInfo`  `GetSourceItemID`  `GetSourceRequiredHoliday`  `GetUncollectedShown`
- `GetValidAppearanceSourcesForClass`  `HasAnyAppearance`  `HasFavorites`  `IsAppearanceHiddenVisual`
- `IsCategoryValidForItem`  `IsNewAppearance`  `IsSearchDBLoading`  `IsSearchInProgress`
- `IsSourceTypeFilterChecked`  `IsSpellItemEnchantmentHiddenVisual`  `IsUsingDefaultFilters`  `IsValidCustomSetName`
- `IsValidTransmogSource`  `ModifyCustomSet`  `NewCustomSet`  `PlayerCanCollectSource`
- `PlayerHasTransmog`  `PlayerHasTransmogByItemInfo`  `PlayerHasTransmogItemModifiedAppearance`  `PlayerKnowsSource`
- `RenameCustomSet`  `SearchProgress`  `SearchSize`  `SetAllCollectionTypeFilters`
- `SetAllFactionsShown`  `SetAllRacesShown`  `SetAllSourceTypeFilters`  `SetClassFilter`
- `SetCollectedShown`  `SetDefaultFilters`  `SetIsAppearanceFavorite`  `SetSearch`
- `SetSearchAndFilterCategory`  `SetSourceTypeFilter`  `SetUncollectedShown`  `UpdateUsableAppearances`

### C_TransmogOutfitInfo  (69 个函数)

- `AddNewOutfit`  `CanPlayerTransmogSlot`  `ChangeDisplayedOutfit`  `ChangeToOutfit`
- `ChangeViewedOutfit`  `ClearAllPendingSituations`  `ClearAllPendingTransmogs`  `ClearDisplayedOutfit`
- `ClearOutfit`  `CommitAndApplyAllPending`  `CommitOutfitInfo`  `CommitPendingSituations`
- `GetActiveOutfitID`  `GetAllSlotLocationInfo`  `GetAllTransmogOutfitOptionSheatheCategoryInfo`  `GetCollectionInfoForSlotAndOption`
- `GetCurrentlyViewedOutfitID`  `GetEquippedSlotOptionFromTransmogSlot`  `GetIllusionDefaultIMAIDForCollectionType`  `GetItemModifiedAppearanceEffectiveCategory`
- `GetLinkedSlotInfo`  `GetMaxNumberOfTotalOutfitsForSource`  `GetMaxNumberOfUsableOutfits`  `GetNextOutfitCost`
- `GetNumberOfOutfitsUnlockedForSource`  `GetOptionsForSlot`  `GetOutfitInfo`  `GetOutfitInfoByName`
- `GetOutfitInfoByPlayerFacingIndex`  `GetOutfitSituation`  `GetOutfitSituationsEnabled`  `GetOutfitsInfo`
- `GetPendingTransmogCost`  `GetSecondarySlotState`  `GetSetSourcesForSlot`  `GetSlotGroupInfo`
- `GetSourceIDsForSlot`  `GetTransmogOutfitSlotForInventoryType`  `GetTransmogOutfitSlotFromInventorySlot`  `GetUISituationCategoriesAndOptions`
- `GetUnassignedAtlasForSlot`  `GetUnassignedDisplayAtlasForSlot`  `GetViewedOutfitSlotInfo`  `GetWeaponOptionsForSlot`
- `HasPendingOutfitSituations`  `HasPendingOutfitTransmogs`  `InTransmogEvent`  `IsEquippedGearOutfitDisplayed`
- `IsEquippedGearOutfitLocked`  `IsLockedOutfit`  `IsSlotWeaponSlot`  `IsTransmogEnabled`
- `IsUsableDiscountAvailable`  `IsValidTransmogOutfitName`  `PickupOutfit`  `ResetOutfitSituations`
- `RevertPendingTransmog`  `SetOutfitSituationsEnabled`  `SetOutfitToCustomSet`  `SetOutfitToOutfit`
- `SetOutfitToSet`  `SetPendingTransmog`  `SetPendingTransmogSheatheCategory`  `SetSecondarySlotState`
- `SetViewedOptionForSlot`  `SetViewedWeaponOptionForSlot`  `SlotHasSecondary`  `TransmogEventActive`
- `UpdatePendingSituation`

### C_TransmogSets  (42 个函数)

- `ClearLatestSource`  `ClearNewSource`  `ClearSetNewSourcesForSlot`  `GetAllSets`
- `GetAllSourceIDs`  `GetAvailableSets`  `GetBaseSetID`  `GetBaseSets`
- `GetBaseSetsFilter`  `GetCameraIDs`  `GetFilteredBaseSetsCounts`  `GetFullBaseSetsCounts`
- `GetIsFavorite`  `GetLatestSource`  `GetSetInfo`  `GetSetNewSources`
- `GetSetPrimaryAppearances`  `GetSetsContainingSourceID`  `GetSetsFilter`  `GetSourceIDsForSlot`
- `GetSourcesForSlot`  `GetTransmogSetsClassFilter`  `GetUsableSets`  `GetValidBaseSetsCountsForCharacter`
- `GetValidClassForSet`  `GetVariantSets`  `HasAnyValidSets`  `HasAvailableSets`
- `HasUsableSets`  `IsBaseSetCollected`  `IsNewSource`  `IsSetVisible`
- `IsUsingDefaultBaseSetsFilters`  `IsUsingDefaultSetsFilters`  `SetBaseSetsFilter`  `SetDefaultBaseSetsFilters`
- `SetDefaultSetsFilters`  `SetHasNewSources`  `SetHasNewSourcesForSlot`  `SetIsFavorite`
- `SetSetsFilter`  `SetTransmogSetsClassFilter`

### C_Trophy  (9 个函数)

- `MonumentChangeAppearanceToTrophyID`  `MonumentCloseMonumentUI`  `MonumentGetCount`  `MonumentGetSelectedTrophyID`
- `MonumentGetTrophyInfoByIndex`  `MonumentLoadList`  `MonumentLoadSelectedTrophyID`  `MonumentRevertAppearanceToSaved`
- `MonumentSaveSelection`

### C_Tutorial  (4 个函数)

- `AbandonTutorialArea`  `GetCombatEventInfo`  `ReturnToTutorialArea`  `SendTutorialStartButtonTelem`

### C_UI  (7 个函数)

- `DoesAnyDisplayHaveNotch`  `GetTopLeftNotchSafeRegion`  `GetTopRightNotchSafeRegion`  `GetUIParent`
- `GetWorldFrame`  `Reload`  `ShouldUIParentAvoidNotch`

### C_UIColor  (1 个函数)

- `GetColors`

### C_UIFileAsset  (3 个函数)

- `GetFileID`  `IsKnownFile`  `IsLooseFile`

### C_UIWidgetManager  (42 个函数)

- `GetAllWidgetsBySetID`  `GetBelowMinimapWidgetSetID`  `GetBulletTextListWidgetVisualizationInfo`  `GetButtonHeaderWidgetVisualizationInfo`
- `GetCaptureBarWidgetVisualizationInfo`  `GetCaptureZoneVisualizationInfo`  `GetDiscreteProgressStepsVisualizationInfo`  `GetDoubleIconAndTextWidgetVisualizationInfo`
- `GetDoubleStateIconRowVisualizationInfo`  `GetDoubleStatusBarWidgetVisualizationInfo`  `GetFillUpFramesWidgetVisualizationInfo`  `GetHorizontalCurrenciesWidgetVisualizationInfo`
- `GetIconAndTextWidgetVisualizationInfo`  `GetIconTextAndBackgroundWidgetVisualizationInfo`  `GetIconTextAndCurrenciesWidgetVisualizationInfo`  `GetItemDisplayVisualizationInfo`
- `GetMapPinAnimationWidgetVisualizationInfo`  `GetObjectiveTrackerWidgetSetID`  `GetPowerBarWidgetSetID`  `GetPreyHuntProgressWidgetVisualizationInfo`
- `GetScenarioHeaderCurrenciesAndBackgroundWidgetVisualizationInfo`  `GetScenarioHeaderDelvesWidgetVisualizationInfo`  `GetScenarioHeaderTimerWidgetVisualizationInfo`  `GetSpacerVisualizationInfo`
- `GetSpellDisplayVisualizationInfo`  `GetStackedResourceTrackerWidgetVisualizationInfo`  `GetStatusBarWidgetVisualizationInfo`  `GetTextColumnRowVisualizationInfo`
- `GetTextWithStateWidgetVisualizationInfo`  `GetTextWithSubtextWidgetVisualizationInfo`  `GetTextureAndTextRowVisualizationInfo`  `GetTextureAndTextVisualizationInfo`
- `GetTextureWithAnimationVisualizationInfo`  `GetTopCenterWidgetSetID`  `GetTugOfWarWidgetVisualizationInfo`  `GetUnitPowerBarWidgetVisualizationInfo`
- `GetWidgetSetInfo`  `GetZoneControlVisualizationInfo`  `RegisterUnitForWidgetUpdates`  `SetProcessingUnit`
- `SetProcessingUnitGuid`  `UnregisterUnitForWidgetUpdates`

### C_UnitAuras  (40 个函数)

- `AddAuraSound`  `AddBlockedAura`  `AddPrivateAuraAnchor`  `AddPrivateAuraAppliedSound`
- `AuraIsBigDefensive`  `AuraIsPrivate`  `CancelAuraByInstanceID`  `ClearBlockedAuras`
- `DoesAuraHaveExpirationTime`  `GetAuraApplicationDisplayCount`  `GetAuraBaseDuration`  `GetAuraCasterGUID`
- `GetAuraDataByAuraInstanceID`  `GetAuraDataByIndex`  `GetAuraDataBySlot`  `GetAuraDataBySpellName`
- `GetAuraDispelTypeColor`  `GetAuraDuration`  `GetAuraSlots`  `GetBuffDataByIndex`
- `GetCooldownAuraBySpellID`  `GetDebuffDataByIndex`  `GetGroupBuffVisualAlerts`  `GetHiddenGroupBuffs`
- `GetPlayerAuraBySpellID`  `GetRefreshCarryOverDuration`  `GetRefreshExtendedDuration`  `GetUnitAuraBySpellID`
- `GetUnitAuraInstanceIDs`  `GetUnitAuras`  `IsAuraFilteredOutByInstanceID`  `RemoveAuraSound`
- `RemovePrivateAuraAnchor`  `RemovePrivateAuraAppliedSound`  `ResetAuraDataProvider`  `SetGroupBuffVisualAlerts`
- `SetHiddenGroupBuffs`  `SetPrivateWarningTextAnchor`  `SwitchAuraDataProvider`  `WantsAlteredForm`

### C_UserFeedback  (2 个函数)

- `SubmitBug`  `SubmitSuggestion`

### C_VideoOptions  (11 个函数)

- `AreHighResTexturesAvailable`  `GetCurrentGameWindowSize`  `GetDefaultGameWindowSize`  `GetGameWindowSizes`
- `GetGxAdapterInfo`  `IsLinearEnabledOnStart`  `IsOutlineModeSupported`  `IsPBRWaterSupported`
- `IsSecondaryLightingSupported`  `IsSpellVisualDensitySystemSupported`  `SetGameWindowSize`

### C_VignetteInfo  (6 个函数)

- `FindBestUniqueVignette`  `GetHealthPercent`  `GetRecommendedGroupSize`  `GetVignetteInfo`
- `GetVignettePosition`  `GetVignettes`

### C_VoiceChat  (82 个函数)

- `ActivateChannel`  `ActivateChannelTranscription`  `BeginLocalCapture`  `CanAccessSettings`
- `CanPlayerUseVoiceChat`  `CreateChannel`  `DeactivateChannel`  `DeactivateChannelTranscription`
- `EndLocalCapture`  `GetActiveChannelID`  `GetActiveChannelType`  `GetActiveVoiceProviderID`
- `GetAvailableInputDevices`  `GetAvailableOutputDevices`  `GetChannel`  `GetChannelForChannelType`
- `GetChannelForCommunityStream`  `GetCommunicationMode`  `GetCurrentVoiceChatConnectionStatusCode`  `GetInputVolume`
- `GetJoinClubVoiceChannelError`  `GetLocalPlayerActiveChannelMemberInfo`  `GetLocalPlayerMemberID`  `GetMasterVolumeScale`
- `GetMemberGUID`  `GetMemberID`  `GetMemberInfo`  `GetMemberName`
- `GetMemberVolume`  `GetOutputVolume`  `GetPTTButtonPressedState`  `GetProcesses`
- `GetPushToTalkBinding`  `GetRemoteTtsVoices`  `GetTtsVoices`  `GetVADSensitivity`
- `IsChannelJoinPending`  `IsDeafened`  `IsEnabled`  `IsLoggedIn`
- `IsMemberLocalPlayer`  `IsMemberMuted`  `IsMemberMutedForAll`  `IsMemberSilenced`
- `IsMuted`  `IsParentalDisabled`  `IsParentalMuted`  `IsPlayerUsingVoice`
- `IsSilenced`  `IsSpeakForMeActive`  `IsSpeakForMeAllowed`  `IsTranscribing`
- `IsTranscriptionAllowed`  `IsVoiceChatConnected`  `LeaveChannel`  `Login`
- `Logout`  `MarkChannelsDiscovered`  `RequestJoinAndActivateCommunityStreamChannel`  `RequestJoinChannelByChannelType`
- `RestoreActiveVoiceProvider`  `SetActiveVoiceProvider`  `SetCommunicationMode`  `SetDeafened`
- `SetInputDevice`  `SetInputVolume`  `SetMasterVolumeScale`  `SetMemberMuted`
- `SetMemberVolume`  `SetMuted`  `SetOutputDevice`  `SetOutputVolume`
- `SetPortraitTexture`  `SetPushToTalkBinding`  `SetVADSensitivity`  `ShouldDiscoverChannels`
- `SpeakRemoteTextSample`  `SpeakText`  `StopSpeakingText`  `ToggleDeafened`
- `ToggleMemberMuted`  `ToggleMuted`

### C_WarbandScene  (7 个函数)

- `GetRandomEntryID`  `GetWarbandSceneEntry`  `HasWarbandScene`  `IsFavorite`
- `SearchWarbandSceneEntries`  `SetFavorite`  `WarbandScenesAvailable`

### C_Weather  (1 个函数)

- `GetCurrentWeather`

### C_WeeklyRewards  (21 个函数)

- `AreRewardsForCurrentRewardPeriod`  `CanClaimRewards`  `ClaimReward`  `CloseInteraction`
- `GetActivities`  `GetActivityEncounterInfo`  `GetConquestWeeklyProgress`  `GetDifficultyIDForActivityTier`
- `GetExampleRewardItemHyperlinks`  `GetItemHyperlink`  `GetNextActivitiesIncrease`  `GetNextMythicPlusIncrease`
- `GetNumCompletedDungeonRuns`  `GetSortedProgressForActivity`  `HasAvailableRewards`  `HasGeneratedRewards`
- `HasInteraction`  `IsWeeklyChestRetired`  `OnUIInteract`  `ShouldShowFinalRetirementMessage`
- `ShouldShowRetirementMessage`

### C_Widget  (3 个函数)

- `IsFrameWidget`  `IsRenderableWidget`  `IsWidget`

### C_WoWLabsMatchmaking  (25 个函数)

- `AcceptPartyInvite`  `CanEnterMatchmaking`  `ClearFastLogin`  `DeclinePartyInvite`
- `GetAutoQueueOnLogout`  `GetCurrentParty`  `GetInQueueTimeStart`  `GetNumPartyInvites`
- `GetPartyInviteByIndex`  `GetPartyPlaylistEntry`  `GetPartySize`  `IsAloneInWoWLabsParty`
- `IsFastLogin`  `IsFindingMatch`  `IsPartyFull`  `IsPartyLeader`
- `IsPlayer`  `IsPlayerReady`  `IsWowLabsMatchmakingMember`  `LeaveParty`
- `RemovePlayerFromParty`  `SendPartyInvite`  `SetAutoQueueOnLogout`  `SetPartyPlaylistEntry`
- `SetPlayerReady`

### C_WorldLootObject  (8 个函数)

- `DoesSlotMatchInventoryType`  `GetWorldLootObjectDistanceSquared`  `GetWorldLootObjectInfo`  `GetWorldLootObjectInfoByGUID`
- `IsWorldLootObject`  `IsWorldLootObjectByGUID`  `IsWorldLootObjectInRange`  `OnWorldLootObjectClick`

### C_WowLabsDataManager  (7 个函数)

- `GetConfirmedWoWLabsArea`  `GetWoWLabsAreaInfo`  `IsInPrematch`  `PushCircleInfoToLua`
- `QuerySelectedWoWLabsArea`  `QueryWoWLabsAreaInfo`  `SelectWoWLabsArea`

### C_WowSurvey  (2 个函数)

- `OpenSurvey`  `TriggerSurveyServe`

### C_WowTokenPublic  (11 个函数)

- `BuyToken`  `GetCommerceSystemStatus`  `GetCurrentMarketPrice`  `GetGuaranteedPrice`
- `GetListedAuctionableTokenInfo`  `GetNumListedAuctionableTokens`  `IsAuctionableWowToken`  `IsConsumableWowToken`
- `UpdateListedAuctionableTokens`  `UpdateMarketPrice`  `UpdateTokenCount`

### C_WowTokenUI  (2 个函数)

- `ShouldDisplayInAuctionHouse`  `StartTokenSell`

### C_XMLUtil  (2 个函数)

- `GetTemplateInfo`  `GetTemplates`

### C_ZoneAbility  (2 个函数)

- `GetActiveAbilities`  `GetZoneAbilityIcon`

## 全局函数（6183 个）

- `ACHIEVEMENTUI_SELECTEDFILTER`  `APIDocumentation_LoadUI`  `AbbreviateLargeNumbers`  `AbbreviateNumbers`  `AcceptAreaSpiritHeal`
- `AcceptBattlefieldPort`  `AcceptDuel`  `AcceptGroup`  `AcceptGuild`  `AcceptProposal`
- `AcceptQuest`  `AcceptResurrect`  `AcceptSpellConfirmationPrompt`  `AcceptTrade`  `Accumulate`
- `AccumulateOp`  `AceGUIEditBoxInsertLink`  `AceGUIMultiLineEditBoxInsertLink`  `AcheivementFullSearchResultsButton_OnClick`  `AchievementAlertFrame_OnClick`
- `AchievementAlertFrame_SetUp`  `AchievementButton_GetProgressivePoints`  `AchievementButton_Localize`  `AchievementButton_LocalizeMetaAchievement`  `AchievementButton_LocalizeMiniAchievement`
- `AchievementButton_LocalizeProgressBar`  `AchievementButton_ResetTable`  `AchievementCategoryButton_Localize`  `AchievementComparisonButton_Localize`  `AchievementComparisonFriendButton_Desaturate`
- `AchievementComparisonFriendButton_OnLoad`  `AchievementComparisonFriendButton_Saturate`  `AchievementComparisonPlayerButton_Desaturate`  `AchievementComparisonPlayerButton_OnLoad`  `AchievementComparisonPlayerButton_Saturate`
- `AchievementFrameAchievementsBackdrop_OnLoad`  `AchievementFrameAchievements_CheckGuildMembersTooltip`  `AchievementFrameAchievements_ForceUpdate`  `AchievementFrameAchievements_GetSelectedAchievementId`  `AchievementFrameAchievements_GetSelectedElementData`
- `AchievementFrameAchievements_OnAchievementEarned`  `AchievementFrameAchievements_OnCriteriaUpdate`  `AchievementFrameAchievements_OnEvent`  `AchievementFrameAchievements_OnHide`  `AchievementFrameAchievements_OnLoad`
- `AchievementFrameAchievements_OnShow`  `AchievementFrameAchievements_UpdateDataProvider`  `AchievementFrameAchievements_UpdateTrackedAchievements`  `AchievementFrameBaseTab_OnClick`  `AchievementFrameCategories_ExpandToCategory`
- `AchievementFrameCategories_FindCategoryElement`  `AchievementFrameCategories_OnCategoryChanged`  `AchievementFrameCategories_OnCategoryClicked`  `AchievementFrameCategories_OnLoad`  `AchievementFrameCategories_OnShow`
- `AchievementFrameCategories_SelectDefaultElementData`  `AchievementFrameCategories_SelectElementData`  `AchievementFrameCategories_UpdateDataProvider`  `AchievementFrameCategories_UpdateTooltip`  `AchievementFrameCategory_FeatOfStrengthTooltip`
- `AchievementFrameCategory_StatusBarTooltip`  `AchievementFrameComparisonStat_OnLoad`  `AchievementFrameComparisonTab_OnClick`  `AchievementFrameComparison_ForceUpdate`  `AchievementFrameComparison_OnEvent`
- `AchievementFrameComparison_OnHide`  `AchievementFrameComparison_OnLoad`  `AchievementFrameComparison_OnShow`  `AchievementFrameComparison_SetUnit`  `AchievementFrameComparison_UpdateDataProvider`
- `AchievementFrameComparison_UpdateStatsDataProvider`  `AchievementFrameComparison_UpdateStatusBars`  `AchievementFrameSearchBoxContainer_OnLoad`  `AchievementFrameSearchBox_OnEnterPressed`  `AchievementFrameSearchBox_OnFocusGained`
- `AchievementFrameSearchBox_OnFocusLost`  `AchievementFrameSearchBox_OnKeyDown`  `AchievementFrameSearchBox_OnLoad`  `AchievementFrameSearchBox_OnShow`  `AchievementFrameSearchBox_OnTextChanged`
- `AchievementFrameSearchBox_OnUpdate`  `AchievementFrameSearchProgressBar_OnUpdate`  `AchievementFrameSearch_InitButton`  `AchievementFrameShowAllSearchResults_OnEnter`  `AchievementFrameStats_OnEvent`
- `AchievementFrameStats_OnHide`  `AchievementFrameStats_OnLoad`  `AchievementFrameStats_OnShow`  `AchievementFrameStats_UpdateDataProvider`  `AchievementFrameSummaryAchievement_OnClick`
- `AchievementFrameSummaryAchievement_OnEnter`  `AchievementFrameSummaryAchievement_OnLoad`  `AchievementFrameSummaryAchievement_SetGuildTextures`  `AchievementFrameSummaryCategoriesStatusBar_Update`  `AchievementFrameSummaryCategoryButton_OnClick`
- `AchievementFrameSummaryCategory_OnEvent`  `AchievementFrameSummaryCategory_OnHide`  `AchievementFrameSummaryCategory_OnLoad`  `AchievementFrameSummaryCategory_OnShow`  `AchievementFrameSummary_LocalizeButton`
- `AchievementFrameSummary_OnShow`  `AchievementFrameSummary_Refresh`  `AchievementFrameSummary_Update`  `AchievementFrameSummary_UpdateAchievements`  `AchievementFrameSummary_UpdateSummaryProgressBars`
- `AchievementFrameTab_OnClick`  `AchievementFrame_DisplayComparison`  `AchievementFrame_FindDisplayedAchievement`  `AchievementFrame_ForceUpdate`  `AchievementFrame_GetCategoryNumAchievements_All`
- `AchievementFrame_GetCategoryNumAchievements_Complete`  `AchievementFrame_GetCategoryNumAchievements_Incomplete`  `AchievementFrame_GetCategoryTotalNumAchievements`  `AchievementFrame_GetOverridePoints`  `AchievementFrame_HideFilterDropdown`
- `AchievementFrame_HideSearchPreview`  `AchievementFrame_IsComparison`  `AchievementFrame_LoadUI`  `AchievementFrame_LocalizeCriteria`  `AchievementFrame_OnHide`
- `AchievementFrame_OnLoad`  `AchievementFrame_OnShow`  `AchievementFrame_RefreshBackButton`  `AchievementFrame_RefreshView`  `AchievementFrame_SelectAchievement`
- `AchievementFrame_SelectAndScrollToAchievementId`  `AchievementFrame_SelectSearchItem`  `AchievementFrame_SetComparisonMode`  `AchievementFrame_SetComparisonTabs`  `AchievementFrame_SetDateCompleted`
- `AchievementFrame_SetFilter`  `AchievementFrame_SetRestrictedMode`  `AchievementFrame_SetSearchPreviewSelection`  `AchievementFrame_SetTabs`  `AchievementFrame_ShowAsComplete`
- `AchievementFrame_ShowDateCompleted`  `AchievementFrame_ShowFullSearch`  `AchievementFrame_ShowSearchPreviewResults`  `AchievementFrame_ShowSubFrame`  `AchievementFrame_ToggleAchievementFrame`
- `AchievementFrame_TryShowFilterDropdown`  `AchievementFrame_UpdateAndSelectCategory`  `AchievementFrame_UpdateFullSearchResults`  `AchievementFrame_UpdateSearch`  `AchievementFrame_UpdateSearchPreview`
- `AchievementFrame_UpdateTabs`  `AchievementFrame_ViewStatisticByAchievementID`  `AchievementIcon_Desaturate`  `AchievementIcon_OnLoad`  `AchievementIcon_Saturate`
- `AchievementMeta_OnLeave`  `AchievementObjectives_DisplayCriteria`  `AchievementObjectives_DisplayProgressiveAchievement`  `AchievementSearchPreviewButton_OnClick`  `AchievementSearchPreviewButton_OnEnter`
- `AchievementSearchPreviewButton_OnLoad`  `AchievementSearchPreviewButton_OnShow`  `AchievementShield_Desaturate`  `AchievementShield_OnEnter`  `AchievementShield_OnLeave`
- `AchievementShield_OnLoad`  `AchievementShield_Saturate`  `AchievementShield_SetPoints`  `AcknowledgeAutoAcceptQuest`  `AcknowledgeSurvey`
- `ActionBarBusy`  `ActionBarController_GetCurrentActionBarState`  `ActionBarController_OnEvent`  `ActionBarController_OnLoad`  `ActionBarController_ResetToDefault`
- `ActionBarController_UpdateAll`  `ActionBarController_UpdateAllSpellHighlights`  `ActionBar_PageDown`  `ActionBar_PageUp`  `ActionButtonDown`
- `ActionButtonUp`  `ActionButton_ApplyCooldown`  `ActionButton_UpdateCooldown`  `ActionButton_UpdateCooldownNumberHidden`  `ActionButton_UpdateRangeIndicator`
- `ActionHasRange`  `ActorPool_HideAndClearModel`  `AddAutoQuestPopUp`  `AddBehavioralMessagingTrayToStatusFrames`  `AddCharacterNameToSpeechCheckButton_OnClick`
- `AddCharacterNameToSpeechCheckButton_OnLoad`  `AddChatWindowChannel`  `AddChatWindowMessages`  `AddCommunitiesFlow_Hide`  `AddCommunitiesFlow_IsShown`
- `AddCommunitiesFlow_Toggle`  `AddDragonridingTutorials`  `AddEvokerTutorials`  `AddFrameTutorials`  `AddFriendEntryFrame_Init`
- `AddFriendFrame_Accept`  `AddFriendFrame_IsValidBattlenetName`  `AddFriendFrame_Show`  `AddFriendNameEditBox_OnTextChanged`  `AddGMChatStatusFrameToStatusFrames`
- `AddLuaErrorHandler`  `AddMoneyTypeInfo`  `AddPerksProgramTutorials`  `AddPvpRatingsToTable`  `AddRPETutorials`
- `AddReferencedFrame`  `AddSecureCmd`  `AddSecureCmdAliases`  `AddSourceLocationExclude`  `AddSpecAndTalentTutorials`
- `AddTextOptionWithPreview`  `AddTextOptionsWithPreview`  `AddTicketStatusFrameToStatusFrames`  `AddToAutoHide`  `AddTooltipDataAccessor`
- `AddWowSurveyStatusFrameToStatusFrames`  `AddonList_ClearCharacterDropdown`  `AddonList_DisableAll`  `AddonList_DisableOutOfDate`  `AddonList_Enable`
- `AddonList_EnableAll`  `AddonList_HasAnyChanged`  `AddonList_HasOutOfDate`  `AddonList_InitAddon`  `AddonList_IsAddOnLoadOnDemand`
- `AddonList_LoadAddOn`  `AddonList_OnCancel`  `AddonList_OnKeyDown`  `AddonList_OnOkay`  `AddonList_SetSecurityIcon`
- `AddonList_SetStatus`  `AddonList_Update`  `AddonTooltip_ActionBlocked`  `AddonTooltip_BuildDeps`  `AddonTooltip_Update`
- `AdventureMapFrame_LoadUI`  `AlertFrameSystems_Register`  `AlertFrame_OnClick`  `AlertFrame_PauseOutAnimation`  `AlertFrame_PlayAnimations`
- `AlertFrame_PlayIntroAnimation`  `AlertFrame_PlayOutAnimation`  `AlertFrame_PlayOutroAnimation`  `AlertFrame_ResumeOutAnimation`  `AlertFrame_SetDuration`
- `AlertFrame_ShowNewAlert`  `AlliedRacesFrame_TryShow`  `AlliedRaces_LoadUI`  `AllowChatFramesToShow`  `AltCurrencyFrame_Update`
- `Ambiguate`  `AnimaDiversionFrame_LoadUI`  `AntiAliasingSupported`  `ApplyDefaultScale`  `ApplySecureDelegatesToTable`
- `ApproximatelyEqual`  `ArchaeologyFrame_LoadUI`  `ArchaeologyFrame_ToggleUI`  `ArchaeologyGetIconInfo`  `ArchaeologyMapUpdateAll`
- `ArcheologyDigsiteProgressBar_OnSurveyCast`  `ArcheologyGetVisibleBlobID`  `ArdenwealdGardening_LoadUI`  `AreAllBagsOpen`  `AreAllPanelsDisallowed`
- `AreAllStandardHeldBagsOpen`  `AreClassRolesSoftSuggestions`  `AreColorsEqual`  `AreDangerousScriptsAllowed`  `AreTalentsLocked`
- `AreVector2DEqual`  `AreVector3DEqual`  `AreVector4DEqual`  `ArtifactBarGetNumArtifactTraitsPurchasableFromXP`  `ArtifactFrame_LoadUI`
- `ArtifactFrame_OnTraitsRefunded`  `AscendStop`  `AssistUnit`  `AttachGlyphToSpell`  `AttackTarget`
- `AuctionHouseFrame_LoadUI`  `AutoChooseCurrentGraphicsSetting`  `AutoCompleteButton_OnClick`  `AutoCompleteEditBox_AddHighlightedText`  `AutoCompleteEditBox_OnArrowPressed`
- `AutoCompleteEditBox_OnChar`  `AutoCompleteEditBox_OnEditFocusLost`  `AutoCompleteEditBox_OnEnterPressed`  `AutoCompleteEditBox_OnEscapePressed`  `AutoCompleteEditBox_OnKeyDown`
- `AutoCompleteEditBox_OnKeyUp`  `AutoCompleteEditBox_OnTabPressed`  `AutoCompleteEditBox_OnTextChanged`  `AutoCompleteEditBox_SetAutoCompleteSource`  `AutoCompleteEditBox_SetCustomAutoCompleteFunction`
- `AutoComplete_GetNumResults`  `AutoComplete_GetSelectedIndex`  `AutoComplete_HideIfAttachedTo`  `AutoComplete_IncrementSelection`  `AutoComplete_OnEvent`
- `AutoComplete_OnLoad`  `AutoComplete_SetSelectedIndex`  `AutoComplete_Update`  `AutoComplete_UpdateResults`  `AutoEquipCursorItem`
- `AutoFollowStatus_OnEvent`  `AutoFollowStatus_OnLoad`  `AutoFollowStatus_OnUpdate`  `AutoLootMailItem`  `AutoStoreGuildBankItem`
- `AzeriteEmpoweredItemUI_LoadUI`  `AzeriteEssenceUI_LoadUI`  `AzeriteRespecFrame_LoadUI`  `BNAcceptFriendInvite`  `BNCheckBattleTagInviteToGuildMember`
- `BNCheckBattleTagInviteToUnit`  `BNConnected`  `BNDeclineFriendInvite`  `BNFeaturesEnabled`  `BNFeaturesEnabledAndConnected`
- `BNGetBlockedInfo`  `BNGetDisplayName`  `BNGetFOFInfo`  `BNGetFriendIndex`  `BNGetFriendInviteInfo`
- `BNGetInfo`  `BNGetNumBlocked`  `BNGetNumFOF`  `BNGetNumFriendInvites`  `BNGetNumFriends`
- `BNGetSelectedBlock`  `BNGetSelectedFriend`  `BNInviteFriend`  `BNIsBlocked`  `BNIsFriend`
- `BNIsSelf`  `BNRemoveFriend`  `BNRequestFOFInfo`  `BNRequestInviteFriend`  `BNSendFriendInvite`
- `BNSendFriendInviteByID`  `BNSendGameData`  `BNSendVerifiedBattleTagInvite`  `BNSendWhisper`  `BNSetBlocked`
- `BNSetCustomMessage`  `BNSetFriendFavoriteFlag`  `BNSetFriendNote`  `BNSetSelectedBlock`  `BNSetSelectedFriend`
- `BNSummonFriendByIndex`  `BNTokenFindName`  `BNet_GetBNetAccountName`  `BNet_GetBNetIDAccount`  `BNet_GetBNetIDAccountFromCharacterName`
- `BNet_GetBattleTagComponents`  `BNet_GetBattleTagSelf`  `BNet_GetBattlenetClientAtlas`  `BNet_GetBroadcastTextSelf`  `BNet_GetClientAtlas`
- `BNet_GetClientEmbeddedAtlas`  `BNet_GetClientEmbeddedTexture`  `BNet_GetFriendLevelRank`  `BNet_GetTruncatedBattleTag`  `BNet_GetValidatedCharacterName`
- `BNet_GetValidatedCharacterNameWithClientEmbeddedAtlas`  `BNet_GetValidatedCharacterNameWithClientEmbeddedTexture`  `BNet_IsFriendLevelEqualOrHigher`  `BackpackButton_OnModifiedClick`  `BagSearch_OnChar`
- `BagSearch_OnHide`  `BagSearch_OnTextChanged`  `BankFrame_Open`  `BankUtil_IsAccountBankDepositRefundable`  `BarberShopFrame_LoadUI`
- `BaseExpandableDialogMixin_OnCloseClick`  `BaseNineSliceDialog_OnCloseClick`  `BattlePetToolTip_Show`  `BattlePetToolTip_ShowLink`  `BattlePetToolTip_UnpackBattlePetLink`
- `BattlePetTooltipJournalClick_OnClick`  `BattlePetTooltipTemplate_SetBattlePet`  `BattlePetTooltip_OnLoad`  `BattlefieldMap_LoadUI`  `BattlefieldMap_ToggleUI`
- `BattlefieldMgrEntryInviteResponse`  `BattlefieldMgrExitRequest`  `BattlefieldMgrQueueInviteResponse`  `BattlefieldMgrQueueRequest`  `BeginActionBarTransition`
- `BeginTrade`  `BehavioralMessagingTray_OnNotification`  `BehavioralMessaging_LoadUI`  `BindingButtonTemplate_IsSelected`  `BindingButtonTemplate_SetSelected`
- `BindingButtonTemplate_SetupBindingButton`  `BindingButtonTemplate_ToggleSelected`  `BlackMarket_LoadUI`  `BlizzardConsoleMessageFrame_OnHyperlinkClick`  `Blizzard_CombatLog_BitToBraceCode`
- `Blizzard_CombatLog_CreateActionMenu`  `Blizzard_CombatLog_CreateFilterMenu`  `Blizzard_CombatLog_CreateSpellMenu`  `Blizzard_CombatLog_CreateUnitMenu`  `Blizzard_CombatLog_DisableEvent`
- `Blizzard_CombatLog_EnableEvent`  `Blizzard_CombatLog_FormattingMenu`  `Blizzard_CombatLog_GenerateFullEventList`  `Blizzard_CombatLog_GenerateFullFlagList`  `Blizzard_CombatLog_HasEvent`
- `Blizzard_CombatLog_InitializeFilters`  `Blizzard_CombatLog_MenuHelper`  `Blizzard_CombatLog_MessageTypesMenu`  `Blizzard_CombatLog_QuickButtonFrame_OnEvent`  `Blizzard_CombatLog_QuickButtonFrame_OnLoad`
- `Blizzard_CombatLog_QuickButtonRightClick`  `Blizzard_CombatLog_QuickButton_OnClick`  `Blizzard_CombatLog_RefreshGlobalLinks`  `Blizzard_CombatLog_SpellMenuClick`  `Blizzard_CombatLog_UnitMenuClick`
- `Blizzard_CombatLog_Update_QuickButtons`  `BonusRollFrame_AdvanceLootSpinnerAnim`  `BonusRollFrame_CloseBonusRoll`  `BonusRollFrame_FinishedFading`  `BonusRollFrame_OnEvent`
- `BonusRollFrame_OnHide`  `BonusRollFrame_OnLoad`  `BonusRollFrame_OnShow`  `BonusRollFrame_OnUpdate`  `BonusRollFrame_StartBonusRoll`
- `BonusRollLootWonFrame_OnLoad`  `BonusRollMoneyWonFrame_OnLoad`  `BoostTutorial_LoadUI`  `BossBanner_AnimBannerIn`  `BossBanner_AnimBannerOut`
- `BossBanner_AnimKillHold`  `BossBanner_AnimLootExpand`  `BossBanner_AnimLootInsert`  `BossBanner_AnimSwitch`  `BossBanner_BeginAnims`
- `BossBanner_ConfigureLootFrame`  `BossBanner_IsExclusiveQueued`  `BossBanner_OnAnimOutFinished`  `BossBanner_OnEvent`  `BossBanner_OnLoad`
- `BossBanner_OnLootItemEnter`  `BossBanner_OnLootItemLeave`  `BossBanner_OnMouseDown`  `BossBanner_OnUpdate`  `BossBanner_Play`
- `BossBanner_SetAnimState`  `BossBanner_Stop`  `BossTargetFrame_OpenMenu`  `BreakUpLargeNumbers`  `BuildEnhCard`
- `BuilderSpender_OnUpdateFeedback`  `BuilderSpender_OnUpdateFeedbackGain`  `BuilderSpender_OnUpdateFeedbackLoss`  `ButtonFrameTemplateMinimizable_HidePortrait`  `ButtonFrameTemplateMinimizable_ShowPortrait`
- `ButtonFrameTemplate_HideAttic`  `ButtonFrameTemplate_HideButtonBar`  `ButtonFrameTemplate_HidePortrait`  `ButtonFrameTemplate_ShowAttic`  `ButtonFrameTemplate_ShowButtonBar`
- `ButtonFrameTemplate_ShowPortrait`  `ButtonPulse_StopPulse`  `BuyGuildBankTab`  `BuyGuildCharter`  `BuyMerchantItem`
- `BuyTrainerService`  `BuybackItem`  `CDMDebugGetDebugger`  `CRFFlowFilterFunc`  `CRFGroupFilterFunc`
- `CRFSort_Alphabetical`  `CRFSort_Group`  `CRFSort_Role`  `CRF_AddToCount`  `CRF_CountStuff`
- `CRF_GetFilterGroup`  `CRF_GetFilterRole`  `CRF_SetFilterGroup`  `CRF_SetFilterRole`  `CalculateAngleBetween`
- `CalculateDistance`  `CalculateDistanceSq`  `CalculateStringEditDistance`  `Calendar_LoadUI`  `CallCompanion`
- `CallErrorHandler`  `CallMethodOnNearestAncestor`  `CallRestrictedClosure`  `CallingPOI_OnEnter`  `CameraOrSelectOrMoveStart`
- `CameraOrSelectOrMoveStop`  `CameraZoomIn`  `CameraZoomOut`  `CanAffordMerchantItem`  `CanAutoSetGamePadCursorControl`
- `CanBeRaidTarget`  `CanCancelScene`  `CanChangePlayerDifficulty`  `CanComplainInboxItem`  `CanCooperateWithGameAccount`
- `CanCreateFilters`  `CanDualWield`  `CanEditGuildBankTabInfo`  `CanEditGuildEvent`  `CanEditGuildInfo`
- `CanEditGuildTabInfo`  `CanEditMOTD`  `CanEditPublicNote`  `CanEjectPassengerFromSeat`  `CanExitVehicle`
- `CanGamePadControlCursor`  `CanGroupWithAccount`  `CanGuildBankRepair`  `CanGuildDemote`  `CanGuildInvite`
- `CanGuildPromote`  `CanGuildRemove`  `CanHearthAndResurrectFromArea`  `CanInitiateWarGame`  `CanInspect`
- `CanItemBeSocketedToArtifact`  `CanJoinBattlefieldAsGroup`  `CanLootUnit`  `CanMapChangeDifficulty`  `CanMerchantRepair`
- `CanOpenPanels`  `CanPartyLFGBackfill`  `CanPortGraveyard`  `CanReplaceGuildMaster`  `CanResetTutorials`
- `CanScanResearchSite`  `CanShowAchievementUI`  `CanShowCenterUIPanel`  `CanShowProfessionEquipmentTutorial`  `CanShowResetInstances`
- `CanShowRightUIPanel`  `CanShowSetRoleButton`  `CanShowUIPanels`  `CanSignPetition`  `CanSolveArtifact`
- `CanSwitchVehicleSeat`  `CanSwitchVehicleSeats`  `CanUpgradeToCurrentExpansion`  `CanViewGuildRecipes`  `CanWithdrawGuildBankMoney`
- `CancelAnimations`  `CancelAreaSpiritHeal`  `CancelDuel`  `CancelEmote`  `CancelItemTempEnchantment`
- `CancelLogout`  `CancelMasterLootRoll`  `CancelPendingEquip`  `CancelPetPossess`  `CancelPreloadingMovie`
- `CancelScene`  `CancelShapeshiftForm`  `CancelSpellByName`  `CancelTrade`  `CancelTradeAccept`
- `CancelUnitBuff`  `CannotBeResurrected`  `CapProgressBar_SetNotches`  `CapProgressBar_Update`  `CarouselLeftButton_OnClick`
- `CarouselRightButton_OnClick`  `CaseAccentInsensitiveParse`  `CastPetAction`  `CastShapeshiftForm`  `CastSpell`
- `CastSpellByID`  `CastSpellByName`  `CastingBarAnim_OnFadeOutFinish`  `CastingBarAnim_OnInterruptSparkAnimFinish`  `CatalogShopFocusCarouselGamepad`
- `CatalogShopFocusGamepad`  `CatalogShopHideProductDetails`  `CatalogShopRefreshGamepadPurchaseButton`  `CatalogShopRefreshSmartNav`  `CatalogShopRefundFlow_Show`
- `CatalogShopSetItemTooltip`  `CatalogShopSetupGamepad`  `CatalogShopShowProductDetails`  `CatalogShopTopUpFrame_GetFrame`  `CatalogShopUnfocusCarouselGamepad`
- `CatalogShopUnfocusGamepad`  `CatalogShopVisibilityUpdated`  `CatmullRom_Calculate2DPointOnCurve`  `CatmullRom_Calculate3DPointOnCurve`  `CatmullRom_Calculate4DPointOnCurve`
- `CatmullRom_CalculatePointOnCurve`  `CenterCamera`  `ChangeActionBarPage`  `ChangeChatColor`  `ChangeMultiCastActionPage`
- `ChannelBan`  `ChannelFrame_Desaturate`  `ChannelFrame_GetIdealChannelName`  `ChannelFrame_IsCategoryCustom`  `ChannelFrame_IsCategoryGlobal`
- `ChannelFrame_IsCategoryGroup`  `ChannelInvite`  `ChannelKick`  `ChannelModerator`  `ChannelSetAllSilent`
- `ChannelSetPartyMemberSilent`  `ChannelToggleAnnouncements`  `ChannelUnban`  `ChannelUnmoderator`  `CharacterAttackFrame_OnEnter`
- `CharacterCritChanceFrame_OnEnter`  `CharacterDamageFrame_OnEnter`  `CharacterDefenseFrame_OnEnter`  `CharacterFrame_GetTab`  `CharacterHasteFrame_OnEnter`
- `CharacterHitFrame_OnEnter`  `CharacterSpellBonusDamage_OnEnter`  `ChatAdditionalColor_OpenColorPicker`  `ChatConfigBaseCheckButton_MouseUp`  `ChatConfigCancel_OnClick`
- `ChatConfigCategoryFrame_Refresh`  `ChatConfigCategory_OnClick`  `ChatConfigCategory_UpdateEnabled`  `ChatConfigChannelSettings_MoveChannelDown`  `ChatConfigChannelSettings_MoveChannelUp`
- `ChatConfigChannelSettings_OnShow`  `ChatConfigChannelSettings_SwapChannelsByIndex`  `ChatConfigChannelSettings_UpdateCheckboxes`  `ChatConfigChatSettings_OnShow`  `ChatConfigChatSettings_UpdateCheckboxes`
- `ChatConfigCombatButton_OnClick`  `ChatConfigCombat_InitButton`  `ChatConfigCombat_OnEvent`  `ChatConfigCombat_OnHide`  `ChatConfigCombat_OnLoad`
- `ChatConfigCombat_OnShow`  `ChatConfigFilter_OnClick`  `ChatConfigFrameDefaultButton_OnClick`  `ChatConfigFrameRedockButton_OnClick`  `ChatConfigFrameRedockButton_OnLoad`
- `ChatConfigFrame_OnChatDisabledChanged`  `ChatConfigFrame_OnEvent`  `ChatConfigFrame_OnLoad`  `ChatConfigFrame_PlayCheckboxSound`  `ChatConfigFrame_ReplaceChatConfigLeftTooltips`
- `ChatConfigOtherSettings_OnShow`  `ChatConfigOtherSettings_UpdateCheckboxes`  `ChatConfigTextToSpeechChannelSettings_OnShow`  `ChatConfigTextToSpeechChannelSettings_UpdateCheckboxes`  `ChatConfigTextToSpeechSettings_OnShow`
- `ChatConfig_CreateCheckboxes`  `ChatConfig_CreateColorSwatches`  `ChatConfig_CreateTieredCheckboxes`  `ChatConfig_HideCombatTabs`  `ChatConfig_MoveFilterDown`
- `ChatConfig_MoveFilterUp`  `ChatConfig_RefreshCurrentChatCategory`  `ChatConfig_ResetChatSettings`  `ChatConfig_ShowCombatTabs`  `ChatConfig_UpdateChatSettings`
- `ChatConfig_UpdateCheckboxes`  `ChatConfig_UpdateCombatSettings`  `ChatConfig_UpdateCombatTabs`  `ChatConfig_UpdateFilterList`  `ChatConfig_UpdateSwatches`
- `ChatConfig_UpdateTieredCheckboxFrame`  `ChatConfig_UpdateTieredCheckboxes`  `ChatEdit_ActivateChat`  `ChatEdit_AddHistory`  `ChatEdit_ChooseBoxForSend`
- `ChatEdit_ClearChat`  `ChatEdit_CustomTabPressed`  `ChatEdit_DeactivateChat`  `ChatEdit_DoesCurrentChannelTargetMatch`  `ChatEdit_ExtractChannel`
- `ChatEdit_ExtractTellTarget`  `ChatEdit_FocusActiveWindow`  `ChatEdit_GetActiveChatType`  `ChatEdit_GetActiveWindow`  `ChatEdit_GetChannelTarget`
- `ChatEdit_GetLastActiveWindow`  `ChatEdit_GetLastTellTarget`  `ChatEdit_GetLastToldTarget`  `ChatEdit_GetNextTellTarget`  `ChatEdit_HandleChatType`
- `ChatEdit_HasStickyFocus`  `ChatEdit_InsertLink`  `ChatEdit_LinkItem`  `ChatEdit_ParseText`  `ChatEdit_ResetChatType`
- `ChatEdit_ResetChatTypeToSticky`  `ChatEdit_SendText`  `ChatEdit_SetDeactivated`  `ChatEdit_SetLastActiveWindow`  `ChatEdit_SetLastTellTarget`
- `ChatEdit_SetLastToldTarget`  `ChatEdit_TryInsertChatLink`  `ChatEdit_TryInsertQuestLinkForQuestID`  `ChatEdit_UpdateHeader`  `ChatFrame_AddCommunitiesChannel`
- `ChatFrame_AddMessage`  `ChatFrame_AddMessageEventFilter`  `ChatFrame_AddMessageGroup`  `ChatFrame_AddPrivateMessageTarget`  `ChatFrame_AddSingleMessageType`
- `ChatFrame_CanAddChannel`  `ChatFrame_CanChatGroupPerformExpressionExpansion`  `ChatFrame_ChatPageDown`  `ChatFrame_ChatPageUp`  `ChatFrame_ClearChatFocusOverride`
- `ChatFrame_ContainsChannel`  `ChatFrame_ContainsMessageGroup`  `ChatFrame_DisplayChatHelp`  `ChatFrame_DisplayGMOTD`  `ChatFrame_DisplayGameTime`
- `ChatFrame_DisplayHelpText`  `ChatFrame_DisplayHelpTextSimple`  `ChatFrame_DisplayMacroHelpText`  `ChatFrame_DisplaySystemMessage`  `ChatFrame_DisplaySystemMessageInCurrent`
- `ChatFrame_DisplaySystemMessageInPrimary`  `ChatFrame_DisplayTimePlayed`  `ChatFrame_DisplayUsageError`  `ChatFrame_ExcludePrivateMessageTarget`  `ChatFrame_GetChatFocusOverride`
- `ChatFrame_GetCommunitiesChannelLocalID`  `ChatFrame_GetCommunityAndStreamFromChannel`  `ChatFrame_GetCommunityAndStreamName`  `ChatFrame_GetDefaultChatTarget`  `ChatFrame_GetFullChannelInfo`
- `ChatFrame_GetMobileEmbeddedTexture`  `ChatFrame_OpenChat`  `ChatFrame_ReceiveAllPrivateMessages`  `ChatFrame_RegisterForChannels`  `ChatFrame_RegisterForMessages`
- `ChatFrame_RemoveAllChannels`  `ChatFrame_RemoveAllMessageGroups`  `ChatFrame_RemoveChannel`  `ChatFrame_RemoveCommunitiesChannel`  `ChatFrame_RemoveExcludePrivateMessageTarget`
- `ChatFrame_RemoveMessageEventFilter`  `ChatFrame_RemoveMessageGroup`  `ChatFrame_RemovePrivateMessageTarget`  `ChatFrame_ReplyTell`  `ChatFrame_ReplyTell2`
- `ChatFrame_ResolveChannelName`  `ChatFrame_ResolvePrefixedChannelName`  `ChatFrame_ScrollDown`  `ChatFrame_ScrollToBottom`  `ChatFrame_ScrollUp`
- `ChatFrame_SendTell`  `ChatFrame_SendTellWithMessage`  `ChatFrame_SetChatFocusOverride`  `ChatFrame_TimeBreakDown`  `ChatFrame_TruncateToMaxLength`
- `ChatFrame_UnregisterAllMessageGroups`  `ChatFrame_UpdateChatFrames`  `ChatFrame_UpdateColorByID`  `ChatFrame_UpdateDefaultChatTarget`  `ChatFrame_WargameTargetsVerifyBNetAccounts`
- `ChatHistory_GetAccessID`  `ChatHistory_GetAllAccessIDsByChanSender`  `ChatHistory_GetChatType`  `ChatHistory_GetToken`  `ChatUnitColor_OpenColorPicker`
- `Chat_AddSystemMessage`  `Chat_GetChannelColor`  `Chat_GetChannelShortcutName`  `Chat_GetChatCategory`  `Chat_GetChatFrame`
- `Chat_GetColoredChatName`  `Chat_GetCommunitiesChannel`  `Chat_GetCommunitiesChannelColor`  `Chat_GetCommunitiesChannelName`  `Chat_ShouldColorChatByClass`
- `CheckActiveStoreForFree`  `CheckColorOverrideForPVPInactive`  `CheckHardcoreGuildLeadStatus`  `CheckInbox`  `CheckInteractDistance`
- `CheckSetAtlas`  `CheckTalentMasterDist`  `CheckToggleDifficulty`  `ChromieTimeFrame_LoadUI`  `CinematicFinished`
- `CinematicFrame_CancelCinematic`  `CinematicFrame_OnEvent`  `CinematicFrame_OnHide`  `CinematicFrame_OnKeyDown`  `CinematicFrame_OnLoad`
- `CinematicFrame_UpdateLettboxForAspectRatio`  `CinematicStarted`  `ClaimRaidFrame`  `Clamp`  `ClampDegrees`
- `ClampMod`  `ClampUIPanelY`  `ClampedPercentageBetween`  `ClassNameplateManaBar_OnUpdate`  `ClassTrainerFrame_LoadUI`
- `ClassicExpansionAtLeast`  `ClassicExpansionAtMost`  `ClearAchievementComparisonUnit`  `ClearAchievementSearchString`  `ClearActionButtonCooldowns`
- `ClearAllLFGDungeons`  `ClearAlternateTopLevelParent`  `ClearAutoAcceptQuestSound`  `ClearBattlemaster`  `ClearCachedActivitiesForPlayer`
- `ClearCachedAreaPOIsForPlayer`  `ClearCachedQuestsForPlayer`  `ClearClampedTextureRotation`  `ClearCursor`  `ClearCursorHoveredItem`
- `ClearFailedPVPTalentIDs`  `ClearFailedTalentIDs`  `ClearFocus`  `ClearInspectPlayer`  `ClearItemButtonOverlay`
- `ClearItemCraftingQualityOverlay`  `ClearNewActionHighlight`  `ClearOnBarHighlightMarks`  `ClearOutage`  `ClearOverrideBindings`
- `ClearPartyAssignment`  `ClearPendingBindConversionItem`  `ClearRaidMarker`  `ClearSendMail`  `ClearTarget`
- `ClearTutorials`  `ClickBindingFrame_LoadUI`  `ClickSendMailItemButton`  `ClickTargetTradeButton`  `ClickTradeButton`
- `ClickWorldMapActionButton`  `CloseAllBags`  `CloseAllWindows`  `CloseAllWindows_WithExceptions`  `CloseBackpack`
- `CloseBag`  `CloseChildWindows`  `CloseCommunitiesSettingsDialog`  `CloseDropDownMenus`  `CloseGuildBankFrame`
- `CloseGuildRegistrar`  `CloseGuildRoster`  `CloseItemText`  `CloseLoot`  `CloseMail`
- `CloseMenus`  `CloseMerchant`  `ClosePetition`  `CloseProfessionsItemFlyout`  `CloseQuest`
- `CloseResearch`  `CloseSideDressUpFrame`  `CloseSpecialWindows`  `CloseTabardCreation`  `CloseTaxiMap`
- `CloseTrade`  `CloseTrainer`  `CloseWindows`  `ClosestGameObjectPosition`  `ClosestUnitPosition`
- `ClubFinderApplicantListColumnDisplay_OnClick`  `ClubFinderApplicantReport`  `ClubFinderApplicantSortFunction`  `ClubFinderApplicantSortFunctionBySpecIds`  `ClubFinderApplicantSpecSortReturnSpecValue`
- `ClubFinderCancelOrAcceptApplicant`  `ClubFinderCreateRecruitingSpecsMap`  `ClubFinderDoesSelectedClubHaveActiveListing`  `ClubFinderGetClubApplicationExpirationTime`  `ClubFinderGetClubPostingExpirationTime`
- `ClubFinderGetCurrentClubListingInfo`  `ClubFinderGetFocusStringFromFlags`  `ClubFinderGetPlayerSettingsByValue`  `ClubFinderGetPlayerSpecIds`  `ClubFinderGetRecruitmentSettingByValue`
- `ClubFinderMessageApplicant`  `ClubFinderReportPosting`  `CoinPickupFrameCancel_Click`  `CoinPickupFrameLeft_Click`  `CoinPickupFrameOkay_Click`
- `CoinPickupFrameRight_Click`  `CoinPickupFrame_OnChar`  `CoinPickupFrame_OnHide`  `CoinPickupFrame_OnKeyDown`  `CoinPickupFrame_OnKeyUp`
- `CollapseGuildTradeSkillHeader`  `CollapseQuestHeader`  `CollapseWarGameHeader`  `CollectTableDifferences`  `CollectionsJournal_LoadUI`
- `CollectionsMicroButton_CanAlertBeShown`  `CollectionsMicroButton_SetAlert`  `CollectionsMicroButton_SetAlertShown`  `ColorPickerSoftCursor_OnUpdate`  `ColumnDisplayButton_OnClick`
- `CombatConfig_Colorize_Update`  `CombatConfig_CreateCombatFilter`  `CombatConfig_DeleteCurrentCombatFilter`  `CombatConfig_Formatting_Update`  `CombatConfig_SetCombatFiltersToDefault`
- `CombatConfig_SetFilterName`  `CombatConfig_Settings_Update`  `CombatFeedback_Initialize`  `CombatFeedback_OnCombatEvent`  `CombatFeedback_OnUpdate`
- `CombatLogClearEntries`  `CombatLogGetRetentionTime`  `CombatLogSetRetentionTime`  `CombatLog_Color_ColorArrayByEventType`  `CombatLog_Color_ColorArrayBySchool`
- `CombatLog_Color_ColorArrayByUnitType`  `CombatLog_Color_ColorStringByEventType`  `CombatLog_Color_ColorStringBySchool`  `CombatLog_Color_ColorStringByUnitType`  `CombatLog_Color_FloatToText`
- `CombatLog_Color_HighlightColorArray`  `CombatLog_LoadUI`  `CombatLog_Object_IsA`  `CombatLog_String_DamageResultString`  `CombatLog_String_GetIcon`
- `CombatLog_String_PowerType`  `CombatLog_String_SchoolString`  `CombatTextSetActiveUnit`  `CombatText_LoadUI`  `Commentator_LoadUI`
- `CommunitiesAddLanguageInitializer`  `CommunitiesAvatarPicker_CloseDialog`  `CommunitiesAvatarPicker_IsShown`  `CommunitiesAvatarPicker_OpenDialog`  `CommunitiesChatEditBox_OnEnterPressed`
- `CommunitiesChatEditBox_OnFocusGained`  `CommunitiesChatEditBox_OnHide`  `CommunitiesCreateBattleNetDialog`  `CommunitiesCreateCommunityDialog`  `CommunitiesCreateDialog_ClearText`
- `CommunitiesCreateDialog_SetAvatarId`  `CommunitiesCreateDialog_SetClubType`  `CommunitiesCreateDialog_SetShown`  `CommunitiesFrameMaximizeMinimizeButton_OnLoad`  `CommunitiesFrame_ShouldDisplayPersonalAchievements`
- `CommunitiesGetCurrentLocale`  `CommunitiesGuildEventButton_OnClick`  `CommunitiesGuildFinderFrameFindAGuildButton_OnClick`  `CommunitiesGuildInfoFrame_HideChallenges`  `CommunitiesGuildInfoFrame_OnEvent`
- `CommunitiesGuildInfoFrame_OnLoad`  `CommunitiesGuildInfoFrame_OnShow`  `CommunitiesGuildInfoFrame_UpdateChallenges`  `CommunitiesGuildInfoFrame_UpdatePermissions`  `CommunitiesGuildInfoFrame_UpdateText`
- `CommunitiesGuildLogFrame_OnLoad`  `CommunitiesGuildLogFrame_Update`  `CommunitiesGuildNewsButton_AnchorTooltip`  `CommunitiesGuildNewsButton_OnClick`  `CommunitiesGuildNewsButton_OnEnter`
- `CommunitiesGuildNewsButton_OnLeave`  `CommunitiesGuildNewsButton_SetEvent`  `CommunitiesGuildNewsFilter_OnClick`  `CommunitiesGuildNewsFiltersFrame_HideInvalidFilters`  `CommunitiesGuildNewsFiltersFrame_OnLoad`
- `CommunitiesGuildNewsFiltersFrame_OnShow`  `CommunitiesGuildNewsFrame_OnEvent`  `CommunitiesGuildNewsFrame_OnHide`  `CommunitiesGuildNewsFrame_OnLoad`  `CommunitiesGuildNewsFrame_OnShow`
- `CommunitiesGuildNews_Update`  `CommunitiesGuildPerksButton_OnClick`  `CommunitiesGuildPerksButton_OnEnter`  `CommunitiesGuildPerksButton_OnLeave`  `CommunitiesGuildPerksFrame_OnEvent`
- `CommunitiesGuildPerksFrame_OnLoad`  `CommunitiesGuildPerksFrame_OnShow`  `CommunitiesGuildPerks_Update`  `CommunitiesGuildPreferredPlaySettingsFrame_OnDatacenterApplyButtonClick`  `CommunitiesGuildPreferredPlaySettingsFrame_OnDatacenterApplyButtonEnter`
- `CommunitiesGuildPreferredPlaySettingsFrame_OnDatacenterApplyButtonLeave`  `CommunitiesGuildPreferredPlaySettingsFrame_OnLocaleApplyButtonClick`  `CommunitiesGuildPreferredPlaySettingsFrame_OnLocaleApplyButtonEnter`  `CommunitiesGuildPreferredPlaySettingsFrame_OnLocaleApplyButtonLeave`  `CommunitiesGuildRewardsButton_OnClick`
- `CommunitiesGuildRewardsButton_OnEnter`  `CommunitiesGuildRewardsButton_OnLeave`  `CommunitiesGuildTextEditFrame_OnAccept`  `CommunitiesGuildTextEditFrame_OnLoad`  `CommunitiesGuildTextEditFrame_SetType`
- `CommunitiesInviteButton_OnClick`  `CommunitiesInvitebutton_OnHide`  `CommunitiesJumpToUnreadButton_OnClick`  `CommunitiesMassNotificationsSettingsButton_OnClick`  `CommunitiesMemberListColumnDisplay_OnClick`
- `CommunitiesMemberListEntry_VoiceActivityNotificationCreatedCallback`  `CommunitiesNotificationSettingsDialogCancelButton_OnClick`  `CommunitiesNotificationSettingsDialogOkayButton_OnClick`  `CommunitiesSettingsButton_OnClick`  `CommunitiesSettingsDialogAcceptButton_OnClick`
- `CommunitiesSettingsDialogAcceptButton_OnEnter`  `CommunitiesSettingsDialogAcceptButton_OnLeave`  `CommunitiesSettingsDialogCancelButton_OnClick`  `CommunitiesSettingsDialogChangeAvatarButton_OnClick`  `CommunitiesSettingsDialogDeleteButton_OnClick`
- `CommunitiesSettingsGetRecruitmentSettingByValue`  `CommunitiesTicketManagerDialog_OnStreamChanged`  `CommunitiesTicketManagerDialog_Open`  `CompactPartyFrame_Generate`  `CompactRaidFrameManager_Collapse`
- `CompactRaidFrameManager_Expand`  `CompactRaidFrameManager_GetSetting`  `CompactRaidFrameManager_GetSettingBeforeLoad`  `CompactRaidFrameManager_InitializeGamepad`  `CompactRaidFrameManager_OnEvent`
- `CompactRaidFrameManager_OnLoad`  `CompactRaidFrameManager_RefreshGroundTargetingBinding`  `CompactRaidFrameManager_RefreshOpenBinding`  `CompactRaidFrameManager_RefreshSmartNavJumps`  `CompactRaidFrameManager_RegisterForTransitions`
- `CompactRaidFrameManager_SetSetting`  `CompactRaidFrameManager_SetupExpandBinding`  `CompactRaidFrameManager_SetupFrameFooter`  `CompactRaidFrameManager_SetupGamepad`  `CompactRaidFrameManager_SetupGroundTargetingBinding`
- `CompactRaidFrameManager_Toggle`  `CompactRaidFrameManager_ToggleGroupFilter`  `CompactRaidFrameManager_ToggleRoleFilter`  `CompactRaidFrameManager_UpdateContainerBounds`  `CompactRaidFrameManager_UpdateContainerVisibility`
- `CompactRaidFrameManager_UpdateDifficultyDropdown`  `CompactRaidFrameManager_UpdateDisplayCounts`  `CompactRaidFrameManager_UpdateFilterInfo`  `CompactRaidFrameManager_UpdateGroupFilterButton`  `CompactRaidFrameManager_UpdateHeaderInfo`
- `CompactRaidFrameManager_UpdateLabel`  `CompactRaidFrameManager_UpdateOptionsFlowContainer`  `CompactRaidFrameManager_UpdateRaidIcons`  `CompactRaidFrameManager_UpdateRoleFilterButton`  `CompactRaidFrameManager_UpdateShown`
- `CompactRaidFrameReservation_GetFrame`  `CompactRaidFrameReservation_GetReservation`  `CompactRaidFrameReservation_NewManager`  `CompactRaidFrameReservation_RegisterReservation`  `CompactRaidFrameReservation_ReleaseUnusedReservations`
- `CompactRaidGroup_ApplyFunctionToAllFrames`  `CompactRaidGroup_GenerateForGroup`  `CompactRaidGroup_InitializeForGroup`  `CompactRaidGroup_OnEvent`  `CompactRaidGroup_OnLoad`
- `CompactRaidGroup_UpdateBorder`  `CompactRaidGroup_UpdateLayout`  `CompactRaidGroup_UpdateUnits`  `CompactUnitFrameLayoutTemplates_LayoutFrameElement`  `CompactUnitFrameUtil_UpdateFillBar`
- `CompactUnitFrame_CheckNeedsUpdate`  `CompactUnitFrame_CheckReadyCheckDecay`  `CompactUnitFrame_ClearWidgetSet`  `CompactUnitFrame_FinishReadyCheck`  `CompactUnitFrame_GetCenterStatusIconState`
- `CompactUnitFrame_GetHealthValues`  `CompactUnitFrame_GetHealthValuesActual`  `CompactUnitFrame_GetOptionCustomHealthBarColorBG`  `CompactUnitFrame_GetOptionCustomHealthBarColors`  `CompactUnitFrame_GetOptionDispelIndicatorAnimatedBorder`
- `CompactUnitFrame_GetOptionDispelIndicatorOverlayAnimation`  `CompactUnitFrame_GetOptionDispelIndicatorOverlayType`  `CompactUnitFrame_GetOptionDispelIndicatorType`  `CompactUnitFrame_GetOptionDisplayBuffs`  `CompactUnitFrame_GetOptionDisplayDebuffs`
- `CompactUnitFrame_GetOptionDisplayDispelDebuffs`  `CompactUnitFrame_GetOptionDisplayLargerRoleSpecificDebuffs`  `CompactUnitFrame_GetOptionDisplayOnlyDispellableDebuffs`  `CompactUnitFrame_GetOptionHealthText`  `CompactUnitFrame_GetOptionShowBigDefensive`
- `CompactUnitFrame_GetOptionUseClassColors`  `CompactUnitFrame_GetRangeAlpha`  `CompactUnitFrame_IsOnThreatListWithPlayer`  `CompactUnitFrame_IsPartyFrame`  `CompactUnitFrame_IsPvpFrame`
- `CompactUnitFrame_IsTapDenied`  `CompactUnitFrame_IsWithinDistanceThreshold`  `CompactUnitFrame_OnEvent`  `CompactUnitFrame_OnHide`  `CompactUnitFrame_OnLoad`
- `CompactUnitFrame_OnShow`  `CompactUnitFrame_OnUpdate`  `CompactUnitFrame_OnVisiblityChanged`  `CompactUnitFrame_OpenMenu`  `CompactUnitFrame_RegisterEvents`
- `CompactUnitFrame_SetAurasDirty`  `CompactUnitFrame_SetHealPredictionDirty`  `CompactUnitFrame_SetHealthDirty`  `CompactUnitFrame_SetMaxBuffs`  `CompactUnitFrame_SetMaxDebuffs`
- `CompactUnitFrame_SetMaxDispelDebuffs`  `CompactUnitFrame_SetOptionTable`  `CompactUnitFrame_SetUnit`  `CompactUnitFrame_SetUpClicks`  `CompactUnitFrame_SetUpFrame`
- `CompactUnitFrame_SetUpdateAllEvent`  `CompactUnitFrame_SetUpdateAllOnUpdate`  `CompactUnitFrame_SubscribeToVisibilityChanged`  `CompactUnitFrame_UnitExists`  `CompactUnitFrame_UnregisterEvents`
- `CompactUnitFrame_UnsubscribeToVisibilityChanged`  `CompactUnitFrame_UpdateAggroFlash`  `CompactUnitFrame_UpdateAggroHighlight`  `CompactUnitFrame_UpdateAll`  `CompactUnitFrame_UpdateAllFromEditMode`
- `CompactUnitFrame_UpdateCenterStatusIcon`  `CompactUnitFrame_UpdateDistance`  `CompactUnitFrame_UpdateHealPrediction`  `CompactUnitFrame_UpdateHealth`  `CompactUnitFrame_UpdateHealthBorder`
- `CompactUnitFrame_UpdateHealthColor`  `CompactUnitFrame_UpdateInRange`  `CompactUnitFrame_UpdateInVehicle`  `CompactUnitFrame_UpdateLevel`  `CompactUnitFrame_UpdateLootFrame`
- `CompactUnitFrame_UpdateMaxHealth`  `CompactUnitFrame_UpdateMaxPower`  `CompactUnitFrame_UpdateName`  `CompactUnitFrame_UpdatePlayerLevelDiff`  `CompactUnitFrame_UpdatePower`
- `CompactUnitFrame_UpdatePowerColor`  `CompactUnitFrame_UpdateReadyCheck`  `CompactUnitFrame_UpdateRoleIcon`  `CompactUnitFrame_UpdateSelectionHighlight`  `CompactUnitFrame_UpdateStatusText`
- `CompactUnitFrame_UpdateTempMaxHPLoss`  `CompactUnitFrame_UpdateUnitEvents`  `CompactUnitFrame_UpdateVisible`  `CompactUnitFrame_UpdateWidgetSet`  `CompleteLFGReadyCheck`
- `CompleteLFGRoleCheck`  `CompleteQuest`  `ComputePetBonus`  `ConcatinateServerNameToPlayerName`  `ConfirmAcceptQuest`
- `ConfirmBNRequestInviteFriend`  `ConfirmDisenchantRollDialog_Show`  `ConfirmLootRoll`  `ConfirmLootRollDialog_Show`  `ConfirmLootSlot`
- `ConfirmOrLeaveBattlefield`  `ConfirmOrLeaveLFGParty`  `ConfirmOrLeaveParty`  `ConfirmReadyCheck`  `ConfirmSurrenderArena`
- `ConfirmTalentWipe`  `ConfirmTalentWipeDialog_Show`  `ConfirmationEditBoxMatches`  `ConfirmationStringMatches`  `ConsoleEcho`
- `ConsoleExec`  `ConsoleGetAllCommands`  `ConsoleGetColorFromType`  `ConsoleGetFontHeight`  `ConsoleIsActive`
- `ConsolePrintAllMatchingCommands`  `ConsoleSetFontHeight`  `ConstructPVPMatchTable`  `ContainerFrameExtendedItemButton_OnEnter`  `ContainerFrameItemButton_CalculateItemTooltipAnchors`
- `ContainerFrameItemButton_GetDebugReportInfo`  `ContainerFrameItemButton_OnClick`  `ContainerFrameItemButton_OnEnter`  `ContainerFrameUtil_ConvertFilterFlagsToList`  `ContainerFrameUtil_EnumerateBagFrames`
- `ContainerFrameUtil_EnumerateBagGearFilters`  `ContainerFrameUtil_EnumerateContainerFrames`  `ContainerFrameUtil_FindFirstItemButtonAndItemLocation`  `ContainerFrameUtil_GetItemButtonAndContainer`  `ContainerFrameUtil_GetShownFrameForID`
- `ContainerFrame_AddButtons_BagCleanup`  `ContainerFrame_AddButtons_BagFilters`  `ContainerFrame_AllowedToOpenBags`  `ContainerFrame_AnchorTutorialToItemButton`  `ContainerFrame_CanContainerUseFilterMenu`
- `ContainerFrame_CheckItemButtonForTutorials`  `ContainerFrame_ClearFullScreenFrame`  `ContainerFrame_ConsiderItemButtonForAzeriteTutorial`  `ContainerFrame_ConsiderItemButtonForUpgradeTutorial`  `ContainerFrame_ConsiderItemButtonForWarboundUntilEquipTutorial`
- `ContainerFrame_GenerateFrame`  `ContainerFrame_GetApproximateWidth`  `ContainerFrame_GetContainerNumSlots`  `ContainerFrame_GetExtendedPriceString`  `ContainerFrame_GetOpenFrame`
- `ContainerFrame_HasUnacknowledgedItemTutorial`  `ContainerFrame_IsReagentBag`  `ContainerFrame_IsTutorialShown`  `ContainerFrame_OnCloseButtonClicked`  `ContainerFrame_OnEvent`
- `ContainerFrame_OnHide`  `ContainerFrame_OnLoad`  `ContainerFrame_OnShow`  `ContainerFrame_SetFullScreenFrame`  `ContainerFrame_ShouldDoTutorialChecks`
- `ContainerFrame_ShowTutorialForItemButton`  `ContainerFrame_UpdateAll`  `ContainerFrame_UpdateLocked`  `ContainerFrame_UpdateLockedItem`  `ContainerFrame_UpdatePortraitPosition`
- `ContainsIf`  `ContributionCollectionFrame_LoadUI`  `ConvertID`  `ConvertItemToBindToAccount`  `ConvertPixelsToUI`
- `ConvertSecondsToUnits`  `CooldownBroadcaster_LoadUI`  `CooldownFrame_Clear`  `CooldownFrame_Set`  `CooldownFrame_SetDisplayAsPercentage`
- `CooldownManagerLayout_Create`  `CooldownManagerLayout_GetClassAndSpecTag`  `CooldownManagerLayout_GetCooldownInfo`  `CooldownManagerLayout_GetGroupBuffVisualAlerts`  `CooldownManagerLayout_GetHiddenGroupBuffs`
- `CooldownManagerLayout_GetID`  `CooldownManagerLayout_GetName`  `CooldownManagerLayout_GetNameExplicit`  `CooldownManagerLayout_GetOrderedCooldownIDs`  `CooldownManagerLayout_GetType`
- `CooldownManagerLayout_IsDefaultLayout`  `CooldownManagerLayout_SetGroupBuffVisualAlerts`  `CooldownManagerLayout_SetHiddenGroupBuffs`  `CooldownManagerLayout_SetIsDefault`  `CooldownManagerLayout_SetName`
- `CooldownManagerLayout_SetOrderedCooldownIDs`  `CooldownViewerAlert_Assign`  `CooldownViewerAlert_Create`  `CooldownViewerAlert_GetAlertStatus`  `CooldownViewerAlert_GetEvent`
- `CooldownViewerAlert_GetEventText`  `CooldownViewerAlert_GetPayload`  `CooldownViewerAlert_GetPayloadContextData`  `CooldownViewerAlert_GetPayloadText`  `CooldownViewerAlert_GetType`
- `CooldownViewerAlert_GetTypeAtlas`  `CooldownViewerAlert_GetTypeText`  `CooldownViewerAlert_GetValues`  `CooldownViewerAlert_Matches`  `CooldownViewerAlert_PlayAlert`
- `CooldownViewerAlert_SetEvent`  `CooldownViewerAlert_SetPayload`  `CooldownViewerAlert_SetType`  `CooldownViewerAlert_SetupTypeButton`  `CooldownViewerContextMenu_AddAlertEntryButton`
- `CooldownViewerContextMenu_AddNewAlertButton`  `CooldownViewerDraggedItem_Clear`  `CooldownViewerDraggedItem_Pickup`  `CooldownViewerDraggedItem_SetIsLegalTarget`  `CooldownViewerSettingsDataProvider_GetCategories`
- `CooldownViewer_MarkAuraCacheDirty`  `CooldownViewer_MarkTotemCacheDirty`  `CopyTable`  `CopyTableSafe`  `CopyToClipboard`
- `CopyTransformedValuesAsKeys`  `CopyValuesAsKeys`  `CountTable`  `CounterBar_GetDigit`  `CounterBar_GetNumberCoord`
- `CounterBar_OnUpdate`  `CounterBar_SetNumbers`  `CounterBar_SetStyle`  `CounterBar_SetStyleForUnit`  `CounterBar_SetUp`
- `CounterBar_UpdateCount`  `CovenantCalling_AreCallingsUnlocked`  `CovenantCalling_CheckCallings`  `CovenantCalling_Create`  `CovenantCalling_GetAvailableCount`
- `CovenantCalling_GetCompletedCount`  `CovenantCallings_LoadUI`  `CovenantPreviewFrame_LoadUI`  `CovenantRenown_LoadUI`  `CovenantSanctum_LoadUI`
- `CreateAbbreviateConfig`  `CreateAccumulator`  `CreateActorPool`  `CreateAdvancedQualitySectionInitializer`  `CreateAllocation`
- `CreateAnchor`  `CreateAndInitFromMixin`  `CreateAtlasMarkup`  `CreateAtlasMarkupWithAtlasSize`  `CreateAutoLootInitializer`
- `CreateBaseTooltipInfo`  `CreateButtonGroup`  `CreateCVarAccessor`  `CreateCanvasLayout`  `CreateCategoryObjectLookup`
- `CreateCatmullRomSpline`  `CreateChatChannelList`  `CreateChatTextToSpeechChannelList`  `CreateCircularBuffer`  `CreateColor`
- `CreateColorFromBestRGBHexString`  `CreateColorFromBytes`  `CreateColorFromHexString`  `CreateColorFromRGBAHexString`  `CreateColorFromRGBHexString`
- `CreateCombatLogContextMenu`  `CreateCommunitiesIconNotificationMarkup`  `CreateCompositor`  `CreateContinuableContainerForLFGRewards`  `CreateCounter`
- `CreateDataProvider`  `CreateDataProviderByIndexCount`  `CreateDataProviderWithAssignedKey`  `CreateDeselectableRadioButtonGroup`  `CreateFlags`
- `CreateFont`  `CreateFontFamily`  `CreateFontStringPool`  `CreateFontStringPoolCollection`  `CreateFrame`
- `CreateFrameFactory`  `CreateFramePool`  `CreateFramePoolCollection`  `CreateFrameWithOptions`  `CreateFromMixins`
- `CreateHDSDToggleOptions`  `CreateIndexRangeDataProvider`  `CreateInterpolator`  `CreateKeyChordString`  `CreateKeyChordStringFromTable`
- `CreateKeyChordStringUsingMetaKeyState`  `CreateKeybindingEntryInitializer`  `CreateKeybindingSectionInitializer`  `CreateLoopingSoundEffectEmitter`  `CreateMacro`
- `CreateMaskTexturePool`  `CreateMinimalSliderFormatter`  `CreateNewRaidProfile`  `CreateObjectPool`  `CreateObjectUpdater`
- `CreatePendingInviteConfirmationNames`  `CreatePendingInviteConfirmationText`  `CreatePendingInviteConfirmationText_AppendWarnings`  `CreatePendingInviteConfirmationText_GetWarnings`  `CreatePendingInviteConfirmationText_Request`
- `CreatePendingInviteConfirmationText_Suggest`  `CreatePredictedSetting`  `CreatePredictedToggle`  `CreateProfessionsEnchantFlyout`  `CreateProfessionsMCRFlyout`
- `CreateProfessionsOrderMCRFlyout`  `CreateProfessionsOrderRecraftFlyout`  `CreateProfessionsRecipeLoader`  `CreateProfessionsRecipeTransaction`  `CreateProfessionsRecraftFlyout`
- `CreateProfessionsSalvageFlyout`  `CreateRadioButtonGroup`  `CreateRectangle`  `CreateScrollBoxBiaxalPadding`  `CreateScrollBoxDragBehavior`
- `CreateScrollBoxLinearView`  `CreateScrollBoxListGridView`  `CreateScrollBoxListLinearView`  `CreateScrollBoxListSequenceView`  `CreateScrollBoxListTreeListView`
- `CreateScrollBoxPadding`  `CreateSecureActorPool`  `CreateSecureFontStringPool`  `CreateSecureFontStringPoolCollection`  `CreateSecureFramePool`
- `CreateSecureFramePoolCollection`  `CreateSecureMaskTexturePool`  `CreateSecureObjectPool`  `CreateSecureTexturePool`  `CreateSequencer`
- `CreateSettingsAddOnDisabledLabelInitializer`  `CreateSettingsButtonInitializer`  `CreateSettingsCheckboxDropdownInitializer`  `CreateSettingsCheckboxSliderInitializer`  `CreateSettingsCheckboxWithButtonInitializer`
- `CreateSettingsCheckboxWithColorSwatchInitializer`  `CreateSettingsExpandableSectionInitializer`  `CreateSettingsListSearchCategoryInitializer`  `CreateSettingsListSectionHeaderInitializer`  `CreateSimpleTextureMarkup`
- `CreateTabGroup`  `CreateTableBuilder`  `CreateTableEnumerator`  `CreateTableReverseEnumerator`  `CreateTemplateInfoCache`
- `CreateTextureMarkup`  `CreateTexturePool`  `CreateTreeDataProvider`  `CreateUnitHealPredictionCalculator`  `CreateUnsecuredFontStringPool`
- `CreateUnsecuredFramePool`  `CreateUnsecuredFramePoolCollection`  `CreateUnsecuredMaskTexturePool`  `CreateUnsecuredObjectPool`  `CreateUnsecuredRegionPoolInstance`
- `CreateUnsecuredTexturePool`  `CreateVector2D`  `CreateVector3D`  `CreateVector4D`  `CreateVerticalLayout`
- `CreateVoicePushToTalkBindingHandler`  `CreateWindow`  `CriteriaAlertFrame_SetUp`  `CurrentVersionHasNewUnseenSettings`  `CursorHasItem`
- `CursorHasMacro`  `CursorHasMoney`  `CursorHasSpell`  `CursorOnUpdate`  `CursorUpdate`
- `CustomizationDebugFrame_OnLoad`  `CustomizationDebugFrame_OnUpdate`  `DamageColor_OpenColorPicker`  `DeathRecap_GetEvents`  `DeathRecap_HasEvents`
- `DeathRecap_LoadUI`  `DebugTools_LoadUI`  `DebugTutorials`  `DeclineChannelInvite`  `DeclineGroup`
- `DeclineGuild`  `DeclineName`  `DeclineQuest`  `DeclineResurrect`  `DeclineSpellConfirmationPrompt`
- `DefaultCompactMiniFrameSetup`  `DefaultCompactUnitFrameSetup`  `DefaultWidgetLayout`  `DefineGameSettingsMacOpenInputMonitoringDialog`  `DefineGameSettingsMacOpenUniversalAccessDialog`
- `DeleteCursorItem`  `DeleteGMTicket`  `DeleteInboxItem`  `DeleteMacro`  `DeleteRaidProfile`
- `DeltaLerp`  `DemoteAssistant`  `DepositGuildBankMoney`  `DescendStop`  `DestinyFrame_OnEvent`
- `DestinyFrame_UpdateRecruitInfo`  `DestroyTotem`  `DetectWowMouse`  `DevTools_AddMessageHandler`  `DevTools_CreateDumpContext`
- `DevTools_Dump`  `DevTools_DumpCommand`  `DevTools_RunDump`  `DeveloperConsole_GetLastCommand`  `DeveloperConsole_RepeatLastCommand`
- `DigsiteCompleteToastFrame_SetUp`  `DismissCompanion`  `Dismount`  `DisplayChannelOwner`  `DisplayDungeonScoreLink`
- `DisplayInterfaceActionBlockedMessage`  `DisplayPvpRatingLink`  `DisplayUnitPopupTooltip`  `DisplayUniversalAccessDialogIfRequiredForVoiceChatKeybind`  `DoEmote`
- `DoMasterLootRoll`  `DoReadyCheck`  `DoesActivePlayerHaveMentorStatus`  `DoesAncestryInclude`  `DoesAncestryIncludeAny`
- `DoesCurrentLocaleSellExpansionLevels`  `DoesFollowerMatchCurrentGarrisonType`  `DoesTemplateExist`  `DrawLine`  `DrawOneHopLines`
- `DressUpBattlePet`  `DressUpBattlePetLink`  `DressUpCollectionAppearance`  `DressUpFrame_Show`  `DressUpFrames_UsesClassBackgrounds`
- `DressUpItemLink`  `DressUpItemLocation`  `DressUpItemTransmogInfo`  `DressUpItemTransmogInfoList`  `DressUpLink`
- `DressUpMount`  `DressUpMountLink`  `DressUpTexturePath`  `DressUpTransmogLink`  `DressUpTransmogSet`
- `DressUpVisual`  `DressUpVisualLink`  `DropCursorMoney`  `DumpGamepadBindingsToClipboard`  `DumpGamepadBindingsToWindow`
- `DungeonAppearsInRandomLFD`  `DungeonCompletionAlertFrameReward_OnEnter`  `DungeonCompletionAlertFrameReward_OnLeave`  `DungeonCompletionAlertFrameReward_SetReward`  `DungeonCompletionAlertFrameReward_SetRewardItem`
- `DungeonCompletionAlertFrameReward_SetRewardMoney`  `DungeonCompletionAlertFrameReward_SetRewardXP`  `DungeonCompletionAlertFrame_OnLoad`  `DungeonCompletionAlertFrame_SetUp`  `DungeonScoreLinkAddDungeonsToTable`
- `DynamicResizeButton_Resize`  `EJ_ClearSearch`  `EJ_EndSearch`  `EJ_GetContentTuningID`  `EJ_GetCreatureInfo`
- `EJ_GetCurrentTier`  `EJ_GetDifficulty`  `EJ_GetEncounterInfo`  `EJ_GetEncounterInfoByIndex`  `EJ_GetInstanceByIndex`
- `EJ_GetInstanceForMap`  `EJ_GetInstanceInfo`  `EJ_GetInvTypeSortOrder`  `EJ_GetLootFilter`  `EJ_GetMapEncounter`
- `EJ_GetNumEncountersForLootByIndex`  `EJ_GetNumLoot`  `EJ_GetNumSearchResults`  `EJ_GetNumTiers`  `EJ_GetSearchProgress`
- `EJ_GetSearchResult`  `EJ_GetSearchSize`  `EJ_GetSectionPath`  `EJ_GetTierInfo`  `EJ_HandleLinkPath`
- `EJ_InstanceIsRaid`  `EJ_IsLootListOutOfDate`  `EJ_IsSearchFinished`  `EJ_IsValidInstanceDifficulty`  `EJ_ResetLootFilter`
- `EJ_SelectEncounter`  `EJ_SelectInstance`  `EJ_SelectTier`  `EJ_SetDifficulty`  `EJ_SetLootFilter`
- `EJ_SetSearch`  `EditBox_ClearFocus`  `EditBox_ClearHighlight`  `EditBox_HandleTabbing`  `EditBox_HighlightText`
- `EditBox_OnTabPressed`  `EditBox_SetFocus`  `EditMacro`  `EditModeManagerFrame_EscapePressed`  `EjectPassengerFromSeat`
- `EmbeddedItemTooltip_Clear`  `EmbeddedItemTooltip_Hide`  `EmbeddedItemTooltip_PrepareForFollower`  `EmbeddedItemTooltip_PrepareForItem`  `EmbeddedItemTooltip_PrepareForSpell`
- `EmbeddedItemTooltip_SetCurrencyByID`  `EmbeddedItemTooltip_SetItemByID`  `EmbeddedItemTooltip_SetItemByQuestReward`  `EmbeddedItemTooltip_SetSpellByFirstQuestReward`  `EmbeddedItemTooltip_SetSpellByQuestReward`
- `EmbeddedItemTooltip_SetSpellWithTextureByID`  `EmbeddedItemTooltip_UpdateSize`  `EntitlementDeliveredAlertFrame_SetUp`  `EntitlementDelivered_OnClick`  `EnumerateFrames`
- `EnumerateServerChannels`  `EquipCursorItem`  `EquipPendingItem`  `EquipmentFlyoutButton_OnClick`  `EquipmentFlyoutButton_OnEnter`
- `EquipmentFlyoutButton_UpdateTooltip`  `EquipmentFlyoutButton_UpdateTooltipAnchors`  `EquipmentFlyoutPopoutButton_HideAll`  `EquipmentFlyoutPopoutButton_OnClick`  `EquipmentFlyoutPopoutButton_OnLoad`
- `EquipmentFlyoutPopoutButton_OnStateChanged`  `EquipmentFlyoutPopoutButton_RefreshVisualState`  `EquipmentFlyoutPopoutButton_ShowAll`  `EquipmentFlyout_ChangePage`  `EquipmentFlyout_CreateButton`
- `EquipmentFlyout_DisplayButton`  `EquipmentFlyout_DisplaySpecialButton`  `EquipmentFlyout_GetFrame`  `EquipmentFlyout_Hide`  `EquipmentFlyout_OnEvent`
- `EquipmentFlyout_OnHide`  `EquipmentFlyout_OnLoad`  `EquipmentFlyout_OnShow`  `EquipmentFlyout_OnUpdate`  `EquipmentFlyout_SetBackgroundTexture`
- `EquipmentFlyout_SetTooltipAnchor`  `EquipmentFlyout_Show`  `EquipmentFlyout_UpdateFlyout`  `EquipmentFlyout_UpdateItems`  `EquipmentManager_EquipContainerItem`
- `EquipmentManager_EquipInventoryItem`  `EquipmentManager_EquipItemByLocation`  `EquipmentManager_EquipSet`  `EquipmentManager_GetItemInfoByLocation`  `EquipmentManager_GetLocationData`
- `EquipmentManager_OnEvent`  `EquipmentManager_PutItemInInventory`  `EquipmentManager_RunAction`  `EquipmentManager_UnequipItemInSlot`  `EquipmentManager_UpdateFreeBagSpace`
- `EventTrace_LoadUI`  `ExecuteFrameScript`  `ExpandGuildTradeSkillHeader`  `ExpandQuestHeader`  `ExpandWarGameHeader`
- `ExpectedSpellResistance`  `Expertise_OnEnter`  `ExtraActionBar_CancelForceShow`  `ExtraActionBar_ForceEmpty`  `ExtraActionBar_ForceShowIfNeeded`
- `ExtraActionBar_OnLoad`  `ExtraActionBar_Update`  `ExtraActionButtonKey`  `ExtractColorValueFromHex`  `ExtractHyperlinkString`
- `ExtractQuestRewardID`  `FCFDockOverflowButton_OnClick`  `FCFDockOverflowButton_OnEvent`  `FCFDockOverflowButton_UpdatePulseState`  `FCFDockOverflowListButton_OnClick`
- `FCFDockOverflowListButton_SetValue`  `FCFDockOverflowList_Update`  `FCFDockOverflow_CloseLists`  `FCFDockScrollFrame_GetLeftmostTab`  `FCFDockScrollFrame_GetScrollDistanceNeeded`
- `FCFDockScrollFrame_JumpToTab`  `FCFDockScrollFrame_OnUpdate`  `FCFDock_AddChatFrame`  `FCFDock_CalculateTabSize`  `FCFDock_ForceReanchoring`
- `FCFDock_GetChatFrames`  `FCFDock_GetInsertIndex`  `FCFDock_GetNewTabAnchor`  `FCFDock_GetSelectedWindow`  `FCFDock_HasDockedChatFrame`
- `FCFDock_HideInsertHighlight`  `FCFDock_OnEvent`  `FCFDock_OnPrimarySizeChanged`  `FCFDock_OnUpdate`  `FCFDock_PlaceInsertHighlight`
- `FCFDock_RemoveChatFrame`  `FCFDock_ScrollToSelectedTab`  `FCFDock_SelectWindow`  `FCFDock_SetDirty`  `FCFDock_SetPrimary`
- `FCFDock_UpdateTabs`  `FCFManager_GetChatTarget`  `FCFManager_GetNumDedicatedFrames`  `FCFManager_RegisterDedicatedFrame`  `FCFManager_ShouldSuppressMessage`
- `FCFManager_ShouldSuppressMessageFlash`  `FCFManager_StopFlashOnDedicatedWindows`  `FCFManager_UnregisterDedicatedFrame`  `FCFMin_UpdateColors`  `FCFTab_GetChatTabByID`
- `FCFTab_OnDragStop`  `FCFTab_OnUpdate`  `FCFTab_UpdateAlpha`  `FCFTab_UpdateColors`  `FCF_CanOpenNewWindow`
- `FCF_CancelWindowColorSettings`  `FCF_CheckShowChatFrame`  `FCF_ClearFullScreenFrame`  `FCF_Close`  `FCF_CopyChatSettings`
- `FCF_CreateMinimizedFrame`  `FCF_DockFrame`  `FCF_DockUpdate`  `FCF_FadeInChatFrame`  `FCF_FadeInScrollbar`
- `FCF_FadeOutChatFrame`  `FCF_FadeOutScrollbar`  `FCF_FlagMinimizedPositionReset`  `FCF_FlashTab`  `FCF_GetButtonSide`
- `FCF_GetChatFrameByID`  `FCF_GetChatWindowInfo`  `FCF_GetCurrentChatFrame`  `FCF_GetCurrentChatFrameID`  `FCF_GetCurrentFullScreenFrame`
- `FCF_GetNextOpenChatWindowIndex`  `FCF_GetNumActiveChatFrames`  `FCF_HideOnFadeFinished`  `FCF_IsChatWindowIndexActive`  `FCF_IsChatWindowIndexReserved`
- `FCF_IsValidChatFrame`  `FCF_IterateActiveChatWindows`  `FCF_MaximizeFrame`  `FCF_MinimizeFrame`  `FCF_NewChatWindow`
- `FCF_OnUpdate`  `FCF_OpenNewWindow`  `FCF_OpenTemporaryWindow`  `FCF_PopInWindow`  `FCF_RedockAllWindows`
- `FCF_RemoveAllMessagesFromChanSender`  `FCF_RenameChatWindow_Popup`  `FCF_ResetAllWindows`  `FCF_ResetChatWindow`  `FCF_ResetChatWindows`
- `FCF_RestoreChatsToFrame`  `FCF_RestorePositionAndDimensions`  `FCF_SaveDock`  `FCF_SavePositionAndDimensions`  `FCF_SelectDockFrame`
- `FCF_SetButtonSide`  `FCF_SetChatWindowBackGroundColor`  `FCF_SetChatWindowFontSize`  `FCF_SetChatWindowOpacity`  `FCF_SetExpandedUninteractable`
- `FCF_SetFullScreenFrame`  `FCF_SetLocked`  `FCF_SetTabPosition`  `FCF_SetTemporaryWindowType`  `FCF_SetUninteractable`
- `FCF_SetWindowAlpha`  `FCF_SetWindowColor`  `FCF_SetWindowName`  `FCF_Set_NormalChat`  `FCF_StartAlertFlash`
- `FCF_StopAlertFlash`  `FCF_StopDragging`  `FCF_StripChatMsg`  `FCF_TabCompare`  `FCF_Tab_OnClick`
- `FCF_Tab_SetupMenu`  `FCF_ToggleLock`  `FCF_ToggleLockOnDockedFrame`  `FCF_ToggleUninteractable`  `FCF_UnDockFrame`
- `FCF_UpdateButtonSide`  `FCF_UpdateChatFrameParent`  `FCF_UpdateResizeButton`  `FCF_UpdateScrollbarAnchors`  `FadingFrame_CopyTextScalingTime`
- `FadingFrame_CopyTimes`  `FadingFrame_GetRemainingTime`  `FadingFrame_GetTextScalingMinHeight`  `FadingFrame_InitSlot`  `FadingFrame_OnLoad`
- `FadingFrame_OnUpdate`  `FadingFrame_SetFadeInTime`  `FadingFrame_SetFadeOutTime`  `FadingFrame_SetHoldTime`  `FadingFrame_SetTextScaling`
- `FadingFrame_Show`  `FadingFrame_StartTextScaling`  `FadingFrame_StopTextScaling`  `FadingFrame_UpdateTextScaling`  `FauxScrollFrame_GetChildFrames`
- `FauxScrollFrame_GetOffset`  `FauxScrollFrame_OnVerticalScroll`  `FauxScrollFrame_SetOffset`  `FauxScrollFrame_Update`  `FindBaseSpellByID`
- `FindFlyoutSlotBySpellID`  `FindInTable`  `FindInTableIf`  `FindSortedIndex`  `FindSpellBookSlotBySpellID`
- `FindSpellOverrideByID`  `FindValueInTableIf`  `FitToParent`  `FlagTutorial`  `Flags_CreateMask`
- `Flags_CreateMaskFromTable`  `FlashClientIcon`  `FlightMap_LoadUI`  `FlipCameraYaw`  `FloatingBattlePet_Show`
- `FloatingBattlePet_Toggle`  `FloatingChatFrameManager_OnEvent`  `FloatingChatFrameManager_OnLoad`  `FloatingChatFrame_OnMouseScroll`  `FloatingChatFrame_SetupScrolling`
- `FloatingChatFrame_Update`  `FloatingChatFrame_UpdateBackgroundAnchors`  `FloatingChatFrame_UpdateScroll`  `FloatingGarrisonFollowerAbility_Show`  `FloatingGarrisonFollowerAbility_Toggle`
- `FloatingGarrisonFollower_Show`  `FloatingGarrisonFollower_Toggle`  `FloatingGarrisonMissionTooltip_OnEvent`  `FloatingGarrisonMissionTooltip_OnHide`  `FloatingGarrisonMissionTooltip_OnShow`
- `FloatingGarrisonMission_Show`  `FloatingGarrisonMission_Toggle`  `FlowContainer_AddLineBreak`  `FlowContainer_AddObject`  `FlowContainer_AddPrimarySpacer`
- `FlowContainer_AddSpacer`  `FlowContainer_BeginAtomicAdd`  `FlowContainer_DoLayout`  `FlowContainer_EndAtomicAdd`  `FlowContainer_GetUsedBounds`
- `FlowContainer_Initialize`  `FlowContainer_PauseUpdates`  `FlowContainer_RemoveAllObjects`  `FlowContainer_RemoveObject`  `FlowContainer_ResumeUpdates`
- `FlowContainer_SetHorizontalSpacing`  `FlowContainer_SetMaxPerLine`  `FlowContainer_SetOrientation`  `FlowContainer_SetStartingOffset`  `FlowContainer_SetVerticalSpacing`
- `FlyoutHasSpell`  `FocusFrame_OpenMenu`  `FocusUnit`  `FollowUnit`  `ForceLogout`
- `ForceQuit`  `ForeverHub_OnCompartmentClick`  `ForeverHub_OnCompartmentEnter`  `ForeverHub_OnCompartmentLeave`  `ForfeitDuel`
- `FormatBindingKeyIntoText`  `FormatDisplayCopper`  `FormatFraction`  `FormatLargeNumber`  `FormatPaperDollTooltipStat`
- `FormatPercentage`  `FormatPercentageRounded`  `FormatPriceStrings`  `FormatShortDate`  `FormatUnreadMailTooltip`
- `FormatValueWithSign`  `FrameDeltaLerp`  `FrameTemplate_SetAtticHeight`  `FrameTemplate_SetButtonBarHeight`  `FreeTimerTrackerTimer`
- `FriendsFrameBattlenetFrame_HideSubFrames`  `FriendsFrameIgnorePlayerButton_OnClick`  `FriendsFrameMuteButton_OnClick`  `FriendsFrameSendMessageButton_OnClick`  `FriendsFrameTooltip_SetLine`
- `FriendsFrameUnsquelchButton_OnClick`  `FriendsFrame_BattlenetInviteByIndex`  `FriendsFrame_CheckBattlenetStatus`  `FriendsFrame_CheckQuickJoinHelpTip`  `FriendsFrame_ClickSummonButton`
- `FriendsFrame_FriendButtonSetSelection`  `FriendsFrame_GetBNetAccountNameAndStatus`  `FriendsFrame_GetBestUIPanelWidth`  `FriendsFrame_GetDisplayedInviteTypeAndGuid`  `FriendsFrame_GetFormattedCharacterName`
- `FriendsFrame_GetInviteRestriction`  `FriendsFrame_GetInviteRestrictionText`  `FriendsFrame_GetLastOnline`  `FriendsFrame_GetLastOnlineText`  `FriendsFrame_GetPlayerGUIDFromIndex`
- `FriendsFrame_GroupInvite`  `FriendsFrame_HideAllPotentialSubFrames`  `FriendsFrame_InviteOrRequestToJoin`  `FriendsFrame_OnEvent`  `FriendsFrame_OnHide`
- `FriendsFrame_OnLoad`  `FriendsFrame_OnShow`  `FriendsFrame_RemoveFriend`  `FriendsFrame_SelectFriend`  `FriendsFrame_SelectSquelched`
- `FriendsFrame_SendMessage`  `FriendsFrame_SetupTravelPassDropdown`  `FriendsFrame_ShouldShowSummonButton`  `FriendsFrame_ShowBNDropdown`  `FriendsFrame_ShowDropdown`
- `FriendsFrame_ShowSubFrame`  `FriendsFrame_SummonButton_OnShow`  `FriendsFrame_SummonButton_Update`  `FriendsFrame_UnBlock`  `FriendsFrame_UnIgnore`
- `FriendsFrame_Update`  `FriendsFrame_UpdateFriendButton`  `FriendsFrame_UpdateFriendInviteButton`  `FriendsFrame_UpdateFriendInviteHeaderButton`  `FriendsFrame_UpdateInsetVisibility`
- `FriendsFrame_UpdatePartyInviteButton`  `FriendsFrame_UpdatePartyInviteHeaderButton`  `FriendsFrame_UpdateQuickJoinTab`  `FriendsFrame_UpdateUIPanelWidth`  `FriendsFriendsFrame_Show`
- `FriendsListFrame_OnHide`  `FriendsListFrame_OnShow`  `FriendsListFrame_SetInviteHeaderAnimPlaying`  `FriendsListFrame_ToggleInvites`  `FriendsList_CanWhisperFriend`
- `FriendsList_CheckRIDWarning`  `FriendsList_ClosePendingInviteDialogs`  `FriendsList_Update`  `FullResourcePulse_OnEvent`  `GMChatFrame_LoadUI`
- `GMChatFrame_OnWhisperFromGM`  `GMError`  `GMEuropaBugsEnabled`  `GMEuropaComplaintsEnabled`  `GMEuropaSuggestionsEnabled`
- `GMEuropaTicketsEnabled`  `GMItemRestorationButtonEnabled`  `GMQuickTicketSystemEnabled`  `GMQuickTicketSystemThrottled`  `GMReportLag`
- `GMRequestPlayerInfo`  `GMResponseResolve`  `GMSurveyAnswer`  `GMSurveyAnswerSubmit`  `GMSurveyCommentSubmit`
- `GMSurveyNumAnswers`  `GMSurveyQuestion`  `GMSurveySubmit`  `GameDialog_MoneyFrameOnLoad`  `GameLimitedMode_GetLevelLimit`
- `GameLimitedMode_IsActive`  `GameLimitedMode_IsBankedXPActive`  `GameMenuFrame_EscapePressed`  `GameMenuFrame_IsShown`  `GameMenuFrame_Show`
- `GameTimeFrame_SetDate`  `GameTime_ComputeMilitaryTime`  `GameTime_ComputeMinutes`  `GameTime_ComputeStandardTime`  `GameTime_GetFormattedTime`
- `GameTime_GetGameTime`  `GameTime_GetLocalTime`  `GameTime_GetTime`  `GameTime_UpdateTooltip`  `GameTooltip_AddBlankLineToTooltip`
- `GameTooltip_AddBlankLinesToTooltip`  `GameTooltip_AddBodyLine`  `GameTooltip_AddColoredDoubleLine`  `GameTooltip_AddColoredLine`  `GameTooltip_AddColoredMoneyLine`
- `GameTooltip_AddDisabledLine`  `GameTooltip_AddErrorLine`  `GameTooltip_AddHighlightLine`  `GameTooltip_AddInstructionLine`  `GameTooltip_AddLineWithInputIcon`
- `GameTooltip_AddMoneyLine`  `GameTooltip_AddNewbieTip`  `GameTooltip_AddNormalLine`  `GameTooltip_AddProgressBar`  `GameTooltip_AddQuest`
- `GameTooltip_AddQuestRewardsToTooltip`  `GameTooltip_AddQuestTimeToTooltip`  `GameTooltip_AddStatusBar`  `GameTooltip_AddWidgetSet`  `GameTooltip_CalculatePadding`
- `GameTooltip_CheckAddQuestTimeToTooltip`  `GameTooltip_ClearAllStatusBars`  `GameTooltip_ClearMoney`  `GameTooltip_ClearProgressBars`  `GameTooltip_ClearStatusBarWatch`
- `GameTooltip_ClearStatusBars`  `GameTooltip_ClearStyle`  `GameTooltip_ClearWidgetSet`  `GameTooltip_CycleSecondaryComparedItem`  `GameTooltip_Hide`
- `GameTooltip_HideBattlePetTooltip`  `GameTooltip_HideEventHyperlink`  `GameTooltip_HideResetCursor`  `GameTooltip_HideShoppingTooltips`  `GameTooltip_HideTooltip`
- `GameTooltip_InsertFrame`  `GameTooltip_IsUpdateNeeded`  `GameTooltip_OnHide`  `GameTooltip_OnLoad`  `GameTooltip_OnShow`
- `GameTooltip_OnTooltipAddMoney`  `GameTooltip_OnUpdate`  `GameTooltip_SetBasicTooltip`  `GameTooltip_SetBottomInstructions`  `GameTooltip_SetBottomText`
- `GameTooltip_SetDefaultAnchor`  `GameTooltip_SetTitle`  `GameTooltip_SetTooltipWaitingForData`  `GameTooltip_ShowCompareItem`  `GameTooltip_ShowDisabledTooltip`
- `GameTooltip_ShowEventHyperlink`  `GameTooltip_ShowHyperlink`  `GameTooltip_ShowProgressBar`  `GameTooltip_ShowSimpleTooltip`  `GameTooltip_ShowStatusBar`
- `GameTooltip_SuppressAutomaticCompareItem`  `GameTooltip_UnitColor`  `GamepadGroupLootFrame_SetupGamepad`  `GarrisonAlertFrame_OnClick`  `GarrisonBuildingAlertFrame_SetUp`
- `GarrisonCommonFollowerAlertFrame_SetUp`  `GarrisonFollowerAbilityTooltipTemplate_SetAbility`  `GarrisonFollowerAbilityTooltip_Show`  `GarrisonFollowerAlertFrame_OnClick`  `GarrisonFollowerAlertFrame_OnEnter`
- `GarrisonFollowerAlertFrame_OnLeave`  `GarrisonFollowerAlertFrame_SetUp`  `GarrisonFollowerTooltipTemplate_BuildDefaultDataForID`  `GarrisonFollowerTooltipTemplate_GetValidAbilities`  `GarrisonFollowerTooltipTemplate_SetAbility`
- `GarrisonFollowerTooltipTemplate_SetAutoSpell`  `GarrisonFollowerTooltipTemplate_SetGarrisonFollower`  `GarrisonFollowerTooltipTemplate_SetShipyardFollower`  `GarrisonFollowerTooltip_Show`  `GarrisonFollowerTooltip_ShowWithData`
- `GarrisonLandingPage_Toggle`  `GarrisonMinimapBuilding_ShowPulse`  `GarrisonMinimapInvasion_ShowPulse`  `GarrisonMinimapMission_HidePulse`  `GarrisonMinimapMission_ShowPulse`
- `GarrisonMinimapShipmentCreated_ShowPulse`  `GarrisonMinimap_CheckQueuedHelpTip`  `GarrisonMinimap_CheckShowCovenantCallingsNotification`  `GarrisonMinimap_ClearQueuedHelpTip`  `GarrisonMinimap_HideHelpTip`
- `GarrisonMinimap_OnCallingsUpdated`  `GarrisonMinimap_SetQueuedHelpTip`  `GarrisonMissionAlertFrame_SetUp`  `GarrisonRandomMissionAlertFrame_SetUp`  `GarrisonShipFollowerAlertFrame_SetUp`
- `GarrisonTalentAlertFrame_SetUp`  `GearSetButton_OnClick`  `GearSetButton_OnDoubleClick`  `GearSetButton_OnDrag`  `GearSetButton_OnEnter`
- `GearSetButton_OpenPopup`  `GearSetButton_SetSpecInfo`  `GearSetButton_UpdateSpecInfo`  `GearSetEditButton_OnMouseDown`  `GenerateClosure`
- `GenerateFlatClosure`  `GenericTraitUI_LoadUI`  `GetAccountExpansionLevel`  `GetAchievementCategory`  `GetAchievementComparisonInfo`
- `GetAchievementCriteriaInfo`  `GetAchievementCriteriaInfoByID`  `GetAchievementGuildRep`  `GetAchievementInfo`  `GetAchievementInfoFromHyperlink`
- `GetAchievementLink`  `GetAchievementNumCriteria`  `GetAchievementNumRewards`  `GetAchievementReward`  `GetAchievementSearchProgress`
- `GetAchievementSearchSize`  `GetActionAutocast`  `GetActionBarPage`  `GetActionBarToggles`  `GetActionButtonForID`
- `GetActionCharges`  `GetActionCooldown`  `GetActionCount`  `GetActionInfo`  `GetActionLossOfControlCooldown`
- `GetActionText`  `GetActionTexture`  `GetActiveArtifactByRace`  `GetActiveLevel`  `GetActiveLootRollIDs`
- `GetActiveQuestID`  `GetActiveTitle`  `GetAddOnCPUUsage`  `GetAddOnMemoryUsage`  `GetAllowLowLevelRaid`
- `GetAllowRecentAlliesSeeLocation`  `GetAlternativeDefaultLanguage`  `GetAppropriateTooltip`  `GetAppropriateTopLevelParent`  `GetArchaeologyInfo`
- `GetArchaeologyRaceInfo`  `GetArchaeologyRaceInfoByID`  `GetAreaPOIsForPlayerByMapIDCached`  `GetAreaSpiritHealerTime`  `GetAreaText`
- `GetArenaOpponentSpec`  `GetArmorPenetration`  `GetArtifactInfoByRace`  `GetArtifactProgress`  `GetAtlasSize`
- `GetAttackPowerForStat`  `GetAutoCompletePresenceID`  `GetAutoCompleteRealms`  `GetAutoCompleteResults`  `GetAutoDeclineGuildInvites`
- `GetAutoDeclineNeighborhoodInvites`  `GetAutoQuestPopUp`  `GetAvailableBandwidth`  `GetAvailableLevel`  `GetAvailableLocaleInfo`
- `GetAvailableLocales`  `GetAvailableQuestInfo`  `GetAvailableTitle`  `GetAverageItemLevel`  `GetAvoidance`
- `GetBNPlayerCommunityLink`  `GetBNPlayerLink`  `GetBackgroundForRole`  `GetBackgroundForRoleEnum`  `GetBackgroundLoadingStatus`
- `GetBackgroundTexCoordsForRole`  `GetBackpackFrame`  `GetBagIDFromBankTypeAndSlot`  `GetBaseDifficultyID`  `GetBattlePetAbilityHyperlink`
- `GetBattlefieldArenaFaction`  `GetBattlefieldEstimatedWaitTime`  `GetBattlefieldInstanceExpiration`  `GetBattlefieldInstanceRunTime`  `GetBattlefieldMapIconScale`
- `GetBattlefieldPortExpiration`  `GetBattlefieldScore`  `GetBattlefieldStatData`  `GetBattlefieldStatus`  `GetBattlefieldTeamInfo`
- `GetBattlefieldTimeWaited`  `GetBattlefieldWinner`  `GetBattlegroundPoints`  `GetBestFlexRaidChoice`  `GetBestRFChoice`
- `GetBillingTimeRested`  `GetBindLocation`  `GetBindWarning`  `GetBinding`  `GetBindingAction`
- `GetBindingFromClick`  `GetBindingFromInput`  `GetBindingFullInput`  `GetBindingKey`  `GetBindingKeyForAction`
- `GetBindingName`  `GetBindingText`  `GetBlockChance`  `GetBodyTypeAtlases`  `GetBonusBarIndex`
- `GetBonusBarOffset`  `GetBonusRollEncounterJournalLinkDifficulty`  `GetBossPortraitFrameData`  `GetBottomManagedFrameContainer`  `GetBuildInfo`
- `GetBuildOption`  `GetButtonMetatable`  `GetBuybackItemInfo`  `GetBuybackItemLink`  `GetCVar`
- `GetCVarBitfield`  `GetCVarBool`  `GetCVarDefault`  `GetCVarNumberOrDefault`  `GetCVarTable`
- `GetCVarTableValue`  `GetCalendarEventLink`  `GetCallPetSpellInfo`  `GetCallstackHeight`  `GetCameraFOVDefaults`
- `GetCameraZoom`  `GetCategoryAchievementPoints`  `GetCategoryInfo`  `GetCategoryList`  `GetCategoryNumAchievements`
- `GetCemeteryPreference`  `GetChannelDisplayInfo`  `GetChannelList`  `GetChannelName`  `GetChannelTypeFromPartyCategory`
- `GetChatAdditionalColor`  `GetChatTimestampFormat`  `GetChatTypeIndex`  `GetChatUnitColor`  `GetChatWindowChannels`
- `GetChatWindowInfo`  `GetChatWindowMessages`  `GetChatWindowSavedDimensions`  `GetChatWindowSavedPosition`  `GetClampedCurrentExpansionLevel`
- `GetClassAtlas`  `GetClassColor`  `GetClassColorObj`  `GetClassColoredTextForUnit`  `GetClassInfo`
- `GetClassicExpansionLevel`  `GetClickFrame`  `GetClientDisplayExpansionLevel`  `GetClubFinderLink`  `GetClubTicketLink`
- `GetCollapsingStarCost`  `GetColorForCurrencyReward`  `GetCombatRating`  `GetCombatRatingBonus`  `GetCombatRatingBonusForCombatRatingValue`
- `GetComboPoints`  `GetCommunitiesChatPermissionOptions`  `GetCommunitiesErrorString`  `GetCommunityLink`  `GetCompanionInfo`
- `GetComparisonAchievementPoints`  `GetComparisonCategoryNumAchievements`  `GetComparisonStatistic`  `GetConvertedKeyOrButton`  `GetCorpseRecoveryDelay`
- `GetCorruption`  `GetCorruptionResistance`  `GetCreatureDifficultyColor`  `GetCreditsDisplayInfo`  `GetCritChance`
- `GetCritChanceFromStat`  `GetCritChanceProvidesParryEffect`  `GetCriteriaSpell`  `GetCurrenciesString`  `GetCurrencyString`
- `GetCurrentArenaSeason`  `GetCurrentBindingSet`  `GetCurrentCinematicSummary`  `GetCurrentCombatTextEventInfo`  `GetCurrentEnvironment`
- `GetCurrentEventID`  `GetCurrentGlyphNameForSpell`  `GetCurrentGraphicsAPI`  `GetCurrentGraphicsSetting`  `GetCurrentGuildBankTab`
- `GetCurrentKeyBoardFocus`  `GetCurrentLevelFeatures`  `GetCurrentRegion`  `GetCurrentRegionName`  `GetCurrentScaledResolution`
- `GetCurrentScenarioType`  `GetCurrentTitle`  `GetCursorCenterPosition`  `GetCursorDelta`  `GetCursorInfo`
- `GetCursorMoney`  `GetCursorPosition`  `GetDailyQuestsCompleted`  `GetDeathRecapLink`  `GetDeathStaticPopup`
- `GetDefaultLanguage`  `GetDefaultScale`  `GetDemotionRank`  `GetDenominationsFromCopper`  `GetDifficultyColor`
- `GetDifficultyInfo`  `GetDiscordUserCommunityLink`  `GetDiscordUserLink`  `GetDisplayedInviteType`  `GetDodgeChance`
- `GetDodgeChanceFromAttribute`  `GetDownloadedPercentage`  `GetDungeonDifficultyID`  `GetDungeonForRandomSlot`  `GetDungeonScoreLink`
- `GetEditBoxMetatable`  `GetEditModeAuraDataProvider`  `GetEnemyDodgeChance`  `GetEnemyParryChance`  `GetEquipmentNameFromSpell`
- `GetErrorCallstackHeight`  `GetEventCPUUsage`  `GetEventTime`  `GetEvictionTimeRemaining`  `GetExpansionDisplayInfo`
- `GetExpansionForLevel`  `GetExpansionLevel`  `GetExpansionName`  `GetExpansionTrialInfo`  `GetExpertise`
- `GetExpertisePercent`  `GetExtraBarIndex`  `GetFactionColor`  `GetFailedPVPTalentIDs`  `GetFailedTalentIDs`
- `GetFileIDFromPath`  `GetFileStreamingStatus`  `GetFilteredAchievementID`  `GetFinalAtlasFromTextureKitIfExists`  `GetFinalNameFromTextureKit`
- `GetFixedLink`  `GetFlexRaidDungeonInfo`  `GetFlyoutID`  `GetFlyoutInfo`  `GetFlyoutSlotInfo`
- `GetFollowerTypeIDFromSpell`  `GetFontInfo`  `GetFontStringMetatable`  `GetFonts`  `GetFormattedItemQuantity`
- `GetFrameCPUUsage`  `GetFrameHandle`  `GetFrameHandleFrame`  `GetFrameMetatable`  `GetFramerate`
- `GetFramesRegisteredForEvent`  `GetFunctionCPUUsage`  `GetGMLink`  `GetGMStatus`  `GetGMTicket`
- `GetGameMessageInfo`  `GetGameTime`  `GetGarrisonMissionFrameNameForFollowerType`  `GetGarrisonTalentCostString`  `GetGarrisonTypeForFollowerType`
- `GetGeneralPlaystyleString`  `GetGlancingBlowChance`  `GetGlancingBlowPenalty`  `GetGlobalEnvironment`  `GetGraphicsAPIs`
- `GetGraphicsCVarValueForQualityLevel`  `GetGreetingText`  `GetGroupMemberCounts`  `GetGroupMemberCountsForDisplay`  `GetGuildAchievementMemberInfo`
- `GetGuildAchievementMembers`  `GetGuildAchievementNumMembers`  `GetGuildBankBonusDepositMoney`  `GetGuildBankItemInfo`  `GetGuildBankItemLink`
- `GetGuildBankMoney`  `GetGuildBankMoneyTransaction`  `GetGuildBankTabCost`  `GetGuildBankTabInfo`  `GetGuildBankTabPermissions`
- `GetGuildBankText`  `GetGuildBankTransaction`  `GetGuildBankWithdrawGoldLimit`  `GetGuildBankWithdrawMoney`  `GetGuildCategoryList`
- `GetGuildChallengeInfo`  `GetGuildCharterCost`  `GetGuildEventInfo`  `GetGuildFactionGroup`  `GetGuildInfo`
- `GetGuildInfoText`  `GetGuildLogoInfo`  `GetGuildMemberRecipes`  `GetGuildNewsFilters`  `GetGuildNewsMemberName`
- `GetGuildNewsSort`  `GetGuildPerkInfo`  `GetGuildRecipeInfoPostQuery`  `GetGuildRecipeMember`  `GetGuildRenameRequired`
- `GetGuildRewardInfo`  `GetGuildRosterInfo`  `GetGuildRosterLargestAchievementPoints`  `GetGuildRosterLastOnline`  `GetGuildRosterMOTD`
- `GetGuildRosterSelection`  `GetGuildRosterShowOffline`  `GetGuildTabardFiles`  `GetGuildTradeSkillInfo`  `GetHaste`
- `GetHealthRegen`  `GetHealthRegenFromSpirit`  `GetHighlightedNumberDifferenceString`  `GetHitModifier`  `GetHomePartyInfo`
- `GetHonorableKillsHeaderTextID`  `GetIconForRole`  `GetIconForRoleEnum`  `GetInboxHeaderInfo`  `GetInboxInvoiceInfo`
- `GetInboxItem`  `GetInboxItemLink`  `GetInboxNumItems`  `GetInboxText`  `GetInspectArenaData`
- `GetInspectHonorData`  `GetInspectSpecialization`  `GetInspectTalent`  `GetInstanceBootTimeRemaining`  `GetInstanceInfo`
- `GetInstanceLockTimeRemaining`  `GetInstanceLockTimeRemainingEncounter`  `GetInventoryAlertStatus`  `GetInventoryItemBroken`  `GetInventoryItemCooldown`
- `GetInventoryItemCount`  `GetInventoryItemDurability`  `GetInventoryItemEquippedUnusable`  `GetInventoryItemID`  `GetInventoryItemLink`
- `GetInventoryItemQuality`  `GetInventoryItemTexture`  `GetInventoryItemsForSlot`  `GetInventorySlotInfo`  `GetInviteConfirmationInfo`
- `GetIsPVPInactive`  `GetItemButtonBackgroundTexture`  `GetItemButtonCount`  `GetItemButtonIconTexture`  `GetItemInfoFromHyperlink`
- `GetItemLevelColor`  `GetJailersTowerLevel`  `GetJournalInfoForSpellConfirmation`  `GetKeyRingSize`  `GetKeysArray`
- `GetKeysArraySortedByValue`  `GetKnownTitles`  `GetLFDChoiceCollapseState`  `GetLFDChoiceEnabledState`  `GetLFDChoiceOrder`
- `GetLFDLockInfo`  `GetLFDLockPlayerCount`  `GetLFDRoleLockInfo`  `GetLFDRoleRestrictions`  `GetLFGBootProposal`
- `GetLFGCategoryForID`  `GetLFGCompletionReward`  `GetLFGCompletionRewardItem`  `GetLFGCompletionRewardItemLink`  `GetLFGDeserterExpiration`
- `GetLFGDungeonEncounterInfo`  `GetLFGDungeonInfo`  `GetLFGDungeonNumEncounters`  `GetLFGDungeonRewardCapBarInfo`  `GetLFGDungeonRewardCapInfo`
- `GetLFGDungeonRewardInfo`  `GetLFGDungeonRewardLink`  `GetLFGDungeonRewards`  `GetLFGDungeonShortageRewardInfo`  `GetLFGDungeonShortageRewardLink`
- `GetLFGInfoServer`  `GetLFGInviteRoleAvailability`  `GetLFGInviteRoleRestrictions`  `GetLFGMode`  `GetLFGProposal`
- `GetLFGProposalEncounter`  `GetLFGProposalMember`  `GetLFGQueueStats`  `GetLFGQueuedList`  `GetLFGRandomCooldownExpiration`
- `GetLFGRandomDungeonInfo`  `GetLFGReadyCheckUpdate`  `GetLFGReadyCheckUpdateBattlegroundInfo`  `GetLFGRoleShortageRewards`  `GetLFGRoleUpdate`
- `GetLFGRoleUpdateBattlegroundInfo`  `GetLFGRoleUpdateMember`  `GetLFGRoleUpdateSlot`  `GetLFGRoles`  `GetLFGSuspendedPlayers`
- `GetLFRChoiceOrder`  `GetLanguageByIndex`  `GetLatestCompletedAchievements`  `GetLatestCompletedComparisonAchievements`  `GetLatestThreeSenders`
- `GetLatestUpdatedComparisonStats`  `GetLatestUpdatedStats`  `GetLegacyRaidDifficultyID`  `GetLifesteal`  `GetLocalGameTime`
- `GetLocale`  `GetLooseMacroIcons`  `GetLooseMacroItemIcons`  `GetLootInfo`  `GetLootRollItemInfo`
- `GetLootRollItemLink`  `GetLootRollTimeLeft`  `GetLootSlotInfo`  `GetLootSlotLink`  `GetLootSlotType`
- `GetLootSourceInfo`  `GetLootSpecialization`  `GetLootThreshold`  `GetMacroBody`  `GetMacroIcons`
- `GetMacroIndexByName`  `GetMacroInfo`  `GetMacroItem`  `GetMacroItemIcons`  `GetMacroSpell`
- `GetManaRegen`  `GetManaRegenFromSpirit`  `GetManagedEnvironment`  `GetMasterLootCandidate`  `GetMastery`
- `GetMasteryEffect`  `GetMaterialTextColors`  `GetMaxBattlefieldID`  `GetMaxLevelForExpansionLevel`  `GetMaxLevelForLatestExpansion`
- `GetMaxLevelForPlayerExpansion`  `GetMaxNumCUFProfiles`  `GetMaxPlayerLevel`  `GetMaxRenderScale`  `GetMaxRewardCurrencies`
- `GetMaxSpellStartRecoveryOffset`  `GetMaxTalentTier`  `GetMaxUIPanelsWidth`  `GetMaximumExpansionLevel`  `GetMeleeHaste`
- `GetMerchantCurrencies`  `GetMerchantFilter`  `GetMerchantItemCostInfo`  `GetMerchantItemCostItem`  `GetMerchantItemID`
- `GetMerchantItemLink`  `GetMerchantItemMaxStack`  `GetMerchantNumItems`  `GetMessageTypeColor`  `GetMessageTypeState`
- `GetMicroIconForRole`  `GetMicroIconForRoleEnum`  `GetMinRenderScale`  `GetMinimapZoneText`  `GetMinimumExpansionLevel`
- `GetMirrorTimerInfo`  `GetMirrorTimerProgress`  `GetModResilienceDamageReduction`  `GetModifiedClick`  `GetModifiedClickAction`
- `GetMoney`  `GetMoneyFrame`  `GetMoneyString`  `GetMoneyTypeInfoField`  `GetMonitorAspectRatio`
- `GetMonitorCount`  `GetMonitorName`  `GetMouseButtonClicked`  `GetMouseButtonName`  `GetMouseFoci`
- `GetMovieDownloadProgress`  `GetMultiCastBarIndex`  `GetMultiCastTotemSpells`  `GetNameAndServerNameFromGUID`  `GetNativeRealmID`
- `GetNegativeCorruptionEffectInfo`  `GetNetIpTypes`  `GetNetStats`  `GetNewActionHighlightMark`  `GetNextAchievement`
- `GetNextAvailableRaidTargetMarkerIndex`  `GetNextCompleatedTutorial`  `GetNextFriendlyRaidTargetMarkerIndex`  `GetNextHostileRaidTargetMarkerIndex`  `GetNextPendingInviteConfirmation`
- `GetNormalizedRealmName`  `GetNumActiveQuests`  `GetNumArchaeologyRaces`  `GetNumArenaOpponentSpecs`  `GetNumArenaOpponents`
- `GetNumArtifactsByRace`  `GetNumAutoQuestPopUps`  `GetNumAvailableQuests`  `GetNumBattlefieldFlagPositions`  `GetNumBattlefieldScores`
- `GetNumBattlefieldVehicles`  `GetNumBattlegroundTypes`  `GetNumBindings`  `GetNumBuybackItems`  `GetNumChannelMembers`
- `GetNumClasses`  `GetNumCompanions`  `GetNumComparisonCompletedAchievements`  `GetNumCompletedAchievements`  `GetNumDeclensionSets`
- `GetNumDisplayChannels`  `GetNumDungeonForRandomSlot`  `GetNumExpansions`  `GetNumFilteredAchievements`  `GetNumFlexRaidDungeons`
- `GetNumFlyouts`  `GetNumGroupChannels`  `GetNumGroupMembers`  `GetNumGuildBankMoneyTransactions`  `GetNumGuildBankTabs`
- `GetNumGuildBankTransactions`  `GetNumGuildChallenges`  `GetNumGuildEvents`  `GetNumGuildMembers`  `GetNumGuildNews`
- `GetNumGuildPerks`  `GetNumGuildRewards`  `GetNumGuildTradeSkill`  `GetNumLanguages`  `GetNumLootItems`
- `GetNumMacros`  `GetNumMembersInRank`  `GetNumModifiedClickActions`  `GetNumPetitionNames`  `GetNumQuestChoices`
- `GetNumQuestCurrencies`  `GetNumQuestItemDrops`  `GetNumQuestItems`  `GetNumQuestLeaderBoards`  `GetNumQuestLogChoices`
- `GetNumQuestLogRewardFactions`  `GetNumQuestLogRewards`  `GetNumQuestLogTasks`  `GetNumQuestRewards`  `GetNumRFDungeons`
- `GetNumRaidProfiles`  `GetNumRandomDungeons`  `GetNumRandomScenarios`  `GetNumRoutes`  `GetNumSavedInstances`
- `GetNumSavedWorldBosses`  `GetNumScenarios`  `GetNumShapeshiftForms`  `GetNumSpecGroups`  `GetNumSpecializations`
- `GetNumSubgroupMembers`  `GetNumTitles`  `GetNumTotemSlots`  `GetNumTrainerServices`  `GetNumTreasurePickerItems`
- `GetNumUnspentPvpTalents`  `GetNumUnspentTalents`  `GetNumWarGameTypes`  `GetNumWatchedTokens`  `GetOSLocale`
- `GetObjectiveText`  `GetOffhandHitModifier`  `GetOnBarHighlightMark`  `GetOptOutOfLoot`  `GetOrCreateTableEntry`
- `GetOrCreateTableEntryByCallback`  `GetOrCreateTableEntryByMethod`  `GetOverrideAPBySpellPower`  `GetOverrideBarIndex`  `GetOverrideBarSkin`
- `GetOverrideSpellPowerByAP`  `GetPVPDesired`  `GetPVPGearStatRules`  `GetPVPLifetimeStats`  `GetPVPRoles`
- `GetPVPSessionStats`  `GetPVPTimer`  `GetPVPYesterdayStats`  `GetPairsArray`  `GetPaperDollSideBarFrame`
- `GetParryChance`  `GetParryChanceFromAttribute`  `GetPartyAssignment`  `GetPartyCategoryFromChannelType`  `GetPartyLFGBackfillInfo`
- `GetPartyLFGID`  `GetPendingGlyphName`  `GetPendingInviteConfirmations`  `GetPersonalRatedInfo`  `GetPetActionCooldown`
- `GetPetActionInfo`  `GetPetActionSlotUsable`  `GetPetActionsUsable`  `GetPetCritChance`  `GetPetDodgeChance`
- `GetPetExperience`  `GetPetHitChanceModifier`  `GetPetIcon`  `GetPetMeleeHaste`  `GetPetSpellBonusDamage`
- `GetPetSpellHitChanceModifier`  `GetPetTimeRemaining`  `GetPetitionInfo`  `GetPetitionNameInfo`  `GetPhysicalScreenSize`
- `GetPlayerActorLabelTag`  `GetPlayerBottomManagedFrameContainer`  `GetPlayerCommunityLink`  `GetPlayerFacing`  `GetPlayerFactionGroup`
- `GetPlayerGuid`  `GetPlayerInfoByGUID`  `GetPlayerLink`  `GetPlayerTradeCurrency`  `GetPlayerTradeMoney`
- `GetPossessInfo`  `GetPowerBarColor`  `GetPowerRegen`  `GetPowerRegenForPowerType`  `GetPrevCompleatedTutorial`
- `GetPreviousAchievement`  `GetPreviousArenaSeason`  `GetPrimaryGarrisonFollowerType`  `GetPrimarySpecialization`  `GetProfessionInfo`
- `GetProfessions`  `GetProgressText`  `GetPromotionRank`  `GetProtocolTypes`  `GetPvpPowerDamage`
- `GetPvpPowerHealing`  `GetPvpRatingLink`  `GetPvpTalentInfoByID`  `GetPvpTalentInfoBySpecialization`  `GetPvpTalentLink`
- `GetQuestBackgroundMaterial`  `GetQuestCurrencyID`  `GetQuestDifficultyColor`  `GetQuestExpansion`  `GetQuestFactionGroup`
- `GetQuestID`  `GetQuestItemInfo`  `GetQuestItemInfoLootType`  `GetQuestItemLink`  `GetQuestLink`
- `GetQuestLogChoiceInfo`  `GetQuestLogChoiceInfoLootType`  `GetQuestLogCompletionText`  `GetQuestLogCriteriaSpell`  `GetQuestLogItemDrop`
- `GetQuestLogItemLink`  `GetQuestLogLeaderBoard`  `GetQuestLogPortraitTurnIn`  `GetQuestLogQuestText`  `GetQuestLogQuestType`
- `GetQuestLogRewardArtifactXP`  `GetQuestLogRewardFactionInfo`  `GetQuestLogRewardHonor`  `GetQuestLogRewardInfo`  `GetQuestLogRewardMoney`
- `GetQuestLogRewardSkillPoints`  `GetQuestLogRewardTitle`  `GetQuestLogRewardXP`  `GetQuestLogSpecialItemCooldown`  `GetQuestLogSpecialItemInfo`
- `GetQuestLogTimeLeft`  `GetQuestMoneyToGet`  `GetQuestObjectiveInfo`  `GetQuestPOIBlobCount`  `GetQuestPOILeaderBoard`
- `GetQuestPOIs`  `GetQuestPortraitGiver`  `GetQuestPortraitTurnIn`  `GetQuestProgressBarPercent`  `GetQuestResetTime`
- `GetQuestReward`  `GetQuestSortIndex`  `GetQuestText`  `GetQuestUiMapID`  `GetQuestsOnMapCached`
- `GetRFDungeonInfo`  `GetRaceAtlas`  `GetRaidDifficultyID`  `GetRaidProfileFlattenedOptions`  `GetRaidProfileName`
- `GetRaidProfileOption`  `GetRaidProfileSavedPosition`  `GetRaidRosterInfo`  `GetRaidTargetIndex`  `GetRandomArgument`
- `GetRandomArrayEntry`  `GetRandomDungeonBestChoice`  `GetRandomScenarioBestChoice`  `GetRandomScenarioInfo`  `GetRandomTableValue`
- `GetRangedAttackPowerForStat`  `GetRangedCritChance`  `GetRangedHaste`  `GetRangedHitModifier`  `GetRatedBattleGroundInfo`
- `GetReadonlyRestrictedTable`  `GetReadyCheckStatus`  `GetReadyCheckTimeLeft`  `GetRealZoneText`  `GetRealmID`
- `GetRealmName`  `GetRelativeDifficultyColor`  `GetReleaseTimeRemaining`  `GetRepairAllCost`  `GetResSicknessDuration`
- `GetRestState`  `GetRestrictedAccountData`  `GetRewardArtifactXP`  `GetRewardHonor`  `GetRewardMoney`
- `GetRewardNumSkillUps`  `GetRewardPackArtifactPower`  `GetRewardPackCurrencies`  `GetRewardPackItems`  `GetRewardPackMoney`
- `GetRewardPackTitle`  `GetRewardPackTitleName`  `GetRewardSkillLineID`  `GetRewardSkillPoints`  `GetRewardText`
- `GetRewardTitle`  `GetRewardXP`  `GetRightManagedFrameContainer`  `GetRuneCooldown`  `GetRuneCount`
- `GetRunningMacro`  `GetRunningMacroButton`  `GetSavedInstanceChatLink`  `GetSavedInstanceEncounterInfo`  `GetSavedInstanceInfo`
- `GetSavedWorldBossInfo`  `GetScaledCenter`  `GetScalingQuestDifficultyColor`  `GetScenariosChoiceOrder`  `GetSchoolString`
- `GetScreenDPIScale`  `GetScreenHeight`  `GetScreenWidth`  `GetScriptBucketThrottleLimits`  `GetScriptCPUUsage`
- `GetSecondsUntilParentalControlsKick`  `GetSelectedArtifactInfo`  `GetSelectedDisplayChannel`  `GetSelectedWarGameType`  `GetSendMailCOD`
- `GetSendMailItem`  `GetSendMailItemLink`  `GetSendMailMoney`  `GetSendMailPrice`  `GetServerExpansionLevel`
- `GetServerTime`  `GetSessionTime`  `GetShapeshiftForm`  `GetShapeshiftFormCooldown`  `GetShapeshiftFormID`
- `GetShapeshiftFormInfo`  `GetSheathState`  `GetShieldBlock`  `GetSoundEntryCount`  `GetSourceLocation`
- `GetSpecializationInfoByID`  `GetSpecializationInfoForClassID`  `GetSpecializationInfoForSpecID`  `GetSpecializationNameForSpecID`  `GetSpecializationRole`
- `GetSpecializationRoleByID`  `GetSpecializationRoleEnum`  `GetSpecializationRoleEnumByID`  `GetSpecializationSpells`  `GetSpecializationSystem`
- `GetSpecsForSpell`  `GetSpeed`  `GetSpellBaseCooldown`  `GetSpellBonusDamage`  `GetSpellBonusHealing`
- `GetSpellConfirmationPromptsInfo`  `GetSpellCritChance`  `GetSpellCritChanceFromStat`  `GetSpellHitModifier`  `GetSpellNameColor`
- `GetSpellPenetration`  `GetSpellQueueWindow`  `GetSpellsForCharacterUpgradeTier`  `GetStatistic`  `GetStatisticsCategoryList`
- `GetStringFromModifiers`  `GetSturdiness`  `GetSubZoneText`  `GetSuggestedGroupSize`  `GetTabardCreationCost`
- `GetTabardInfo`  `GetTableColor`  `GetTableLength`  `GetTalentData`  `GetTalentInfoByID`
- `GetTalentInfoBySpecialization`  `GetTalentLink`  `GetTalentTierInfo`  `GetTargetTradeCurrency`  `GetTargetTradeMoney`
- `GetTaskInfo`  `GetTaskPOIs`  `GetTasksOnMapCached`  `GetTasksTable`  `GetTaxiBenchmarkMode`
- `GetTaxiMapID`  `GetTempShapeshiftBarIndex`  `GetTexCoordsByGrid`  `GetTexCoordsForOldRoleSmallCircle`  `GetTexCoordsForOldRoleSmallCircleEnum`
- `GetTexCoordsForRole`  `GetTexCoordsForRoleSmall`  `GetTexCoordsForRoleSmallCircle`  `GetText`  `GetTextureInfo`
- `GetTextureMetatable`  `GetThreatStatusColor`  `GetTickTime`  `GetTime`  `GetTimePreciseSec`
- `GetTimeStringFromSeconds`  `GetTitleName`  `GetTitleText`  `GetTotalAchievementPoints`  `GetTotemCannotDismiss`
- `GetTotemDuration`  `GetTotemInfo`  `GetTotemTimeLeft`  `GetTradePlayerItemInfo`  `GetTradePlayerItemLink`
- `GetTradeTargetItemInfo`  `GetTradeTargetItemLink`  `GetTrainerGreetingText`  `GetTrainerSelectionIndex`  `GetTrainerServiceAbilityReq`
- `GetTrainerServiceCost`  `GetTrainerServiceDescription`  `GetTrainerServiceIcon`  `GetTrainerServiceInfo`  `GetTrainerServiceItemLink`
- `GetTrainerServiceLevelReq`  `GetTrainerServiceNumAbilityReq`  `GetTrainerServiceSkillLine`  `GetTrainerServiceSkillReq`  `GetTrainerServiceStepIndex`
- `GetTrainerServiceTypeFilter`  `GetTrainerTradeskillRankValues`  `GetTreasurePickerItemInfo`  `GetTutorialsEnabled`  `GetUICameraInfo`
- `GetUIPanel`  `GetUIPanelHeight`  `GetUIPanelHeightUnscaled`  `GetUIPanelLayoutAttribute`  `GetUIPanelLayoutFrame`
- `GetUIPanelWidth`  `GetUIPanelWidthUnscaled`  `GetURLIndexAndLoadURL`  `GetURLIndexAndLoadURLWithSound`  `GetUnitChargedPowerPoints`
- `GetUnitEmpowerHoldAtMaxTime`  `GetUnitEmpowerMinHoldTime`  `GetUnitEmpowerStageDuration`  `GetUnitHealthModifier`  `GetUnitMaxHealthModifier`
- `GetUnitName`  `GetUnitPowerBarInfo`  `GetUnitPowerBarInfoByID`  `GetUnitPowerBarStrings`  `GetUnitPowerBarStringsByID`
- `GetUnitPowerBarTextureInfo`  `GetUnitPowerBarTextureInfoByID`  `GetUnitPowerModifier`  `GetUnitSecondaryPowerInfo`  `GetUnitSpeed`
- `GetUnitTotalModifiedMaxHealthPercent`  `GetUnscaledFrameRect`  `GetUpgradeExpansionLevel`  `GetValueOrCallFunction`  `GetValuesArray`
- `GetVehicleBarIndex`  `GetVehicleUIIndicator`  `GetVehicleUIIndicatorSeat`  `GetVersatilityBonus`  `GetVideoCaps`
- `GetWarGameQueueStatus`  `GetWarGameTypeInfo`  `GetWeaponEnchantInfo`  `GetWebTicket`  `GetWorldElapsedTime`
- `GetWorldElapsedTimers`  `GetWorldMapActionButtonSpellInfo`  `GetWorldPVPQueueStatus`  `GetWowStyle1ArrowButtonShadowlessState`  `GetWowStyle1ArrowButtonState`
- `GetXPExhaustion`  `GetZoneText`  `GiveMasterLoot`  `GlueAddFriendAccept`  `GossipConfirmDialog_Show`
- `GossipOptionSort`  `GroupFinderVanillaStyle_LoadUI`  `GroupHasOfflineMember`  `GroupLootContainer_AddFrame`  `GroupLootContainer_AddRoll`
- `GroupLootContainer_CalcMaxIndex`  `GroupLootContainer_InitGamepad`  `GroupLootContainer_OnLoad`  `GroupLootContainer_OpenNewFrame`  `GroupLootContainer_RefreshRolls`
- `GroupLootContainer_RemoveAllRolls`  `GroupLootContainer_RemoveFrame`  `GroupLootContainer_ReplaceFrame`  `GroupLootContainer_UninitGamepad`  `GroupLootContainer_Update`
- `GroupLootFrameIconFrame_OnEnter`  `GroupLootFrame_DisableLootButton`  `GroupLootFrame_EnableLootButton`  `GroupLootFrame_OnEvent`  `GroupLootFrame_OnHide`
- `GroupLootFrame_OnLoad`  `GroupLootFrame_OnShow`  `GroupLootFrame_OnUpdate`  `GroupLootFrame_Remove`  `GroupLootFrame_SetupItemDisplay`
- `GroupLootFrame_StartNeedAnimation`  `GroupLootFrame_StopNeedAnimation`  `GuildBankFrame_LoadUI`  `GuildChallengeAlertFrame_OnClick`  `GuildChallengeAlertFrame_SetUp`
- `GuildControlAddRank`  `GuildControlDelRank`  `GuildControlDiscord_Loaded_OnEvent`  `GuildControlDiscord_Loaded_OnLoad`  `GuildControlDiscord_SetGuildSettingsCheckboxes`
- `GuildControlGetAllowedShifts`  `GuildControlGetNumRanks`  `GuildControlGetRank`  `GuildControlGetRankName`  `GuildControlRankBank_OnLoad`
- `GuildControlRankDiscord_OnLoad`  `GuildControlRankSettings_OnLoad`  `GuildControlSaveRank`  `GuildControlSetRank`  `GuildControlSetRankFlag`
- `GuildControlShiftRankDown`  `GuildControlShiftRankUp`  `GuildControlUIRankDropdown_OnClick`  `GuildControlUIRankPermissions_HideGuildBankOptions`  `GuildControlUI_AddRankButton_OnClick`
- `GuildControlUI_BankFrame_OnLoad`  `GuildControlUI_BankTabPermissions_Update`  `GuildControlUI_CheckClicked`  `GuildControlUI_DisableRankButtons`  `GuildControlUI_DiscordFrame_OnLoad`
- `GuildControlUI_Discord_HideAll`  `GuildControlUI_Discord_Update`  `GuildControlUI_LoadUI`  `GuildControlUI_OnEvent`  `GuildControlUI_OnLoad`
- `GuildControlUI_OnShow`  `GuildControlUI_RankOrder_Update`  `GuildControlUI_RankPermissions_Update`  `GuildControlUI_RemoveRankButton_OnClick`  `GuildControlUI_SetBankTabChange`
- `GuildControlUI_SetBankTabWithdrawChange`  `GuildControlUI_Setup`  `GuildControlUI_SetupDiscord`  `GuildControlUI_SetupSelected`  `GuildControlUI_ShiftRankDownButton_OnClick`
- `GuildControlUI_ShiftRankUpButton_OnClick`  `GuildControlUI_Show`  `GuildControlUI_SubmitChanges`  `GuildControlUI_UnlinkDiscord`  `GuildDemote`
- `GuildDisband`  `GuildInfo`  `GuildInvite`  `GuildInviteFrame_OnEnter`  `GuildInviteFrame_OnEvent`
- `GuildInviteFrame_OnHide`  `GuildInviteFrame_OnLeave`  `GuildInviteFrame_OnLoad`  `GuildInviteFrame_OnUpdate`  `GuildInviteFrame_RegisterForTransitions`
- `GuildInviteFrame_SetupGamepad`  `GuildLeave`  `GuildMasterAbsent`  `GuildNewsButton_SetIcon`  `GuildNewsButton_SetMOTD`
- `GuildNewsButton_SetNews`  `GuildNewsButton_SetText`  `GuildNewsSetSticky`  `GuildNewsSort`  `GuildPromote`
- `GuildRegistrar_OnShow`  `GuildRegistrar_PurchaseCharter`  `GuildRegistrar_ShowPurchaseFrame`  `GuildRenameAlertFrame_SetUp`  `GuildSetLeader`
- `GuildSetMOTD`  `GuildUninvite`  `HandleAtlasMemberCommand`  `HandleModifiedItemClick`  `HandlePendingInviteConfirmation`
- `HandlePendingInviteConfirmation_QuestSession`  `HandlePendingInviteConfirmation_StaticPopup`  `HandleQuestSessionInviteToPartyConfirmation`  `HasAPEffectsSpellPower`  `HasAction`
- `HasArtifactEquipped`  `HasAttachedGlyph`  `HasBonusActionBar`  `HasCompletedAnyAchievement`  `HasDualWieldPenalty`
- `HasExtraActionBar`  `HasFullControl`  `HasIgnoreDualWieldWeapon`  `HasInboxItem`  `HasKey`
- `HasLFGRestrictions`  `HasLoadedCUFProfiles`  `HasLootSpecializations`  `HasMessageType`  `HasMessageTypeGroup`
- `HasMultiCastActionBar`  `HasMultiCastActionPage`  `HasNewMail`  `HasNoReleaseAura`  `HasOverrideActionBar`
- `HasPendingGlyphCast`  `HasPetUI`  `HasSPEffectsAttackPower`  `HasSendMailItem`  `HasTempShapeshiftActionBar`
- `HasTimePassed`  `HasVehicleActionBar`  `HasWandEquipped`  `HaveQuestData`  `HaveQuestRewardData`
- `HealthBar_OnValueChanged`  `HearthAndResurrectFromArea`  `HelpFrame_EscapePressed`  `HelpFrame_IsGMTicketQueueActive`  `HelpFrame_ShowReportCheatingDialog`
- `HelpOpenWebTicketButton_OnEnter`  `HelpOpenWebTicketButton_OnEvent`  `HelpOpenWebTicketButton_OnUpdate`  `HideAuctionHouseFrame`  `HideBarberShopFrame`
- `HideBlackMarketFrame`  `HideDropDownMenu`  `HideGarrisonFollowerAbilityTooltip`  `HideGarrisonFollowerAbilityTooltipWithExtraDescriptionText`  `HideGarrisonFollowerMissionAbilityTooltip`
- `HideGossipFrame`  `HideGuildBankFrame`  `HideInstanceBootDialog`  `HideInstanceLockDialog`  `HideItemUpgradeFrame`
- `HideParentPanel`  `HidePreviewFrame`  `HideProfessionsCustomerOrdersFrame`  `HideRepairCursor`  `HideSummonConfirmationDialogs`
- `HideUIPanel`  `HonorAwardedAlertFrame_SetUp`  `HonorExhaustionTick_OnLoad`  `HonorExhaustionToolTipText`  `HonorLevelUpBanner_OnEvent`
- `HonorLevelUpBanner_OnLoad`  `HousingItemEarnedAlertFrameSystem_SetUp`  `HybridMinimap_LoadUI`  `HybridScrollBar_Disable`  `HybridScrollFrameScrollButton_OnClick`
- `HybridScrollFrameScrollButton_OnUpdate`  `HybridScrollFrameScrollChild_OnLoad`  `HybridScrollFrameScrollDown_OnLoad`  `HybridScrollFrameScrollUp_OnLoad`  `HybridScrollFrame_CollapseButton`
- `HybridScrollFrame_CreateButtons`  `HybridScrollFrame_ExpandButton`  `HybridScrollFrame_GetButtonIndex`  `HybridScrollFrame_GetButtons`  `HybridScrollFrame_GetOffset`
- `HybridScrollFrame_GetScrollPercentage`  `HybridScrollFrame_GetVisiblePercentage`  `HybridScrollFrame_OnLoad`  `HybridScrollFrame_OnMouseWheel`  `HybridScrollFrame_OnValueChanged`
- `HybridScrollFrame_ScrollToIndex`  `HybridScrollFrame_SetDoNotHideScrollBar`  `HybridScrollFrame_SetOffset`  `HybridScrollFrame_SetPercentageHeight`  `HybridScrollFrame_Update`
- `HybridScrollFrame_UpdateButtonStates`  `IconDataProvider_GetAllIconTypes`  `IgnoreList_GetSelected`  `IgnoreList_InitButton`  `IgnoreList_SetButtonSelected`
- `IgnoreList_Update`  `InCinematic`  `InClickBindingMode`  `InCombatLockdown`  `InGlue`
- `InGuildParty`  `InRepairMode`  `InboxFrameItem_OnEnter`  `InboxFrame_OnClick`  `InboxFrame_OnModifiedClick`
- `InboxItemCanDelete`  `InitializeEnumerateContainerFrames`  `InitializeSlotLocationInfo`  `InitiateRolePoll`  `InitiateTrade`
- `InitiativeTaskCompleteAlertFrameSystem_SetUp`  `InlineHyperlinkFrame_OnClick`  `InlineHyperlinkFrame_OnEnter`  `InlineHyperlinkFrame_OnLeave`  `InputBoxInstructions_OnDisable`
- `InputBoxInstructions_OnEnable`  `InputBoxInstructions_OnEnter`  `InputBoxInstructions_OnLeave`  `InputBoxInstructions_OnTextChanged`  `InputBoxInstructions_ShowTooltipIfTruncated`
- `InputBoxInstructions_UpdateColorForEnabledState`  `InputScrollFrame_OnEscapePressed`  `InputScrollFrame_OnLoad`  `InputScrollFrame_OnMouseDown`  `InputScrollFrame_OnTabPressed`
- `InputScrollFrame_OnTextChanged`  `InputScrollFrame_OnUpdate`  `InputScrollFrame_SetInstructions`  `InspectAchievements`  `InspectFrame_LoadUI`
- `InspectUnit`  `InstanceLock_OnEnter`  `Is64BitClient`  `IsAccountSecured`  `IsAchievementEligible`
- `IsActionInRange`  `IsActiveBattlefieldArena`  `IsActivePlayerGuide`  `IsActivePlayerNewcomer`  `IsActiveQuestTrivial`
- `IsAdvancedFlyableArea`  `IsAllowedToUserTeleport`  `IsAltKeyDown`  `IsAnyBagOpen`  `IsAnyIconSelectorPopupFrameShown`
- `IsAnyStandardHeldBagOpen`  `IsArenaSkirmish`  `IsArtifactCompletionHistoryAvailable`  `IsAttackAction`  `IsAutoRepeatAction`
- `IsAvailableQuestTrivial`  `IsBNLogin`  `IsBagOpen`  `IsBetaBuild`  `IsBindingForGamePad`
- `IsBoostTutorialScenario`  `IsBreadcrumbQuest`  `IsBuiltinChatWindow`  `IsCastingGlyph`  `IsCemeterySelectionAvailable`
- `IsCharacterNewlyBoosted`  `IsChatAFK`  `IsChatChannelRaid`  `IsChatDND`  `IsClassColoringMessageType`
- `IsCombatLog`  `IsCommunitiesUIDisabledByTrialAccount`  `IsConsumableAction`  `IsControlKeyDown`  `IsCpuBound`
- `IsCurrentAction`  `IsCurrentQuestFailed`  `IsCursorVisible`  `IsDebugBuild`  `IsDemonHunterAvailable`
- `IsDisplayChannelModerator`  `IsDisplayChannelOwner`  `IsDrivableArea`  `IsDropdownButtonIntrinsic`  `IsDualWielding`
- `IsEncounterInProgress`  `IsEncounterLimitingResurrections`  `IsEncounterSuppressingRelease`  `IsEquippedAction`  `IsEuropeanNumbers`
- `IsEveryoneAssistant`  `IsExpansionTrial`  `IsFalling`  `IsFishingLoot`  `IsFlyableArea`
- `IsFlying`  `IsFrameHandle`  `IsGMClient`  `IsGUIDInGroup`  `IsGamePadCursorControlEnabled`
- `IsGamePadFreelookEnabled`  `IsGarrisonLandingPageFeatured`  `IsGraphicsCVarValueSupported`  `IsGraphicsSettingValueSupported`  `IsGuildLeader`
- `IsGuildMember`  `IsGuildRankAssignmentAllowed`  `IsInActiveWorldPVP`  `IsInAuthenticatedRank`  `IsInCinematicScene`
- `IsInGlobalEnvironment`  `IsInGroup`  `IsInGuild`  `IsInGuildGroup`  `IsInInstance`
- `IsInJailersTower`  `IsInLFDBattlefield`  `IsInLFGDungeon`  `IsInRaid`  `IsInScenarioGroup`
- `IsIndoors`  `IsInitialSpec`  `IsInsane`  `IsInventoryItemLocked`  `IsInventoryItemProfessionBag`
- `IsItemAction`  `IsItemPreferredArmorType`  `IsJailersTowerLayerTimeLocked`  `IsKeyDown`  `IsKeyPressIgnoredForBinding`
- `IsLFGComplete`  `IsLFGDungeonJoinable`  `IsLFGModeActive`  `IsLeftAltKeyDown`  `IsLeftControlKeyDown`
- `IsLeftMetaKeyDown`  `IsLeftMouseButton`  `IsLeftShiftKeyDown`  `IsLegacyDifficulty`  `IsLinuxClient`
- `IsListeningForMessageType`  `IsLoggedIn`  `IsMacClient`  `IsMasterLooter`  `IsMessageDoneBy`
- `IsMessageDoneTo`  `IsMetaKey`  `IsMetaKeyDown`  `IsMiddleMouseButton`  `IsModifiedClick`
- `IsModifierKeyDown`  `IsMounted`  `IsMouseButton`  `IsMouseButtonDown`  `IsMouselooking`
- `IsMouseoverCastSupported`  `IsMovieLocal`  `IsMoviePlayable`  `IsMovieReadable`  `IsNewSettingInCurrentVersion`
- `IsNormalActionBarState`  `IsOnGroundFloorInJailersTower`  `IsOnTournamentRealm`  `IsOptionFrameOpen`  `IsOutOfBounds`
- `IsOutdoors`  `IsOutlineModeSupported`  `IsPVPTimerRunning`  `IsPartyLFG`  `IsPartyWorldPVP`
- `IsPendingGlyphRemoval`  `IsPetActive`  `IsPetAttackAction`  `IsPetAttackActive`  `IsPlayerGuid`
- `IsPlayerInGuildFromGUID`  `IsPlayerInWorld`  `IsPlayerInitialSpec`  `IsPlayerMoving`  `IsPlayerNeutral`
- `IsPlayerSpell`  `IsPossessBarVisible`  `IsProfessionsItemFlyoutOpen`  `IsPublicBuild`  `IsPublicTestClient`
- `IsPublicVoiceChannel`  `IsQuestCompletable`  `IsQuestIDValidSpellTarget`  `IsQuestItemHidden`  `IsQuestLogSpecialItemInRange`
- `IsQuestSequenced`  `IsRGBAEqualToColor`  `IsRaidMarkerActive`  `IsRaidMarkerSystemEnabled`  `IsRangedWeapon`
- `IsRecognizedName`  `IsResting`  `IsRestrictedAccount`  `IsRightAltKeyDown`  `IsRightControlKeyDown`
- `IsRightMetaKeyDown`  `IsRightMouseButton`  `IsRightShiftKeyDown`  `IsScrollController`  `IsScrollingMessageFrame`
- `IsSecureCmd`  `IsSelectedSpellBookItem`  `IsServerControlledBackfill`  `IsShiftKeyDown`  `IsSpecializationActivateSpell`
- `IsSpellClassOrSpec`  `IsSpellKnown`  `IsSpellKnownOrOverridesKnown`  `IsSpellValidForPendingGlyph`  `IsStackableAction`
- `IsStealthed`  `IsStoryQuest`  `IsSubmerged`  `IsSummonConfirmationDialogVisible`  `IsSwimming`
- `IsTargetLoose`  `IsTestBuild`  `IsThreatWarningEnabled`  `IsTitleKnown`  `IsTradeskillTrainer`
- `IsTrialAccount`  `IsTutorialFlagged`  `IsTypeAdditionalChatColor`  `IsUnitModelReadyForUI`  `IsUnseenNewSettingInCurrentVersion`
- `IsUsableAction`  `IsUsingFixedTimeStep`  `IsUsingGamepad`  `IsUsingMouse`  `IsUsingVehicleControls`
- `IsValidBattlenetName`  `IsValidEmailAddress`  `IsVehicleAimAngleAdjustable`  `IsVehicleAimPowerAdjustable`  `IsVeteranTrialAccount`
- `IsVoiceTranscription`  `IsWargame`  `IsWatchingHonorAsXP`  `IsWindowsClient`  `IsWritableRestrictedTable`
- `IsXPUserDisabled`  `IslandsPartyPoseFrame_TryShow`  `IslandsPartyPose_LoadUI`  `IslandsQueue_LoadUI`  `ItemAddedToArtifact`
- `ItemCanTargetGarrisonFollowerAbility`  `ItemInteraction_LoadUI`  `ItemSocketingFrame_LoadUI`  `ItemTextFrame_NextPageOnClick`  `ItemTextFrame_PrevPageOnClick`
- `ItemTextGetCreator`  `ItemTextGetItem`  `ItemTextGetMaterial`  `ItemTextGetPage`  `ItemTextGetText`
- `ItemTextHasNextPage`  `ItemTextIsFullPage`  `ItemTextNextPage`  `ItemTextPrevPage`  `ItemUpgrade_LoadUI`
- `IteratePools`  `IterateTables`  `JoinArena`  `JoinChannelByName`  `JoinLFG`
- `JoinPermanentChannel`  `JoinRatedBattlefield`  `JoinRatedSoloShuffle`  `JoinSingleLFG`  `JoinSkirmish`
- `JoinTemporaryChannel`  `JumpOrAscendStart`  `KeyCommand_Create`  `KeyCommand_CreateKey`  `KeyCommand_Update`
- `KeybindFrames_InQuickKeybindMode`  `KeyboardMouseConfirmButton_OnClick`  `KeyboardMouseSkipTutorialButton_OnClick`  `Kiosk_HandlePlayerEnteringWorld`  `Kiosk_LoadUI`
- `LFD_IsEmpowered`  `LFGBrowseActivityDropDownResetButton_OnClick`  `LFGBrowseCategoryButton_OnClick`  `LFGBrowseGroupDataDisplayComment_Update`  `LFGBrowseGroupDataDisplayEnumerate_Update`
- `LFGBrowseGroupDataDisplayPlayerCount_Update`  `LFGBrowseGroupDataDisplayRoleCount_Update`  `LFGBrowseGroupDataDisplaySolo_Update`  `LFGBrowseGroupDataDisplay_Update`  `LFGBrowseSearchButton_OnClick`
- `LFGBrowseSearchEntryTooltip_Load`  `LFGBrowseSearchEntryTooltip_UpdateAndShow`  `LFGBrowseSearchEntry_Init`  `LFGBrowseSearchEntry_OnClick`  `LFGBrowseSearchEntry_OnEnter`
- `LFGBrowseSearchEntry_OnEvent`  `LFGBrowseSearchEntry_OnLeave`  `LFGBrowseSearchEntry_OnLoad`  `LFGBrowseSearchEntry_SetSelection`  `LFGBrowseSearchEntry_Update`
- `LFGBrowseUtil_GetBestDisplayTypeForActivityIDs`  `LFGBrowseUtil_GetInviteActionForResult`  `LFGBrowseUtil_MapRoleStatesToRoleIcons`  `LFGBrowseUtil_ReportAdvertisement`  `LFGBrowseUtil_ReportListing`
- `LFGBrowseUtil_SortSearchResults`  `LFGBrowse_DoSearch`  `LFGFrameRoleCheckButton_OnEnter`  `LFGInvitePopupAccept_OnClick`  `LFGInvitePopupCheckButton_OnClick`
- `LFGInvitePopupDecline_OnClick`  `LFGInvitePopup_OnUpdate`  `LFGInvitePopup_Update`  `LFGInvitePopup_UpdateAcceptButton`  `LFGListingActivityView_ActivityFiltersChanged`
- `LFGListingActivityView_CanPostWithCurrentComment`  `LFGListingActivityView_InitActivityButton`  `LFGListingActivityView_InitActivityGroupButton`  `LFGListingActivityView_OnLoad`  `LFGListingActivityView_OnPlayStyleSelectedInternal`
- `LFGListingActivityView_OnShow`  `LFGListingActivityView_SetupPlayStyleDropdown`  `LFGListingActivityView_UpdateActivities`  `LFGListingBackButton_OnClick`  `LFGListingBackButton_OnEvent`
- `LFGListingBackButton_OnLoad`  `LFGListingBackButton_UpdateText`  `LFGListingCategorySelectionButton_OnClick`  `LFGListingCategorySelection_ActivityFiltersChanged`  `LFGListingCategorySelection_AddButton`
- `LFGListingCategorySelection_OnShow`  `LFGListingCategorySelection_UpdateCategoryButtons`  `LFGListingComment_GetComment`  `LFGListingComment_OnMouseDown`  `LFGListingComment_OnTextChanged`
- `LFGListingLockedView_OnEvent`  `LFGListingLockedView_OnLoad`  `LFGListingLockedView_RefreshContent`  `LFGListingLockedView_SafeAcquireFrame`  `LFGListingLockedView_SetLineContent`
- `LFGListingNewPlayerFriendlyButtonCheckButton_OnClick`  `LFGListingNewPlayerFriendlyButtonCheckButton_OnShow`  `LFGListingPostButton_OnClick`  `LFGListingPostButton_OnEvent`  `LFGListingPostButton_OnLoad`
- `LFGListingPostButton_UpdateText`  `LFGListingRoleDropdown_SetupDropdown`  `LFGListingRoleIcon_UpdateRoleTexture`  `LFGListingRolePollButton_OnClick`  `LFGListingRolePollButton_OnEvent`
- `LFGListingRolePollButton_OnLoad`  `LFGListingRolePollButton_UpdateEnableState`  `LFGListingUtil_CanEditListing`  `LFGParentFrameTab1_OnClick`  `LFGParentFrameTab2_OnClick`
- `LFGParentFrameTab3_OnClick`  `LFGParentFrame_SearchActiveEntry`  `LFGRoleButtonTemplate_OnEnter`  `LFGRoleButtonTemplate_OnLoad`  `LFGRoleButton_LockReasonsTextTable`
- `LFGRole_GetChecked`  `LFGRole_SetChecked`  `LFGTeleport`  `LFGUtil_GetActivityGroupForActivity`  `LFGUtil_GetActivityInfoName`
- `LFGUtil_GetFilteredActivities`  `LFGUtil_OrganizeActivitiesByActivityGroup`  `LFGUtil_SortActivityGroupIDs`  `LFGUtil_SortActivityIDs`  `LFGVanilla_ShowFrame`
- `LFGVanilla_ToggleFrame`  `LFG_DisableRoleButton`  `LFG_EnableRoleButton`  `LFG_PermanentlyDisableRoleButton`  `LFG_UpdateAvailableRoleButton`
- `LFG_UpdateAvailableRoles`  `LandingSoulbinds_LoadUI`  `LaunchURL`  `LayoutIndexComparator`  `LearnPvpTalent`
- `LearnPvpTalents`  `LearnTalent`  `LearnTalents`  `LeaveBattlefield`  `LeaveChannelByLocalID`
- `LeaveChannelByName`  `LeaveInstanceParty`  `LeaveLFG`  `LeaveSingleLFG`  `LeaveWalkInParty`
- `LegacySystemFrame_LoadUI`  `LegendaryItemAlertFrame_OnClick`  `LegendaryItemAlertFrame_OnEnter`  `LegendaryItemAlertFrame_OnLeave`  `LegendaryItemAlertFrame_SetUp`
- `Lerp`  `ListChannelByName`  `ListChannels`  `LoadAddOnWithErrorHandling`  `LoadBindings`
- `LoadMicroButtonTextures`  `LoadURLIndex`  `LocalizeFrames`  `LocalizeGarrisonAlerts_zh`  `LocalizePlayerFrame_zhCN`
- `LocalizePlayerFrame_zhTW`  `LocalizedClassList`  `LoggingChat`  `LoggingCombat`  `Logout`
- `LootAlertFrame_OnEnter`  `LootFrame_EscapePressed`  `LootMoneyNotify`  `LootSlot`  `LootSlotHasItem`
- `LootUpgradeFrame_AnimDone`  `LootUpgradeFrame_OnClick`  `LootUpgradeFrame_SetUp`  `LootWonAlertFrame_OnClick`  `LootWonAlertFrame_SetUp`
- `LowHealth_OnUpdate`  `LowerFrameLevel`  `MacroFrame_LoadUI`  `MagicButton_OnLoad`  `MailFrameTab_OnClick`
- `MailFrame_Hide`  `MailFrame_Show`  `MainActionBar_InitializeGamepad`  `MainActionBar_InitializeMKB`  `MainActionBar_UnInitializeMKB`
- `MainMenuBarPerformanceBarFrame_OnEnter`  `MainMenuBarPerformanceBarFrame_UseDetailedTooltip`  `MainMenuMicroButton_AreAlertsEnabled`  `MainMenuMicroButton_GetAlertPriority`  `MainMenuMicroButton_HideAlert`
- `MainMenuMicroButton_Init`  `MainMenuMicroButton_SetAlertsEnabled`  `MainMenuMicroButton_ShowAlert`  `MainMenuMicroButton_UpdateAlertsEnabled`  `MainMenu_GetMovieDownloadProgress`
- `MakeModifiers`  `ManageFramePositions`  `MapPinHighlight_CheckHighlightPin`  `MapPinHighlight_CreateAnimatedHighlightIfNeeded`  `MapPinHighlight_UpdateAnimatedHighlight`
- `MarchingAnts_Create`  `MarchingAnts_CreateAsChildOf`  `MarchingAnts_CreateForTarget`  `MarkNewActionHighlight`  `MarkNewSettingAsSeen`
- `MasterLooterFrame_GiveMasterLoot`  `MasterLooterFrame_OnHide`  `MasterLooterFrame_OnLoad`  `MasterLooterFrame_SelectLootRecipient`  `MasterLooterFrame_Show`
- `MasterLooterFrame_UpdatePlayers`  `MasterLooterPlayerButton_OnClick`  `MasterLooterPlayerButton_OnEnter`  `MasterLooterPlayerButton_OnLeave`  `MasterLooterPlayerButton_OnMouseDown`
- `MasterLooterPlayerButton_OnMouseUp`  `Mastery_OnEnter`  `MatchCelebrationPartyPose_LoadUI`  `MaximizeUIPanel`  `MerchantBuyBackButton_OnEnter`
- `MerchantBuyBackButton_OnLeave`  `MerchantFrameItem_UpdateQuality`  `MerchantFrame_CloseStackSplitFrame`  `MerchantFrame_ConfirmExtendedItemCost`  `MerchantFrame_ConfirmHighCostItem`
- `MerchantFrame_ConfirmLimitedCurrencyPurchase`  `MerchantFrame_GetLimitedCurrencyItemInfo`  `MerchantFrame_GetProductInfo`  `MerchantFrame_InitializeGamepad`  `MerchantFrame_MerchantClosed`
- `MerchantFrame_MerchantShow`  `MerchantFrame_OnEvent`  `MerchantFrame_OnHide`  `MerchantFrame_OnLoad`  `MerchantFrame_OnMouseWheel`
- `MerchantFrame_OnSellAllJunkButtonClicked`  `MerchantFrame_OnSellAllJunkButtonConfirmed`  `MerchantFrame_OnShow`  `MerchantFrame_OnUpdate`  `MerchantFrame_RegisterForQualityUpdates`
- `MerchantFrame_RegisterTransitions`  `MerchantFrame_ResetRefundItem`  `MerchantFrame_SetRefundItem`  `MerchantFrame_SetupGamepad`  `MerchantFrame_ShowCurrencyTooltip`
- `MerchantFrame_UninitializeGamepad`  `MerchantFrame_UnregisterForQualityUpdates`  `MerchantFrame_Update`  `MerchantFrame_UpdateAltCurrency`  `MerchantFrame_UpdateBuybackInfo`
- `MerchantFrame_UpdateCanRepairAll`  `MerchantFrame_UpdateCurrencies`  `MerchantFrame_UpdateCurrencyAmounts`  `MerchantFrame_UpdateCurrencyButton`  `MerchantFrame_UpdateGuildBankRepair`
- `MerchantFrame_UpdateItemQualityBorders`  `MerchantFrame_UpdateMerchantInfo`  `MerchantFrame_UpdateRepairButtons`  `MerchantItemButton_BuyMultipleStacks`  `MerchantItemButton_OnClick`
- `MerchantItemButton_OnEnter`  `MerchantItemButton_OnLoad`  `MerchantItemButton_OnModifiedClick`  `MerchantItemBuybackButton_OnLoad`  `MerchantNextPageButton_OnClick`
- `MerchantPrevPageButton_OnClick`  `MerchantRepairItemButton_OnClick`  `MergeTable`  `MessageTypeColor_OpenColorPicker`  `MicroButtonPulse`
- `MicroButtonPulseStop`  `MicroButtonTooltipText`  `MicroMenuBar_ClearFullScreenFrame`  `MicroMenuBar_SetFullScreenFrame`  `MiniMapIndicatorFrame_UpdatePosition`
- `MinimapButton_OnMouseDown`  `MinimapButton_OnMouseUp`  `MinimapMailFrameUpdate`  `Minimap_OnUpdate`  `Minimap_SetTooltip`
- `Minimap_Update`  `Minimap_ZoomIn`  `Minimap_ZoomOut`  `MinutesToSeconds`  `MinutesToTime`
- `Mixin`  `ModelPreviewFrame_BuildCarousel`  `ModelPreviewFrame_MoveCarousel`  `ModelPreviewFrame_OnEvent`  `ModelPreviewFrame_OnHide`
- `ModelPreviewFrame_OnLoad`  `ModelPreviewFrame_OnModelSceneReset`  `ModelPreviewFrame_OnShow`  `ModelPreviewFrame_RefreshCurrentDisplay`  `ModelPreviewFrame_SetCarouselIndex`
- `ModelPreviewFrame_SetStyle`  `ModelPreviewFrame_ShowModel`  `ModelPreviewFrame_ShowModelInternal`  `ModelPreviewFrame_ShowModels`  `ModelPreviewFrame_TryHide`
- `Model_ApplyUICamera`  `Model_OnEvent`  `Model_OnLoad`  `Model_OnMouseDown`  `Model_OnMouseUp`
- `Model_OnMouseWheel`  `Model_UpdateRotation`  `MoneyFrameButton_OnEnter`  `MoneyFrameButton_OnLeave`  `MoneyFrameEditBoxCopper_OnEnterPressed`
- `MoneyFrameEditBoxCopper_OnTabPressed`  `MoneyFrameEditBoxGold_OnEnterPressed`  `MoneyFrameEditBoxGold_OnTabPressed`  `MoneyFrameEditBoxSilver_OnEnterPressed`  `MoneyFrameEditBoxSilver_OnTabPressed`
- `MoneyFrame_OnEnter`  `MoneyFrame_OnEvent`  `MoneyFrame_OnHide`  `MoneyFrame_OnLeave`  `MoneyFrame_OnLoad`
- `MoneyFrame_OnLoadMoneyType`  `MoneyFrame_SetDisplayForced`  `MoneyFrame_SetMaxDisplayWidth`  `MoneyFrame_SetType`  `MoneyFrame_Update`
- `MoneyFrame_UpdateMoney`  `MoneyFrame_UpdateTrialErrorButton`  `MoneyInputFrameButton_OpenPopup`  `MoneyInputFrame_ClearFocus`  `MoneyInputFrame_ClosePopup`
- `MoneyInputFrame_GetCopper`  `MoneyInputFrame_OnShow`  `MoneyInputFrame_OnTextChanged`  `MoneyInputFrame_OpenPopup`  `MoneyInputFrame_PickupPlayerMoney`
- `MoneyInputFrame_ResetMoney`  `MoneyInputFrame_SetCompact`  `MoneyInputFrame_SetCopper`  `MoneyInputFrame_SetCopperShown`  `MoneyInputFrame_SetEnabled`
- `MoneyInputFrame_SetGoldOnly`  `MoneyInputFrame_SetNextFocus`  `MoneyInputFrame_SetOnValueChangedFunc`  `MoneyInputFrame_SetPreviousFocus`  `MoneyInputFrame_SetTextColor`
- `MoneyWonAlertFrame_SetUp`  `MonthlyActivityAlertFrame_OnClick`  `MonthlyActivityAlertFrame_SetUp`  `MouseOverrideCinematicDisable`  `MouselookStart`
- `MouselookStop`  `MoveAndSteerStart`  `MoveAndSteerStop`  `MoveBackwardStart`  `MoveBackwardStop`
- `MoveForwardStart`  `MoveForwardStop`  `MovePad_LoadUI`  `MoveViewDownStart`  `MoveViewDownStop`
- `MoveViewInStart`  `MoveViewInStop`  `MoveViewLeftStart`  `MoveViewLeftStop`  `MoveViewOutStart`
- `MoveViewOutStop`  `MoveViewRightStart`  `MoveViewRightStop`  `MoveViewUpStart`  `MoveViewUpStop`
- `MovementSpeed_OnEnter`  `MovementSpeed_OnUpdate`  `MovieFrame_PlayMovie`  `MultiActionBar_GetBarForPage`  `MultiActionBar_HideAllGrids`
- `MultiActionBar_SetAllQuickKeybindModeEffectsShown`  `MultiActionBar_ShowAllGrids`  `MultiActionBar_Update`  `MultiActionButtonDown`  `MultiActionButtonUp`
- `MultiBar1_IsVisible`  `MultiBar2_IsVisible`  `MultiBar3_IsVisible`  `MultiBar4_IsVisible`  `MultiBar5_IsVisible`
- `MultiBar6_IsVisible`  `MultiBar7_IsVisible`  `MultiCastActionBarFrame_OnEvent`  `MultiCastActionBarFrame_OnLoad`  `MultiCastActionBarFrame_OnUpdate`
- `MultiCastActionBarFrame_Update`  `MultiCastActionButtonDown`  `MultiCastActionButtonUp`  `MultiCastActionButton_OnEnter`  `MultiCastActionButton_OnEvent`
- `MultiCastActionButton_OnLeave`  `MultiCastActionButton_OnLoad`  `MultiCastActionButton_OnPostClick`  `MultiCastActionButton_OnShow`  `MultiCastActionButton_Update`
- `MultiCastButton_ApplyOverrides`  `MultiCastFlyoutButton_OnClick`  `MultiCastFlyoutButton_OnEnter`  `MultiCastFlyoutButton_OnLeave`  `MultiCastFlyoutButton_OnLoad`
- `MultiCastFlyoutButton_SetTooltip`  `MultiCastFlyoutFrameCloseButton_OnClick`  `MultiCastFlyoutFrameOpenButton_Hide`  `MultiCastFlyoutFrameOpenButton_OnClick`  `MultiCastFlyoutFrameOpenButton_OnLeave`
- `MultiCastFlyoutFrameOpenButton_Show`  `MultiCastFlyoutFrame_Hide`  `MultiCastFlyoutFrame_LoadPageSpells`  `MultiCastFlyoutFrame_LoadSlotSpells`  `MultiCastFlyoutFrame_OnEnter`
- `MultiCastFlyoutFrame_OnHide`  `MultiCastFlyoutFrame_OnLeave`  `MultiCastFlyoutFrame_OnShow`  `MultiCastFlyoutFrame_OnUpdate`  `MultiCastFlyoutFrame_ToggleFlyout`
- `MultiCastRecallSpellButtonUp`  `MultiCastRecallSpellButton_OnClick`  `MultiCastRecallSpellButton_OnLoad`  `MultiCastRecallSpellButton_Update`  `MultiCastSlotButton_OnEnter`
- `MultiCastSlotButton_OnEvent`  `MultiCastSlotButton_OnLeave`  `MultiCastSlotButton_Update`  `MultiCastSpellButton_OnEnter`  `MultiCastSpellButton_OnEvent`
- `MultiCastSpellButton_OnLeave`  `MultiCastSpellButton_OnLoad`  `MultiCastSpellButton_SetTooltip`  `MultiCastSpellButton_UpdateCooldown`  `MultiCastSpellButton_UpdateState`
- `MultiCastSummonSpellButtonUp`  `MultiCastSummonSpellButton_OnClick`  `MultiCastSummonSpellButton_OnEnter`  `MultiCastSummonSpellButton_OnEvent`  `MultiCastSummonSpellButton_OnLeave`
- `MultiCastSummonSpellButton_OnLoad`  `MultiCastSummonSpellButton_Update`  `MultiSampleAntiAliasingSupported`  `Multibar_EmptyFunc`  `MuteSoundFile`
- `NPE_InitializeIfLoaded`  `NPE_LoadUI`  `NarrateMyMessagesCheckButton_OnClick`  `NarrateMyMessagesCheckButton_OnLoad`  `NavBar_AddButton`
- `NavBar_ButtonOnClick`  `NavBar_ButtonOnEnter`  `NavBar_ButtonOnLeave`  `NavBar_CheckLength`  `NavBar_ClearTrailingButtons`
- `NavBar_GetButton`  `NavBar_GetNumButtons`  `NavBar_Initialize`  `NavBar_ListOverFlowButtons`  `NavBar_OpenTo`
- `NavBar_OverflowItemOnClick`  `NavBar_Reset`  `NavButtonTemplate_OnShow`  `NavButtonTemplate_SetupDropdown`  `NegateIf`
- `NeutralPlayerSelectFaction`  `NewCosmeticAlertFrameSystem_SetUp`  `NewMountAlertFrame_SetUp`  `NewPetAlertFrame_SetUp`  `NewRecipeLearnedAlertFrame_GetStarTextureFromRank`
- `NewRecipeLearnedAlertFrame_OnClick`  `NewRecipeLearnedAlertFrame_SetUp`  `NewRuneforgePowerAlertSystem_SetUp`  `NewToyAlertFrame_SetUp`  `NewWarbandSceneAlertFrame_SetUp`
- `NextView`  `NoPlayTime`  `NormalizeLegacyDifficultyID`  `NotWhileDeadError`  `NotificationUtil_AcquireLargeNotification`
- `NotificationUtil_ReleaseNotification`  `NotifyInspect`  `NumTaxiNodes`  `ObjectCache_Create`  `ObliterumForgeFrame_LoadUI`
- `OfferPetition`  `OnExcessiveErrors`  `OnInviteToPartyConfirmation`  `OnPooledAlertFrameQueueHide`  `OnPooledAlertFrameQueueReset`
- `OpacityFrame_EscapePressed`  `OpenAllBags`  `OpenAllBagsMatchingContext`  `OpenAzeriteEmpoweredItemUIFromItemLocation`  `OpenAzeriteEmpoweredItemUIFromLink`
- `OpenAzeriteEssenceUIFromItemLocation`  `OpenBackpack`  `OpenBag`  `OpenCoinPickupFrame`  `OpenCommunitiesSettingsDialog`
- `OpenDeathRecapUI`  `OpenFriendsFrame`  `OpenMailAttachment_OnClick`  `OpenMailAttachment_OnEnter`  `OpenMapToEventPoi`
- `OpenMapToUserWaypoint`  `OpenOrderHallTalentUI`  `OpenPlayerSpellsToGlyphTarget`  `OpenProfessionUIToSkillLine`  `OpenProfessionsItemFlyout`
- `OpenQuestLog`  `OpenTrainer`  `OpenWorldMap`  `OpeningCinematic`  `OptionsListButtonToggle_OnClick`
- `OptionsListButton_OnClick`  `OptionsListButton_OnEnter`  `OptionsListButton_OnLeave`  `OptionsListButton_OnLoad`  `OrderHall_LoadUI`
- `OutageDetected`  `OverrideActionBar_StatusBars_ShowTooltip`  `OverrideLFGSetRoleRestriction`  `PVPFramePopup_OnEvent`  `PVPFramePopup_OnLoad`
- `PVPFramePopup_OnResponse`  `PVPFramePopup_OnUpdate`  `PVPFramePopup_SetupPopUp`  `PVPGetConquestLevelInfo`  `PVPHelperFrame_OnEvent`
- `PVPHelperFrame_OnLoad`  `PVPHelper_QueueAllowsLeaveQueueWithMatchReady`  `PVPHelper_QueueNeedsRoles`  `PVPHonorSystemXPBarNextAvailable_OnEnter`  `PVPHonorSystem_GetNextReward`
- `PVPHonorXPBar_CheckLockState`  `PVPHonorXPBar_Lock`  `PVPHonorXPBar_OnEnter`  `PVPHonorXPBar_OnLeave`  `PVPHonorXPBar_OnLoad`
- `PVPHonorXPBar_SetNextAvailable`  `PVPHonorXPBar_Unlock`  `PVPHonorXPBar_Update`  `PVPReadyDialog_Display`  `PVPReadyDialog_OnEvent`
- `PVPReadyDialog_OnHide`  `PVPReadyDialog_OnLoad`  `PVPReadyDialog_Showing`  `PVPReadyDialog_Update`  `PVPRoleCheckPopupAccept_OnClick`
- `PVPRoleCheckPopupDecline_OnClick`  `PVPRoleCheckPopup_Display`  `PVPRoleCheckPopup_OnEvent`  `PVPRoleCheckPopup_OnLoad`  `PVPRoleCheckPopup_OnShow`
- `PVPRoleCheckPopup_RoleButtonClicked`  `PVPRoleCheckPopup_SetRoles`  `PVPRoleCheckPopup_UpdateAvailableRoles`  `PVPRoleCheckPopup_UpdateRolesChangeable`  `PVPRoleCheckPopup_UpdateSelectedRoles`
- `PVPTimerFrame_OnUpdate`  `PVP_TryQueueForBattlefield`  `PVP_UpdateStatus`  `PanelTemplates_AnchorTabs`  `PanelTemplates_DeselectTab`
- `PanelTemplates_DisableTab`  `PanelTemplates_EnableTab`  `PanelTemplates_GetSelectedTab`  `PanelTemplates_GetTabWidth`  `PanelTemplates_HideTab`
- `PanelTemplates_ResizeTabsToFit`  `PanelTemplates_SelectTab`  `PanelTemplates_SetAllTabsShown`  `PanelTemplates_SetDisabledTabState`  `PanelTemplates_SetNumTabs`
- `PanelTemplates_SetTab`  `PanelTemplates_SetTabEnabled`  `PanelTemplates_SetTabShown`  `PanelTemplates_ShowTab`  `PanelTemplates_TabResize`
- `PanelTemplates_Tab_OnClick`  `PanelTemplates_UpdateTabs`  `PaperDollAmmoSlotButton_OnLoad`  `PaperDollAmmoSlotButton_OnShow`  `PaperDollBgDesaturate`
- `PaperDollEquipmentManagerPaneEquipSet_OnClick`  `PaperDollEquipmentManagerPaneNewSet_OnClick`  `PaperDollEquipmentManagerPaneSaveSet_OnClick`  `PaperDollEquipmentManagerPane_InitButton`  `PaperDollEquipmentManagerPane_OnEvent`
- `PaperDollEquipmentManagerPane_OnHide`  `PaperDollEquipmentManagerPane_OnLoad`  `PaperDollEquipmentManagerPane_OnShow`  `PaperDollEquipmentManagerPane_OnUpdate`  `PaperDollEquipmentManagerPane_SetButtonSelected`
- `PaperDollEquipmentManagerPane_Update`  `PaperDollFormatStat`  `PaperDollFrameItemFlyoutButton_OnClick`  `PaperDollFrameItemFlyout_GetItems`  `PaperDollFrameItemFlyout_PostGetItems`
- `PaperDollFrame_ClearIgnoredSlots`  `PaperDollFrame_ExpertiseOnEnter`  `PaperDollFrame_FormatBonusValue`  `PaperDollFrame_GetArmorReduction`  `PaperDollFrame_GetArmorReductionAgainstTarget`
- `PaperDollFrame_GetDamage`  `PaperDollFrame_HideInventoryFixupComplete`  `PaperDollFrame_IgnoreSlot`  `PaperDollFrame_IgnoreSlotsForSet`  `PaperDollFrame_OnEvent`
- `PaperDollFrame_OnHide`  `PaperDollFrame_OnLoad`  `PaperDollFrame_OnModelLoaded`  `PaperDollFrame_OnShow`  `PaperDollFrame_QueuedUpdate`
- `PaperDollFrame_SetAlternateMana`  `PaperDollFrame_SetArmor`  `PaperDollFrame_SetArmorPenetration`  `PaperDollFrame_SetAttackPower`  `PaperDollFrame_SetAttackSpeed`
- `PaperDollFrame_SetAvoidance`  `PaperDollFrame_SetBlock`  `PaperDollFrame_SetCritChance`  `PaperDollFrame_SetDamage`  `PaperDollFrame_SetDefense`
- `PaperDollFrame_SetDodge`  `PaperDollFrame_SetDodgeTooltip`  `PaperDollFrame_SetDodgeTooltip2`  `PaperDollFrame_SetEnergyRegen`  `PaperDollFrame_SetExpertise`
- `PaperDollFrame_SetFocusRegen`  `PaperDollFrame_SetHaste`  `PaperDollFrame_SetHealth`  `PaperDollFrame_SetHitChance`  `PaperDollFrame_SetItemLevel`
- `PaperDollFrame_SetLabelAndText`  `PaperDollFrame_SetLevel`  `PaperDollFrame_SetLifesteal`  `PaperDollFrame_SetMainhandDamage`  `PaperDollFrame_SetManaRegen`
- `PaperDollFrame_SetMastery`  `PaperDollFrame_SetMovementSpeed`  `PaperDollFrame_SetOffhandDamage`  `PaperDollFrame_SetOnEnter`  `PaperDollFrame_SetParry`
- `PaperDollFrame_SetParryTooltip`  `PaperDollFrame_SetParryTooltip2`  `PaperDollFrame_SetPet`  `PaperDollFrame_SetPetLevel`  `PaperDollFrame_SetPlayer`
- `PaperDollFrame_SetPower`  `PaperDollFrame_SetRangedAttackPower`  `PaperDollFrame_SetRangedDamage`  `PaperDollFrame_SetResilience`  `PaperDollFrame_SetResistance`
- `PaperDollFrame_SetResistanceTooltips`  `PaperDollFrame_SetRuneRegen`  `PaperDollFrame_SetSidebar`  `PaperDollFrame_SetSpeed`  `PaperDollFrame_SetSpellHealing`
- `PaperDollFrame_SetSpellPenetration`  `PaperDollFrame_SetSpellPower`  `PaperDollFrame_SetStagger`  `PaperDollFrame_SetStat`  `PaperDollFrame_SetStatTooltip`
- `PaperDollFrame_SetStatTooltip2`  `PaperDollFrame_SetVersatility`  `PaperDollFrame_SetWarlockPetManaRegen`  `PaperDollFrame_SetWeaponSkill`  `PaperDollFrame_ShowFlightSpeed`
- `PaperDollFrame_ShowSidebar`  `PaperDollFrame_UpdateCorruptedItemGlows`  `PaperDollFrame_UpdateSidebarTabLayout`  `PaperDollFrame_UpdateSidebarTabs`  `PaperDollFrame_UpdateStats`
- `PaperDollFrame_UpdateStatsInternal`  `PaperDollItemSlotButton_GetSlotName`  `PaperDollItemSlotButton_OnClick`  `PaperDollItemSlotButton_OnDragStart`  `PaperDollItemSlotButton_OnEnter`
- `PaperDollItemSlotButton_OnEvent`  `PaperDollItemSlotButton_OnHide`  `PaperDollItemSlotButton_OnLeave`  `PaperDollItemSlotButton_OnLoad`  `PaperDollItemSlotButton_OnModifableClick`
- `PaperDollItemSlotButton_OnModifiedClick`  `PaperDollItemSlotButton_OnReceiveDrag`  `PaperDollItemSlotButton_OnShow`  `PaperDollItemSlotButton_OnUpdate`  `PaperDollItemSlotButton_SetAutoEquipSlotIDs`
- `PaperDollItemSlotButton_Update`  `PaperDollItemSlotButton_UpdateLock`  `PaperDollStatTooltip`  `PaperDollTitlesPane_InitButton`  `PaperDollTitlesPane_OnLoad`
- `PaperDollTitlesPane_SetButtonSelected`  `PaperDollTitlesPane_Update`  `PaperDollTitlesPane_UpdateScrollBox`  `PaperDoll_IsEquippedSlot`  `PartialPlayTime`
- `PartyLFGStartBackfill`  `PartyPose_LoadUI`  `PassClickToParent`  `PercentageBetween`  `PetAggressiveMode`
- `PetAttack`  `PetBattleAbilityButton_OnClick`  `PetBattleAbilityButton_OnEnter`  `PetBattleAbilityButton_OnLeave`  `PetBattleAbilityButton_OnLoad`
- `PetBattleAbilityButton_UpdateBetterIcon`  `PetBattleAbilityButton_UpdateHotKey`  `PetBattleAbilityButton_UpdateIcons`  `PetBattleAbilityTooltip_SetAbility`  `PetBattleAbilityTooltip_SetAbilityByID`
- `PetBattleAbilityTooltip_SetAura`  `PetBattleAbilityTooltip_SetAuraID`  `PetBattleAbilityTooltip_Show`  `PetBattleActionButton_Initialize`  `PetBattleActionButton_OnEvent`
- `PetBattleActionButton_UpdateState`  `PetBattleAuraHolder_OnEvent`  `PetBattleAuraHolder_OnLoad`  `PetBattleAuraHolder_SetUnit`  `PetBattleAuraHolder_Update`
- `PetBattleAura_OnEnter`  `PetBattleAura_OnLeave`  `PetBattleCatchButton_OnClick`  `PetBattleCatchButton_OnEnter`  `PetBattleCatchButton_OnShow`
- `PetBattleForfeitButton_OnClick`  `PetBattleFrameTurnTimer_OnUpdate`  `PetBattleFrameTurnTimer_UpdateValues`  `PetBattleFrame_ButtonDown`  `PetBattleFrame_ButtonUp`
- `PetBattleFrame_Display`  `PetBattleFrame_GetAbilityAtLevel`  `PetBattleFrame_InitSpeedIndicators`  `PetBattleFrame_LoadXPTicks`  `PetBattleFrame_OnEvent`
- `PetBattleFrame_OnHide`  `PetBattleFrame_OnLoad`  `PetBattleFrame_OnShow`  `PetBattleFrame_PetSelectionFrameUpdateVisible`  `PetBattleFrame_Remove`
- `PetBattleFrame_ShowMultiWildNotification`  `PetBattleFrame_UpdateAbilityButtonHotKeys`  `PetBattleFrame_UpdateActionBarLayout`  `PetBattleFrame_UpdateActionButtonLevel`  `PetBattleFrame_UpdateAllActionButtons`
- `PetBattleFrame_UpdateAssignedUnitFrames`  `PetBattleFrame_UpdateInstructions`  `PetBattleFrame_UpdatePassButtonAndTimer`  `PetBattleFrame_UpdatePetSelectionFrame`  `PetBattleFrame_UpdateSpeedIndicators`
- `PetBattleFrame_UpdateXpBar`  `PetBattlePetSelectionFrame_Hide`  `PetBattlePetSelectionFrame_Show`  `PetBattleUnitFrame_OnClick`  `PetBattleUnitFrame_OnEvent`
- `PetBattleUnitFrame_OnLoad`  `PetBattleUnitFrame_SetUnit`  `PetBattleUnitFrame_UpdateDisplay`  `PetBattleUnitFrame_UpdateHealthInstant`  `PetBattleUnitFrame_UpdatePetType`
- `PetBattleUnitTooltip_Attach`  `PetBattleUnitTooltip_OnLoad`  `PetBattleUnitTooltip_UpdateForUnit`  `PetBattleUtil_GetOtherPlayer`  `PetBattleUtil_PetHasAura`
- `PetBattleWeatherFrame_OnEvent`  `PetBattleWeatherFrame_OnLoad`  `PetBattleWeatherFrame_Update`  `PetBattleXPBar_OnEnter`  `PetBattleXPBar_OnLeave`
- `PetBattleXPBar_OnLoad`  `PetCanBeAbandoned`  `PetCanBeDismissed`  `PetDefensiveAssistMode`  `PetDefensiveMode`
- `PetDismiss`  `PetFollow`  `PetHasActionBar`  `PetHasSpellbook`  `PetMoveTo`
- `PetPassiveMode`  `PetStopAttack`  `PetUsesPetFrame`  `PetWait`  `PetitionFrameSignButton_OnClick`
- `PetitionFrame_Update`  `PickupAction`  `PickupBagFromSlot`  `PickupCompanion`  `PickupGuildBankItem`
- `PickupGuildBankMoney`  `PickupInventoryItem`  `PickupMacro`  `PickupMerchantItem`  `PickupPetAction`
- `PickupPetSpell`  `PickupPlayerMoney`  `PickupPvpTalent`  `PickupTalent`  `PingSystemInitializer`
- `PitchDownStart`  `PitchDownStop`  `PitchUpStart`  `PitchUpStop`  `PlaceAction`
- `PlaceRaidMarker`  `PlatformIsHandheld`  `PlayActivitySoundWhenNotFocusedCheckButton_OnClick`  `PlayActivitySoundWhenNotFocusedCheckButton_OnLoad`  `PlayAutoAcceptQuestSound`
- `PlayMusic`  `PlaySound`  `PlaySoundFile`  `PlaySoundSeparatingChatLinesCheckButton_OnClick`  `PlaySoundSeparatingChatLinesCheckButton_OnLoad`
- `PlayerBuffTimerManager_GetTimer`  `PlayerBuffTimerManager_OnEvent`  `PlayerBuffTimerManager_OnLoad`  `PlayerBuffTimerManager_UpdateTimers`  `PlayerBuffTimer_OnUpdate`
- `PlayerCanTeleport`  `PlayerChoiceFrame_TryShow`  `PlayerChoiceToggle_TryShow`  `PlayerChoice_LoadUI`  `PlayerEffectiveAttackPower`
- `PlayerFrame_AdjustAttachments`  `PlayerFrame_AttachCastBar`  `PlayerFrame_CanPlayPVPUpdateSound`  `PlayerFrame_DetachCastBar`  `PlayerFrame_GetAlternatePowerBar`
- `PlayerFrame_GetHealthBar`  `PlayerFrame_GetHealthBarContainer`  `PlayerFrame_GetLevelRGBA`  `PlayerFrame_GetManaBar`  `PlayerFrame_GetPlayerFrameContentContextual`
- `PlayerFrame_GetPvPIndicatorElements`  `PlayerFrame_GetTempMaxHealthLossBar`  `PlayerFrame_HidePvPFrames`  `PlayerFrame_OnAlternatePowerBarDisabled`  `PlayerFrame_OnAlternatePowerBarEnabled`
- `PlayerFrame_OnEvent`  `PlayerFrame_OnLoad`  `PlayerFrame_OnLoadBase`  `PlayerFrame_OnReceiveDrag`  `PlayerFrame_OnUpdate`
- `PlayerFrame_ShowPrestigeWithAtlas`  `PlayerFrame_ShowPvPIcon`  `PlayerFrame_ShowRoleIconInsideInstances`  `PlayerFrame_ToPlayerArt`  `PlayerFrame_ToVehicleArt`
- `PlayerFrame_Update`  `PlayerFrame_UpdateArt`  `PlayerFrame_UpdateFlashTextureVisuals`  `PlayerFrame_UpdateGroupIndicator`  `PlayerFrame_UpdateHealthBarVisuals`
- `PlayerFrame_UpdateLevel`  `PlayerFrame_UpdateManaBarVisuals`  `PlayerFrame_UpdatePartyLeader`  `PlayerFrame_UpdatePlayerNameTextAnchor`  `PlayerFrame_UpdatePlayerRestLoop`
- `PlayerFrame_UpdatePlaytime`  `PlayerFrame_UpdatePvPStatus`  `PlayerFrame_UpdatePvPTimerText`  `PlayerFrame_UpdateReadyCheck`  `PlayerFrame_UpdateRolesAssigned`
- `PlayerFrame_UpdateStatus`  `PlayerFrame_UpdateStatusTextureVisuals`  `PlayerFrame_UpdateVoiceStatus`  `PlayerGetTimerunningSeasonID`  `PlayerHasPrimaryProfession`
- `PlayerHasToy`  `PlayerIsInCombat`  `PlayerIsPVPInactive`  `PlayerIsSpellTarget`  `PlayerIsTimerunning`
- `PlayerSpellsFrame_LoadUI`  `PlayerTitleButton_OnClick`  `PlayerVehicleHasComboPoints`  `Pool_HideAndClearAnchors`  `Pool_HideAndSetToDefaults`
- `PortGraveyard`  `PreloadMovie`  `PrevView`  `PrintLootSpecialization`  `PrintToDebugWindow`
- `ProcessExceptionClient`  `ProcessQuestLogRewardFactions`  `ProfessionsBook_LoadUI`  `ProfessionsCustomerOrders_LoadUI`  `ProfessionsFrame_LoadUI`
- `PromoteToAssistant`  `PromoteToLeader`  `PropagateForbiddenToReferencedFrames`  `PutItemInBackpack`  `PutItemInBag`
- `PutKeyInKeyRing`  `PvPObjectiveBannerFrame_OnAnimFinished`  `PvPObjectiveBannerFrame_PlayBanner`  `PvPObjectiveBannerFrame_StopBanner`  `QueryCastSequence`
- `QueryGuildBankLog`  `QueryGuildBankTab`  `QueryGuildBankText`  `QueryGuildEventLog`  `QueryGuildNews`
- `QueryGuildRecipes`  `QuestChooseRewardError`  `QuestDetailAcceptButton_OnClick`  `QuestDetailDeclineButton_OnClick`  `QuestFlagsPVP`
- `QuestFrameDetailPanel_OnHide`  `QuestFrameDetailPanel_OnShow`  `QuestFrameDetailPanel_OnUpdate`  `QuestFrameGreetingPanel_OnLoad`  `QuestFrameGreetingPanel_OnShow`
- `QuestFrameProgressItems_Update`  `QuestFrameProgressPanel_OnShow`  `QuestFrameRewardPanel_OnShow`  `QuestFrame_ActivateRewardsCursor`  `QuestFrame_GeneralProgressAction`
- `QuestFrame_GetMaterial`  `QuestFrame_HideQuestPortrait`  `QuestFrame_InitializeGamepad`  `QuestFrame_OnEvent`  `QuestFrame_OnHide`
- `QuestFrame_OnLoad`  `QuestFrame_OnShow`  `QuestFrame_RegisterForTransitions`  `QuestFrame_SelectFocusedButton`  `QuestFrame_SetMaterial`
- `QuestFrame_SetPortrait`  `QuestFrame_SetTextColor`  `QuestFrame_SetTitleTextColor`  `QuestFrame_SetupGamepad`  `QuestFrame_ShowQuestPortrait`
- `QuestFrame_UninitializeGamepad`  `QuestFrame_UpdatePortraitText`  `QuestGetAutoAccept`  `QuestGetAutoLaunched`  `QuestGoodbyeButton_OnClick`
- `QuestHasPOIInfo`  `QuestInfoItem_IsSelected`  `QuestInfoItem_OnClick`  `QuestInfoTimerFrame_OnUpdate`  `QuestInfo_AdjustSpacerHeight`
- `QuestInfo_AdjustTitleWidth`  `QuestInfo_Display`  `QuestInfo_FadeInAlphaDependentText`  `QuestInfo_GetNumRewardRows`  `QuestInfo_GetRewardButton`
- `QuestInfo_HideAlphaDependentText`  `QuestInfo_OnHyperlinkEnter`  `QuestInfo_OnHyperlinkLeave`  `QuestInfo_ShowAlphaDependentText`  `QuestInfo_ShowAnchor`
- `QuestInfo_ShowDescriptionHeader`  `QuestInfo_ShowDescriptionText`  `QuestInfo_ShowGroupSize`  `QuestInfo_ShowObjectives`  `QuestInfo_ShowObjectivesHeader`
- `QuestInfo_ShowObjectivesText`  `QuestInfo_ShowRequiredMoney`  `QuestInfo_ShowRewardText`  `QuestInfo_ShowRewards`  `QuestInfo_ShowSeal`
- `QuestInfo_ShowSpacer`  `QuestInfo_ShowSpecialObjectives`  `QuestInfo_ShowTimer`  `QuestInfo_ShowTitle`  `QuestInfo_ShowType`
- `QuestIsDaily`  `QuestIsFromAdventureMap`  `QuestIsFromAreaTrigger`  `QuestIsWeekly`  `QuestLogPushQuest`
- `QuestLogQuests_GetQuestButton`  `QuestLogQuests_ShowQuestCount`  `QuestLogQuests_Update`  `QuestLogRewardHasTreasurePicker`  `QuestLogShouldShowPortrait`
- `QuestMapFrame_AdjustPathButtons`  `QuestMapFrame_CheckQuestCriteria`  `QuestMapFrame_CheckTutorials`  `QuestMapFrame_Close`  `QuestMapFrame_CloseQuestDetails`
- `QuestMapFrame_GetDetailQuestID`  `QuestMapFrame_GetFocusedQuestID`  `QuestMapFrame_Hide`  `QuestMapFrame_OnEvent`  `QuestMapFrame_OnHide`
- `QuestMapFrame_OnLoad`  `QuestMapFrame_OnShow`  `QuestMapFrame_Open`  `QuestMapFrame_OpenToQuestDetails`  `QuestMapFrame_ResetFilters`
- `QuestMapFrame_ReturnFromQuestDetails`  `QuestMapFrame_SetupSettingsDropdown`  `QuestMapFrame_Show`  `QuestMapFrame_ShowQuestDetails`  `QuestMapFrame_ToggleShowDestination`
- `QuestMapFrame_UpdateAll`  `QuestMapFrame_UpdateAllQuestCriteria`  `QuestMapFrame_UpdateQuestDetailsButtons`  `QuestMapFrame_UpdateQuestSessionState`  `QuestMapFrame_UpdateSuperTrackedQuest`
- `QuestMapLogHeaderButton_CreateContextMenu`  `QuestMapLogTitleButton_CreateContextMenu`  `QuestMapLogTitleButton_OnClick`  `QuestMapLogTitleButton_OnEnter`  `QuestMapLogTitleButton_OnLeave`
- `QuestMapLogTitleButton_OnMouseDown`  `QuestMapLogTitleButton_OnMouseUp`  `QuestMapLog_GetCampaignTooltip`  `QuestMapLog_GetStoryTooltip`  `QuestMapQuestOptions_AbandonQuest`
- `QuestMapQuestOptions_ShareQuest`  `QuestMapQuestOptions_TrackQuest`  `QuestMapUpdateAllQuests`  `QuestMapWaypoint_CreateContextMenu`  `QuestPOIUpdateIcons`
- `QuestProgressCompleteButton_OnClick`  `QuestRewardCancelButton_OnClick`  `QuestRewardCompleteButton_OnClick`  `QuestRewardItem_OnClick`  `QuestSessionManagementExecute_OnClick`
- `QuestSessionManagement_OnEnter`  `QuestSessionManagement_OnLeave`  `QuestSuperTracking_GetSuperTrackedContent`  `QuestSuperTracking_GetSuperTrackedMapPin`  `QuestSuperTracking_GetSuperTrackedQuestID`
- `QuestSuperTracking_GetSuperTrackedVignette`  `QuestSuperTracking_Initialize`  `QuestSuperTracking_ShouldHighlightDungeons`  `QuestSuperTracking_ShouldHighlightTreasures`  `QuestSuperTracking_ShouldHighlightWorldQuests`
- `QuestSuperTracking_ShouldHighlightWorldQuestsElite`  `QuestTitleButton_OnClick`  `QuestUtils_AddQuestCurrencyRewardsToTooltip`  `QuestUtils_AddQuestRewardsToTooltip`  `QuestUtils_AddQuestTagLineToTooltip`
- `QuestUtils_AddQuestTypeToTooltip`  `QuestUtils_DecorateQuestText`  `QuestUtils_GetBestQualityItemRewardIndex`  `QuestUtils_GetCurrentQuestLineQuest`  `QuestUtils_GetDisabledQuestDecoration`
- `QuestUtils_GetNumPartyMembersOnQuest`  `QuestUtils_GetQuestDecorationLink`  `QuestUtils_GetQuestLogRewardInfo`  `QuestUtils_GetQuestName`  `QuestUtils_GetQuestTagAtlas`
- `QuestUtils_GetQuestTimeColor`  `QuestUtils_GetQuestTypeIconMarkupString`  `QuestUtils_GetReplayQuestDecoration`  `QuestUtils_IsQuestBonusObjective`  `QuestUtils_IsQuestDungeonQuest`
- `QuestUtils_IsQuestWatched`  `QuestUtils_IsQuestWithinCriticalTimeThreshold`  `QuestUtils_IsQuestWithinLowTimeThreshold`  `QuestUtils_IsQuestWithinTimeThreshold`  `QuestUtils_IsQuestWorldQuest`
- `QuestUtils_ShouldDisplayExpirationWarning`  `QueueStatusDropdown_AcceptQueuedPVPMatch`  `QueueStatusDropdown_AddBattlefieldButtons`  `QueueStatusDropdown_AddLFGButtons`  `QueueStatusDropdown_AddLFGListApplicationButtons`
- `QueueStatusDropdown_AddLFGListButtons`  `QueueStatusDropdown_AddPVPRoleCheckButtons`  `QueueStatusDropdown_AddPetBattleButtons`  `QueueStatusDropdown_AddPlunderstormButtons`  `QueueStatusDropdown_AddWorldPvPButtons`
- `QueueStatusEntry_OnUpdate`  `QueueStatusEntry_SetFullDisplay`  `QueueStatusEntry_SetMinimalDisplay`  `QueueStatusEntry_SetUpActiveWorldPVP`  `QueueStatusEntry_SetUpBattlefield`
- `QueueStatusEntry_SetUpLFG`  `QueueStatusEntry_SetUpLFGListActiveEntry`  `QueueStatusEntry_SetUpLFGListApplication`  `QueueStatusEntry_SetUpPVPRoleCheck`  `QueueStatusEntry_SetUpPetBattlePvP`
- `QueueStatusEntry_SetUpPlunderstorm`  `QueueStatusEntry_SetUpPvPReadyCheck`  `QueueStatusEntry_SetUpWorldPvP`  `QueueStatusFrame_CreateEntriesPool`  `QueueStatusFrame_SortAndAnchorEntries`
- `QueueStatus_InActiveBattlefield`  `QuickJoinToast_GetPriority`  `QuickJoinToast_GetPriorityFromPlayers`  `QuickJoinToast_GetPriorityFromQueue`  `Quit`
- `RGBTableToColorCode`  `RGBToColorCode`  `RafRewardDeliveredAlertFrame_SetUp`  `RaidFrameAllAssistCheckButton_UpdateAvailable`  `RaidFrame_ConvertToRaid`
- `RaidFrame_LoadUI`  `RaidFrame_OnEvent`  `RaidFrame_OnLoad`  `RaidFrame_OnShow`  `RaidFrame_Update`
- `RaidInfoExtendButton_OnClick`  `RaidInfoFrame_InitButton`  `RaidInfoFrame_SetButtonSelected`  `RaidInfoFrame_Update`  `RaidInfoFrame_UpdateButtons`
- `RaidInfoInstance_OnClick`  `RaidInfoInstance_OnEnter`  `RaidInfoInstance_OnMouseDown`  `RaidInfoInstance_OnMouseUp`  `RaidNotice_AddMessage`
- `RaidNotice_Clear`  `RaidNotice_FadeInit`  `RaidNotice_UpdateSlot`  `RaidParentFrame_OnLoad`  `RaidParentFrame_SetView`
- `RaidProfileExists`  `RaidProfileHasUnsavedChanges`  `RaidUtil_GetUsedGroups`  `RaiseFrameLevel`  `RaiseFrameLevelByTwo`
- `RandomFloatInRange`  `RandomRoll`  `ReadyCheckFrame_OnEvent`  `ReadyCheckFrame_OnHide`  `ReadyCheckFrame_OnLoad`
- `ReadyCheck_Confirm`  `ReadyCheck_Finish`  `ReadyCheck_OnUpdate`  `ReadyCheck_Start`  `ReagentsFromBankAllowed`
- `RecruitAFriendFrameSocialViewInitializeAADC`  `RecruitAFriend_TryCancelAutoClaim`  `RecruitAFriend_TryPlayClaimRewardFanfare`  `RedeemFailed`  `RedockChatWindows`
- `RefreshLFGList`  `RegionalUniqueNamesEnabled`  `RegisterAttributeDriver`  `RegisterAutoHide`  `RegisterCVar`
- `RegisterEventCallback`  `RegisterGameMenuEscHandler`  `RegisterMacSettings`  `RegisterNewSlashCommand`  `RegisterPlayerInteraction`
- `RegisterStateDriver`  `RegisterStaticConstants`  `RegisterUIPanel`  `RegisterUnitEventCallback`  `RegisterUnitWatch`
- `RejectProposal`  `ReleaseAction`  `ReloadUI`  `RemoveAutoQuestPopUp`  `RemoveChatWindowChannel`
- `RemoveChatWindowMessages`  `RemoveExtraSpaces`  `RemoveItemFromArtifact`  `RemoveNewlines`  `RemovePvpTalent`
- `RemoveRaidTargets`  `RemoveTalent`  `RenamePetition`  `RepairAllItems`  `ReplaceGenderTokens`
- `ReplaceGuildMaster`  `RepopMe`  `ReportBug`  `ReportFrame_EscapePressed`  `ReportPlayerIsPVPAFK`
- `ReportSuggestion`  `ReputationParagonFrame_SetupParagonTooltip`  `ReputationParagonWatchBar_OnEnter`  `ReputationParagonWatchBar_OnLeave`  `RequestBattlefieldScoreData`
- `RequestBattlegroundInstanceInfo`  `RequestBottomLeftActionBar`  `RequestGuildChallengeInfo`  `RequestGuildPartyState`  `RequestGuildRewards`
- `RequestLFDPartyLockInfo`  `RequestLFDPlayerLockInfo`  `RequestPVPOptionsEnabled`  `RequestPVPRewards`  `RequestRaidInfo`
- `RequestRandomBattlegroundInstanceInfo`  `RequestRatedInfo`  `RequestTimePlayed`  `RequeueSkirmish`  `ResetCPUUsage`
- `ResetChatColors`  `ResetChatWindows`  `ResetCursor`  `ResetDiscordSettings`  `ResetInstances`
- `ResetSetMerchantFilter`  `ResetTestCvars`  `ResetTutorials`  `ResetView`  `ResistancePercent`
- `ResolveAnchor`  `RespondInstanceLock`  `RespondMailLockSendItem`  `RespondToInviteConfirmation`  `RestartGx`
- `RestoreGMChatFrameSession`  `RestoreRaidProfileFromCopy`  `RestoreUIPanelArea`  `ResurrectGetOfferer`  `ResurrectHasSickness`
- `ResurrectHasTimer`  `RetrieveCorpse`  `ReturnInboxItem`  `RoleChangedFrame_OnEvent`  `RoleChangedFrame_OnLoad`
- `RolePollPopupAccept_OnClick`  `RolePollPopupRoleButtonCheckButton_OnClick`  `RolePollPopupRoleButton_Disable`  `RolePollPopupRoleButton_Enable`  `RolePollPopup_InitializeGamepad`
- `RolePollPopup_OnEvent`  `RolePollPopup_OnHide`  `RolePollPopup_OnLoad`  `RolePollPopup_RegisterForTransitions`  `RolePollPopup_SetupGamepad`
- `RolePollPopup_Show`  `RolePollPopup_UpdateChecked`  `RollOnLoot`  `Round`  `RoundToNearestMultiple`
- `RoundToSignificantDigits`  `RunBinding`  `RunMacro`  `RunNextFrame`  `RunScript`
- `RuneforgeFrame_LoadUI`  `SafeLength`  `SafePack`  `SafeUnpack`  `Saturate`
- `SaveAllCustomBindings`  `SaveBindings`  `SaveRaidProfileCopy`  `SaveView`  `SavedSet_Check`
- `SavedSet_HasAny`  `SavedSet_IsLoaded`  `SavedSet_Set`  `ScenarioAlertFrame_SetUp`  `ScenarioLegionInvasionAlertFrame_Coalesce`
- `ScenarioLegionInvasionAlertFrame_SetUp`  `ScrappingMachineFrame_LoadUI`  `Screenshot`  `ScrollFrameTemplate_OnMouseWheel`  `ScrollFrame_OnLoad`
- `ScrollFrame_OnScrollRangeChanged`  `ScrollFrame_OnVerticalScroll`  `ScrollFrame_SetScrollOffset`  `ScrollingEdit_OnCursorChanged`  `ScrollingEdit_OnLoad`
- `ScrollingEdit_OnTextChanged`  `ScrollingEdit_OnUpdate`  `ScrollingEdit_SetCursorOffsets`  `SearchBagsForFirstItem`  `SearchBagsForItem`
- `SearchBagsForItemLink`  `SearchBoxTemplateClearButton_OnClick`  `SearchBoxTemplate_ClearText`  `SearchBoxTemplate_OnEditFocusGained`  `SearchBoxTemplate_OnEditFocusLost`
- `SearchBoxTemplate_OnLoad`  `SearchBoxTemplate_OnTextChanged`  `SearchLFGGetEncounterResults`  `SearchLFGGetJoinedID`  `SearchLFGGetNumResults`
- `SearchLFGGetPartyResults`  `SearchLFGGetResults`  `SearchLFGJoin`  `SearchLFGLeave`  `SearchLFGSort`
- `SecondsToClock`  `SecondsToMinutes`  `SecondsToTime`  `SecondsToTimeAbbrev`  `SecureActionButton_OnClick`
- `SecureActionButton_ShouldUseOnKeyDown`  `SecureButton_GetAttribute`  `SecureButton_GetButtonSuffix`  `SecureButton_GetEffectiveButton`  `SecureButton_GetModifiedAttribute`
- `SecureButton_GetModifiedUnit`  `SecureButton_GetModifierPrefix`  `SecureButton_GetUnit`  `SecureButton_ParseModifierString`  `SecureCmdItemParse`
- `SecureCmdOptionParse`  `SecureCmdUseItem`  `SecureGroupHeader_OnAttributeChanged`  `SecureGroupHeader_OnEvent`  `SecureGroupHeader_OnLoad`
- `SecureGroupHeader_Update`  `SecureGroupPetHeader_OnAttributeChanged`  `SecureGroupPetHeader_OnEvent`  `SecureGroupPetHeader_OnLoad`  `SecureGroupPetHeader_Update`
- `SecureHandlerExecute`  `SecureHandlerSetFrameRef`  `SecureHandlerUnwrapScript`  `SecureHandlerWrapScript`  `SecureHandler_AttributeOnAttributeChanged`
- `SecureHandler_OnClick`  `SecureHandler_OnDragEvent`  `SecureHandler_OnLoad`  `SecureHandler_OnMouseUpDown`  `SecureHandler_OnMouseWheel`
- `SecureHandler_OnSimpleEvent`  `SecureHandler_StateOnAttributeChanged`  `SecureOutboundUtil_TriggerEvent`  `SecureUnitButton_OnClick`  `SecureUnitButton_OnLoad`
- `SelectActiveQuest`  `SelectAvailableQuest`  `SelectGossipOption`  `SelectTrainerService`  `SelectedRealmName`
- `SelectionFrameCancelButton_OnClick`  `SelectionFrameOkayButton_OnClick`  `SellCursorItem`  `SendChatMessage`  `SendMail`
- `SendMailAttachmentButton_OnClick`  `SendMailAttachmentButton_OnDropAny`  `SendMailAttachment_OnEnter`  `SendMailFrame_CanSend`  `SendMailFrame_EnableSendMailButton`
- `SendMailFrame_Reset`  `SendMailFrame_SendMail`  `SendMailFrame_Update`  `SendMailMoneyButton_OnClick`  `SendMailRadioButton_OnClick`
- `SendSubscriptionInterstitialResponse`  `SendSystemMessage`  `SetAchievementComparisonUnit`  `SetAchievementSearchString`  `SetActionBarToggles`
- `SetActionUIButton`  `SetAllowDangerousScripts`  `SetAllowLowLevelRaid`  `SetAllowRecentAlliesSeeLocation`  `SetAlternateTopLevelParent`
- `SetAppropriateTopLevelParent`  `SetAutoDeclineGuildInvites`  `SetAutoDeclineNeighborhoodInvites`  `SetBasicMessageDialogText`  `SetBattlefieldScoreFaction`
- `SetBinding`  `SetBindingClick`  `SetBindingItem`  `SetBindingMacro`  `SetBindingSpell`
- `SetButtonPulse`  `SetCVar`  `SetCVarBitfield`  `SetCVarTable`  `SetCVarTableValue`
- `SetCVarToDefault`  `SetCemeteryPreference`  `SetChannelOwner`  `SetChannelPassword`  `SetChatColorNameByClass`
- `SetChatMouseOverDelay`  `SetChatUnitColor`  `SetChatWindowAlpha`  `SetChatWindowColor`  `SetChatWindowDocked`
- `SetChatWindowLocked`  `SetChatWindowName`  `SetChatWindowSavedDimensions`  `SetChatWindowSavedPosition`  `SetChatWindowShown`
- `SetChatWindowSize`  `SetChatWindowUninteractable`  `SetCheckButtonIsRadio`  `SetClampedTextureRotation`  `SetCollectionsJournalShown`
- `SetConsoleKey`  `SetCurrentGraphicsSetting`  `SetCurrentGuildBankTab`  `SetCurrentTitle`  `SetCursor`
- `SetCursorByMode`  `SetCursorHoveredItem`  `SetCursorHoveredItemTradeItem`  `SetCursorPosition`  `SetCursorVirtualItem`
- `SetDoubleGuildTabardTextures`  `SetDressUpBackground`  `SetDungeonDifficultyID`  `SetErrorCallstackHeight`  `SetEuropeanNumbers`
- `SetEveryoneIsAssistant`  `SetFocusedAchievement`  `SetGamePadCursorControl`  `SetGamePadFreeLook`  `SetGamepadBindingStrings`
- `SetGhostFrameShown`  `SetGuildBankTabInfo`  `SetGuildBankTabItemWithdraw`  `SetGuildBankTabPermissions`  `SetGuildBankText`
- `SetGuildBankWithdrawGoldLimit`  `SetGuildInfoText`  `SetGuildMemberRank`  `SetGuildNewsFilter`  `SetGuildRosterSelection`
- `SetGuildRosterShowOffline`  `SetGuildTabardTextures`  `SetGuildTradeSkillCategoryFilter`  `SetGuildTradeSkillItemNameFilter`  `SetHideErrorFramePredicate`
- `SetInWorldUIVisibility`  `SetItemButtonBorder`  `SetItemButtonBorderVertexColor`  `SetItemButtonBorder_Base`  `SetItemButtonCount`
- `SetItemButtonDesaturated`  `SetItemButtonNameFrameVertexColor`  `SetItemButtonNormalTextureVertexColor`  `SetItemButtonOverlay`  `SetItemButtonQuality`
- `SetItemButtonReagentCount`  `SetItemButtonSlotVertexColor`  `SetItemButtonStock`  `SetItemButtonTexture`  `SetItemButtonTextureVertexColor`
- `SetItemCraftingQualityOverlay`  `SetItemCraftingQualityOverlayOverride`  `SetItemRef`  `SetKioskTooltip`  `SetLFGBootVote`
- `SetLFGComment`  `SetLFGDungeon`  `SetLFGDungeonEnabled`  `SetLFGHeaderCollapsed`  `SetLFGRoles`
- `SetLargeGuildTabardTextures`  `SetLegacyRaidDifficultyID`  `SetLookingForGroupUIAvailable`  `SetLootHistoryFrameToEncounter`  `SetLootPortrait`
- `SetLootSpecialization`  `SetLootThreshold`  `SetMacroItem`  `SetMacroSpell`  `SetMerchantFilter`
- `SetModifiedClick`  `SetMoneyFrameColor`  `SetMoneyFrameColorByFrame`  `SetMouselookOverrideBinding`  `SetMoveEnabled`
- `SetMultiCastSpell`  `SetOptOutOfLoot`  `SetOverrideBinding`  `SetOverrideBindingClick`  `SetOverrideBindingItem`
- `SetOverrideBindingMacro`  `SetOverrideBindingSpell`  `SetPOIIconOverlapDistance`  `SetPOIIconOverlapPushDistance`  `SetPVPAFKQueryDelaySeconds`
- `SetPVPRoles`  `SetPaperDollBackground`  `SetPaperDollBackgroundOverlayAlpha`  `SetPartyAssignment`  `SetPlayerInteractionConditions`
- `SetPortraitTexture`  `SetPortraitTextureFromCreatureDisplayID`  `SetPreferredGamepadInteractTarget`  `SetQuestTitleLevelAndDifficultyColor`  `SetRaidDifficulties`
- `SetRaidDifficultyID`  `SetRaidProfileOption`  `SetRaidProfileSavedPosition`  `SetRaidSubgroup`  `SetRaidTarget`
- `SetRaidTargetIcon`  `SetRaidTargetIconTexture`  `SetSavedInstanceExtend`  `SetSelectedArtifact`  `SetSelectedDisplayChannel`
- `SetSelectedScreenResolutionIndex`  `SetSelectedWarGameType`  `SetSendMailCOD`  `SetSendMailMoney`  `SetSendMailShowing`
- `SetSmallGuildTabardTextures`  `SetSpellNameColor`  `SetSpellbookPetAction`  `SetStoreUIShown`  `SetTableColor`
- `SetTablePairsToTable`  `SetTaxiBenchmarkMode`  `SetTaxiMap`  `SetTextureWithAddressModeOptions`  `SetTitleByName`
- `SetTooltipMoney`  `SetTradeCurrency`  `SetTrainerServiceTypeFilter`  `SetTurnEnabled`  `SetUIPanelAttribute`
- `SetUIPanelLayoutAttribute`  `SetUIPanelShown`  `SetUIVisibility`  `SetUnitCursorTexture`  `SetUpAnimation`
- `SetUpSideDressUpFrame`  `SetUpTransmogAndMountDressupFrame`  `SetView`  `SetWatchingHonorAsXP`  `SetZoneText`
- `SettingsPanel_EscapePressed`  `SetupAtlasesOnRegions`  `SetupFullscreenScale`  `SetupItemPreviewActor`  `SetupLocalization`
- `SetupPlayerForModelScene`  `SetupTextureKitOnFrame`  `SetupTextureKitOnFrames`  `SetupTextureKitOnRegions`  `SetupTextureKits`
- `SetupTextureKitsFromRegionInfo`  `ShakeFrame`  `ShakeFrameRandom`  `SharedActionButton_RefreshSpellHighlight`  `SharedPetAbilityTooltip_ParseExpression`
- `SharedPetAbilityTooltip_ParseText`  `SharedPetBattleAbilityTooltip_GetInfoTable`  `SharedPetBattleAbilityTooltip_OnLoad`  `SharedPetBattleAbilityTooltip_SetAbility`  `SharedPetBattleAbilityTooltip_UpdateSize`
- `SharedTooltip_ClearInsertedFrames`  `SharedTooltip_OnHide`  `SharedTooltip_OnLoad`  `SharedTooltip_SetBackdropStyle`  `SharedTooltip_SetDefaultAnchor`
- `ShouldDisplayRaidRolesInSocialFrame`  `ShouldDisplayStoryModeTooltipInSocialFrame`  `ShouldRestedXpBarDisplayWhenOverflowing`  `ShouldShowArenaParty`  `ShouldShowBattlePetIcon`
- `ShouldShowExpansionUpgradeBanner`  `ShouldShowFollowerAbilityBorder`  `ShouldShowILevelInFollowerList`  `ShouldShowIslandsWeeklyPOI`  `ShouldShowMawBuffs`
- `ShouldShowName`  `ShouldShowPartyFrames`  `ShouldShowQuestSessionAlert`  `ShouldShowRaidFrames`  `ShouldShowSpecialSplashScreen`
- `ShouldShowStar`  `ShouldShowTargetFrame`  `ShouldUseSilverUnitFrame`  `ShowAchievementFrameForAchievement`  `ShowArtifactFrame`
- `ShowArtifactRelicForgeFrame`  `ShowAuctionHouseFrame`  `ShowBarberShopFrame`  `ShowBlackMarketFrame`  `ShowBossFrameWhenUninteractable`
- `ShowBuybackSellCursor`  `ShowCharacterFrameIfMatchesContext`  `ShowCloak`  `ShowFlightMapFrame`  `ShowGarrisonFollowerAbilityTooltip`
- `ShowGarrisonFollowerAbilityTooltipWithExtraDescriptionText`  `ShowGarrisonFollowerMissionAbilityTooltip`  `ShowGarrisonLandingPage`  `ShowGuildBankFrame`  `ShowHardcoreGuildHandoff`
- `ShowHeirloomsJournalToClosestUpgradeablePage`  `ShowHelm`  `ShowInspectCursor`  `ShowInstanceBootDialog`  `ShowInstanceLockDialog`
- `ShowItemSocketingFrame`  `ShowItemUpgradeFrame`  `ShowLegacyChallenge`  `ShowMacroFrame`  `ShowMatchCelebrationPartyPoseFrame`
- `ShowNumericThreat`  `ShowPendingPlayerChoiceResponseUI`  `ShowProfessionEquipmentHelpTip`  `ShowProfessionsCustomerOrdersFrame`  `ShowProfessionsFrame`
- `ShowQuestComplete`  `ShowQuestOffer`  `ShowQuestSessionGroupInviteConfirmation`  `ShowQuestSessionGroupInviteReceivedConfirmation`  `ShowQuickButton`
- `ShowReadyCheck`  `ShowRepairCursor`  `ShowRuneforgeFrame`  `ShowSummonConfirmationDialog`  `ShowTaxiMapFrame`
- `ShowUIPanel`  `ShowWhoPanel`  `ShowingCloak`  `ShowingHelm`  `Sign`
- `SignPetition`  `SimpleCheckout_EscapePressed`  `SimulateMouseClick`  `SimulateMouseDown`  `SimulateMouseUp`
- `SimulateMouseWheel`  `SitStandOrDescendStart`  `SmallDenominationTemplate_OnEnter`  `SmallDenominationTemplate_OnLeave`  `SmallMoneyFrame_OnLoad`
- `SmartNavigation_AddBidirectionalJumpNavigationOverride`  `SmartNavigation_AddIgnoreInputNavigationOverride`  `SmartNavigation_AddJumpNavigationOverride`  `SmartNavigation_CallOutgoingDirNavigationCallbacks`  `SmartNavigation_CanFocusFrame`
- `SmartNavigation_ClearDirectionBufferThresholdInDirection`  `SmartNavigation_ClearDirectionBufferThresholds`  `SmartNavigation_ClearIgnoreStatus`  `SmartNavigation_ClearJumpNavigationOverrides`  `SmartNavigation_ClearJumpNavigationOverridesInDirection`
- `SmartNavigation_ClearOutgoingNavigationCallbacks`  `SmartNavigation_GetCustomCursorAnchorPointForFrame`  `SmartNavigation_GetDirectionBufferThreshold`  `SmartNavigation_GetNavigationOverrideFrame`  `SmartNavigation_IsCurrentButtonClickable`
- `SmartNavigation_IsFrameBlockingSmartNavClick`  `SmartNavigation_IsFrameFocusable`  `SmartNavigation_IsFrameIgnored`  `SmartNavigation_IsFrameNonCollapsingScrollBoxElement`  `SmartNavigation_IsFrameSubSection`
- `SmartNavigation_IsIgnoredContainerFrame`  `SmartNavigation_MarkFrameBlockingSmartNavClick`  `SmartNavigation_MarkFrameFocusable`  `SmartNavigation_MarkFrameIgnored`  `SmartNavigation_MarkFrameIgnoredContainerFrame`
- `SmartNavigation_MarkFrameNonCollapsingScrollBoxElement`  `SmartNavigation_MarkFrameSubSection`  `SmartNavigation_MarkScrollFrameMaintainPreviousButtonOnScroll`  `SmartNavigation_RegisterOutgoingDirNavCallback`  `SmartNavigation_RegisterOutgoingNavCallback_MultiDir`
- `SmartNavigation_ResetData`  `SmartNavigation_SelectScrollBoxCurrentOrTop`  `SmartNavigation_SetButtonFrame`  `SmartNavigation_SetCustomCursorAnchorPointForFrame`  `SmartNavigation_SetDirectionBufferThreshold`
- `SmartNavigation_ShouldScrollFrameMaintainPreviousButtonOnScroll`  `SmartNavigation_UseVerticalCursorForFrame`  `SocialQueueUtil_GetHeaderName`  `SocialQueueUtil_GetQueueName`  `SocialQueueUtil_GetRelationshipInfo`
- `SocialQueueUtil_HasRelationshipWithLeader`  `SocialQueueUtil_SetTooltip`  `SocialQueueUtil_SortGroupMembers`  `SocialUIContactsFrameInitializeAADC`  `SocketInventoryItem`
- `SocketItemToArtifact`  `SoftCursor_CreateCircleBounds`  `SoftCursor_CreateRectBounds`  `SolveArtifact`  `SortBGList`
- `SortBattlefieldScoreData`  `SortEquipmentSetIDs`  `SortGuildRoster`  `SortGuildTradeSkill`  `SortQuestSortTypes`
- `SortQuests`  `SoulbindViewer_LoadUI`  `Sound_ChatSystem_GetInputDriverNameByIndex`  `Sound_ChatSystem_GetNumInputDrivers`  `Sound_ChatSystem_GetNumOutputDrivers`
- `Sound_ChatSystem_GetOutputDriverNameByIndex`  `Sound_GameSystem_GetInputDriverNameByIndex`  `Sound_GameSystem_GetNumInputDrivers`  `Sound_GameSystem_GetNumOutputDrivers`  `Sound_GameSystem_GetOutputDriverNameByIndex`
- `Sound_GameSystem_RestartSoundSystem`  `Sound_MasterVolumeDown`  `Sound_MasterVolumeUp`  `Sound_ToggleAmbience`  `Sound_ToggleMusic`
- `Sound_ToggleSound`  `SpellCanTargetGarrisonFollower`  `SpellCanTargetGarrisonFollowerAbility`  `SpellCanTargetGarrisonMission`  `SpellCanTargetItem`
- `SpellCanTargetItemID`  `SpellCanTargetQuest`  `SpellCanTargetUnit`  `SpellCancelQueuedSpell`  `SpellColor_OpenColorPicker`
- `SpellFlyout_EscapePressed`  `SpellGetVisibilityInfo`  `SpellIsPriorityAura`  `SpellIsSelfBuff`  `SpellIsTargeting`
- `SpellStopCasting`  `SpellStopTargeting`  `SpellTargetItem`  `SpellTargetUnit`  `SplashFrameCanBeShown`
- `SplashFrame_EscapePressed`  `SplitGuildBankItem`  `SplitTextIntoHeaderAndNonHeader`  `SplitTextIntoLines`  `Square`
- `SquareButton_SetIcon`  `SquaredDistanceBetweenPoints`  `StackSplitCancelButton_OnClick`  `StackSplitLeftButton_OnClick`  `StackSplitOkayButton_OnClick`
- `StackSplitRightButton_OnClick`  `StandardRewardAlertFrame_AdjustRewardAnchors`  `StandardRewardAlertFrame_OnEnter`  `StartAttack`  `StartAutoRun`
- `StartDuel`  `StartSoloShuffleWarGameByName`  `StartSpectatorSoloShuffleWarGame`  `StartSpectatorWarGame`  `StartTimer_BarOnlyOnUpdate`
- `StartTimer_BigNumberOnUpdate`  `StartTimer_NumberAnimOnFinished`  `StartTimer_OnShow`  `StartTimer_SetGoTexture`  `StartTimer_SetTexNumbers`
- `StartTimer_SwitchToLargeDisplay`  `StartWarGame`  `StartWarGameByName`  `StaticPopupSpecial_Hide`  `StaticPopupSpecial_Show`
- `StaticPopupSpecial_Toggle`  `StaticPopup_AddDefinition`  `StaticPopup_AddDialog`  `StaticPopup_AddShowCondition`  `StaticPopup_CheckQueuedDialogs`
- `StaticPopup_ClearFullScreenFrame`  `StaticPopup_EscapePressed`  `StaticPopup_FindVisible`  `StaticPopup_ForEachShownDialog`  `StaticPopup_Hide`
- `StaticPopup_HideAll`  `StaticPopup_HideAllExcept`  `StaticPopup_HideExclusive`  `StaticPopup_HideNotification`  `StaticPopup_IsAnyDialogShown`
- `StaticPopup_IsCustomGenericConfirmationShown`  `StaticPopup_IsLastDisplayedFrame`  `StaticPopup_IsSpecial`  `StaticPopup_OnAcceptWithSpinner`  `StaticPopup_OnClick`
- `StaticPopup_OnCloseButtonClicked`  `StaticPopup_OnHide`  `StaticPopup_OnHyperlinkClick`  `StaticPopup_OnHyperlinkEnter`  `StaticPopup_OnHyperlinkLeave`
- `StaticPopup_OnKeyDown`  `StaticPopup_OnShow`  `StaticPopup_OnUpdate`  `StaticPopup_Queue`  `StaticPopup_ReleaseInsertedFrame`
- `StaticPopup_RemoveDialog`  `StaticPopup_ReparentDialogs`  `StaticPopup_ResizeShownDialogs`  `StaticPopup_SetButtonText`  `StaticPopup_SetFullScreenFrame`
- `StaticPopup_SetProgressBarTime`  `StaticPopup_SetTimeLeft`  `StaticPopup_SetUpPosition`  `StaticPopup_Show`  `StaticPopup_ShowCustomGenericConfirmation`
- `StaticPopup_ShowCustomGenericInputBox`  `StaticPopup_ShowGenericConfirmation`  `StaticPopup_ShowGenericDropdown`  `StaticPopup_ShowNotification`  `StaticPopup_StandardConfirmationTextHandler`
- `StaticPopup_StandardEditBoxOnEscapePressed`  `StaticPopup_StandardNonEmptyTextHandler`  `StaticPopup_UpdateAll`  `StaticPopup_UpdateProgressBar`  `StaticPopup_UpdateSubText`
- `StaticPopup_Visible`  `StopAttack`  `StopAutoRun`  `StopCinematic`  `StopMacro`
- `StopMusic`  `StopSound`  `StopwatchCloseButton_OnClick`  `StopwatchFrame_OnDragStart`  `StopwatchFrame_OnDragStop`
- `StopwatchFrame_OnEvent`  `StopwatchFrame_OnHide`  `StopwatchFrame_OnLoad`  `StopwatchFrame_OnMouseDown`  `StopwatchFrame_OnMouseUp`
- `StopwatchFrame_OnShow`  `StopwatchFrame_OnUpdate`  `StopwatchPlayPauseButton_OnClick`  `StopwatchResetButton_OnClick`  `StopwatchTicker_OnUpdate`
- `StopwatchTicker_Update`  `Stopwatch_Clear`  `Stopwatch_FinishCountdown`  `Stopwatch_IsPlaying`  `Stopwatch_Pause`
- `Stopwatch_Play`  `Stopwatch_StartCountdown`  `Stopwatch_Toggle`  `StoreErrorData_GetMessage`  `StoreEscapePressed`
- `StoreFrame_CheckForFree`  `StoreFrame_EscapePressed`  `StoreFrame_IsShown`  `StoreFrame_OpenGamesCategory`  `StoreFrame_PreviewFrameIsShown`
- `StoreFrame_SelectBoost`  `StoreFrame_SelectGameTimeProduct`  `StoreFrame_SelectSubscriptionProduct`  `StoreFrame_SetGamesCategory`  `StoreFrame_SetServicesCategory`
- `StoreFrame_SetShown`  `StoreFrame_SetTokenCategory`  `StorePreviewFrame_OnHide`  `StorePreviewFrame_OnShow`  `StoreSecureReference`
- `StoreSetItemTooltip`  `StoreShowPreviews`  `StrafeLeftStart`  `StrafeLeftStop`  `StrafeRightStart`
- `StrafeRightStop`  `StreamingFrame_FadeIN_OnFinished`  `StreamingFrame_FadeOUT_OnFinished`  `StreamingIcon_OnEvent`  `StreamingIcon_OnLoad`
- `StreamingIcon_UpdateIcon`  `StringSplitIntoTable`  `StringToBoolean`  `Stuck`  `SubZoneText_OnLoad`
- `SubmitRequiredGuildRename`  `SubscriptionInterstitial_LoadUI`  `SubscriptionInterstitial_ShowSubscriptionPeriod`  `SubstituteChatMessageBeforeSend`  `SummonRandomCritter`
- `SupportsClipCursor`  `SurrenderArena`  `SwapRaidSubgroup`  `SwapTableEntries`  `SwapToGlobalEnvironment`
- `SwitchAchievementSearchTab`  `TabardCustomization_Left`  `TabardCustomization_Right`  `TabardFrame_OnEvent`  `TabardFrame_OnLoad`
- `TabardFrame_Open`  `TabardFrame_UpdateButtons`  `TabardFrame_UpdateTextures`  `TableHasAnyEntries`  `TableIsEmpty`
- `TakeInboxItem`  `TakeInboxMoney`  `TakeInboxTextItem`  `TakeTaxiNode`  `TalentFrame_Clear`
- `TalentFrame_Load`  `TalentFrame_Update`  `TalentFrame_UpdateRowGlow`  `TalentFrame_UpdateSpecInfoCache`  `TargetDirectionEnemy`
- `TargetDirectionFinished`  `TargetDirectionFriend`  `TargetFrame_OpenMenu`  `TargetHealthCheck`  `TargetLastEnemy`
- `TargetLastFriend`  `TargetLastTarget`  `TargetNearest`  `TargetNearestEnemy`  `TargetNearestEnemyPlayer`
- `TargetNearestFriend`  `TargetNearestFriendPlayer`  `TargetNearestPartyMember`  `TargetNearestRaidMember`  `TargetPriorityHighlightEnd`
- `TargetPriorityHighlightStart`  `TargetSpellReplacesBonusTree`  `TargetToggle`  `TargetTotem`  `TargetUnit`
- `TaskPOI_OnEnter`  `TaskPOI_OnLeave`  `TaxiFrame_OnEvent`  `TaxiFrame_OnLoad`  `TaxiFrame_OnShow`
- `TaxiGetDestX`  `TaxiGetDestY`  `TaxiGetNodeSlot`  `TaxiGetSrcX`  `TaxiGetSrcY`
- `TaxiIsDirectFlight`  `TaxiNodeCost`  `TaxiNodeGetType`  `TaxiNodeName`  `TaxiNodeOnButtonEnter`
- `TaxiNodeOnButtonLeave`  `TaxiNodePosition`  `TaxiRequestEarlyLanding`  `TextEditButton_OnClick`  `TextToSpeechButtonFrame_OnLoad`
- `TextToSpeechChatTypeCheckButton_OnClick`  `TextToSpeechFrameAdjustRateSlider_OnLoad`  `TextToSpeechFrameAdjustVolumeSlider_OnLoad`  `TextToSpeechFrameDefaults_OnClick`  `TextToSpeechFrame_AddMessageObserver`
- `TextToSpeechFrame_CheckLoad`  `TextToSpeechFrame_CreateCheckboxes`  `TextToSpeechFrame_DisplaySilentSystemMessage`  `TextToSpeechFrame_GetChatTypeEnabled`  `TextToSpeechFrame_IsEventNarrationEnabled`
- `TextToSpeechFrame_LoadLegacySettings`  `TextToSpeechFrame_MessageEventHandler`  `TextToSpeechFrame_OnEvent`  `TextToSpeechFrame_OnHide`  `TextToSpeechFrame_OnLoad`
- `TextToSpeechFrame_OnShow`  `TextToSpeechFrame_PlayCooldownAlertMessage`  `TextToSpeechFrame_PlayMessage`  `TextToSpeechFrame_SetChannelEnabled`  `TextToSpeechFrame_SetChatTypeEnabled`
- `TextToSpeechFrame_SetToDefaults`  `TextToSpeechFrame_SetupAlternateVoiceDropdown`  `TextToSpeechFrame_SetupVoiceDropdown`  `TextToSpeechFrame_Show`  `TextToSpeechFrame_ToggleChannelEnabled`
- `TextToSpeechFrame_ToggleChatTypeEnabled`  `TextToSpeechFrame_Update`  `TextToSpeechFrame_UpdateAlternate`  `TextToSpeechFrame_UpdateCheckboxLayout`  `TextToSpeechFrame_UpdateElementsForTextScale`
- `TextToSpeechFrame_UpdateMessageCheckboxes`  `TextToSpeechFrame_UpdateSliders`  `TextToSpeech_GetSelectedVoice`  `TextToSpeech_IsSelectedVoice`  `TextToSpeech_PlayNextQueuedMessage`
- `TextToSpeech_PlaySample`  `TextToSpeech_SetRate`  `TextToSpeech_SetSelectedVoice`  `TextToSpeech_SetVoice`  `TextToSpeech_SetVolume`
- `TextToSpeech_Speak`  `TextToSpeech_StartPlayNextQueuedMessageTimer`  `TextToSpeech_StopAll`  `TicketStatusFrameButton_OnClick`  `TicketStatusFrameButton_OnLoad`
- `TicketStatusFrame_OnEvent`  `TicketStatusFrame_OnHide`  `TicketStatusFrame_OnLoad`  `TicketStatusFrame_OnShow`  `TimeManagerAlarmEnabledButton_OnClick`
- `TimeManagerAlarmMessageEditBox_OnEditFocusLost`  `TimeManagerAlarmMessageEditBox_OnEnterPressed`  `TimeManagerAlarmMessageEditBox_OnEscapePressed`  `TimeManagerClockButton_OnClick`  `TimeManagerClockButton_OnEnter`
- `TimeManagerClockButton_OnLeave`  `TimeManagerClockButton_OnLoad`  `TimeManagerClockButton_OnUpdate`  `TimeManagerClockButton_OnUpdateWithTooltip`  `TimeManagerClockButton_Update`
- `TimeManagerClockButton_UpdateTooltip`  `TimeManagerCloseButton_OnClick`  `TimeManagerFrame_OnHide`  `TimeManagerFrame_OnLoad`  `TimeManagerFrame_OnShow`
- `TimeManagerFrame_OnUpdate`  `TimeManagerFrame_SetupAMPMDropdown`  `TimeManagerFrame_SetupHourDropdown`  `TimeManagerFrame_SetupMinuteDropdown`  `TimeManagerLocalTimeCheck_OnClick`
- `TimeManagerMilitaryTimeCheck_OnClick`  `TimeManagerStopwatchCheck_OnClick`  `TimeManager_CheckAlarm`  `TimeManager_FireAlarm`  `TimeManager_FireAlarmWarning`
- `TimeManager_IsAlarmFiring`  `TimeManager_LoadUI`  `TimeManager_ShouldCheckAlarm`  `TimeManager_StartCheckingAlarm`  `TimeManager_Toggle`
- `TimeManager_ToggleLocalTime`  `TimeManager_ToggleTimeFormat`  `TimeManager_TurnOffAlarm`  `TimeManager_Update`  `TimeManager_UpdateAlarmTime`
- `TimeManager_UpdateTimeTicker`  `TimeoutResurrect`  `TimerTracker_OnEvent`  `TimerTracker_OnLoad`  `TimerTracker_StartTimerOfType`
- `ToggleAchievementFrame`  `ToggleAllBags`  `ToggleAutoRun`  `ToggleBackpack`  `ToggleBackpack_Combined`
- `ToggleBackpack_Individual`  `ToggleBag`  `ToggleBag_Combined`  `ToggleBag_Individual`  `ToggleBattlefieldMap`
- `ToggleCalendar`  `ToggleChannelFrame`  `ToggleCharacter`  `ToggleChatColorNamesByClassGroup`  `ToggleChatMessageGroup`
- `ToggleClickBindingFrame`  `ToggleCollectionsJournal`  `ToggleCommunitiesFrame`  `ToggleCommunityFinder`  `ToggleCovenantRenown`
- `ToggleCustomizationDebugInfo`  `ToggleDropDownMenu`  `ToggleFrame`  `ToggleFriendsFrame`  `ToggleFriendsPanel`
- `ToggleFriendsSubPanel`  `ToggleGameMenu`  `ToggleGroupFinderFrame`  `ToggleGuildFinder`  `ToggleGuildFrame`
- `ToggleHelpFrame`  `ToggleIgnorePanel`  `ToggleLegacyChallenges`  `ToggleLegacySystemUI`  `ToggleLootHistoryFrame`
- `ToggleLootRollFrame`  `ToggleMajorFactionRenown`  `ToggleMessageDest`  `ToggleMessageSource`  `ToggleMessageType`
- `ToggleMessageTypeGroup`  `ToggleMinimap`  `ToggleOrderHallTalentUI`  `TogglePVPScoreboardOrResults`  `TogglePetAutocast`
- `TogglePlayerSpellsFrame`  `ToggleProfessionsBook`  `ToggleQuestLog`  `ToggleQuickJoinPanel`  `ToggleRAFPanel`
- `ToggleRaidFrame`  `ToggleRecentAlliesPanel`  `ToggleRun`  `ToggleSelfHighlight`  `ToggleSheath`
- `ToggleSit`  `ToggleSocialUI`  `ToggleStoreUI`  `ToggleTextToSpeechFrame`  `ToggleTimeManager`
- `ToggleToyCollection`  `ToggleUIPanel`  `ToggleWindowed`  `ToggleWorldMap`  `TooltipSetLFGCompletionReward`
- `TopBannerManager_BannerFinished`  `TopBannerManager_IsIdle`  `TopBannerManager_LoadingScreenDisabled`  `TopBannerManager_LoadingScreenEnabled`  `TopBannerManager_Show`
- `TradeFrameCancelButton_OnClick`  `TradeFrameTradeButton_Disable`  `TradeFrameTradeButton_Enable`  `TradeFrameTradeButton_SetToEnabledState`  `TradeFrame_AlertItemIfChanged`
- `TradeFrame_GetAvailableSlot`  `TradeFrame_OnEvent`  `TradeFrame_OnHide`  `TradeFrame_OnLoad`  `TradeFrame_OnMouseUp`
- `TradeFrame_OnShow`  `TradeFrame_SetAcceptState`  `TradeFrame_Update`  `TradeFrame_UpdateMoney`  `TradeFrame_UpdatePlayerItem`
- `TradeFrame_UpdateTargetItem`  `TradeFrame_UpdateWarnings`  `Transmog_LoadUI`  `TravelPassButton_OnEnter`  `TriggerTutorial`
- `TruncatedButton_OnEnter`  `TruncatedButton_OnLeave`  `TruncatedButton_OnSizeChanged`  `TruncatedTooltipScript_OnEnter`  `TruncatedTooltipScript_OnLeave`
- `TryAddHonorColumn`  `TryShowAnimaDiversionFrame`  `TryShowCovenantPreviewFrame`  `TryUseActionButton`  `TurnInGuildCharter`
- `TurnLeftStart`  `TurnLeftStop`  `TurnOrActionStart`  `TurnOrActionStop`  `TurnRightStart`
- `TurnRightStop`  `TutorialFrameNextButton_OnClick`  `TutorialFramePrevButton_OnClick`  `TutorialFrame_AlertButton_OnClick`  `TutorialFrame_CheckBadge`
- `TutorialFrame_CheckNextPrevButtons`  `TutorialFrame_ClearQueue`  `TutorialFrame_ClearTextures`  `TutorialFrame_Hide`  `TutorialFrame_NewTutorial`
- `TutorialFrame_OnEvent`  `TutorialFrame_OnHide`  `TutorialFrame_OnKeyDown`  `TutorialFrame_OnLoad`  `TutorialFrame_OnMouseDown`
- `TutorialFrame_OnShow`  `TutorialFrame_Update`  `UICheckButtonFontString_SetParentKeyAlias`  `UIDropDownMenuButtonIcon_OnEnter`  `UIDropDownMenuButtonIcon_OnLeave`
- `UIDropDownMenuButtonInvisibleButton_OnEnter`  `UIDropDownMenuButtonInvisibleButton_OnLeave`  `UIDropDownMenuButton_GetChecked`  `UIDropDownMenuButton_GetName`  `UIDropDownMenuButton_OnClick`
- `UIDropDownMenuButton_OnEnter`  `UIDropDownMenuButton_OnLeave`  `UIDropDownMenuButton_OpenColorPicker`  `UIDropDownMenuButton_ShouldShowIconTooltip`  `UIDropDownMenuDelegate_OnAttributeChanged`
- `UIDropDownMenu_AddButton`  `UIDropDownMenu_AddSeparator`  `UIDropDownMenu_AddSpace`  `UIDropDownMenu_CheckAddCustomFrame`  `UIDropDownMenu_ClearAll`
- `UIDropDownMenu_ClearCustomFrames`  `UIDropDownMenu_CreateFrames`  `UIDropDownMenu_CreateInfo`  `UIDropDownMenu_DisableButton`  `UIDropDownMenu_DisableDropDown`
- `UIDropDownMenu_EnableButton`  `UIDropDownMenu_EnableDropDown`  `UIDropDownMenu_GetButtonWidth`  `UIDropDownMenu_GetCurrentDropDown`  `UIDropDownMenu_GetMaxButtonWidth`
- `UIDropDownMenu_GetSelectedID`  `UIDropDownMenu_GetSelectedName`  `UIDropDownMenu_GetSelectedValue`  `UIDropDownMenu_GetText`  `UIDropDownMenu_GetValue`
- `UIDropDownMenu_HandleGlobalMouseEvent`  `UIDropDownMenu_Initialize`  `UIDropDownMenu_InitializeHelper`  `UIDropDownMenu_IsEnabled`  `UIDropDownMenu_JustifyText`
- `UIDropDownMenu_MatchTextWidth`  `UIDropDownMenu_OnHide`  `UIDropDownMenu_OnShow`  `UIDropDownMenu_OnUpdate`  `UIDropDownMenu_Refresh`
- `UIDropDownMenu_RefreshAll`  `UIDropDownMenu_RefreshDropDownSize`  `UIDropDownMenu_RegisterCustomFrame`  `UIDropDownMenu_SetAnchor`  `UIDropDownMenu_SetButtonClickable`
- `UIDropDownMenu_SetButtonNotClickable`  `UIDropDownMenu_SetButtonText`  `UIDropDownMenu_SetButtonWidth`  `UIDropDownMenu_SetDisplayMode`  `UIDropDownMenu_SetDropDownEnabled`
- `UIDropDownMenu_SetDropdownButtonEnabled`  `UIDropDownMenu_SetFrameStrata`  `UIDropDownMenu_SetIconImage`  `UIDropDownMenu_SetInitializeFunction`  `UIDropDownMenu_SetSelectedID`
- `UIDropDownMenu_SetSelectedName`  `UIDropDownMenu_SetSelectedValue`  `UIDropDownMenu_SetText`  `UIDropDownMenu_SetWidth`  `UIFrameFade`
- `UIFrameFadeIn`  `UIFrameFadeOut`  `UIFrameFadeRemoveFrame`  `UIFrameFade_OnUpdate`  `UIFrameFlash`
- `UIFrameFlashStop`  `UIFrameFlash_OnUpdate`  `UIFrameIsFading`  `UIFrameIsFlashing`  `UIPanelButton_OnDisable`
- `UIPanelButton_OnEnable`  `UIPanelButton_OnLoad`  `UIPanelButton_OnMouseDown`  `UIPanelButton_OnMouseUp`  `UIPanelButton_OnShow`
- `UIPanelCloseButton_OnClick`  `UIPanelCloseButton_SetBorderAtlas`  `UIPanelCloseButton_SetBorderShown`  `UIPanelInputScrollFrame_OnLoad`  `UIPanelInputScrollFrame_SetInstructions`
- `UIPanelScrollBarScrollDownButton_OnClick`  `UIPanelScrollBarScrollUpButton_OnClick`  `UIPanelScrollBar_OnValueChanged`  `UIPanelScrollFrame_OnLoad`  `UIPanelStaticPopupSpecialCloseButton_OnClick`
- `UIPanelUpdateScaleForFit`  `UIPanelWindows_Initialize`  `UIReload`  `UIWidgetBaseCurrencyPoolOnReset`  `UIWidgetBaseSpellPoolOnReset`
- `UninviteUnit`  `UnitAffectingCombat`  `UnitAlliedRaceInfo`  `UnitArmor`  `UnitAttackPower`
- `UnitAttackSpeed`  `UnitBattlePetLevel`  `UnitBattlePetSpeciesID`  `UnitBattlePetType`  `UnitCanAssist`
- `UnitCanAttack`  `UnitCanCooperate`  `UnitCanPetBattle`  `UnitCastingDuration`  `UnitCastingInfo`
- `UnitChannelDuration`  `UnitChannelInfo`  `UnitChromieTimeID`  `UnitClass`  `UnitClassBase`
- `UnitClassFromGUID`  `UnitClassification`  `UnitControllingVehicle`  `UnitCreatureFamily`  `UnitCreatureID`
- `UnitCreatureType`  `UnitDamage`  `UnitDefenseSkill`  `UnitDetailedThreatSituation`  `UnitDistanceSquared`
- `UnitEffectiveLevel`  `UnitEmpoweredChannelDuration`  `UnitEmpoweredStageDurations`  `UnitEmpoweredStagePercentages`  `UnitExists`
- `UnitFactionGroup`  `UnitFrameHealPredictionBars_Update`  `UnitFrameHealPredictionBars_UpdateMax`  `UnitFrameHealPredictionBars_UpdateSize`  `UnitFrameHealthBar_Initialize`
- `UnitFrameHealthBar_OnEvent`  `UnitFrameHealthBar_OnUpdate`  `UnitFrameHealthBar_OnValueChanged`  `UnitFrameHealthBar_RefreshUpdateEvent`  `UnitFrameHealthBar_SetUnit`
- `UnitFrameHealthBar_Update`  `UnitFrameManaBar_Initialize`  `UnitFrameManaBar_OnEvent`  `UnitFrameManaBar_OnUpdate`  `UnitFrameManaBar_RegisterDefaultEvents`
- `UnitFrameManaBar_SetOverrideInfo`  `UnitFrameManaBar_UnregisterDefaultEvents`  `UnitFrameManaBar_Update`  `UnitFrameManaBar_UpdateType`  `UnitFrameManaBar_UpdateTypeOld`
- `UnitFrameManaCostPredictionBars_Update`  `UnitFramePortrait_Update`  `UnitFrameThreatIndicator_Initialize`  `UnitFrameThreatIndicator_OnEvent`  `UnitFrame_Initialize`
- `UnitFrame_OnEnter`  `UnitFrame_OnEvent`  `UnitFrame_OnLeave`  `UnitFrame_SetUnit`  `UnitFrame_ShouldReplacePortrait`
- `UnitFrame_Update`  `UnitFrame_UpdateReplacePortraitSettingRegistration`  `UnitFrame_UpdateThreatIndicator`  `UnitFrame_UpdateTooltip`  `UnitFullName`
- `UnitGUID`  `UnitGetAvailableRoles`  `UnitGetDetailedHealPrediction`  `UnitGetIncomingHeals`  `UnitGetTotalAbsorbs`
- `UnitGetTotalHealAbsorbs`  `UnitGroupRolesAssigned`  `UnitGroupRolesAssignedEnum`  `UnitHPPerStamina`  `UnitHasEffectivelyTankAura`
- `UnitHasIncomingResurrection`  `UnitHasLFGDeserter`  `UnitHasLFGRandomCooldown`  `UnitHasLootInteraction`  `UnitHasMouseoverHighlight`
- `UnitHasPowerType`  `UnitHasRelicSlot`  `UnitHasVehiclePlayerFrameUI`  `UnitHasVehicleUI`  `UnitHealth`
- `UnitHealthMax`  `UnitHealthMissing`  `UnitHealthPercent`  `UnitHonor`  `UnitHonorLevel`
- `UnitHonorMax`  `UnitInAnyGroup`  `UnitInBattleground`  `UnitInOtherParty`  `UnitInParty`
- `UnitInPartyIsAI`  `UnitInPartyShard`  `UnitInRaid`  `UnitInRange`  `UnitInSubgroup`
- `UnitInVehicle`  `UnitInVehicleControlSeat`  `UnitInVehicleHidesPetFrame`  `UnitIsAFK`  `UnitIsBattlePet`
- `UnitIsBattlePetCompanion`  `UnitIsBossMob`  `UnitIsCharmed`  `UnitIsConnected`  `UnitIsControlling`
- `UnitIsCorpse`  `UnitIsDND`  `UnitIsDead`  `UnitIsDeadOrGhost`  `UnitIsEnemy`
- `UnitIsFeignDeath`  `UnitIsFriend`  `UnitIsGameObject`  `UnitIsGhost`  `UnitIsGroupAssistant`
- `UnitIsGroupLeader`  `UnitIsHumanPlayer`  `UnitIsInInteractRange`  `UnitIsInMyGuild`  `UnitIsInteractable`
- `UnitIsLieutenant`  `UnitIsMercenary`  `UnitIsMinion`  `UnitIsNPCAsPlayer`  `UnitIsOtherPlayersBattlePet`
- `UnitIsOtherPlayersPet`  `UnitIsOwnerOrControllerOfUnit`  `UnitIsPVP`  `UnitIsPVPFreeForAll`  `UnitIsPVPSanctuary`
- `UnitIsPlayer`  `UnitIsPlayerControlledOrGroupMember`  `UnitIsPossessed`  `UnitIsQuestBoss`  `UnitIsRaidOfficer`
- `UnitIsSameServer`  `UnitIsSpellTarget`  `UnitIsTapDenied`  `UnitIsTrivial`  `UnitIsUnconscious`
- `UnitIsUnit`  `UnitIsVisible`  `UnitIsWildBattlePet`  `UnitLeadsAnyGroup`  `UnitLevel`
- `UnitName`  `UnitNameFromGUID`  `UnitNameUnmodified`  `UnitNameplateShowsWidgetsOnly`  `UnitNumPowerBarTimers`
- `UnitOnTaxi`  `UnitOwnerGUID`  `UnitPVPName`  `UnitPartialPower`  `UnitPercentHealthFromGUID`
- `UnitPhaseReason`  `UnitPlayerControlled`  `UnitPlayerOrPetInParty`  `UnitPlayerOrPetInRaid`  `UnitPopup_OpenMenu`
- `UnitPosition`  `UnitPower`  `UnitPowerBarAltStatus_OnEvent`  `UnitPowerBarAltStatus_ToggleFrame`  `UnitPowerBarAltStatus_UpdateText`
- `UnitPowerBarAlt_ApplyTextures`  `UnitPowerBarAlt_Circular_SetUp`  `UnitPowerBarAlt_Circular_UpdateFill`  `UnitPowerBarAlt_HidePills`  `UnitPowerBarAlt_HideTextures`
- `UnitPowerBarAlt_Horizontal_SetUp`  `UnitPowerBarAlt_Horizontal_UpdateFill`  `UnitPowerBarAlt_Initialize`  `UnitPowerBarAlt_OnEnter`  `UnitPowerBarAlt_OnEvent`
- `UnitPowerBarAlt_OnFlashFinished`  `UnitPowerBarAlt_OnFlashOutFinished`  `UnitPowerBarAlt_OnFlashPlay`  `UnitPowerBarAlt_OnLeave`  `UnitPowerBarAlt_OnUpdate`
- `UnitPowerBarAlt_Pill_CreatePillFrame`  `UnitPowerBarAlt_Pill_OnFlashAwayFinished`  `UnitPowerBarAlt_Pill_SetUp`  `UnitPowerBarAlt_Pill_UpdateFill`  `UnitPowerBarAlt_SetDisplayedPower`
- `UnitPowerBarAlt_SetMinMaxPower`  `UnitPowerBarAlt_SetPower`  `UnitPowerBarAlt_SetTooltipAnchor`  `UnitPowerBarAlt_SetUp`  `UnitPowerBarAlt_SetUpdateAllEvent`
- `UnitPowerBarAlt_TearDown`  `UnitPowerBarAlt_UpdateAll`  `UnitPowerBarAlt_Vertical_SetUp`  `UnitPowerBarAlt_Vertical_UpdateFill`  `UnitPowerBarID`
- `UnitPowerBarTimerInfo`  `UnitPowerDisplayMod`  `UnitPowerMax`  `UnitPowerMissing`  `UnitPowerPercent`
- `UnitPowerType`  `UnitPvpClassification`  `UnitQuestTrivialLevelRange`  `UnitQuestTrivialLevelRangeScaling`  `UnitRace`
- `UnitRangedAttackPower`  `UnitRangedDamage`  `UnitReaction`  `UnitRealmRelationship`  `UnitResistance`
- `UnitSelectionColor`  `UnitSelectionType`  `UnitSetRole`  `UnitSetRoleEnum`  `UnitSex`
- `UnitSexBase`  `UnitShouldDisplayName`  `UnitShouldDisplaySpellTargetName`  `UnitSpellHaste`  `UnitSpellTargetClass`
- `UnitSpellTargetName`  `UnitStagger`  `UnitStat`  `UnitSwitchToVehicleSeat`  `UnitTargetsVehicleInRaidUI`
- `UnitThreatLeadSituation`  `UnitThreatPercentageOfLead`  `UnitThreatSituation`  `UnitTokenFromGUID`  `UnitTreatAsPlayerForDisplay`
- `UnitTrialBankedLevels`  `UnitTrialXP`  `UnitUsesAmmo`  `UnitUsingVehicle`  `UnitVehicleSeatCount`
- `UnitVehicleSeatInfo`  `UnitVehicleSkin`  `UnitWatchRegistered`  `UnitWeaponAttackPower`  `UnitWidgetSet`
- `UnitXP`  `UnitXPMax`  `UnlearnSpecialization`  `UnmuteSoundFile`  `UnregisterAttributeDriver`
- `UnregisterAutoHide`  `UnregisterEventCallback`  `UnregisterStateDriver`  `UnregisterUnitEventCallback`  `UnregisterUnitWatch`
- `UpdateAddOnCPUUsage`  `UpdateAddOnMemoryUsage`  `UpdateCoinPickupFrame`  `UpdateContainerFrameAnchors`  `UpdateCursorAfterBuyBack`
- `UpdateFloatingCombatTextSafe`  `UpdateInventoryAlertStatus`  `UpdateInviteConfirmationDialogs`  `UpdateMicroButtons`  `UpdateNewItemList`
- `UpdateOnBarHighlightMarksByFlyout`  `UpdateOnBarHighlightMarksByPetAction`  `UpdateOnBarHighlightMarksBySpell`  `UpdateQuestAcceptLogFullDialog`  `UpdateRaidAndPartyFrames`
- `UpdateScaleForFitForOpenPanels`  `UpdateUIPanelPositions`  `UpdateUIParentPosition`  `UpdateWarGamesList`  `UpdateWindow`
- `UseAction`  `UseInventoryItem`  `UseQuestLogSpecialItem`  `UseToy`  `UseToyByName`
- `UseWorldMapActionButtonSpellOnQuest`  `UserEditBoxNonEmpty`  `UserInputNonEmpty`  `UsesGUID`  `VASAssignErrorData_GetMessage`
- `VASErrorData_GetCombinedMessage`  `VASErrorData_GetMessage`  `VASErrorData_HasError`  `VASErrorData_IsUserFixableError`  `ValidateActionBarTransition`
- `ValidateFramePosition`  `ValidateIsDropdownButtonIntrinsic`  `ValueToBoolean`  `Vector2D_Add`  `Vector2D_CalculateAngleBetween`
- `Vector2D_Cross`  `Vector2D_DivideBy`  `Vector2D_Dot`  `Vector2D_GetLength`  `Vector2D_GetLengthSquared`
- `Vector2D_Normalize`  `Vector2D_RotateDirection`  `Vector2D_ScaleBy`  `Vector2D_Subtract`  `Vector3D_Add`
- `Vector3D_AddVector`  `Vector3D_CalculateNormalFromYawPitch`  `Vector3D_CalculateYawPitchFromNormal`  `Vector3D_CalculateYawPitchFromNormalVector`  `Vector3D_CreateNormalVectorFromYawPitch`
- `Vector3D_Cross`  `Vector3D_DivideBy`  `Vector3D_Dot`  `Vector3D_GetLength`  `Vector3D_GetLengthSquared`
- `Vector3D_Normalize`  `Vector3D_NormalizeVector`  `Vector3D_ScaleBy`  `Vector3D_ScaleVector`  `Vector3D_Subtract`
- `Vector3D_SubtractVector`  `Vector4D_Add`  `Vector4D_AddVector`  `Vector4D_DivideBy`  `Vector4D_Dot`
- `Vector4D_GetLength`  `Vector4D_GetLengthSquared`  `Vector4D_Normalize`  `Vector4D_NormalizeVector`  `Vector4D_ScaleBy`
- `Vector4D_ScaleVector`  `Vector4D_Subtract`  `Vector4D_SubtractVector`  `VehicleAimDecrement`  `VehicleAimDownStart`
- `VehicleAimDownStop`  `VehicleAimGetNormPower`  `VehicleAimIncrement`  `VehicleAimRequestAngle`  `VehicleAimSetNormPower`
- `VehicleAimUpStart`  `VehicleAimUpStop`  `VehicleExit`  `VehicleNextSeat`  `VehiclePrevSeat`
- `ViewGuildRecipes`  `ViewInDebugWindow`  `VisualAlertData_ForEach`  `VisualAlert_GetTypeTemplate`  `VisualAlert_GetTypeText`
- `VisualAlerts_RegisterAll`  `VoiceChat_ToggleDeafenedFromUserAction`  `VoiceChat_ToggleMutedFromUserAction`  `VoiceTranscriptionFrame_CustomEventHandler`  `VoiceTranscriptionFrame_Init`
- `VoiceTranscriptionFrame_UpdateEditBox`  `VoiceTranscriptionFrame_UpdateVisibility`  `VoiceTranscriptionFrame_UpdateVoiceTab`  `VoiceTranscription_GetChatTypeAndInfo`  `Voice_FormatChannelNotification`
- `Voice_FormatTextForChannel`  `Voice_FormatTextForChannelID`  `Voice_GetChannelActivatePrompt`  `Voice_GetChannelActivatedNotification`  `Voice_GetChatChannelType`
- `Voice_GetChatInfoForChannelType`  `Voice_GetCommunicationModeNotification`  `Voice_GetGameAlertStringFromStatusCode`  `Voice_GetGameErrorFromStatusCode`  `Voice_GetGameErrorStringFromStatusCode`
- `Voice_GetVoiceChannelNotificationColor`  `Voice_IsConnectionError`  `WarGameRespond`  `WarfrontsPartyPoseFrame_TryShow`  `WarfrontsPartyPose_LoadUI`
- `WeeklyRewards_LoadUI`  `WeeklyRewards_ShowUI`  `WhoFrame_GetDefaultWhoCommand`  `WillAcceptInviteRemoveQueues`  `WillCurrencyRewardOverflow`
- `WithdrawGuildBankMoney`  `WithinRange`  `WithinRangeExclusive`  `WorldLootObjectExists`  `WorldMap_DoesWorldQuestInfoPassFilters`
- `WorldMap_GetQuestTimeForTooltip`  `WorldMap_GetWorldQuestRewardType`  `WorldMap_IsWorldQuestEffectivelyTracked`  `WorldQuestCompleteAlertFrame_Coalesce`  `WorldQuestCompleteAlertFrame_GetIconForQuestID`
- `WorldQuestCompleteAlertFrame_SetUp`  `WowSurveyStatusFrame_OnSurveyDelivered`  `WowSurvey_LoadUI`  `WowTokenRedemptionFrame_EscapePressed`  `WowTokenRedemptionFrame_GetBalanceString`
- `WowTokenRedemptionFrame_ShowDialog`  `WowToken_IsWowTokenAuctionDialogShown`  `Wrap`  `WrapTextInColor`  `WrapTextInColorCode`
- `ZoneText_Clear`  `ZoneText_OnEvent`  `ZoneText_OnLoad`  `abs`  `acos`
- `addframetext`  `asin`  `assert`  `assertf`  `assertsafe`
- `atan`  `atan2`  `canaccessallvalues`  `canaccesssecrets`  `canaccesstable`
- `canaccessvalue`  `ceil`  `class`  `collectgarbage`  `cos`
- `date`  `debuglocals`  `debugprofilestart`  `debugprofilestop`  `debugstack`
- `deg`  `difftime`  `dropsecretaccess`  `dumpobject`  `enumerate_regions`
- `error`  `exp`  `fastrandom`  `floor`  `forceinsecure`
- `foreach`  `foreachi`  `format`  `frexp`  `gcinfo`
- `geterrorhandler`  `getfenv`  `getglobal`  `getmetatable`  `getn`
- `getprinthandler`  `gmatch`  `gsub`  `hasanysecretvalues`  `hooksecurefunc`
- `import`  `includes`  `instanceOf`  `ipairs`  `ipairs_reverse`
- `issecrettable`  `issecretvalue`  `issecure`  `issecurevalue`  `issecurevariable`
- `ldexp`  `loadstring`  `log`  `log10`  `mapvalues`
- `max`  `min`  `mod`  `newproxy`  `next`
- `nop`  `pairs`  `pcall`  `pcallwithenv`  `print`
- `rad`  `random`  `rawequal`  `rawget`  `rawset`
- `scrub`  `scrubsecretvalues`  `secretwrap`  `securecall`  `securecallfunction`
- `securecallmethod`  `securecopy`  `secureexecuterange`  `select`  `seterrorhandler`
- `setfenv`  `setglobal`  `setmetatable`  `setprinthandler`  `setsecurehookforbidden`
- `settablesecurity`  `sin`  `sort`  `sqrt`  `strbyte`
- `strchar`  `strcmputf8i`  `strconcat`  `strfind`  `strjoin`
- `strlen`  `strlenutf8`  `strlower`  `strmatch`  `strrep`
- `strrev`  `strsplit`  `strsplittable`  `strsub`  `strtrim`
- `strupper`  `subclassOf`  `tAppendAll`  `tCompare`  `tContains`
- `tDeleteItem`  `tFilter`  `tIndexOf`  `tInsertUnique`  `tInvert`
- `tInvertToArray`  `tUnorderedRemove`  `tan`  `time`  `tinsert`
- `tonumber`  `tostring`  `tostringall`  `tremove`  `type`
- `unpack`  `wipe`  `xpcall`

## 全局表（13916 个）

- `$HealerMarkerCheckButton`  `$HealerMarkerCheckButtonText`  `$TankMarkerCheckButton`  `$TankMarkerCheckButtonText`  `ACCOUNT_WIDE_FONT_COLOR`  `ACHIEVEMENTCOMPARISON_FRIENDSHIELDFONT1`
- `ACHIEVEMENTCOMPARISON_FRIENDSHIELDFONT2`  `ACHIEVEMENTCOMPARISON_PLAYERSHIELDFONT1`  `ACHIEVEMENTCOMPARISON_PLAYERSHIELDFONT2`  `ACHIEVEMENTUI_DEFAULTGUILDSUMMARYACHIEVEMENTS`  `ACHIEVEMENTUI_DEFAULTSUMMARYACHIEVEMENTS`  `ACHIEVEMENTUI_GUILDSUMMARYCATEGORIES`
- `ACHIEVEMENTUI_SUMMARYCATEGORIES`  `ACHIEVEMENT_BLUE_BORDER_COLOR`  `ACHIEVEMENT_COLOR`  `ACHIEVEMENT_COMPLETE_COLOR`  `ACHIEVEMENT_FUNCTIONS`  `ACHIEVEMENT_GOLD_BORDER_COLOR`
- `ACHIEVEMENT_INCOMPLETE_COLOR`  `ACHIEVEMENT_RED_BORDER_COLOR`  `ACHIEVEMENT_YELLOW_BORDER_COLOR`  `ACTIONBAR_HOTKEY_FONT_COLOR`  `ACTION_HIGHLIGHT_MARKS`  `ADVENTURES_BUFF_BLUE`
- `ADVENTURES_COMBAT_LOG_BLUE`  `ADVENTURES_COMBAT_LOG_GREY`  `ADVENTURES_COMBAT_LOG_ORANGE`  `ADVENTURES_COMBAT_LOG_YELLOW`  `ADVENTURES_HEALING_GREEN`  `ALT_POWER_BAR_PAIR_DISPLAY_INFO`
- `ALT_POWER_BAR_PLAYER_SIZES`  `ANALOGUE_TARGETING_COLOR`  `ANIMAL_FORMS`  `ARCHAEOLOGY_BROWN`  `ARCHAEOLOGY_LIGHT_BROWN`  `AREA_DESCRIPTION_FONT_COLOR`
- `AREA_NAME_FONT_COLOR`  `ARENA_NAME_FONT_COLOR`  `ARTIFACT_BAR_COLOR`  `ARTIFACT_GOLD_COLOR`  `AUCTION_HOUSE_ITEM_QUALITY_ICON_BORDER_ATLASES`  `AUTOCOMPLETE_COLOR_KEYS`
- `AUTOCOMPLETE_LIST`  `AUTOCOMPLETE_LIST_TEMPLATES`  `AZERITE_ESSENCE_COLOR`  `AZERITE_SUBTEXT_COLOR`  `AccessibilityFontPreviewMixin`  `AccessibilityOverrides`
- `AccessibilitySettingsPreviewMixin`  `AccumulatorMixin`  `AceAddon30Frame`  `AceComm30Frame`  `AceConfigDialogScrollFrame1ScrollBar`  `AceConfigDialogScrollFrame1ScrollBarScrollDownButton`
- `AceConfigDialogScrollFrame1ScrollBarScrollUpButton`  `AceConfigDialogScrollFrame1ScrollBarThumbTexture`  `AceConfigDialogTooltip`  `AceConfigDialogTooltipStatusBar`  `AceConfigDialogTooltipStatusBarTexture`  `AceConfigDialogTooltipTextLeft1`
- `AceConfigDialogTooltipTextLeft2`  `AceConfigDialogTooltipTextRight1`  `AceConfigDialogTooltipTextRight2`  `AceConfigDialogTooltipTexture1`  `AceConfigDialogTooltipTexture10`  `AceConfigDialogTooltipTexture11`
- `AceConfigDialogTooltipTexture12`  `AceConfigDialogTooltipTexture13`  `AceConfigDialogTooltipTexture14`  `AceConfigDialogTooltipTexture15`  `AceConfigDialogTooltipTexture16`  `AceConfigDialogTooltipTexture17`
- `AceConfigDialogTooltipTexture18`  `AceConfigDialogTooltipTexture19`  `AceConfigDialogTooltipTexture2`  `AceConfigDialogTooltipTexture20`  `AceConfigDialogTooltipTexture21`  `AceConfigDialogTooltipTexture22`
- `AceConfigDialogTooltipTexture23`  `AceConfigDialogTooltipTexture24`  `AceConfigDialogTooltipTexture25`  `AceConfigDialogTooltipTexture26`  `AceConfigDialogTooltipTexture27`  `AceConfigDialogTooltipTexture28`
- `AceConfigDialogTooltipTexture29`  `AceConfigDialogTooltipTexture3`  `AceConfigDialogTooltipTexture30`  `AceConfigDialogTooltipTexture4`  `AceConfigDialogTooltipTexture5`  `AceConfigDialogTooltipTexture6`
- `AceConfigDialogTooltipTexture7`  `AceConfigDialogTooltipTexture8`  `AceConfigDialogTooltipTexture9`  `AceEvent30Frame`  `AceGUI30Button1`  `AceGUI30Button1Text`
- `AceGUI30LabelFont1`  `AceGUI30LabelFont2`  `AceGUI30LabelFont3`  `AceGUI30LabelFont4`  `AceGUI30LabelFont5`  `AceGUI30LabelFont6`
- `AceGUI30LabelFont7`  `AceGUI30LabelFont8`  `AceGUITooltip`  `AceGUITooltipStatusBar`  `AceGUITooltipStatusBarTexture`  `AceGUITooltipTextLeft1`
- `AceGUITooltipTextLeft2`  `AceGUITooltipTextRight1`  `AceGUITooltipTextRight2`  `AceGUITooltipTexture1`  `AceGUITooltipTexture10`  `AceGUITooltipTexture11`
- `AceGUITooltipTexture12`  `AceGUITooltipTexture13`  `AceGUITooltipTexture14`  `AceGUITooltipTexture15`  `AceGUITooltipTexture16`  `AceGUITooltipTexture17`
- `AceGUITooltipTexture18`  `AceGUITooltipTexture19`  `AceGUITooltipTexture2`  `AceGUITooltipTexture20`  `AceGUITooltipTexture21`  `AceGUITooltipTexture22`
- `AceGUITooltipTexture23`  `AceGUITooltipTexture24`  `AceGUITooltipTexture25`  `AceGUITooltipTexture26`  `AceGUITooltipTexture27`  `AceGUITooltipTexture28`
- `AceGUITooltipTexture29`  `AceGUITooltipTexture3`  `AceGUITooltipTexture30`  `AceGUITooltipTexture4`  `AceGUITooltipTexture5`  `AceGUITooltipTexture6`
- `AceGUITooltipTexture7`  `AceGUITooltipTexture8`  `AceGUITooltipTexture9`  `AchievementAlertSystem`  `AchievementButtonCheckMixin`  `AchievementCategoryTemplateButtonMixin`
- `AchievementCategoryTemplateMixin`  `AchievementComparisonTemplateMixin`  `AchievementCriteriaFont`  `AchievementDateFont`  `AchievementDescriptionFont`  `AchievementDisplayMixin`
- `AchievementDisplayOverviewBulletMixin`  `AchievementFont_Small`  `AchievementFrame`  `AchievementFrameAchievements`  `AchievementFrameAchievementsFeatOfStrengthText`  `AchievementFrameAchievementsObjectives`
- `AchievementFrameCategories`  `AchievementFrameCategoriesBG`  `AchievementFrameClearButton`  `AchievementFrameCloseButton`  `AchievementFrameComparison`  `AchievementFrameComparisonBackground`
- `AchievementFrameComparisonHeader`  `AchievementFrameComparisonHeaderBG`  `AchievementFrameComparisonHeaderName`  `AchievementFrameComparisonHeaderPortrait`  `AchievementFrameComparisonHeaderPortraitBg`  `AchievementFrameFilterStrings`
- `AchievementFrameFilters`  `AchievementFrameGuildEmblemLeft`  `AchievementFrameGuildEmblemRight`  `AchievementFrameMetalBorderBottom`  `AchievementFrameMetalBorderBottomLeft`  `AchievementFrameMetalBorderBottomRight`
- `AchievementFrameMetalBorderLeft`  `AchievementFrameMetalBorderRight`  `AchievementFrameMetalBorderTop`  `AchievementFrameMetalBorderTopLeft`  `AchievementFrameMetalBorderTopRight`  `AchievementFrameSearchIcon`
- `AchievementFrameStats`  `AchievementFrameStatsBG`  `AchievementFrameSummary`  `AchievementFrameSummaryAchievements`  `AchievementFrameSummaryAchievementsEmptyText`  `AchievementFrameSummaryAchievementsHeader`
- `AchievementFrameSummaryAchievementsHeaderHeader`  `AchievementFrameSummaryAchievementsHeaderTitle`  `AchievementFrameSummaryCategories`  `AchievementFrameSummaryCategoriesCategory1`  `AchievementFrameSummaryCategoriesCategory10`  `AchievementFrameSummaryCategoriesCategory10Bar`
- `AchievementFrameSummaryCategoriesCategory10Button`  `AchievementFrameSummaryCategoriesCategory10ButtonHighlight`  `AchievementFrameSummaryCategoriesCategory10ButtonHighlightLeft`  `AchievementFrameSummaryCategoriesCategory10ButtonHighlightMiddle`  `AchievementFrameSummaryCategoriesCategory10ButtonHighlightRight`  `AchievementFrameSummaryCategoriesCategory10FillBar`
- `AchievementFrameSummaryCategoriesCategory10Left`  `AchievementFrameSummaryCategoriesCategory10Middle`  `AchievementFrameSummaryCategoriesCategory10Right`  `AchievementFrameSummaryCategoriesCategory10Text`  `AchievementFrameSummaryCategoriesCategory11`  `AchievementFrameSummaryCategoriesCategory11Bar`
- `AchievementFrameSummaryCategoriesCategory11Button`  `AchievementFrameSummaryCategoriesCategory11ButtonHighlight`  `AchievementFrameSummaryCategoriesCategory11ButtonHighlightLeft`  `AchievementFrameSummaryCategoriesCategory11ButtonHighlightMiddle`  `AchievementFrameSummaryCategoriesCategory11ButtonHighlightRight`  `AchievementFrameSummaryCategoriesCategory11FillBar`
- `AchievementFrameSummaryCategoriesCategory11Left`  `AchievementFrameSummaryCategoriesCategory11Middle`  `AchievementFrameSummaryCategoriesCategory11Right`  `AchievementFrameSummaryCategoriesCategory11Text`  `AchievementFrameSummaryCategoriesCategory12`  `AchievementFrameSummaryCategoriesCategory12Bar`
- `AchievementFrameSummaryCategoriesCategory12Button`  `AchievementFrameSummaryCategoriesCategory12ButtonHighlight`  `AchievementFrameSummaryCategoriesCategory12ButtonHighlightLeft`  `AchievementFrameSummaryCategoriesCategory12ButtonHighlightMiddle`  `AchievementFrameSummaryCategoriesCategory12ButtonHighlightRight`  `AchievementFrameSummaryCategoriesCategory12FillBar`
- `AchievementFrameSummaryCategoriesCategory12Left`  `AchievementFrameSummaryCategoriesCategory12Middle`  `AchievementFrameSummaryCategoriesCategory12Right`  `AchievementFrameSummaryCategoriesCategory12Text`  `AchievementFrameSummaryCategoriesCategory1Bar`  `AchievementFrameSummaryCategoriesCategory1Button`
- `AchievementFrameSummaryCategoriesCategory1ButtonHighlight`  `AchievementFrameSummaryCategoriesCategory1ButtonHighlightLeft`  `AchievementFrameSummaryCategoriesCategory1ButtonHighlightMiddle`  `AchievementFrameSummaryCategoriesCategory1ButtonHighlightRight`  `AchievementFrameSummaryCategoriesCategory1FillBar`  `AchievementFrameSummaryCategoriesCategory1Left`
- `AchievementFrameSummaryCategoriesCategory1Middle`  `AchievementFrameSummaryCategoriesCategory1Right`  `AchievementFrameSummaryCategoriesCategory1Text`  `AchievementFrameSummaryCategoriesCategory2`  `AchievementFrameSummaryCategoriesCategory2Bar`  `AchievementFrameSummaryCategoriesCategory2Button`
- `AchievementFrameSummaryCategoriesCategory2ButtonHighlight`  `AchievementFrameSummaryCategoriesCategory2ButtonHighlightLeft`  `AchievementFrameSummaryCategoriesCategory2ButtonHighlightMiddle`  `AchievementFrameSummaryCategoriesCategory2ButtonHighlightRight`  `AchievementFrameSummaryCategoriesCategory2FillBar`  `AchievementFrameSummaryCategoriesCategory2Left`
- `AchievementFrameSummaryCategoriesCategory2Middle`  `AchievementFrameSummaryCategoriesCategory2Right`  `AchievementFrameSummaryCategoriesCategory2Text`  `AchievementFrameSummaryCategoriesCategory3`  `AchievementFrameSummaryCategoriesCategory3Bar`  `AchievementFrameSummaryCategoriesCategory3Button`
- `AchievementFrameSummaryCategoriesCategory3ButtonHighlight`  `AchievementFrameSummaryCategoriesCategory3ButtonHighlightLeft`  `AchievementFrameSummaryCategoriesCategory3ButtonHighlightMiddle`  `AchievementFrameSummaryCategoriesCategory3ButtonHighlightRight`  `AchievementFrameSummaryCategoriesCategory3FillBar`  `AchievementFrameSummaryCategoriesCategory3Left`
- `AchievementFrameSummaryCategoriesCategory3Middle`  `AchievementFrameSummaryCategoriesCategory3Right`  `AchievementFrameSummaryCategoriesCategory3Text`  `AchievementFrameSummaryCategoriesCategory4`  `AchievementFrameSummaryCategoriesCategory4Bar`  `AchievementFrameSummaryCategoriesCategory4Button`
- `AchievementFrameSummaryCategoriesCategory4ButtonHighlight`  `AchievementFrameSummaryCategoriesCategory4ButtonHighlightLeft`  `AchievementFrameSummaryCategoriesCategory4ButtonHighlightMiddle`  `AchievementFrameSummaryCategoriesCategory4ButtonHighlightRight`  `AchievementFrameSummaryCategoriesCategory4FillBar`  `AchievementFrameSummaryCategoriesCategory4Left`
- `AchievementFrameSummaryCategoriesCategory4Middle`  `AchievementFrameSummaryCategoriesCategory4Right`  `AchievementFrameSummaryCategoriesCategory4Text`  `AchievementFrameSummaryCategoriesCategory5`  `AchievementFrameSummaryCategoriesCategory5Bar`  `AchievementFrameSummaryCategoriesCategory5Button`
- `AchievementFrameSummaryCategoriesCategory5ButtonHighlight`  `AchievementFrameSummaryCategoriesCategory5ButtonHighlightLeft`  `AchievementFrameSummaryCategoriesCategory5ButtonHighlightMiddle`  `AchievementFrameSummaryCategoriesCategory5ButtonHighlightRight`  `AchievementFrameSummaryCategoriesCategory5FillBar`  `AchievementFrameSummaryCategoriesCategory5Left`
- `AchievementFrameSummaryCategoriesCategory5Middle`  `AchievementFrameSummaryCategoriesCategory5Right`  `AchievementFrameSummaryCategoriesCategory5Text`  `AchievementFrameSummaryCategoriesCategory6`  `AchievementFrameSummaryCategoriesCategory6Bar`  `AchievementFrameSummaryCategoriesCategory6Button`
- `AchievementFrameSummaryCategoriesCategory6ButtonHighlight`  `AchievementFrameSummaryCategoriesCategory6ButtonHighlightLeft`  `AchievementFrameSummaryCategoriesCategory6ButtonHighlightMiddle`  `AchievementFrameSummaryCategoriesCategory6ButtonHighlightRight`  `AchievementFrameSummaryCategoriesCategory6FillBar`  `AchievementFrameSummaryCategoriesCategory6Left`
- `AchievementFrameSummaryCategoriesCategory6Middle`  `AchievementFrameSummaryCategoriesCategory6Right`  `AchievementFrameSummaryCategoriesCategory6Text`  `AchievementFrameSummaryCategoriesCategory7`  `AchievementFrameSummaryCategoriesCategory7Bar`  `AchievementFrameSummaryCategoriesCategory7Button`
- `AchievementFrameSummaryCategoriesCategory7ButtonHighlight`  `AchievementFrameSummaryCategoriesCategory7ButtonHighlightLeft`  `AchievementFrameSummaryCategoriesCategory7ButtonHighlightMiddle`  `AchievementFrameSummaryCategoriesCategory7ButtonHighlightRight`  `AchievementFrameSummaryCategoriesCategory7FillBar`  `AchievementFrameSummaryCategoriesCategory7Left`
- `AchievementFrameSummaryCategoriesCategory7Middle`  `AchievementFrameSummaryCategoriesCategory7Right`  `AchievementFrameSummaryCategoriesCategory7Text`  `AchievementFrameSummaryCategoriesCategory8`  `AchievementFrameSummaryCategoriesCategory8Bar`  `AchievementFrameSummaryCategoriesCategory8Button`
- `AchievementFrameSummaryCategoriesCategory8ButtonHighlight`  `AchievementFrameSummaryCategoriesCategory8ButtonHighlightLeft`  `AchievementFrameSummaryCategoriesCategory8ButtonHighlightMiddle`  `AchievementFrameSummaryCategoriesCategory8ButtonHighlightRight`  `AchievementFrameSummaryCategoriesCategory8FillBar`  `AchievementFrameSummaryCategoriesCategory8Left`
- `AchievementFrameSummaryCategoriesCategory8Middle`  `AchievementFrameSummaryCategoriesCategory8Right`  `AchievementFrameSummaryCategoriesCategory8Text`  `AchievementFrameSummaryCategoriesCategory9`  `AchievementFrameSummaryCategoriesCategory9Bar`  `AchievementFrameSummaryCategoriesCategory9Button`
- `AchievementFrameSummaryCategoriesCategory9ButtonHighlight`  `AchievementFrameSummaryCategoriesCategory9ButtonHighlightLeft`  `AchievementFrameSummaryCategoriesCategory9ButtonHighlightMiddle`  `AchievementFrameSummaryCategoriesCategory9ButtonHighlightRight`  `AchievementFrameSummaryCategoriesCategory9FillBar`  `AchievementFrameSummaryCategoriesCategory9Left`
- `AchievementFrameSummaryCategoriesCategory9Middle`  `AchievementFrameSummaryCategoriesCategory9Right`  `AchievementFrameSummaryCategoriesCategory9Text`  `AchievementFrameSummaryCategoriesHeader`  `AchievementFrameSummaryCategoriesHeaderTexture`  `AchievementFrameSummaryCategoriesHeaderTitle`
- `AchievementFrameSummaryCategoriesStatusBar`  `AchievementFrameSummaryCategoriesStatusBarBar`  `AchievementFrameSummaryCategoriesStatusBarFillBar`  `AchievementFrameSummaryCategoriesStatusBarLeft`  `AchievementFrameSummaryCategoriesStatusBarMiddle`  `AchievementFrameSummaryCategoriesStatusBarRight`
- `AchievementFrameSummaryCategoriesStatusBarText`  `AchievementFrameSummaryCategoriesStatusBarTitle`  `AchievementFrameTab1`  `AchievementFrameTab1Text`  `AchievementFrameTab2`  `AchievementFrameTab2Text`
- `AchievementFrameTab3`  `AchievementFrameTab3Text`  `AchievementFrameText`  `AchievementFrameWaterMark`  `AchievementFrameWoodBorderBottomLeft`  `AchievementFrameWoodBorderBottomRight`
- `AchievementFrameWoodBorderTopLeft`  `AchievementFrameWoodBorderTopRight`  `AchievementFullSearchResultsButtonMixin`  `AchievementMetaCriteriaMixin`  `AchievementMicroButton`  `AchievementMicroButtonMixin`
- `AchievementObjectiveTracker`  `AchievementObjectiveTrackerMixin`  `AchievementPointsFont`  `AchievementPointsFontSmall`  `AchievementStatTemplateMixin`  `AchievementTemplateMixin`
- `AchievementUtil`  `AchievementsObjectivesMixin`  `AchivementComparisonStatMixin`  `ActionBarActionButtonDerivedMixin`  `ActionBarActionButtonMixin`  `ActionBarActionEventsFrame`
- `ActionBarActionEventsFrameMixin`  `ActionBarButtonAssistedCombatRotationFrameMixin`  `ActionBarButtonEventsDerivedFrameMixin`  `ActionBarButtonEventsFrame`  `ActionBarButtonEventsFrameMixin`  `ActionBarButtonMixin`
- `ActionBarButtonRangeCheckFrame`  `ActionBarButtonRangeCheckFrameMixin`  `ActionBarButtonUpdateFrame`  `ActionBarButtonUpdateFrameMixin`  `ActionBarButtonUsableWatcherFrame`  `ActionBarButtonUsableWatcherFrameMixin`
- `ActionBarController`  `ActionBarMixin`  `ActionBarOverlayGlowAnimInMixin`  `ActionBarsOverrides`  `ActionButton1`  `ActionButton10`
- `ActionButton10Border`  `ActionButton10Cooldown`  `ActionButton10Count`  `ActionButton10Flash`  `ActionButton10HotKey`  `ActionButton10Icon`
- `ActionButton10Name`  `ActionButton10NormalTexture`  `ActionButton11`  `ActionButton11Border`  `ActionButton11Cooldown`  `ActionButton11Count`
- `ActionButton11Flash`  `ActionButton11HotKey`  `ActionButton11Icon`  `ActionButton11Name`  `ActionButton11NormalTexture`  `ActionButton12`
- `ActionButton12Border`  `ActionButton12Cooldown`  `ActionButton12Count`  `ActionButton12Flash`  `ActionButton12HotKey`  `ActionButton12Icon`
- `ActionButton12Name`  `ActionButton12NormalTexture`  `ActionButton1Border`  `ActionButton1Cooldown`  `ActionButton1Count`  `ActionButton1Flash`
- `ActionButton1HotKey`  `ActionButton1Icon`  `ActionButton1Name`  `ActionButton1NormalTexture`  `ActionButton2`  `ActionButton2Border`
- `ActionButton2Cooldown`  `ActionButton2Count`  `ActionButton2Flash`  `ActionButton2HotKey`  `ActionButton2Icon`  `ActionButton2Name`
- `ActionButton2NormalTexture`  `ActionButton3`  `ActionButton3Border`  `ActionButton3Cooldown`  `ActionButton3Count`  `ActionButton3Flash`
- `ActionButton3HotKey`  `ActionButton3Icon`  `ActionButton3Name`  `ActionButton3NormalTexture`  `ActionButton4`  `ActionButton4Border`
- `ActionButton4Cooldown`  `ActionButton4Count`  `ActionButton4Flash`  `ActionButton4HotKey`  `ActionButton4Icon`  `ActionButton4Name`
- `ActionButton4NormalTexture`  `ActionButton5`  `ActionButton5Border`  `ActionButton5Cooldown`  `ActionButton5Count`  `ActionButton5Flash`
- `ActionButton5HotKey`  `ActionButton5Icon`  `ActionButton5Name`  `ActionButton5NormalTexture`  `ActionButton6`  `ActionButton6Border`
- `ActionButton6Cooldown`  `ActionButton6Count`  `ActionButton6Flash`  `ActionButton6HotKey`  `ActionButton6Icon`  `ActionButton6Name`
- `ActionButton6NormalTexture`  `ActionButton7`  `ActionButton7Border`  `ActionButton7Cooldown`  `ActionButton7Count`  `ActionButton7Flash`
- `ActionButton7HotKey`  `ActionButton7Icon`  `ActionButton7Name`  `ActionButton7NormalTexture`  `ActionButton8`  `ActionButton8Border`
- `ActionButton8Cooldown`  `ActionButton8Count`  `ActionButton8Flash`  `ActionButton8HotKey`  `ActionButton8Icon`  `ActionButton8Name`
- `ActionButton8NormalTexture`  `ActionButton9`  `ActionButton9Border`  `ActionButton9Cooldown`  `ActionButton9Count`  `ActionButton9Flash`
- `ActionButton9HotKey`  `ActionButton9Icon`  `ActionButton9Name`  `ActionButton9NormalTexture`  `ActionButtonBindingHighlightCallbackRegistry`  `ActionButtonCastingAnimFrameMixin`
- `ActionButtonCastingAnimationFillMixin`  `ActionButtonCastingFinishAnimMixin`  `ActionButtonCooldownFlashAnimMixin`  `ActionButtonCooldownFlashMixin`  `ActionButtonInterruptAnimInMixin`  `ActionButtonInterruptFrameMixin`
- `ActionButtonSpellAlertManager`  `ActionButtonSpellAlertMixin`  `ActionButtonTargetReticleFrameMixin`  `ActionButtonTextOverlayContainerMixin`  `ActionButtonUtil`  `ActionStatus`
- `ActionStatusMixin`  `ActivitiesCategoryData`  `AddFriendCloseButtonMixin`  `AddFriendEntryFrame`  `AddFriendEntryFrameAcceptButton`  `AddFriendEntryFrameAcceptButtonText`
- `AddFriendEntryFrameCancelButton`  `AddFriendEntryFrameCancelButtonText`  `AddFriendEntryFrameInfoButton`  `AddFriendEntryFrameInfoButtonMixin`  `AddFriendEntryFrameInfoButtonTexture`  `AddFriendFrame`
- `AddFriendFrameMixin`  `AddFriendIconHolderMixin`  `AddFriendInfoFrame`  `AddFriendInfoFrameText`  `AddFriendNameEditBox`  `AddFriendNameEditBoxFill`
- `AddFriendNameEditBoxLeft`  `AddFriendNameEditBoxMiddle`  `AddFriendNameEditBoxRight`  `AddOnPerformance`  `AddOnSettingMixin`  `AddOnUtil`
- `AddonCategoryCollapseExpandMixin`  `AddonCompartmentFrame`  `AddonCompartmentMixin`  `AddonDialogBackground`  `AddonDialogButton1`  `AddonDialogButton1Text`
- `AddonDialogButton2`  `AddonDialogButton2Text`  `AddonDialogMixin`  `AddonDialogText`  `AddonList`  `AddonListBg`
- `AddonListCategoryMixin`  `AddonListClearButton`  `AddonListCloseButton`  `AddonListEntryMixin`  `AddonListInset`  `AddonListMixin`
- `AddonListNodeMixin`  `AddonListPortrait`  `AddonListSearchIcon`  `AddonListTitleText`  `AddonTooltip`  `AdventureGuideUtil`
- `AdventureObjectiveTracker`  `AdventureObjectiveTrackerMixin`  `AdventuresLevelPortraitMixin`  `AlertContainerMixin`  `AlertFrame`  `AlertFrameAutoAnchoredMixin`
- `AlertFrameExternallyAnchoredMixin`  `AlertFrameMixin`  `AlertFrameQueueMixin`  `AlertFrameSystemsRegistrar`  `AlphaHighlightButtonMixin`  `AlternatePowerBar`
- `AlternatePowerBarBaseMixin`  `AlternatePowerBarMixin`  `AlternatePowerBarText`  `AnchorMixin`  `AnchorUtil`  `AnimTransitionMixin`
- `AnimTransitionMixinTransitionType`  `AnimateCallout`  `AnimateMouse`  `AnimateWhileShownMixin`  `AnimatedHealthLossMixin`  `AnimatedNumericFontStringMixin`
- `AnimatedShineMixin`  `AnimatedStatusBarMixin`  `ArachnophobiaMixin`  `ArcheologyDigsiteProgressBar`  `ArcheologyDigsiteProgressBarAnimOutAndTriggerToastMixin`  `ArcheologyDigsiteProgressBarAnimOutMixin`
- `ArcheologyDigsiteProgressBarFlashAnimInMixin`  `ArcheologyDigsiteProgressBarMixin`  `ArcheologyDigsiteProgressFillBarMixin`  `AreaLabelDataProviderMixin`  `AreaLabelFrameMixin`  `AreaPOIDataProviderMixin`
- `AreaPOIEventDataProviderMixin`  `AreaPOIEventPinMixin`  `AreaPOIPinMixin`  `AreaPoiUtil`  `ArenaEnemyFramesContainer`  `ArenaEnemyFramesContainerMixin`
- `ArenaEnemyMatchFrame1`  `ArenaEnemyMatchFrame1Background`  `ArenaEnemyMatchFrame1CastingBar`  `ArenaEnemyMatchFrame1ClassPortrait`  `ArenaEnemyMatchFrame1Cooldown`  `ArenaEnemyMatchFrame1Disconnect`
- `ArenaEnemyMatchFrame1HealAbsorbBar`  `ArenaEnemyMatchFrame1HealthBar`  `ArenaEnemyMatchFrame1HealthBarText`  `ArenaEnemyMatchFrame1HealthBarTextLeft`  `ArenaEnemyMatchFrame1HealthBarTextRight`  `ArenaEnemyMatchFrame1ManaBar`
- `ArenaEnemyMatchFrame1ManaBarText`  `ArenaEnemyMatchFrame1ManaBarTextLeft`  `ArenaEnemyMatchFrame1ManaBarTextRight`  `ArenaEnemyMatchFrame1MyHealPredictionBar`  `ArenaEnemyMatchFrame1Name`  `ArenaEnemyMatchFrame1OtherHealPredictionBar`
- `ArenaEnemyMatchFrame1OverAbsorbGlow`  `ArenaEnemyMatchFrame1OverHealAbsorbGlow`  `ArenaEnemyMatchFrame1PVPIcon`  `ArenaEnemyMatchFrame1PetFrame`  `ArenaEnemyMatchFrame1PetFrameFlash`  `ArenaEnemyMatchFrame1PetFrameHealthBar`
- `ArenaEnemyMatchFrame1PetFrameManaBar`  `ArenaEnemyMatchFrame1PetFrameName`  `ArenaEnemyMatchFrame1PetFramePortrait`  `ArenaEnemyMatchFrame1PetFrameTexture`  `ArenaEnemyMatchFrame1SpecBorder`  `ArenaEnemyMatchFrame1SpecPortrait`
- `ArenaEnemyMatchFrame1Status`  `ArenaEnemyMatchFrame1Texture`  `ArenaEnemyMatchFrame1TotalAbsorbBar`  `ArenaEnemyMatchFrame2`  `ArenaEnemyMatchFrame2Background`  `ArenaEnemyMatchFrame2CastingBar`
- `ArenaEnemyMatchFrame2ClassPortrait`  `ArenaEnemyMatchFrame2Cooldown`  `ArenaEnemyMatchFrame2Disconnect`  `ArenaEnemyMatchFrame2HealAbsorbBar`  `ArenaEnemyMatchFrame2HealthBar`  `ArenaEnemyMatchFrame2HealthBarText`
- `ArenaEnemyMatchFrame2HealthBarTextLeft`  `ArenaEnemyMatchFrame2HealthBarTextRight`  `ArenaEnemyMatchFrame2ManaBar`  `ArenaEnemyMatchFrame2ManaBarText`  `ArenaEnemyMatchFrame2ManaBarTextLeft`  `ArenaEnemyMatchFrame2ManaBarTextRight`
- `ArenaEnemyMatchFrame2MyHealPredictionBar`  `ArenaEnemyMatchFrame2Name`  `ArenaEnemyMatchFrame2OtherHealPredictionBar`  `ArenaEnemyMatchFrame2OverAbsorbGlow`  `ArenaEnemyMatchFrame2OverHealAbsorbGlow`  `ArenaEnemyMatchFrame2PVPIcon`
- `ArenaEnemyMatchFrame2PetFrame`  `ArenaEnemyMatchFrame2PetFrameFlash`  `ArenaEnemyMatchFrame2PetFrameHealthBar`  `ArenaEnemyMatchFrame2PetFrameManaBar`  `ArenaEnemyMatchFrame2PetFrameName`  `ArenaEnemyMatchFrame2PetFramePortrait`
- `ArenaEnemyMatchFrame2PetFrameTexture`  `ArenaEnemyMatchFrame2SpecBorder`  `ArenaEnemyMatchFrame2SpecPortrait`  `ArenaEnemyMatchFrame2Status`  `ArenaEnemyMatchFrame2Texture`  `ArenaEnemyMatchFrame2TotalAbsorbBar`
- `ArenaEnemyMatchFrame3`  `ArenaEnemyMatchFrame3Background`  `ArenaEnemyMatchFrame3CastingBar`  `ArenaEnemyMatchFrame3ClassPortrait`  `ArenaEnemyMatchFrame3Cooldown`  `ArenaEnemyMatchFrame3Disconnect`
- `ArenaEnemyMatchFrame3HealAbsorbBar`  `ArenaEnemyMatchFrame3HealthBar`  `ArenaEnemyMatchFrame3HealthBarText`  `ArenaEnemyMatchFrame3HealthBarTextLeft`  `ArenaEnemyMatchFrame3HealthBarTextRight`  `ArenaEnemyMatchFrame3ManaBar`
- `ArenaEnemyMatchFrame3ManaBarText`  `ArenaEnemyMatchFrame3ManaBarTextLeft`  `ArenaEnemyMatchFrame3ManaBarTextRight`  `ArenaEnemyMatchFrame3MyHealPredictionBar`  `ArenaEnemyMatchFrame3Name`  `ArenaEnemyMatchFrame3OtherHealPredictionBar`
- `ArenaEnemyMatchFrame3OverAbsorbGlow`  `ArenaEnemyMatchFrame3OverHealAbsorbGlow`  `ArenaEnemyMatchFrame3PVPIcon`  `ArenaEnemyMatchFrame3PetFrame`  `ArenaEnemyMatchFrame3PetFrameFlash`  `ArenaEnemyMatchFrame3PetFrameHealthBar`
- `ArenaEnemyMatchFrame3PetFrameManaBar`  `ArenaEnemyMatchFrame3PetFrameName`  `ArenaEnemyMatchFrame3PetFramePortrait`  `ArenaEnemyMatchFrame3PetFrameTexture`  `ArenaEnemyMatchFrame3SpecBorder`  `ArenaEnemyMatchFrame3SpecPortrait`
- `ArenaEnemyMatchFrame3Status`  `ArenaEnemyMatchFrame3Texture`  `ArenaEnemyMatchFrame3TotalAbsorbBar`  `ArenaEnemyMatchFrame4`  `ArenaEnemyMatchFrame4Background`  `ArenaEnemyMatchFrame4CastingBar`
- `ArenaEnemyMatchFrame4ClassPortrait`  `ArenaEnemyMatchFrame4Cooldown`  `ArenaEnemyMatchFrame4Disconnect`  `ArenaEnemyMatchFrame4HealAbsorbBar`  `ArenaEnemyMatchFrame4HealthBar`  `ArenaEnemyMatchFrame4HealthBarText`
- `ArenaEnemyMatchFrame4HealthBarTextLeft`  `ArenaEnemyMatchFrame4HealthBarTextRight`  `ArenaEnemyMatchFrame4ManaBar`  `ArenaEnemyMatchFrame4ManaBarText`  `ArenaEnemyMatchFrame4ManaBarTextLeft`  `ArenaEnemyMatchFrame4ManaBarTextRight`
- `ArenaEnemyMatchFrame4MyHealPredictionBar`  `ArenaEnemyMatchFrame4Name`  `ArenaEnemyMatchFrame4OtherHealPredictionBar`  `ArenaEnemyMatchFrame4OverAbsorbGlow`  `ArenaEnemyMatchFrame4OverHealAbsorbGlow`  `ArenaEnemyMatchFrame4PVPIcon`
- `ArenaEnemyMatchFrame4PetFrame`  `ArenaEnemyMatchFrame4PetFrameFlash`  `ArenaEnemyMatchFrame4PetFrameHealthBar`  `ArenaEnemyMatchFrame4PetFrameManaBar`  `ArenaEnemyMatchFrame4PetFrameName`  `ArenaEnemyMatchFrame4PetFramePortrait`
- `ArenaEnemyMatchFrame4PetFrameTexture`  `ArenaEnemyMatchFrame4SpecBorder`  `ArenaEnemyMatchFrame4SpecPortrait`  `ArenaEnemyMatchFrame4Status`  `ArenaEnemyMatchFrame4Texture`  `ArenaEnemyMatchFrame4TotalAbsorbBar`
- `ArenaEnemyMatchFrame5`  `ArenaEnemyMatchFrame5Background`  `ArenaEnemyMatchFrame5CastingBar`  `ArenaEnemyMatchFrame5ClassPortrait`  `ArenaEnemyMatchFrame5Cooldown`  `ArenaEnemyMatchFrame5Disconnect`
- `ArenaEnemyMatchFrame5HealAbsorbBar`  `ArenaEnemyMatchFrame5HealthBar`  `ArenaEnemyMatchFrame5HealthBarText`  `ArenaEnemyMatchFrame5HealthBarTextLeft`  `ArenaEnemyMatchFrame5HealthBarTextRight`  `ArenaEnemyMatchFrame5ManaBar`
- `ArenaEnemyMatchFrame5ManaBarText`  `ArenaEnemyMatchFrame5ManaBarTextLeft`  `ArenaEnemyMatchFrame5ManaBarTextRight`  `ArenaEnemyMatchFrame5MyHealPredictionBar`  `ArenaEnemyMatchFrame5Name`  `ArenaEnemyMatchFrame5OtherHealPredictionBar`
- `ArenaEnemyMatchFrame5OverAbsorbGlow`  `ArenaEnemyMatchFrame5OverHealAbsorbGlow`  `ArenaEnemyMatchFrame5PVPIcon`  `ArenaEnemyMatchFrame5PetFrame`  `ArenaEnemyMatchFrame5PetFrameFlash`  `ArenaEnemyMatchFrame5PetFrameHealthBar`
- `ArenaEnemyMatchFrame5PetFrameManaBar`  `ArenaEnemyMatchFrame5PetFrameName`  `ArenaEnemyMatchFrame5PetFramePortrait`  `ArenaEnemyMatchFrame5PetFrameTexture`  `ArenaEnemyMatchFrame5SpecBorder`  `ArenaEnemyMatchFrame5SpecPortrait`
- `ArenaEnemyMatchFrame5Status`  `ArenaEnemyMatchFrame5Texture`  `ArenaEnemyMatchFrame5TotalAbsorbBar`  `ArenaEnemyMatchFrameMixin`  `ArenaEnemyMatchFramesContainer`  `ArenaEnemyMatchFramesContainerMixin`
- `ArenaEnemyPetFrameMixin`  `ArenaEnemyPrepFrame1`  `ArenaEnemyPrepFrame1Background`  `ArenaEnemyPrepFrame1CastingBar`  `ArenaEnemyPrepFrame1ClassPortrait`  `ArenaEnemyPrepFrame1Disconnect`
- `ArenaEnemyPrepFrame1HealthBar`  `ArenaEnemyPrepFrame1HealthBarText`  `ArenaEnemyPrepFrame1HealthBarTextLeft`  `ArenaEnemyPrepFrame1HealthBarTextRight`  `ArenaEnemyPrepFrame1ManaBar`  `ArenaEnemyPrepFrame1ManaBarText`
- `ArenaEnemyPrepFrame1ManaBarTextLeft`  `ArenaEnemyPrepFrame1ManaBarTextRight`  `ArenaEnemyPrepFrame1Name`  `ArenaEnemyPrepFrame1PVPIcon`  `ArenaEnemyPrepFrame1SpecBorder`  `ArenaEnemyPrepFrame1SpecPortrait`
- `ArenaEnemyPrepFrame1Status`  `ArenaEnemyPrepFrame1Texture`  `ArenaEnemyPrepFrame2`  `ArenaEnemyPrepFrame2Background`  `ArenaEnemyPrepFrame2CastingBar`  `ArenaEnemyPrepFrame2ClassPortrait`
- `ArenaEnemyPrepFrame2Disconnect`  `ArenaEnemyPrepFrame2HealthBar`  `ArenaEnemyPrepFrame2HealthBarText`  `ArenaEnemyPrepFrame2HealthBarTextLeft`  `ArenaEnemyPrepFrame2HealthBarTextRight`  `ArenaEnemyPrepFrame2ManaBar`
- `ArenaEnemyPrepFrame2ManaBarText`  `ArenaEnemyPrepFrame2ManaBarTextLeft`  `ArenaEnemyPrepFrame2ManaBarTextRight`  `ArenaEnemyPrepFrame2Name`  `ArenaEnemyPrepFrame2PVPIcon`  `ArenaEnemyPrepFrame2SpecBorder`
- `ArenaEnemyPrepFrame2SpecPortrait`  `ArenaEnemyPrepFrame2Status`  `ArenaEnemyPrepFrame2Texture`  `ArenaEnemyPrepFrame3`  `ArenaEnemyPrepFrame3Background`  `ArenaEnemyPrepFrame3CastingBar`
- `ArenaEnemyPrepFrame3ClassPortrait`  `ArenaEnemyPrepFrame3Disconnect`  `ArenaEnemyPrepFrame3HealthBar`  `ArenaEnemyPrepFrame3HealthBarText`  `ArenaEnemyPrepFrame3HealthBarTextLeft`  `ArenaEnemyPrepFrame3HealthBarTextRight`
- `ArenaEnemyPrepFrame3ManaBar`  `ArenaEnemyPrepFrame3ManaBarText`  `ArenaEnemyPrepFrame3ManaBarTextLeft`  `ArenaEnemyPrepFrame3ManaBarTextRight`  `ArenaEnemyPrepFrame3Name`  `ArenaEnemyPrepFrame3PVPIcon`
- `ArenaEnemyPrepFrame3SpecBorder`  `ArenaEnemyPrepFrame3SpecPortrait`  `ArenaEnemyPrepFrame3Status`  `ArenaEnemyPrepFrame3Texture`  `ArenaEnemyPrepFrame4`  `ArenaEnemyPrepFrame4Background`
- `ArenaEnemyPrepFrame4CastingBar`  `ArenaEnemyPrepFrame4ClassPortrait`  `ArenaEnemyPrepFrame4Disconnect`  `ArenaEnemyPrepFrame4HealthBar`  `ArenaEnemyPrepFrame4HealthBarText`  `ArenaEnemyPrepFrame4HealthBarTextLeft`
- `ArenaEnemyPrepFrame4HealthBarTextRight`  `ArenaEnemyPrepFrame4ManaBar`  `ArenaEnemyPrepFrame4ManaBarText`  `ArenaEnemyPrepFrame4ManaBarTextLeft`  `ArenaEnemyPrepFrame4ManaBarTextRight`  `ArenaEnemyPrepFrame4Name`
- `ArenaEnemyPrepFrame4PVPIcon`  `ArenaEnemyPrepFrame4SpecBorder`  `ArenaEnemyPrepFrame4SpecPortrait`  `ArenaEnemyPrepFrame4Status`  `ArenaEnemyPrepFrame4Texture`  `ArenaEnemyPrepFrame5`
- `ArenaEnemyPrepFrame5Background`  `ArenaEnemyPrepFrame5CastingBar`  `ArenaEnemyPrepFrame5ClassPortrait`  `ArenaEnemyPrepFrame5Disconnect`  `ArenaEnemyPrepFrame5HealthBar`  `ArenaEnemyPrepFrame5HealthBarText`
- `ArenaEnemyPrepFrame5HealthBarTextLeft`  `ArenaEnemyPrepFrame5HealthBarTextRight`  `ArenaEnemyPrepFrame5ManaBar`  `ArenaEnemyPrepFrame5ManaBarText`  `ArenaEnemyPrepFrame5ManaBarTextLeft`  `ArenaEnemyPrepFrame5ManaBarTextRight`
- `ArenaEnemyPrepFrame5Name`  `ArenaEnemyPrepFrame5PVPIcon`  `ArenaEnemyPrepFrame5SpecBorder`  `ArenaEnemyPrepFrame5SpecPortrait`  `ArenaEnemyPrepFrame5Status`  `ArenaEnemyPrepFrame5Texture`
- `ArenaEnemyPrepFrameMixin`  `ArenaEnemyPrepFramesContainer`  `ArenaEnemyPrepFramesContainerMixin`  `ArenaUtil`  `ArtifactAppearanceSetHighlightFont`  `ArtifactAppearanceSetNormalFont`
- `ArtifactBarMixin`  `ArtifactLevelUpToast`  `ArtifactLevelUpToastMixin`  `ArtifactTickMixin`  `AssistedCombatManager`  `AsyncCallbackAPIType`
- `AsyncCallbackSystemMixin`  `AsyncRequests`  `AuctionArbitrageDB`  `AuctionArbitrageReloadButton`  `AuctionArbitrageReloadButtonText`  `AuctionArbitrageScanButton`
- `AuctionArbitrageScanButtonText`  `AuctionArbitrageScanProgress`  `AudioOverrides`  `AuraButtonBorderStyle`  `AuraButtonMixin`  `AuraContainerAuraDataType`
- `AuraContainerFrameRefreshResult`  `AuraContainerInbound`  `AuraContainerItemEnchantmentSlot`  `AuraContainerItemEnchantmentSortMethod`  `AuraContainerItemEnchantmentSortOrder`  `AuraContainerItemEnchantmentToInventorySlot`
- `AuraContainerMixin`  `AuraContainerSortDirection`  `AuraContainerSortMethod`  `AuraContainerWarningFaderMixin`  `AuraFrameEditModeMixin`  `AuraFrameEventListenerMixin`
- `AuraFrameMixin`  `AuraUtil`  `AuthChallengeFrame`  `AuthChallengeFrameText`  `AutoCastOverlayMixin`  `AutoCommitTraitFrameMixin`
- `AutoCommitTraitUtil`  `AutoCompleteBox`  `AutoCompleteButton1`  `AutoCompleteButton1Text`  `AutoCompleteButton2`  `AutoCompleteButton2Text`
- `AutoCompleteButton3`  `AutoCompleteButton3Text`  `AutoCompleteButton4`  `AutoCompleteButton4Text`  `AutoCompleteButton5`  `AutoCompleteButton5Text`
- `AutoCompleteInstructions`  `AutoFollowStatus`  `AutoFollowStatusText`  `AutoLootDropdownControlMixin`  `AutoQuestPopupBlockMixin`  `AutoQuestPopupFlashFrameMixin`
- `AutoQuestPopupTrackerMixin`  `AutoScalingFontStringMixin`  `AvailableQuestsText`  `AvailableServicesText`  `AzeriteBarMixin`  `AzeriteEmpoweredItemDataSource`
- `AzeriteEmpoweredItemDataSourceMixin`  `AzeriteEssenceUtil`  `AzeriteIslandsToast`  `AzeriteIslandsToastAccumulatorMixin`  `AzeriteIslandsToastMixin`  `AzeriteItemLevelUpToastMixin`
- `AzeriteLevelUpToast`  `AzeritePaperDollItemOverlayMixin`  `AzeriteUtil`  `BACKDROP_ACHIEVEMENTS_0_64`  `BACKDROP_ARENA_32_32`  `BACKDROP_CALLOUT_GLOW_0_16`
- `BACKDROP_CALLOUT_GLOW_0_20`  `BACKDROP_CHARACTER_CREATE_TOOLTIP_32_32`  `BACKDROP_DARK_DIALOG_32_32`  `BACKDROP_DIALOG_32_32`  `BACKDROP_DIALOG_EDGE_32`  `BACKDROP_GOLD_DIALOG_32_32`
- `BACKDROP_MISTS_CHARACTER_CREATE_TOOLTIP_32_32`  `BACKDROP_PARTY_32_32`  `BACKDROP_SLIDER_8_8`  `BACKDROP_TEXT_PANEL_0_16`  `BACKDROP_TOAST_12_12`  `BACKDROP_TUTORIAL_16_16`
- `BACKDROP_WATERMARK_DIALOG_0_16`  `BACKDROP_WRATH_CHARACTER_CREATE_TOOLTIP_32_32`  `BAG_FILTER_ICONS`  `BAG_FILTER_LABELS`  `BAG_ITEM_QUALITY_COLORS`  `BANK_BAG_BACKGROUND_COLOR`
- `BASE_ENEMY_DODGE_CHANCE`  `BASE_ENEMY_PARRY_CHANCE`  `BASE_MISS_CHANCE_PHYSICAL`  `BASE_MISS_CHANCE_SPELL`  `BATTLEFIELD_TIMER_THRESHOLDS`  `BATTLENET_FONT_COLOR`
- `BATTLEPET_ABILITY_LINK_COLOR`  `BATTLE_TAG_FONT_COLOR`  `BATTLE_TAG_SUFFIX_FONT_COLOR`  `BIND_TRADE_TOOLTIP_COLOR`  `BLACK_FONT_COLOR`  `BLACK_LISTED_MESSAGE_TYPES`
- `BLUE_FONT_COLOR`  `BNToastFrame`  `BNToastFrameBottomLine`  `BNToastFrameDoubleLine`  `BNToastFrameGlowFrame`  `BNToastFrameGlowFrameAnimIn`
- `BNToastFrameIconTexture`  `BNToastFrameMiddleLine`  `BNToastFrameTopLine`  `BNToastMixin`  `BNetTimeAlertMixin`  `BRIGHTBLUE_FONT_COLOR`
- `BRONZE_MATERIAL_TEXT_COLOR`  `BRONZE_MATERIAL_TITLETEXT_COLOR`  `BackdropTemplateMixin`  `Background`  `BackgroundTexture`  `BackpackCurrencyCheckboxMixin`
- `BackpackTokenFrame`  `BackpackTokenFrameMixin`  `BackpackTokenMixin`  `BagBarExpandToggle`  `BagBarExpandToggleMixin`  `BagDumpDB`
- `BagItemAutoSortButton`  `BagItemSearchBox`  `BagItemSearchBoxClearButton`  `BagItemSearchBoxSearchIcon`  `BagSlotCluster`  `BagSlotItemFlyInMixin`
- `BagTutorialBaseMixin`  `BagTutorialHelpTipKeys`  `BagTutorialQueue`  `BagsBar`  `BagsBarMixin`  `BankAutoSortButtonMixin`
- `BankBagCostMoneyDisplayMixin`  `BankCleanUpConfirmationPopup`  `BankCleanUpConfirmationPopupMixin`  `BankCleanUpConfirmationPopupText`  `BankFrame`  `BankFrameBaseMixin`
- `BankFrameBg`  `BankFrameCloseButton`  `BankFrameMixin`  `BankFramePortrait`  `BankFramePurchaseButtonMixin`  `BankFrameTitleText`
- `BankItemButtonBagMixin`  `BankItemSearchBox`  `BankItemSearchBoxClearButton`  `BankItemSearchBoxSearchIcon`  `BankPageTabMixin`  `BankPanel`
- `BankPanelAutoDepositFrameMixin`  `BankPanelCheckboxMixin`  `BankPanelCopperButton`  `BankPanelCopperButtonText`  `BankPanelDepositMoneyButtonMixin`  `BankPanelGoldButton`
- `BankPanelGoldButtonText`  `BankPanelIncludeReagentsCheckboxMixin`  `BankPanelItemButtonMixin`  `BankPanelItemDepositButtonMixin`  `BankPanelLeft`  `BankPanelLockPromptMixin`
- `BankPanelMiddle`  `BankPanelMixin`  `BankPanelMoneyFrameMixin`  `BankPanelMoneyFrameMoneyDisplayMixin`  `BankPanelPromptMixin`  `BankPanelPurchasePromptMixin`
- `BankPanelPurchaseTabButtonMixin`  `BankPanelRight`  `BankPanelSilverButton`  `BankPanelSilverButtonText`  `BankPanelSystemMixin`  `BankPanelTabCostMoneyDisplayMixin`
- `BankPanelTabMixin`  `BankPanelTabSettingsExpansionFilterDropdownMixin`  `BankPanelTabSettingsMenuMixin`  `BankPanelText`  `BankPanelTrialErrorButton`  `BankPanelWithdrawMoneyButtonMixin`
- `BankTabDepositSettingsMenuMixin`  `BannerDataProvider`  `BarDividerMixin`  `BaseActionButtonInfoMixin`  `BaseActionButtonMixin`  `BaseAuraFrameMixin`
- `BaseBagSlotButtonMixin`  `BaseButtonTrayMixin`  `BaseContainerFrameMixin`  `BaseExpandableDialogMixin`  `BaseLayoutMixin`  `BaseMapPoiPinMixin`
- `BaseNineSliceDialogMixin`  `BasePagedGridContentFrameMixin`  `BasePagedListContentFrameMixin`  `BasePrivateAuraBehaviorMixin`  `BaseScrollBoxEvents`  `BaseSpellSearchFilterMixin`
- `BaseTextTimerMixin`  `BasicMessageDialog`  `BasicMessageDialogButton`  `BattleNetFriendPartyInviteRestrictionPriority`  `BattleNetFriendPartyInviteRestrictionType`  `BattleNetInviteFrame`
- `BattleNetInviteFrameMixin`  `BattleNetInviteFrameText`  `BattlePetTooltip`  `BattlefieldFlagDataProviderMixin`  `BattlefieldFlagMixin`  `BattlegroundChatFilters`
- `BattlegroundChatFiltersMixin`  `BenchmarkUtil`  `BindingUtil`  `BlackColorStyleMenuMixin`  `BlizzardStopwatchOptions`  `Blizzard_CombatLog_CurrentSettings`
- `Blizzard_CombatLog_Filter_Defaults`  `Blizzard_CombatLog_Filters`  `Blizzard_Console_SavedVars`  `BonusObjectiveBlockMixin`  `BonusObjectiveDataProviderMixin`  `BonusObjectivePinMixin`
- `BonusObjectiveTracker`  `BonusObjectiveTrackerMixin`  `BonusObjectiveTrackerProgressBarMixin`  `BonusRollFrame`  `BonusRollLootWonFrame`  `BonusRollMoneyWonFrame`
- `Boss1TargetFrame`  `Boss1TargetFrameBG`  `Boss1TargetFramePowerBarAlt`  `Boss1TargetFramePowerBarAltCounterBar`  `Boss1TargetFramePowerBarAltCounterBarDigit1`  `Boss1TargetFramePowerBarAltCounterBarDigit2`
- `Boss1TargetFramePowerBarAltCounterBarDigit3`  `Boss1TargetFramePowerBarAltCounterBarDigit4`  `Boss1TargetFramePowerBarAltCounterBarDigit5`  `Boss1TargetFramePowerBarAltCounterBarDigit6`  `Boss1TargetFramePowerBarAltCounterBarDigit7`  `Boss1TargetFramePowerBarAltFill`
- `Boss1TargetFramePowerBarAltFlash`  `Boss1TargetFramePowerBarAltStatusFrame`  `Boss1TargetFramePowerBarAltStatusFrameText`  `Boss1TargetFrameSpellBar`  `Boss1TargetFrameValue`  `Boss2TargetFrame`
- `Boss2TargetFrameBG`  `Boss2TargetFramePowerBarAlt`  `Boss2TargetFramePowerBarAltCounterBar`  `Boss2TargetFramePowerBarAltCounterBarDigit1`  `Boss2TargetFramePowerBarAltCounterBarDigit2`  `Boss2TargetFramePowerBarAltCounterBarDigit3`
- `Boss2TargetFramePowerBarAltCounterBarDigit4`  `Boss2TargetFramePowerBarAltCounterBarDigit5`  `Boss2TargetFramePowerBarAltCounterBarDigit6`  `Boss2TargetFramePowerBarAltCounterBarDigit7`  `Boss2TargetFramePowerBarAltFill`  `Boss2TargetFramePowerBarAltFlash`
- `Boss2TargetFramePowerBarAltStatusFrame`  `Boss2TargetFramePowerBarAltStatusFrameText`  `Boss2TargetFrameSpellBar`  `Boss2TargetFrameValue`  `Boss3TargetFrame`  `Boss3TargetFrameBG`
- `Boss3TargetFramePowerBarAlt`  `Boss3TargetFramePowerBarAltCounterBar`  `Boss3TargetFramePowerBarAltCounterBarDigit1`  `Boss3TargetFramePowerBarAltCounterBarDigit2`  `Boss3TargetFramePowerBarAltCounterBarDigit3`  `Boss3TargetFramePowerBarAltCounterBarDigit4`
- `Boss3TargetFramePowerBarAltCounterBarDigit5`  `Boss3TargetFramePowerBarAltCounterBarDigit6`  `Boss3TargetFramePowerBarAltCounterBarDigit7`  `Boss3TargetFramePowerBarAltFill`  `Boss3TargetFramePowerBarAltFlash`  `Boss3TargetFramePowerBarAltStatusFrame`
- `Boss3TargetFramePowerBarAltStatusFrameText`  `Boss3TargetFrameSpellBar`  `Boss3TargetFrameValue`  `Boss4TargetFrame`  `Boss4TargetFrameBG`  `Boss4TargetFramePowerBarAlt`
- `Boss4TargetFramePowerBarAltCounterBar`  `Boss4TargetFramePowerBarAltCounterBarDigit1`  `Boss4TargetFramePowerBarAltCounterBarDigit2`  `Boss4TargetFramePowerBarAltCounterBarDigit3`  `Boss4TargetFramePowerBarAltCounterBarDigit4`  `Boss4TargetFramePowerBarAltCounterBarDigit5`
- `Boss4TargetFramePowerBarAltCounterBarDigit6`  `Boss4TargetFramePowerBarAltCounterBarDigit7`  `Boss4TargetFramePowerBarAltFill`  `Boss4TargetFramePowerBarAltFlash`  `Boss4TargetFramePowerBarAltStatusFrame`  `Boss4TargetFramePowerBarAltStatusFrameText`
- `Boss4TargetFrameSpellBar`  `Boss4TargetFrameValue`  `Boss5TargetFrame`  `Boss5TargetFrameBG`  `Boss5TargetFramePowerBarAlt`  `Boss5TargetFramePowerBarAltCounterBar`
- `Boss5TargetFramePowerBarAltCounterBarDigit1`  `Boss5TargetFramePowerBarAltCounterBarDigit2`  `Boss5TargetFramePowerBarAltCounterBarDigit3`  `Boss5TargetFramePowerBarAltCounterBarDigit4`  `Boss5TargetFramePowerBarAltCounterBarDigit5`  `Boss5TargetFramePowerBarAltCounterBarDigit6`
- `Boss5TargetFramePowerBarAltCounterBarDigit7`  `Boss5TargetFramePowerBarAltFill`  `Boss5TargetFramePowerBarAltFlash`  `Boss5TargetFramePowerBarAltStatusFrame`  `Boss5TargetFramePowerBarAltStatusFrameText`  `Boss5TargetFrameSpellBar`
- `Boss5TargetFrameValue`  `BossBanner`  `BossEmoteNormalHuge`  `BossSpellBarMixin`  `BossTargetFrameContainer`  `BossTargetFrameContainerMixin`
- `BossTargetFrameMixin`  `BottomBackground`  `BottomManagedFrameContainer`  `BountyFrameMixin`  `BountyFrameType`  `BrowserSettingsTooltip`
- `BrowserSettingsTooltipText`  `BuffBarCooldownViewer`  `BuffBarCooldownViewerMixin`  `BuffFrame`  `BuffFrameMixin`  `BuffFramePrivateAuraAnchorMixin`
- `BuffFrameTooltip`  `BuffFrameTooltipStatusBar`  `BuffFrameTooltipStatusBarTexture`  `BuffFrameTooltipTextLeft1`  `BuffFrameTooltipTextLeft2`  `BuffFrameTooltipTextRight1`
- `BuffFrameTooltipTextRight2`  `BuffFrameTooltipTexture1`  `BuffFrameTooltipTexture10`  `BuffFrameTooltipTexture11`  `BuffFrameTooltipTexture12`  `BuffFrameTooltipTexture13`
- `BuffFrameTooltipTexture14`  `BuffFrameTooltipTexture15`  `BuffFrameTooltipTexture16`  `BuffFrameTooltipTexture17`  `BuffFrameTooltipTexture18`  `BuffFrameTooltipTexture19`
- `BuffFrameTooltipTexture2`  `BuffFrameTooltipTexture20`  `BuffFrameTooltipTexture21`  `BuffFrameTooltipTexture22`  `BuffFrameTooltipTexture23`  `BuffFrameTooltipTexture24`
- `BuffFrameTooltipTexture25`  `BuffFrameTooltipTexture26`  `BuffFrameTooltipTexture27`  `BuffFrameTooltipTexture28`  `BuffFrameTooltipTexture29`  `BuffFrameTooltipTexture3`
- `BuffFrameTooltipTexture30`  `BuffFrameTooltipTexture4`  `BuffFrameTooltipTexture5`  `BuffFrameTooltipTexture6`  `BuffFrameTooltipTexture7`  `BuffFrameTooltipTexture8`
- `BuffFrameTooltipTexture9`  `BuffIconCooldownViewer`  `BuffIconCooldownViewerMixin`  `BuilderSpender`  `BulletPointMixin`  `BulletPointWithTextureMixin`
- `BurstFlipbookAnimMixin`  `ButtonControllerMixin`  `ButtonGroupBaseMixin`  `ButtonGroupMixin`  `ButtonStateBehaviorMixin`  `ButtonTrayUtil`
- `ButtonWithDisableMixin`  `BuybackBG`  `CAACommands`  `CALENDAR_FULLDATE_MONTH_NAMES`  `CALENDAR_INVITESTATUS_INFO`  `CALENDAR_WEEKDAY_NAMES`
- `CAMPAIGN_COMPLETE_COLOR`  `CANDLE_MAJOR_FACTION_COLOR`  `CASTBAR_CLASSIC_GRAY`  `CASTBAR_CLASSIC_GREEN`  `CASTBAR_CLASSIC_RED`  `CASTBAR_CLASSIC_YELLOW`
- `CENTAUR_MAJOR_FACTION_COLOR`  `CHALLENGE_MEDAL_TEXTURES`  `CHALLENGE_MEDAL_TEXTURES_SMALL`  `CHALLENGE_MODE_TOAST_TITLE_COLOR`  `CHARACTERFRAME_SUBFRAMES`  `CHARACTER_FRAME_SIDE_PANEL_CURRENCY_COLOR`
- `CHARACTER_FRAME_SIDE_PANEL_PVP_COLOR`  `CHARACTER_FRAME_SIDE_PANEL_REPUTATION_COLOR`  `CHARACTER_FRAME_SIDE_PANEL_SKILL_COLOR`  `CHARACTER_FRAME_TAB`  `CHAT_CATEGORY_LIST`  `CHAT_CONFIG_ADDITIONAL_COLORS`
- `CHAT_CONFIG_CATEGORIES`  `CHAT_CONFIG_CHANNEL_LIST`  `CHAT_CONFIG_CHAT_CREATURE_LEFT`  `CHAT_CONFIG_CHAT_LEFT`  `CHAT_CONFIG_OTHER_COMBAT`  `CHAT_CONFIG_OTHER_PVP`
- `CHAT_CONFIG_OTHER_SYSTEM`  `CHAT_CONFIG_TEXT_TO_SPEECH_CHANNEL_LIST`  `CHAT_FONT_HEIGHTS`  `CHAT_FRAMES`  `CHAT_FRAME_TEXTURES`  `CHAT_INVERTED_CATEGORY_LIST`
- `CINEMATIC_SUBTITLES_BLACK_BACKGROUND_COLOR`  `CINEMATIC_SUBTITLES_LIGHT_BACKGROUND_COLOR`  `CLASS_ICON_TCOORDS`  `CLASS_SORT_ORDER`  `COINFRAME_BINDING_CACHE`  `COMBATCONFIG_COLORPICKER_FUNCTIONS`
- `COMBATLOG`  `COMBATLOG_DEFAULT_COLORS`  `COMBATLOG_DEFAULT_SETTINGS`  `COMBATLOG_EVENT_LIST`  `COMBATLOG_FLAG_LIST`  `COMBAT_CONFIG_MESSAGESOURCES_BY`
- `COMBAT_CONFIG_MESSAGESOURCES_TO`  `COMBAT_CONFIG_MESSAGETYPES_LEFT`  `COMBAT_CONFIG_MESSAGETYPES_MISC`  `COMBAT_CONFIG_MESSAGETYPES_RIGHT`  `COMBAT_CONFIG_TABS`  `COMBAT_CONFIG_UNIT_COLORS`
- `COMBAT_LOG_POWER_TYPE_STRINGS`  `COMBAT_TEXT_PET_COLOR`  `COMBAT_TEXT_SPELL_COLOR`  `COMMON_GRAY_COLOR`  `COMMUNITIES_FRAME_DISPLAY_MODES`  `COMMUNITY_MEMBER_ROLE_NAMES`
- `COMPACT_UNIT_FRAME_FRIENDLY_HEALTH_COLOR`  `COMPACT_UNIT_FRAME_FRIENDLY_HEALTH_COLOR_BG`  `COMPARISON_ACHIEVEMENT_FUNCTIONS`  `COMPARISON_STAT_FUNCTIONS`  `CONQUEST_BRACKET_INDEXES`  `CONQUEST_BRACKET_NAMES`
- `CONQUEST_SIZES`  `CONQUEST_SIZE_STRINGS`  `CONQUEST_TYPE_STRINGS`  `CONTEXT_FEEDBACK_COLOR`  `COOLDOWN_BAR_DEFAULT_COLOR`  `CORRUPTION_COLOR`
- `COVENANT_COLORS`  `CRFM_ButtonStateBehaviorMixin`  `CRFM_DifficultyDropdownMixin`  `CRFM_ToolbarButtonMixin`  `CRFM_TooltipMixin`  `CRFManagerFilterGroupButtonMixin`
- `CRFManagerFilterRoleButtonMixin`  `CRFManagerMarkerTabMixin`  `CRFManagerRaidIconButtonMixin`  `CRFManagerRoleMarkerCheckMixin`  `CRFRaidMarkersMixin`  `CUF_MY_HEAL_PREDICTION_COLOR`
- `CUF_OTHER_HEAL_PREDICTION_COLOR`  `CUF_OTHER_HEAL_PREDICTION_COLOR_MINI`  `CURRENT_TUTORIAL_QUEST_INFO`  `CUSTOMIZATION_CHOICE_ELIGIBLE_COLOR`  `CUSTOMIZATION_CHOICE_INELIGIBLE_COLOR`  `CUSTOM_GAMEPLAY_SETTINGS_ORDER`
- `CUSTOM_GOSSIP_FRAME_EVENTS`  `CVarAccessorMixin`  `CVarCallbackRegistry`  `CVarMapCanvasDataProviderMixin`  `CVarSettingMixin`  `C_AccountInfo`
- `C_AccountServices`  `C_AccountStore`  `C_AchievementInfo`  `C_AchievementTelemetry`  `C_ActionBar`  `C_AddOnProfiler`
- `C_AddOns`  `C_AdventureJournal`  `C_AdventureMap`  `C_AlliedRaces`  `C_AnimaDiversion`  `C_ArdenwealdGardening`
- `C_AreaPoiInfo`  `C_ArrowCalloutManager`  `C_ArtifactUI`  `C_AssistedCombat`  `C_AuctionHouse`  `C_AuraContainerUtil`
- `C_AutoComplete`  `C_AutoLoot`  `C_AzeriteEmpoweredItem`  `C_AzeriteEssence`  `C_AzeriteItem`  `C_Bank`
- `C_BarberShop`  `C_BattleNet`  `C_BehavioralMessaging`  `C_BlackMarket`  `C_BlizzCon2026`  `C_Browser`
- `C_CVar`  `C_Calendar`  `C_CampaignInfo`  `C_CatalogShop`  `C_ChallengeMode`  `C_CharacterServices`
- `C_CharacterServicesPublic`  `C_ChatBubbles`  `C_ChatInfo`  `C_ChromieTime`  `C_ClassColor`  `C_ClassTalents`
- `C_ClassTrial`  `C_ClickBindings`  `C_ClientScene`  `C_Club`  `C_ClubFinder`  `C_ColorOverrides`
- `C_ColorUtil`  `C_CombatAudioAlert`  `C_CombatLog`  `C_CombatText`  `C_Commentator`  `C_ConsoleScriptCollection`
- `C_Container`  `C_ContentTracking`  `C_ContributionCollector`  `C_CooldownViewer`  `C_CovenantCallings`  `C_CovenantPreview`
- `C_CovenantSanctumUI`  `C_Covenants`  `C_CraftingOrders`  `C_CreatureInfo`  `C_CurrencyInfo`  `C_Cursor`
- `C_CurveUtil`  `C_DamageMeter`  `C_DateAndTime`  `C_DeathInfo`  `C_DeathRecap`  `C_Debug`
- `C_DelvesUI`  `C_Discord`  `C_DurationUtil`  `C_DyeColor`  `C_EditMode`  `C_EncodingUtil`
- `C_EncounterEvents`  `C_EncounterJournal`  `C_EncounterTimeline`  `C_EncounterWarnings`  `C_EndOfMatchUI`  `C_EquipmentSet`
- `C_EventScheduler`  `C_EventToastManager`  `C_EventUtils`  `C_ExpansionTrial`  `C_ExternalEventURL`  `C_Flyout`
- `C_FogOfWar`  `C_FrameManager`  `C_FriendList`  `C_FunctionContainers`  `C_GamePad`  `C_GameRules`
- `C_GamepadTargeting`  `C_GamepadUI`  `C_Garrison`  `C_GenericWidgetDisplay`  `C_Glue`  `C_GossipInfo`
- `C_GuildBank`  `C_GuildInfo`  `C_Heirloom`  `C_HeirloomInfo`  `C_HouseEditor`  `C_HouseExterior`
- `C_Housing`  `C_HousingBasicMode`  `C_HousingBlueprint`  `C_HousingCatalog`  `C_HousingCleanupMode`  `C_HousingCustomizeMode`
- `C_HousingDecor`  `C_HousingExpertMode`  `C_HousingInspectMode`  `C_HousingLayout`  `C_HousingNeighborhood`  `C_ImmersiveInteraction`
- `C_IncomingSummon`  `C_InputInterfaceStyle`  `C_InstanceEncounter`  `C_InstanceLeaver`  `C_InterfaceFileManifest`  `C_Intl`
- `C_InvasionInfo`  `C_IslandsQueue`  `C_Item`  `C_ItemInteraction`  `C_ItemSocketInfo`  `C_ItemUpgrade`
- `C_KeyBindings`  `C_LFGInfo`  `C_LFGList`  `C_LFGListRoles`  `C_LegendaryCrafting`  `C_LevelLink`
- `C_LevelSquish`  `C_LimitedInput`  `C_LobbyMatchmakerInfo`  `C_Log`  `C_Loot`  `C_LootFrame`
- `C_LootHistory`  `C_LootJournal`  `C_LoreText`  `C_LossOfControl`  `C_Macro`  `C_Mail`
- `C_MajorFactions`  `C_Map`  `C_MapExplorationInfo`  `C_MerchantFrame`  `C_Minimap`  `C_ModelInfo`
- `C_ModifiedInstance`  `C_MountJournal`  `C_MythicPlus`  `C_NamePlate`  `C_NamePlateManager`  `C_NameUtil`
- `C_Navigation`  `C_NeighborhoodInitiative`  `C_NewItems`  `C_PaperDollInfo`  `C_PartyInfo`  `C_PartyPose`
- `C_PerksActivities`  `C_PerksProgram`  `C_PetBattles`  `C_PetInfo`  `C_PetJournal`  `C_PhotoSharing`
- `C_Ping`  `C_PlayerChoice`  `C_PlayerInfo`  `C_PlayerInteractionManager`  `C_PlayerMentorship`  `C_ProfSpecs`
- `C_PrototypeDialog`  `C_PvP`  `C_QuestHub`  `C_QuestInfoSystem`  `C_QuestItemUse`  `C_QuestLine`
- `C_QuestLog`  `C_QuestOffer`  `C_QuestSession`  `C_RaidLocks`  `C_RecentAllies`  `C_RecruitAFriend`
- `C_Reincarnation`  `C_RemixArtifactUI`  `C_ReportSystem`  `C_Reputation`  `C_ResearchInfo`  `C_RestrictedActions`
- `C_Roleset`  `C_Scenario`  `C_ScenarioInfo`  `C_ScrappingMachineUI`  `C_ScriptedAnimations`  `C_SeasonInfo`
- `C_Secrets`  `C_SettingsUtil`  `C_SharedCharacterServices`  `C_SkillInfo`  `C_SocialQueue`  `C_SocialRestrictions`
- `C_SocialUI`  `C_Soulbinds`  `C_Sound`  `C_SpecializationInfo`  `C_SpectatingUI`  `C_Spell`
- `C_SpellActivationOverlay`  `C_SpellBook`  `C_SpellDiminish`  `C_SplashScreen`  `C_StableInfo`  `C_StorePublic`
- `C_StringUtil`  `C_SummonInfo`  `C_SuperTrack`  `C_SwingTimer`  `C_System`  `C_SystemVisibilityManager`
- `C_TTSSettings`  `C_TalkingHead`  `C_TaskQuest`  `C_TaxiMap`  `C_Texture`  `C_Timer`
- `C_TimerunningUI`  `C_TooltipComparison`  `C_TooltipInfo`  `C_ToyBox`  `C_ToyBoxInfo`  `C_TradeInfo`
- `C_TradeSkillUI`  `C_Trainer`  `C_Traits`  `C_Transmog`  `C_TransmogCollection`  `C_TransmogOutfitInfo`
- `C_TransmogSets`  `C_Trophy`  `C_Tutorial`  `C_UI`  `C_UIColor`  `C_UIFileAsset`
- `C_UIWidgetManager`  `C_UnitAuras`  `C_UserFeedback`  `C_VideoOptions`  `C_VignetteInfo`  `C_VoiceChat`
- `C_WarbandScene`  `C_Weather`  `C_WeeklyRewards`  `C_Widget`  `C_WoWLabsMatchmaking`  `C_WorldLootObject`
- `C_WowLabsDataManager`  `C_WowSurvey`  `C_WowTokenPublic`  `C_WowTokenUI`  `C_XMLUtil`  `C_ZoneAbility`
- `CalendarUtil`  `CallbackHandleContainerMixin`  `CallbackRegistrantMixin`  `CallbackRegistryMixin`  `CamelotBankPanelItemButtonMixin`  `CameraBaseMixin`
- `CameraRegistry`  `CampaignCache`  `CampaignChapterCache`  `CampaignHeaderCollapsibleMixin`  `CampaignHeaderDisplayMixin`  `CampaignHeaderMinimalMixin`
- `CampaignHeaderMixin`  `CampaignHeaderTooltipableMixin`  `CampaignLoreButtonMixin`  `CampaignNextObjectiveMixin`  `CampaignOverviewMixin`  `CampaignOverviewScrollFrameMixin`
- `CampaignQuestObjectiveTracker`  `CampaignQuestObjectiveTrackerMixin`  `CampaignTooltipMixin`  `CampaignUtil`  `CarouselContainer`  `CastingBarMixin`
- `CastingBarType`  `CastingBarTypeInfo`  `CatalogShopConstants`  `CatalogShopDefaultProductCardMixin`  `CatalogShopFrame`  `CatalogShopFrameBg`
- `CatalogShopFrameClearButton`  `CatalogShopFrameCloseButton`  `CatalogShopFramePortrait`  `CatalogShopFrameSearchIcon`  `CatalogShopFrameTitleText`  `CatalogShopInboundInterface`
- `CatalogShopRefundFlowInboundInterface`  `CatalogShopRefundFrame`  `CatalogShopRefundFrameBg`  `CatalogShopRefundFrameTitleText`  `CatalogShopRefundFrameTopTileStreaks`  `CatalogShopTooltip`
- `CatalogShopTooltipTextLeft1`  `CatalogShopTooltipTextLeft2`  `CatalogShopTooltipTextRight1`  `CatalogShopTooltipTextRight2`  `CatalogShopTooltipTexture1`  `CatalogShopTooltipTexture10`
- `CatalogShopTooltipTexture11`  `CatalogShopTooltipTexture12`  `CatalogShopTooltipTexture13`  `CatalogShopTooltipTexture14`  `CatalogShopTooltipTexture15`  `CatalogShopTooltipTexture16`
- `CatalogShopTooltipTexture17`  `CatalogShopTooltipTexture18`  `CatalogShopTooltipTexture19`  `CatalogShopTooltipTexture2`  `CatalogShopTooltipTexture20`  `CatalogShopTooltipTexture21`
- `CatalogShopTooltipTexture22`  `CatalogShopTooltipTexture23`  `CatalogShopTooltipTexture24`  `CatalogShopTooltipTexture25`  `CatalogShopTooltipTexture26`  `CatalogShopTooltipTexture27`
- `CatalogShopTooltipTexture28`  `CatalogShopTooltipTexture29`  `CatalogShopTooltipTexture3`  `CatalogShopTooltipTexture30`  `CatalogShopTooltipTexture4`  `CatalogShopTooltipTexture5`
- `CatalogShopTooltipTexture6`  `CatalogShopTooltipTexture7`  `CatalogShopTooltipTexture8`  `CatalogShopTooltipTexture9`  `CatalogShopTopUpFlowInboundInterface`  `CatalogShopTopUpFrame`
- `CatalogShopUtil`  `CatmullRomSplineMixin`  `ChallengePointBarMixin`  `ChannelButtonBaseMixin`  `ChannelButtonCommunityMixin`  `ChannelButtonHeaderMixin`
- `ChannelButtonMixin`  `ChannelButtonTextMixin`  `ChannelButtonVoiceMixin`  `ChannelFrame`  `ChannelFrameBg`  `ChannelFrameButtonMixin`
- `ChannelFrameCloseButton`  `ChannelFrameInset`  `ChannelFrameMixin`  `ChannelFramePortrait`  `ChannelFrameText`  `ChannelFrameTitleText`
- `ChannelListMixin`  `ChannelRosterButtonMixin`  `ChannelRosterMixin`  `CharacterAmmoSlot`  `CharacterAmmoSlotCooldown`  `CharacterAmmoSlotCount`
- `CharacterAmmoSlotIconTexture`  `CharacterAmmoSlotNormalTexture`  `CharacterAmmoSlotSearchOverlay`  `CharacterAmmoSlotStock`  `CharacterBackSlot`  `CharacterBackSlotCooldown`
- `CharacterBackSlotCount`  `CharacterBackSlotIconTexture`  `CharacterBackSlotNormalTexture`  `CharacterBackSlotPopoutButton`  `CharacterBackSlotSearchOverlay`  `CharacterBackSlotStock`
- `CharacterBag0Slot`  `CharacterBag0SlotCount`  `CharacterBag0SlotIconTexture`  `CharacterBag0SlotNormalTexture`  `CharacterBag0SlotSearchOverlay`  `CharacterBag0SlotStock`
- `CharacterBag1Slot`  `CharacterBag1SlotCount`  `CharacterBag1SlotIconTexture`  `CharacterBag1SlotNormalTexture`  `CharacterBag1SlotSearchOverlay`  `CharacterBag1SlotStock`
- `CharacterBag2Slot`  `CharacterBag2SlotCount`  `CharacterBag2SlotIconTexture`  `CharacterBag2SlotNormalTexture`  `CharacterBag2SlotSearchOverlay`  `CharacterBag2SlotStock`
- `CharacterBag3Slot`  `CharacterBag3SlotCount`  `CharacterBag3SlotIconTexture`  `CharacterBag3SlotNormalTexture`  `CharacterBag3SlotSearchOverlay`  `CharacterBag3SlotStock`
- `CharacterChestSlot`  `CharacterChestSlotCooldown`  `CharacterChestSlotCount`  `CharacterChestSlotIconTexture`  `CharacterChestSlotNormalTexture`  `CharacterChestSlotPopoutButton`
- `CharacterChestSlotSearchOverlay`  `CharacterChestSlotStock`  `CharacterCreateTooltipFont`  `CharacterFeetSlot`  `CharacterFeetSlotCooldown`  `CharacterFeetSlotCount`
- `CharacterFeetSlotIconTexture`  `CharacterFeetSlotNormalTexture`  `CharacterFeetSlotPopoutButton`  `CharacterFeetSlotSearchOverlay`  `CharacterFeetSlotStock`  `CharacterFinger0Slot`
- `CharacterFinger0SlotCooldown`  `CharacterFinger0SlotCount`  `CharacterFinger0SlotIconTexture`  `CharacterFinger0SlotNormalTexture`  `CharacterFinger0SlotPopoutButton`  `CharacterFinger0SlotSearchOverlay`
- `CharacterFinger0SlotStock`  `CharacterFinger1Slot`  `CharacterFinger1SlotCooldown`  `CharacterFinger1SlotCount`  `CharacterFinger1SlotIconTexture`  `CharacterFinger1SlotNormalTexture`
- `CharacterFinger1SlotPopoutButton`  `CharacterFinger1SlotSearchOverlay`  `CharacterFinger1SlotStock`  `CharacterFrame`  `CharacterFrameCloseButton`  `CharacterFrameLeftPaneHost`
- `CharacterFrameMixin`  `CharacterFrameModeTab1`  `CharacterFrameModeTab2`  `CharacterFrameModeTab3`  `CharacterFrameModeTab4`  `CharacterFrameModeTab5`
- `CharacterFrameModeTab6`  `CharacterFrameModeTabs`  `CharacterFramePortrait`  `CharacterFrameRightPaneHost`  `CharacterFrameRightPaneHostStoneBg`  `CharacterFrameRightPaneToggleButton`
- `CharacterFrameRightPaneToggleButtonMixin`  `CharacterFrameSidePaneMixin`  `CharacterFrameTabIndicators`  `CharacterFrameTabIndicatorsLeftTabButton`  `CharacterFrameTabIndicatorsRightTabButton`  `CharacterFrameTitleText`
- `CharacterHandsSlot`  `CharacterHandsSlotCooldown`  `CharacterHandsSlotCount`  `CharacterHandsSlotIconTexture`  `CharacterHandsSlotNormalTexture`  `CharacterHandsSlotPopoutButton`
- `CharacterHandsSlotSearchOverlay`  `CharacterHandsSlotStock`  `CharacterHeadSlot`  `CharacterHeadSlotCooldown`  `CharacterHeadSlotCount`  `CharacterHeadSlotIconTexture`
- `CharacterHeadSlotNormalTexture`  `CharacterHeadSlotPopoutButton`  `CharacterHeadSlotSearchOverlay`  `CharacterHeadSlotStock`  `CharacterLegsSlot`  `CharacterLegsSlotCooldown`
- `CharacterLegsSlotCount`  `CharacterLegsSlotIconTexture`  `CharacterLegsSlotNormalTexture`  `CharacterLegsSlotPopoutButton`  `CharacterLegsSlotSearchOverlay`  `CharacterLegsSlotStock`
- `CharacterLevelText`  `CharacterMainHandSlot`  `CharacterMainHandSlotCooldown`  `CharacterMainHandSlotCount`  `CharacterMainHandSlotIconTexture`  `CharacterMainHandSlotNormalTexture`
- `CharacterMainHandSlotPopoutButton`  `CharacterMainHandSlotSearchOverlay`  `CharacterMainHandSlotStock`  `CharacterMicroButton`  `CharacterMicroButtonMixin`  `CharacterModeTabButtonMixin`
- `CharacterModelFrameBackgroundBotLeft`  `CharacterModelFrameBackgroundBotRight`  `CharacterModelFrameBackgroundTopLeft`  `CharacterModelFrameBackgroundTopRight`  `CharacterModelScene`  `CharacterModelSceneMixin`
- `CharacterNeckSlot`  `CharacterNeckSlotCooldown`  `CharacterNeckSlotCount`  `CharacterNeckSlotIconTexture`  `CharacterNeckSlotNormalTexture`  `CharacterNeckSlotPopoutButton`
- `CharacterNeckSlotSearchOverlay`  `CharacterNeckSlotStock`  `CharacterRangedSlot`  `CharacterRangedSlotCooldown`  `CharacterRangedSlotCount`  `CharacterRangedSlotIconTexture`
- `CharacterRangedSlotNormalTexture`  `CharacterRangedSlotPopoutButton`  `CharacterRangedSlotSearchOverlay`  `CharacterRangedSlotStock`  `CharacterReagentBag0Slot`  `CharacterReagentBag0SlotCount`
- `CharacterReagentBag0SlotIconTexture`  `CharacterReagentBag0SlotNormalTexture`  `CharacterReagentBag0SlotSearchOverlay`  `CharacterReagentBag0SlotStock`  `CharacterReagentBagMixin`  `CharacterSecondaryHandSlot`
- `CharacterSecondaryHandSlotCooldown`  `CharacterSecondaryHandSlotCount`  `CharacterSecondaryHandSlotIconTexture`  `CharacterSecondaryHandSlotNormalTexture`  `CharacterSecondaryHandSlotPopoutButton`  `CharacterSecondaryHandSlotSearchOverlay`
- `CharacterSecondaryHandSlotStock`  `CharacterShirtSlot`  `CharacterShirtSlotCooldown`  `CharacterShirtSlotCount`  `CharacterShirtSlotIconTexture`  `CharacterShirtSlotNormalTexture`
- `CharacterShirtSlotPopoutButton`  `CharacterShirtSlotSearchOverlay`  `CharacterShirtSlotStock`  `CharacterShoulderSlot`  `CharacterShoulderSlotCooldown`  `CharacterShoulderSlotCount`
- `CharacterShoulderSlotIconTexture`  `CharacterShoulderSlotNormalTexture`  `CharacterShoulderSlotPopoutButton`  `CharacterShoulderSlotSearchOverlay`  `CharacterShoulderSlotStock`  `CharacterStatFrameCategoryMixin`
- `CharacterStatFrameCategoryScrollBoxElementMixin`  `CharacterStatFrameMixin`  `CharacterStatFrameScrollBoxBaseElementMixin`  `CharacterStatFrameScrollBoxIconElementMixin`  `CharacterStatsPane`  `CharacterStatsPanePetScrollBox`
- `CharacterStatsPanePetScrollBoxMixin`  `CharacterStatsPaneScrollBox`  `CharacterStatsPaneScrollBoxBaseMixin`  `CharacterStatsPaneScrollBoxMixin`  `CharacterTabardSlot`  `CharacterTabardSlotCooldown`
- `CharacterTabardSlotCount`  `CharacterTabardSlotIconTexture`  `CharacterTabardSlotNormalTexture`  `CharacterTabardSlotPopoutButton`  `CharacterTabardSlotSearchOverlay`  `CharacterTabardSlotStock`
- `CharacterTrinket0Slot`  `CharacterTrinket0SlotCooldown`  `CharacterTrinket0SlotCount`  `CharacterTrinket0SlotIconTexture`  `CharacterTrinket0SlotNormalTexture`  `CharacterTrinket0SlotPopoutButton`
- `CharacterTrinket0SlotSearchOverlay`  `CharacterTrinket0SlotStock`  `CharacterTrinket1Slot`  `CharacterTrinket1SlotCooldown`  `CharacterTrinket1SlotCount`  `CharacterTrinket1SlotIconTexture`
- `CharacterTrinket1SlotNormalTexture`  `CharacterTrinket1SlotPopoutButton`  `CharacterTrinket1SlotSearchOverlay`  `CharacterTrinket1SlotStock`  `CharacterWaistSlot`  `CharacterWaistSlotCooldown`
- `CharacterWaistSlotCount`  `CharacterWaistSlotIconTexture`  `CharacterWaistSlotNormalTexture`  `CharacterWaistSlotPopoutButton`  `CharacterWaistSlotSearchOverlay`  `CharacterWaistSlotStock`
- `CharacterWristSlot`  `CharacterWristSlotCooldown`  `CharacterWristSlotCount`  `CharacterWristSlotIconTexture`  `CharacterWristSlotNormalTexture`  `CharacterWristSlotPopoutButton`
- `CharacterWristSlotSearchOverlay`  `CharacterWristSlotStock`  `ChatAdditionalColors`  `ChatAlertFrame`  `ChatAlertFrameMixin`  `ChatBubbleFont`
- `ChatConfigBackgroundFrame`  `ChatConfigCategoryFrame`  `ChatConfigCategoryFrameButton1`  `ChatConfigCategoryFrameButton1Highlight`  `ChatConfigCategoryFrameButton1NormalText`  `ChatConfigCategoryFrameButton2`
- `ChatConfigCategoryFrameButton2Highlight`  `ChatConfigCategoryFrameButton2NormalText`  `ChatConfigCategoryFrameButton3`  `ChatConfigCategoryFrameButton3Highlight`  `ChatConfigCategoryFrameButton3NormalText`  `ChatConfigCategoryFrameButton4`
- `ChatConfigCategoryFrameButton4Highlight`  `ChatConfigCategoryFrameButton4NormalText`  `ChatConfigCategoryFrameButton5`  `ChatConfigCategoryFrameButton5Highlight`  `ChatConfigCategoryFrameButton5NormalText`  `ChatConfigCategoryFrameButton6`
- `ChatConfigCategoryFrameButton6Highlight`  `ChatConfigCategoryFrameButton6NormalText`  `ChatConfigCategoryFrameButton7`  `ChatConfigCategoryFrameButton7Highlight`  `ChatConfigCategoryFrameButton7NormalText`  `ChatConfigChannelSettings`
- `ChatConfigChannelSettingsLeft`  `ChatConfigChannelSettingsLeftColorHeader`  `ChatConfigChannelSettingsLeftTitle`  `ChatConfigChatSettings`  `ChatConfigChatSettingsLeft`  `ChatConfigChatSettingsLeftCheckbox1`
- `ChatConfigChatSettingsLeftCheckbox10`  `ChatConfigChatSettingsLeftCheckbox10Check`  `ChatConfigChatSettingsLeftCheckbox10CheckText`  `ChatConfigChatSettingsLeftCheckbox10ColorSwatch`  `ChatConfigChatSettingsLeftCheckbox10ColorSwatchSwatchBg`  `ChatConfigChatSettingsLeftCheckbox11`
- `ChatConfigChatSettingsLeftCheckbox11Check`  `ChatConfigChatSettingsLeftCheckbox11CheckText`  `ChatConfigChatSettingsLeftCheckbox11ColorSwatch`  `ChatConfigChatSettingsLeftCheckbox11ColorSwatchSwatchBg`  `ChatConfigChatSettingsLeftCheckbox12`  `ChatConfigChatSettingsLeftCheckbox12Check`
- `ChatConfigChatSettingsLeftCheckbox12CheckText`  `ChatConfigChatSettingsLeftCheckbox12ColorSwatch`  `ChatConfigChatSettingsLeftCheckbox12ColorSwatchSwatchBg`  `ChatConfigChatSettingsLeftCheckbox13`  `ChatConfigChatSettingsLeftCheckbox13Check`  `ChatConfigChatSettingsLeftCheckbox13CheckText`
- `ChatConfigChatSettingsLeftCheckbox13ColorSwatch`  `ChatConfigChatSettingsLeftCheckbox13ColorSwatchSwatchBg`  `ChatConfigChatSettingsLeftCheckbox14`  `ChatConfigChatSettingsLeftCheckbox14Check`  `ChatConfigChatSettingsLeftCheckbox14CheckText`  `ChatConfigChatSettingsLeftCheckbox14ColorSwatch`
- `ChatConfigChatSettingsLeftCheckbox14ColorSwatchSwatchBg`  `ChatConfigChatSettingsLeftCheckbox15`  `ChatConfigChatSettingsLeftCheckbox15Check`  `ChatConfigChatSettingsLeftCheckbox15CheckText`  `ChatConfigChatSettingsLeftCheckbox15ColorSwatch`  `ChatConfigChatSettingsLeftCheckbox15ColorSwatchSwatchBg`
- `ChatConfigChatSettingsLeftCheckbox16`  `ChatConfigChatSettingsLeftCheckbox16Check`  `ChatConfigChatSettingsLeftCheckbox16CheckText`  `ChatConfigChatSettingsLeftCheckbox16ColorSwatch`  `ChatConfigChatSettingsLeftCheckbox16ColorSwatchSwatchBg`  `ChatConfigChatSettingsLeftCheckbox17`
- `ChatConfigChatSettingsLeftCheckbox17Check`  `ChatConfigChatSettingsLeftCheckbox17CheckText`  `ChatConfigChatSettingsLeftCheckbox17ColorSwatch`  `ChatConfigChatSettingsLeftCheckbox17ColorSwatchSwatchBg`  `ChatConfigChatSettingsLeftCheckbox1Check`  `ChatConfigChatSettingsLeftCheckbox1CheckText`
- `ChatConfigChatSettingsLeftCheckbox1ColorSwatch`  `ChatConfigChatSettingsLeftCheckbox1ColorSwatchSwatchBg`  `ChatConfigChatSettingsLeftCheckbox2`  `ChatConfigChatSettingsLeftCheckbox2Check`  `ChatConfigChatSettingsLeftCheckbox2CheckText`  `ChatConfigChatSettingsLeftCheckbox2ColorSwatch`
- `ChatConfigChatSettingsLeftCheckbox2ColorSwatchSwatchBg`  `ChatConfigChatSettingsLeftCheckbox3`  `ChatConfigChatSettingsLeftCheckbox3Check`  `ChatConfigChatSettingsLeftCheckbox3CheckText`  `ChatConfigChatSettingsLeftCheckbox3ColorSwatch`  `ChatConfigChatSettingsLeftCheckbox3ColorSwatchSwatchBg`
- `ChatConfigChatSettingsLeftCheckbox4`  `ChatConfigChatSettingsLeftCheckbox4Check`  `ChatConfigChatSettingsLeftCheckbox4CheckText`  `ChatConfigChatSettingsLeftCheckbox4ColorSwatch`  `ChatConfigChatSettingsLeftCheckbox4ColorSwatchSwatchBg`  `ChatConfigChatSettingsLeftCheckbox5`
- `ChatConfigChatSettingsLeftCheckbox5Check`  `ChatConfigChatSettingsLeftCheckbox5CheckText`  `ChatConfigChatSettingsLeftCheckbox5ColorSwatch`  `ChatConfigChatSettingsLeftCheckbox5ColorSwatchSwatchBg`  `ChatConfigChatSettingsLeftCheckbox6`  `ChatConfigChatSettingsLeftCheckbox6Check`
- `ChatConfigChatSettingsLeftCheckbox6CheckText`  `ChatConfigChatSettingsLeftCheckbox6ColorSwatch`  `ChatConfigChatSettingsLeftCheckbox6ColorSwatchSwatchBg`  `ChatConfigChatSettingsLeftCheckbox7`  `ChatConfigChatSettingsLeftCheckbox7Check`  `ChatConfigChatSettingsLeftCheckbox7CheckText`
- `ChatConfigChatSettingsLeftCheckbox7ColorSwatch`  `ChatConfigChatSettingsLeftCheckbox7ColorSwatchSwatchBg`  `ChatConfigChatSettingsLeftCheckbox8`  `ChatConfigChatSettingsLeftCheckbox8Check`  `ChatConfigChatSettingsLeftCheckbox8CheckText`  `ChatConfigChatSettingsLeftCheckbox8ColorSwatch`
- `ChatConfigChatSettingsLeftCheckbox8ColorSwatchSwatchBg`  `ChatConfigChatSettingsLeftCheckbox9`  `ChatConfigChatSettingsLeftCheckbox9Check`  `ChatConfigChatSettingsLeftCheckbox9CheckText`  `ChatConfigChatSettingsLeftCheckbox9ColorSwatch`  `ChatConfigChatSettingsLeftCheckbox9ColorSwatchSwatchBg`
- `ChatConfigChatSettingsLeftColorHeader`  `ChatConfigChatSettingsLeftTitle`  `ChatConfigCombatSettings`  `ChatConfigCombatSettingsFilters`  `ChatConfigCombatSettingsFiltersAddFilterButton`  `ChatConfigCombatSettingsFiltersAddFilterButtonText`
- `ChatConfigCombatSettingsFiltersCopyFilterButton`  `ChatConfigCombatSettingsFiltersCopyFilterButtonText`  `ChatConfigCombatSettingsFiltersDeleteButton`  `ChatConfigCombatSettingsFiltersDeleteButtonText`  `ChatConfigFrame`  `ChatConfigFrameCancelButton`
- `ChatConfigFrameCancelButtonText`  `ChatConfigFrameChatTabManager`  `ChatConfigFrameChatTabManagerGlow`  `ChatConfigFrameDefaultButton`  `ChatConfigFrameDefaultButtonText`  `ChatConfigFrameOkayButton`
- `ChatConfigFrameOkayButtonText`  `ChatConfigFrameRedockButton`  `ChatConfigFrameRedockButtonText`  `ChatConfigFrameTabManagerMixin`  `ChatConfigMoveFilterDownButton`  `ChatConfigMoveFilterUpButton`
- `ChatConfigOtherSettings`  `ChatConfigOtherSettingsAdditionalColors`  `ChatConfigOtherSettingsAdditionalColorsSwatch1`  `ChatConfigOtherSettingsAdditionalColorsSwatch1ColorSwatch`  `ChatConfigOtherSettingsAdditionalColorsSwatch1ColorSwatchNormalTexture`  `ChatConfigOtherSettingsAdditionalColorsSwatch1ColorSwatchSwatchBg`
- `ChatConfigOtherSettingsAdditionalColorsSwatch1Text`  `ChatConfigOtherSettingsAdditionalColorsTitle`  `ChatConfigOtherSettingsCombat`  `ChatConfigOtherSettingsCombatCheckbox1`  `ChatConfigOtherSettingsCombatCheckbox10`  `ChatConfigOtherSettingsCombatCheckbox10Check`
- `ChatConfigOtherSettingsCombatCheckbox10CheckText`  `ChatConfigOtherSettingsCombatCheckbox10ColorSwatch`  `ChatConfigOtherSettingsCombatCheckbox10ColorSwatchSwatchBg`  `ChatConfigOtherSettingsCombatCheckbox11`  `ChatConfigOtherSettingsCombatCheckbox11Check`  `ChatConfigOtherSettingsCombatCheckbox11CheckText`
- `ChatConfigOtherSettingsCombatCheckbox11ColorSwatch`  `ChatConfigOtherSettingsCombatCheckbox11ColorSwatchSwatchBg`  `ChatConfigOtherSettingsCombatCheckbox1Check`  `ChatConfigOtherSettingsCombatCheckbox1CheckText`  `ChatConfigOtherSettingsCombatCheckbox1ColorSwatch`  `ChatConfigOtherSettingsCombatCheckbox1ColorSwatchSwatchBg`
- `ChatConfigOtherSettingsCombatCheckbox2`  `ChatConfigOtherSettingsCombatCheckbox2Check`  `ChatConfigOtherSettingsCombatCheckbox2CheckText`  `ChatConfigOtherSettingsCombatCheckbox2ColorSwatch`  `ChatConfigOtherSettingsCombatCheckbox2ColorSwatchSwatchBg`  `ChatConfigOtherSettingsCombatCheckbox3`
- `ChatConfigOtherSettingsCombatCheckbox3Check`  `ChatConfigOtherSettingsCombatCheckbox3CheckText`  `ChatConfigOtherSettingsCombatCheckbox3ColorSwatch`  `ChatConfigOtherSettingsCombatCheckbox3ColorSwatchSwatchBg`  `ChatConfigOtherSettingsCombatCheckbox4`  `ChatConfigOtherSettingsCombatCheckbox4Check`
- `ChatConfigOtherSettingsCombatCheckbox4CheckText`  `ChatConfigOtherSettingsCombatCheckbox4ColorSwatch`  `ChatConfigOtherSettingsCombatCheckbox4ColorSwatchSwatchBg`  `ChatConfigOtherSettingsCombatCheckbox5`  `ChatConfigOtherSettingsCombatCheckbox5Check`  `ChatConfigOtherSettingsCombatCheckbox5CheckText`
- `ChatConfigOtherSettingsCombatCheckbox5ColorSwatch`  `ChatConfigOtherSettingsCombatCheckbox5ColorSwatchSwatchBg`  `ChatConfigOtherSettingsCombatCheckbox6`  `ChatConfigOtherSettingsCombatCheckbox6Check`  `ChatConfigOtherSettingsCombatCheckbox6CheckText`  `ChatConfigOtherSettingsCombatCheckbox6ColorSwatch`
- `ChatConfigOtherSettingsCombatCheckbox6ColorSwatchSwatchBg`  `ChatConfigOtherSettingsCombatCheckbox7`  `ChatConfigOtherSettingsCombatCheckbox7Check`  `ChatConfigOtherSettingsCombatCheckbox7CheckText`  `ChatConfigOtherSettingsCombatCheckbox7ColorSwatch`  `ChatConfigOtherSettingsCombatCheckbox7ColorSwatchSwatchBg`
- `ChatConfigOtherSettingsCombatCheckbox8`  `ChatConfigOtherSettingsCombatCheckbox8Check`  `ChatConfigOtherSettingsCombatCheckbox8CheckText`  `ChatConfigOtherSettingsCombatCheckbox8ColorSwatch`  `ChatConfigOtherSettingsCombatCheckbox8ColorSwatchSwatchBg`  `ChatConfigOtherSettingsCombatCheckbox9`
- `ChatConfigOtherSettingsCombatCheckbox9Check`  `ChatConfigOtherSettingsCombatCheckbox9CheckText`  `ChatConfigOtherSettingsCombatCheckbox9ColorSwatch`  `ChatConfigOtherSettingsCombatCheckbox9ColorSwatchSwatchBg`  `ChatConfigOtherSettingsCombatTitle`  `ChatConfigOtherSettingsCreature`
- `ChatConfigOtherSettingsCreatureCheckbox1`  `ChatConfigOtherSettingsCreatureCheckbox1Check`  `ChatConfigOtherSettingsCreatureCheckbox1CheckText`  `ChatConfigOtherSettingsCreatureCheckbox1ColorSwatch`  `ChatConfigOtherSettingsCreatureCheckbox1ColorSwatchSwatchBg`  `ChatConfigOtherSettingsCreatureCheckbox2`
- `ChatConfigOtherSettingsCreatureCheckbox2Check`  `ChatConfigOtherSettingsCreatureCheckbox2CheckText`  `ChatConfigOtherSettingsCreatureCheckbox2ColorSwatch`  `ChatConfigOtherSettingsCreatureCheckbox2ColorSwatchSwatchBg`  `ChatConfigOtherSettingsCreatureCheckbox3`  `ChatConfigOtherSettingsCreatureCheckbox3Check`
- `ChatConfigOtherSettingsCreatureCheckbox3CheckText`  `ChatConfigOtherSettingsCreatureCheckbox3ColorSwatch`  `ChatConfigOtherSettingsCreatureCheckbox3ColorSwatchSwatchBg`  `ChatConfigOtherSettingsCreatureCheckbox4`  `ChatConfigOtherSettingsCreatureCheckbox4Check`  `ChatConfigOtherSettingsCreatureCheckbox4CheckText`
- `ChatConfigOtherSettingsCreatureCheckbox4ColorSwatch`  `ChatConfigOtherSettingsCreatureCheckbox4ColorSwatchSwatchBg`  `ChatConfigOtherSettingsCreatureCheckbox5`  `ChatConfigOtherSettingsCreatureCheckbox5Check`  `ChatConfigOtherSettingsCreatureCheckbox5CheckText`  `ChatConfigOtherSettingsCreatureCheckbox5ColorSwatch`
- `ChatConfigOtherSettingsCreatureCheckbox5ColorSwatchSwatchBg`  `ChatConfigOtherSettingsCreatureCheckbox6`  `ChatConfigOtherSettingsCreatureCheckbox6Check`  `ChatConfigOtherSettingsCreatureCheckbox6CheckText`  `ChatConfigOtherSettingsCreatureCheckbox6ColorSwatch`  `ChatConfigOtherSettingsCreatureCheckbox6ColorSwatchSwatchBg`
- `ChatConfigOtherSettingsCreatureTitle`  `ChatConfigOtherSettingsPVP`  `ChatConfigOtherSettingsPVPCheckbox1`  `ChatConfigOtherSettingsPVPCheckbox1Check`  `ChatConfigOtherSettingsPVPCheckbox1CheckText`  `ChatConfigOtherSettingsPVPCheckbox1ColorSwatch`
- `ChatConfigOtherSettingsPVPCheckbox1ColorSwatchSwatchBg`  `ChatConfigOtherSettingsPVPCheckbox2`  `ChatConfigOtherSettingsPVPCheckbox2Check`  `ChatConfigOtherSettingsPVPCheckbox2CheckText`  `ChatConfigOtherSettingsPVPCheckbox2ColorSwatch`  `ChatConfigOtherSettingsPVPCheckbox2ColorSwatchSwatchBg`
- `ChatConfigOtherSettingsPVPCheckbox3`  `ChatConfigOtherSettingsPVPCheckbox3Check`  `ChatConfigOtherSettingsPVPCheckbox3CheckText`  `ChatConfigOtherSettingsPVPCheckbox3ColorSwatch`  `ChatConfigOtherSettingsPVPCheckbox3ColorSwatchSwatchBg`  `ChatConfigOtherSettingsPVPTitle`
- `ChatConfigOtherSettingsSystem`  `ChatConfigOtherSettingsSystemCheckbox1`  `ChatConfigOtherSettingsSystemCheckbox1Check`  `ChatConfigOtherSettingsSystemCheckbox1CheckText`  `ChatConfigOtherSettingsSystemCheckbox1ColorSwatch`  `ChatConfigOtherSettingsSystemCheckbox1ColorSwatchSwatchBg`
- `ChatConfigOtherSettingsSystemCheckbox2`  `ChatConfigOtherSettingsSystemCheckbox2Check`  `ChatConfigOtherSettingsSystemCheckbox2CheckText`  `ChatConfigOtherSettingsSystemCheckbox2ColorSwatch`  `ChatConfigOtherSettingsSystemCheckbox2ColorSwatchSwatchBg`  `ChatConfigOtherSettingsSystemCheckbox3`
- `ChatConfigOtherSettingsSystemCheckbox3Check`  `ChatConfigOtherSettingsSystemCheckbox3CheckText`  `ChatConfigOtherSettingsSystemCheckbox3ColorSwatch`  `ChatConfigOtherSettingsSystemCheckbox3ColorSwatchSwatchBg`  `ChatConfigOtherSettingsSystemCheckbox4`  `ChatConfigOtherSettingsSystemCheckbox4Check`
- `ChatConfigOtherSettingsSystemCheckbox4CheckText`  `ChatConfigOtherSettingsSystemCheckbox4ColorSwatch`  `ChatConfigOtherSettingsSystemCheckbox4ColorSwatchSwatchBg`  `ChatConfigOtherSettingsSystemCheckbox5`  `ChatConfigOtherSettingsSystemCheckbox5Check`  `ChatConfigOtherSettingsSystemCheckbox5CheckText`
- `ChatConfigOtherSettingsSystemCheckbox5ColorSwatch`  `ChatConfigOtherSettingsSystemCheckbox5ColorSwatchSwatchBg`  `ChatConfigOtherSettingsSystemCheckbox6`  `ChatConfigOtherSettingsSystemCheckbox6Check`  `ChatConfigOtherSettingsSystemCheckbox6CheckText`  `ChatConfigOtherSettingsSystemCheckbox6ColorSwatch`
- `ChatConfigOtherSettingsSystemCheckbox6ColorSwatchSwatchBg`  `ChatConfigOtherSettingsSystemCheckbox7`  `ChatConfigOtherSettingsSystemCheckbox7Check`  `ChatConfigOtherSettingsSystemCheckbox7CheckText`  `ChatConfigOtherSettingsSystemCheckbox7ColorSwatch`  `ChatConfigOtherSettingsSystemCheckbox7ColorSwatchSwatchBg`
- `ChatConfigOtherSettingsSystemCheckbox8`  `ChatConfigOtherSettingsSystemCheckbox8Check`  `ChatConfigOtherSettingsSystemCheckbox8CheckText`  `ChatConfigOtherSettingsSystemCheckbox8ColorSwatch`  `ChatConfigOtherSettingsSystemCheckbox8ColorSwatchSwatchBg`  `ChatConfigOtherSettingsSystemTitle`
- `ChatConfigTextToSpeechChannelSettings`  `ChatConfigTextToSpeechChannelSettingsLeft`  `ChatConfigTextToSpeechChannelSettingsLeftCheckbox1`  `ChatConfigTextToSpeechChannelSettingsLeftCheckbox1Check`  `ChatConfigTextToSpeechChannelSettingsLeftCheckbox1CheckText`  `ChatConfigTextToSpeechChannelSettingsLeftCheckbox2`
- `ChatConfigTextToSpeechChannelSettingsLeftCheckbox2Check`  `ChatConfigTextToSpeechChannelSettingsLeftCheckbox2CheckText`  `ChatConfigTextToSpeechChannelSettingsLeftCheckbox3`  `ChatConfigTextToSpeechChannelSettingsLeftCheckbox3Check`  `ChatConfigTextToSpeechChannelSettingsLeftCheckbox3CheckText`  `ChatConfigTextToSpeechChannelSettingsLeftCheckbox4`
- `ChatConfigTextToSpeechChannelSettingsLeftCheckbox4Check`  `ChatConfigTextToSpeechChannelSettingsLeftCheckbox4CheckText`  `ChatConfigTextToSpeechChannelSettingsLeftTitle`  `ChatConfigTextToSpeechMessageSettings`  `ChatConfigTextToSpeechMessageSettingsCheckbox1`  `ChatConfigTextToSpeechMessageSettingsCheckbox10`
- `ChatConfigTextToSpeechMessageSettingsCheckbox11`  `ChatConfigTextToSpeechMessageSettingsCheckbox12`  `ChatConfigTextToSpeechMessageSettingsCheckbox13`  `ChatConfigTextToSpeechMessageSettingsCheckbox14`  `ChatConfigTextToSpeechMessageSettingsCheckbox15`  `ChatConfigTextToSpeechMessageSettingsCheckbox16`
- `ChatConfigTextToSpeechMessageSettingsCheckbox17`  `ChatConfigTextToSpeechMessageSettingsCheckbox18`  `ChatConfigTextToSpeechMessageSettingsCheckbox19`  `ChatConfigTextToSpeechMessageSettingsCheckbox2`  `ChatConfigTextToSpeechMessageSettingsCheckbox20`  `ChatConfigTextToSpeechMessageSettingsCheckbox21`
- `ChatConfigTextToSpeechMessageSettingsCheckbox22`  `ChatConfigTextToSpeechMessageSettingsCheckbox23`  `ChatConfigTextToSpeechMessageSettingsCheckbox24`  `ChatConfigTextToSpeechMessageSettingsCheckbox25`  `ChatConfigTextToSpeechMessageSettingsCheckbox26`  `ChatConfigTextToSpeechMessageSettingsCheckbox27`
- `ChatConfigTextToSpeechMessageSettingsCheckbox28`  `ChatConfigTextToSpeechMessageSettingsCheckbox3`  `ChatConfigTextToSpeechMessageSettingsCheckbox4`  `ChatConfigTextToSpeechMessageSettingsCheckbox5`  `ChatConfigTextToSpeechMessageSettingsCheckbox6`  `ChatConfigTextToSpeechMessageSettingsCheckbox7`
- `ChatConfigTextToSpeechMessageSettingsCheckbox8`  `ChatConfigTextToSpeechMessageSettingsCheckbox9`  `ChatConfigTextToSpeechMessageSettingsScroll`  `ChatConfigTextToSpeechSettings`  `ChatConfigUtil`  `ChatConfigWideCheckboxManagerMixin`
- `ChatConfigWideCheckboxMixin`  `ChatConfigWideCheckboxState`  `ChatFontNormal`  `ChatFontSmall`  `ChatFrame1`  `ChatFrame10`
- `ChatFrame10Background`  `ChatFrame10BottomLeftTexture`  `ChatFrame10BottomRightTexture`  `ChatFrame10BottomTexture`  `ChatFrame10ButtonFrame`  `ChatFrame10ButtonFrameBackground`
- `ChatFrame10ButtonFrameBottomLeftTexture`  `ChatFrame10ButtonFrameBottomRightTexture`  `ChatFrame10ButtonFrameBottomTexture`  `ChatFrame10ButtonFrameLeftTexture`  `ChatFrame10ButtonFrameMinimizeButton`  `ChatFrame10ButtonFrameRightTexture`
- `ChatFrame10ButtonFrameTopLeftTexture`  `ChatFrame10ButtonFrameTopRightTexture`  `ChatFrame10ButtonFrameTopTexture`  `ChatFrame10ClickAnywhereButton`  `ChatFrame10EditBox`  `ChatFrame10EditBoxFocusLeft`
- `ChatFrame10EditBoxFocusMid`  `ChatFrame10EditBoxFocusRight`  `ChatFrame10EditBoxHeader`  `ChatFrame10EditBoxHeaderSuffix`  `ChatFrame10EditBoxLanguage`  `ChatFrame10EditBoxLeft`
- `ChatFrame10EditBoxMid`  `ChatFrame10EditBoxNewcomerHint`  `ChatFrame10EditBoxPrompt`  `ChatFrame10EditBoxRight`  `ChatFrame10LeftTexture`  `ChatFrame10ResizeButton`
- `ChatFrame10RightTexture`  `ChatFrame10Tab`  `ChatFrame10TabFlash`  `ChatFrame10TabGlow`  `ChatFrame10TopLeftTexture`  `ChatFrame10TopRightTexture`
- `ChatFrame10TopTexture`  `ChatFrame1Background`  `ChatFrame1BottomLeftTexture`  `ChatFrame1BottomRightTexture`  `ChatFrame1BottomTexture`  `ChatFrame1ButtonFrame`
- `ChatFrame1ButtonFrameBackground`  `ChatFrame1ButtonFrameBottomLeftTexture`  `ChatFrame1ButtonFrameBottomRightTexture`  `ChatFrame1ButtonFrameBottomTexture`  `ChatFrame1ButtonFrameLeftTexture`  `ChatFrame1ButtonFrameMinimizeButton`
- `ChatFrame1ButtonFrameRightTexture`  `ChatFrame1ButtonFrameTopLeftTexture`  `ChatFrame1ButtonFrameTopRightTexture`  `ChatFrame1ButtonFrameTopTexture`  `ChatFrame1ClickAnywhereButton`  `ChatFrame1EditBox`
- `ChatFrame1EditBoxFocusLeft`  `ChatFrame1EditBoxFocusMid`  `ChatFrame1EditBoxFocusRight`  `ChatFrame1EditBoxHeader`  `ChatFrame1EditBoxHeaderSuffix`  `ChatFrame1EditBoxLanguage`
- `ChatFrame1EditBoxLeft`  `ChatFrame1EditBoxMid`  `ChatFrame1EditBoxNewcomerHint`  `ChatFrame1EditBoxPrompt`  `ChatFrame1EditBoxRight`  `ChatFrame1LeftTexture`
- `ChatFrame1ResizeButton`  `ChatFrame1RightTexture`  `ChatFrame1Tab`  `ChatFrame1TabFlash`  `ChatFrame1TabGlow`  `ChatFrame1TopLeftTexture`
- `ChatFrame1TopRightTexture`  `ChatFrame1TopTexture`  `ChatFrame2`  `ChatFrame2Background`  `ChatFrame2BottomLeftTexture`  `ChatFrame2BottomRightTexture`
- `ChatFrame2BottomTexture`  `ChatFrame2ButtonFrame`  `ChatFrame2ButtonFrameBackground`  `ChatFrame2ButtonFrameBottomLeftTexture`  `ChatFrame2ButtonFrameBottomRightTexture`  `ChatFrame2ButtonFrameBottomTexture`
- `ChatFrame2ButtonFrameLeftTexture`  `ChatFrame2ButtonFrameMinimizeButton`  `ChatFrame2ButtonFrameRightTexture`  `ChatFrame2ButtonFrameTopLeftTexture`  `ChatFrame2ButtonFrameTopRightTexture`  `ChatFrame2ButtonFrameTopTexture`
- `ChatFrame2ClickAnywhereButton`  `ChatFrame2EditBox`  `ChatFrame2EditBoxFocusLeft`  `ChatFrame2EditBoxFocusMid`  `ChatFrame2EditBoxFocusRight`  `ChatFrame2EditBoxHeader`
- `ChatFrame2EditBoxHeaderSuffix`  `ChatFrame2EditBoxLanguage`  `ChatFrame2EditBoxLeft`  `ChatFrame2EditBoxMid`  `ChatFrame2EditBoxNewcomerHint`  `ChatFrame2EditBoxPrompt`
- `ChatFrame2EditBoxRight`  `ChatFrame2LeftTexture`  `ChatFrame2ResizeButton`  `ChatFrame2RightTexture`  `ChatFrame2Tab`  `ChatFrame2TabFlash`
- `ChatFrame2TabGlow`  `ChatFrame2TopLeftTexture`  `ChatFrame2TopRightTexture`  `ChatFrame2TopTexture`  `ChatFrame3`  `ChatFrame3Background`
- `ChatFrame3BottomLeftTexture`  `ChatFrame3BottomRightTexture`  `ChatFrame3BottomTexture`  `ChatFrame3ButtonFrame`  `ChatFrame3ButtonFrameBackground`  `ChatFrame3ButtonFrameBottomLeftTexture`
- `ChatFrame3ButtonFrameBottomRightTexture`  `ChatFrame3ButtonFrameBottomTexture`  `ChatFrame3ButtonFrameLeftTexture`  `ChatFrame3ButtonFrameMinimizeButton`  `ChatFrame3ButtonFrameRightTexture`  `ChatFrame3ButtonFrameTopLeftTexture`
- `ChatFrame3ButtonFrameTopRightTexture`  `ChatFrame3ButtonFrameTopTexture`  `ChatFrame3ClickAnywhereButton`  `ChatFrame3EditBox`  `ChatFrame3EditBoxFocusLeft`  `ChatFrame3EditBoxFocusMid`
- `ChatFrame3EditBoxFocusRight`  `ChatFrame3EditBoxHeader`  `ChatFrame3EditBoxHeaderSuffix`  `ChatFrame3EditBoxLanguage`  `ChatFrame3EditBoxLeft`  `ChatFrame3EditBoxMid`
- `ChatFrame3EditBoxNewcomerHint`  `ChatFrame3EditBoxPrompt`  `ChatFrame3EditBoxRight`  `ChatFrame3LeftTexture`  `ChatFrame3ResizeButton`  `ChatFrame3RightTexture`
- `ChatFrame3Tab`  `ChatFrame3TabFlash`  `ChatFrame3TabGlow`  `ChatFrame3TopLeftTexture`  `ChatFrame3TopRightTexture`  `ChatFrame3TopTexture`
- `ChatFrame4`  `ChatFrame4Background`  `ChatFrame4BottomLeftTexture`  `ChatFrame4BottomRightTexture`  `ChatFrame4BottomTexture`  `ChatFrame4ButtonFrame`
- `ChatFrame4ButtonFrameBackground`  `ChatFrame4ButtonFrameBottomLeftTexture`  `ChatFrame4ButtonFrameBottomRightTexture`  `ChatFrame4ButtonFrameBottomTexture`  `ChatFrame4ButtonFrameLeftTexture`  `ChatFrame4ButtonFrameMinimizeButton`
- `ChatFrame4ButtonFrameRightTexture`  `ChatFrame4ButtonFrameTopLeftTexture`  `ChatFrame4ButtonFrameTopRightTexture`  `ChatFrame4ButtonFrameTopTexture`  `ChatFrame4ClickAnywhereButton`  `ChatFrame4EditBox`
- `ChatFrame4EditBoxFocusLeft`  `ChatFrame4EditBoxFocusMid`  `ChatFrame4EditBoxFocusRight`  `ChatFrame4EditBoxHeader`  `ChatFrame4EditBoxHeaderSuffix`  `ChatFrame4EditBoxLanguage`
- `ChatFrame4EditBoxLeft`  `ChatFrame4EditBoxMid`  `ChatFrame4EditBoxNewcomerHint`  `ChatFrame4EditBoxPrompt`  `ChatFrame4EditBoxRight`  `ChatFrame4LeftTexture`
- `ChatFrame4ResizeButton`  `ChatFrame4RightTexture`  `ChatFrame4Tab`  `ChatFrame4TabFlash`  `ChatFrame4TabGlow`  `ChatFrame4TopLeftTexture`
- `ChatFrame4TopRightTexture`  `ChatFrame4TopTexture`  `ChatFrame5`  `ChatFrame5Background`  `ChatFrame5BottomLeftTexture`  `ChatFrame5BottomRightTexture`
- `ChatFrame5BottomTexture`  `ChatFrame5ButtonFrame`  `ChatFrame5ButtonFrameBackground`  `ChatFrame5ButtonFrameBottomLeftTexture`  `ChatFrame5ButtonFrameBottomRightTexture`  `ChatFrame5ButtonFrameBottomTexture`
- `ChatFrame5ButtonFrameLeftTexture`  `ChatFrame5ButtonFrameMinimizeButton`  `ChatFrame5ButtonFrameRightTexture`  `ChatFrame5ButtonFrameTopLeftTexture`  `ChatFrame5ButtonFrameTopRightTexture`  `ChatFrame5ButtonFrameTopTexture`
- `ChatFrame5ClickAnywhereButton`  `ChatFrame5EditBox`  `ChatFrame5EditBoxFocusLeft`  `ChatFrame5EditBoxFocusMid`  `ChatFrame5EditBoxFocusRight`  `ChatFrame5EditBoxHeader`
- `ChatFrame5EditBoxHeaderSuffix`  `ChatFrame5EditBoxLanguage`  `ChatFrame5EditBoxLeft`  `ChatFrame5EditBoxMid`  `ChatFrame5EditBoxNewcomerHint`  `ChatFrame5EditBoxPrompt`
- `ChatFrame5EditBoxRight`  `ChatFrame5LeftTexture`  `ChatFrame5ResizeButton`  `ChatFrame5RightTexture`  `ChatFrame5Tab`  `ChatFrame5TabFlash`
- `ChatFrame5TabGlow`  `ChatFrame5TopLeftTexture`  `ChatFrame5TopRightTexture`  `ChatFrame5TopTexture`  `ChatFrame6`  `ChatFrame6Background`
- `ChatFrame6BottomLeftTexture`  `ChatFrame6BottomRightTexture`  `ChatFrame6BottomTexture`  `ChatFrame6ButtonFrame`  `ChatFrame6ButtonFrameBackground`  `ChatFrame6ButtonFrameBottomLeftTexture`
- `ChatFrame6ButtonFrameBottomRightTexture`  `ChatFrame6ButtonFrameBottomTexture`  `ChatFrame6ButtonFrameLeftTexture`  `ChatFrame6ButtonFrameMinimizeButton`  `ChatFrame6ButtonFrameRightTexture`  `ChatFrame6ButtonFrameTopLeftTexture`
- `ChatFrame6ButtonFrameTopRightTexture`  `ChatFrame6ButtonFrameTopTexture`  `ChatFrame6ClickAnywhereButton`  `ChatFrame6EditBox`  `ChatFrame6EditBoxFocusLeft`  `ChatFrame6EditBoxFocusMid`
- `ChatFrame6EditBoxFocusRight`  `ChatFrame6EditBoxHeader`  `ChatFrame6EditBoxHeaderSuffix`  `ChatFrame6EditBoxLanguage`  `ChatFrame6EditBoxLeft`  `ChatFrame6EditBoxMid`
- `ChatFrame6EditBoxNewcomerHint`  `ChatFrame6EditBoxPrompt`  `ChatFrame6EditBoxRight`  `ChatFrame6LeftTexture`  `ChatFrame6ResizeButton`  `ChatFrame6RightTexture`
- `ChatFrame6Tab`  `ChatFrame6TabFlash`  `ChatFrame6TabGlow`  `ChatFrame6TopLeftTexture`  `ChatFrame6TopRightTexture`  `ChatFrame6TopTexture`
- `ChatFrame7`  `ChatFrame7Background`  `ChatFrame7BottomLeftTexture`  `ChatFrame7BottomRightTexture`  `ChatFrame7BottomTexture`  `ChatFrame7ButtonFrame`
- `ChatFrame7ButtonFrameBackground`  `ChatFrame7ButtonFrameBottomLeftTexture`  `ChatFrame7ButtonFrameBottomRightTexture`  `ChatFrame7ButtonFrameBottomTexture`  `ChatFrame7ButtonFrameLeftTexture`  `ChatFrame7ButtonFrameMinimizeButton`
- `ChatFrame7ButtonFrameRightTexture`  `ChatFrame7ButtonFrameTopLeftTexture`  `ChatFrame7ButtonFrameTopRightTexture`  `ChatFrame7ButtonFrameTopTexture`  `ChatFrame7ClickAnywhereButton`  `ChatFrame7EditBox`
- `ChatFrame7EditBoxFocusLeft`  `ChatFrame7EditBoxFocusMid`  `ChatFrame7EditBoxFocusRight`  `ChatFrame7EditBoxHeader`  `ChatFrame7EditBoxHeaderSuffix`  `ChatFrame7EditBoxLanguage`
- `ChatFrame7EditBoxLeft`  `ChatFrame7EditBoxMid`  `ChatFrame7EditBoxNewcomerHint`  `ChatFrame7EditBoxPrompt`  `ChatFrame7EditBoxRight`  `ChatFrame7LeftTexture`
- `ChatFrame7ResizeButton`  `ChatFrame7RightTexture`  `ChatFrame7Tab`  `ChatFrame7TabFlash`  `ChatFrame7TabGlow`  `ChatFrame7TopLeftTexture`
- `ChatFrame7TopRightTexture`  `ChatFrame7TopTexture`  `ChatFrame8`  `ChatFrame8Background`  `ChatFrame8BottomLeftTexture`  `ChatFrame8BottomRightTexture`
- `ChatFrame8BottomTexture`  `ChatFrame8ButtonFrame`  `ChatFrame8ButtonFrameBackground`  `ChatFrame8ButtonFrameBottomLeftTexture`  `ChatFrame8ButtonFrameBottomRightTexture`  `ChatFrame8ButtonFrameBottomTexture`
- `ChatFrame8ButtonFrameLeftTexture`  `ChatFrame8ButtonFrameMinimizeButton`  `ChatFrame8ButtonFrameRightTexture`  `ChatFrame8ButtonFrameTopLeftTexture`  `ChatFrame8ButtonFrameTopRightTexture`  `ChatFrame8ButtonFrameTopTexture`
- `ChatFrame8ClickAnywhereButton`  `ChatFrame8EditBox`  `ChatFrame8EditBoxFocusLeft`  `ChatFrame8EditBoxFocusMid`  `ChatFrame8EditBoxFocusRight`  `ChatFrame8EditBoxHeader`
- `ChatFrame8EditBoxHeaderSuffix`  `ChatFrame8EditBoxLanguage`  `ChatFrame8EditBoxLeft`  `ChatFrame8EditBoxMid`  `ChatFrame8EditBoxNewcomerHint`  `ChatFrame8EditBoxPrompt`
- `ChatFrame8EditBoxRight`  `ChatFrame8LeftTexture`  `ChatFrame8ResizeButton`  `ChatFrame8RightTexture`  `ChatFrame8Tab`  `ChatFrame8TabFlash`
- `ChatFrame8TabGlow`  `ChatFrame8TopLeftTexture`  `ChatFrame8TopRightTexture`  `ChatFrame8TopTexture`  `ChatFrame9`  `ChatFrame9Background`
- `ChatFrame9BottomLeftTexture`  `ChatFrame9BottomRightTexture`  `ChatFrame9BottomTexture`  `ChatFrame9ButtonFrame`  `ChatFrame9ButtonFrameBackground`  `ChatFrame9ButtonFrameBottomLeftTexture`
- `ChatFrame9ButtonFrameBottomRightTexture`  `ChatFrame9ButtonFrameBottomTexture`  `ChatFrame9ButtonFrameLeftTexture`  `ChatFrame9ButtonFrameMinimizeButton`  `ChatFrame9ButtonFrameRightTexture`  `ChatFrame9ButtonFrameTopLeftTexture`
- `ChatFrame9ButtonFrameTopRightTexture`  `ChatFrame9ButtonFrameTopTexture`  `ChatFrame9ClickAnywhereButton`  `ChatFrame9EditBox`  `ChatFrame9EditBoxFocusLeft`  `ChatFrame9EditBoxFocusMid`
- `ChatFrame9EditBoxFocusRight`  `ChatFrame9EditBoxHeader`  `ChatFrame9EditBoxHeaderSuffix`  `ChatFrame9EditBoxLanguage`  `ChatFrame9EditBoxLeft`  `ChatFrame9EditBoxMid`
- `ChatFrame9EditBoxNewcomerHint`  `ChatFrame9EditBoxPrompt`  `ChatFrame9EditBoxRight`  `ChatFrame9LeftTexture`  `ChatFrame9ResizeButton`  `ChatFrame9RightTexture`
- `ChatFrame9Tab`  `ChatFrame9TabFlash`  `ChatFrame9TabGlow`  `ChatFrame9TopLeftTexture`  `ChatFrame9TopRightTexture`  `ChatFrame9TopTexture`
- `ChatFrameChannelButton`  `ChatFrameConstants`  `ChatFrameEditBoxBaseMixin`  `ChatFrameEditBoxMixin`  `ChatFrameMenuButton`  `ChatFrameMenuButtonMixin`
- `ChatFrameMixin`  `ChatFrameToggleVoiceDeafenButton`  `ChatFrameToggleVoiceMuteButton`  `ChatFrameUtil`  `ChatThrottleLib`  `ChatTypeGroup`
- `ChatTypeGroupInverted`  `ChatTypeInfo`  `ChatWindowTabMixin`  `CinematicFrame`  `CinematicFrameCloseDialog`  `CinematicFrameCloseDialogConfirmButton`
- `CinematicFrameCloseDialogResumeButton`  `CinematicFrameCloseDialogText`  `CircularBufferMixin`  `CircularGiantItemButtonMixin`  `ClassMenu`  `ClassNameplateAlternatePowerBarBaseMixin`
- `ClassNameplateBar`  `ClassNameplateManaBar`  `ClassNameplateManaBarFrame`  `ClassPowerBar`  `ClassResourceBarMixin`  `ClassTalentHelper`
- `ClassTalentSearchMixin`  `Class_AbilityWatcher`  `Class_AcceptQuestWatcher`  `Class_AddHunterTameSpells`  `Class_AddMountToActionBar`  `Class_AddSpellToActionBarService`
- `Class_AssistedHighlight_RPE_Watcher`  `Class_AutoPushSpellWatcher`  `Class_ChangeEquipment`  `Class_ChangeSpec`  `Class_ChangeSpec_NPE`  `Class_Death_MapPrompt`
- `Class_Death_ReleaseCorpse`  `Class_Death_ResurrectPrompt`  `Class_Death_Watcher`  `Class_DragonRidingWatcher`  `Class_Dragonriding_RPE_Watcher`  `Class_DruidFormWatcher`
- `Class_EnhancedCombatTactics`  `Class_EnhancedCombatTactics_Ranged`  `Class_EnhancedCombatTactics_Rogue`  `Class_EnhancedCombatTactics_UseDoTs`  `Class_EnhancedCombatTactics_Warrior`  `Class_EnterHostileZone`
- `Class_EquipProfessionGear`  `Class_EvokerEmpoweredSpellWatcher`  `Class_EvokerEssenceWatcher`  `Class_EvokerLowHealthWatcher`  `Class_FirstProfessionTutorial`  `Class_FirstProfessionWatcher`
- `Class_GossipFrameWatcher`  `Class_HousingSkip`  `Class_HunterStableWatcher`  `Class_HunterTame`  `Class_InteractKeyNoKeybindWatcher`  `Class_InteractKeyWatcher`
- `Class_Interrupt_RPE_Watcher`  `Class_Intro_ApproachQuestGiver`  `Class_Intro_CameraLook`  `Class_Intro_Chat`  `Class_Intro_CombatDummyInRange`  `Class_Intro_CombatTactics`
- `Class_Intro_Interact`  `Class_Intro_KeyboardMouse`  `Class_Intro_MapHighlights`  `Class_Intro_OpenMap`  `Class_Intro_TargetCreatureInRange`  `Class_InventoryWatcher`
- `Class_ItemUpgradeCheckingService`  `Class_LeavePartyPrompt`  `Class_LookingForGroup`  `Class_LootCorpse`  `Class_LootCorpseWatcher`  `Class_LootPointer`
- `Class_LowHealthWatcher`  `Class_MountReceived`  `Class_PerksProgramActivitiesOpenWatcher`  `Class_PerksProgramActivitiesPromptWatcher`  `Class_PerksProgramActivitiesTrackingWatcher`  `Class_PerksProgramFreezeItemWatcher`
- `Class_PerksProgramOverwriteFrozenItemWatcher`  `Class_PerksProgramProductPurchased`  `Class_PerksProgramProductSelectedWatcher`  `Class_ProfessionGearCheckingService`  `Class_ProfessionInventoryWatcher`  `Class_PromptLFG`
- `Class_QuestCompleteHelp`  `Class_QuestRewardChoice`  `Class_SelfHeal`  `Class_StarterTalentWatcher`  `Class_StarterTalentWatcher_NPE`  `Class_StealthWatcher`
- `Class_TabTargetingWatcher`  `Class_TalentPoints`  `Class_TurnInQuestWatcher`  `Class_TutorialBase`  `Class_UI_Watcher`  `Class_UseMinimap`
- `Class_UseMount`  `Class_UseQuestItem`  `Class_UseVendor`  `Class_XPBarWatcher`  `ClearButtonMixin`  `ClickToDragMixin`
- `ClickToZoomDataProviderMixin`  `ClickToZoomDataProvider_LabelMixin`  `ClientSceneVisManager`  `ClientSceneVisManagerMixin`  `ClubFinderApplicantCancelButtonMixin`  `ClubFinderApplicantEntryMixin`
- `ClubFinderApplicantInviteButtonMixin`  `ClubFinderApplicantListMixin`  `ClubFinderCardMixin`  `ClubFinderCheckboxMixin`  `ClubFinderCommunitiesCardMixin`  `ClubFinderCommunitiesCardsBaseMixin`
- `ClubFinderCommunitiesCardsMixin`  `ClubFinderCommunityAndGuildFinderFrame`  `ClubFinderCommunityAndGuildFinderFrameClearButton`  `ClubFinderCommunityAndGuildFinderFrameSearchIcon`  `ClubFinderCommunityAndGuildFinderFrameText`  `ClubFinderDropdownMixin`
- `ClubFinderFilterDropdownMixin`  `ClubFinderGuildAndCommunityMixin`  `ClubFinderGuildCardMixin`  `ClubFinderGuildCardsBaseMixin`  `ClubFinderGuildCardsMixin`  `ClubFinderGuildFinderFrame`
- `ClubFinderGuildFinderFrameClearButton`  `ClubFinderGuildFinderFrameSearchIcon`  `ClubFinderGuildFinderFrameText`  `ClubFinderInvitationsFrameMixin`  `ClubFinderOptionsMixin`  `ClubFinderPendingCommunitiesCardsMixin`
- `ClubFinderPendingGuildCardsMixin`  `ClubFinderRequestToJoinMixin`  `ClubFinderRoleCheckboxMixin`  `ClubFinderRoleMixin`  `ClubFinderSearchButtonMixin`  `ClubFinderSearchEditBoxMixin`
- `ClubFinderTabMixin`  `ClubFocusDropdownMixin`  `ClubLookingForDropdownMixin`  `ClubTicketUtil`  `ClubsFinderJoinClubWarningMixin`  `ClubsRecruitmentDialogMixin`
- `CoinPickupCancelButton`  `CoinPickupCancelButtonText`  `CoinPickupCopperIcon`  `CoinPickupFrame`  `CoinPickupGoldIcon`  `CoinPickupLabel`
- `CoinPickupLeftButton`  `CoinPickupOkayButton`  `CoinPickupOkayButtonText`  `CoinPickupRightButton`  `CoinPickupSilverIcon`  `CoinPickupText`
- `CollapseAndExpandButtonMixin`  `CollapseButtonMixin`  `CollectionMicroButtonMixin`  `CollectionWardrobeUtil`  `CollectionsMicroButton`  `CollectionsUtil`
- `ColorManager`  `ColorMixin`  `ColorPickerFrame`  `ColorPickerFrameMixin`  `ColorPickerFrameText`  `ColorPickerHexBoxMixin`
- `ColorPickerSoftCursor`  `ColorSwatchMixin`  `ColorblindOverrides`  `ColoredProgressBarMixin`  `ColumnDisplayMixin`  `CombatAudioAlertConstants`
- `CombatAudioAlertManager`  `CombatAudioAlertManagerMixin`  `CombatAudioAlertPulseSoundData`  `CombatAudioAlertUtil`  `CombatConfigColors`  `CombatConfigColorsColorize`
- `CombatConfigColorsColorizeDamageNumber`  `CombatConfigColorsColorizeDamageNumberCheck`  `CombatConfigColorsColorizeDamageNumberCheckText`  `CombatConfigColorsColorizeDamageNumberColorSwatch`  `CombatConfigColorsColorizeDamageNumberColorSwatchNormalTexture`  `CombatConfigColorsColorizeDamageNumberColorSwatchSwatchBg`
- `CombatConfigColorsColorizeDamageNumberSchoolColoring`  `CombatConfigColorsColorizeDamageNumberSchoolColoringText`  `CombatConfigColorsColorizeDamageSchool`  `CombatConfigColorsColorizeDamageSchoolCheck`  `CombatConfigColorsColorizeDamageSchoolCheckText`  `CombatConfigColorsColorizeEntireLine`
- `CombatConfigColorsColorizeEntireLineBySource`  `CombatConfigColorsColorizeEntireLineBySourceText`  `CombatConfigColorsColorizeEntireLineByTarget`  `CombatConfigColorsColorizeEntireLineByTargetText`  `CombatConfigColorsColorizeEntireLineCheck`  `CombatConfigColorsColorizeEntireLineCheckText`
- `CombatConfigColorsColorizeSpellNames`  `CombatConfigColorsColorizeSpellNamesCheck`  `CombatConfigColorsColorizeSpellNamesCheckText`  `CombatConfigColorsColorizeSpellNamesColorSwatch`  `CombatConfigColorsColorizeSpellNamesColorSwatchNormalTexture`  `CombatConfigColorsColorizeSpellNamesColorSwatchSwatchBg`
- `CombatConfigColorsColorizeSpellNamesSchoolColoring`  `CombatConfigColorsColorizeSpellNamesSchoolColoringText`  `CombatConfigColorsColorizeUnitName`  `CombatConfigColorsColorizeUnitNameCheck`  `CombatConfigColorsColorizeUnitNameCheckText`  `CombatConfigColorsExampleString1`
- `CombatConfigColorsExampleString2`  `CombatConfigColorsExampleTitle`  `CombatConfigColorsHighlighting`  `CombatConfigColorsHighlightingAbility`  `CombatConfigColorsHighlightingAbilityText`  `CombatConfigColorsHighlightingDamage`
- `CombatConfigColorsHighlightingDamageText`  `CombatConfigColorsHighlightingLine`  `CombatConfigColorsHighlightingLineText`  `CombatConfigColorsHighlightingSchool`  `CombatConfigColorsHighlightingSchoolText`  `CombatConfigColorsHighlightingTitle`
- `CombatConfigColorsUnitColors`  `CombatConfigColorsUnitColorsSwatch1`  `CombatConfigColorsUnitColorsSwatch1ColorSwatch`  `CombatConfigColorsUnitColorsSwatch1ColorSwatchNormalTexture`  `CombatConfigColorsUnitColorsSwatch1ColorSwatchSwatchBg`  `CombatConfigColorsUnitColorsSwatch1Text`
- `CombatConfigColorsUnitColorsSwatch2`  `CombatConfigColorsUnitColorsSwatch2ColorSwatch`  `CombatConfigColorsUnitColorsSwatch2ColorSwatchNormalTexture`  `CombatConfigColorsUnitColorsSwatch2ColorSwatchSwatchBg`  `CombatConfigColorsUnitColorsSwatch2Text`  `CombatConfigColorsUnitColorsSwatch3`
- `CombatConfigColorsUnitColorsSwatch3ColorSwatch`  `CombatConfigColorsUnitColorsSwatch3ColorSwatchNormalTexture`  `CombatConfigColorsUnitColorsSwatch3ColorSwatchSwatchBg`  `CombatConfigColorsUnitColorsSwatch3Text`  `CombatConfigColorsUnitColorsSwatch4`  `CombatConfigColorsUnitColorsSwatch4ColorSwatch`
- `CombatConfigColorsUnitColorsSwatch4ColorSwatchNormalTexture`  `CombatConfigColorsUnitColorsSwatch4ColorSwatchSwatchBg`  `CombatConfigColorsUnitColorsSwatch4Text`  `CombatConfigColorsUnitColorsSwatch5`  `CombatConfigColorsUnitColorsSwatch5ColorSwatch`  `CombatConfigColorsUnitColorsSwatch5ColorSwatchNormalTexture`
- `CombatConfigColorsUnitColorsSwatch5ColorSwatchSwatchBg`  `CombatConfigColorsUnitColorsSwatch5Text`  `CombatConfigColorsUnitColorsSwatch6`  `CombatConfigColorsUnitColorsSwatch6ColorSwatch`  `CombatConfigColorsUnitColorsSwatch6ColorSwatchNormalTexture`  `CombatConfigColorsUnitColorsSwatch6ColorSwatchSwatchBg`
- `CombatConfigColorsUnitColorsSwatch6Text`  `CombatConfigColorsUnitColorsSwatch7`  `CombatConfigColorsUnitColorsSwatch7ColorSwatch`  `CombatConfigColorsUnitColorsSwatch7ColorSwatchNormalTexture`  `CombatConfigColorsUnitColorsSwatch7ColorSwatchSwatchBg`  `CombatConfigColorsUnitColorsSwatch7Text`
- `CombatConfigColorsUnitColorsTitle`  `CombatConfigFormatting`  `CombatConfigFormattingExampleString1`  `CombatConfigFormattingExampleString2`  `CombatConfigFormattingExampleTitle`  `CombatConfigFormattingFullText`
- `CombatConfigFormattingFullTextText`  `CombatConfigFormattingItemNames`  `CombatConfigFormattingItemNamesText`  `CombatConfigFormattingShowBraces`  `CombatConfigFormattingShowBracesText`  `CombatConfigFormattingShowTimeStamp`
- `CombatConfigFormattingShowTimeStampText`  `CombatConfigFormattingSpellNames`  `CombatConfigFormattingSpellNamesText`  `CombatConfigFormattingUnitNames`  `CombatConfigFormattingUnitNamesText`  `CombatConfigMessageSources`
- `CombatConfigMessageSourcesDoneBy`  `CombatConfigMessageSourcesDoneByCheckbox1`  `CombatConfigMessageSourcesDoneByCheckbox1Check`  `CombatConfigMessageSourcesDoneByCheckbox1CheckText`  `CombatConfigMessageSourcesDoneByCheckbox2`  `CombatConfigMessageSourcesDoneByCheckbox2Check`
- `CombatConfigMessageSourcesDoneByCheckbox2CheckText`  `CombatConfigMessageSourcesDoneByCheckbox3`  `CombatConfigMessageSourcesDoneByCheckbox3Check`  `CombatConfigMessageSourcesDoneByCheckbox3CheckText`  `CombatConfigMessageSourcesDoneByCheckbox4`  `CombatConfigMessageSourcesDoneByCheckbox4Check`
- `CombatConfigMessageSourcesDoneByCheckbox4CheckText`  `CombatConfigMessageSourcesDoneByCheckbox5`  `CombatConfigMessageSourcesDoneByCheckbox5Check`  `CombatConfigMessageSourcesDoneByCheckbox5CheckText`  `CombatConfigMessageSourcesDoneByCheckbox6`  `CombatConfigMessageSourcesDoneByCheckbox6Check`
- `CombatConfigMessageSourcesDoneByCheckbox6CheckText`  `CombatConfigMessageSourcesDoneByCheckbox7`  `CombatConfigMessageSourcesDoneByCheckbox7Check`  `CombatConfigMessageSourcesDoneByCheckbox7CheckText`  `CombatConfigMessageSourcesDoneByTitle`  `CombatConfigMessageSourcesDoneTo`
- `CombatConfigMessageSourcesDoneToCheckbox1`  `CombatConfigMessageSourcesDoneToCheckbox1Check`  `CombatConfigMessageSourcesDoneToCheckbox1CheckText`  `CombatConfigMessageSourcesDoneToCheckbox2`  `CombatConfigMessageSourcesDoneToCheckbox2Check`  `CombatConfigMessageSourcesDoneToCheckbox2CheckText`
- `CombatConfigMessageSourcesDoneToCheckbox3`  `CombatConfigMessageSourcesDoneToCheckbox3Check`  `CombatConfigMessageSourcesDoneToCheckbox3CheckText`  `CombatConfigMessageSourcesDoneToCheckbox4`  `CombatConfigMessageSourcesDoneToCheckbox4Check`  `CombatConfigMessageSourcesDoneToCheckbox4CheckText`
- `CombatConfigMessageSourcesDoneToCheckbox5`  `CombatConfigMessageSourcesDoneToCheckbox5Check`  `CombatConfigMessageSourcesDoneToCheckbox5CheckText`  `CombatConfigMessageSourcesDoneToCheckbox6`  `CombatConfigMessageSourcesDoneToCheckbox6Check`  `CombatConfigMessageSourcesDoneToCheckbox6CheckText`
- `CombatConfigMessageSourcesDoneToCheckbox7`  `CombatConfigMessageSourcesDoneToCheckbox7Check`  `CombatConfigMessageSourcesDoneToCheckbox7CheckText`  `CombatConfigMessageSourcesDoneToTitle`  `CombatConfigMessageTypes`  `CombatConfigMessageTypesLeft`
- `CombatConfigMessageTypesLeftCheckbox1`  `CombatConfigMessageTypesLeftCheckbox1Text`  `CombatConfigMessageTypesLeftCheckbox1_1`  `CombatConfigMessageTypesLeftCheckbox1_1Text`  `CombatConfigMessageTypesLeftCheckbox1_2`  `CombatConfigMessageTypesLeftCheckbox1_2Text`
- `CombatConfigMessageTypesLeftCheckbox2`  `CombatConfigMessageTypesLeftCheckbox2Text`  `CombatConfigMessageTypesLeftCheckbox2_1`  `CombatConfigMessageTypesLeftCheckbox2_1Text`  `CombatConfigMessageTypesLeftCheckbox2_2`  `CombatConfigMessageTypesLeftCheckbox2_2Text`
- `CombatConfigMessageTypesLeftCheckbox3`  `CombatConfigMessageTypesLeftCheckbox3Text`  `CombatConfigMessageTypesLeftCheckbox3_1`  `CombatConfigMessageTypesLeftCheckbox3_1Text`  `CombatConfigMessageTypesLeftCheckbox3_2`  `CombatConfigMessageTypesLeftCheckbox3_2Text`
- `CombatConfigMessageTypesLeftCheckbox3_3`  `CombatConfigMessageTypesLeftCheckbox3_3Text`  `CombatConfigMessageTypesLeftCheckbox3_4`  `CombatConfigMessageTypesLeftCheckbox3_4Text`  `CombatConfigMessageTypesLeftCheckbox4`  `CombatConfigMessageTypesLeftCheckbox4Text`
- `CombatConfigMessageTypesLeftCheckbox4_1`  `CombatConfigMessageTypesLeftCheckbox4_1Text`  `CombatConfigMessageTypesLeftCheckbox4_2`  `CombatConfigMessageTypesLeftCheckbox4_2Text`  `CombatConfigMessageTypesLeftCheckbox4_3`  `CombatConfigMessageTypesLeftCheckbox4_3Text`
- `CombatConfigMessageTypesLeftCheckbox4_4`  `CombatConfigMessageTypesLeftCheckbox4_4Text`  `CombatConfigMessageTypesMisc`  `CombatConfigMessageTypesMiscCheckbox1`  `CombatConfigMessageTypesMiscCheckbox1Text`  `CombatConfigMessageTypesMiscCheckbox2`
- `CombatConfigMessageTypesMiscCheckbox2Text`  `CombatConfigMessageTypesMiscCheckbox3`  `CombatConfigMessageTypesMiscCheckbox3Text`  `CombatConfigMessageTypesMiscCheckbox4`  `CombatConfigMessageTypesMiscCheckbox4Text`  `CombatConfigMessageTypesRight`
- `CombatConfigMessageTypesRightCheckbox1`  `CombatConfigMessageTypesRightCheckbox1Text`  `CombatConfigMessageTypesRightCheckbox1_1`  `CombatConfigMessageTypesRightCheckbox1_10`  `CombatConfigMessageTypesRightCheckbox1_10Text`  `CombatConfigMessageTypesRightCheckbox1_11`
- `CombatConfigMessageTypesRightCheckbox1_11Text`  `CombatConfigMessageTypesRightCheckbox1_12`  `CombatConfigMessageTypesRightCheckbox1_12Text`  `CombatConfigMessageTypesRightCheckbox1_13`  `CombatConfigMessageTypesRightCheckbox1_13Text`  `CombatConfigMessageTypesRightCheckbox1_1Text`
- `CombatConfigMessageTypesRightCheckbox1_2`  `CombatConfigMessageTypesRightCheckbox1_2Text`  `CombatConfigMessageTypesRightCheckbox1_3`  `CombatConfigMessageTypesRightCheckbox1_3Text`  `CombatConfigMessageTypesRightCheckbox1_4`  `CombatConfigMessageTypesRightCheckbox1_4Text`
- `CombatConfigMessageTypesRightCheckbox1_5`  `CombatConfigMessageTypesRightCheckbox1_5Text`  `CombatConfigMessageTypesRightCheckbox1_6`  `CombatConfigMessageTypesRightCheckbox1_6Text`  `CombatConfigMessageTypesRightCheckbox1_7`  `CombatConfigMessageTypesRightCheckbox1_7Text`
- `CombatConfigMessageTypesRightCheckbox1_8`  `CombatConfigMessageTypesRightCheckbox1_8Text`  `CombatConfigMessageTypesRightCheckbox1_9`  `CombatConfigMessageTypesRightCheckbox1_9Text`  `CombatConfigMessageTypesRightCheckbox2`  `CombatConfigMessageTypesRightCheckbox2Text`
- `CombatConfigMessageTypesRightCheckbox2_1`  `CombatConfigMessageTypesRightCheckbox2_1Text`  `CombatConfigMessageTypesRightCheckbox2_2`  `CombatConfigMessageTypesRightCheckbox2_2Text`  `CombatConfigMessageTypesRightCheckbox2_3`  `CombatConfigMessageTypesRightCheckbox2_3Text`
- `CombatConfigSettings`  `CombatConfigSettingsNameEditBox`  `CombatConfigSettingsParty`  `CombatConfigSettingsPartyText`  `CombatConfigSettingsRaid`  `CombatConfigSettingsRaidText`
- `CombatConfigSettingsSaveButton`  `CombatConfigSettingsSaveButtonText`  `CombatConfigSettingsShowQuickButton`  `CombatConfigSettingsShowQuickButtonText`  `CombatConfigSettingsSolo`  `CombatConfigSettingsSoloText`
- `CombatConfigTab1`  `CombatConfigTab2`  `CombatConfigTab3`  `CombatConfigTab4`  `CombatConfigTab5`  `CombatFeedbackText`
- `CombatLogDefaultButton`  `CombatLogDefaultButtonText`  `CombatLogDriverFrame`  `CombatLogDriverMixin`  `CombatLogFont`  `CombatLogInbound`
- `CombatLogQuickButtonFrame`  `CombatLogQuickButtonFrameButton1`  `CombatLogQuickButtonFrameButton2`  `CombatLogQuickButtonFrame_Custom`  `CombatLogQuickButtonFrame_CustomAdditionalFilterButton`  `CombatLogQuickButtonFrame_CustomProgressBar`
- `CombatLogQuickButtonFrame_CustomTexture`  `CombatLogUtil`  `CombatOverrides`  `CombatTextFont`  `CombatTextFontOutline`  `ComboFrame`
- `ComboFrameMixin`  `CommandLineUtil`  `CommentatorCCFont`  `CommentatorDampeningFont`  `CommentatorFontMedium`  `CommentatorFontSmall`
- `CommentatorTeamNameFont`  `CommentatorTeamScoreFont`  `CommentatorVictoryFanfare`  `CommentatorVictoryFanfareTeam`  `CommunitiesAddDialog`  `CommunitiesAddDialogText`
- `CommunitiesAddToChatMixin`  `CommunitiesAvatarButtonMixin`  `CommunitiesAvatarPickerDialog`  `CommunitiesAvatarPickerDialogMixin`  `CommunitiesAvatarPickerDialogText`  `CommunitiesCalendarButtonMixin`
- `CommunitiesChatMixin`  `CommunitiesChatTabMixin`  `CommunitiesControlFrameMixin`  `CommunitiesCreateDialog`  `CommunitiesCreateDialogText`  `CommunitiesEditStreamDialogMixin`
- `CommunitiesFrame`  `CommunitiesFrameBg`  `CommunitiesFrameBottomLeft`  `CommunitiesFrameBottomMiddle`  `CommunitiesFrameBottomRight`  `CommunitiesFrameCloseButton`
- `CommunitiesFrameCommunitiesList`  `CommunitiesFrameGuildDetailsFrame`  `CommunitiesFrameGuildDetailsFrameInfo`  `CommunitiesFrameGuildDetailsFrameInfoBar1Left`  `CommunitiesFrameGuildDetailsFrameInfoBar2Left`  `CommunitiesFrameGuildDetailsFrameInfoChallenge1`
- `CommunitiesFrameGuildDetailsFrameInfoChallenge2`  `CommunitiesFrameGuildDetailsFrameInfoChallenge3`  `CommunitiesFrameGuildDetailsFrameInfoChallenge4`  `CommunitiesFrameGuildDetailsFrameInfoHeader1Label`  `CommunitiesFrameGuildDetailsFrameInfoHeader2`  `CommunitiesFrameGuildDetailsFrameInfoHeader3`
- `CommunitiesFrameGuildDetailsFrameInfoMOTDScrollFrame`  `CommunitiesFrameGuildDetailsFrameNews`  `CommunitiesFrameGuildPreferredPlaySettingsFrame`  `CommunitiesFrameGuildPreferredPlaySettingsFrameText`  `CommunitiesFrameInset`  `CommunitiesFrameMemberListDropdownMixin`
- `CommunitiesFrameMiddleLeft`  `CommunitiesFrameMiddleMiddle`  `CommunitiesFrameMiddleRight`  `CommunitiesFrameMixin`  `CommunitiesFramePortrait`  `CommunitiesFrameTabMixin`
- `CommunitiesFrameText`  `CommunitiesFrameTitleText`  `CommunitiesFrameTopLeft`  `CommunitiesFrameTopMiddle`  `CommunitiesFrameTopRight`  `CommunitiesGuildFactionBarMixin`
- `CommunitiesGuildLogFrame`  `CommunitiesGuildLogFrameBg`  `CommunitiesGuildLogFrameBottomBorder`  `CommunitiesGuildLogFrameBottomLeftCorner`  `CommunitiesGuildLogFrameBottomRightCorner`  `CommunitiesGuildLogFrameCloseButton`
- `CommunitiesGuildLogFrameCloseButtonText`  `CommunitiesGuildLogFrameLeftBorder`  `CommunitiesGuildLogFrameRightBorder`  `CommunitiesGuildLogFrameTitle`  `CommunitiesGuildLogFrameTopBorder`  `CommunitiesGuildLogFrameTopLeftCorner`
- `CommunitiesGuildLogFrameTopRightCorner`  `CommunitiesGuildMemberDetailMixin`  `CommunitiesGuildNewsButtonMixin`  `CommunitiesGuildNewsFiltersFrame`  `CommunitiesGuildNewsFiltersFrameBg`  `CommunitiesGuildNewsFiltersFrameBottomBorder`
- `CommunitiesGuildNewsFiltersFrameBottomLeftCorner`  `CommunitiesGuildNewsFiltersFrameBottomRightCorner`  `CommunitiesGuildNewsFiltersFrameLeftBorder`  `CommunitiesGuildNewsFiltersFrameRightBorder`  `CommunitiesGuildNewsFiltersFrameTopBorder`  `CommunitiesGuildNewsFiltersFrameTopLeftCorner`
- `CommunitiesGuildNewsFiltersFrameTopRightCorner`  `CommunitiesGuildPerksButtonMixin`  `CommunitiesGuildPreferredPlaySettingsFrameMixin`  `CommunitiesGuildRewardsButtonMixin`  `CommunitiesGuildRewardsFrameMixin`  `CommunitiesGuildTextEditFrame`
- `CommunitiesGuildTextEditFrameAcceptButton`  `CommunitiesGuildTextEditFrameAcceptButtonText`  `CommunitiesGuildTextEditFrameBg`  `CommunitiesGuildTextEditFrameBottomBorder`  `CommunitiesGuildTextEditFrameBottomLeftCorner`  `CommunitiesGuildTextEditFrameBottomRightCorner`
- `CommunitiesGuildTextEditFrameCloseButton`  `CommunitiesGuildTextEditFrameCloseButtonText`  `CommunitiesGuildTextEditFrameLeftBorder`  `CommunitiesGuildTextEditFrameRightBorder`  `CommunitiesGuildTextEditFrameTopBorder`  `CommunitiesGuildTextEditFrameTopLeftCorner`
- `CommunitiesGuildTextEditFrameTopRightCorner`  `CommunitiesHyperlink`  `CommunitiesInvitationFrameMixin`  `CommunitiesLanguageDropdownMixin`  `CommunitiesListDropdownMixin`  `CommunitiesListEntryMixin`
- `CommunitiesListMixin`  `CommunitiesMemberListEntryMixin`  `CommunitiesMemberListFactionButtonMixin`  `CommunitiesMemberListMixin`  `CommunitiesNotificationSettingsDialogMixin`  `CommunitiesNotificationSettingsStreamEntryMixin`
- `CommunitiesSettingsCrossFactionToggleMixin`  `CommunitiesSettingsDialog`  `CommunitiesSettingsDialogMixin`  `CommunitiesSettingsDialogText`  `CommunitiesStreamDropdownMixin`  `CommunitiesTicketEntryMixin`
- `CommunitiesTicketFrameMixin`  `CommunitiesTicketManagerDialog`  `CommunitiesTicketManagerDialogIcon`  `CommunitiesTicketManagerDialogMixin`  `CommunitiesTicketManagerDialogText`  `CommunitiesTicketManagerScrollFrameMixin`
- `CommunitiesUtil`  `CommunityMemberListDropdownMixin`  `CompactAuraTooltipMixin`  `CompactBuffMixin`  `CompactDebuffMixin`  `CompactPartyFrame`
- `CompactPartyFrameBorderFrame`  `CompactPartyFrameMember1`  `CompactPartyFrameMember1AggroHighlight`  `CompactPartyFrameMember1Background`  `CompactPartyFrameMember1CenterStatusIcon`  `CompactPartyFrameMember1HealthBar`
- `CompactPartyFrameMember1MyHealAbsorb`  `CompactPartyFrameMember1MyHealAbsorbLeftShadow`  `CompactPartyFrameMember1MyHealAbsorbOverlay`  `CompactPartyFrameMember1MyHealPrediction`  `CompactPartyFrameMember1Name`  `CompactPartyFrameMember1OtherHealPrediction`
- `CompactPartyFrameMember1OverAbsorbGlow`  `CompactPartyFrameMember1OverHealAbsorbGlow`  `CompactPartyFrameMember1PowerBar`  `CompactPartyFrameMember1PowerBarBackground`  `CompactPartyFrameMember1ReadyCheckIcon`  `CompactPartyFrameMember1RoleIcon`
- `CompactPartyFrameMember1SelectionHighlight`  `CompactPartyFrameMember1StatusText`  `CompactPartyFrameMember1TempMaxHealthLoss`  `CompactPartyFrameMember1TotalAbsorb`  `CompactPartyFrameMember1TotalAbsorbOverlay`  `CompactPartyFrameMember2`
- `CompactPartyFrameMember2AggroHighlight`  `CompactPartyFrameMember2Background`  `CompactPartyFrameMember2CenterStatusIcon`  `CompactPartyFrameMember2HealthBar`  `CompactPartyFrameMember2MyHealAbsorb`  `CompactPartyFrameMember2MyHealAbsorbLeftShadow`
- `CompactPartyFrameMember2MyHealAbsorbOverlay`  `CompactPartyFrameMember2MyHealPrediction`  `CompactPartyFrameMember2Name`  `CompactPartyFrameMember2OtherHealPrediction`  `CompactPartyFrameMember2OverAbsorbGlow`  `CompactPartyFrameMember2OverHealAbsorbGlow`
- `CompactPartyFrameMember2PowerBar`  `CompactPartyFrameMember2PowerBarBackground`  `CompactPartyFrameMember2ReadyCheckIcon`  `CompactPartyFrameMember2RoleIcon`  `CompactPartyFrameMember2SelectionHighlight`  `CompactPartyFrameMember2StatusText`
- `CompactPartyFrameMember2TempMaxHealthLoss`  `CompactPartyFrameMember2TotalAbsorb`  `CompactPartyFrameMember2TotalAbsorbOverlay`  `CompactPartyFrameMember3`  `CompactPartyFrameMember3AggroHighlight`  `CompactPartyFrameMember3Background`
- `CompactPartyFrameMember3CenterStatusIcon`  `CompactPartyFrameMember3HealthBar`  `CompactPartyFrameMember3MyHealAbsorb`  `CompactPartyFrameMember3MyHealAbsorbLeftShadow`  `CompactPartyFrameMember3MyHealAbsorbOverlay`  `CompactPartyFrameMember3MyHealPrediction`
- `CompactPartyFrameMember3Name`  `CompactPartyFrameMember3OtherHealPrediction`  `CompactPartyFrameMember3OverAbsorbGlow`  `CompactPartyFrameMember3OverHealAbsorbGlow`  `CompactPartyFrameMember3PowerBar`  `CompactPartyFrameMember3PowerBarBackground`
- `CompactPartyFrameMember3ReadyCheckIcon`  `CompactPartyFrameMember3RoleIcon`  `CompactPartyFrameMember3SelectionHighlight`  `CompactPartyFrameMember3StatusText`  `CompactPartyFrameMember3TempMaxHealthLoss`  `CompactPartyFrameMember3TotalAbsorb`
- `CompactPartyFrameMember3TotalAbsorbOverlay`  `CompactPartyFrameMember4`  `CompactPartyFrameMember4AggroHighlight`  `CompactPartyFrameMember4Background`  `CompactPartyFrameMember4CenterStatusIcon`  `CompactPartyFrameMember4HealthBar`
- `CompactPartyFrameMember4MyHealAbsorb`  `CompactPartyFrameMember4MyHealAbsorbLeftShadow`  `CompactPartyFrameMember4MyHealAbsorbOverlay`  `CompactPartyFrameMember4MyHealPrediction`  `CompactPartyFrameMember4Name`  `CompactPartyFrameMember4OtherHealPrediction`
- `CompactPartyFrameMember4OverAbsorbGlow`  `CompactPartyFrameMember4OverHealAbsorbGlow`  `CompactPartyFrameMember4PowerBar`  `CompactPartyFrameMember4PowerBarBackground`  `CompactPartyFrameMember4ReadyCheckIcon`  `CompactPartyFrameMember4RoleIcon`
- `CompactPartyFrameMember4SelectionHighlight`  `CompactPartyFrameMember4StatusText`  `CompactPartyFrameMember4TempMaxHealthLoss`  `CompactPartyFrameMember4TotalAbsorb`  `CompactPartyFrameMember4TotalAbsorbOverlay`  `CompactPartyFrameMember5`
- `CompactPartyFrameMember5AggroHighlight`  `CompactPartyFrameMember5Background`  `CompactPartyFrameMember5CenterStatusIcon`  `CompactPartyFrameMember5HealthBar`  `CompactPartyFrameMember5MyHealAbsorb`  `CompactPartyFrameMember5MyHealAbsorbLeftShadow`
- `CompactPartyFrameMember5MyHealAbsorbOverlay`  `CompactPartyFrameMember5MyHealPrediction`  `CompactPartyFrameMember5Name`  `CompactPartyFrameMember5OtherHealPrediction`  `CompactPartyFrameMember5OverAbsorbGlow`  `CompactPartyFrameMember5OverHealAbsorbGlow`
- `CompactPartyFrameMember5PowerBar`  `CompactPartyFrameMember5PowerBarBackground`  `CompactPartyFrameMember5ReadyCheckIcon`  `CompactPartyFrameMember5RoleIcon`  `CompactPartyFrameMember5SelectionHighlight`  `CompactPartyFrameMember5StatusText`
- `CompactPartyFrameMember5TempMaxHealthLoss`  `CompactPartyFrameMember5TotalAbsorb`  `CompactPartyFrameMember5TotalAbsorbOverlay`  `CompactPartyFrameMixin`  `CompactPartyFramePet1`  `CompactPartyFramePet1AggroHighlight`
- `CompactPartyFramePet1Background`  `CompactPartyFramePet1CenterStatusIcon`  `CompactPartyFramePet1HealthBar`  `CompactPartyFramePet1MyHealAbsorb`  `CompactPartyFramePet1MyHealAbsorbLeftShadow`  `CompactPartyFramePet1MyHealAbsorbOverlay`
- `CompactPartyFramePet1MyHealPrediction`  `CompactPartyFramePet1Name`  `CompactPartyFramePet1OtherHealPrediction`  `CompactPartyFramePet1OverAbsorbGlow`  `CompactPartyFramePet1OverHealAbsorbGlow`  `CompactPartyFramePet1PowerBar`
- `CompactPartyFramePet1PowerBarBackground`  `CompactPartyFramePet1ReadyCheckIcon`  `CompactPartyFramePet1RoleIcon`  `CompactPartyFramePet1SelectionHighlight`  `CompactPartyFramePet1StatusText`  `CompactPartyFramePet1TempMaxHealthLoss`
- `CompactPartyFramePet1TotalAbsorb`  `CompactPartyFramePet1TotalAbsorbOverlay`  `CompactPartyFramePet2`  `CompactPartyFramePet2AggroHighlight`  `CompactPartyFramePet2Background`  `CompactPartyFramePet2CenterStatusIcon`
- `CompactPartyFramePet2HealthBar`  `CompactPartyFramePet2MyHealAbsorb`  `CompactPartyFramePet2MyHealAbsorbLeftShadow`  `CompactPartyFramePet2MyHealAbsorbOverlay`  `CompactPartyFramePet2MyHealPrediction`  `CompactPartyFramePet2Name`
- `CompactPartyFramePet2OtherHealPrediction`  `CompactPartyFramePet2OverAbsorbGlow`  `CompactPartyFramePet2OverHealAbsorbGlow`  `CompactPartyFramePet2PowerBar`  `CompactPartyFramePet2PowerBarBackground`  `CompactPartyFramePet2ReadyCheckIcon`
- `CompactPartyFramePet2RoleIcon`  `CompactPartyFramePet2SelectionHighlight`  `CompactPartyFramePet2StatusText`  `CompactPartyFramePet2TempMaxHealthLoss`  `CompactPartyFramePet2TotalAbsorb`  `CompactPartyFramePet2TotalAbsorbOverlay`
- `CompactPartyFramePet3`  `CompactPartyFramePet3AggroHighlight`  `CompactPartyFramePet3Background`  `CompactPartyFramePet3CenterStatusIcon`  `CompactPartyFramePet3HealthBar`  `CompactPartyFramePet3MyHealAbsorb`
- `CompactPartyFramePet3MyHealAbsorbLeftShadow`  `CompactPartyFramePet3MyHealAbsorbOverlay`  `CompactPartyFramePet3MyHealPrediction`  `CompactPartyFramePet3Name`  `CompactPartyFramePet3OtherHealPrediction`  `CompactPartyFramePet3OverAbsorbGlow`
- `CompactPartyFramePet3OverHealAbsorbGlow`  `CompactPartyFramePet3PowerBar`  `CompactPartyFramePet3PowerBarBackground`  `CompactPartyFramePet3ReadyCheckIcon`  `CompactPartyFramePet3RoleIcon`  `CompactPartyFramePet3SelectionHighlight`
- `CompactPartyFramePet3StatusText`  `CompactPartyFramePet3TempMaxHealthLoss`  `CompactPartyFramePet3TotalAbsorb`  `CompactPartyFramePet3TotalAbsorbOverlay`  `CompactPartyFramePet4`  `CompactPartyFramePet4AggroHighlight`
- `CompactPartyFramePet4Background`  `CompactPartyFramePet4CenterStatusIcon`  `CompactPartyFramePet4HealthBar`  `CompactPartyFramePet4MyHealAbsorb`  `CompactPartyFramePet4MyHealAbsorbLeftShadow`  `CompactPartyFramePet4MyHealAbsorbOverlay`
- `CompactPartyFramePet4MyHealPrediction`  `CompactPartyFramePet4Name`  `CompactPartyFramePet4OtherHealPrediction`  `CompactPartyFramePet4OverAbsorbGlow`  `CompactPartyFramePet4OverHealAbsorbGlow`  `CompactPartyFramePet4PowerBar`
- `CompactPartyFramePet4PowerBarBackground`  `CompactPartyFramePet4ReadyCheckIcon`  `CompactPartyFramePet4RoleIcon`  `CompactPartyFramePet4SelectionHighlight`  `CompactPartyFramePet4StatusText`  `CompactPartyFramePet4TempMaxHealthLoss`
- `CompactPartyFramePet4TotalAbsorb`  `CompactPartyFramePet4TotalAbsorbOverlay`  `CompactPartyFramePet5`  `CompactPartyFramePet5AggroHighlight`  `CompactPartyFramePet5Background`  `CompactPartyFramePet5CenterStatusIcon`
- `CompactPartyFramePet5HealthBar`  `CompactPartyFramePet5MyHealAbsorb`  `CompactPartyFramePet5MyHealAbsorbLeftShadow`  `CompactPartyFramePet5MyHealAbsorbOverlay`  `CompactPartyFramePet5MyHealPrediction`  `CompactPartyFramePet5Name`
- `CompactPartyFramePet5OtherHealPrediction`  `CompactPartyFramePet5OverAbsorbGlow`  `CompactPartyFramePet5OverHealAbsorbGlow`  `CompactPartyFramePet5PowerBar`  `CompactPartyFramePet5PowerBarBackground`  `CompactPartyFramePet5ReadyCheckIcon`
- `CompactPartyFramePet5RoleIcon`  `CompactPartyFramePet5SelectionHighlight`  `CompactPartyFramePet5StatusText`  `CompactPartyFramePet5TempMaxHealthLoss`  `CompactPartyFramePet5TotalAbsorb`  `CompactPartyFramePet5TotalAbsorbOverlay`
- `CompactPartyFrameTitle`  `CompactRaidFrameContainer`  `CompactRaidFrameContainerBorderFrame`  `CompactRaidFrameContainerBorderFrameBorderBottom`  `CompactRaidFrameContainerBorderFrameBorderBottomLeft`  `CompactRaidFrameContainerBorderFrameBorderBottomRight`
- `CompactRaidFrameContainerBorderFrameBorderLeft`  `CompactRaidFrameContainerBorderFrameBorderRight`  `CompactRaidFrameContainerBorderFrameBorderTop`  `CompactRaidFrameContainerBorderFrameBorderTopLeft`  `CompactRaidFrameContainerBorderFrameBorderTopRight`  `CompactRaidFrameContainerMixin`
- `CompactRaidFrameManager`  `CompactRaidFrameManagerDisplayFrame`  `CompactRaidFrameManagerDisplayFrameCountdown`  `CompactRaidFrameManagerDisplayFrameDifficulty`  `CompactRaidFrameManagerDisplayFrameEditMode`  `CompactRaidFrameManagerDisplayFrameEveryoneIsAssistButton`
- `CompactRaidFrameManagerDisplayFrameFilterOptions`  `CompactRaidFrameManagerDisplayFrameFilterOptionsFilterRoleDamager`  `CompactRaidFrameManagerDisplayFrameFilterOptionsFilterRoleHealer`  `CompactRaidFrameManagerDisplayFrameFilterOptionsFilterRoleTank`  `CompactRaidFrameManagerDisplayFrameHiddenModeToggle`  `CompactRaidFrameManagerDisplayFrameInitiateReadyCheck`
- `CompactRaidFrameManagerDisplayFrameInitiateRolePoll`  `CompactRaidFrameManagerDisplayFrameModeControlDropdown`  `CompactRaidFrameManagerDisplayFrameOptionsButton`  `CompactRaidFrameManagerDisplayFrameOptionsButtonTexture`  `CompactRaidFrameManagerDisplayFrameRaidMarkers`  `CompactRaidFrameManagerDisplayFrameRaidMarkersRaidMarkerGroundTab`
- `CompactRaidFrameManagerDisplayFrameRaidMarkersRaidMarkerUnitTab`  `CompactRaidFrameManagerDisplayFrameRaidMemberCountLabel`  `CompactRaidFrameManagerDisplayFrameRaidMembersLabel`  `CompactRaidFrameManagerDisplayFrameRestrictPingsDropdown`  `CompactRaidFrameManagerDisplayFrameSettings`  `CompactRaidFrameManagerLeaveInstanceGroupButton`
- `CompactRaidFrameManagerLeaveInstanceGroupButtonText`  `CompactRaidFrameManagerLeavePartyButton`  `CompactRaidFrameManagerLeavePartyButtonText`  `CompactRaidFrameManagerToggleButtonBack`  `CompactRaidFrameManagerToggleButtonForward`  `CompactRaidGroupTypeEnum`
- `CompactUnitFrameCenterStatusIconMixin`  `CompactUnitFrameContainerMixin`  `CompactUnitFrameReadyCheckMixin`  `CompactUnitFrameUtil`  `CompactUnitIndividualPrivateAuraAnchorMixin`  `CompanionConfigListButtonMixin`
- `CompanionConfigShowAbilitiesButtonMixin`  `CompanionConfigSlotOptionsListMixin`  `CompanionConfigSlotTemplateMixin`  `CompanionExperienceRingFrameMixin`  `CompanionInfoFrameMixin`  `CompanionInfoGLine`
- `CompanionLevelFrameMixin`  `CompanionPortraitFrameMixin`  `CompositorMixin`  `ConfirmBNJoinGroupRequestDialogMixin`  `ConfirmInviteToGroupDialogMixin`  `ConfirmInviteToGroupReceivedDialogMixin`
- `ConfirmInviteTravelPassConfirmationDialogMixin`  `ConfirmJoinGroupRequestDialogMixin`  `ConfirmRequestToJoinGroupDialogMixin`  `ConsoleFontNormal`  `ConsoleFontSmall`  `ConsolidatedBuffsMixin`
- `ConsolidatedBuffsTooltipAurasMixin`  `ConsolidatedBuffsTooltipMixin`  `ConsortiumMailFrame`  `Constants`  `ContactsMenuMixin`  `ContainedAlertFrameMixin`
- `ContainedAlertSubSystemMixin`  `ContainerFrame1`  `ContainerFrame1Background1Slot`  `ContainerFrame1MoneyFrame`  `ContainerFrame1MoneyFrameCopperButton`  `ContainerFrame1MoneyFrameCopperButtonText`
- `ContainerFrame1MoneyFrameGoldButton`  `ContainerFrame1MoneyFrameGoldButtonText`  `ContainerFrame1MoneyFrameSilverButton`  `ContainerFrame1MoneyFrameSilverButtonText`  `ContainerFrame1MoneyFrameTrialErrorButton`  `ContainerFrame1Portrait`
- `ContainerFrame1PortraitButton`  `ContainerFrame1TitleText`  `ContainerFrame2`  `ContainerFrame2Background1Slot`  `ContainerFrame2Portrait`  `ContainerFrame2PortraitButton`
- `ContainerFrame2TitleText`  `ContainerFrame3`  `ContainerFrame3Background1Slot`  `ContainerFrame3Portrait`  `ContainerFrame3PortraitButton`  `ContainerFrame3TitleText`
- `ContainerFrame4`  `ContainerFrame4Background1Slot`  `ContainerFrame4Portrait`  `ContainerFrame4PortraitButton`  `ContainerFrame4TitleText`  `ContainerFrame5`
- `ContainerFrame5Background1Slot`  `ContainerFrame5Portrait`  `ContainerFrame5PortraitButton`  `ContainerFrame5TitleText`  `ContainerFrame6`  `ContainerFrame6Background1Slot`
- `ContainerFrame6Portrait`  `ContainerFrame6PortraitButton`  `ContainerFrame6TitleText`  `ContainerFrame7`  `ContainerFrame7Background1Slot`  `ContainerFrame7Portrait`
- `ContainerFrame7PortraitButton`  `ContainerFrame7TitleText`  `ContainerFrameBackpackMixin`  `ContainerFrameCombinedBags`  `ContainerFrameCombinedBagsCopperButton`  `ContainerFrameCombinedBagsCopperButtonText`
- `ContainerFrameCombinedBagsGoldButton`  `ContainerFrameCombinedBagsGoldButtonText`  `ContainerFrameCombinedBagsMixin`  `ContainerFrameCombinedBagsPortrait`  `ContainerFrameCombinedBagsPortraitButton`  `ContainerFrameCombinedBagsSilverButton`
- `ContainerFrameCombinedBagsSilverButtonText`  `ContainerFrameCombinedBagsTitleText`  `ContainerFrameCombinedBagsTrialErrorButton`  `ContainerFrameContainer`  `ContainerFrameCurrencyBorderMixin`  `ContainerFrameExtendedSlotPack`
- `ContainerFrameItemButtonMixin`  `ContainerFrameMixin`  `ContainerFramePortraitButtonMixin`  `ContainerFrameSettingsManager`  `ContainerFrameTokenWatcherMixin`  `ContainerPrivateAuraBehaviorMixin`
- `ContentFrameMixin`  `ContentTrackingCheckmarkMixin`  `ContentTrackingDataProviderMixin`  `ContentTrackingElementMixin`  `ContentTrackingPinMixin`  `ContentTrackingUtil`
- `ContinuableContainer`  `ContributionCollectorDataProviderMixin`  `ContributionCollectorPinMixin`  `ControlsOverrides`  `CooldownViewerBaseDialogMixin`  `CooldownViewerBaseReorderTargetMixin`
- `CooldownViewerBuffBarItemMixin`  `CooldownViewerBuffIconItemMixin`  `CooldownViewerBuffItemMixin`  `CooldownViewerBuffMixin`  `CooldownViewerConstants`  `CooldownViewerContainerReorderTargetMixin`
- `CooldownViewerCooldownItemMixin`  `CooldownViewerCooldownMixin`  `CooldownViewerDataProvider`  `CooldownViewerDataStoreSerializationMixin`  `CooldownViewerDraggedItemBaseMixin`  `CooldownViewerEditAlertBaseMixin`
- `CooldownViewerEssentialItemMixin`  `CooldownViewerImportLayoutDialog`  `CooldownViewerImportLayoutDialogMixin`  `CooldownViewerImportLayoutDialogText`  `CooldownViewerItemDataMixin`  `CooldownViewerItemDebuffBorderMixin`
- `CooldownViewerItemMixin`  `CooldownViewerLayoutDialog`  `CooldownViewerLayoutDialogText`  `CooldownViewerLayoutManagerMixin`  `CooldownViewerMixin`  `CooldownViewerSettings`
- `CooldownViewerSettingsBarCategoryMixin`  `CooldownViewerSettingsBarItemMixin`  `CooldownViewerSettingsBg`  `CooldownViewerSettingsCategoryMixin`  `CooldownViewerSettingsCategoryNewOptionMixin`  `CooldownViewerSettingsClearButton`
- `CooldownViewerSettingsCloseButton`  `CooldownViewerSettingsContentMixin`  `CooldownViewerSettingsDataProviderMixin`  `CooldownViewerSettingsEditAlert`  `CooldownViewerSettingsEditAlertMixin`  `CooldownViewerSettingsEditAlertText`
- `CooldownViewerSettingsInset`  `CooldownViewerSettingsItemMixin`  `CooldownViewerSettingsMixin`  `CooldownViewerSettingsPortrait`  `CooldownViewerSettingsReorderMarkerMixin`  `CooldownViewerSettingsSearchBoxMixin`
- `CooldownViewerSettingsSearchIcon`  `CooldownViewerSettingsTabMixin`  `CooldownViewerSettingsTabWithNewOptionMixin`  `CooldownViewerSettingsText`  `CooldownViewerSettingsTitleText`  `CooldownViewerSoundData`
- `CooldownViewerUtil`  `CooldownViewerUtilityItemMixin`  `CooldownViewerVisualAlertTargetMixin`  `CoreAbilityFont`  `CorpsePinMixin`  `CovenantCallingMixin`
- `CovenantCallingsHeaderMixin`  `CovenantCelebrationBannerMixin`  `CovenantChoiceToast`  `CovenantChoiceToastMixin`  `CovenantChoiceToasts`  `CovenantRenownToast`
- `CovenantRenownToastMixin`  `CraftingQualityStatLine`  `CreateChannelPopup`  `CreateChannelPopupMixin`  `CreateChannelPopupText`  `CriteriaAlertSystem`
- `CurrencyCallbackRegistry`  `CurrencyContainerUtil`  `CurrencyDisplayGroupMixin`  `CurrencyDisplayMixin`  `CurrencyHorizontalLayoutFrameMixin`  `CurrencyLayoutFrameIconMixin`
- `CurrencyTemplateMixin`  `CurrencyTransferAmountInputBoxMixin`  `CurrencyTransferAmountSelectorMixin`  `CurrencyTransferBalancePreviewMixin`  `CurrencyTransferCancelButtonMixin`  `CurrencyTransferConfirmButtonMixin`
- `CurrencyTransferCostDisplayMixin`  `CurrencyTransferLog`  `CurrencyTransferLogBg`  `CurrencyTransferLogCloseButton`  `CurrencyTransferLogEntryMixin`  `CurrencyTransferLogInset`
- `CurrencyTransferLogMixin`  `CurrencyTransferLogPortrait`  `CurrencyTransferLogTitleText`  `CurrencyTransferLogToggleButtonMixin`  `CurrencyTransferMenu`  `CurrencyTransferMenuBg`
- `CurrencyTransferMenuCloseButton`  `CurrencyTransferMenuInset`  `CurrencyTransferMenuMixin`  `CurrencyTransferMenuPortrait`  `CurrencyTransferMenuText`  `CurrencyTransferMenuTitleText`
- `CurrencyTransferSourceSelectorMixin`  `CurrencyTransferSystemMixin`  `CurrencyTransferToggleButtonMixin`  `CurrentQuestsText`  `CurveConstants`  `CustomAuraContainerAuraProcessingPolicy`
- `CustomAuraContainerGroupDefaultOptions`  `CustomAuraContainerGroupLayoutDefaultOptions`  `CustomAuraContainerItemEnchantmentDefaultOptions`  `CustomAuraContainerItemEnchantmentLayoutDefaultOptions`  `CustomAuraContainerItemEnchantmentPlacement`  `CustomAuraContainerLayoutDefaults`
- `CustomAuraContainerProcessAuraPolicyDefaultOptions`  `CustomAuraContainerSlotDefaultOptions`  `CustomBindingButtonMixin`  `CustomBindingHandler`  `CustomBindingHandlerMixin`  `CustomBindingManager`
- `CustomGossipFrameBaseGridMixin`  `CustomGossipFrameBaseMixin`  `CustomGossipFrameManager`  `CustomGossipManagerMixin`  `CustomGossipOptionButtonBaseMixin`  `CustomizationDebugFrame`
- `CustomizationDebugFrameText`  `CycleActionBarPageButton`  `DAMAGE_METER_STATUS_BAR_ALLY_COLOR`  `DAMAGE_METER_STATUS_BAR_CREATURE_COLOR`  `DAMAGE_METER_STATUS_BAR_DEFAULT_COLOR`  `DAMAGE_METER_STATUS_BAR_ENEMY_COLOR`
- `DARKGRAY_COLOR`  `DARKYELLOW_FONT_COLOR`  `DEBUFF_TYPE_BLEED_COLOR`  `DEBUFF_TYPE_CURSE_COLOR`  `DEBUFF_TYPE_DISEASE_COLOR`  `DEBUFF_TYPE_MAGIC_COLOR`
- `DEBUFF_TYPE_NONE_COLOR`  `DEBUFF_TYPE_POISON_COLOR`  `DECREASE_STAT_COLOR`  `DEFAULT_CHATFRAME_COLOR`  `DEFAULT_CHAT_CHANNEL_COLOR`  `DEFAULT_CHAT_FRAME`
- `DEFAULT_COMBATLOG_FILTER_TEMPLATE`  `DEFAULT_MATERIAL_TEXT_COLOR`  `DEFAULT_MATERIAL_TITLETEXT_COLOR`  `DEFAULT_PET_BATTLE_ABILITY_INFO`  `DEFAULT_TAB_SELECTED_COLOR_TABLE`  `DELVES_SCENARIO_NAME_COLOR`
- `DELVES_SEASONAL_LEVEL_BLUE_COLOR`  `DF_NS`  `DIFFICULT_DIFFICULTY_COLOR`  `DIM_GREEN_FONT_COLOR`  `DIM_RED_FONT_COLOR`  `DISABLED_FONT_COLOR`
- `DISABLED_REAGENT_COLOR`  `DISPLAYED_COMMUNITIES_INVITATIONS`  `DOCKED_CHAT_FRAMES`  `DOCK_COPY`  `DRAGONFLIGHT_BLACK_COLOR`  `DRAGONFLIGHT_BLUE_COLOR`
- `DRAGONFLIGHT_BRONZE_COLOR`  `DRAGONFLIGHT_GREEN_COLOR`  `DRAGONFLIGHT_RED_COLOR`  `DREAM_MAJOR_FACTION_COLOR`  `DRESS_UP_FRAME_QUALITY_COLORS`  `DULL_RED_FONT_COLOR`
- `DamageMeter`  `DamageMeterEntryMixin`  `DamageMeterMixin`  `DamageMeterPerCharacterSettings`  `DamageMeterSessionWindow1`  `DamageMeterSessionWindowMixin`
- `DamageMeterSettingsDropdownButton`  `DamageMeterSourceEntryMixin`  `DamageMeterSourceWindowMixin`  `DamageMeterSpellEntryMixin`  `DataProviderMixin`  `DeadlyDebuffFrame`
- `DeadlyDebuffFrameMixin`  `DeathMapDataProviderMixin`  `DeathReleasePinMixin`  `DebuffFrame`  `DebuffFrameMixin`  `DebugBarManager`
- `DecorFlipbookAnimMixin`  `DefaultAnimOutMixin`  `DefaultCompactMiniFrameOptions`  `DefaultCompactMiniFrameSetUpOptions`  `DefaultCompactNamePlateEnemyFrameOptions`  `DefaultCompactNamePlateFrameSetUpOptions`
- `DefaultCompactNamePlateFriendlyFrameOptions`  `DefaultCompactNamePlatePlayerFrameOptions`  `DefaultCompactNamePlatePlayerFrameSetUpOptions`  `DefaultCompactUnitFrameOptions`  `DefaultCompactUnitFrameSetupOptions`  `DefaultPanelMixin`
- `DefaultScaleFrameMixin`  `DefaultTooltipMixin`  `DelveEntranceDataProviderMixin`  `DelveEntrancePinMixin`  `DelvesCompanionAbilityListFrame`  `DelvesCompanionAbilityListFrameBg`
- `DelvesCompanionAbilityListFrameCloseButton`  `DelvesCompanionAbilityListFrameMixin`  `DelvesCompanionAbilityListFramePortrait`  `DelvesCompanionAbilityListFrameTitleText`  `DelvesCompanionAbilityListPagingControlsMixin`  `DelvesCompanionAbilityMixin`
- `DelvesCompanionConfigurationFrame`  `DelvesCompanionConfigurationFrameMixin`  `DelvesCompanionConfigurationFrameText`  `DelvesCompanionRoleDropdownMixin`  `DeselectableRadioButtonGroupMixin`  `DestinyAllianceButton`
- `DestinyFontHuge`  `DestinyFontLarge`  `DestinyFontMed`  `DestinyFrame`  `DestinyFrameAllianceFinalText`  `DestinyFrameAllianceLabel`
- `DestinyFrameAllianceText`  `DestinyFrameHordeFinalText`  `DestinyFrameHordeLabel`  `DestinyFrameHordeText`  `DestinyFrameLeftOrnament`  `DestinyFrameRightOrnament`
- `DestinyHordeButton`  `DeveloperConsole`  `DeveloperConsoleAutoCompleteMixin`  `DeveloperConsoleMixin`  `DialogButtonHighlightText`  `DialogButtonNormalText`
- `DialogHeaderMixin`  `DifficultyUtil`  `DigSiteDataProviderMixin`  `DigSitePinMixin`  `DigsiteCompleteAlertSystem`  `DirtiableMixin`
- `DirtyFlagsMixin`  `DirtyPhaseMixin`  `DisabledTooltipButtonMixin`  `Dispatcher`  `DispatcherDebugFrame`  `DispatcherFrame`
- `DoublyLinkedListMixin`  `DragIntersectionArea`  `DragonridingRaceDataProviderMixin`  `DragonridingRacePinMixin`  `DragonridingUtil`  `DressUpCustomSetDetailsPanelMixin`
- `DressUpCustomSetDetailsSlotMixin`  `DressUpCustomSetMixin`  `DressUpFrame`  `DressUpFrameBg`  `DressUpFrameCancelButton`  `DressUpFrameCancelButtonText`
- `DressUpFrameCloseButton`  `DressUpFrameCustomSetDropdown`  `DressUpFrameCustomSetDropdownText`  `DressUpFrameInset`  `DressUpFramePortrait`  `DressUpFrameResetButton`
- `DressUpFrameResetButtonText`  `DressUpFrameSetSelectionLabelMixin`  `DressUpFrameText`  `DressUpFrameTitleText`  `DressUpFrameTransmogSetButtonMixin`  `DressUpFrameTransmogSetMixin`
- `DressUpModelFrameBaseMixin`  `DressUpModelFrameCancelButtonMixin`  `DressUpModelFrameCloseButtonMixin`  `DressUpModelFrameLinkButtonMixin`  `DressUpModelFrameMaximizeMinimizeMixin`  `DressUpModelFrameMixin`
- `DressUpModelFrameResetButtonMixin`  `DropDownExpandArrowMixin`  `DropDownList1`  `DropDownList1Backdrop`  `DropDownList1Button1`  `DropDownList1Button1Check`
- `DropDownList1Button1ColorSwatch`  `DropDownList1Button1ColorSwatchSwatchBg`  `DropDownList1Button1ExpandArrow`  `DropDownList1Button1Highlight`  `DropDownList1Button1Icon`  `DropDownList1Button1InvisibleButton`
- `DropDownList1Button1NormalText`  `DropDownList1Button1UnCheck`  `DropDownList1MenuBackdrop`  `DropDownList2`  `DropDownList2Backdrop`  `DropDownList2Button1`
- `DropDownList2Button1Check`  `DropDownList2Button1ColorSwatch`  `DropDownList2Button1ColorSwatchSwatchBg`  `DropDownList2Button1ExpandArrow`  `DropDownList2Button1Highlight`  `DropDownList2Button1Icon`
- `DropDownList2Button1InvisibleButton`  `DropDownList2Button1NormalText`  `DropDownList2Button1UnCheck`  `DropDownList2MenuBackdrop`  `DropDownList3`  `DropDownList3Backdrop`
- `DropDownList3Button1`  `DropDownList3Button1Check`  `DropDownList3Button1ColorSwatch`  `DropDownList3Button1ColorSwatchSwatchBg`  `DropDownList3Button1ExpandArrow`  `DropDownList3Button1Highlight`
- `DropDownList3Button1Icon`  `DropDownList3Button1InvisibleButton`  `DropDownList3Button1NormalText`  `DropDownList3Button1UnCheck`  `DropDownList3MenuBackdrop`  `DropDownMenuButtonMixin`
- `DropDownToggleButtonMixin`  `DropdownButtonMixin`  `DropdownButtonProxyMixin`  `DropdownLoadSystemMixin`  `DropdownSelectionTextMixin`  `DropdownTextMixin`
- `DropdownWithSteppersAndLabelMixin`  `DropdownWithSteppersMixin`  `DruidAlternatePowerBarMixin`  `DruidComboPointBarMixin`  `DruidComboPointMixin`  `DungeonCompletionAlertSystem`
- `DungeonEntranceDataProviderMixin`  `DungeonEntrancePinMixin`  `DungeonsForeverClassDB`  `DungeonsForeverDB`  `DungeonsForeverExploreDB`  `DungeonsForeverFactionDB`
- `DungeonsForeverFont_body`  `DungeonsForeverFont_heading`  `DungeonsForeverFont_small`  `DungeonsForeverFont_title`  `DungeonsForeverGearDB`  `DungeonsForeverLegacyCard`
- `DungeonsForeverLegacyPage`  `DungeonsForeverLegacyPageText`  `DungeonsForeverProfDB`  `DungeonsForeverSpellDB`  `DungeonsForever_MainFrame`  `DungeonsForever_QuickBar`
- `DurabilityChest`  `DurabilityFeet`  `DurabilityFrame`  `DurabilityFrameMixin`  `DurabilityHands`  `DurabilityHead`
- `DurabilityLegs`  `DurabilityOffWeapon`  `DurabilityRanged`  `DurabilityShield`  `DurabilityShoulders`  `DurabilityWaist`
- `DurabilityWeapon`  `DurabilityWrists`  `EASY_DIFFICULTY_COLOR`  `EDIT_MODE_CLASSIC_SYSTEM_MAP`  `EDIT_MODE_GAMEPAD_SYSTEM_MAP`  `EDIT_MODE_GRID_CENTER_LINE_COLOR`
- `EDIT_MODE_GRID_LINE_COLOR`  `EDIT_MODE_LAYOUT_LINK_COLOR`  `EDIT_MODE_MODERN_SYSTEM_MAP`  `EJMicroButton`  `EJMicroButtonMixin`  `EJ_SPELL_COLOR`
- `EMPTY_BAG_SLOT_EFFECT_COLOR`  `ENCHANT_COLOR`  `ENCOUNTER_JOURNAL_SCROLL_BAR_BACKGROUND_COLOR`  `ENHANCED_CONDUIT_COLOR`  `EPIC_PURPLE_COLOR`  `EQUIPMENTFLYOUT_MULTIROW_BOTTOM_COORDS`
- `EQUIPMENTFLYOUT_MULTIROW_MIDDLE_COORDS`  `EQUIPMENTFLYOUT_MULTIROW_TOP_COORDS`  `EQUIPMENTFLYOUT_ONEROW_CENTER_COORDS`  `EQUIPMENTFLYOUT_ONEROW_LEFT_COORDS`  `EQUIPMENTFLYOUT_ONEROW_RIGHT_COORDS`  `EQUIPMENTFLYOUT_ONESLOT_LEFT_COORDS`
- `EQUIPMENTFLYOUT_ONESLOT_RIGHT_COORDS`  `EQUIPMENTMANAGER_BAGSLOTS`  `EQUIPMENTMANAGER_INVENTORYSLOTS`  `ERROR_COLOR`  `EVENTTRACE_SECRET_COLOR`  `EVENT_SCHEDULER_LOCATION_COLOR`
- `EVENT_SCHEDULER_NAME_COLOR`  `EXPANSION_COLOR_1`  `EXPANSION_COLOR_10`  `EXPANSION_COLOR_11`  `EXPANSION_COLOR_12`  `EXPANSION_COLOR_13`
- `EXPANSION_COLOR_2`  `EXPANSION_COLOR_3`  `EXPANSION_COLOR_4`  `EXPANSION_COLOR_5`  `EXPANSION_COLOR_6`  `EXPANSION_COLOR_7`
- `EXPANSION_COLOR_8`  `EXPANSION_COLOR_9`  `EXPEDITION_MAJOR_FACTION_COLOR`  `EasingUtil`  `EditModeAccountSettingsMixin`  `EditModeActionBarMixin`
- `EditModeActionBarSystemMixin`  `EditModeArchaeologyBarSystemMixin`  `EditModeArenaUnitFrameSystemMixin`  `EditModeAuraFrameSystemMixin`  `EditModeBagsSystemMixin`  `EditModeBaseDialogMixin`
- `EditModeBossUnitFrameSystemMixin`  `EditModeCastBarSystemMixin`  `EditModeChatFrameResizeButtonMixin`  `EditModeChatFrameSystemMixin`  `EditModeCheckButtonMixin`  `EditModeCooldownViewerSystemMixin`
- `EditModeDamageMeterSystemMixin`  `EditModeDurabilityFrameSystemMixin`  `EditModeEncounterBarSystemMixin`  `EditModeEncounterEventsSystemMixin`  `EditModeExtraAbilitiesSystemMixin`  `EditModeGamepadMainActionBarSystemMixin`
- `EditModeGridLineMixin`  `EditModeGridMixin`  `EditModeGridSpacingSliderMixin`  `EditModeGroupFinderSystemMixin`  `EditModeImportLayoutDialog`  `EditModeImportLayoutDialogMixin`
- `EditModeImportLayoutDialogText`  `EditModeLayoutDialog`  `EditModeLayoutDialogMixin`  `EditModeLayoutDialogText`  `EditModeLayoutManagerUtil`  `EditModeLootFrameSystemMixin`
- `EditModeLossOfControlSystemMixin`  `EditModeMagnetismManager`  `EditModeMainActionBarEndCapSystemMixin`  `EditModeManagerFrame`  `EditModeManagerFrameMixin`  `EditModeManagerFrameText`
- `EditModeManagerOptionsCategory`  `EditModeManagerSettingCheckButtonMixin`  `EditModeManagerTutorialMixin`  `EditModeMicroMenuSystemMixin`  `EditModeMinimapSystemMixin`  `EditModeObjectiveTrackerSystemMixin`
- `EditModePersonalResourceDisplaySystemMixin`  `EditModePetFrameSystemMixin`  `EditModePlayerFrameSystemMixin`  `EditModePresetLayoutManager`  `EditModeRaidWarningSystemMixin`  `EditModeSettingCheckboxMixin`
- `EditModeSettingDisplayInfoManager`  `EditModeSettingDropdownMixin`  `EditModeSettingSliderMixin`  `EditModeStatusTrackingBar1SystemMixin`  `EditModeStatusTrackingBarContainerMixin`  `EditModeStatusTrackingBarSystemMixin`
- `EditModeSwingTimerSystemMixin`  `EditModeSystemMixin`  `EditModeSystemSelectionBaseMixin`  `EditModeSystemSelectionDoubleLabelMixin`  `EditModeSystemSelectionMixin`  `EditModeSystemSettingsDialog`
- `EditModeSystemSettingsDialogMixin`  `EditModeSystemSettingsDialogText`  `EditModeSystemUtil`  `EditModeTalkingHeadFrameSystemMixin`  `EditModeTimerBarsSystemMixin`  `EditModeTotemActionBarSystemMixin`
- `EditModeUnitFrameSystemMixin`  `EditModeUnsavedChangesCheckerMixin`  `EditModeUnsavedChangesDialog`  `EditModeUnsavedChangesDialogMixin`  `EditModeUnsavedChangesDialogText`  `EditModeUtil`
- `EditModeVehicleLeaveButtonSystemMixin`  `EditModeVehicleSeatIndicatorSystemMixin`  `EffectFactoryMixin`  `EmbeddedItemTooltip`  `EmbeddedItemTooltipGarrisonFollowerTooltip`  `EmbeddedItemTooltipStatusBar`
- `EmbeddedItemTooltipStatusBarTexture`  `EmbeddedItemTooltipTextLeft1`  `EmbeddedItemTooltipTextLeft2`  `EmbeddedItemTooltipTextRight1`  `EmbeddedItemTooltipTextRight2`  `EmbeddedItemTooltipTexture1`
- `EmbeddedItemTooltipTexture10`  `EmbeddedItemTooltipTexture11`  `EmbeddedItemTooltipTexture12`  `EmbeddedItemTooltipTexture13`  `EmbeddedItemTooltipTexture14`  `EmbeddedItemTooltipTexture15`
- `EmbeddedItemTooltipTexture16`  `EmbeddedItemTooltipTexture17`  `EmbeddedItemTooltipTexture18`  `EmbeddedItemTooltipTexture19`  `EmbeddedItemTooltipTexture2`  `EmbeddedItemTooltipTexture20`
- `EmbeddedItemTooltipTexture21`  `EmbeddedItemTooltipTexture22`  `EmbeddedItemTooltipTexture23`  `EmbeddedItemTooltipTexture24`  `EmbeddedItemTooltipTexture25`  `EmbeddedItemTooltipTexture26`
- `EmbeddedItemTooltipTexture27`  `EmbeddedItemTooltipTexture28`  `EmbeddedItemTooltipTexture29`  `EmbeddedItemTooltipTexture3`  `EmbeddedItemTooltipTexture30`  `EmbeddedItemTooltipTexture4`
- `EmbeddedItemTooltipTexture5`  `EmbeddedItemTooltipTexture6`  `EmbeddedItemTooltipTexture7`  `EmbeddedItemTooltipTexture8`  `EmbeddedItemTooltipTexture9`  `EmbeddedItemTooltipTooltip`
- `EmbeddedItemTooltipTooltipStatusBar`  `EmbeddedItemTooltipTooltipStatusBarTexture`  `EmbeddedItemTooltipTooltipTextLeft1`  `EmbeddedItemTooltipTooltipTextLeft2`  `EmbeddedItemTooltipTooltipTextRight1`  `EmbeddedItemTooltipTooltipTextRight2`
- `EmbeddedItemTooltipTooltipTexture1`  `EmbeddedItemTooltipTooltipTexture10`  `EmbeddedItemTooltipTooltipTexture11`  `EmbeddedItemTooltipTooltipTexture12`  `EmbeddedItemTooltipTooltipTexture13`  `EmbeddedItemTooltipTooltipTexture14`
- `EmbeddedItemTooltipTooltipTexture15`  `EmbeddedItemTooltipTooltipTexture16`  `EmbeddedItemTooltipTooltipTexture17`  `EmbeddedItemTooltipTooltipTexture18`  `EmbeddedItemTooltipTooltipTexture19`  `EmbeddedItemTooltipTooltipTexture2`
- `EmbeddedItemTooltipTooltipTexture20`  `EmbeddedItemTooltipTooltipTexture21`  `EmbeddedItemTooltipTooltipTexture22`  `EmbeddedItemTooltipTooltipTexture23`  `EmbeddedItemTooltipTooltipTexture24`  `EmbeddedItemTooltipTooltipTexture25`
- `EmbeddedItemTooltipTooltipTexture26`  `EmbeddedItemTooltipTooltipTexture27`  `EmbeddedItemTooltipTooltipTexture28`  `EmbeddedItemTooltipTooltipTexture29`  `EmbeddedItemTooltipTooltipTexture3`  `EmbeddedItemTooltipTooltipTexture30`
- `EmbeddedItemTooltipTooltipTexture4`  `EmbeddedItemTooltipTooltipTexture5`  `EmbeddedItemTooltipTooltipTexture6`  `EmbeddedItemTooltipTooltipTexture7`  `EmbeddedItemTooltipTooltipTexture8`  `EmbeddedItemTooltipTooltipTexture9`
- `EmbeddedPurchaseButtonMixin`  `EmoteList`  `EnchantingItemButtonAnimMixin`  `EncounterBar`  `EncounterBarMixin`  `EncounterJournalLinkButtonMixin`
- `EntitlementDeliveredAlertSystem`  `Enum`  `EnumUtil`  `EquipmentFlyoutFrame`  `EquipmentFlyoutFrameButtons`  `EquipmentFlyoutFrameHighlight`
- `EquipmentFlyoutMixin`  `EquipmentManager`  `ErrorFont`  `EssentialCooldownViewer`  `EssentialCooldownViewerMixin`  `Event`
- `EventButtonMixin`  `EventEditBoxMixin`  `EventFrameMixin`  `EventRegistry`  `EventSchedulerAnimationManager`  `EventSchedulerBaseEntryMixin`
- `EventSchedulerBaseLabelMixin`  `EventSchedulerMixin`  `EventSchedulerOngoingEntryMixin`  `EventSchedulerReminderManager`  `EventSchedulerScheduledEntryMixin`  `EventScrollFrameMixin`
- `EventToastAnimationsMixin`  `EventToastChallengeModeToastMixin`  `EventToastFlightpointDiscoveredMixin`  `EventToastHideButtonMixin`  `EventToastHouseUpgradeAvailableMixin`  `EventToastManagerCapstoneUnlockedMixin`
- `EventToastManagerFrame`  `EventToastManagerFrameMixin`  `EventToastManagerMixin`  `EventToastManagerNormalBlockTextMixin`  `EventToastManagerNormalMixin`  `EventToastManagerNormalSingleLineMixin`
- `EventToastManagerNormalTitleAndSubtitleMixin`  `EventToastManagerSideDisplay`  `EventToastManagerSideDisplayMixin`  `EventToastManagerSingleLineWithIconMixin`  `EventToastScenarioBaseToastMixin`  `EventToastScenarioExpandToastMixin`
- `EventToastScenarioToastMixin`  `EventToastScoreboardMixin`  `EventToastWeeklyContentsMixin`  `EventToastWeeklyRewardToastMixin`  `EventToastWeeklyRewardUpgradeToastMixin`  `EventToastWithIconBaseMixin`
- `EventToastWithIconLargeTextMixin`  `EventToastWithIconNormalMixin`  `EventToastWithIconWithRarityMixin`  `EventUtil`  `ExhaustionTickMixin`  `ExpBarMixin`
- `ExpandBarMixin`  `ExpansionLandingPageMinimapButton`  `ExpansionLandingPageMinimapButtonMixin`  `ExpansionLandingPageMode`  `ExportDataStreamMixin`  `ExportUtil`
- `ExternalDefensivesFrame`  `ExternalDefensivesFrameMixin`  `ExternalEventURLMinimapButtonMixin`  `ExternalEventURLMinimapButtonStyle`  `ExtraAbilityContainer`  `ExtraAbilityContainerMixin`
- `ExtraActionBarFrame`  `ExtraActionButton1`  `ExtraActionButton1Cooldown`  `ExtraActionButton1Count`  `ExtraActionButton1Flash`  `ExtraActionButton1HotKey`
- `ExtraActionButton1Icon`  `ExtraActionButtonMixin`  `FACTION_AT_WAR_COLOR`  `FACTION_BAR_COLORS`  `FACTION_GREEN_COLOR`  `FACTION_LABELS`
- `FACTION_LABELS_FROM_STRING`  `FACTION_LOGO_TEXTURES`  `FACTION_ORANGE_COLOR`  `FACTION_RED_COLOR`  `FACTION_YELLOW_COLOR`  `FADEFRAMES`
- `FAIR_DIFFICULTY_COLOR`  `FLAME_MAJOR_FACTION_COLOR`  `FLASHFRAMES`  `FOLLOWER_QUALITY_COLORS`  `FRAMESTACK_FRAME_COLOR`  `FRAMESTACK_HIDDEN_COLOR`
- `FRAMESTACK_REGION_COLOR`  `FRIENDLY_STATUS_COLOR`  `FRIENDSFRAME_PLUNDERSTORM_SUBFRAMES`  `FRIENDSFRAME_SOCIALUI_ALLOWED_SUBFRAMES`  `FRIENDSFRAME_SUBFRAMES`  `FRIENDS_BNET_BACKGROUND_COLOR`
- `FRIENDS_BNET_NAME_COLOR`  `FRIENDS_BROADCAST_TIME_COLOR`  `FRIENDS_GRAY_COLOR`  `FRIENDS_OFFLINE_BACKGROUND_COLOR`  `FRIENDS_OTHER_NAME_COLOR`  `FRIENDS_WOW_BACKGROUND_COLOR`
- `FRIENDS_WOW_NAME_COLOR`  `Fancy12Font`  `Fancy14Font`  `Fancy16Font`  `Fancy18Font`  `Fancy20Font`
- `Fancy22Font`  `Fancy24Font`  `Fancy27Font`  `Fancy30Font`  `Fancy32Font`  `Fancy36Font`
- `Fancy40Font`  `Fancy48Font`  `FilledFlipbookAnimMixin`  `FlagsMixin`  `FlagsUtil`  `FlagsUtilConstants`
- `FlightPointDataProviderMixin`  `FlightPointPinMixin`  `FloatingBattlePetTooltip`  `FloatingChatFrameClickAnywhereButtonMixin`  `FloatingChatFrameDockMixin`  `FloatingChatFrameManager`
- `FloatingChatFrameMixin`  `FloatingGarrisonFollowerAbilityTooltip`  `FloatingGarrisonFollowerTooltip`  `FloatingGarrisonMissionTooltip`  `FloatingGarrisonShipyardFollowerTooltip`  `FloatingPetBattleAbilityTooltip`
- `FlyoutButtonMixin`  `FlyoutPopupButtonMixin`  `FlyoutPopupMixin`  `FocusFontSmall`  `FocusFrame`  `FocusFrameBG`
- `FocusFrameMixin`  `FocusFramePowerBarAlt`  `FocusFramePowerBarAltCounterBar`  `FocusFramePowerBarAltCounterBarDigit1`  `FocusFramePowerBarAltCounterBarDigit2`  `FocusFramePowerBarAltCounterBarDigit3`
- `FocusFramePowerBarAltCounterBarDigit4`  `FocusFramePowerBarAltCounterBarDigit5`  `FocusFramePowerBarAltCounterBarDigit6`  `FocusFramePowerBarAltCounterBarDigit7`  `FocusFramePowerBarAltFill`  `FocusFramePowerBarAltFlash`
- `FocusFramePowerBarAltStatusFrame`  `FocusFramePowerBarAltStatusFrameText`  `FocusFrameSpellBar`  `FocusFrameToT`  `FocusFrameToTDebuff1`  `FocusFrameToTDebuff1Border`
- `FocusFrameToTDebuff1Cooldown`  `FocusFrameToTDebuff1Icon`  `FocusFrameToTDebuff2`  `FocusFrameToTDebuff2Border`  `FocusFrameToTDebuff2Cooldown`  `FocusFrameToTDebuff2Icon`
- `FocusFrameToTDebuff3`  `FocusFrameToTDebuff3Border`  `FocusFrameToTDebuff3Cooldown`  `FocusFrameToTDebuff3Icon`  `FocusFrameToTDebuff4`  `FocusFrameToTDebuff4Border`
- `FocusFrameToTDebuff4Cooldown`  `FocusFrameToTDebuff4Icon`  `FocusFrameValue`  `FocusFramesInterfaceMixin`  `FogOfWarDataProviderMixin`  `FogOfWarFrameMixin`
- `FogOfWarPinMixin`  `FontableFrameMixin`  `ForeverHub`  `ForeverHubChatBar`  `ForeverHubDB`  `ForeverHubExperience`
- `ForeverHubInventory`  `ForeverHubInventoryBg`  `ForeverHubInventoryCloseButton`  `ForeverHubInventoryInset`  `ForeverHubInventoryPortrait`  `ForeverHubInventorySearch`
- `ForeverHubInventorySearchClearButton`  `ForeverHubInventorySearchSearchIcon`  `ForeverHubInventoryTitleText`  `ForeverHubItem1`  `ForeverHubItem10`  `ForeverHubItem10Cooldown`
- `ForeverHubItem10Count`  `ForeverHubItem10IconQuestTexture`  `ForeverHubItem10IconTexture`  `ForeverHubItem10NormalTexture`  `ForeverHubItem10SearchOverlay`  `ForeverHubItem10Stock`
- `ForeverHubItem11`  `ForeverHubItem11Cooldown`  `ForeverHubItem11Count`  `ForeverHubItem11IconQuestTexture`  `ForeverHubItem11IconTexture`  `ForeverHubItem11NormalTexture`
- `ForeverHubItem11SearchOverlay`  `ForeverHubItem11Stock`  `ForeverHubItem12`  `ForeverHubItem12Cooldown`  `ForeverHubItem12Count`  `ForeverHubItem12IconQuestTexture`
- `ForeverHubItem12IconTexture`  `ForeverHubItem12NormalTexture`  `ForeverHubItem12SearchOverlay`  `ForeverHubItem12Stock`  `ForeverHubItem13`  `ForeverHubItem13Cooldown`
- `ForeverHubItem13Count`  `ForeverHubItem13IconQuestTexture`  `ForeverHubItem13IconTexture`  `ForeverHubItem13NormalTexture`  `ForeverHubItem13SearchOverlay`  `ForeverHubItem13Stock`
- `ForeverHubItem14`  `ForeverHubItem14Cooldown`  `ForeverHubItem14Count`  `ForeverHubItem14IconQuestTexture`  `ForeverHubItem14IconTexture`  `ForeverHubItem14NormalTexture`
- `ForeverHubItem14SearchOverlay`  `ForeverHubItem14Stock`  `ForeverHubItem15`  `ForeverHubItem15Cooldown`  `ForeverHubItem15Count`  `ForeverHubItem15IconQuestTexture`
- `ForeverHubItem15IconTexture`  `ForeverHubItem15NormalTexture`  `ForeverHubItem15SearchOverlay`  `ForeverHubItem15Stock`  `ForeverHubItem16`  `ForeverHubItem16Cooldown`
- `ForeverHubItem16Count`  `ForeverHubItem16IconQuestTexture`  `ForeverHubItem16IconTexture`  `ForeverHubItem16NormalTexture`  `ForeverHubItem16SearchOverlay`  `ForeverHubItem16Stock`
- `ForeverHubItem17`  `ForeverHubItem17Cooldown`  `ForeverHubItem17Count`  `ForeverHubItem17IconQuestTexture`  `ForeverHubItem17IconTexture`  `ForeverHubItem17NormalTexture`
- `ForeverHubItem17SearchOverlay`  `ForeverHubItem17Stock`  `ForeverHubItem18`  `ForeverHubItem18Cooldown`  `ForeverHubItem18Count`  `ForeverHubItem18IconQuestTexture`
- `ForeverHubItem18IconTexture`  `ForeverHubItem18NormalTexture`  `ForeverHubItem18SearchOverlay`  `ForeverHubItem18Stock`  `ForeverHubItem19`  `ForeverHubItem19Cooldown`
- `ForeverHubItem19Count`  `ForeverHubItem19IconQuestTexture`  `ForeverHubItem19IconTexture`  `ForeverHubItem19NormalTexture`  `ForeverHubItem19SearchOverlay`  `ForeverHubItem19Stock`
- `ForeverHubItem1Cooldown`  `ForeverHubItem1Count`  `ForeverHubItem1IconQuestTexture`  `ForeverHubItem1IconTexture`  `ForeverHubItem1NormalTexture`  `ForeverHubItem1SearchOverlay`
- `ForeverHubItem1Stock`  `ForeverHubItem2`  `ForeverHubItem20`  `ForeverHubItem20Cooldown`  `ForeverHubItem20Count`  `ForeverHubItem20IconQuestTexture`
- `ForeverHubItem20IconTexture`  `ForeverHubItem20NormalTexture`  `ForeverHubItem20SearchOverlay`  `ForeverHubItem20Stock`  `ForeverHubItem21`  `ForeverHubItem21Cooldown`
- `ForeverHubItem21Count`  `ForeverHubItem21IconQuestTexture`  `ForeverHubItem21IconTexture`  `ForeverHubItem21NormalTexture`  `ForeverHubItem21SearchOverlay`  `ForeverHubItem21Stock`
- `ForeverHubItem22`  `ForeverHubItem22Cooldown`  `ForeverHubItem22Count`  `ForeverHubItem22IconQuestTexture`  `ForeverHubItem22IconTexture`  `ForeverHubItem22NormalTexture`
- `ForeverHubItem22SearchOverlay`  `ForeverHubItem22Stock`  `ForeverHubItem23`  `ForeverHubItem23Cooldown`  `ForeverHubItem23Count`  `ForeverHubItem23IconQuestTexture`
- `ForeverHubItem23IconTexture`  `ForeverHubItem23NormalTexture`  `ForeverHubItem23SearchOverlay`  `ForeverHubItem23Stock`  `ForeverHubItem24`  `ForeverHubItem24Cooldown`
- `ForeverHubItem24Count`  `ForeverHubItem24IconQuestTexture`  `ForeverHubItem24IconTexture`  `ForeverHubItem24NormalTexture`  `ForeverHubItem24SearchOverlay`  `ForeverHubItem24Stock`
- `ForeverHubItem25`  `ForeverHubItem25Cooldown`  `ForeverHubItem25Count`  `ForeverHubItem25IconQuestTexture`  `ForeverHubItem25IconTexture`  `ForeverHubItem25NormalTexture`
- `ForeverHubItem25SearchOverlay`  `ForeverHubItem25Stock`  `ForeverHubItem26`  `ForeverHubItem26Cooldown`  `ForeverHubItem26Count`  `ForeverHubItem26IconQuestTexture`
- `ForeverHubItem26IconTexture`  `ForeverHubItem26NormalTexture`  `ForeverHubItem26SearchOverlay`  `ForeverHubItem26Stock`  `ForeverHubItem27`  `ForeverHubItem27Cooldown`
- `ForeverHubItem27Count`  `ForeverHubItem27IconQuestTexture`  `ForeverHubItem27IconTexture`  `ForeverHubItem27NormalTexture`  `ForeverHubItem27SearchOverlay`  `ForeverHubItem27Stock`
- `ForeverHubItem28`  `ForeverHubItem28Cooldown`  `ForeverHubItem28Count`  `ForeverHubItem28IconQuestTexture`  `ForeverHubItem28IconTexture`  `ForeverHubItem28NormalTexture`
- `ForeverHubItem28SearchOverlay`  `ForeverHubItem28Stock`  `ForeverHubItem29`  `ForeverHubItem29Cooldown`  `ForeverHubItem29Count`  `ForeverHubItem29IconQuestTexture`
- `ForeverHubItem29IconTexture`  `ForeverHubItem29NormalTexture`  `ForeverHubItem29SearchOverlay`  `ForeverHubItem29Stock`  `ForeverHubItem2Cooldown`  `ForeverHubItem2Count`
- `ForeverHubItem2IconQuestTexture`  `ForeverHubItem2IconTexture`  `ForeverHubItem2NormalTexture`  `ForeverHubItem2SearchOverlay`  `ForeverHubItem2Stock`  `ForeverHubItem3`
- `ForeverHubItem30`  `ForeverHubItem30Cooldown`  `ForeverHubItem30Count`  `ForeverHubItem30IconQuestTexture`  `ForeverHubItem30IconTexture`  `ForeverHubItem30NormalTexture`
- `ForeverHubItem30SearchOverlay`  `ForeverHubItem30Stock`  `ForeverHubItem31`  `ForeverHubItem31Cooldown`  `ForeverHubItem31Count`  `ForeverHubItem31IconQuestTexture`
- `ForeverHubItem31IconTexture`  `ForeverHubItem31NormalTexture`  `ForeverHubItem31SearchOverlay`  `ForeverHubItem31Stock`  `ForeverHubItem32`  `ForeverHubItem32Cooldown`
- `ForeverHubItem32Count`  `ForeverHubItem32IconQuestTexture`  `ForeverHubItem32IconTexture`  `ForeverHubItem32NormalTexture`  `ForeverHubItem32SearchOverlay`  `ForeverHubItem32Stock`
- `ForeverHubItem33`  `ForeverHubItem33Cooldown`  `ForeverHubItem33Count`  `ForeverHubItem33IconQuestTexture`  `ForeverHubItem33IconTexture`  `ForeverHubItem33NormalTexture`
- `ForeverHubItem33SearchOverlay`  `ForeverHubItem33Stock`  `ForeverHubItem34`  `ForeverHubItem34Cooldown`  `ForeverHubItem34Count`  `ForeverHubItem34IconQuestTexture`
- `ForeverHubItem34IconTexture`  `ForeverHubItem34NormalTexture`  `ForeverHubItem34SearchOverlay`  `ForeverHubItem34Stock`  `ForeverHubItem35`  `ForeverHubItem35Cooldown`
- `ForeverHubItem35Count`  `ForeverHubItem35IconQuestTexture`  `ForeverHubItem35IconTexture`  `ForeverHubItem35NormalTexture`  `ForeverHubItem35SearchOverlay`  `ForeverHubItem35Stock`
- `ForeverHubItem36`  `ForeverHubItem36Cooldown`  `ForeverHubItem36Count`  `ForeverHubItem36IconQuestTexture`  `ForeverHubItem36IconTexture`  `ForeverHubItem36NormalTexture`
- `ForeverHubItem36SearchOverlay`  `ForeverHubItem36Stock`  `ForeverHubItem37`  `ForeverHubItem37Cooldown`  `ForeverHubItem37Count`  `ForeverHubItem37IconQuestTexture`
- `ForeverHubItem37IconTexture`  `ForeverHubItem37NormalTexture`  `ForeverHubItem37SearchOverlay`  `ForeverHubItem37Stock`  `ForeverHubItem38`  `ForeverHubItem38Cooldown`
- `ForeverHubItem38Count`  `ForeverHubItem38IconQuestTexture`  `ForeverHubItem38IconTexture`  `ForeverHubItem38NormalTexture`  `ForeverHubItem38SearchOverlay`  `ForeverHubItem38Stock`
- `ForeverHubItem39`  `ForeverHubItem39Cooldown`  `ForeverHubItem39Count`  `ForeverHubItem39IconQuestTexture`  `ForeverHubItem39IconTexture`  `ForeverHubItem39NormalTexture`
- `ForeverHubItem39SearchOverlay`  `ForeverHubItem39Stock`  `ForeverHubItem3Cooldown`  `ForeverHubItem3Count`  `ForeverHubItem3IconQuestTexture`  `ForeverHubItem3IconTexture`
- `ForeverHubItem3NormalTexture`  `ForeverHubItem3SearchOverlay`  `ForeverHubItem3Stock`  `ForeverHubItem4`  `ForeverHubItem40`  `ForeverHubItem40Cooldown`
- `ForeverHubItem40Count`  `ForeverHubItem40IconQuestTexture`  `ForeverHubItem40IconTexture`  `ForeverHubItem40NormalTexture`  `ForeverHubItem40SearchOverlay`  `ForeverHubItem40Stock`
- `ForeverHubItem41`  `ForeverHubItem41Cooldown`  `ForeverHubItem41Count`  `ForeverHubItem41IconQuestTexture`  `ForeverHubItem41IconTexture`  `ForeverHubItem41NormalTexture`
- `ForeverHubItem41SearchOverlay`  `ForeverHubItem41Stock`  `ForeverHubItem42`  `ForeverHubItem42Cooldown`  `ForeverHubItem42Count`  `ForeverHubItem42IconQuestTexture`
- `ForeverHubItem42IconTexture`  `ForeverHubItem42NormalTexture`  `ForeverHubItem42SearchOverlay`  `ForeverHubItem42Stock`  `ForeverHubItem43`  `ForeverHubItem43Cooldown`
- `ForeverHubItem43Count`  `ForeverHubItem43IconQuestTexture`  `ForeverHubItem43IconTexture`  `ForeverHubItem43NormalTexture`  `ForeverHubItem43SearchOverlay`  `ForeverHubItem43Stock`
- `ForeverHubItem44`  `ForeverHubItem44Cooldown`  `ForeverHubItem44Count`  `ForeverHubItem44IconQuestTexture`  `ForeverHubItem44IconTexture`  `ForeverHubItem44NormalTexture`
- `ForeverHubItem44SearchOverlay`  `ForeverHubItem44Stock`  `ForeverHubItem45`  `ForeverHubItem45Cooldown`  `ForeverHubItem45Count`  `ForeverHubItem45IconQuestTexture`
- `ForeverHubItem45IconTexture`  `ForeverHubItem45NormalTexture`  `ForeverHubItem45SearchOverlay`  `ForeverHubItem45Stock`  `ForeverHubItem46`  `ForeverHubItem46Cooldown`
- `ForeverHubItem46Count`  `ForeverHubItem46IconQuestTexture`  `ForeverHubItem46IconTexture`  `ForeverHubItem46NormalTexture`  `ForeverHubItem46SearchOverlay`  `ForeverHubItem46Stock`
- `ForeverHubItem47`  `ForeverHubItem47Cooldown`  `ForeverHubItem47Count`  `ForeverHubItem47IconQuestTexture`  `ForeverHubItem47IconTexture`  `ForeverHubItem47NormalTexture`
- `ForeverHubItem47SearchOverlay`  `ForeverHubItem47Stock`  `ForeverHubItem48`  `ForeverHubItem48Cooldown`  `ForeverHubItem48Count`  `ForeverHubItem48IconQuestTexture`
- `ForeverHubItem48IconTexture`  `ForeverHubItem48NormalTexture`  `ForeverHubItem48SearchOverlay`  `ForeverHubItem48Stock`  `ForeverHubItem49`  `ForeverHubItem49Cooldown`
- `ForeverHubItem49Count`  `ForeverHubItem49IconQuestTexture`  `ForeverHubItem49IconTexture`  `ForeverHubItem49NormalTexture`  `ForeverHubItem49SearchOverlay`  `ForeverHubItem49Stock`
- `ForeverHubItem4Cooldown`  `ForeverHubItem4Count`  `ForeverHubItem4IconQuestTexture`  `ForeverHubItem4IconTexture`  `ForeverHubItem4NormalTexture`  `ForeverHubItem4SearchOverlay`
- `ForeverHubItem4Stock`  `ForeverHubItem5`  `ForeverHubItem50`  `ForeverHubItem50Cooldown`  `ForeverHubItem50Count`  `ForeverHubItem50IconQuestTexture`
- `ForeverHubItem50IconTexture`  `ForeverHubItem50NormalTexture`  `ForeverHubItem50SearchOverlay`  `ForeverHubItem50Stock`  `ForeverHubItem51`  `ForeverHubItem51Cooldown`
- `ForeverHubItem51Count`  `ForeverHubItem51IconQuestTexture`  `ForeverHubItem51IconTexture`  `ForeverHubItem51NormalTexture`  `ForeverHubItem51SearchOverlay`  `ForeverHubItem51Stock`
- `ForeverHubItem52`  `ForeverHubItem52Cooldown`  `ForeverHubItem52Count`  `ForeverHubItem52IconQuestTexture`  `ForeverHubItem52IconTexture`  `ForeverHubItem52NormalTexture`
- `ForeverHubItem52SearchOverlay`  `ForeverHubItem52Stock`  `ForeverHubItem53`  `ForeverHubItem53Cooldown`  `ForeverHubItem53Count`  `ForeverHubItem53IconQuestTexture`
- `ForeverHubItem53IconTexture`  `ForeverHubItem53NormalTexture`  `ForeverHubItem53SearchOverlay`  `ForeverHubItem53Stock`  `ForeverHubItem54`  `ForeverHubItem54Cooldown`
- `ForeverHubItem54Count`  `ForeverHubItem54IconQuestTexture`  `ForeverHubItem54IconTexture`  `ForeverHubItem54NormalTexture`  `ForeverHubItem54SearchOverlay`  `ForeverHubItem54Stock`
- `ForeverHubItem55`  `ForeverHubItem55Cooldown`  `ForeverHubItem55Count`  `ForeverHubItem55IconQuestTexture`  `ForeverHubItem55IconTexture`  `ForeverHubItem55NormalTexture`
- `ForeverHubItem55SearchOverlay`  `ForeverHubItem55Stock`  `ForeverHubItem56`  `ForeverHubItem56Cooldown`  `ForeverHubItem56Count`  `ForeverHubItem56IconQuestTexture`
- `ForeverHubItem56IconTexture`  `ForeverHubItem56NormalTexture`  `ForeverHubItem56SearchOverlay`  `ForeverHubItem56Stock`  `ForeverHubItem57`  `ForeverHubItem57Cooldown`
- `ForeverHubItem57Count`  `ForeverHubItem57IconQuestTexture`  `ForeverHubItem57IconTexture`  `ForeverHubItem57NormalTexture`  `ForeverHubItem57SearchOverlay`  `ForeverHubItem57Stock`
- `ForeverHubItem58`  `ForeverHubItem58Cooldown`  `ForeverHubItem58Count`  `ForeverHubItem58IconQuestTexture`  `ForeverHubItem58IconTexture`  `ForeverHubItem58NormalTexture`
- `ForeverHubItem58SearchOverlay`  `ForeverHubItem58Stock`  `ForeverHubItem59`  `ForeverHubItem59Cooldown`  `ForeverHubItem59Count`  `ForeverHubItem59IconQuestTexture`
- `ForeverHubItem59IconTexture`  `ForeverHubItem59NormalTexture`  `ForeverHubItem59SearchOverlay`  `ForeverHubItem59Stock`  `ForeverHubItem5Cooldown`  `ForeverHubItem5Count`
- `ForeverHubItem5IconQuestTexture`  `ForeverHubItem5IconTexture`  `ForeverHubItem5NormalTexture`  `ForeverHubItem5SearchOverlay`  `ForeverHubItem5Stock`  `ForeverHubItem6`
- `ForeverHubItem60`  `ForeverHubItem60Cooldown`  `ForeverHubItem60Count`  `ForeverHubItem60IconQuestTexture`  `ForeverHubItem60IconTexture`  `ForeverHubItem60NormalTexture`
- `ForeverHubItem60SearchOverlay`  `ForeverHubItem60Stock`  `ForeverHubItem61`  `ForeverHubItem61Cooldown`  `ForeverHubItem61Count`  `ForeverHubItem61IconQuestTexture`
- `ForeverHubItem61IconTexture`  `ForeverHubItem61NormalTexture`  `ForeverHubItem61SearchOverlay`  `ForeverHubItem61Stock`  `ForeverHubItem62`  `ForeverHubItem62Cooldown`
- `ForeverHubItem62Count`  `ForeverHubItem62IconQuestTexture`  `ForeverHubItem62IconTexture`  `ForeverHubItem62NormalTexture`  `ForeverHubItem62SearchOverlay`  `ForeverHubItem62Stock`
- `ForeverHubItem63`  `ForeverHubItem63Cooldown`  `ForeverHubItem63Count`  `ForeverHubItem63IconQuestTexture`  `ForeverHubItem63IconTexture`  `ForeverHubItem63NormalTexture`
- `ForeverHubItem63SearchOverlay`  `ForeverHubItem63Stock`  `ForeverHubItem64`  `ForeverHubItem64Cooldown`  `ForeverHubItem64Count`  `ForeverHubItem64IconQuestTexture`
- `ForeverHubItem64IconTexture`  `ForeverHubItem64NormalTexture`  `ForeverHubItem64SearchOverlay`  `ForeverHubItem64Stock`  `ForeverHubItem65`  `ForeverHubItem65Cooldown`
- `ForeverHubItem65Count`  `ForeverHubItem65IconQuestTexture`  `ForeverHubItem65IconTexture`  `ForeverHubItem65NormalTexture`  `ForeverHubItem65SearchOverlay`  `ForeverHubItem65Stock`
- `ForeverHubItem66`  `ForeverHubItem66Cooldown`  `ForeverHubItem66Count`  `ForeverHubItem66IconQuestTexture`  `ForeverHubItem66IconTexture`  `ForeverHubItem66NormalTexture`
- `ForeverHubItem66SearchOverlay`  `ForeverHubItem66Stock`  `ForeverHubItem67`  `ForeverHubItem67Cooldown`  `ForeverHubItem67Count`  `ForeverHubItem67IconQuestTexture`
- `ForeverHubItem67IconTexture`  `ForeverHubItem67NormalTexture`  `ForeverHubItem67SearchOverlay`  `ForeverHubItem67Stock`  `ForeverHubItem68`  `ForeverHubItem68Cooldown`
- `ForeverHubItem68Count`  `ForeverHubItem68IconQuestTexture`  `ForeverHubItem68IconTexture`  `ForeverHubItem68NormalTexture`  `ForeverHubItem68SearchOverlay`  `ForeverHubItem68Stock`
- `ForeverHubItem69`  `ForeverHubItem69Cooldown`  `ForeverHubItem69Count`  `ForeverHubItem69IconQuestTexture`  `ForeverHubItem69IconTexture`  `ForeverHubItem69NormalTexture`
- `ForeverHubItem69SearchOverlay`  `ForeverHubItem69Stock`  `ForeverHubItem6Cooldown`  `ForeverHubItem6Count`  `ForeverHubItem6IconQuestTexture`  `ForeverHubItem6IconTexture`
- `ForeverHubItem6NormalTexture`  `ForeverHubItem6SearchOverlay`  `ForeverHubItem6Stock`  `ForeverHubItem7`  `ForeverHubItem70`  `ForeverHubItem70Cooldown`
- `ForeverHubItem70Count`  `ForeverHubItem70IconQuestTexture`  `ForeverHubItem70IconTexture`  `ForeverHubItem70NormalTexture`  `ForeverHubItem70SearchOverlay`  `ForeverHubItem70Stock`
- `ForeverHubItem71`  `ForeverHubItem71Cooldown`  `ForeverHubItem71Count`  `ForeverHubItem71IconQuestTexture`  `ForeverHubItem71IconTexture`  `ForeverHubItem71NormalTexture`
- `ForeverHubItem71SearchOverlay`  `ForeverHubItem71Stock`  `ForeverHubItem72`  `ForeverHubItem72Cooldown`  `ForeverHubItem72Count`  `ForeverHubItem72IconQuestTexture`
- `ForeverHubItem72IconTexture`  `ForeverHubItem72NormalTexture`  `ForeverHubItem72SearchOverlay`  `ForeverHubItem72Stock`  `ForeverHubItem73`  `ForeverHubItem73Cooldown`
- `ForeverHubItem73Count`  `ForeverHubItem73IconQuestTexture`  `ForeverHubItem73IconTexture`  `ForeverHubItem73NormalTexture`  `ForeverHubItem73SearchOverlay`  `ForeverHubItem73Stock`
- `ForeverHubItem74`  `ForeverHubItem74Cooldown`  `ForeverHubItem74Count`  `ForeverHubItem74IconQuestTexture`  `ForeverHubItem74IconTexture`  `ForeverHubItem74NormalTexture`
- `ForeverHubItem74SearchOverlay`  `ForeverHubItem74Stock`  `ForeverHubItem75`  `ForeverHubItem75Cooldown`  `ForeverHubItem75Count`  `ForeverHubItem75IconQuestTexture`
- `ForeverHubItem75IconTexture`  `ForeverHubItem75NormalTexture`  `ForeverHubItem75SearchOverlay`  `ForeverHubItem75Stock`  `ForeverHubItem76`  `ForeverHubItem76Cooldown`
- `ForeverHubItem76Count`  `ForeverHubItem76IconQuestTexture`  `ForeverHubItem76IconTexture`  `ForeverHubItem76NormalTexture`  `ForeverHubItem76SearchOverlay`  `ForeverHubItem76Stock`
- `ForeverHubItem77`  `ForeverHubItem77Cooldown`  `ForeverHubItem77Count`  `ForeverHubItem77IconQuestTexture`  `ForeverHubItem77IconTexture`  `ForeverHubItem77NormalTexture`
- `ForeverHubItem77SearchOverlay`  `ForeverHubItem77Stock`  `ForeverHubItem78`  `ForeverHubItem78Cooldown`  `ForeverHubItem78Count`  `ForeverHubItem78IconQuestTexture`
- `ForeverHubItem78IconTexture`  `ForeverHubItem78NormalTexture`  `ForeverHubItem78SearchOverlay`  `ForeverHubItem78Stock`  `ForeverHubItem79`  `ForeverHubItem79Cooldown`
- `ForeverHubItem79Count`  `ForeverHubItem79IconQuestTexture`  `ForeverHubItem79IconTexture`  `ForeverHubItem79NormalTexture`  `ForeverHubItem79SearchOverlay`  `ForeverHubItem79Stock`
- `ForeverHubItem7Cooldown`  `ForeverHubItem7Count`  `ForeverHubItem7IconQuestTexture`  `ForeverHubItem7IconTexture`  `ForeverHubItem7NormalTexture`  `ForeverHubItem7SearchOverlay`
- `ForeverHubItem7Stock`  `ForeverHubItem8`  `ForeverHubItem80`  `ForeverHubItem80Cooldown`  `ForeverHubItem80Count`  `ForeverHubItem80IconQuestTexture`
- `ForeverHubItem80IconTexture`  `ForeverHubItem80NormalTexture`  `ForeverHubItem80SearchOverlay`  `ForeverHubItem80Stock`  `ForeverHubItem8Cooldown`  `ForeverHubItem8Count`
- `ForeverHubItem8IconQuestTexture`  `ForeverHubItem8IconTexture`  `ForeverHubItem8NormalTexture`  `ForeverHubItem8SearchOverlay`  `ForeverHubItem8Stock`  `ForeverHubItem9`
- `ForeverHubItem9Cooldown`  `ForeverHubItem9Count`  `ForeverHubItem9IconQuestTexture`  `ForeverHubItem9IconTexture`  `ForeverHubItem9NormalTexture`  `ForeverHubItem9SearchOverlay`
- `ForeverHubItem9Stock`  `ForeverHubMinimapButton`  `ForeverHubPerformance`  `ForeverHubReminders`  `FormattingUtil`  `FrameCloneManager`
- `FrameGlowMixin`  `FrameUtil`  `FrameUtilQuadrantEnum`  `FrameWatcher`  `FramerateFrame`  `FramerateFrameMixin`
- `FriendRequestsListRealIDWarningMixin`  `FriendRequestsListSocialCardAcceptButtonMixin`  `FriendRequestsListSocialCardDeclineButtonMixin`  `FriendRequestsListSocialCardMixin`  `FriendRequestsListSocialViewMixin`  `FriendsBroadcastFrameMixin`
- `FriendsFont_11`  `FriendsFont_Large`  `FriendsFont_Normal`  `FriendsFont_Small`  `FriendsFont_UserText`  `FriendsFrame`
- `FriendsFrameAddFriendButton`  `FriendsFrameAddFriendButtonMixin`  `FriendsFrameAddFriendButtonText`  `FriendsFrameBattlenetFrame`  `FriendsFrameBattlenetFrameText`  `FriendsFrameBattlenetFrameTexture`
- `FriendsFrameBg`  `FriendsFrameCloseButton`  `FriendsFrameIcon`  `FriendsFrameInset`  `FriendsFrameInviteTemplateMixin`  `FriendsFramePortrait`
- `FriendsFrameSendMessageButton`  `FriendsFrameSendMessageButtonText`  `FriendsFrameStatusDropdown`  `FriendsFrameTab1`  `FriendsFrameTab3`  `FriendsFrameTab4`
- `FriendsFrameTabMixin`  `FriendsFrameText`  `FriendsFrameTitleText`  `FriendsFriendsButtonMixin`  `FriendsFriendsFrame`  `FriendsFriendsFrameDropdown`
- `FriendsFriendsFrameMixin`  `FriendsFriendsFrameText`  `FriendsFriendsWaitFrameMixin`  `FriendsIgnoreListMixin`  `FriendsListButtonMixin`  `FriendsListFrame`
- `FriendsListFrameBattlenetIcon`  `FriendsListFrameContinueButton`  `FriendsListFrameContinueButtonText`  `FriendsListFrameLeft`  `FriendsListFramePlayerIcon`  `FriendsListFrameTitle`
- `FriendsListSocialCardFavoriteDisplayMixin`  `FriendsListSocialCardMixin`  `FriendsListSocialCardPartyButtonMixin`  `FriendsListSocialCardRAFSummonButtonMixin`  `FriendsListSocialCardStateDisplayMixin`  `FriendsListSocialViewMixin`
- `FriendsListUtil`  `FriendsPlotPinMixin`  `FriendsTabHeader`  `FriendsTabHeaderMixin`  `FriendsTabMixin`  `FriendsTooltip`
- `FriendsTooltipBroadcastIcon`  `FriendsTooltipBroadcastText`  `FriendsTooltipGameAccount1Info`  `FriendsTooltipGameAccount1Name`  `FriendsTooltipGameAccount2Info`  `FriendsTooltipGameAccount2Name`
- `FriendsTooltipGameAccount3Info`  `FriendsTooltipGameAccount3Name`  `FriendsTooltipGameAccount4Info`  `FriendsTooltipGameAccount4Name`  `FriendsTooltipGameAccount5Info`  `FriendsTooltipGameAccount5Name`
- `FriendsTooltipGameAccountMany`  `FriendsTooltipHeader`  `FriendsTooltipLastOnline`  `FriendsTooltipNoteIcon`  `FriendsTooltipNoteText`  `FriendsTooltipOtherGameAccounts`
- `FullResourcePulse`  `FullscreenBrowserSpinnerFadeOutAnimMixin`  `FullscreenBrowserSpinnerFrame`  `FullscreenBrowserSpinnerMixin`  `FunctionUtil`  `FyrakkFlightVignettePinMixin`
- `GAINING_THREAT_COLOR`  `GAMEPAD_BUTTON_ANY_DOWN`  `GAMEPAD_BUTTON_ANY_DOWN_OR_UP`  `GAMEPAD_BUTTON_ANY_UP`  `GAMEPAD_SMARTNAV_CURSOR_COLOR`  `GAMEPAD_SMARTNAV_TARGETING_CURSOR_COLOR`
- `GAMEPAD_TAB_INDICATOR_BUTTON_INPUT_ICON_DISABLED_COLOR`  `GAME_TOOLTIP_BACKDROP_STYLE_AZERITE_ITEM`  `GAME_TOOLTIP_BACKDROP_STYLE_CLASS_TALENT`  `GAME_TOOLTIP_BACKDROP_STYLE_CORRUPTED_ITEM`  `GAME_TOOLTIP_BACKDROP_STYLE_DEFAULT_DARK`  `GAME_TOOLTIP_BACKDROP_STYLE_RUNEFORGE_LEGENDARY`
- `GAME_TOOLTIP_TEXTUREKIT_BACKDROP_STYLES`  `GARRISON_FOLLOWER_QUALITY_TEXTURE_SUFFIXES`  `GARRISON_SHIPYARD_FOLLOWER_QUALITY_ATLASES`  `GENERAL_CHAT_DOCK`  `GLOW_HUB_QUESTS_ACKNOWLEDGED`  `GLUE_DIALOG_FONT_COLOR`
- `GLYPH_LINK_COLOR`  `GOLD_FONT_COLOR`  `GRAY_FONT_COLOR`  `GREEN_FONT_COLOR`  `GROUP_LANGUAGE_INDEPENDENT_STRINGS`  `GROUP_TAG_LIST`
- `GUILD_ACHIEVEMENT_FUNCTIONS`  `GUILD_CHALLENGE_ORDER`  `GUILD_EVENT_TEXTURES`  `GUILD_OFFICER_PERMISSION_STRINGS`  `GainFlareAnimationMixin`  `Game10Font_o1`
- `Game11Font`  `Game11Font_Shadow`  `Game11Font_o1`  `Game120Font`  `Game12Font`  `Game12Font_o1`
- `Game13Font`  `Game13FontShadow`  `Game13Font_o1`  `Game15Font`  `Game15Font_Shadow`  `Game15Font_o1`
- `Game16Font`  `Game17Font_Shadow`  `Game18Font`  `Game19Font`  `Game20Font`  `Game21Font`
- `Game22Font`  `Game24Font`  `Game27Font`  `Game30Font`  `Game32Font`  `Game32Font_Shadow2`
- `Game36Font`  `Game36Font_Shadow2`  `Game40Font`  `Game40Font_Shadow2`  `Game42Font`  `Game46Font`
- `Game46Font_Shadow2`  `Game48Font`  `Game48FontShadow`  `Game52Font_Shadow2`  `Game58Font_Shadow2`  `Game60Font`
- `Game69Font_Shadow2`  `Game72Font`  `Game72Font_Shadow`  `GameDialogBaseMixin`  `GameDialogCoverFrameMixin`  `GameDialogDefsUtil`
- `GameDialogMixin`  `GameEvent`  `GameFont72Highlight`  `GameFont72HighlightShadow`  `GameFont72Normal`  `GameFont72NormalShadow`
- `GameFontBlack`  `GameFontBlackMedium`  `GameFontBlackSmall`  `GameFontBlackSmall2`  `GameFontBlackTiny`  `GameFontBlackTiny2`
- `GameFontDarkGraySmall`  `GameFontDisable`  `GameFontDisableHuge`  `GameFontDisableLarge`  `GameFontDisableLeft`  `GameFontDisableMed2`
- `GameFontDisableMed3`  `GameFontDisableOutline22`  `GameFontDisableSmall`  `GameFontDisableSmall2`  `GameFontDisableSmallLeft`  `GameFontDisableTiny`
- `GameFontDisableTiny2`  `GameFontGreen`  `GameFontGreenLarge`  `GameFontGreenSmall`  `GameFontHighlight`  `GameFontHighlightCenter`
- `GameFontHighlightExtraSmall`  `GameFontHighlightExtraSmallLeft`  `GameFontHighlightExtraSmallLeftTop`  `GameFontHighlightHuge`  `GameFontHighlightHuge2`  `GameFontHighlightHugeOutline`
- `GameFontHighlightLarge`  `GameFontHighlightLarge2`  `GameFontHighlightLeft`  `GameFontHighlightMed2`  `GameFontHighlightMed2Outline`  `GameFontHighlightMedium`
- `GameFontHighlightOutline`  `GameFontHighlightOutline22`  `GameFontHighlightRight`  `GameFontHighlightShadowHuge2`  `GameFontHighlightShadowOutline22`  `GameFontHighlightSmall`
- `GameFontHighlightSmall2`  `GameFontHighlightSmallLeft`  `GameFontHighlightSmallLeftTop`  `GameFontHighlightSmallOutline`  `GameFontHighlightSmallRight`  `GameFontHighlight_NoShadow`
- `GameFontNormal`  `GameFontNormalHuge`  `GameFontNormalHuge2`  `GameFontNormalHuge2Outline`  `GameFontNormalHuge3`  `GameFontNormalHuge3Outline`
- `GameFontNormalHuge4`  `GameFontNormalHuge4Outline`  `GameFontNormalHugeBlack`  `GameFontNormalHugeOutline`  `GameFontNormalLarge`  `GameFontNormalLarge2`
- `GameFontNormalLargeLeft`  `GameFontNormalLargeLeftTop`  `GameFontNormalLargeOutline`  `GameFontNormalLeft`  `GameFontNormalLeftBottom`  `GameFontNormalLeftGreen`
- `GameFontNormalLeftGrey`  `GameFontNormalLeftLightBlue`  `GameFontNormalLeftLightGreen`  `GameFontNormalLeftLightGrey`  `GameFontNormalLeftOrange`  `GameFontNormalLeftRed`
- `GameFontNormalLeftYellow`  `GameFontNormalMed1`  `GameFontNormalMed2`  `GameFontNormalMed2Outline`  `GameFontNormalMed3`  `GameFontNormalMed3Outline`
- `GameFontNormalOutline`  `GameFontNormalOutline22`  `GameFontNormalShadowHuge2`  `GameFontNormalShadowOutline22`  `GameFontNormalSmall`  `GameFontNormalSmall2`
- `GameFontNormalSmallBattleNetBlueLeft`  `GameFontNormalSmallLeft`  `GameFontNormalSmallOutline`  `GameFontNormalTiny`  `GameFontNormalTiny2`  `GameFontNormalWTF2`
- `GameFontNormalWTF2Outline`  `GameFontNormal_NoShadow`  `GameFontRed`  `GameFontRedLarge`  `GameFontRedSmall`  `GameFontWhite`
- `GameFontWhiteLarge`  `GameFontWhiteSmall`  `GameFontWhiteTiny`  `GameFontWhiteTiny2`  `GameFont_Gigantic`  `GameMenuEscPriority`
- `GameMenuFrame`  `GameMenuFrameMixin`  `GameNoHeaderTooltip`  `GameNoHeaderTooltipStatusBar`  `GameNoHeaderTooltipStatusBarTexture`  `GameNoHeaderTooltipTextLeft1`
- `GameNoHeaderTooltipTextLeft2`  `GameNoHeaderTooltipTextRight1`  `GameNoHeaderTooltipTextRight2`  `GameNoHeaderTooltipTexture1`  `GameNoHeaderTooltipTexture10`  `GameNoHeaderTooltipTexture11`
- `GameNoHeaderTooltipTexture12`  `GameNoHeaderTooltipTexture13`  `GameNoHeaderTooltipTexture14`  `GameNoHeaderTooltipTexture15`  `GameNoHeaderTooltipTexture16`  `GameNoHeaderTooltipTexture17`
- `GameNoHeaderTooltipTexture18`  `GameNoHeaderTooltipTexture19`  `GameNoHeaderTooltipTexture2`  `GameNoHeaderTooltipTexture20`  `GameNoHeaderTooltipTexture21`  `GameNoHeaderTooltipTexture22`
- `GameNoHeaderTooltipTexture23`  `GameNoHeaderTooltipTexture24`  `GameNoHeaderTooltipTexture25`  `GameNoHeaderTooltipTexture26`  `GameNoHeaderTooltipTexture27`  `GameNoHeaderTooltipTexture28`
- `GameNoHeaderTooltipTexture29`  `GameNoHeaderTooltipTexture3`  `GameNoHeaderTooltipTexture30`  `GameNoHeaderTooltipTexture4`  `GameNoHeaderTooltipTexture5`  `GameNoHeaderTooltipTexture6`
- `GameNoHeaderTooltipTexture7`  `GameNoHeaderTooltipTexture8`  `GameNoHeaderTooltipTexture9`  `GameNormalNumberFont`  `GameRulesUtil`  `GameSmallHeaderTooltip`
- `GameSmallHeaderTooltipStatusBar`  `GameSmallHeaderTooltipStatusBarTexture`  `GameSmallHeaderTooltipTextLeft1`  `GameSmallHeaderTooltipTextLeft2`  `GameSmallHeaderTooltipTextRight1`  `GameSmallHeaderTooltipTextRight2`
- `GameSmallHeaderTooltipTexture1`  `GameSmallHeaderTooltipTexture10`  `GameSmallHeaderTooltipTexture11`  `GameSmallHeaderTooltipTexture12`  `GameSmallHeaderTooltipTexture13`  `GameSmallHeaderTooltipTexture14`
- `GameSmallHeaderTooltipTexture15`  `GameSmallHeaderTooltipTexture16`  `GameSmallHeaderTooltipTexture17`  `GameSmallHeaderTooltipTexture18`  `GameSmallHeaderTooltipTexture19`  `GameSmallHeaderTooltipTexture2`
- `GameSmallHeaderTooltipTexture20`  `GameSmallHeaderTooltipTexture21`  `GameSmallHeaderTooltipTexture22`  `GameSmallHeaderTooltipTexture23`  `GameSmallHeaderTooltipTexture24`  `GameSmallHeaderTooltipTexture25`
- `GameSmallHeaderTooltipTexture26`  `GameSmallHeaderTooltipTexture27`  `GameSmallHeaderTooltipTexture28`  `GameSmallHeaderTooltipTexture29`  `GameSmallHeaderTooltipTexture3`  `GameSmallHeaderTooltipTexture30`
- `GameSmallHeaderTooltipTexture4`  `GameSmallHeaderTooltipTexture5`  `GameSmallHeaderTooltipTexture6`  `GameSmallHeaderTooltipTexture7`  `GameSmallHeaderTooltipTexture8`  `GameSmallHeaderTooltipTexture9`
- `GameTimeCalendarEventAlarmTexture`  `GameTimeCalendarInvitesGlow`  `GameTimeCalendarInvitesTexture`  `GameTimeFrame`  `GameTimeFrameMixin`  `GameTooltip`
- `GameTooltipDataMixin`  `GameTooltipDefaultContainer`  `GameTooltipGarrisonFollowerTooltip`  `GameTooltipHeader`  `GameTooltipHeaderText`  `GameTooltipMoneyFormat`
- `GameTooltipStatusBar`  `GameTooltipStatusBarTexture`  `GameTooltipText`  `GameTooltipTextLeft1`  `GameTooltipTextLeft2`  `GameTooltipTextRight1`
- `GameTooltipTextRight2`  `GameTooltipTextSmall`  `GameTooltipTexture1`  `GameTooltipTexture10`  `GameTooltipTexture11`  `GameTooltipTexture12`
- `GameTooltipTexture13`  `GameTooltipTexture14`  `GameTooltipTexture15`  `GameTooltipTexture16`  `GameTooltipTexture17`  `GameTooltipTexture18`
- `GameTooltipTexture19`  `GameTooltipTexture2`  `GameTooltipTexture20`  `GameTooltipTexture21`  `GameTooltipTexture22`  `GameTooltipTexture23`
- `GameTooltipTexture24`  `GameTooltipTexture25`  `GameTooltipTexture26`  `GameTooltipTexture27`  `GameTooltipTexture28`  `GameTooltipTexture29`
- `GameTooltipTexture3`  `GameTooltipTexture30`  `GameTooltipTexture4`  `GameTooltipTexture5`  `GameTooltipTexture6`  `GameTooltipTexture7`
- `GameTooltipTexture8`  `GameTooltipTexture9`  `GameTooltipTooltip`  `GameTooltipTooltipStatusBar`  `GameTooltipTooltipStatusBarTexture`  `GameTooltipTooltipTextLeft1`
- `GameTooltipTooltipTextLeft2`  `GameTooltipTooltipTextRight1`  `GameTooltipTooltipTextRight2`  `GameTooltipTooltipTexture1`  `GameTooltipTooltipTexture10`  `GameTooltipTooltipTexture11`
- `GameTooltipTooltipTexture12`  `GameTooltipTooltipTexture13`  `GameTooltipTooltipTexture14`  `GameTooltipTooltipTexture15`  `GameTooltipTooltipTexture16`  `GameTooltipTooltipTexture17`
- `GameTooltipTooltipTexture18`  `GameTooltipTooltipTexture19`  `GameTooltipTooltipTexture2`  `GameTooltipTooltipTexture20`  `GameTooltipTooltipTexture21`  `GameTooltipTooltipTexture22`
- `GameTooltipTooltipTexture23`  `GameTooltipTooltipTexture24`  `GameTooltipTooltipTexture25`  `GameTooltipTooltipTexture26`  `GameTooltipTooltipTexture27`  `GameTooltipTooltipTexture28`
- `GameTooltipTooltipTexture29`  `GameTooltipTooltipTexture3`  `GameTooltipTooltipTexture30`  `GameTooltipTooltipTexture4`  `GameTooltipTooltipTexture5`  `GameTooltipTooltipTexture6`
- `GameTooltipTooltipTexture7`  `GameTooltipTooltipTexture8`  `GameTooltipTooltipTexture9`  `GameTooltipUnitHealthBarMixin`  `GameTooltipUnitHealthBarSecureMixin`  `GameTutorials`
- `GamepadActionBarBindingUtil`  `GamepadActionBarButtonFlyoutMixin`  `GamepadActionBarButtonMixin`  `GamepadActionBarEditFrame`  `GamepadActionBarEditFrameActionTooltip`  `GamepadActionBarEditFrameActionTooltipStatusBar`
- `GamepadActionBarEditFrameActionTooltipStatusBarTexture`  `GamepadActionBarEditFrameActionTooltipTextLeft1`  `GamepadActionBarEditFrameActionTooltipTextLeft2`  `GamepadActionBarEditFrameActionTooltipTextRight1`  `GamepadActionBarEditFrameActionTooltipTextRight2`  `GamepadActionBarEditFrameActionTooltipTexture1`
- `GamepadActionBarEditFrameActionTooltipTexture10`  `GamepadActionBarEditFrameActionTooltipTexture11`  `GamepadActionBarEditFrameActionTooltipTexture12`  `GamepadActionBarEditFrameActionTooltipTexture13`  `GamepadActionBarEditFrameActionTooltipTexture14`  `GamepadActionBarEditFrameActionTooltipTexture15`
- `GamepadActionBarEditFrameActionTooltipTexture16`  `GamepadActionBarEditFrameActionTooltipTexture17`  `GamepadActionBarEditFrameActionTooltipTexture18`  `GamepadActionBarEditFrameActionTooltipTexture19`  `GamepadActionBarEditFrameActionTooltipTexture2`  `GamepadActionBarEditFrameActionTooltipTexture20`
- `GamepadActionBarEditFrameActionTooltipTexture21`  `GamepadActionBarEditFrameActionTooltipTexture22`  `GamepadActionBarEditFrameActionTooltipTexture23`  `GamepadActionBarEditFrameActionTooltipTexture24`  `GamepadActionBarEditFrameActionTooltipTexture25`  `GamepadActionBarEditFrameActionTooltipTexture26`
- `GamepadActionBarEditFrameActionTooltipTexture27`  `GamepadActionBarEditFrameActionTooltipTexture28`  `GamepadActionBarEditFrameActionTooltipTexture29`  `GamepadActionBarEditFrameActionTooltipTexture3`  `GamepadActionBarEditFrameActionTooltipTexture30`  `GamepadActionBarEditFrameActionTooltipTexture4`
- `GamepadActionBarEditFrameActionTooltipTexture5`  `GamepadActionBarEditFrameActionTooltipTexture6`  `GamepadActionBarEditFrameActionTooltipTexture7`  `GamepadActionBarEditFrameActionTooltipTexture8`  `GamepadActionBarEditFrameActionTooltipTexture9`  `GamepadActionBarEditFrameEnterEditMode`
- `GamepadActionBarEditFrameInfoFrameTitleBoxMixin`  `GamepadActionBarEditFrameMixin`  `GamepadActionBarEditFramePageUnit`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchor`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBar`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton1`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton1Border`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton1ButtonIcon`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton1Cooldown`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton1Count`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton1Flash`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton1HotKey`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton1Icon`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton1Name`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton1NormalTexture`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton2`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton2Border`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton2ButtonIcon`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton2Cooldown`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton2Count`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton2Flash`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton2HotKey`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton2Icon`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton2Name`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton2NormalTexture`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton3`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton3Border`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton3ButtonIcon`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton3Cooldown`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton3Count`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton3Flash`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton3HotKey`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton3Icon`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton3Name`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton3NormalTexture`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton4`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton4Border`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton4ButtonIcon`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton4Cooldown`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton4Count`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton4Flash`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton4HotKey`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton4Icon`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton4Name`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton4NormalTexture`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton5`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton5Border`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton5ButtonIcon`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton5Cooldown`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton5Count`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton5Flash`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton5HotKey`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton5Icon`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton5Name`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton5NormalTexture`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton6`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton6Border`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton6ButtonIcon`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton6Cooldown`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton6Count`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton6Flash`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton6HotKey`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton6Icon`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton6Name`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton6NormalTexture`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton7`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton7Border`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton7ButtonIcon`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton7Cooldown`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton7Count`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton7Flash`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton7HotKey`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton7Icon`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton7Name`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton7NormalTexture`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton8`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton8Border`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton8ButtonIcon`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton8Cooldown`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton8Count`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton8Flash`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton8HotKey`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton8Icon`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton8Name`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarActionButton8NormalTexture`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarBackgroundFocus`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackground`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundAnimEditBgLeft`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundAnimEditBgRight`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundAnimEditDustLeft`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundAnimEditDustRight`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundEditBackgroundFocus`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundFocusParticles1`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundFocusParticles2`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundFocusParticles3`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusParticlesSingle`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusParticlesSingleFocusParticles1`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusParticlesSingleFocusParticles2`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusParticlesSingleFocusParticles3`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusParticlesSingleFocusStartAnim`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarFocusEndAnim`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarFocusStartAnim`
- `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarIdentifierIcon`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarLeftButtonFrame`  `GamepadActionBarEditFramePageUnitBottomCenteredAnchorBottomBarRightButtonFrame`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchor`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBar`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton1`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton1Border`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton1ButtonIcon`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton1Cooldown`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton1Count`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton1Flash`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton1HotKey`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton1Icon`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton1Name`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton1NormalTexture`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton2`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton2Border`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton2ButtonIcon`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton2Cooldown`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton2Count`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton2Flash`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton2HotKey`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton2Icon`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton2Name`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton2NormalTexture`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton3`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton3Border`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton3ButtonIcon`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton3Cooldown`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton3Count`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton3Flash`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton3HotKey`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton3Icon`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton3Name`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton3NormalTexture`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton4`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton4Border`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton4ButtonIcon`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton4Cooldown`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton4Count`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton4Flash`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton4HotKey`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton4Icon`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton4Name`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton4NormalTexture`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton5`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton5Border`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton5ButtonIcon`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton5Cooldown`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton5Count`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton5Flash`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton5HotKey`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton5Icon`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton5Name`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton5NormalTexture`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton6`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton6Border`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton6ButtonIcon`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton6Cooldown`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton6Count`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton6Flash`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton6HotKey`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton6Icon`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton6Name`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton6NormalTexture`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton7`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton7Border`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton7ButtonIcon`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton7Cooldown`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton7Count`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton7Flash`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton7HotKey`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton7Icon`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton7Name`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton7NormalTexture`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton8`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton8Border`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton8ButtonIcon`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton8Cooldown`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton8Count`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton8Flash`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton8HotKey`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton8Icon`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton8Name`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarActionButton8NormalTexture`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarBackgroundFocus`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackground`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundAnimEditBgLeft`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundAnimEditBgRight`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundAnimEditDustLeft`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundAnimEditDustRight`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundEditBackgroundFocus`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundFocusParticles1`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundFocusParticles2`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundFocusParticles3`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusParticlesSingle`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusParticlesSingleFocusParticles1`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusParticlesSingleFocusParticles2`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusParticlesSingleFocusParticles3`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusParticlesSingleFocusStartAnim`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarFocusEndAnim`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarFocusStartAnim`
- `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarIdentifierIcon`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarLeftButtonFrame`  `GamepadActionBarEditFramePageUnitLeftCenteredAnchorLeftBarRightButtonFrame`  `GamepadActionBarEditFramePageUnitPageTracker`  `GamepadActionBarEditFramePageUnitRightCenteredAnchor`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBar`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton1`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton1Border`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton1ButtonIcon`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton1Cooldown`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton1Count`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton1Flash`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton1HotKey`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton1Icon`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton1Name`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton1NormalTexture`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton2`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton2Border`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton2ButtonIcon`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton2Cooldown`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton2Count`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton2Flash`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton2HotKey`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton2Icon`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton2Name`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton2NormalTexture`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton3`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton3Border`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton3ButtonIcon`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton3Cooldown`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton3Count`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton3Flash`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton3HotKey`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton3Icon`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton3Name`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton3NormalTexture`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton4`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton4Border`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton4ButtonIcon`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton4Cooldown`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton4Count`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton4Flash`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton4HotKey`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton4Icon`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton4Name`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton4NormalTexture`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton5`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton5Border`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton5ButtonIcon`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton5Cooldown`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton5Count`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton5Flash`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton5HotKey`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton5Icon`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton5Name`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton5NormalTexture`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton6`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton6Border`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton6ButtonIcon`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton6Cooldown`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton6Count`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton6Flash`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton6HotKey`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton6Icon`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton6Name`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton6NormalTexture`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton7`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton7Border`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton7ButtonIcon`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton7Cooldown`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton7Count`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton7Flash`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton7HotKey`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton7Icon`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton7Name`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton7NormalTexture`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton8`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton8Border`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton8ButtonIcon`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton8Cooldown`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton8Count`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton8Flash`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton8HotKey`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton8Icon`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton8Name`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarActionButton8NormalTexture`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarBackgroundFocus`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackground`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundAnimEditBgLeft`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundAnimEditBgRight`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundAnimEditDustLeft`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundAnimEditDustRight`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundEditBackgroundFocus`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundFocusParticles1`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundFocusParticles2`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundFocusParticles3`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarEditModeFocusParticlesSingle`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarEditModeFocusParticlesSingleFocusParticles1`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarEditModeFocusParticlesSingleFocusParticles2`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarEditModeFocusParticlesSingleFocusParticles3`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarEditModeFocusParticlesSingleFocusStartAnim`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarFocusEndAnim`
- `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarFocusStartAnim`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarIdentifierIcon`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarLeftButtonFrame`  `GamepadActionBarEditFramePageUnitRightCenteredAnchorRightBarRightButtonFrame`  `GamepadActionBarEditFramePageUnitTopCenteredAnchor`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBar`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton1`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton1Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton1ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton1Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton1Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton1Flash`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton1HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton1Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton1Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton1NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton2`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton2Border`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton2ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton2Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton2Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton2Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton2HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton2Icon`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton2Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton2NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton3`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton3Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton3ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton3Cooldown`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton3Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton3Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton3HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton3Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton3Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton3NormalTexture`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton4`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton4Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton4ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton4Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton4Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton4Flash`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton4HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton4Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton4Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton4NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton5`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton5Border`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton5ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton5Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton5Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton5Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton5HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton5Icon`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton5Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton5NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton6`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton6Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton6ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton6Cooldown`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton6Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton6Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton6HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton6Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton6Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton6NormalTexture`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton7`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton7Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton7ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton7Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton7Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton7Flash`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton7HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton7Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton7Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton7NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton8`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton8Border`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton8ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton8Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton8Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton8Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton8HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton8Icon`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton8Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarActionButton8NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarBackgroundFocus`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackground`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundAnimEditBgLeft`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundAnimEditBgRight`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundAnimEditDustLeft`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundAnimEditDustRight`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundEditBackgroundFocus`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundFocusParticles1`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundFocusParticles2`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundFocusParticles3`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarEditModeFocusParticlesSingle`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarEditModeFocusParticlesSingleFocusParticles1`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarEditModeFocusParticlesSingleFocusParticles2`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarEditModeFocusParticlesSingleFocusParticles3`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarEditModeFocusParticlesSingleFocusStartAnim`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarIdentifierIcon`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarLeftButtonFrame`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorPossessBarRightButtonFrame`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBar`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton1`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton1Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton1ButtonIcon`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton1Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton1Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton1Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton1HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton1Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton1Name`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton1NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton2`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton2Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton2ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton2Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton2Count`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton2Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton2HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton2Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton2Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton2NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton3`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton3Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton3ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton3Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton3Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton3Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton3HotKey`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton3Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton3Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton3NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton4`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton4Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton4ButtonIcon`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton4Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton4Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton4Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton4HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton4Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton4Name`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton4NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton5`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton5Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton5ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton5Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton5Count`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton5Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton5HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton5Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton5Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton5NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton6`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton6Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton6ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton6Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton6Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton6Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton6HotKey`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton6Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton6Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton6NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton7`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton7Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton7ButtonIcon`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton7Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton7Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton7Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton7HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton7Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton7Name`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton7NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton8`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton8Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton8ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton8Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton8Count`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton8Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton8HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton8Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton8Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarActionButton8NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarBackgroundFocus`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackground`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundAnimEditBgLeft`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundAnimEditBgRight`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundAnimEditDustLeft`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundAnimEditDustRight`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundEditBackgroundFocus`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundFocusParticles1`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundFocusParticles2`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundFocusParticles3`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarEditModeFocusParticlesSingle`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarEditModeFocusParticlesSingleFocusParticles1`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarEditModeFocusParticlesSingleFocusParticles2`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarEditModeFocusParticlesSingleFocusParticles3`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarEditModeFocusParticlesSingleFocusStartAnim`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarIdentifierIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarLeftButtonFrame`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorStanceBarRightButtonFrame`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBar`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton1`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton1Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton1ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton1Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton1Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton1Flash`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton1HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton1Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton1Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton1NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton2`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton2Border`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton2ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton2Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton2Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton2Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton2HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton2Icon`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton2Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton2NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton3`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton3Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton3ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton3Cooldown`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton3Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton3Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton3HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton3Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton3Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton3NormalTexture`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton4`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton4Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton4ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton4Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton4Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton4Flash`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton4HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton4Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton4Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton4NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton5`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton5Border`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton5ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton5Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton5Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton5Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton5HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton5Icon`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton5Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton5NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton6`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton6Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton6ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton6Cooldown`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton6Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton6Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton6HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton6Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton6Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton6NormalTexture`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton7`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton7Border`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton7ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton7Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton7Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton7Flash`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton7HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton7Icon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton7Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton7NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton8`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton8Border`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton8ButtonIcon`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton8Cooldown`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton8Count`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton8Flash`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton8HotKey`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton8Icon`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton8Name`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarActionButton8NormalTexture`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarBackgroundFocus`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackground`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundAnimEditBgLeft`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundAnimEditBgRight`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundAnimEditDustLeft`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundAnimEditDustRight`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundEditBackgroundFocus`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundFocusParticles1`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundFocusParticles2`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundFocusParticles3`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarEditModeFocusParticlesSingle`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarEditModeFocusParticlesSingleFocusParticles1`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarEditModeFocusParticlesSingleFocusParticles2`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarEditModeFocusParticlesSingleFocusParticles3`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarEditModeFocusParticlesSingleFocusStartAnim`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarIdentifierIcon`
- `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarLeftButtonFrame`  `GamepadActionBarEditFramePageUnitTopCenteredAnchorTopBarRightButtonFrame`  `GamepadActionBarMixin`  `GamepadActionBarPageTrackerSlotImageMixin`  `GamepadActionBarPageTrackerSlotMixin`  `GamepadActionBarPageTrackerSlotTextMixin`
- `GamepadActionBarPageUnitMixin`  `GamepadActionBarPetButtonMixin`  `GamepadActionBarStandardButtonMixin`  `GamepadActionBarStyleUtil`  `GamepadBackpackButton`  `GamepadBackpackButtonCount`
- `GamepadBackpackButtonIconTexture`  `GamepadBackpackButtonMixin`  `GamepadBackpackButtonNormalTexture`  `GamepadBackpackButtonSearchOverlay`  `GamepadBackpackButtonStock`  `GamepadBagBar`
- `GamepadBagBarCount`  `GamepadBagBarIconTexture`  `GamepadBagBarMixin`  `GamepadBagBarNormalTexture`  `GamepadBagBarSearchOverlay`  `GamepadBagBarStock`
- `GamepadBagSlotButtonMixin`  `GamepadBagSlotMixin`  `GamepadBaseDialogMixin`  `GamepadButtonIconWithTextMixin`  `GamepadCharacterReagentBagMixin`  `GamepadClassActionButtonMixin`
- `GamepadFlyoutMixin`  `GamepadFlyoutPopupButtonMixin`  `GamepadFrameControlsManagerMixin`  `GamepadFriendlyTargetingActionBarMixin`  `GamepadGroupLootRollFrame`  `GamepadGroupLootRollFrameBg`
- `GamepadGroupLootRollFrameMixin`  `GamepadGroupLootRollFrameTitleText`  `GamepadGroupTargetingFrame`  `GamepadHostileTargetingActionBarMixin`  `GamepadHudInfoMixin`  `GamepadHudMode`
- `GamepadHudModeMixin`  `GamepadIconIntroTracker`  `GamepadIconIntroTrackerMixin`  `GamepadInputSequenceMixin`  `GamepadItemPickupCursor`  `GamepadItemPickupCursorMixin`
- `GamepadItemTextNextPageButton`  `GamepadItemTextPrevPageButton`  `GamepadKeyRingMixin`  `GamepadMainActionBarFrame`  `GamepadMainActionBarFrameMixin`  `GamepadMainActionBarFramePageUnit`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchor`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBar`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton1`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton1Border`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton1ButtonIcon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton1Cooldown`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton1Count`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton1Flash`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton1HotKey`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton1Icon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton1Name`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton1NormalTexture`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton2`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton2Border`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton2ButtonIcon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton2Cooldown`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton2Count`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton2Flash`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton2HotKey`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton2Icon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton2Name`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton2NormalTexture`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton3`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton3Border`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton3ButtonIcon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton3Cooldown`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton3Count`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton3Flash`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton3HotKey`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton3Icon`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton3Name`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton3NormalTexture`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton4`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton4Border`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton4ButtonIcon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton4Cooldown`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton4Count`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton4Flash`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton4HotKey`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton4Icon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton4Name`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton4NormalTexture`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton5`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton5Border`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton5ButtonIcon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton5Cooldown`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton5Count`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton5Flash`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton5HotKey`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton5Icon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton5Name`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton5NormalTexture`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton6`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton6Border`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton6ButtonIcon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton6Cooldown`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton6Count`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton6Flash`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton6HotKey`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton6Icon`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton6Name`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton6NormalTexture`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton7`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton7Border`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton7ButtonIcon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton7Cooldown`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton7Count`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton7Flash`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton7HotKey`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton7Icon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton7Name`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton7NormalTexture`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton8`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton8Border`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton8ButtonIcon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton8Cooldown`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton8Count`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton8Flash`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton8HotKey`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton8Icon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton8Name`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarActionButton8NormalTexture`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarBackgroundFocus`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackground`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundAnimEditBgLeft`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundAnimEditBgRight`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundAnimEditDustLeft`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundAnimEditDustRight`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundEditBackgroundFocus`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundFocusParticles1`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundFocusParticles2`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusBackgroundFocusParticles3`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusParticlesSingle`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusParticlesSingleFocusParticles1`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusParticlesSingleFocusParticles2`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusParticlesSingleFocusParticles3`
- `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarEditModeFocusParticlesSingleFocusStartAnim`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarFocusEndAnim`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarFocusStartAnim`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarIdentifierIcon`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarLeftButtonFrame`  `GamepadMainActionBarFramePageUnitBottomCenteredAnchorBottomBarRightButtonFrame`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBar`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton1`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton1Border`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton1ButtonIcon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton1Cooldown`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton1Count`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton1Flash`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton1HotKey`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton1Icon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton1Name`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton1NormalTexture`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton2`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton2Border`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton2ButtonIcon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton2Cooldown`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton2Count`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton2Flash`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton2HotKey`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton2Icon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton2Name`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton2NormalTexture`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton3`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton3Border`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton3ButtonIcon`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton3Cooldown`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton3Count`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton3Flash`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton3HotKey`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton3Icon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton3Name`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton3NormalTexture`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton4`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton4Border`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton4ButtonIcon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton4Cooldown`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton4Count`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton4Flash`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton4HotKey`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton4Icon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton4Name`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton4NormalTexture`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton5`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton5Border`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton5ButtonIcon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton5Cooldown`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton5Count`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton5Flash`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton5HotKey`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton5Icon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton5Name`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton5NormalTexture`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton6`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton6Border`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton6ButtonIcon`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton6Cooldown`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton6Count`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton6Flash`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton6HotKey`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton6Icon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton6Name`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton6NormalTexture`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton7`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton7Border`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton7ButtonIcon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton7Cooldown`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton7Count`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton7Flash`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton7HotKey`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton7Icon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton7Name`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton7NormalTexture`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton8`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton8Border`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton8ButtonIcon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton8Cooldown`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton8Count`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton8Flash`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton8HotKey`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton8Icon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton8Name`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarActionButton8NormalTexture`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarBackgroundFocus`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarEditModeFocusBackground`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarEditModeFocusBackgroundAnimEditBgLeft`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarEditModeFocusBackgroundAnimEditBgRight`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarEditModeFocusBackgroundAnimEditDustLeft`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarEditModeFocusBackgroundAnimEditDustRight`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarEditModeFocusBackgroundEditBackgroundFocus`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarEditModeFocusBackgroundFocusParticles1`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarEditModeFocusBackgroundFocusParticles2`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarEditModeFocusBackgroundFocusParticles3`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarEditModeFocusParticlesSingle`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarEditModeFocusParticlesSingleFocusParticles1`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarEditModeFocusParticlesSingleFocusParticles2`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarEditModeFocusParticlesSingleFocusParticles3`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarEditModeFocusParticlesSingleFocusStartAnim`
- `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarIdentifierIcon`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarLeftButtonFrame`  `GamepadMainActionBarFramePageUnitFriendlyTargetingActionBarRightButtonFrame`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBar`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton1`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton1Border`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton1ButtonIcon`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton1Cooldown`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton1Count`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton1Flash`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton1HotKey`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton1Icon`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton1Name`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton1NormalTexture`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton2`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton2Border`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton2ButtonIcon`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton2Cooldown`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton2Count`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton2Flash`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton2HotKey`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton2Icon`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton2Name`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton2NormalTexture`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton3`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton3Border`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton3ButtonIcon`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton3Cooldown`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton3Count`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton3Flash`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton3HotKey`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton3Icon`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton3Name`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton3NormalTexture`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton4`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton4Border`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton4ButtonIcon`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton4Cooldown`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton4Count`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton4Flash`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton4HotKey`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton4Icon`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton4Name`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton4NormalTexture`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton5`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton5Border`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton5ButtonIcon`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton5Cooldown`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton5Count`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton5Flash`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton5HotKey`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton5Icon`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton5Name`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton5NormalTexture`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton6`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton6Border`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton6ButtonIcon`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton6Cooldown`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton6Count`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton6Flash`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton6HotKey`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton6Icon`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton6Name`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton6NormalTexture`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton7`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton7Border`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton7ButtonIcon`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton7Cooldown`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton7Count`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton7Flash`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton7HotKey`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton7Icon`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton7Name`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton7NormalTexture`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton8`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton8Border`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton8ButtonIcon`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton8Cooldown`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton8Count`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton8Flash`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton8HotKey`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton8Icon`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton8Name`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarActionButton8NormalTexture`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarBackgroundFocus`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarEditModeFocusBackground`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarEditModeFocusBackgroundAnimEditBgLeft`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarEditModeFocusBackgroundAnimEditBgRight`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarEditModeFocusBackgroundAnimEditDustLeft`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarEditModeFocusBackgroundAnimEditDustRight`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarEditModeFocusBackgroundEditBackgroundFocus`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarEditModeFocusBackgroundFocusParticles1`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarEditModeFocusBackgroundFocusParticles2`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarEditModeFocusBackgroundFocusParticles3`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarEditModeFocusParticlesSingle`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarEditModeFocusParticlesSingleFocusParticles1`
- `GamepadMainActionBarFramePageUnitHostileTargetingActionBarEditModeFocusParticlesSingleFocusParticles2`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarEditModeFocusParticlesSingleFocusParticles3`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarEditModeFocusParticlesSingleFocusStartAnim`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarIdentifierIcon`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarLeftButtonFrame`  `GamepadMainActionBarFramePageUnitHostileTargetingActionBarRightButtonFrame`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchor`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBar`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton1`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton1Border`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton1ButtonIcon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton1Cooldown`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton1Count`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton1Flash`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton1HotKey`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton1Icon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton1Name`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton1NormalTexture`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton2`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton2Border`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton2ButtonIcon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton2Cooldown`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton2Count`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton2Flash`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton2HotKey`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton2Icon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton2Name`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton2NormalTexture`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton3`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton3Border`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton3ButtonIcon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton3Cooldown`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton3Count`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton3Flash`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton3HotKey`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton3Icon`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton3Name`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton3NormalTexture`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton4`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton4Border`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton4ButtonIcon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton4Cooldown`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton4Count`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton4Flash`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton4HotKey`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton4Icon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton4Name`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton4NormalTexture`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton5`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton5Border`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton5ButtonIcon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton5Cooldown`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton5Count`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton5Flash`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton5HotKey`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton5Icon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton5Name`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton5NormalTexture`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton6`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton6Border`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton6ButtonIcon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton6Cooldown`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton6Count`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton6Flash`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton6HotKey`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton6Icon`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton6Name`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton6NormalTexture`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton7`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton7Border`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton7ButtonIcon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton7Cooldown`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton7Count`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton7Flash`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton7HotKey`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton7Icon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton7Name`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton7NormalTexture`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton8`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton8Border`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton8ButtonIcon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton8Cooldown`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton8Count`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton8Flash`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton8HotKey`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton8Icon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton8Name`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarActionButton8NormalTexture`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarBackgroundFocus`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackground`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundAnimEditBgLeft`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundAnimEditBgRight`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundAnimEditDustLeft`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundAnimEditDustRight`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundEditBackgroundFocus`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundFocusParticles1`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundFocusParticles2`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusBackgroundFocusParticles3`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusParticlesSingle`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusParticlesSingleFocusParticles1`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusParticlesSingleFocusParticles2`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusParticlesSingleFocusParticles3`
- `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarEditModeFocusParticlesSingleFocusStartAnim`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarFocusEndAnim`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarFocusStartAnim`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarIdentifierIcon`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarLeftButtonFrame`  `GamepadMainActionBarFramePageUnitLeftCenteredAnchorLeftBarRightButtonFrame`
- `GamepadMainActionBarFramePageUnitLeftClassAction`  `GamepadMainActionBarFramePageUnitLeftClassActionBorder`  `GamepadMainActionBarFramePageUnitLeftClassActionCooldown`  `GamepadMainActionBarFramePageUnitLeftClassActionCount`  `GamepadMainActionBarFramePageUnitLeftClassActionFlash`  `GamepadMainActionBarFramePageUnitLeftClassActionHotKey`
- `GamepadMainActionBarFramePageUnitLeftClassActionIcon`  `GamepadMainActionBarFramePageUnitLeftClassActionName`  `GamepadMainActionBarFramePageUnitLeftClassActionNormalTexture`  `GamepadMainActionBarFramePageUnitPageTracker`  `GamepadMainActionBarFramePageUnitRightCenteredAnchor`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBar`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton1`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton1Border`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton1ButtonIcon`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton1Cooldown`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton1Count`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton1Flash`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton1HotKey`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton1Icon`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton1Name`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton1NormalTexture`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton2`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton2Border`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton2ButtonIcon`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton2Cooldown`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton2Count`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton2Flash`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton2HotKey`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton2Icon`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton2Name`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton2NormalTexture`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton3`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton3Border`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton3ButtonIcon`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton3Cooldown`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton3Count`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton3Flash`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton3HotKey`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton3Icon`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton3Name`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton3NormalTexture`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton4`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton4Border`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton4ButtonIcon`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton4Cooldown`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton4Count`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton4Flash`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton4HotKey`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton4Icon`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton4Name`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton4NormalTexture`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton5`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton5Border`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton5ButtonIcon`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton5Cooldown`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton5Count`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton5Flash`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton5HotKey`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton5Icon`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton5Name`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton5NormalTexture`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton6`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton6Border`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton6ButtonIcon`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton6Cooldown`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton6Count`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton6Flash`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton6HotKey`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton6Icon`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton6Name`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton6NormalTexture`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton7`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton7Border`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton7ButtonIcon`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton7Cooldown`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton7Count`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton7Flash`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton7HotKey`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton7Icon`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton7Name`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton7NormalTexture`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton8`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton8Border`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton8ButtonIcon`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton8Cooldown`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton8Count`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton8Flash`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton8HotKey`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton8Icon`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton8Name`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarActionButton8NormalTexture`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarBackgroundFocus`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackground`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundAnimEditBgLeft`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundAnimEditBgRight`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundAnimEditDustLeft`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundAnimEditDustRight`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundEditBackgroundFocus`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundFocusParticles1`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundFocusParticles2`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarEditModeFocusBackgroundFocusParticles3`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarEditModeFocusParticlesSingle`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarEditModeFocusParticlesSingleFocusParticles1`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarEditModeFocusParticlesSingleFocusParticles2`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarEditModeFocusParticlesSingleFocusParticles3`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarEditModeFocusParticlesSingleFocusStartAnim`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarFocusEndAnim`
- `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarFocusStartAnim`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarIdentifierIcon`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarLeftButtonFrame`  `GamepadMainActionBarFramePageUnitRightCenteredAnchorRightBarRightButtonFrame`  `GamepadMainActionBarFramePageUnitRightClassAction`  `GamepadMainActionBarFramePageUnitRightClassActionBorder`
- `GamepadMainActionBarFramePageUnitRightClassActionCooldown`  `GamepadMainActionBarFramePageUnitRightClassActionCount`  `GamepadMainActionBarFramePageUnitRightClassActionFlash`  `GamepadMainActionBarFramePageUnitRightClassActionHotKey`  `GamepadMainActionBarFramePageUnitRightClassActionIcon`  `GamepadMainActionBarFramePageUnitRightClassActionName`
- `GamepadMainActionBarFramePageUnitRightClassActionNormalTexture`  `GamepadMainActionBarFramePageUnitShortcutsActionBar`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton1`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton1Border`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton1ButtonIcon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton1Cooldown`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton1Count`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton1Flash`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton1HotKey`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton1Icon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton1Name`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton1NormalTexture`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton2`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton2Border`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton2ButtonIcon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton2Cooldown`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton2Count`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton2Flash`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton2HotKey`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton2Icon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton2Name`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton2NormalTexture`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton3`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton3Border`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton3ButtonIcon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton3Cooldown`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton3Count`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton3Flash`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton3HotKey`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton3Icon`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton3Name`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton3NormalTexture`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton4`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton4Border`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton4ButtonIcon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton4Cooldown`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton4Count`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton4Flash`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton4HotKey`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton4Icon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton4Name`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton4NormalTexture`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton5`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton5Border`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton5ButtonIcon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton5Cooldown`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton5Count`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton5Flash`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton5HotKey`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton5Icon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton5Name`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton5NormalTexture`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton6`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton6Border`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton6ButtonIcon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton6Cooldown`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton6Count`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton6Flash`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton6HotKey`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton6Icon`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton6Name`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton6NormalTexture`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton7`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton7Border`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton7ButtonIcon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton7Cooldown`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton7Count`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton7Flash`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton7HotKey`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton7Icon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton7Name`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton7NormalTexture`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton8`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton8Border`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton8ButtonIcon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton8Cooldown`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton8Count`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton8Flash`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton8HotKey`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton8Icon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton8Name`  `GamepadMainActionBarFramePageUnitShortcutsActionBarActionButton8NormalTexture`  `GamepadMainActionBarFramePageUnitShortcutsActionBarBackgroundFocus`  `GamepadMainActionBarFramePageUnitShortcutsActionBarEditModeFocusBackground`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarEditModeFocusBackgroundAnimEditBgLeft`  `GamepadMainActionBarFramePageUnitShortcutsActionBarEditModeFocusBackgroundAnimEditBgRight`  `GamepadMainActionBarFramePageUnitShortcutsActionBarEditModeFocusBackgroundAnimEditDustLeft`  `GamepadMainActionBarFramePageUnitShortcutsActionBarEditModeFocusBackgroundAnimEditDustRight`  `GamepadMainActionBarFramePageUnitShortcutsActionBarEditModeFocusBackgroundEditBackgroundFocus`  `GamepadMainActionBarFramePageUnitShortcutsActionBarEditModeFocusBackgroundFocusParticles1`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarEditModeFocusBackgroundFocusParticles2`  `GamepadMainActionBarFramePageUnitShortcutsActionBarEditModeFocusBackgroundFocusParticles3`  `GamepadMainActionBarFramePageUnitShortcutsActionBarEditModeFocusParticlesSingle`  `GamepadMainActionBarFramePageUnitShortcutsActionBarEditModeFocusParticlesSingleFocusParticles1`  `GamepadMainActionBarFramePageUnitShortcutsActionBarEditModeFocusParticlesSingleFocusParticles2`  `GamepadMainActionBarFramePageUnitShortcutsActionBarEditModeFocusParticlesSingleFocusParticles3`
- `GamepadMainActionBarFramePageUnitShortcutsActionBarEditModeFocusParticlesSingleFocusStartAnim`  `GamepadMainActionBarFramePageUnitShortcutsActionBarIdentifierIcon`  `GamepadMainActionBarFramePageUnitShortcutsActionBarLeftButtonFrame`  `GamepadMainActionBarFramePageUnitShortcutsActionBarRightButtonFrame`  `GamepadMainActionBarFramePageUnitTopCenteredAnchor`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBar`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton1`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton1Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton1ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton1Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton1Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton1Flash`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton1HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton1Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton1Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton1NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton2`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton2Border`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton2ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton2Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton2Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton2Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton2HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton2Icon`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton2Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton2NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton3`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton3Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton3ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton3Cooldown`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton3Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton3Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton3HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton3Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton3Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton3NormalTexture`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton4`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton4Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton4ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton4Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton4Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton4Flash`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton4HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton4Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton4Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton4NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton5`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton5Border`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton5ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton5Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton5Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton5Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton5HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton5Icon`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton5Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton5NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton6`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton6Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton6ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton6Cooldown`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton6Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton6Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton6HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton6Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton6Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton6NormalTexture`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton7`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton7Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton7ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton7Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton7Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton7Flash`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton7HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton7Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton7Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton7NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton8`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton8Border`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton8ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton8Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton8Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton8Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton8HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton8Icon`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton8Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarActionButton8NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarBackgroundFocus`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackground`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundAnimEditBgLeft`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundAnimEditBgRight`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundAnimEditDustLeft`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundAnimEditDustRight`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundEditBackgroundFocus`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundFocusParticles1`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundFocusParticles2`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarEditModeFocusBackgroundFocusParticles3`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarEditModeFocusParticlesSingle`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarEditModeFocusParticlesSingleFocusParticles1`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarEditModeFocusParticlesSingleFocusParticles2`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarEditModeFocusParticlesSingleFocusParticles3`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarEditModeFocusParticlesSingleFocusStartAnim`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarIdentifierIcon`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarLeftButtonFrame`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorPossessBarRightButtonFrame`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBar`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton1`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton1Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton1ButtonIcon`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton1Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton1Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton1Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton1HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton1Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton1Name`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton1NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton2`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton2Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton2ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton2Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton2Count`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton2Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton2HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton2Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton2Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton2NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton3`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton3Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton3ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton3Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton3Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton3Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton3HotKey`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton3Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton3Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton3NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton4`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton4Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton4ButtonIcon`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton4Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton4Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton4Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton4HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton4Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton4Name`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton4NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton5`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton5Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton5ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton5Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton5Count`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton5Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton5HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton5Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton5Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton5NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton6`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton6Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton6ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton6Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton6Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton6Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton6HotKey`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton6Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton6Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton6NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton7`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton7Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton7ButtonIcon`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton7Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton7Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton7Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton7HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton7Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton7Name`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton7NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton8`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton8Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton8ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton8Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton8Count`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton8Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton8HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton8Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton8Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarActionButton8NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarBackgroundFocus`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackground`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundAnimEditBgLeft`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundAnimEditBgRight`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundAnimEditDustLeft`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundAnimEditDustRight`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundEditBackgroundFocus`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundFocusParticles1`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundFocusParticles2`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarEditModeFocusBackgroundFocusParticles3`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarEditModeFocusParticlesSingle`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarEditModeFocusParticlesSingleFocusParticles1`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarEditModeFocusParticlesSingleFocusParticles2`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarEditModeFocusParticlesSingleFocusParticles3`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarEditModeFocusParticlesSingleFocusStartAnim`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarIdentifierIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarLeftButtonFrame`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorStanceBarRightButtonFrame`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBar`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton1`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton1Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton1ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton1Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton1Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton1Flash`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton1HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton1Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton1Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton1NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton2`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton2Border`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton2ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton2Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton2Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton2Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton2HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton2Icon`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton2Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton2NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton3`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton3Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton3ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton3Cooldown`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton3Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton3Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton3HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton3Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton3Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton3NormalTexture`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton4`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton4Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton4ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton4Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton4Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton4Flash`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton4HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton4Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton4Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton4NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton5`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton5Border`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton5ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton5Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton5Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton5Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton5HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton5Icon`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton5Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton5NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton6`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton6Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton6ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton6Cooldown`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton6Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton6Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton6HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton6Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton6Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton6NormalTexture`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton7`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton7Border`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton7ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton7Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton7Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton7Flash`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton7HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton7Icon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton7Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton7NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton8`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton8Border`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton8ButtonIcon`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton8Cooldown`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton8Count`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton8Flash`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton8HotKey`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton8Icon`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton8Name`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton8NormalTexture`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarBackgroundFocus`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackground`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundAnimEditBgLeft`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundAnimEditBgRight`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundAnimEditDustLeft`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundAnimEditDustRight`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundEditBackgroundFocus`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundFocusParticles1`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundFocusParticles2`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarEditModeFocusBackgroundFocusParticles3`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarEditModeFocusParticlesSingle`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarEditModeFocusParticlesSingleFocusParticles1`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarEditModeFocusParticlesSingleFocusParticles2`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarEditModeFocusParticlesSingleFocusParticles3`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarEditModeFocusParticlesSingleFocusStartAnim`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarIdentifierIcon`
- `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarLeftButtonFrame`  `GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarRightButtonFrame`  `GamepadMode`  `GamepadOverrideBarMixin`  `GamepadPageIndicatorMixin`  `GamepadPersistentInputLegend`
- `GamepadPersistentInputLegendEntryMixin`  `GamepadPersistentInputLegendMixin`  `GamepadPetActionFlyout`  `GamepadPetActionFlyoutBorder`  `GamepadPetActionFlyoutButtonMixin`  `GamepadPetActionFlyoutCooldown`
- `GamepadPetActionFlyoutCount`  `GamepadPetActionFlyoutFlash`  `GamepadPetActionFlyoutHotKey`  `GamepadPetActionFlyoutIcon`  `GamepadPetActionFlyoutMixin`  `GamepadPetActionFlyoutName`
- `GamepadPetActionFlyoutNormalTexture`  `GamepadPetSpellFlyout`  `GamepadPetSpellFlyoutMixin`  `GamepadPopupHandler`  `GamepadPossessBarMixin`  `GamepadPressAndHoldButtonMixin`
- `GamepadRadial`  `GamepadRadialContextMenuMixin`  `GamepadRadialMixin`  `GamepadRadialSegmentMixin`  `GamepadReticle`  `GamepadReticleMixin`
- `GamepadReticleSwingTimerMixin`  `GamepadScrollBarHint`  `GamepadScrollBarHintMixin`  `GamepadSharedUtility`  `GamepadShortcutsActionBarMixin`  `GamepadSpellFlyout`
- `GamepadSpellFlyoutMixin`  `GamepadSpellFlyoutPopupButtonMixin`  `GamepadStanceBarMixin`  `GamepadTabIndicatorButtonMixin`  `GamepadTabIndicatorsMixin`  `GamepadTargetLogic`
- `GamepadTargetingState`  `GarrAutoCombatUtil`  `GarrisonBuildingAlertSystem`  `GarrisonFollowerAbilityTooltip`  `GarrisonFollowerAbilityWithoutCountersTooltip`  `GarrisonFollowerAlertSystem`
- `GarrisonFollowerMissionAbilityWithoutCountersTooltip`  `GarrisonFollowerOptions`  `GarrisonFollowerPortraitMixin`  `GarrisonFollowerTooltip`  `GarrisonMissionAlertSystem`  `GarrisonPlotDataProviderMixin`
- `GarrisonPlotPinMixin`  `GarrisonRandomMissionAlertSystem`  `GarrisonShipFollowerAlertSystem`  `GarrisonShipMissionAlertSystem`  `GarrisonShipyardFollowerTooltip`  `GarrisonTalentAlertSystem`
- `GearEnchantAnimationMixin`  `GearManagerPopupFrame`  `GearManagerPopupFrameMixin`  `GearManagerPopupFrameText`  `GearSetButtonMixin`  `GeneralDockManager`
- `GeneralDockManagerInsertHighlight`  `GeneralDockManagerOverflowButton`  `GeneralDockManagerOverflowButtonList`  `GeneralDockManagerOverflowButtonListNumTabs`  `GeneralDockManagerScrollFrame`  `GeneralDockManagerScrollFrameChild`
- `GhostFrame`  `GhostFrameContentsFrame`  `GhostFrameContentsFrameIcon`  `GhostFrameContentsFrameText`  `GhostFrameLeft`  `GhostFrameMiddle`
- `GhostFrameMixin`  `GhostFrameRight`  `GlobalBlizzardSavedSets`  `GlobalFXBackgroundModelScene`  `GlobalFXDialogModelScene`  `GlobalFXMediumModelScene`
- `GlobalRaidWarningFrameMixin`  `GlowEmitterFactory`  `GlowEmitterMixin`  `GlueFontDisable`  `GlueFontDisableExtraSmall`  `GlueFontDisableLarge`
- `GlueFontHighlight`  `GlueFontHighlightExtraSmall`  `GlueFontHighlightLarge`  `GlueFontNormal`  `GlueFontNormalExtraSmall`  `GlueFontNormalLarge`
- `GossipActiveQuestButtonMixin`  `GossipAvailableQuestButtonMixin`  `GossipDataProviderMixin`  `GossipFrame`  `GossipFrameBg`  `GossipFrameCloseButton`
- `GossipFrameInset`  `GossipFrameMaterialBotLeft`  `GossipFrameMaterialBotRight`  `GossipFrameMaterialTopRight`  `GossipFrameMixin`  `GossipFramePortrait`
- `GossipFrameSharedMixin`  `GossipFrameText`  `GossipFrameTitleText`  `GossipGreetingTextMixin`  `GossipOptionButtonMixin`  `GossipPinMixin`
- `GossipQuestButtonMixin`  `GossipSharedActiveQuestButtonMixin`  `GossipSharedAvailableQuestButtonMixin`  `GossipSharedQuestButtonMixin`  `GossipSharedTitleButtonMixin`  `GossipTitleButtonMixin`
- `GradualAnimatedStatusBarMixin`  `GraphicsOverrides`  `GreetingText`  `GridButtonTrayMixin`  `GridLayoutFrameMixin`  `GridLayoutManagerMixin`
- `GridLayoutMixin`  `GridLayoutRegionEntryMixin`  `GridLayoutSectionGroupMixin`  `GridLayoutSectionMixin`  `GridLayoutUtil`  `GridLayoutUtilCrossSectionStrategy`
- `GridLayoutUtilPrimaryPaddingStrategy`  `GridLayoutUtilSecondaryPaddingStrategy`  `GridLayoutUtilSectionStrategy`  `GridSelectorFrameMixin`  `GroupBuffFilterEditVisualAlert`  `GroupBuffFilterEditVisualAlertMixin`
- `GroupBuffFilterEditVisualAlertText`  `GroupBuffFilterItemMixin`  `GroupBuffFilterMixin`  `GroupBuffFilterSectionMixin`  `GroupBuffMixin`  `GroupLootContainer`
- `GroupLootFrame1`  `GroupLootFrame2`  `GroupLootFrame3`  `GroupLootFrame4`  `GroupLootHistoryFrame`  `GroupLootHistoryFrameBg`
- `GroupLootHistoryFrameCount`  `GroupLootHistoryFrameIconTexture`  `GroupLootHistoryFrameNormalTexture`  `GroupLootHistoryFrameSearchOverlay`  `GroupLootHistoryFrameStock`  `GroupLootHistoryFrameTitleText`
- `GroupMembersDataProviderMixin`  `GroupMembersPinMixin`  `GroupTargeting`  `GuGuAutoScanToggle`  `GuGuAutoScanToggleText`  `GuGuDeskHistory`
- `GuGuLedgerDB`  `GuGuMarketDeskDB`  `GuGuSkipUploadButton`  `GuGuSkipUploadButtonText`  `GuGuTrade`  `GuGuTradeDB`
- `GuGuUploadDialog`  `GuGuWebPrices`  `GuildAchievementPointDisplayMixin`  `GuildChallengeAlertSystem`  `GuildControlUI`  `GuildControlUIBg`
- `GuildControlUIBottomBorder`  `GuildControlUIBottomLeftCorner`  `GuildControlUIBottomRightCorner`  `GuildControlUICloseButton`  `GuildControlUIHbar`  `GuildControlUIHbarBg`
- `GuildControlUIHbarBotLeftCorner`  `GuildControlUIHbarBotRightCorner`  `GuildControlUIHbarBottomBorder`  `GuildControlUIHbarTopBorder`  `GuildControlUIHbarTopLeftCorner`  `GuildControlUIHbarTopRightCorner`
- `GuildControlUILeftBorder`  `GuildControlUINavigationDropdown`  `GuildControlUIRankBankFrame`  `GuildControlUIRankBankFrameInset`  `GuildControlUIRankBankFrameInsetScrollFrame`  `GuildControlUIRankBankFrameRankDropdown`
- `GuildControlUIRankDiscordFrame`  `GuildControlUIRankDiscordFrameChannelButton`  `GuildControlUIRankDiscordFrameChannelButtonText`  `GuildControlUIRankDiscordFrameChannelDropdown`  `GuildControlUIRankDiscordFrameServerDropdown`  `GuildControlUIRankOrderFrame`
- `GuildControlUIRankOrderFrameDupButton`  `GuildControlUIRankOrderFrameDupButtonText`  `GuildControlUIRankOrderFrameNewButton`  `GuildControlUIRankOrderFrameNewButtonText`  `GuildControlUIRankOrderFrameRank1`  `GuildControlUIRankOrderFrameRank1DeleteButton`
- `GuildControlUIRankOrderFrameRank1DeleteButtonIcon`  `GuildControlUIRankOrderFrameRank1NameEditBox`  `GuildControlUIRankOrderFrameRank1ShiftDownButton`  `GuildControlUIRankOrderFrameRank1ShiftDownButtonIcon`  `GuildControlUIRankOrderFrameRank1ShiftUpButton`  `GuildControlUIRankOrderFrameRank1ShiftUpButtonIcon`
- `GuildControlUIRankSettingsFrame`  `GuildControlUIRankSettingsFrameBankBg`  `GuildControlUIRankSettingsFrameBankLabel`  `GuildControlUIRankSettingsFrameCheckbox15`  `GuildControlUIRankSettingsFrameCheckbox15Text`  `GuildControlUIRankSettingsFrameCheckbox16`
- `GuildControlUIRankSettingsFrameCheckbox16Text`  `GuildControlUIRankSettingsFrameCheckbox18`  `GuildControlUIRankSettingsFrameCheckbox18Text`  `GuildControlUIRankSettingsFrameCheckbox18Tooltip`  `GuildControlUIRankSettingsFrameCheckbox19`  `GuildControlUIRankSettingsFrameCheckbox19Text`
- `GuildControlUIRankSettingsFrameCheckbox2`  `GuildControlUIRankSettingsFrameCheckbox21`  `GuildControlUIRankSettingsFrameCheckbox21Text`  `GuildControlUIRankSettingsFrameCheckbox2Text`  `GuildControlUIRankSettingsFrameCheckbox5`  `GuildControlUIRankSettingsFrameCheckbox5Text`
- `GuildControlUIRankSettingsFrameCheckbox6`  `GuildControlUIRankSettingsFrameCheckbox6Text`  `GuildControlUIRankSettingsFrameCheckbox7`  `GuildControlUIRankSettingsFrameCheckbox7Text`  `GuildControlUIRankSettingsFrameCheckbox8`  `GuildControlUIRankSettingsFrameCheckbox8Text`
- `GuildControlUIRankSettingsFrameGoldBox`  `GuildControlUIRankSettingsFrameGoldBoxMask`  `GuildControlUIRankSettingsFrameOfficerBg`  `GuildControlUIRankSettingsFrameOfficerCheckbox`  `GuildControlUIRankSettingsFrameOfficerCheckboxText`  `GuildControlUIRankSettingsFrameRankDropdown`
- `GuildControlUIRankSettingsFrameRosterBg`  `GuildControlUIRightBorder`  `GuildControlUITitle`  `GuildControlUITopBg`  `GuildControlUITopBorder`  `GuildControlUITopLeftCorner`
- `GuildControlUITopRightCorner`  `GuildIconDisplayMixin`  `GuildInstanceDifficultyMixin`  `GuildInviteFrame`  `GuildInviteFrameBackground`  `GuildInviteFrameBg`
- `GuildInviteFrameBottomBorder`  `GuildInviteFrameBottomLeftCorner`  `GuildInviteFrameBottomRightCorner`  `GuildInviteFrameDeclineButton`  `GuildInviteFrameDeclineButtonText`  `GuildInviteFrameGuildName`
- `GuildInviteFrameInviteText`  `GuildInviteFrameInviterName`  `GuildInviteFrameJoinButton`  `GuildInviteFrameJoinButtonText`  `GuildInviteFrameLeftBorder`  `GuildInviteFrameRightBorder`
- `GuildInviteFrameTabardBackground`  `GuildInviteFrameTabardBorder`  `GuildInviteFrameTabardEmblem`  `GuildInviteFrameTabardRing`  `GuildInviteFrameTopBorder`  `GuildInviteFrameTopLeftCorner`
- `GuildInviteFrameTopRightCorner`  `GuildInviteFrameWarningText`  `GuildMemberListDropdownMixin`  `GuildMicroButton`  `GuildMicroButtonMixin`  `GuildRegistrarButton1`
- `GuildRegistrarButton1QuestIcon`  `GuildRegistrarButton2`  `GuildRegistrarButton2QuestIcon`  `GuildRegistrarCostLabel`  `GuildRegistrarFrame`  `GuildRegistrarFrameBg`
- `GuildRegistrarFrameCancelButton`  `GuildRegistrarFrameCancelButtonText`  `GuildRegistrarFrameCloseButton`  `GuildRegistrarFrameEditBox`  `GuildRegistrarFrameGoodbyeButton`  `GuildRegistrarFrameGoodbyeButtonText`
- `GuildRegistrarFrameInset`  `GuildRegistrarFrameNpcNameText`  `GuildRegistrarFramePortrait`  `GuildRegistrarFramePurchaseButton`  `GuildRegistrarFramePurchaseButtonText`  `GuildRegistrarFrameTitleText`
- `GuildRegistrarGreetingFrame`  `GuildRegistrarMoneyFrame`  `GuildRegistrarMoneyFrameCopperButton`  `GuildRegistrarMoneyFrameCopperButtonText`  `GuildRegistrarMoneyFrameGoldButton`  `GuildRegistrarMoneyFrameGoldButtonText`
- `GuildRegistrarMoneyFrameSilverButton`  `GuildRegistrarMoneyFrameSilverButtonText`  `GuildRegistrarNpcNameFrame`  `GuildRegistrarPurchaseFrame`  `GuildRegistrarPurchaseText`  `GuildRegistrarText`
- `GuildRenameAlertSystem`  `GuildRenameContextButtonMixin`  `GuildRenameFlowMixin`  `GuildRenameFrame`  `GuildRenameFrameBg`  `GuildRenameFrameCloseButton`
- `GuildRenameFrameCopperButton`  `GuildRenameFrameCopperButtonText`  `GuildRenameFrameGoldButton`  `GuildRenameFrameGoldButtonText`  `GuildRenameFrameInset`  `GuildRenameFrameMixin`
- `GuildRenameFramePortrait`  `GuildRenameFrameSilverButton`  `GuildRenameFrameSilverButtonText`  `GuildRenameFrameText`  `GuildRenameFrameTitleText`  `GuildRenameFrameTrialErrorButton`
- `GuildRenameManagedFlowMixin`  `GuildRenameTitleFlowMixin`  `GuildRenamedAlertMixin`  `HEALTHBAR_HEAL_ABSORB_COLOR`  `HEALTHBAR_MY_HEAL_PREDICTION_COLOR`  `HEALTHBAR_OTHER_HEAL_PREDICTION_COLOR`
- `HEALTHBAR_TOTAL_ABSORB_COLOR`  `HEIRLOOM_BLUE_COLOR`  `HIGHLIGHT_FONT_COLOR`  `HIGHLIGHT_LIGHT_BLUE`  `HIGH_THREAT_COLOR`  `HOSTILE_STATUS_COLOR`
- `HOUSING_PLACEMENT_GRID_INVALID_COLOR`  `HOUSING_PLACEMENT_GRID_ROOM_CROSS_COLOR`  `HOUSING_PLACEMENT_GRID_VALID_COLOR`  `HUNTER_PET_BONUS`  `HearthsteelVFXBaseMixin`  `HearthsteelVFX_L_Mixin`
- `HearthsteelVFX_XL_Mixin`  `HearthsteelVFX_XXL_Mixin`  `HelpBrowser`  `HelpFrame`  `HelpFrameBg`  `HelpFrameMixin`
- `HelpFrameTitleText`  `HelpFrameTopTileStreaks`  `HelpMicroButton`  `HelpMicroButtonMixin`  `HelpOpenWebTicketButton`  `HelpPlate`
- `HelpPlateBoxMixin`  `HelpPlateButtonMixin`  `HelpPlateCanvas`  `HelpPlateTileMixin`  `HelpPlateTooltip`  `HelpPlateTooltipMixin`
- `HelpTip`  `HelpTipCloseButtonMixin`  `HelpTipStateMachineBasedTutorialMixin`  `HelpTipTemplateMixin`  `HonorAwardedAlertSystem`  `HonorBarMixin`
- `HonorLevelUpBanner`  `HorizontalButtonTrayMixin`  `HorizontalLayoutMixin`  `HouseFavorBarMixin`  `HousingItemEarnedAlertFrameSystem`  `HousingMicroButton`
- `HousingMicroButtonMixin`  `ICON_LIST`  `ICON_TAG_LIST`  `IMECandidatesFrame`  `IMEHighlight`  `IMENormal`
- `IMPOSSIBLE_DIFFICULTY_COLOR`  `INACTIVE_COLOR`  `INCREASE_STAT_COLOR`  `INFLUENCE_COLOR`  `INSTANCE_LOCK_LINK_COLOR`  `INVALID_EQUIPMENT_COLOR`
- `INVASION_DESCRIPTION_FONT_COLOR`  `INVASION_FONT_COLOR`  `INVENTORY_ALERT_COLORS`  `INVENTORY_ALERT_STATUS_SLOTS`  `INVSLOTS_EQUIPABLE_IN_COMBAT`  `ITEMSUBCLASSTYPES`
- `ITEM_ARTIFACT_COLOR`  `ITEM_EPIC_COLOR`  `ITEM_GOOD_COLOR`  `ITEM_LEGENDARY_COLOR`  `ITEM_POOR_COLOR`  `ITEM_QUALITY_COLORS`
- `ITEM_QUALITY_OVERRIDES`  `ITEM_SCALING_STAT_COLOR`  `ITEM_SEARCHBAR_LIST`  `ITEM_STANDARD_COLOR`  `ITEM_SUPERIOR_COLOR`  `ITEM_TEXT_FONTS`
- `ITEM_WOW_TOKEN_COLOR`  `IconButtonMixin`  `IconDataProviderExtraType`  `IconDataProviderIconType`  `IconDataProviderMixin`  `IconIntroFlyinAnimMixin`
- `IconIntroTracker`  `IconIntroTrackerMixin`  `IconSelectorEditBoxMixin`  `IconSelectorPopupFrameIconFilterTypes`  `IconSelectorPopupFrameModes`  `IconSelectorPopupFrameTemplateMixin`
- `IconWithHeightIndicatorMapPinMixin`  `IgnoreListButtonMixin`  `ImportDataStreamMixin`  `InactiveCurrencyCheckboxMixin`  `InboxCurrentPage`  `InboxFrame`
- `InboxFrameBg`  `InboxMixin`  `InboxNextPageMixin`  `InboxPrevPageMixin`  `InboxTooMuchMail`  `InboxTooMuchMailText`
- `IndexRangeDataProviderMixin`  `InitiativeTaskCompleteAlertFrameSystem`  `InitiativeTasksObjectiveTracker`  `InitiativeTasksObjectiveTrackerMixin`  `InputDeviceIconSetManager`  `InputDeviceIconVariant`
- `InputIconTextureMixin`  `InputIconTextureSetUtility`  `InputPromptLegends`  `InputPromptMixin`  `InputUtil`  `InstanceAbandonFrame`
- `InstanceAbandonMixin`  `InstanceAbandonPopup`  `InstanceAbandonPopupButton1`  `InstanceAbandonPopupButton1Text`  `InstanceAbandonPopupButton2`  `InstanceAbandonPopupButton2Text`
- `InstanceAbandonPopupButton3`  `InstanceAbandonPopupButton3Text`  `InstanceAbandonPopupButton4`  `InstanceAbandonPopupButton4Text`  `InstanceAbandonPopupCloseButton`  `InstanceAbandonPopupCount`
- `InstanceAbandonPopupEditBox`  `InstanceAbandonPopupExtraButton`  `InstanceAbandonPopupExtraButtonText`  `InstanceAbandonPopupIconTexture`  `InstanceAbandonPopupMoneyFrame`  `InstanceAbandonPopupMoneyFrameCopperButton`
- `InstanceAbandonPopupMoneyFrameCopperButtonText`  `InstanceAbandonPopupMoneyFrameGoldButton`  `InstanceAbandonPopupMoneyFrameGoldButtonText`  `InstanceAbandonPopupMoneyFrameSilverButton`  `InstanceAbandonPopupMoneyFrameSilverButtonText`  `InstanceAbandonPopupMoneyFrameTrialErrorButton`
- `InstanceAbandonPopupMoneyInputFrame`  `InstanceAbandonPopupMoneyInputFrameCopper`  `InstanceAbandonPopupMoneyInputFrameCopperLeft`  `InstanceAbandonPopupMoneyInputFrameCopperMiddle`  `InstanceAbandonPopupMoneyInputFrameCopperRight`  `InstanceAbandonPopupMoneyInputFrameGold`
- `InstanceAbandonPopupMoneyInputFrameGoldLeft`  `InstanceAbandonPopupMoneyInputFrameGoldMiddle`  `InstanceAbandonPopupMoneyInputFrameGoldRight`  `InstanceAbandonPopupMoneyInputFrameSilver`  `InstanceAbandonPopupMoneyInputFrameSilverLeft`  `InstanceAbandonPopupMoneyInputFrameSilverMiddle`
- `InstanceAbandonPopupMoneyInputFrameSilverRight`  `InstanceAbandonPopupNormalTexture`  `InstanceAbandonPopupSearchOverlay`  `InstanceAbandonPopupStock`  `InstanceAbandonPopupText`  `InstanceDifficultyMixin`
- `InterfaceOverrides`  `InterfaceUtil`  `InterpolatorMixin`  `InterpolatorUtil`  `InvasionAlertSystem`  `InvasionDataProviderMixin`
- `InvasionPinMixin`  `InvisibleMouseOverFrameMixin`  `InvoiceFont_Med`  `InvoiceFont_Small`  `InvoiceTextFontNormal`  `InvoiceTextFontSmall`
- `Item`  `ItemAlertFrameMixin`  `ItemButtonConstants`  `ItemButtonMixin`  `ItemButtonUtil`  `ItemEventListener`
- `ItemLocation`  `ItemLocationMixin`  `ItemMixin`  `ItemModelBaseMixin`  `ItemQualityColorOverrideMixin`  `ItemRefShoppingTooltip1`
- `ItemRefShoppingTooltip1TextLeft1`  `ItemRefShoppingTooltip1TextLeft2`  `ItemRefShoppingTooltip1TextRight1`  `ItemRefShoppingTooltip1TextRight2`  `ItemRefShoppingTooltip1Texture1`  `ItemRefShoppingTooltip1Texture10`
- `ItemRefShoppingTooltip1Texture11`  `ItemRefShoppingTooltip1Texture12`  `ItemRefShoppingTooltip1Texture13`  `ItemRefShoppingTooltip1Texture14`  `ItemRefShoppingTooltip1Texture15`  `ItemRefShoppingTooltip1Texture16`
- `ItemRefShoppingTooltip1Texture17`  `ItemRefShoppingTooltip1Texture18`  `ItemRefShoppingTooltip1Texture19`  `ItemRefShoppingTooltip1Texture2`  `ItemRefShoppingTooltip1Texture20`  `ItemRefShoppingTooltip1Texture21`
- `ItemRefShoppingTooltip1Texture22`  `ItemRefShoppingTooltip1Texture23`  `ItemRefShoppingTooltip1Texture24`  `ItemRefShoppingTooltip1Texture25`  `ItemRefShoppingTooltip1Texture26`  `ItemRefShoppingTooltip1Texture27`
- `ItemRefShoppingTooltip1Texture28`  `ItemRefShoppingTooltip1Texture29`  `ItemRefShoppingTooltip1Texture3`  `ItemRefShoppingTooltip1Texture30`  `ItemRefShoppingTooltip1Texture4`  `ItemRefShoppingTooltip1Texture5`
- `ItemRefShoppingTooltip1Texture6`  `ItemRefShoppingTooltip1Texture7`  `ItemRefShoppingTooltip1Texture8`  `ItemRefShoppingTooltip1Texture9`  `ItemRefShoppingTooltip2`  `ItemRefShoppingTooltip2TextLeft1`
- `ItemRefShoppingTooltip2TextLeft2`  `ItemRefShoppingTooltip2TextRight1`  `ItemRefShoppingTooltip2TextRight2`  `ItemRefShoppingTooltip2Texture1`  `ItemRefShoppingTooltip2Texture10`  `ItemRefShoppingTooltip2Texture11`
- `ItemRefShoppingTooltip2Texture12`  `ItemRefShoppingTooltip2Texture13`  `ItemRefShoppingTooltip2Texture14`  `ItemRefShoppingTooltip2Texture15`  `ItemRefShoppingTooltip2Texture16`  `ItemRefShoppingTooltip2Texture17`
- `ItemRefShoppingTooltip2Texture18`  `ItemRefShoppingTooltip2Texture19`  `ItemRefShoppingTooltip2Texture2`  `ItemRefShoppingTooltip2Texture20`  `ItemRefShoppingTooltip2Texture21`  `ItemRefShoppingTooltip2Texture22`
- `ItemRefShoppingTooltip2Texture23`  `ItemRefShoppingTooltip2Texture24`  `ItemRefShoppingTooltip2Texture25`  `ItemRefShoppingTooltip2Texture26`  `ItemRefShoppingTooltip2Texture27`  `ItemRefShoppingTooltip2Texture28`
- `ItemRefShoppingTooltip2Texture29`  `ItemRefShoppingTooltip2Texture3`  `ItemRefShoppingTooltip2Texture30`  `ItemRefShoppingTooltip2Texture4`  `ItemRefShoppingTooltip2Texture5`  `ItemRefShoppingTooltip2Texture6`
- `ItemRefShoppingTooltip2Texture7`  `ItemRefShoppingTooltip2Texture8`  `ItemRefShoppingTooltip2Texture9`  `ItemRefTooltip`  `ItemRefTooltipMixin`  `ItemRefTooltipStatusBar`
- `ItemRefTooltipStatusBarTexture`  `ItemRefTooltipTextLeft1`  `ItemRefTooltipTextLeft2`  `ItemRefTooltipTextRight1`  `ItemRefTooltipTextRight2`  `ItemRefTooltipTexture1`
- `ItemRefTooltipTexture10`  `ItemRefTooltipTexture11`  `ItemRefTooltipTexture12`  `ItemRefTooltipTexture13`  `ItemRefTooltipTexture14`  `ItemRefTooltipTexture15`
- `ItemRefTooltipTexture16`  `ItemRefTooltipTexture17`  `ItemRefTooltipTexture18`  `ItemRefTooltipTexture19`  `ItemRefTooltipTexture2`  `ItemRefTooltipTexture20`
- `ItemRefTooltipTexture21`  `ItemRefTooltipTexture22`  `ItemRefTooltipTexture23`  `ItemRefTooltipTexture24`  `ItemRefTooltipTexture25`  `ItemRefTooltipTexture26`
- `ItemRefTooltipTexture27`  `ItemRefTooltipTexture28`  `ItemRefTooltipTexture29`  `ItemRefTooltipTexture3`  `ItemRefTooltipTexture30`  `ItemRefTooltipTexture4`
- `ItemRefTooltipTexture5`  `ItemRefTooltipTexture6`  `ItemRefTooltipTexture7`  `ItemRefTooltipTexture8`  `ItemRefTooltipTexture9`  `ItemTextCurrentPage`
- `ItemTextFontNormal`  `ItemTextFrame`  `ItemTextFrameBg`  `ItemTextFrameCloseButton`  `ItemTextFrameInset`  `ItemTextFrameMixin`
- `ItemTextFramePageBg`  `ItemTextFramePortrait`  `ItemTextFrameTitleText`  `ItemTextMaterialBotLeft`  `ItemTextMaterialBotRight`  `ItemTextMaterialTopLeft`
- `ItemTextMaterialTopRight`  `ItemTextNextPageButton`  `ItemTextPageScrollChild`  `ItemTextPageText`  `ItemTextPrevPageButton`  `ItemTextScrollFrame`
- `ItemTextStatusBar`  `ItemTransmogInfoMixin`  `ItemUtil`  `JOURNAL_LINK_COLOR`  `JoinQueueButtonMixin`  `JumpToUnreadButton`
- `JumpToUnreadButtonText`  `KYRIAN_BLUE_COLOR`  `KeyBindingButtonMixin`  `KeyBindingFrameBindingTemplateMixin`  `KeyCommand`  `KeyRingButton`
- `KeyRingButtonCount`  `KeyRingButtonIconTexture`  `KeyRingButtonNormalTexture`  `KeyRingButtonSearchOverlay`  `KeyRingButtonStock`  `KeyRingMixin`
- `KeybindListener`  `KeybindingsOverrides`  `KeyboardMouseConfirmButton`  `KeyboardMouseConfirmButtonText`  `Kiosk`  `LAST_ACTIVE_CHAT_EDIT_BOX`
- `LEGENDARY_ORANGE_COLOR`  `LFDMicroButton`  `LFDMicroButtonMixin`  `LFGActivityEntry`  `LFGActivityEntryDifficult`  `LFGActivityEntryTrivial`
- `LFGActivityHeader`  `LFGBrowseActivityDropdownMixin`  `LFGBrowseCategoryDropdownMixin`  `LFGBrowseDelistButtonMixin`  `LFGBrowseFrame`  `LFGBrowseFrameActivityDropdown`
- `LFGBrowseFrameBackgroundArt`  `LFGBrowseFrameBarMiddle`  `LFGBrowseFrameBarTop`  `LFGBrowseFrameBg`  `LFGBrowseFrameCategoryDropdown`  `LFGBrowseFrameGroupInviteButton`
- `LFGBrowseFrameGroupInviteButtonText`  `LFGBrowseFrameOptionsButton`  `LFGBrowseFramePortrait`  `LFGBrowseFrameRefreshButton`  `LFGBrowseFrameScrollBar`  `LFGBrowseFrameScrollBox`
- `LFGBrowseFrameSearchingSpinner`  `LFGBrowseFrameSendMessageButton`  `LFGBrowseFrameSendMessageButtonText`  `LFGBrowseFrameTitleText`  `LFGBrowseGroupInviteButtonMixin`  `LFGBrowseMixin`
- `LFGBrowseOptionsButton`  `LFGBrowseSearchEntryTooltip`  `LFGBrowseSendMessageButtonMixin`  `LFGEyeTemplateMixin`  `LFGInvitePopup`  `LFGInvitePopupAcceptButton`
- `LFGInvitePopupAcceptButtonText`  `LFGInvitePopupDeclineButton`  `LFGInvitePopupDeclineButtonText`  `LFGInvitePopupRoleButtonDPS`  `LFGInvitePopupRoleButtonHealer`  `LFGInvitePopupRoleButtonTank`
- `LFGInvitePopupText`  `LFGLISTING_CATEGORY_TEXTURES`  `LFGListingComment`  `LFGListingCommentScrollBar`  `LFGListingCommentScrollBarScrollDownButton`  `LFGListingCommentScrollBarScrollUpButton`
- `LFGListingCommentScrollBarThumbTexture`  `LFGListingFrame`  `LFGListingFrameActivityView`  `LFGListingFrameActivityViewBarMiddle`  `LFGListingFrameActivityViewBarTop`  `LFGListingFrameActivityViewScrollBar`
- `LFGListingFrameActivityViewScrollBox`  `LFGListingFrameActivityViewText`  `LFGListingFrameActivityViewVoiceChatDropdown`  `LFGListingFrameBackButton`  `LFGListingFrameBackButtonText`  `LFGListingFrameBg`
- `LFGListingFrameCategoryView`  `LFGListingFrameGroupRoleButtons`  `LFGListingFrameGroupRoleButtonsInitiateRolePoll`  `LFGListingFrameGroupRoleButtonsInitiateRolePollText`  `LFGListingFrameGroupRoleButtonsRole`  `LFGListingFrameGroupRoleButtonsRoleBackground`
- `LFGListingFrameGroupRoleButtonsRoleDropdown`  `LFGListingFrameLockedView`  `LFGListingFrameLockedViewActivityText`  `LFGListingFrameLockedViewErrorText`  `LFGListingFrameNewPlayerFriendlyButton`  `LFGListingFramePortrait`
- `LFGListingFramePostButton`  `LFGListingFramePostButtonText`  `LFGListingFrameRoleBackground`  `LFGListingFrameSoloRoleButtons`  `LFGListingFrameSoloRoleButtonsRoleButtonDPS`  `LFGListingFrameSoloRoleButtonsRoleButtonDPSBackground`
- `LFGListingFrameSoloRoleButtonsRoleButtonHealer`  `LFGListingFrameSoloRoleButtonsRoleButtonHealerBackground`  `LFGListingFrameSoloRoleButtonsRoleButtonTank`  `LFGListingFrameSoloRoleButtonsRoleButtonTankBackground`  `LFGListingFrameTitleText`  `LFGListingLevelRangesCheckboxMixin`
- `LFGListingMixin`  `LFGListingOptionsButton`  `LFGOptionsButton`  `LFGParentFrame`  `LFGParentFrameCloseButton`  `LFGParentFrameMixin`
- `LFGParentFramePortrait`  `LFGParentFrameRightTabMixin`  `LFGParentFrameTab1`  `LFGParentFrameTab2`  `LFGParentFrameTab3`  `LFGVanillaBrowseDividerType`
- `LFGVanillaBrowserTabButtonMixin`  `LFGVanillaListTabButtonMixin`  `LFGVanillaTabButtonMixin`  `LFGVanillaWhoListTabButtonMixin`  `LFGWhoListButtonMixin`  `LFGWhoListFilterUtil`
- `LFGWhoListFrame`  `LFGWhoListFrameBarMiddle`  `LFGWhoListFrameBarTop`  `LFGWhoListFrameBg`  `LFGWhoListFramePortrait`  `LFGWhoListFrameTitleText`
- `LFGWhoListMixin`  `LFG_CATEGORY_NAMES`  `LIGHTBLUE_FONT_COLOR`  `LIGHTERBLUE_FONT_COLOR`  `LIGHTERGRAY_FONT_COLOR`  `LIGHTGRAY_FONT_COLOR`
- `LIGHTGREEN_FONT_COLOR`  `LIGHTYELLOW_FONT_COLOR`  `LINK_FONT_COLOR`  `LOCALIZED_CLASS_NAMES_FEMALE`  `LOCALIZED_CLASS_NAMES_MALE`  `LOOTUPGRADEFRAME_QUALITY_TEXTURES`
- `LOOTWONALERTFRAME_VALUES`  `LOOT_BORDER_BY_QUALITY`  `LOOT_JOURNAL_ITEM_SETS_QUALITY_ICON_BORDER_ATLASES`  `LOOT_LINK_COLOR`  `LORE_TEXT_BODY_COLOR`  `LOW_THREAT_COLOR`
- `L_DropDownList1`  `L_DropDownList1Backdrop`  `L_DropDownList1Button1`  `L_DropDownList1Button1Check`  `L_DropDownList1Button1ColorSwatch`  `L_DropDownList1Button1ColorSwatchSwatchBg`
- `L_DropDownList1Button1ExpandArrow`  `L_DropDownList1Button1ExpandArrowNormalTexture`  `L_DropDownList1Button1Highlight`  `L_DropDownList1Button1Icon`  `L_DropDownList1Button1InvisibleButton`  `L_DropDownList1Button1NormalText`
- `L_DropDownList1Button1UnCheck`  `L_DropDownList1MenuBackdrop`  `L_DropDownList2`  `L_DropDownList2Backdrop`  `L_DropDownList2Button1`  `L_DropDownList2Button1Check`
- `L_DropDownList2Button1ColorSwatch`  `L_DropDownList2Button1ColorSwatchSwatchBg`  `L_DropDownList2Button1ExpandArrow`  `L_DropDownList2Button1ExpandArrowNormalTexture`  `L_DropDownList2Button1Highlight`  `L_DropDownList2Button1Icon`
- `L_DropDownList2Button1InvisibleButton`  `L_DropDownList2Button1NormalText`  `L_DropDownList2Button1UnCheck`  `L_DropDownList2MenuBackdrop`  `L_DropDownList3`  `L_DropDownList3Backdrop`
- `L_DropDownList3Button1`  `L_DropDownList3Button1Check`  `L_DropDownList3Button1ColorSwatch`  `L_DropDownList3Button1ColorSwatchSwatchBg`  `L_DropDownList3Button1ExpandArrow`  `L_DropDownList3Button1ExpandArrowNormalTexture`
- `L_DropDownList3Button1Highlight`  `L_DropDownList3Button1Icon`  `L_DropDownList3Button1InvisibleButton`  `L_DropDownList3Button1NormalText`  `L_DropDownList3Button1UnCheck`  `L_DropDownList3MenuBackdrop`
- `L_OPEN_DROPDOWNMENUS`  `LandingPageMajorFactionList`  `LanguageRestartNeededMixin`  `LanguagesOverrides`  `LargeDropDownMenuButtonMixin`  `LargeMoneyInputBoxMixin`
- `LargeMoneyInputFrameMixin`  `LargeQuestInfoRewardItemMixin`  `LayoutMixin`  `LeaveInstanceGroupButtonMixin`  `LeavePartyButtonMixin`  `LeaveQueueButtonMixin`
- `LegacyChallengeCategoryListMixin`  `LegacyChallengeCategoryMixin`  `LegacyChallengeCriteriaMixin`  `LegacyChallengeDefaultCategories`  `LegacyChallengeDetailPaneMixin`  `LegacyChallengeFilters`
- `LegacyChallengeIconFrameMixin`  `LegacyChallengeObjectives`  `LegacyChallengeObjectivesMixin`  `LegacyChallengePointSummaryMixin`  `LegacyChallengeShieldMixin`  `LegacyChallengeTemplateMixin`
- `LegacyChallengeViewedUtil`  `LegacyChallengesPageMixin`  `LegacyChallengesUnviewed`  `LegacyMicroButton`  `LegacyMicroButtonMixin`  `LegacyRewardTrackPageMixin`
- `LegacySystem`  `LegacySystemFrame`  `LegacySystemFrameBg`  `LegacySystemFrameClearButton`  `LegacySystemFrameCloseButton`  `LegacySystemFrameMixin`
- `LegacySystemFramePortrait`  `LegacySystemFrameSearchIcon`  `LegacySystemFrameTabIndicators`  `LegacySystemFrameTabIndicatorsLeftTabButton`  `LegacySystemFrameTabIndicatorsRightTabButton`  `LegacySystemFrameTabMixin`
- `LegacySystemFrameText`  `LegacySystemFrameTitleText`  `LegacyTreeButtonMixin`  `LegacyTreeData`  `LegacyTreeIconMixin`  `LegacyTreePageMixin`
- `LegacyTreePointSummaryMixin`  `LegacyTreeSelectionPanelMixin`  `LegacyTreeTraitPanelMixin`  `LegacyTreeUtil`  `LegendHighlightablePoiPinMixin`  `LegendaryItemAlertSystem`
- `LevelRangeFrameMixin`  `LevelUpMaxAnimationMixin`  `LevelUpRolloverAnimationMixin`  `LibDBIcon10_DungeonsForever`  `LibDBIcon10_RXPGuides`  `LibDBIconTooltip`
- `LibDBIconTooltipStatusBar`  `LibDBIconTooltipStatusBarTexture`  `LibDBIconTooltipTextLeft1`  `LibDBIconTooltipTextLeft2`  `LibDBIconTooltipTextRight1`  `LibDBIconTooltipTextRight2`
- `LibDBIconTooltipTexture1`  `LibDBIconTooltipTexture10`  `LibDBIconTooltipTexture11`  `LibDBIconTooltipTexture12`  `LibDBIconTooltipTexture13`  `LibDBIconTooltipTexture14`
- `LibDBIconTooltipTexture15`  `LibDBIconTooltipTexture16`  `LibDBIconTooltipTexture17`  `LibDBIconTooltipTexture18`  `LibDBIconTooltipTexture19`  `LibDBIconTooltipTexture2`
- `LibDBIconTooltipTexture20`  `LibDBIconTooltipTexture21`  `LibDBIconTooltipTexture22`  `LibDBIconTooltipTexture23`  `LibDBIconTooltipTexture24`  `LibDBIconTooltipTexture25`
- `LibDBIconTooltipTexture26`  `LibDBIconTooltipTexture27`  `LibDBIconTooltipTexture28`  `LibDBIconTooltipTexture29`  `LibDBIconTooltipTexture3`  `LibDBIconTooltipTexture30`
- `LibDBIconTooltipTexture4`  `LibDBIconTooltipTexture5`  `LibDBIconTooltipTexture6`  `LibDBIconTooltipTexture7`  `LibDBIconTooltipTexture8`  `LibDBIconTooltipTexture9`
- `LibStub`  `LineMixin`  `LinearizedTreeDataProviderMixin`  `LinkProcessorResponse`  `LinkTypes`  `LinkUtil`
- `ListHeaderMixin`  `ListHeaderThreeSliceMixin`  `ListHeaderVisualMixin`  `LoadingSpinnerMixin`  `LocaleUtil`  `LoopingSoundEffectMixin`
- `LootAlertSystem`  `LootFrame`  `LootFrameBaseElementMixin`  `LootFrameBg`  `LootFrameElementMixin`  `LootFrameElementSlideOutRightAnimMixin`
- `LootFrameItemElementMixin`  `LootFrameMixin`  `LootFrameTitleText`  `LootHistoryElementAnimationMixin`  `LootHistoryElementMixin`  `LootHistoryExtraTooltip`
- `LootHistoryExtraTooltipStatusBar`  `LootHistoryExtraTooltipStatusBarTexture`  `LootHistoryExtraTooltipTextLeft1`  `LootHistoryExtraTooltipTextLeft2`  `LootHistoryExtraTooltipTextRight1`  `LootHistoryExtraTooltipTextRight2`
- `LootHistoryExtraTooltipTexture1`  `LootHistoryExtraTooltipTexture10`  `LootHistoryExtraTooltipTexture11`  `LootHistoryExtraTooltipTexture12`  `LootHistoryExtraTooltipTexture13`  `LootHistoryExtraTooltipTexture14`
- `LootHistoryExtraTooltipTexture15`  `LootHistoryExtraTooltipTexture16`  `LootHistoryExtraTooltipTexture17`  `LootHistoryExtraTooltipTexture18`  `LootHistoryExtraTooltipTexture19`  `LootHistoryExtraTooltipTexture2`
- `LootHistoryExtraTooltipTexture20`  `LootHistoryExtraTooltipTexture21`  `LootHistoryExtraTooltipTexture22`  `LootHistoryExtraTooltipTexture23`  `LootHistoryExtraTooltipTexture24`  `LootHistoryExtraTooltipTexture25`
- `LootHistoryExtraTooltipTexture26`  `LootHistoryExtraTooltipTexture27`  `LootHistoryExtraTooltipTexture28`  `LootHistoryExtraTooltipTexture29`  `LootHistoryExtraTooltipTexture3`  `LootHistoryExtraTooltipTexture30`
- `LootHistoryExtraTooltipTexture4`  `LootHistoryExtraTooltipTexture5`  `LootHistoryExtraTooltipTexture6`  `LootHistoryExtraTooltipTexture7`  `LootHistoryExtraTooltipTexture8`  `LootHistoryExtraTooltipTexture9`
- `LootHistoryFrameMixin`  `LootHistoryRollTooltipLineMixin`  `LootItemExtendedMixin`  `LootUpgradeAlertSystem`  `LossOfControlFrame`  `LossOfControlMixin`
- `LowHealthFrame`  `LowHealthFrameMixin`  `LowerBlackBar`  `MAP_AREA_LABEL_TYPE`  `MARBLE_MATERIAL_TEXT_COLOR`  `MARBLE_MATERIAL_TITLETEXT_COLOR`
- `MATERIAL_TEXT_COLOR_TABLE`  `MATERIAL_TITLETEXT_COLOR_TABLE`  `MODELFRAME_UI_CAMERA_POSITION`  `MODELFRAME_UI_CAMERA_TARGET`  `MODEL_SCENE_ACTOR_DIMENSIONS_FOR_NORMALIZATION`  `MONEY_DENOMINATION_SYMBOLS_BY_DISPLAY_TYPE`
- `MacMicrophoneAccessWarningMixin`  `MagnetismPreviewLineMixin`  `MailFont_Large`  `MailFrame`  `MailFrameBg`  `MailFrameCloseButton`
- `MailFrameInset`  `MailFrameLeftTabButton`  `MailFramePortrait`  `MailFrameRightTabButton`  `MailFrameTab1`  `MailFrameTab2`
- `MailFrameTitleText`  `MailFrameTrialError`  `MailItem1`  `MailItem1Button`  `MailItem1ButtonCOD`  `MailItem1ButtonCODBackground`
- `MailItem1ButtonCount`  `MailItem1ButtonIcon`  `MailItem1ButtonIconBorder`  `MailItem1ButtonSlot`  `MailItem1ExpireTime`  `MailItem1Sender`
- `MailItem1Subject`  `MailItem2`  `MailItem2Button`  `MailItem2ButtonCOD`  `MailItem2ButtonCODBackground`  `MailItem2ButtonCount`
- `MailItem2ButtonIcon`  `MailItem2ButtonIconBorder`  `MailItem2ButtonSlot`  `MailItem2ExpireTime`  `MailItem2Sender`  `MailItem2Subject`
- `MailItem3`  `MailItem3Button`  `MailItem3ButtonCOD`  `MailItem3ButtonCODBackground`  `MailItem3ButtonCount`  `MailItem3ButtonIcon`
- `MailItem3ButtonIconBorder`  `MailItem3ButtonSlot`  `MailItem3ExpireTime`  `MailItem3Sender`  `MailItem3Subject`  `MailItem4`
- `MailItem4Button`  `MailItem4ButtonCOD`  `MailItem4ButtonCODBackground`  `MailItem4ButtonCount`  `MailItem4ButtonIcon`  `MailItem4ButtonIconBorder`
- `MailItem4ButtonSlot`  `MailItem4ExpireTime`  `MailItem4Sender`  `MailItem4Subject`  `MailItem5`  `MailItem5Button`
- `MailItem5ButtonCOD`  `MailItem5ButtonCODBackground`  `MailItem5ButtonCount`  `MailItem5ButtonIcon`  `MailItem5ButtonIconBorder`  `MailItem5ButtonSlot`
- `MailItem5ExpireTime`  `MailItem5Sender`  `MailItem5Subject`  `MailItem6`  `MailItem6Button`  `MailItem6ButtonCOD`
- `MailItem6ButtonCODBackground`  `MailItem6ButtonCount`  `MailItem6ButtonIcon`  `MailItem6ButtonIconBorder`  `MailItem6ButtonSlot`  `MailItem6ExpireTime`
- `MailItem6Sender`  `MailItem6Subject`  `MailItem7`  `MailItem7Button`  `MailItem7ButtonCOD`  `MailItem7ButtonCODBackground`
- `MailItem7ButtonCount`  `MailItem7ButtonIcon`  `MailItem7ButtonIconBorder`  `MailItem7ButtonSlot`  `MailItem7ExpireTime`  `MailItem7Sender`
- `MailItem7Subject`  `MailMixin`  `MailTextFontNormal`  `MainActionBar`  `MainActionBarButtonContainer1`  `MainActionBarButtonContainer10`
- `MainActionBarButtonContainer11`  `MainActionBarButtonContainer12`  `MainActionBarButtonContainer2`  `MainActionBarButtonContainer3`  `MainActionBarButtonContainer4`  `MainActionBarButtonContainer5`
- `MainActionBarButtonContainer6`  `MainActionBarButtonContainer7`  `MainActionBarButtonContainer8`  `MainActionBarButtonContainer9`  `MainActionBarDownButtonMixin`  `MainActionBarMixin`
- `MainActionBarSwappableButtonMixin`  `MainActionBarUpButtonMixin`  `MainHelpPlateButtonMixin`  `MainMenuBarBackpackButton`  `MainMenuBarBackpackButtonCount`  `MainMenuBarBackpackButtonIconTexture`
- `MainMenuBarBackpackButtonNormalTexture`  `MainMenuBarBackpackButtonSearchOverlay`  `MainMenuBarBackpackButtonStock`  `MainMenuBarBackpackMixin`  `MainMenuBarBagManager`  `MainMenuBarEndCapMixin`
- `MainMenuBarMicroButtonMixin`  `MainMenuBarVehicleLeaveButton`  `MainMenuBarVehicleLeaveButtonMixin`  `MainMenuFrameMixin`  `MainMenuMicroButton`  `MainMenuMicroButtonMixin`
- `MainStatusTrackingBarContainer`  `MajorFactionButtonLockedStateMixin`  `MajorFactionButtonMixin`  `MajorFactionButtonUnlockedStateMixin`  `MajorFactionCelebrationBannerMixin`  `MajorFactionListMixin`
- `MajorFactionRenownProgressBarMixin`  `MajorFactionRenownRewardMixin`  `MajorFactionUnlockToast`  `MajorFactionUnlockToastMixin`  `MajorFactionWatchFactionButtonMixin`  `MajorFactionsRenownToast`
- `MajorFactionsRenownToastMixin`  `ManaAlternatePowerMixin`  `ManagedFrameContainerMixin`  `ManagedFrameMixin`  `ManagedLayoutFrameMixin`  `ManagedScrollBarVisibilityBehaviorMixin`
- `MapCanvasDataProviderMixin`  `MapCanvasDetailLayerMixin`  `MapCanvasMixin`  `MapCanvasPinFrameLevelsManagerMixin`  `MapCanvasPinMixin`  `MapCanvasScrollControllerMixin`
- `MapCanvasSecureUtil`  `MapExplorationDataProviderMixin`  `MapExplorationPinMixin`  `MapHighlightDataProviderMixin`  `MapHighlightPinMixin`  `MapLegendButtonMixin`
- `MapLegendData`  `MapLegendMixin`  `MapLegendPinDefinitions`  `MapLegendScrollFrame`  `MapLinkDataProviderMixin`  `MapLinkPinMixin`
- `MapPinAnimatedHighlightMixin`  `MapPinHighlightAnimType`  `MapPinHighlightType`  `MapPinPingDriverAnimationMixin`  `MapPinPingMixin`  `MapPinTags`
- `MapQuestInfoRewardsFrame`  `MapQuestInfoRewardsFrameIconTexture`  `MapQuestInfoRewardsFramePoints`  `MapQuestInfoRewardsFrameQuestInfoItem1`  `MapQuestInfoRewardsFrameQuestInfoItem1IconTexture`  `MapQuestInfoRewardsFrameSkillPointBg`
- `MapQuestInfoRewardsFrameSkillPointBgGlow`  `MapUtil`  `MarchingAntsMixin`  `MasterLooterFrame`  `MasterLooterFrameBg`  `MasterLooterFrameTitleText`
- `MasterLooterFrameTopTileStreaks`  `MatchmakingQueueFrameMixin`  `MathUtil`  `MawBuffMixin`  `MawBuffsContainerMixin`  `MawBuffsListMixin`
- `MaximizeMinimizeButtonFrameMixin`  `Menu`  `MenuCloseReason`  `MenuConstants`  `MenuInputContext`  `MenuMixin`
- `MenuProxyMixin`  `MenuResponse`  `MenuStyle1Mixin`  `MenuStyle2Mixin`  `MenuStyleMixin`  `MenuTemplates`
- `MenuUtil`  `MenuVariants`  `MerchantBuyBackItem`  `MerchantBuyBackItemItemButton`  `MerchantBuyBackItemItemButtonCount`  `MerchantBuyBackItemItemButtonIconTexture`
- `MerchantBuyBackItemItemButtonNormalTexture`  `MerchantBuyBackItemItemButtonSearchOverlay`  `MerchantBuyBackItemItemButtonStock`  `MerchantBuyBackItemMoneyFrame`  `MerchantBuyBackItemMoneyFrameCopperButton`  `MerchantBuyBackItemMoneyFrameCopperButtonText`
- `MerchantBuyBackItemMoneyFrameGoldButton`  `MerchantBuyBackItemMoneyFrameGoldButtonText`  `MerchantBuyBackItemMoneyFrameSilverButton`  `MerchantBuyBackItemMoneyFrameSilverButtonText`  `MerchantBuyBackItemMoneyFrameTrialErrorButton`  `MerchantBuyBackItemName`
- `MerchantBuyBackItemNameFrame`  `MerchantBuyBackItemSlotTexture`  `MerchantExtraCurrencyBg`  `MerchantExtraCurrencyBgLeft`  `MerchantExtraCurrencyBgMiddle`  `MerchantExtraCurrencyBgRight`
- `MerchantExtraCurrencyInset`  `MerchantFrame`  `MerchantFrameBg`  `MerchantFrameBottomLeftBorder`  `MerchantFrameCloseButton`  `MerchantFrameInset`
- `MerchantFramePortrait`  `MerchantFrameTab1`  `MerchantFrameTab2`  `MerchantFrameTabIndicators`  `MerchantFrameTabIndicatorsLeftTabButton`  `MerchantFrameTabIndicatorsRightTabButton`
- `MerchantFrameTitleText`  `MerchantGuildBankRepairButton`  `MerchantItem1`  `MerchantItem10`  `MerchantItem10AltCurrencyFrame`  `MerchantItem10AltCurrencyFrameItem1`
- `MerchantItem10AltCurrencyFrameItem1Text`  `MerchantItem10AltCurrencyFrameItem1Texture`  `MerchantItem10AltCurrencyFrameItem2`  `MerchantItem10AltCurrencyFrameItem2Text`  `MerchantItem10AltCurrencyFrameItem2Texture`  `MerchantItem10AltCurrencyFrameItem3`
- `MerchantItem10AltCurrencyFrameItem3Text`  `MerchantItem10AltCurrencyFrameItem3Texture`  `MerchantItem10ItemButton`  `MerchantItem10ItemButtonCount`  `MerchantItem10ItemButtonIconTexture`  `MerchantItem10ItemButtonNormalTexture`
- `MerchantItem10ItemButtonSearchOverlay`  `MerchantItem10ItemButtonStock`  `MerchantItem10MoneyFrame`  `MerchantItem10MoneyFrameCopperButton`  `MerchantItem10MoneyFrameCopperButtonText`  `MerchantItem10MoneyFrameGoldButton`
- `MerchantItem10MoneyFrameGoldButtonText`  `MerchantItem10MoneyFrameSilverButton`  `MerchantItem10MoneyFrameSilverButtonText`  `MerchantItem10MoneyFrameTrialErrorButton`  `MerchantItem10Name`  `MerchantItem10NameFrame`
- `MerchantItem10SlotTexture`  `MerchantItem11`  `MerchantItem11AltCurrencyFrame`  `MerchantItem11AltCurrencyFrameItem1`  `MerchantItem11AltCurrencyFrameItem1Text`  `MerchantItem11AltCurrencyFrameItem1Texture`
- `MerchantItem11AltCurrencyFrameItem2`  `MerchantItem11AltCurrencyFrameItem2Text`  `MerchantItem11AltCurrencyFrameItem2Texture`  `MerchantItem11AltCurrencyFrameItem3`  `MerchantItem11AltCurrencyFrameItem3Text`  `MerchantItem11AltCurrencyFrameItem3Texture`
- `MerchantItem11ItemButton`  `MerchantItem11ItemButtonCount`  `MerchantItem11ItemButtonIconTexture`  `MerchantItem11ItemButtonNormalTexture`  `MerchantItem11ItemButtonSearchOverlay`  `MerchantItem11ItemButtonStock`
- `MerchantItem11MoneyFrame`  `MerchantItem11MoneyFrameCopperButton`  `MerchantItem11MoneyFrameCopperButtonText`  `MerchantItem11MoneyFrameGoldButton`  `MerchantItem11MoneyFrameGoldButtonText`  `MerchantItem11MoneyFrameSilverButton`
- `MerchantItem11MoneyFrameSilverButtonText`  `MerchantItem11MoneyFrameTrialErrorButton`  `MerchantItem11Name`  `MerchantItem11NameFrame`  `MerchantItem11SlotTexture`  `MerchantItem12`
- `MerchantItem12AltCurrencyFrame`  `MerchantItem12AltCurrencyFrameItem1`  `MerchantItem12AltCurrencyFrameItem1Text`  `MerchantItem12AltCurrencyFrameItem1Texture`  `MerchantItem12AltCurrencyFrameItem2`  `MerchantItem12AltCurrencyFrameItem2Text`
- `MerchantItem12AltCurrencyFrameItem2Texture`  `MerchantItem12AltCurrencyFrameItem3`  `MerchantItem12AltCurrencyFrameItem3Text`  `MerchantItem12AltCurrencyFrameItem3Texture`  `MerchantItem12ItemButton`  `MerchantItem12ItemButtonCount`
- `MerchantItem12ItemButtonIconTexture`  `MerchantItem12ItemButtonNormalTexture`  `MerchantItem12ItemButtonSearchOverlay`  `MerchantItem12ItemButtonStock`  `MerchantItem12MoneyFrame`  `MerchantItem12MoneyFrameCopperButton`
- `MerchantItem12MoneyFrameCopperButtonText`  `MerchantItem12MoneyFrameGoldButton`  `MerchantItem12MoneyFrameGoldButtonText`  `MerchantItem12MoneyFrameSilverButton`  `MerchantItem12MoneyFrameSilverButtonText`  `MerchantItem12MoneyFrameTrialErrorButton`
- `MerchantItem12Name`  `MerchantItem12NameFrame`  `MerchantItem12SlotTexture`  `MerchantItem1AltCurrencyFrame`  `MerchantItem1AltCurrencyFrameItem1`  `MerchantItem1AltCurrencyFrameItem1Text`
- `MerchantItem1AltCurrencyFrameItem1Texture`  `MerchantItem1AltCurrencyFrameItem2`  `MerchantItem1AltCurrencyFrameItem2Text`  `MerchantItem1AltCurrencyFrameItem2Texture`  `MerchantItem1AltCurrencyFrameItem3`  `MerchantItem1AltCurrencyFrameItem3Text`
- `MerchantItem1AltCurrencyFrameItem3Texture`  `MerchantItem1ItemButton`  `MerchantItem1ItemButtonCount`  `MerchantItem1ItemButtonIconTexture`  `MerchantItem1ItemButtonNormalTexture`  `MerchantItem1ItemButtonSearchOverlay`
- `MerchantItem1ItemButtonStock`  `MerchantItem1MoneyFrame`  `MerchantItem1MoneyFrameCopperButton`  `MerchantItem1MoneyFrameCopperButtonText`  `MerchantItem1MoneyFrameGoldButton`  `MerchantItem1MoneyFrameGoldButtonText`
- `MerchantItem1MoneyFrameSilverButton`  `MerchantItem1MoneyFrameSilverButtonText`  `MerchantItem1MoneyFrameTrialErrorButton`  `MerchantItem1Name`  `MerchantItem1NameFrame`  `MerchantItem1SlotTexture`
- `MerchantItem2`  `MerchantItem2AltCurrencyFrame`  `MerchantItem2AltCurrencyFrameItem1`  `MerchantItem2AltCurrencyFrameItem1Text`  `MerchantItem2AltCurrencyFrameItem1Texture`  `MerchantItem2AltCurrencyFrameItem2`
- `MerchantItem2AltCurrencyFrameItem2Text`  `MerchantItem2AltCurrencyFrameItem2Texture`  `MerchantItem2AltCurrencyFrameItem3`  `MerchantItem2AltCurrencyFrameItem3Text`  `MerchantItem2AltCurrencyFrameItem3Texture`  `MerchantItem2ItemButton`
- `MerchantItem2ItemButtonCount`  `MerchantItem2ItemButtonIconTexture`  `MerchantItem2ItemButtonNormalTexture`  `MerchantItem2ItemButtonSearchOverlay`  `MerchantItem2ItemButtonStock`  `MerchantItem2MoneyFrame`
- `MerchantItem2MoneyFrameCopperButton`  `MerchantItem2MoneyFrameCopperButtonText`  `MerchantItem2MoneyFrameGoldButton`  `MerchantItem2MoneyFrameGoldButtonText`  `MerchantItem2MoneyFrameSilverButton`  `MerchantItem2MoneyFrameSilverButtonText`
- `MerchantItem2MoneyFrameTrialErrorButton`  `MerchantItem2Name`  `MerchantItem2NameFrame`  `MerchantItem2SlotTexture`  `MerchantItem3`  `MerchantItem3AltCurrencyFrame`
- `MerchantItem3AltCurrencyFrameItem1`  `MerchantItem3AltCurrencyFrameItem1Text`  `MerchantItem3AltCurrencyFrameItem1Texture`  `MerchantItem3AltCurrencyFrameItem2`  `MerchantItem3AltCurrencyFrameItem2Text`  `MerchantItem3AltCurrencyFrameItem2Texture`
- `MerchantItem3AltCurrencyFrameItem3`  `MerchantItem3AltCurrencyFrameItem3Text`  `MerchantItem3AltCurrencyFrameItem3Texture`  `MerchantItem3ItemButton`  `MerchantItem3ItemButtonCount`  `MerchantItem3ItemButtonIconTexture`
- `MerchantItem3ItemButtonNormalTexture`  `MerchantItem3ItemButtonSearchOverlay`  `MerchantItem3ItemButtonStock`  `MerchantItem3MoneyFrame`  `MerchantItem3MoneyFrameCopperButton`  `MerchantItem3MoneyFrameCopperButtonText`
- `MerchantItem3MoneyFrameGoldButton`  `MerchantItem3MoneyFrameGoldButtonText`  `MerchantItem3MoneyFrameSilverButton`  `MerchantItem3MoneyFrameSilverButtonText`  `MerchantItem3MoneyFrameTrialErrorButton`  `MerchantItem3Name`
- `MerchantItem3NameFrame`  `MerchantItem3SlotTexture`  `MerchantItem4`  `MerchantItem4AltCurrencyFrame`  `MerchantItem4AltCurrencyFrameItem1`  `MerchantItem4AltCurrencyFrameItem1Text`
- `MerchantItem4AltCurrencyFrameItem1Texture`  `MerchantItem4AltCurrencyFrameItem2`  `MerchantItem4AltCurrencyFrameItem2Text`  `MerchantItem4AltCurrencyFrameItem2Texture`  `MerchantItem4AltCurrencyFrameItem3`  `MerchantItem4AltCurrencyFrameItem3Text`
- `MerchantItem4AltCurrencyFrameItem3Texture`  `MerchantItem4ItemButton`  `MerchantItem4ItemButtonCount`  `MerchantItem4ItemButtonIconTexture`  `MerchantItem4ItemButtonNormalTexture`  `MerchantItem4ItemButtonSearchOverlay`
- `MerchantItem4ItemButtonStock`  `MerchantItem4MoneyFrame`  `MerchantItem4MoneyFrameCopperButton`  `MerchantItem4MoneyFrameCopperButtonText`  `MerchantItem4MoneyFrameGoldButton`  `MerchantItem4MoneyFrameGoldButtonText`
- `MerchantItem4MoneyFrameSilverButton`  `MerchantItem4MoneyFrameSilverButtonText`  `MerchantItem4MoneyFrameTrialErrorButton`  `MerchantItem4Name`  `MerchantItem4NameFrame`  `MerchantItem4SlotTexture`
- `MerchantItem5`  `MerchantItem5AltCurrencyFrame`  `MerchantItem5AltCurrencyFrameItem1`  `MerchantItem5AltCurrencyFrameItem1Text`  `MerchantItem5AltCurrencyFrameItem1Texture`  `MerchantItem5AltCurrencyFrameItem2`
- `MerchantItem5AltCurrencyFrameItem2Text`  `MerchantItem5AltCurrencyFrameItem2Texture`  `MerchantItem5AltCurrencyFrameItem3`  `MerchantItem5AltCurrencyFrameItem3Text`  `MerchantItem5AltCurrencyFrameItem3Texture`  `MerchantItem5ItemButton`
- `MerchantItem5ItemButtonCount`  `MerchantItem5ItemButtonIconTexture`  `MerchantItem5ItemButtonNormalTexture`  `MerchantItem5ItemButtonSearchOverlay`  `MerchantItem5ItemButtonStock`  `MerchantItem5MoneyFrame`
- `MerchantItem5MoneyFrameCopperButton`  `MerchantItem5MoneyFrameCopperButtonText`  `MerchantItem5MoneyFrameGoldButton`  `MerchantItem5MoneyFrameGoldButtonText`  `MerchantItem5MoneyFrameSilverButton`  `MerchantItem5MoneyFrameSilverButtonText`
- `MerchantItem5MoneyFrameTrialErrorButton`  `MerchantItem5Name`  `MerchantItem5NameFrame`  `MerchantItem5SlotTexture`  `MerchantItem6`  `MerchantItem6AltCurrencyFrame`
- `MerchantItem6AltCurrencyFrameItem1`  `MerchantItem6AltCurrencyFrameItem1Text`  `MerchantItem6AltCurrencyFrameItem1Texture`  `MerchantItem6AltCurrencyFrameItem2`  `MerchantItem6AltCurrencyFrameItem2Text`  `MerchantItem6AltCurrencyFrameItem2Texture`
- `MerchantItem6AltCurrencyFrameItem3`  `MerchantItem6AltCurrencyFrameItem3Text`  `MerchantItem6AltCurrencyFrameItem3Texture`  `MerchantItem6ItemButton`  `MerchantItem6ItemButtonCount`  `MerchantItem6ItemButtonIconTexture`
- `MerchantItem6ItemButtonNormalTexture`  `MerchantItem6ItemButtonSearchOverlay`  `MerchantItem6ItemButtonStock`  `MerchantItem6MoneyFrame`  `MerchantItem6MoneyFrameCopperButton`  `MerchantItem6MoneyFrameCopperButtonText`
- `MerchantItem6MoneyFrameGoldButton`  `MerchantItem6MoneyFrameGoldButtonText`  `MerchantItem6MoneyFrameSilverButton`  `MerchantItem6MoneyFrameSilverButtonText`  `MerchantItem6MoneyFrameTrialErrorButton`  `MerchantItem6Name`
- `MerchantItem6NameFrame`  `MerchantItem6SlotTexture`  `MerchantItem7`  `MerchantItem7AltCurrencyFrame`  `MerchantItem7AltCurrencyFrameItem1`  `MerchantItem7AltCurrencyFrameItem1Text`
- `MerchantItem7AltCurrencyFrameItem1Texture`  `MerchantItem7AltCurrencyFrameItem2`  `MerchantItem7AltCurrencyFrameItem2Text`  `MerchantItem7AltCurrencyFrameItem2Texture`  `MerchantItem7AltCurrencyFrameItem3`  `MerchantItem7AltCurrencyFrameItem3Text`
- `MerchantItem7AltCurrencyFrameItem3Texture`  `MerchantItem7ItemButton`  `MerchantItem7ItemButtonCount`  `MerchantItem7ItemButtonIconTexture`  `MerchantItem7ItemButtonNormalTexture`  `MerchantItem7ItemButtonSearchOverlay`
- `MerchantItem7ItemButtonStock`  `MerchantItem7MoneyFrame`  `MerchantItem7MoneyFrameCopperButton`  `MerchantItem7MoneyFrameCopperButtonText`  `MerchantItem7MoneyFrameGoldButton`  `MerchantItem7MoneyFrameGoldButtonText`
- `MerchantItem7MoneyFrameSilverButton`  `MerchantItem7MoneyFrameSilverButtonText`  `MerchantItem7MoneyFrameTrialErrorButton`  `MerchantItem7Name`  `MerchantItem7NameFrame`  `MerchantItem7SlotTexture`
- `MerchantItem8`  `MerchantItem8AltCurrencyFrame`  `MerchantItem8AltCurrencyFrameItem1`  `MerchantItem8AltCurrencyFrameItem1Text`  `MerchantItem8AltCurrencyFrameItem1Texture`  `MerchantItem8AltCurrencyFrameItem2`
- `MerchantItem8AltCurrencyFrameItem2Text`  `MerchantItem8AltCurrencyFrameItem2Texture`  `MerchantItem8AltCurrencyFrameItem3`  `MerchantItem8AltCurrencyFrameItem3Text`  `MerchantItem8AltCurrencyFrameItem3Texture`  `MerchantItem8ItemButton`
- `MerchantItem8ItemButtonCount`  `MerchantItem8ItemButtonIconTexture`  `MerchantItem8ItemButtonNormalTexture`  `MerchantItem8ItemButtonSearchOverlay`  `MerchantItem8ItemButtonStock`  `MerchantItem8MoneyFrame`
- `MerchantItem8MoneyFrameCopperButton`  `MerchantItem8MoneyFrameCopperButtonText`  `MerchantItem8MoneyFrameGoldButton`  `MerchantItem8MoneyFrameGoldButtonText`  `MerchantItem8MoneyFrameSilverButton`  `MerchantItem8MoneyFrameSilverButtonText`
- `MerchantItem8MoneyFrameTrialErrorButton`  `MerchantItem8Name`  `MerchantItem8NameFrame`  `MerchantItem8SlotTexture`  `MerchantItem9`  `MerchantItem9AltCurrencyFrame`
- `MerchantItem9AltCurrencyFrameItem1`  `MerchantItem9AltCurrencyFrameItem1Text`  `MerchantItem9AltCurrencyFrameItem1Texture`  `MerchantItem9AltCurrencyFrameItem2`  `MerchantItem9AltCurrencyFrameItem2Text`  `MerchantItem9AltCurrencyFrameItem2Texture`
- `MerchantItem9AltCurrencyFrameItem3`  `MerchantItem9AltCurrencyFrameItem3Text`  `MerchantItem9AltCurrencyFrameItem3Texture`  `MerchantItem9ItemButton`  `MerchantItem9ItemButtonCount`  `MerchantItem9ItemButtonIconTexture`
- `MerchantItem9ItemButtonNormalTexture`  `MerchantItem9ItemButtonSearchOverlay`  `MerchantItem9ItemButtonStock`  `MerchantItem9MoneyFrame`  `MerchantItem9MoneyFrameCopperButton`  `MerchantItem9MoneyFrameCopperButtonText`
- `MerchantItem9MoneyFrameGoldButton`  `MerchantItem9MoneyFrameGoldButtonText`  `MerchantItem9MoneyFrameSilverButton`  `MerchantItem9MoneyFrameSilverButtonText`  `MerchantItem9MoneyFrameTrialErrorButton`  `MerchantItem9Name`
- `MerchantItem9NameFrame`  `MerchantItem9SlotTexture`  `MerchantMoneyBg`  `MerchantMoneyBgLeft`  `MerchantMoneyBgMiddle`  `MerchantMoneyBgRight`
- `MerchantMoneyFrame`  `MerchantMoneyFrameCopperButton`  `MerchantMoneyFrameCopperButtonText`  `MerchantMoneyFrameGoldButton`  `MerchantMoneyFrameGoldButtonText`  `MerchantMoneyFrameSilverButton`
- `MerchantMoneyFrameSilverButtonText`  `MerchantMoneyFrameTrialErrorButton`  `MerchantMoneyInset`  `MerchantNextPageButton`  `MerchantPageText`  `MerchantPageTurnIndicatorLeft`
- `MerchantPageTurnIndicatorRight`  `MerchantPrevPageButton`  `MerchantRepairAllButton`  `MerchantRepairItemButton`  `MerchantSellAllJunkButton`  `MessageFrameScrollButtonConstants`
- `MessageFrameScrollButtonMixin`  `MicroButtonAndBagsBar`  `MicroButtonFrameMixin`  `MicroMenu`  `MicroMenuContainer`  `MicroMenuContainerMixin`
- `MicroMenuMixin`  `MicroMenuUtil`  `MiniMapCraftingOrderFrameMixin`  `MiniMapMailFrameMixin`  `MiniMapMailIcon`  `MiniMapTrackingButtonMixin`
- `MinimalScrollBarStepperScriptsMixin`  `MinimalScrollBarThumbScriptsMixin`  `MinimalSliderMixin`  `MinimalSliderWithSteppersMixin`  `MinimalTabMixin`  `Minimap`
- `MinimapBackdrop`  `MinimapCluster`  `MinimapClusterMixin`  `MinimapCompassTexture`  `MinimapCompassTextureUnderlay`  `MinimapConstants`
- `MinimapMailAnimMixin`  `MinimapMixin`  `MinimapPlayerCoordsMixin`  `MinimapPulseLock`  `MinimapUtil`  `MinimapZoneText`
- `MinimapZoneTextButtonMixin`  `MinimapZoomInButtonMixin`  `MinimapZoomOutButtonMixin`  `MirrorTimerAtlas`  `MirrorTimerContainer`  `MirrorTimerContainerMixin`
- `MirrorTimerMixin`  `MissionCombatTextFontOutline`  `MixinUtil`  `ModelControlButtonMixin`  `ModelControlFrameMixin`  `ModelControlPanButtonMixin`
- `ModelControlResetButtonMixin`  `ModelControlRotateButtonMixin`  `ModelControlZoomButtonMixin`  `ModelFrameMixin`  `ModelPanningFrame`  `ModelPanningFrameMixin`
- `ModelPreviewFrame`  `ModelPreviewFrameBg`  `ModelPreviewFrameBottom`  `ModelPreviewFrameBottomLeft`  `ModelPreviewFrameBottomRight`  `ModelPreviewFrameCloseButton`
- `ModelPreviewFrameCloseButtonText`  `ModelPreviewFrameInset`  `ModelPreviewFrameLeft`  `ModelPreviewFramePortrait`  `ModelPreviewFrameRight`  `ModelPreviewFrameTitleText`
- `ModelPreviewFrameTop`  `ModelPreviewFrameTopLeft`  `ModelPreviewFrameTopRight`  `ModelSceneActorMixin`  `ModelSceneControlButtonMixin`  `ModelSceneControlFrameMixin`
- `ModelSceneMixin`  `ModelSceneResetButtonMixin`  `ModelSceneUtil`  `ModelSceneZoomButtonMixin`  `ModelScenelRotateButtonMixin`  `ModifiedClickSettingMixin`
- `ModifyOrbitCameraButtonMixin`  `MoneyDenominationDisplayMixin`  `MoneyDenominationDisplayType`  `MoneyDisplayFrameMixin`  `MoneyFormatterConfigMixin`  `MoneyFormatterDisplayMode`
- `MoneyFormatterPresets`  `MoneyFormatterUtil`  `MoneyFormatterZeroDisplayMode`  `MoneyFrameEditBoxMixin`  `MoneyInputFrameMixin`  `MoneyStringConstants`
- `MoneyWonAlertSystem`  `MonthlyActivitiesObjectiveTracker`  `MonthlyActivitiesObjectiveTrackerMixin`  `MonthlyActivityAlertSystem`  `MotionSicknessFrame`  `MotionSicknessMixin`
- `MovementCategoryData`  `MovieFrame`  `MovieFrameMixin`  `MovieSubtitleFont`  `MultiBar5`  `MultiBar5Button1`
- `MultiBar5Button10`  `MultiBar5Button10Border`  `MultiBar5Button10Cooldown`  `MultiBar5Button10Count`  `MultiBar5Button10Flash`  `MultiBar5Button10HotKey`
- `MultiBar5Button10Icon`  `MultiBar5Button10Name`  `MultiBar5Button10NormalTexture`  `MultiBar5Button11`  `MultiBar5Button11Border`  `MultiBar5Button11Cooldown`
- `MultiBar5Button11Count`  `MultiBar5Button11Flash`  `MultiBar5Button11HotKey`  `MultiBar5Button11Icon`  `MultiBar5Button11Name`  `MultiBar5Button11NormalTexture`
- `MultiBar5Button12`  `MultiBar5Button12Border`  `MultiBar5Button12Cooldown`  `MultiBar5Button12Count`  `MultiBar5Button12Flash`  `MultiBar5Button12HotKey`
- `MultiBar5Button12Icon`  `MultiBar5Button12Name`  `MultiBar5Button12NormalTexture`  `MultiBar5Button1Border`  `MultiBar5Button1Cooldown`  `MultiBar5Button1Count`
- `MultiBar5Button1Flash`  `MultiBar5Button1HotKey`  `MultiBar5Button1Icon`  `MultiBar5Button1Name`  `MultiBar5Button1NormalTexture`  `MultiBar5Button2`
- `MultiBar5Button2Border`  `MultiBar5Button2Cooldown`  `MultiBar5Button2Count`  `MultiBar5Button2Flash`  `MultiBar5Button2HotKey`  `MultiBar5Button2Icon`
- `MultiBar5Button2Name`  `MultiBar5Button2NormalTexture`  `MultiBar5Button3`  `MultiBar5Button3Border`  `MultiBar5Button3Cooldown`  `MultiBar5Button3Count`
- `MultiBar5Button3Flash`  `MultiBar5Button3HotKey`  `MultiBar5Button3Icon`  `MultiBar5Button3Name`  `MultiBar5Button3NormalTexture`  `MultiBar5Button4`
- `MultiBar5Button4Border`  `MultiBar5Button4Cooldown`  `MultiBar5Button4Count`  `MultiBar5Button4Flash`  `MultiBar5Button4HotKey`  `MultiBar5Button4Icon`
- `MultiBar5Button4Name`  `MultiBar5Button4NormalTexture`  `MultiBar5Button5`  `MultiBar5Button5Border`  `MultiBar5Button5Cooldown`  `MultiBar5Button5Count`
- `MultiBar5Button5Flash`  `MultiBar5Button5HotKey`  `MultiBar5Button5Icon`  `MultiBar5Button5Name`  `MultiBar5Button5NormalTexture`  `MultiBar5Button6`
- `MultiBar5Button6Border`  `MultiBar5Button6Cooldown`  `MultiBar5Button6Count`  `MultiBar5Button6Flash`  `MultiBar5Button6HotKey`  `MultiBar5Button6Icon`
- `MultiBar5Button6Name`  `MultiBar5Button6NormalTexture`  `MultiBar5Button7`  `MultiBar5Button7Border`  `MultiBar5Button7Cooldown`  `MultiBar5Button7Count`
- `MultiBar5Button7Flash`  `MultiBar5Button7HotKey`  `MultiBar5Button7Icon`  `MultiBar5Button7Name`  `MultiBar5Button7NormalTexture`  `MultiBar5Button8`
- `MultiBar5Button8Border`  `MultiBar5Button8Cooldown`  `MultiBar5Button8Count`  `MultiBar5Button8Flash`  `MultiBar5Button8HotKey`  `MultiBar5Button8Icon`
- `MultiBar5Button8Name`  `MultiBar5Button8NormalTexture`  `MultiBar5Button9`  `MultiBar5Button9Border`  `MultiBar5Button9Cooldown`  `MultiBar5Button9Count`
- `MultiBar5Button9Flash`  `MultiBar5Button9HotKey`  `MultiBar5Button9Icon`  `MultiBar5Button9Name`  `MultiBar5Button9NormalTexture`  `MultiBar5ButtonContainer1`
- `MultiBar5ButtonContainer10`  `MultiBar5ButtonContainer11`  `MultiBar5ButtonContainer12`  `MultiBar5ButtonContainer2`  `MultiBar5ButtonContainer3`  `MultiBar5ButtonContainer4`
- `MultiBar5ButtonContainer5`  `MultiBar5ButtonContainer6`  `MultiBar5ButtonContainer7`  `MultiBar5ButtonContainer8`  `MultiBar5ButtonContainer9`  `MultiBar6`
- `MultiBar6Button1`  `MultiBar6Button10`  `MultiBar6Button10Border`  `MultiBar6Button10Cooldown`  `MultiBar6Button10Count`  `MultiBar6Button10Flash`
- `MultiBar6Button10HotKey`  `MultiBar6Button10Icon`  `MultiBar6Button10Name`  `MultiBar6Button10NormalTexture`  `MultiBar6Button11`  `MultiBar6Button11Border`
- `MultiBar6Button11Cooldown`  `MultiBar6Button11Count`  `MultiBar6Button11Flash`  `MultiBar6Button11HotKey`  `MultiBar6Button11Icon`  `MultiBar6Button11Name`
- `MultiBar6Button11NormalTexture`  `MultiBar6Button12`  `MultiBar6Button12Border`  `MultiBar6Button12Cooldown`  `MultiBar6Button12Count`  `MultiBar6Button12Flash`
- `MultiBar6Button12HotKey`  `MultiBar6Button12Icon`  `MultiBar6Button12Name`  `MultiBar6Button12NormalTexture`  `MultiBar6Button1Border`  `MultiBar6Button1Cooldown`
- `MultiBar6Button1Count`  `MultiBar6Button1Flash`  `MultiBar6Button1HotKey`  `MultiBar6Button1Icon`  `MultiBar6Button1Name`  `MultiBar6Button1NormalTexture`
- `MultiBar6Button2`  `MultiBar6Button2Border`  `MultiBar6Button2Cooldown`  `MultiBar6Button2Count`  `MultiBar6Button2Flash`  `MultiBar6Button2HotKey`
- `MultiBar6Button2Icon`  `MultiBar6Button2Name`  `MultiBar6Button2NormalTexture`  `MultiBar6Button3`  `MultiBar6Button3Border`  `MultiBar6Button3Cooldown`
- `MultiBar6Button3Count`  `MultiBar6Button3Flash`  `MultiBar6Button3HotKey`  `MultiBar6Button3Icon`  `MultiBar6Button3Name`  `MultiBar6Button3NormalTexture`
- `MultiBar6Button4`  `MultiBar6Button4Border`  `MultiBar6Button4Cooldown`  `MultiBar6Button4Count`  `MultiBar6Button4Flash`  `MultiBar6Button4HotKey`
- `MultiBar6Button4Icon`  `MultiBar6Button4Name`  `MultiBar6Button4NormalTexture`  `MultiBar6Button5`  `MultiBar6Button5Border`  `MultiBar6Button5Cooldown`
- `MultiBar6Button5Count`  `MultiBar6Button5Flash`  `MultiBar6Button5HotKey`  `MultiBar6Button5Icon`  `MultiBar6Button5Name`  `MultiBar6Button5NormalTexture`
- `MultiBar6Button6`  `MultiBar6Button6Border`  `MultiBar6Button6Cooldown`  `MultiBar6Button6Count`  `MultiBar6Button6Flash`  `MultiBar6Button6HotKey`
- `MultiBar6Button6Icon`  `MultiBar6Button6Name`  `MultiBar6Button6NormalTexture`  `MultiBar6Button7`  `MultiBar6Button7Border`  `MultiBar6Button7Cooldown`
- `MultiBar6Button7Count`  `MultiBar6Button7Flash`  `MultiBar6Button7HotKey`  `MultiBar6Button7Icon`  `MultiBar6Button7Name`  `MultiBar6Button7NormalTexture`
- `MultiBar6Button8`  `MultiBar6Button8Border`  `MultiBar6Button8Cooldown`  `MultiBar6Button8Count`  `MultiBar6Button8Flash`  `MultiBar6Button8HotKey`
- `MultiBar6Button8Icon`  `MultiBar6Button8Name`  `MultiBar6Button8NormalTexture`  `MultiBar6Button9`  `MultiBar6Button9Border`  `MultiBar6Button9Cooldown`
- `MultiBar6Button9Count`  `MultiBar6Button9Flash`  `MultiBar6Button9HotKey`  `MultiBar6Button9Icon`  `MultiBar6Button9Name`  `MultiBar6Button9NormalTexture`
- `MultiBar6ButtonContainer1`  `MultiBar6ButtonContainer10`  `MultiBar6ButtonContainer11`  `MultiBar6ButtonContainer12`  `MultiBar6ButtonContainer2`  `MultiBar6ButtonContainer3`
- `MultiBar6ButtonContainer4`  `MultiBar6ButtonContainer5`  `MultiBar6ButtonContainer6`  `MultiBar6ButtonContainer7`  `MultiBar6ButtonContainer8`  `MultiBar6ButtonContainer9`
- `MultiBar7`  `MultiBar7Button1`  `MultiBar7Button10`  `MultiBar7Button10Border`  `MultiBar7Button10Cooldown`  `MultiBar7Button10Count`
- `MultiBar7Button10Flash`  `MultiBar7Button10HotKey`  `MultiBar7Button10Icon`  `MultiBar7Button10Name`  `MultiBar7Button10NormalTexture`  `MultiBar7Button11`
- `MultiBar7Button11Border`  `MultiBar7Button11Cooldown`  `MultiBar7Button11Count`  `MultiBar7Button11Flash`  `MultiBar7Button11HotKey`  `MultiBar7Button11Icon`
- `MultiBar7Button11Name`  `MultiBar7Button11NormalTexture`  `MultiBar7Button12`  `MultiBar7Button12Border`  `MultiBar7Button12Cooldown`  `MultiBar7Button12Count`
- `MultiBar7Button12Flash`  `MultiBar7Button12HotKey`  `MultiBar7Button12Icon`  `MultiBar7Button12Name`  `MultiBar7Button12NormalTexture`  `MultiBar7Button1Border`
- `MultiBar7Button1Cooldown`  `MultiBar7Button1Count`  `MultiBar7Button1Flash`  `MultiBar7Button1HotKey`  `MultiBar7Button1Icon`  `MultiBar7Button1Name`
- `MultiBar7Button1NormalTexture`  `MultiBar7Button2`  `MultiBar7Button2Border`  `MultiBar7Button2Cooldown`  `MultiBar7Button2Count`  `MultiBar7Button2Flash`
- `MultiBar7Button2HotKey`  `MultiBar7Button2Icon`  `MultiBar7Button2Name`  `MultiBar7Button2NormalTexture`  `MultiBar7Button3`  `MultiBar7Button3Border`
- `MultiBar7Button3Cooldown`  `MultiBar7Button3Count`  `MultiBar7Button3Flash`  `MultiBar7Button3HotKey`  `MultiBar7Button3Icon`  `MultiBar7Button3Name`
- `MultiBar7Button3NormalTexture`  `MultiBar7Button4`  `MultiBar7Button4Border`  `MultiBar7Button4Cooldown`  `MultiBar7Button4Count`  `MultiBar7Button4Flash`
- `MultiBar7Button4HotKey`  `MultiBar7Button4Icon`  `MultiBar7Button4Name`  `MultiBar7Button4NormalTexture`  `MultiBar7Button5`  `MultiBar7Button5Border`
- `MultiBar7Button5Cooldown`  `MultiBar7Button5Count`  `MultiBar7Button5Flash`  `MultiBar7Button5HotKey`  `MultiBar7Button5Icon`  `MultiBar7Button5Name`
- `MultiBar7Button5NormalTexture`  `MultiBar7Button6`  `MultiBar7Button6Border`  `MultiBar7Button6Cooldown`  `MultiBar7Button6Count`  `MultiBar7Button6Flash`
- `MultiBar7Button6HotKey`  `MultiBar7Button6Icon`  `MultiBar7Button6Name`  `MultiBar7Button6NormalTexture`  `MultiBar7Button7`  `MultiBar7Button7Border`
- `MultiBar7Button7Cooldown`  `MultiBar7Button7Count`  `MultiBar7Button7Flash`  `MultiBar7Button7HotKey`  `MultiBar7Button7Icon`  `MultiBar7Button7Name`
- `MultiBar7Button7NormalTexture`  `MultiBar7Button8`  `MultiBar7Button8Border`  `MultiBar7Button8Cooldown`  `MultiBar7Button8Count`  `MultiBar7Button8Flash`
- `MultiBar7Button8HotKey`  `MultiBar7Button8Icon`  `MultiBar7Button8Name`  `MultiBar7Button8NormalTexture`  `MultiBar7Button9`  `MultiBar7Button9Border`
- `MultiBar7Button9Cooldown`  `MultiBar7Button9Count`  `MultiBar7Button9Flash`  `MultiBar7Button9HotKey`  `MultiBar7Button9Icon`  `MultiBar7Button9Name`
- `MultiBar7Button9NormalTexture`  `MultiBar7ButtonContainer1`  `MultiBar7ButtonContainer10`  `MultiBar7ButtonContainer11`  `MultiBar7ButtonContainer12`  `MultiBar7ButtonContainer2`
- `MultiBar7ButtonContainer3`  `MultiBar7ButtonContainer4`  `MultiBar7ButtonContainer5`  `MultiBar7ButtonContainer6`  `MultiBar7ButtonContainer7`  `MultiBar7ButtonContainer8`
- `MultiBar7ButtonContainer9`  `MultiBarBottomLeft`  `MultiBarBottomLeftButton1`  `MultiBarBottomLeftButton10`  `MultiBarBottomLeftButton10Border`  `MultiBarBottomLeftButton10Cooldown`
- `MultiBarBottomLeftButton10Count`  `MultiBarBottomLeftButton10Flash`  `MultiBarBottomLeftButton10HotKey`  `MultiBarBottomLeftButton10Icon`  `MultiBarBottomLeftButton10Name`  `MultiBarBottomLeftButton10NormalTexture`
- `MultiBarBottomLeftButton11`  `MultiBarBottomLeftButton11Border`  `MultiBarBottomLeftButton11Cooldown`  `MultiBarBottomLeftButton11Count`  `MultiBarBottomLeftButton11Flash`  `MultiBarBottomLeftButton11HotKey`
- `MultiBarBottomLeftButton11Icon`  `MultiBarBottomLeftButton11Name`  `MultiBarBottomLeftButton11NormalTexture`  `MultiBarBottomLeftButton12`  `MultiBarBottomLeftButton12Border`  `MultiBarBottomLeftButton12Cooldown`
- `MultiBarBottomLeftButton12Count`  `MultiBarBottomLeftButton12Flash`  `MultiBarBottomLeftButton12HotKey`  `MultiBarBottomLeftButton12Icon`  `MultiBarBottomLeftButton12Name`  `MultiBarBottomLeftButton12NormalTexture`
- `MultiBarBottomLeftButton1Border`  `MultiBarBottomLeftButton1Cooldown`  `MultiBarBottomLeftButton1Count`  `MultiBarBottomLeftButton1Flash`  `MultiBarBottomLeftButton1HotKey`  `MultiBarBottomLeftButton1Icon`
- `MultiBarBottomLeftButton1Name`  `MultiBarBottomLeftButton1NormalTexture`  `MultiBarBottomLeftButton2`  `MultiBarBottomLeftButton2Border`  `MultiBarBottomLeftButton2Cooldown`  `MultiBarBottomLeftButton2Count`
- `MultiBarBottomLeftButton2Flash`  `MultiBarBottomLeftButton2HotKey`  `MultiBarBottomLeftButton2Icon`  `MultiBarBottomLeftButton2Name`  `MultiBarBottomLeftButton2NormalTexture`  `MultiBarBottomLeftButton3`
- `MultiBarBottomLeftButton3Border`  `MultiBarBottomLeftButton3Cooldown`  `MultiBarBottomLeftButton3Count`  `MultiBarBottomLeftButton3Flash`  `MultiBarBottomLeftButton3HotKey`  `MultiBarBottomLeftButton3Icon`
- `MultiBarBottomLeftButton3Name`  `MultiBarBottomLeftButton3NormalTexture`  `MultiBarBottomLeftButton4`  `MultiBarBottomLeftButton4Border`  `MultiBarBottomLeftButton4Cooldown`  `MultiBarBottomLeftButton4Count`
- `MultiBarBottomLeftButton4Flash`  `MultiBarBottomLeftButton4HotKey`  `MultiBarBottomLeftButton4Icon`  `MultiBarBottomLeftButton4Name`  `MultiBarBottomLeftButton4NormalTexture`  `MultiBarBottomLeftButton5`
- `MultiBarBottomLeftButton5Border`  `MultiBarBottomLeftButton5Cooldown`  `MultiBarBottomLeftButton5Count`  `MultiBarBottomLeftButton5Flash`  `MultiBarBottomLeftButton5HotKey`  `MultiBarBottomLeftButton5Icon`
- `MultiBarBottomLeftButton5Name`  `MultiBarBottomLeftButton5NormalTexture`  `MultiBarBottomLeftButton6`  `MultiBarBottomLeftButton6Border`  `MultiBarBottomLeftButton6Cooldown`  `MultiBarBottomLeftButton6Count`
- `MultiBarBottomLeftButton6Flash`  `MultiBarBottomLeftButton6HotKey`  `MultiBarBottomLeftButton6Icon`  `MultiBarBottomLeftButton6Name`  `MultiBarBottomLeftButton6NormalTexture`  `MultiBarBottomLeftButton7`
- `MultiBarBottomLeftButton7Border`  `MultiBarBottomLeftButton7Cooldown`  `MultiBarBottomLeftButton7Count`  `MultiBarBottomLeftButton7Flash`  `MultiBarBottomLeftButton7HotKey`  `MultiBarBottomLeftButton7Icon`
- `MultiBarBottomLeftButton7Name`  `MultiBarBottomLeftButton7NormalTexture`  `MultiBarBottomLeftButton8`  `MultiBarBottomLeftButton8Border`  `MultiBarBottomLeftButton8Cooldown`  `MultiBarBottomLeftButton8Count`
- `MultiBarBottomLeftButton8Flash`  `MultiBarBottomLeftButton8HotKey`  `MultiBarBottomLeftButton8Icon`  `MultiBarBottomLeftButton8Name`  `MultiBarBottomLeftButton8NormalTexture`  `MultiBarBottomLeftButton9`
- `MultiBarBottomLeftButton9Border`  `MultiBarBottomLeftButton9Cooldown`  `MultiBarBottomLeftButton9Count`  `MultiBarBottomLeftButton9Flash`  `MultiBarBottomLeftButton9HotKey`  `MultiBarBottomLeftButton9Icon`
- `MultiBarBottomLeftButton9Name`  `MultiBarBottomLeftButton9NormalTexture`  `MultiBarBottomLeftButtonContainer1`  `MultiBarBottomLeftButtonContainer10`  `MultiBarBottomLeftButtonContainer11`  `MultiBarBottomLeftButtonContainer12`
- `MultiBarBottomLeftButtonContainer2`  `MultiBarBottomLeftButtonContainer3`  `MultiBarBottomLeftButtonContainer4`  `MultiBarBottomLeftButtonContainer5`  `MultiBarBottomLeftButtonContainer6`  `MultiBarBottomLeftButtonContainer7`
- `MultiBarBottomLeftButtonContainer8`  `MultiBarBottomLeftButtonContainer9`  `MultiBarBottomRight`  `MultiBarBottomRightButton1`  `MultiBarBottomRightButton10`  `MultiBarBottomRightButton10Border`
- `MultiBarBottomRightButton10Cooldown`  `MultiBarBottomRightButton10Count`  `MultiBarBottomRightButton10Flash`  `MultiBarBottomRightButton10HotKey`  `MultiBarBottomRightButton10Icon`  `MultiBarBottomRightButton10Name`
- `MultiBarBottomRightButton10NormalTexture`  `MultiBarBottomRightButton11`  `MultiBarBottomRightButton11Border`  `MultiBarBottomRightButton11Cooldown`  `MultiBarBottomRightButton11Count`  `MultiBarBottomRightButton11Flash`
- `MultiBarBottomRightButton11HotKey`  `MultiBarBottomRightButton11Icon`  `MultiBarBottomRightButton11Name`  `MultiBarBottomRightButton11NormalTexture`  `MultiBarBottomRightButton12`  `MultiBarBottomRightButton12Border`
- `MultiBarBottomRightButton12Cooldown`  `MultiBarBottomRightButton12Count`  `MultiBarBottomRightButton12Flash`  `MultiBarBottomRightButton12HotKey`  `MultiBarBottomRightButton12Icon`  `MultiBarBottomRightButton12Name`
- `MultiBarBottomRightButton12NormalTexture`  `MultiBarBottomRightButton1Border`  `MultiBarBottomRightButton1Cooldown`  `MultiBarBottomRightButton1Count`  `MultiBarBottomRightButton1Flash`  `MultiBarBottomRightButton1HotKey`
- `MultiBarBottomRightButton1Icon`  `MultiBarBottomRightButton1Name`  `MultiBarBottomRightButton1NormalTexture`  `MultiBarBottomRightButton2`  `MultiBarBottomRightButton2Border`  `MultiBarBottomRightButton2Cooldown`
- `MultiBarBottomRightButton2Count`  `MultiBarBottomRightButton2Flash`  `MultiBarBottomRightButton2HotKey`  `MultiBarBottomRightButton2Icon`  `MultiBarBottomRightButton2Name`  `MultiBarBottomRightButton2NormalTexture`
- `MultiBarBottomRightButton3`  `MultiBarBottomRightButton3Border`  `MultiBarBottomRightButton3Cooldown`  `MultiBarBottomRightButton3Count`  `MultiBarBottomRightButton3Flash`  `MultiBarBottomRightButton3HotKey`
- `MultiBarBottomRightButton3Icon`  `MultiBarBottomRightButton3Name`  `MultiBarBottomRightButton3NormalTexture`  `MultiBarBottomRightButton4`  `MultiBarBottomRightButton4Border`  `MultiBarBottomRightButton4Cooldown`
- `MultiBarBottomRightButton4Count`  `MultiBarBottomRightButton4Flash`  `MultiBarBottomRightButton4HotKey`  `MultiBarBottomRightButton4Icon`  `MultiBarBottomRightButton4Name`  `MultiBarBottomRightButton4NormalTexture`
- `MultiBarBottomRightButton5`  `MultiBarBottomRightButton5Border`  `MultiBarBottomRightButton5Cooldown`  `MultiBarBottomRightButton5Count`  `MultiBarBottomRightButton5Flash`  `MultiBarBottomRightButton5HotKey`
- `MultiBarBottomRightButton5Icon`  `MultiBarBottomRightButton5Name`  `MultiBarBottomRightButton5NormalTexture`  `MultiBarBottomRightButton6`  `MultiBarBottomRightButton6Border`  `MultiBarBottomRightButton6Cooldown`
- `MultiBarBottomRightButton6Count`  `MultiBarBottomRightButton6Flash`  `MultiBarBottomRightButton6HotKey`  `MultiBarBottomRightButton6Icon`  `MultiBarBottomRightButton6Name`  `MultiBarBottomRightButton6NormalTexture`
- `MultiBarBottomRightButton7`  `MultiBarBottomRightButton7Border`  `MultiBarBottomRightButton7Cooldown`  `MultiBarBottomRightButton7Count`  `MultiBarBottomRightButton7Flash`  `MultiBarBottomRightButton7HotKey`
- `MultiBarBottomRightButton7Icon`  `MultiBarBottomRightButton7Name`  `MultiBarBottomRightButton7NormalTexture`  `MultiBarBottomRightButton8`  `MultiBarBottomRightButton8Border`  `MultiBarBottomRightButton8Cooldown`
- `MultiBarBottomRightButton8Count`  `MultiBarBottomRightButton8Flash`  `MultiBarBottomRightButton8HotKey`  `MultiBarBottomRightButton8Icon`  `MultiBarBottomRightButton8Name`  `MultiBarBottomRightButton8NormalTexture`
- `MultiBarBottomRightButton9`  `MultiBarBottomRightButton9Border`  `MultiBarBottomRightButton9Cooldown`  `MultiBarBottomRightButton9Count`  `MultiBarBottomRightButton9Flash`  `MultiBarBottomRightButton9HotKey`
- `MultiBarBottomRightButton9Icon`  `MultiBarBottomRightButton9Name`  `MultiBarBottomRightButton9NormalTexture`  `MultiBarBottomRightButtonContainer1`  `MultiBarBottomRightButtonContainer10`  `MultiBarBottomRightButtonContainer11`
- `MultiBarBottomRightButtonContainer12`  `MultiBarBottomRightButtonContainer2`  `MultiBarBottomRightButtonContainer3`  `MultiBarBottomRightButtonContainer4`  `MultiBarBottomRightButtonContainer5`  `MultiBarBottomRightButtonContainer6`
- `MultiBarBottomRightButtonContainer7`  `MultiBarBottomRightButtonContainer8`  `MultiBarBottomRightButtonContainer9`  `MultiBarLeft`  `MultiBarLeftButton1`  `MultiBarLeftButton10`
- `MultiBarLeftButton10Border`  `MultiBarLeftButton10Cooldown`  `MultiBarLeftButton10Count`  `MultiBarLeftButton10Flash`  `MultiBarLeftButton10HotKey`  `MultiBarLeftButton10Icon`
- `MultiBarLeftButton10Name`  `MultiBarLeftButton10NormalTexture`  `MultiBarLeftButton11`  `MultiBarLeftButton11Border`  `MultiBarLeftButton11Cooldown`  `MultiBarLeftButton11Count`
- `MultiBarLeftButton11Flash`  `MultiBarLeftButton11HotKey`  `MultiBarLeftButton11Icon`  `MultiBarLeftButton11Name`  `MultiBarLeftButton11NormalTexture`  `MultiBarLeftButton12`
- `MultiBarLeftButton12Border`  `MultiBarLeftButton12Cooldown`  `MultiBarLeftButton12Count`  `MultiBarLeftButton12Flash`  `MultiBarLeftButton12HotKey`  `MultiBarLeftButton12Icon`
- `MultiBarLeftButton12Name`  `MultiBarLeftButton12NormalTexture`  `MultiBarLeftButton1Border`  `MultiBarLeftButton1Cooldown`  `MultiBarLeftButton1Count`  `MultiBarLeftButton1Flash`
- `MultiBarLeftButton1HotKey`  `MultiBarLeftButton1Icon`  `MultiBarLeftButton1Name`  `MultiBarLeftButton1NormalTexture`  `MultiBarLeftButton2`  `MultiBarLeftButton2Border`
- `MultiBarLeftButton2Cooldown`  `MultiBarLeftButton2Count`  `MultiBarLeftButton2Flash`  `MultiBarLeftButton2HotKey`  `MultiBarLeftButton2Icon`  `MultiBarLeftButton2Name`
- `MultiBarLeftButton2NormalTexture`  `MultiBarLeftButton3`  `MultiBarLeftButton3Border`  `MultiBarLeftButton3Cooldown`  `MultiBarLeftButton3Count`  `MultiBarLeftButton3Flash`
- `MultiBarLeftButton3HotKey`  `MultiBarLeftButton3Icon`  `MultiBarLeftButton3Name`  `MultiBarLeftButton3NormalTexture`  `MultiBarLeftButton4`  `MultiBarLeftButton4Border`
- `MultiBarLeftButton4Cooldown`  `MultiBarLeftButton4Count`  `MultiBarLeftButton4Flash`  `MultiBarLeftButton4HotKey`  `MultiBarLeftButton4Icon`  `MultiBarLeftButton4Name`
- `MultiBarLeftButton4NormalTexture`  `MultiBarLeftButton5`  `MultiBarLeftButton5Border`  `MultiBarLeftButton5Cooldown`  `MultiBarLeftButton5Count`  `MultiBarLeftButton5Flash`
- `MultiBarLeftButton5HotKey`  `MultiBarLeftButton5Icon`  `MultiBarLeftButton5Name`  `MultiBarLeftButton5NormalTexture`  `MultiBarLeftButton6`  `MultiBarLeftButton6Border`
- `MultiBarLeftButton6Cooldown`  `MultiBarLeftButton6Count`  `MultiBarLeftButton6Flash`  `MultiBarLeftButton6HotKey`  `MultiBarLeftButton6Icon`  `MultiBarLeftButton6Name`
- `MultiBarLeftButton6NormalTexture`  `MultiBarLeftButton7`  `MultiBarLeftButton7Border`  `MultiBarLeftButton7Cooldown`  `MultiBarLeftButton7Count`  `MultiBarLeftButton7Flash`
- `MultiBarLeftButton7HotKey`  `MultiBarLeftButton7Icon`  `MultiBarLeftButton7Name`  `MultiBarLeftButton7NormalTexture`  `MultiBarLeftButton8`  `MultiBarLeftButton8Border`
- `MultiBarLeftButton8Cooldown`  `MultiBarLeftButton8Count`  `MultiBarLeftButton8Flash`  `MultiBarLeftButton8HotKey`  `MultiBarLeftButton8Icon`  `MultiBarLeftButton8Name`
- `MultiBarLeftButton8NormalTexture`  `MultiBarLeftButton9`  `MultiBarLeftButton9Border`  `MultiBarLeftButton9Cooldown`  `MultiBarLeftButton9Count`  `MultiBarLeftButton9Flash`
- `MultiBarLeftButton9HotKey`  `MultiBarLeftButton9Icon`  `MultiBarLeftButton9Name`  `MultiBarLeftButton9NormalTexture`  `MultiBarLeftButtonContainer1`  `MultiBarLeftButtonContainer10`
- `MultiBarLeftButtonContainer11`  `MultiBarLeftButtonContainer12`  `MultiBarLeftButtonContainer2`  `MultiBarLeftButtonContainer3`  `MultiBarLeftButtonContainer4`  `MultiBarLeftButtonContainer5`
- `MultiBarLeftButtonContainer6`  `MultiBarLeftButtonContainer7`  `MultiBarLeftButtonContainer8`  `MultiBarLeftButtonContainer9`  `MultiBarRight`  `MultiBarRightButton1`
- `MultiBarRightButton10`  `MultiBarRightButton10Border`  `MultiBarRightButton10Cooldown`  `MultiBarRightButton10Count`  `MultiBarRightButton10Flash`  `MultiBarRightButton10HotKey`
- `MultiBarRightButton10Icon`  `MultiBarRightButton10Name`  `MultiBarRightButton10NormalTexture`  `MultiBarRightButton11`  `MultiBarRightButton11Border`  `MultiBarRightButton11Cooldown`
- `MultiBarRightButton11Count`  `MultiBarRightButton11Flash`  `MultiBarRightButton11HotKey`  `MultiBarRightButton11Icon`  `MultiBarRightButton11Name`  `MultiBarRightButton11NormalTexture`
- `MultiBarRightButton12`  `MultiBarRightButton12Border`  `MultiBarRightButton12Cooldown`  `MultiBarRightButton12Count`  `MultiBarRightButton12Flash`  `MultiBarRightButton12HotKey`
- `MultiBarRightButton12Icon`  `MultiBarRightButton12Name`  `MultiBarRightButton12NormalTexture`  `MultiBarRightButton1Border`  `MultiBarRightButton1Cooldown`  `MultiBarRightButton1Count`
- `MultiBarRightButton1Flash`  `MultiBarRightButton1HotKey`  `MultiBarRightButton1Icon`  `MultiBarRightButton1Name`  `MultiBarRightButton1NormalTexture`  `MultiBarRightButton2`
- `MultiBarRightButton2Border`  `MultiBarRightButton2Cooldown`  `MultiBarRightButton2Count`  `MultiBarRightButton2Flash`  `MultiBarRightButton2HotKey`  `MultiBarRightButton2Icon`
- `MultiBarRightButton2Name`  `MultiBarRightButton2NormalTexture`  `MultiBarRightButton3`  `MultiBarRightButton3Border`  `MultiBarRightButton3Cooldown`  `MultiBarRightButton3Count`
- `MultiBarRightButton3Flash`  `MultiBarRightButton3HotKey`  `MultiBarRightButton3Icon`  `MultiBarRightButton3Name`  `MultiBarRightButton3NormalTexture`  `MultiBarRightButton4`
- `MultiBarRightButton4Border`  `MultiBarRightButton4Cooldown`  `MultiBarRightButton4Count`  `MultiBarRightButton4Flash`  `MultiBarRightButton4HotKey`  `MultiBarRightButton4Icon`
- `MultiBarRightButton4Name`  `MultiBarRightButton4NormalTexture`  `MultiBarRightButton5`  `MultiBarRightButton5Border`  `MultiBarRightButton5Cooldown`  `MultiBarRightButton5Count`
- `MultiBarRightButton5Flash`  `MultiBarRightButton5HotKey`  `MultiBarRightButton5Icon`  `MultiBarRightButton5Name`  `MultiBarRightButton5NormalTexture`  `MultiBarRightButton6`
- `MultiBarRightButton6Border`  `MultiBarRightButton6Cooldown`  `MultiBarRightButton6Count`  `MultiBarRightButton6Flash`  `MultiBarRightButton6HotKey`  `MultiBarRightButton6Icon`
- `MultiBarRightButton6Name`  `MultiBarRightButton6NormalTexture`  `MultiBarRightButton7`  `MultiBarRightButton7Border`  `MultiBarRightButton7Cooldown`  `MultiBarRightButton7Count`
- `MultiBarRightButton7Flash`  `MultiBarRightButton7HotKey`  `MultiBarRightButton7Icon`  `MultiBarRightButton7Name`  `MultiBarRightButton7NormalTexture`  `MultiBarRightButton8`
- `MultiBarRightButton8Border`  `MultiBarRightButton8Cooldown`  `MultiBarRightButton8Count`  `MultiBarRightButton8Flash`  `MultiBarRightButton8HotKey`  `MultiBarRightButton8Icon`
- `MultiBarRightButton8Name`  `MultiBarRightButton8NormalTexture`  `MultiBarRightButton9`  `MultiBarRightButton9Border`  `MultiBarRightButton9Cooldown`  `MultiBarRightButton9Count`
- `MultiBarRightButton9Flash`  `MultiBarRightButton9HotKey`  `MultiBarRightButton9Icon`  `MultiBarRightButton9Name`  `MultiBarRightButton9NormalTexture`  `MultiBarRightButtonContainer1`
- `MultiBarRightButtonContainer10`  `MultiBarRightButtonContainer11`  `MultiBarRightButtonContainer12`  `MultiBarRightButtonContainer2`  `MultiBarRightButtonContainer3`  `MultiBarRightButtonContainer4`
- `MultiBarRightButtonContainer5`  `MultiBarRightButtonContainer6`  `MultiBarRightButtonContainer7`  `MultiBarRightButtonContainer8`  `MultiBarRightButtonContainer9`  `MultiCastActionBarFrame`
- `MultiCastActionButton1`  `MultiCastActionButton10`  `MultiCastActionButton10Border`  `MultiCastActionButton10Cooldown`  `MultiCastActionButton10Count`  `MultiCastActionButton10Flash`
- `MultiCastActionButton10HotKey`  `MultiCastActionButton10Icon`  `MultiCastActionButton10Name`  `MultiCastActionButton10NormalTexture`  `MultiCastActionButton11`  `MultiCastActionButton11Border`
- `MultiCastActionButton11Cooldown`  `MultiCastActionButton11Count`  `MultiCastActionButton11Flash`  `MultiCastActionButton11HotKey`  `MultiCastActionButton11Icon`  `MultiCastActionButton11Name`
- `MultiCastActionButton11NormalTexture`  `MultiCastActionButton12`  `MultiCastActionButton12Border`  `MultiCastActionButton12Cooldown`  `MultiCastActionButton12Count`  `MultiCastActionButton12Flash`
- `MultiCastActionButton12HotKey`  `MultiCastActionButton12Icon`  `MultiCastActionButton12Name`  `MultiCastActionButton12NormalTexture`  `MultiCastActionButton1Border`  `MultiCastActionButton1Cooldown`
- `MultiCastActionButton1Count`  `MultiCastActionButton1Flash`  `MultiCastActionButton1HotKey`  `MultiCastActionButton1Icon`  `MultiCastActionButton1Name`  `MultiCastActionButton1NormalTexture`
- `MultiCastActionButton2`  `MultiCastActionButton2Border`  `MultiCastActionButton2Cooldown`  `MultiCastActionButton2Count`  `MultiCastActionButton2Flash`  `MultiCastActionButton2HotKey`
- `MultiCastActionButton2Icon`  `MultiCastActionButton2Name`  `MultiCastActionButton2NormalTexture`  `MultiCastActionButton3`  `MultiCastActionButton3Border`  `MultiCastActionButton3Cooldown`
- `MultiCastActionButton3Count`  `MultiCastActionButton3Flash`  `MultiCastActionButton3HotKey`  `MultiCastActionButton3Icon`  `MultiCastActionButton3Name`  `MultiCastActionButton3NormalTexture`
- `MultiCastActionButton4`  `MultiCastActionButton4Border`  `MultiCastActionButton4Cooldown`  `MultiCastActionButton4Count`  `MultiCastActionButton4Flash`  `MultiCastActionButton4HotKey`
- `MultiCastActionButton4Icon`  `MultiCastActionButton4Name`  `MultiCastActionButton4NormalTexture`  `MultiCastActionButton5`  `MultiCastActionButton5Border`  `MultiCastActionButton5Cooldown`
- `MultiCastActionButton5Count`  `MultiCastActionButton5Flash`  `MultiCastActionButton5HotKey`  `MultiCastActionButton5Icon`  `MultiCastActionButton5Name`  `MultiCastActionButton5NormalTexture`
- `MultiCastActionButton6`  `MultiCastActionButton6Border`  `MultiCastActionButton6Cooldown`  `MultiCastActionButton6Count`  `MultiCastActionButton6Flash`  `MultiCastActionButton6HotKey`
- `MultiCastActionButton6Icon`  `MultiCastActionButton6Name`  `MultiCastActionButton6NormalTexture`  `MultiCastActionButton7`  `MultiCastActionButton7Border`  `MultiCastActionButton7Cooldown`
- `MultiCastActionButton7Count`  `MultiCastActionButton7Flash`  `MultiCastActionButton7HotKey`  `MultiCastActionButton7Icon`  `MultiCastActionButton7Name`  `MultiCastActionButton7NormalTexture`
- `MultiCastActionButton8`  `MultiCastActionButton8Border`  `MultiCastActionButton8Cooldown`  `MultiCastActionButton8Count`  `MultiCastActionButton8Flash`  `MultiCastActionButton8HotKey`
- `MultiCastActionButton8Icon`  `MultiCastActionButton8Name`  `MultiCastActionButton8NormalTexture`  `MultiCastActionButton9`  `MultiCastActionButton9Border`  `MultiCastActionButton9Cooldown`
- `MultiCastActionButton9Count`  `MultiCastActionButton9Flash`  `MultiCastActionButton9HotKey`  `MultiCastActionButton9Icon`  `MultiCastActionButton9Name`  `MultiCastActionButton9NormalTexture`
- `MultiCastActionPage1`  `MultiCastActionPage2`  `MultiCastActionPage3`  `MultiCastFlyoutFrame`  `MultiCastFlyoutFrameCloseButton`  `MultiCastFlyoutFrameMiddle`
- `MultiCastFlyoutFrameOpenButton`  `MultiCastFlyoutFrameTop`  `MultiCastRecallSpellButton`  `MultiCastRecallSpellButtonBorder`  `MultiCastRecallSpellButtonCooldown`  `MultiCastRecallSpellButtonCount`
- `MultiCastRecallSpellButtonFlash`  `MultiCastRecallSpellButtonHighlight`  `MultiCastRecallSpellButtonHotKey`  `MultiCastRecallSpellButtonIcon`  `MultiCastRecallSpellButtonName`  `MultiCastRecallSpellButtonNormalTexture`
- `MultiCastSlotButton1`  `MultiCastSlotButton2`  `MultiCastSlotButton3`  `MultiCastSlotButton4`  `MultiCastSummonSpellButton`  `MultiCastSummonSpellButtonBorder`
- `MultiCastSummonSpellButtonCooldown`  `MultiCastSummonSpellButtonCount`  `MultiCastSummonSpellButtonFlash`  `MultiCastSummonSpellButtonFlyoutButton`  `MultiCastSummonSpellButtonHighlight`  `MultiCastSummonSpellButtonHotKey`
- `MultiCastSummonSpellButtonIcon`  `MultiCastSummonSpellButtonName`  `MultiCastSummonSpellButtonNormalTexture`  `NECROLORD_GREEN_COLOR`  `NEUTRAL_STATUS_COLOR`  `NEW_FEATURE_SHADOW_COLOR`
- `NEW_ITEM_ATLAS_BY_QUALITY`  `NIFFEN_MAJOR_FACTION_COLOR`  `NIGHT_FAE_BLUE_COLOR`  `NORMAL_FONT_COLOR`  `NOT_ON_THREAT_COLOR`  `NO_THREAT_COLOR`
- `NPCFriendshipStatusBarMixin`  `NamePlate1`  `NamePlateAuraItemMixin`  `NamePlateAurasMixin`  `NamePlateBaseMixin`  `NamePlateBorderTemplateMixin`
- `NamePlateCastingBarMixin`  `NamePlateClassificationFrameMixin`  `NamePlateComponentMixin`  `NamePlateConstants`  `NamePlateDriverFrame`  `NamePlateDriverMixin`
- `NamePlateEnemyFrameOptions`  `NamePlateFriendlyFrameOptions`  `NamePlateHealthBarMixin`  `NamePlatePreviewMixin`  `NamePlateRaidTargetMixin`  `NamePlateScriptBaseMixin`
- `NamePlateSetupOptions`  `NamePlateUnitFrameMixin`  `NamePlatesTutorial`  `NamePlatesTutorialBg`  `NamePlatesTutorialCloseButton`  `NamePlatesTutorialInset`
- `NamePlatesTutorialMixin`  `NamePlatesTutorialPortrait`  `NamePlatesTutorialTitleText`  `NameUtil`  `NameplateLevelFrameMixin`  `NameplatesOverrides`
- `NarratableTooltipMixin`  `NarrationEditBoxMixin`  `NarrationForwardDescriptionToParentMixin`  `NarrationForwardNameToParentMixin`  `NarrationForwardToParentMixin`  `NarrationHTMLMixin`
- `NarrationManager`  `NarrationManagerMixin`  `NarrationSearchBoxMixin`  `NarrationSkipTooltipsMixin`  `NarrationSliderMixin`  `NarrationSourceMouseMixin`
- `NarrationStaticDescriptionMixin`  `NarrationStaticNameMixin`  `NarrationUtil`  `NeighborhoodMapBasePinMixin`  `NeighborhoodMapDataProviderMixin`  `NewCosmeticAlertFrameMixin`
- `NewCosmeticAlertFrameSystem`  `NewDefinitionsCheckerButtonMixin`  `NewDefinitionsCheckerMixin`  `NewFeatureLabelMixin`  `NewMountAlertFrameMixin`  `NewMountAlertSystem`
- `NewPetAlertFrameMixin`  `NewPetAlertSystem`  `NewPlayerExperience`  `NewRecipeLearnedAlertSystem`  `NewRuneforgePowerAlertFrameMixin`  `NewRuneforgePowerAlertSystem`
- `NewSettings`  `NewSettingsPredicates`  `NewSettingsSeen`  `NewSubSpellFont`  `NewToyAlertFrameMixin`  `NewToyAlertSystem`
- `NewWarbandSceneAlertFrameMixin`  `NewWarbandSceneAlertSystem`  `NineSliceCheckButtonMixin`  `NineSliceLayouts`  `NineSlicePanelMixin`  `NineSliceUtil`
- `NoCameraControlModelSceneMixin`  `NoZoomModelSceneMixin`  `NotificationUtil`  `Number11Font`  `Number11FontWhite`  `Number12Font`
- `Number12FontOutline`  `Number12Font_o1`  `Number13Font`  `Number13FontGray`  `Number13FontRed`  `Number13FontWhite`
- `Number13FontYellow`  `Number14FontGray`  `Number14FontGreen`  `Number14FontRed`  `Number14FontWhite`  `Number15Font`
- `Number15FontWhite`  `Number16Font`  `Number18Font`  `Number18FontWhite`  `NumberFontNormal`  `NumberFontNormalGray`
- `NumberFontNormalHuge`  `NumberFontNormalLarge`  `NumberFontNormalLargeRight`  `NumberFontNormalLargeRightGray`  `NumberFontNormalLargeRightGreen`  `NumberFontNormalLargeRightRed`
- `NumberFontNormalLargeRightYellow`  `NumberFontNormalLargeYellow`  `NumberFontNormalRight`  `NumberFontNormalRightGray`  `NumberFontNormalRightGreen`  `NumberFontNormalRightRed`
- `NumberFontNormalRightYellow`  `NumberFontNormalSmall`  `NumberFontNormalSmallGray`  `NumberFontNormalYellow`  `NumberFontSmallBattleNetBlueLeft`  `NumberFontSmallWhiteLeft`
- `NumberFontSmallYellowLeft`  `NumberFont_GameLarge`  `NumberFont_GameNormal`  `NumberFont_Normal_Med`  `NumberFont_OutlineThick_Mono_Small`  `NumberFont_Outline_Huge`
- `NumberFont_Outline_Large`  `NumberFont_Outline_Large2`  `NumberFont_Outline_Med`  `NumberFont_Shadow_Large`  `NumberFont_Shadow_Med`  `NumberFont_Shadow_Small`
- `NumberFont_Shadow_Tiny`  `NumberFont_Small`  `NumericInputBoxMixin`  `NumericInputSpinnerMixin`  `OBJECTIVE_TRACKER_BLOCK_HEADER_COLOR`  `OBJECTIVE_TRACKER_COLOR`
- `ON_BAR_HIGHLIGHT_MARKS`  `OPEN_DROPDOWNMENUS`  `ORANGE_FONT_COLOR`  `ORANGE_THREAT_COLOR`  `Object`  `ObjectiveFont`
- `ObjectiveTrackerAnimBlockMixin`  `ObjectiveTrackerAnimLineMixin`  `ObjectiveTrackerAnimLineState`  `ObjectiveTrackerBlockHeaderMixin`  `ObjectiveTrackerBlockMixin`  `ObjectiveTrackerContainerHeaderMixin`
- `ObjectiveTrackerContainerMixin`  `ObjectiveTrackerFont12`  `ObjectiveTrackerFont13`  `ObjectiveTrackerFont14`  `ObjectiveTrackerFont15`  `ObjectiveTrackerFont16`
- `ObjectiveTrackerFont17`  `ObjectiveTrackerFont18`  `ObjectiveTrackerFont19`  `ObjectiveTrackerFont20`  `ObjectiveTrackerFont21`  `ObjectiveTrackerFont22`
- `ObjectiveTrackerFrame`  `ObjectiveTrackerFrameMixin`  `ObjectiveTrackerHeaderFont`  `ObjectiveTrackerLineFont`  `ObjectiveTrackerLineMixin`  `ObjectiveTrackerManager`
- `ObjectiveTrackerModuleHeaderMixin`  `ObjectiveTrackerModuleMixin`  `ObjectiveTrackerModuleState`  `ObjectiveTrackerProgressBarMixin`  `ObjectiveTrackerQuestPOIBlockMixin`  `ObjectiveTrackerRewardsToastMixin`
- `ObjectiveTrackerSlidingMixin`  `ObjectiveTrackerSlidingState`  `ObjectiveTrackerTimerBarMixin`  `ObjectiveTrackerTopBannerFrame`  `ObjectiveTrackerTopBannerMixin`  `ObjectiveTrackerUIWidgetContainer`
- `ObjectiveTrackerUIWidgetContainerMixin`  `OccupiedPlotPinMixin`  `OpacityFrame`  `OpacityFrameCloseButton`  `OpacityFrameSlider`  `OpacityFrameSliderText`
- `OpenAllMail`  `OpenAllMailMixin`  `OpenAllMailText`  `OpenMailArithmeticLine`  `OpenMailAttachmentButton1`  `OpenMailAttachmentButton10`
- `OpenMailAttachmentButton10Count`  `OpenMailAttachmentButton10IconTexture`  `OpenMailAttachmentButton10NormalTexture`  `OpenMailAttachmentButton10SearchOverlay`  `OpenMailAttachmentButton10Stock`  `OpenMailAttachmentButton11`
- `OpenMailAttachmentButton11Count`  `OpenMailAttachmentButton11IconTexture`  `OpenMailAttachmentButton11NormalTexture`  `OpenMailAttachmentButton11SearchOverlay`  `OpenMailAttachmentButton11Stock`  `OpenMailAttachmentButton12`
- `OpenMailAttachmentButton12Count`  `OpenMailAttachmentButton12IconTexture`  `OpenMailAttachmentButton12NormalTexture`  `OpenMailAttachmentButton12SearchOverlay`  `OpenMailAttachmentButton12Stock`  `OpenMailAttachmentButton13`
- `OpenMailAttachmentButton13Count`  `OpenMailAttachmentButton13IconTexture`  `OpenMailAttachmentButton13NormalTexture`  `OpenMailAttachmentButton13SearchOverlay`  `OpenMailAttachmentButton13Stock`  `OpenMailAttachmentButton14`
- `OpenMailAttachmentButton14Count`  `OpenMailAttachmentButton14IconTexture`  `OpenMailAttachmentButton14NormalTexture`  `OpenMailAttachmentButton14SearchOverlay`  `OpenMailAttachmentButton14Stock`  `OpenMailAttachmentButton15`
- `OpenMailAttachmentButton15Count`  `OpenMailAttachmentButton15IconTexture`  `OpenMailAttachmentButton15NormalTexture`  `OpenMailAttachmentButton15SearchOverlay`  `OpenMailAttachmentButton15Stock`  `OpenMailAttachmentButton16`
- `OpenMailAttachmentButton16Count`  `OpenMailAttachmentButton16IconTexture`  `OpenMailAttachmentButton16NormalTexture`  `OpenMailAttachmentButton16SearchOverlay`  `OpenMailAttachmentButton16Stock`  `OpenMailAttachmentButton1Count`
- `OpenMailAttachmentButton1IconTexture`  `OpenMailAttachmentButton1NormalTexture`  `OpenMailAttachmentButton1SearchOverlay`  `OpenMailAttachmentButton1Stock`  `OpenMailAttachmentButton2`  `OpenMailAttachmentButton2Count`
- `OpenMailAttachmentButton2IconTexture`  `OpenMailAttachmentButton2NormalTexture`  `OpenMailAttachmentButton2SearchOverlay`  `OpenMailAttachmentButton2Stock`  `OpenMailAttachmentButton3`  `OpenMailAttachmentButton3Count`
- `OpenMailAttachmentButton3IconTexture`  `OpenMailAttachmentButton3NormalTexture`  `OpenMailAttachmentButton3SearchOverlay`  `OpenMailAttachmentButton3Stock`  `OpenMailAttachmentButton4`  `OpenMailAttachmentButton4Count`
- `OpenMailAttachmentButton4IconTexture`  `OpenMailAttachmentButton4NormalTexture`  `OpenMailAttachmentButton4SearchOverlay`  `OpenMailAttachmentButton4Stock`  `OpenMailAttachmentButton5`  `OpenMailAttachmentButton5Count`
- `OpenMailAttachmentButton5IconTexture`  `OpenMailAttachmentButton5NormalTexture`  `OpenMailAttachmentButton5SearchOverlay`  `OpenMailAttachmentButton5Stock`  `OpenMailAttachmentButton6`  `OpenMailAttachmentButton6Count`
- `OpenMailAttachmentButton6IconTexture`  `OpenMailAttachmentButton6NormalTexture`  `OpenMailAttachmentButton6SearchOverlay`  `OpenMailAttachmentButton6Stock`  `OpenMailAttachmentButton7`  `OpenMailAttachmentButton7Count`
- `OpenMailAttachmentButton7IconTexture`  `OpenMailAttachmentButton7NormalTexture`  `OpenMailAttachmentButton7SearchOverlay`  `OpenMailAttachmentButton7Stock`  `OpenMailAttachmentButton8`  `OpenMailAttachmentButton8Count`
- `OpenMailAttachmentButton8IconTexture`  `OpenMailAttachmentButton8NormalTexture`  `OpenMailAttachmentButton8SearchOverlay`  `OpenMailAttachmentButton8Stock`  `OpenMailAttachmentButton9`  `OpenMailAttachmentButton9Count`
- `OpenMailAttachmentButton9IconTexture`  `OpenMailAttachmentButton9NormalTexture`  `OpenMailAttachmentButton9SearchOverlay`  `OpenMailAttachmentButton9Stock`  `OpenMailAttachmentText`  `OpenMailBodyText`
- `OpenMailCancelButton`  `OpenMailCancelButtonText`  `OpenMailDeleteButton`  `OpenMailDeleteButtonText`  `OpenMailDeleteMixin`  `OpenMailDepositMoneyFrame`
- `OpenMailDepositMoneyFrameCopperButton`  `OpenMailDepositMoneyFrameCopperButtonText`  `OpenMailDepositMoneyFrameGoldButton`  `OpenMailDepositMoneyFrameGoldButtonText`  `OpenMailDepositMoneyFrameSilverButton`  `OpenMailDepositMoneyFrameSilverButtonText`
- `OpenMailDepositMoneyFrameTrialErrorButton`  `OpenMailFrame`  `OpenMailFrameBg`  `OpenMailFrameCloseButton`  `OpenMailFrameInset`  `OpenMailFramePortrait`
- `OpenMailFrameTitleText`  `OpenMailHorizontalBarLeft`  `OpenMailHouseCutMoneyFrame`  `OpenMailHouseCutMoneyFrameCopperButton`  `OpenMailHouseCutMoneyFrameCopperButtonText`  `OpenMailHouseCutMoneyFrameGoldButton`
- `OpenMailHouseCutMoneyFrameGoldButtonText`  `OpenMailHouseCutMoneyFrameSilverButton`  `OpenMailHouseCutMoneyFrameSilverButtonText`  `OpenMailHouseCutMoneyFrameTrialErrorButton`  `OpenMailInvoiceAmountReceived`  `OpenMailInvoiceDeposit`
- `OpenMailInvoiceFrame`  `OpenMailInvoiceHouseCut`  `OpenMailInvoiceItemLabel`  `OpenMailInvoiceMoneyDelay`  `OpenMailInvoiceNotYetSent`  `OpenMailInvoicePurchaser`
- `OpenMailInvoiceSalePrice`  `OpenMailLetterButton`  `OpenMailLetterButtonCount`  `OpenMailLetterButtonIconTexture`  `OpenMailLetterButtonNormalTexture`  `OpenMailLetterButtonSearchOverlay`
- `OpenMailLetterButtonStock`  `OpenMailMixin`  `OpenMailMoneyButton`  `OpenMailMoneyButtonCount`  `OpenMailMoneyButtonIconTexture`  `OpenMailMoneyButtonNormalTexture`
- `OpenMailMoneyButtonSearchOverlay`  `OpenMailMoneyButtonStock`  `OpenMailReplyButton`  `OpenMailReplyButtonText`  `OpenMailReplyMixin`  `OpenMailReportSpamButton`
- `OpenMailReportSpamButtonText`  `OpenMailReportSpamMixin`  `OpenMailSalePriceMoneyFrame`  `OpenMailSalePriceMoneyFrameCopperButton`  `OpenMailSalePriceMoneyFrameCopperButtonText`  `OpenMailSalePriceMoneyFrameGoldButton`
- `OpenMailSalePriceMoneyFrameGoldButtonText`  `OpenMailSalePriceMoneyFrameSilverButton`  `OpenMailSalePriceMoneyFrameSilverButtonText`  `OpenMailSalePriceMoneyFrameTrialErrorButton`  `OpenMailScrollChildFrame`  `OpenMailScrollFrame`
- `OpenMailSender`  `OpenMailSenderLabel`  `OpenMailSubject`  `OpenMailSubjectLabel`  `OpenMailTransactionAmountMoneyFrame`  `OpenMailTransactionAmountMoneyFrameCopperButton`
- `OpenMailTransactionAmountMoneyFrameCopperButtonText`  `OpenMailTransactionAmountMoneyFrameGoldButton`  `OpenMailTransactionAmountMoneyFrameGoldButtonText`  `OpenMailTransactionAmountMoneyFrameSilverButton`  `OpenMailTransactionAmountMoneyFrameSilverButtonText`  `OpenMailTransactionAmountMoneyFrameTrialErrorButton`
- `OpenStationeryBackgroundLeft`  `OpenStationeryBackgroundRight`  `OptionsFontHighlight`  `OptionsFontHighlightSmall`  `OptionsFontLarge`  `OptionsFontLeft`
- `OptionsFontSmall`  `OrbitCameraMixin`  `OrderHallTalentRowFont`  `OribosScrollBarButtonScriptsMixin`  `OverlayPlayerCastingBarFrame`  `OverlayPlayerCastingBarMixin`
- `OverrideActionBar`  `OverrideActionBarBG`  `OverrideActionBarBorder`  `OverrideActionBarButton1`  `OverrideActionBarButton1Border`  `OverrideActionBarButton1Cooldown`
- `OverrideActionBarButton1Count`  `OverrideActionBarButton1Flash`  `OverrideActionBarButton1HotKey`  `OverrideActionBarButton1Icon`  `OverrideActionBarButton1Name`  `OverrideActionBarButton1NormalTexture`
- `OverrideActionBarButton2`  `OverrideActionBarButton2Border`  `OverrideActionBarButton2Cooldown`  `OverrideActionBarButton2Count`  `OverrideActionBarButton2Flash`  `OverrideActionBarButton2HotKey`
- `OverrideActionBarButton2Icon`  `OverrideActionBarButton2Name`  `OverrideActionBarButton2NormalTexture`  `OverrideActionBarButton3`  `OverrideActionBarButton3Border`  `OverrideActionBarButton3Cooldown`
- `OverrideActionBarButton3Count`  `OverrideActionBarButton3Flash`  `OverrideActionBarButton3HotKey`  `OverrideActionBarButton3Icon`  `OverrideActionBarButton3Name`  `OverrideActionBarButton3NormalTexture`
- `OverrideActionBarButton4`  `OverrideActionBarButton4Border`  `OverrideActionBarButton4Cooldown`  `OverrideActionBarButton4Count`  `OverrideActionBarButton4Flash`  `OverrideActionBarButton4HotKey`
- `OverrideActionBarButton4Icon`  `OverrideActionBarButton4Name`  `OverrideActionBarButton4NormalTexture`  `OverrideActionBarButton5`  `OverrideActionBarButton5Border`  `OverrideActionBarButton5Cooldown`
- `OverrideActionBarButton5Count`  `OverrideActionBarButton5Flash`  `OverrideActionBarButton5HotKey`  `OverrideActionBarButton5Icon`  `OverrideActionBarButton5Name`  `OverrideActionBarButton5NormalTexture`
- `OverrideActionBarButton6`  `OverrideActionBarButton6Border`  `OverrideActionBarButton6Cooldown`  `OverrideActionBarButton6Count`  `OverrideActionBarButton6Flash`  `OverrideActionBarButton6HotKey`
- `OverrideActionBarButton6Icon`  `OverrideActionBarButton6Name`  `OverrideActionBarButton6NormalTexture`  `OverrideActionBarButtonBGL`  `OverrideActionBarButtonBGMid`  `OverrideActionBarButtonBGR`
- `OverrideActionBarButtonMixin`  `OverrideActionBarDivider2`  `OverrideActionBarEndCapL`  `OverrideActionBarEndCapR`  `OverrideActionBarExpBar`  `OverrideActionBarExpBarOverlayFrame`
- `OverrideActionBarExpBarOverlayFrameText`  `OverrideActionBarExpBarXpL`  `OverrideActionBarExpBarXpMid`  `OverrideActionBarExpBarXpR`  `OverrideActionBarHealthBar`  `OverrideActionBarHealthBarBackground`
- `OverrideActionBarHealthBarOverlay`  `OverrideActionBarHealthBarText`  `OverrideActionBarLeaveFrame`  `OverrideActionBarLeaveFrameDivider3`  `OverrideActionBarLeaveFrameExitBG`  `OverrideActionBarLeaveFrameLeaveButton`
- `OverrideActionBarMicroBGL`  `OverrideActionBarMicroBGMid`  `OverrideActionBarMicroBGR`  `OverrideActionBarMixin`  `OverrideActionBarPitchFrame`  `OverrideActionBarPitchFrameDivider1`
- `OverrideActionBarPitchFramePitchBG`  `OverrideActionBarPitchFramePitchButtonBG`  `OverrideActionBarPitchFramePitchDownButton`  `OverrideActionBarPitchFramePitchMarker`  `OverrideActionBarPitchFramePitchOverlay`  `OverrideActionBarPitchFramePitchUpButton`
- `OverrideActionBarPowerBar`  `OverrideActionBarPowerBarBackground`  `OverrideActionBarPowerBarOverlay`  `OverrideActionBarPowerBarText`  `OverrideActionBarXpDiv1`  `OverrideActionBarXpDiv10`
- `OverrideActionBarXpDiv11`  `OverrideActionBarXpDiv12`  `OverrideActionBarXpDiv13`  `OverrideActionBarXpDiv14`  `OverrideActionBarXpDiv15`  `OverrideActionBarXpDiv16`
- `OverrideActionBarXpDiv17`  `OverrideActionBarXpDiv18`  `OverrideActionBarXpDiv19`  `OverrideActionBarXpDiv2`  `OverrideActionBarXpDiv3`  `OverrideActionBarXpDiv4`
- `OverrideActionBarXpDiv5`  `OverrideActionBarXpDiv6`  `OverrideActionBarXpDiv7`  `OverrideActionBarXpDiv8`  `OverrideActionBarXpDiv9`  `OverrideLayoutFrameOnUpdateMixin`
- `PANEL_BACKGROUND_COLOR`  `PAPERDOLL_SIDEBARS`  `PAPERDOLL_SIDEBARTAB_EQUIPMENTMANAGER`  `PAPERDOLL_SIDEBARTAB_PET`  `PAPERDOLL_SIDEBARTAB_STATS`  `PAPERDOLL_SIDEBARTAB_TITLES`
- `PAPERDOLL_STATCATEGORIES`  `PAPERDOLL_STATINFO`  `PAPER_FRAME_COLLAPSED_COLOR`  `PAPER_FRAME_DARK_COLOR`  `PAPER_FRAME_EXPANDED_COLOR`  `PAPER_FRAME_TEXT_COLOR`
- `PAPER_FRAME_TITLE_COLOR`  `PARCHMENTLARGE_MATERIAL_TEXT_COLOR`  `PARCHMENTLARGE_MATERIAL_TITLETEXT_COLOR`  `PARCHMENT_MATERIAL_TEXT_COLOR`  `PARCHMENT_MATERIAL_TITLETEXT_COLOR`  `PASSIVE_SPELL_FONT_COLOR`
- `PBRotateDB`  `PERSONAL_RESOURCE_DISPLAY_DEFAULT_HEALTH_COLOR`  `PET_ACTION_HIGHLIGHT_MARKS`  `PET_BATTLE_ABILITY_INFO`  `PET_BATTLE_AURA_ID_INFO`  `PET_BATTLE_AURA_INFO`
- `PET_BATTLE_PET_TYPE_PASSIVES`  `PET_BATTLE_WEATHER_TEXTURES`  `PET_TYPE_SUFFIX`  `PLAYER_CHOICE_ATLAS_POSTFIXES`  `PLAYER_FACTION_BRIGHT_COLORS`  `PLAYER_FACTION_COLORS`
- `PLAYER_FACTION_COLORS_HEX`  `PLAYER_FACTION_COLOR_ALLIANCE`  `PLAYER_FACTION_COLOR_HORDE`  `PLAYER_FACTION_GROUP`  `PLAYER_NAMEPLATE_ALTERNATE_HEALTH_COLOR`  `PLUNDERSTORM_WANTED_COLOR`
- `POIButtonDisplayLayerMixin`  `POIButtonHighlightManager`  `POIButtonMixin`  `POIButtonOwnerMixin`  `POIButtonUtil`  `POWERBAR_PREDICTION_COLOR_ENERGY`
- `POWERBAR_PREDICTION_COLOR_FOCUS`  `POWERBAR_PREDICTION_COLOR_FURY`  `POWERBAR_PREDICTION_COLOR_INSANITY`  `POWERBAR_PREDICTION_COLOR_LUNAR_POWER`  `POWERBAR_PREDICTION_COLOR_MAELSTROM`  `POWERBAR_PREDICTION_COLOR_MANA`
- `POWERBAR_PREDICTION_COLOR_PAIN`  `POWERBAR_PREDICTION_COLOR_RAGE`  `POWERBAR_PREDICTION_COLOR_RUNIC_POWER`  `PROFESSIONS_ITEM_QUALITY_ICON_BORDER_ATLASES`  `PROFESSIONS_JEWELCRAFTING_GEMSTONES_AMBER`  `PROFESSIONS_JEWELCRAFTING_GEMSTONES_CITRINE`
- `PROFESSIONS_JEWELCRAFTING_GEMSTONES_EMERALD`  `PROFESSIONS_JEWELCRAFTING_GEMSTONES_ONYX`  `PROFESSIONS_JEWELCRAFTING_GEMSTONES_RUBY`  `PROFESSIONS_JEWELCRAFTING_GEMSTONES_SAPPHIRE`  `PROFESSION_RECIPE_COLOR`  `PROFESSION_SPEC_COLOR_ALCHEMY`
- `PROFESSION_SPEC_COLOR_ARCHAEOLOGY`  `PROFESSION_SPEC_COLOR_BLACKSMITHING`  `PROFESSION_SPEC_COLOR_COOKING`  `PROFESSION_SPEC_COLOR_ENCHANTING`  `PROFESSION_SPEC_COLOR_ENGINEERING`  `PROFESSION_SPEC_COLOR_FIRST_AID`
- `PROFESSION_SPEC_COLOR_FISHING`  `PROFESSION_SPEC_COLOR_HERBALISM`  `PROFESSION_SPEC_COLOR_INSCRIPTION`  `PROFESSION_SPEC_COLOR_JEWELCRAFTING`  `PROFESSION_SPEC_COLOR_LEATHERWORKING`  `PROFESSION_SPEC_COLOR_MINING`
- `PROFESSION_SPEC_COLOR_SKINNING`  `PROFESSION_SPEC_COLOR_TAILORING`  `PROGENITOR_MATERIAL_TEXT_COLOR`  `PROGENITOR_MATERIAL_TITLETEXT_COLOR`  `PURE_BLUE_COLOR`  `PURE_GREEN_COLOR`
- `PURE_RED_COLOR`  `PVPArenaTextString`  `PVPCellClassMixin`  `PVPCellHonorLevelMixin`  `PVPCellNameMixin`  `PVPCellStatMixin`
- `PVPCellStringMixin`  `PVPConquestRewardMixin`  `PVPFramePopup`  `PVPFramePopupAcceptButton`  `PVPFramePopupAcceptButtonText`  `PVPFramePopupBackground`
- `PVPFramePopupDeclineButton`  `PVPFramePopupDeclineButtonText`  `PVPFramePopupMinimizeButton`  `PVPFramePopupRing`  `PVPFramePopupRingIcon`  `PVPFramePopupTimer`
- `PVPFramePopupTitle`  `PVPHeaderIconMixin`  `PVPHeaderMixin`  `PVPHeaderStringMixin`  `PVPHelperFrame`  `PVPHonorRewardArtifactPowerMixin`
- `PVPHonorRewardCodeMixin`  `PVPHonorRewardCurrencyMixin`  `PVPHonorRewardInfoMixin`  `PVPHonorRewardItemMixin`  `PVPHonorRewardMixin`  `PVPHonorRewardMoneyMixin`
- `PVPHonorRewardTitleMixin`  `PVPInfoTextFont`  `PVPInfoTextString`  `PVPLootMixin`  `PVPMatchResults`  `PVPMatchResultsMixin`
- `PVPMatchResultsStoneBg`  `PVPMatchScoreboard`  `PVPMatchScoreboardMixin`  `PVPMatchScoreboardStoneBg`  `PVPMatchStyle`  `PVPMatchUtil`
- `PVPNewRatingMixin`  `PVPRankDetailFrameMixin`  `PVPRankFrame`  `PVPRankFrameButton`  `PVPRankFrameButtonDisabledTexture`  `PVPRankFrameButtonHighlightTexture`
- `PVPRankFrameButtonNormalTexture`  `PVPRankFrameButtonPushedTexture`  `PVPRankFrameIcon`  `PVPRankFrameLeft`  `PVPRankFrameMiddle`  `PVPRankFrameMixin`
- `PVPRankFrameRight`  `PVPRankFrameText`  `PVPRatedTierMixin`  `PVPReadyDialog`  `PVPReadyDialogBackground`  `PVPReadyDialogBottomArt`
- `PVPReadyDialogCloseButton`  `PVPReadyDialogEnterBattleButton`  `PVPReadyDialogEnterBattleButtonText`  `PVPReadyDialogEnterButtonMixin`  `PVPReadyDialogInstanceInfoFrame`  `PVPReadyDialogInstanceInfoFrameName`
- `PVPReadyDialogInstanceInfoFrameStatusText`  `PVPReadyDialogLabel`  `PVPReadyDialogLeaveButtonMixin`  `PVPReadyDialogLeaveQueueButton`  `PVPReadyDialogLeaveQueueButtonText`  `PVPReadyDialogRoleIcon`
- `PVPReadyDialogRoleIconTexture`  `PVPReadyDialogRoleLabel`  `PVPReadyDialogYourRoleDescription`  `PVPReadyPopup`  `PVPReadyPopupMixin`  `PVPRoleCheckPopup`
- `PVPRoleCheckPopupAcceptButton`  `PVPRoleCheckPopupAcceptButtonText`  `PVPRoleCheckPopupDeclineButton`  `PVPRoleCheckPopupDeclineButtonText`  `PVPRoleCheckPopupDescription`  `PVPRoleCheckPopupDescriptionText`
- `PVPRoleCheckPopupRoleButtonDPS`  `PVPRoleCheckPopupRoleButtonHealer`  `PVPRoleCheckPopupRoleButtonTank`  `PVPRowMixin`  `PVPScoreFrameTab1`  `PVPScoreFrameTab2`
- `PVPScoreFrameTab3`  `PVPScoreboardTab1`  `PVPScoreboardTab2`  `PVPScoreboardTab3`  `PVPSoloShuffleCellNameMixin`  `PVPSoloShuffleCellStatMixin`
- `PVPTimerFrame`  `PVPUtil`  `PVP_SCOREBOARD_ALLIANCE_ALT_CELL_COLOR`  `PVP_SCOREBOARD_ALLIANCE_ALT_ROW_COLOR`  `PVP_SCOREBOARD_ALLIANCE_CELL_COLOR`  `PVP_SCOREBOARD_ALLIANCE_ROW_COLOR`
- `PVP_SCOREBOARD_HORDE_ALT_CELL_COLOR`  `PVP_SCOREBOARD_HORDE_ALT_ROW_COLOR`  `PVP_SCOREBOARD_HORDE_CELL_COLOR`  `PVP_SCOREBOARD_HORDE_ROW_COLOR`  `PagedCellSizeGridContentFrameMixin`  `PagedCondensedVerticalGridContentFrameMixin`
- `PagedContentFrameBaseMixin`  `PagedHorizontalListContentFrameMixin`  `PagedListControlButtonMixin`  `PagedListControlMixin`  `PagedListMixin`  `PagedNaturalSizeGridContentFrameMixin`
- `PagedVerticalListContentFrameMixin`  `PagingControlsMixin`  `PanelDragBarMixin`  `PanelResizeButtonMixin`  `PanelTabButtonMixin`  `PanelTopTabButtonMixin`
- `PanningModelSceneMixin`  `PaperDollEquipmentManagerPaneMixin`  `PaperDollFrame`  `PaperDollFrameEquipSet`  `PaperDollFrameMixin`  `PaperDollFrameNewSet`
- `PaperDollFrameSaveSet`  `PaperDollItemSlotButtonBaseMixin`  `PaperDollItemSlotButtonMixin`  `PaperDollItemSocketDisplayMixin`  `PaperDollItemsFrame`  `PaperDollLevelInfo`
- `PaperDollPetLevelInfo`  `PaperDollSidebarTab1`  `PaperDollSidebarTab2`  `PaperDollSidebarTab3`  `PaperDollSidebarTab4`  `PaperDollSidebarTabMixin`
- `PaperDollSidebarTabs`  `PaperDollTabIndicators`  `PaperDollTabIndicatorsLeftTabButton`  `PaperDollTabIndicatorsRightTabButton`  `PaperDollTertiaryButtonMixin`  `PartyAuraFrameMixin`
- `PartyFrame`  `PartyFrameCounterBar`  `PartyFrameCounterBarDigit1`  `PartyFrameCounterBarDigit2`  `PartyFrameCounterBarDigit3`  `PartyFrameCounterBarDigit4`
- `PartyFrameCounterBarDigit5`  `PartyFrameCounterBarDigit6`  `PartyFrameCounterBarDigit7`  `PartyFrameFill`  `PartyFrameFlash`  `PartyFrameMixin`
- `PartyFrameStatusFrame`  `PartyFrameStatusFrameText`  `PartyMemberAuraMixin`  `PartyMemberBackgroundMixin`  `PartyMemberBuffTooltip`  `PartyMemberBuffTooltipMixin`
- `PartyMemberFrameMixin`  `PartyMemberPetFrameMixin`  `PartyUtil`  `PersonalResourceDisplayFrame`  `PersonalResourceDisplayMixin`  `PetActionBar`
- `PetActionBarButtonContainer1`  `PetActionBarButtonContainer10`  `PetActionBarButtonContainer2`  `PetActionBarButtonContainer3`  `PetActionBarButtonContainer4`  `PetActionBarButtonContainer5`
- `PetActionBarButtonContainer6`  `PetActionBarButtonContainer7`  `PetActionBarButtonContainer8`  `PetActionBarButtonContainer9`  `PetActionBarMixin`  `PetActionButton1`
- `PetActionButton10`  `PetActionButton10Border`  `PetActionButton10Cooldown`  `PetActionButton10Count`  `PetActionButton10Flash`  `PetActionButton10HotKey`
- `PetActionButton10Icon`  `PetActionButton10Name`  `PetActionButton10NormalTexture`  `PetActionButton1Border`  `PetActionButton1Cooldown`  `PetActionButton1Count`
- `PetActionButton1Flash`  `PetActionButton1HotKey`  `PetActionButton1Icon`  `PetActionButton1Name`  `PetActionButton1NormalTexture`  `PetActionButton2`
- `PetActionButton2Border`  `PetActionButton2Cooldown`  `PetActionButton2Count`  `PetActionButton2Flash`  `PetActionButton2HotKey`  `PetActionButton2Icon`
- `PetActionButton2Name`  `PetActionButton2NormalTexture`  `PetActionButton3`  `PetActionButton3Border`  `PetActionButton3Cooldown`  `PetActionButton3Count`
- `PetActionButton3Flash`  `PetActionButton3HotKey`  `PetActionButton3Icon`  `PetActionButton3Name`  `PetActionButton3NormalTexture`  `PetActionButton4`
- `PetActionButton4Border`  `PetActionButton4Cooldown`  `PetActionButton4Count`  `PetActionButton4Flash`  `PetActionButton4HotKey`  `PetActionButton4Icon`
- `PetActionButton4Name`  `PetActionButton4NormalTexture`  `PetActionButton5`  `PetActionButton5Border`  `PetActionButton5Cooldown`  `PetActionButton5Count`
- `PetActionButton5Flash`  `PetActionButton5HotKey`  `PetActionButton5Icon`  `PetActionButton5Name`  `PetActionButton5NormalTexture`  `PetActionButton6`
- `PetActionButton6Border`  `PetActionButton6Cooldown`  `PetActionButton6Count`  `PetActionButton6Flash`  `PetActionButton6HotKey`  `PetActionButton6Icon`
- `PetActionButton6Name`  `PetActionButton6NormalTexture`  `PetActionButton7`  `PetActionButton7Border`  `PetActionButton7Cooldown`  `PetActionButton7Count`
- `PetActionButton7Flash`  `PetActionButton7HotKey`  `PetActionButton7Icon`  `PetActionButton7Name`  `PetActionButton7NormalTexture`  `PetActionButton8`
- `PetActionButton8Border`  `PetActionButton8Cooldown`  `PetActionButton8Count`  `PetActionButton8Flash`  `PetActionButton8HotKey`  `PetActionButton8Icon`
- `PetActionButton8Name`  `PetActionButton8NormalTexture`  `PetActionButton9`  `PetActionButton9Border`  `PetActionButton9Cooldown`  `PetActionButton9Count`
- `PetActionButton9Flash`  `PetActionButton9HotKey`  `PetActionButton9Icon`  `PetActionButton9Name`  `PetActionButton9NormalTexture`  `PetActionButtonMixin`
- `PetAttackModeTexture`  `PetBattleFrame`  `PetBattleFrameCooldownFlash`  `PetBattleFrameText`  `PetBattleFrameXPBar`  `PetBattleFrameXPBarLeft`
- `PetBattleFrameXPBarMiddle`  `PetBattleFrameXPBarRight`  `PetBattlePrimaryAbilityTooltip`  `PetBattlePrimaryUnitTooltip`  `PetBattleQueueReadyFrame`  `PetBattleQueueReadyFrameText`
- `PetBattleXPBarDiv1`  `PetBattleXPBarDiv2`  `PetBattleXPBarDiv3`  `PetBattleXPBarDiv4`  `PetBattleXPBarDiv5`  `PetBattleXPBarDiv6`
- `PetCastingBarFrame`  `PetCastingBarMixin`  `PetCharacterLevelText`  `PetExpBarMixin`  `PetExpColoredProgressBarMixin`  `PetFrame`
- `PetFrameFlash`  `PetFrameHappiness`  `PetFrameHealAbsorbBar`  `PetFrameHealthBar`  `PetFrameHealthBarMask`  `PetFrameHealthBarText`
- `PetFrameHealthBarTextLeft`  `PetFrameHealthBarTextRight`  `PetFrameManaBar`  `PetFrameManaBarMask`  `PetFrameManaBarText`  `PetFrameManaBarTextLeft`
- `PetFrameManaBarTextRight`  `PetFrameMixin`  `PetFrameMyHealPredictionBar`  `PetFrameOtherHealPredictionBar`  `PetFrameOverAbsorbGlow`  `PetFrameOverHealAbsorbGlow`
- `PetFrameTexture`  `PetFrameTotalAbsorbBar`  `PetHappinessIndicatorMixin`  `PetHealthBarMixin`  `PetHitIndicator`  `PetManaBarMixin`
- `PetName`  `PetPaperDollFrameExpBar`  `PetPaperDollPetHappinessInfo`  `PetPortrait`  `PetStableCostLabel`  `PetStableCostMoneyFrame`
- `PetStableCostMoneyFrameCopperButton`  `PetStableCostMoneyFrameCopperButtonText`  `PetStableCostMoneyFrameGoldButton`  `PetStableCostMoneyFrameGoldButtonText`  `PetStableCostMoneyFrameSilverButton`  `PetStableCostMoneyFrameSilverButtonText`
- `PetStableCostMoneyFrameTrialErrorButton`  `PetStableCurrentPet`  `PetStableCurrentPetIconTexture`  `PetStableFrame`  `PetStableFrameBg`  `PetStableFrameBottom`
- `PetStableFrameBottomLeft`  `PetStableFrameBottomRight`  `PetStableFrameCloseButton`  `PetStableFrameLeft`  `PetStableFramePortrait`  `PetStableFrameRight`
- `PetStableFrameText`  `PetStableFrameTitleText`  `PetStableFrameTop`  `PetStableFrameTopLeft`  `PetStableFrameTopRight`  `PetStableLevelText`
- `PetStableLoyaltyText`  `PetStableMoneyFrame`  `PetStableMoneyFrameCopperButton`  `PetStableMoneyFrameCopperButtonText`  `PetStableMoneyFrameGoldButton`  `PetStableMoneyFrameGoldButtonText`
- `PetStableMoneyFrameSilverButton`  `PetStableMoneyFrameSilverButtonText`  `PetStableMoneyFrameTrialErrorButton`  `PetStablePurchaseButtonMixin`  `PetStableSlotMixin`  `PetStableSlotText`
- `PetStableStabledPet1`  `PetStableStabledPet1IconTexture`  `PetStableStabledPet2`  `PetStableStabledPet2IconTexture`  `PetTamerDataProviderMixin`  `PetTamerPinMixin`
- `PetitionFrame`  `PetitionFrameBg`  `PetitionFrameCancelButton`  `PetitionFrameCancelButtonText`  `PetitionFrameCharterName`  `PetitionFrameCharterTitle`
- `PetitionFrameCloseButton`  `PetitionFrameInset`  `PetitionFrameInstructions`  `PetitionFrameMasterName`  `PetitionFrameMasterTitle`  `PetitionFrameMemberName1`
- `PetitionFrameMemberName2`  `PetitionFrameMemberName3`  `PetitionFrameMemberName4`  `PetitionFrameMemberName5`  `PetitionFrameMemberName6`  `PetitionFrameMemberName7`
- `PetitionFrameMemberName8`  `PetitionFrameMemberName9`  `PetitionFrameMemberTitle`  `PetitionFrameNpcNameText`  `PetitionFramePortrait`  `PetitionFrameRenameButton`
- `PetitionFrameRenameButtonText`  `PetitionFrameRequestButton`  `PetitionFrameRequestButtonText`  `PetitionFrameSignButton`  `PetitionFrameSignButtonText`  `PetitionFrameTitleText`
- `PetitionNpcNameFrame`  `PingFrame`  `PingListenerFrame`  `PingSystemMixin`  `PingSystemTutorial`  `PingSystemTutorialBg`
- `PingSystemTutorialCloseButton`  `PingSystemTutorialInset`  `PingSystemTutorialMixin`  `PingSystemTutorialPortrait`  `PingSystemTutorialTitleText`  `PingUtil`
- `PingableTypeMixin`  `PingableType_ActionButtonMixin`  `PingableType_CooldownViewerItemMixin`  `PingableType_PlayerUnitFrameMixin`  `PingableType_UnitFrameMixin`  `PixelUtil`
- `PlayerBottomManagedFrameContainer`  `PlayerBottomManagedFrameContainerMixin`  `PlayerBuffTimerManager`  `PlayerCastingBarFrame`  `PlayerCastingBarFrameMixin`  `PlayerCastingBarMixin`
- `PlayerFrame`  `PlayerFrameAlternatePowerBarArea`  `PlayerFrameAlternatePowerBarBaseMixin`  `PlayerFrameGroupIndicatorText`  `PlayerFrameMixin`  `PlayerInteractionFrameManagerMixin`
- `PlayerLevelText`  `PlayerLocation`  `PlayerLocationMixin`  `PlayerMovementFrameFader`  `PlayerName`  `PlayerPVPTimerText`
- `PlayerPowerBarAlt`  `PlayerPowerBarAltCounterBar`  `PlayerPowerBarAltCounterBarDigit1`  `PlayerPowerBarAltCounterBarDigit2`  `PlayerPowerBarAltCounterBarDigit3`  `PlayerPowerBarAltCounterBarDigit4`
- `PlayerPowerBarAltCounterBarDigit5`  `PlayerPowerBarAltCounterBarDigit6`  `PlayerPowerBarAltCounterBarDigit7`  `PlayerPowerBarAltFill`  `PlayerPowerBarAltFlash`  `PlayerPowerBarAltMixin`
- `PlayerPowerBarAltStatusFrame`  `PlayerPowerBarAltStatusFrameText`  `PlayerSpellsMicroButton`  `PlayerSpellsMicroButtonMixin`  `PlayerSpellsUtil`  `PlayerUtil`
- `PlayersPlotPinMixin`  `PlunderstormCircleBasePinMixin`  `PlunderstormCircleDataProviderMixin`  `PlunderstormFramePopup`  `PlunderstormFramePopupText`  `PlunderstormInnerCirclePinMixin`
- `PlunderstormOuterCirclePinMixin`  `PlunderstormQueuePopupMixin`  `PointsOffsetAnimationMixin`  `PopupEventManager`  `PortraitFrameFlatBaseMixin`  `PortraitFrameMixin`
- `PossessActionBar`  `PossessActionBarButtonContainer1`  `PossessActionBarButtonContainer2`  `PossessActionBarMixin`  `PossessButton1`  `PossessButton1Border`
- `PossessButton1Cooldown`  `PossessButton1Count`  `PossessButton1Flash`  `PossessButton1HotKey`  `PossessButton1Icon`  `PossessButton1Name`
- `PossessButton1NormalTexture`  `PossessButton2`  `PossessButton2Border`  `PossessButton2Cooldown`  `PossessButton2Count`  `PossessButton2Flash`
- `PossessButton2HotKey`  `PossessButton2Icon`  `PossessButton2Name`  `PossessButton2NormalTexture`  `PossessButtonMixin`  `PowerBarColor`
- `PowerDependencyLineMixin`  `PredictedSettingBaseMixin`  `PredictedSettingMixin`  `PredictedToggleMixin`  `PrestigeLevelUpBanner`  `PriceFont`
- `PriceFontGray`  `PriceFontGreen`  `PriceFontRed`  `PriceFontWhite`  `PriceFontYellow`  `PriestAlternatePowerBarMixin`
- `PrimaryChatFrameMixin`  `PrivateAuraAnchorSettingsContainerMixin`  `PrivateRaidBossEmoteFrameAnchor`  `PrivateRaidBossEmoteFrameAnchorMixin`  `ProfessionMicroButton`  `ProfessionMicroButtonMixin`
- `Professions`  `ProfessionsBookRightTabMixin`  `ProfessionsButtonMixin`  `ProfessionsConcentrateToggleButtonMixin`  `ProfessionsCrafterDetailsStatLineMixin`  `ProfessionsCrafterTableCellCommissionMixin`
- `ProfessionsCrafterTableCellCustomerNameMixin`  `ProfessionsCrafterTableCellExpirationMixin`  `ProfessionsCrafterTableCellItemNameMixin`  `ProfessionsCrafterTableCellNameMixin`  `ProfessionsCrafterTableCellNumAvailableMixin`  `ProfessionsCrafterTableCellQualityMixin`
- `ProfessionsCrafterTableCellReagentsMixin`  `ProfessionsCrafterTableCellTipMixin`  `ProfessionsCrafterTableHeaderStringMixin`  `ProfessionsCurrencyMixin`  `ProfessionsCurrencyWithLabelMixin`  `ProfessionsCustomerTableCellExpirationMixin`
- `ProfessionsCustomerTableCellIlvlMixin`  `ProfessionsCustomerTableCellItemNameMixin`  `ProfessionsCustomerTableCellLevelMixin`  `ProfessionsCustomerTableCellSkillMixin`  `ProfessionsCustomerTableCellSlotsMixin`  `ProfessionsCustomerTableCellStatusMixin`
- `ProfessionsCustomerTableCellTypeMixin`  `ProfessionsEnchantSlotMixin`  `ProfessionsFavoriteButtonMixin`  `ProfessionsFlyoutCurrencyButtonMixin`  `ProfessionsFlyoutItemButtonMixin`  `ProfessionsFlyoutMixin`
- `ProfessionsFrameRightTabMixin`  `ProfessionsQualityDialogMixin`  `ProfessionsQualityMeterMixin`  `ProfessionsRankBarDropdownMixin`  `ProfessionsRankBarMixin`  `ProfessionsReagentContainerMixin`
- `ProfessionsReagentSlotButtonMixin`  `ProfessionsReagentSlotMixin`  `ProfessionsRecipeCrafterDetailsMixin`  `ProfessionsRecipeListCategoryMixin`  `ProfessionsRecipeListMixin`  `ProfessionsRecipeListPanelMixin`
- `ProfessionsRecipeListRecipeMixin`  `ProfessionsRecipeSchematicFormMixin`  `ProfessionsRecipeSlotBaseMixin`  `ProfessionsRecipeTracker`  `ProfessionsRecipeTrackerMixin`  `ProfessionsRecipeTransactionMixin`
- `ProfessionsRecraftInputSlotMixin`  `ProfessionsRecraftOutputSlotMixin`  `ProfessionsRecraftSlotMixin`  `ProfessionsSalvageSlotMixin`  `ProfessionsSortOrder`  `ProfessionsTableBuilderMixin`
- `ProfessionsTableCellTextMixin`  `ProfessionsTableConstants`  `ProfessionsUtil`  `PromptedBindingFooterMixin`  `PromptedBindingMixin`  `PropertyBindingMixin`
- `PropertyButtonMixin`  `PropertyFontStringMixin`  `PropertySliderMixin`  `ProxyConvertableMixin`  `ProxySettingMixin`  `ProxyUtil`
- `PureApiTestDB`  `PvPObjectiveBannerFrame`  `PvPTalentsSearchSourceMixin`  `PvpRoleButtonWithCountMixin`  `PvpRolelessButtonMixin`  `PvpTalentSlotMixin`
- `QUEST_ACCOUNT_COMPLETED_NOTICE_FONT_COLOR`  `QUEST_ACTIVE_TRIVIAL_GRAY`  `QUEST_INELIGIBLE_GRAY`  `QUEST_OBJECTIVE_COMPLETED_FONT_COLOR`  `QUEST_OBJECTIVE_COMPLETED_FONT_COLOR_DARK_BACKGROUND`  `QUEST_OBJECTIVE_DISABLED_FONT_COLOR`
- `QUEST_OBJECTIVE_DISABLED_HIGHLIGHT_FONT_COLOR`  `QUEST_OBJECTIVE_FONT_COLOR`  `QUEST_OBJECTIVE_HIGHLIGHT_FONT_COLOR`  `QUEST_REWARD_CONTEXT_FONT_COLOR`  `QUEST_TAG_ATLAS`  `QUEST_TAG_DUNGEON_TYPES`
- `QUEST_TEMPLATE_DETAIL`  `QUEST_TEMPLATE_LOG`  `QUEST_TEMPLATE_MAP_DETAILS`  `QUEST_TEMPLATE_MAP_REWARDS`  `QUEST_TEMPLATE_REWARD`  `QUICK_JOIN_CONFIG`
- `QuestAccountCompletedNoticeMixin`  `QuestBlobDataProviderMixin`  `QuestBlobPinMixin`  `QuestCache`  `QuestDataProviderMixin`  `QuestDetailScrollChildFrame`
- `QuestDetailScrollFrame`  `QuestDifficultyColors`  `QuestDifficultyHighlightColors`  `QuestDifficulty_Difficult`  `QuestDifficulty_Header`  `QuestDifficulty_Impossible`
- `QuestDifficulty_Standard`  `QuestDifficulty_Trivial`  `QuestDifficulty_VeryDifficult`  `QuestEventListener`  `QuestFont`  `QuestFontHighlightHuge`
- `QuestFontLeft`  `QuestFontNormalHuge`  `QuestFontNormalLarge`  `QuestFontNormalSmall`  `QuestFont_30`  `QuestFont_39`
- `QuestFont_Enormous`  `QuestFont_Huge`  `QuestFont_Large`  `QuestFont_Outline_Huge`  `QuestFont_Shadow_Enormous`  `QuestFont_Shadow_Huge`
- `QuestFont_Shadow_Small`  `QuestFont_Shadow_Super_Huge`  `QuestFont_Super_Huge`  `QuestFont_Super_Huge_Outline`  `QuestFrame`  `QuestFrameAcceptButton`
- `QuestFrameAcceptButtonText`  `QuestFrameBg`  `QuestFrameCloseButton`  `QuestFrameCompleteButton`  `QuestFrameCompleteButtonText`  `QuestFrameCompleteQuestButton`
- `QuestFrameCompleteQuestButtonText`  `QuestFrameDeclineButton`  `QuestFrameDeclineButtonText`  `QuestFrameDetailPanel`  `QuestFrameDetailPanelBg`  `QuestFrameDetailPanelMaterialBotLeft`
- `QuestFrameDetailPanelMaterialBotRight`  `QuestFrameDetailPanelMaterialTopLeft`  `QuestFrameDetailPanelMaterialTopRight`  `QuestFrameGoodbyeButton`  `QuestFrameGoodbyeButtonText`  `QuestFrameGreetingGoodbyeButton`
- `QuestFrameGreetingGoodbyeButtonText`  `QuestFrameGreetingPanel`  `QuestFrameGreetingPanelBg`  `QuestFrameGreetingPanelMaterialBotLeft`  `QuestFrameGreetingPanelMaterialBotRight`  `QuestFrameGreetingPanelMaterialTopLeft`
- `QuestFrameGreetingPanelMaterialTopRight`  `QuestFrameInset`  `QuestFrameModelSceneMixin`  `QuestFramePortrait`  `QuestFrameProgressPanel`  `QuestFrameProgressPanelBg`
- `QuestFrameProgressPanelMaterialBotLeft`  `QuestFrameProgressPanelMaterialBotRight`  `QuestFrameProgressPanelMaterialTopLeft`  `QuestFrameProgressPanelMaterialTopRight`  `QuestFrameRewardPanel`  `QuestFrameRewardPanelBg`
- `QuestFrameRewardPanelMaterialBotLeft`  `QuestFrameRewardPanelMaterialBotRight`  `QuestFrameRewardPanelMaterialTopLeft`  `QuestFrameRewardPanelMaterialTopRight`  `QuestFrameTitleText`  `QuestGreetingFrameHorizontalBreak`
- `QuestGreetingScrollChildFrame`  `QuestGreetingScrollFrame`  `QuestHubPinGlowMixin`  `QuestHubPinMixin`  `QuestInfoAnchor`  `QuestInfoDescriptionHeader`
- `QuestInfoDescriptionText`  `QuestInfoFrame`  `QuestInfoGroupSize`  `QuestInfoItemHighlight`  `QuestInfoMoneyFrame`  `QuestInfoMoneyFrameCopperButton`
- `QuestInfoMoneyFrameCopperButtonText`  `QuestInfoMoneyFrameGoldButton`  `QuestInfoMoneyFrameGoldButtonText`  `QuestInfoMoneyFrameSilverButton`  `QuestInfoMoneyFrameSilverButtonText`  `QuestInfoObjective1`
- `QuestInfoObjectivesFrame`  `QuestInfoObjectivesHeader`  `QuestInfoObjectivesText`  `QuestInfoPlayerTitleFrame`  `QuestInfoQuestType`  `QuestInfoReputationRewardButtonMixin`
- `QuestInfoRequiredMoneyDisplay`  `QuestInfoRequiredMoneyDisplayCopperButton`  `QuestInfoRequiredMoneyDisplayCopperButtonText`  `QuestInfoRequiredMoneyDisplayGoldButton`  `QuestInfoRequiredMoneyDisplayGoldButtonText`  `QuestInfoRequiredMoneyDisplaySilverButton`
- `QuestInfoRequiredMoneyDisplaySilverButtonText`  `QuestInfoRequiredMoneyFrame`  `QuestInfoRequiredMoneyText`  `QuestInfoRewardItemMixin`  `QuestInfoRewardSpellCodeMixin`  `QuestInfoRewardText`
- `QuestInfoRewardsFrame`  `QuestInfoRewardsFrameCount`  `QuestInfoRewardsFrameIconTexture`  `QuestInfoRewardsFrameName`  `QuestInfoRewardsFrameNameFrame`  `QuestInfoRewardsFrameQuestInfoItem1`
- `QuestInfoRewardsFrameQuestInfoItem1Count`  `QuestInfoRewardsFrameQuestInfoItem1IconTexture`  `QuestInfoRewardsFrameQuestInfoItem1Name`  `QuestInfoRewardsFrameQuestInfoItem1NameFrame`  `QuestInfoSealFrame`  `QuestInfoSkillPointFrame`
- `QuestInfoSkillPointFrameCount`  `QuestInfoSkillPointFrameIconTexture`  `QuestInfoSkillPointFrameName`  `QuestInfoSkillPointFrameNameFrame`  `QuestInfoSpacerFrame`  `QuestInfoSpecialObjectivesFrame`
- `QuestInfoSpellObjectiveFrame`  `QuestInfoSpellObjectiveFrameIconTexture`  `QuestInfoSpellObjectiveFrameName`  `QuestInfoSpellObjectiveFrameNameFrame`  `QuestInfoSpellObjectiveFrameSpellBorder`  `QuestInfoSpellObjectiveLearnLabel`
- `QuestInfoTimerFrame`  `QuestInfoTimerText`  `QuestInfoTitleHeader`  `QuestInfoXPFrame`  `QuestLogButtonTypes`  `QuestLogCount`
- `QuestLogDisplayMode`  `QuestLogHeaderCodeMixin`  `QuestLogMicroButton`  `QuestLogMicroButtonMixin`  `QuestLogMixin`  `QuestLogObjectiveMixin`
- `QuestLogOwnerMixin`  `QuestLogPopupDetailFrame`  `QuestLogPopupDetailFrameAbandonButton`  `QuestLogPopupDetailFrameAbandonButtonText`  `QuestLogPopupDetailFrameBg`  `QuestLogPopupDetailFrameCloseButton`
- `QuestLogPopupDetailFrameInset`  `QuestLogPopupDetailFrameMaterialBotLeft`  `QuestLogPopupDetailFrameMaterialBotRight`  `QuestLogPopupDetailFrameMaterialTopLeft`  `QuestLogPopupDetailFrameMaterialTopRight`  `QuestLogPopupDetailFramePortrait`
- `QuestLogPopupDetailFrameScrollFrame`  `QuestLogPopupDetailFrameShareButton`  `QuestLogPopupDetailFrameShareButtonText`  `QuestLogPopupDetailFrameTitleText`  `QuestLogPopupDetailFrameTrackButton`  `QuestLogPopupDetailFrameTrackButtonText`
- `QuestLogPopupDetailMixin`  `QuestLogQuestCount`  `QuestLogQuestDetailsMixin`  `QuestLogScrollFrameMixin`  `QuestLogSearchBoxMixin`  `QuestLogSettingsButtonMixin`
- `QuestLogTitleMixin`  `QuestMapDetailsScrollFrame`  `QuestMapFrame`  `QuestMapFrameOverrides`  `QuestMapFrameText`  `QuestMapFrameUtils`
- `QuestMapRewardsFont`  `QuestModelScene`  `QuestNPCModelFrameMixin`  `QuestNPCModelNameText`  `QuestNPCModelNameTooltipFrame`  `QuestNPCModelText`
- `QuestNPCModelTextScrollChildFrame`  `QuestNPCModelTextScrollFrame`  `QuestNpcNameFrame`  `QuestObjectiveFindGroupButtonMixin`  `QuestObjectiveItemButtonMixin`  `QuestObjectiveItemGlowAnimMixin`
- `QuestObjectiveLineMixin`  `QuestObjectiveTracker`  `QuestObjectiveTrackerMixin`  `QuestOfferDataProviderMixin`  `QuestOfferPinMixin`  `QuestPinMixin`
- `QuestProgressItem1`  `QuestProgressItem1Count`  `QuestProgressItem1IconTexture`  `QuestProgressItem1Name`  `QuestProgressItem1NameFrame`  `QuestProgressItem2`
- `QuestProgressItem2Count`  `QuestProgressItem2IconTexture`  `QuestProgressItem2Name`  `QuestProgressItem2NameFrame`  `QuestProgressItem3`  `QuestProgressItem3Count`
- `QuestProgressItem3IconTexture`  `QuestProgressItem3Name`  `QuestProgressItem3NameFrame`  `QuestProgressItem4`  `QuestProgressItem4Count`  `QuestProgressItem4IconTexture`
- `QuestProgressItem4Name`  `QuestProgressItem4NameFrame`  `QuestProgressItem5`  `QuestProgressItem5Count`  `QuestProgressItem5IconTexture`  `QuestProgressItem5Name`
- `QuestProgressItem5NameFrame`  `QuestProgressItem6`  `QuestProgressItem6Count`  `QuestProgressItem6IconTexture`  `QuestProgressItem6Name`  `QuestProgressItem6NameFrame`
- `QuestProgressRequiredItemsText`  `QuestProgressRequiredMoneyFrame`  `QuestProgressRequiredMoneyFrameCopperButton`  `QuestProgressRequiredMoneyFrameCopperButtonText`  `QuestProgressRequiredMoneyFrameGoldButton`  `QuestProgressRequiredMoneyFrameGoldButtonText`
- `QuestProgressRequiredMoneyFrameSilverButton`  `QuestProgressRequiredMoneyFrameSilverButtonText`  `QuestProgressRequiredMoneyText`  `QuestProgressScrollChildFrame`  `QuestProgressScrollFrame`  `QuestProgressText`
- `QuestProgressTitleText`  `QuestRewardScrollChildFrame`  `QuestRewardScrollFrame`  `QuestScrollFrame`  `QuestScrollFrameClearButton`  `QuestScrollFrameSearchIcon`
- `QuestSessionCheckConvertToRaidDialogMixin`  `QuestSessionCheckLeavePartyDialogMixin`  `QuestSessionCheckStartDialogMixin`  `QuestSessionCheckStopDialogMixin`  `QuestSessionDataProviderMixin`  `QuestSessionDialogBodyMixin`
- `QuestSessionDialogButtonMixin`  `QuestSessionDialogMinimizeButtonMixin`  `QuestSessionDialogMixin`  `QuestSessionDialogTitleMixin`  `QuestSessionManagementMixin`  `QuestSessionManager`
- `QuestSessionManagerMixin`  `QuestSessionManagerText`  `QuestSessionMemberMixin`  `QuestSessionStartDialogMixin`  `QuestTextContrast`  `QuestTextPreviewMixin`
- `QuestTimeRemainingFormatter`  `QuestTimerButtonMixin`  `QuestTimerFrame`  `QuestTimerMixin`  `QuestTitleFont`  `QuestTitleFontBlackShadow`
- `QuestUtil`  `QuestUtilsOverrides`  `QuestsCategoryData`  `QueueReadyButtonMixin`  `QueueStatusButton`  `QueueStatusButtonIcon`
- `QueueStatusButtonMixin`  `QueueStatusFrame`  `QueueStatusFrameMixin`  `QueueTypeSelectionButtonMixin`  `QueueTypeSettingsFrameMixin`  `QuickJoinButtonMixin`
- `QuickJoinEntriesMixin`  `QuickJoinEntryMixin`  `QuickJoinFrame`  `QuickJoinFrameText`  `QuickJoinMixin`  `QuickJoinRoleSelectionFrame`
- `QuickJoinRoleSelectionFrameText`  `QuickJoinRoleSelectionMixin`  `QuickJoinSocialViewJoinButtonMixin`  `QuickJoinSocialViewMixin`  `QuickJoinToastButton`  `QuickJoinToastGroupMixin`
- `QuickJoinToastMixin`  `QuickJoinToastThrottleMixin`  `QuickKeybindButtonTemplateMixin`  `QuickKeybindFrame`  `QuickKeybindFrameMixin`  `QuickKeybindFrameText`
- `QuickKeybindTooltip`  `QuickKeybindTooltipTextLeft1`  `QuickKeybindTooltipTextLeft2`  `QuickKeybindTooltipTextRight1`  `QuickKeybindTooltipTextRight2`  `QuickKeybindTooltipTexture1`
- `QuickKeybindTooltipTexture10`  `QuickKeybindTooltipTexture11`  `QuickKeybindTooltipTexture12`  `QuickKeybindTooltipTexture13`  `QuickKeybindTooltipTexture14`  `QuickKeybindTooltipTexture15`
- `QuickKeybindTooltipTexture16`  `QuickKeybindTooltipTexture17`  `QuickKeybindTooltipTexture18`  `QuickKeybindTooltipTexture19`  `QuickKeybindTooltipTexture2`  `QuickKeybindTooltipTexture20`
- `QuickKeybindTooltipTexture21`  `QuickKeybindTooltipTexture22`  `QuickKeybindTooltipTexture23`  `QuickKeybindTooltipTexture24`  `QuickKeybindTooltipTexture25`  `QuickKeybindTooltipTexture26`
- `QuickKeybindTooltipTexture27`  `QuickKeybindTooltipTexture28`  `QuickKeybindTooltipTexture29`  `QuickKeybindTooltipTexture3`  `QuickKeybindTooltipTexture30`  `QuickKeybindTooltipTexture4`
- `QuickKeybindTooltipTexture5`  `QuickKeybindTooltipTexture6`  `QuickKeybindTooltipTexture7`  `QuickKeybindTooltipTexture8`  `QuickKeybindTooltipTexture9`  `RAFUtil`
- `RAF_VERSION_THREE_COLOR`  `RAF_VERSION_TWO_COLOR`  `RAID_CLASS_COLORS`  `RAID_TOGGLE_MAP`  `RARE_BLUE_COLOR`  `RARE_MISSION_COLOR`
- `RECENT_ALLY_FONT_COLOR`  `RED_FONT_COLOR`  `RED_THREAT_COLOR`  `REFUND_TOOLTIP_COLOR`  `RESTEDXP_TRACKER_SUMMARY_WINDOW`  `ROCKET_MAJOR_FACTION_COLOR`
- `RPETutorialInterruptMixin`  `RPETutorialInterrupt_Frame`  `RPE_FONT_COLOR`  `RTTSMixin`  `RUNEFORGE_LEGEDARY_SPEC_COLOR`  `RXP`
- `RXPActiveStepsFrame本地词元每天`  `RXPCComms`  `RXPCData`  `RXPCTrackingData`  `RXPClassIcon`  `RXPDB`
- `RXPDangerFrame`  `RXPData`  `RXPDeleteJunk`  `RXPFrame`  `RXPFrameBarContainer`  `RXPFrameCogwheel`
- `RXPFrameGuideName`  `RXPFrameGuideNameBG`  `RXPFrameGuideNameResize`  `RXPFrame_bottomFrame`  `RXPFrame_bottomFrameScrollFrame`  `RXPFrame_bottomFrameScrollFrameScrollBar`
- `RXPFrame_bottomFrameScrollFrameScrollBarScrollDownButton`  `RXPFrame_bottomFrameScrollFrameScrollBarScrollUpButton`  `RXPFrame_bottomFrameScrollFrameScrollBarThumbTexture`  `RXPFrame_bottomFrame_steps`  `RXPG_ARROW`  `RXPG_LevelMenuFrame`
- `RXPG_LevelMenuFrameButton`  `RXPG_LevelMenuFrameButtonDisabledTexture`  `RXPG_LevelMenuFrameButtonHighlightTexture`  `RXPG_LevelMenuFrameButtonNormalTexture`  `RXPG_LevelMenuFrameButtonPushedTexture`  `RXPG_LevelMenuFrameIcon`
- `RXPG_LevelMenuFrameLeft`  `RXPG_LevelMenuFrameMiddle`  `RXPG_LevelMenuFrameRight`  `RXPG_LevelMenuFrameText`  `RXPG_MenuFrame`  `RXPG_MenuFrameButton`
- `RXPG_MenuFrameButtonDisabledTexture`  `RXPG_MenuFrameButtonHighlightTexture`  `RXPG_MenuFrameButtonNormalTexture`  `RXPG_MenuFrameButtonPushedTexture`  `RXPG_MenuFrameIcon`  `RXPG_MenuFrameLeft`
- `RXPG_MenuFrameMiddle`  `RXPG_MenuFrameRight`  `RXPG_MenuFrameText`  `RXPGuides`  `RXPIcon`  `RXPInventory_DeleteJunk`
- `RXPItemFrame`  `RXPItemFrame_title`  `RXPJunkHandler`  `RXPQuestLogCleanupButton`  `RXPQuestLogCleanupButtonText`  `RXPSettings`
- `RXPTargetFrame`  `RXPTargetFrame_title`  `RXPV2GuideWindow`  `RXPV2ScrollFrame1ScrollBar`  `RXPV2ScrollFrame1ScrollBarScrollDownButton`  `RXPV2ScrollFrame1ScrollBarScrollUpButton`
- `RXPV2ScrollFrame1ScrollBarThumbTexture`  `RXP_MMMenuFrame`  `RXP_MMMenuFrameButton`  `RXP_MMMenuFrameButtonDisabledTexture`  `RXP_MMMenuFrameButtonHighlightTexture`  `RXP_MMMenuFrameButtonNormalTexture`
- `RXP_MMMenuFrameButtonPushedTexture`  `RXP_MMMenuFrameIcon`  `RXP_MMMenuFrameLeft`  `RXP_MMMenuFrameMiddle`  `RXP_MMMenuFrameRight`  `RXP_MMMenuFrameText`
- `RadialWheelButtonCooldownDoneAnimMixin`  `RadialWheelButtonMixin`  `RadialWheelCooldownMixin`  `RadialWheelCooldownOutroAnimMixin`  `RadialWheelFrameMixin`  `RadioButtonGroupMixin`
- `RafRewardDeliveredAlertSystem`  `RaidFrame`  `RaidFrameAllAssistCheckButton`  `RaidFrameAllAssistCheckButtonText`  `RaidFrameConvertToRaidButton`  `RaidFrameConvertToRaidButtonText`
- `RaidFrameCountdownMixin`  `RaidFrameEditModeMixin`  `RaidFrameEveryoneIsAssistMixin`  `RaidFrameFilterRoleDamagerMixin`  `RaidFrameFilterRoleHealerMixin`  `RaidFrameFilterRoleTankMixin`
- `RaidFrameHiddenModeToggleMixin`  `RaidFrameManagerRestrictPingsButtonMixin`  `RaidFrameNotInRaid`  `RaidFramePreviewMixin`  `RaidFrameRaidInfoButton`  `RaidFrameRaidInfoButtonText`
- `RaidFrameReadyCheckMixin`  `RaidFrameRolePollMixin`  `RaidFrameSettingsMixin`  `RaidFrameSocialAllAssistMixin`  `RaidFrameSocialClassTypeMixin`  `RaidFrameSocialGroupMixin`
- `RaidFrameSocialMixin`  `RaidFrameSocialPlayerMixin`  `RaidFrameSocialPlayerRoleIconMixin`  `RaidFrameToggleButtonMixin`  `RaidInfoCancelButton`  `RaidInfoCancelButtonText`
- `RaidInfoCloseButton`  `RaidInfoCounts`  `RaidInfoDetailFooter`  `RaidInfoDetailHeader`  `RaidInfoExtendButton`  `RaidInfoExtendButtonText`
- `RaidInfoFrame`  `RaidInfoIDLabel`  `RaidInfoIDLabelLeft`  `RaidInfoIDLabelMiddle`  `RaidInfoIDLabelRight`  `RaidInfoInstanceLabel`
- `RaidInfoInstanceLabelLeft`  `RaidInfoInstanceLabelMiddle`  `RaidInfoInstanceLabelRight`  `RaidParentFrame`  `RaidParentFrameBg`  `RaidParentFrameCloseButton`
- `RaidParentFrameInset`  `RaidParentFramePortrait`  `RaidParentFrameTab1`  `RaidParentFrameTab2`  `RaidParentFrameTitleText`  `RaidTargetingFreeSelection`
- `RaidTargetingFreeSelectionMixin`  `RaidTargetingManager`  `RaidTargetingManagerMixin`  `RaidWarningFrame`  `RaidWarningFrameMixin`  `RaidWarningUtil`
- `RandomColorStyleMenuMixin`  `RankProgressBarDisplayMixin`  `RatingMenuAge`  `RatingMenuButtonOkay`  `RatingMenuButtonOkayText`  `RatingMenuCrime`
- `RatingMenuDrugs`  `RatingMenuFrame`  `RatingMenuFrameText`  `RatingMenuViolence`  `ReadyCheckFrame`  `ReadyCheckFrameNoButton`
- `ReadyCheckFrameNoButtonText`  `ReadyCheckFrameText`  `ReadyCheckFrameYesButton`  `ReadyCheckFrameYesButtonText`  `ReadyCheckListenerFrame`  `ReadyCheckListenerFrameMixin`
- `ReadyCheckPortrait`  `ReadyStatus`  `RecentAlliesCardStateDisplayMixin`  `RecentAlliesEntryMixin`  `RecentAlliesEntryPartyButtonMixin`  `RecentAlliesEntryPinDisplayMixin`
- `RecentAlliesFrame`  `RecentAlliesListMixin`  `RecentAlliesSocialCardFriendRequestSentDisplayMixin`  `RecentAlliesSocialCardMixin`  `RecentAlliesSocialCardPartyButtonMixin`  `RecentAlliesSocialCardPinDisplayMixin`
- `RecentAlliesSocialViewMixin`  `RecentAlliesUtil`  `RecruitAFriendClaimLegacyRewardsButtonMixin`  `RecruitAFriendClaimOrViewRewardButtonMixin`  `RecruitAFriendClaimRewardButtonBaseMixin`  `RecruitAFriendFrame`
- `RecruitAFriendFrameMixin`  `RecruitAFriendFrameSocialViewMixin`  `RecruitAFriendFrameText`  `RecruitAFriendGenerateOrCopyLinkButtonMixin`  `RecruitAFriendNextRewardInfoButtonMixin`  `RecruitAFriendRecruitmentButtonMixin`
- `RecruitAFriendRecruitmentFrame`  `RecruitAFriendRecruitmentFrameMixin`  `RecruitAFriendRecruitmentFrameText`  `RecruitAFriendRewardButtonMixin`  `RecruitAFriendRewardButtonWithCheckMixin`  `RecruitAFriendRewardButtonWithFanfareMixin`
- `RecruitAFriendRewardMixin`  `RecruitAFriendRewardTabMixin`  `RecruitAFriendRewardsFrame`  `RecruitAFriendRewardsFrameMixin`  `RecruitAFriendRewardsFrameText`  `RecruitAFriendSocialViewActionButtonMixin`
- `RecruitAFriendSocialViewClaimOrViewRewardButtonMixin`  `RecruitAFriendSystemMixin`  `RecruitAFriendVersionInfoButtonMixin`  `RecruitActivityButtonMixin`  `RecruitActivityButtonModelMixin`  `RecruitListButtonMixin`
- `RecruitListButtonSocialMixin`  `RectangleMixin`  `RegionLayoutManager`  `RegionUtil`  `RenownLevelMixin`  `RenownRewardUtil`
- `ReportButtonMixin`  `ReportCheatingDialog`  `ReportCheatingDialogCancelButton`  `ReportCheatingDialogCancelButtonText`  `ReportCheatingDialogCommentFrame`  `ReportCheatingDialogCommentFrameBottom`
- `ReportCheatingDialogCommentFrameBottomLeft`  `ReportCheatingDialogCommentFrameBottomRight`  `ReportCheatingDialogCommentFrameEditBox`  `ReportCheatingDialogCommentFrameLeft`  `ReportCheatingDialogCommentFrameMiddle`  `ReportCheatingDialogCommentFrameRight`
- `ReportCheatingDialogCommentFrameTop`  `ReportCheatingDialogCommentFrameTopLeft`  `ReportCheatingDialogCommentFrameTopRight`  `ReportCheatingDialogReportButton`  `ReportCheatingDialogReportButtonText`  `ReportCheatingDialogText1`
- `ReportCheatingDialogTitle`  `ReportFrame`  `ReportFrameMixin`  `ReportFrameText`  `ReportInfo`  `ReportInfoMixin`
- `ReportScreenshotModeFrame`  `ReportingFrameMinorCategoryButtonMixin`  `ReputationBarBonusIconMixin`  `ReputationBarMixin`  `ReputationBarParagonIconMixin`  `ReputationDetailAtWarCheckboxMixin`
- `ReputationDetailFont`  `ReputationDetailFrameMixin`  `ReputationDetailInactiveCheckboxMixin`  `ReputationDetailViewRenownButtonMixin`  `ReputationDetailWatchFactionCheckboxMixin`  `ReputationEntryAccountWideIconMixin`
- `ReputationEntryMixin`  `ReputationFrame`  `ReputationFrameMixin`  `ReputationHeaderMixin`  `ReputationStatusBarMixin`  `ReputationSubHeaderMixin`
- `ReputationSubHeaderToggleCollapseButtonMixin`  `ReputationUtil`  `RequestPreferredPlaySettings`  `ResizeCheckButtonMixin`  `ResizeLayoutMixin`  `ResurrectableIndicatorMixin`
- `RewardBadgeMixin`  `RewardClaimingMixin`  `RewardTrackArtButtonMixin`  `RewardTrackButtonMixin`  `RewardTrackFrameMixin`  `RewardTrackJumpButtonMixin`
- `RewardTrackSkipLevelUpButtonMixin`  `RightManagedFrameContainer`  `RightSideTabMixin`  `RingedFrameWithTooltipMixin`  `RingedMaskedButtonMixin`  `RogueComboPointBarMixin`
- `RogueComboPointMixin`  `RogueComboPointTransitions`  `RoleChangedFrame`  `RoleCountMixin`  `RolePollPopup`  `RolePollPopupAcceptButton`
- `RolePollPopupAcceptButtonText`  `RolePollPopupCloseButton`  `RolePollPopupRoleButtonDPS`  `RolePollPopupRoleButtonHealer`  `RolePollPopupRoleButtonTank`  `RoleSelectionMixin`
- `RoleSelectionRoleMixin`  `RosterMemberMuteButtonMixin`  `RosterSelfDeafenButtonMixin`  `RosterSelfMuteButtonMixin`  `RosterToggleButtonMixin`  `RotateControlArrowButtonMixin`
- `RotateControlFrameMixin`  `RuneforgeCovenantSigilMixin`  `RuneforgeEffectOwnerMixin`  `RuneforgePowerBaseMixin`  `RuneforgeSystemMixin`  `RuneforgeUtil`
- `SCENARIO_STAGE_COLOR`  `SCENARIO_SUBTITLE_COLOR`  `SCHOOL_STRINGS`  `SELECTED_CHAT_FRAME`  `SELECTED_DOCK_FRAME`  `SELF_CAST_SETTING_VALUES`
- `SEND_MAIL_TAB_LIST`  `SEPIA_COLOR`  `SET_ITEM_COLOR`  `SHAMAN_TOTEM_PRIORITIES`  `SILVER_MATERIAL_TEXT_COLOR`  `SILVER_MATERIAL_TITLETEXT_COLOR`
- `SLASH_COMMAND`  `SLASH_COMMAND_CATEGORY`  `SMART_NAV_INPUT_DIRECTION`  `SOULBIND_CONDUIT_ENHANCED_COLOR`  `SOUNDKIT`  `SPELLBOOK_FONT_COLOR`
- `SPELLBOOK_UNLEARNED_TINT_COLOR`  `SPELL_DISPLAY_BORDER_COLOR_ATLASES`  `SPELL_LINK_COLOR`  `SPELL_SUBTEXT_COLOR`  `SQUARE_BUTTON_TEXCOORDS`  `STANDARD_TOTEM_PRIORITIES`
- `STARS_MAJOR_FACTION_COLOR`  `STATFRAME_STATTEXT_FONT_OVERRIDE`  `STATIC_CONSTANTS`  `STATUS_TEXT_DISPLAY_MODE`  `STAT_FUNCTIONS`  `STONE_MATERIAL_TEXT_COLOR`
- `STONE_MATERIAL_TITLETEXT_COLOR`  `STORM_MAJOR_FACTION_COLOR`  `SUBSCRIPTION_INTERSTITIAL_COLOR`  `SWING_TIMER_COLOR_MAIN_HAND`  `SWING_TIMER_COLOR_OFF_HAND`  `SWING_TIMER_COLOR_RANGED`
- `SavedSetsUtil`  `ScaleControlArrowButtonMixin`  `ScaleControlFrameMixin`  `ScaleToFitFrameMixin`  `ScaleToFitLayoutFrameMixin`  `ScenarioAlertSystem`
- `ScenarioBlobPinMixin`  `ScenarioChallengeModeAffixMixin`  `ScenarioDataProviderMixin`  `ScenarioObjectiveTracker`  `ScenarioObjectiveTrackerChallengeModeMixin`  `ScenarioObjectiveTrackerFindGroupButtonMixin`
- `ScenarioObjectiveTrackerMixin`  `ScenarioObjectiveTrackerProvingGroundsMixin`  `ScenarioObjectiveTrackerStageMixin`  `ScenarioPinMixin`  `ScenarioRewardsFrame`  `ScenarioRewardsFrameMixin`
- `ScenarioSpellButtonMixin`  `ScenarioTimerFrame`  `ScenarioTimerMixin`  `ScenarioTrackerProgressBarMixin`  `Scrap`  `Scrap_CharSets`
- `Scrap_Sets`  `ScreenshotModeFrameMixin`  `ScriptAnimatedEffectControllerMixin`  `ScriptAnimatedModelSceneActorMixin`  `ScriptAnimatedModelSceneMixin`  `ScriptAnimationUtil`
- `ScriptBenchmarkGarbageCollectorControlMixin`  `ScriptBenchmarkMixin`  `ScriptErrors`  `ScriptErrorsFrame`  `ScriptErrorsFrameBottom`  `ScriptErrorsFrameBottomLeft`
- `ScriptErrorsFrameBottomRight`  `ScriptErrorsFrameClose`  `ScriptErrorsFrameDialogBG`  `ScriptErrorsFrameLeft`  `ScriptErrorsFrameMixin`  `ScriptErrorsFrameRight`
- `ScriptErrorsFrameSecureMixin`  `ScriptErrorsFrameText`  `ScriptErrorsFrameTitleBG`  `ScriptErrorsFrameTop`  `ScriptErrorsFrameTopLeft`  `ScriptErrorsFrameTopRight`
- `ScriptErrorsMixin`  `ScriptedAnimationEffectsDebug`  `ScriptedAnimationEffectsUtil`  `ScrollBarMixin`  `ScrollBoxBaseMixin`  `ScrollBoxConstants`
- `ScrollBoxDragBehavior`  `ScrollBoxFactoryInitializerMixin`  `ScrollBoxLinearBaseViewMixin`  `ScrollBoxLinearViewMixin`  `ScrollBoxListBiaxalViewMixin`  `ScrollBoxListGridViewMixin`
- `ScrollBoxListLinearViewMixin`  `ScrollBoxListMixin`  `ScrollBoxListSequenceViewMixin`  `ScrollBoxListStrideMixin`  `ScrollBoxListTreeListViewMixin`  `ScrollBoxListViewMixin`
- `ScrollBoxMixin`  `ScrollBoxSelectorMixin`  `ScrollBoxTextContainerMixin`  `ScrollBoxViewMixin`  `ScrollBoxViewUtil`  `ScrollControllerMixin`
- `ScrollDirectionMixin`  `ScrollDirectionUtil`  `ScrollUtil`  `ScrollableTabsContainerMixin`  `ScrollingEditBoxMixin`  `ScrollingFlatPanelMixin`
- `ScrollingFontMixin`  `ScrollingMessageFrame`  `ScrollingMessageFrameMixin`  `ScrollingMessageFrameSecureMixin`  `SearchBoxListElementMixin`  `SearchBoxListMixin`
- `SecondaryStatusTrackingBarContainer`  `SecondsFormatter`  `SecondsFormatterConstants`  `SecondsFormatterMixin`  `SecureActionButtonMixin`  `SecureHandlersUpdateFrame`
- `SecureHoverDriverManager`  `SecureStateDriverManager`  `SecureTransferDialog`  `SecureTypes`  `SelectableButtonMixin`  `SelectableGraveyardDataProviderMixin`
- `SelectableGraveyardPinMixin`  `SelectedIconButtonMixin`  `SelectionBehaviorFlags`  `SelectionBehaviorMixin`  `SelectorButtonMixin`  `SelectorMixin`
- `SendMailAttachment1`  `SendMailAttachment10`  `SendMailAttachment10Count`  `SendMailAttachment11`  `SendMailAttachment11Count`  `SendMailAttachment12`
- `SendMailAttachment12Count`  `SendMailAttachment13`  `SendMailAttachment13Count`  `SendMailAttachment14`  `SendMailAttachment14Count`  `SendMailAttachment15`
- `SendMailAttachment15Count`  `SendMailAttachment16`  `SendMailAttachment16Count`  `SendMailAttachment1Count`  `SendMailAttachment2`  `SendMailAttachment2Count`
- `SendMailAttachment3`  `SendMailAttachment3Count`  `SendMailAttachment4`  `SendMailAttachment4Count`  `SendMailAttachment5`  `SendMailAttachment5Count`
- `SendMailAttachment6`  `SendMailAttachment6Count`  `SendMailAttachment7`  `SendMailAttachment7Count`  `SendMailAttachment8`  `SendMailAttachment8Count`
- `SendMailAttachment9`  `SendMailAttachment9Count`  `SendMailBodyEditBox`  `SendMailButtonMixin`  `SendMailCODButton`  `SendMailCODButtonText`
- `SendMailCancelButton`  `SendMailCancelButtonText`  `SendMailCostMoneyFrame`  `SendMailCostMoneyFrameCopperButton`  `SendMailCostMoneyFrameCopperButtonText`  `SendMailCostMoneyFrameGoldButton`
- `SendMailCostMoneyFrameGoldButtonText`  `SendMailCostMoneyFrameSilverButton`  `SendMailCostMoneyFrameSilverButtonText`  `SendMailCostMoneyFrameTrialErrorButton`  `SendMailErrorCoin`  `SendMailErrorText`
- `SendMailFrame`  `SendMailFrameLockSendMail`  `SendMailFrameLockSendMailBlackFilter`  `SendMailHorizontalBarLeft`  `SendMailHorizontalBarLeft2`  `SendMailMailButton`
- `SendMailMailButtonText`  `SendMailMixin`  `SendMailMoney`  `SendMailMoneyBg`  `SendMailMoneyBgLeft`  `SendMailMoneyBgMiddle`
- `SendMailMoneyBgRight`  `SendMailMoneyButton`  `SendMailMoneyCopper`  `SendMailMoneyCopperLeft`  `SendMailMoneyCopperMiddle`  `SendMailMoneyCopperRight`
- `SendMailMoneyFrame`  `SendMailMoneyFrameCopperButton`  `SendMailMoneyFrameCopperButtonText`  `SendMailMoneyFrameGoldButton`  `SendMailMoneyFrameGoldButtonText`  `SendMailMoneyFrameSilverButton`
- `SendMailMoneyFrameSilverButtonText`  `SendMailMoneyFrameTrialErrorButton`  `SendMailMoneyGold`  `SendMailMoneyGoldLeft`  `SendMailMoneyGoldMiddle`  `SendMailMoneyGoldRight`
- `SendMailMoneyInset`  `SendMailMoneySilver`  `SendMailMoneySilverLeft`  `SendMailMoneySilverMiddle`  `SendMailMoneySilverRight`  `SendMailMoneyText`
- `SendMailNameEditBox`  `SendMailNameEditBoxLeft`  `SendMailNameEditBoxMiddle`  `SendMailNameEditBoxRight`  `SendMailScrollChildFrame`  `SendMailScrollChildMixin`
- `SendMailScrollFrame`  `SendMailScrollFrameGamepadFocusAreaMixin`  `SendMailSendMoneyButton`  `SendMailSendMoneyButtonText`  `SendMailSubjectEditBox`  `SendMailSubjectEditBoxLeft`
- `SendMailSubjectEditBoxMiddle`  `SendMailSubjectEditBoxRight`  `SendStationeryBackgroundLeft`  `SendStationeryBackgroundRight`  `Separator`  `SequencerMixin`
- `ServicesLogoutPopup`  `SettingMixin`  `Settings`  `SettingsAdvancedCheckboxSliderMixin`  `SettingsAdvancedControlNarrationMixin`  `SettingsAdvancedDropdownMixin`
- `SettingsAdvancedQualityControlsMixin`  `SettingsAdvancedQualitySectionMixin`  `SettingsAdvancedSliderMixin`  `SettingsAudioLocaleDropdownMixin`  `SettingsButtonControlMixin`  `SettingsButtonNarrationContextMixin`
- `SettingsCallbackHandleContainerMixin`  `SettingsCallbackRegistry`  `SettingsCategoryListButtonMixin`  `SettingsCategoryListHeaderMixin`  `SettingsCategoryListMixin`  `SettingsCategoryMixin`
- `SettingsCheckboxControlMixin`  `SettingsCheckboxDropdownControlMixin`  `SettingsCheckboxMixin`  `SettingsCheckboxNarrationContextMixin`  `SettingsCheckboxSliderControlMixin`  `SettingsCheckboxWithButtonControlMixin`
- `SettingsCheckboxWithColorSwatchControlMixin`  `SettingsColorSwatchControlMixin`  `SettingsColorSwatchMixin`  `SettingsControlMixin`  `SettingsDropdownControlMixin`  `SettingsDropdownNarrationContextMixin`
- `SettingsElementHierarchyMixin`  `SettingsExpandableSectionInitializer`  `SettingsExpandableSectionMixin`  `SettingsInbound`  `SettingsKeybindingPrefaceMixin`  `SettingsKeybindingSectionMixin`
- `SettingsLanguageDropdownControlMixin`  `SettingsLanguageDropdownMixin`  `SettingsLayoutMixin`  `SettingsListElementInitializer`  `SettingsListElementMixin`  `SettingsListMixin`
- `SettingsListPanelInitializer`  `SettingsListSearchCategoryMixin`  `SettingsListSectionHeaderMixin`  `SettingsNewTagMixin`  `SettingsPanel`  `SettingsPanelClearButton`
- `SettingsPanelHighlightTexture`  `SettingsPanelMixin`  `SettingsPanelNormalTexture`  `SettingsPanelPushedTexture`  `SettingsPanelSearchIcon`  `SettingsPanelText`
- `SettingsRegistrar`  `SettingsSearchableElementMixin`  `SettingsSliderControlMixin`  `SettingsSliderNarrationContextMixin`  `SettingsSliderOptionsMixin`  `SettingsTabNarrationMixin`
- `SettingsTooltip`  `SettingsTooltipTextLeft1`  `SettingsTooltipTextLeft2`  `SettingsTooltipTextRight1`  `SettingsTooltipTextRight2`  `SettingsTooltipTexture1`
- `SettingsTooltipTexture10`  `SettingsTooltipTexture11`  `SettingsTooltipTexture12`  `SettingsTooltipTexture13`  `SettingsTooltipTexture14`  `SettingsTooltipTexture15`
- `SettingsTooltipTexture16`  `SettingsTooltipTexture17`  `SettingsTooltipTexture18`  `SettingsTooltipTexture19`  `SettingsTooltipTexture2`  `SettingsTooltipTexture20`
- `SettingsTooltipTexture21`  `SettingsTooltipTexture22`  `SettingsTooltipTexture23`  `SettingsTooltipTexture24`  `SettingsTooltipTexture25`  `SettingsTooltipTexture26`
- `SettingsTooltipTexture27`  `SettingsTooltipTexture28`  `SettingsTooltipTexture29`  `SettingsTooltipTexture3`  `SettingsTooltipTexture30`  `SettingsTooltipTexture4`
- `SettingsTooltipTexture5`  `SettingsTooltipTexture6`  `SettingsTooltipTexture7`  `SettingsTooltipTexture8`  `SettingsTooltipTexture9`  `ShardTransferImminentFrame`
- `ShardTransferImminentFrameGlowFrame`  `ShardTransferImminentFrameGlowFrameAnimIn`  `ShardTransferImminentFrameText`  `ShardTransferImminentMinimizeButton`  `ShardTransferImminentMinimizeButtonGlowFrame`  `ShardTransferImminentMinimizeButtonGlowFrameAnimIn`
- `ShardTransferImminentMinimizeMixin`  `ShardTransferImminentMixin`  `SharedCollectionUtil`  `SharedEditBoxMixin`  `SharedReportFrameMixin`  `SharedTooltipDefaultContainer`
- `ShoppingTooltip1`  `ShoppingTooltip1TextLeft1`  `ShoppingTooltip1TextLeft2`  `ShoppingTooltip1TextRight1`  `ShoppingTooltip1TextRight2`  `ShoppingTooltip1Texture1`
- `ShoppingTooltip1Texture10`  `ShoppingTooltip1Texture11`  `ShoppingTooltip1Texture12`  `ShoppingTooltip1Texture13`  `ShoppingTooltip1Texture14`  `ShoppingTooltip1Texture15`
- `ShoppingTooltip1Texture16`  `ShoppingTooltip1Texture17`  `ShoppingTooltip1Texture18`  `ShoppingTooltip1Texture19`  `ShoppingTooltip1Texture2`  `ShoppingTooltip1Texture20`
- `ShoppingTooltip1Texture21`  `ShoppingTooltip1Texture22`  `ShoppingTooltip1Texture23`  `ShoppingTooltip1Texture24`  `ShoppingTooltip1Texture25`  `ShoppingTooltip1Texture26`
- `ShoppingTooltip1Texture27`  `ShoppingTooltip1Texture28`  `ShoppingTooltip1Texture29`  `ShoppingTooltip1Texture3`  `ShoppingTooltip1Texture30`  `ShoppingTooltip1Texture4`
- `ShoppingTooltip1Texture5`  `ShoppingTooltip1Texture6`  `ShoppingTooltip1Texture7`  `ShoppingTooltip1Texture8`  `ShoppingTooltip1Texture9`  `ShoppingTooltip2`
- `ShoppingTooltip2TextLeft1`  `ShoppingTooltip2TextLeft2`  `ShoppingTooltip2TextRight1`  `ShoppingTooltip2TextRight2`  `ShoppingTooltip2Texture1`  `ShoppingTooltip2Texture10`
- `ShoppingTooltip2Texture11`  `ShoppingTooltip2Texture12`  `ShoppingTooltip2Texture13`  `ShoppingTooltip2Texture14`  `ShoppingTooltip2Texture15`  `ShoppingTooltip2Texture16`
- `ShoppingTooltip2Texture17`  `ShoppingTooltip2Texture18`  `ShoppingTooltip2Texture19`  `ShoppingTooltip2Texture2`  `ShoppingTooltip2Texture20`  `ShoppingTooltip2Texture21`
- `ShoppingTooltip2Texture22`  `ShoppingTooltip2Texture23`  `ShoppingTooltip2Texture24`  `ShoppingTooltip2Texture25`  `ShoppingTooltip2Texture26`  `ShoppingTooltip2Texture27`
- `ShoppingTooltip2Texture28`  `ShoppingTooltip2Texture29`  `ShoppingTooltip2Texture3`  `ShoppingTooltip2Texture30`  `ShoppingTooltip2Texture4`  `ShoppingTooltip2Texture5`
- `ShoppingTooltip2Texture6`  `ShoppingTooltip2Texture7`  `ShoppingTooltip2Texture8`  `ShoppingTooltip2Texture9`  `ShrinkUntilTruncateFontStringMixin`  `SideDressUpFrame`
- `SideDressUpFrameBackgroundBot`  `SideDressUpFrameBackgroundTop`  `SideDressUpFrameCloseButton`  `SideDressUpFrameText`  `SideDressUpFrameTop`  `SideDressUpModelFrameFrameMixin`
- `SidePanelTabButtonMixin`  `SimpleCheckout`  `SimpleCheckoutInboundInterface`  `SimpleTooltipConstants`  `SimpleTooltipRegionMixin`  `SkillDetailFrameMixin`
- `SkillLineSpecsUnlockedAlertFrameMixin`  `SkillLineSpecsUnlockedAlertSystem`  `SkillsBarMixin`  `SkillsEntryMixin`  `SkillsFrame`  `SkillsFrameMixin`
- `SkillsHeaderMixin`  `SkillsSubHeaderMixin`  `SkillsSubHeaderToggleCollapseButtonMixin`  `SkipTutorialButton`  `SkipTutorialButtonText`  `SlashCmdList`
- `SlashCommandUtil`  `SliderAndEditControlMixin`  `SliderControlFrameMixin`  `SliderWithButtonsAndLabelMixin`  `SmallActionButtonMixin`  `SmallCatalogShopHousingCurrencyCardMixin`
- `SmallCatalogShopProductCardMixin`  `SmallMoneyFrameMixin`  `SmallQuestInfoRewardItemMixin`  `SmartNavigation`  `SmartNavigationDebug`  `SmartNavigationMixin`
- `SmartNavigationSecureHelper`  `SmoothStatusBarMixin`  `SocialCardActionButtonMixin`  `SocialCardPresenceHolderMixin`  `SocialOverrides`  `SocialRaidInfoMixin`
- `SocialToastCloseButtonMixin`  `SocialToastMixin`  `SocialUIActionButtonMixin`  `SocialUIAddFriendButtonMixin`  `SocialUIBattleNetBroadcastEditBoxMixin`  `SocialUIBattleNetBroadcastFrameMixin`
- `SocialUIBattleNetControlsContainerMixin`  `SocialUIBattleNetMenuButtonMixin`  `SocialUIBattleNetUnavailableNoticeButtonMixin`  `SocialUIBattleNetUnavailableNoticeFrameMixin`  `SocialUIContactsFrameMixin`  `SocialUIControl`
- `SocialUICopyBattleTagToClipboardButtonMixin`  `SocialUIFrame`  `SocialUIFrameBg`  `SocialUIFrameCloseButton`  `SocialUIFrameInset`  `SocialUIFrameMixin`
- `SocialUIFramePortrait`  `SocialUIFrameText`  `SocialUIFrameTexture`  `SocialUIFrameTitleText`  `SocialUIIgnoreListEntryMixin`  `SocialUIIgnoreListHeaderMixin`
- `SocialUIIgnoreListMixin`  `SocialUIOnlineStatusDropdownMixin`  `SocialUIPersonalBattleTagDisplayMixin`  `SocialUIRaidInfoContentFrameMixin`  `SocialUIRaidInfoExtendMixin`  `SocialUIRaidInfoFrameMixin`
- `SocialUIScrollableElementExtentPreviewerMixin`  `SocialUIScrollableHeaderMixin`  `SocialUISearchBoxMixin`  `SocialUISearchFilterDropdownMixin`  `SocialUISideWindowType`  `SocialUISystemMixin`
- `SocialUITabMixin`  `SocialUITabType`  `SocialUIUtil`  `SoftCursor`  `SoftCursorBoundsMixin`  `SoftCursorCircleBoundsMixin`
- `SoftCursorMixin`  `SoftCursorRectBoundsMixin`  `SortUtil`  `SpaceToFitDirectionalLayoutMixin`  `SpaceToFitHorizontalLayoutMixin`  `SpaceToFitVerticalLayoutMixin`
- `SparseGridMixin`  `SpeechToTextMixin`  `Spell`  `SpellActivationOverlayFadeInAnimMixin`  `SpellActivationOverlayFadeOutAnimMixin`  `SpellActivationOverlayFrame`
- `SpellActivationOverlayMixin`  `SpellActivationOverlayTextureMixin`  `SpellBookItemSearchSourceMixin`  `SpellDiminishStatusTrayItemMixin`  `SpellDiminishStatusTrayMixin`  `SpellEventListener`
- `SpellFlyout`  `SpellFlyoutMixin`  `SpellFlyoutOpenReason`  `SpellFlyoutPopupButtonMixin`  `SpellFont_Small`  `SpellMixin`
- `SpellSearchActionBarFilterMixin`  `SpellSearchAssistedCombatFilterMixin`  `SpellSearchBoxMixin`  `SpellSearchControllerMixin`  `SpellSearchNameFilterMixin`  `SpellSearchPreviewContainerMixin`
- `SpellSearchPreviewResultMixin`  `SpellSearchSourceMixin`  `SpellSearchTextFilterMixin`  `SpellSearchUtil`  `SpellbookMicroButton`  `Spikey`
- `SpinnerMixin`  `SpinnerWithShadowMixin`  `SplashFeatureFrameMixin`  `SplashFrame`  `SplashFrameMixin`  `SplashFrameText`
- `SplashHeaderFont`  `SplashRightFeatureFrameMixin`  `SquareExpandButtonMixin`  `SquareIconButtonMixin`  `StableExpBarMixin`  `StableFrameMixin`
- `StablePetModelSceneMixin`  `StableUtils`  `StackSplitFrame`  `StackSplitFrameText`  `StackSplitMixin`  `StanceBar`
- `StanceBarButtonContainer1`  `StanceBarButtonContainer10`  `StanceBarButtonContainer2`  `StanceBarButtonContainer3`  `StanceBarButtonContainer4`  `StanceBarButtonContainer5`
- `StanceBarButtonContainer6`  `StanceBarButtonContainer7`  `StanceBarButtonContainer8`  `StanceBarButtonContainer9`  `StanceBarMixin`  `StanceButton1`
- `StanceButton10`  `StanceButton10Border`  `StanceButton10Cooldown`  `StanceButton10Count`  `StanceButton10Flash`  `StanceButton10HotKey`
- `StanceButton10Icon`  `StanceButton10Name`  `StanceButton10NormalTexture`  `StanceButton1Border`  `StanceButton1Cooldown`  `StanceButton1Count`
- `StanceButton1Flash`  `StanceButton1HotKey`  `StanceButton1Icon`  `StanceButton1Name`  `StanceButton1NormalTexture`  `StanceButton2`
- `StanceButton2Border`  `StanceButton2Cooldown`  `StanceButton2Count`  `StanceButton2Flash`  `StanceButton2HotKey`  `StanceButton2Icon`
- `StanceButton2Name`  `StanceButton2NormalTexture`  `StanceButton3`  `StanceButton3Border`  `StanceButton3Cooldown`  `StanceButton3Count`
- `StanceButton3Flash`  `StanceButton3HotKey`  `StanceButton3Icon`  `StanceButton3Name`  `StanceButton3NormalTexture`  `StanceButton4`
- `StanceButton4Border`  `StanceButton4Cooldown`  `StanceButton4Count`  `StanceButton4Flash`  `StanceButton4HotKey`  `StanceButton4Icon`
- `StanceButton4Name`  `StanceButton4NormalTexture`  `StanceButton5`  `StanceButton5Border`  `StanceButton5Cooldown`  `StanceButton5Count`
- `StanceButton5Flash`  `StanceButton5HotKey`  `StanceButton5Icon`  `StanceButton5Name`  `StanceButton5NormalTexture`  `StanceButton6`
- `StanceButton6Border`  `StanceButton6Cooldown`  `StanceButton6Count`  `StanceButton6Flash`  `StanceButton6HotKey`  `StanceButton6Icon`
- `StanceButton6Name`  `StanceButton6NormalTexture`  `StanceButton7`  `StanceButton7Border`  `StanceButton7Cooldown`  `StanceButton7Count`
- `StanceButton7Flash`  `StanceButton7HotKey`  `StanceButton7Icon`  `StanceButton7Name`  `StanceButton7NormalTexture`  `StanceButton8`
- `StanceButton8Border`  `StanceButton8Cooldown`  `StanceButton8Count`  `StanceButton8Flash`  `StanceButton8HotKey`  `StanceButton8Icon`
- `StanceButton8Name`  `StanceButton8NormalTexture`  `StanceButton9`  `StanceButton9Border`  `StanceButton9Cooldown`  `StanceButton9Count`
- `StanceButton9Flash`  `StanceButton9HotKey`  `StanceButton9Icon`  `StanceButton9Name`  `StanceButton9NormalTexture`  `StanceButtonMixin`
- `StartQuestButtonMixin`  `StartSplash`  `StartSplashBattleText`  `StartSplashBattleTextBattlePetReachedText`  `StartSplashTexture`  `StateMachineBasedTutorialMixin`
- `StaticGridLayoutFrameMixin`  `StaticModelInfo`  `StaticPopup1`  `StaticPopup1Button1`  `StaticPopup1Button1Text`  `StaticPopup1Button2`
- `StaticPopup1Button2Text`  `StaticPopup1Button3`  `StaticPopup1Button3Text`  `StaticPopup1Button4`  `StaticPopup1Button4Text`  `StaticPopup1CloseButton`
- `StaticPopup1Count`  `StaticPopup1EditBox`  `StaticPopup1ExtraButton`  `StaticPopup1ExtraButtonText`  `StaticPopup1IconTexture`  `StaticPopup1MoneyFrame`
- `StaticPopup1MoneyFrameCopperButton`  `StaticPopup1MoneyFrameCopperButtonText`  `StaticPopup1MoneyFrameGoldButton`  `StaticPopup1MoneyFrameGoldButtonText`  `StaticPopup1MoneyFrameSilverButton`  `StaticPopup1MoneyFrameSilverButtonText`
- `StaticPopup1MoneyFrameTrialErrorButton`  `StaticPopup1MoneyInputFrame`  `StaticPopup1MoneyInputFrameCopper`  `StaticPopup1MoneyInputFrameCopperLeft`  `StaticPopup1MoneyInputFrameCopperMiddle`  `StaticPopup1MoneyInputFrameCopperRight`
- `StaticPopup1MoneyInputFrameGold`  `StaticPopup1MoneyInputFrameGoldLeft`  `StaticPopup1MoneyInputFrameGoldMiddle`  `StaticPopup1MoneyInputFrameGoldRight`  `StaticPopup1MoneyInputFrameSilver`  `StaticPopup1MoneyInputFrameSilverLeft`
- `StaticPopup1MoneyInputFrameSilverMiddle`  `StaticPopup1MoneyInputFrameSilverRight`  `StaticPopup1NormalTexture`  `StaticPopup1SearchOverlay`  `StaticPopup1Stock`  `StaticPopup1Text`
- `StaticPopup2`  `StaticPopup2Button1`  `StaticPopup2Button1Text`  `StaticPopup2Button2`  `StaticPopup2Button2Text`  `StaticPopup2Button3`
- `StaticPopup2Button3Text`  `StaticPopup2Button4`  `StaticPopup2Button4Text`  `StaticPopup2CloseButton`  `StaticPopup2Count`  `StaticPopup2EditBox`
- `StaticPopup2ExtraButton`  `StaticPopup2ExtraButtonText`  `StaticPopup2IconTexture`  `StaticPopup2MoneyFrame`  `StaticPopup2MoneyFrameCopperButton`  `StaticPopup2MoneyFrameCopperButtonText`
- `StaticPopup2MoneyFrameGoldButton`  `StaticPopup2MoneyFrameGoldButtonText`  `StaticPopup2MoneyFrameSilverButton`  `StaticPopup2MoneyFrameSilverButtonText`  `StaticPopup2MoneyFrameTrialErrorButton`  `StaticPopup2MoneyInputFrame`
- `StaticPopup2MoneyInputFrameCopper`  `StaticPopup2MoneyInputFrameCopperLeft`  `StaticPopup2MoneyInputFrameCopperMiddle`  `StaticPopup2MoneyInputFrameCopperRight`  `StaticPopup2MoneyInputFrameGold`  `StaticPopup2MoneyInputFrameGoldLeft`
- `StaticPopup2MoneyInputFrameGoldMiddle`  `StaticPopup2MoneyInputFrameGoldRight`  `StaticPopup2MoneyInputFrameSilver`  `StaticPopup2MoneyInputFrameSilverLeft`  `StaticPopup2MoneyInputFrameSilverMiddle`  `StaticPopup2MoneyInputFrameSilverRight`
- `StaticPopup2NormalTexture`  `StaticPopup2SearchOverlay`  `StaticPopup2Stock`  `StaticPopup2Text`  `StaticPopup3`  `StaticPopup3Button1`
- `StaticPopup3Button1Text`  `StaticPopup3Button2`  `StaticPopup3Button2Text`  `StaticPopup3Button3`  `StaticPopup3Button3Text`  `StaticPopup3Button4`
- `StaticPopup3Button4Text`  `StaticPopup3CloseButton`  `StaticPopup3Count`  `StaticPopup3EditBox`  `StaticPopup3ExtraButton`  `StaticPopup3ExtraButtonText`
- `StaticPopup3IconTexture`  `StaticPopup3MoneyFrame`  `StaticPopup3MoneyFrameCopperButton`  `StaticPopup3MoneyFrameCopperButtonText`  `StaticPopup3MoneyFrameGoldButton`  `StaticPopup3MoneyFrameGoldButtonText`
- `StaticPopup3MoneyFrameSilverButton`  `StaticPopup3MoneyFrameSilverButtonText`  `StaticPopup3MoneyFrameTrialErrorButton`  `StaticPopup3MoneyInputFrame`  `StaticPopup3MoneyInputFrameCopper`  `StaticPopup3MoneyInputFrameCopperLeft`
- `StaticPopup3MoneyInputFrameCopperMiddle`  `StaticPopup3MoneyInputFrameCopperRight`  `StaticPopup3MoneyInputFrameGold`  `StaticPopup3MoneyInputFrameGoldLeft`  `StaticPopup3MoneyInputFrameGoldMiddle`  `StaticPopup3MoneyInputFrameGoldRight`
- `StaticPopup3MoneyInputFrameSilver`  `StaticPopup3MoneyInputFrameSilverLeft`  `StaticPopup3MoneyInputFrameSilverMiddle`  `StaticPopup3MoneyInputFrameSilverRight`  `StaticPopup3NormalTexture`  `StaticPopup3SearchOverlay`
- `StaticPopup3Stock`  `StaticPopup3Text`  `StaticPopup4`  `StaticPopup4Button1`  `StaticPopup4Button1Text`  `StaticPopup4Button2`
- `StaticPopup4Button2Text`  `StaticPopup4Button3`  `StaticPopup4Button3Text`  `StaticPopup4Button4`  `StaticPopup4Button4Text`  `StaticPopup4CloseButton`
- `StaticPopup4Count`  `StaticPopup4EditBox`  `StaticPopup4ExtraButton`  `StaticPopup4ExtraButtonText`  `StaticPopup4IconTexture`  `StaticPopup4MoneyFrame`
- `StaticPopup4MoneyFrameCopperButton`  `StaticPopup4MoneyFrameCopperButtonText`  `StaticPopup4MoneyFrameGoldButton`  `StaticPopup4MoneyFrameGoldButtonText`  `StaticPopup4MoneyFrameSilverButton`  `StaticPopup4MoneyFrameSilverButtonText`
- `StaticPopup4MoneyFrameTrialErrorButton`  `StaticPopup4MoneyInputFrame`  `StaticPopup4MoneyInputFrameCopper`  `StaticPopup4MoneyInputFrameCopperLeft`  `StaticPopup4MoneyInputFrameCopperMiddle`  `StaticPopup4MoneyInputFrameCopperRight`
- `StaticPopup4MoneyInputFrameGold`  `StaticPopup4MoneyInputFrameGoldLeft`  `StaticPopup4MoneyInputFrameGoldMiddle`  `StaticPopup4MoneyInputFrameGoldRight`  `StaticPopup4MoneyInputFrameSilver`  `StaticPopup4MoneyInputFrameSilverLeft`
- `StaticPopup4MoneyInputFrameSilverMiddle`  `StaticPopup4MoneyInputFrameSilverRight`  `StaticPopup4NormalTexture`  `StaticPopup4SearchOverlay`  `StaticPopup4Stock`  `StaticPopup4Text`
- `StaticPopupDialogNarrationMixin`  `StaticPopupDialogs`  `StaticPopupEditBoxMixin`  `StaticPopupElementMixin`  `StaticPopupItemFrameMixin`  `StatisticsEntryMixin`
- `StatisticsFrame`  `StatisticsFrameMixin`  `StatisticsHeaderMixin`  `StatisticsSubHeaderMixin`  `StatisticsSubHeaderToggleCollapseButtonMixin`  `StatusBarOverlaySegmentMixin`
- `StatusTrackingBarContainerAnimationMixin`  `StatusTrackingBarContainerFadeOutAnimationMixin`  `StatusTrackingBarContainerMixin`  `StatusTrackingBarInfo`  `StatusTrackingBarManager`  `StatusTrackingBarMixin`
- `StatusTrackingManagerMixin`  `StatusTrayManager`  `StopwatchCloseButton`  `StopwatchFrame`  `StopwatchFrameBackgroundLeft`  `StopwatchPlayPauseButton`
- `StopwatchResetButton`  `StopwatchTabFrame`  `StopwatchTabFrameLeft`  `StopwatchTabFrameMiddle`  `StopwatchTabFrameRight`  `StopwatchTicker`
- `StopwatchTickerHour`  `StopwatchTickerMinute`  `StopwatchTickerSecond`  `StopwatchTitle`  `StoreConfirmationFrame`  `StoreDialog`
- `StoreFrame`  `StoreFrameBg`  `StoreFrameBottom`  `StoreFrameBottomLeft`  `StoreFrameBottomRight`  `StoreFrameLeft`
- `StoreFramePortrait`  `StoreFrameRight`  `StoreFrameTitleText`  `StoreFrameTop`  `StoreFrameTopLeft`  `StoreFrameTopRight`
- `StoreInterfaceUtil`  `StoreMicroButton`  `StoreMicroButtonMixin`  `StorePreviewFrame`  `StoreStateDriverFrame`  `StoreTooltip`
- `StoreVASValidationFrame`  `StoryHeaderMixin`  `StreamingIcon`  `StreamingIconFrame`  `StreamingIconFrameAlpha`  `StreamingIconFrameBackground`
- `StreamingIconSpin`  `StreamingIconSpinSpinner`  `StringUtil`  `SubSpellFont`  `SubZoneTextFont`  `SubZoneTextFrame`
- `SubZoneTextString`  `SubtitlesFrame`  `SubtitlesFrameMixin`  `SubtitlesPreviewMixin`  `SummonButtonMixin`  `SuperTrackWaypointDataProviderMixin`
- `SuperTrackWaypointPinMixin`  `SuperTrackablePinMixin`  `SuperTrackablePoiPinMixin`  `SuperTrackableVignettePinMixin`  `SuperTrackedFrame`  `SuperTrackedFrameMixin`
- `SuppressedPinTooltipContainerMixin`  `SuppressedPinTooltipMixin`  `SwingTimerMainHandFrame`  `SwingTimerManagerFrame`  `SwingTimerManagerMixin`  `SwingTimerMixin`
- `SwingTimerOffHandFrame`  `SwingTimerRangedFrame`  `SyncedAnimGroupMixin`  `System15Font`  `System15Font_Shadow`  `SystemFont16_Shadow_ThickOutline`
- `SystemFont18_Shadow_ThickOutline`  `SystemFont22_Outline`  `SystemFont22_Shadow_Outline`  `SystemFont22_Shadow_ThickOutline`  `SystemFont_Huge1`  `SystemFont_Huge1_Outline`
- `SystemFont_Huge1_Outline_Slug`  `SystemFont_Huge2`  `SystemFont_Huge4`  `SystemFont_InverseShadow_Small`  `SystemFont_Large`  `SystemFont_Large2`
- `SystemFont_LargeNamePlate`  `SystemFont_LargeNamePlateFixed`  `SystemFont_Med1`  `SystemFont_Med2`  `SystemFont_Med3`  `SystemFont_NamePlate`
- `SystemFont_NamePlateCastBar`  `SystemFont_NamePlateFixed`  `SystemFont_NamePlateLevel`  `SystemFont_NamePlate_Outlined`  `SystemFont_Outline`  `SystemFont_OutlineThick_Huge2`
- `SystemFont_OutlineThick_Huge4`  `SystemFont_OutlineThick_WTF`  `SystemFont_Outline_Med2`  `SystemFont_Outline_Slug_Huge2`  `SystemFont_Outline_Slug_Large2`  `SystemFont_Outline_Small`
- `SystemFont_Outline_WTF2`  `SystemFont_Shadow_Huge1`  `SystemFont_Shadow_Huge1_Outline`  `SystemFont_Shadow_Huge2`  `SystemFont_Shadow_Huge2_Outline`  `SystemFont_Shadow_Huge3`
- `SystemFont_Shadow_Huge4`  `SystemFont_Shadow_Huge4_Outline`  `SystemFont_Shadow_Large`  `SystemFont_Shadow_Large2`  `SystemFont_Shadow_Large2_Outline`  `SystemFont_Shadow_Large_Outline`
- `SystemFont_Shadow_Med1`  `SystemFont_Shadow_Med1_Outline`  `SystemFont_Shadow_Med2`  `SystemFont_Shadow_Med2_Outline`  `SystemFont_Shadow_Med3`  `SystemFont_Shadow_Med3_Outline`
- `SystemFont_Shadow_Outline_Huge3`  `SystemFont_Shadow_Outline_Large`  `SystemFont_Shadow_Outline_Small`  `SystemFont_Shadow_Small`  `SystemFont_Shadow_Small2`  `SystemFont_Shadow_Small2_Outline`
- `SystemFont_Shadow_Small_Outline`  `SystemFont_Small`  `SystemFont_Small2`  `SystemFont_Tiny`  `SystemFont_Tiny2`  `SystemFont_WTF2`
- `SystemFont_World`  `SystemFont_World_ThickOutline`  `System_IME`  `TALENT_ACTIVATION_SPELLS`  `TALENT_LINK_COLOR`  `TALENT_SORT_ORDER`
- `TEXT_TO_SPEECH_CHAT_TYPES`  `TFItemScanTip`  `TFItemScanTipStatusBar`  `TFItemScanTipStatusBarTexture`  `TFItemScanTipTextLeft1`  `TFItemScanTipTextLeft2`
- `TFItemScanTipTextRight1`  `TFItemScanTipTextRight2`  `TFItemScanTipTexture1`  `TFItemScanTipTexture10`  `TFItemScanTipTexture11`  `TFItemScanTipTexture12`
- `TFItemScanTipTexture13`  `TFItemScanTipTexture14`  `TFItemScanTipTexture15`  `TFItemScanTipTexture16`  `TFItemScanTipTexture17`  `TFItemScanTipTexture18`
- `TFItemScanTipTexture19`  `TFItemScanTipTexture2`  `TFItemScanTipTexture20`  `TFItemScanTipTexture21`  `TFItemScanTipTexture22`  `TFItemScanTipTexture23`
- `TFItemScanTipTexture24`  `TFItemScanTipTexture25`  `TFItemScanTipTexture26`  `TFItemScanTipTexture27`  `TFItemScanTipTexture28`  `TFItemScanTipTexture29`
- `TFItemScanTipTexture3`  `TFItemScanTipTexture30`  `TFItemScanTipTexture4`  `TFItemScanTipTexture5`  `TFItemScanTipTexture6`  `TFItemScanTipTexture7`
- `TFItemScanTipTexture8`  `TFItemScanTipTexture9`  `TIMER_NUMBERS_SETS`  `TOOLTIP_DEFAULT_BACKGROUND_COLOR`  `TOOLTIP_DEFAULT_COLOR`  `TOOLTIP_QUEST_REWARDS_PRIORITIZE_CURRENCY_OVER_ITEM`
- `TOOLTIP_QUEST_REWARDS_STYLE_CALLING_REWARD`  `TOOLTIP_QUEST_REWARDS_STYLE_CONTRIBUTION`  `TOOLTIP_QUEST_REWARDS_STYLE_DEFAULT`  `TOOLTIP_QUEST_REWARDS_STYLE_EMISSARY_REWARD`  `TOOLTIP_QUEST_REWARDS_STYLE_INITIATIVE_TASK`  `TOOLTIP_QUEST_REWARDS_STYLE_ISLANDS_QUEUE`
- `TOOLTIP_QUEST_REWARDS_STYLE_NONE`  `TOOLTIP_QUEST_REWARDS_STYLE_NO_HEADER`  `TOOLTIP_QUEST_REWARDS_STYLE_PVP_BOUNTY`  `TOOLTIP_QUEST_REWARDS_STYLE_QUEST_CHOICE`  `TOOLTIP_QUEST_REWARDS_STYLE_WORLD_QUEST`  `TOTEM_MULTI_CAST_RECALL_SPELLS`
- `TOTEM_MULTI_CAST_SUMMON_SPELLS`  `TOY_LINK_COLOR`  `TRADESKILL_EXPERIENCE_COLOR`  `TRANSMOGRIFY_COLOR`  `TRANSMOGRIFY_FONT_COLOR`  `TRANSMOG_SLOTS`
- `TRIVIAL_DIFFICULTY_COLOR`  `TTSSettingsSliderMixin`  `TUSKARR_MAJOR_FACTION_COLOR`  `TUTORIAL_BLUE_FONT_COLOR`  `TUTORIAL_FONT_COLOR`  `TabGroupMixin`
- `TabSystemButtonArtMixin`  `TabSystemButtonMixin`  `TabSystemMixin`  `TabSystemOwnerMixin`  `TabSystemTrackerMixin`  `TabardCharacterModelRotateLeftButton`
- `TabardCharacterModelRotateRightButton`  `TabardFrame`  `TabardFrameAcceptButton`  `TabardFrameAcceptButtonText`  `TabardFrameBg`  `TabardFrameCancelButton`
- `TabardFrameCancelButtonText`  `TabardFrameCloseButton`  `TabardFrameCostFrame`  `TabardFrameCostLabel`  `TabardFrameCostMoneyFrame`  `TabardFrameCostMoneyFrameCopperButton`
- `TabardFrameCostMoneyFrameCopperButtonText`  `TabardFrameCostMoneyFrameGoldButton`  `TabardFrameCostMoneyFrameGoldButtonText`  `TabardFrameCostMoneyFrameSilverButton`  `TabardFrameCostMoneyFrameSilverButtonText`  `TabardFrameCostMoneyFrameTrialErrorButton`
- `TabardFrameCustomization1`  `TabardFrameCustomization1Left`  `TabardFrameCustomization1LeftButton`  `TabardFrameCustomization1Middle`  `TabardFrameCustomization1Right`  `TabardFrameCustomization1RightButton`
- `TabardFrameCustomization1Text`  `TabardFrameCustomization2`  `TabardFrameCustomization2Left`  `TabardFrameCustomization2LeftButton`  `TabardFrameCustomization2Middle`  `TabardFrameCustomization2Right`
- `TabardFrameCustomization2RightButton`  `TabardFrameCustomization2Text`  `TabardFrameCustomization3`  `TabardFrameCustomization3Left`  `TabardFrameCustomization3LeftButton`  `TabardFrameCustomization3Middle`
- `TabardFrameCustomization3Right`  `TabardFrameCustomization3RightButton`  `TabardFrameCustomization3Text`  `TabardFrameCustomization4`  `TabardFrameCustomization4Left`  `TabardFrameCustomization4LeftButton`
- `TabardFrameCustomization4Middle`  `TabardFrameCustomization4Right`  `TabardFrameCustomization4RightButton`  `TabardFrameCustomization4Text`  `TabardFrameCustomization5`  `TabardFrameCustomization5Left`
- `TabardFrameCustomization5LeftButton`  `TabardFrameCustomization5Middle`  `TabardFrameCustomization5Right`  `TabardFrameCustomization5RightButton`  `TabardFrameCustomization5Text`  `TabardFrameCustomizationBorder`
- `TabardFrameCustomizationFrame`  `TabardFrameEmblemBottomLeft`  `TabardFrameEmblemBottomRight`  `TabardFrameEmblemTopLeft`  `TabardFrameEmblemTopRight`  `TabardFrameGreetingText`
- `TabardFrameInset`  `TabardFrameMoneyBg`  `TabardFrameMoneyBgLeft`  `TabardFrameMoneyBgMiddle`  `TabardFrameMoneyBgRight`  `TabardFrameMoneyFrame`
- `TabardFrameMoneyFrameCopperButton`  `TabardFrameMoneyFrameCopperButtonText`  `TabardFrameMoneyFrameGoldButton`  `TabardFrameMoneyFrameGoldButtonText`  `TabardFrameMoneyFrameSilverButton`  `TabardFrameMoneyFrameSilverButtonText`
- `TabardFrameMoneyFrameTrialErrorButton`  `TabardFrameMoneyInset`  `TabardFrameNameText`  `TabardFrameOuterFrameBottom`  `TabardFrameOuterFrameBottomLeft`  `TabardFrameOuterFrameBottomRight`
- `TabardFrameOuterFrameLeftBottom`  `TabardFrameOuterFrameLeftTop`  `TabardFrameOuterFrameRightBottom`  `TabardFrameOuterFrameRightTop`  `TabardFrameOuterFrameTop`  `TabardFrameOuterFrameTopLeft`
- `TabardFrameOuterFrameTopRight`  `TabardFramePortrait`  `TabardFrameTitleText`  `TabardModel`  `TabardModelControlRotateButtonMixin`  `TabardModelFrameMixin`
- `TableBuilderCellMixin`  `TableBuilderColumnMixin`  `TableBuilderElementMixin`  `TableBuilderMixin`  `TableBuilderRowMixin`  `TableUtil`
- `TaggableObjectMixin`  `TalentArmorSetMixin`  `TalentButtonAnimUtil`  `TalentButtonArtMixin`  `TalentButtonBaseMixin`  `TalentButtonCapstonePipMixin`
- `TalentButtonCapstoneTooltipMixin`  `TalentButtonCapstoneWithTrackMixin`  `TalentButtonLegacyMixin`  `TalentButtonSearchIconMixin`  `TalentButtonSelectExpandedButtonMixin`  `TalentButtonSelectExpandedDisplayMixin`
- `TalentButtonSelectMixin`  `TalentButtonSpendMixin`  `TalentButtonSplitIconMixin`  `TalentButtonSplitSelectMixin`  `TalentButtonUtil`  `TalentCardMixin`
- `TalentDescriptionCardMixin`  `TalentDisplayAnimationMixin`  `TalentDisplayAnimationStateControllerMixin`  `TalentDisplayMixin`  `TalentEdgeArrowMixin`  `TalentEdgeBaseMixin`
- `TalentEdgeStraightMixin`  `TalentFrameBaseButtonsParentMixin`  `TalentFrameBaseMixin`  `TalentFrameCurrencyDisplayMixin`  `TalentFrameDisplayOnlyMixin`  `TalentFrameFixedPositionsMixin`
- `TalentFrameGateMixin`  `TalentFrameGridMixin`  `TalentFrameHeaderMixin`  `TalentFrameListMixin`  `TalentFrameStarGridMixin`  `TalentFrameTreeSelectorHorizontalMixin`
- `TalentFrameTreeSelectorMixin`  `TalentFrameUtil`  `TalentMicroButton`  `TalentNameCardMixin`  `TalentRankDisplayMixin`  `TalentRedButtonMixin`
- `TalentSelectionChoiceArtMixin`  `TalentSelectionChoiceFrameMixin`  `TalentSelectionChoiceMixin`  `TalentSubTreeHeaderMixin`  `TalentTreeSelectableButtonMixin`  `TalentUtil`
- `TalkingHeadFrame`  `TalkingHeadFrameMixin`  `TalkingHeadFrameModelMixin`  `TargetBoundComboPointBarMixin`  `TargetFrame`  `TargetFrameAuraContainerDefaults`
- `TargetFrameBG`  `TargetFrameHealthBarMixin`  `TargetFrameInstanceMixin`  `TargetFrameMixin`  `TargetFramePowerBarAlt`  `TargetFramePowerBarAltCounterBar`
- `TargetFramePowerBarAltCounterBarDigit1`  `TargetFramePowerBarAltCounterBarDigit2`  `TargetFramePowerBarAltCounterBarDigit3`  `TargetFramePowerBarAltCounterBarDigit4`  `TargetFramePowerBarAltCounterBarDigit5`  `TargetFramePowerBarAltCounterBarDigit6`
- `TargetFramePowerBarAltCounterBarDigit7`  `TargetFramePowerBarAltFill`  `TargetFramePowerBarAltFlash`  `TargetFramePowerBarAltStatusFrame`  `TargetFramePowerBarAltStatusFrameText`  `TargetFrameSpellBar`
- `TargetFrameStatusBarMixin`  `TargetFrameToT`  `TargetFrameToTDebuff1`  `TargetFrameToTDebuff1Border`  `TargetFrameToTDebuff1Cooldown`  `TargetFrameToTDebuff1Icon`
- `TargetFrameToTDebuff2`  `TargetFrameToTDebuff2Border`  `TargetFrameToTDebuff2Cooldown`  `TargetFrameToTDebuff2Icon`  `TargetFrameToTDebuff3`  `TargetFrameToTDebuff3Border`
- `TargetFrameToTDebuff3Cooldown`  `TargetFrameToTDebuff3Icon`  `TargetFrameToTDebuff4`  `TargetFrameToTDebuff4Border`  `TargetFrameToTDebuff4Cooldown`  `TargetFrameToTDebuff4Icon`
- `TargetFrameValue`  `TargetOfTargetMixin`  `TargetSpellBarMixin`  `TargetsVisibleWhilePlayingAnimGroupMixin`  `TaxiButtonTypes`  `TaxiFrame`
- `TaxiRouteMap`  `TempMaxHealthLossDividerMixin`  `TempMaxHealthLossMixin`  `TemplateInfoCacheMixin`  `TemplatedListElementMixin`  `TemplatedListMixin`
- `TextEmoteSpeechList`  `TextSizeManager`  `TextSizeManagerBase`  `TextStatusBarMixin`  `TextStatusBarSparkMixin`  `TextStatusBarText`
- `TextStatusBarTextLarge`  `TextToSpeechButton`  `TextToSpeechButtonFrame`  `TextToSpeechButtonMixin`  `TextToSpeechCharacterSpecificButton`  `TextToSpeechCharacterSpecificButtonMixin`
- `TextToSpeechCharacterSpecificButtonText`  `TextToSpeechCommands`  `TextToSpeechDefaultButton`  `TextToSpeechDefaultButtonText`  `TextToSpeechFrame`  `TextToSpeechFramePanelContainer`
- `TextToSpeechFramePanelContainerText`  `TextToSpeechFramePanelContainerThumb`  `TextureKitConstants`  `TextureLoadingGroupMixin`  `TextureUtil`  `ThreatObjectivePinMixin`
- `ThreeSliceButtonMixin`  `TicketStatusFrame`  `TicketStatusFrameButton`  `TicketStatusFrameIcon`  `TicketStatusTime`  `TicketStatusTitleText`
- `TieredEntranceTraitSpellMixin`  `TieredEntranceTraitsContainerMixin`  `TieredEntranceTraitsListMixin`  `TimeAlertFrame`  `TimeAlertFrameGlowFrame`  `TimeAlertFrameGlowFrameAnimIn`
- `TimeAlertFrameText`  `TimeManagerAlarmEnabledButton`  `TimeManagerAlarmEnabledButtonText`  `TimeManagerAlarmFiredTexture`  `TimeManagerAlarmMessageEditBox`  `TimeManagerAlarmMessageFrame`
- `TimeManagerAlarmMessageLabel`  `TimeManagerAlarmTimeFrame`  `TimeManagerAlarmTimeLabel`  `TimeManagerClockButton`  `TimeManagerClockTicker`  `TimeManagerFrame`
- `TimeManagerFrameBg`  `TimeManagerFrameCloseButton`  `TimeManagerFrameInset`  `TimeManagerFramePortrait`  `TimeManagerFrameTicker`  `TimeManagerFrameTitleText`
- `TimeManagerGlobe`  `TimeManagerLocalTimeCheck`  `TimeManagerLocalTimeCheckText`  `TimeManagerMilitaryTimeCheck`  `TimeManagerMilitaryTimeCheckText`  `TimeManagerStopwatchCheck`
- `TimeManagerStopwatchFrame`  `TimeManagerStopwatchFrameText`  `TimeUtil`  `TimedCallbackMixin`  `TimerTracker`  `TimerUtil`
- `TimerunningUtil`  `TitleUtil`  `TitledPanelMixin`  `TokenDetailFrame`  `TokenDetailFrameMixin`  `TokenDetailFrameText`
- `TokenEntryAccountWideIconMixin`  `TokenEntryMixin`  `TokenFrame`  `TokenFrameMixin`  `TokenHeaderMixin`  `TokenSubHeaderMixin`
- `TokenSubHeaderToggleCollapseButtonMixin`  `ToolWindowOwnerMixin`  `TooltipBackdropTemplateMixin`  `TooltipComparisonManager`  `TooltipConstants`  `TooltipDataHandlerMixin`
- `TooltipDataProcessor`  `TooltipDataRules`  `TooltipUtil`  `Tooltip_Med`  `Tooltip_Small`  `TopBackground`
- `TopBannerMgr`  `TopBannerQueue`  `TopCount`  `TopIconTexture`  `TopLevelParentScaleFrameMixin`  `TopNormalTexture`
- `TopSearchOverlay`  `TopStock`  `TopText`  `TorghastGemsAnimationMixin`  `TotemActionBarMixin`  `TotemButtonMixin`
- `TotemFrame`  `TotemFrameMixin`  `TradeFrame`  `TradeFrameBg`  `TradeFrameCancelButton`  `TradeFrameCancelButtonText`
- `TradeFrameCloseButton`  `TradeFrameInset`  `TradeFramePlayerEnchantText`  `TradeFramePlayerNameText`  `TradeFramePortrait`  `TradeFrameRecipientEnchantText`
- `TradeFrameRecipientNameText`  `TradeFrameTitleText`  `TradeFrameTradeButton`  `TradeFrameTradeButtonMixin`  `TradeFrameTradeButtonText`  `TradeHighlightPlayer`
- `TradeHighlightPlayerBottom`  `TradeHighlightPlayerEnchant`  `TradeHighlightPlayerEnchantBottom`  `TradeHighlightPlayerEnchantMiddle`  `TradeHighlightPlayerEnchantTop`  `TradeHighlightPlayerMiddle`
- `TradeHighlightPlayerTop`  `TradeHighlightRecipient`  `TradeHighlightRecipientBottom`  `TradeHighlightRecipientEnchant`  `TradeHighlightRecipientEnchantBottom`  `TradeHighlightRecipientEnchantMiddle`
- `TradeHighlightRecipientEnchantTop`  `TradeHighlightRecipientMiddle`  `TradeHighlightRecipientTop`  `TradeItemAlertTemplateMixin`  `TradePlayerEnchantInset`  `TradePlayerInputMoneyFrame`
- `TradePlayerInputMoneyFrameCopper`  `TradePlayerInputMoneyFrameCopperLeft`  `TradePlayerInputMoneyFrameCopperMiddle`  `TradePlayerInputMoneyFrameCopperRight`  `TradePlayerInputMoneyFrameFixedCopper`  `TradePlayerInputMoneyFrameFixedCopperAmount`
- `TradePlayerInputMoneyFrameFixedCopperLabel`  `TradePlayerInputMoneyFrameFixedCopperTexture`  `TradePlayerInputMoneyFrameFixedSilver`  `TradePlayerInputMoneyFrameFixedSilverAmount`  `TradePlayerInputMoneyFrameFixedSilverLabel`  `TradePlayerInputMoneyFrameFixedSilverTexture`
- `TradePlayerInputMoneyFrameGold`  `TradePlayerInputMoneyFrameGoldLeft`  `TradePlayerInputMoneyFrameGoldMiddle`  `TradePlayerInputMoneyFrameGoldRight`  `TradePlayerInputMoneyFrameSilver`  `TradePlayerInputMoneyFrameSilverLeft`
- `TradePlayerInputMoneyFrameSilverMiddle`  `TradePlayerInputMoneyFrameSilverRight`  `TradePlayerInputMoneyInset`  `TradePlayerItem1`  `TradePlayerItem1ItemButton`  `TradePlayerItem1ItemButtonCount`
- `TradePlayerItem1ItemButtonIconTexture`  `TradePlayerItem1ItemButtonNormalTexture`  `TradePlayerItem1ItemButtonSearchOverlay`  `TradePlayerItem1ItemButtonStock`  `TradePlayerItem1Name`  `TradePlayerItem1NameFrame`
- `TradePlayerItem1SlotTexture`  `TradePlayerItem2`  `TradePlayerItem2ItemButton`  `TradePlayerItem2ItemButtonCount`  `TradePlayerItem2ItemButtonIconTexture`  `TradePlayerItem2ItemButtonNormalTexture`
- `TradePlayerItem2ItemButtonSearchOverlay`  `TradePlayerItem2ItemButtonStock`  `TradePlayerItem2Name`  `TradePlayerItem2NameFrame`  `TradePlayerItem2SlotTexture`  `TradePlayerItem3`
- `TradePlayerItem3ItemButton`  `TradePlayerItem3ItemButtonCount`  `TradePlayerItem3ItemButtonIconTexture`  `TradePlayerItem3ItemButtonNormalTexture`  `TradePlayerItem3ItemButtonSearchOverlay`  `TradePlayerItem3ItemButtonStock`
- `TradePlayerItem3Name`  `TradePlayerItem3NameFrame`  `TradePlayerItem3SlotTexture`  `TradePlayerItem4`  `TradePlayerItem4ItemButton`  `TradePlayerItem4ItemButtonCount`
- `TradePlayerItem4ItemButtonIconTexture`  `TradePlayerItem4ItemButtonNormalTexture`  `TradePlayerItem4ItemButtonSearchOverlay`  `TradePlayerItem4ItemButtonStock`  `TradePlayerItem4Name`  `TradePlayerItem4NameFrame`
- `TradePlayerItem4SlotTexture`  `TradePlayerItem5`  `TradePlayerItem5ItemButton`  `TradePlayerItem5ItemButtonCount`  `TradePlayerItem5ItemButtonIconTexture`  `TradePlayerItem5ItemButtonNormalTexture`
- `TradePlayerItem5ItemButtonSearchOverlay`  `TradePlayerItem5ItemButtonStock`  `TradePlayerItem5Name`  `TradePlayerItem5NameFrame`  `TradePlayerItem5SlotTexture`  `TradePlayerItem6`
- `TradePlayerItem6ItemButton`  `TradePlayerItem6ItemButtonCount`  `TradePlayerItem6ItemButtonIconTexture`  `TradePlayerItem6ItemButtonNormalTexture`  `TradePlayerItem6ItemButtonSearchOverlay`  `TradePlayerItem6ItemButtonStock`
- `TradePlayerItem6Name`  `TradePlayerItem6NameFrame`  `TradePlayerItem6SlotTexture`  `TradePlayerItem7`  `TradePlayerItem7ItemButton`  `TradePlayerItem7ItemButtonCount`
- `TradePlayerItem7ItemButtonIconTexture`  `TradePlayerItem7ItemButtonNormalTexture`  `TradePlayerItem7ItemButtonSearchOverlay`  `TradePlayerItem7ItemButtonStock`  `TradePlayerItem7Name`  `TradePlayerItem7NameFrame`
- `TradePlayerItem7SlotTexture`  `TradePlayerItemsInset`  `TradeRecipientBG`  `TradeRecipientBotLeftCorner`  `TradeRecipientEnchantInset`  `TradeRecipientItem1`
- `TradeRecipientItem1ItemButton`  `TradeRecipientItem1ItemButtonCount`  `TradeRecipientItem1ItemButtonIconTexture`  `TradeRecipientItem1ItemButtonNormalTexture`  `TradeRecipientItem1ItemButtonSearchOverlay`  `TradeRecipientItem1ItemButtonStock`
- `TradeRecipientItem1Name`  `TradeRecipientItem1NameFrame`  `TradeRecipientItem1SlotTexture`  `TradeRecipientItem2`  `TradeRecipientItem2ItemButton`  `TradeRecipientItem2ItemButtonCount`
- `TradeRecipientItem2ItemButtonIconTexture`  `TradeRecipientItem2ItemButtonNormalTexture`  `TradeRecipientItem2ItemButtonSearchOverlay`  `TradeRecipientItem2ItemButtonStock`  `TradeRecipientItem2Name`  `TradeRecipientItem2NameFrame`
- `TradeRecipientItem2SlotTexture`  `TradeRecipientItem3`  `TradeRecipientItem3ItemButton`  `TradeRecipientItem3ItemButtonCount`  `TradeRecipientItem3ItemButtonIconTexture`  `TradeRecipientItem3ItemButtonNormalTexture`
- `TradeRecipientItem3ItemButtonSearchOverlay`  `TradeRecipientItem3ItemButtonStock`  `TradeRecipientItem3Name`  `TradeRecipientItem3NameFrame`  `TradeRecipientItem3SlotTexture`  `TradeRecipientItem4`
- `TradeRecipientItem4ItemButton`  `TradeRecipientItem4ItemButtonCount`  `TradeRecipientItem4ItemButtonIconTexture`  `TradeRecipientItem4ItemButtonNormalTexture`  `TradeRecipientItem4ItemButtonSearchOverlay`  `TradeRecipientItem4ItemButtonStock`
- `TradeRecipientItem4Name`  `TradeRecipientItem4NameFrame`  `TradeRecipientItem4SlotTexture`  `TradeRecipientItem5`  `TradeRecipientItem5ItemButton`  `TradeRecipientItem5ItemButtonCount`
- `TradeRecipientItem5ItemButtonIconTexture`  `TradeRecipientItem5ItemButtonNormalTexture`  `TradeRecipientItem5ItemButtonSearchOverlay`  `TradeRecipientItem5ItemButtonStock`  `TradeRecipientItem5Name`  `TradeRecipientItem5NameFrame`
- `TradeRecipientItem5SlotTexture`  `TradeRecipientItem6`  `TradeRecipientItem6ItemButton`  `TradeRecipientItem6ItemButtonCount`  `TradeRecipientItem6ItemButtonIconTexture`  `TradeRecipientItem6ItemButtonNormalTexture`
- `TradeRecipientItem6ItemButtonSearchOverlay`  `TradeRecipientItem6ItemButtonStock`  `TradeRecipientItem6Name`  `TradeRecipientItem6NameFrame`  `TradeRecipientItem6SlotTexture`  `TradeRecipientItem7`
- `TradeRecipientItem7ItemButton`  `TradeRecipientItem7ItemButtonCount`  `TradeRecipientItem7ItemButtonIconTexture`  `TradeRecipientItem7ItemButtonNormalTexture`  `TradeRecipientItem7ItemButtonSearchOverlay`  `TradeRecipientItem7ItemButtonStock`
- `TradeRecipientItem7Name`  `TradeRecipientItem7NameFrame`  `TradeRecipientItem7SlotTexture`  `TradeRecipientItemsInset`  `TradeRecipientLeftBorder`  `TradeRecipientMoneyBg`
- `TradeRecipientMoneyBgLeft`  `TradeRecipientMoneyBgMiddle`  `TradeRecipientMoneyBgRight`  `TradeRecipientMoneyFrame`  `TradeRecipientMoneyFrameCopperButton`  `TradeRecipientMoneyFrameCopperButtonText`
- `TradeRecipientMoneyFrameGoldButton`  `TradeRecipientMoneyFrameGoldButtonText`  `TradeRecipientMoneyFrameSilverButton`  `TradeRecipientMoneyFrameSilverButtonText`  `TradeRecipientMoneyFrameTrialErrorButton`  `TradeRecipientMoneyInset`
- `TraitSearchSourceMixin`  `TraitUtil`  `TraitsCommitControlsContainerMixin`  `TransmogAndMountDressupFrame`  `TransmogAndMountDressupFrameMixin`  `TransmogAndMountDressupFrameText`
- `TransmogLocationMixin`  `TransmogSlotOrder`  `TransmogUtil`  `TreeDataProviderConstants`  `TreeDataProviderMixin`  `TruncatedTooltipFontStringMixin`
- `TruncatedTooltipFontStringWrapperMixin`  `TutorialDoubleKeyMixin`  `TutorialDoubleKey_Frame`  `TutorialDragAnimationFrame`  `TutorialDragButton`  `TutorialDragOriginFrame`
- `TutorialDragTargetFrame`  `TutorialFrame`  `TutorialFrameAlertButton`  `TutorialFrameAlertButtonBadge`  `TutorialFrameAlertButtonBadgeText`  `TutorialFrameArrowCurveDownLeft`
- `TutorialFrameArrowCurveDownRight`  `TutorialFrameArrowCurveLeftDown`  `TutorialFrameArrowCurveLeftUp`  `TutorialFrameArrowCurveRightDown`  `TutorialFrameArrowCurveRightUp`  `TutorialFrameArrowCurveUpLeft`
- `TutorialFrameArrowCurveUpRight`  `TutorialFrameArrowDown`  `TutorialFrameArrowLeft`  `TutorialFrameArrowRight`  `TutorialFrameArrowUp`  `TutorialFrameBackground`
- `TutorialFrameBottom`  `TutorialFrameCallOut`  `TutorialFrameCallOutPulser`  `TutorialFrameCloseButton`  `TutorialFrameImage1`  `TutorialFrameImage2`
- `TutorialFrameImage3`  `TutorialFrameKey1`  `TutorialFrameKey2`  `TutorialFrameKey3`  `TutorialFrameKey4`  `TutorialFrameKeyString1`
- `TutorialFrameKeyString2`  `TutorialFrameKeyString3`  `TutorialFrameKeyString4`  `TutorialFrameLeft1`  `TutorialFrameLeft10`  `TutorialFrameLeft11`
- `TutorialFrameLeft12`  `TutorialFrameLeft13`  `TutorialFrameLeft14`  `TutorialFrameLeft15`  `TutorialFrameLeft16`  `TutorialFrameLeft17`
- `TutorialFrameLeft18`  `TutorialFrameLeft19`  `TutorialFrameLeft2`  `TutorialFrameLeft20`  `TutorialFrameLeft21`  `TutorialFrameLeft22`
- `TutorialFrameLeft23`  `TutorialFrameLeft24`  `TutorialFrameLeft25`  `TutorialFrameLeft26`  `TutorialFrameLeft27`  `TutorialFrameLeft28`
- `TutorialFrameLeft29`  `TutorialFrameLeft3`  `TutorialFrameLeft30`  `TutorialFrameLeft4`  `TutorialFrameLeft5`  `TutorialFrameLeft6`
- `TutorialFrameLeft7`  `TutorialFrameLeft8`  `TutorialFrameLeft9`  `TutorialFrameMouse`  `TutorialFrameMouseBothClick`  `TutorialFrameMouseLeftClick`
- `TutorialFrameMouseRightClick`  `TutorialFrameMouseWheel`  `TutorialFrameNextButton`  `TutorialFrameOkayButton`  `TutorialFramePrevButton`  `TutorialFrameRight1`
- `TutorialFrameRight10`  `TutorialFrameRight11`  `TutorialFrameRight12`  `TutorialFrameRight13`  `TutorialFrameRight14`  `TutorialFrameRight15`
- `TutorialFrameRight16`  `TutorialFrameRight17`  `TutorialFrameRight18`  `TutorialFrameRight19`  `TutorialFrameRight2`  `TutorialFrameRight20`
- `TutorialFrameRight21`  `TutorialFrameRight22`  `TutorialFrameRight23`  `TutorialFrameRight24`  `TutorialFrameRight25`  `TutorialFrameRight26`
- `TutorialFrameRight27`  `TutorialFrameRight28`  `TutorialFrameRight29`  `TutorialFrameRight3`  `TutorialFrameRight30`  `TutorialFrameRight4`
- `TutorialFrameRight5`  `TutorialFrameRight6`  `TutorialFrameRight7`  `TutorialFrameRight8`  `TutorialFrameRight9`  `TutorialFrameText`
- `TutorialFrameTextScrollChildFrame`  `TutorialFrameTextScrollFrame`  `TutorialFrameTitle`  `TutorialFrameTop`  `TutorialHelper`  `TutorialKeyboardMouseFrameMixin`
- `TutorialKeyboardMouseFrame_Frame`  `TutorialLogic`  `TutorialMainFrameMixin`  `TutorialMainFrame_Frame`  `TutorialManager`  `TutorialNPCModel`
- `TutorialPointerFrame`  `TutorialQuestBangGlow`  `TutorialQuestManager`  `TutorialQuestManagerMixin`  `TutorialQueue`  `TutorialRangeManager`
- `TutorialSingleKeyMixin`  `TutorialSingleKey_Frame`  `TutorialStateMachineMixin`  `TutorialTextBorder`  `TutorialWalkMixin`  `TutorialWalk_Frame`
- `UIButtonFitToTextBehaviorMixin`  `UIButtonMixin`  `UIChildWindows`  `UIDropDownCustomMenuEntryMixin`  `UIErrorsFrame`  `UIErrorsMixin`
- `UIExpandingButtonMixin`  `UIFrameManager`  `UIFrameManagerMixin`  `UIFrameManager_ManagedFrameMixin`  `UIMenuButtonStretchMixin`  `UIMenus`
- `UIModeManagerMixin`  `UIModeUtil`  `UIPanelButtonHeightScaledMixin`  `UIPanelButtonMixin`  `UIPanelButtonNoTooltipResizeToFitMixin`  `UIPanelCloseButtonDefaultAnchorsMixin`
- `UIPanelCloseButtonNarrationMixin`  `UIPanelIconDropdownButtonMixin`  `UIPanelLayoutFrame`  `UIPanelSpellButtonFrameMixin`  `UIPanelWindows`  `UIParent`
- `UIParentGarrisonFollowerTooltip`  `UIParentText`  `UIParentTooltip`  `UIParentTooltipStatusBar`  `UIParentTooltipStatusBarTexture`  `UIParentTooltipTextLeft1`
- `UIParentTooltipTextLeft2`  `UIParentTooltipTextRight1`  `UIParentTooltipTextRight2`  `UIParentTooltipTexture1`  `UIParentTooltipTexture10`  `UIParentTooltipTexture11`
- `UIParentTooltipTexture12`  `UIParentTooltipTexture13`  `UIParentTooltipTexture14`  `UIParentTooltipTexture15`  `UIParentTooltipTexture16`  `UIParentTooltipTexture17`
- `UIParentTooltipTexture18`  `UIParentTooltipTexture19`  `UIParentTooltipTexture2`  `UIParentTooltipTexture20`  `UIParentTooltipTexture21`  `UIParentTooltipTexture22`
- `UIParentTooltipTexture23`  `UIParentTooltipTexture24`  `UIParentTooltipTexture25`  `UIParentTooltipTexture26`  `UIParentTooltipTexture27`  `UIParentTooltipTexture28`
- `UIParentTooltipTexture29`  `UIParentTooltipTexture3`  `UIParentTooltipTexture30`  `UIParentTooltipTexture4`  `UIParentTooltipTexture5`  `UIParentTooltipTexture6`
- `UIParentTooltipTexture7`  `UIParentTooltipTexture8`  `UIParentTooltipTexture9`  `UIResettableDropdownButtonMixin`  `UISpecialFrames`  `UIThemeContainerMixin`
- `UIWidgetBaseButtonTemplateMixin`  `UIWidgetBaseCircularStatusBarTemplateMixin`  `UIWidgetBaseControlZoneTemplateMixin`  `UIWidgetBaseCurrencyTemplateMixin`  `UIWidgetBaseEnabledFrameMixin`  `UIWidgetBaseIconTemplateMixin`
- `UIWidgetBaseItemTemplateMixin`  `UIWidgetBaseResourceTemplateMixin`  `UIWidgetBaseScenarioHeaderTemplateMixin`  `UIWidgetBaseSpellTemplateMixin`  `UIWidgetBaseStateIconTemplateMixin`  `UIWidgetBaseStatusBarPartitionTemplateMixin`
- `UIWidgetBaseStatusBarTemplateMixin`  `UIWidgetBaseTemplateMixin`  `UIWidgetBaseTextMixin`  `UIWidgetBaseTextureAndTextTemplateMixin`  `UIWidgetBelowMinimapContainerFrame`  `UIWidgetBelowMinimapContainerMixin`
- `UIWidgetCenterDisplayFrame`  `UIWidgetCenterDisplayFrameButtonMixin`  `UIWidgetCenterDisplayFrameExtraButtonMixin`  `UIWidgetCenterDisplayFrameText`  `UIWidgetCenterScreenContainerFrame`  `UIWidgetCenterScreenContainerMixin`
- `UIWidgetContainerMixin`  `UIWidgetContainerResizeMixin`  `UIWidgetFillUpFrameTemplateMixin`  `UIWidgetHorizontalWidgetContainerMixin`  `UIWidgetManager`  `UIWidgetManagerMixin`
- `UIWidgetObjectiveTracker`  `UIWidgetObjectiveTrackerMixin`  `UIWidgetPowerBarContainerFrame`  `UIWidgetPowerBarContainerMixin`  `UIWidgetTemplateBulletTextListLineMixin`  `UIWidgetTemplateBulletTextListMixin`
- `UIWidgetTemplateButtonHeaderMixin`  `UIWidgetTemplateCaptureBarMixin`  `UIWidgetTemplateCaptureZoneMixin`  `UIWidgetTemplateDiscreteProgressStepsMixin`  `UIWidgetTemplateDoubleIconAndTextMixin`  `UIWidgetTemplateDoubleStateIconRowMixin`
- `UIWidgetTemplateDoubleStatusBarMixin`  `UIWidgetTemplateFillUpFramesMixin`  `UIWidgetTemplateHorizontalCurrenciesMixin`  `UIWidgetTemplateIconAndTextMixin`  `UIWidgetTemplateIconTextAndBackgroundMixin`  `UIWidgetTemplateIconTextAndCurrenciesMixin`
- `UIWidgetTemplateItemDisplayMixin`  `UIWidgetTemplateMapPinAnimationMixin`  `UIWidgetTemplatePreyHuntProgressMixin`  `UIWidgetTemplateScenarioHeaderCurrenciesAndBackgroundMixin`  `UIWidgetTemplateScenarioHeaderDelvesMixin`  `UIWidgetTemplateScenarioHeaderDelvesTierFrameMixin`
- `UIWidgetTemplateScenarioHeaderTimerMixin`  `UIWidgetTemplateSpacerMixin`  `UIWidgetTemplateSpellDisplayMixin`  `UIWidgetTemplateSpellDisplaySpellMixin`  `UIWidgetTemplateStackedResourceTrackerMixin`  `UIWidgetTemplateStatusBarMixin`
- `UIWidgetTemplateTextColumnRowColumnMixin`  `UIWidgetTemplateTextColumnRowMixin`  `UIWidgetTemplateTextWithStateMixin`  `UIWidgetTemplateTextWithSubtextMixin`  `UIWidgetTemplateTextureAndTextMixin`  `UIWidgetTemplateTextureAndTextRowMixin`
- `UIWidgetTemplateTextureWithAnimationMixin`  `UIWidgetTemplateTooltipFrameMixin`  `UIWidgetTemplateTugOfWarMixin`  `UIWidgetTemplateUnitPowerBarMixin`  `UIWidgetTemplateZoneControlMixin`  `UIWidgetTopCenterContainerFrame`
- `UIWidgetTopCenterContainerMixin`  `UI_TOOLS_DISABLED_COLOR`  `UI_TOOLS_LINE_COLOR`  `UI_TOOLS_PRESSED_BUTTON_COLOR`  `UNCOMMON_GREEN_COLOR`  `UNIT_LEVEL_NON_ATTACKABLE`
- `USED_IN_TRADESKILL_COLOR`  `UiMapPoint`  `UnitFrameUtil`  `UnitPopupAchievementButtonMixin`  `UnitPopupAddBtagFriendButtonMixin`  `UnitPopupAddCharacterFriendButtonMixin`
- `UnitPopupAddFriendButtonMixin`  `UnitPopupAddFriendMenuButtonMixin`  `UnitPopupAddGuildBtagFriendButtonMixin`  `UnitPopupAddRecentAllyBattleTagFriendButtonMixin`  `UnitPopupAddRecentAllyTitleFriendButtonMixin`  `UnitPopupAddTitleFriendButtonMixin`
- `UnitPopupAttachFrameMixin`  `UnitPopupAttachableFrameMixin`  `UnitPopupBnetAddFavoriteButtonMixin`  `UnitPopupBnetBlockButtonMixin`  `UnitPopupBnetFriendTagButtonBaseMixin`  `UnitPopupBnetFriendTagInterestsSubsectionTitleMixin`
- `UnitPopupBnetFriendTagRolesSubsectionTitleMixin`  `UnitPopupBnetFriendTagsButtonMixin`  `UnitPopupBnetInviteButtonMixin`  `UnitPopupBnetRemoveFavoriteButtonMixin`  `UnitPopupBnetRequestInviteButtonMixin`  `UnitPopupBnetSuggestInviteButtonMixin`
- `UnitPopupBnetTargetButtonMixin`  `UnitPopupBnetUnblockButtonMixin`  `UnitPopupButtonBaseMixin`  `UnitPopupChatDemoteButtonMixin`  `UnitPopupChatOwnerButtonMixin`  `UnitPopupChatPromoteButtonMixin`
- `UnitPopupCheckboxButtonMixin`  `UnitPopupClearCommunityNotificationButtonMixin`  `UnitPopupClearFocusButtonMixin`  `UnitPopupCommunitiesBtagFriendButtonMixin`  `UnitPopupCommunitiesFavoriteButtonMixin`  `UnitPopupCommunitiesKickFriendButtonMixin`
- `UnitPopupCommunitiesLeaveButtonMixin`  `UnitPopupCommunitiesMemberNoteButtonMixin`  `UnitPopupCommunitiesRoleButtonMixin`  `UnitPopupCommunitiesRoleLeaderButtonMixin`  `UnitPopupCommunitiesRoleMemberButtonMixin`  `UnitPopupCommunitiesRoleModeratorButtonMixin`
- `UnitPopupCommunitiesRoleOwnerButtonMixin`  `UnitPopupCommunitiesSettingButtonMixin`  `UnitPopupCommunityInviteButtonMixin`  `UnitPopupCommunityNotificationButtonMixin`  `UnitPopupConvertToPartyButtonMixin`  `UnitPopupConvertToRaidButtonMixin`
- `UnitPopupCopyCharacterNameButtonMixin`  `UnitPopupDeleteCommunityMessageButtonMixin`  `UnitPopupDeleteDiscordMessageButtonMixin`  `UnitPopupDuelButtonMixin`  `UnitPopupDuelToTheDeathButtonMixin`  `UnitPopupDungeonDifficulty1ButtonMixin`
- `UnitPopupDungeonDifficulty2ButtonMixin`  `UnitPopupDungeonDifficulty3ButtonMixin`  `UnitPopupDungeonDifficultyButtonMixin`  `UnitPopupEnterEditModeMixin`  `UnitPopupFollowButtonMixin`  `UnitPopupFriendsButtonMixin`
- `UnitPopupGamepadInteractButtonMixin`  `UnitPopupGarrisonVisitButtonMixin`  `UnitPopupGlueInviteButtonMixin`  `UnitPopupGlueLeavePartyButton`  `UnitPopupGlueRemovePartyButton`  `UnitPopupGroupLootButtonMixin`
- `UnitPopupGuildGuilds`  `UnitPopupGuildGuildsLeaveButtonMixin`  `UnitPopupGuildInviteButtonMixin`  `UnitPopupGuildLeaveButtonMixin`  `UnitPopupGuildPromoteButtonMixin`  `UnitPopupGuildRecruitmentSettingButtonMixin`
- `UnitPopupGuildSettingButtonMixin`  `UnitPopupIgnoreButtonMixin`  `UnitPopupInspectButtonMixin`  `UnitPopupInspectTalentsButtonMixin`  `UnitPopupInstanceSubsectionTitle`  `UnitPopupInteractSubsectionTitle`
- `UnitPopupInviteButtonMixin`  `UnitPopupItemQuality2DescButtonMixin`  `UnitPopupItemQuality3DescButtonMixin`  `UnitPopupItemQuality4DescButtonMixin`  `UnitPopupLegacyRaidDifficulty1ButtonMixin`  `UnitPopupLegacyRaidDifficulty2ButtonMixin`
- `UnitPopupLegacyRaidSubsectionTitle`  `UnitPopupLootFreeForAllButtonMixin`  `UnitPopupLootMethodButtonMixin`  `UnitPopupLootPromoteButtonMixin`  `UnitPopupLootRoundRobinButtonMixin`  `UnitPopupLootSpecialization1ButtonMixin`
- `UnitPopupLootSpecialization2ButtonMixin`  `UnitPopupLootSpecialization3ButtonMixin`  `UnitPopupLootSpecialization4ButtonMixin`  `UnitPopupLootSpecializationDefaultButtonMixin`  `UnitPopupLootSubsectionTitle`  `UnitPopupLootThresholdButtonMixin`
- `UnitPopupManager`  `UnitPopupMasterLooterButtonMixin`  `UnitPopupMenuArenaEnemy`  `UnitPopupMenuBattlePet`  `UnitPopupMenuBnFriend`  `UnitPopupMenuBnFriendOffline`
- `UnitPopupMenuBoss`  `UnitPopupMenuChatRoster`  `UnitPopupMenuCommunitiesCommunity`  `UnitPopupMenuCommunitiesGuildMember`  `UnitPopupMenuCommunitiesMember`  `UnitPopupMenuCommunitiesWowMember`
- `UnitPopupMenuDiscordUser`  `UnitPopupMenuDiscordUserSelf`  `UnitPopupMenuEnemyPlayer`  `UnitPopupMenuFocus`  `UnitPopupMenuFriend`  `UnitPopupMenuFriendOffline`
- `UnitPopupMenuFriendlyPlayer`  `UnitPopupMenuFriendlyPlayerInteract`  `UnitPopupMenuFriendlyPlayerInviteOptions`  `UnitPopupMenuGlueFriend`  `UnitPopupMenuGlueFriendOffline`  `UnitPopupMenuGluePartyMember`
- `UnitPopupMenuGuild`  `UnitPopupMenuGuildOffline`  `UnitPopupMenuNeighborhoodRoster`  `UnitPopupMenuOtherBattlePet`  `UnitPopupMenuOtherPet`  `UnitPopupMenuParty`
- `UnitPopupMenuPet`  `UnitPopupMenuPlayer`  `UnitPopupMenuPvpScoreboard`  `UnitPopupMenuRaid`  `UnitPopupMenuRaidPlayer`  `UnitPopupMenuRaidTargetIcon`
- `UnitPopupMenuRecentAlly`  `UnitPopupMenuRecentAllyOffline`  `UnitPopupMenuSelf`  `UnitPopupMenuTarget`  `UnitPopupMenuVehicle`  `UnitPopupMenuWorldStateScore`
- `UnitPopupMenus`  `UnitPopupNeedBeforeGreedButtonMixin`  `UnitPopupNeighborhoodEvictButtonMixin`  `UnitPopupOptOutLootDisableMixin`  `UnitPopupOptOutLootEnableMixin`  `UnitPopupOptOutLootTitleMixin`
- `UnitPopupOtherSubsectionTitle`  `UnitPopupPartyInstanceAbandonButtonMixin`  `UnitPopupPartyInstanceLeaveButtonMixin`  `UnitPopupPartyLeaveButtonMixin`  `UnitPopupPersonalLootButtonMixin`  `UnitPopupPetAbandonButtonMixin`
- `UnitPopupPetBattleDuelButtonMixin`  `UnitPopupPetDismissButtonMixin`  `UnitPopupPetRenameButtonMixin`  `UnitPopupPetShowInJournalButtonMixin`  `UnitPopupPopoutChatButtonMixin`  `UnitPopupPromoteButtonMixin`
- `UnitPopupPromoteDemoteNeighborhoodManagerButtonMixin`  `UnitPopupPromoteGuideButtonMixin`  `UnitPopupPvpDisableButtonMixin`  `UnitPopupPvpEnableButtonMixin`  `UnitPopupPvpFlagButtonMixin`  `UnitPopupPvpFlagChoiceMixin`
- `UnitPopupPvpReportAfkButtonMixin`  `UnitPopupPvpReportGroupMemberButtonMixin`  `UnitPopupRadioButtonMixin`  `UnitPopupRafGrantLevelButtonMixin`  `UnitPopupRafRecruit`  `UnitPopupRafRemoveRecruitButtonMixin`
- `UnitPopupRafSummonButtonMixin`  `UnitPopupRaidDifficulty1ButtonMixin`  `UnitPopupRaidDifficulty2ButtonMixin`  `UnitPopupRaidDifficulty3ButtonMixin`  `UnitPopupRaidDifficultyButtonMixin`  `UnitPopupRaidTarget1ButtonMixin`
- `UnitPopupRaidTarget2ButtonMixin`  `UnitPopupRaidTarget3ButtonMixin`  `UnitPopupRaidTarget4ButtonMixin`  `UnitPopupRaidTarget5ButtonMixin`  `UnitPopupRaidTarget6ButtonMixin`  `UnitPopupRaidTarget7ButtonMixin`
- `UnitPopupRaidTarget8ButtonMixin`  `UnitPopupRaidTargetBaseMixin`  `UnitPopupRaidTargetButtonMixin`  `UnitPopupRaidTargetNoneButtonMixin`  `UnitPopupRecentAllyNoteButtonMixin`  `UnitPopupRecentAllyPinButtonMixin`
- `UnitPopupRemoveBnetFriendButtonMixin`  `UnitPopupRemoveFriendButtonMixin`  `UnitPopupReportBattlePetButtonMixin`  `UnitPopupReportButtonMixin`  `UnitPopupReportChatButtonMixin`  `UnitPopupReportClubMemberButtonMixin`
- `UnitPopupReportFriendButtonMixin`  `UnitPopupReportGroupMemberButtonMixin`  `UnitPopupReportInWorldButtonMixin`  `UnitPopupReportNeighborhoodRosterMixin`  `UnitPopupReportPetButtonMixin`  `UnitPopupReportPvpScoreboardButtonMixin`
- `UnitPopupReportRecentAllyButtonMixin`  `UnitPopupRequestInviteButtonMixin`  `UnitPopupResetChallengeButtonMixin`  `UnitPopupResetChallengeModeButtonMixin`  `UnitPopupResetInstancesButtonMixin`  `UnitPopupSelectLootSpecializationButtonMixin`
- `UnitPopupSelectRoleButtonMixin`  `UnitPopupSelfHighlightCircleButtonMixin`  `UnitPopupSelfHighlightCommonMixin`  `UnitPopupSelfHighlightIconButtonMixin`  `UnitPopupSelfHighlightSelectButtonMixin`  `UnitPopupSetBNetNoteButtonMixin`
- `UnitPopupSetCustomTitleFriendNameButtonMixin`  `UnitPopupSetFocusButtonMixin`  `UnitPopupSetNoteButtonMixin`  `UnitPopupSetRaidAssistButtonMixin`  `UnitPopupSetRaidDemoteButtonMixin`  `UnitPopupSetRaidLeaderButtonMixin`
- `UnitPopupSetRaidMainAssistButtonMixin`  `UnitPopupSetRaidMainTankButtonMixin`  `UnitPopupSetRaidRemoveButtonMixin`  `UnitPopupSetRoleDpsButton`  `UnitPopupSetRoleHealerButton`  `UnitPopupSetRoleNoneButton`
- `UnitPopupSetRoleTankButton`  `UnitPopupSharedUtil`  `UnitPopupSliderMixin`  `UnitPopupSubsectionSeperatorMixin`  `UnitPopupSubsectionTitleMixin`  `UnitPopupSuggestInviteButtonMixin`
- `UnitPopupTargetButtonMixin`  `UnitPopupToggleDeafenMixin`  `UnitPopupToggleMuteMixin`  `UnitPopupToggleUserMuteMixin`  `UnitPopupTopLevelMenuMixin`  `UnitPopupTradeButtonMixin`
- `UnitPopupTransferNeighborhoodOwnerButtonMixin`  `UnitPopupUninviteButtonMixin`  `UnitPopupUpgradeTitleFriendToBattleTagButtonMixin`  `UnitPopupVehicleLeaveButtonMixin`  `UnitPopupViewBnetFriendsButtonMixin`  `UnitPopupViewHousesButtonMixin`
- `UnitPopupVoiceChatButtonMixin`  `UnitPopupVoiceChatMicrophoneVolumeButtonMixin`  `UnitPopupVoiceChatSettingsButtonMixin`  `UnitPopupVoiceChatSpeakerVolumeButtonMixin`  `UnitPopupVoiceChatUserVolumeButtonMixin`  `UnitPopupVoiceLevelsMixin`
- `UnitPopupVoiceMemberInfoMixin`  `UnitPopupVoiceMicrophoneVolumeSliderMixin`  `UnitPopupVoiceSpeakerVolumeSliderMixin`  `UnitPopupVoiceToggleButtonMixin`  `UnitPopupVoiceUserVolumeSliderMixin`  `UnitPopupVoteToKickButtonMixin`
- `UnitPopupWhisperButtonMixin`  `UnitPositionFrameMixin`  `UnitPositionFrameUpdateSecureMixin`  `UnoccupiedPlotPinMixin`  `UpperBlackBar`  `UserScaledButtonFitToTextMixin`
- `UserScaledChatFontNormal`  `UserScaledElementMixin`  `UserScaledFontBody`  `UserScaledFontGame15Shadow`  `UserScaledFontGameDisable`  `UserScaledFontGameDisableSmall`
- `UserScaledFontGameHighlight`  `UserScaledFontGameHighlightLarge`  `UserScaledFontGameHighlightRight`  `UserScaledFontGameHighlightSmall`  `UserScaledFontGameNormal`  `UserScaledFontGameNormalLarge`
- `UserScaledFontGameNormalMed2`  `UserScaledFontGameNormalSmall`  `UserScaledFontGlueDisable`  `UserScaledFontGlueHighlight`  `UserScaledFontGlueNormal`  `UserScaledFontGlueNormalExtraSmall`
- `UserScaledFontGlueNormalLarge`  `UserScaledFontHeader`  `UserScaledFontNumberNormalRight`  `UserScaledFontNumberNormalRightGray`  `UserScaledFontNumberNormalRightGreen`  `UserScaledFontNumberNormalRightRed`
- `UserScaledFontNumberNormalRightYellow`  `UserScaledFontSystem15Shadow`  `UserScaledFontSystem_Body`  `UserScaledFontSystem_Header`  `UserScaledFrameByHeightMixin`  `UtilityCooldownViewer`
- `UtilityCooldownViewerMixin`  `VALDRAKKEN_MAJOR_FACTION_COLOR`  `VENTHYR_RED_COLOR`  `VERTICAL_FLYOUTS`  `VERY_DARK_GRAY_COLOR`  `VERY_LIGHT_GRAY_COLOR`
- `VIEWABLE_ACTION_BAR_PAGES`  `VISITABLE_URL_DEFAULT_CHAT_LINK_COLOR`  `VISUAL_ALERT_COLOR_BLUE`  `VISUAL_ALERT_COLOR_CYAN`  `VISUAL_ALERT_COLOR_GOLD`  `VISUAL_ALERT_COLOR_GREEN`
- `VISUAL_ALERT_COLOR_RED`  `Vector2DMixin`  `Vector3DMixin`  `Vector4DMixin`  `VehicleDataProviderMixin`  `VehicleMenuBarStatusBarText`
- `VehiclePinMixin`  `VehicleSeatIndicator`  `VehicleSeatIndicatorButtonMixin`  `VehicleSeatIndicatorMixin`  `VerticalLayoutMixin`  `VignetteDataProviderMixin`
- `VignettePinBaseMixin`  `VignettePinMixin`  `VignettePinPOIButtonMixin`  `VisibleWhilePlayingAnimGroupMixin`  `VisualAlertBaseMixin`  `VisualAlertFlashBaseMixin`
- `VisualAlertMarchingAntsBaseMixin`  `VisualAlertMixin`  `VisualAlertTargetMixin`  `VisualAlertsManager`  `VisualAlertsManagerMixin`  `VoiceActivityManager`
- `VoiceActivityManagerMixin`  `VoiceActivityNotificationBaseMixin`  `VoiceActivityNotificationMixin`  `VoiceActivityVolumeMixin`  `VoiceChatActivateChannelPromptButtonMixin`  `VoiceChatActivateChannelPromptMixin`
- `VoiceChatChannelActivatedNotification`  `VoiceChatChannelActivatedNotificationGlowFrame`  `VoiceChatChannelActivatedNotificationGlowFrameAnimIn`  `VoiceChatChannelActivatedNotificationMixin`  `VoiceChatDotsMixin`  `VoiceChatHeadsetButtonMixin`
- `VoiceChatHeadsetMixin`  `VoiceChatPromptActivateChannel`  `VoiceChatPromptActivateChannelGlowFrame`  `VoiceChatPromptActivateChannelGlowFrameAnimIn`  `VoiceChatPromptActivateChannelText`  `VoiceChatTranscriptionButtonMixin`
- `VoiceChatTranscriptionMixin`  `VoicePushToTalkMixin`  `VoiceTestMicrophoneMixin`  `VoiceToggleButtonAlwaysVisibileMixin`  `VoiceToggleButtonMixin`  `VoiceToggleButtonOnlyVisibleWhenLoggedInMixin`
- `VoiceToggleDeafenMixin`  `VoiceToggleMuteMixin`  `Voice_PartyChannelTypeToChatInfoType`  `Voice_RaidChannelTypeToChatInfoType`  `WARBOARD_OPTION_TEXT_COLOR`  `WARDROBE_SETS_ITEM_QUALITY_ICON_BORDER_ATLASES`
- `WARLOCK_PET_BONUS`  `WARNING_FONT_COLOR`  `WEB_MAJOR_FACTION_COLOR`  `WHITE_FONT_COLOR`  `WORLD_QUEST_ICONS_BY_PROFESSION`  `WORLD_QUEST_QUALITY_COLORS`
- `WORLD_QUEST_TYPE_ATLAS`  `WORLD_QUEST_TYPE_DUNGEON_TYPES`  `WORLD_RAID_MARKER_ORDER`  `WarbandSceneEntryMixin`  `WardrobeCustomSetCheckAppearancesFrame`  `WardrobeCustomSetCheckAppearancesMixin`
- `WardrobeCustomSetDropdownMixin`  `WardrobeCustomSetEditFrame`  `WardrobeCustomSetEditFrameMixin`  `WardrobeCustomSetEditFrameText`  `WardrobeCustomSetManager`  `WardrobeSetsDataProviderMixin`
- `WaypointLocationDataProviderMixin`  `WaypointLocationPinMixin`  `WeeklyRewardMixin`  `WeeklyRewardsUtil`  `WhiteLargeNumberFont`  `WhiteNormalNumberFont`
- `WhoFrameEditBox`  `WhoFrameEditBoxClearButton`  `WhoFrameEditBoxMixin`  `WhoFrameEditBoxSearchIcon`  `WhoInviteButtonMixin`  `WhoSearchMixin`
- `WideCatalogShopProductCardMixin`  `WidgetCenterDisplayFrameMixin`  `WidgetUtil`  `WorldFrame`  `WorldMapActionButtonMixin`  `WorldMapActivityTrackerMixin`
- `WorldMapBountyBoardMixin`  `WorldMapConstants`  `WorldMapCoordsPanelMixin`  `WorldMapFloorNavigationFrameMixin`  `WorldMapFrame`  `WorldMapFrameBg`
- `WorldMapFrameCloseButton`  `WorldMapFrameHomeButton`  `WorldMapFrameHomeButtonLeft`  `WorldMapFrameHomeButtonText`  `WorldMapFrameOverflowButton`  `WorldMapFramePortrait`
- `WorldMapFrameText`  `WorldMapFrameTitleText`  `WorldMapMixin`  `WorldMapNavBarButtonMixin`  `WorldMapNavBarMixin`  `WorldMapPOIQuantizerMixin`
- `WorldMapSidePanelToggleMixin`  `WorldMapTextFont`  `WorldMapThreatEyeMixin`  `WorldMapThreatFrameMixin`  `WorldMapTrackingOptionsButtonMixin`  `WorldMapTrackingOptionsFilterCounterMixin`
- `WorldMapTrackingPinButtonMixin`  `WorldMapTutorialMixin`  `WorldMapZoneTimerMixin`  `WorldMap_EventOverlayDataProviderMixin`  `WorldMap_EventOverlayPinMixin`  `WorldMap_WorldQuestDataProviderMixin`
- `WorldMap_WorldQuestPinMixin`  `WorldQuestCompleteAlertSystem`  `WorldQuestDataProviderMixin`  `WorldQuestObjectiveTracker`  `WorldQuestObjectiveTrackerMixin`  `WorldQuestPinMixin`
- `WorldQuestSpellEffectPinMixin`  `WorldQuestsSecondsFormatter`  `WowDropdownFilterBehaviorMixin`  `WowFilterButtonMixin`  `WowScrollBarThumbScriptsMixin`  `WowStyle1ArrowDropdownMixin`
- `WowStyle1DropdownMixin`  `WowStyle1FilterDropdownMixin`  `WowStyle2DropdownMixin`  `WowStyle2IconButtonMixin`  `WowTokenDialog`  `WowTokenRedemptionFrame`
- `WowTokenRedemptionFrameBg`  `WowTokenRedemptionFrameTitleText`  `WowTokenRedemptionFrameTopTileStreaks`  `WowTrimScrollBarMixin`  `WowTrimScrollBarStepperMixin`  `WrappedAndUnwrappedModelSceneMixin`
- `WrappedModelSceneMixin`  `YELLOW_FONT_COLOR`  `YELLOW_THREAT_COLOR`  `ZoneAbilityFrame`  `ZoneAbilityFrameMixin`  `ZoneAbilityFrameSpellButtonMixin`
- `ZoneAbilityFrameUpdater`  `ZoneLabelDataProviderMixin`  `ZoneTextFont`  `ZoneTextFrame`  `ZoneTextString`  `_G`
- `bit`  `characterFrameDisplayInfo`  `coroutine`  `expBar`  `g_addonCategoriesCollapsed`  `g_clubIdToSeenApplicants`
- `hash_ChatTypeInfoList`  `hash_EmoteTokenList`  `hash_SlashCmdList`  `inputBindingAxisListener`  `math`  `parentLabel`
- `rtable`  `store-error-icon`  `store-error-line`  `string`  `table`  `table: 000002C590231D90`
- `table: 000002C5FA2B4650`  `table: 000002C5FDF47200`  `table: 000002C5FDF8F120`  `table: 000002C5FDF91E70`  `table: 000002C5FDF96AE0`  `table: 000002C5FDF99880`
- `table: 000002C5FDF9C620`  `table: 000002C5FDF9F3C0`  `table: 000002C5FDFA4170`  `table: 000002C5FDFA6F10`  `table: 000002C5FDFA9CB0`  `tomtest`
- `utf8_lc_uc`  `utf8_uc_lc`
