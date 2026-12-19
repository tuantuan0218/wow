# 协议直连 / 改库 / GM 命令 三条备选路线可行性评估

> 日期：2026-12-20。**只做源码与本地文件取证，未连接任何服务器、未改任何数据库、未尝试登录。**
> 目标背景：纯后台把角色「本地词元每天」挪到暴风城拍卖行（或执行 GM 命令），不占用前台键盘/焦点。

---

## 0. 取证基线（先纠正一个前提）

| 事项 | 实况 |
|---|---|
| 服务端源码 | 已浅克隆到位：`D:\tdsh\wow\_research\clones\TrinityCore-forever`（`Karrz1/TrinityCore`，分支 `forever`，HEAD `f065b0df "Accept client 1.60.1.71542"`，单提交浅克隆，752MB）。 |
| 之前的 `TortoiseBotsForever` | 只是**模块**（bot/仪表盘/`.tb` 命令），不是核心；核心即上面那个 clone。`._research\clones\TortoiseBotsForever\forever\PINNED_CORE` = 核心提交号（未打在这份浅克隆上，但同分支）。 |
| 版本性质 | 核心自称 **Classic 1.60.1**（不是 MoP 5.4.8 原版！）。源码里大量 `Classic 1.60.1.70009/70170/71542` 桩。客户端 `1.60.1.71542` 是 Forever 自制的「Classic 引擎 + 现代启动器」混合体。**这意味着网上现成的 5.4.8 客户端库（wowchat 等）协议层完全不匹配，见 §1。** |
| 客户端 | `D:\World of Warcraft\_forever_\Wow.exe`（1.60.1.71542，105MB）+ `wow_loader.dll`（41MB 自制加载器）。启动方式 `Wow.exe -launcherlogin -uid wowf`（见 `tools/launch_uncensor_suspended.py`、`tools/launch_game_safe.py`）。 |
| 账号目录 | `WTF\Account\155878451#2\`（战网账号 `155878451`，游戏子号 `#2`，角色「本地词元每天-不限次数六米」）+ `A15969651969\`（空 SavedVariables，另一个战网账号）。 |
| 私服 | Forever 服 = Karrz1/TrinityCore forever 分支，认证在阿里云 IP（3724）。核心源码确认其登录栈是**现代 TrinityCore BnetServer**（REST + protobuf gRPC + 加密世界会话），不是老式 3.3.5 SRP6 logon 包。 |

---

## 1. 认证流程（解决「只拿账号名能不能进」）

### 1.1 真实流程（ForeverCore 源码实锤）

`src/server/bnetserver/REST/LoginRESTService.cpp` + `src/server/bnetserver/Services/AuthenticationService.cpp` + `src/server/game/Server/WorldSocket.cpp`：

1. **网页表单登录（REST，Default 8081，客户端连 3724）**
   - `LoginRESTService.cpp:326-355`：POST 表单含 `account_name` + `password`（明文表单字段）。
   - 密码校验 = **SRP v1/v2 双通道**：服务端按 `account.srp_version` 造 `BnetSRP6Base`，`srp->CheckCredentials(srpUsername, password)`；第二轮则是 `public_A` / `client_evidence_M1` → `VerifyClientEvidence` 验 M1。
   - **验证码/邮箱验证：不需要**（邮箱只用于账号找回；`totp_secret` 非空时才要 AUTHENTICATOR 动态码——来自 `account` 表，普通号通常为空）。
   - 通过后发 **loginTicket**（`TC-<40 hex>`，有效期 `LoginREST.TicketDuration` 默认 3600s，写 `battlenet_accounts.LoginTicket/LoginTicketExpiry`）。
2. **BnetServer gRPC（BattlenetPort 默认 1119）**
   - `AuthenticationService::HandleVerifyAuthToken` 用缓存 loginTicket 换账号信息；过期/未知 → 要求网页登录（ERROR_TIMED_OUT/DENIED）。
3. **Realm join（GetRealmListTicket → JoinRealm）**
   - 客户端自报一个 **32 字节随机 `clientSecret`**（`GameUtilitiesService.cpp:264-287`，`Param_ClientInfo` 里 `info.secret`）。
   - 服务端再生成 32 字节 `serverSecret`，拼成 64 字节 **`keyData`** 写库：`UPDATE account SET session_key_bnet = ? ...`（`RealmList.cpp:487-502`，`LOGIN_UPD_BNET_GAME_ACCOUNT_LOGIN_INFO`）。
   - 返回的 join ticket 里带 `serverSecret`（JoinSecret）给客户端。
4. **World 连接（世界端口）**
   - `CMSG_AUTH_SESSION` 里带 `RealmJoinTicket` JSON（`gameaccount` 字符串）+ LocalChallenge + Digest。
   - 服务端查 `session_key_bnet`（64B，长度必须=64，否则查不到账号），**Digest = HMAC-SHA512(SHA512(keyData) ⊕ buildAuthKey, LocalChallenge ‖ ServerChallenge ‖ AuthCheckSeed)**（`WorldSocket.cpp:775-790`）。
   - **注意**：若 `build_info` 表里没有该 build 的 `AuthKeys`，会按 `Network.SkipBuildAuthKeyCheck` 配置**跳过 Digest 校验**（`WorldSocket.cpp:755-772`）——这是配置项，私服未知，不能指望。
   - 校验后派生世界会话密钥（HMAC-SHA512(keyData, challenges, SessionKeySeed)，取 40B），再派生加密密钥（EncryptionKeySeed），发 `SMSG_ENTER_ENCRYPTED_MODE`（Ed25519 签名，1.60+ 按 RegionGroup 选公钥）。之后全部报文头加密。
5. **续接会话（ContinuedSession）**：`CMSG_AUTH_CONTINUED_SESSION` 允许用**已存 session key**（`LOGIN_SEL_ACCOUNT_INFO_CONTINUED_SESSION`）重连接管实例连接，Digest = HMAC-SHA512(sessionKey, ConnectToKey ‖ challenges ‖ ContinuedSessionSeed)。这是给副本分线用的，但原理上是一条**不重新过密码**的复用通道——前提是手里有有效 sessionKey。

### 1.2 「只拿账号名」结论

- **不可能**。密码存的是 SRP salt+verifier（`account.salt/verifier binary(32)`，H 函数不可逆），协议交互必须提供明文密码或等价的 M1/M2 证据。
- 本地**没有明文密码**：
  - `WTF\Config.wtf` 无账号/密码（只有 `portal "CN"`、`agentUID "wowf"`）。
  - WTF 账号目录名只有账号名（`155878451#2` / `A15969651969`）。
  - SavedVariables（GUGU/AHDriver/PBAPI）里没有 password/凭据。
  - `.battle.net\config` 两个文件是 CDN 构建清单（build-num 3140），非凭据。
  - 仓库 `.longtask` 全量搜索：只有无关的 Mac/SSH/VNC 密码记录，**没有 WoW 账号密码**。
  - `wow_loader.dll` 里没有 `realmlist/3724/密码` 等明文串（字符串提取无命中）——它更可能是启动器补丁器而非凭据仓库。
- 唯一的本地「免密材料」理论上只有**客户端缓存的 loginTicket**（1h 有效、服务端存 battlenet_accounts 表）或**当前会话 session key**（在 Wow.exe 内存里）。ticket 落盘位置未在客户端目录找到（.battle.net 配置只有 CDN 清单；BlizzardBrowser/CEF 缓存可能，但未实锤）；session key 只在运行中内存里，属于「碰客户端」，不算纯后台新通道。
- 另：私服可能对 `WrongPass.MaxCount` 计数/临时封 IP 或账号（源码默认 0=关，但私服常开），**乱试密码 = 直接封号风险**，禁止试探。

---

## 2. 登录成功后的世界协议（聊天/GM 命令怎么发）

- **聊天包**（ForeverCore `Opcodes.h:218-230`）：`CMSG_CHAT_MESSAGE_SAY = 0x2C0023`（还有 WHISPER/EMOTE/YELL/GUILD/PARTY/RAID/CHANNEL 等一整套，全部 `HandleChatMessageOpcode`）。
- **命令入口**：`WorldSession::HandleChatMessage`（`Handlers/ChatHandler.cpp:145`）先过语言/沉默/长度检查，然后 `ChatHandler(this).ParseCommands(msg.c_str())`（行 235）——**任何以 `.` 开头的文本（含 `.tele`）都在这条包上执行**，无需特殊 GM opcode。GM 权限来自账号 RBAC（`account_access.SecurityLevel`）。
- **会话加密**：世界端口从 `CMSG_AUTH_SESSION` 起到 `SMSG_ENTER_ENCRYPTED_MODE` 后全部加密（HMAC-SHA512 派生 + Ed25519 签名 + 加密头）。**不是 TBC 的 RC4 头加密，而是现代 TC 的 AES/Ed25519 加密模式**——自己做客户端要逆完整套。
- **现成客户端库**：
  - `fjaros/wowchat`（Scala）：支持 1.12.1/2.4.3/3.3.5/4.3.4/**5.4.8 build 18414**，**不含 1.60.1，不含 BnetServer 登录栈**。它的登录代码是**老 SRP6 authserver 包**（`AUTH_LOGON_CHALLENGE/PROOF`），与 ForeverCore 的 REST+gRPC 完全不同 → **不能直接用**，最多借「命令行封装 + 聊天发送格式」。
  - 仓库里另存了一份 `lyracore wire-harness` README（Rust，build 5875 客户端）——同样只支持 vanilla 5875 老协议。
  - **ForeverCore 本身没有配套的「外部协议客户端」**；`TortoiseBotsForever` 的 bot 是**服务器进程内**的无 socket `BotSession`（`forever/src/TbBotSession.h`：`WorldSession` 子类、`isBot`、无 socket），不是网络客户端。它能「登录任意角色」是因为它直接跑在 worldserver 内部、走 `LoginQueryHolder` 加载角色——**这条 God mode 只对服主/服务器侧可用**，对外部无用。
- **Warden/反作弊**：ForeverCore 源码**没有 Warden 模块**（全仓搜 `Warden` 只有 QuestFactionReward 之类误中），所以协议层没有客户端内存校验。但这不代表没风险——私服 GM 看登录日志/IP/客户端指纹异常照样封号。
- **一个账号只能一个会话**：`BotMgr::Login` 里明确「one session per account」规则；同账号同角色被顶会互踢（`WOW_FAIL_ALREADY_ONLINE` 类似逻辑在 world 连接层）。**用协议客户端登录 = 顶掉 owner 正在用的客户端**（除非服务端允许同账号多会话，现代 TC 会踢旧的）。

---

## 3. 服务器侧不靠客户端输入的 GM 机制

| 机制 | 源码证据 | 可达性 |
|---|---|---|
| **worldserver 控制台 stdin** | `Console.Enable = 1`（默认开） | **不可达**：进程在服主服务器上，stdin 进不去。 |
| **RA / Telnet 远程控制台** | `worldserver.conf.dist:3594-3599` `Ra.Enable = 0`（默认关） | 默认关；开了也只是服主自己用，无凭据。 |
| **SOAP** | `SOAP.Enabled = 0`，`SOAP.IP = 127.0.0.1`，`SOAP.Port = 7878`（`Main.cpp:398`） | 默认关且绑 127.0.0.1；私服大概率没开。要开需服主。 |
| **TortoiseBots 仪表盘 HTTP** | `docs/server/dashboard.md`：`http://host:8095`，`/api/v1/auth/login` 用 GM 账号+密码登录，MIN_GM_LEVEL=2 | 这是**模块级**功能，需服主在 worldserver 旁边跑 Go 二进制；我们连的是公网私服，未知是否启用、端口未知。且登录仍要 GM 账号密码。 |
| **数据库直改** | 见 §4 | **没有 DB 凭据**（MySQL 在服主机器上，`worldserver.conf` 的 `LoginDatabaseInfo` 我们看不到）。 |

结论：**没有一条我们现阶段能触达的服务器侧通道**——除非拿到服主/服务器控制权或 DB 凭据。这不是技术难度问题，是权限边界。

---

## 4. GM 命令远程影响在线角色：`.tele name <玩家> <地点>`（源码实锤）

ForeverCore `src/server/scripts/Commands/cs_tele.cpp`：

- 命令树（行 45-65）：
  - `.tele <name>` → `HandleTeleCommand`（Console::No，把自己传到 game_tele）
  - `.tele name <玩家> <location|$home>` → **`HandleTeleNameCommand`**（`RBAC_PERM_COMMAND_TELE_NAME`，**Console::Yes**）
  - `.tele name npc <...>` 等子命令
- `HandleTeleNameCommand`（行 177-209）：第一个参数是 `Optional<PlayerIdentifier> player` —— **可以指定任意玩家名**；未给则用选中目标/自己。`where` 接受 game_tele 名（=`stormwind` 之类）或 `$home`。
- `DoNameTeleport`（行 124-176）：
  - 目标**在线**：`target->TeleportTo({mapId, pos})`，在线且 `HasLowerSecurity` 检查通过即可。**在线角色会被服务器直接传走**，不需要目标客户端做任何事（客户端只收 SMSG）。
  - 目标**离线**：`Player::SavePositionInDB(...)` 直接写 `characters.position_x/y/z/orientation/map/zone`。**离线改库这条路是服务器自己实现的**——下次登录角色就在暴风城。**这是纯后台可行路径（前提：有 GM 会话）。**
- 权限：`HasLowerSecurity(target, ...)`（`Chat/Chat.cpp:52-100`）——GM 安全级必须**高于**目标。自己传自己通常同号无碍（`HasLowerSecurity` 对同账号相等级？相等时 `m_session->GetSecurity() < target_ac_sec` 为 false，不拦）。同账号 GM 号查自己角色：通过。
- 相关命令同样可用：`.summon <玩家>`（拉到你身边，`cs_misc.cpp:494`）、`.appear`（跳到目标，`cs_misc.cpp:353`）、`.kick`（踢下线，Console::Yes）、`.save`/`.saveall`、`.send message`（`cs_send.cpp`）、`.go xyz`（`cs_go.cpp:69`）。
- 大地图暴风城拍卖行坐标：可用 `.tele stormwind`（game_tele 表里有 `stormwind`，具体坐标在 world 库 `game_tele` 表；源码不写死）。若需精确 AH 坐标需 `.go xyz <x> <y> <z> <map>` 或 `.tele name <玩家> stormwind` 落点后步行——落点即城中心，AH 在附近。

**关键结论：`.tele name 本地词元每天 stormwind` 完全支持「指定目标玩家」，在线/离线都能生效；离线走 DB 写入，在线走服务器内存传送。唯一前提 = 你得先有一个 GM 会话发这条命令。**

---

## 5. 登录凭据排查（只报告，不尝试登录）

| 位置 | 结果 |
|---|---|
| `WTF\Config.wtf` | 无账号/密码；`portal "CN"`、`agentUID "wowf"` |
| `WTF\Account\155878451#2\` | 账号名只有目录名 `155878451#2`；`config-cache.wtf`/`bindings-cache.wtf` 无凭据 |
| `WTF\Account\A15969651969\` | 空 SavedVariables（另一个战网号，几乎未用） |
| SavedVariables（GUGU/AHDriver/PBAPI/…） | 无 password 字段（PBAPI 的 "account" 全是 API 名） |
| `wow_loader.dll` | 字符串扫描无 realmlist/3724/密码明文；用途=启动器补丁/注入，不是凭据仓 |
| `.battle.net\config\*` | CDN 构建清单（build-num 3140），非凭据 |
| `Launcher.db` | 4 字节（"zhCN"），非凭据 |
| 仓库全局 grep（`.longtask`/`tools`/`docs`） | 无 WoW 账号密码；仅有 Mac/SSH/VNC 等无关口令 |
| 启动参数 | `Wow.exe -launcherlogin -uid wowf`（自动登录，走启动器/战网 token，非明文密码） |

**没有找到任何可用的 WoW 明文密码或 loginTicket。** 登录凭据不在本地落盘。

---

## 6. 三条路线结论与下一步

### A. 协议直连（自研 1.60.1 客户端）

| 项 | 评估 |
|---|---|
| 需要什么 | ① **账号明文密码**（SRP 验不过就全链断）**或**有效 loginTicket/一次性复用会话材料；② 实现完整 BnetServer 栈：REST 表单登录 → protobuf gRPC VerifyAuthToken/GetRealmListTicket/JoinRealm → world CMSG_AUTH_SESSION（RealmJoinTicket + HMAC-SHA512 Digest，需 `build_info` 表里的 buildAuthKey）→ SMSG_ENTER_ENCRYPTED_MODE 加密握手 → CMSG_CHAT_MESSAGE_SAY 发 `.tele`。 |
| 难度 | **很高（周级~月级）**。1.60.1 是魔改协议：wowchat/tentacli/wire-harness 全部不适用；世界加密是 Ed25519 签名的现代加密模式，不是老 RC4；build auth key 在服务端 `build_info` 表（数据库），客户端从启动器 key store 取——**我们要自己实现「伪造 key store」或确认私服 `SkipBuildAuthKeyCheck=1`**。 |
| 附带风险 | 与 owner 客户端**同账号互踢**（一账号一会话）；私服正常登录审计会记录陌生 IP/指纹，封号风险真实；WrongPass 计数；不知道密码时任何试探都危险。 |
| 可能性 | **在拿到密码之前，可行性=0**；拿到密码后，技术上可行但要自己写一个 ForeverCore 专用协议客户端，工作量与自建服 mod-playerbots 路线（`_research` 已有结论）相当甚至更高。 |
| 下一步 | 不试密码。若 owner 愿提供**专用测试账号的密码**，可先做最小握手验证（REST 登录 → gRPC → world auth → 发一条 `.say` 回显），再评估是否值得实现聊天命令子集。 |

### B. 改库传坐标（characters.position_x/y/z/map）

| 项 | 评估 |
|---|---|
| 前提 | 能连私服 MySQL。**现在完全摸不到**：DB 在服主服务器（`worldserver.conf` 的 `LoginDatabaseInfo` 只存在服主侧），我们没有任何 DB 凭据/地址/端口。 |
| 若拿到 DB | 对**离线角色**：`UPDATE characters SET position_x=..., position_y=..., position_z=..., orientation=..., map=1602, zone=1519 WHERE name='本地词元每天'`，下次登录生效（核心源码 `SavePositionInDB` 证明服务端自己就这么干）。对**在线角色**：内存里的坐标会在 autosave（`PlayerSaveInterval` 默认 15 分钟，`Player.cpp:161`）或 `.save`/登出时**覆盖**你的写库值——必须先踢下线（`.kick`）或让 owner 下线，再改库。 |
| 风险 | 在线覆盖；改错 map/zone 导致掉虚空/卡地形；私服可能有审计；与 GM 命令相比没有任何优势。**不推荐**，除非已有 DB 权限（那是另一类任务，需要服主授权）。 |
| 下一步 | 无（没有权限，不展开）。 |

### C. 服务器 GM 命令（`.tele name 本地词元每天 stormwind`）

| 项 | 评估 |
|---|---|
| 事实 | 命令**存在且支持指定玩家**（`HandleTeleNameCommand` 的 `Optional<PlayerIdentifier>`，在线传送 / 离线写库都在 `DoNameTeleport`）——这条链本身是私服官方支持的正规机制。 |
| 前提 | 要有一个 **GM 会话**发这条命令。可选通道：① 协议直连（回到 A，需密码）；② 服主控制台/RA/SOAP/dashboard（我们没有服务器侧权限）；③ **游戏客户端聊天框**（owner 现在的前台方案——`.tele stormwind` 已实测可发，本轮约束恰好排除前台）。 |
| 风险 | 若用在线角色自己 `.tele`：无风险（只是自己的角色移动）。若用 GM 号 `.tele name` 传别人：同号 GM 权限通常够，但要注意 `HasLowerSecurity`（目标安全级不能≥GM 号）。 |
| 下一步 | 若 owner 愿意给「专用 GM 测试账号的密码」→ A+C 合并：协议登录该 GM 号 → `CMSG_CHAT_MESSAGE_SAY` 发 `.tele name 本地词元每天 stormwind` → 目标角色（在线/离线皆可）被服务器传送。**这是纯后台、不碰前台、不碰 Owner 客户端会话的唯一正道**（注意：若 GM 号与目标号同账号，登录 GM 号会踢掉目标号的客户端会话）。 |

---

## 7. 总判定（给 owner 一句话）

- **三条路线里，只有「C 的机制」是官方支持且在线/离线都生效的**；但 C 的**发送通道**目前只有两条：游戏客户端前台（被本轮约束排除）或一个真实 GM 会话——而 GM 会话要么要服务器控制台（无权限），要么要账号密码（本地没有明文密码，SRP 不可逆）。
- **A 在不知道密码时可行性为 0**；知道密码后也不是「wowchat 改个版本号」——ForeverCore 是 BnetServer 登录栈 + 加密世界会话，必须自研 1.60.1 客户端，周级以上工作量，且有踢号和封号风险。
- **B 需要数据库权限，当前没有任何入口**，即便有也会被在线 autosave 覆盖（先踢人再改库）。
- **建议的最小验证顺序**：① 问 owner 是否有专用测试 GM 号的密码（不碰主号）；② 若有，先只做 REST 登录 + world 握手 + 发一条 `.say` 自回显，验证 A 的技术可行性；③ 握手通了再实现 `.tele name <角色> stormwind`；④ 全程只用一个隔离测试号，不拿主号试错。
- **明确不要做**：猜密码/撞库（WrongPass 计数 + IP 封禁）、逆向/抓取他人 loginTicket、从运行中客户端内存偷 session key（碰客户端且违 owner 约束）、扫描私服端口找 dashboard/SOAP（无授权扫描=攻击行为）。

---

## 附：源码索引（本次取证路径）

- 认证：`_research/clones/TrinityCore-forever/src/server/bnetserver/REST/LoginRESTService.cpp:326-470`、`src/server/bnetserver/Services/AuthenticationService.cpp:74-200`、`src/server/bnetserver/Services/GameUtilitiesService.cpp:240-360`
- 世界会话：`src/server/game/Server/WorldSocket.cpp:620-880`（Digest/派生）、`:1000-1085`（ContinuedSession）、`src/server/shared/Realm/RealmList.cpp:452-520`（JoinRealm/session_key_bnet）
- 聊天命令：`src/server/game/Handlers/ChatHandler.cpp:145-235`（ParseCommands）、`src/server/game/Server/Protocol/Opcodes.h:218-230`
- GM 传送：`src/server/scripts/Commands/cs_tele.cpp:45-210`、`src/server/game/Chat/Chat.cpp:52-100`（HasLowerSecurity）、`src/server/entities...\Player.cpp:20054`（SavePositionInDB，TC3.3.5 同款签名）
- 角色位置字段：`sql/base/characters_database.sql:1341-1366`（position_x/y/z/map/zone/orientation/online）
- 无 Warden：全仓 `Warden` 仅命中 QuestFactionReward 等误报；无 `Warden` 配置项
- bot 无 socket 会话：`_research/clones/TortoiseBotsForever/forever/src/TbBotSession.h`、`forever/src/TbBotMgr.cpp:418-540`
- 本地凭据排查：`WTF\Config.wtf`、`WTF\Account\155878451#2\*`、SavedVariables、`.battle.net\config`、`wow_loader.dll` 字符串、仓库 grep
