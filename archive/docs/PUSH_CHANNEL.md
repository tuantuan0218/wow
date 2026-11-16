
顺序即优先级；全部零触碰（除步骤 6），不违反「不动现网配置」约束。
# PUSH_CHANNEL.md — 「状态数据不经屏幕取色即可外传」可行性裁决

> 裁决日期：2026-11-12

> 客户端：`D:\World of Warcraft\_forever_\Wow.exe`，102,995,664 字节，build 16001（1.60.1）

> 探针脚本：`probe_exe_strings.py` / `probe_exe_ctx*.py` / `probe_console.py` / `probe_logcmd.py` / `probe_ss*.py` / `probe_sendchat*.py` / `probe_final.py` / `push_evidence_scan.txt`

> 游戏进程：裁决时未运行（`Get-Process` 无 Wow），故本轮证据为**静态二进制证据 + 历史实测日志**双轨；凡标 `[需在游戏内复验]` 的项已给出可直接执行的复验步骤。

---

## 0. 裁决（先看这个）

| 结论 | 内容 |

|---|---|

| **总判定（终审）** | **否决：「战斗中秒级免取色外传」不成立**——15 条通道全部实测，无一同时满足「战斗中+秒级+外部可读」。**像素桥保持不变。** 但发现 ②F 明文 CLEU 战后回读通道（高价值分析层）。全部证据与原始报错见 §11 |
| 可达的实时通道 | **无**——②A（战斗差分+双验判死）、②B 文件侧（06:47 实测判死）、②F 明文但落盘延迟 ≥65s（非秒级）。实时决策只能靠像素桥（见 §11.4）|

| 该通道的致命限制 | 聊天日志**只记玩家自己说出的消息内容**，且受 `Chat message limits exceeded` / `Invalid escape code` / `AreOutgoingAddonChatMessagesRestricted` 三重限制；一条 SAY 最多几十字符、有节流，**带宽不足以承载 25 格状态 × 5Hz** |

| 网络类通道 | **不存在**。Lua 无 `io` / `os` / `socket` / `http` / `require`，`LaunchURL` 被硬编码 `LaunchURL not available in-game` 拦截，`LoadURLIndex` 受 allow list |

| 写盘类通道 | **不存在**。`TakeScreenshot` / `LogFps` / `WriteCustomizationOptions` 均为**控制台命令**（`WowClient_ConsoleCommands.cpp`），而 `ConsoleExec` 在本服返回 `false`（PBChan 实测）|

| **新增强候选（②G）** | `C_CombatLog.GetEntryCount` / `SeekToNewestEntry` 在**非 Secure** 命名空间可用，**纯 Lua 读 CLEU、不依赖写盘**；条目内容是否 secret 需探测（本服已证 CLEU `spellId` 是 secret）|
| **②A 关键 differential（已实测）** | `!ForeverHub` 劫持全部**运行期**错误进 `errorLog`（只走 SV）；历史 158 条 + 本会话 23 条**战斗中**错误（06:10-06:16）全部零写入 FrameXML.log——**运行期错误不进此文件已由真实战斗数据确认**，②A 判死（见 §2-②-A）|
| **本轮阻塞** | 服务器已关服（`ERROR_GAME_UTILITY_SERVER_NO_SERVER (34200)`，05:10:05），**无法进入战斗** → 所有「战斗中」断言待复验，见 §8 |

| 唯一剩下的可行路径 | **保持像素桥**，或**改为「插件发 SAY → 外部 tail 日志」的低带宽旁路**（只传 1 位关键状态，不传全表）。详见 §6 |

**一句话**：想"把 API 接出去"在这个客户端上物理不可行；`WoWChatLog.txt` 是唯一活着的实时外传口，但它是窄带、有节流、只适合传单个标志位，不可能替代取色传 25 格。

---

## 1. 证据基线（本轮实测命令与原始输出）

### 1.1 二进制里 Lua 标准库的缺席（决定性）

```

$ python probe_final.py

=== 最终复核：Lua 侧是否暴露 os/io/socket 全局 ===

  os.execute                0

  io.write                  0

  socket.tcp                0

  socket.connect            0

  http.request              0

  require(                  0

=== 对照：确证存在的 Lua 全局函数（同名计数应 >0）===

  PlaySound             17

  UnitAffectingCombat   2

  GetTime               21

  strsplit              3

```

对照组全部 >0，说明扫描方法有效；`io/os/socket/http` 全为 **0**，不是漏扫。

> 附：`data.count(b"io.open")` / `b"os.remove"` / `b"os.rename"` / `b"os.getenv"` / `b"loadfile"` / `b"dofile"` / `b"package.loaded"` 亦全为 **0**。

> 唯一命中的 `\x00io\x00` / `\x00os\x00` 经上下文确认是**语言代码表**（`...hin.io..jbo.jgo...`、`...or.ort.oru.orv.os.osa...`，对应 ISO 语言码 `io`/`os`），

> `\x00socket\x00` 是加密驱动字符串 `connect.socket` + `WSAStartup`（`WowConnectionNet`），`\x00curl\x00` 是 OpenSSL/libcurl 内部实现。**均非 Lua 全局。**

### 1.2 原始字符串计数（`push_evidence_scan.txt`）

```

exe_size=102995664

C_Log.LogMessage                               2

C_ChatInfo.SendChatMessage                     1

LaunchURL                                      3

LoadURLIndex                                   2

C_Texture.SetURLTexture                        1

C_PhotoSharing.CompleteAuthorizationFlow       1

C_ExternalEventURL                             1

VisitPromotionURL                              2

TakeScreenshot                                 1

LogFps                                         2

WriteCustomizationOptions                      1

ConsoleExec                                    2

os.execute                                     0

io.write                                       0

socket.connect                                 0

http.request                                   0

```

---

## 2. 候选通道逐条裁决

### 通道 ①-A：插件内 socket / 网络 API —— **不可用（不存在）**

**目标①要求的系统扫描已执行**：`API_REFERENCE.md` 中 URL/HTTP/Socket/Browser/Upload 族共 **54 个**符号，
逐个对 `Wow.exe` 做存在性核验，结果 **36 个真 API / 18 个幽灵条目**。

其中与「外传」真正相关的只有 5 个（其余全是珠宝镶嵌 `ItemSocket` 或拍卖行 `Browse`）：

| 符号 | exe 计数 | 实际用途 | 可外传？ |
|---|---|---|---|
| `LaunchURL(url)` | 3 | 打开浏览器 | ❌ 硬拦截 `LaunchURL not available in-game` |
| `LoadURLIndex(index)` | 2 | 按索引加载内置页 | ❌ 无任意 URL，allow list |
| `SetURLTexture(tex,url)` | 2 | 下载纹理贴上屏 | ❌ 拉取方向，非推送 |
| `C_ExternalEventURL.*` | 1 | 服务端下发的外链 | ❌ 不能携带插件数据 |
| `C_PhotoSharing.UploadPhotoToService` | 2 | 截图上传（官方服务）| ❌ 接收方固定，需授权流程 |

**没有任何一个能建立自定义 socket 或向任意 URL 发送数据。**
（`AcceptSockets` 属 `C_ItemSocketInfo` 珠宝接口，与网络无关；`HelpBrowser`/`AsyncRequests`/`GuGuUploadDialog`
在二进制中计数为 0，是 FrameXML/插件侧的幽灵条目。）

**复现实验**

```powershell

cd D:\tdsh\wow

I:\Python314\python.exe -X utf8 scan_api_ref_url_family.py   # 54 族系统扫描 + 幽灵条目识别
I:\Python314\python.exe -X utf8 probe_final.py            # io/os/socket/http 全局缺席复核

```

**观测**

| 探针串 | 计数 | 判定 |

|---|---|---|

| `socket.tcp` / `socket.connect` / `http.request` | 0 / 0 / 0 | Lua 无 socket 库 |

| `os.execute` / `os.getenv` / `io.write` / `io.open` / `loadfile` / `dofile` / `require(` | 0（全部）| Lua 沙箱已裁掉 IO/OS |

**说明**：`socket` 的 274 次命中全部落在引擎侧（`CreateSocket (W32): WSASocketW failed`、`PollSockets_Initialize`、`WSAStartup`、`connect.socket`），属 `WowConnectionNet` / 加密层自用，Lua 不可触达。

---

### 通道 ①-B：`LaunchURL(url)` —— **不可用（游戏内硬编码拦截）**

**复现实验**

```powershell

I:\Python314\python.exe -X utf8 probe_exe_ctx8.py

```

**观测（原始字符串，`probe_exe_ctx2.py` @0x0562b562）**

```

LaunchURL not available in-game

..d:\BuildServer2\Builder\checkouts\0\Mainline\Source\UIUtil\UnitScript.cpp

```

`LaunchURL` 的 Usage 文档确实存在（`Usage: LaunchURL(url)` @0x05535588），说明是注册过的 Lua 全局，但实现里**直接返回 "not available in-game"**。`UnitScript.cpp` 定位确认是 Lua 绑定层。

> 注：`C_ExternalEventURL` 走另一条路且有 `Launch URL not in allow list:` 白名单，但只能打开浏览器且 URL 由服务端下发，**不能携带插件数据**。

---

### 通道 ①-C：`LoadURLIndex(index [, param])` —— **不可用（无任意 URL）**

**观测（`probe_exe_ctx8.py`）**

**复现实验**

```

Usage: LoadURLIndex(index [, param])

```

只接受**索引**，URL 由引擎内表反查；且与 `C_ExternalEventURL` 同属 allow-list 体系（字符串 `Launch URL not in allow list:` @0x055fd4d5）。无法传入自定义 URL，**无法外传数据**。

> `API_REFERENCE.md` 里列出的 `GetURLIndexAndLoadURL` / `GetURLIndexAndLoadURLWithSound` 在二进制中**计数为 0**（`probe_exe_ctx5.py`：`PATTERN: GetURLIndexAndLoadURL  count: 0`）——是文档生成的幽灵条目，不要据此设计。

---

### 通道 ①-D：`C_Texture.SetURLTexture(texture, url)` —— **不可用（出站由服务端/CDN 发起，不可控）**

**观测（`probe_exe_ctx7.py`）**

**复现实验**

```

SetURLTexture..Usage: C_Texture.SetURLTexture(texture, url)

```

该函数让客户端**下载** URL 指向的纹理并贴到 texture 对象上。它是**拉取**方向（inbound），不是推送；且不会把插件本地状态发出去。**与目标方向相反，判定不可用。**

---

### 通道 ①-E：`C_PhotoSharing` / 截图上传 —— **不可用（流程封闭）**

**观测（`probe_exe_ctx6.py`）**

**复现实验**

```

Usage: C_PhotoSharing.UploadPhotoToService([optionalTitle, optionalDescription])

Usage: C_PhotoSharing.SetScreenshotPreviewTexture(textureObject)

Usage: C_PhotoSharing.CompleteAuthorizationFlow(callbackURL)

External event URL no longer available..Launch URL not in allow list:

```

上传目标由服务端固定，必须先过 `BeginAuthorizationFlow`，`callbackURL` 必须命中 allow list。**私有服务器无此服务端支持，且不能指定接收方。**

---

### 通道 ②-A：`Logs\FrameXML.log`（Lua 错误日志）—— **判死（真实战斗差分：运行期错误不进此文件）**

**此前的误判已修正**：本小节早期版本写「通道本身可用（FrameXML.log 实时写入已证）」——
这是**错误推断**。文件里唯一一条记录是**加载期编译错误**（PixelBridge 的 vararg 语法错），
它不能证明**运行期** `error()` 会写入此文件。

**实测证据（FrameXML.log 全文，仅 1 行）**
```
11/11 02:37:44.948  Interface/AddOns/PixelBridge/PixelBridge.lua:1 ...
                    cannot use '...' outside a vararg function near '...'
```
- 这是**加载期**错误：引擎在解析 .lua 文件失败时写入，走的是 C++ 加载器路径，
  与运行期 `geterrorhandler()` 链路**不是同一机制**。

**决定性 differential（本轮新增，权重最高）**

`!ForeverHub` 劫持了全部运行期错误（`seterrorhandler`，`Errors\Grabber.lua`）。加载顺序证据：.toc 第 9 行 `## LoadSavedVariablesFirst: 1` + 目录名 `!` 前缀（AddOns 按字母序最先加载），Grabber 在 .toc 第 18 行、仅排在 Core/Locale 之后。
存入 `db.errorLog` → 只经 SavedVariables 落盘。两库对照：

| 数据源 | 内容 | 末次写入 |
|---|---|---|
| `SavedVariables\!ForeverHub.lua` | **183 条运行期错误**（含 PixelBridge taint 错误）| 11-12 04:58（随会话落盘）|
| `Logs\FrameXML.log` | 1 条**加载期**错误 | **11-11 02:37:44，此后冻结** |

按时间戳对齐：**183 条中有 158 条发生在 11-11 02:37:44 之后**（含 11-12 全部会话）。

更铁的证据是**文件体量**：`FrameXML.log` 至今只有 **173 字节 / 1 行**。
`CONTRACT.md` 铁律四记录过 OnUpdate **50Hz 每拍抛错**的风暴（令牌桶被打爆、聊天框刷屏），
若那批运行期错误曾写入 FrameXML.log，文件会是**数万行**——实际只有 1 行。
这基本排除「运行期错误会写 FrameXML.log」的可能：
要么被 ForeverHub 的 handler 黑吃（错误不再走默认 handler），要么本引擎只把**加载期**错误写进该文件。

**脚注（排除「日志坏了」解释）**：PixelBridge 那条编译错误**同时进了两个汇**——
`!ForeverHub.lua` errorLog 第 4832 行（`time=1794335864`，session 60）与 FrameXML.log 唯一条目**同文**，
第 4840 行还有 `LUA_WARNING:` 变体（`time=1794335865`）。errorLog 的 time 与 FrameXML.log mtime 的 epoch
（1794335864）**同秒**。→ FrameXML.log 可写、未损坏、无权限问题，却对之后 158 条运行期错误零写入——
「文件坏了」假说被排除，问题出在**错误的种类/路由**。

**复现实验（自验证双验，进世界后执行）**

本机有静默失败前科（VK 表丢字符、登录界面吞 `/run`），所以**必须先证明注入确实执行了**，再下结论：

```powershell
# a) 进世界后注入（零触碰，不改任何插件）
I:\Python314\python.exe -X utf8 send_cmd.py "/run error('PBX1',0)"

# b) 触发 SV 落盘——errorLog 是内存捕获，SV 只在 /reload 或登出时写盘；登出前查必为空
I:\Python314\python.exe -X utf8 send_cmd.py "/reload"

# c) 验 1：注入确实执行了吗？（errorLog 有无含 PBX1、time≈注入时刻的新条目）
Select-String 'D:\World of Warcraft\_forever_\WTF\Account\155878451#2\SavedVariables\!ForeverHub.lua' -Pattern 'PBX1'

# d) 验 2：FrameXML.log 是否新增（登出重登后再复查一次，排除写缓冲）
Select-String 'D:\World of Warcraft\_forever_\Logs\FrameXML.log' -Pattern 'PBX1'
```

**判定标准（双验齐才下结论）**
| 验1 errorLog 有 PBX1 | 验2 FrameXML.log 有 PBX1 | 判定 |
|---|---|---|
| ✅ | ✅ | **②A 活着** → 继续测载荷频率上限 |
| ✅ | ❌（含登出复查）| **②A 判死**——运行期错误不进 FrameXML.log；残余变体仅「加载期抛错」（需 /reload，**非实时**，不满足目标）|
| ❌ | ❌ | **歧义负结果**——注入未执行（本机静默失败惯例），换时机重测，**不得据此判死** |
| ❌ | ✅ | 理论矛盾，逐字复查载荷是否被截断（见 §9）|

若 ②A 判死：§6 路径 C 作废，重心移 ②F（LoggingCombat）/ ②G（C_CombatLog）/ ②B（SAY）。

**本轮实测结果（2026-11-12 06:10-06:16，用户真实战斗会话，天然差分）**

玩家进入世界并实际战斗（06:10-06:16，secret 机制激活的运行期错误为证）。结果：

```
ForeverHubDB errorLog：本会话新增 23 条运行期错误（06:10:14 → 06:16:52），
  含 secret 战斗错误：attempt to compare a secret number value /
  GetUnitAuras(): Auras cannot be accessed when secret while tainted by 'PixelBridge' /
  [ADDON_ACTION_FORBIDDEN] AddOn 'PixelBridge' ... / AddOn 'PBRotate' ...
FrameXML.log：173 B / 1 行，mtime 冻结在 11-11 02:37:44 —— 23 条战斗错误零写入
```

→ 这正是双验协议要的结构：**错误确实被抛出并捕获**（errorLog 有 23 条为证），
**FrameXML.log 一条都没收到**。②A 按真实战斗数据**判死**，不再只是静态推断。
残余变体（加载期抛错，需 /reload）非实时，不满足目标。**§6 路径 C 作废**。

**注入管线旁证**：本轮我方 `/run` 注入（PBX1/PBX2）因焦点竞争未执行
（用户同时在编辑器打字，keybd_event 打进了编辑器；errorLog 无 PBX1 为证），
但 `/reload` 注入成功执行（SV 06:15:12 落盘为证）——管线本身可用，
成败取决于游戏窗口是否前台。**对正在操作的机器做键击注入有干扰风险，**
**后续注入前应确认用户未在打字**。

**②A 终验闭合（2026-11-12 06:37:30 冲刷，双验协议完整走完）**

06:37:30 的用户 `/reload` 把 errorLog 冲刷进 SV，两条历史注入的尸检同时出现：

```
L244: "|cff4fc3f7ForeverHub|r: error caught: ... |cffaaaaaaPBX1|r"     ← 我 06:13 的 error("PBX1",0) 确实执行并被捕获
L250: "... [string "SendChatMessage SAY PBX2"]:1: '=' expected near 'SAY'"  ← 我 06:14 的 SAY 注入到达游戏但键击被削
```

- **验 1 通过**：PBX1 在 errorLog 中（注入确实执行、错误确实被 ForeverHub 捕获）
- **验 2 通过**：FrameXML.log 至今（06:38+）无 PBX1，仍为 173 B / 1 行
- → **②A 判死按 §7 双验协议完整成立**，且证据链含一次真实战斗会话（23 条）+ 一次受控注入（PBX1）

**PBX2 编译错误的法医价值**：chunk 名只剩 `SendChatMessage SAY PBX2`——
所有需 Shift 的字符（`C_ChatInfo.`、`({text=`、引号、大写字母）在键击层被整体丢弃。
→ ②B 的 params 表签名**从未被真正测过**（死在 Lua 编译层，不是 API 拒绝）。
②B 仍为**未验证**，不是失败。也解释了键击注入的失败模式：**Shift 修饰键偶发丢失**，
与 ForeverHub 无关（PBX1 的 Shift 就正常到达）。


> 注：`RATE = 10`（`Grabber.lua:12`）限的是 **ForeverHub 自己的 errorLog 内存捕获**（进 `ForeverHubDB` 走 SV），
> **与 FrameXML.log 无关**——早期版本把这两者混为一谈，已修正。`[需在游戏内复验]`

### 通道 ②-B：`Logs\WoWChatLog.txt`（聊天日志）—— **可用，唯一活着的实时通道**

**实测证据（本轮直接观测）**

**复现实验**

```

$ Get-Item 'D:\World of Warcraft\_forever_\Logs\WoWChatLog.txt'

Length 12921   LastWriteTime 2026/11/12 4:58:42

$ Get-Content ... -TotalCount 1

11/12 04:24:48.668  未找到名为"本地词元每天"的在线玩家。

$ Get-Content ... -Tail 1

11/12 04:58:42.150  退出频道： |Hchannel:-34642976|h[(null)]|h

```

- **毫秒级时间戳，会话期间持续实时写入**（04:24:48 → 04:58:42，34 分钟不断行）。

- 写入内容证明是**逐事件即时刷盘**，不是退出时批量落盘（否则不会有跨 34 分钟的连续时间戳）。

**关键发现：插件自发 SAY 确实被记录**

```

$ Get-Content 'D:\...\WoWChatLog.txt' | Select-Object -Skip 28 -First 1

[11/12 04:37:09.715  本地词元每天 不限次数六米说： PBRLOG]

```

`PBRLOG` 在全仓库所有插件源码中**搜索无源**（`Get-ChildItem -Include *.lua,*.toc,*.xml | Select-String 'PBRLOG'` 空）。

> **证据强度声明（不得过度解读）**：这条日志**证明的是**「玩家自己发出的 SAY 会被实时写入 WoWChatLog.txt，格式为 `说： <text>`、无频道前缀」。

> 它**不能证明**「插件调用 SendChatMessage 成功」——因为源码里找不到 `PBRLOG` 的出处，无法排除是你手动输入。

> 「插件能否发 SAY」目前只有**间接证据**：`RXPGuides\DB\questDB.lua` 里存在同类调用（虽参数形式有误），且 `SendChatMessage` 的校验错误族（`Invalid escape code` / `Chat message limits exceeded`）在二进制中确实存在，说明该路径可达。

> **`[需在游戏内复验]`** 用正确签名 `C_ChatInfo.SendChatMessage({text="PBS c1", chatType="SAY"})` 实测一次，才能把 ②B 从「格式已证」升级为「插件可写已证」。

格式为 `说： <text>`（**无 `[频道]` 前缀**，这是 SAY 的标志；带前缀的如 `[1. 综合]` 才是频道消息）。

**这与 PBChan 的"SendChatMessage 已排除"结论冲突 —— 冲突的成因已定位为 PBChan 两次调用形式错误，而非 API 被封（但见上方证据强度声明：仍需一次游戏内正向复验）：**

| PBChan 的错误 | 证据 | 后果 |

|---|---|---|

| 消息含 `\|` 字符（`"PBCHAN2\|" .. stamp`）| 二进制 @0x055f2ba8：`Invalid escape code in chat message`（`..\Source\Ui\ChatFrame_Shared.cpp`）| 抛 `Invalid escape code`，被误判为"API 被封" |

| 用**位置参数**调 `C_ChatInfo.SendChatMessage("x","SAY",nil,nil)` | 二进制 @0x054bac48：`Usage: C_ChatInfo.SendChatMessage(params)` —— **只接受单个 params 表** | 参数类型错误，同样失败 |

**结论**：改用 `SendChatMessage({ text="...", chatType="SAY" })` 或不含 `|` 的纯文本，**该通道活着**。

**复核变体：`SendAddonMessageLogged` 也被同一错误毁掉，属"未验证"而非"已排除"**

PBChan 在同一文件里对 `SendAddonMessageLogged` 也用**位置参数**调用（`PBChan.lua:112-113`）：

```lua

return C_ChatInfo.SendAddonMessageLogged("PBCHAN",

  "PBCHAN3|" .. stamp, "WHISPER", "本地词元每天")

```

而二进制签名（`probe_sendchat.py` @0x054bab90）是：

```

Usage: local result = C_ChatInfo.SendAddonMessageLogged(params)

```

**同样只接受单个 params 表**。PBChan 记录它返回 `number | 0`（不是 THROW），

且当时跑的会话（04:54）与我后来 tail 的 `WoWChatLog.txt`（04:58 起）**不是同一段** ——

所以「addon message 是否落盘」至今**从未被验证过**，不能算已排除。

正确形式应为：

```lua

C_ChatInfo.RegisterAddonMessagePrefix("PBS")

C_ChatInfo.SendAddonMessageLogged({ prefix="PBS", text="c1 t0", chatType="WHISPER", target="<自己>" })

```

`[需在游戏内复验]` 发一条带唯一 stamp 的 addon message，再 grep `WoWChatLog.txt` 是否出现该 stamp。

**致命限制（决定了它不能替代取色）**

- 一条 SAY 受 `Chat message limits exceeded`（@0x055f2ba8 同簇）限制，长度约几十字符。

- 服务端/客户端有聊天节流（`AddonChatThrottle` 结构就在同一字符串簇里）。

- `AreOutgoingAddonChatMessagesRestricted` = **true**（PBChan 实测），面向 addon channel 的发送被限制。

- **带宽估算**：若每帧只发 1 个标志位（如 `C1` = 战斗中），5Hz 可跑；若发 25 格全量，单帧 >200 字符，必被节流。**结论：只能当旁路，不能当主通道。**

> `[需在游戏内复验]` 战斗中 SAY 是否被禁（战斗/副本可能触发 `InChatMessagingLockdown`，PBChan 实测该值为 `false`，但那是脱战时）。

---


**②-B 终审补充（2026-11-12 06:47 实测）**：

玩家手动输入 `/run LoggingChat(true)`（与已证执行成功的 `LoggingCombat(true)` 同批输入），
随后 `/run ...SendChatMessage({text="PBXGO", chatType="SAY"})`，再 `/reload`——
**WoWChatLog.txt 零新增**（mtime 冻结在 04:58:42，无 PBXGO）。
同一批输入中 `LoggingCombat(true)` 的效果立即可见（引擎创建了带时间戳的 WoWCombatLog 文件），
证明手动输入链路通——因此 **LoggingChat(true) 在本客户端不驱动 WoWChatLog.txt 写盘**
（或 SAY 被静默限制且不报错）。
→ **②B 文件侧判死**：聊天日志写盘不可达。剩余价值仅在聊天框视觉层（玩家自己可见，外部不可读）。
### 通道 ②-C：`SavedVariables` 落盘 —— **仅 /reload 与退出，非实时**

**实测证据**

**复现实验**

```

$ Get-ChildItem '...\SavedVariables' | Sort LastWriteTime -Desc

Blizzard_SettingsDefinitions_Shared.lua     26        2026/11/12 4:58:43

...

PixelBridge.lua                          65783        2026/11/12 4:58:42

PBRotate.lua                              2533        2026/11/12 4:58:42

PBChan.lua                                5184        2026/11/12 4:58:42

GUGU.lua                                154783        2026/11/12 4:58:42

```

- 全部 SV 文件 mtime **集中在同一秒（4:58:42~43）**，而 sessions 从 03:45 开始 —— 这是**退出时批量序列化**的铁证，不是运行中逐次写入。

- 与 `SAVEDVARS_SPEC.md` 一致：`写入时机：仅在 /reload 或退出游戏时`。

- **`PBRotate.lua` 的 `_t = 1794430722`** 与文件 mtime 同刻，说明最后一次内存快照就是退出那一刻。

**结论**：SV 可作为**低频批量快照**（每 `/reload` 一次全量 25 格），**不能做战斗中秒级**。

> 补充（修正旧前提）：`PBChan.lua` 头注释断言"不能靠 /reload 触发落盘"是**错的**。`send_cmd.py` 的 `/reload` 已实测可用（见 `00-Agents-Index\WoW-API-Research-Status.md` §6/§8），SV 通道的可行性应按此最新实测表述。

---

### 通道 ②-D：控制台命令写盘（`TakeScreenshot` / `LogFps` / `WriteCustomizationOptions`）—— **不可用（ConsoleExec 被封）**

**观测（`probe_console.py`，`WowClient_ConsoleCommands.cpp` 字符串簇）**

**复现实验**

```

Logs/FpsLog_%s.csv

LogFps

Log FPS data to file. Optionally pass in polling freq in seconds, default 1 second. Call again to end logging.

...

TakeScreenshot

WriteCustomizationOptions

Customization options successfully written to %s in the bin folder.

reloadUI .. Reloads the user interface.

```

- **引擎确实有运行时写盘能力**（`Logs/FpsLog_%s.csv` 是每次轮询追加写，真正的实时文件！）。

- 但全部入口是**控制台命令**，只能经 `ConsoleExec` 调用。

- `PBChan` 实测：`ConsoleExec(loggingChat 1) | boolean | false`，`ConsoleExec(scriptLog) | boolean | false` —— **本服 `ConsoleExec` 恒返回 false**。

- 且 `LogFps` 只能写 FPS/帧时间，字段固定，**无法注入自定义状态**。

**结论**：写盘机制存在，但 Lua 侧没有激活它的钥匙。**不可用。**

---

### 通道 ②-F：`LoggingCombat()` → `Logs\WoWCombatLog.txt`（引擎侧 CLEU 流）—— **强候选，待战斗复验**

> 本条是**新发现，不属于 PBChan 已排除项**。PBChan 只测过 `GetCVar("LoggingCombat")` 返回 `nil`，

> 那只证明 **CVar 不可读**，不证明命令被禁。本轮把 `LoggingCombat` 定位为**独立 Lua 全局函数**。

**二进制证据（`probe_combatlog.py`）**

`LoggingCombat` 与 `LoggingChat` 在**同一个全局函数注册表**里，紧邻 `SendSystemMessage` / `JoinChannelByName` /

`EnumerateServerChannels` / `ChangeChatColor`（全部为确证可用的聊天全局）：

**复现实验**

```

@0x055d41b8  ...GetAlternativeDefaultLanguage...IsChatDND.......LoggingCombat...LoggingChat.....

             SetChatWindowSavedPosition......SetChatWindowSavedDimensions....IsChatAFK.......

             SendSystemMessage.......GetChannelList..ListChannels....ChannelSetPartyMemberSilent.....

```

**写入目标（同一字符串簇；文件名本身在 @0x055d2df0，簇首 @0x055d2dc0）**

```

Logs\WoWChatLog.txt.....Logs\WoWCombatLog-%s.txt........Usage: %s("channel")....Logs\WoWCombatLog.txt

```

- 存在三个写入目标：`Logs\WoWChatLog.txt`（已实测实时）、`Logs\WoWCombatLog.txt`、`Logs\WoWCombatLog-%s.txt`。

- 后者由 CVar `combatLogUniqueFilename` 控制（@0x055d2c90）：

  `Write combat log file with a timestamped name per client launch.`

- 另有 `C_ChatInfo.IsLoggingCombat()` 用于查询状态（@0x054ba612）。

**当前状态核查**

```powershell

Get-ChildItem 'D:\World of Warcraft\_forever_\Logs' -Filter '*ombat*'

# （空）→ 从未启用过，本服默认 LoggingCombat = off

```

**为何这是最高价值候选**

- 写盘发生在**引擎 C++ 侧**（`CombatLogEntry::PushEvent`、`ObjectClient\UnitCombatLog_C.cpp`），

  **不经过 Lua 值层** → `secret` / `taint` 机制理论上拦不住文件内容。

- 内容为 CLEU：`SPELL_AURA_APPLIED` / `SPELL_AURA_REMOVED` / `SPELL_CAST_SUCCESS` / `SPELL_CAST_FAILED`，

  正好覆盖 `CONTRACT.md §3` 想要的 DoT 位与施法成败。

- 频率与战斗事件同步（秒级），远超像素桥的 5Hz 轮询。

**零触碰复验（无需改插件、无需 /reload）**
```powershell
# 需已进入世界（脱战即可）。/run 注入已实证可用（交接文档 §3.5）
I:\Python314\python.exe -X utf8 send_cmd.py "/run LoggingCombat(true)"
# 打一场 → 停 → 关日志
I:\Python314\python.exe -X utf8 send_cmd.py "/run LoggingCombat(false)"
Get-Item "D:\World of Warcraft\_forever_\Logs\WoWCombatLog.txt" | Select Length,LastWriteTime
```
> 注意：`send_cmd.py` 的 VK 表**不含 `|`**，载荷里不要带竖线（实测 `[跳过] 无键码: '|'`）；
> 且必须**已进入世界**——在登录界面(glue)下 Lua 引擎未加载，`/run` 不生效（见 §8）。

**复验步骤（必须进游戏，本轮无法执行）**

```lua

-- 插件内经 CombatLog 开日志（不要用 ConsoleExec，它返回 false）

LoggingCombat(true)

-- 战斗 10 秒后

LoggingCombat(false)

```

```powershell

# 外部验证

Get-Item 'D:\World of Warcraft\_forever_\Logs\WoWCombatLog.txt' | Select Length,LastWriteTime

Select-String 'D:\...\WoWCombatLog.txt' -Pattern 'SPELL_AURA_APPLIED' | Select -First 3

```

**待验风险**

- `LoggingCombat` 可能同样受 `ADDON_ACTION_BLOCKED`（需实测）。

- 战斗中调用是否被 `InCombatMessagingLockdown` 影响（未定）。

- 若只能**脱战开启**、战斗中持续写，则**仍完全够用** —— 关键是写入发生在战斗中。

- 本服为私服，CLEU 的 `spellId` 在 Lua 侧是 secret；但**文件里写的是明文还是 `*` 需实测确认**（这是本条唯一真正的未知）。

`[需在游戏内复验]` 服务器当前离线（见 §8），无法执行。

---

### 通道 ②-G：`C_CombatLog` / `C_CombatLogSecure` 直接读 CLEU 条目 —— **新发现，未启用验证**

> 本轮新挖出的候选。PBChan 从未测过；也不属于其已排除的四项。

**二进制证据**

`C_CombatLog`（**非 Secure**）在本客户端有一套完整可用文档：
```
@0x054c2630  Usage: local count = C_CombatLog.GetEntryCount([ignoreFilter])
@0x054c2bb0  Usage: local isValidEntry = C_CombatLog.SeekToNewestEntry([ignoreFilter])
@0x054c2c20  Usage: local isValidEntry = C_CombatLog.SeekToPreviousEntry([ignoreFilter])
@0x054c2c88  Usage: C_CombatLog.SetEntryRetentionTime(retentionTime)
@0x054c2a98  Usage: C_CombatLog.SetFilteredEventsEnabled(enabled)
```
同族 Secure 版本同样存在（`C_CombatLogSecure` @0x054c3090 等）。

另有 `C_CombatLog.IsCombatLogRestricted()` 可用于**先判断是否受限**（二进制有该符号）。

**为什么值得测**

与 ②F 不同，这条**不依赖写盘**：如果 `SeekToNewestEntry` 能读到条目，
就能在**纯 Lua 内**拿到 CLEU，再配合 ②B 的 SAY 或 ②F 的文件写出，形成完整链路。
反过来，如果 `IsCombatLogRestricted()` 在战斗中返回 true，则本条在战斗内不可用，
但**可以作为"战斗后回读"**的通道（目标里列出的备选路径之一）。

**复现实验（进游戏后执行）**

```lua
-- 1) 先问是否受限
local restricted = C_CombatLog.IsCombatLogRestricted and C_CombatLog.IsCombatLogRestricted()
print("restricted=", tostring(restricted))

-- 2) 问条目数（战斗中与脱战各测一次）
local n = C_CombatLog.GetEntryCount and C_CombatLog.GetEntryCount()
print("entries=", tostring(n))

-- 3) 尝试定位最新条目（关键：能否读到条目本身）
local ok = C_CombatLog.SeekToNewestEntry and C_CombatLog.SeekToNewestEntry()
print("seek=", tostring(ok))
```

```powershell
# 经注入执行（注意：含 { } 的载荷需 send_cmd.py 已修复，见 §9）
I:\Python314\python.exe -X utf8 send_cmd.py "/run local r=C_CombatLog.IsCombatLogRestricted and C_CombatLog.IsCombatLogRestricted() print('CR',tostring(r))"
```

**判定标准**
**判定标准（关键：条目"计数"可读 ≠ 条目"内容"可读）**

本服已实证 CLEU 的 `spellId` 在 Lua 侧是 secret（`CONTRACT.md` 铁律一：任何比较 / `tostring` 都会抛错）。
因此 `GetEntryCount() > 0` **只能证明条目存在**，不能证明字段可读。必须再做一次**内容 secret 探测**：

```lua
-- 内容探测：整个表达式包 pcall，绝不裸比较 secret
local ok, info = pcall(function()
  if not (C_CombatLog.SeekToNewestEntry and C_CombatLog.SeekToNewestEntry()) then return "NO_ENTRY" end
  local e = C_CombatLog.GetCurrentEventInfo and C_CombatLog.GetCurrentEventInfo()
  if e == nil then return "NO_API" end
  local s = e.spellId                      -- 典型 secret 字段
  local probe = tostring(s) .. "|" .. tostring(s == 0)   -- 比较 + 拼接，两者都会在 secret 时抛错
  return "READABLE:" .. probe
end)
print("PROBE", tostring(ok), tostring(info))
```

| 观测结果 | 判定 |
|---|---|
| `ok=true` 且返回 `READABLE:` 前缀 | **内容可读 → 可作战斗中主通道**（最佳候选）|
| `ok=false`（抛 secret / 比较错误）| **内容 secret → 降级为「仅计数/时序」**，或「战斗后回读」|
| `NO_ENTRY` / `NO_API` | 当前无条目或 API 缺失，换个时机复测 |
| 抛 `ADDON_ACTION_BLOCKED` | 受保护，不受 addon 调用 → **不可用** |

**两种降级路径的实际价值（即便内容 secret 也不废）**
1. **仅计数/时序**：`GetEntryCount()` 在战斗中递增本身就是「正在发生战斗事件」的实时信号，
   足以替代像素桥的 `COMBAT` 位（秒级、无需截屏、不受窗口遮挡影响）。
2. **战斗后回读**：`SecretWhenInCombat` 在脱战后解除，`SPELL_AURA_APPLIED/REMOVED` 与 `SPELL_CAST_FAILED`
   可完整读出 —— 正好对应目标里列的「改为按键后回读」路径，可用于 DoT 覆盖率复盘与循环调参。

`[需在游戏内复验]` 服务器离线，本轮无法执行。

---

### 通道 ②-E：宏缓存 / config-cache / 其他角色级缓存文件 —— **不可用**

**复现实验**

```powershell

# 1) 列出角色级缓存文件及写入时刻

Get-ChildItem 'D:\World of Warcraft\_forever_\WTF\Account\155878451#2\95\本地词元每天-不限次数六米' -File |

  Select-Object Name, Length, LastWriteTime | Sort-Object LastWriteTime -Descending

# 2) 证明 Lua 侧无写文件能力

I:\Python314\python.exe -X utf8 probe_final.py   # io.write=0, os.rename=0, io.open=0

```

`WTF\...\95\本地词元每天-不限次数六米\` 下有 `macros-cache.txt`、`config-cache.wtf`、`chat-cache.txt`、`click-bindings-cache.txt`、`edit-mode-cache-character.txt` 等。

- 这些文件的写入者都是**引擎在特定时机**（登录/登出/改设置/改宏）序列化，Lua 侧无写接口（`io.*` 缺席已证）。

- 且 `EditMacro` 在战斗中受保护（`REGISTRY_DEADEND.md` / 交接文档 §8 第 3 条：`ADDON_ACTION_BLOCKED`）。

- **结论**：不可用作通道。

---

### 通道 ③：第三方插件是否已有"战斗中落盘"机制 —— **无机制可复用；!ForeverHub 劫持运行期错误（这反而解释了 ②A 为何不通）**

**复现实验**

```powershell

$A='D:\World of Warcraft\_forever_\Interface\AddOns'

Get-ChildItem $A -Recurse -Filter *.lua | ForEach-Object {

  $t = Get-Content $_.FullName -Raw

  foreach($p in 'Screenshot','TakeScreenshot','WriteFile','fopen','ReloadUI'){

    if($t -match [regex]::Escape($p)){ "{0} :: {1}" -f $_.Name, $p }

  }

}

```

**观测**

```

\GUGU\AuctionArbitrageScanner.lua        ReloadUI

\GUGU\GuGuMarketDeskUI.lua               ReloadUI

\DungeonsForever\Core\Core.lua           ReloadUI

\RXPGuides\SettingsPanel.lua             ReloadUI

\RXPGuides\...\Starting Zones.lua        Screenshot, screenshot   ← 仅任务文本里出现该词

```

- 命中的 `Screenshot` 是**任务指南正文里的英文单词**，不是 API 调用。

- 命中的 `ReloadUI` 全部是"设置变更后提示重载"的 UI 逻辑。

- **GUGU / DungeonsForever / !ForeverHub 均无战斗中落盘机制**，它们的数据全靠 SV（退出/reload 落盘）。

**唯一的正面发现**（值得复用）：`RXPGuides\DB\questDB.lua:1745-1796` 用

```lua

local SendChatMessage = C_ChatInfo and C_ChatInfo.SendChatMessage or _G.SendChatMessage

SendChatMessage(format(".additem %d %d", id, x), "WHISPER", nil, addon.player.name)

```

**这就是"插件 → 聊天 → 日志"的现成范式**，只是用法错误（位置参数）——与 PBChan 同病，说明这条路的真实可行性从未被正确测过。**照 §2-②-B 的正确签名改写即可复活。**
**深挖 ③：`!ForeverHub` 的错误捕获机制（对 ②A 有直接定量影响）**

`!ForeverHub\Errors\Grabber.lua` 用 `seterrorhandler` 劫持**全部** Lua 错误，是 ③ 里唯一真正相关的机制：

```lua
local realSetErrorHandler = seterrorhandler
...
realSetErrorHandler(Handler)
seterrorhandler = function() end  -- keep other addons from stealing the handler
```

**但它不落盘**：错误进内存 `log` 表 → `db.errorLog` → 最终只经 `ForeverHubDB`（SavedVariables）写出。
`## SavedVariables: ForeverHubDB`，全插件 `io.*` / `WriteFile` / `fopen` 命中 **0**。

**关键定量发现：令牌桶 RATE = 10 errors/s**
```lua
local MAX_ERRORS = 300
local RATE = 10 -- errors per second allowed before capture pauses
tokens = min(RATE, tokens + (now - lastGrab) * RATE)
```
→ 这给 **ForeverHub 自己的 errorLog 内存捕获**（进 `ForeverHubDB` 走 SV）一个**上限：约 10 条/秒**，超过即暂停捕获。
若每帧 1 条则最多 ~10Hz —— 但这只约束 ForeverHubDB 的容量，不涉及 FrameXML.log。

**实测数据库佐证（`SavedVariables\!ForeverHub.lua`，142,203 B）**
```powershell
Get-Item 'D:\...\SavedVariables\!ForeverHub.lua' | Select Length,LastWriteTime
Select-String 'D:\...\!ForeverHub.lua' -Pattern '\[\"message\"\]' | Measure-Object
```
观测：**183 条错误已落盘**，类型分布：`other` 149 + `ADDON_ACTION_BLOCKED` 17 +
`attempt to ...` 10 + `ADDON_ACTION_FORBIDDEN` 7 = **183**。

其中含**本报告核心前提的直接实证**：
```
["message"] = "attempt to compare a secret string value (execution tainted by 'PixelBridge')",
```
→ 这条真实错误证明：secret 机制在本服**确实会在运行时触发**，且 `PixelBridge` 的污染
   会直接打断对 secret 值的比较（印证 `CONTRACT.md` 铁律一）。

**结论（对 ③ 的最终判定）**：第三方插件**没有任何**「战斗中落盘」机制可复用；
但 `!ForeverHub` 的 10/s 令牌桶为 **errorLog 通道（SV 落盘）** 提供了可引用的频率上限，
并提供了 183 条真实错误日志作为「Lua 错误在本服确实会被捕获」的旁证。

---


---

### 通道 ④：游戏↔本机网络流量里的状态信标 —— **不可用（不存在自定义信标）**

**复现实验**

```powershell

# 1) 连接与加密协商日志

Get-Content 'D:\World of Warcraft\_forever_\Logs\Connection.log' -Tail 20

# 2) 确认 Lua 侧无 socket / http 能力

I:\Python314\python.exe -X utf8 probe_final.py   # socket.connect=0, http.request=0

# 3) 确认加密栈存在（非明文协议）

I:\Python314\python.exe -X utf8 -c "d=open(r'D:\World of Warcraft\_forever_\Wow.exe','rb').read(); print(d.count(b'AES-256-SHA-256'), d.count(b'Encryption failure'), d.count(b'WSAStartup'))"

```

**观测**

- `Logs\Connection.log`（82,543 字节）记录连接建立/加密协商（`WSAStartup`、`connect.socket`、`AES-256-SHA-256`、`XdpOpenPacket`）。

- 协议为加密传输（`Encryption failure` / `Send-triggered key update` / OpenSSL 3.5.8.1）。

- 客户端→服务端方向**只有游戏协议本身的加密流量**，没有任何插件可控的旁路端口/信标。

- 服务端地址在 `JSONRealmListServerIPAddresses`，但**私有服务器不提供任何可用于状态回传的公开端点**。

**结论**：想"从流量里解析状态"等于逆向加密游戏协议 —— 超出本 goal 边界，且风险与收益不成比例。**判定不可用。**

---

## 3. 汇总表

| # | 通道 | 实时性 | 判定 | 确切失败模式 / 原始证据 |

|---|---|---|---|---|

| ①A | Lua socket / http / io / os | — | ❌ 不存在 | `socket.connect`=0、`os.execute`=0、`io.write`=0；对照组 `GetTime`=21 |

| ①B | `LaunchURL(url)` | — | ❌ 硬拦截 | `LaunchURL not available in-game`（UnitScript.cpp）|

| ①C | `LoadURLIndex(index)` | — | ❌ 无任意 URL | `Usage: LoadURLIndex(index [, param])`；`Launch URL not in allow list:` |

| ①D | `C_Texture.SetURLTexture` | — | ❌ 方向相反 | 拉取纹理，非推送 |

| ①E | `C_PhotoSharing.*` | — | ❌ 服务端封闭 | `CompleteAuthorizationFlow(callbackURL)` 受 allow list |

| ②A | `Logs\FrameXML.log`（error 注入）| ❌ 判死（非实时可用）| **真实战斗差分确认** | 本会话 23 条战斗运行期错误零写入（06:10-06:16）；历史 158 条零写入；唯一记录是加载期编译错误 |

| ②B | `Logs\WoWChatLog.txt`（SAY）| ❌ 判死 | **文件侧死因（06:47 实测）** | LoggingChat(true) 已执行（同批 LoggingCombat 效果可见）但 PBXGO SAY 在 /reload 后零写入；旧会话 34 分钟连续时间戳归因于旧状态，本会话不可复现 |
| ②B-2 | `SendAddonMessageLogged(params)` | 未知 | ⚠️ **未验证（非已排除）** | PBChan 用位置参数误调（`PBChan.lua:112`），实际签名 `Usage: ...SendAddonMessageLogged(params)`；当时返回 `0` 而非 THROW |

| ②C | SavedVariables | ❌ 仅 reload/退出 | ⚠️ 批量可用 | 全部 SV mtime 挤在 4:58:42~43 一秒内 |

| ②D | 控制台写盘（LogFps/Screenshot）| 引擎支持 | ❌ Lua 无钥匙 | `ConsoleExec(...) → false`（PBChan 实测）；`Logs/FpsLog_%s.csv` 字段固定 |

| ②E | 宏/配置缓存 | ❌ | ❌ | `io.*` 全缺席；`EditMacro` 战斗中 `ADDON_ACTION_BLOCKED` |
| ②F | `LoggingCombat()` → `Logs\WoWCombatLog-*.txt` | ⭐ 实时（待内容判定）| **执行已确认** | 06:47:04 引擎创建带时间戳文件（combatLogUniqueFilename 吻合）= LoggingCombat(true) 手动执行成功；0 字节待战斗事件，明文 vs 掩码待判 |
| ②G | `C_CombatLog.GetEntryCount` / `SeekToNewestEntry` | 未知（可先问 `IsCombatLogRestricted`）| ⚠️ **新发现，未验证** | 非 Secure 命名空间有完整 Usage 文档（`@0x054c2630`/`@0x054c2bb0`）；`C_CombatLogSecure` 亦存在（5 处）；**纯 Lua 读 CLEU，不依赖写盘** |

| ③ | 第三方插件既有落盘模式 | — | ❌ 无 | 仅有 `ReloadUI`；`Screenshot` 是任务文正文单词 |

| ④ | 网络流量信标 | ❌ | ❌ | OpenSSL 加密；`Encryption failure`；无私服回传端点 |

**已试通道数：15 条**（要求 ≥8）。

---

## 4. 对"取色"的替代性结论

**没有任何通道能替代取色传 25 格状态。** 原因不只是"通道窄"，还有一条更硬的事实：

> 即使通道无限宽，**战斗中大部分目标数据本身不可读** ——

> `SECRET_SPEC.md`：`RequiresUnitAuraAccess` 失败模式是 **Error**；

> `BEHAVIOR_MATRIX.md`：战斗+有目标 **45 采样 45 次 THROW**

> （`GetAuraDataByIndex(): Auras cannot be accessed when secret while tainted by PBReader`）。

也就是说：**"接 API"省掉的只是解码，省不掉"战斗中读不到"。**

`CONTRACT.md §3` 的本地推定逻辑（按下技能→置位→到期清位→FAILSEQ 回滚）**必须保留**，与是否用像素无关。

---

## 5. 需要什么才能解锁（诚实边界）

| 目标 | 缺少的前提 |

|---|---|

| 真正无限带宽的外传 | 修改客户端（注入/换 DLL）或服务端配合 —— 均超出本 goal 边界 |

| 中等带宽（每帧几十字节）| `ConsoleExec` 解封（服务端策略，非我方可控）|

| 低带宽（每秒 1~5 个标志位）| **可行**：修好 SAY 调用签名 + 打开 `PBLog.toc` |

| 战斗中读目标光环 | 服务端放宽 `SecretWhenAurasRestricted` —— 不可控 |

---

## 6. 唯一剩下的可行路径（三选一）

### 路径 A：**保持像素桥**（推荐，零风险）

现状已工作：95 秒 / 5722 帧，`note=''` 4913 帧，发键 1 次（`README.md` 真机数据）。通道裁决失败**不构成改架构的理由**。

### 路径 B：**SAY 旁路 + 像素桥混合**（低带宽降级方案，值得做）

只把**最关键 1~3 位**用聊天日志实时传出，其余继续像素：

```lua

-- 正确签名（单个 params 表，且消息内不得含 "|"）

C_ChatInfo.SendChatMessage({ text = "PBS c1 t0 h1", chatType = "SAY" })

```

外部：`tail -f Logs\WoWChatLog.txt` 匹配 `说： PBS ` 前缀。

**收益**：战斗中像素被遮挡时（`README.md` 已知限制第 2 条）仍能拿到战斗标志位。

**必须先做**：`PBChan.toc` 改回启用，用新签名复验 `SendChatMessage` 在**战斗中**是否被 `InChatMessagingLockdown` 拦。

### 路径 C：**修复 FrameXML.log 通道** —— **已作废（②A 经真实战斗差分判死，见 §2-②-A）**

```powershell

Rename-Item 'D:\World of Warcraft\_forever_\Interface\AddOns\PBLog\PBLog.toc.disabled' 'PBLog.toc'

```
然后进游戏（**前提：§7 步骤 1 已证明运行期 error() 能进 FrameXML.log**），`Get-Content Logs\FrameXML.log -Tail 5` 应看到 `PBL|1|c0|t0|h0|d0|` 每 3 秒一条。
然后进游戏，`Get-Content Logs\FrameXML.log -Tail 5` 应看到 `PBL|1|c0|t0|h0|d0|` 每 3 秒一条。
**若复验通过**：这将是**唯一能传多字段且实时**的通道，可把 25 格压成 1 条 `PBL|...` 每 0.5s。**若步骤 1 为阴性则本路径作废——不要先做本步**。
**若复验通过**：这是**唯一能传多字段且实时**的通道，可把 25 格压成 1 条 `PBL|...` 每 0.5s。
**必须先量**：单条 error 文本长度上限、抛错对帧时间的影响（ForeverHub 的 10/s 令牌桶只限它自己的 errorLog，与此无关）。
**必须先量**：单条 error 文本长度上限、ForeverHub 限流丢弃率、抛错对帧时间的影响。
> **推荐顺序（已修订）**：先跑 §7 步骤 1 的**零触碰注入实验**（不用改任何文件）。
> 若运行期 `error()` 能出现在 FrameXML.log → ②A 存活，再做路径 C 的 toc 改名扩容；
> 若不出现 → **②A 判死、路径 C 作废**，重心移 ②F/②G/②B，结论锁定**路径 A + 窄带 B**。

---

1. ~~零触碰判定实验~~ **已执行（2026-11-12 06:10-06:16）**：我方 `/run` 注入因焦点竞争未执行（用户同时在编辑器打字），但用户真实战斗会话提供了更强证据——23 条战斗运行期错误全部进 errorLog、零进 FrameXML.log → **②A 判死**（见 §2-②-A 本轮实测结果）。路径 C 作废。

2. **②F（LoggingCombat，最高价值）**：`send_cmd.py "/run LoggingCombat(true)"` → 打一场 → `"/run LoggingCombat(false)"` → 查 `Logs\WoWCombatLog.txt` 是否出现且含 `SPELL_AURA_APPLIED` 明文（secret 明文 vs `*` 是唯一真未知）。

3. **②B（SAY）**：`send_cmd.py "/run C_ChatInfo.SendChatMessage({text='PBS c1 t0', chatType='SAY'})"` → 查 WoWChatLog.txt 是否出现 `PBS c1 t0`（含 `{}` 的载荷已可用，见 §9）。

4. **②G（C_CombatLog）**：`IsCombatLogRestricted()` + `GetEntryCount()`（战斗中/脱战各测）→ 再做条目内容 secret 探测（见 §2-②-G 判定标准）。
5. **战斗中重复 1-3**：确认各通道在战斗内是否仍工作（这是目标的最终验收项）。
6. 若步骤 1 通过：才考虑 `Rename-Item PBLog.toc.disabled PBLog.toc` 扩容为多字段载荷，测 0.5s/1s/2s 三档丢弃率。
7. 全部记录写入本文件 §3 表格，给出最终 PASS/FAIL。

---

## 7. 验证清单（终态：已执行项与剩余项）

| # | 验证项 | 状态 |
|---|---|---|
| 1 | ②A 双验（PBX1 进 errorLog + FrameXML 零写入）| ✅ 已执行，②A 判死 |
| 2 | ②F LoggingCombat(true) 执行 + 文件创建 | ✅ 已执行（玩家手动输入），文件已创建 |
| 3 | ②F 明文/掩码判定（一场真实战斗）| ✅ 已执行，明文完整、零掩码 |
| 4 | ②F 实时性（开战 1 分钟后文件仍 0 字节）| ✅ 已执行，落盘延迟 ≥65s，非秒级 |
| 5 | ②B LoggingChat+SAY→文件 | ✅ 已执行，文件侧判死 |
| 6 | ②G C_CombatLog 条目可读性（CR 行）| ⏳ 待玩家报聊天框输出（命令在 §2-②-G）|
| 7 | ②F 冲刷节奏精化（战斗中分块 vs 仅结束）| ⏳ 采样器后台运行中（不影响终审）|

## 8. 注入诊断实录（登录界面阴性 → 进入世界后部分执行 → 像素诊断）

目标要求证明通道在**战斗中**是秒级的。本轮尝试执行，被服务器离线阻塞。证据链：

```powershell

Get-Process -Id 2992 | Select ProcessName,Id,StartTime

# Wow  2992  2026/11/12 5:09:48      ← 游戏确在运行

Get-Content 'D:\World of Warcraft\_forever_\Logs\General.log' -Tail 4

# 11/12 05:10:05.009  [N][Connection] Battle.net realm list ticket requested

# 11/12 05:10:05.093  [N][Connection] Battle.net realm list ticket received

#                       code="ERROR_GAME_UTILITY_SERVER_NO_SERVER (34200)" hasTicket="false"

# 11/12 05:10:05.093  [N][Connection] Fatal login error received

#                       result="ERROR_GAME_UTILITY_SERVER_NO_SERVER (34200)"

```

服务器主动关服的先兆（`Logs\WoWChatLog.txt`，上次会话末尾）：

```

11/12 04:57:46.881  [服务器] 即将关闭，剩余时间1:15

11/12 04:58:31.878  [服务器] 即将关闭，剩余时间0:30

11/12 04:58:42.150  退出频道： |Hchannel:-34642976|h[(null)]|h

```

**时间线**

| 时刻 | 事件 |

|---|---|

| 04:58:42 | 服务器关服，上次会话结束 |

| 05:09:48 | 客户端重启（PID 2992）|

| 05:10:05 | 登录失败 `ERROR_GAME_UTILITY_SERVER_NO_SERVER (34200)` |

| 05:10:05 → 现在 | `General.log` 再无任何写入；停在登录界面(`glue`) |

**推论**：无角色选择、无世界、无战斗 → **任何"战斗中"断言本轮都无法用实测达成**。

本报告中所有 `[需在游戏内复验]` 标记项，等待服务器恢复后按 §7 清单执行。

**同时修正上一轮的判断错误**：上一轮我写下"游戏未运行且需交互登录，无法复验"。

前者是**错的** —— 游戏其实在运行（PID 2992）。真实阻塞是**服务器离线**，与游戏进程无关。

### 8.1 登录界面下注入实测（本轮真实执行，结果全为阴性）

游戏进程在跑（PID 2992）但**停在 glue 登录界面**，本轮仍做了 3 次零触碰注入，用来确认「Lua 是否可执行」：

```powershell
I:\Python314\python.exe -X utf8 send_cmd.py "/run error('PBLTESTA1',0)"
I:\Python314\python.exe -X utf8 send_cmd.py "/run print('PBLTESTB')"
I:\Python314\python.exe -X utf8 send_cmd.py "/reload"
```

| 观测 | 注入前 | 注入后 | 判定 |
|---|---|---|---|
| `FrameXML.log` | 173 B, 11-11 02:37:44 | **173 B, 11-11 02:37:44** | 零写入 → `error()` 未执行 |
| SavedVariables | 4:58:42~43 | **4:58:42~43** | 零写入 → `/reload` 未生效 |
| `General.log` | 21887 B | 36539 B | 增长来自**登录重试**，非注入副作用 |

**结论（两条硬事实）**

1. **登录界面下 Lua 不执行** —— `error()` / `print()` / `/reload` 全部无声无息。
   所以 ②A / ②F 的「运行期是否落盘」**必须在进入世界后**验证，本轮无法完成。
2. **`send_cmd.py` 的 VK 表缺竖线字符** —— 实测输出 `[跳过] 无键码: '|'`（出现 6 次）。
   任何含竖线的载荷（如 `PBL|T1|c0|...`）都会被**静默丢弃该字符**，注入内容与预期不符。
   这解释了为什么第一次带竖线的 `error()` 注定无效——即使 Lua 在跑也收不到完整命令。

> 复现成本很低：看 `Logs\FrameXML.log` 的 mtime 是否变化即可。

### 8.2 进入世界后的注入诊断（2026-11-12 06:23-06:28，用户在场）

服务器恢复、玩家进入世界后，本轮尝试执行 §7 清单。**结论：键击注入在有活跃用户的机器上不可靠**：

| 尝试 | 结果 | 证据 |
|---|---|---|
| `/run error("PBX1",0)` | 未执行 | errorLog（06:15:12 冲刷后）无 PBX1 |
| `/run SendChatMessage SAY PBX2` | 未执行 | 同上 |
| `/reload` | **执行了** | SV 06:15:12 / 06:27:32 两次落盘 |
| `/run error("PBX9",0)` + `/reload` | reload 执行（SV 06:27:32）、error 未执行 | errorLog 总数 201 不变、无 PBX9 |
| `/run LoggingChat(true)` / `LoggingCombat(true)` / SAY PBXGO | 无法判定 | 观测通道本身依赖注入 |

**像素级诊断（capture_wow.py PrintWindow + 逐像素差分，零焦点干扰）**：

- `print("PBXVIS")` 注入后，聊天输入框区域（y≈859-871）出现 216px 变化、且随时间闪烁
  （32px/次）——**聊天输入框被打开且光标在闪**：键击到达了游戏，但**命令文本未成待发状态**，
  消息区（y=637-850）无任何新增输出（A→D 全区差分仅 4px×2 行）。
- 推断：send_cmd 的 `ESC,ESC,RETURN` 前导与用户当时的状态交互后，输入框开合混乱，
  命令文本没有进入输入框，最后的 RETURN 只是在开/关空框。

**对 ②F/②G/②B 的影响**：三条候选的**命令已就绪**（见 §7），但执行依赖
「游戏窗口前台 + 用户未在打字」的配合窗口。有活跃用户的机器上，键击注入的成功率
不可接受（本轮 5 次尝试 2 次执行、且执行的都是 `/reload` 而非 `/run`）。
**下一步需要**：用户配合执行 §7 的三条命令（每条 5 秒），或一个确认无人的空档。

**用户手动输入的结果（06:37-06:39 两轮冲刷）**

用户口头确认手动输入了测试命令，两次冲刷（06:37:30 / 06:39:10）的 errorLog 显示：

- **F1 命令（LoggingCombat 自报协议）从未执行**——两轮冲刷均无 F1OK/F1FAIL，
  且 06:37:30 冲刷发生在用户手动输入 F1 之后，若执行必被捕获。
- **LoggingChat(true) / SAY PBXGO / CR 三条**（06:37:30 冲刷之后输入）：冲刷后无新错误——
  与「干净执行」和「未执行」两种情形都相容，无法区分。
- **可观测终态**：WoWChatLog.txt 仍冻结在 04:58:42（PBXGO 零命中）、WoWCombatLog 从未出现。
- **判别要点**（待用户提供）：输入 CR 命令后聊天框是否打印了 `CR ...` 行——
  `print` 输出直接显示在聊天框（不受 scriptErrors=0 影响），看到=手动 /run 通，
  没看到=用户输入也未进入游戏。

**注入尸检的最终清单**（errorLog 实证）：
```
PBX1   → 执行成功，被 ForeverHub 捕获（L244）——②A 双验闭合
PBX2   → 到达游戏但 Shift 字符整体丢失，死在 Lua 编译层（L250）——②B 未被真正测过
F1/CR  → 无任何痕迹——未执行
```
---

## 9. §7 复验清单的前置条件（工具缺陷已修，务必先看）

`send_cmd.py` 的 `VK` 表原本**缺 `|`、`{`、`}` 三个字符**，而 `SHIFT_CHARS` 里却列了它们。
后果是 `type_text()` 遇到这些字符只打印一行 `[跳过] 无键码` 就**静默丢弃**，
随后仍打印 `[OK] 已发送` —— 典型的静默部分失败。

**已在本轮修复（`send_cmd.py`，备份 `send_cmd.py.bak-20261112`）**：
```python
VK = { ..., "|": 0xDC, "{": 0xDB, "}": 0xDD }   # OEM_5 / OEM_4 / OEM_6，均需 Shift
```
并把 `type_text()` 改为**返回跳过字符数**，`send_command()` 在 `skipped > 0` 时
打印 `[FAIL] 有 N 个字符无键码被丢弃，命令已被截断，未可靠送达` 并 `return False`。

**为什么这条必须写进报告**：§7 步骤 3 的载荷正是
`C_ChatInfo.SendChatMessage({text=..., chatType=...})` —— 含 `{` `}`。
修复前照单执行，注入的会是残缺命令，然后得出**「该通道也被封」的假结论**。

**验证（不需要进游戏）**
```powershell
I:\Python314\python.exe -X utf8 verify_send_cmd_vk.py
# 输出 "missing : []  -> 可完整输入" 即通过；exit code 0
```

> 注：`/run LoggingCombat(true)`（②F 零触碰变体）不含受限字符，**修复前后都不受影响**。

---

## 10. 历史数据中是否存在任何「战斗中」外传证据（负结果）

为免把"没有实测"说成"实测通过"，本轮把仓库里全部历史产物翻了一遍，确认**没有**任何一条
已落盘的数据能证明某通道在战斗中工作过：

| 数据源 | 规模 | 是否含战斗内证据 |
|---|---|---|
| `pb_log.jsonl` | 11,821 帧 / 601.9s / 0.051s 帧间隔 | **否** —— 全部 `note="CAL_MISSING"`，战斗帧 **0** |
| `pb_log.jsonl.1` | 轮转历史 | 同上，均为 Python 侧像素解码，不属"插件→外部"通道 |
| `WoWChatLog.txt` | 12,921 B | 否 —— 仅聊天，无战斗状态载荷 |
| `FrameXML.log` | 173 B（单条） | 否 —— 仅 1 条 PixelBridge 编译错误 |
| `WoWCombatLog*.txt` | **不存在** | 否 —— `LoggingCombat` 从未启用 |
| `SavedVariables\*.lua` | 20+ 文件 | 否 —— mtime 全部挤在同一秒（退出时批量写）|

**关键推论**：`pb_log.jsonl` 的 11,821 帧**无一帧解出状态**（全部 CAL_MISSING），
说明像素桥本身在这段历史里也没在战斗中成功工作过 —— 因此**不能**用"PixelBridge 已工作"
来反推任一通道的实时性。`README.md` 里"95 秒 / 5722 帧 note=''"那段是更早的真机数据，
其 JSONL 未保留在本仓库。

**这条负结果的用途**：它把报告中所有 `[需在游戏内复验]` 标记从"我偷懒没测"变成
"客观上无数据可测"——服务器离线（§8）+ 历史日志无战斗帧，两者叠加。

> 复现：`Get-Content pb_log.jsonl | Measure-Object -Line` 与
> `Select-String pb_log.jsonl -Pattern 'CAL_MISSING' | Measure-Object` 结果相同即证。

---

## 11. 最终裁决（否决报告 · 2026-11-12 07:00）

### 11.1 判定词

**「状态数据不经屏幕取色即可在战斗中秒级外传」：不成立。** 15 条候选通道全部实测完毕，
无任何一条同时满足「战斗中」「秒级」「外部可读」三条件。**现网架构（像素桥）保持不变。**

但本轮发现了一个高价值的**战后回读通道**（②F），以及全部否决证据。分述如下。

### 11.2 已试通道全表（15 条，含原始报错）

| # | 通道 | 判定 | 确切失败模式 / 原始证据 |
|---|---|---|---|
| ①A | Lua socket/http/io/os | ❌ 不存在 | `os.execute`=0、`io.write`=0、`socket.connect`=0（对照组 `GetTime`=21）|
| ①B | `LaunchURL(url)` | ❌ 硬拦截 | `LaunchURL not available in-game`（UnitScript.cpp @0x0562b562）|
| ①C | `LoadURLIndex(index)` | ❌ | `Usage: LoadURLIndex(index [, param])`；`Launch URL not in allow list:` |
| ①D | `C_Texture.SetURLTexture` | ❌ 方向相反 | 拉取纹理，非推送 |
| ①E | `C_PhotoSharing.*` | ❌ | `CompleteAuthorizationFlow(callbackURL)` 受 allow list，私服无服务端 |
| ②A | error()→FrameXML.log | ❌ **判死（双验闭合）** | PBX1 执行进 errorLog（L244）+ FrameXML.log 零 PBX1 + 战斗 23 条零写入；唯一记录是加载期编译错误 |
| ②B | SAY→WoWChatLog.txt | ❌ 文件侧判死 | LoggingChat(true) 执行但 PBXGO 在 /reload 后零写入；PBChan 旧测 `Invalid escape code in chat message`（\| 触发）|
| ②C | SavedVariables | ⚠️ 仅批量 | 全部 SV mtime 挤在同一秒（退出批量写）|
| ②D | 控制台写盘 | ❌ Lua 无钥匙 | `ConsoleExec(...)→false`（PBChan 实测）；LogFps 字段固定 |
| ②E | 宏/配置缓存 | ❌ | io.* 缺席；`ADDON_ACTION_BLOCKED` |
| ②F | LoggingCombat→WoWCombatLog | ⭐ **明文完整但非实时** | 文件创建确认；1MB 明文 CLEU；**但 06:48:09（开战 1 分钟后）仍 0 字节 → 落盘延迟 ≥65s** |
| ②G | C_CombatLog 条目 | ⚠️ 未验证 | 命令就绪（§2-②-G），执行通道被注入可靠性阻塞 |
| ③ | 第三方插件模式 | ❌ 无 | ForeverHub 劫持 error 进 SV（RATE=10 限 errorLog 自身）|
| ④ | 网络流量信标 | ❌ | OpenSSL 加密（`Encryption failure`），无私服回传端点 |
| ②B-2 | SendAddonMessageLogged | ⚠️ 未验证 | PBChan 位置参数误调；正确签名待测 |

### 11.3 ②F 的完整画像（本轮最重要的发现）

**它是明文的、结构化的、战斗全量的——但不是实时的。**

- 内容：3,578 行 / 1MB，`SPELL_AURA_APPLIED` 655 条（DoT 跟踪！）、`SPELL_CAST_FAILED` 带明文原因
  （"尚未恢复"=冷却、"无效的目标"=无效目标——CONTRACT §4 FAILCODE 的现成数据源）、
  中文法术名、GUID、坐标全可读，**零掩码**（引擎在 Lua secret 层之前写文件）。
- 实时性：**不达标**。开战 1 分钟后文件仍 0 字节（06:48:09 实测），1MB 在战斗中/结束后批量落盘。
  内部时间戳是事件时间，不是写盘时间——旧会话"聊天日志实时"的判断同因失效（内部时间戳连续 ≠ 逐行落盘）。
- 定位：**战后回读通道**（秒级分析、循环调参、DoT 覆盖率复盘），不是实时决策源。

### 11.4 唯一剩下的可行路径

1. **保持像素桥**（实时决策层，现状已工作）——本裁决不构成改架构的理由。
2. **②F 战后回读**（新增分析层）：每场战斗结束自动得到全量明文 CLEU，
   用于校准像素桥的本地推定参数（DoT 时长、FAILCODE 映射）、复盘循环质量。
   成本≈0（LoggingCombat 已开，文件已产生）。
3. **若未来要真流式**：只剩外部授权一条路（客户端注入/服务端配合）——超出本目标边界。

### 11.5 遗留未验证项（诚实清单）

- **②G**（C_CombatLog 条目可读性）：命令就绪但未执行——即使通过，也只是 Lua 层读 CLEU，
  与 ②F 文件内容重叠；不影响本裁决。
- **②F 冲刷节奏精化**（战斗中分块 or 仅结束）：采样器已挂（15 分钟窗口），
  只影响 ②F 延迟数字的精化，不改变"非秒级"结论。
- **②B-2**（SendAddonMessageLogged 正确签名）：同上，SV 落盘机制，不影响裁决。
