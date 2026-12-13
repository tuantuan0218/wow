# 当前长程任务：71346 产线自动循环（CD 真值 → 施法决策 → 零空按）

> 快照式 current.md（v4.1，2026-12-13 12:5x：角色选择界面再次停摆已恢复；pid=27220）。
> 单活节=本文件；历史见 `.longtask/archive/` 与 progress.md。
> 专项：反和谐证据见 progress.md「2026-12-13 06:5x」+ 本文件「12-13 09:1x」。

## 最终目标
WoW 客户端自动循环产线稳定：CD 真值 → PBRotate 决策 → dot_autopress
施法 → keeper 补 buff，用户零空按；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-13 13:1x：游戏 pid=27220 已在世界，6 组件 ALIVE，prod_status PASS，pytest 205 绿；pin 已自关）
- **12-13 10:0x 停摆恢复（读内存全空 ≠ 组件坏了）**：角色停在**角色选择界面** →
  全局表空 → buffprobe_state/cd_mem/bp_tape 全不新鲜、dot_autopress 每拍 `[SLOW]`。
  进程全 ALIVE，所以光看 prod_status 进程列会误判为「组件还活着」。截图才是判据。
  处置=WM_CLOSE → launch_uncensor_suspended → _drive_login 9s 进世界。
  pin 写环已于 **10:50:28 因 gen 用尽自关**（`window closed ... gen limit reached`），
  pin 进程不存在。**12:0x 第三轮复发：角色又无声退回角色选择界面**（11:13 buffprobe 断流即起点）。
  处置=WM_CLOSE → launch_uncensor_suspended（pid=27220，pin=52032 继承句柄 3.1M writes/s）→
  _drive_login 9s 进世界 → deploy_prod 6 组件 → prod_status PASS。
  latency_probe 新窗口（proc pid 49628，-w 7200 --pid 27220）。坑：该 launcher 不能管道 tail
  （pin 继承 stdout 致 tail 永不 EOF），用 nohup>log 或看 _pin_cs.log。
  **pin 13:06:03 单代 900s 窗口到期自关**（`window closed, total writes=349147907` /
  `respawn skipped: gen limit reached`），**当前无 pin**。内存仍 0 只因进世界走 /reload 未重跑
  LoadGameCVars；**下次登出/重登前必须重跑 launch_uncensor_suspended.py**，否则静默变和谐。
  （12:06 进世界至今 13:1x 零输入仍 PBVER 可读/角色在世界 → 「30 分钟 AFK 掉线」假说不成立；
  11:13 那次更像服务端踢线/断线。不要据此写 keepalive。）
- **12-13 修④：prod_status 增加「世界态」硬红判据**（进程 ALIVE ≠ 角色在世界）：
  `world_state()` 用 pbread 读 PBVER/PBRVER/PBBOOT——全不可读=不在世界（硬红，直接给出
  WM_CLOSE → launch → _drive_login 处置）；无游戏=不算红。表头打印「世界态 ✓/✗/-」。
  这样两次停摆那种「全绿假象」不必再靠截图发现。测试 `test_prod_status_world_state.py` 4 例。
- **附带修复**：prod_status.py uncensor 分支 `notes_unc` 在 pin 存活时未初始化 →
  UnboundLocalError 崩表（STATUS 行之前异常）。已改为每行开头置 None。
- **12-13 修①：`_drive_login` 致命误判（今晨实测根因）**
  07:28 首次拉起后 `_drive_login` 连报 `L=无` 37s 并把客户端驱到正常退出
  （General.log 07:29:51 `GameUI::Shutdown isClosingClient=true`，非崩溃）。
  根因：`tools/build_anchors.json` **没有 1.60.1.71346 条目** → `flash_tap.find_L()`
  assert/空表 → 恒 None → 进世界后仍盲驱 Enter/Esc。已补 71346 条目
  （只烤 `L_slots_main_vm=["0x7eef978"]`，与 pbread 三重验证同源；其余 RVA 全 null，
  明示「arm/call/run 禁用」，防止误用未派生锚点）。修后进世界检测 **8-9s** 成功。
- **12-13 修②：cd_channel 缺失键负缓存（SLOW 20s 根因）**
  脱战实测 5 个缺失键**每次**单读 2.1-2.4s（None→全表走查）：PBRGCDLEFT/
  PBMBFAIL/PBUIERR/PBRMBCAST/PBRMBCD_LEARN，合计 ~11s → 一拍 20s →
  `cd_mem.json` 超 dot_autopress 15s/8s 新鲜门 → 全链回退 pbread 慢路径。
  加 `_rs/_rn` 负缓存；★3s TTL 实测失败（单拍 11s > TTL，每拍全部重新走查，
  cd_mem 龄仍 10.1s）→ 定案 **60s TTL** + 两处 `_MISS_CACHE.clear()`
  （战斗边沿 False→True、`GlobalReader` 重建）。修后 18 点采样 cd_mem 龄
  全 ≤0.73s；新测试 `tests/test_cd_channel_miss_cache.py` 5 例锁住语义。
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
- **写环空窗（重要）**：pin 09:03:24 窗口到期自关，内存仍 0 只是因为进世界走
  /reload（未重跑 LoadGameCVars）。**此后任何登出/重登都会静默变回和谐**。
  prod_status 的 uncensor 行已在真值绿时附带「⚠ 写环已停」提示。
  需要重登前先跑 `launch_uncensor_suspended.py`，别直接在游戏里 /logout。
- **今晨启动链实证**：`launch_uncensor_suspended.py` 08:03 拉起 pid=37192，
  HANDLE READY→Resume +26ms，+10s writes 2.9M，truth 全 0；pin 15min 窗口
  09:03:24 自然关闭（`gen limit reached`），内存真值仍 0、`_uncensor_check` exit 0。
- **在跑的产线**：buffprobe 50560 / bp_tape 51980 / cd_channel 49816 /
  auto_rotator 10936 / keeper 19668 / dot_autopress 46116（单实例）；
  latency_probe 31128（-w 7200 --pid 37192）。插件实测
  `PBVER=ceil-cd-2` / `PBRVER=v10.9-succt2` / `PBRWhy=脱战` / `PBMBCD=000`。
- 历史关键结论（仍有效）：CD 真值=ActionButton7Cooldown 帧直读 + 施法回执账
  （`infer_cd_left`）；DoT 真值=`PBRDotSecs` 回执账（勿用目标光环通道）；
  键 5 = 灭翻页宏，痛已移出手动循环；pin 写集不可收窄；出生期挂 pin 必崩。

## 当前阻塞点（都需用户在场/实弹，不能靠代码替代）
0. **战斗实弹**：角色已在世界（脱战，pid=27220）。需要用户拉怪打一场——验收
   「PBMBCD=000 时先按 8、星辰/鞭子不插队」「`[不切]` 不持续出现」
   「<800ms 连击=0」。当前 dot_autopress 累计按 0 次（脱战，属正常）。
1. **反和谐视觉终验**：pid=27220 内存真值全绿（写环已于 13:06 自关，见上），但画面是否恢复
   需用户肉眼确认（助手截图可拍到画面，模型/亡灵/坟包判定仍需用户一句确认）。
2. latency 新窗口已开（-w 7200 --pid 27220）；打完用 `latency_audit.py` 跑分段，
   勿混入 12-09 03:5x 旧样本。
3. 遗留观察：UIERR 归因噪声；keeper 心火豁免前台复现仍欠；AHDriver v0.4.0 实测仍欠。
   （战斗中 `[?]` 退避分支 bug 已修：20s 全局退避移回战斗中账缺分支，
   ooc 只清计数不跨场携带——待战斗实弹回归验证。）
4. SIO 线已终结（用户裁定不买卡密）；`sio_mitm_v3.py` 等并行会话现场不动。

## 下一条具体行动
0. 用户打一场后：以 `tools/_prod_logs/dot_autopress.log` 新段为锚，查
   `[PRE]/[PRESS]/[拒]/[不切]` 间隔；再跑 `python -X utf8 tools/latency_audit.py`。
1. 反和谐：用户确认画面后**无需** `--confirm`（watcher 已退役）；
   判据=`python -X utf8 tools/uncensor_truth.py` exit 0 + prod_status uncensor=TRUTH。
2. 若再启游戏：一律 `python -X utf8 tools/launch_uncensor_suspended.py`
   → `python -X utf8 tools/_drive_login.py <pid>`（现可 8-9s 进世界）
   → `python -X utf8 tools/deploy_prod.py cd_channel auto_rotator bp_tape buffprobe keeper dot_autopress`。
3. 收工：`prod_status` PASS + `verify-longtask` exit 0 + commit。

## 验收方法
- 例行：`prod_status.py` PASS / `verify-longtask.ps1` exit 0（**必须 pwsh 跑**，
  PS 5.1 把无 BOM UTF-8 当 ANSI 读，中文判据假红）/ `pytest tests -q`（当前 205）全绿 + preflight 绿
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

## 硬约束/铁律（违者返工）
- 不写 C 盘；不做计划任务/启动项/服务/WMI；删除/覆盖前备份到 `tools/_bak/`。
- 改插件两步走：repo(game_addons) → 部署 Interface\AddOns → 升版本串 → 用户手敲 /reload。
- 客户端更新 = 全部硬编码偏移失效：pin 三 RVA + pbread 锚槽 + `.data` 偏移都要重标；
  `build_anchors.json` 缺 build 条目 = `_drive_login` 静默盲驱（12-13 实证）。
- 长命令 Start-Process 分离 + 重定向；前台只跑 ≤10s 短命令轮询产物。
- 战斗中 PBGCD 派生信号不可靠 → CD 以本地回执/拒绝文本/毫秒节拍为真值。
- 每步 commit（含失败记录）；不信交接文字，用 verify 实测复核。
