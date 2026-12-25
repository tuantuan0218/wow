# Worker B — CUA 直控驱动器（绕开 GLM 代理）

> 任务：搞清 ZCode CUA helper 的 broker claim 协议，直接用 MCP 驱动 helper
> （screenshot/click/type），封装成 tools/cua_direct.py。
> 硬约束：绝不 pkill/open ZCode（工人 A 在用）；不碰 /tmp/cdp_type.py、/tmp/task.txt；不向 CDP 发任务。

## 进展账本（append-only）

### [初始化] 建账
- workerB.md 建立。目标文件 tools/cua_direct.py 尚未创建。

### [监工代跑·账本补记 2026-12-26 06:43]
- B 本人活跃（会话 01a2af50-6f07 mtime 06:42:02、225KB 在长），仅未回写本文件，工头代记。
- B 已实质挖穿外围：asar 架构=主进程 doStart 发随机 socketPath(broker-<hex>.sock) → helper 先 listen .pending 路径 → 健康探针 ey()(连 socket 取 pid/bundleId) → 代码签名验证 → publish() rename 正式路径；pluginAuthority=mintRandomSecret()=32B hex 经 env ZCODE_CUA_PLUGIN_AUTHORITY 注入 agent MCP server；wire format 含 method:"broker_info"（brokerExchange：timeoutMs 5s/poll 100ms/perTry 1s）。
- B 产物：tools/_wb_probe3.py（wire format hunt）已落盘待跑；helper 死因=多实例抢 broker 端口(performStart listen 堆栈)+90s 无人 claim 自杀(06:17 pid92633 / 06:36 pid8051 两例)。
- B 遇阻："cua broker rejected connection: peer verification failed"(06:30:02)——peer 校验未过，疑与 pluginAuthority/签名验证相关。