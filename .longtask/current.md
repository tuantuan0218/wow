# 当前长程任务：71309 产线自动循环（CD 真值 → 施法决策 → 零空按）

> 快照式 current.md（v2.7，2026-12-10 02:1x 更新：PBRVER 已确认加载，等完整战斗验收反应速度）。
> 单活节=本文件全部；历史见 `.longtask/archive/` 与 progress.md——旧节指令一概作废。
> 专项文档：本轮标定全程见 progress.md 末三节（23:0x/23:5x/00:4x）。

## 最终目标
WoW 客户端自动循环产线稳定：CD 真值 → PBRotate 决策 → dot_autopress
施法 → keeper 补 buff，用户零空按；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-10 02:1x：v10.6 已加载；等完整战斗验收）
- **客户端今晨 9:00 更新 71309→71346**（Wow.exe FileVersion 实测），全部硬编码偏移失效
  → pin SKIP + L=None 全链 no_game → 一键宏 18h 按 0 次。已全部重标定修复：
- **pin 反和谐（commit 595a96c）**：svc_rva=**0x8351750**（.data 指针枚举 2s 唯一命中，
  P+0x88 内联 overrideArchive，+0x120=float1.0+1+1，4 槽指 '1'，和谐态证据链完整）；
  uncensor_rva=svc+0xB8=**0x8351808**（byte 实测 01→写 0 后 ok=True）；
  sig 单点废弃（.text 0F94C3 达 301 处无法唯一定点）→ 改 svc 锚就绪判据（更健壮）。
  watcher RVA 同步。**坑**：曾误判名字改指针间接（0x656469727265766f='override'
  小端=内联字符串本身）→ SvcNameOk 走解引用版致 SKIP → 改回内联版一次过。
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
- **事故记录**：①23:13 产线 8 python 组件集体死（游戏退出同时段，pm_monitor2 核身排除
  嫌疑，死因未定——与 12-08 23:05 同型，记挂）；②SDL3 弹窗=重复启动实例失败（24244
  本体无恙，用户已告知别再点启动）；③4 条手动 pin 链并存已清，watcher 正式接管。

## 当前阻塞点（等用户下一场战斗的双确认）
0. **反和谐等新登录读点/视觉确认**：watcher 02:08:16 已 deploy 重启并收养唯一
  健康 pin（pid=38652，未新增第四条写环）；byte=0/pin_ok=true，startup_covered=null
  只是读点尚未确认，**不要求用户再重登**。待视觉恢复后 --confirm。
1. **等一场完整战斗**：一键宏只自动按 6瘟疫/7拥抱/8心爆/9星辰/0填充/[灭；痛=手动。
   v10.6 已生效；看 `[不切]` 是否减少、nxt=0 是否只在 GCD/busy 内、冷却好不切是否消失。
   02:02 短战只够证明按键链通，不足证明“已不再慢”。
2. latency_probe 新窗口已拉起（pid=37672，-w 7200 显式 --pid 41728；旧 27528 已到期/杀）
   → 打完用分段日志跑 `latency_audit`（勿混入 12-09 03:5x 旧样本）；
   旧 samples 已被新 probe 'w' 截断，只引用 dot_autopress.log/latency_press.jsonl 对比。
3. 遗留观察：UIERR 归因噪声；战斗中 [?] 退避分支 bug。
4. 拍卖行 v0.4.0 分片实测仍欠（若冻结先 `tools/wow_freeze_dump.ps1` 抓 dump）。

## 下一条具体行动
0. 反和谐视觉确认（无需再重登）：恢复了 → `python tools/uncensor_watch.py --confirm 41728`；
   仍和谐则先问清失效对象（模型/名字/聊天/问号图标），不盲改 RVA/全量写集。
1. 用户打一场完整战斗（痛手动、保持 Wow 前台）→ 分段 `latency_audit` + 数 `[不切]` 行
2. 仍慢则按 `[不切]`/拒绝文本定位（勿盲调本地闸）；达标后 prod_status+verify 并 commit
3. 反和谐视觉恢复后 --confirm；若仍异常先问清失效对象，不再要求额外重登

## 验收方法
- 例行：pytest 177 绿 / preflight 绿 / prod_status PASS / verify-longtask exit 0
- 插件生效：pbread `PBRVER == 'v10.6-eventfreeze'`；`PBVER` 属 PixelBridge，不作本补丁验收
- CD 滞后：分段 latency_audit——盲按率↓、<800ms 连击=0、无持续 `[不切]`、
  引导 FAILED/INTERRUPTED 后 nxt 不冻结满 6s
- 反和谐：重登后用户视觉确认 + --confirm + check exit 0 + state covered/screen_ok=true；
  同 pid 仅一条 `--gens 3` 写环。General 有读点只信它，gx-only 不允许判绿。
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
