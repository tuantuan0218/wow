# 目标：把战斗中「判断太慢」修到用户可感知变快

## Done when
1. 用日志时间戳实测『nxt 决策变化→对应按键落地』端到端延迟，改动前后各一组同场景数据
2. 主导延迟环节已定位并修改
3. 实跑验证无漏按、无双按、无错按
4. 安全门（probe fresh / combat / 前台 pid / 未知 nxt 不按）全部保留

## 已完成（改动前基线）
- 新增 measure 工装：tools/latency_probe.py（只读 PBRNextSpellID，48.5 读/秒 selfcheck 通过）
  + dot_autopress 追加 latency_press.jsonl（毫秒精度，纯增量不改行为）
- 已定位的主导延迟（静态+历史日志量化，1s 粒度）：
  * Lua decide 拍子 TICK=0.25s（PBRotate.lua:27） → nxt 最快 250ms 变一次
  * dot_autopress poll=0.12s → 相对 250ms 拍子最坏相位差 120ms
  * 单拍读耗时 5.79ms（ledger 5.37 / state 0.35 / cdg 0.07）→ 占空比 4.83%，不是瓶颈
  * **真实瓶颈：pending 核账封锁 + 无差别失败计数**
    - 历史 524 次 [?]：MB 359 / PAIN 123 / PLAGUE 25
    - 落空等待 p50=2-3s（VERIFY_SEC=3.0 / MB_PENDING_SEC=1.8）
    - MB 落空后重按 p50=0s p90=18s（被 blind_wait 退避到 18s）
    - 落空 → 3 次 → MB_STALL_SEC=10s 暂停点名 → **用户可感知的"卡住"**
- 根因：拒绝原因通道（PBUIERR/PBMBFAIL，castts-31 已导出）**消费方从未读取**
  日志只会写「详见 PBUIERR 诊断」。→ 一律当「失败」，无论原因是
  冷却中（真实约束）还是蓝不够/距离（不该降频）

## 改动后实测（2026-12-08 23:01 那场战斗，日志实锤）

样本来源：tools/_prod_logs/dot_autopress.log 23:01:16-23:01:41 段（14 次按压）

### 失败事件结案耗时
| 路径 | 次数 | 耗时 |
|---|---|---|
| 早退结案（新） | 8 | 124 / 126 / 126 / 125 / 126 / 253 / 1132 / 253 ms（p50=126ms）|
| 全长超时（旧）| 2 | 痛 3s、MB 1.8s（游戏没给 UIERR → fail-open 落回原超时）|

改动前基线（同源历史日志 12349 行）：MB 落空 p50=2000ms / DoT 落空 p50=3000ms

### 正确性核验（latency_press.jsonl 毫秒精度）
- 双按：0 次违规（同技能最小间隔 1263ms ≥ COOLDOWN 1200ms）
- 错按：0 次（nxt→键映射全对；nxt=0 的规则C 按压全是合法伪 id 9009/9000）
- 安全门：离线仿真 10/10 保留（fresh/BPState/combat/dead/frd/陈旧/未知nxt/应答性回归）

### 未验证项（如实登记）
- **nxt→按键 端到端延迟**：latency_probe 采样窗口 22:28:32-22:58:32（1800s），
  战斗发生在 23:01 → 窗口外，0 样本。探针本身健康（读 73250 次 @40.7/s，
  selfcheck 48.5/s）。**需重开游戏后重跑一场**才能拿到端到端数字。
- 无诊断类落空（游戏没回答）仍走 1.8s/3s 超时——这是 fail-open 正确行为，
  但说明「有 UIERR」这一前提并非 100% 成立。
- #12 的 1132ms「技能还没有准备好」= #11 其实已落地但回执丢失 →
  无回执路径仍会白白重按一次（被游戏拒、不算双按）。

## 环境变化（影响后续采样）
- 23:13:23 游戏正常退出（Glues Shutdown → Connection destroyed），
  Wow 进程已无 → latency_probe 重启报「找不到 Wow 进程」属正常。


## 安全门证据（2026-12-08 23:2x 补录，实跑输出）

### 证据 1：tools/_verify_earlyexit.py（纯内存仿真，零产线影响）rc=0
- 早退分支判定 8/8 通过（冷却/瞬态/环境/失败事件/无增量落回超时/无快照 fail-open）
- 安全门 9+1 项逐一保留：
  ✓ probe fresh=False → skill=None        ✓ 非 BPState 兜底源 → skill=None
  ✓ 脱战 → skill=None                     ✓ 无目标 → skill=None
  ✓ 玩家死亡 → skill=None                 ✓ 友善目标 frd=1 → skill=None
  ✓ frd 不可用 → skill=None               ✓ state 陈旧 → skill=None
  ✓ 未知 nxt=99999 → skill=None
  ✓ nxt=589 已知 → 必须能按(应答性回归) → skill=589（分流不误杀正常按键）

### 证据 2：tests/test_dot_autopress.py — 55 passed in 0.38s（rc=0）
- 安全门用例全绿：test_stale_state_blocked / test_blocked_cases[9 kw 组合] /
  test_no_press_when_friendly / test_unknown_skill_not_pressed / test_wait_when_gcd_active
- 新增 21 项拒绝分流用例全绿（classify_reject 12 文本 / parse_diag 真实样本 /
  early_exit 增量逻辑 / fail-open / cd_rejection_flag / transient_flag）
- 全套件 tests/ = 157 passed（2026-12-08 22:5x 跑过，含 preflight 6 项绿）

### 在役一致性
- 在役 = tools/dot_autopress.py（deploy_prod START 直接跑该路径）
- 仓库 md5 = 180391AB707401256466931A3499FD4D，mtime 22:45 < 最后部署 22:48:12
  → 在役进程加载的就是本套测试验证过的同一份代码
