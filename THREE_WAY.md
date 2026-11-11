# 三方对账报告 v2

## 三个独立来源

| 来源 | 内容 | 数量 |
|---|---|---|
| ① 官方文档 | Blizzard_APIDocumentationGenerated | 479 函数 |
| ② 二进制字符串 | Wow.exe (98.2 MB) | 80798 标识符 |
| ③ 运行期枚举 | `_G` 反射 | 全局 6183 + 命名空间成员 4940 |

> 二进制判定规则：名字出现在 Wow.exe 的 ASCII 字符串里 → C 侧注册。
> 运行期判定规则：全局函数查短名，命名空间函数查 `ns.短名` 完整名。

## 对账矩阵（官方 479 个函数）

| 象限 | 含义 | 数量 | 占比 |
|---|---|---|---|
| `RB` | 三方齐全（官方+运行期+二进制）—— 最高可信 | 469 | 97.9% |
| `R-` | 官方+运行期有，二进制无 —— 纯 Lua 定义或编译期改名 | 0 | 0.0% |
| `-B` | 官方+二进制有，运行期无 —— 编译进但未暴露 | 10 | 2.1% |
| `--` | 仅官方有 —— 本地完全缺失 | 0 | 0.0% |
| **合计** | | **479** | 100% |

**运行期一致率：469/479 = 97.9%**（官方函数在本地运行期可找到的比例）

### `RB` — 三方齐全（官方+运行期+二进制）—— 最高可信（469 个）

- `C_AssistedCombat.GetActionSpell`  `C_AssistedCombat.GetNextCastSpell`  `C_AssistedCombat.GetRotationSpells`
- `C_AssistedCombat.IsAvailable`  `C_AuraContainerUtil.ProcessAuraTooltipBackdropOptions`  `C_AuraContainerUtil.ProcessAuraTooltipNineSliceOptions`
- `C_AuraContainerUtil.ProcessAuraTooltipTextureSliceOptions`  `C_AuraContainerUtil.ProcessCustomAuraButtonApplicationBarOptions`  `C_AuraContainerUtil.ProcessCustomAuraButtonApplicationCountOptions`
- `C_AuraContainerUtil.ProcessCustomAuraButtonCasterNameOptions`  `C_AuraContainerUtil.ProcessCustomAuraButtonDispelTypeTextOptions`  `C_AuraContainerUtil.ProcessCustomAuraButtonDispelTypeTextureOptions`
- `C_AuraContainerUtil.ProcessCustomAuraButtonDurationBarOptions`  `C_AuraContainerUtil.ProcessCustomAuraButtonDurationTextOptions`  `C_CombatLog.ApplyFilterSettings`
- `C_CombatLog.AreFilteredEventsEnabled`  `C_CombatLog.ClearEntries`  `C_CombatLog.DoesObjectMatchFilter`
- `C_CombatLog.GetEntryRetentionTime`  `C_CombatLog.GetMessageLimit`  `C_CombatLog.IsCombatLogRestricted`
- `C_CombatLog.RefilterEntries`  `C_CombatLog.SetEntryRetentionTime`  `C_CombatLog.SetFilteredEventsEnabled`
- `C_CombatLog.SetMessageLimit`  `C_CooldownViewer.GetCooldownViewerCategorySet`  `C_CooldownViewer.GetCooldownViewerCooldownInfo`
- `C_CooldownViewer.GetGroupBuffItems`  `C_CooldownViewer.GetLayoutData`  `C_CooldownViewer.GetValidAlertTypes`
- `C_CooldownViewer.IsCooldownViewerAvailable`  `C_CooldownViewer.SetLayoutData`  `C_DamageMeter.GetAvailableCombatSessions`
- `C_DamageMeter.GetCombatSessionFromID`  `C_DamageMeter.GetCombatSessionFromType`  `C_DamageMeter.GetCombatSessionSourceFromID`
- `C_DamageMeter.GetCombatSessionSourceFromType`  `C_DamageMeter.GetSessionDurationSeconds`  `C_DamageMeter.IsDamageMeterAvailable`
- `C_DamageMeter.ResetAllCombatSessions`  `C_EncounterTimeline.AddEditModeEvents`  `C_EncounterTimeline.AddScriptEvent`
- `C_EncounterTimeline.CancelAllScriptEvents`  `C_EncounterTimeline.CancelEditModeEvents`  `C_EncounterTimeline.CancelScriptEvent`
- `C_EncounterTimeline.FinishScriptEvent`  `C_EncounterTimeline.GetCurrentTime`  `C_EncounterTimeline.GetEventColor`
- `C_EncounterTimeline.GetEventCountBySource`  `C_EncounterTimeline.GetEventHighlightTime`  `C_EncounterTimeline.GetEventInfo`
- `C_EncounterTimeline.GetEventList`  `C_EncounterTimeline.GetEventState`  `C_EncounterTimeline.GetEventTimeElapsed`
- `C_EncounterTimeline.GetEventTimeRemaining`  `C_EncounterTimeline.GetEventTimer`  `C_EncounterTimeline.GetEventTrack`
- `C_EncounterTimeline.GetSortedEventList`  `C_EncounterTimeline.GetTrackInfo`  `C_EncounterTimeline.GetTrackList`
- ……还有 409 个

### `-B` — 官方+二进制有，运行期无 —— 编译进但未暴露（10 个）

这些函数二进制里有注册名，但运行期 `_G` 上没有。可能属于未加载的按需加载（LoadOnDemand）命名空间。

- `C_CombatLogSecure.AddEventFilter`  `C_CombatLogSecure.ClearEventFilters`  `C_CombatLogSecure.CreateCombatLogMessage`
- `C_CombatLogSecure.GetCurrentEntryInfo`  `C_CombatLogSecure.GetCurrentEventInfo`  `C_CombatLogSecure.GetEntryCount`
- `C_CombatLogSecure.SeekToNewestEntry`  `C_CombatLogSecure.SeekToPreviousEntry`  `C_CombatLogSecure.ShouldShowCurrentEntry`
- `C_RestrictedActions.InCombatLockdown`

## 机密标注 × 象限交叉

| 象限 | SecretReturns | SecretArguments | 受保护 |
|---|---|---|---|
| `RB` | 15 | 418 | 7 |
| `-B` | 0 | 4 | 9 |

## 结论

1. **469/479 (97.9%) 三方齐全** —— 官方文档、二进制注册、运行期暴露三者互证，这是最高可信层。
2. **10 个函数二进制有、运行期无** —— 它们编译进了客户端但当前会话未暴露（按需加载命名空间或条件注册），不代表不可用，代表「按需」。
3. 本地运行期共有 11123 个 API 名（全局 + 命名空间成员），其中二进制可确认 7020 个为 C 侧注册，其余为纯 Lua 定义（FrameXML 里的 UI 函数）。
4. 结合 DELTA_REPORT：本地在官方之外多出的函数（如 `C_Spell.IsActiveSpell`、`IsSpellBookItemLowRank`）属于旧版本 API 的保留，佐证「12.x 框架 + WotLK API 面」的混合架构。

---

机器可校验：`python verify_api.py`