# 交接：路 B —— 定位暴雪自研 VM（专项操作手册）

前提文档：D:\tdsh\wow\HANDOFF.md（总交接，必读的坑与教训、可用原语、工具清单）
本文件只讲：怎么找到暴雪自研 VM（跑 /run 和 addon 的真 Lua）。

---

## 目标定义

游戏里跑着两个"Lua"：
- 标准 Lua 5.1 残留（0x40a 区，死代码，已完整解析——**不要再去**）
- **暴雪自研 VM**（跑 /run、addon、C_Timer——真身，位置未知 ← 本手册的目标）

自研 VM 的已知事实：
1. 它执行 `/run print("hi")`（聊天输出 hi 实测）
2. 它执行 C_Timer.After 定时器（100 tick 实测）
3. 它的 UnitHealth 返回 Secret 值（HPProbe v2 注释）
4. 它的 CastSpellByID 报 Usage 参数错（ForeverHub 捕获，userScriptsDisabled=false）
5. 它**不用明文 API 名**（RunScript/CastSpellByID/UnitHealth 在 .rdata 0 匹配——子串级搜索 api_name_scan.py 静默失败待修，但 null-terminated 版本确认 0）
6. **它的 Usage 帮助文本在 .rdata 明文存在**（见 B4，唯一的字符串突破口）

## 可用原语（唯一可靠的三个）

1. 外部 ReadProcessMemory 任意读（✓ 畅通；guard 页返回失败不崩）
2. 进程内注入（CreateRemoteThread+LoadLibraryW ✓ 实战成功；运行中游戏可行）
3. 进程内 ReadProcessMemory(self)（✓ 安全读，guard 页不崩）+ SuspendThread（✓ 可用）
   注意：进程内直接解引用 guard 页 = GUARD_PAGE 崩溃（实测 2 次）；GetThreadContext 被剥

## 已排除方法（勿重复）

| 方法 | 结果 |
|---|---|
| 血量单值扫描（1523/1545） | 6714/5023 命中，无用户多值配合不可收敛 |
| [100,8000] 三帧差分 | 6090 万候选（范围过滤失效） |
| vtable 驱动对象扫描 | 74 万引用全是字符串池/音频 |
| 移动 NPC 差分 | 34545 假移动对（音频小整数浮点） |
| 坐标指纹 | 131 命中全是 UI 参数 |
| guard 页（0x104）栈枚举 | 140 个 1MB 大块非线程栈 |
| 0xcc 段 | segment heap 元数据，92 假命中 |
| 音频缓冲排除后寄存器扫描 | GetThreadContext 被剥（空转） |
| 字符串 "RunScript"/"UnitHealth"（null 结尾） | .rdata 0 命中（API 名非明文存储） |
| 命令历史缓冲回溯 | 命中的全是聊天序列化副本（魔数 0x73726032） |
| chunkname "=(command)" | 0 命中（自研 VM 不用标准格式） |

## 假阳性源黑名单（命中先对号）

1. **音频缓冲**：0x3d/0x3e 开头 float 对（PCM 0-0.6），模仿一切变化数据——坐标/血量扫描头号噪声
2. **聊天序列化缓冲**：魔数 0x73726032 递增 + 堆指针组 + UTF-8 聊天全文——**搜任何命令/文本都会命中它**（含 /run 命令原文！），识别法：上下文找 0x4000400000000000（double）与 0x0041d8 块尾
3. **guard 页密文**：0x404 保护区（2.7GB），外部读出的是密文 float 巧合
4. **segment heap 元数据**：0xcc 段（0x3000 guard + 0x9000 RW 交替）
5. **0x40a 死代码区自身**：标准 Lua 5.1，别再用它的布局（tt==8 是错误假设）

---

## B1（30 秒）：修 api_name_scan.py 静默失败

现象：api_name_scan.py 输出 "rdata 0MB" 后静默——rd() 读 .rdata 失败或进程变了。
检查：游戏 PID（Get-Process Wow）是否 20812；不是就改脚本头 PID。确认 rd(BASE+0x42be000, 0x1000) 返回非空。
修好后重跑 null-terminated 搜索确认（应仍为 0，证明 API 名非明文）。

## B2（核心突破口，1-2 小时）：Usage 文本反查 CastSpellByID 的 C 实现

**原理**：ForeverHub 捕获的错误 "Usage: CastSpellByID(spellID[, target])" 是**暴雪 VM 的 C 函数**生成的（参数检查失败时 luaG_typeerror 类调用）——**这个 Usage 字符串在 .rdata 明文存在**（错误消息格式串），**引用它的代码 = CastSpellByID 的 C 实现的参数检查段**——**反汇编它 → 第一参数 = VM 上下文指针 → 全部字段访问 = 暴雪 VM 布局**！

步骤：
1. 全 .rdata 搜精确串（注意是**格式串**，可能带 %s 或分段）：
   - `b"Usage: CastSpellByID"` 或 `b"CastSpellByID(spellID"` 或 `b"spellID[, target]"`
   - 工具：tools/cmd_hunt.py 改 needle（已验证的搜索框架）
2. 对命中 rva 跑 rip-rel 扫描（tools/clean_xrefs.py 的方法：0F B7/48 8B/48 8D 指令头验证 + numpy 穷举）
   - **注意**：引用可能是 `lea rdx, [rip+X]`（错误消息参数）——直接命中
3. 命中的代码地址 = CastSpellByID_C 的参数检查段 → .pdata 找函数边界 → 反汇编全函数
4. **提取 VM 上下文（第一参数 rcx）的全部字段访问** → 重建暴雪 VM 布局（tools/layout_rebuild.py 的方法）
5. **向上找 L**：CastSpellByID_C 的调用者（E8 扫描）= Lua 调度器 → 调度器持有 L → **L 的存储位置**（全局/对象字段）

验收：得到"暴雪 VM 上下文指针的有效地址"（堆或映像 .data），且其字段访问模式与反汇编吻合。

## B3（B2 的加速替代，30 分钟）：UnitHealth 的 Secret 检查代码

**原理**：UnitHealth 返回 Secret 值 = 返回值被包装（Secret 结构/标记位）——**检查代码在 UnitHealth_C 的返回路径**——**特征**：返回后调用某个"标记函数"。
步骤：同 B2，但锚点换 `b"UnitHealth"` 的**错误消息**（"Usage: UnitHealth(unit)"? 或 HPProbe v2 的 pcall 失败信息）。
备选锚：`b"attempt to compare"`（0x40a54a0 是死代码的 ordererror——**活 VM 的对应函数在别处**，搜活版：`.rdata` 里第二个 "attempt to compare"（死代码已占一个 @0x40a54a0 附近，**活版在别的 rva**）——活版引用者 = 活 VM 的比较指令 = **luaV_execute 活身**！

## B4（B2/B3 成功后的收尾，1 小时）

1. 用重建的暴雪 VM 布局重扫（tools/layout_rebuild.py 方法 + refcount_l3.py 引用计数）
2. L 到手 → 写入 probe 共享内存 cfg（lua_probe7 框架的命令通道）
3. 进程内调用验证：probe7 扩展 cmd=2（远程调函数）——调 index2adr 等价物读栈顶
4. 接 pixelbridge：血量数据 → PBRotate 的 _G.PBRNextSpellID 同款全局导出 → 施法链修复（两段式宏）

## 风险与回退

- B2 的 Usage 串若也是间接引用（哈希）→ 转 B3 的第二个 "attempt to compare" 锚（活版）
- 反汇编发现 VM 上下文经过包装（L 外层结构）→ 记录包装偏移，继续追真身
- 全部锚失败 → 回路 C（驱动级）或路 A（addon 生态够用论）

## 环境快照（执行前核对）

- 游戏 PID：Get-Process Wow（20812 或更新；守护器 spawn_watch_v3 可能已自动注入 probe7——先查 shm Global\PBProbe6Shm 心跳）
- BASE：0x7ff778000000（跨重启不变，但每次新会话先 enum_modules.py 验证）
- 编译器：D:\tools\w64devkit\w64devkit\bin\gcc.exe
- probe 通信：Global\PBProbe6Shm（probe6/7 协议见 lua_probe6.c 头注释）
