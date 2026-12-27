> STATUS: DESIGN-SNAPSHOT(2026-12-27 · 基于 main@a38d373 · 现役状态以 tools/README.md + .longtask/current.md 为准)
> OWNER: tuantuan0218
> DATE: 2026-12-27

# keymux v2 统一互斥设计 —— 发键注册表（2026-12-27）

定位：**本层只管"谁此刻有资格向 OS 注入按键"，不管"该按哪个键"**。
单槽 (pid,t) → 多进程多通道注册表；战斗 GCD 让路、聊天框污染闸、AH 真钱独占窗
三类语义分级；纯视觉真值；协调层永远不许拖垮主流程（继承 v1 静默失败原则）。

## 0. 现状事实（读码结论，作为设计依据）

| 发键方 | 通道 | 现互斥状态 | 关键证据 |
|---|---|---|---|
| ① pixelbridge auto | keybd_event 直发前台（默认）/ PostSender(post) | 只 stamp 不 free（gcdleft 游戏真值门）；auto.lock 单实例 | `tap_skill`/`_stamp_press`/`PostSender.tap` |
| ② buff_keeper | 前台 PostMessageW(带扫描码) → 失败 SendInput 兜底 | free()+stamp() 已接，只协调① | `press_char`/`post_char`，keymux.free/stamp |
| ③ AHDriver.lua | 插件 BUY 状态机；配套 python 面 keybd_event+SwitchToThisWindow | 完全互斥外，真钱 | §6.1-3，BUY.ENABLED=true |
| ④ bridge.ps1 | keybd_event+mouse_event+SetForegroundWindow | 完全互斥外 | RawKey/type |
| ⑤ ah_interact(经 ah_session) | keybd_event（hw 默认，post 已证伪仅回退） | 无注册，单发 | `open_ah --open-mode hw` |

三缺口（docs §6.1 原文归纳）：聊天框污染无代码闸；keymux 不覆盖 PostMessage 路径；
AH 真钱链无跨进程协调。§6.1b 前置裁决：PostSender(不传扫描码) vs keeper post_char
(传扫描码) 两配方未合并——**v2 不合并配方，只在闸口统一**（见 §9 不解决清单）。

## 1. 协议 v2：注册表 schema

文件沿用 `tools/keymux.json`（同一文件，向后兼容）。原子写沿用 tmp+os.replace。

```json
{
  "v": 2,
  "entries": [
    {
      "pid": 4242,              // 发键进程
      "chan": "sendinput",      // post | keybd | sendinput | ahk | bridge
      "prio": 0,                // 0=独占 1=战斗 2=补buff 3=工具
      "purpose": "ah-session",  // 机器可判用途：ah-session|combat|buff|rot|bridge
      "t": 1790000000.12,       // 最近一次发键时刻（epoch 秒）；会话条=开始时刻
      "window": 1.4,            // 该条目让路窗秒（默认 1.4=GCD 口径）
      "hb": 1790000002.10,      // 心跳：仅长租约条目（prio0）使用，≤2s 一次
      "tag": "AH F8 open"       // 人类可读备注（ASCII，防 PS5.1 编码坑）
    }
  ],
  "pid": 4242,                  // ★兼容镜像：最近发键者 pid（v1 读者照常工作）
  "t": 1790000000.12            // ★兼容镜像：最近发键时刻
}
```

**两种新鲜度口径**：
- 按键条目（prio1/2/3）：`now - t < window + GRACE(5s)` 为新鲜；
- 会话条目（prio0 独占窗）：`now - hb < HB_TTL(6s)` 为新鲜（崩溃后 ≤6s 自动解锁，
  不会锁满整个 hard_cap）。window 只作 pruner 与人类阅读用。

**写入规则**：每个进程只 upsert 自己那条（按 pid 覆盖），写前顺手 pruner；
read-modify-write 竞态最坏丢别人一条 ≤1 个 stamp 周期，自愈（各方每次发键都重
stamp）；prio0 条目由 owner 每 2s hb 重申，丢失也自愈。**不引入文件锁**——
协调层必须不可能死锁（这是 v1 血训的延伸：协调是账本，不是锁）。

**死进程/过期清理（pruner，任何写者顺手执行）**：
1. `_alive(pid)==False` → 删（探活口径同 v1：OpenProcess QUERY_LIMITED +
   STILL_ACTIVE；探不动当活——宁可多让路）。
2. `now - max(t, hb||0) > window + GRACE`（prio0 用 `>HB_TTL+GRACE`）→ 删。
3. pid 复用误判窗口：stale-t 规则兜底（复用进程也会重新 stamp 或被过期删）。

## 2. 让路语义分级

| prio | 身份 | 让路判定（km_free 语义） |
|---|---|---|
| 0 | AH 真钱会话（ah_session/AHDriver 配套面） | **独占窗**：窗内 1/2/3 全部拒发；owner 自己独走 |
| 1 | pixelbridge auto（战斗轮转） | 只让 prio0；内部照旧 gcdleft 真值门；**不因 prio2/3 让路** |
| 2 | buff_keeper | 让 prio0、prio1（1.4s 窗）+ 聊天闸（硬闸，非让路） |
| 3 | AHK 循环 / bridge.ps1 / 散发 ah_interact | 让 prio0/1/2 + 同级互让（防模型桥与 AHK 互吞） |

判定核心（同 prio 也互让 1.4s，防同级挤兑复发）：

```python
def km_free(prio):                     # → (ok, reason)
    for e in 注册表.entries:
        if e.pid == my_pid: continue
        if not _alive(e.pid): continue                 # 死进程=不存在
        fresh = (now-(e.hb or e.t)) < (HB_TTL if e.prio==0 else e.window+GRACE)
        if not fresh: continue
        if e.prio <  prio: return False, f"yield→{e.purpose}(pid{e.pid})"
        if e.prio == prio and now-e.t < e.window: return False, "peer-spacing"
    return True, ""
```

**pixelbridge 唯一语义变更**：v1 只 stamp 不 free；v2 在 `tap_skill` 发键前加
`km_free(1)`，唯一拦的是 prio0 独占窗（真钱窗口内绝不允许战斗轮转插键；GCD 真值
门看不见 AH UI 活动，这是引入跨进程门的唯一正当理由）。回滚开关
`KEYMUX_V2=0` 即恢复 v1 行为。

## 3. 聊天框污染闸（纯视觉，禁读内存）

keeper 的 `/ , . '` 在聊天框开着时变打字（§6.1-1，keeper 产线停摆根因）。
**真值 A（首选，项目正典通道）**：PixelBridge 插件加 1 格 CHAT——

```lua
-- OnUpdate 0.2s 节流（pcall 包裹，铁律四）：
local eb = ChatEdit_GetActiveWindow()
PB_CHAT:SetText((eb and eb:IsVisible()) and "1" or "0")
```

格位进 CONTRACT 4×3 锚点表（走 `python pixelbridge.py contract` + preflight）。
python 侧复用现役色块读格工具裁格判读——**全程像素，无内存读**（铁律五边界内：
这根本不是读内存，是读屏）。

**真值 B（回退，零插件改动）**：聊天输入框像素特征——输入框开启时聊天区上方
出现描边矩形，取底部固定条带采样亮度/边框模板比对（mss 裁图）。需按分辨率
标定一次，易受 UI 缩放漂移影响，仅作 A 不可用时回退。

**闸逻辑**（进 keymux v2，所有"开了框会变打字"的发键方共用一处）：

```python
def km_chat_gate():                    # → (ok, reason)
    v, ts = _read_chat_cell()          # A：色块 1/0
    if v is not None and now-ts < CHAT_TTL(1.0s): return v=="0", "cell"
    v2 = _pixel_editbox_present()      # B：像素特征
    if v2 is not None: return (not v2), "pixel"
    _unknown_streak += 1
    return False, "truth-unavailable"  # fail-closed（宁不补不被污染）；
                                       # 连续 ≥3 次未知 → log 提示真值链断
```

失败口径：读不到真值 → **fail-closed 跳发**（keeper 单键 180s CD，漏一轮代价
远小于污染事故）；`KEYMUX_CHAT_FAIL_OPEN=1` 可翻转为 fail-open 应急。
**接线点**：keeper `press_char` 前、bridge.ps1 `type`/`key` 前（字母数字同样
污染）、任何直投 `/ , . '` 的路径。闸在 keymux 层实现一次，各方调用，不再各写
一份（§6.1b 教训：配方不合并，闸必须合并）。

## 4. AHDriver.lua 接入路径（结论）

**边界（不可逾越，设计前提）**：插件在 Lua 沙箱内，`io` 禁用 → **AHDriver 自身
永远进不了注册表**，任何"让 Lua 写 keymux.json/读文件"的方案直接排除。

**方案（定案）：python 侧代理 stamp，AH 会话编排器为独占窗唯一 owner**。
理由：AH 链对 OS 输入面的全部触点都在 python 侧（开窗 F8=keybd_event、关窗
ESC、AHDriver 配套面的 keybd_event+SwitchToThisWindow）；把互斥装在这些触点上
= 装在链的根部，插件内状态机自决部分（扫描→PlaceBid 等 UI/API 内部动作）不产生
OS 按键，与其它发键方**在 OS 层本来就无冲突**，无需也无法注册。

```python
# tools/ah_session.py 改造（--once 主路径）：
with keymux.ExclusiveSession(purpose="ah-session",
                             hard_cap=args.timeout + READY_GRACE) as ses:
    open_ah(...)            # 内部每键 km_stamp(chan='keybd', prio=0, purpose='ah-open')
    wait_and_monitor(...)   # ses 心跳线程每 2s 刷 hb
    close_ah(...)           # ESC；异常/超时 finally 必然 end()（否则等 HB_TTL 兜底）
```

配套面（AHDriver 的 keybd_event+SwitchToThisWindow 执行体）同样改造：每次动作
前 `km_free(0)`（同级独占自检），动作后 `km_stamp(chan='keybd', prio=0,
purpose='ah-buy', window=2.0)`。**SwitchToThisWindow 抢焦点动作必须经此进程**
——焦点抢占是 AH 链对其它发键方唯一的隐性破坏（把游戏切前台会吞 keeper 前台
门），因此它被收编进独占窗语义。

**视觉侧协调只作确认，不作互斥**：开窗前截图确认 AH 面板未开（防重复 F8）、
关窗后确认面板已关（ESC 可能先关聊天框——关窗循环：投 ESC→截图验→未关再投
一次，上限 2 次）。真值用现役 bridge.ps1 snap / PrintWindow 截图链，不新增
通道。若未来出现"插件完全自发购买且 python 配套面不在跑"的形态：其 UI 内部动作
无 OS 键冲突，属可接受裸奔面，在 CONTRACT 记一条边界即可，不为它造通道。

## 5. bridge.ps1 / AHK 接入

### 5.1 bridge.ps1（PS 原生最小实现，推荐；type/key/click 前调用）

```powershell
$KM = Join-Path $PSScriptRoot 'keymux.json'
function Kmux-Free([int]$prio=3) {
    try { $reg = Get-Content $KM -Raw -Encoding UTF8 | ConvertFrom-Json } catch { return $true }
    if (-not $reg.entries) { return $true }
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    foreach ($e in $reg.entries) {
        if ($e.pid -eq $PID) { continue }
        if ($e.prio -lt $prio -or $e.prio -eq $prio) {
            $fresh = if ($e.prio -eq 0) { ($now - [double]$e.hb) -lt 6 }
                     else { ($now - [double]$e.t) -lt ([double]$e.window + 5) }
            if ($fresh) { return $false }
        }
    }
    return $true
}
function Kmux-Stamp([string]$chan='keybd',[int]$prio=3,[string]$purpose='bridge',[double]$window=1.4){
    $reg=$null; try { $reg = Get-Content $KM -Raw -Encoding UTF8 | ConvertFrom-Json } catch {}
    if (-not $reg) { $reg = [pscustomobject]@{v=2; entries=@(); pid=$PID; t=0.0} }
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $kept = @($reg.entries | Where-Object { $_.pid -ne $PID -and $_.pid -gt 0 })
    $me = [pscustomobject]@{pid=$PID; chan=$chan; prio=$prio; purpose=$purpose;
                            t=$now; window=$window; hb=$null; tag=''}
    $reg.entries = @($kept) + @($me); $reg.pid=$PID; $reg.t=$now   # 兼容镜像同步
    $tmp = "$KM.tmp"; [IO.File]::WriteAllText($tmp, ($reg | ConvertTo-Json -Depth 6 -Compress))
    Move-Item -Force $tmp $KM
}
# 调用点：'key'/'type'/'click' 分支开头：if (-not (Kmux-Free 3)) { Write-Output 'YIELDED'; exit 0 }
#         成功后 Kmux-Stamp -purpose bridge（type 记 chan='keybd'）
```

坑位提醒：① PS5.1 `Out-File` 默认 UTF-16 → 必须 `[IO.File]::WriteAllText`
（UTF-8 无 BOM），tag 保持 ASCII；② 每次调用 ~50-150ms，模型桥动作秒级节奏
可接受；若未来要亚 50ms 节奏，改经 python 包装（kmcli），现阶段不必。
桥的 `type` 命令（Enter+文本+Enter）除互斥外**必须过聊天闸**（经 kmcli
`chat` 子命令查闸，exit code 语义）。

### 5.2 AHK 循环（骨架/KeyRepeat）

不做 AHK 原生 JSON 解析（重复实现易漂）。统一走 `tools/kmcli.py`：

```
kmcli free  --prio 3        # exit 0=可发 1=让路 2=闸闭
kmcli stamp --chan ahk --prio 3 --purpose rot --window 1.4
kmcli chat                  # exit 0=聊天框关 1=开/未知
kmcli session-begin/hb/end  # 独占窗（备用，正常只有 ah_session 用）
```

KeyRepeat 高频连发：**启停时各 stamp 一次**（purpose='keyrepeat'，window=连发
期间），不在每次重按里写文件。暗牧骨架循环（秒级）：每次出手前 free、出手后
stamp。kmcli 进程启动 ~150-250ms，秒级循环可承受。

## 6. 死锁/饿死防护

**构造性无死锁**：注册表是账本非锁，无任何进程持有"锁"过夜；新鲜度全靠
t/hb/lease 自然过期。唯一循环等待形态（A 等 B 让、B 等 A 让）不存在——
km_free 只读不阻塞，等待由调用方轮询实现。

**等待上限与降级（km_wait_free）**：

```python
def km_wait_free(prio, timeout=2.0, poll=0.2):
    ddl = now + timeout
    while now < ddl:
        ok, why = km_free(prio)
        if ok: return True, why
        sleep(poll)
    # 超时降级策略（分级，写 keymux.log 一行账：ts/pid/prio/decision/blocker）
    blocker_exclusive = 刚才 blocker.prio == 0
    if blocker_exclusive:
        return False, "refuse-exclusive"      # 真钱窗内绝不直发，硬拒
    if 连续拒发次数 >= ({2: 3, 3: 2}[prio]):
        log("DEGRADE direct-send")
        return True, "degraded"               # 防饿死逃生口（仅非独占阻塞）
    return False, "refuse-timeout"            # 默认拒发+记账，下轮重试
```

- keeper 现役循环天然是轮询重试（SCAN_INTERVAL），v2 只把"让路"升级为
  "带账本的让路"；裸奔事故（友善目标门误伤 15 连跳）证明 keeper 长期拒发
  不可接受 → 非独占阻塞连续 3 次后降级直发，独占窗内无逃生口。
- 独占窗自身防"忘关"：hard_cap 硬顶（timeout+宽限）+ finally end() +
  hb 过期自动失效三层兜底；owner 崩溃最坏锁 6s（HB_TTL）而非 300s。
- 日志：`tools/keymux.log` append-only 单行 JSON，写失败静默（协调层不许
  拖垮主流程，同 v1 原则）。仅记拒绝/降级/会话起止，正常 stamp 不记（防刷）。

## 7. 各方改造清单

| 方 | 文件 | 改造点 | 量级 |
|---|---|---|---|
| keymux 本体 | tools/keymux.py | 单槽→注册表：`km_free/km_stamp/km_chat_gate/km_wait_free/ExclusiveSession/kmcli`；v1 `free()/stamp()` 保留为兼容壳 | 核心，~250 行 |
| ① pixelbridge | pixelbridge.py | `_stamp_press`→`km_stamp(chan=SEND_MODE 映射, prio=1, purpose='combat')`；`tap_skill` 发键前加 `km_free(1)`（只拦 prio0）；PostSender.tap 同样包装 | 3 处，~15 行 |
| ② keeper | tools/buff_keeper.py | `press_char` 前加 `km_chat_gate()` + `km_wait_free(2, timeout=1.0)`；stamp 加 chan/prio 标签；降级直发逻辑替换现"让路稍后重试"分支 | 2 处，~25 行 |
| ③ AHDriver 链 | tools/ah_session.py + AHDriver 配套面 | ExclusiveSession 包 --once 主路径；配套面每键 stamp+free；关窗 ESC 后截图验证循环 | ~40 行 |
| ③ 插件 | PixelBridge(游戏内) | 加 CHAT 格（0.2s 节流，pcall 包裹）；CONTRACT 格表+contract 自检+preflight 项 | ~10 行 Lua |
| ④ bridge.ps1 | tools/bridge/bridge.ps1 | Kmux-Free/Kmux-Stamp 函数 + 三分支接线 + type 走 kmcli chat 闸 | ~40 行 PS |
| ⑤ ah_interact | tools/ah_interact.py | send_key 成功后 `km_stamp(chan='keybd', prio=按调用方, purpose='ah-open')`——prio 由 ah_session 传入（会话内 0，散用 3） | ~8 行 |
| AHK | tools/ahk_* | 启停 stamp + 出手前 kmcli free | ~15 行 |

**聊天闸真值链依赖**：真值 A 依赖插件 CHAT 格上线；上线前 keeper 用真值 B
（像素特征）先顶，插件格上线后自动切 A。两真值独立实现、同一闸口消费。

## 8. 迁移路径与回滚

- **Phase 0（零行为变更）**：keymux.py v2 落地，兼容镜像保证 v1 语义
  `free()/stamp()` 完全不变——①②不改一行即获得 v2 文件格式。回归：
  keymux 自测（写读/竞态 10 进程并发 stamp/pruner/探活）。
- **Phase 1（闸与标签）**：②接聊天闸+降级策略；①加 prio 标签与 prio0 拦截。
  回归：keeper 离线 dry（无游戏路径）+ 色块合成帧测闸。
- **Phase 2（AH 独占窗）**：③⑤接线；CONTRACT 铁律五附录记"SwitchToThisWindow
  收编进独占窗"一条；插件 CHAT 格实弹验收（开/关聊天框各测 10 次）。
- **Phase 3（外围）**：④bridge.ps1、AHK、kmcli 全量接。
- **回滚**：git revert keymux.py→v1（文件向后兼容，回滚后 v2 残留字段被 v1
  忽略，无脏状态）；`KEYMUX_V2=0` / `KEYMUX_CHAT_FAIL_OPEN=1` 两个运行时开关
  可不停机降级；独占窗出现异常锁死时人工 `kmcli session-end --pid <pid>` 清条。

## 9. 明确不解决什么

1. **按键优先权的正确性**：哪个键"应该"按是决策层（PBRotate/keeper 策略）的事，
   本层只做 OS 注入面的时序互斥；决策错了 keymux 照发。
2. **PostMessage 配方合并**：PostSender(不传扫描码) vs post_char(传扫描码)
   二选一的裁决是 §6.1b 的独立前置项，本层不合并配方，只在闸口统一。
3. **服务器侧行为**（排队/GCD/键吞由服务器裁决）、**焦点全局抢占的根除**
   （SwitchToThisWindow 收编进独占窗即止，不做焦点仲裁器）。
4. **跨机/多开**：单机单游戏进程假设；多角色多客户端协调不在本层。
5. **AHK 内部 hotkey 线程互斥**：AHK 进程对注册表只算一个条目，其内部
   SetTimer/线程间去重归 AHK 脚本自己。
6. **真值链自身的可靠性**：聊天闸像素真值读不到时的根因排查（格位漂移、
   截图链失效）属 pixelbridge 读格体系，本层只 fail-closed 并记账。
