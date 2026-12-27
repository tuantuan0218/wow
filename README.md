# wow — 产线入口指路

> 2026-12-11 重写（原 README 色块协议时代已过期，移档 `archive/docs/`）。
> 2026-12-27 增补：方案档案区。

现役真相只看三处（唯一清单原则）：

| 文件 | 内容 |
|---|---|
| `.longtask/current.md` | 当前长程任务快照（单活节，历史在 `.longtask/archive/`） |
| `tools/README.md` | 现役组件唯一清单（组件活死/启动方式以此为准；历史口径「9 Python + 2 Lua」已过时，实数对账见 plan 组 repo-sync §2） |
| `.longtask/progress.md` | 增量进展流水（尾部最新） |

方案档案（设计时点快照，非现役状态；组件/任务状态以上表为准）：

| 目录 | 内容 | 快照 |
|---|---|---|
| `docs/plan/2026-12-27-纯视觉重构/` | PRD 只读审查 + 纯视觉架构 + bridge 重写规格 + keymux 统一互斥 + 验收规则 | 2026-12-27 · 基于 a38d373 |

新会话恢复顺序：`AGENTS.md` → `.longtask/current.md` → `progress.md` 尾部 → `tools/verify-longtask.ps1`。

历史文档/死探针：`archive/docs/`、`archive/tools_probes/`。
