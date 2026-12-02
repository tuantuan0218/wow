# 当前长程任务：开启 WoW 并恢复补 Buff 产线

## 最终目标
游戏启动并进入世界；`aura_reader_v12.py`、`buff_keeper.py`、`buffprobe_live.py`、`auto_recover.py` 各恰一个实例；`buffprobe_state.json` fresh/healthy；keeper 无错误循环且补 Buff 链路可用。

## 当前状态
✅ 2026-12-02 19:19 验收完成。WoW PID 35688 已进入世界；四组件各一个；BuffProbe v10/BPState fresh+healthy；本次启动后四个监控 Buff 均实际补挂确认。

## 已确认完成
- auto_recover PID 31396 完成 relaunch → 盲驱进世界 → arm/strlen 复验（errcode=0、stage=0x21）。
- reader PID 21112、keeper PID 25188、probe PID 16068、auto_recover PID 31396，各恰一实例。
- 19:06:26 心火、19:06:32 韧、19:06:35 暗影防护、19:06:40 神圣之灵均写出口径明确的“确认补上”。
- 19:19:05 probe：src=BPState、fresh=true、healthy=true、age=0.50s、dead=false。
- selftest 104 项通过；修正过期 shellcode 断言后 `_verify_v46.py` 与 preflight 7 项全绿。
- 19:16 两个 Buff 到期后 keeper 进入正常补挂流程；游戏后台时按既定“不抢前台”规则暂停，无持续错误循环。

## 当前阻塞点
无。游戏在后台时 keeper 会按设计暂停，回到前台自动恢复。

## 下一条具体行动
无需操作；继续保持四个进程，不手工重复启动 keeper。

## 验收方法
- CIM 命令行过滤四组件，各恰一 PID；WoW 恰一 PID。
- `tools/buffprobe_state.json` 时间新鲜且 healthy=true、src=BPState。
- `tools/buff_keeper.log` 有真实补挂 T0/T1/T2 确认，且无持续失败/补键风暴。
- `I:\Python314\python.exe -X utf8 tools\preflight.py` → ALL GREEN。
