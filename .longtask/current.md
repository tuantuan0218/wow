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
  生效：用户在场时 /reload（仓库惯例：dot_check.py.bak:143、PUSH_CHANNEL.md:336
  聊天注入 /reload 实测成功；旧「禁 /reload」无出处已撤销——tap 已退役，
  GlobalReader 有失效重建，/reload 后 _G 重建属正常换代）。
- ★新发现（tape 3240 帧 tfilter=1 分析）：非 ERR 的可读帧 tseen 全是
  玩家典型光环（强化休息/复活虚弱/虚弱灵魂）→ 两种假设**并存待澄清**：
  (a) 用户当时主动自选（F1/头像，Esc 是清目标不是自选）；
  (b) **阶梯 unit="target" 参数被服务端忽略、实际读的是 player**——
  若如此，之前全部 tseen 数据都不反映 target，判读表需重写。
  已请用户澄清 01:20 脉冲实况（丢的是谁/选中谁/图标在否）。
  另：POSITIVE（强化休息）混入 HARMFUL|PLAYER 阶梯 → **filter 参数失效**
  （或读的就是 player 全部光环，同容）。
  对野怪 target OOC 可读性仍待丢痛实验定性。

### ★★真定案（2026-12-03 03:2x，清白样本 gt 18047-18051 / 18441-18443）
**假说推翻：活怪+DoT 可以 OOC**。18 帧干净窗口（用户绕圈跑+零施法）：
combat=False、账非零递减（痛 17→13 / 17→15）、has_target=True、atk=1。
**但同时：tfilter=0、tseen=None（连 ERR 都没有）、tgtdots 三族全 False。**
⟹ 本服对 target 光环的封锁**不限于战斗**——**OOC 也是静默 0 条**（不是抛错，
是阶梯两轮 filter 都返回空）。PBRotate:933「脱战明文可读」前提**翻案**。

**战斗中 DoT 判断的最终答案（两条通道，互不替代）**：
1. **PBRDotSecs 回执账 = 唯一可用真值**（战斗/OOC 均活；三族三段式可解码；
   SUCCEEDED 记账 / FAILED 清账 / oocVerify 脱战校正已在 PBRotate 现役）；
2. **atk/enm 敌对门（v11）**：atk=1 可攻击、enm=1 敌对（实战 1/0 两态均见过）；
   ★新疑点：17s 痛在身却 enm=0 的 18 帧——需用户确认当时选中的是谁
   （友方 NPC/中立黄名怪/宠物），否则 enm 语义不能当“敌对”唯一门；
3. **目标光环通道（tseen/tgtdots/harm）：战斗中 ERR，OOC 静默 0 条——双向不可用，
   仅保留作历史诊断**，不得用于任何决策；
4. 战斗中内存真值（目标对象 AuraContainer）= 另一工程，待立项。

### 判读表 v4（已定测，历史存档）
前提：用户丢痛后**保持选中野怪 ≥10s**（Esc 是清目标≠自选；自选是 F1）。
| 观测 | 结论 | 动作 |
|---|---|---|
| 图标在 + 痛进 tseen + harm≥1 | OOC target 全光环可读，阶梯正常 | 直接定案提交 |
| 图标在 + 痛不进 tseen + harm≥1 | 逐索引被拒而全表可读 | 阶梯改走 GetUnitAuras |
| 图标在 + 痛不进 tseen + **tseen 冒玩家光环（强化休息/复活虚弱/虚弱灵魂——敌对单位不可能有）** | **阶梯 unit 参数失效读 player**（与 harm 值无关，勿按 harm 路由——假设(b)下 harm 语义未定标） | 修 BuffProbe unit 通道（GetUnitAuras 同险，先用自选帧标定 unit 是否生效） |
| 图标在 + 痛不进 tseen + harm=0 + tseen 空（且无玩家光环） | 本服 OOC 封野怪 target 光环 | PBRotate:933 前提翻案，改走 harm 计数 |
| 图标从未出现 | miss/幻影账 | 重丢再测 |
| **combat=True（任何行前）** | 样本不可判（通道全 ERR） | 换 OOC 通路或改用账 |
| **活怪+痛在身（零施法下）** | **已实证：可以 OOC**（18 帧 combat=False+账非零） | 但 target 光环 OOC 也读 0 条 → 只能走账 | 
- `tools/bp_tape.py`：常驻（pid 23440），每拍含 tseen/tfilter/tgtdots/dotsecs/next/harm/atk/enm/wow_pid。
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
## 下一条具体行动（定案后）
★实验已结束（02:4x 样本采集完毕，但定案**降级为工作假设**，见上方★定案节）：
gt 17267-17275 样本被连续施法污染，「DoT tick 维持战斗」未验证；
**待清白实验**（丢痛→零施法→看combat）或 **/tar 训练假人**（5秒，若存在则OOC通路复活）。
1. ~~丢痛实验~~ → 样本已收，定案待清白实验 earned；
2. **接通自动补 DoT 产线**：决策层用账（PBRDotSecs 三段式）+ atk/enm 门，
   PBRotate 现有架构已具备（decide 读账），待验收的是 Python 侧 dot_check
   已同步口径（02:26 实跑通过）；
3. 战斗中内存真值（目标对象 AuraContainer）= 可后续立项，非本轮范围。

## 验收方法（已完成部分标注结果）
- ~~_aura3.py harm/tseen 对拍定案~~ → 无样本环境，已由账通道定案替代；
- ~~tape 交叉验证~~ → 三段账脉冲+combat 轨迹+怪死骤清全落盘；
- ✅ dot_check 渲染一致（账口径+敌对门展示，2026-12-03 02:26 实跑通过）；
- ✅ preflight 全绿（增量 61-65 连续通过）；tests 7 项通过；
- ✅ v11 生效验收：BPState v11|…|atk=1|enm=1 实战帧落盘（gt 17267-17274）；
- 提交仅含相关工具与任务记录。
