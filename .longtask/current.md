# 当前长程任务：术士自动化插件 v0.4.5 终版交付（FAWS+AHK，无限服 1.60.1）

> 快照（2026-12-27 12:4x，YG 工单：能完全运行不报错的术士自动化插件——比对/核实/重跑）。
> 本文件取代 12-19 CD 产线快照（历史在 archive/）。

## 最终目标
① v0.4.4 引擎线 × v0.4.1 配置线合并为 v0.4.5 单一权威版；② FAWS 插件 Lua5.1 实装拒载 bug 修复；
③ 全链路（pytest / Lua5.1 编译 / AHK 编译 / 九场景 E2E）全绿并封存证据；④ 便携包+实机部署。

## 已完成（本轮 12:0x-12:4x）
- 三车道并行核实：pytest 230/230 全绿；FAWS 0.4.4 Lua5.1 loadstring FAIL（SafeRun 闭包吞 ...）实锤；
  v0.4.4 引擎九场景复跑 PASS 9/9 ×2（.longtask\rerun_20261227\，与 12-24 基线逐键一致）。
- FAWS v0.4.5：OnEvent 顶层绑定 a1/a2/a3，内层 8 处 ... 改位置读取；lupa Lua5.1 loadstring PASS。
- 引擎 v0.4.5：v0.4.4 全量整改 + config.ini 外置 + F11 自检 + LOG_FILE 相对路径锚定；
  GBK 源 + Ahk2Exe(/cp 936) 编译 exit 0（exe sha256=7bb726c5…4ff81）。
  （踩坑：ToolTip 文本内半角逗号被 v1 传统参数切分致 Unexpected ")"——已改 / 分隔。）
- 合并版九场景 E2E：r3/r4 overall=PASS 9/9 ×2，allKeysEchoedInDecisions=True，leftover=0
  （fa_验收\v4_result_r3/r4.json + evidence_r3/r4）。
- 便携包：dist\术士全自动循环_v0.4.5_便携包.zip（exe+ahk+config.ini 实测 437-787@662+
  Interface\AddOns FAWS 0.4.5+toolchain+说明，SHA256SUMS 9 行+BUILDINFO）；root dist 已同步。
- 实机部署：FAWS 0.4.5 → D:\魔兽世界\World of Warcraft\_forever_\Interface\AddOns\
  （部署前备份 .longtask\backups\client_addons_pre_faws045_20261227；白名单 enabled 已在；
  游戏未运行，下次登录生效）。root upstream 引擎替换为 v0.4.5（备份 upstream_engine_20261227）。

## 进行中 / 下一步
- root 线回归（ahk\test\scenarios_v4.ps1 r1/r2，config.ini 路径 + K_TAB=0）跑批中；
- verify-longtask.ps1 → git commit → push warlock-rotation-v04（代理 7897）；
- root 仓 commit（upstream v0.4.5 + dist v0.4.5 五件）；用户侧只需登录游戏 /wsr coords 复核。

## 验收口径（本轮）
pytest 全绿 + Lua5.1 loadstring PASS + Ahk2Exe exit 0 + E2E 两轮 PASS 9/9 + 产物存在 + 文档更新 + git commit。

## 阻塞点
- 无硬阻塞。B6/B9/B11/C6/C7/C10/C12 维持 12-24 冻结清单（待实机/天赋数据）。
- 实机校准（/wsr coords 复核 + F11 自检）需用户登录游戏后一次点击级配合。