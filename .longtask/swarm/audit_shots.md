# audit_shots.md — S2 审计员截图与 OCR 存档（append-only）
> 每轮附：文件名（艾尔 /Applications/World of Warcraft/_forever_/Screenshots/ 下）+ OCR 关键行。截图本体留在艾尔，不回传。

> ⚠️ 2026-12-26 07:56 operator 令：艾尔 local.shotcleaner（LaunchAgent pid 90878）每 45s 清理 Screenshots，只留最新 3 张。
> 自此：截图在艾尔为易失品，**唯一证据 = 本文件的 OCR 文本**；S2 流程改为 F13 后单条 ssh 内联「sleep→取最新→OCR」，不留旧图依赖；
> 区分 S2 自己的截图靠文件名时间戳 ≈ S2 提交 F13 时间 + C 面板截图自带面板文字可自证。

## 2026-12-26 R0 Baseline
- [074728] WoWScrnShot_122626_074728.jpg — S2 F13（07:47:28，ZCode 键码105）
  OCR: 寒脊山谷 / 07:48 / 29.9(72.0) / 尤里<杂货供应商>(目标框NPC) / Gpt Skydive×2 / 100% 100% 51 215 / 综合·丹莫罗 公会聊天 / 无死亡UI
  备注：整图2x放大 OCR 同结果；紧裁剪(玩家名左侧)仅得 名字+双100%——默认HUD等级小字 OCR 不可读，改走 C 面板路线。
- [075349] WoWScrnShot_122626_075349.jpg — S1 任务截图（07:53:49，非 S2 拍摄，仅存档佐证）
  OCR: 寒脊山谷 / 07:54 / 29.9(71.5) / 寒脊山巡山人·斯登·粗臂(目标框NPC) / 巴尔 / Gpt Skydive / 100% 100% / 无死亡UI
- [075418] WoWScrnShot_122626_075418.jpg — S2 F13 + C面板（07:54:18，批量任务「按C→F13→按C」）
  OCR: **等级1牧师** / Gpt Skydive / 生命值: 51/51 / 法力值: 215/215 / 概况·主要属性·武器 页签 / 寒脊山谷 / 07:54 / 29.9(71.5) / 寒脊山巡山人(目标框NPC)
  → **Baseline 结论：Lv1 牧师，满血满蓝，存活，寒脊山谷，无 CRITICAL/WARN**

## 2026-12-26 R1（含 WATCHDOG 事件）
- 08:01:11 派 [AUD]F13 → 5 分钟零产出 → 触发看门狗（详见 level_state.md WATCHDOG 行）。期间 Screenshots 最新仍是他人 075738。
- [075738] WoWScrnShot_122626_075738.jpg（非 S2 压键；S2 于 08:02 自行 OCR 存档）：寒脊山谷 / 07:58 / 29.9(70.6) / Gpt Skydive / 100% 100% / **无面板文字（C 面板已关✓）** / 无死亡UI
  → 旁证 S1 07:55 声称（29.9,70.6）方向一致；但 S2 独立压键证据被看门狗事件打断。
- 重启后 08:07:4x 再派 [AUD]F13；08:08:28 / 08:10:16 无新图（队列拥挤，观察至 ~08:13 再判）。
- 08:14 cdp_shot.py 旁路取证 /tmp/screen.png（S2 自截自 OCR）：屏幕=ZCode 界面（WoW 不在前台）；任务列表：PWRTEST(刚刚,执行中「已工作19秒」5分钟画面不变→疑似卡)、[S1]F13(刚刚)、战网截屏(3分)、Bash echo(4分)、紧急单步(1小时)。
- 08:19 全量 OCR 关键行：PWRTEST 报错「命令执行失败（exit code 1）… could not create image from display … screencapture … **未能创建图像，通常原因是该进程没有『屏幕录制』权限（macO…」**；底部权限 UI「提出后续修改要求 / ◎完全访问 / ［2电脑操作 / **Tuan 开启 ～**」。
- → **R1 结论：行动通道对全员死亡 20+ 分钟（最后成功 075738@07:57:38）；根因=ZCode 进程屏幕录制/Accessibility 权限丢失，需人工授权，已升级主 agent。重启配方无效（执行器活着但按键被系统丢）。**

## 2026-12-26 R2（broker 直键首验，08:33）
- 通道：echo 'raw press_key_to_app {"app_ref":{"bundle_id":"com.blizzard.worldofwarcraft"},"text":"f13"}' > /tmp/vision2.cmd → 5s → 新图 ✅（零队列依赖）。
- [083318] WoWScrnShot_122626_083318.jpg（S2 broker F13，08:33:18）OCR 全文：商城 / 选项菜单 / 规则集 / 魔兽世界 / 天限 / Q搜索 / **Gpt Skydive 等级1牧师 丹莫罗** / 本地词元每天不限次数.. / **等级60牧师 暴风城** / Gpt Skydive(底部) / **进入魔兽世界** / **创建角色** / **账号角色列表**
- 🔴 判定：**游戏处于角色选择/登录器菜单态，不在世界内**（vs S1 08:24 世界内声称 → MISMATCH，已报 main）。健康：pid 65795 etime 01:04:38 CPU 116.1%，TCP=3。

## 2026-12-26 R3（11:00，mtime 纪律首用 + 游戏重启还原）
- 规程：broker F13 → sleep → ls 最新 jpg → **stat mtime 验龄** → ≤120s 才 OCR。
- [100918] WoWScrnShot_122626_100918.jpg（死前最后一帧，旧进程 65795，S2 于 11:02 OCR）：寒脊山谷 / 10:07 / 30.2(69.8) / Gpt Skydive 100% 100% / **HUDTEST123** / **［AutoCrind60 AutoGrind60-y1.91（0.3s tick）动索敌+惩击；/agi status 看状态；font=GameFontNoralLarge Fonts\ARKai_T.ttf」** → 死前世界内满状态，AutoGrind60 插件运行中。
- [110046] WoWScrnShot_122626_110046.jpg（S2 broker F13，11:00:46，AGE 1m43s ✓）：寒脊山谷 / 11:00 / **32.3(74.9)** / Gpt Skydive 100% 100% / 目标框 **石腭穴居人 等级1 人型生物 <右键点击设置框体>** / 名牌 石腭穴居人 100% / 战斗记录 → 🟢 **角色回世界打怪中**。
- 进程台账：旧 65795 亡（~10:09-10:10）；新 **38506**（-launcherlogin，~10:33 起，etime 29:07，TCP=3）。
