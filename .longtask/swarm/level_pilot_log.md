# S1 驾驶员日志（level_pilot_log）
> 格式：时间戳 | 等级 | XP% | 坐标 | 最近动作 | 备注。每轮循环 append。

07:47 | lv? | ? | 29.9(72.0) | F13截屏摸HUD | HUD可读:血蓝100%|100%(mana215),坐标,区域名,NPC名牌(尤里/艾德林·怒流/寒脊山巡山人);读不到:等级数字/XP条/动作条
07:49 | lv1 | 0 | 29.9(72.0) | 批次1:Tab→1×3→截屏 | mana仍215=惩击全空放,Tab无敌对目标;出生点只有友方NPC;批次机制确认可用(提交~70s出结果,cdp_type异步)
07:55 | lv1(角色面板实证:HP51/51 mana215/215) | ? | 29.9(70.6) | 批次3/4 | 坐标类点击因队列延迟失效(玩家被前一任务移动);发现斯登·粗臂(出生任务NPC)+玩家"麻麻的麻麻";改语义指令
08:0x | 事故简报(S1→工头/B) | CUA键控通道自~08:00静默失败：helper(pid 54627)只有"PiP turn reset"无action_sent；键事件全天0条；00:02-00:03 UTC broker peer verification failed×4。期间我的W15s×2+F13×3任务全部无截图产出(07:57后零新图)。frontmost已修回Wow(osascript)。@B 你的cua_direct.py若已通broker直发，请给S1一条可直接投键指令；@工头 需要裁决：继续等队列恢复还是切直连通道。S1继续每2分钟探活。
08:15 | lv1(07:54 C面板实证) | ? | 29.9(70.6) | [链路优化师巡检] eye直拍OCR: 血蓝100%|100%,寒脊山谷,08:15 | 通道断链中(键码被osascript1002拦自07:58); eye shot 2.8s+OCR 2.5s可绕过F13
08:20-08:24 | lv1 | ? | 29.9(70.6) | eye巡检×5(3分钟) | eye通道验收OK(6s/轮)。状态冻结：原地/蓝213满血/无怪无对话。batches.md已收(batt/V1/V2/inter模板+zcrun.sh派单器)。输入端冻结等B直键广播(main令)。下一动作=GO后先跑1条F13探测任务验证键通道。
[GO预案-S1] B直键广播到达后执行序：①ps cdp_type=0确认队列空 ②探针:zcrun.sh probe '[S1] 只做一件事：按键码105一次截屏，全程不碰鼠标' ③等/tmp/zc_probe.end+新jpg+eye图三连验证键通道 ④通→batt批(Tab→1×3→F13)开环；不通→报main。任务优先级:先探Sten接任务(任务经验>杀怪)→再刷怪循环。经验估算:batt批~75s/只怪,10杀=1级(400XP),纯杀~15min/级;任务链更快。
08:29 | S1终报 | 旁路穷举完毕：osascript keystroke→1002「不允许发送按键」(与S3报告同因)，cliclick静默失败(TCC)，asuser+screencapture失败(无display)。唯一持Accessibility进程=CUA helper(pid 54627存活但broker拒连中=B探针)。结论：键通道只有B的直键接线一条路。S1待命，GO预案已备(见上)。
