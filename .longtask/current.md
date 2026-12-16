# 当前长程任务：71346 产线自动循环（CD 真值 → 施法决策 → 零空按）+ Route A 大模型玩魔兽

> 快照式 current.md（v7，2026-12-16 10:4x：**M4 管线级贯通**——注入/桥接/热键全实证，
> 模型层=qwen3.8-27b 慢动作+撞墙循环+网关 400，待用户视觉确认与模型升级。
> 单活节=本文件；历史见 `.longtask/archive/` 与 progress.md。

## 最终目标
① WoW 产线稳定自动循环（CD 真值→PBRotate→dot_autopress→keeper，用户零空按）；
② Route A：大模型（Lumine2 视觉大脑）接管 Wow 角色自主玩（M1✅ M2✅ M3=视觉导航
   简化✅ M4=管线贯通✅/模型能力⏳）。

## 当前状态（2026-12-16 10:4x：pid=22440 在世界，M4d 已 Ctrl+F12 干净停机）
- **★M4 管线级验收项全过**（hangrun_m4d.jsonl，10:27-10:34）：
  ①步数=12 记录/10 executed；②Ctrl+F12 全局热键停机实证（进程退出+键释放+
  "Stopped. Model-controlled keys and mouse buttons released"）；③fallback 比例 6/12
  （全部=网关 HTTP 400 "unsupported JSON type"+重试超时，adapter 兜底 noop）；
  ④PBPOS 净位移 ~2.3 单位（模型驱动，障碍区+网关抖动拖慢）+ 桥接保持实证
  （action_input_grace_ms=12015×4，w 跨推理保持，autorepeat 实测 800ms→1.8 单位）。
- **三根因闭环（今日最大成果，progress.md 详录）**：
  ①scancode-only SendInput 对本客户端不可见（按 VK 层读键）→ windows_input.py
  已补丁发 wVk（备份 _bak_windows_input.scancode_orig.py）；
  ②venv python.exe 来源注入被路径级静默拦截（同 API 的 I:\Python314 正常）
  → PYTHONPATH 桥跑 run.py（根因未定案，火绒嫌疑）；
  ③run.py grace=0.1s 掐死桥接 → 已补丁 12s（备份 _bak_run.py.20261216）+
  config.json wow_test_cn handoff_release_keys=[]（备份 _bak_config.json.20261216）。
- **发射模板（M4 后续所有发射照抄）**：
  `$env:PYTHONPATH='D:\tdsh\lumine2\client;D:\tdsh\lumine2\client\.venv314\Lib\site-packages'`
  + MODEL_API_URL=http://127.0.0.1:8765 + LUMINE_BG_INPUT=0 →
  `I:\Python314\python.exe run.py --game wow_test_cn ...`（Start-Process 分离+日志重定向）。
  adapter 照旧（venv 跑无妨，不做输入）。
- 模型层现状（21:0x 数据分析修正）：qwen3.8-27b 零动作=场景函数（自由 2-12%，
  卡墙 42%——卡墙时合理放弃），动作组合丰富（w61/rmb44/a28@91 步长跑）；
  真短板=速度 1.2-3.2s/步 + 脱困策略弱（提示词已对症：禁连续零动作+
  脱困优先级+dx 幅度）。网关 400 已结案（10:2x 瞬时抖动，17:42 后零复发，监控）。
  真练级需 Lumine2 官方 server（SM89+/16GB）。详见 progress 21:0x。
- **M5-B2 纯后台功能达成（22:4x 验收）**：双会话实战（会话 1=游戏+bot 后台，
  会话 2=wowbot RDP 用户工作）；位移 +12.7 单位；**A/D 交替脱困实战触发**；
  零 400；全链自愈（掉线驱回+进程死全后台重启）。约束如实：打字与 bot 注入
  互斥（单键盘），被动焦点补丁消除争夺；鼠标+阅读类可并行。
- 前情：反和谐 71427 全链销账（12-16 00:5x，双击即用）；FABridge fa-bridge-7 已部署（392/378 secret 真值雷修复，/reload 待切换后）；
  22440 已 +85min 稳定（今日三连崩台账见 progress.md，#1/#2/#3 未归因但已不复现）。

## 当前阻塞点（21:1x 全量刷新）
1. **M5-B2 用户切换**（唯一主阻塞）：全组件就绪，30 秒物理切换（协议
   tmp/m5_switch_protocol.md）；切后 `tools/m5_post_switch.py` 一键到判定。
2. 用户可选（不阻塞）：火绒信任区加 D:\tdsh\lumine2（恢复 venv 直跑）；
   RTX 40 系 16GB+（Lumine2 server 本机原生部署，需求清单见 vault 交接）。
3. 战斗实弹（fa-bridge-7 /reload 后打一场读差分）/ UIERR 归因 / keeper 心火
   豁免 / AHDriver v0.4.0——挂起待窗口。

## 已结案（勿再投入）：网关 400（瞬时抖动，监控）；venv 拦截根因（火绒路径
   信任区 Low IL，拷贝测试实锤）；黑帧守卫+帧过期签名+VDD 兜底就绪。

## 下一条具体行动
1. **M5-B2 双会话（路线已定，全组件就绪）**：唯一剩余=用户 30 秒切换
   （Win+L→wowbot；协议 tmp/m5_switch_protocol.md 已重写 9 节终版）。
   切后一键：`tools/m5_post_switch.py`（三腿联锁验证+自愈+自动发射+自动报告）。
   tools/ 三件套：m5_three_legs.py / m5_post_switch.py / m5_launch_bot.cmd。
   历史包袱：单系统四路全灭与三变体选边过程见 progress.md 17:5x-20:0x；
   rdpwrap 已装（3389 监听，留作监听层）。
2. 切换后：fa-bridge-7 /reload（断连侧）→ 战斗实弹差分。
3. 模型能力升级线：Lumine2 官方 server（RTX 40 系 16GB+ 原生 Win 可跑，
   精确需求清单见 vault 交接）。
4. 收工例行：verify-longtask exit 0 + commit。

## 验收方法
- 例行：prod_status.py PASS / verify-longtask.ps1 exit 0（必须 pwsh）/ pytest tests -q 全绿
- Route A M4：hangrun_m4*.jsonl 步数>0 executed / tuan_adapter_log fallback 比例 /
  PBPOS 位移 / Ctrl+F12 可停（均已实测）/ 用户视觉确认（待）
- 反和谐：uncensor_truth.py exit 0（内存）+ _uncensor_check.py violence=2
- FA 桥：fa_watch.py（/reload 后必须验 FAVER=fa-bridge-7 + FAERR 清零）

## 恢复顺序（新会话照做，勿依赖聊天记忆）
1. `AGENTS.md` → 本文件 → `progress.md -Tail 150` → `tools\verify-longtask.ps1`
   →「下一条具体行动」。
2. `D:\tdsh\lumine2\.longtask\current.md` 是并行线（Lumine2），游戏窗口冲突由本文件协调。
- 历史全文：`.longtask/archive/`；第二大脑交接 `02-Projects/wow-*.md`（独立 git）。

## 硬约束/铁律（违者返工）
- 不写 C 盘；不做计划任务/启动项/服务/WMI；删除/覆盖前备份到 `tools/_bak/`。
- 改插件两步走：repo(game_addons) → 部署 Interface\AddOns → 升版本串 → /reload。
- 客户端更新 = 全部硬编码偏移失效：pin 三 RVA + pbread 锚槽 + `.data` 偏移都要重标。
- 长命令 Start-Process 分离 + 重定向；前台只跑 ≤10s 短命令轮询产物。
- 战斗中 PBGCD 派生信号不可靠 → CD 以本地回执/拒绝文本/毫秒节拍为真值。
- FABridge 铁律：纯读+导出，绝不施法/改宏/写 SavedVariables，不碰 Private.regions。
- keybd_event 需前台（窗口不能最小化）；Git Bash 发键必须 MSYS_NO_PATHCONV=1。
- **输入判据铁律（今日新增）**：PBPOS 位移判输入必防顶墙混淆，用 turn_w（转身+W）
  免疫墙探针；本客户端 autorepeat 语义，短 hold≈0.1 单位；判位移看 jsonl 的
  action_input_grace_ms + PBPOS 组合，别单看一次读数。
- 每步 commit（含失败记录）；不信交接文字，用 verify 实测复核。
