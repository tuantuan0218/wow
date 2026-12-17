# RunScript 门2 Unicorn 离线全分支模拟 — FINDINGS（终版 2026-11-27 07:52）

状态：**终裁完成**。subagent 两轮静默夭折后由主会话接手：其遗留 JSON 的「白名单 109 点 / qword 处理表」模型被证伪，门结构、trap 语义、可行性判定全部由可复现脚本在活体字节上实证。
字节源：活体 RO dump（零写入零注入，铁律五）→ 落盘后全离线。**磁盘 PE 该区为壳态**（与活体逐字节不一致 5846/5870），一切分析以活体 dump 为准。
虚拟基：VBASE=0x7ff700000000（rva 直接相加）。

---

## 0. 五问终答

**① 3 个跳源精确触发条件**（gate1 范围校验，0x12fdbed 起）：
- `0x12fdbf0 jb 0x12fdf88`：R8 < R9（.text 下界 BASE+0x1000）
- `0x12fdbf9 jae 0x12fdf88`：R8 ≥ R11（.text 上界 BASE+0x435571c）
- `0x12fdd07 je 0x12fdf88`：调用者形态扫描全不中——ret-5..ret-1 间无 `E8 rel32`，也无 `FF /2|/4`（modrm.reg∈{0x10,0x18}）形态（gate2a，0x12fdc58-0x12fdd07 五连查）
- pass 路径：gate1 过 → `0x12fdc02 jae 0x12fdc58`（clc 保证必跳）→ gate2a → E8 形态直跳 0x12fdd10 → gate2b

**② 5 处 div 可达性**（.pdata 修正：不是同一个函数体）：
- RunScript 主体 = 0x12fd970-0x12fe05e（0x6ee），只含 2 处：
  - `0x12fdfce div rsi`——gate1/gate2a fail 落点（rsi=0 → Security Crash 340，两次实弹炸窗口即此处）
  - `0x12fde9a div rcx`——gate2b fail 落点（rcx=sign-extend(0)）
- 0x12fe4b0/0x12fe57e 属兄弟函数 0x12fe060-0x12fe62a；0x12fe900 属 0x12fe630-0x12febfa（同模板克隆，与 RunScript 调用路径无关）

**③ 多态自校验在 pass 路径是否触发**：**不触发**。`xor rdx,[r8-8]` @0x12fdfc7 与 `mov [r8],rdx` @0x12fdfd5 都在 trap 块内（gate1/2a fail 之后）；pass 路径是干净 epilogue（0x12fdf76-87：`mov rbx,[rsp+0x98]; xor eax,eax; add rsp,0x60; pop; ret`）。cave 方案无调用点字节混入约束、无 [r8] 回写副作用。

**④ 第二道门**：实锤两道，都在「返回地址合法」之后：
- gate2a（0x12fdc58-0x12fdd07）：调用者必须形似 call（E8 或 FF /2|/4）——cave 的 `call rel32` 天然满足
- gate2b（0x12fdd66 起）：**按返回地址本身判定**——`mov edx,r8d`（取 low32）→ `shr rax,0xe`（16KB 桶）→ `mov ecx,dword[0x193cb4 + 桶*4]` → 非零则从 `0x193cb4+ecx` 起 walk dword 至 0，命中→0x12fdf4a pass 清理链；未命中/桶零→0x12fde00→0x12fde60→**div rcx**。内部比较谓词被混淆未完全逆向，但已建立实证判定器（§3）。该表区是**运行期状态**（磁盘≠内存），桶键含 low32(BASE)，随 boot 漂移。

**⑤ cave trampoline 判定**：**原设计（任意 .text code cave）死刑**——任意地址实证 div rcx（C1/C2/N1）。**修订设计 v2 可行（有条件）**：返回地址必须落在 gate2b 通过地址上。产线 11 字节补丁形态已在通过地址实证 PASS（P1），同形态在坏地址 FAIL（N1）——判别完全由地址决定（P1/P2 同 48 步同路径，ret 处字节无关）。

## 1. Unicorn 终裁矩阵（tools/_gate2b_verdict.json）

| case | ret | 邻域 | 判定 |
|---|---|---|---|
| L1-L4 | 0x638781/0x699af1/0x69aab1/0x343cf1 | 活体真实字节 | **PASS** |
| C1/C2 | 0x300000/0x123456 | 伪造 E8→RunScript | DIV@0x12fde9a |
| C3 | 0x69eaa1（紧邻 L2） | 伪造 E8 | PASS（通过地址成簇） |
| **P1** | 0x699af1 | **产线形态**：call@0x699aec(E8→RunScript) + ret 处 FF25→slot2(0x84a9ef8，堆续行) | **PASS** |
| P2 | 0x699af1 | 仅 call，ret 处真实 nop | PASS（与 L2 同 48 步） |
| N1 | 0x300000 | 同产线形态 | DIV@0x12fde9a |

## 2. 产线配方：cave trampoline v2 =「实证选点 nop 雪橇 trampoline」

每 boot 序（全部 RO + 离线，实弹仅最后一步）：
1. RO 读 `0x193cb4` 起 1MB（walk 目标 0x1f35xx 在 span 内，一份 dump 足够）→ `_table_raw.bin`
2. 离线 Unicorn 验证候选点：`python tools/_unicorn_gate2b.py`（改 ret_rva/call_at 即测新点；PASS 才准入）
3. 闪 patch 11B @call_at：`E8 rel32→RunScript` + ret 处 `FF 25 disp32→.data slot2`（slot2 先 WPM 写堆续行地址，还原时一并清）；调用后逐字节还原（同 c.f patch 毫秒窗纪律）
4. 本 boot 已验证通过点：0x699af1（邻域 16B 全 nop 雪橇，patch 窗 0x699aec-0x699af6）、0x638781、0x69aab1、0x343cf1、0x69eaa1——选点空间充足，可程序化枚举（桶 dword 小值/可读 → Unicorn 复验）

## 3. 风险与未竟
- gate2b 内部谓词未完全逆向（混淆 walk）——依赖实证判定器，**每 boot 必须重验**（表区运行期生成）
- 仿真 PASS ≠ 游戏 PASS 终审：21ms 实弹首验按「未验证靶=可能带走整个窗口」纪律——先 strlen 复验基本盘，trampoline 单发、脱战、auto_recover 在场
- 子代理遗留 whitelist 109 点已证伪（0/109 E8→RunScript）并废弃；其 4 个抽样地址经实证恰好 gate2b 通过（来源不明，仅作候选复用）
- 若游戏更新改表区初始化/混淆布局：判定器自动失效（Unicorn 断言不 PASS 即拒），fail-closed

## 4. 工具与复跑
```
python tools/_unicorn_gate2b.py    # 终裁矩阵（离线；需 _runscript_text.bin + _table_raw.bin + _walk_targets.json）
python tools/_gate2b_raw.py        # 每 boot RO 取证：表区 1MB + 站点 E8 验证 + walk 目标采样
python tools/_gate2b_live.py       # 每 boot RO 取证：桶扫描 + 子数组 walk（v1，判读留档）
python tools/_gate_verify.py       # 门结构容错反汇编（活体 dump 字节，穿混淆区）
python tools/_chunks_decode.py     # extra.bin 五分块判读（已证非子数组，留档）
```
字节档案：`_runscript_text.bin`（函数体 ±0x800，pid 19112 base 0x7ff799630000）、`_table_raw.bin`（0x193cb4+1MB）、`_walk_targets.json`（0x1f3504/0x1f3506 各 4KB）。


---

## 6. 实弹终局（2026-11-27 09:1x，用户离场授权实施）：用户态全路径闭合——**RunScript 封存**

Unicorn「可行」与 OS 现实之间隔着**进程内存保护**（模拟器看不见的墙）：

| 尝试 | 结果 | 根因 |
|---|---|---|
| A. .text cave patch（终裁配方 P1 @0x699aec） | **WPM 拒** | 全 .text `PAGE_EXECUTE_READ(0x20)`，`NtProtectVirtualMemory`→`0xC0000045`（PAGE_PROTECTION_FAULT）、`NtWriteVirtualMemory`→`0x8000000D`；`VirtualProtectEx` 同拒（err 87），`PAGE_EXECUTE_WRITECOPY(0x80)` 亦拒——内核/AC 级 MEM_IMAGE 写保护，任意页/任意新保护值一律硬拒 |
| B. 三件套（低地址伪装页 0x690000 + FF15 call + 门1 界槽闪改） | Unicorn T1/T2/T3/T4 全 PASS → 实弹 **WPM 拒** | 门1 界槽 0x540e778/0x540e780 在 **.rdata**（rva<0x5c9e000），同 MEM_IMAGE 硬拒；界为 RunScript 函数内从槽装载（S5 已证非调用者传参） |
| C. 高地址堆页 low32 伪装 | 逻辑死刑 | 门1 64 位区间比较（`cmp r8,r9`=REX.W），堆地址 high32≠BASE high32 必炸；区间内 0x7ff799630000+0x699af1 是映像占用不可分配 |
| D. 诱导游戏自身调用点 | 不可控 | 通过点=游戏内部固定调用流，无外部触发面 |

**闭合论证**：门1 要求 R8 ∈ .text 64 位区间 → call 指令须在 .text 内 → .text/.rdata 全部不可写（实验覆盖 WPM/NtWrite/NtProtect×3 保护值/全页扫描）→ 唯一可写 = 堆 + .data → 堆地址必炸门1 → **用户态（无内核驱动）RunScript 直调不可达**。

**已实施**（flash_tap.py `flash_runscript` v2）：三件套代码保留 + 双预检 fail-closed（界槽可写性 + cave 页幂等复用）——未来 build 若解除 MEM_IMAGE 加固，命令自动可用；否则入口即拒并指明原因。

**残余路径（超出用户态项目边界，立项候选）**：内核驱动改 .rdata 界槽（一次 12B 写）或改进程页保护；或游戏自身 RunScript 调用流的触发面逆向（如聊天宏/插件 API 间接达 RunScript）。


---

## 7. 出生窗口侦查（2026-11-27 16:4x，emo 路线判据实验）：出生期 patch 不存在可用窗口

用户问「emo 是怎么做的」→ 实验验证 emo 式「出生期写入 .text」在本 build 是否可行。两轮实验（tools/_birth_probe.py / _birth_probe_v2.py）：

**轮 1（出生态可写性矩阵）**：进程出生、模块映射完成瞬间——
- .text 0x699aec（终裁 cave 点）：**读✓ 写✓**（且 VirtualProtectEx 0x40 成功——防护未上锁）
- .rdata 界槽 0x540e778：写✗（PAGE_READONLY，同运行期）
- .data slot1：写✓（对照）

**轮 2（解密窗口探测，59927 轮 500µs 高频监控）**：0x699aec 字节「壳态(f1…)→明文态(0000000090…)」转变发生在 t=0.199s；**同一监控轮试写已被拒**——「解密完成↔防护上锁」窗口 < 0.5ms，不可用。

**合并定案**：出生早期 .text 可写但内容是未解密密文（patch 会被游戏自己的解密覆盖）；解密完成瞬间防护同步上锁（亚毫秒窗口）。**emo 式「出生期 .text patch」在本 build 无可用窗口。**

**emo 的 Lua 执行路径推定**（用我们已实证的拼图反推）：出生注入 DLL（我们已实证：外部分配+CreateRemoteThread ✅）→ 进程内 hook **运行时数据**（gt 函数表指针 / lua_State）而非代码 → 用已注册白名单 C API 完成 施法/读数据——正是本项目 tap 通道已闭环的同一能力。**emo 大概率同样无法直调 RunScript**（同样的门1/门2 在它们面前也在）。


---

## 8. 内核驱动路线 · 可行性侦查（2026-11-27 18:5x，纯只读零修改）

用户裁决启动驱动路线，第一步侦查（注册表/进程枚举，无任何系统修改）：

**绿灯**：
- HVCI（内存完整性）关闭 → 漏洞驱动手动映射路线无 OS 级硬阻挡
- Wow 非 PPL（全程全权限句柄成功实证）→ 无进程级额外保护
- 无独立反作弊驱动进程（仅战网客户端；Warden 在游戏进程内）
- 目标动作极小：驱动只做一次 12B 写 .rdata 界槽 → 风险面窄
- 下游能力已闭环：界槽一改，flash_runscript v2 三件套立即可用（tap 通道直调 RunScript）

**黄灯/缺口**：
- 签名强制默认开（启动选项无 TESTSIGNING）→ 驱动加载二选一：a) bcdedit 开测试签名+重启；b) 漏洞驱动手动映射（工作区仅有网游输入类 .sys，无已知内核读写漏洞驱动——需获取）
- 无 WDK/VS 内核开发环境（需 EWDK 或用现成漏洞驱动省掉自研）
- ObCallbacks：游戏剥外部句柄已实证——内核态驱动可自建句柄预期可绕，需驱动加载后第一个实验验证
- Warden 对任意 Lua 执行的行为检测面未知（RunScript 执行留 Lua 侧痕迹，日志/计数可能被服务器采样）

**验收能力现状盘点**（用户问「能控制多少看见多少」）：
- 能控制：tap 施法（CastSpellByID 任意技能，落地实证）、白名单 C 函数、宏通道
- 能看见：pbread 决策直读、aura/心火秒数、截图；血量数值被 Secret 机制挡（只能==问询，HPProbe v3 待 /reload）
- 不能：任意 Lua（RunScript——本驱动路线的目标）

**待用户裁决**：加载方式（测试签名 vs 漏洞驱动获取）→ 决定后进入驱动开发/获取阶段。
