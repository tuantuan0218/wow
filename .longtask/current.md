# 当前长程任务：71309 产线自动循环（CD 真值 → 施法决策 → 零空按）

> 快照式 current.md（v2.3，2026-12-09 04:1x 重写，聚焦一键宏 CD 滞后修复）。
> 单活节=本文件全部；历史见 `.longtask/archive/` 与 progress.md——旧节指令一概作废。
> 上轮反和谐线已闭环（9708 已确认，详见 archive/）。

## 最终目标
WoW 71309 客户端自动循环产线稳定：CD 真值 → PBRotate 决策 → dot_autopress
施法 → keeper 补 buff，用户零空按；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-09 04:1x：一键宏 CD 滞后修复主体已落地，等用户战斗实测）
- **用户报「一键宏判断太慢：明明已经冷却了还在按」→ latency_audit 量化定位**：
  修前基线（tools/latency_audit.py --tail 4000）：盲按率 38.5%（心爆 50%/瘟疫 60%/
  拥抱 57%/痛 39%），<800ms 连击 70 次=同 GCD 连按；填充门值中位 1.9s/max 5.5s。
- **根因（三层，均已实证）**：
  ①nxt 点名路径无 GCD 门 + 插件 gcdActive()（PBRotate.lua:715）战斗中撞机密值
  被 pcall 吞 → 误判非 GCD 照样点名 → 127ms 被拒连按；
  ②PBGCD（PixelBridge CLEU 自施法 gcdUntil）战斗中同样失效（CLEU 参数机密）→
  修后首战盲按率反升 64.7% 实锤 → 战斗中 PBGCD 不可靠，必须走本地证据；
  ③NINE_MIN_IDLE=1.6s 固定门在 PBGCD 可读时冗余（迟按源）。
- **已落地（全在 tools/dot_autopress.py，外部进程重启即生效，无需 /reload）**：
  ①本地证据 GCD 闸 press_gated：任意成功回执后 1.75s 全局不按（LOCAL_GCD_AFTER_OK）；
  CD 类拒绝后该技能 1.3s 不重按（REJECT_RETRY_FLOOR）；GCD 证据类技能
  （痛/瘟疫/拥抱/填充，REJECT_GCD_EVIDENCE_IDS）被拒 → 全局闸 1.45s 串行化
  （跨技能不再撞同一 GCD）；「另外一个动作正在进行中」→ 2.6s（引导更长）。
  ②心爆个人 CD 闸 mb_cd_floor：成功回执 → 压满 clamp(PBRMBCD_LEARN,3,8)+0.4s
  （PBRMBCD_LEARN 是 "%.1f" 字符串，必须 read_string，read_number 只认 tt=3）。
  ③规则C门动态化：PBGCD==0（脱战/事件可达时）→ idle_gate=0.4s（>插件 TICK 0.25s
  防优先级倒挂）；PBGCD 不可读 → 1.6s 兜底。
  ④修后实测（fix3 段 03:44-03:50）：<800ms 连击 12→目标 0（fix4 样本 0），
  按压节拍 1.55-1.7s 证据驱动；填充/星辰门值中位 0.9s（修前 1.6-1.9s）。
- **验收工具**：tools/latency_audit.py（A 盲按率/B 迟按下界/C 门值/D 毫秒节拍，
  --log 分段对比，D 段自动按日志段窗口过滤 jsonl）。
- **测试**：tests/test_dot_autopress.py +8 用例（gcd_blocked/press_gated/mb_cd_floor/
  idle_gate 动态/GCD 证据类覆盖），pytest 176 绿；preflight 6 绿；prod_status 全绿。
- **拍卖行卡死事故（04:1x-04:5x，已处置，全记录 progress.md 同名节）**：
  两起冻结（游戏 >1h/1.2核 → 备份日志后强杀；~04:35 整机级 → 8 产线进程集体死），
  确切机制未定位（无 dump）→ **下次冻结第一动作 tools/wow_freeze_dump.ps1 抓 dump**。
  AHDriver v0.4.0 已部署生效（分片解析 CHUNK=4000/帧+独立 parseTimer；logout 兼底
  上限 20000；db.events 200 上限；selftest 22/22 含新场景 U/V）。游戏 7888 重启即加载。
  GUGU TrimPriceCache 死亡螺旋假说已证伪（prices 仅 10.2MB）；GUGU 扫描器分帧有界。
  产线已恢复：deploy_prod 8 组件 ALIVE + 完整重登 → prod_status PASS 全绿 +
  uncensor_state(7888) screen_ok/startup_covered/pin_ok 全 true。

## 当前阻塞点（等用户下一场战斗的体感+日志双确认）
1. **等用户体感**：打一场，看是否还有「冷却好了不按/冷却中狂按」。
2. **已定位未修（结构性，需插件改动+用户手动 /reload）**：
   ①PBRotate gcdActive() 战斗中失效 → 建议 onCastEvent(SUCCEEDED) 记
   lastSelfCastT，gcdActive() 加 `now-lastSelfCastT<1.5 → true`（战斗中 SUCCEEDED
   明文可靠，回执账已实证）；改插件两步走 + PBVER 升 + 用户手敲 /reload（脱战时）。
   ②UIERR 归因噪声：用户手动玩时 PBUIERR 是全局最后错误通道，我方按压可能被
   误归属（03:52:33 实锤：3s 超时=按键没进游戏，随后的 131ms「被拒」疑似用户
   自己的错误消息）。需专门探针会话（可与 castts-38 考古批次合并）。
   ③战斗中 `[?]` 计数从不触发退避（backoff 判断在 _ooc 分支内，dot_autopress
   超时分支 bug，本次未动——战斗中 20s 退避会停轮，需与用户讨论策略）。

## 下一条具体行动
1. **用户实测拍卖行**（7888 已加载 v0.4.0）：开 AH 应分帧秒级不冻结；若卡 →
   先 `powershell -File tools/wow_freeze_dump.ps1` 抓 dump 再说（勿盲杀）
2. 用户打一场 → `python tools/latency_audit.py --tail 1500` 看盲按率/迟按/连击
3. 体感仍慢 → 落地插件侧 lastSelfCastT 冻结（两步走+PBVER+/reload）
4. GUGU 待拍板（不阻塞）：78MB SV 里 scans=64MB 瘦身（只能游戏关闭时做）+
   TrimPriceCache/StorageSize 2 行防御性加固

## 验收方法
- 拍卖行：开 AH 不冻结（分帧秒级）+ AHDriverDB.lastScan.replicateCount/parsedCount 落盘
- 冻结处置：wow_freeze_dump.ps1 抓到 dump 才允许杀进程（12-09 两次盲杀的教训）
- 例行：pytest tests 全绿 / preflight --fast 绿 / prod_status.py exit 0 / verify-longtask PASS
- CD 滞后：latency_audit 分段对比——盲按率↓、<800ms 连击=0、迟按下界无 1-120s 样本、
  填充/星辰门值中位 ≤1s（PBGCD 可读时）
- 终验：用户体感确认「不再慢」

## 恢复顺序（新会话照做，勿依赖聊天记忆）
1. `D:\tdsh\wow\AGENTS.md` → 本文件
2. `Get-Content D:\tdsh\wow\.longtask\progress.md -Tail 120`
3. `pwsh -File D:\tdsh\wow\tools\verify-longtask.ps1`（期望 exit 0）
4. 执行「下一条具体行动」
- v2.2 及更早（反和谐全案）：`.longtask/archive/`
- 第二大脑交接：`02-Projects/wow-*.md`（vault 独立 git，改后单独 commit）

## 硬约束/铁律（违者返工）
- 不写 C 盘；不做 Windows 计划任务/启动项/服务/WMI；删除/覆盖前先备份。
- 改插件两步走：repo(game_addons) → 部署 Interface\AddOns（备份 tools/_bak/）
  → 升 PBVER → /reload 验证 PBVER。只改 repo 不部署 = 白改；/reload 必须用户手敲。
- 重启带日志的产线进程：用 tools/deploy_prod.py（已内建备份+防自杀+不弹终端）；
  部署后必须实证进程存活+日志推进，别拿 deploy 退出码当证据。
- 合成 /reload 已证伪（PostMessage/聊天框通道全死）——必须用户手动敲。
- 键盘注入前必须判前台==Wow；Git Bash 调 send_cmd 需 MSYS_NO_PATHCONV=1。
- 不信交接文字：用 verify 脚本/实测复核；每步 git commit；验收失败也记录。
- 判据口径：灭只看 CD 无血量门；enm 不能当门（用 frd）；键位口径以
  bindings-cache.wtf + 行为实锤为准。
- 战斗中 PBGCD/PBGCD 派生信号不可靠（CLEU 机密）→ CD 判断以本地证据
  （回执账/拒绝文本/毫秒节拍）为真值，API 信号只作脱战/边缘加速。
