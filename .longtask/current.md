# 当前长程任务：71309 产线自动循环（CD 真值 → 施法决策 → 零空按）

> 快照式 current.md（v2.5，2026-12-10 01:1x 更新：反和谐首读未覆盖 + gx 假绿修复）。
> 单活节=本文件全部；历史见 `.longtask/archive/` 与 progress.md——旧节指令一概作废。
> 专项文档：本轮标定全程见 progress.md 末三节（23:0x/23:5x/00:4x）。

## 最终目标
WoW 客户端自动循环产线稳定：CD 真值 → PBRotate 决策 → dot_autopress
施法 → keeper 补 buff，用户零空按；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-10 00:5x：71346 重标定完成，产线 PASS 全绿，等战斗实测）
- **客户端今晨 9:00 更新 71309→71346**（Wow.exe FileVersion 实测），全部硬编码偏移失效
  → pin SKIP + L=None 全链 no_game → 一键宏 18h 按 0 次。已全部重标定修复：
- **pin 反和谐（commit 595a96c）**：svc_rva=**0x8351750**（.data 指针枚举 2s 唯一命中，
  P+0x88 内联 overrideArchive，+0x120=float1.0+1+1，4 槽指 '1'，和谐态证据链完整）；
  uncensor_rva=svc+0xB8=**0x8351808**（byte 实测 01→写 0 后 ok=True）；
  sig 单点废弃（.text 0F94C3 达 301 处无法唯一定点）→ 改 svc 锚就绪判据（更健壮）。
  watcher RVA 同步。**坑**：曾误判名字改指针间接（0x656469727265766f='override'
  小端=内联字符串本身）→ SvcNameOk 走解引用版致 SKIP → 改回内联版一次过。
- **L 锚槽（commit 待推）**：pbread._ANCHOR_RVAS 首位加 **0x7eef978**（71346 实测：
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
- **事故记录**：①23:13 产线 8 python 组件集体死（游戏退出同时段，pm_monitor2 核身排除
  嫌疑，死因未定——与 12-08 23:05 同型，记挂）；②SDL3 弹窗=重复启动实例失败（24244
  本体无恙，用户已告知别再点启动）；③4 条手动 pin 链并存已清，watcher 正式接管。

## 当前阻塞点（等用户下一场战斗的双确认）
0. **反和谐等用户完整重登**：保持现有单条 `--gens 3` 写环，/logout→选人→进世界
   （非 /reload）→ 看骷髅/坟头恢复后告知「好了」→ --confirm；再重拉 probe/reader/
   dot_autopress + prod_status。全量写集勿收窄（e47b9d5 实证）。
1. **等战斗实测**：一键宏现在只自动按 6瘟疫/7拥抱/8心爆/9星辰/0填充/[灭；
   **痛缺着时 nxt 会持续停在 589，日志显示「痛=手动，跳过」=设计不是卡死**，
   你手动上痛后循环自动续走。
2. latency_probe 已后台拉起（-w 7200 盖住今晚战斗，_prod_logs/latency_probe_20261210.log）
   → 打完一场跑 `python tools/latency_audit.py --tail 1500` 看盲按率/迟按/连击。
3. 已定位未修（结构性）：插件 gcdActive() 战斗中失效（lastSelfCastT 方案待用户拍板
   两步走+/reload）；UIERR 归因噪声；战斗中 [?] 退避分支 bug。
4. 拍卖行 v0.4.0 分片实测仍欠（若冻结先 `tools/wow_freeze_dump.ps1` 抓 dump）。

## 下一条具体行动
0. 用户完整重登+视觉确认反和谐 → `python tools/uncensor_watch.py --confirm 24244`
   → 重拉 buffprobe/reader/dot_autopress → prod_status；仍和谐则先问清失效对象
   （模型/名字/聊天/问号图标），不盲改 RVA/全量写集。
1. 用户打一场（痛记得手动上）→ `python tools/latency_audit.py --tail 1500` 分段对比
2. 验收达标后推 commit + 第二大脑交接同步
3. 体感仍慢 → 插件侧 lastSelfCastT 冻结（两步走+PBVER+/reload，需用户拍板）

## 验收方法
- 例行：pytest 176 绿 / preflight 绿 / prod_status PASS / verify-longtask exit 0
- CD 滞后：latency_audit 分段——盲按率↓、<800ms 连击=0、填充/星辰门值中位≤1s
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
