# WoW 自动补 Buff 系统 · 交接文档

> 2026-11-29 00:35 定稿 · 全部实弹验证 · 当前正在运行

---

## 一、系统现状（一句话）

**非视觉读内存判定 buff 存在性与精确剩余秒，掉落后 300ms 内自动补回，永不依赖截图。**

当前实时输出（证据）：

```
神圣之灵  2319s / 3600s  (施法id=14818, serial=2949159)
心灵之火   348s /  600s  (施法id=1006,  serial=2949167)
真言术：韧 2343s / 3600s  (施法id=2791,  serial=2949167)
reader age=11ms  stale=False
```

---

## 二、三个进程（都在跑，缺一不可）

| 进程 | 作用 | 关键参数 |
|---|---|---|
| `tools/aura_reader_v12.py` | 读游戏内存，写 `aura_data.json` | 25ms 刷新，后台 90s 全堆扫 |
| `tools/buff_keeper.py 1e18` | 守 JSON，缺了就发键 | 50ms 轮询，GCD 1.6s |
| `tools/auto_recover.py 30` | 游戏崩溃自动拉起 | 30s 探活 |

启动命令：

```bash
cd /d/tdsh/wow
python -u tools/aura_reader_v12.py > tools/aura_reader_v12.log 2>&1 &
python -u tools/buff_keeper.py 1e18 > tools/_keeper_si.log 2>&1 &
python tools/auto_recover.py 30 &
```

---

## 三、核心原理

### 3.1 怎么判断 buff 在不在（不依赖图像）

直接 `ReadProcessMemory` 扫游戏进程堆内存，找 32B 记录：

| 字段 | 偏移（相对 dur） | 值 |
|---|---|---|
| **施法 spellId** | `dur - 0x0C` | 1006=心火 / 14818=神圣之灵 / 2791=韧 |
| dur_ms | `+0x00` | 600000 心火 / 3600000 灵·韧 |
| **end_tick** | `+0x04` | GetTickCount，递减即活 |
| **状态位** | `+0x08` | **== 1** 才是真记录（假记录是 7） |
| **serial** | `+0x0C` | 真记录集群 [2.8M, 4.0M] |

判定：找到记录 + `end_tick > now` + 施法 id 在表里 + dur 匹配 → **在场**。
剩余秒 = `end_tick - GetTickCount()`。

### 3.2 怎么补

`SendInput` 硬件级发键（`/`=心火、`,`=灵、`.`=韧）。
施法后 reader 在 200ms 内看到新记录，确认成功。

---

## 四、关键参数（2026-11-29 定稿）

```python
GCD = 1.6                # 按键间隔（游戏全局冷却 1.5s + 余量）
SCAN_INTERVAL = 0.05     # keeper 轮询
BUFF_DUR = {8914:600, 2791:3600, 19852:3600}
REFRESH_RATIO = 0.20     # 剩 20% 时长 → 例行刷新（心火 120s）
URGENT_RATIO = 0.15      # 剩 15% → 抢焦点紧急续（心火 90s）
```

**为什么 GCD 是 1.6 秒而不是毫秒级**：游戏施法有约 1.5 秒全局冷却，按键太快会被吞。
（踩过：设成 50ms 时，三个 buff 同时缺只成功第一个，后两个失败退避 30 秒，用户体感「等半分钟」。）

---

## 五、性能实测

| 环节 | 实测值 |
|---|---|
| reader 刷新 | 25.5 ms 中位（38 Hz） |
| keeper 检测 | 50 ms |
| SendInput 发键 | 6-8 ms |
| **检测真缺失** | **50 ms** |
| **补挂完成** | **295 ms** |
| 游戏不在前台 | +350~600 ms（Windows `SetForegroundWindow` 内核开销，无法优化） |

---

## 六、踩过的坑（都是实弹血泪）

### 6.1 最大误判：以为客户端拦截发键

`INPUT` 结构体在 x64 必须 **40 字节**（`type` + `union{MOUSEINPUT/KEYBDINPUT/HARDWAREINPUT}`）。
我原来只写了 32 字节 → `SendInput` **返回 0 且不报错，一个键都没发出去**。

因此连续几轮误判「客户端拦截合成按键」，还差点去上内核驱动方案。
真相：通道一直好的，是我的结构体错了。
**教训：判定外部限制前，先排除自己的实现 bug；SendInput 必须检查返回值。**

### 6.2 reader 判据随进程重启漂移

v11 判据（`u5@+0x14`）是对 pid 45636 考古的。连环崩溃重启后字段位置漂移到 `+0x08`，
全堆扫只找到 7.7 小时前的过期尸体，活记录零命中 → reader 完全失明。

**定位法（可复用）**：
1. 全内存按 4B 步长搜 `dur=600000`（心火唯一稳定指纹，其 sid 家族会变）
2. 校验 `dur+4` 是未来时间戳
3. 前后 dump 找施法 id / 状态位 / serial

### 6.3 5 秒失联宽限让真缺失迟报

为防「点掉一个 buff 时池重建导致误判全没」加了 `GRACE=5.0` 秒，
代价是真点掉也要等 5 秒。实测 `5116ms` 才上报。

**改法**：不用时间宽限，改「扫不到立刻 ±2MB 复核（13ms）」——
搬家能找回，真没了立刻上报。检测降到 **50ms**。

### 6.4 sweep 线程无 sleep 连轴转

后台全堆扫的 `while True` 里扫完立刻再扫，全程霸占 GIL，主循环 25ms 被拖到 64ms（最大 102ms）。
加 `sleep(SWEEP_EVERY/2)` 后恢复 25ms。

### 6.5 改多返回值函数必须全量检查返回点

`read_state` 从 2 值改 3 值时漏改了一处调用点，keeper 走进确认循环立刻 `ValueError` 崩死。
后来改 4 值又漏了 except 分支。**教训：改签名后 grep 所有 `return` 和所有调用处。**

### 6.6 调度饿死（用户发现）

按 `ORDER` 顺序取第一个可补的键，一次尝试 17s、失败退避 30s → 排头的心火总比
「轮到排尾的韧」先到期，**韧 25 分钟一次没补过**。改为游标轮转。

---

## 七、排查工具

| 工具 | 用途 |
|---|---|
| `tools/_test_fire_latency.py` | **主动测延迟**：改心火 end_tick 为过期，测 reader 多久报缺失、keeper 多久补上 |
| `tools/_diagnose_reader.py` | 全堆扫漏斗计数（sid命中→u5→dur→end窗），判断判据是否失效 |
| `tools/_hunt_fire.py` | 用 dur=600000 指纹全内存搜心火记录 |
| `tools/find_closures.py` | gt 走查拿 Lua 闭包地址 |
| `tools/send_key.py` | SendInput 发键工具（selftest 可自检结构体） |

---

## 八、已知限制 / 待改进

1. **抢焦点 350-600ms** —— Windows 内核行为，用户不在游戏前台时不可避免
2. **`/run` 命令被客户端拦截** —— 与发键无关的独立限制，所以补 buff 只用技能键
3. **灵/韧 按 20% 比例算需剩 720s 才刷** —— 若觉得勤可调低 `REFRESH_RATIO`
4. **游戏热更后判据可能再次漂移** —— 用 `_diagnose_reader.py` 的漏斗计数快速判断；
   若 `sid_hit` 有值但 `endwin=0`，就是布局变了，重跑 `_hunt_fire.py` 考古

---

## 九、提交历史（本会话）

```
377fc6e 刷新改为按剩余比例（20%/15%）
813d8c2 去掉 reader 的 5 秒失联宽限 → 真缺失检测 5116ms 降到 50ms
a57552a 三 buff 参数统一 + 修复例行刷新被跳过后掉档
cc09af8 削减发键路径的无效 sleep（press 63ms → 6ms）
aa8c033 修复 sweep 线程无间隔地连轴转，霸占 GIL 拖慢主循环
b2be29f 修复紧急续期被 KEY_CD 挡住 + 重复补挂
7cf6428 毫秒级响应：reader 25ms / keeper 50ms
faf229d 修复 read_state 三返回值漏改的调用点（会 ValueError 崩死）
d98dbf4 紧急续期：快到期也抢焦点续，不等它掉
3e9ee16 焦点不打扰：补完键立即还原用户原窗口
8887a58 审查修复：崩溃失明、投递失败误记成功、冷启动死锁
c5bbfb1 自动补 buff 打通：SendInput 发键 + reader v12 失联复核
f05f665 aura_reader v12：新记录布局考古
7078f5f 修复 buff_keeper 调度饿死
```

---

## 十、接手第一件事

```bash
# 1. 确认三个进程在
wmic process where "name='python.exe'" get ProcessId,CommandLine | grep -E "aura_reader|buff_keeper|auto_recover"

# 2. 看 reader 是否健康（age 应 < 100ms）
python -c "import json,time; d=json.load(open('tools/aura_data.json',encoding='utf-8')); print('age=%.0fms'%((time.time()-d['ts'])*1000), d.get('auras'))"

# 3. 测一次真实延迟
python tools/_test_fire_latency.py
```

若 reader 报 `stale: true` 或 auras 空但游戏里明明有 buff → 判据漂移，见 §6.2 重考古。
