# 当前长程任务：71346 产线自动循环（CD 真值 → 施法决策 → 零空按）

> 快照式 current.md（v4.4，2026-12-13 17:4x：第五轮启动就绪 pid=45816；6 组件+latency_probe 38724 ALIVE，等用户战斗/视觉验收）。
> 单活节=本文件；历史见 `.longtask/archive/` 与 progress.md。
> 专项：反和谐证据见 progress.md「2026-12-13 06:5x」+ 本文件「12-13 09:1x」。

## 最终目标
WoW 客户端自动循环产线稳定：CD 真值 → PBRotate 决策 → dot_autopress
施法 → keeper 补 buff，用户零空按；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-13 17:4x：游戏 pid=45816 在世界，6 常驻组件+latency_probe 38724 ALIVE，prod_status PASS；pin=36124；pytest 230 绿为最近代码验收）
- **12-13 停摆恢复（第四轮，同款模式）**：角色停在**角色选择界面** →
  全局表空 → buffprobe_state/cd_mem/bp_tape 全不新鲜、dot_autopress 每拍 `[SLOW]`；
  进程全 ALIVE 所以光看 prod_status 进程列会误判。截图才是判据。
  处置=WM_CLOSE → launch_uncensor_suspended（pid=50880，pin=42648 继承句柄，
  truth verify byte=0 slots=0 全绿）→ _drive_login **9s 进世界** → deploy_prod 6 组件
  → prod_status PASS。坑：该 launcher 不能管道 tail（pin 继承 stdout 致 tail 永不 EOF），
  用 nohup>log 或看 `_pin_cs.log`。**任何登出/重登前必须重跑
  launch_uncensor_suspended.py**，否则静默变和谐。
  （12:06 那轮零输入 1h+ 仍 PBVER 可读 → 「30 分钟 AFK 掉线」假说不成立，勿写 keepalive。）
- **12-13 修①：`_drive_login` 致命误判（今晨实测根因）**
  07:28 首次拉起后 `_drive_login` 连报 `L=无` 37s 并把客户端驱到正常退出
  （General.log 07:29:51 `GameUI::Shutdown isClosingClient=true`，非崩溃）。
  根因：`tools/build_anchors.json` **没有 1.60.1.71346 条目** → `flash_tap.find_L()`
  assert/空表 → 恒 None → 进世界后仍盲驱 Enter/Esc。已补 71346 条目
  （只烤 `L_slots_main_vm=["0x7eef978"]`，与 pbread 三重验证同源；其余 RVA 全 null，
  明示「arm/call/run 禁用」，防止误用未派生锚点）。修后进世界检测 **8-9s** 成功。
- **12-13 修②：cd_channel 缺失键负缓存（SLOW 20s 根因）**：脱战 5 键（PBRGCDLEFT/
  PBMBFAIL/PBUIERR/PBRMBCAST/PBRMBCD_LEARN）每次单读 2.1-2.4s，合计 ~11s/拍 →
  cd_mem 超新鲜门 → 全链回退慢路径。加 `_rs/_rn` 负缓存，定案 **60s TTL** + 两处
  `_MISS_CACHE.clear()`（战斗边沿、GlobalReader 重建）；修后 cd_mem 龄 ≤0.73s。
  测试 `tests/test_cd_channel_miss_cache.py` 5 例。
- **12-13 修③：反和谐监控口径（永久红根因）**
  `prod_status` 旧口径查 `uncensor_watch.py` 进程 + `uncensor_state.json`；但本机对
  .NET pin 的 OpenProcess 被拦（err=5），watcher 无 `--handle` 模式已不可用，现行链
  是 `launch_uncensor_suspended.py` 句柄继承 → 永不产出 → 「反和谐明明在」也永远红。
  新增 `tools/uncensor_truth.py`（现场只读内存：byte=0 + svc 0x08/0x50='0' + 三元组 0
  = 绿）；prod_status 进程列改 TRUTH/HARMED/N/A，无游戏不算红。
  实测 pid=37192 byte=0/slots=0/triple_zero=True；红态判据用合成数据自测通过。
- **负缓存口径（决定下个会话别改坏）**：只对 5 个「脱战恒 None」键启用
  （`_NEG_KEYS`）；PBCT/PBRDotSecs/PBCDPROBE 等战斗中才有值的键**直读**，
  一次瞬时失败也不会被锁。TTL 按战斗态分档：脱战 60s、战斗 10s，
  另在战斗边沿与 `GlobalReader` 重建时 `_MISS_CACHE.clear()`。
  缺键单读恒定 2.1-2.4s（不是只慢首次），故 TTL 必须远大于单拍耗时。
- **写环空窗（重要）**：进世界走 /reload 未重跑 LoadGameCVars，内存 0 但随时可被重设；
  **任何登出/重登前先跑 `launch_uncensor_suspended.py`**，别直接在游戏里 /logout。
- **在跑的产线（17:40 实测，非抄旧 pid）**：buffprobe 29580 / bp_tape 48620 /
  cd_channel 44108 / auto_rotator 43644 / keeper 11416 / dot_autopress 9128（单实例，
  产物=dot_autopress.hb，阈值 46s 对齐其 45s 自杀线，慢拍 8-10s 不假红）；
  **latency_probe 38724（-w 21600 --pid 45816，17:40 重开，样本流式落盘，23:40 自退）**；
  selfcheck=48.6 读/s（门槛 ≥40）。旧样本已备份 `tools/_bak/latency_samples.jsonl.bak-20261213-174057`。
  插件实测 `PBVER=ceil-cd-2` / `PBRVER=v10.9-succt2` / `PBRWhy=脱战` / `PBMBCD=000`。
- 历史关键结论（仍有效）：CD 真值=ActionButton7Cooldown 帧直读 + 施法回执账
  （`infer_cd_left`）；DoT 真值=`PBRDotSecs` 回执账（勿用目标光环通道）；
  键 5 = 灭翻页宏，痛已移出手动循环；pin 写集不可收窄；出生期挂 pin 必崩。

## 当前阻塞点（都需用户在场/实弹，不能靠代码替代）
0. **战斗实弹**：角色已在世界（脱战，pid=45816）。需要用户拉怪打一场——验收
   「PBMBCD=000 时先按 8、星辰/鞭子不插队」「`[不切]` 不持续出现」
0a. **验收工具（12-13 新增）**：`python -X utf8 tools/combat_acceptance.py [--since HH:MM[:SS]|--tail N] [--all-segments]`
   打完一场跑一次出三判据：C1=同段决策`→ 按 8`后 3s/40 行内按 9/0/[（插队）；C2=[不切] 先滤自匹配
   （点名 15286+拥缺 / 2944+瘟缺=正常补挂，同生产端 no_switch_hint 豁免）再聚簇 >60s/≥5 条；
   C3=段窗口 jsonl <800ms 连击。默认只对末段；exit 0/1/2=全 PASS/FAIL/数据不足。
   勘误：旧报「段5 真实 24 条簇 164s」实为自匹配假阳性（17 自匹配+8 真不切，真簇最长 3 条/22s PASS）。
1. **反和谐视觉终验**：pid=45816 内存真值全绿（uncensor_truth exit 0，pin=36124 写环在跑），画面是否恢复
   需用户肉眼确认（助手截图可拍到画面，模型/亡灵/坟包判定仍需用户一句确认）。
2. latency 新窗口已重开（pid 38724，-w 21600 --pid 45816，样本已流式落盘）；
   打完用 `latency_audit.py` 跑分段，勿混入 12-09 03:5x 旧样本。
3. 遗留观察：UIERR 归因噪声**已取证定案**（三类噪声：延迟落地错归/单事件重复归属/手动错误污染；
   提案=计数消耗制+t=GetTime() 归属门+环境 msg 黑名单，见 progress.md 17:1x 节）——
   **待实弹验收后实施**，勿与验收混代；keeper 心火豁免前台复现仍欠；AHDriver v0.4.0 实测仍欠
   （repo 与 Interface md5 已核 SAME）。
4. SIO 线已终结（用户裁定不买卡密）；`sio_mitm_v3.py` 等并行会话现场不动。

## 下一条具体行动
0. 用户打一场后：`python -X utf8 tools/combat_acceptance.py`（三判据自动出结论，exit 0=PASS）；
   再跑 `python -X utf8 tools/latency_audit.py` 补节拍/盲按量化。
1. 反和谐：用户确认画面后**无需** `--confirm`（watcher 已退役）；
   判据=`python -X utf8 tools/uncensor_truth.py` exit 0 + prod_status uncensor=TRUTH。
2. 若再启游戏：一律 `python -X utf8 tools/launch_uncensor_suspended.py`
   → `python -X utf8 tools/_drive_login.py <pid>`（现可 8-9s 进世界）
   → `python -X utf8 tools/deploy_prod.py cd_channel auto_rotator bp_tape buffprobe keeper dot_autopress`。
3. 收工：`prod_status` PASS + `verify-longtask` exit 0 + commit。

## 验收方法
- 例行：`prod_status.py` PASS / `verify-longtask.ps1` exit 0（**必须 pwsh 跑**，
  PS 5.1 把无 BOM UTF-8 当 ANSI 读，中文判据假红）/ `pytest tests -q`（当前 230）全绿 + preflight 绿
- 数据通路：`cd_mem.json` 龄 <2s（>15s=慢读回退）；`[SLOW-decomp]` 不应常规出现。
  dot_autopress 两个 cd_mem 新鲜门口径不同是有意的：主循环 8s（决策时效门，慢了立刻暴露）、
  read_cd_globals 回退路径 15s（cd_channel 一拍 8s 锯齿时代的补偿）——勿「统一」。
- 插件生效：`PBRVER`（PBRotate）与 `PBVER`（PixelBridge）分别读，勿混
- 反和谐：`uncensor_truth.py` exit 0（内存）+ 用户视觉确认（画面）
- 终验：用户体感「不再慢/不再空按」

## 恢复顺序（新会话照做，勿依赖聊天记忆）
1. `AGENTS.md` → 本文件 → `progress.md -Tail 150` → `tools\verify-longtask.ps1`
   →「下一条具体行动」。
2. 游戏没在跑就看「当前阻塞点」是否需要用户；不要用 watcher 路线拉 pin。
- 历史全文：`.longtask/archive/`；第二大脑交接 `02-Projects/wow-*.md`（独立 git）。

## 2026-12-13 21:1x SIO nv.dat 指令级注入链还原（静态 capstone，纯只读）
- 对 `nv.dat`（sha256 945eb4…，32 位）做 capstone 逐指令反汇编，注入链首次落到指令级：
  - **BattleRun**(0x1001bc4b→0x1001aff0)：解析 ROOT_CMD/ROOT_CURRENT_VAR/SIO_NV_LAUNCH_MODE →
    `CreateProcessW(flags=0x404 = CREATE_SUSPENDED|CREATE_UNICODE_ENV)` 挂起启动 Battle.net
  - **load-dl 阶段**(0x10016e1f)：VirtualAllocEx → WriteProcessMemory(注入 DLL 路径) →
    GetProcAddress(kernel32,LoadLibraryW) → **CreateRemoteThread**；失败回退
    **ntdll!NtCreateThreadEx(0x1FFFFF)** → WaitForSingleObject(30s) → GetExitCodeThread
  - **initialize/resume**(0x1001863c)：共享内存 `Local\SIO_NativeNotify_v1_*` 握手 → ResumeThread
  - **OriginalRun**(0x1001ae90)：同参数 CreateProcessW 但 flags=0（正常启动对照路径）
  - **Detours**：`.detourc`=74240B 单块 trampoline 复制区（3.x 静态链接，无 DetourXxx 字符串）
  - 阶段日志串：Parse launch argument/Initialize DLL path/…/Injected launch；
    `[Startup] failed stage=%s PID=%lu error=%lu cleanup=%lu`
  - 注入目标=Battle.net CEF webview（libcef.dll/Battle.net Helper.dll/__sio_*__）
- 产物：`docs/sio_combat/nv_injection_trace.json`；工具 `.longtask/tmp/sio_nv_trace_emit.py`
- 边界：nv.dat 只注入 Battle.net(CEF) 启动链；WoW 进程本体解锁由 26ed375a… native 引擎
  （Loader executed 1..4）完成，该 8.2MB PE 未在 runtime/data/files 取得，仍未还原。

## 2026-12-13 19:5x SIO 战斗模块全链还原（专项报告）
- 真实 UUID 根因仍按 `card_invalid/无效卡` 定案；无已证实的 UUID/本地验签拒绝，旧验签线维持撤销。
- 完整链已还原并写入 `docs/sio_combat/SIO战斗模块架构与原理报告-20261213.md`：Kestrel 5000 → AES WS → nv.dat CEF 桥 → run/setVal/runexe/PLAY → native common/loader → CAS Lua。
- 技能本体仍是 CAS 加密 Lua；输出循环精确映射 `cb1f2ff...209772`，但块头非 Drk+，未恢复明文。
- 验收：`sio_combat_verify.py` 109 项 PASS；产物含任务清单、battle JS、nv 桥、PE 分析、地图统计。
- 有效授权缺失时不再扩假 token/假字段/盲猜 CAS；下一步若要源码需真实授权+解密瞬间 dump。

## 硬约束/铁律（违者返工）
- 不写 C 盘；不做计划任务/启动项/服务/WMI；删除/覆盖前备份到 `tools/_bak/`。
- 改插件两步走：repo(game_addons) → 部署 Interface\AddOns → 升版本串 → 用户手敲 /reload。
- 客户端更新 = 全部硬编码偏移失效：pin 三 RVA + pbread 锚槽 + `.data` 偏移都要重标；
  `build_anchors.json` 缺 build 条目 = `_drive_login` 静默盲驱（12-13 实证）。
- 长命令 Start-Process 分离 + 重定向；前台只跑 ≤10s 短命令轮询产物。
- 战斗中 PBGCD 派生信号不可靠 → CD 以本地回执/拒绝文本/毫秒节拍为真值。
- 每步 commit（含失败记录）；不信交接文字，用 verify 实测复核。
