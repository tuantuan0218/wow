> STATUS: DESIGN-SNAPSHOT(2026-12-27 · 基于 main@a38d373 · 现役状态以 tools/README.md + .longtask/current.md 为准)
> OWNER: tuantuan0218
> DATE: 2026-12-27

# cu-bridge 重写规格（bridge v2）

> 对象：`tools/bridge/bridge.ps1`（104 行，Lumine2 模型的"眼和手"：snap/click/key/type/rect/restore）。
> 本文 = 十条指控 C1-C10 逐条核实（行号证据）+ bridge v2 重写规格。
> 证据基线：CONTRACT.md §7 铁律、AGENTS.md:21 硬约束、tools_wininput.py / send_cmd.py / press_macro.py 已验证配方、
> pixelbridge.py PostSender/_stamp_press/tap_skill、tools_keymux.py、tools_preflight.py、.longtask_progress.md M4 根因、
> .longtask_current.md Lumine2 短板。

---

## 一、十条指控核实表

| # | 指控 | 结论 | 行号证据 |
|---|------|------|---------|
| C1 | snap 用 CopyFromScreen 抓屏幕坐标，未按铁律用 PrintWindow | **证实** | L62-68：`snap` 分支 `Bitmap($w,$ht)` + `Graphics.FromImage` + `CopyFromScreen($r.L,$r.T,…)`，源坐标来自 L37 `GetWindowRect`（屏幕物理坐标）。CONTRACT.md:217-218 铁律原文："真机截屏必须用 `PrintWindow(PW_RENDERFULLCONTENT)`，不能用 `mss`：MT4 / 宿主窗口会抢前台，`mss` 抓到的是别人的窗口"。CopyFromScreen 与 mss 同类（抓屏幕桌面），窗口被遮挡/抢前台时抓到别人窗口；pixelbridge.py:1599 也记载"游戏窗口必须可见且不被遮挡"这一限制从未解决 |
| C2 | click/key/type 默认无前台判据；click 移动真实光标 | **证实** | 全文无一处 `GetForegroundWindow`。L70-81 `click`：仅 `if ($fg) { Focus-Wow }`（L71）才抢前台，否则 L72 `SetCursorPos`（移动真实光标）+ L76/78 `mouse_event` 注入**当前前台任意窗口**。`key`（L82-86）、`type`（L87-102）同样：不带 `-fg` 时键直接打进前台。违反 AGENTS.md:21 硬约束"键盘注入前判前台==Wow"；press_macro.py:69-71 `foreground_is_wow` 与 pixelbridge.py:1883-1890（2026-11-30 实弹事故：selftest 把 '.' 发进别的窗口）都是本仓已有教训。`SetCursorPos+mouse_event` 还会真实移动用户鼠标 |
| C3 | RawKey 不发扫描码，keybd_event(vk,0) | **证实** | L45-50：`RawKey` 两处 `keybd_event($vk, 0, 0/2, …)`，扫描码参数恒 0。本仓正确配方三处：tools_wininput.py:77（`wScan = MapVirtualKeyW(vk,0)`）+ :80 返回值检查 + :62-70 x64 INPUT 40B 结构体；send_cmd.py:95-101 `tap`（`scan=MapVirtualKeyW(vk,0)`）；press_macro.py:61-66。M4 根因①（progress.md:3517-3519）反证本客户端对注入事件内容敏感（scancode-only 不可见，必须 wVk+scancode 齐发）——事件字段该填的必须填，`vk,0` 是半残事件 |
| C4 | type 双回车无聊天框状态检测；中文 VkKeyScan SKIP 静默截断 | **证实** | L89 首个 `RawKey 0x0D`、L101 尾部 `RawKey 0x0D`，中间 L91-99 逐字符，**无双 ESC 清态**（send_cmd.py:142-147 明载：聊天框/菜单已开时第一个 RETURN 变成"发送/关闭"而非"打开聊天"，故先双 ESC）；L92-93 `VkKeyScan=-1` 时仅打一行 `SKIP-CHAR <ch>` 后 `continue`，收尾 L102 仍输出 `TYPED $a1` → 中文/非 ASCII 文本被**静默丢字符且回执报成功**。对照 send_cmd.py:163-165（skipped>0 → 判 FAIL"命令已被截断，未可靠送达"）+ :125-132 `ctrl_v` 剪贴板通道（中文走 Ctrl+V）。退出码恒 0，下游模型无法察觉截断 |
| C5 | 完全绕过 keymux 互斥 | **证实** | 全文 0 处 keymux/stamp/free。对照：pixelbridge.py:1649-1659 `_stamp_press`（发键后 stamp 到 keymux.json）、tap_skill L1675/1680 每次发键必 stamp；tools_keymux.py:52-57 `free()` 是 keeper 发键前让路门；keymux 存在的根因就是跨进程同抢 GCD 吞键（tools_keymux.py:4-6"开怪 8→5→6→7 四键挤兑实证"）。bridge 不 stamp → keeper 看不见它的键，照抢 GCD；bridge 也不 free → 与 keeper/pixelbridge 互吞 |
| C6 | SetProcessDPIAware 调用时机错误（进程初始化后设置无效） | **证实** | L24 声明、L32 `[void][BW]::SetProcessDPIAware()`。MSDN：SetProcessDPIAware 必须在进程创建任何窗口/任何 DPI 相关 API 之前调用；pwsh/powershell 主机进程的窗口早已创建（pwsh 7.2+ 清单已声明 PerMonitorV2），此调用返回 FALSE 且被 `[void]` 吞掉 → 进程 DPI 语义实际由主机清单决定，GetWindowRect/CopyFromScreen 的坐标是逻辑 px 还是物理 px 不可控。正确修法：线程级 `SetThreadDpiAwarenessContext(PMv2)`（运行期随时可设，finally 恢复）或至少检查返回值并报错 |
| C7 | 无审计账本无回执 | **证实** | 全文无 jsonl/账本/时间戳/耗时/动作结果结构。输出仅 L68 `SAVED`、L80 `CLICKED`、L85 `KEY`、L102 `TYPED`、L60 `RESTORED` 一行纯文本；L42/L72 `[void]`、L76/78 `mouse_event`（void API）返回值全部丢弃，投递失败被记为成功（wininput.py:17-18 明载此教训："返回 False 时调用方必须当失败处理…投递失败被误记为成功 → 后续逻辑全错"） |
| C8 | $proc='Wow' 取第一个 MainWindowHandle 多开会错 | **证实** | L33：`Get-Process $proc -ErrorAction SilentlyContinue | Where { $_.MainWindowHandle -ne 0 } | Select -First 1`；param 块 L4-12 无 `-pid`。多开（双开/小号）时"第一个"由进程枚举顺序决定，桥会静默把点击/按键发给不是目标的那个客户端，且 snap 抓错号后模型决策全错 |
| C9 | 无 IsIconic 检查、无重试、ErrorActionPreference=Stop 裸奔 | **证实** | L13 `$ErrorActionPreference='Stop'`，全文无一处 try/catch/finally：中途任一非终止错误抛 Stop → 脚本中断，可停在 Shift 已按下未抬起（L96-98 之间）、key 已 down 未 up（L46-48 之间）——键位卡死直接污染后续所有输入；L37 `GetWindowRect` 前无 `IsIconic`（最小化窗口 rect=(-32000,-32000)，L72 SetCursorPos 会把光标/点击送到屏幕角落错乱位）；click/snap/restore 均无重试与超时 |
| C10 | 零测试，不在 preflight/pytest 体系 | **证实** | tools_preflight.py 全文仅覆盖 tools/*.py 语法编译、wininput 40B、buff_keeper、shellcode（L40-83），无任何 bridge.ps1 项；AGENTS.md:26-28 验收=verify-longtask+pytest+preflight，均不含 bridge；tools_README.md:39 把 bridge/ 归档为"独立小工具，无产线依赖"——恰恰是模型直连的输入通道，反而零门禁 |

**总裁定：C1-C10 全部证实，无一推翻。** 该 104 行脚本在"眼"（C1/C6/C9 抓错窗、坐标漂移）、"手"（C2/C3/C4 打错窗、残事件、假成功）、"纪律"（C5/C7/C8/C9/C10 无互斥、无账本、无锚定、无兜底、无测试）三面全部不达标，与 owner "computer use 有严重漏洞" 的判定一致。根因：bridge 是 Lumine2 线的独立小工具，从未接入 wow 产线沉淀的配方体系（wininput/send_cmd/keymux/preflight 四件套都没接）。

---

## 二、bridge v2 重写规格

### 0. 总原则
- **配方继承优先**：眼=PrintWindow（CONTRACT §7），手=SendInput 40B+scancode+返回值检查（tools_wininput.py），中文=剪贴板 Ctrl+V+双 ESC（send_cmd.py），互斥=keymux 文件协议（tools_keymux.py），门禁=preflight（tools_preflight.py）。bridge v2 是这些已验证配方的 PowerShell 落地，不发明新机制。
- **fail-closed**：任何判据不满足 → 结构化拒绝（JSON ok:false + code），绝不静默降级继续打。
- **单进程单职责**：每次调用一个动作、一行 JSON 回执、一条 jsonl 账本，退出码 0/1 语义不变。

### 1. 眼：snap（PrintWindow 截屏）
- 调 `GetClientRect`+`ClientToScreen` 取客户区，`PrintWindow(hwnd, hdc, PW_RENDERFULLCONTENT=0x2)` 抓**窗口自身表面**（被遮挡也有效），不再 CopyFromScreen。
- DPI：动作开始处 `SetThreadDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2=-4)`，保存旧 context，`finally` 恢复；删除 `SetProcessDPIAware`（修 C6）。所有 GetWindowRect/ClientToScreen 在 PMv2 线程内取值=物理 px，回执带 `dpi`。
- 最小化语义：`IsIconic(h)` 为真 → 结构化拒绝 `{"ok":false,"code":"MINIMIZED"}`（snap 不做 ShowWindow 抢救——恢复窗口动作显式走 `restore` 子命令并回执）。
- 失败语义：PrintWindow 返回 0 / 保存抛异常 → `{"ok":false,"code":"PRINTWINDOW_FAIL|SAVE_FAIL","detail":…}`，退出码 1。
- 黑帧检测：抓完对位图做非零像素采样（多点位 GetPixel），全黑/全同色 → `code":"BLACK_FRAME"`（DX 独占全屏等 PrintWindow 失效场景，提示改用 restore+前台路径）。
- `rect` 子命令保留，回执加 `pid`/`hwnd`/`dpi`/`iconic` 字段。

### 2. 手：click/key/type（统一 SendInput 配方）
- Add-Type C# 内声明与 tools_wininput.py 同构的 INPUT/KEYBDINPUT/MOUSEINPUT union，启动自检 `sizeof(INPUT)==40`（x64），不等→拒绝启动（C3/C9）。
- key：`SendInput` down→hold→up，`wVk=VK`、`wScan=MapVirtualKeyW(vk,0)` 双填，`SendInput` 返回值必须等于投递事件数，不等→`ok:false code:SENDINPUT_PARTIAL`（C3）。
- click 判据链（修 C2，顺序固定）：
  1. `GetForegroundWindow()==target_hwnd`？
  2. 否 → **不带 -fg：结构化拒绝** `{"ok":false,"code":"NOT_FOREGROUND","fg_pid":…}`，绝不抢前台、绝不注入（继承 pixelbridge.py:1883 事故护栏精神）。
  3. 带 `-fg`：显式抢前台 `SetForegroundWindow`（配合 `keybd_event Alt` 释放前台锁的经典姿势或 `SwitchToThisWindow` 兜底），450ms 后**复核** `GetForegroundWindow()==hwnd`；成功 → 回执 `focus:"granted"` 继续；失败 → `ok:false code:FOCUS_FAIL` 中止。
  4. `IsIconic` 检查同上。
- click 执行：记录旧光标 `GetCursorPos` → 目标坐标转客户区屏幕坐标（PMv2 线程）→ `SetCursorPos` → SendInput 鼠标 down/up → **恢复原光标位置**（减少对用户真实鼠标的永久扰动，回执 `cursor_restored:true/false`）。
- key/type 无 -fg 时同样走判据链 1-2（默认拒绝）。

### 3. 互斥：接入 keymux（PowerShell↔python 文件协议）
- 协议与 tools_keymux.py 完全同构：`keymux.json` 单条 `{"pid":<int>,"t":<epoch秒>}`；**写**=写 `keymux.json.tmp` 后 `Move-Item -Force`（对应 python `os.replace` 原子替换）；**读**=try/catch，损坏按 (0,0) 处理。
- 路径解析：脚本定位 `..\keymux.json`（bridge.ps1 在 tools/bridge/ 下，keymux.py 在 tools/ 下），可用环境变量 `KEYMUX_PATH` 覆盖；不存在时视为空闲并照常继续（与 python 端宽容口径一致）。
- 探活：`Get-Process -Id <pid> -ErrorAction SilentlyContinue` 为 null → 死进程当不存在（对应 python `_alive` 口径"探不动宁可让路"改为 PS 端等效实现，注明差异）。
- 每个注入动作（click/key/type）**前**调 `Test-KeymuxFree`：1.4s 窗口内有其他活进程 stamp → `ok:false code:KEYMUX_BUSY last_pid age_ms`，不注入（修 C5）；**后**调 `Write-KeymuxStamp`。snap/rect 不参与（只读动作）。

### 4. 回执：jsonl 账本
- 每动作一行 JSON 追加到 `$env:KEYMUX_BASE/bridge_log.jsonl`（默认 `.longtask/tmp/bridge_log.jsonl`，不写 C 盘——AGENTS.md:16 硬约束），字段：`ts(ISO8601)/cmd/args/ok/code/hwnd/pid/dur_ms/sendinput_ret/focus_before/focus_after/detail`。
- stdout 同时输出**同一行 JSON**（模型消费），`stderr` 只放人读诊断；账本写失败静默（协调层不许拖垮动作，同 keymux.stamp 口径）。
- 旧纯文本行（SAVED/CLICKED/KEY/TYPED）由 `BRIDGE_V1_OUT=1` 开关重放，见 §8。

### 5. 中文/长文本：type 通道
- 文本含非 ASCII 或长度 >32 → **剪贴板通道**（send_cmd.py 配方）：`Set-Clipboard` → 双 ESC 清态（各 120ms）→ `SendInput` RETURN 开聊天 → Ctrl+V（VK_CONTROL+VK_V，均带扫描码）→ RETURN 发送；回执 `channel:"clipboard"`。
- 纯 ASCII 短文本 → 逐字符 SendInput（VkKeyScanEx + shift 修饰，带扫描码）；`skipped>0` → `ok:false code:TRUNCATED skipped:[…]`，退出码 1（修 C4 假成功）。
- type 不再**无条件**首尾回车：新增 `-nochat` 开关（发裸文本不碰聊天框）；默认行为（首尾回车）保留以兼容现网。

### 6. 进程锚定：PID 级（修 C8）
- 新增 `-pid <int>`：优先级最高，直接 `Get-Process -Id`，校验进程名与 MainWindowHandle≠0，否则 `ok:false code:BAD_PID`。
- 未给 -pid：枚举全部 `Get-Process Wow` 有主窗口者；恰 1 个 → 用它；≥2 个 → `ok:false code:"AMBIGUOUS_PROCESS","candidates":[{pid,title}…]`，**绝不 Select -First 1**；0 个 → NOWOW（保留旧错误名）。
- 回执永久携带 pid+hwnd，账本可回溯"当时打到的是哪个客户端"。

### 7. 测试：接入 preflight + 真机验收（修 C10）
- preflight 新增 `bridge` 段（pwsh 可用则跑，不可用报 SKIP 并显式标黄）：
  1. 语法：`[System.Management.Automation.Language.Parser]::ParseFile(bridge.ps1)` 错误数==0；
  2. 静态铁律 grep（解析 AST 后断言）：出现 `CopyFromScreen`→FAIL；出现 `SetProcessDPIAware(`→FAIL；`keybd_event|mouse_event`（裸 API 注入）→FAIL；`SendInput` 后必有返回值比较→必查；`IsIconic`/`GetForegroundWindow`/`keymux` 至少各出现一次；
  3. `-DryRun` 离线套件：`rect/snap/click/key/type` 各跑一遍 dry-run（跳过真实注入，照常走判据链与回执生成），断言：输出为合法单行 JSON、schema 字段齐全、NOT_FOREGROUND/AMBIGUOUS_PROCESS/MINIMIZED 三类拒绝路径可注入参数触发、退出码 0/1 正确。
- 真机验收（一次性，产线前）：①`rect` 与游戏实际窗口尺寸一致（DPI 100%/150% 各验一次）；②snap 打开图非黑帧且内容正确（人眼比对）；③notepad 在前台时 `click/key` 得 NOT_FOREGROUND 拒绝且 notepad 无输入；④`-fg` 抢前台后 CLICKED 落点正确、光标被还原；⑤type 英文 `/reload` 生效、中文命令经剪贴板通道生效；⑥发键后 keymux.json 的 pid 为 bridge 的 pwsh pid、keeper 在 1.4s 内让路；⑦账本 jsonl 每步一行且字段齐全。

### 8. 向后兼容清单
| 旧面 | v2 处置 |
|---|---|
| 命令 `rect/snap/click/key/type/restore` | 全保留，语义不变 |
| 位置参数 `a1`（路径/VK/文本）、`-x -y -btn -path -proc` | 全保留；`-btn` 默认 right、`-proc` 默认 'Wow' 不变 |
| `-fg` | 保留，语义收紧为"显式抢前台+复核+回执"（原为"无判据直接抢"） |
| `restore`（ShowWindow 9 + 抢前台） | 保留，加 IsIconic 判据与回执 |
| 输出 SAVED/CLICKED/KEY/TYPED/RESTORED 纯文本 | 默认改为单行 JSON；`BRIDGE_V1_OUT=1` 时**追加**输出旧格式行（消费方灰度期双读） |
| 退出码 0 成功/1 失败 | 不变，且失败必附 JSON code |
| 新增 | `-pid`、`-DryRun`、`-nochat`、`KEYMUX_PATH`、账本 |

### 9. 残余风险（按危害排序）
1. **单键盘共享**：bridge 走 SendInput/前台路径，模型按键与用户物理键盘同队列互顶（current.md:55"bot 跑时用户别碰键盘（单键盘互斥）"）。缓解=NOT_FOREGROUND 默认拒绝 + keymux 让路 + click 还原光标；根治需后台通道（PostSender 路线，其 lParam 扫描码二次校验配方见 pixelbridge.py:1587-1590），v2 预留 `-ch post` 实验开关。
2. **PrintWindow 黑帧**：DX 独占全屏/特定驱动下 PW_RENDERFULLCONTENT 可能返回黑图，模型瞎眼。缓解=黑帧检测显式报错（不静默存黑图）+ 真机验收项②。
3. **注入静默吞**：M4 根因②证明存在按"来源二进制"拦截合成输入的进程层拦截（火绒嫌疑，progress.md:3521-3523 对 .venv314 python 实锤）；pwsh 若被同样拦截，SendInput 返回 1 但事件丢失，回执无法察觉。缓解=动作后可选回读 `GetAsyncKeyState` 佐证 + 真机验收项⑤（位置响应验证），验收不过即说明 pwsh 命中同类拦截，需换宿主（同 PYTHONPATH 桥思路：换已放行的宿主二进制）。

---

## 附：旧脚本删除策略
v2 落地并过真机验收后，`bridge.ps1` 原文件移 `tools/_bak/bridge_v1.ps1`（AGENTS.md:17 备份纪律），`tools_README.md:39` 的"独立小工具，无产线依赖"表述同步改为"bridge v2：接 keymux/preflight 门禁，模型输入通道"。
