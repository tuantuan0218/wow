# addon_log.md — 战斗自动驾驶插件线（S7 插件工程师，append-only）

> 任务（2026-12-26 main 派单）：战斗循环零注入化。
> ① 部署 PBRotate+PixelBridge 到艾尔 /Applications/World of Warcraft/_forever_/Interface/AddOns/ → /reload → F13 OCR 验证无红字+PBRNEXT 宏存在
> ② 新插件 AutoGrind60：OnUpdate 0.3s tick 自动目标+惩击+HUD 大字调试行+自动拾取；/agr on|off|status
> ③ 验收：连续 2 次 F13 间隔 10s，target 满血→掉血/死亡，期间零注入
> ④ 完成后 batches.md 更新「战斗=零注入，挂机观察」，S1 职责转「移动+任务+异常」
> 铁律：网络冻结（只读）；不 git commit；ssh 单条≤110s；ZCode 队列≤2 在飞带 [S7] 标记；不 pkill 游戏进程/蜂群进程。

## [S7-01] 现场恢复（WIN 侧只读）
- 读 game_addons/README.md：PBRotate(决策导出,不直施)/PixelBridge(色块锚点) 是现役插件，PBDirect 曾被 ADDON_ACTION_FORBIDDEN 拦（教训在案）。
- 读 PBRotate.lua 头注释+boot 段：登录只 ensureMacro+建 ticker 导出决策，无 CastSpell 直调；PixelBridgeHost 引用均有 nil 防护 → toc 虽无 Dependencies 字段，缺 PixelBridge 也不崩。符合「先只测加载不崩」路线。
- 艾尔实测：pid 65795 WoW 在跑；AddOns/ 目录存在且为空（Dec 26 03:17 建）；ZCode 9222 CDP 活；CUA helper pid 54627 活；~/cdp_type.py、/tmp/ocrall.swift 在位。
- 视觉通道：ZCode 任务「向魔兽世界按一次 F13(键码105)」→ _forever_/Screenshots/WoWScrnShot_*.jpg（45s 清理只留 3 张，OCR 完立即读）→ swift /tmp/ocrall.swift 出「x,y = 文本」（1440x900 坐标）。
