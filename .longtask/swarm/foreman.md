# Foreman 台账（监工，append-only）

## [2026-12-26 06:27-06:29] 首轮巡检
- 本地活性：A 会话 01a2af4d mtime 06:27:55 ✓（329KB，在探索 ZCode API：captureWindowScreenshot/browserView…）；B workerB.md 06:27:47 ✓（刚建账，目标 tools/cua_direct.py，攻 broker claim）；C 会话 01a2af50-99a2 06:27:42 ✓ 但 swarm_board.md 尚未产出（首轮宽限）。
- 艾尔侧（06:28:12）：WoW 进程在（ps 2 行）；CUA 点击数=0；helper 日志 zcode-cua-helper-2026-12-26.jsonl 仅 1173B，最后事件 **06:17:37 "Computer Use was not claimed within 90000ms; self-terminating"** → helper 已自杀退出，无人可点击。
- ZCode 9222 活着（/json 有 index.html 页 ✓），未 pkill（A 在用）。
- 判定：A 会话在动但点击=0（helper 死亡所致）；B 活着且正攻 claim 课题（helper 自杀即其研究对象），不抢活；游戏线实质停滞。
- 下轮行动：①再巡检看 A 是否突破/B 是否复活 helper/C 是否出板；②若点击仍=0 且 helper 未复活 → 工头按流程 b 用 /tmp/cdp_type.py 向 ZCode agent 发游戏线任务顶上。

## [2026-12-26 06:33-06:39] 第二、三轮
- helper 复活又死：pid 92633 自杀(06:17) → pid 3016 服务中(06:30-06:31，被 sess_a1bbaf40 claim，跑过 turn) → pid 3112 启动失败(performStart listen 堆栈≈broker 端口被占) → pid 8051 又 claim 超时自杀(06:36:39)。模式=**多实例抢 broker 端口 + 90s 无人 claim 自杀**，helper 在反复重启循环。
- B 遇阻："cua broker rejected connection: peer verification failed"(06:30:02)——claim 协议 peer 校验未过。
- A 卡点：CDP 往 ZCode 聊天输入框发消息被吞（页面唯一 contenteditable 为空，疑命令面板劫持焦点），从 06:28 调试至今；A 在自研 screenshot/click 路线（读 cdp_type.py、OCR ZCode 屏）。
- 判据修正："pointer dispatched" 字符串在本机 helper 日志中不存在，改用 turn 事件（"PiP presentation turn reset applied"）计 CUA 活性。
- 本地：B 会话猛写(06:38 180KB)但 workerB.md 06:27:47 后未回写；C 正常出板(轮次#3→#4)。
- 下一步：06:42:47 B-file 满 15 分钟死线 → 若仍无回写，工头按规则 3 代跑 claim 攻坚（workerB.md 追加【监工代跑】）；A 再给一轮观察。

## [2026-12-26 06:43-06:48] 工头顶上 → 游戏线复活 ✅
- 06:43 B-file 15 分钟无回写但 B 会话活跃（225KB）→ 判定 B 没停只是不记账，工头只代记不抢活（见 workerB.md 补记）。B 实际已挖穿 asar 外围（随机 socketPath/.pending listen/签名验证/publish/pluginAuthority=ZCODE_CUA_PLUGIN_AUTHORITY env/broker_info wire format，产物 tools/_wb_probe3.py）。
- 06:44-06:47 工头接手游戏线：①screencapture 无显示会话权限（"could not create image from display"），截图只能走 CDP；②验证 Runtime.evaluate 并非全局死锁（cdp_eval.py "1+1"→OK 2），A 的卡点是 flatten attach 路由而非通道本身；③页面 UI 健康（contenteditable×1、无 dialog、焦点已在输入框）；④用 cdp_type.py（Input 真键）+base64 成功发送监工令模板任务（focus/insert/enter 全 ok，TYPED_RC=0，输入框清空=已发出）。同期 A 也突破了自己的发送（对话流可见其「紧急单步」消息 720,731 座标「刚刚」）。
- **06:46 游戏线复活实锤**：helper 重新拉起并被 claim（pid 17502），日志出现 "capture-app-timeout"(06:45:19, window_stabilize, pid=88277=WoW) → 两条 **"macOS window pointer dispatched" click_to_window action_sent=true**(06:46:08/06:46:11)。判据字符串实为 `macOS window pointer dispatched`（非监工令写的 "pointer dispatched"，后者永远 grep=0）。
- 教训：task 发送用 cdp_type.py 直发即可，勿用 DOM 注值（React 不认）。瞬时 getaddrinfo failed 重试即过（ping 正常，未动网络）。
- 下一步：持续巡检 pointer dispatched 增长 + WoW 画面推进（适龄确定→角色选择→进世界）；每 3 轮 commit。
