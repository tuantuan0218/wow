# 对账报告：官方 API 基线 vs 本地客户端

官方来源：`Gethe/wow-ui-source @ live (Interface/AddOns/Blizzard_APIDocumentationGenerated)`
官方文件数：29，解析失败 0

本地来源：PBAPI 插件在运行期枚举 `_G` 得到的 `api_dump.json`

## 逐命名空间对账

| 命名空间 | 官方 | 本地 | 一致 | 仅官方 | 仅本地 |
|---|---|---|---|---|---|
| `(全局)` | 210 | 6183 | 210 | 0 | 5973 |
| `C_AssistedCombat` | 4 | 4 | 4 | 0 | 0 |
| `C_AuraContainerUtil` | 10 | 10 | 10 | 0 | 0 |
| `C_CombatLog` | 11 | 11 | 11 | 0 | 0 |
| `C_CombatLogSecure` | 9 | 0 | 0 | 9 | 0 |
| `C_CooldownViewer` | 7 | 7 | 7 | 0 | 0 |
| `C_DamageMeter` | 8 | 8 | 8 | 0 | 0 |
| `C_EncounterTimeline` | 34 | 34 | 34 | 0 | 0 |
| `C_LossOfControl` | 5 | 5 | 5 | 0 | 0 |
| `C_RestrictedActions` | 4 | 3 | 3 | 1 | 0 |
| `C_Secrets` | 27 | 27 | 27 | 0 | 0 |
| `C_Spell` | 65 | 73 | 65 | 0 | 8 |
| `C_SpellBook` | 46 | 52 | 46 | 0 | 6 |
| `C_System` | 1 | 1 | 1 | 0 | 0 |
| `C_UnitAuras` | 38 | 40 | 38 | 0 | 2 |
| **合计** | **479** | **6458** | **469** | | |

## 差异明细

### `(全局)`

**仅本地有（官方文档未收录或本服新增，5973 个）：** `ACHIEVEMENTUI_SELECTEDFILTER`, `APIDocumentation_LoadUI`, `AbbreviateLargeNumbers`, `AbbreviateNumbers`, `AcceptAreaSpiritHeal`, `AcceptBattlefieldPort`, `AcceptDuel`, `AcceptGroup`, `AcceptGuild`, `AcceptProposal`, `AcceptQuest`, `AcceptResurrect`, `AcceptSpellConfirmationPrompt`, `AcceptTrade`, `Accumulate`, `AccumulateOp`, `AceGUIEditBoxInsertLink`, `AceGUIMultiLineEditBoxInsertLink`, `AcheivementFullSearchResultsButton_OnClick`, `AchievementAlertFrame_OnClick`, `AchievementAlertFrame_SetUp`, `AchievementButton_GetProgressivePoints`, `AchievementButton_Localize`, `AchievementButton_LocalizeMetaAchievement`, `AchievementButton_LocalizeMiniAchievement`, `AchievementButton_LocalizeProgressBar`, `AchievementButton_ResetTable`, `AchievementCategoryButton_Localize`, `AchievementComparisonButton_Localize`, `AchievementComparisonFriendButton_Desaturate`, `AchievementComparisonFriendButton_OnLoad`, `AchievementComparisonFriendButton_Saturate`, `AchievementComparisonPlayerButton_Desaturate`, `AchievementComparisonPlayerButton_OnLoad`, `AchievementComparisonPlayerButton_Saturate`, `AchievementFrameAchievementsBackdrop_OnLoad`, `AchievementFrameAchievements_CheckGuildMembersTooltip`, `AchievementFrameAchievements_ForceUpdate`, `AchievementFrameAchievements_GetSelectedAchievementId`, `AchievementFrameAchievements_GetSelectedElementData`

### `C_CombatLogSecure`

**仅官方有（本地缺失，9 个）：** `AddEventFilter`, `ClearEventFilters`, `CreateCombatLogMessage`, `GetCurrentEntryInfo`, `GetCurrentEventInfo`, `GetEntryCount`, `SeekToNewestEntry`, `SeekToPreviousEntry`, `ShouldShowCurrentEntry`

### `C_RestrictedActions`

**仅官方有（本地缺失，1 个）：** `InCombatLockdown`

### `C_Spell`

**仅本地有（官方文档未收录或本服新增，8 个）：** `CancelAutoRepeatSpell`, `CancelItemTempEnchantment`, `GetItemCooldown`, `GetMawPowerBorderAtlasBySpellID`, `GetSpellLossOfControlCooldown`, `GetTargetSpellID`, `IsActiveSpell`, `PlaceTargetingSpellAtCursor`

### `C_SpellBook`

**仅本地有（官方文档未收录或本服新增，6 个）：** `AbortSpellIntro`, `GetClassSkillLineInfo`, `GetSpellBookItemLossOfControlCooldown`, `IsSpellBookItemLooseFlyoutMember`, `IsSpellBookItemLowRank`, `SetBarSlotFromIntro`

### `C_UnitAuras`

**仅本地有（官方文档未收录或本服新增，2 个）：** `AddPrivateAuraAppliedSound`, `RemovePrivateAuraAppliedSound`

## 解读

- **仅官方有**：可能是本客户端裁剪掉的 API，或官方基线版本较新。
- **仅本地有**：可能是本服自定义 API，或该命名空间未包含在已下载的官方文档里（本次只下载了 29 个文档文件，官方共 622 个）。
- **一致**：跨两个独立来源互相印证，可信度最高。
