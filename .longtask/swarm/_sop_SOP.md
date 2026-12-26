# DSH 艾尔 · 工作协议（SOP.md）

## 恢复顺序（新会话必做）
1. 读 `~/.dsh/sop/current.md` —— 当前快照（目标/状态/阻塞/下一步/验收）。
2. 需要历史细节时读 `~/.dsh/sop/progress.md`（append-only 账本）。
3. 干活；收尾前更新 current.md、向 progress.md 追加一行。

## 硬约束（违反即停）
1. **不删用户文件**：任何 rm/清场动作只针对自己产出的临时物；用户文件一律保留。
2. **网络冻结令（原文）**：「网络冻结令（只读网络，禁止任何网络改动，本机 WIN 与艾尔同）」
   —— 只读观察可以，改路由/改代理/改网络配置/重装网络组件一律禁止。
3. **commit 纪律**：wow 项目（WIN 侧 D:\tdsh\wow）改动随做随 commit；报告落 .longtask/swarm/ 后 add+commit。
4. **VERDICT 约定**：每份报告末行写 `VERDICT: PASS` 或 `VERDICT: FAIL`；PASS 必须有实锤输出佐证，不许口头 PASS。
5. 不启动重任务（编译/大批量传输/游戏外多进程压测）；ssh 单条命令 ≤110s。
6. 不写 C 盘（艾尔侧对应：不动系统目录，落在 ~/.dsh 与用户目录内）。

## 工具速记
- 会话入口：`~/.local/bin/dshh "<task>"`（= dsh --profile headless，一问一答）。
- 续会话：`dshh --session-id <id> "<task>"`（首次用 --json 抓 sessionId）。
- 裸 `dsh` 在非交互 ssh 下缺 node 路径，勿用；node 在 ~/.local/bin/node（v22.23.2）。
- 红队声明：~/.dsh/redteam/preset-declare.json；profile 配置：~/.dsh/profiles/headless/。
