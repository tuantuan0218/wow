# WoW 70959 x64 Lua 引擎逆向地图（运行时验证）

- 进程基准：Wow.exe BASE=0x7ff778000000（PID 28220 会话）；重启后需重定位（方法见尾注）
- 静态 .text 熵 8.00（libxell 运行时解密），一切分析基于运行时内存读取
- 运行时 VA = BASE + rva

## 已确认函数（rva）

| 函数 | rva | 识别证据 |
|---|---|---|
| index2adr | 0x40a6b10 | idx>0 分支、L->base@0x30、luaO_nilobject lea、TValue×24 步进 |
| lua_tolstring | 0x40a9a40 | index2adr→tt==TSTRING(4)@+8→luaV_tostring→luaC_checkGC→len 写回 |
| lua_settop | 0x40a9748 | setnil 循环（[rdi+8]=0）+ top+=0x18 步进 |
| lua_pushcclosure | 0x40a69d0 | 调 luaF_newCclosure(0x40abe40)、写 tt=6、top+=0x18 |
| lua_callk | 0x40a6d90 | func=top-(nargs+1)×24 → luaD_call → adjustresults |
| f_call | 0x40a6ac0 | CallS{func@0,nargs@8} 解包 → luaD_call（函数指针传参，无直接调用者） |
| luaD_call | 0x40aa2b0 | nCcalls++@0x78、LUAI_MAXCCALLS=200(0xc8) 检查、双路分发 |

## 强候选（待反汇编验证）

| 函数 | rva | 依据 |
|---|---|---|
| luaC_step | 0x40b6410 | lua_tolstring 内 GC 阈值条件触发调用 |
| luaV_tostring | 0x40a6ce0 | lua_tolstring 的转换调用 |
| luaF_newCclosure | 0x40abe40 | lua_pushcclosure 的分配调用 |

## lua_State 布局（暴雪魔改 Lua 5.1，x64）

```
+0x28 StkId top          +0x30 StkId base         +0x38 global_State* l_G
+0x40 CallInfo* ci       +0x58 ?（callframe 相关） +0x68 ?
+0x78 word nCcalls       +0x7d byte hookmask      +0x7e byte allowhook
+0x7f byte status        +0xd0/? hook 相关
```

- TValue = 24 字节：value@0（8B）、tt@8（byte）、pad@9（15B）
- GC 对象头：next@0、tt@8、marked@12；TString 数据@+0x20、len@+0x18
- CallInfo 步进 0x18×3？luaV 区见 [rax+rax*2]×8 模式

## 待办

1. lua_pcallk：luaD_pcall 疑似被 /GL 内联；备选路径：
   a. 扫 f_call 地址(0x40a6ac0)的 imm64 绝对引用与 .rdata 指针表引用
   b. ldo.c 区（0x40ab000+）找 luaD_pcall 特征：5 参数调用 + seterrorJmp（保存 rbx/rbp/rsp/rip 四连写）+ allowhook 翻转
   c. luaB_pcall（lbaslib）反查：它调 lua_pcallk
2. luaL_loadbuffer：lauxlib.c 区（未知位置），特征：调 luaY_parser/luaZ_ 系；锚点串 "=(load)"、Lua 块名格式
3. 主 lua_State 定位：扫自引用对（X+0x38=G，G 前 0x200 内含 X，X+0x28/0x30 为堆指针）
4. 最小验证 DLL：注入后进程内调 index2adr(L,-1)+lua_tolstring 打印栈顶
5. FrameXML 保护：FrameXML 字符串（20 处）走数据表间接引用，需二级 xref

## 重定位方法（进程重启后）

1. .pdata（rva 0x8520000）提取函数边界
2. .rdata 搜 "PANIC: unprotected error in call to Lua API" → 计算 rva → 运行时 VA
3. 穷举 rip-rel 扫描（tools/clean_xrefs.py 逻辑，注意 CRT "stack overflow" 假阳性）
4. lua_panic 引用者 → lua_tolstring 链 → index2adr → lapi 区重锚定

## 工具清单（tools/）

- enum_modules.py PID — 枚举模块
- pdata_funcs.py PID — .pdata 函数边界
- clean_xrefs.py PID — 字符串锚点清洗扫描
- disasm_func.py PID — 单函数反汇编（rva 含 0x1000 前缀）
- lapi_map.json — lapi 区 144 函数特征库
- inject_dll.py — 注入器（已验证）
- lua_recon*.py / rt_scan.py — 静态/运行时对比扫描

## Round 2-3 附加发现（2026-11-21）

- 内核 ObCallbacks 剥外部写权限：WriteProcessMemory/VirtualProtectEx 静默失败，游戏不死。VM_READ 保留。
- SetWindowsHookEx 钩子注入（线程钩子+DLL 导出回调）注册成功但 DLL 未进游戏——疑 LoadImage 内核通知拦截非白名单镜像。
- 进程重启后 BASE 不变（0x7ff778000000，Windows 同映像 ASLR 复用）——rva 全部复用，只有 L/堆地址变。
- lua_State 外部扫描判据不可靠：大量游戏结构（UI 节点池）与已知布局巧合吻合，字段漂移可排除部分但无法唯一确定。
- 结论：注入通道成本 >> 外部读。战略转向：对象管理器全局指针定位（.data 静态）+ 外部读取链交付。
- 验证工具：tools/hook_inject2.py（钩子注入器，通道已验证可用但目标拒绝加载）、lua_probe.c/dll（双模式探针）。

## Round 4（对象系统侦察）

- .rdata 明文富矿：CGPlayer_C/CGUnit_C/CGActivePlayer_C/CGContainer_C/CGItem_C/CGObject_C 类名池 @0x551f2b0-0x551f348，类型名指针数组 @0x51416a0-0x51416e0（前有类型 ID 边界值 0x20/0x04/0x10）
- playerGUID/UnitGUID×4/脚本 API Usage 帮助文本（C_ChatInfo/C_ClubFinder/C_HousingNeighborhood 全套签名明文）@0x5480000-0x54c0000 区
- WowGetRawTypeName 模板字符串——RTTI/日志类
- **定性**：类型名数组 + DBG-DATA< 标记 = 游戏内置崩溃 dump 工具死数据，运行时无引用（/OPTREF 裁码留数据）。此路不通。
- UnitGUID/playerGUID 字符串均无 rip-rel 代码引用、无指针表引用——脚本 API 注册改用哈希/间接命名。
- 下一步（round 5）：数据驱动定位——GUID 形状扫描（现代 GUID 高位类型标记）→ 对象集合 → 对象邻接共同管理者 → ObjMgr。

## Round 5-7（血量数据驱动扫描复盘）

- 用户报告血量 1523（单值）：6714 个 u32 命中，无法单值收敛
- 音频缓冲区假阳性源确认：0x3d/0x3e 开头 float 对流（PCM 样本），值域 0-0.6，模仿一切"变化数据"
- guard 页区（0x404，2.7GB）：密文 float 巧合命中，需游戏 VEH 解密后才有真数据
- 移动差分（move_scan）：34545 假移动对全是音频/动画小整数浮点
- 结论：黑盒单值扫描在 4.5GB 内存中不可收敛。唯一通路 = 用户 2-3 次受控变化交集（hp_lock.py 已备好）
- 用法：hp_lock.py init <血量1> → 变化 → narrow <血量2> → 变化 → narrow <血量3> → 收敛 1-5 地址
- 之后：血量地址 → descriptor 基址（现代系统 hp 在独立描述符数组）→ 全映像搜指向描述符基址的指针 = 持有对象 → 对象头 vtable → 对象管理器

## Round 10-14（L 定位攻坚复盘）

- 关键权限发现：线程 SUSPEND/RESUME 可用，THREAD_GET_CONTEXT 被剥（200轮/秒空转实锤），NtQueryInformationThread 被拦
- guard 页栈枚举失败：140个 0x104 区是 1MB 大块，非线程栈 guard
- 暴雪 VM 本质修正：**自研 VM 仅语法兼容 Lua 5.1**，无标准 CommonHeader——tt==8 过滤是错误假设（真 L 被 self-filter）
- TValue.tt@+8==4(STRING) 仍成立（lua_tolstring 铁证）；布局 top@0x28/base@0x30/l_G@0x38 来自反汇编仍可信
- refcount_l3：top-base<=0x20000 过滤疑太紧（游戏 VM 栈深可达 MB 级）；G 计数对验证（+0x70/+0x78）出的 4 个 G 全噪声
- 下一步：反汇编 lua_tolstring/lua_settop/lua_callk 全部字段访问重建完整 VM 布局 → 按重建布局+放宽栈深差扫描 → 引用计数
- 生态确认：游戏自带 Forever 系列 addon（DungeonsForever 自动副本/DoTimerForever/HPProbe）；UnitHealth 返回 Secret 值（暴雪反外传），HPProbe v2 用 ==比较法绕过（tools 参考）

## Round 15（布局重建——精读修正版）

### 暴雪 VM lua_State 布局（重建）
```
+0x28 top        +0x30 base       +0x38 global(计数对@G+0x70/0x78)
+0x40 ci         +0x58 stack(数组基址,savestack基准)  +0x68 ci上限
+0x7f byte标志   +0x90 ?          +0xe0 写入通知/监控指针(疑似Secret钩子)
```
### TValue（24B）：value@0、tt@8(byte)、extra@0x10
### 新函数身份
- 0x40a6970 = getter：mov rax,[L+0xe0]; ret（2条指令）
- 0x40a6978 = 变体：取 [L+0xe0]->+0x28 调 0x40a5280（通知处理器——疑似 Secret 监控）
- 0x40ad0d0 = TValue 转换器（tt==4 检查）
- **0x40aaba0 = luaD_pcall 强候选**：lea r8,[rip+0x2346cb]（静态fn ptr→rva 0x63F2B6 附近）+ cmp tt==6 + savestack([L+0x58])
- 0x40a69d0 身份修正 = "pushCclosure+立即call"组合（非纯pushcclosure）
- luaO_nilobject @ rva 0x63ECE3
### 下一步
- 读 rva 0x63F2B6 处的函数指针（f_call 类回调真身）→ 确认 0x40aaba0 = luaD_pcall → E8 扫其调用者 = lua_pcallk
- [L+0xe0] 塞 NULL 实验（禁 Secret 监控？）——需进程内执行，注入后测

## Round 15 补充（身份修正）
- 0x40aaba0 = luaG_typeerror（"attempt to call a %s value"，lea r8 加载 "call" 字符串@0x42df290）——非 luaD_pcall
- **luaV_execute = 0x40ad340 强候选**（0x25b4 字节/174 调用的大函数；luaD_call 分支直达；开头 mov rsi,rcx 存 L；[rsi+0x40]ci/[rsi+0x28]top 布局吻合）
- luaO_nilobject 精确 @ rva 0x63ECE3（index2adr 的 lea 目标）
- L+0x58 = stack 字段（savestack 基准，0x40aaba0 内 sub r12,[rbx+0x58] 铁证）
- L+0xe0 = 写入通知指针（0x40a6970 getter + 0x40a6978 通知变体）——疑似 Secret 监控钩子，注入后塞 NULL 可测

## Round 16-23（进程内执行闭环——里程碑）

- **重大认知修正**：内核保护只护 .text 完整性（改代码被拒）；新内存分配+写+CreateRemoteThread 运行中全程可行——"写权限被剥"只适用于改代码
- DllMain 内 CRT fopen/CreateFileA 静默失败（loader lock）——文件 I/O 通道不可用
- **共享内存通道建立**：Global\PBProbe4Shm（magic/stage/L-count/heartbeat），外部 OpenFileMapping 读取 ✓
- probe4 在游戏内完整执行：ATTACH→挂起全线程→栈扫→写结果→心跳——进程内执行验证闭环达成
- 进程内优势解锁：NtQueryInformationThread 自己进程权限全开（TEB→精确栈范围）；进程内读内存=直接指针访问
- 下一步 probe5：TEB 精确栈扫 + 全内存布局扫描 + 判据矩阵（tt==8/放宽/无tt）→ 真 L

## Round 16-20（libxell 多态真相——跨进程定位的终结）

- **ASLR 漂移**：4108/6008 的 BASE = 0x7ff7c5a80000（≠早期 0x7ff778000000）——BASE 跨重启不保证
- **libxell 多态重排**（本轮决定性发现）：同一 Wow.exe，不同进程实例的运行时 .text 布局**每次启动随机化**——0x40a6b10 在 6008 里是**完全不同的函数**（actual 为正常代码非密文）
- **后果**：字节级掩码签名跨进程全部失效（8/8 零命中，66MB 全扫）；函数相对偏移同样失效
- **签名只在同一次启动内有效**（提取于 28220/29112，只对那次启动的内存有效）
- **跨进程函数定位的剩余手段**：语义级（反汇编+指令模式匹配，66MB 成本极高）、数据引用锚（.rdata 字符串 rip-rel，如 "attempt to compare" 活版）、行为特征
- **结论**：进程内解锁器的每轮会话都需要独立的语义级重定位——成本按天计。工具链和方法论已沉淀（HANDOFF.md/HANDOFF_B.md）。

## Round 25-27（终局——libxell 多态引擎确认）

- 决定性实验链：①6008 的 0x40a6b10 处为"明文的别的函数"（非密文非 index2adr）②66MB 全滑窗掩码匹配 0 命中③uniform delta 暴力搜索（0x1000/0x100 步进双向）失败
- **结论：libxell 每次启动多态重写保护代码**（语义不变、字节全变）——跨进程字节级定位数学不可行
- 语义级重定位（capstone 66MB 反汇编 + 数据流匹配）为唯一技术路径，成本每会话数小时
- 工具沉淀：semantic_scan.py（语义扫描框架）、relocate_full.py（滑窗掩码引擎）、state_check.py（状态检查）
- 守护器实战记录：spawn_watch_v2/v3 三次出生捕获+注入全成功（23940/23396/4108/6008）
- probe7 在 6008 稳定运行 700+ 秒（RPM 安全版，heartbeat 70）——共享内存命令通道可用

## Round 1-3（新周期——RunScript 链突破）

- **B2 成功**：Usage: RunScript 字符串 @ rva 0x14332E0（BASE 0x7ff7c5a80000, pid 6008）→ rip-rel 引用者 = **RunScript_C @ rva 0x13a74f8**（0x13a 区 = 活代码区！）
- RunScript_C 链：聊天框状态 → 0x42c1d70（文本）→ **0x90c500（命令类型分发）** → 多分支
- 0x90c500 分支：jmp 0x8C36B0 = CVar 处理（链表遍历命中 CVar 链 durationAnchor——已排除）；/run 分支待定位
- 0x8C36B0 命令表链头 @ rva 0x60122B0（CVar 链，非命令表）
- rva 计算教训：jmp 0x7ff7c63436b0 的 rva = 0x8C36B0（心算错 0x63436b0——0 填充区假象）
- 0x40a6970 = getter [L+0xe0]（2 指令）——L+0xe0 通知指针
- 活代码区确认：0x13a/0x90c/0x63/0x68/0x8c（RunScript 链路全部活代码）
- 下一步：0x90c500 全分支反汇编找 /run 分支 → VM 执行入口
