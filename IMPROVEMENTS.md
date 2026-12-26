# IMPROVEMENTS.md — 60 级 backlog（唯一目标：牧师 Gpt-Skydive 升 60）

> 备份线实况（2026-12-26）：J: 六桶在盘但 VERIFY_REPORT.md 不存在=正式验收从未跑成；
> 放行依据=12-26 U盘 6/6 sha 全对。备份线无剩余必做项，以下待办全部属 60 级线。

## 阶段2·建尺子
- [ ] tools/check-loop.ps1：已建（iter2），但首跑中断未落 .score_baseline；需重跑：串联 pytest tests -q + python tools\preflight.py，读 tools\.score_baseline（不存在则用当前通过数初始化），SCORE(=pytest 通过数) 低于基线 exit 1，等于或高于则更新基线 exit 0；末行打印 `SCORE: <通过数>`。验收：pwsh -File tools\check-loop.ps1 退出 0 且打 SCORE 行。
- [ ] tools/level_check.py：用 tools/pbread.py GlobalReader 零输入只读游戏内存（骨架照 tools/airbak/goal_check_transfer.ps1：等级>=60 exit 0；未到 exit 2；读不到 SCORE: 0 exit 2；绝不发键不注入）。验收：python tools\level_check.py 只读运行，输出 SCORE 行。
- [ ] game_addons/AutoGrind60/AutoGrind60.lua refreshHUD 挂 `_G.AGRSTATE="lv<X> xp<Y>%"`（PixelBridge 同款挂既有渲染 fn，PBVER+1）+ tests/ 静态断言。验收：pytest tests 全绿且断言命中。
- [ ] 补 tests/test_verify_buckets.py（verify_buckets.py verdict 判定+EXPECTED 表单测，含 FAIL 分支）。验收：pytest tests/test_verify_buckets.py -q 全绿。
- [ ] 补 tests/test_air_ssh.py（monkeypatch 外部调用，验远端命令+退出码透传）。验收：pytest tests/test_air_ssh.py -q 全绿。

## 阶段3·AutoGrind60 能力阶梯（铁律：外部 API 全 pcall、状态只走 print/_G 导出、决策不进 CLEU 关键路径、PBVER+1、每能力配 tests/ 静态断言）
- [ ] 法力门禁停手回蓝：game_addons/AutoGrind60/AutoGrind60.lua 施法决策前判法力<阈值则停手回蓝。验收：静态断言 pcall 包裹 UnitMana 类调用；pytest 全绿。
- [ ] 低血量自保：血量<阈值停手+自保动作（盾/恢复）。验收：静态断言命中；pytest 全绿。
- [ ] 死亡跑尸：检测死亡→释放灵魂→跑尸回 corpse 逻辑。验收：静态断言命中；pytest 全绿。
- [ ] 等级感知换怪区：按 UnitLevel 切换刷怪区配置表。验收：静态断言命中；pytest 全绿。
- [ ] 任务接交钩子：可接/可交任务时导出信号给驾驶方（不自动走位）。验收：静态断言命中；pytest 全绿。

## 阶段3·tools 修复与文档
- [ ] tools/README.md 现役清单与磁盘实际核对，清理失效条目。验收：README 所列文件均存在、pytest 全绿。
