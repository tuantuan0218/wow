
---

## 活体暴雪 VM 布局（2026-11-21 实测，PID 6008 / BASE 0x7ff7c5a80000）

- L = 0x17b6d0be2c8（定位法：调度器 retaddr 0x42c2ca5 的栈上 +8 = 保存的 rcx）
- GCObject 头 0x20B，tt @+0x10（4=str 5=table 6=func）
- lua_State: top+0x28 base+0x30 l_G+0x38 ci+0x40 errnode+0xd0
- TValue 24B: value@0 tt@8 extra@0x10（Secret 标记层）
- TString: len+0x18 data+0x20
- Table: array+0x20 node+0x28 metatable+0x30；Node {val(24)|key(24)} stride48 val 在前
- CClosure: c.f@+0x30；CallInfo: func@+8；registry @G+0xb8；globals=registry array idx2
- 函数：CastSpellByID=0x2cb7bf0 CastSpellByName=0x2cb2aa0 UnitHealth=0x1fa7b50
  RunScript=0x13a74f0 调度器=0x42c36c0 index2adr=0x42bf270 参数检查=0x42c0630
- 验证链：globals["CastSpellByID"].c.f == 0x2cb7bf0 == lea->Usage: CastSpellByID(spellID[, target])

## B4 调用约定（probe11 实证）
- Lua 调用帧：func TValue@newbase；L->base=newbase+24（arg1=base+0！）；top=base+24*nargs
- 错误即 LUA PANIC 崩溃（错误链无外部节点）——参数类型必须正确
- 假 TString 可用：tt@+0x10=4、len@+0x18、data@+0x20
- L 被动重定位：调度器 retaddr 0x42c2ca5 栈上 +8 = 保存的 rcx=L（正常 UI 流量即可触发）

## 环境拓扑（实测）
- l_gt TValue @ L+0x90（线程全局表）；registry[2] ≠ 运行全局
- 安全 VM（stdlib/print/forceinsecure）与 API 环境表（UnitHealth/CastSpellByID/RunScript，5.6万闭包）分离
- closure env @+0x20；安全 VM CastSpellByID = 0x6965e0（栈捕获互证）
- 假帧直调 c.f 会崩（INT_DIVIDE_BY_ZERO 缺真 CallInfo）→ 寄生 HookFn 架构（probe13）
