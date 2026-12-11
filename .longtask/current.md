# 当前长程任务：71309 产线自动循环（CD 真值 → 施法决策 → 零空按）

> 快照式 current.md（v3.3，2026-12-11 02:0x：GCD 尾巴预按已部署，单实例 pid=19548，等下一场实弹验收）。
> 单活节=本文件全部；历史见 `.longtask/archive/` 与 progress.md——旧节指令一概作废。
> 专项文档：反和谐最新证据见 progress.md「01:5x-03:5x 71346 首读竞速修复」。

## 最终目标
WoW 客户端自动循环产线稳定：CD 真值 → PBRotate 决策 → dot_autopress
施法 → keeper 补 buff，用户零空按；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-11 02:0x：GCD 尾巴预按已部署；盲按率与预按效果待下场实弹）
- **GCD 尾巴预按（用户定案：GCD 结束前就应按键，翻页延迟藏进 GCD）**：
  dot_autopress 新增 `PREQUEUE_WINDOW=0.30`；本地 GCD 闸到最后 0.30s 内
  放行一次（`prequeue_open`），资格门=无个人 CD 或个人 CD 已归零
  （`prequeue_eligible`；心爆 mb=0，星辰/灭 left=0，DoT/填充恒可）。
  预按被拒不惩罚、不翻盲按退避、不污染 CD 下界样本；重按钉回原 GCD 到期点
  （`prequeue_reject_floor` + `last_press` 压回），通道类拒绝保持原推闸。
  吞键早退在成功回执分支之后（0.5s 余量），防 pending 挂满拖慢重按。
  成功回执后新 GCD 从原到期点起算（`_gate_base`），否则下一轮预按窗整窗落进真 GCD。
  pytest 190 绿；单实例 pid=19548；prod_status PASS 全绿。
- **客户端今晨 9:00 更新 71309→71346**（Wow.exe FileVersion 实测），全部硬编码偏移失效
  → pin SKIP + L=None 全链 no_game → 一键宏 18h 按 0 次。已全部重标定修复：
- **反和谐首读竞速修复（2026-12-10 03:5x 定案）**：用户实测重登/普通冷启动仍和谐，
  根因是 71346 的 StartupService 在出生 ~759ms 就读默认值，watcher/pin 晚于窗口。
  新解法：`tools/launch_uncensor_suspended.py`——Wow 主线程 CREATE_SUSPENDED 创建，
  先拉 pin 抢到 OpenProcess，再 Resume；pin 立即基址轮询并开写，不依赖挂起态
  Toolhelp/PEB。实测 42308：resume=03:40:37.203，pin 开写=03:40:37.229（+26ms），
  truth byte=0/slots=0/triple=0，+10s 稳定，角色面板截图见
  `.longtask/tmp/char-panel2.png`（暗夜女性模型为原始形态，非和谐版本）。
  pin 现带 FileVersion=1.60.1.71346 版本闸 + 立即开写 + svc 归一化锁防 NULL 竞态；
  watcher 修 pid 复用判据（age 变小才重挂），不会再每 30s 叠链。
- **L 锚槽（commit 39836cf 已入库）**：pbread._ANCHOR_RVAS 首位加 **0x7eef978**（71346 实测：
  _find_l2_fast 全扫 + 主 VM 对拍 + .data 单槽回查三重验证；主 VM 对拍=BPState 活值，
  另一候选 0x13a89e5f638 是登录 VM 已排除）。旧 71309 锚保留（q=0 自动跳过）。
  ★工具坑两枚：①_find_l2_fast .data 段名匹配 `_s[:6]==b'.data\x00\x00'` 6v7 永假
  → data_slots 假空（已修 `_s[:8].rstrip`）；②长扫描别前台 timeout 跑（总被 abort），
  用 Start-Process 分离+日志重定向。
- **痛改手动（用户 12-10 定案）**：键 5 现为**灭的翻页宏**（按了只翻页不施法——
  今晚 5 连按无回执无拒绝实锤），痛移出自动循环：SKILL_KEY 删 589，decide() 特判
  nxt=589 → 「痛=手动，跳过不按」（不喂 fail_streak/退避，去抖安全）；
  REJECT_GCD_EVIDENCE_IDS 移除 589。pytest 176 绿（含新 test_pain_manual_skip）。
  dot_autopress 已 deploy 重启（00:47:45 新 banner）。
- **产线实证**：deploy_prod 8 组件 ALIVE + prod_status **PASS 全绿** + BPState 活值跳动。
  01:1x 复核发现 uncensor 旧 covered=true 是 gx 假绿：本局首读 23:55:41 早于挂环
  23:57:00；修后 state 如实 covered=false/screen_ok=false，等用户完整重登。
- **反应太慢修复（commit 8c137ca，repo→游戏目录 sha256 一致，待重登生效）**：
  PBRotate **v10.6-eventfreeze**——SUCCEEDED 刷 `lastSelfCastT`（1.5s GCD 冻结），
  读条/引导 START/CHANNEL_START 起 busy，STOP/CHANNEL_STOP/FAILED/INTERRUPTED 收口，
  6s 上限防漏事件冻死；ensureEventRegs 同步补挂 CHANNEL_*。dot_autopress 新增
  `[不切]` 量化仪器（本地 ready 但插件点名其它技能；去抖，不改按压行为）。
  177 tests 绿 + preflight 6 绿。部署后内存 `PBRVER=None` 证实新代码尚未加载，
  **不得提前声称修复已生效**；重登后须读到 `PBRVER=v10.6-eventfreeze`。
  **02:01:29 已实证生效**：新 pid=41728，动态 pbread 读到
  `PBRVER=v10.6-eventfreeze` + BPState=True（用户/另一对话完成重启加载）。
  buffprobe/bp_tape/cd_channel 已于 01:17:50 重启并带 pbread 主 VM 门禁。
  02:02 首段约 13s：按键链有 `[OK] 星辰账已建立`，未见 `[不切]`，但样本太短不作终验。
- **最终优先级修复（当前工作树，已 deploy dot_autopress）**：04:14 干净样本实锤
  cd_channel 全场震爆=0，但插件到 04:14:33 才首次点名，星辰/鞭子提前 14s。
  现规则 C 改为 `nxt=0 且 PBMBCD=000 → 直接按 8`，禁止星辰/鞭子插队；
  灭/星辰首按建账不受影响，PBMBCD 不可判保持旧回退。另修心爆降频同拍泄漏。
  180 tests 绿 + preflight 6 绿；单实例 pid=37396（CIM 仅此一个）。
- **CD 真值推断（当前工作树，已 deploy dot_autopress）**：CD 到期后 PixelBridge
  导出会回 998/None，旧逻辑误当「未建账」→ 星辰每周期重按插队。现用最后真实导出+
  本地时钟推算（infer_cd_left），只有真正无历史才 bootstrap；心跳快照用 effective。
  181 tests 绿 + preflight 6 绿；dot 单实例 pid=29148。
- **事故记录**：①23:13 产线 8 python 组件集体死（游戏退出同时段，pm_monitor2 核身排除
  嫌疑，死因未定——与 12-08 23:05 同型，记挂）；②SDL3 弹窗=重复启动实例失败（24244
  本体无恙，用户已告知别再点启动）；③4 条手动 pin 链并存已清，watcher 正式接管。

## 当前阻塞点（等用户下一场战斗的双确认）
0. **反和谐已确定性覆盖，等用户确认模型**：当前 pid=31060，resume 前句柄就绪、
  resume 后 26ms 开写；byte=0/pin_ok=true。若用户在任何尸体/亡灵模型处仍看到骷髅，
  才需要继续查第二层；不要再普通重登或重启验证。
1. **等最终战斗确认**：PBMBCD=000 时必须先按 8，不再星辰/鞭子插队；
   观察是否出现“震爆就绪却持续空转”（若有，插件幽灵 CD 另案）。
2. latency_probe 新窗口已拉起（pid=37672，-w 7200 显式 --pid 41728；旧 27528 已到期/杀）
   → 打完用分段日志跑 `latency_audit`（勿混入 12-09 03:5x 旧样本）；
   旧 samples 已被新 probe 'w' 截断，只引用 dot_autopress.log/latency_press.jsonl 对比。
3. 遗留观察：UIERR 归因噪声；战斗中 [?] 退避分支 bug。
4. 拍卖行 v0.4.0 分片实测仍欠（若冻结先 `tools/wow_freeze_dump.ps1` 抓 dump）。
5. **游戏关服维护（用户 05:1x 告知）**：验收战推迟。presser 29148 不用杀（无游戏自动 idle）；
   开服后 CIM 确认单实例。新登录首场必然有合法 bootstrap，验收标准是
   「同一 CD 周期内不重复首按」，勿把首场建账误判成回归。
   ★维护期 prod_status 必然 FAIL（bp_tape/cd_channel 产物不新鲜 + uncensor byte=None）=预期红，
   不算产线故障；开服重进世界后需转 PASS 全绿，才算结案。
6. **SIO(M03) 逆向转向（用户 05:5x 定案）**：卡密→授权态内存 dump 明文战斗 Lua → 反哺我方
   战斗系统。dump 工具已就绪+未授权基线 0 命中实测（tools/sio_lua_dump.py，commit 40fef20）。
   **等用户**：QQ 群 55367485 问价/购卡密 → 启动 SIO 引擎（不是 updater stub！）输卡密 →
   引擎进程上 `python -X utf8 tools/sio_lua_dump.py --pid <引擎pid> --count-only` >0 即解锁
   → 战斗中+脱战各 dump → 对碰 1135 路径映射 → 产出 sio_combat_analysis.md（重点：
   服务器 CD 偏移判据，我方星辰/灭未修好问题的现成答案）。兜底：hook luaL_loadbuffer。

## 下一条具体行动
0. 用户下一场战斗后：以 `tools/_prod_logs/dot_autopress.log`（pid=19548 段）为锚点，
   查 [PRE]/[拒] 行与 [PRESS]/[拒] 间隔（期望 ~0.3s 内到期重按，而非 +0.9s）；
   需要毫秒配对时跑 `python tools/latency_audit.py` 生成新分段（勿引用不存在的旧分段文件）；
   若预按被拒/吞键占比高 → 收窄 PREQUEUE_WINDOW；若预按成功 → 观察盲按率下降。
1. 反和谐：用户看尸体/亡灵模型确认；恢复后 `python tools/uncensor_watch.py --confirm 31060`。
   以后启动游戏一律 `python -X utf8 tools/launch_uncensor_suspended.py`。
2. 仍慢则按 `[不切]`/拒绝文本定位（勿盲调本地闸）；达标后 prod_status+verify 并 commit
3. keeper 心火豁免的前台复现仍欠：挂友善目标+删心火，frd=1 下 ≤15s 补上并贴日志行。

## 验收方法
- 例行：pytest 190 绿 / preflight 绿 / prod_status PASS / verify-longtask exit 0
- 插件生效：pbread `PBRVER == 'v10.7-why'`；`PBVER` 属 PixelBridge，不作本补丁验收；
  CD 真值以 `PBMBCD/PBSTARCD/PBSWDCD` + `infer_cd_left` + SUCCEEDED/PBMBCAST 交叉
- CD 滞后：分段 latency_audit——盲按率↓、<800ms 连击=0、无持续 `[不切]`、
  引导 FAILED/INTERRUPTED 后 nxt 不冻结满 6s
- 反和谐：`launch_uncensor_suspended` 日志含 HANDLE READY→Resume→pin 开写（≤100ms）；
  `_uncensor_check` exit 0；`--confirm` 销红；同 pid 仅一条 `--gens` 链。
  旧 LoadGameCVars 读点模型在 71346 仅作辅助，不能用于否定 759ms 首读覆盖。
- 终验：用户体感确认「不再慢/不再空按」

## 恢复顺序（新会话照做，勿依赖聊天记忆）
1. `D:\tdsh\wow\AGENTS.md` → 本文件
2. `Get-Content D:\tdsh\wow\.longtask\progress.md -Tail 150`
3. `pwsh -File D:\tdsh\wow\tools\verify-longtask.ps1`（期望 exit 0）
4. 执行「下一条具体行动」
- 历史全文：`.longtask/archive/`；第二大脑交接 `02-Projects/wow-*.md`（独立 git）

## 硬约束/铁律（违者返工）
- 不写 C 盘；不做计划任务/启动项/服务/WMI；删除/覆盖前先备份到 tools/_bak/。
- 改插件两步走：repo(game_addons) → 部署 Interface\AddOns → 升 PBVER → 用户手敲 /reload。
- 键位口径以 bindings-cache.wtf + 行为实锤为准（今晚 5=翻页宏事故即违此铁律的教训）。
- 客户端更新 = 全部硬编码偏移失效：pin 三 RVA + pbread 锚槽 + 任何 .data 偏移都要重标；
  复现链工具已入库（tools/_scan_svc_deref.py / _find_l2_fast.py）。
- 长命令一律 Start-Process 分离+重定向，前台只跑 ≤10s 短命令轮询产物。
- 战斗中 PBGCD/PBGCD 派生信号不可靠 → CD 判断以本地证据（回执账/拒绝文本/毫秒节拍）为真值。
- 每步 git commit（含失败记录）；不信交接文字，用 verify 实测复核。
