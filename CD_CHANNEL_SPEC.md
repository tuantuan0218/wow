# CD / 名字 非视觉通道协议设计（Phase 2 草案 v0.1，2026-11-19）

> 状态：**草案**。标 ✅ 的已有实证，标 ⏳ 的待战斗中探针证据（PBProbeGoal 落盘后定稿）。

## 实证基础

| 通道 | 状态 | 证据 |
|---|---|---|
| CD 五字段脱战明文 | ✅ | PBProbeCD SV spellsP：du/st/act/en 全数值（06:35:20） |
| duration 对象 + GetRemainingDuration | ✅ 脱战 / ⏳ 战斗 | spellsP.589.dur：obj=1 rem=0 zero=true |
| CD 战斗中明文 | ⏳ | mbCdRaw 实证 ShouldCooldownsBeSecret=false（间接）；v11 decide() 战斗中可用（旁证）；探针 spellsC 待采 |
| 全槽扫描成本 | ✅ | 7-12ms/120 槽（perf.maxMs），不卡帧 |
| 动作条槽位有内容 | ⚠️ 待复检 | v0.2 报 132 槽全空 vs PBSlot 11-12 槽78有宏（矛盾）；PBProbeGoal login 扫描可定论 |
| UnitName 战斗中明文/机密 | ⏳ | 零战斗样本；README 记载机密（待复检） |

## 一、全栏位 CD 通道（mux 分时复用）

### 传输：单格 6 位数字 `SSSCCC`（新 cell slot 10，id=CDMUX）

```
SSS = 动作条槽位 001-120（Lua 侧每帧轮转一个活 CD 槽）
CCC = 该槽剩余秒 000-998；999 = 机密/不可读标记
```

- Lua 侧：独立 OnUpdate（**不进 PBRotate decide()/tickFunc**，v13 冻结铁律），
  每帧推进 mux 游标，只轮转「有动作且 CD>0」的槽；无活 CD 槽时导出 `000000`。
- 槽→技能映射：`GetActionInfo` 明文（PBSlot 历史实证），Python 侧建
  slot→spellID 表（探针 SV 一次性导入 + 增量校准）。
- Python 侧：逐帧解码 → `(slot, sec)` 收进 `cd_map[slot]`，带时间戳老化
  （>3s 未刷新视为过期）；一轮扫完（所有活槽见齐）即得全栏位 CD 快照。
- 67fps 双端下 12 个活槽 ≈ 180ms 一轮，丢帧靠多轮累积兜底。

### 灭 CD 真值接入（替换 SWD_CD=10s 本地记忆）

- 灭在杆位 → 直接从 cd_map[灭槽] 取；换目标重装填逻辑不变。
- 灭不在任何杆位 → 备用格 slot 11（id=SWDCD，3 位数字，同 999=SEC 语义），
  Lua 侧专读 `C_Spell.GetSpellCooldown(1309595).duration`（明文实证前提 ⏳），
  全 pcall，独立 OnUpdate。

### 向后兼容

- 既有 9 格协议语义零改动；CDMUX 加在 slot 10+，Python `decode_screen`
  按格 id 增量解析，旧日志回放不受影响。
- 新格未上线时 Lua 恒导 `000000`，Python 判 None，攻击层不降级。

## 二、目标名字通道（两个分支，探针定案后二选一）

### 分支 A：战斗中 UnitName 明文（⏳）

- Lua 侧对明文名串算数字哈希（byte 累积 ×31 模 1e6，纯明文运算合法）→
  新格 slot 12（id=TGTHASH，6 位数字）。
- Python 侧 hash→名字映射表：脱战采样自动建（明文可读）+ PBProbeGoal SV
  一次性导入；未知 hash 记日志待人工补录。
- **哈希不入控制流**（糊名防线不拆）：仅日志/显示。

### 分支 B：战斗中 UnitName = SEC（⏳，README 记载倾向此）

- 透传渲染 + 自动读屏被「禁止使用视觉」排除；自动识别通道判死。
- 降级方案：脱战明文时哈希建表可用（脱战目标识别仅日志用）；
  战斗中名字只保留 overlay 人看（不进任何自动化）。
- 若实证 SEC：报告停止条件（组件 B 战斗部分），带 PBProbeGoal SV 证据。

## 三、验证面（Phase 4）

- `pixelbridge.py test`：合成图加 CDMUX/TGTHASH 格自检（扩 truth 表）。
- `verify_cd.py --live`（生产通道版）：live 解码值 vs 探针 SV 真值对照；
  灭 CD 施放后归零再走满、与 10s CD 吻合。
- `verify_tgtname.py`：已有（探针数据版）；生产通道版待分支定案。
- 回归门：test/selftest/replay 全绿（当前基线已验证 ✅）。
