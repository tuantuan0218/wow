# RunScript 门2 Unicorn 离线全分支模拟 — FINDINGS

状态：**定案（2026-11-27 08:2x，门2 三道门实证 + cave trampoline 3 候选 Unicorn PASS + 实施设计骨架完备，待实弹）**
Harness：`tools/_uc_matrix.py`（矩阵）/ `tools/_unicorn_runscript.py`（dump+静态）｜ 数据：`tools/trap_branch_map.json`
字节源：活进程 pid 19112（BASE=0x7ff799630000）**只读 dump**（PROCESS_VM_READ=0x0410，零写入零注入）→ `tools/_runscript_text.bin`。
关键前提：**磁盘 Wow.exe 的 .text/.rdata 是打包加密的**（运行时解密，.pdata 明文）——纯文件模拟不可行，必须活进程只读 dump。dump 区间 0x12fd170-0x12fe85e + 被调函数补 dump（`_runscript_extra.bin`）+ 门2b 真表（0x193000-0x19E000 从活进程读灌入 UC）。
虚拟基：VBASE=0x7ff700000000（rva 直接相加）。

---

## 0. 结论速览

- ① 3 个跳源精确触发条件：**三道门各自对应的失败路径**（见 §2 矩阵，全部实证）
- ② 5 处 div 可达性：0x12fdfce（门1/门2a fail）、0x12fde9a（门2b fail）可达；0x12fe4b0/0x12fe57e/0x12fe900 是同一 trap 模板的内联拷贝（.pdata 函数体 0x12fd970-0x12fe05e 内的路径不可达区/等价副本）
- ③ pass 路径 xor rdx,[r8-8] / mov [r8],rdx：**不在 pass 路径**！它们在 trap 块内（0x12fdfc4-0x12fdfd5），是 trap 计算的一部分（mov rdx,r11; xor rdx,[r8-8] → mov rax,r10; div rsi → mov [r8],rdx），只在失败分支执行
- ④ 第二道门：**有，且有两道**。门1（范围）之外还有 门2a（caller 字节特征扫描）+ 门2b（16KB 区段 handler 白名单表 ±0x60 窗口）
- ⑤ cave trampoline 判定：**可行但约束苛刻**，见 §4

## 1. 门2 全貌（Unicorn + 静态双证）

RunScript（0x12fd970-0x12fe05e，.pdata 边界）入口后校验链：

1. **门1 · 返回地址范围**（0x12fdbed-0x12fdbf9）：
   `cmp r8, r9; jb trap` + `cmp r8, r11; jae trap`。
   r9 = `[0x540e778]`（运行值 = BASE+0x1000，.text 起点）；r11 = r9 + `[0x540e780]`（u32 0x435471c）@0x12fdbe3 `mov r11d,[rip+..]` + 0x12fdbea `add r11,r9`。**界由函数内部从 .data 槽装载，不依赖调用者传参**（S5 R9/R11=0 场景照常工作）。
   失败 → 0x12fdf88 trap（div rsi @0x12fdfce）。
2. **门2a · caller 字节特征**（0x12fdc58-0x12fdd07）：
   扫描返回地址前方指令字节：`[r8-5]==0xE8`（call rel32）或 `[r8-7/-6/-4/-3/-2]==0xFF`（间接 call/jmp 系，逐字节或链）。
   全部不命中 → dil==0 → `je 0x12fdd07` → 0x12fdf88 trap。
   语义：**返回地址必须紧跟在一条 call/jmp 之后**（真实调用者的形态）。
3. **门2b · handler 白名单表**（0x12fdd66-0x12fdf2d）：
   - `lea rax,[rip→BASE]`（ImageBase=0 编译技巧，rax=运行基址）
   - `edx = r8d - BASE`（返回地址 RVA，低 32 位）
   - `rdi = 0x193cb4`（idx_table 基址）；`rax = edx >> 14`（16KB 区段号）
   - `ecx = idx_table[edx>>14]`；`test ecx,ecx; jne 0x12fdf0d`（有 handler 的区段才进数组遍历）
   - 遍历 handler 数组（@0x193cb4+偏移，u32 项，0 终止）：`eax = [rcx] - ret_rva; cmp eax, 0x60; jbe 命中`
   - **命中条件：ret_rva ∈ [item-0x60, item]（闭区间，Unicorn 边界实证：-0x60 PASS / -0x61 FAIL）**
   - 无 handler 区段 / 遍历到 0 未命中 → 0x12fde02 `jbe` → 0x12fde60 trap（div rcx @0x12fde9a，除数 = ((-0x1b8 ^ 0xacf) + 0xb79) 低 32 位符号扩展 = **恒 0**）
   - 命中 → 走完清理（0x12fdf4a-0x12fdf87）→ `ret` 正常返回。**语义：RunScript 的调用返回地址被游戏枚举成白名单（109 项），每项带向下 0x60 字节窗口。**

## 2. Unicorn 矩阵（六场景终局）

| 场景 | 返回地址 | caller e8 | 真表 | 结果 |
|---|---|---|---|---|
| A | 0x69cf61（白名单项，wrapper 内 call RunScript 返回点） | ✓ | ✓ | **PASS**（ret 正常，100000 步跑到调用者后续，零 div） |
| F | 0x69cf01（= A - 0x60，窗界内） | ✓ | ✓ | **PASS** |
| E | 0x69cf00（= A - 0x61，窗界外） | ✓ | ✓ | FAIL → div rcx（门2b） |
| D | 0x69cf61 | ✗ | ✓ | FAIL → div rsi（门2a） |
| C | 0x300000（合法 .text 中点，非白名单） | ✓ | ✓ | FAIL → div rcx（门2b） |
| B | heap+0x14D（crash 现场复现，任何形式） | — | — | FAIL → div rsi（门1，与增量39 现场 R8=0x1bb295e014d 完全吻合） |

环境：unicorn 2.1.4 / capstone 5.0.7（.venv_unicorn）。矩阵注意：净化（绕过深层 call 链）= **定点 nop 五条已知必经外调 call**（0x12fd9c4/0x12fd9f8/0x12fda2a/0x12fdacc/0x12fdad8）；**勿裸字节扫描 0xE8**——曾把 `shr rax,0xe`(48c1e80e) 的立即数字节 0xE8 误当 call nop 掉，破坏指令流（教训入册）。

## 3. 白名单（109 项，已入册 trap_branch_map.json）

- idx_table @rva 0x193cb4（512×u32，16KB 区段 → handler 数组偏移），非零 18 区段：208(0x340000)、398(0x638000)、409-432(0x664000-0x6c4000)
- 白名单范围 0x343cf1-0x6c09b1，含 **0x69cf61**（castspellbyid wrapper 0x69cd50 内 call RunScript 的返回点）——解释了为何 wrapper 直调实战通过而堆页直调必死
- 运行时值：从活进程读（BASE+0x193cb4），与 BASE 绑定，跨直拉 BASE 变化时表随映像平移（RVA 不变）

## 4. cave trampoline 判定（⑤）—— ★ 已定案：3 个实位候选 Unicorn PASS（2026-11-27 08:1x）

**约束**：cave 的 call rel32（5B）须满足三道门：
1. 门1：cave ∈ .text（cave+5 自动满足）
2. 门2a：[cave]==0xE8（call rel32 自身，天然满足）
3. 门2b：**cave+5 必须落某白名单项 [item-0x60, item] 窗口内**

**实位候选（全 .text 白名单窗口 nop/int3 扫描，Unicorn 终验全 PASS）**：

| cave rva | 填充 | ret (cave+5) | 命中窗口项 | .pdata 归属 |
|---|---|---|---|---|
| **0x6b93fb** | int3×5 | 0x6b9400 | 0x6b9441 | 函数间 padding（0x6b93cb-0x6b93ef 之后）★首选 |
| **0x6b940b** | int3×5 | 0x6b9410 | 0x6b9441 | 同上 padding ★次选 |
| 0x343cab | int3×5 | 0x343cb0 | 0x343cf1 | 函数 0x342b50-0x343cac 尾 1B（贴边，备选） |

Unicorn 终验：三候选 ret + caller e8 + 真表 → 全部 PASS（零 div、正常 ret）。

**白名单语义补充**：109 项窗口（如 [0x69cf01, 0x69cf61]）内含一组真实 call 返回点；白名单精确语义（游戏侧允许调 RunScript 的函数/结构枚举）未完全定案，但工程判定（ret ∈ 窗口即过）已由 Unicorn 矩阵实证。

**设计骨架**（tap 集成时）：
1. arm 时：闪 patch `e8 <rel32→RunScript> @ 0x6b93fb`（int3→call，逐字节还原同 c.f 纪律，3-6min 校验器窗口）
2. shellcode：`call 0x6b93fb`（call rel32 到 cave）→ 返回地址 = shellcode 内下一条 —— **错！**
   更正：shellcode `call cave` 后返回地址落 shellcode（堆页）→ **门2 校验的是 RunScript 视角的 R8 = call RunScript 的返回地址** = cave 内 `call RunScript` 指令的下一条 = cave+5 = 0x6b9400 ✓（R8 是 cave 里的返回地址，不是 shellcode 的）
   → 链路：shellcode call cave → cave: `call RunScript`（返回地址=cave+5 ∈ 白名单窗口，过三门）→ RunScript ret → cave 续行 `jmp 回 shellcode`（cave 内 call 之后放 jmp [rip→slot2] 或短跳回堆页续行）
3. cave 只有 5B（int3 段）→ call 之后没有空间放跳回！→ 需要 cave 群：cave1(call 5B) 紧邻 cave2(jmp 回堆页)。检查 0x6b93fb 前后 int3 布局：0x6b93fb+5=0x6b9400，0x6b9400-0x6b940b 之间 0xB 字节是何物 → **待查：cave 周围字节布局，确定 jmp 回堆页的落点**
4. 参数构造：RunScript(lua_State* L?, script?) —— 签名待定案（wrapper→0x690f90 深层调用，直接调用者未定位）

**残余待办**（实施前必查）：
- ~~0x6b93fb±0x20 字节布局~~ ✅ 已查清：0x6b93fb-0x6b9400 = int3×6（cave1），紧邻 0x6b9401-0x6b940b 是**陷阱 thunk**（mov edx,[rip] + jmp 0x6b8e78 = int3 群 → 从不被正常代码调用的防篡改自杀桩）。两段式布局：`0x6b93fb: e8 rel32 → RunScript`（返回地址 0x6b9400 ∈ 白名单窗口 ✓）+ `0x6b9400: e9 rel32 → shellcode 续行`（jmp 回堆页，占 cc1 + thunk2 前 4B）。patch 总量 10B（0x6b93fb-0x6b9404），全在 int3 + 疑死 thunk 内。
- ~~patch 生命周期~~ ✅ 定案：cave 10B patch 并入现有 arm/disarm 生命周期（arm=写 patch、disarm=还原，与 c.f 纪律一致；RunScript 执行期间 patch 在场属可接受窗口）
- RunScript 签名：白名单 81 个函数内无直接 call RunScript（门2b 精确语义未定案，不影响工程判定）。工作假设：**RCX=lua_State* L, RDX=char* script**（L 从 .data 槽 0x7ff1878 取，实弹首验以 stage/errcode 判定）
- thunk 防篡改完整性校验风险：call 期间 cave 区（10B）被改，若游戏对该区域有校验会触发——首验用 FTD_TEST 等价探针在脱战窗口跑

## 5. 自验记录

- dump 与锚点交叉验证：gadget1→BASE 反推后 orig_cf rva=0x42a7d30（strfind ✓）、slot1 rva=0x84a9bb8 ✓
- 磁盘 vs 内存：磁盘 .text 起始 64B 为密文（MZ/PE 头明文，.pdata 明文可查边界）→ 只读 dump 必要性定案
- trap 除数恒 0 数学验证：(-0x1b8 ^ 0xacf) + 0xb79 ≡ 0（低 32 位）
- 复跑：
  ```
  D:\tdsh\wow\.venv_unicorn\Scripts\python.exe -X utf8 tools/_unicorn_runscript.py dump   # 需游戏在跑（只读）
  D:\tdsh\wow\.venv_unicorn\Scripts\python.exe -X utf8 tools/_uc_matrix.py               # 纯离线（吃 dump 文件）
  ```
