# 当前长程任务：71346 产线自动循环（CD 真值 → 施法决策 → 零空按）

> 快照式 current.md（v4.5，2026-12-14 03:4x：FA 桥 fa-bridge-3 定案；
> 游戏 pid=42192 在世界，产线 6 组件 DEAD 待 deploy_prod 重开）。
> 单活节=本文件；历史见 `.longtask/archive/` 与 progress.md。

## 最终目标
WoW 客户端自动循环产线稳定：CD 真值 → PBRotate 决策 → dot_autopress
施法 → keeper 补 buff，用户零空按；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-14 03:4x：Wow pid=42192 在世界，PBVER 可读；prod_status 6 红=组件全死，须重开）
- **FABridge fa-bridge-3 已定案部署**（2026-12-14 03:3x，commit 1cf71ea）：
  secretAura 根因=暗牧包痛/瘟疫/拥抱走 native 绘制，state 无 spellId/
  expirationTime，showAlways 下 state.show 恒真（Lua 层拿不到 DoT 计时明文，
  私服反外挂设计）；已改 `WeakAuras.GetData` 配置硬映射（map=5：P1 L1 D2 M1）。
  段语义：00=不在位/就绪，01-99=剩余秒，TT=在位无计时，SS=机密。
  脱战实测 FA=TTTTTT 恒真属预期；心爆=spell CD trigger 是 Lua 唯一计时通道，
  **战斗中明文性待实弹**。判读见 tools/fa_watch.py 头注。
- **游戏 03:21 新启**（旧 45816 已死）：用户手动进世界+导入暗影包（47 aura）。
  反和谐内存真值绿（byte=0 slots=0）但 **pin 写环无（prod_status 已提醒）**；
  重登前必须 `launch_uncensor_suspended.py`，别直接 /logout。
- **产线 6 组件全 DEAD**（昨日 17:4x 那批）：新游戏上未重开。
- 历史关键结论（仍有效）：CD 真值=ActionButton7Cooldown 帧直读+施法回执账
  （`infer_cd_left`）；DoT 真值=PBRDotSecs 回执账（勿用目标光环通道）；
  键 5=灭翻页宏；pin 写集不可收窄；出生期挂 pin 必崩；build_anchors 缺条目=
  `_drive_login` 静默盲驱（71346 条目已补）；cd_channel 负缓存只对 5 个脱战键
  （TTL 脱战 60s/战斗 10s，战斗边沿清）。
- 12-13 三修（`_drive_login` 误判/cd_channel 负缓存/反和谐 TRUTH 口径）已收口，
  细节见 progress.md 12-13 节。

## 当前阻塞点（需用户在场/实弹）
0. **战斗实弹**：用户打一场——验收 `PBMBCD=000 时先按 8、星辰/鞭子不插队`、
   `[不切]` 不持续出现；同时看 fa_watch 的 FAMBCD/FADOTSECS 战斗中表现
   （心爆 CD 明文性定案）。
- 验收工具：`python -X utf8 tools/combat_acceptance.py [--since HH:MM[:SS]]`
  （C1=按8后3s/40行内无9/0/[插队；C2=[不切]滤自匹配再聚簇>60s/≥5条；
  C3=段窗口jsonl<800ms连击；exit 0/1/2=PASS/FAIL/数据不足）
1. 反和谐视觉终验：uncensor_truth exit 0 已过，画面需用户肉眼确认。
2. 打完跑 `latency_audit.py` 分段（latency_probe 需在新游戏上重开）。
3. UIERR 归因噪声提案（计数消耗制+GetTime 归属门+环境msg黑名单）待实弹后实施；
   keeper 心火豁免前台复现仍欠；AHDriver v0.4.0 实测仍欠。
4. SIO 线已终结（用户裁定不买卡密）；`sio_mitm_v3.py` 等并行会话现场不动。

## 下一条具体行动
1. **重开产线**：`python -X utf8 tools/deploy_prod.py ...`（6 组件+latency_probe
   带 --pid 42192；deploy 有 PowerShell 自杀 bug，用 taskkill//PID+Start-Process）。
2. 用户打一场 → `combat_acceptance.py` + `fa_watch.py -w 60` 战斗实测
   （FAMBCD 明文性定案）。
3. 反和谐：`uncensor_truth.py` exit 0 + prod_status uncensor=TRUTH。
4. 收工：`prod_status` PASS + `verify-longtask` exit 0 + commit。

## 验收方法
- 例行：`prod_status.py` PASS / `verify-longtask.ps1` exit 0（**必须 pwsh 跑**，
  PS 5.1 把无 BOM UTF-8 当 ANSI 读，中文判据假红）/ `pytest tests -q`（当前 230）全绿 + preflight 绿
- 数据通路：`cd_mem.json` 龄 <2s（>15s=慢读回退）；`[SLOW-decomp]` 不应常规出现。
- 插件生效：`PBRVER`（PBRotate）与 `PBVER`（PixelBridge）分别读，勿混
- 反和谐：`uncensor_truth.py` exit 0（内存）+ 用户视觉确认（画面）
- FA 桥：`python -X utf8 tools/fa_watch.py`（FAVER=fa-bridge-3；/reload 后必须
  验版本串，send_key chat 可能静默失败需重发）
- 终验：用户体感「不再慢/不再空按」

## 恢复顺序（新会话照做，勿依赖聊天记忆）
1. `AGENTS.md` → 本文件 → `progress.md -Tail 150` → `tools\verify-longtask.ps1`
   →「下一条具体行动」。
2. 游戏没在跑就看「当前阻塞点」是否需要用户；不要用 watcher 路线拉 pin。
- 历史全文：`.longtask/archive/`；第二大脑交接 `02-Projects/wow-*.md`（独立 git）。

## 硬约束/铁律（违者返工）
- 不写 C 盘；不做计划任务/启动项/服务/WMI；删除/覆盖前备份到 `tools/_bak/`。
- 改插件两步走：repo(game_addons) → 部署 Interface\AddOns → 升版本串 → /reload。
- 客户端更新 = 全部硬编码偏移失效：pin 三 RVA + pbread 锚槽 + `.data` 偏移都要重标。
- 长命令 Start-Process 分离 + 重定向；前台只跑 ≤10s 短命令轮询产物。
- 战斗中 PBGCD 派生信号不可靠 → CD 以本地回执/拒绝文本/毫秒节拍为真值。
- FABridge 铁律：纯读+导出，绝不施法/改宏/写 SavedVariables，不碰 Private.regions。
- 每步 commit（含失败记录）；不信交接文字，用 verify 实测复核。
