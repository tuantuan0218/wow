# DSH 艾尔记忆系统 · 当前快照（current.md）

> 快照 v1（2026-12-27，G4 蜂群线建立）。≤120 行，每次会话收尾更新本文件。
> 历史账本：~/.dsh/sop/progress.md（append-only）；工作协议：~/.dsh/sop/SOP.md。

## 最终目标
- WoW 自动化闭环（operator 验收令 = 人物升到 60 级），由 DSH（DeepSeek Agent 宿主）在艾尔上承载 computer-use 手+眼驱动。
- DSH 记忆系统（本 sop/ 目录）保证任何新会话可 5 分钟内恢复上下文继续干活。

## 当前状态（2026-12-27）
- **DSH 本体**：已装。全局 `~/.local/bin/dsh` + 包装器 `~/.local/bin/dshh`（= dsh --profile headless）。
  - 版本**实测 0.2.0-rc.2**（全局包与 headless profile CUA 包一致；任务书原记 0.3.0-rc.5 与实测不符，以实测为准）。
  - 宿主已解包；node v22.23.2 在 ~/.local/bin/node（非交互 ssh 裸调 dsh 会 env: node not found，必须走 dshh）。
  - headless 通道三连烟测已通过（算术/文件操作/会话持久化，见 ~/.dsh/sop/progress.md 账本）。
- **破甲（redteam）**：ALL-LAYERS-OK **66/73**。红队预设声明在 ~/.dsh/redteam/preset-declare.json。
- **API 接线**：provider = 最快优先（fastest-first），已接线，headless 真跑通（输出 DSH-AIR-OK 实锤）。
- **CUA（computer use）**：TCC 授权行已补（授权对象 ~/.local/bin/node）；**dshh CUA 待复测**——
  早前试射被 Screen Recording TCC 拦，补授权后尚未重新验证截图/注入链路。
  已知残余风险：合盖显示墙（screencapture 可能仍 no image）、屏幕锁定策略。
- **WoW 闭环**：**未开始**。游戏侧已进世界（Gpt Skydive lv1 牧师，寒脊山谷），DSH 驱动侧零动作。

## 阻塞
- dshh CUA 复测未做 → 手+眼链路是否真通无实锤（下一任务的第一个动作）。
- 合盖/锁屏对截屏的影响未定谳。

## 下一步（按序）
1. dshh CUA 复测：一条 `dshh "用 computer use 截一张屏，报告分辨率"` 拿实锤。
2. 复测通过 → 设计 WoW 最小闭环：截屏→识别血条/坐标→一次移动或攻击→再截屏验证变化。
3. 每完成一步更新 ~/.dsh/sop/current.md 并在 progress.md 记一行。

## 验收方法
- 新会话恢复验收：`dshh "读 ~/.dsh/sop/current.md，用一句话复述当前最终目标和下一步"`，
  回答须含关键事实（破甲 ALL-LAYERS-OK 或 computer use）。
- CUA 验收：dshh 会话内完成一次真实截屏并描述内容。
- WoW 闭环验收：operator 确认人物等级上涨。
