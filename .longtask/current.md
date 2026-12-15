# 当前长程任务：71346 产线自动循环（CD 真值 → 施法决策 → 零空按）

> 快照式 current.md（v5.2，2026-12-16 00:5x：**反和谐 71427 全链销账**
> ——双断链修复 + 自接力 27472 实证 + 当前局用户「好用的」视觉确认。
> 反和谐专项完结；下一个大项=pbread 锚槽 71427 重标（补 buff 产线启用前必做）。
> 单活节=本文件；历史见 `.longtask/archive/` 与 progress.md。

## 最终目标
WoW 客户端自动循环产线稳定：CD 真值 → PBRotate 决策 → dot_autopress
施法 → keeper 补 buff，用户零空按；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-16 00:5x：pid=17200 在世界=71427；反和谐 71427 全链已销账）
- **★71427 pin 双断链（12-16 00:1x 定案，progress.md 详录）**：22:22:54 用户重开局
  launch 全绿，但 ~2h 后「又失效」。根因两条：①violence 页进世界被客户端翻只读 →
  pin 补写恒 998（armed 一次后 vio 恒 1）；②22:37:54 自接力的新代 OpenProcess err=5
  （71427 新现象，71346 时代 err=183 噪音=成功）→ 链断 15min 裸奔 → 血液回绿。
  修复：pin.cs WriteViolence2（写失败→VPEx RW 重写→还原）+ Respawn DuplicateHandle
  可继承传 --handle（误诊翻案：同值成功=bInheritHandles=TRUE 真继承）+ 子代校验失败
  落回 OpenProcess + watcher spawn 同款 + 新工具 `tools/_attach_pin.py`。
  pin.exe 00:26:10 重编译；`_attach_pin.py 17200` 救活当前局（pin 9268 HANDLE READY
  inherited，violence armed plain write 直接成功）→ truth/check 双层绿；pytest 230 绿；
  备份 `.longtask/backups/20261216-pinfix/`。
  **★销账（00:5x）**：自接力新代 27472 `HANDLE READY source=inherited` 存活零
  err=5（断链修复实锤）+ 当前局 truth ok=True + **用户「现在是好用的」视觉确认**。
  反和谐专项 12-07 起四轮闭环，至此完结。新铁律：71427+ 时代 pin 对 Wow 的
  OpenProcess 必败（err=5），任何新拉起的 pin 必须走 `--handle` 继承链
  （python/启动器开句柄→可继承 dup→close_fds=False）。
- 前情：71427 三 RVA 重标定（12-15 22:1x 完成）：**svc=0x85E1510 /
  uncensor=0x85E15C8 / violence=0x855DF64**，服务对象布局与 71346 一致。
  版本闸 1.60.1.71427。备份 `.longtask/backups/20261215-71427/`。
- ⚠ **pbread 锚槽/build_anchors.json 仍是 71346 的**：补 buff 产线（keeper 等）
  下次启用前必须按 derive_anchors 流程重标（先例 39836cf），否则静默盲读。
- **FABridge fa-bridge-5 已部署生效**（06:1x，实测 FAVER=fa-bridge-5）：
  ①**TT 语义源码定案修正**——secretAura st.show 是纯 Lua 布尔=「显示激活/
  unit 在」，与 DoT 在位无关也不会变机密（SecretAuraTrigger.lua 146-187）；
  TT/00 不是在位信号。②**FASPCD 分家**——spell CD 触发器命中 DoT 家族 1-3
  （噬灵瘟疫 19279 实证 show=b1/isReady=b1 与 DoT 在位无关）不再冒充主段，
  单独导出 `FASPCD=fam=秒!rS`；修后脱战 FA=000000、spcd=2=00!rS、map=5。
  ③**真值探针**——FAMAP（60 aura 触发器普查）/FATRG（state 全字段+
  durationObject do=rem/end/tot，脱战明文 0/0/0）/FAPROBE（region/
  listSignature，DoT sa 脱战 rtnil 不可达）/FALIST（SetAuraSpellList hook
  零推送）/FAERR（=ok）。明文线索①list 计时定论：包内无 secretSpellList
  引用+源码仅 CDMGroupAuras 无计时推送 → 死路；②CDM durationObject=
  FAMBCD 战斗明文性首选候选。详见 game_addons/FABridge/README.md。
- **一键入口（桌面）**：`C:\Users\Administrator\Desktop\魔兽世界（反和谐）.lnk`
  → `tools\start_wow_uncensored.cmd`（launch 出生双写环，精简形态无 watcher；
  pin --gens 96 自接力≈24h）。前置=先完全退出已有 Wow（fail-closed）。
  判据：uncensor_truth/_uncensor_check 双层（overrideArchive=0 且 violence=2）。
- 反和谐历史定案（progress.md 详录）：「反复失效」三层——①写集只盖一半
  （violenceLevel 12-07 起从未写过，12-14 补写修）；②launch 假警报（birth 台账修）；
  ③写环全灭裸奔（watcher 补链修）。写 2 逐效果生效无需重登。
  ⚠**12-14「Respawn 不传 --handle」的决定已被 12-16 推翻**（见上，err=5 实锤），
  现行=--handle 继承链，勿按旧注回改。
- 历史关键结论（仍有效）：CD 真值=ActionButton7Cooldown 帧直读+施法回执账
  （`infer_cd_left`）；DoT 真值=PBRDotSecs 回执账（勿用目标光环通道）；
  键 5=灭翻页宏；pin 写集不可收窄；出生期挂 pin 必崩；build_anchors 缺条目=
  `_drive_login` 静默盲驱（71346 条目已补）；cd_channel 负缓存只对 5 个脱战键
  （TTL 脱战 60s/战斗 10s，战斗边沿清）。
- 12-13 三修（`_drive_login` 误判/cd_channel 负缓存/反和谐 TRUTH 口径）已收口，
  细节见 progress.md 12-13 节。
- **终端弹窗已修（12-15 04:16 实证）**：真凶=`J:\okx\.longtask\patrol_keeper_20261215.py`
  （无控制台宿主派生 python 子进程未带 CREATE_NO_WINDOW，每 300s 弹可见黑窗）；已加
  CNW 并以 pythonw 重启（pid 25740），04:16:15 轮次 0 可见窗，备份 .bak-20261215-041111；
  取证工具 .longtask\tmp\_popup_hook.py / _pyvis_monitor.py。

## 当前阻塞点（需用户在场/实弹）
0. **战斗实弹**：用户打一场——验收 `PBMBCD=000 时先按 8、星辰/鞭子不插队`、
   `[不切]` 不持续出现；同时看 fa_watch 的 FAMBCD/FADOTSECS 战斗中表现
   （心爆 CD 明文性定案）。
- 验收工具：`python -X utf8 tools/combat_acceptance.py [--since HH:MM[:SS]]`
  （C1=按8后3s/40行内无9/0/[插队；C2=[不切]滤自匹配再聚簇>60s/≥5条；
  C3=段窗口jsonl<800ms连击；exit 0/1/2=PASS/FAIL/数据不足）
1. ~~反和谐~~ **已销账（12-16 00:5x）**：双断链修复+自接力实证+用户视觉确认，
   truth/check 双绿。桌面入口日常双击即用；若未来再失效先看 `_pin_cs.log`
   尾部（err=5/998 即客户端又更新或保护加码，按本轮流程重标）。
2. 打完跑 `latency_audit.py` 分段（latency_probe 需在新游戏上重开）。
3. UIERR 归因噪声提案（计数消耗制+GetTime 归属门+环境msg黑名单）待实弹后实施；
   keeper 心火豁免前台复现仍欠；AHDriver v0.4.0 实测仍欠。
4. SIO 线已终结（用户裁定不买卡密）；`sio_mitm_v3.py` 等并行会话现场不动。

## 下一条具体行动
1. ★Route A 纯后台立项（长期目标 goal-6ae21a36）：**mmtile 寻路网格已确认在盘**
   D:\sio_analysis\runtime\maps\forever 3064 瓦片 1.5GB（SIO 做好直接复用）。
   第一步=pbread 锚槽重标（71427，derive_anchors 流程先例 39836cf）——既是
   补 buff 产线启用前提，也是纯后台寻路的位置真值输入；后续 M2=CTM RVA
   逆向、M3=Detour 集成（源码在库 TrinityCore-3.3.5\dep\recastnavigation，
   蓝图=docs\sio_combat\SIO战斗模块架构与原理报告-20261213.md）。
   ⚠ 未重标前勿开 keeper——build_anchors.json 还是 71346 的，静默盲读。
2. 用户打一场 → `combat_acceptance.py` + `fa_watch.py -w 60` 战斗实测。
   fa-bridge-5 待验点：①FATRG `do=`（durationObject）战斗中是否明文返回
   DoT/CD 剩余（FAMBCD 明文性首选）；②sa 触发器战斗中 state 是否出现
   计时字段/FAPROBE 的 sa region 是否加载（l=listSignature 复测）；
   ③FASPCD `!rS` 是否背离（isReady vs isReady_secret）；④FADOTSECS
   主段（secretAura）战斗中 TT/00 表现——按新语义只读「显示激活」，
   **不作在位信号**。
   ⚠ Git Bash 里发键必须 `MSYS_NO_PATHCONV=1`，否则 `/reload` 被 MSYS
   改写成 `D:/Git/reload`（03:50/06:0x 两轮实锤，非游戏问题）。
3. 收工：`verify-longtask` exit 0 + commit。

## 验收方法
- 例行：`prod_status.py` PASS / `verify-longtask.ps1` exit 0（**必须 pwsh 跑**，
  PS 5.1 把无 BOM UTF-8 当 ANSI 读，中文判据假红）/ `pytest tests -q`（当前 230）全绿 + preflight 绿
- 数据通路：`cd_mem.json` 龄 <2s（>15s=慢读回退）；`[SLOW-decomp]` 不应常规出现。
- 插件生效：`PBRVER`（PBRotate）与 `PBVER`（PixelBridge）分别读，勿混
- 反和谐：`uncensor_truth.py` exit 0（内存）+ `_uncensor_check.py` violence=2
  + 用户视觉确认（画面）
- FA 桥：`python -X utf8 tools/fa_watch.py`（FAVER=fa-bridge-5；/reload 后必须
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
