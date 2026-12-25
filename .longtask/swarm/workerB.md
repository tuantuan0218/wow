# Worker B — CUA 直控驱动器（绕开 GLM 代理）

> 任务：搞清 ZCode CUA helper 的 broker claim 协议，直接用 MCP 驱动 helper
> （screenshot/click/type），封装成 tools/cua_direct.py。
> 硬约束：绝不 pkill/open ZCode（工人 A 在用）；不碰 /tmp/cdp_type.py、/tmp/task.txt；不向 CDP 发任务。

## 进展账本（append-only）

### [初始化] 建账
- workerB.md 建立。目标文件 tools/cua_direct.py 尚未创建。