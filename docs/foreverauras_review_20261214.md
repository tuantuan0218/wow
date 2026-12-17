# ForeverAuras 插件调查（2026-12-14）

## 结论

用户说的 “Forever Aura” 正式名称通常是 **ForeverAuras**。它不是单一的光环提示，而是 **WeakAuras2 针对 WoW Forever（Interface 16001）的修改版/替代框架**：用图标、进度条、文字、分组等显示 buff、debuff、冷却及其他触发信息。

本项目另有 `_research/foreverauras/warlock.lua`，它属于 hatterstea 的独立术士/德鲁伊 DoT 追踪插件，不是 neroxrw 主框架本身。

## 1. 主插件：neroxrw/foreverauras

- 主仓库：https://github.com/neroxrw/foreverauras
- CurseForge：https://www.curseforge.com/wow/addons/foreverauras
- 当前 release：**1.4.60**，发布于 **2026-12-13**。
- Release 附件：`ForeverAuras-1.4.60.zip`，13,243,049 bytes。
- 附件 SHA256：`a5341a70f8d23174dd2152e06b862c22a4c5f8e7f2d4086eae4892221541c2cc`。
- TOC：`Interface: 16001`、`X-Flavor: Forever`、`Version: 1.4.60`。
- 许可证：GPL-2.0；README 明示为 WeakAuras2 修改版，并包含 M33kAuras 代码。
- 打开设置：`/fa` 或 `/foreverauras`，也可点小地图图标。
- 1.4.60 主要更新韩语、法语翻译；1.4.56–1.4.59 连续做了进入战斗卡顿、登录、内存、共享读取器等修正，仍在活跃维护。

### 工作原理与限制

- Forever 的 Secret API 限制插件直接读取/操控部分战斗信息；插件可借助 Blizzard CDM（Cooldown Manager）及游戏原生安全显示后端展示数据。
- **Modern 图标**由游戏绘制，战斗中可持续显示光环/冷却；插件自行计算出的染色等自定义变化不一定能在战斗中实时改到图标上。
- **Legacy 图标**由插件绘制，可做更多自定义染色，但战斗中又受光环可见性限制。
- 旧 WeakAuras 导入字符串并非全部兼容：脱战用途大多可迁移，战斗中依赖受保护数据或逻辑的功能要逐项验证。
- 它本质上是游戏内 UI 框架；本次调查未发现向外部 Python 产线导出 DoT/CD 真值的现成接口。

## 2. 本地已有源码：hatterstea/foreverauras

- 仓库：https://github.com/hatterstea/foreverauras
- 描述：恢复 WoW Forever 中此前可由 WeakAuras 实现的 DoT 追踪，目前只有术士和平衡德。
- 本地文件：`_research/foreverauras/warlock.lua`。
- 本地 `git hash-object`：`7925e188d96b226d86c1c36c048dc226a7aff66f`。
- 上游 `ForeverAuras_Warlock_Dots/ForeverAuras_Warlock_Dots.lua` 的 Git blob SHA 完全相同，且大小均为 38,551 bytes，故本地文件与上游逐字节一致。
- 上游最后提交为 2026-09-26；本地只有 Lua 研究副本，没有 TOC，不是完整可安装目录。

### 术士模块功能

- 显示顺序：Curse｜Bane｜Corruption｜Siphon Life｜Immolate。
- 普通 DoT：剩余时间大于 3 秒隐藏；不超过 3 秒显示倒计时；缺失时显示图标并发光。
- Bane 三技能共用一个槽；Curse 和 Immolate 有各自的启用/记忆规则。
- 命令：`/fa test|unlock|lock|reset|on|off|clear|status`。
- 战斗中追踪机制：`UNIT_SPELLCAST_SUCCEEDED` 记录自己的成功施法，并按目标 GUID/姓名板保存；脱战时通过 `UNIT_AURA` 重新扫描校正。
- 因此驱散、抵抗、天赋自动刷新等没有对应成功施法回执的变化，战斗中可能出现估算偏差；上游 README 也明确写出这一限制。
- 这个“成功施法回执账 + 脱战校正”的架构与本项目现有真值账路线一致。

## 3. 可直接导入的暗牧/神牧配置包

- 仓库：https://github.com/EllisKOsborn/forever-auras
- 配置：`packs/ShadowPriest.txt`（v1.5.1）与 `packs/HolyPriest.txt`（v1.0.0）。
- 它们是要导入 neroxrw 主插件的配置包，不是独立插件。

### 暗牧包已有功能

- 自身 buff 提醒：暗影形态、心灵之火、耐力、精神、种族技能；脱战可点击补 buff。
- DoT/轮换：痛、噬灵瘟疫、心灵震爆、灭、吸血鬼拥抱、暗影交织。
- DoT 最后 3 秒金色发光，缺失时灰色加红框；震爆/灭冷却结束战斗中紫色发光。
- 灭在目标低于 20% 且可用时显示红色斩杀框；不是精确击杀预测。
- 还包括精神分流等触发、盾/虚弱灵魂、施法条、精神鞭笞跳点、法力条及辅助技能冷却。
- 导入方式：安装主插件后，脱战输入 `/fa` → Import → 粘贴 `ShadowPriest.txt` 全文。
- 该包默认隐藏游戏原施法条，可在 Cast bar 的 Custom Options 中关闭此行为。

## 4. 简中版本

- 社区简中仓库：https://github.com/91rinb18/foreverauras-1.4.28-zh_cn
- 仅明确适配 **1.4.28**，其 README 明示不保证 1.4.29 及之后版本；相对当前 1.4.60 已明显落后。
- 若要最新修正，优先使用上游 1.4.60；若使用旧简中包，需要接受版本停滞并重新核对兼容性。

## 5. 本机状态与项目判断

- `D:\World of Warcraft\_forever_\Interface\AddOns\` 存在，共 39 个插件目录。
- 调查时未发现 `ForeverAuras`、`ForeverAuras_*` 或 hatterstea 对应目录；01:2x 已按 §7 安装。
- 现有 `!ForeverHub` 中也未检索到 `ForeverAuras`/`WeakAuras` 字符串。
- 对当前暗牧产线而言，ForeverAuras + ShadowPriest 包适合补充 **可视化提醒、DoT 计时、冷却和施法条**。
- 它与 PBRotate/dot_autopress 的自动决策、翻页、按键不是同一层；要接现有自动化仍需保留 PixelBridge/回执账/CD 真值通道。
- 若同时安装 hatterstea 术士模块与主插件，两者都注册 `/fa`，需注意斜杠命令冲突；当前角色为牧师时术士模块会因职业 guard 直接返回。

## 6. 本次验证记录

- GitHub API：主仓库 README、TOC、release、目录均 HTTP 200。
- CurseForge 页面直连返回 403 验证页，因此版本与下载信息以主仓库 release 为准。
- `web_search` 宿主缺少搜索 API 配置，改用 GitHub API、仓库文档和本地源码交叉验证。
- `pwsh -File tools\verify-longtask.ps1` 初次执行为 1 项 FAIL：当时有两个未跟踪的 `docs/sio_combat/originalrun_cef_chain_review.*`；提交前这些文件已被并行任务收走，最终复测 **9/9 PASS、exit 0**。本次未修改、未暂存这两个并行任务文件。
- 本轮只做只读调查与本文档记录，未修改游戏插件、生产代码或运行进程。

## 7. 1.4.60 安装与暗牧包审计（01:2x）

### 主插件

- 从 release 附件下载 `ForeverAuras-1.4.60.zip`，本地 SHA256 `a5341a70f8d23174dd2152e06b862c22a4c5f8e7f2d4086eae4892221541c2cc`。
- 对照来源不是凭空“release 一致”：GitHub REST API `repos/neroxrw/foreverauras/releases/tags/1.4.60` 的 asset 对象带 `digest: "sha256:a534...c2cc"`，与本地相同。Release HTML 页面不显示该字段，但 API 会返回。
- 解压后部署 5 个目录到 `D:\World of Warcraft\_forever_\Interface\AddOns\`；目标 TOC 实测 `Interface: 16001`、`Version: 1.4.60`、`X-Flavor: Forever`。

### 暗牧包解包审计

- 导入串同步为 EllisKOsborn/forever-auras 仓库 `main` HEAD `894cc3caae99eeabe61fdc205bdc74e40fe535b9` 的 `packs/ShadowPriest.txt`；本地文件 SHA256 与该源文件完全一致：`178871a3c4c609d1ec80d30d55973cc1c5c3d64c3043e2bf89ddbdfd3e750122`。
- 使用本地 `lupa` 只运行 LibSerialize/LibDeflate 解码器，**没有执行包内任何自定义动作**；审计数据在 [foreverauras_shadowpriest_audit.json](<foreverauras_shadowpriest_audit.json>)。
- 解包结果：顶层 `m="d"`、`v=2000`、`s="1.4.3"`；根显示 `internalVersion=91`，描述明确为 **shadow priest pack 1.5.1**，共 46 个子显示。
- 自定义代码共 7 段：
  - 1 段隐藏游戏原施法条，且提供 `hideGameCastBar` 配置开关；属于界面行为，不是数据外发。
  - 6 段是脱战点击补 buff 的 SecureActionButton，分别对应 15473 Shadowform、588 Inner Fire、1243 Fortitude、14752 Divine Spirit、2652 Touch of Weakness、18137 Shadowguard。
  - 所有补 buff 代码都有 `InCombatLockdown()` 保护，只监听玩家/进入世界/战斗结束事件；唯一游戏动作是用户点击后的 `/cast` 宏，不是自动施法。
- 静态扫描没有命中代码执行、聊天/斜杠命令、邮件/交易/背包、社交账号、网络/进程、删除/离队等危险模式。
- 结论：该包可以继续导入。游戏当时未运行，所以游戏内导入和显示验证仍待用户操作。
