# 当前长程任务：目标 DoT 真值通道收尾

## 最终目标
在"有目标且至少一个 DoT/debuff 在场"的样本上，验证 BuffProbe v10 的 `HARMFUL|PLAYER → HARMFUL` 阶梯与 `tgtdots` 三族真值；`dot_check.py` 对拍一致后提交，并继续接通自动补 DoT 产线。

## 当前状态（2026-12-02 23:47 更新）
- WoW PID 26088，23:44 一场实弹（combat=1，痛4s/瘟7s/拥11s 回执账递减中）。
- **战斗中目标 aura 读取已定案为服务端封锁**（三路旁证，见 progress.md）：
  23:39/23:44 两帧 tfilter=1 + tseen=[ERR:GetAuraDataByIndex...]+tgtdots 全 0，
  与 pain_now.py 头注 2026-12-01 实测、commit fc5a837 止损记录同源。
  **不要试图改 Lua 阶梯或拿错误全文来"解开"这堵墙。**
- 战斗中"判断"的正解（本轮定案）：
  1. 回执账 PBRDotSecs（decide 的输入，战斗中权威）——dot_check 已支持；
  2. 游戏真值采样走"**脱战 + 目标 DoT 未掉**"窗口（oocVerify 同口径）；
  3. 战斗中内存真值 = 定位目标对象 AuraContainer（另一工程，dot_mem 纯扫已证不可行）。
- 采集管道已加固：`tools/bp_tape.py` 常驻（pid 26448）逐拍写 `tools/bp_tape.jsonl`；
  dot_check 重定向必须 `python -u`（本次 240s 输出曾被吞）。

## 已确认完成
- dot_check.py `report()` NameError 修复（bp→r['bp']），py_compile=0，单拍跑通。
- bp_tape.py 上线并验证写入（2 拍，dedupe by wall_ts+gt 正常）。
- BuffProbe.lua 阶梯改动（filter 阶梯 + 诊断输出）在游戏中生效（tfilter 通道活）。
- dot_mem.py 内存路线**不可行已归档**（fc5a837）：目标 debuff 不在玩家 aura 池，
  dur 匹配全为 left>dur 假记录；全堆扫 77s >> 痛 23s；缓存从未成功。

## 当前阻塞点
角色 23:45 曾死亡（已复活），缺下一场"战斗+痛"的决定性样本采集。

## 下一条具体行动
用户打木桩/野怪丢痛：
1. 战斗中：tape 已在录；agent 跑 `python -u tools/dot_check.py -w 60` 看回执账递减；
2. 停手等脱战、**不要换目标**（痛还在身上）→ tape 里应出现 tfilter=1 且
   tseen 含"暗言术：痛"、tgtdots[589]=true 的帧 = 决定性样本；
3. 若 OOC+DoT 在身仍 ERR → 才需要 /bprobe + 截图取证（暂无必要）。

## 验收方法
- bp_tape.jsonl 中存在：combat=1 且 dotsecs 递减的帧（回执账），
  以及同目标 OOC 后 tseen 含痛名、tgtdots[589]=true 的帧（真值）。
- dot_check 渲染一致，无 NameError。
- selftest/preflight 通过；提交仅含 BuffProbe.lua、dot_check.py、bp_tape.py、任务记录。
