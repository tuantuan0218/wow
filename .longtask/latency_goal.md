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
