# CLIENT_BYPASS_STACK — 绕过游戏客户端防护的四通道架构

> 目标客户端：Wow.exe（Anniversary，x64，1.60.1.71139；70959 已历史化）
> 范式：**零 DLL、零远程线程、零 .text 写**。执行由游戏自己发起，外部只做"闪修"。
>
> | 通道 | 方向 | 组件 | 一句话 |
> |---|---|---|---|
> | 写 | 驱动游戏 | `unlocker.py` + `tools/flash_tap.py` | shellcode"偷梁换柱"，任意 Lua 注入 |
> | 读 | 读取游戏 | `tools/luaenv.py` + `tools/pbread.py` | 直读进程内存，按名读 _G 全局 |
> | 输入 | 驱动游戏 | `tools/wininput.py` + `buff_keeper.press_char` | PostMessage 前台直投 + SendInput 兜底 |
> | 韧性 | 保活 | `tools/auto_recover.py` + `launch_game_safe.py` + `_drive_login.py` | 崩溃自动重启 + 盲驱进世界 + 重挂 tap（★launch_game_safe 到选人界面需手动 pin.exe --any <pid>；旧 relaunch_game.py 已删=出生挂 pin 崩溃根因） |

---

## 0. 敌情：客户端防护面（每条通道绕的到底是什么）

写这套架构之前先列清楚对面有什么。以下全部来自项目实测定案（crash 报告 + e2e 实验，
详见 `HANDOFF-wow-解锁器-会话七/八.md`、`flash_tap_report.md`、`crash_41552_analysis.md`）：

1. **令牌守卫**（rva 0x42c2630 @70959）：拦截一切"非游戏发起"的 `precallC`。
   外部嵌套 `luaD_call` 不继承令牌——e2e 实证 stage=0xc div-trap。
   ⇒ **唯一合法执行上下文 = 游戏自己发起的调用帧**。
2. **MEM_IMAGE 写保护**：`.text` 与 `.rdata` 全区 `PAGE_EXECUTE_READ`，
   `NtProtect` / `VirtualProtectEx` / `WriteProcessMemory` 一律 `0xC0000045` 硬拒。
   ⇒ 内联 hook、trampoline、直接 patch 指令 = 死刑。
3. **多态引擎**：对 `.data` 槽位秒级清零（slot wipe）——写进去的槽会被抹掉。
   ⇒ 挂上去的跳板必须**幂等重挂**，且选冷槽（cold slot）降低被抹概率。
4. **周期检测器**：扫描 c.f 指针是否被改。 ⇒ patch 窗口必须毫秒~秒级（"闪修"由来）。
5. **调用点校验 trap**：核心 API（GetGameTime/UnitHealth 等）体内有混淆控制流里的
   div-trap（70959 实证 rva 0x1D61CF9），校验调用点来源页。
   外来页直调必炸（Security Crash 340, INT_DIVIDE_BY_ZERO）。
   ⇒ 这类 API 是**禁飞靶**，白名单内才行（`wowtap_precheck.py`）。
6. **安全上下文 gate**：`[L+0xE0]+0` 非 0 即静默 bail（实测 0x1a89cd9）。
   ⇒ 换柱调用期间必须临时清零、返回前还原。
7. **Secure 路径帧**：宏执行链（MacroExecutionManager→SendText→strfind）的 strfind 帧
   被偷即触发游戏安全完整性自杀（两个 boot 实证 Security Crash）。
   ⇒ shellcode 必须**哨兵过滤**，只偷 FlashTapDriver 驱动的帧。
8. **消息级输入过滤**：后台 PostMessage 投递成功但游戏不执行（2026-11-29 实测勘误）。
   ⇒ 后台发键此路不通，改前台纪律（见 §3）。
9. **Build 漂移**：客户端自动更新（70959→71139）后全部 rva 漂移。
   ⇒ 一切锚点从 `build_anchors.json` 按当前 exe FileVersion 动态取，缺项 = 拒跑。
10. **Secret 机制**：机密值（SetText 渲染）在截屏 OCR 通道被遮蔽。
    ⇒ 这正是读通道直走内存的理由之一（见 §2）。

---

## 1. 写通道：unlocker 任意 Lua 注入（flash_tap 偷梁换柱）

### 1.1 核心思想

不创建线程、不写代码段、不嵌套 Lua 调用。让**游戏自己的 precallC 分发**走进我们的
shellcode，然后把这次"已盖章"的 CallInfo 的 func 槽**偷梁换柱**成想调的目标闭包，
直调其 c.f，eax 原样返回 precall，poscall 正常收算。

为什么这样能过令牌守卫：守卫拦的是"非游戏发起"的调用；偷梁换柱复用的是**本次游戏自己
发起的调用**的 CallInfo——令牌天然在场。

### 1.2 挂载链路（arm）

```
tap_closure+0x30 (c.f)  →  gadget1 (.text 内 FF 25 jmp [slot1])  →  [slot1] (.data 冷槽)  →  shellcode 页
```

- **code page**：`VirtualAllocEx(0x1000, RWX)`。shellcode 在页内偏移 0，
  cmd block 在 +0x400（531B 超 0x200 界后后移），假闭包 +0x500，假 TString +0x600。
  **刻意不 VirtualFreeEx**：call 窗口内页上有执行帧，释放即踩页 AV；泄漏 4KB/会话，接受。
- **gadget1**：在 `.text` 里扫 `FF 25`（`jmp [rip+disp]`）指令找现成跳板，
  要求 `disp` 解引用后正好落在 slot1——即利用代码段**已有的**间接跳转，绕开 .text 写保护。
- **slot1**：`.data` 冷槽群（选点经 cold_slot_scan 定案：watch 零变化）。
  多态引擎会秒级清零 → 每次 call 前**幂等重挂**。
- **tap_closure 选点**：活跃度探测——gt 全表 C 闭包批量挂 counter，
  0.4s 读增量，选命中最大的 strfind 副本（自环/计数异常者跳过）。
  arm 终态：`closure+0x30 → gadget1`，`slot1 → code_page`，orig_cf 存 cmd block。

### 1.3 shellcode 流程（v4.7，`build_shellcode_v4`）

```
入口(rcx=L，strfind c.f 约定)
  ├─ 哨兵校验：ci->func 的 arg1.tt 低 nibble==4（TString）且
  │   arg1.value+0x20 前 8 字节 == 'PbTap5v4'？
  │   否 → .pass：尾跳原 c.f（透传，不读不写 CallInfo）★防 Security Crash
  ├─ counter++ → flag? → target?（无命令/无目标均透传）
  ├─ 清 flag；保存原 func TValue(24B) + arg1/arg2 槽到 cmd block
  ├─ 偷梁换柱：ci->func.value = target closure
  │   参数按 argmode：
  │     0 = number 双参（arg1=number, arg2=nil）
  │     1 = keep 原参槽不动
  │     2 = zero 无参（top = func+0x18）
  │     3 = string 单参（arg1=TString*，tt=0x44=4|64 官方可收集编码，top=func+0x30）
  │       ★单参必须重设 top：否则 lua_gettop=2，严格校验型 API 会
  │         argerror → longjmp → 杀死哨兵帧（2026-11-25 实测）
  ├─ 安全上下文伪造：[L+0xE0] 的 [sec+0] 清零（gate 关），存原值到 cmd block
  ├─ call target+0x30（c.f）——无 precall、无守卫
  ├─ 结果回读：res0/res1 = L->top - nresults*0x18（无分支版，不钳位）
  ├─ 还原 [sec+0]
  ├─ 还原 func/参数槽——先重取 L->ci 校验 func 指针未变（ci 被换则放弃还原）
  ├─ stage=0x21, done=1
  └─ ★重载 eax=nresults 再 ret（v4.5 关键修复：
      precallC 用 movsxd(eax) 算 firstResult，eax 被还原块当 scratch 用光
      → 野指针 → poscall AV；09:21/17:34/22:47 三次 AV 归一此因）
```

关键内存布局（实测口径，勿改）：
- `TValue = 24B`（value@0, tt@+8）；`L: top=+0x28, base=+0x30, ci=+0x40, gt=+0x90, errorJmp=+0xd0, sec_ctx=+0xE0`
- `CallInfo: func@+8`；precallC 已设 `L->base = ci->base = func+0x18`
- 闭包：`tt@+0x10==6（function）, isC@+0x12==1（CClosure）, nupvals@+0x13, c.f@+0x30`
- TString：`tt@+0x10, len@+0x18, data@+0x20`

### 1.4 生命周期与窗口纪律（call）

```
清残留 flag/target/arg/done/errcode/stage → 重挂 slot1（多态引擎可能已清零）
→ 重挂 tap c.f（上次 finally 已还原）→ 写 target/arg/argmode → flag=1
→ 轮询 done（≤1.5s，每 20ms）→ finally 无条件：还原 c.f + 清 flag/target
```

- **窗口实测 ~21ms**——周期检测器视角里这只是噪声。
- **先清残留再重挂**：重挂到清 flag 之间若有哨兵帧进来，残留 flag=1+旧 target 会误触发。
- 游戏内驱动：`FlashTapDriver.lua` v2.9 每帧 `pcall(strfind, SENT, SENT)`，
  SENT 前 8 字节即哨兵魔法串。哨兵帧的存在使 tap **常打常新**（不依赖游戏偶发调用）。
- **禁飞靶纪律**：call 前必须过 `wowtap_precheck` 白名单（GetGameTime 是 div-trap 禁飞靶，
  静态扫描看不见，实测必炸）。
- **勿 disarm 复位**：游戏死后 state 直接 rm（`auto_recover` 纪律），旧地址对新进程是毒药。

### 1.5 RunScript 通道：任意 Lua 执行（v4.6 string 通道）

`argmode=3` + 假 TString 实现 `RunScript("<lua code>")`：

- code page `+0x600` 放假 TString（GC 头 0x20B + tt=0x14 + len + data），每次 call 重写（幂等）。
- 不在 GC 链上，但窗口 ~21ms 内 loadstring 只读 len/data 即释放引用——窗口安全。
- 上限 4KB-0x600-0x20 ≈ 2.5KB 源码。
- 用法：`python unlocker.py <pid> run "<lua_code>"`。

补充：`flash_runscript` 的 cave trampoline v2 三件套（私有 cave 页 + 门1界槽闪改 + 假闭包）
**在本环境不可实施**：门1界槽在 `.rdata`（rva 0x540e778/0x540e780），与 `.text` 同级
MEM_IMAGE 写保护（NtProtect/WPM 硬拒），命令内置可写性预检 fail-closed。
2026-12-04 实弹重验与 `UNICORN_RUNSCRIPT_FINDINGS.md` 一致。任意 Lua 走上面的 string 通道即可。

### 1.6 锚点体系（防 build 漂移）

- `check_build.exe_version()` 读 exe FileVersion → 查 `build_anchors.json` →
  本 boot 全部 rva（L 槽三件套、gadget 扫描区、slot1、runscript_cf……）。
- 缺项 = assert 拒跑（写路径）；disarm/status 走懒加载不死（已 patch 的 c.f 必须永远可关）。
- 客户端更新后需重派生锚点（70959→71139 事件教训：全部漂移，含 L 槽）。

---

## 2. 读通道：luaenv/pbread 直读客户端内存

### 2.1 为什么不走截屏 OCR

色块通道（PixelBridge：插件 SetText 渲染 → 截屏 → OCR）五层硬伤：必须前台（mss 抓不到
后台窗口）、遮挡即死、缩放敏感、锚点丢失、OCR 切字；Secret 机制还会遮蔽机密值。
且一旦 CAL 锚丢失，战斗门禁 fail-closed 永远拒施法（产线不可用）。

替代：插件本来就把决策写成 `_G.PBRNextSpellID` / `_G.BPState` / `_G.PBRDotSecs` 等
Lua 全局——**直接读内存拿原值**：只读、无写、无注入、不依赖前台。

### 2.2 luaenv.MemReader — 只读原语层（全库唯一实现）

```
OpenProcess(0x1FFFFF)  →  EnumProcessModulesEx(2048 槽)  →  rd/q/b1/u32/ptr_valid/alive
```

- **只有 ReadProcessMemory**。无 WPM / VirtualAllocEx / CreateRemoteThread（CONTRACT.md 铁律五）。
- **EnumProcessModulesEx 必须 2048 槽**：8 槽版漏枚举 → 拿错模块/空。
- **rd() 允许部分读**：跨度边界返回实际读到的前缀，不整段丢弃
  （坑：整段丢弃导致 745KB 实读报废、热点扫描全空）。
- `b1()` 失败返回 None 而非 0——调用方据此区分"读到 0"和"读不到"。

### 2.3 pbread.GlobalReader — 按名读 Lua 全局

**L 定位**：锚槽表 = main_vm ∪ login_vm（进世界前后两态）。校验：`L+0x90` 走到 gt，
`gt+0x10 == 5`（table）。71139 已知坑：0x7ff1878 槽装的是**登录 VM** 的 L，
进世界后主 VM 换槽——不校验会 present 恒空（表现为"读不到"而非报错）。

**表走查**：三表探测（l_gt + registry[1]/[2]），node 槽数按 `lsizenode`（table 头 +0x13）
收口——盲扫 1<<18 会越界读堆噪声、假命中真漏键。**Node 步长 = 56 字节**（48 是旧口径，
系统性漏读）。TString 键：`tt@+0x10 ∈ {4,20}`，`data@+0x20`；值：`value@+0, tt@+8`。

**性能设计**：每拍 3 次 RPM（value/tt/kptr），代替每拍全表走查（768K 次读，秒级）。
缓存失效判据：kptr 变（表被 gc 重建/rehash）、tt 异常、L 变（/reload/logout）→ 重走。
换代自愈（/reload 后 L 同址但 BPState 是新建 TString 的坑）：
连 5 拍非 BPState 源 → `gr._cache.clear()+refresh`；再连 2 轮失败 → 整轮重建 GlobalReader。

**API**：`read_number(name)` / `read_string(name)` / `read_table_fields(name)` / `describe(name)`。

### 2.4 读通道绕过了什么

- Secret 机制：直接读全局原值，机密值不再被渲染层遮蔽。
- 前台依赖：RPM 不需要游戏在前台、不怕遮挡。
- 战斗门禁数据源：插件内 `UnitAffectingCombat` 已判过，`PBRNextSpellID != 0`
  ⟺ 战斗中+有活目标+决策层认为该打——比外部截屏判战斗更准。

---

## 3. 输入通道：SendInput / PostMessage 绕客户端输入拦截

### 3.1 拦截现状（实测）

- **后台 PostMessage**：投递成功（返回非 0）但游戏**不执行**——消息级过滤。
  （2026-11-29 实测勘误：曾误判"投递成功=执行"；连发 5 次心火不涨。）
- **前台 PostMessage**：投递并执行成功（实测 VK_OEM_2 三连，心火 146s→598s）。
- **SendInput**：硬件级，前台可用；40B INPUT 结构体错误时**返回 0 静默失败**——
  曾被误判为"客户端拦截"，真凶是 x64 下 INPUT 少写 union（32B≠40B）。

### 3.2 双通道策略（`buff_keeper.press_char`）

```
游戏在前台 → PostMessage 直投（快、不动焦点）→ 失败则 SendInput 兜底
游戏在后台 → 返回 False 静默跳过（绝不抢焦点）
```

- 2026-12-01 用户定案：**只在游戏前台时发键**。后台抢前台（_focus_game）路径已删：
  后台发键本来就不生效，抢焦点又打断用户，两头不讨好。
- 前台判据：`GetForegroundWindow()` 返回的 hwnd 属于游戏（HWND 必须声明 c_void_p，
  否则 64 位指针被截断成 c_int，比较永远失败）。

### 3.3 共享层 `tools/wininput.py`（一次正确实现）

- `INPUT = 4B type + 32B union + 4B 对齐 = 40B`。启动即 `ensure_input_size()` 自检，
  错了立刻炸而不是静默失败。
- `send_vk/press_vk` 返回值恒 bool；返回 False 调用方必须当失败处理
  （教训：投递失败被误记成功，后续逻辑全错）。
- hold 默认 4ms（实测游戏识别只需几毫秒，60ms 是纯延迟）。
- PostMessageW 也要声明 argtypes（HWND 截断同坑）；lp_down = `1 | (scan<<16)`，
  keyup 加 `0xC0000000` 位。

---

## 4. 韧性通道：auto_recover 崩溃自动重启

### 4.1 监控判据（30s 一拍）

- 进程枚举用 **ctypes Toolhelp32 快照**（原版每拍起 powershell，累计 CPU 3.8%，废）。
- 游戏消失 → **连续两轮确认**再动（防瞬时枚举抖动）。
- 活着但在登录/选人/加载（判据：L 可寻址 + gt 里有 `CastSpellByID`——glue VM 没有它）→ 盲驱。
- 在世界但 tap 未挂（state 文件缺失）→ arm + 复验。
- 顺手看护 reader/keeper/probe：pid 文件 + 进程名校验（防 pid 复用误判）+ 60s 防抖；
  stdout 重定向到文件（曾因 DEVNULL 吐掉现场，静默死亡无法尸检）。

### 4.2 恢复链（游戏死亡/掉线后全自动）

```
launch_game_safe.py 关 Fatal Error 残留对话框 → 杀残留 Wow →
                    -launcherlogin -uid wowf 免战网直拉 →
                    自动关 Intel 13/14 代警告框 → 等内存 >2.5GB（进世界）
                    ★无 watcher（旧 relaunch_game.py 已删）；到选人界面手动挂 pin.exe --any <pid>
_drive_login.py      Enter/Esc 盲驱登录直到进世界（L 可寻址 + CastSpellByID + 非白屏）
rm stale state       ★直接删，绝不 disarm——旧进程地址写进新进程=毒药
flash_tap.py arm     活跃度选点 → 挂 c.f
wowtap_precheck      strlen 白名单闭包 → call_target
flash_tap.py call    strlen 零副作用复验：stage=0x21 + errcode=0x0 才算恢复完成
→ 回监控
```

"躲避"要点：Fatal Error 对话框被自动点掉、崩溃后无人工介入地重启重挂，
对服务器侧观察就是一个普通玩家的重登；对本地则是产线自愈。
已知死穴：战网免密票据（`HKCU\...\Battle.net\UnifiedAuth`）过期/被清时
relaunch 停在登录层（`missing WEB_TOKEN`），盲重试必然复现失败——
需用户在战网客户端点一次启动让客户端重写票据。

### 4.3 与产线其余部分的契约

- watchdog 最后起（`auto_recover.py 30`），它负责拉 reader/keeper/probe——避免双实例。
- `find_L_in` 用 exec 复用 `flash_tap.py` 头部环境，不复制粘贴 find_L。
- 在世界里绝不发 Enter（会开聊天框）；盲驱只发生在确认不在世界之后。

---

## 5. 横切纪律（血泪教训，勿省）

1. **先查返回值再怪"客户端拦截"**：SendInput 静默失败、psutil 偶发空枚举、
   PostMessage 投递≠执行——三个误判都曾把实现 bug 当成对面防护。
2. **rva 一律动态取**（build_anchors.json），硬编码 rva 在客户端更新当天全体作废。
3. **fail-closed**：读不到 = 未知 = 拒动作。战斗门禁、锚点缺失、precheck NOT-FOUND 同理。
4. **还原纪律**：call 的 finally 无条件还原 c.f + 清 flag；游戏死后 state 直接 rm 勿 disarm。
   ★state 过期（/reload 重建闭包而 L/pid 不变——实测 reload 后 L 恒定但闭包地址变）
   由 auto_recover 的 verified_at TTL + 周期 strlen 复验兜底（2026-12-04 盲区修复）；
   勿用"patch 在场"判活——call finally 还原 c.f 是正常终态。
5. **禁飞靶白名单**：换柱通道只调 precheck 判 OK 的闭包；GetGameTime 类 div-trap 靶永禁。
6. **哨兵过滤不可省**：偷到 secure 路径帧 = Security Crash 340，两个 boot 实证。
7. **一层一件事**：luaenv 只管字节口径，pbread 只管表语义，flash_tap 只管注入，
   wininput 只管发键——同一坑不许踩两次（R5 复盘）。

## 6. 快速命令

```bash
# 写通道（施法/任意 Lua）
python tools/unlocker.py <pid> check          # 环境体检
python tools/unlocker.py <pid> cast 1006      # 施法一次
python tools/unlocker.py <pid> run "..."      # 任意 Lua
python tools/unlocker.py <pid> session --spells 1006 2791   # 会话批量后自动 disarm

# 读通道
python tools/pbread.py <pid> PBRNextSpellID BPState   # 按名读全局

# 输入层自检（不发键）
python tools/send_key.py <pid> selftest       # 验证 SendInput 可用（INPUT==40B）

# 韧性层（唯一入口；watchdog 自动拉起 reader/keeper/probe）
python tools/auto_recover.py 30
```
