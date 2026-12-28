# Loop 目标：魔兽世界 60 级（牧师 Gpt-Skydive）

唯一目标 = 牧师 Gpt-Skydive 升到 60 级。
**验收双通道（2026-12-28 对齐）**：
- 艾尔线（主战场）：`python tools\air_level_check.py` 输出 SCORE>=60（exit 0；读不到 exit 2）。
- WIN 线（备胎，游戏须在本机开）：`python tools\level_check.py` 输出 SCORE>=60（exit 0）。
> 注意：level_check.py 读的是本机进程内存，艾尔跑游戏时它读不到，勿当唯一判据。

## 六桶备份事实（2026-12-26，防失实档案）
- J:\AirBackup\b20261223 六桶 tar.gz + chunks/ 已在盘，但 VERIFY_REPORT.md **不存在**
  → J: 正式验收从未跑成，goal_check_transfer.ps1 将永远 NOT-READY，不作门禁依据。
- 放行依据 = 12-26 U盘全量 6/6 sha 全对（F:\buckets\manifest.sha256）；艾尔侧已据 owner 令清场。
- 正式验收大概率无法补跑（艾尔已清）；如需补验只能以 U 盘/归档件为基线，走 RUNBOOK_verify.md。

## 分工铁律
- S1 拥有游戏驾驶权（按键注入/发键/点鼠标/杀游戏进程全归 S1）。
- 本 loop 只做离线代码 + 测试 + 文档 + 只读监测，绝不驱动游戏。

## 每轮动作（阶段3·无尽改进）
1. 从 IMPROVEMENTS.md 取第一条未勾项实现（AutoGrind60 能力阶梯优先）。
2. 门禁：`pwsh -File tools\check-loop.ps1`（pytest + preflight + SCORE 门）全绿。
3. `python tools\level_check.py` 只读探等级（SCORE: n，读不到也是只读失败，不动游戏）。
4. git commit；勾掉该条；(时间,SCORE) 追加 .longtask/level_history.csv。

## AutoGrind60 能力阶梯（每条：外部 API 全 pcall、状态只走 print/_G 导出、决策不进 CLEU 关键路径、PBVER+1、配 tests/ 静态断言）
法力门禁停手回蓝 → 低血量自保 → 死亡跑尸 → 等级感知换怪区 → 任务接交钩子。

## 硬约束（违者返工）
- 网络冻结令（2026-12-26）：只许只读诊断，禁动本机任何网络环境，子 agent 同受约束。
- 不写 C 盘；不做 Windows 计划任务/启动项/服务/WMI；每步 commit。
- 改插件两步走：repo(game_addons) → 部署 Interface\AddOns（备份 tools/_bak/）→ 升 PBVER；部署留人工。
