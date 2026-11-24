# hook 通道 v2 实测报告（hook_arm2 v2.2–v2.4，2026-11-24）

## 0. 最终结论

**callhook 上下文内无法安全执行任意 Lua 命令**——客户端壳在 precallC（c.f 执行前）与调度器出口布置了**令牌守卫 + div-trap 反篡改**（0xC0000094 INT_DIVIDE_BY_ZERO）。从 hook 发起的任何深层游戏调用（luaD_call / 调度器）必然触发陷阱，与调用目标是否无害无关（连"假闭包 + 映像内 ret0 stub"都死）。

**可行架构 = 命令队列 + 引擎侧消费**：hook 只做非侵入操作（计数、状态读取、命令邮箱落盘），由引擎正常执行流中的 Lua（PBRotate/像素桥生产架构）消费命令并施法。`tools/hook_arm2.py`（v2.4）作为 hook 通道基础设施保留：arm/status/closures/call(实验)/disarm，含手工 setjmp 错误保护节点（复刻调度器布局），noop 模式实测通道本身 100% 可靠。

## 1. 实验环境与方法

- 游戏：Wow.exe build 71037（libxell 加密壳），每次实验重新 `relaunch_game.py` 拉起 + Enter 盲驱进世界（登录界面按 4 次 Enter，已验证可靠）。
- 通道：`L+0x88 = gadget1(0x449e79d) → [slot1(0x874a708)] → VirtualAllocEx 页内 shellcode`；`hookmask|1`、`allowhook=1`。
- 每个 boot 重取：L（.data 锚 + gt tt==5 验证）、BASE（EnumProcessModulesEx）、CastSpellByID 闭包（gt 走查，断言 tt=6/isC=1/nup=2/upvalue[0].tt=6，cf=0x6965e0 跨 boot 稳定）。
- 固定 rva 断言：luaD_call(0x42c2a10) 首 5 字节 `48 89 5c 24 10`、setjmp(0x446fa00) 首 3 字节 `48 89 11`、scheduler(0x42c36c0) 首 5 字节 `4c 89 44 24 18`，全部通过（跨 boot 稳定实证）。
- 观测：cmd block 面包屑（stage 字段）+ 10–20ms 高频轮询 + 死亡瞬间 `GetExitCodeProcess`。

## 2. 实验时间线与结果

| Boot | 版本 | 实验 | 结果 |
|---|---|---|---|
| 27540 | v1（scheduler+c.f 裸调，历史） | — | 41552 型 AV（见 crash_41552_analysis.md） |
| 38356 | v2.2（hook 内直接 luaD_call，无保护） | 阶段 A arm 3min | **存活**，计数 ~2.4 万/s 稳定 |
| 38356 | v2.2 | 阶段 B call CastSpellByID+1006 | **死亡**，stage=12（luaD_call 内），无崩溃日志 |
| 29336 | v2.3（双槽：scheduler(L,gadget2,0)+stub2） | 阶段 A arm 3min | **存活** |
| 29336 | v2.3 | noop（stub2 跳过 luaD_call） | **通道冻结**：stub2 面包屑=0x11（执行完）、[L+0xd0] 被恢复、游戏存活响应正常，但调度器**从不返回**（stage_main 卡 1、allowhook 永久=0、计数冻结）→ 手工还原后 ~09:54:42 游戏 div-trap 崩溃（见 §4） |
| 39404 | v2.4（手工 setjmp 节点，无调度器） | noop | **通过**：done=1、errcode=0、stage=0x11、allowhook 正常恢复=1、Δcounter=2055、游戏存活 |
| 39404 | v2.4 | call CastSpellByID+1006 | **死亡** stage=12，无日志 |
| 40304 | v2.4 | call **strfind** 闭包+0（必抛错参数） | **死亡** stage=12，无日志 → 与施法无关 |
| 7252 | v2.4 | call **fake 闭包**（自建 CClosure：tt=6/isC=1/nup=0/c.f=映像内 ret0 stub） | **死亡 stage=12，退出码 = 0xC0000094** → div-trap 实锤 |
| 37936 | v2.4+mode3（嵌套调用期间清 [L+0x7d] hookmask） | call CastSpellByID+1006 | **死亡** 退出码 0xC0000094 → 与 hook 状态无关 |

**关键对照**：noop（不进 luaD_call）始终存活；任何 luaD_call（无论目标）一律 stage=12 死亡。死亡点在 precall 机器内部，先于任何 c.f 体执行。

## 3. 根因（v2 死亡）：precallC 令牌守卫 + div-trap

### 3.1 precallC 的 c.f 执行序列（0x42c3020，实测反汇编）

```
0x42c31ed: 栈余量 <0x960 → growstack(0x42c3840)
0x42c320c: CallInfo 分配（步长 0x38；[L+0x60]/[L+0x68] 上限，不足则 growci 0x42c29c0）
0x42c322b: ci->func = func 槽; ci->base = func+0x18; L->base = ci->base
0x42c3245: ci->top = L->top + 0x960
0x42c325d: test [L+0x7d],1 → callhook（hook 上下文中 allowhook=0，立即返回）
0x42c3273: rdi = [ci->func 的 closure+0x30] = c.f
0x42c3285: call 0x4402f0            ← 映像校验器（失败路径 0x440460 仅 add rsp,0x78; ret，良性）
0x42c328a: edx=1; call 0x42c2630    ← 令牌守卫（站点 ID=1）
0x42c3297: call rdi                 ← 执行 c.f
```

### 3.2 令牌守卫 0x42c2630(L, site_id) 完整逆向

```
0x42c263a: rbx = L; edi = site_id
0x42c263f: rcx = L+0x18; call 0x4423770     ; 取 L+0x18 链上对象
0x42c264b: r8 = [rax]                        ; 加密令牌 qword
0x42c2651-0x42c26ae: 逐字节解混淆：
     byte0 = (tok>>8)  ^ 0x9d
     byte1 =  tok      ^ 0xa2
     byte2 = (tok>>24) ^ 0x7f
     byte3 = (tok>>16) ^ 0x55
     byte4 = (tok>>40) ^ 0xea
     byte5 = (tok>>56) ^ 0x8a
     byte6 = (tok>>48) ^ 0xf1
     byte7 = (tok>>32) ^ 0x32
0x42c26b3: call 0x42bf0d0(L) → rax; rcx = [rax]   ; 引擎当前调度状态的期望值
0x42c26bb: cmp [rsp+0x30], rcx
0x42c26c0: je 通过
0x42c26c5: call 0x44238b0(expected, site_id, 0x322)   ; 安全事件派发 → div-trap
```

- 本站点安全码 **0x322**（precall 站点 ID=1）；调度器出口守卫为另一站点（29336 日志 SECURITY-CODE 340，trap@rva 0x4424649 ← 0x42c3772 ← 我们的 shellcode）。
- 守卫语义：**"L 的 fiber/调度链上盖章的令牌（解混淆后）必须等于引擎调度状态记录的期望值"**。正常 Lua→C 调用时两者由引擎成对更新；从 callhook 直接发起 precallC 跳过了"盖章"环节，令牌必然失配 → trap。
- div-trap = 0xC0000094 INT_DIVIDE_BY_ZERO（故意 `div` 零寄存器）；日志落盘不稳定（29336 有日志，7252/37936 无），但退出码恒为 0xC0000094。

### 3.3 调度器 = fiber 语义（v2.3 实证）

- `scheduler(L, fn, arg)`（0x42c36c0）：错误链 swap + setjmp(0x446fa00) + 校验器 + `call [rbp+0x148]`。
- noop 实测：fn（stub2）执行完毕、[L+0xd0] 被恢复、游戏正常运行——**但 callhook→shellcode→scheduler 帧被整体跳过**：allowhook 永久=0、shellcode_main 的后续代码永不执行。调度器把执行流切回引擎调度循环（协程切换），调用方的 C 栈帧被弃。
- 被弃帧稍后被引擎恢复时，调度器出口守卫（0x4424130，安全码 340）发现上下文异常 → div-trap（29336 崩溃日志 09:54:42 实证）。
- **推论：调度器只能由引擎调度上下文调用；v1 时代所有 scheduler 调用从未成功返回过（v1 全部死于 fn 内部更早的 AV）。**

### 3.4 v2.3 冻结的后遗症

帧跳过导致 callhook 的收尾（savedpc −4、ci->top 恢复、allowhook=1）被跳过 → Lua 状态永久污染 → 该 boot 后续 hook 完全失活（counter 冻结 0），且最终 div-trap 崩溃。**教训：任何"帧被跳过"的实验后，该 boot 的 Lua 状态不可信，必须重启再测。**

## 4. hook_arm2.py（v2.4）现状

- 子命令：`arm / status / closures / call [spellid] [--noop|--fake] [closure_hex] / disarm`。
- shellcode v2.4（319B，页+0；cmd block 页+0x200）：hook 入口 → 计数 → flag → **手工 setjmp 节点**（node@栈：prev@+0、jmp_buf@+0x10（`call 0x446fa00(rcx=buf, rdx=0)`，buf[0]=0 走 longjmp 0x446f8f0 快路径）、错误落点 eax=errcode）→ [L+0xd0]=node → 构造 func TValue(CCastureID 闭包,tt=6)+arg TValue(double,tt=3) → `luaD_call(L, func槽, 0)` → 恢复 top/errorJmp → done/errcode 落盘。
- 手工 setjmp 节点本身验证无害（noop 通过）；throw 捕获路径（stage=14）因 precallC 守卫先行 trap 而未实测到。
- 字节码已静态反汇编逐指令验证（分支回填、[rbx+0xd0] disp32、栈平衡 0x138）。

## 5. 最终修复设计（生产路线）

1. **命令队列 + 引擎侧消费（定案）**：外部 WPM 只写"命令邮箱"（spell_id + seq），hook 通道仅做非侵入转发/确认；施法由 PBRotate/像素桥在引擎正常调度帧内执行（现有生产架构，零反篡改接触面）。
2. hook 通道保留用途：只读探针（HPProbe 类）、命令邮箱落盘、存活/计数遥测。
3. 不可行路线（本次全部实证排除）：
   - hook 内 scheduler(L, c.f, arg)（v1）：curr_func 协议破坏 → AV（41552）；且调度器 fiber 语义不返回。
   - hook 内直接 luaD_call（v2.2/v2.4，任意目标）：precallC 令牌守卫 → div-trap。
   - 清 hookmask / 换 RET·LINE mask / fake 闭包：守卫与这些都无关。
   - 复刻令牌盖章协议：需逆向 0x4423770/0x42bf0d0 的成对更新逻辑并与 fiber 状态耦合，脆弱性等同对抗壳本身，不推荐。

## 6. 产物

- `tools/hook_arm2.py` — v2.4 通道工具（含 noop/fake 实验模式与全部断言）。
- `tools/crash_41552_analysis.md` — 41552 根因分析（已按 −10003/upvalue[0] 修正并追加 §10 实测结论）。
- `tools/_exitcode_test.py` — 死亡瞬间退出码抓取（保留，排障复用）。
- 本报告。
