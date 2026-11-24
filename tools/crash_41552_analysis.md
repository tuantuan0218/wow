# Crash 41552 根因分析（Wow.exe PID 41552，2026-11-24 07:26:11）

## 0. 结论速览

**根因**：CALL-mask hook 在 VM 执行中途（SmoothStatusBar.lua:14 的 precall 内）触发后，我们在 shellcode 里直接调 `scheduler(L, CastSpellByID_c.f, 1006)`。`CastSpellByID` 的引擎包装函数（0x6965e0）假设自己运行在一个**正常的 C 闭包（CClosure）上下文**里——它通过伪索引 `−10003`（= `LUA_REGISTRYINDEX−3`，即 curr_func 的 **upvalue[0]**；index2adr 0x42bf270：`r9d = −10002−(−10003) = 1`，TValue @ `closure+0x38`）取真身闭包转发。hook 时刻 `curr_func` 是**被打断帧的 Lua 闭包（LClosure）**，其 `closure+0x38` 槽实为 `UpVal* upvals[0]` 指针——按 C 闭包的 TValue 布局解读后：val=UpVal* 堆指针、tt=相邻 upvals[1] 槽的低字节（堆垃圾 0x18）。

precall 发现这个垃圾对象不是函数（tt≠6），转入 `__call` 元方法路径：`mt = G->mt[0x18]` —— tt=0x18 越界溅射进 `G->tm[]`（元方法名字符串表）拿到 **TString "__concat"**；随后 `luaH_getstr("__concat"字符串, "__call"字符串)` 把字符串当 Table 用：`[str+0x28]`（"__concat" 数据后的 8 字节）= NULL → `cmp byte [0+0x20], 4` → **ACCESS_VIOLATION 读 0x20**。纯 AV，与 trap/校验器无关。

---

## 1. 输入修正：rva 前缀错误

任务描述中的 rva 少了 `2c` 前缀。崩溃 boot 的 BASE = 0x7ff7bff20000：

| 描述值（错误） | 实际 rva |
|---|---|
| 0x46b882 | **0x42cb882** |
| 0x463fd0 | **0x42c3fd0** |
| 0x463065 | **0x42c3065** |
| 0x462a96 | **0x42c2a96** |
| 0x45f523 | **0x42bf523** |
| 0x6b6659 | 0x696659（原本就对） |
| 0x46373a | **0x42c373a** |

修正后的 rva 与新 boot（PID 27540，relaunch_game.py）逐一对上，**多态重排下这些函数的 RVA 确实稳定**：0x42c373a 正是调度器 0x42c36c0 内 `call [rbp+0x148]` 的返回地址，0x42c2be6 正是 luaD_callhook 0x42c2b10 内 `call rdi`（调 hook）的返回地址。

由于新 boot 指令边界可能有轻微多态漂移，崩溃点指令一律以 **minidump（2026-11-24_07.26.11_Crash_41552.dmp）内保存的崩溃时已解密字节**为准。

## 2. Dump 解析：异常上下文

解析 minidump（StreamType 6 = ExceptionStream，含 x64 CONTEXT）：

```
ThreadId=41360  code=0xc0000005  addr=0x7ff7c41eb882
ExceptionInformation[0]=0 (读)   ExceptionInformation[1]=0x20  ← 读 NULL+0x20

Rax=0                 Rcx=0  ← 故障基址寄存器为 NULL
Rdx=Rsi=0x15d434de220 Rbx=R8=0x15d434d2410
Rdi=0x15d190252c8 (=L) R14=0x15e746512a0 (=func 槽地址)
Rip=0x7ff7c41eb882    Rsp=0x15266fe5e0
```

## 3. 崩溃指令与函数身份（rva 0x42cb830，.pdata 边界 0x42cb830..0x42cb8d0）

从 dump 内存对齐反汇编（崩溃 boot 真实字节）：

```
0x42cb830: mov [rsp+8], rbx
0x42cb835: mov [rsp+0x10], rsi
0x42cb83a: push rdi
0x42cb83b: sub rsp, 0x20
0x42cb83f: test byte ptr [rdx + 0x44], 1      ; rdx=T
0x42cb843: mov rbx, r8                          ; rbx=K
0x42cb846: mov rsi, rdx
0x42cb849: mov rdi, rcx                         ; rdi=L
0x42cb84c: je 0x42cb863
0x42cb84e: call 0x42bf0d0
0x42cb853: cmp qword ptr [rax], 0
0x42cb857: je 0x42cb863
0x42cb859: cmp qword ptr [rdi + 0xd0], 0        ; L->errorJmp 非空 → 报错路径
0x42cb861: jne 0x42cb8ae
0x42cb863: movzx ecx, byte ptr [rsi + 0x13]     ; T 的 hash 掩码字节（=0）
0x42cb867: mov eax, 1
0x42cb86c: shl eax, cl
0x42cb86e: dec eax                              ; mask = (1<<0)-1 = 0
0x42cb870: movsxd rcx, eax
0x42cb873: movsxd rax, dword ptr [rbx + 0x14]   ; K->hash（TString hash 字段）
0x42cb877: and rcx, rax
0x42cb87a: imul rax, rcx, 0x38                  ; Node 步长 0x38
0x42cb87e: add rax, qword ptr [rsi + 0x28]      ; rax = T->node ← 本 boot 此处 = 0 !!
0x42cb882: cmp byte ptr [rax + 0x20], 4         ; <<<< AV @0x20：node->key.tt==LUA_TSTRING?
0x42cb886: jne 0x42cb88e
0x42cb888: cmp qword ptr [rax + 0x18], rbx      ; node->key.ptr == K ?
0x42cb88c: je 0x42cb89e
0x42cb88e: mov rax, qword ptr [rax + 0x30]      ; node->next
0x42cb892: test rax, rax
0x42cb895: jne 0x42cb882
0x42cb897: lea rax, [rip + 0x22c442]            ; dummynode 兜底（rva 0x6f7ce0）
```

**函数身份：`luaH_getstr`（字符串键哈希查找，带错误检查的变体；紧随其后的 0x42cb8d0 是无检查的叶子变体）。**
语义：在 Table `T` 的哈希桶数组 `[T+0x28]` 里，按 `K->hash` 取模掩码 `(1<<T[+0x13])-1`，以 0x38 字节步长走 Node 链，比对 `node[+0x20]==4`（key tt==LUA_TSTRING）与 `node[+0x18]==K`。

崩溃时 `rax = [T+0x28] + idx*0x38 = 0`：**T 的桶数组指针为 NULL，且 idx=0**（掩码为 0）。

## 4. T 和 K 根本不是表/键对——都是字符串

从 dump 直接读两个寄存器指向的内存：

**T（rdx=rsi）= 0x15d434de220**：
```
+0x00, +0x08: 0, 0
+0x10: 04 22 00 00        ← tt=4 (LUA_TSTRING), marked=0x22
+0x14: b41f44fb           ← hash
+0x18: 08000000 ...       ← len = 8
+0x20: "__concat"         ← 字符串数据（恰好 8 字节）
+0x28: 0000000000000000   ← 数据后的堆字节全零 → luaH_getstr 当作 node 指针 → NULL
```

**K（r8=rbx）= 0x15d434d2410**：
```
+0x10: tt=04, +0x14: hash=0x6a0ab7ef, +0x18: len=6, +0x20: "__call"
```

**K = `"__call"` 字符串**，T = `"__concat"` 字符串。即：luaH_getstr 被调用为 `luaH_getstr("__concat"字符串, "__call"字符串)`——把字符串对象当 Table，`[str+0x28]`（字符串数据后的 8 字节）= 0，直接爆掉。

## 5. 这两个字符串指针从哪来：gettmbyobj + G->mt[] 越界

`0x42ccf30`（无 .pdata 条目的跨函数桩，非跳板）反汇编：

```
0x42ccf30: movzx eax, byte ptr [rdx + 8]       ; obj(TValue*)->tt
0x42ccf34: cmp al, 5 ; je 0x42ccf4c            ; LUA_TTABLE → 查自身 metatable
0x42ccf38: cmp al, 7 ; je 0x42ccf4c            ; LUA_TUSERDATA → 同上
0x42ccf3c: mov edx, eax
0x42ccf3e: mov rax, qword ptr [rcx + 0x38]     ; G = L->l_G
0x42ccf42: mov rdx, qword ptr [rax + rdx*8 + 0x110]   ; mt = G->mt[tt]（默认元表数组 @G+0x110）
0x42ccf4a: jmp 0x42ccf53
0x42ccf4c: (table/ud 路径: rax=[rdx]; rdx=[rax+0x18] 即 obj->metatable)
0x42ccf53: test rdx, rdx
0x42ccf56: je 0x42ccf6c                        ; mt==NULL → 返回 dummynode（安全）
0x42ccf58: movsxd rax, r8d                     ; event = 0x10
0x42ccf5b: mov r8, qword ptr [rcx + 0x38]      ; G
0x42ccf5f: mov r8, qword ptr [r8 + rax*8 + 0x158]   ; K = G->tm[0x10]（元方法名表 @G+0x158）
0x42ccf67: jmp 0x42cb830                       ; 尾跳 luaH_getstr(mt, K)——无新帧！
```

这是 **luaT_gettmbyobj**。dump 中 G（= [L+0x38] = 0x15d190253b0）的实际布局：

```
G+0x110..G+0x150  G->mt[]   默认元表数组：几乎全 NULL，仅 G+0x130（mt[4]=string）有值
G+0x158 起        G->tm[]   元方法名字符串数组：
  G+0x1D0 = 0x15d434de220 = "__concat"   ← tm[15]，TM_CONCAT=15 ✓
  G+0x1D8 = 0x15d434d2410 = "__call"     ← tm[16]，TM_CALL=16 ✓
```

T = `"__concat"` ⟹ `[G + tt*8 + 0x110]` 落在 G+0x1D0 ⟹ **tt = 24 (0x18)** —— 一个非法类型标签，把 `G->mt[]`（仅约 5 个有效槽）的读出下标溅射进了相邻的 `G->tm[]` 数组。垃圾 tt=0x18 的来源见 §6.3：upvals[0] 槽被当 TValue 解读时，tt 字节取的是相邻 upvals[1] 槽的低字节。

## 6. tt=0x18 的垃圾 TValue 从哪来：−10019 伪索引越界读 LClosure

### 6.1 完整调用链（每层 rva 均经 dump 原始栈 + 返回地址核对）

```
[引擎 Lua 帧] SmoothStatusBar.lua:14 执行中（callhook 触发点，栈残留 0x42c31e1）
  → luaD_callhook 0x42c2b10（growstack 检查 + ci->top=top+0x960 + 清 allowhook）
    → hook(L,&ar) = thunk 0x449e79d → jmp [槽 0x874a708] → 我们的 shellcode
      → call scheduler 0x42c36c0（[L+0xd0] 错误链 swap、setjmp 0x446fa00）
        → call [rbp+0x148] = fn = CastSpellByID 引擎包装 c.f @ 0x6965e0（ret 0x42c373a）
          0x6965e0 内部：
            n = lua_gettop(L)（0x42c01c0: (top−base)/24）       ← n = 11（见 §6.2 验证）
            lua_checkstack(0x42bf620)(L, n)
            for i=1..n: lua_pushvalue(0x42c11c0)(L, i)          ← 复制被打断帧全部活跃值
            lua_checkstack(0x42bf620)(L, 1)
            lua_pushvalue(L, 0xffffd8ed)                        ← 伪索引 −10019！
            lua_insert(0x42c03b0)(L, n+1)                       ← 把伪索引值挪到 func 位
            docall 0x42bf4f0(L, n, MULTRET)                     ← func = top−(n+1)×24
              → luaD_call 0x42c2a10 → …（0x42c2a25 域，0x42c2a8e 处 call 0x42c3020）
                → luaD_precall 0x42c3020：
                    [func+8] 的 tt ≠ 6（非函数）
                  → luaT_gettmbyobj 0x42ccf30(L, func TValue*, event=0x10)
                    → mt = G->mt[0x18] = tm[15] = "__concat" TString
                    → jmp luaH_getstr 0x42cb830(mt, G->tm[0x10]="__call")
                      → AV @ 0x20
```

栈锚点全部吻合：调度器 setjmp 保存的返回地址 0x42c371f@0xfe7b0、`call [rbp+0x148]` 返回 0x42c373a@0xfe728、callhook 内 `call rdi` 返回 0x42c2be6@0xfe8b8、precall 内 `call 0x42c2b10` 返回 0x42c31e1@0xfe968，[L+0xd0]=0x15266fe750 指向调度器帧内（错误链 swap 生效），[L+0x88]=0x7ff7c43be79d（thunk gadget），[L+0x7d]=1（CALL mask），[L+0x7e]=0（hook 执行期间 allowhook 已清零）。

### 6.2 崩溃时 Lua 栈——直接证据

崩溃时刻 `[L+0x28]=top`、`[L+0x30]=base`，(top−base)/24 = **23 = 2n+1** ⟹ **hook 触发瞬间 gettop(L) = 11**。栈内容：

```
slot[ 0..10]: val 各异、tt 全 0（nil）      ← 被打断帧的 11 个活跃值
slot[11] @0x15e746512a0: val=0x15e19113be0, tt=0x18   ← 唯一异常，= R14（precall 手中的 func 槽）
slot[12..22]: 逐项与 slot[0..10] 完全一致     ← pushvalue 复制 + insert(12) 平移后的副本
```

slot[12]=slot[0]、slot[13]=slot[1]、slot[16]=slot[4]、slot[18]=slot[6]…… 逐项核对全部吻合——这正是「pushvalue(1..n) 复制 11 份 + pushvalue(−10019) + insert(n+1)」的确凿指纹。崩溃日志 Lua 栈里渲染的 22 个 temporary（11 个 nil + 1 个 `<secret><no value>` + 10 个 nil）= slot[0..21]，其中 `<secret><no value>` 就是 slot[11]（tt=0x18 被错误处理器渲染成 secret）。

### 6.3 伪索引 −10003 的解析（index2adr 0x42bf270）

```
0x42bf2a2: cmp edx, 0xffffd8f0 ; jle …        ; LUA_REGISTRYINDEX = −10000（特判）
0x42bf2be: mov r9d, 0xffffd8ee                 ; −10002 特判（globals）
0x42bf2dd: rax = [L+0x40] (L->ci)
0x42bf2e1: rcx = [rax+8]  (ci->func, TValue*)
0x42bf2e4: r8  = [rcx]     (curr_func, GCobj*)
0x42bf2eb: movzx eax, byte ptr [r8 + 0x13]     ; nupvalues
0x42bf2f0: cmp r9d, eax                        ; r9d = −10002−idx = 1（对 −10003）
0x42bf2f3: jg dummy                            ; 越界 → 静态 dummy TValue
0x42bf2f5: … upvalue 地址 = curr_func + 0x38 + (1−1)×24 = curr_func + 0x38
```

崩溃时 `L->ci = 0x15e71cc8058`，`ci->func` 指向 slot[−1]（val=0x15e1b387a70, tt=6, **LClosure**，即 SmoothStatusBar 的闭包）。对 CClosure，`closure+0x38` 起是 24B 步长的真 upvalue 数组，upvalue[0]=真身闭包 TValue；但对 **LClosure**，`closure+0x30` 是 Proto*、`closure+0x38` 是 `UpVal* upvals[0]` 指针槽——把该槽当 TValue 读：`val = upvals[0]`（UpVal* 堆指针），`tt = 相邻 upvals[1] 槽的低字节 = 堆垃圾 0x18`（该 LClosure 本体不在 dump 内存范围内，但 tt=0x18 这一非法标签已足以证明读到了非 TValue 布局）。

> 正常路径为什么安全：`CastSpellByID` 在 Lua 里被调用时走 precallC，`curr_func` 是引擎注册的 **CClosure**（nup=2，`closure+0x38` 是合法 upvalue[0]=真身闭包 TValue，读出 tt=6），包装器协议成立。调度器裸调把 curr_func 换成了被打断帧的 LClosure，打破了该前提。

## 7. 三项假说检验

| 假说 | 结论 | 依据 |
|---|---|---|
| (a) 重入污染 | **成立（根因，但具体机制是 curr_func 协议破坏）** | hook 时刻 VM 处于 precall 中途，`curr_func` 是被打断帧的 LClosure；CastSpellByID 包装经 −10003 伪索引对其做 C 闭包 upvalue 读 → LClosure 的 upvals[0] 槽被当 TValue → 垃圾 tt。gettop=11 也取到的是被打断帧的活跃值，pushvalue 复制风暴进一步污染栈（每条命令在栈上留下 12+ 槽垃圾）。 |
| (b) ci->[0x10]=top+0x960 / ar 破坏 CastSpellByID 假设 | **不成立（非因果）** | 崩溃点在元方法查找阶段，早于任何对 ci->top/ar 的消费；callhook 的 growstack（0x42c2bb8）反而保证了栈余量。 |
| (c) trap/校验器 | **排除** | 异常是纯 ACCESS_VIOLATION（0xc0000005 读 NULL+0x20），非除零/int3 类 trap；0x4402f0 校验器在调度器与 callhook 中均正常通过。 |

补充：调度器的错误链 swap（[L+0xd0]）与 setjmp 本身工作正常——即便 CastSpellByID 走到 lua_error 也会被安全接回。崩溃的只是「fn 对调用方协议的假设」。

## 8. 修复设计（不实现）

核心结论：**hook 上下文（任意 mask 触发点）下 curr_func 是不可控的 Lua 闭包，任何依赖 gettop / curr_func upvalue / 伪索引的引擎 c.f 都不能裸调。**

**方案 A——队列 + 安全点门控（最小改动，纯外部）**
1. shellcode 页加命令邮箱（cmd_seq/cmd_id/spell_id），Python WPM 写入；hook 入口先查邮箱，空则立即 ret（现状行为）。
2. 有命令时做只读安全门控，不满足则 ret，下一帧 hook 重试（UI 每帧都产生 CALL hook，延迟 ≤1 帧）：
   - `cl = [[L+0x40]+8]`（curr_func），要求 `[cl+0x10]` 为 CClosure 类型、`[cl+0x12]`（isC）≠0、`[cl+0x13]`（nupvalues）≥17；
   - 进一步校验拟调 fn 依赖的 upvalue 槽 `[cl+0x1B8]` 处 TValue 的 tt==6（是函数）才执行。
3. 满足才 `call scheduler(L, fn, arg)`，执行后清 seq。
   - **局限**：即便门控通过，`gettop`/pushvalue 转发语义仍与引擎调用点未必一致（参数语义可能错位），需配合实测选定门控帧（引擎每帧最先执行的 OnUpdate 分发 C 闭包是候选）。

**方案 B——命令回流通关（根治，推荐）**
放弃「hook 内直接执行 Lua 命令」，命令通过既有 PixelBridge 12 格像素协议投递，由 PBRotate 状态机（决策单一真源）在 OnUpdate 的引擎保护帧内正常调用 CastSpellByID。外部 hook 退化为只读探针（HPProbe 用途）。零 AV 面，与现有架构一致。

**方案 C——换用无栈假设的引擎 raw 入口（若必须外部直调）**
保留 hook + 邮箱，但 fn 不用 0x6965e0 这类「读 gettop / 伪索引」的包装，改选签名 `fn(L, int)`、不读 Lua 栈、不依赖 curr_func 的引擎原生函数（如引擎脚本命令执行器入口）。可行性取决于能否定位到这样的 rva（需先在活体上验证其调用约定与副作用）。

**明确不奏效的方案**：
- 换 RET/LINE mask —— 根因与触发点无关：任何 VM 中途触发点的 curr_func 都是 Lua 闭包。
- hook 内先「垫栈/推进栈深度」再调 —— 无法构造合法 CallInfo，只会加重污染。

---

## 9. 复现/取证方法备忘

- minidump 解析：MINIDUMP 头 → StreamType 4（ModuleList，确认 BASE=0x7ff7bff20000）、6（ExceptionStream，内嵌 x64 CONTEXT）、5（MemoryList，5319 段共 33MB）。.pdata 不在 dump 内存中，崩溃 boot 函数边界用「Rip−0x80..Rip 对齐扫描 + 寄存器一致性」确认。
- 崩溃点函数边界、调用链反汇编：`tools/fn_disasm2.py <pid> 42cb830 100` 等（rva 已修正，且经多 boot 锚点验证稳定）。
- 关键固定 rva：luaD_callhook=0x42c2b10，调度器=0x42c36c0（`call [rbp+0x148]` 返回 0x42c373a），precall=0x42c3020（hook 测试 @0x42c31c2，另两变体 @0x42c34a2/0x42c353d），luaD_call=0x42c2a10，docall=0x42bf4f0，gettmbyobj=0x42ccf30，luaH_getstr=0x42cb830（叶子变体 0x42cb8d0），index2adr=0x42bf270，checkstack=0x42bf620，pushvalue=0x42c11c0，insert=0x42c03b0，gettop=0x42c01c0。结构偏移：TValue=24B（val@0, tt@+8），GC 头 tt@+0x10/nupvalues@+0x13，G->mt[]@G+0x110，G->tm[]@G+0x158，L: top=+0x28, base=+0x30, G=+0x38, ci=+0x40, errorJmp=+0xd0, hook=+0x88, hookmask=+0x7d, allowhook=+0x7e。


---

## 10. 后续实测补充（hook_arm2 v2.2–v2.4，2026-11-24）

根因修复实验的完整结论（详见 hook_arm2_report.md）：

1. **正确协议的 Lua 调用（func TValue=CastSpellByID CClosure, arg=1006, luaD_call）从 callhook 上下文发起依然死亡**——退出码 `0xC0000094 (INT_DIVIDE_BY_ZERO)` = 游戏反篡改 **div-trap**（日志落盘不稳定，但退出码恒定；29336 的同型 trap 有日志，站点不同）。
2. 陷阱源头已逆向定位：**precallC 在执行 c.f 前调用令牌守卫 `0x42c2630(L, site_id)`**——从 `0x4423770(L+0x18)` 解引用取加密令牌 qword，按固定 XOR 密钥（0x9d/0xa2/0x7f/0x55/0xea/0x8a/0xf1/0x32）逐字节解混淆，与 `[0x42bf0d0(L)]`（引擎当前调度状态的期望值）比较，不匹配则 `call 0x44238b0(expected, site_id, 0x322)` → div-trap（本站点安全码 0x322）。从 callhook 直接发起的 precallC 跳过了引擎"成对盖章"步骤，令牌必然失配。fake 闭包（c.f=映像内 ret0 stub）、strfind、CastSpellByID 三种目标全部死于同一陷阱（stage=12，luaD_call 内部）。
3. **调度器 0x42c36c0 是 fiber/协程语义**：调用后不返回调用方（noop 面包屑实证：stub2 执行完、[L+0xd0] 被恢复、游戏存活，但 callhook/shellcode 帧被整体跳过，allowhook 永久=0）；被挂起的帧稍后被引擎恢复时，在调度器出口守卫 `0x4424130` 处再次 div-trap（29336 崩溃日志：trap@0x4424649 ← scheduler epilogue 0x42c3772 ← shellcode，SECURITY-CODE 340）。
4. **结论：callhook 上下文内任何深层游戏调用（precallC / 调度器）都被完整性网拦截。hook 通道只能承载非侵入操作（计数、读状态、命令邮箱落盘）。任意 Lua 命令必须走命令队列 + 引擎侧消费（像素桥/PBRotate 生产架构）。**
