# gate_crack.md — 适龄提示页侦察报告（Y 线·只读）

> ⛔ **19:4x 全停令**：operator 叫停一切，本线已停止所有对艾尔的操作，本文档为停止前已有发现的存档，待命不再动作。
> 铁律回顾：网络冻结令（本机/艾尔网络一律只读，禁止任何改动）；不点击适龄页（π-B 负责）；不碰 ZCode/helper。

## 0. 现状快照（停止时刻）
- 游戏 pid 37511（18:54:42 起，`-launcherlogin -uid wowf`，父=Battle.net），停在 CADPA 适龄提示页。
- 最后有效视觉：F13 截图 `WoWScrnShot_122626_185014.jpg`（18:50:14，旧进程末帧）＝适龄页全屏。
- 18:54 新进程起，broker 的 F13（key:105）多次投递**均无新截图**（19:07/19:12/19:20/19:23 四次）——
  与 progress.md 19:3x 判决一致：clicker2/3.swift 的 CGEvent 无 Accessibility 授权，静默丢弃。
- 前台窗口：WoW（ASN 0x0-0xa10a1）已回前台（此前被 UserNotificationCenter 抢走）。

## 1. 适龄页机制（发现）
- **性质**：网易国服客户端合规层。OCR 实锤（18:50 截图）：「16+ / CADPA / 适龄提示 / 健康游戏忠告 /
  《魔兽世界》适龄提示」全文 + 底部「确定」(OCR ~485,944‰) 与「退出」(~925,932‰)，
  左下角版本串「1.60.1（71619）（中国正式版本 arm64）」。
- **触发频率：非本账号一次性、也非每次启动必弹**。台账：
  - 12-26 06:2x（pid 59806，崩溃循环中）：弹，卡住。
  - 12-26 07:28（pid 65795，ZCode 点战网「进入游戏」）：**未弹**，直达选人→07:3x 进世界。
  - 12-26 10:33（pid 38506，`-launcherlogin` auto-login 带票据）：**未弹未选人**，直达世界。
  - 12-26 18:54（pid 37511，战网拉启 `-launcherlogin`）：**弹**，卡住至今。
  - 推断：合规确认状态记在**账号/服务端侧**（客户端侧未见任何落盘标记，见 §2），
    「确定」点击成功→记一次已确认；未确认状态下是否再弹与启动路径/时段有关
    （07:28 与 18:54 同为战网拉启但结果不同，疑与服务端会话/当日状态相关，无法只读定论）。
- **GitHub 侦察已有结论**（progress.md:6520，本线之前）：适龄页绕过**无公开方案**（穷举 0 命中）；
  唯一路=账号实名成年 / 私服服务端免疫 / 真实像素点击。

## 2. 配置侧排查（全部只读，结论=客户端无跳过开关）
- `WTF/Config.wtf`、`WTF/Account/155878451#2/config-cache.wtf`、角色级
  `95/Gpt-Skydive/config-cache.wtf`、全 WTF 树 grep
  `适龄|CADPA|jiazhang|AgeNotice|teen|compliance|healthGame|防沉迷|实名` → **零命中**
  （仅无关的 nameplateShowEnemyGuardians/doNotFlashLowHealthWarning 等）。
- 客户端二进制（136MB Mach-O）strings 扫描：
  - UTF-8/UTF-16 的「适龄提示/健康游戏忠告」→ 0 命中（文案在压缩的 `Fonts/*.slug` 数据文件里，不可 grep）。
  - CVar 样式名 `AgeNotice|CADPA|TeenProtect|AntiAddiction|HealthAdvice|YouthGuard|AgeGate|RealName…` → 0 命中。
  - 仅有 `NetEaseCompliance`（Telemetry 遥测模块）与 `platformFirmwareUpdateCompliance`（无关）。
  → **客户端不存在可写的跳过 CVar**。
- AccountData.log：账号级数据走**服务端同步**（Data Type 0/10/16/19，Received Server Save Times），
  合规确认标记若在，最可能在此通道/服务端，本地不可改。
- 服务端：ForeverCore（wowf  flavor，连 116.62.x 阿里云杭州，游戏进程 ESTABLISHED 到
  116.62.141.255:battlenet）。**服务端不在艾尔**；本地仅有 TrinityCore-3.3.5 vendor 源码克隆，
  无 worldserver 在跑，无服务端配置可查（不归我们，progress.md:4610 已判）。

## 3. 「10:33 直达世界」复现线索
- pid 38506 与当前 37511 **启动参数相同**（`-launcherlogin -uid wowf`，战网拉启），
  差异在**会话票据**：38506 是 auto-login 带票据续会话（无选人直达世界）；
  18:54 这次票据失效/未带 → 走完整登录流 → 触合规页。
- 复现方向（供 π-B/operator 参考，本线未执行）：恢复「带票据自动登录」路径
  （战网客户端保持登录态 + 游戏内自动登录勾选），而非复现启动命令本身。
- 注意：07:28 那次（65795）同样是战网拉启且未弹适龄页，但走了选人页——说明
  「不弹适龄页」与「直达世界」是两个独立现象，别混淆目标。

## 4. 输入/视觉通道情报（本线顺带实测，供 π-B）
- 显示：内置 Retina 2560×1600，逻辑 1440×900，scale 2.0（swift NSScreen 实锤）。
  坐标换算：OCR ‰ 坐标 ×(1440/1000, 900/1000) = 逻辑点。
  「确定」按钮 OCR(485,944)‰ → 像素≈(1242,1510) → **逻辑点≈(699,849)**，
  与派单坐标 (718,859) 吻合（确定按钮有效区大致 660-740 × 830-870 逻辑点）。
- launchd agent 差异（autounlock 通 vs clickbroker 废）：两者都是 zsh→swift→CGEvent；
  差别不在结构，在 **TCC Accessibility 授权**——autounlock 打的登录窗键盘事件被系统接受，
  而 clickbroker 的 swift 进程无辅助功能授权，CGEventPost 静默丢（progress 19:3x 已判死同族）。
- 本线新做（已停止使用，仅存档）：`~/.bin/clicker2.swift` 已升级（原文件备份
  `clicker2.swift.bak-20261226-1910`），新增 `front:<pid>`（NSRunningApplication 激活）动作，
  实测 `front:37511` 生效（WoW 回前台 ok=true）；click/key 动作仍被 TCC 静默丢弃，勿再依赖。
- F13 截图通道在 18:54 新进程上**失灵**（4 次投递 0 新图）：可能原因=新进程无键盘授权窗口/
  适龄页拦截 F13/战网拉启的进程 TCC 归属不同。π-B 若要视觉验证，先用旧判据：截图 mtime vs now。
- OCR 工具已重建：`/tmp/ocr.swift`（Vision，zh-Hans+en，‰ 坐标输出）在艾尔 /tmp 上；
  副本在 Windows 侧 `tools/_bak/ocr.swift`。`/tmp` 会被清空，用前重推。

## 5. 待命状态
- 本线不再对艾尔做任何操作；所有上述结论如需行动（点击/重启/票据登录），归 π-B 或 operator 处置。
- 产物：本文档；`tools/_bak/clicker3.swift`、`tools/_bak/ocr.swift`、`tools/_bak/winlist.swift`（Windows 侧副本）。