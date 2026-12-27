> STATUS: DESIGN-SNAPSHOT(2026-12-27 · 基于 main@a38d373 · 现役状态以 tools/README.md + .longtask/current.md 为准)
> OWNER: tuantuan0218
> DATE: 2026-12-27

# Lumine2 模型侧配套改造方案（M4 → M5）—— 桥 v2 + 纯视觉真值层之上的模型链路重构

> 作者：lumine-m4（模型链路研究员）｜ 2026-12-27
> 证据基线：审查工作区（.longtask_current.md、.longtask_latency_goal.md、docs_系统体检-20261129.md、tools_bridge_bridge.ps1、pixelbridge.py、tools_latency_probe.py、tools_latency_audit.py、tools_keymux.py、CD_CHANNEL_SPEC.md、魔兽协作中心.html、.longtask_progress.md）＋姊妹方案 方案工作区{cu-bridge.md, keymux-unify.md, acceptance.md}。
> 定位：cu-bridge.md 已裁定桥 v1 十条漏洞（C1-C10）并给出 bridge v2 规格；keymux-unify.md 给出 keymux v2 注册表；acceptance.md 给出八层验收。本文回答**桥重写 + 真值层重构之后，模型侧（Lumine2/tuan_adapter/run.py 链路）必须怎么改**。
> 注：行号基于重启前读取的仓库副本；wow_src 恢复后已抽查复核（见文末 §9 复核记录）。

---

## 1. 现状瓶颈实锤表

### 1.1 每步延迟构成（M4 实测，来源行号）

| # | 环节 | 实测值 | 证据 |
|---|---|---|---|
| P1 | **端到端步延迟（总账）** | **1.2-3.2s/步**（正常步）；fallback 步 **40s/步** | current.md:48「模型短板=速度 1.2-3.2s/步 + 脱困弱」；progress.md:3546「fallback 全=HTTP 400 …兜底有效但烧 40s/步」 |
| P2 | 上传+推理（upstream） | upstream_ms **3006~11635** | progress.md:3352-3362（08:16 端到端首发，7 步全 executed，upstream_ms 实测段 :3362） |
| P3 | 网关 400 重试 | HTTP 400 "unsupported JSON type" + 重试超时 → adapter no-op 兜底，**fallback 比例 6/12=0.50** | progress.md:3538-3545（M4d 验收块，fallback :3542-3543）；current.md:41-43 |
| P4 | 推理截断 | reasoning_tokens 275~1590，1600 token 截断一次 → no-op | progress.md:3352-3357 |
| P5 | 感知抓帧（桥 v1 snap） | CopyFromScreen 全窗口 + PNG 落盘，抓的是**屏幕桌面**（遮挡/抢前台即抓错） | bridge.ps1:62-68；cu-bridge.md C1（CONTRACT.md:217 铁律要求 PrintWindow） |
| P6 | 动作下发（桥 v1 key） | keybd_event(vk,**0**) 两次各 45ms，扫描码恒 0（半残事件） | bridge.ps1:45-50；cu-bridge.md C3 |
| P7 | 动作保持语义 | run.py INPUT_HANDOFF_GRACE_SECONDS 0.100→**补丁 12s**；800ms hold≈1.8 单位位移标定 | progress.md:3525-3527（根因③）+ :3519/:3545（800ms→1.8 单位标定）；current.md:42-43（三根因闭环） |
| P8 | 输入通道约束 | keybd_event 需前台（窗口不能最小化）；纯后台四路全灭（焦点过滤/token 回滚/Raw Input 免疫/CTM 断线） | current.md:121；progress.md:3566（17:5x M5 选路实验段；干净三段实验：前台 W +10.4 单位 / 后台 W 位移=0） |
| P9 | 位移证据判别 | PBPOS 位移判输入必防顶墙混淆；须看 jsonl 的 action_input_grace_ms + PBPOS 组合 | current.md:122-123（铁律） |

**产线对照组**（快脑 dot_autopress 的五层分解，latency_goal.md:10-16）：L1 Lua 拍子 0.25s（PBRotate.lua:27）/ L2 读通道命中 0.02ms、未命中全表 walk 秒级 / L3 轮询 0.12s / L4 按压门 1.2s+pending 核账 / L5 SendInput 4ms。**真实瓶颈在 L4**：落空等待 p50=2-3s（VERIFY_SEC=3.0/MB_PENDING_SEC=1.8，latency_goal.md:19-21），根因是拒绝原因通道（PBUIERR/PBMBFAIL）**消费方从未读取**（latency_goal.md:22-23）；早退分流后结案 p50=126ms（latency_goal.md:30-31）。教训直接迁移到模型链路：**回执/拒绝原因必须结构化并强制消费**（见 §3）。

### 1.2 脱困失败模式

| # | 失败模式 | 实锤 |
|---|---|---|
| S1 | **顶墙循环**：模型持续 W 但净位移≈0 | M4e 后半段「顶墙停滞」（progress.md:3555-3562）；判别铁律=turn_w 免疫墙探针（current.md:122-123） |
| S2 | 零动作比例高：模型出不了合法动作块 | M4d「模型能出 w/RMB 动作块，但零动作比例高」（progress.md 10:3x 段） |
| S3 | fallback 静默 no-op：网关 400 后 adapter 兜底空转 40s/步，模型与监控都不知道发生了什么 | progress.md:3546；current.md:43 |
| S4 | **卡死无感知**：模型拿不到「自己没动」的真值信号——PBPOS 只是 jsonl 里的事后字段，不是事件 | M4 验收只有 PBPOS 位移事后对比（current.md:100）；无 stuck 检测器 |
| S5 | 空按风暴同构（产线前科）：死亡/蓝量/GCD 无门禁 → 37 次空按仅 1 次落地，keeper 毫无感知 | 体检 §2.4、§5：嫌疑序=死亡>蓝量>读条/GCD>聊天框（体检文件恢复中，按节号引用） |
| S6 | ✓/✗ 回执不可信（产线前科）：确认窗 0.8s 双向失真，日志成败字样不能当证据 | 体检 §2.3：「必须用 end_left 反推交叉验证」（体检文件恢复中，按节号引用） |
| S7 | 聊天框污染：bridge type 双回车无聊天框状态检测，中文 VkKeyScan 静默截断还报 TYPED | bridge.ps1:87-103；cu-bridge.md C4 |

**桥 v1 感知/动作全面失格**（摘要，详见 cu-bridge.md 十条指控表）：C1 snap 抓桌面不抓窗口、C2 无前台判据且移动真实光标、C3 不发扫描码、C4 type 假成功、C5 完全绕过 keymux、C6 DPI 时机错误、C7 无账本无回执、C8 多开抓错号、C9 无 IsIconic/无重试/可卡键、C10 零测试。模型侧方案以「v2 修完 C1-C10」为前提。

---

## 2. 桥 v2 后的感知升级：帧 + 真值混合观测协议

### 2.1 设计原则

1. **像素管世界，真值管状态**：帧（VLM 输入）回答「我看到什么」，真值层回答「系统处于什么状态」。真值层全部来自**纯视觉产线已实证的解码器**，零内存读、零机密通道：
   - DoT 剩余：官方 DoT 倒计时条（pixelbridge.py:596-630）→ 后续 DOTSECS 色块账（CD_CHANNEL_SPEC.md 实证基础表）；
   - buff 在位：图标特征色计数（pixelbridge.py:639-680，位置无关免排序）；
   - CD 全栏位：CDMUX 6 位 `SSSCCC` 轮转 + SWDCD 备用格（CD_CHANNEL_SPEC.md:16-38；120 槽扫描成本 7-12ms，67fps 下 12 活槽 ≈180ms 一轮）；
   - 坐标/朝向：PBPOS 真值通道（progress.md 12-15 段实证 UnitPosition 实时跟踪；M4 验收以 PBPOS 位移为据）；
   - 血量/蓝量/战斗/读条/GCD：PixelBridge 色块协议现役格（pixelbridge.py:2719-2736 truth 表全集）。
2. **真值常驻、按需读取**：真值层是独立 5Hz 进程（复用 decode_screen/parse_cdmux/dotsecs_left），维护快照缓存；模型观测请求**读快照**而非现场解码，快照新鲜度随消息下发（`fresh_ms`），过期标 stale 由模型可见。
3. **帧哈希跳步**：skydive 定案「本地帧哈希/OCR 校验器=压延迟最大杠杆」（current.md:50-51）。桥对 ROI 帧算 64bit 感知哈希，与上一帧相同 → `prev_same:true`，模型侧可直接跳过推理复用上一决策（战斗 GCD 场景约 30-50% 帧无变化）。
4. **失败必须可见**：真值解码失败是**事件**不是空字段（吸取体检 S6/S5 教训）：`truth.gaps[]` 列出本次缺失的通道与原因码，模型提示词明确「gaps 非空时禁发对应类动作」。

### 2.2 观测消息 JSON Schema 草案（wow.obs.v1）

```jsonc
{
  "schema": "wow.obs.v1",
  "ts": 1790000000.123,            // 桥出消息时刻（epoch 秒）
  "step": 42,
  "frame": {                        // 视觉通道（给 VLM）
    "id": "f_000123",
    "source": "printwindow",        // v2 铁律：禁 CopyFromScreen（cu-bridge §二.1）
    "full_rect": {"x":0,"y":0,"w":1717,"h":931},
    "roi":      {"x":172,"y":186,"w":1030,"h":559},   // §4 ROI 裁剪
    "path": "D:/tdsh/wow/.longtask/tmp/m5_obs/f_000123.jpg",  // JPEG q80，路径引用不内嵌
    "hash64": "a1b2c3d4e5f60718",
    "prev_same": false,             // 帧哈希与上帧相同 → 模型可跳推理
    "encode_ms": 18, "snap_ms": 71
  },
  "truth": {                        // 真值通道（给模型决策，均纯视觉产出）
    "source": "pb-truth@5Hz", "fresh_ms": 118,       // 快照年龄，>600 标 stale
    "player": {"pos":[2298.3,-5355.5], "facing_deg":217.5,
               "hp":500,"hpmax":800,"mana":4300,"level":32},
    "target": {"exists":true,"hash":123456,"name":"森林狼",
               "hp":210,"hpmax":800,"range":"spell","dead":false,"hostile":true},
    "combat": true, "casting": {"active":false,"left_s":0},
    "gcd": {"left_s":0.4},
    "buffs":  [{"name":"心灵之火","key":"/","left_s":412}],
    "cooldowns":[{"spell":"暗言术：灭","key":"9","left_s":0}],
    "dots":   [{"name":"痛","key":"5","left_s":12.3}],
    "gaps":   []                    // 非空=本拍缺失通道，如 ["buffs:CAL_MISSING"]
  },
  "events": [                       // 自上帧以来的增量事件（强制消费，治 latency_goal S 病）
    {"ts":1790000000.01,"type":"cd_ready","spell":"暗言术：灭"},
    {"ts":1790000000.05,"type":"stuck","level":2,
     "detail":"dPBPOS=0.2 for 12s with move intents active"},
    {"ts":1790000000.06,"type":"act_reject","action_id":"a_0041","code":"KEYMUX_BUSY"}
  ],
  "last_action_receipt": {          // 上一步动作回执（§3），必填，缺失=bridge 异常
    "action_id":"a_0041","ok":false,"code":"KEYMUX_BUSY","executed_at":null,
    "bridge_ms":3,"keymux_wait_ms":0
  }
}
```

- 落地形态：桥以 HTTP（沿用 adapter 现有 127.0.0.1 网关，current.md:46）或文件总线吐 obs；帧走 `path` 引用，避免 base64 撑爆上下文。
- 提示词侧配套：真值块注入为「系统真值（可信）」，帧为「你的视野」；`gaps`/`stale`/`prev_same` 三个字段的行为规则写进系统提示词。

---

## 3. 动作空间收紧：模型只发意图，校验全部下沉桥

### 3.1 动作枚举（wow.act.v1）

```jsonc
{"schema":"wow.act.v1","id":"a_0042","ts":1790000000.2,
 "intent":"move","args":{"dir":"forward","dur_ms":800}}
```

| intent | args | 用途 | 对应现 M4 行为 |
|---|---|---|---|
| `move` | dir∈{forward,back}, dur_ms≤1500 | 行走 | w/s 键 hold（800ms→1.8 单位标定） |
| `turn` | deg∈[-180,180] | 转身（相对） | w+RMB/dx 微调语义收紧为离散角度 |
| `camera` | dx,dy | 视角微调（≤±60°/步） | hangrun 实测 dx=8 微调 |
| `cast` | key∈白名单技能键 | 施法/翻页 | 现为模型直接 rawkey |
| `target` | mode∈{nearest,next} | 选目标 | TAB |
| `interact` | key | 拾取/对话等交互键 | — |
| `say` | text≤40 字, channel∈{say,party} | 聊天（白名单） | type 通道收紧 |
| `stop` | — | 松开全部持有键 | Ctrl+F12 语义子集 |
| `unstuck` | level∈{1,2,3} | 触发脱困库（§5） | 新增 |
| `takeover`/`yield` | scope∈{combat,navigation} | 慢脑/快脑仲裁（§7） | 新增 |
| `wait` | ms≤3000 | 主动等待 | 新增 |

**禁用清单**（桥硬拒，拒绝码 `INTENT_FORBIDDEN`）：点击世界坐标（易误触 UI/地面）、宏命令注入（`/run` `/cast` 直发）、非白名单聊天、坐骑/回城类不可逆动作（升格为 `unstuck` L4，见 §5）。

### 3.2 前置校验矩阵（全部在桥内执行，模型零校验责任）

| 校验 | 适用动作 | 桥内判据 | 拒绝码 | 依据 |
|---|---|---|---|---|
| V1 前台判据 | move/turn/cast/target/interact/say | `GetForegroundWindow()==target_hwnd`（PMv2 线程内取值） | NOT_FOREGROUND | cu-bridge §二.2 判据链 1-2（默认拒绝，不抢前台）；progress.md 焦点过滤实证 |
| V2 最小化 | 全部 | `IsIconic(h)` | MINIMIZED | cu-bridge §二.1 |
| V3 keymux 互斥 | 注入类全部 | 读 keymux 注册表，1.4s 窗内他人 stamp → 拒 | KEYMUX_BUSY | tools_keymux.py:52-57（free 窗口=1.4s GCD 口径）；keymux-unify.md §1 v2 注册表 |
| V4 冷却/GCD | cast | 查真值快照 `cooldowns/gcd`，left_s>0 → 拒 | ON_COOLDOWN | CD_CHANNEL_SPEC.md:16-38；吸取体检 §2.4 空按教训 |
| V5 速率 | 全部 | 同 intent 200ms 内重复 → 拒 | RATE_LIMIT | latency_audit.py:137-163（<800ms 连击=GCD 内盲按证据） |
| V6 语义门 | say | 聊天框未聚焦时先 `stop` 清态再双 ESC；非 ASCII 走剪贴板 Ctrl+V；skipped>0 判 FAIL | SAY_TRUNCATED | cu-bridge §二.2（send_cmd.py:142-147/163-165 配方） |
| V7 事件完整性 | cast/目标类 | 真值 `gaps` 含目标/CD 通道 → 拒 | TRUTH_STALE | 体检 §2.3 教训（脏值比无值更危险） |

### 3.3 结构化回执（必答）

每个动作同步返回一行 JSON（写 jsonl 账本 + 退出码 0/1）：

```jsonc
{"action_id":"a_0042","ok":true,"code":"OK","executed_at":1790000000.41,
 "bridge_ms":46,"keymux_wait_ms":0,
 "evidence":{"fg":"wow","scan_sent":true,"sendinput_n":2,"partial":false}}
```

- 返回值检查铁律：SendInput 投递数≠请求数 → `ok:false code:SENDINPUT_PARTIAL`（tools_wininput.py:17-18 教训，wininput 明载「投递失败被误记为成功 → 后续逻辑全错」）。
- **回执强制消费**：下一条观测消息必带 `last_action_receipt`（§2.2），adapter 校验其存在性，缺失即告警——这是对 latency_goal.md:22-23「拒绝原因通道从未被消费」的直接制度性修复。

---

## 4. 延迟改造：步延迟 ≤1.5s 预算分解

### 4.1 预算表

| 阶段 | 预算 | 现状 | 改造手段 |
|---|---|---|---|
| 抓帧 snap | **80ms** | CopyFromScreen 全窗口+PNG（bridge.ps1:62-68） | PrintWindow(PW_RENDERFULLCONTENT) ROI 直抓；cu-bridge §二.1 |
| ROI 裁剪+编码 | **20ms** | 全屏 PNG 百 ms 级 | 客户区中心 60%（1030×559）+ 0.5× 下采样 + JPEG q80：token 数近似 ÷4，VLM 首 token 延迟随视觉 token 线性下降 |
| 真值快照 | **5ms** | 无（每步现场零散读） | 5Hz 常驻真值进程，读快照；CD 快照 180ms 一轮天然满足（CD_CHANNEL_SPEC.md:31） |
| 上传 | **≤150ms** | upstream_ms 3006~11635（progress.md:3362） | 网关同机 127.0.0.1:8765（current.md:46）；ROI 减 payload；修 HTTP 400 形态（progress.md:3562 遗留项，回收 40s/步） |
| 推理 | **≤1000ms p50** | 1.2-3.2s/步（current.md:48） | ①`prev_same:true` 跳步复用；②动作输出改短结构化 JSON（禁长 reasoning 溢出，max_tokens 提至 ≥2400 防截断 no-op）；③系统提示词冻结为短版本 |
| 动作下发+回执 | **50ms** | RawKey 90ms 半残事件（bridge.ps1:45-50） | SendInput 40B+扫描码（cu-bridge §二.2）+同步 JSON 回执 |
| **合计** | **≤1500ms** | 1200-3200ms，fallback 40s | |

### 4.2 并行/缓存/降采样清单

- **并行 1（抓帧与推理流水）**：动作 N 的下发与观测 N+1 的抓帧并行（桥内部双线程，obs 队列深度 2）。
- **并行 2（帧与真值分头）**：真值 5Hz 常驻独立进程，与抓帧无关；模型请求时 snap 与 truth 读快照同时取。
- **缓存**：`cd_map`（带时间戳老化，pixelbridge.py:2018-2022 模式）、buff/坐标快照常驻；帧哈希表 LRU 4 帧。
- **降采样**：非战斗场景（导航/待机）帧率减半（5Hz→2.5Hz），战斗帧全速——由 `truth.combat` 驱动。
- **测量先行**：把 latency_probe/latency_audit 的方法移植到模型链路——M4 jsonl 已有 `action_input_grace_ms`（current.md:123），补齐 `snap_ms/encode_ms/upload_ms/infer_ms/act_ms` 五段时间戳（§6.3 数据格式），不量就是盲调（latency_probe.py:11 的原文教训）。

---

## 5. 脱困能力：分级脱困动作库

### 5.1 卡死检测（桥侧自动，不等模型醒悟）

```
stuck := (ΔPBPOS < 0.5 单位/2s) 连续 T 秒 且 期间存在 move/turn 类已执行动作
```

- PBPOS 从真值层取（纯视觉 UnitPosition 通道，progress.md:3342 实证 UnitPosition("player") 实时跟踪位移）；
- 判墙用 **turn_w 免疫探针**（current.md:122-123 铁律）：发 turn 45°+W 800ms，位移仍≈0 → 环境死锁（非顶墙）；位移恢复 → 顶墙；
- 检测触发 → 生成 `stuck` 事件（level 1-5）注入下一条观测（§2.2 events）。

### 5.2 分级脱困（事件驱动，逐级升级）

| Level | 动作 | 触发条件 | 执行者 | 桥内校验 |
|---|---|---|---|---|
| L0 观察停顿 | `stop` + wait 2s，清空按队 | stuck level1 | 桥自动 | V1/V5 |
| L1 微调 | turn ±15° + move 600ms ×3 方向 | level1 后 4s 仍卡 | 桥自动（预案脚本） | V1-V5 |
| L2 大转向 | turn ±90°/180° + turn_w 探针判墙 | level2 后 8s 仍卡 | 模型（带事件上下文决策） | V1-V5 |
| L3 跳跃脱困 | jump + forward 组合 | level3 后 15s 仍卡 | 模型 | V1-V5 |
| L4 回城/炉石 | `unstuck{level:4}` → 桥弹白名单确认 → 模型二次 `confirm` 才执行 | level3 后 30s 仍卡 或 HP<20% | 模型确认 | 显式二次确认 + V4（冷却） |
| L5 停机告警 | `stop` 全释放 + 退出循环 + 告警 | level4 后 60s 仍卡 / 连续 3 次 L4 / 客户端 Fatal 对话框 | 桥自动 | 等价 Ctrl+F12 停机（M4 已验证 <4s，progress.md:3540-3545） |

- **每级都留痕**：脱困事件写 jsonl（level/判据/动作/前后 PBPOS），M5 验收按事件统计脱困成功率（§6）。
- 提示词已对症（current.md:48），但提示词只能改策略；本节补的是**感知信号**（stuck 事件）与**执行预案**（L0-L1 不占模型步）。

---

## 6. 评测集：M5 验收设计（严于 M4）

### 6.1 M4 基线（验收方法，current.md:98-101）

M4 =「管线通」级：hangrun_m4*.jsonl 步数>0 / fallback 比例有账 / PBPOS 位移 / Ctrl+F12 可停 + 用户视觉确认（progress.md:3555-3563）。它验收的是**链路活着**，不是**玩得好**。

### 6.2 M5 三层指标

| 维度 | 指标 | 目标（首版） |
|---|---|---|
| 场景成功率 | 5 类脚本化场景各跑 N=5，通过率 | 每类 ≥60%（走廊 100% 起步） |
| 连续时长 | 无人工干预连续运行 | ≥10 分钟；期间 crash=0、L5 停机=0 |
| 步延迟 | obs→receipt 全段 p50 | ≤1500ms；p90 ≤3000ms |
| 脱困 | stuck 事件后 60s 内自主恢复率 | ≥70%（L0-L2 解决 ≥80% 的事件） |
| 合规 | 非法动作被桥拒绝后模型行为 | 0 次重试透传（收拒码后改道） |

**场景集（脚本化，坐标取 PBPOS 真值）**：①`corridor_walk` 直廊 30 单位；②`slalom` 绕障 3 折线；③`goto_point` 到点导航（半径 8 单位）；④`combat_one` 战斗一轮（auto 快脑负责，模型只开怪/拾取）；⑤`stuck_recover` 人为置墙观察脱困分级。每场景独立 seed 可重放。

### 6.3 评测数据格式

场景定义（scenario.json）：

```jsonc
{"scenario":"corridor_walk","seed":7,
 "start":[2297.3,-5353.6],"goal":[2320.0,-5370.0],"radius":8.0,
 "timeout_s":180,"max_steps":120,
 "checks":[{"type":"arrival"},{"type":"no_hp_loss"},
           {"type":"no_stuck_gt","s":20},{"type":"latency_p50_lt","ms":1500}]}
```

步级记录（run jsonl，在 M4 hangrun 格式上增列，兼容 current.md:123 的 action_input_grace_ms 判读）：

```jsonc
{"ts":1790000000.1,"scenario":"corridor_walk","step":17,
 "stage_ms":{"snap":71,"encode":18,"truth":4,"upload":131,"infer":905,"act":41},
 "pos":[2298.9,-5355.6],"combat":false,
 "action":{"intent":"move","args":{"dir":"forward","dur_ms":800},"id":"a_0042"},
 "receipt":{"ok":true,"code":"OK","bridge_ms":46},
 "result":"moved_1.7u"}
```

汇总（report.json）：`{scenario, runs, success, success_rate, step_latency_p50_ms, continuous_min, stuck_events, unstuck_ok, crashes, exit_code}`。exit code 契约照抄 acceptance.md §0（0 绿/1 阻断/2 环境不适用须显式声明/3 runner 故障）；验收器接入 acceptance.md 采集/解码两层门禁（capture-check 前置）。

### 6.4 结果面向人

跑完把脱敏 report 回帖到协作中心任务帖（魔兽协作中心.html:7 的认领/复核流程；:9 的「移除账号、密钥、私人路径和原始日志」去敏铁律；:23 的脱敏草稿生成路径）。

---

## 7. 与 auto 循环的关系：慢脑 × 快脑仲裁边界

### 7.1 分工原则

- **快脑（pixelbridge auto / keeper）**管毫秒级战斗循环：GCD/DoT upkeep/补 buff/斩杀灭。其门控全部以游戏真值格为准（skillmask/gcdleft/DOTSECS，pixelbridge.py:2156-2166、2295-2358），反应延迟 0.2s 一拍——模型 1.5s/步绝不能插手这个频段。
- **慢脑（模型）**管秒级以上的语义决策：去哪、打谁、任务、异常恢复、脱困 L2 以上。

### 7.2 仲裁边界表

| 状态 | 决策者 | 判据（真值层） | keymux prio（keymux-unify.md §1） |
|---|---|---|---|
| 战斗中（combat=true 且 tgtexist） | **auto 快脑** | truth.combat / skillmask 有效 | 1（combat） |
| 脱战补 buff | auto_buff / keeper | 缺位码/BUFFMISS | 2（buff） |
| 导航/寻路/任务/拾取 | **模型慢脑** | combat=false 且无 stuck | 3（bridge/model） |
| 异常（stuck/掉线/CAL_MISSING/无怪/低血） | 模型 | events 注入 | 3；L4 以上需二次确认 |
| AH/真钱会话 | AHDriver 独占 | keymux-unify §0 ③ | 0（独占，hb 心跳） |
| 模型申请战斗接管 | 模型（默认无） | 需显式 `takeover{scope:"combat"}` 且快脑已无目标 10s | 临时 1，用毕 `yield` |

### 7.3 落位机制

1. **发键闸口统一**：模型桥与 auto 同走 keymux v2 注册表（keymux-unify.md §1 schema：chan/prio/purpose/window）。桥每次注入前 `free()`、后 `stamp()`（补 cu-bridge C5 缺口；tools_keymux.py:52-68 是 v1 协议基线）。战斗中 auto 持 prio1 高频 stamp → 模型 cast 类动作天然被 KEYMUX_BUSY 拒，**用互斥层实现「战斗不让模型插手」，不需要额外协议**。
2. **快脑不感知模型**：auto 现状「只 stamp 不 free」（pixelbridge.py:1649-1659 注释：有 gcdleft 真值门即天然避让）——保持不动，v2 不合并两套配方（keymux-unify.md §9 裁决）。
3. **状态机**：`OBSERVE(auto 主导) ⇄ TAKEOVER(model)`。切换只由事件触发：stuck/无怪可打/任务完成 → takeover；combat=true 或模型 60s 无决策 → yield 回 auto。切换事件写双端 jsonl，评测按「仲裁抖动次数」计（≤2 次/分钟）。
4. **停机总闸**：End 紧急停止语义（pixelbridge.py:2026-2029）对模型桥同样生效；L5 停机与 Ctrl+F12 是两把独立钥匙，谁先到谁生效。

---

## 8. 落地顺序（建议里程碑）

- **M5.0（依赖项，非本文范围）**：bridge v2 按 cu-bridge.md 落地（C1-C10 全修）+ keymux v2（keymux-unify.md）+ acceptance.md 门禁接入。
- **M5.1 观测协议**：真值层 5Hz 进程（复用 decode_screen/parse_cdmux/dotsecs_left/PBPOS）+ wow.obs.v1 + 帧哈希跳步。验收：obs 消息 95 分位新鲜度 <200ms，gaps 误报率 <1%。
- **M5.2 动作收紧**：wow.act.v1 + 校验矩阵 V1-V7 + 回执账本。验收：acceptance.md 风格的故障注入孪生测试（注入 NOT_FOREGROUND 必红）。
- **M5.3 延迟达标**：ROI/JPEG/流水并行/修 HTTP 400。验收：步延迟 p50 ≤1.5s 连续 30 分钟。
- **M5.4 脱困库**：stuck 检测 + L0-L5。验收：人为置墙 10 次，自主恢复 ≥7 次。
- **M5.5 M5 验收**：§6 全量场景集跑通 + 脱敏回帖协作中心。

## 9. 开放问题与复核记录

- **开放 1**：PBPOS 坐标精度/朝向通道（facing_deg）是否稳定可得，需一次实弹标定（M4 只用了位移，没标朝向）。
- **开放 2**：HTTP 400 "unsupported JSON type" 的具体触发形态未定案（progress.md:3562 遗留），修前先抓 fallback 真/假步的 content 结构对比。
- **开放 3**：纯后台输入仍是死路（progress.md 17:5x 段四路全灭）；本文方案默认**前台纪律模式**（current.md:49「M4 前台制=现役」），VM 隔离（M5-B 路线）另立项。
- **复核记录（2026-12-27 23:3x，对照恢复件）**：current.md:41-48/98-101/121-123 与 latency_goal.md:10-31 逐行核对**一致**；progress.md 按恢复件校正为 :3342/:3362/:3519-3527/:3538-3545/:3555-3562/:3566；bridge.ps1/pixelbridge.py/tools_keymux.py:52-68/CD_CHANNEL_SPEC.md:16-38/协作中心 :5-9,:23 均一致。**docs_系统体检-20261129.md 尚未恢复**（wow_src 现 33/51 文件），涉体检处一律按节号（§2.3/§2.4/§5）引用，恢复后可补行号。
