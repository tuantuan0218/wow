# wow — 产线入口指路

> 2026-12-11 重写（原 README 色块协议时代已过期，移档 `archive/docs/`）。

现役真相只看三处（唯一清单原则）：

| 文件 | 内容 |
|---|---|
| `.longtask/current.md` | 当前长程任务快照（单活节，历史在 `.longtask/archive/`） |
| `tools/README.md` | 现役组件唯一清单（9 Python + 2 Lua 插件） |
| `.longtask/progress.md` | 增量进展流水（尾部最新） |

新会话恢复顺序：`AGENTS.md` → `.longtask/current.md` → `progress.md` 尾部 → `tools/verify-longtask.ps1`。

历史文档/死探针：`archive/docs/`、`archive/tools_probes/`。
