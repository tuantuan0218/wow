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
