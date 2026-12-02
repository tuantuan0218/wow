# 当前长程任务：目标 DoT 真值通道收尾

## 最终目标
在"有目标且至少一个 DoT 在场"的样本上，验证 BuffProbe v10 的 `HARMFUL|PLAYER → HARMFUL` 阶梯与 `tgtdots` 三族真值；`dot_check.py` 对拍一致后提交，并继续接通自动补 DoT 产线。

## 当前状态（2026-12-03 00:22 更新）
**已推进到"一次实验即可定案"**：所有采集/判读工具就绪，只差用户施放一发痛。

### 本次采样已捕获的证据（tape 2547→2854 帧）
- 三段账脉冲（dotsecs 非零），全部 OOC：
  - [681-682] gt8462: 痛17→16s，**has_target=true**，tf=0，tseen=None
  - [1449-1475] gt8978: 痛17→1s，has_target=false
  - [2482-2516] gt9546: 痛18→0s，has_target=false
- **零 ERR 帧**：所有 has_target 帧 tfilter 均为 '0'、tseen 为 None
  → 说明 `[ERR:...]` 只在**战斗中**出现（23:39/23:44 两帧），OOC 是"读 0 条"。
- gt 断档仅 1 次（3609→8144，为上次会话重启）；Wow 23:50:04 重启零丢帧
  （buffprobe_live.log 同刻 attach pid=21996）。

### 三通道现状
| 通道 | 实测 |
|---|---|
| PBRHarmCount（GetUnitAuras 全表） | 活着，当前 harm=0.0（目标无 debuff） |
| BPState tseen（逐索引阶梯） | 活着，OOC 有目标时读到 0 条 |
| PBRDotSecs（SUCCEEDED 回执账） | 活着，三段脉冲递减正常 |

## 已确认完成
- **BPState v11 敌对旗标（增量 61，bd4ce8d）**：第 18/19 段 atk(UnitCanAttack)/enm(UnitIsEnemy)，
  秘密值 pcall 内包比较（失败写 "?"），无目标写 "-"；v9/v10 向后兼容已验；
  游戏侧已部署（备份 .longtask/backups/BuffProbe.lua.bak-20261203-v10）。
  生效：用户在场时 /reload（仓庠惯例：dot_check.py.bak:143、PUSH_CHANNEL.md:336
  聊天注入 /reload 实测成功；旧「禁 /reload」无出处已撒销——tap 已退役，
  GlobalReader 有失效重建，/reload 后 _G 重建属正常换代）。
- ★新发现（tape 3240 帧 tfilter=1 分析）：非 ERR 的可读帧 tseen 全是
  玩家自身光环（强化休息/复活虚弱/虚弱灵魂）→ 均为 self-target 帧；
  且 POSITIVE（强化休息）混入 HARMFUL|PLAYER 阶梯 → **本服 filter 参数失效，
  阶梯读的是全部光环**。对野怪 target OOC 可读性仍待丢痛实验定性。
- `tools/bp_tape.py`：常驻（pid 24128），每拍含 tseen/tfilter/tgtdots/dotsecs/next/harm/atk/enm/wow_pid。
- `tools/_aura3.py`：harm vs tseen 双通道对拍探针（已砍 painSeen/PBRPainBeat 两列——
  painSeen 恒 nil 是 :556 定案的能力边界，PBRPainBeat 从未存在）。
- `dot_check.py` NameError 修复 + wow_pid 改 Toolhelp；tests 7 项通过。
- 7 个 12-01 死探针归档至 `archive/tools_probes/g_pain_family/`
  （aura_enum/dot_mem/hunt_pain_str/pain_now/pain_ok/watch_pain_drop/watch_failed）。
- `buffprobe_live.find_wow_pid` 改 Toolhelp（活产线）。

## 当前阻塞点
缺"痛在身 + 选中目标保持 ≥10s"的样本——需一次决定性实验。

## 下一条具体行动（一次实验定案）
用户对**暴风城木桩**丢一发暗言术：痛，**保持选中该木桩 ≥10s**；
★**同时目视确认木桩血条上方出现痛图标且 ≥10s 内不掉**（目视锚点，必须记录：
在身/从未出现）——这是区分 miss/幻影账与 OOC 封读的唯一干净证据
（仪器上 harm=0+账非零与 miss 不可区分；3.3.5 同级基础 miss 近零但非零，
progress.md 旧注「同级无 miss」说得太满已修正）。
agent 同时跑 `python -u tools/_aura3.py -w 30`。判读：
| 观测 | 结论 | 动作 |
|---|---|---|
| 图标在 + harm≥1 且 tseen 空 | 逐索引 API 被拒、全表可读 → **BuffProbe 阶梯 bug** | 阶梯改走 GetUnitAuras 全表 |
| 图标在 + harm≥1 且 tseen 有名 | 阶梯正常，此前样本皆无 debuff | 直接定案提交 |
| 图标在 + harm=0 且账有痛 | **本服 OOC 也封 target 光环** | PBRotate:933 前提翻案，改走 harm 计数 |
| 图标从未出现 | miss/幻影账 | 重丢一发再测 |
| harm=0 且账为零 | 目标真无 debuff（正常） | 重试实验 |

## 验收方法
- `_aura3.py` 输出中 harm 与 tseen 的关系落定（四种判读之一）。
- tape 中同一时段记录可交叉验证。
- 依结论修改（阶梯或判据）后：dot_check 渲染一致、selftest/preflight 全绿。
- 提交仅含相关工具与任务记录。
