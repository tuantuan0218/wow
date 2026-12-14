# 当前长程任务：71346 产线自动循环（CD 真值 → 施法决策 → 零空按）

> 快照式 current.md（v4.9，2026-12-14 19:0x：**反和谐视觉确认通过**（18:4x 用户
> 肉眼，pid 34724），双层判据收口 + 桌面一键入口落地；产线 7 组件绿。
> 单活节=本文件；历史见 `.longtask/archive/` 与 progress.md。

## 最终目标
WoW 客户端自动循环产线稳定：CD 真值 → PBRotate 决策 → dot_autopress
施法 → keeper 补 buff，用户零空按；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-14 03:5x：Wow pid=42192 在世界，产线 7 组件全绿 PASS）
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
- **游戏 pid=34724 在世界**（18:35 经反和谐入口启动，出生挂环，2s 进世界）：
  **18:4x 用户肉眼确认反和谐成功**，`--confirm` 已盖章；双层判据已收口
  （uncensor_truth/_uncensor_check 均要求 overrideArchive=0 且 violence=2）。
- **一键入口（桌面）**：`C:\Users\Administrator\Desktop\魔兽世界（反和谐）.lnk`
  → `tools\start_wow_uncensored.cmd`（launch 出生双写环 + 成功后自动
  `_ensure_uncensor_watch.py` 接 watcher 补链）。前置=先完全退出已有 Wow。
- 反和谐根因四连修（progress.md 详录）：①violenceLevel 层补写（12-07 起从未覆盖）；
  ②自接力句柄 bug（Respawn 不再传 --handle）；③watcher 补链闭环实证；
  ④birth 台账假警报修复。截图为证通道=ddagrab+sub2api 多模态判读。
- **反和谐根因定案（12-14，progress.md 详录）**：「反复失效」=写集只盖一半——
  pin 自 12-07 起只写 overrideArchive，violenceLevel（血液/gore 层）从未写过
  （上游 CNWoW_Patcher [forever] violence_rva=0x82CE124 + 活体签名扫描双源确认，
  修复前现值=1 绿血档）。已修：pin.cs 补写（回读≠2 补 2，进世界钳 1 后 ~190ms
  内自动翻回；写 2 逐效果生效无需重登），07:16:38 armed 1→2 实证=2。
  附带修复：①launch 直启补 birth 台账（此前每局必报假警报「覆盖=False 需重登」，
  42192 视觉通过那局也被误报）；②07:09-07:16 pin 链到限+watcher 已死=写环全灭
  15min 裸奔，watcher 已重启（覆盖=True），后续 gen 链到限时靠 watcher 补链。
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
1. 反和谐：18:4x 用户视觉确认通过，判据已收口、快捷方式已交付，销账。
2. 打完跑 `latency_audit.py` 分段（latency_probe 需在新游戏上重开）。
3. UIERR 归因噪声提案（计数消耗制+GetTime 归属门+环境msg黑名单）待实弹后实施；
   keeper 心火豁免前台复现仍欠；AHDriver v0.4.0 实测仍欠。
4. SIO 线已终结（用户裁定不买卡密）；`sio_mitm_v3.py` 等并行会话现场不动。

## 下一条具体行动
1. 反和谐已闭环（视觉确认+判据收口+桌面一键入口）。日常启动=双击桌面
   「魔兽世界（反和谐）」；若某局又和谐，先查 `uncensor_truth` 双层真值再重登。
2. 用户打一场 → `combat_acceptance.py` + `fa_watch.py -w 60` 战斗实测。
   fa-bridge-5 待验点：①FATRG `do=`（durationObject）战斗中是否明文返回
   DoT/CD 剩余（FAMBCD 明文性首选）；②sa 触发器战斗中 state 是否出现
   计时字段/FAPROBE 的 sa region 是否加载（l=listSignature 复测）；
   ③FASPCD `!rS` 是否背离（isReady vs isReady_secret）；④FADOTSECS
   主段（secretAura）战斗中 TT/00 表现——按新语义只读「显示激活」，
   **不作在位信号**。
   ⚠ Git Bash 里发键必须 `MSYS_NO_PATHCONV=1`，否则 `/reload` 被 MSYS
   改写成 `D:/Git/reload`（03:50/06:0x 两轮实锤，非游戏问题）。
2. 反和谐视觉：uncensor_truth 已 TRUTH，收工时复跑 exit 0。
3. 收工：`prod_status` PASS + `verify-longtask` exit 0 + commit。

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
