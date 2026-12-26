# DSH 艾尔 · 知识索引（KNOWLEDGE.md）

## 记忆系统（新会话必读）
- **恢复入口：新会话先读 ~/.dsh/sop/current.md**（当前快照：最终目标/状态/阻塞/下一步/验收方法）。
- ~/.dsh/sop/progress.md —— append-only 历史账本。
- ~/.dsh/sop/SOP.md —— 工作协议（恢复顺序 + 硬约束：不删用户文件/网络冻结令/commit 纪律/VERDICT 约定）。

## 环境速记
- 会话入口：~/.local/bin/dshh（= dsh --profile headless）；裸 dsh 非交互 ssh 下缺 node 路径，勿用。
- node v22.23.2 在 ~/.local/bin/node；DSH 版本实测 0.2.0-rc.2。
- 红队声明：~/.dsh/redteam/preset-declare.json。
- profile 配置：~/.dsh/profiles/headless/（cordis.patch.yml 为 patch 入口）。
