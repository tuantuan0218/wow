# emo（Daemonic）Lua 执行机制逆向分析

日期：2026-11-24 · 分析对象：D:\tdsh\emo\ 全资产 · 方法：只读静态分析（未触碰游戏进程）

---

## 0. TL;DR

- **code_736c1000.bin 不是 payload**（先前几手定性有误）：它是 32 位 loader 进程内的系统 DLL 映像区（wininet 系），无任何 license/Lua/游戏特征。对它搜游戏 RVA 常量的「命中」全部是字节巧合（call rel32 位移碎片、UTF-16 文本）。证据见 §2。
- **已证实的执行链**（比 ANALYSIS.md 的推断更进一步，全部有字节证据）：
  `rxy6zaiar.exe`（32 位 Themida loader，requireAdministrator）→ 命令行模板 `System32\rundll32.exe "<dll路径>",Init"` / `SysWow64\rundll32.exe "<dll路径>",Init"` 启动 x64 rundll32 宿主 → `2e6011dfb.dll`（Prd1Main.dll，x64，VMProtect，单导出 Init）运行 → 宿主校验（非 WoW 宿主打印 "Please run World of Warcraft..." 并 ExitProcess）→ 解密出内嵌 **PrdInjector.dll**（x64 Delphi 注入器组件）→ Toolhelp32 枚举找真 Wow.exe → 用 Zw 系注入 API 把游戏内模块注入 Wow.exe。
- **游戏内 Lua 机制的间接证据**：payload 解密字符串堆（位于宿主进程内存）里混有 **游戏 Lua/FrameXML 标识符**（`Distance2D`、`setmetatable` 碎片、`*.lua` 通配符）与 **fiber/线程 API**（`ConvertThreadToFiber(Ex)`、`ZwCreateThreadEx`、`LdrInitializeThunk`）；全库搜索 **无任何内嵌 Lua 解释器痕迹**（`\x1bLua` 字节码 0 命中、`lua_` 符号 0 命中、LuaJIT 0 命中）。→ 结论：**emo 把解密后的 PrimeKitCore.lua 源码喂给游戏自己的 Lua VM**，不内嵌解释器。
- **与我们失败路线的对照**：我们崩溃的本质是「在 luaV_execute 执行中途直接调 scheduler → CastSpellByID C 闭包」，VM 重入状态不一致（0x46b882 读 NULL+0x20）。emo 的字符串证据（fiber + 游戏 Lua 全局名解析）指向**在游戏自己的 Lua API 调用边界/帧边界上重入执行**，而不是 VM 中途直接调 C 闭包。详见 §6。
- 解壳后的**游戏内模块本体不在任何 dump 里**（17MB 映像仍是壳加密态，22MB 映像区已全零）。能挖到的证据已全部榨干，剩余问题只能靠「真游戏注入后即时 dump」补齐，见 §8。

---

## 1. 资产盘点

emo.zip（21.9MB，1 周前）= 原始包，内仅 3 文件：

| 文件 | 大小 | 时间戳 | 定性 |
|---|---|---|---|
| run\emo\rxy6zaiar.exe | 6,359,040 | 2025-06-26 | x86 loader，Themida 壳，manifest requireAdministrator |
| run\emo\2e6011dfb.dll | 16,940,544 | 2025-10-27 | x64 payload，VMProtect 壳，原名 **Prd1Main.dll**，单导出 Init |
| run\emo\PrimeKitCore.lua | 42,944 | 2025-10-23 | 单行 base64，解码后 32,208 字节高熵密文（= PrimeKitCore.bin） |

先前会话产物（11-20，共 99 文件 + dump/ 41 区 + dump2/ 37 区），本分析用到的：

| 文件 | 大小 | 价值判定 |
|---|---|---|
| loader_dump.bin / loader_dump2.bin | 12,710,400 ×2 | loader 解壳镜像（x86）→ §3 命令行模板证据 |
| code_736c1000.bin | 4,292,608 | **系统 DLL 映像，非 payload**（§2 证伪） |
| dump/region_000001c188811000_p20.bin | 118,784 | **解壳 PrdInjector.dll 代码区**（x64 Delphi，§4） |
| dump/region_000001c188847000_p4.bin | 53,248 | **payload 解密字符串堆**（游戏 Lua 证据，§5） |
| dump/region_000001c18882e000_p4.bin | 73,728 | payload 数据区（"Please run World of Warcraft" 等） |
| dump/region_000001c188840000_p2.bin | 28,672 | 含字符串 `PrdInjector.dll` |
| dump2/region_000000007568f000_p20.bin | 16,940,544 | 映射的 Prd1Main.dll 映像体，**仍全熵加密**（熵 8.00） |
| dump2/region_000000007411c000_p20.bin | 22,487,040 | payload 22MB 虚拟尺寸映像，**dump 时已全零** |
| dump2/region_00000224f2210000_p4.bin | 110,592 | 宿主 PEB：命令行 `"fake\Wow.exe" "...2e6011dfb.dll",Init` |
| fake\Wow.exe | 89,600 | = C:\Windows\System32\rundll32.exe（md5 相同） |
| patch_backup_19436.json | 3,377 | 前会话 hook kernel32/kernelbase ExitProcess、TerminateProcess 的备份（防 payload 自杀） |
| fake_log.txt | 10,450 | loader 对 146.19.173.8:25392/25393 的授权交换：2048 字节高熵块（RSA-2048 尺寸） |
| proxy_log.txt | 662,159 | 系统浏览器流量噪音，与 emo 无关（emo 不走系统代理） |
| start.txt / lic.txt / lic2.txt + .etl | ~90-160KB | pktmon 抓包转储 |
| ANALYSIS.md | 4,938 | 前会话静态分析（注入链定性，本次确认并推进） |
| 其余 .ps1/.py/.png | — | 前会话的工具与截图 |

---

## 2. code_736c1000.bin 身份证伪（重要修正）

任务把它当作「payload 解壳后的内存 dump」来搜。**扫描结果证明它不是 payload**：

- 来源：ldump/（dumpall.ps1 对 32 位 loader 进程的全地址空间快照）中 0x736c1000 处的 EXECUTE_READ 映像区，0x418000 字节。loader 是 x86 进程（WOW64），该区是系统模块映像。
- 内容证据（dump 内偏移）：
  - @0x4048c0 起：`Transfer_Invoke\0ObjectStublessClient12\0...\0IUnknown_AddRef_Proxy\0CStdStubBuffer_DebugServerQueryInterface\0NdrOleFree\0...` —— ole32/RPC RT 导出名表。
  - @0x4084b0 起：`InternetTimeFromSystemTimeW\0InternetTimeToSystemTime\0InternetUnlockRequestFile\0InternetWriteFileExW\0IsHostInProxyBypassList\0...` —— **wininet.dll 导出名表**。
  - @0xb0590 起：成对的 UTF-16 域名后缀表（`net.koppelvlak`、`it.hairbeautyartists`、`com.belua`、`net.keakon`…），
  - @0x197dae 起：HTML 字典垃圾（壳附加随机化数据）。
- 无 license 字符串（`License is Invalid`/`HWID`/`PrimeKit`/`Lua` 全部 0 命中）、无 `\x1bLua`、无游戏符号。
- §2b 常量扫描（4 字节小端 ±0x1000）的「命中」全部可证伪为巧合：
  - 0x290dd6 `e8 35 2c 04 00` = call rel32 指令字节；0x361dd4/0x3040e8 的 `c7 43 2c 04` = `mov dword [ebx+0x2c], 4` 指令字节；0x3c4ff8 前有 `ff 15 14d0ad73` = `call dword [0x73add014]`（IAT 调用，0x73add014 在 0x736c1000 映像内，印证其为 32 位模块）。
  - 0x6322 等大量 0x440xxx 命中 = UTF-16 文本 "AutoDetect"、"Default" 的字节重叠。
- **结论：该文件对 Lua 执行机制无信息量，前会话定性应修正。**

## 3. 已证实的注入链（loader → rundll32 宿主 → 注入真游戏）

### 3.1 loader 的命令行模板（loader_dump.bin，32 位解壳镜像）

@0x2266ac 起的宽字符串池（Delphi UnicodeString 头 `码页/元素长/引用计数/长度`）：

```
0x2266ac  " -S "
0x2266c4  "System32\\rundll32.exe \""
0x226700  "\",Init"
0x22671c  "SysWow64\\rundll32.exe \""
0x227c94  "/D"  0x227f08 "/U"  0x227f38 "open"  0x227f50 "RENAMEME"  0x227f70 "SETUP"  0x227f88 ".exe"
0x225108  "Connecting..."  0x225130 "Cannot connect to server!"  0x225170 "Cannot get data from server!"
0x2203d6/0x220882  "HWID"（宽）
```

→ loader 按目标位数选 `System32\rundll32.exe`（x64）或 `SysWow64\rundll32.exe`，拼命令行 `<rundll32> "<dll路径>",Init`，即**用 rundll32 的合法导出调用机制运行 Prd1Main.dll 的 Init 导出**。`SETUP`/`RENAMEME`/`/D`/`/U`/`open` = 安装器形态（ShellExecute 自启动 + 安装/卸载开关）。

### 3.2 rundll32 宿主实锤

- `fake\Wow.exe`（87.5KB）md5 = `5a43032aebd51583832ef3e96f5c81da` = `C:\Windows\System32\rundll32.exe`（前会话把 rundll32 改名当假游戏做蜜罐）。
- dump2/region_00000224f2210000 @0x4792（宿主 PEB 命令行，原样 UTF-16）：
  `"D:\\tdsh\\emo\\fake\\Wow.exe" "D:\\tdsh\\emo\\run\\emo\\2e6011dfb.dll",Init`
  旁边还有宽串 `Sessions\1\Windows\ApiPortection`（payload 打开的 section 对象名）。
- 该 dump 进程含 dump/region_1c188811000 解壳代码 + 解密字符串堆 → **payload 确实在 rundll32 宿主里完成了自解壳**。

### 3.3 授权网络

fake_log.txt：对 146.19.173.8:25393（`http://.../news.html` 心跳，watch_log.txt @16:48:44 实证 loader 堆中解密出现该 URL）与 25392（**2048 字节**高熵请求/响应，RSA-2048 块尺寸）交换。静态 dump 里 URL/IP 全加密（loader_dump.bin 中 `146.19.173.8`/`news.html`/`25392`/`25393` 0 命中，仅运行时解密）。**授权密钥只经网络下发**——PrimeKitCore 的解密密钥大概率也在服务端会话里，静态不可解。

### 3.4 宿主校验与自杀

- dump/region_1c18882e000 @0x35ea（十空格 + 回车换行）：`          Please run World of Warcraft...-\`-------\`--- ---\`---\`-------'` —— payload 是**控制台输出**形态，非 WoW 宿主时打印该 ASCII 并退出。
- patch_backup_19436.json：前会话被迫 hook `kernel32!ExitProcess`（orig `e9 33 20 c6 bc`）、`TerminateProcess`（`48 ff 25 89 45 06 00`）保住假宿主 —— 印证 payload 校验失败即自杀。
- dump/ 同区还有 Delphi RTL 串 `Runtime error     at 0000000000000000`、`GetWindowThreadProcessId`、`SwitchToThread` 等。

### 3.5 游戏定位与注入 API（见 §4 反汇编）

PrdInjector 解析并在运行时使用：`CreateToolhelp32Snapshot/Process32FirstW/Thread32First/Module32FirstW`（找游戏进程）→ `IsWow64Process`（位数判定，×4 处）→ `OpenProcess/AdjustTokenPrivileges(LookupPrivilegeValueW)/ProcessIdToSessionId`（提权）→ `VirtualAllocEx/WriteProcessMemory/VirtualProtectEx/FlushInstructionCache/CreateRemoteThread/ZwQueueApcThread/RtlCreateUserThread/ZwMapViewOfSection/ZwSuspendProcess/ZwResumeProcess/SetThreadContext/Wow64GetThreadContext`。→ **注入真 Wow.exe 的手段齐备且与我们的「外来线程静默杀」遭遇一致：它们用 ntdll Zw 直调 + 手工映射规避用户态钩子。**

## 4. PrdInjector.dll 反汇编要点（dump/region_1c188811000，118KB EXECUTE_READ 私有区，x64）

- 该区是 **Delphi x64**（RTTI：TObject/TClass/TMonitor.PWaitingThread/FSpinCount/FWaitQueue 等完整 RTTI 名表 @0x0000a-0x0992d），即 Prd1Main 解密后映射进内存的内嵌组件（其名字符串 `PrdInjector.dll` 在 dump/region_1c188840000 @0x000）。
- 运行时 API 解析器形态（反汇编 @0x12690）：
  ```asm
  0012690  sub   rsp, 0x28
  0012694  lea   rcx, [rip+0xd285]      ; 模块句柄槽
  001269b  lea   rdx, [rip+0x13bf2]     ; 模块名
  00126a2  mov   r8d, 0x10
  00126a8  call  <helper>
  ...
  00126c4  mov   rax, qword [rip+0xd775]
  00126cb  mov   rcx, [rax]             ; module
  00126ce  lea   rdx, [rip+0x21b]       ; -> "LdrLoadDll" @0x128f0
  00126d5  call  0x1c18881d340          ; GetProcAddress 包装
  00126da  mov   qword [rip+0xd1af], rax ; 存入全局函数指针槽
  ```
  全部 Zw*/注入 API（@0x128f0-0x12bd5、@0x13ce8-0x13fb4 两张名表）逐条解析进全局槽——**反静态导入表扫描**，与壳的「仅 kernel32/user32 静态导入」互补。
- 反作弊自检组件：`RtlGetCurrentPeb`、`GetShellWindow`、`ZwQueryInformationProcess/Thread`、`RtlWow64GetThreadContext`、令牌/SID（`RtlValidSid`、`RtlConvertSidToUnicodeString`）。
- 该区域**没有任何游戏偏移常量**：对 {0x42c36c0, 0x4402f0, 0x444f968, 0x6965e0, 0x6b65e0, 0x42c2b10, 0x46b882, 0x2cb7bf0} 精确 u32 扫描，injector/strheap/payload_data 三区 **0 命中**。→ 游戏内部知识在另一个组件（游戏内模块），不在注入器。

## 5. payload 解密字符串堆（dump/region_1c188847000，53KB）——游戏 Lua 证据核心

该 RW 区是**混合符号哈希表**（记录形态 `len:u32 + 字符串 + NUL + 8~16 字节标签/密钥 + NUL 填充`；堆空块链表指针覆写了部分串首字节，产生截头碎片，如 `ateThreadEx`=CreateThreadEx、`adInitThunk`=BaseThreadInitThunk、`etmetatable`=setmetatable）。可辨认符号全清单：

**A. ntdll/内核线程-fiber 执行面：**
```
ZwCreateThreadEx        @0x00090
FatalExit               @0x00336 / 0xc106 / 0xc356 / 0xc3e0 / 0xc450
BaseThreadInitThunk     @0x00340 / 0xc360
LdrInitializeThunk      @0x00620 / 0xc010
ConvertThreadToFiber    @0x00530 / 0xc1b0
ConvertThreadToFiberEx  @0x006d0 / 0xbfd0
(CreateThreadEx)        @0x00614 / 0xc000 / 0xc054 残片
ZwOpenFile              @0x00464 / 0xbd94 / 0xbf14 / 0xc0a4 / 0xc124 / 0xc234
File                    @0xbf8a
```

**B. 游戏 Lua / FrameXML / 脚本面：**
```
*.lua                   @0xc03a   （前接 14 字节标签 b7 d7 a3 b5 a0 a4 a7 d7 aa c1 ac a5 a0 b5）
(s)etmetatable          @0x003f4 残片 etmetatable
(met)atable/(getmet)atable @0x00db8 残片 ootable
Distanc(e)2D            @0x00b44 残片 tDistance2D → FrameXML 全局函数 Distance2D
...ndStateType          @0x011a4 残片（13 字符后缀，疑 BlendStateType/CommandStateType）
MoveTo                  @0x01259（前 4 字节 "peed" @0x01254 疑 ...Speed）
...toryFolders          @0x015b4 残片（HistoryFolders/DirectoryFolders）
z0123456789             @0x00574（字符集尾部）
```

**C. 混淆存储**：每条明文串后随一份等长乱码（流式密钥，非单字节 XOR/ADD——已 256 全量暴力，无产出）。`(c, k)` 成对字节高熵段（如 @0x11ac `8d d9 70 d9 76 d9 ...` 19 组，高字节恒定）= 每条串一个密钥的加密副本，**防内存字符串扫描**设计。

- B 组与 A 组同表 → **同一组件（游戏内模块的符号解析表）同时需要 ntdll 线程/fiber API 与游戏 Lua 全局名**。
- `Distance2D` 是游戏 FrameXML 提供的全局 Lua 函数（2D 距离计算，常用于移动/目标逻辑），不是 OS/系统符号；它的出现只能说明 payload 的游戏内模块要**按名解析游戏 Lua VM 里的全局**（等价于 `lua_getglobal(L, "Distance2D")` 或经 FrameXML 查找）。
- `*.lua` 通配符 = **枚举磁盘 .lua 文件**（PrimeKitCore.lua 就在 rundll32 可访问的目录里）。

## 6. Lua 执行机制：候选排序与证据

> 说明：游戏内模块本体未被捕获（见 §8），以下排序依据 §3-§5 全部字节证据 + 我们自己的 8 通道对照实验。

### #1 【最可能】游戏内模块 + 游戏自己的 Lua VM，在「VM 重入边界/帧边界」执行解密脚本

证据：
1. **喂源码不是喂字节码**：全库 `\x1bLua`（`1b 4c 75 61`）0 命中（code32/loader/img17m/pay22m/dump/dump2/PrimeKitCore.bin 全扫）；PrimeKitCore.lua 是 base64 单行（42944 字符 → 32208 字节 = 16×2013，分组对齐），熵 7.993——**源文本加密形态**，必须解密后经某 Lua 编译器编译；库中无 lua_ 符号、无 LuaJIT 痕迹（`luajit`/`LuaJIT`/`lua_push`/`luaD_`/`luaV_` 全 0 命中）→ 编译器只能是**游戏自己的 luaV/luaD**。
2. 游戏 Lua 全局名（Distance2D、setmetatable）出现在 payload 的解密符号表 → 游戏内模块解析游戏 Lua VM 状态并按名取全局——**跑在游戏 VM 内**的直接证据。
3. 自包含 118KB 注入器太小不含 VM；17MB 壳体虽无法排除但形态（VMProtect 高熵）与「需要游戏 VM」的证据链矛盾，不存在「自带 VM 还要 *.lua + 游戏全局名」的合理动机。
4. 授权密钥走服务器（RSA-2048 尺寸块）→ 脚本解密密钥不在本地 → 密钥→解密→喂 VM 的流程在游戏内或注入侧完成，与 PrimeKit「服务器下发输出循环」商业模式吻合。

执行方式（推断，标注 [INFERENCE]）：游戏内模块在游戏**自己已经合法重入 Lua 的位置**（典型的：游戏每帧的 Lua 调用入口、事件分发、或 patch 游戏内某个由 C 调 Lua 的站点）把排队的解密脚本经 luaL_loadstring/lua_pcall 等价物交给游戏 VM，或把 CastSpellByID 等保护 API 的调用以「游戏自己的一次 C→Lua 调用」形式落地。这天然是**完整 VM 状态、无中途重入**的安全点。

### #2 【子机制，高置信】fiber/独立线程调度模型

证据：`ConvertThreadToFiber(Ex)` + `LdrInitializeThunk` + `ZwCreateThreadEx` + `BaseThreadInitThunk` 同表共现。经典搭配：
- 劫持游戏线程在**帧边界/自己的 C 入口**（非 VM 中途）→ `ConvertThreadToFiber` 把游戏线程转 fiber → 自建 worker fiber 跑解锁逻辑 → 每帧切回。或：
- `ZwCreateThreadEx`（以 `LdrInitializeThunk` 作 trampoline 隐藏入口）建隐藏线程，只做「安全点检测 + 投递」，真正执行仍在游戏线程。
[INFERENCE] 对我们 0x46b882 崩的规避正是这一条：**绝不在 luaV_execute 指令流中途调 C 闭包**。

### #3 【无法证实也不矛盾】c.f patch / 保护标志 patch（"unlocker" 本义）

- ADDON_ACTION_FORBIDDEN 类 unlocker 的行业标准做法是 patch Lua API 保护检查（或 c.f 指针换到自写函数）。我们 dump 里没有游戏内模块，直接证据为零；但产品名（unlocker）、服务端 Secret 值设计、以及 payload 需要 *.lua/游戏全局名三者共同支持「patch 后由游戏正常路径执行」。
- 若走此路，CastSpellByID 的调用由**游戏自己的 luaD_call** 发起（在游戏的帧循环里），VM 状态完整——同样规避 0x46b882。

### #4【证伪】内嵌 Lua 解释器
- `\x1bLua` 0 命中；`lua_State`/`lua_push`/`luaD_`/`luaV_` 0 命中；LuaJIT 0 命中；118KB 注入器反汇编无任何 VM 循环特征。唯一可能藏 VM 的 17MB 壳体按 §6#1 证据 1/2/3 排除。

### #5【证伪】与我们相同的「hook lua_State + VM 中途调 scheduler」路线
- 解密区域里游戏 RVA 常量 0 命中（§4 末）；无任何 hook 相关符号（sethook/LuaHook/hooksecurefunc 全 0 命中）；且该路线在我们手上已被证明必崩（0x46b882 NULL+0x20，重入态），商业产品不会选必崩路线。

### #6【弱/排除】延迟脚本队列 [g+0x50]
- 无法证实也未证伪（该假说本来就连我们这边都未验证）；但 #1/#2 的证据链已给出更自然的解释。

## 7. 直接回答任务问题

**Q：emo 是否也会在 VM 执行中途调 scheduler？**
A：所有证据指向**不会**。它的执行模型是「注入器 + 游戏内模块」，游戏内模块用游戏自己的 Lua VM 与全局表工作（Distance2D/setmetatable 证据），调度载体是 fiber/隐藏线程（ConvertThreadToFiberEx/ZwCreateThreadEx 证据），没有我们那套 hook 常量与 VM 中途调用痕迹。

**Q：它如何避免 0x46b882 NULL+0x20 AV？**
A：[INFERENCE，基于字符串证据 + 行业形态] 三个互补机制：
1. **执行点选择在重入边界**：通过游戏自己发起 C→Lua 调用的站点（或 fiber 等待的帧边界）进入 Lua，此时 lua_State 的 ci 链、L->top、hook 计数器全部自洽；CastSpellByID 这类 C 闭包若被执行，也是经 `luaD_call` 的完整路径而非裸调函数指针，0x46373a→…→0x46b882 链上的对象（我们的 NULL+0x20，疑似 Unit/SpellCast 上下文）由游戏的正常调用现场提供。
2. **先解保护再执行**（unlocker 本义）：保护检查被 patch 后，不需要「绕过游戏的调用约定」，走游戏原生路径即可。
3. **不在游戏线程之外调游戏代码**（我们已证伪外来线程）：fiber 模型保证所有 Lua 操作发生在游戏线程的执行上下文里。

## 8. 未决问题与下一步

**证据边界（诚实声明）**：游戏内模块（真正含 Lua 执行逻辑的那块代码）没有出现在任何 dump 中：
- dump2/region_7568f000（17MB 映像）= 壳加密态（全块熵 8.00，无 MZ/PE、无字符串）；
- dump2/region_7411c000（22MB EXECUTE_READ 映像）= **全零**（被擦除或 VMP 保护页读失败）；
- 解密的 118KB 注入器 + 字符串堆里游戏 RVA 常量 0 命中。

**下一步（如需游戏内模块本体）**：
1. 真游戏注入后即时 dump（被 libxell 反篡改拦——需与我们的内核对抗策略结合）；
2. 或断点在注入器 `ZwMapViewOfSection`/`CreateRemoteThread` 出参处抓被写入的游戏模块内容（rundll32 宿主侧无游戏反作弊，断点自由）；
3. 或从服务器流量（fake_serv.py 框架已有）MITM 拿授权密钥解 PrimeKitCore.bin（2048 字节块为 RSA-2048，密钥协商若可复现即可解 32208 字节脚本，直接看到它如何调游戏 API）。

## 9. 附：本次验证过的搜索负结果（防重复劳动）

| 目标 | 范围 | 结果 |
|---|---|---|
| `\x1bLua` 字节码头 | 全部 bin | 0 |
| `CastSpellByID`/`RunScript`/`RunMacroText`/`hooksecurefunc`/`sethook`/`scriptErrors`/`GetErrorMessage`/`=(load)` | 全部 bin | 0 |
| `lua_State`/`lua_push`/`lua_call`/`luaD_`/`luaV_`/`luajit`/`LuaJIT` | 全部 bin | 0 |
| 游戏 RVA {0x42c36c0,0x4402f0,0x444f968,0x6965e0,0x6b65e0,0x42c2b10,0x46b882,0x2cb7bf0}（u32 精确） | 注入器/字符串堆/payload 数据区 | 0 |
| 同组常量 ±0x1000 滑窗 | code_736c1000.bin | 命中均可证伪为指令字节/UTF-16 文本巧合 |
| 单字节 XOR/ADD 暴力（256 全 key） | 字符串堆/payload 数据区/注入器区 | 无新明文（混淆用流式密钥） |
| `146.19.173.8`/`news.html`/`25392`/`25393` | loader_dump.bin | 0（运行时解密） |
