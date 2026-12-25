# swarm_A — 艾尔(Mac) WoW 游戏拉起（2026-12-26）

任务来源：main 派单（深链直启 WoW，绕开按钮点击；游戏起来后 F13 截图验证视觉通道→适龄提示→选人→进世界）。
铁律：网络冻结令（只读网络，禁止任何网络改动，本机 WIN 与艾尔同）；ssh 单条 ≤110s；绝不 pkill Battle.net/clickbroker/local.autounlock/local.lidwatch/air_ssh 自身；不碰 ~/.air_backup_staging b2/b3/b4。

## 现场基线（探查中）
- 目标主机：192.168.1.12（Air, M1 8GB），`python tools/air_ssh.py '<cmd>'`，sudo -n 可用（待实测）。
- 游戏判据：进程 `World of Warcraft.app/Contents/MacOS/World of Warcraft`（排除 Launcher）出现且 CPU 活跃。
- 已知人肉坐标：适龄提示确定(723,861)、选人进世界(639,747)、Battle.net「进入游戏」(156,775)（点击无效，故走深链）。

## 深链尝试计划
1. `sudo -n launchctl asuser 501 /usr/bin/open 'battlenet://WOW'` → 8s → 数游戏进程
2. 变体：battlenet://WOW/CN、battlenet://WOW/cn、battlenet://wow、battlenet://Game/Launch/WOW

## 步骤日志
- 07:22 基线：Battle.net(pid 40602)在跑；游戏进程无；clickbroker 活(pid 30697, zsh broker.sh)；/tmp/wowcmd.log 有 07:07/07:11 两次 click:156,775 历史；前台原为 ZCode(dev.zcode.app)；SUDO_OK；_forever_/ 下有 World of Warcraft.app，Screenshots/ 目录尚不存在。
- 07:23-07:25 深链 5 连发全灭：`sudo -n launchctl asuser 501 /usr/bin/open 'battlenet://WOW'`、`.../WOW/CN`、`.../WOW/cn`、`.../wow`、`.../Game/Launch/WOW` 全部 OPEN_OK、Battle.net 被激活到前台（lsappinfo front=net.battle.app），但 8s+ 后游戏进程始终 NOGAME_PROC。结论：深链只翻页不启动，走 ZCode 兜底。
- 07:25 CDP 确认：127.0.0.1:9222 Chrome/152 响应；cdp_type.py='focus task input, insert text, press Enter'；clicker 协议=echo 'click:x,y' 或 'key:code' > /tmp/wowcmd（broker 0.5s 消费，日志 /tmp/wowcmd.log）。
- 07:25 派 ZCode 截屏任务成功，/tmp/bnet3.png (96KB) 数秒内落地；CDP 派活返回任务列表文本（历史任务：战网截屏检查弹窗/紧急单步适龄提示(720,731)/重新进游戏流程）。
- 07:26 OCR(/tmp/ocrall.swift)结果：`156,775 = 进入游戏`（左下游戏卡：游戏版本与账号(83,632)→WoW2（CN）(86,715)→进入游戏(156,775)→版本 1.60.1.71619(95,827)），与此前一致；适龄提示(403,326)只是战网页面标签非弹窗；前台 net.battle.app ✓。OCR 坐标=屏幕坐标（PNG 1280x685 但 y 到 851，已映射）。
- 07:27 wowcmd click:156,775 执行（broker 日志 exec 确认）但游戏无进程 → **结论：clicker CGEventPost 无 Accessibility TCC，事件被静默丢弃；/tmp/wowcmd 通道对事件注入无效**。
- 07:28 改派 ZCode CUA 点击『用鼠标左键单击屏幕坐标(156,775)处战网窗口左下的「进入游戏」按钮一次』→ 45s 后 **GAME_FOUND：pid 65795, CPU 290.8%, etime 7s, `World of Warcraft -launcherlogin -uid wowf...`** ✅ 游戏拉起成功，走战网登录链路。
- 07:29 游戏加载 53s：前台已是 com.blizzard.worldofwarcraft；3724 已 ESTABLISHED（51768→47.98.106.206）；Screenshots/ 不存在；WowConnection.log 0 字节。
- 07:30 **F13 视觉通道验证成功**：派 ZCode『向魔兽世界按一次 F13(键码105)』→ `Screenshots/WoWScrnShot_122626_073022.jpg` (717KB) 生成 ✅ 无需 TCC。OCR：**已在选人界面**——Gpt Skydive/等级1牧师/丹莫罗(1220,129)，**「进入魔兽世界」按钮(717,842)**，无适龄弹窗。注意：与简报的人肉坐标(639,747)不同，以实测 OCR 为准。
- 07:31 派 click(717,842)进世界 → ZCode 报坐标超出 CUA 绑定帧(1280×685)，自算红色按钮中心光樧(640,747)≈屏幕(720,840) 完成单击（07:37）。
- 07:38 进世界信号：**第二个 3724 ESTABLISHED 出现**（52440→47.96.90.222）+ CPU 飙 211%（加载中）。WowConnection.log 仍 0 字节（此日志不实时写，不能作唯一判据）。
- 07:40 F13 截图 `WoWScrnShot_122626_074037.jpg` → OCR：**Gpt Skydive 玩家框 100%/100%、区域名「寒脊山谷」、小地图坐标 29.9(72.0)、NPC 杂货供应商尤里、战斗记录面板** → ✅✅ **角色已进世界在线（lvl1 牧师，丹莫罗/寒脊山谷出生点）**。适龄提示弹窗全程未出现（战网页面上的「适龄提示」只是标签）。

## 结论与可复用知识
1. 深链 5 变体全灭：battlenet://WOW /WOW/CN /WOW/cn /wow /Game/Launch/WOW 全部只激活 Battle.net 不拉起游戏（open 退出码 0）。
2. **/tmp/wowcmd + clicker 通道判死**：clicker 裸二进制无 Accessibility TCC，CGEventPost 被静默丢弃（broker 日志照常打印 clicked，不可信）。别再用它发事件。
3. **有效注入通道 = ZCode CUA**：`python3 ~/cdp_type.py '<任务文本>'`（CDP 127.0.0.1:9222）。给屏幕坐标 ZCode 会自己换算/纠偏（它的光樧 1280×685 vs 屏幕，报错后会像素级自算按钮中心）；也可语义描述目标。单任务 30s~3min 出结果；任务在同 session 排队，别堆太多。
4. **F13(键码105)=WoW 自带截图键，无需 TCC**：派 ZCode 按 F13 → PNG 落 `/Applications/World of Warcraft/_forever_/Screenshots/WoWScrnShot_*.jpg` → `swift /tmp/ocrall.swift <图>` OCR（输出=屏幕坐标）→ 全程视觉闭环。
5. 进世界判定：游戏进程新增 ESTABLISHED TCP（第二个 3724）+ F13 截图 OCR 看到玩家框/区域名。WowConnection.log 不实时更新。
6. 关键坐标（本轮实测，屏幕坐标）：战网「进入游戏」按钮 ≈(156,745~775)；选人页「进入魔兽世界」红按钮 ≈(720,840)（光樧(640,747)）；简报旧值(639,747)已过时。
7. 产物：截图×2（073022 选人页 / 074037 进世界后），游戏 pid 65795 仍在线。
