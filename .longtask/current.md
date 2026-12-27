# 当前长程任务：术士自动化插件 v0.4.5 终版交付（FAWS+AHK，无限服 1.60.1）

> 快照（2026-12-27 12:5x，YG 工单：能完全运行不报错的术士自动化插件——比对/核实/重跑）。
> 本文件取代 12-19 CD 产线快照（历史见恢复顺序）。

## 最终目标
① v0.4.4 引擎线 × v0.4.1 配置线合并为 v0.4.5 单一权威版；② FAWS 插件 Lua5.1 实装拒载 bug 修复；
③ 全链路（pytest / Lua5.1 编译 / AHK 编译 / 九场景 E2E）全绿并封存证据；④ 便携包+实机部署。

## 恢复顺序
1. Get-Content .longtask\progress.md -Tail 60（append-only 账本）
2. fa_验收\v4_result_r{1..4}.json（四轮验收结果）+ 复审整改报告_v044.md（36 条处置）
3. git log -3（7918e2e 起为 v0.4.5 终版）

## 当前状态
- 全链路绿：pytest 230/230；FAWS v0.4.5 Lua5.1 loadstring PASS；引擎 Ahk2Exe(/cp 936) exit 0；
  v0.4.4 基线复跑 r1/r2 PASS 9/9（与 12-24 封存逐键一致）；合并版 r3/r4 PASS 9/9
  （allKeysEchoedInDecisions=True，leftover=0）；root 线回归（config.ini+K_TAB=0 路径）R1/R2 PASS。
- 产物：tools\ahk\术士全自动循环_v0.4.5.ahk（GBK）+ dist\术士全自动循环_v0.4.5.exe
  （sha256=7bb726c5…4ff81）+ dist\术士全自动循环_v0.4.5_便携包.zip（SHA256SUMS 9 行+BUILDINFO）。
- 部署：FAWS 0.4.5 → D:\魔兽世界\World of Warcraft\_forever_\Interface\AddOns\（游戏未运行，
  下次登录生效；白名单 enabled 已在；部署前备份 client_addons_pre_faws045_20261227）。
- root 仓：ahk\upstream 引擎已换 v0.4.5（备份 upstream_engine_20261227），dist 五件已同步；
  ahk\test\run 已备份（ahk_test_run_pre_v045_20261227）。

## 当前阻塞点
- 环境级（非本项目缺陷）：I: 盘未挂载 → verify 第 7 项 vault 交接文件不可检；J: 盘历史路径同此。
- 实机校准需用户登录游戏一次：/wsr coords 复核 + F11 自检（坐标已预填 437-787@662）。
- B6/B9/B11/C6/C7/C10/C12 维持 12-24 冻结清单（待实机/天赋数据），详见复审整改报告_v044.md。

## 下一条具体行动
1. push warlock-rotation-v04（git 走 127.0.0.1:7897 代理）→ PR #11 自动更新；
2. root 仓 commit（upstream v0.4.5 + dist v0.4.5 五件 + test run 备份记录）；
3. 用户登录游戏：/wsr coords 抄录 → 与 config.ini 对账（不符则改 ini 重启程序）→ F11 自检 → NumpadAdd 启动 → 木桩 1 分钟对账 decisions_v4.log。

## 验收方法
pytest tests 全绿 + lupa Lua5.1 loadstring PASS + Ahk2Exe exit 0 + scenarios_v4.ps1 两轮 overall=PASS 9/9
+ 产物存在（exe/zip/SHA256SUMS/BUILDINFO/evidence_r3/r4）+ 文档更新 + git commit + verify-longtask 高分通过。