# WoW CD真值根因修复 — 2026-12-07 07:5x

## 一句话
用户"还是卡"（上 session :1489 收尾未处理）根因定案并修复：**瘟疫/拥抱的 CD 账挂在按目标记账的 dotState 上，目标死亡/切换瞬间账被清 → PBRDotSecs 假就绪 → rotator 翻到冷却中的技能页 → 按 R 无反应**。

## 根因链（07:31 战斗日志实锤）
```
07:31:52 瘟疫=10 拥抱=15（真）
07:31:52 瘟疫=0  拥抱=0 （假！目标死亡→dotState 换空账）
07:31:53 瘟疫=9  拥抱=14（换目标事件又恢复真账）
07:31:53 → 000000 永久（新目标空账）
→ rotator 每两拍看到"瘟疫可放"→ 翻瘟疫页 → 瘟疫实际 CD 9s → R 空按 = 卡
```
另：星辰碎片假 000 = pb_cast_left_str **name 键优先**，战斗中 GetSpellInfo 名字解析机密化只有 sid 键在更新，name 键陈旧 >30s → 恒 "000"（PBSTARID ×0 佐证 starSid 未解析）。

## 修复（commit 6dabfcf）
| # | 文件 | 修法 |
|---|---|---|
| 1 | PBRotate.lua | 瘟疫/拥抱 CD 改玩家全局 `sp.cdUntil`（SUCCEEDED 上账，目标无关）；oocVerify 不再清 cdUntil |
| 2 | PixelBridge.lua | PBCT v2 = `slot=N;st=..;dur=..;rem=..` 同串原子导出（防跨 tick 错位记错人）；pb_cast_left_str 取 name/sid **两键最新**时间戳 |
| 3 | cd_channel.py | 真值锚账本：当前页帧真值记到对应技能，活锚（推算仍>0.4s）优先于账本 left；PBCT 原串进 raw 自证 |
| 4 | auto_rotator.py | 删除 4s TTL frame_veto（真值锚接管，防双通道振荡） |

## 关键定案：GetCooldownTimes 口径（硬证据 tools/_pbct_watch.log）
返回 **(startTime_ms, duration_ms)**——首返≈45.1e6=uptime 毫秒域，次返=时长（1500=GCD/24000=瘟疫/30000=星辰/5500=震爆），**不是剩余**。剩余必须 Lua 侧算 `st+du-GetTime()*1000`。旧注释 "duration, remainingTime" 字段标反，已在 :93/:1980 纠错。

## 验证状态
- ✅ Python：py_compile + parse_pbct/锚合并单元测试过；preflight --fast 全绿（6项）
- ✅ Lua：luaparser 语法 PASS（两文件）；已部署到 `D:\World of Warcraft\_forever_\Interface\AddOns\`（备份 tools/_bak/）
- ✅ 产线：cd_channel pid=21788、auto_rotator pid=29036（deploy_prod.py 会 PowerShell 自杀——命令行含关键词被自匹配，勿再用；按 PID taskkill + Start-Process）
- ⏳ **实弹待验**：游戏内插件仍是 castts-27/v11-gcd（旧代码），需用户 **/reload** 才生效
  - 当时用户在欧易看盘，没再抢焦点发键（send_cmd 曾发过 3 串键：`D:/Git/reload` 乱串、`//reload`、`/reload`——**提醒用户检查欧易窗口有无残留字符**；之后键盘注入前必须判前台==Wow）

## /reload 后验收标准（下一场战斗）
1. cd_channel 日志 `raw.PBCT` 出现 `slot=N;st≈4.6e7;dur=NNNN;rem=NNNN` 且 rem 递减 → 真值锚活了
2. 瘟疫/拥抱在目标死亡/切换时**不再假就绪**（cd_mem spells 瘟疫/拥抱 left 平滑倒数）
3. rotator 不再翻到冷却中的技能页、无 R 空按、无 A↔B 振荡
4. 顺带观察：星辰碎片 cast 后 PBSTARCD 是否正常 030→029 递减

## 坑（勿重踩）
- send_cmd.py 从 Git Bash 调用：`/reload` 被 MSYS 转成 `D:/Git/reload`——必须 `MSYS_NO_PATHCONV=1`
- deploy_prod.py 自杀坑（见上）
- dotState 是 local（不可全局读）；dotStateBy 键 = "n:名"/"s:序号"，目标名机密时退化空账（v14 后只影响在位语义，不再影响 CD）
