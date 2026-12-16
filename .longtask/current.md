# 当前长程任务：71346 产线自动循环（CD 真值 → 施法决策 → 零空按）+ Route A 大模型玩魔兽

> 快照式 current.md（v9，2026-12-16 23:3x：**M5-B2 纯后台复原完成**（rdpwrap 四栈绿+
> wowbot 重建），等用户 30 秒切换后跑模型长挂；skydive 感知半边切后叠加。
> 单活节=本文件；历史见 `.longtask/archive/` 与 progress.md。

## 最终目标
① WoW 产线稳定自动循环（CD 真值→PBRotate→dot_autopress→keeper，用户零空按）；
② Route A：大模型（Lumine2 视觉大脑）接管 Wow 角色自主玩（M1✅ M2✅ M3=视觉导航
   简化✅ M4=管线贯通✅/模型能力⏳）。

## 当前状态（2026-12-16 23:1x：pid=24168 在世界+pin 33780 反和谐 truth 绿，fa-bridge-7 已 /reload）
- **★战斗线解锁（23:0x）**：fa-bridge-7 /reload 成功（会话 1 内注入，用户无感）——
  FAVER=fa-bridge-7 ✓ FAERR=ok ✓（392 secret 雷清零监控端实证，handler 存活）。
  战斗实弹只剩用户打一场 + fa_watch 差分对照。
- **★M4 管线级验收项全过**（hangrun_m4d.jsonl，10:27-10）：步数 12 记录/10 executed；
  Ctrl+F12 干净停机实证；fallback 6/12（全=网关 400 瞬时抖动，adapter 兜底 noop）；
  PBPOS 净位移 ~2.3 单位 + 桥接保持实证（action_input_grace_ms=12015×4）。
- **三根因闭环**：①scancode-only 不可见→windows_input.py 补丁发 wVk；
  ②venv 来源注入被路径级拦截→PYTHONPATH 桥跑 run.py（火绒嫌疑，根因实锤 Low IL）；
  ③run.py grace=0.1s 掐死桥接→补丁 12s + handoff_release_keys=[]。
- **发射模板（M4 所有发射照抄）**：
  `$env:PYTHONPATH='D:\tdsh\lumine2\client;D:\tdsh\lumine2\client\.venv314\Lib\site-packages'`
  + MODEL_API_URL=http://127.0.0.1:8765 + LUMINE_BG_INPUT=0 →
  `I:\Python314\python.exe run.py --game wow_test_cn ...`（Start-Process 分离+日志重定向）。
- 模型层现状：qwen3.8-27b 零动作=场景函数（卡墙 42% 合理放弃），动作组合丰富；
  真短板=速度 1.2-3.2s/步 + 脱困策略弱（提示词已对症）。
  真练级需 Lumine2 官方 server（SM89+/16GB）。
- **M5-B2 双会话：功能达成后按用户裁决收档（22:5x）**——wowbot 会话 logoff+删号、
  rdpwrap 全回滚（ServiceDll 原值、3389 关）、~338MB 释放；纯后台功能验证完成
  （位移+交替脱困+全链自愈）台账在案，重装可按 progress 21:3x-22:0x 复原。
  **M4 前台制（时段制）为现役方案。**
- **skydive 调研定案（23:0x 回收落盘，`.longtask\skydive_recon_20261216.md`）**：
  无现成 OpenSkydive 能后台驱动 WoW（自绘无 a11y 树+WM_* 不更新 async key state）；
  借 Mars 版感知/校验架构——**本地帧哈希/OCR 校验器=省每步模型往返，
  压 1.2-3.2s/步延迟的最大杠杆**；输入侧盯正主 openskydive/skydive（SendInput 路线未实现）。
  存档 4 份 `_research\skydive_*.md`（已入库 b629b4f/1447682/1d19d29，verify 9/9 绿）。
- 前情：反和谐 71427 全链销账（12-16 00:5x）；fa_watch 对 24168 实测全通道正常
  （err=ok/beat 跳动/pid 自动发现免疫变更）。

## 当前阻塞点（23:3x 刷新：B2 已复原）
1. **M5-B2 用户 30 秒切换**（唯一主阻塞，用户触发）：Win+L → 其他用户 → wowbot
   （凭据 .longtask\tmp\wowbot_credential.txt）→ 说「已切换」→ 我跑
   `tools\m5_post_switch.py` 一键（三腿验证+PBPOS 不可读自动驱回+发射 BG_CAPTURE bot+报告）。
   复原细节：progress 23:2x（rdpwrap.dll 原件幸存零下载、PendingRename 坑已排、
   FreeRDP 不复原）。
2. 用户可选（不阻塞）：RTX 40 系 16GB+（Lumine2 server 本机原生部署，
   需求清单见 vault 交接）。
3. 挂起待窗口：战斗实弹差分 / UIERR 归因 / keeper 心火豁免 / AHDriver v0.4.0 /
   本地帧哈希校验器（skydive 感知半边叠加进 B2，压延迟杠杆）。

## 已结案（勿再投入）：网关 400（瞬时抖动，监控）；venv 拦截根因（Low IL 实锤）；
   M5-B2 双会话/FreeRDP（用户裁决收档，功能已验证）；OpenSkydive 框架选型
   （借架构定案，不再调研）；黑帧守卫+帧过期签名+VDD 兜底就绪。

## 下一条具体行动
1. **M5-B2 纯后台跑模型（已复原，23:29 全绿）**：等用户 Win+L 切 wowbot →
   「已切换」→ `m5_post_switch.py` 一键到判定 → 长挂 `m5_launch_bot.cmd 0`
   （停=Ctrl+F12 或杀客户端 pid）。skydive 感知半边（帧哈希校验器）切后叠加。
2. **战斗实弹差分**：fa_watch 挂着，用户打完整一场对照 21:1x 基线读三待验点
   （FATRG do= 明文性 / FASPCD !rS / FADOTSECS 语义）。
3. 模型能力升级线：Lumine2 官方 server（RTX 40 系 16GB+ 原生 Win 可跑，
   精确需求清单见 vault 交接）；输入侧顺带盯正主 openskydive/skydive
   Windows 适配器进展（SendInput 路线）。
4. 收工例行：verify-longtask exit 0 + commit。

## 验收方法
- 例行：prod_status.py PASS / verify-longtask.ps1 exit 0（必须 pwsh）/ pytest tests -q 全绿
- Route A M4：hangrun_m4*.jsonl 步数>0 executed / tuan_adapter_log fallback 比例 /
  PBPOS 位移 / Ctrl+F12 可停（均已实测）/ 用户视觉确认（待）
- 反和谐：uncensor_truth.py exit 0（内存）+ _uncensor_check.py violence=2
- FA 桥：/reload 已完成（FAVER=fa-bridge-7 + FAERR=ok 已实测 23:0x）；
  战斗差分验收=fa_watch 抓整场 + 三待验点对照 21:1x 基线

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
