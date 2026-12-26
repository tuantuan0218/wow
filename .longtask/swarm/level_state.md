# level_state.md — S2 审计员独立核验记录（append-only）
> 维护者：S2 审计员。每轮流程：S1 在 level_pilot_log.md 的最新声称 vs S2 自己的 F13 截图+OCR 独立读数。
> 判定：VERIFIED=一致；MISMATCH=不一致（立即报告主 agent）；NO_CLAIM=S1 暂无声称可核，仅存证 S2 独立读数。

## Baseline（第一轮审计，S2 独立采证，未经 S1）
- 2026-12-26 07:54 艾尔本地时间 | NO_CLAIM：level_pilot_log.md 尚不存在，S1 无声称可核；本行为 baseline 存证。
- S2 独立读数（截图 WoWScrnShot_122626_075418.jpg，ZCode 批量任务「按C→F13截屏→按C」，OCR）：
  - 角色：Gpt Skydive，**等级1 牧师**（C 面板原文「等级1牧师」，坐标 161,117）
  - 血/蓝：**51/51、215/215**，双 100%
  - 位置：**寒脊山谷**（丹莫罗出生点），小地图 **29.9, 71.5**（07:47:28 首拍为 29.9, 72.0）
  - 目标框：寒脊山巡山人·斯登·粗臂（NPC 非敌对）；更早一拍目标为 尤里<杂货供应商>
  - 死亡判定：无墓碑/释放灵魂界面 → **存活**；战斗记录无异常
- 健康监控（07:46:5x 采样）：
  - 游戏进程 pid **65795** 存活：etime 18:07，CPU 157.8%
  - TCP ESTABLISHED = **3**
  - ZCode 存活：zcode-cli ×4 + ZCode Helper（gpu-process）
  - ZCode 队列纪律：S2 全程单条在飞，未堆叠
- 待办（下轮）：① XP% 未读出（C 面板概况页无经验行，试默认 UI 底部经验条/悬浮）② 核实 C 面板已关闭（若关失败，下轮截图会露出面板文字）③ 等 S1 首条声称做首次 VERIFIED/MISMATCH
- 异常分级：无 CRITICAL，无 WARN
