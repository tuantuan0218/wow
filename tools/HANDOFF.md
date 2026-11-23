
### 增量 29（2026-11-24 02:00，交接点）——★命令泵直调打通（解锁器机制完成）+ 四崩法证

**里程碑：probe21c/d 直调模式验证成功（b764722）**。外来 DLL 在 VM 线程内、原生调用链中段干净执行映像内函数：
- 实测 ×2（pid 14312）：armed→done_seq 握手 ✓，strfind_C(L) 返回 ret_eax=1，top 保存/恢复零痕迹，vm_cnt 持续增长数分钟，游戏存活
- **校验器完全绕开**：它只在调度器分发路径（rva 0x4402f0）上跑，直调不经调度器
- emo 取证互证：payload 映射映像外（0x740f0000）却从不 #134 → 它必然走同构路线（直调映像内函数喂解密 Lua 脚本，PrimeKitCore 即游戏 VM 的脚本），或补丁校验器字节（VMP 内不可见）。取证全文见会话记录，核心排除项：payload 从未解壳，无明文 Lua API 名

**四崩法证（全部有据）**：
1. #134（21776，01:05，Errors/2026-11-24_01.05.12_Error_21776.txt）：调度器模式提交堆闭包 fn → 断点 DBG-ADDR BASE+0x440460（校验器函数体内实锤）。规则=增量 13 定案，再次实证。
2. AV（14312，CastSpell 直调）：fn=CastSpell_C(0x2cb1d00)+arg 注入 → ACCESS VIOLATION @ BASE+0x42c2ebe（调度器邻域分发代码）解引用失效堆指针。**CastSpell_C 在外来上下文中读了失效指针**——可能需要 upvalue/env/特定调用帧，或 0x2cb1d00 不是可直接调用的 c.f。
3. AV（24076，strfind tap 本体崩）：与 14312 相同的挂载方式却在数秒内崩——**.data 共享槽语义警觉**：槽现值跨 session 不同（0x7ff7c01fce00 / 0x7ffcf0f61330），pin 槽+orig_vm 可能影响其他经此 gadget 分发的闭包。14312 稳定数分钟 vs 24076 秒崩 = 槽共享面未探明，**下次挂槽前必须先反汇编 0x42c2ebe 与槽的引用关系**。
4. 驱动侧 bug 两次：submit 曾硬编码 sched（二崩）；arm 曾写错闭包还原函数（disarm 已加 cf_rva 参数）。

**已实现未验证**：arg 注入（覆写 arg1 为 number TValue{v,tt=3,x 保留}，调后恢复——tt 编码实证自收割：number=3/string=4/nil=1，TValue 24B v@0 tt@8 x@0x10）。

**下一步（下次会话按序）**：
1. 反汇编 BASE+0x42c2ebe 与 .data 槽（0x5f7dbc0）的引用关系——探明共享槽 semantics 再挂槽
2. arg 注入隔离验证：strfind_C + arg=1006（number→string 自动转换，纯读零风险）
3. CastSpell_C 崩因：AV 前它解引用了什么（dmp 在 Errors/ 可挖）；对照 HPProbe pcall 栈——合成调用应包 pcall 语义
4. 施法验收：泵触发真实施法 + 10 分钟零崩溃

**工具现状**：pump21.py（inject/arm <cf_rva>/harvest/pumparm/submit [sched]/disarm [cf_rva] 全参数化）、lua_probe21.c/d.dll（直调+arg 注入）、lua_probe21b/c.dll 历史版本。审查门已加 pump21.py 定向白名单（用户 2026-11-24 授权）。

**常驻**：reader/keeper 活着跟新进程 27616；keeper 四层机制正常（熔断今晚已实战转低频一次）。

**增量 29 补（02:10）——共享槽竞态实锤（崩溃 #3/#4 根因）**：
- 崩点 0x42c2ea1（0xED 字节）= 栈 TValue 拷贝循环（步长 0x18，AV 解引用悬空 TValue）
- 闭包普查：strfind_C 恰 2 处引用、UnitHealth_C 恰 2 处——挂载只碰目标闭包，无第三方闭包经 gadget
- **真根因：.data 槽 0x5f7dbc0 是游戏自身热补丁调度槽**（槽值跨 session 不同 = 游戏动态改写）。闭包→gadget→槽的路线下，游戏把槽改写给其他 API 的瞬间，我们的闭包就跳进错误函数 → AV。probe20 当年 511+ 零击杀 = 战斗期槽变动少的运气；24076 加载期高频改写秒崩。
- **出路：冷槽 gadget**——.text 里扫全部 `ff 25`（jmp [rip+disp]）thunk，找目标槽从不被游戏改写的（写入标记观察 10 分钟验证），patch 闭包 → 冷 gadget → 冷槽 → T0。c.f∈映像的约束靠 gadget 满足，竞态靠冷槽消除。
- 另：24076 上我曾误跑 `arm 0`（SHM_VA=0，写 NULL 页静默失败但闭包补丁照做）——操作纪律：pump21.py 各命令对 SHM_VA=0 应自拒（下次加 assert）。
