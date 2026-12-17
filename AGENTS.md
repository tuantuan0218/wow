# AGENTS.md — D:\tdsh\wow 项目级工作协议（v2，2026-12-07）

> 全局协议见 `$DSH_HOME/AGENTS.md`；本文件是 wow 项目落地的恢复入口与硬约束。
> 可执行验收：`pwsh -File tools\verify-longtask.ps1`（exit 0=绿）。

## 恢复顺序（任何新会话照做，勿依赖聊天记忆）
1. `.longtask\current.md`（快照，唯一活节：目标/状态/阻塞/下一步/验收）
2. `Get-Content .longtask\progress.md -Tail 120`（append-only 账本）
3. 当轮专项文档（current.md 顶部会点名，当前为 `.longtask\cd_truth_fix_20261207.md`）
4. `pwsh -File tools\verify-longtask.ps1`（期望 exit 0）
5. 执行 current.md「下一条具体行动」
- 历史全文在 `.longtask\archive\`，**旧节指令一概作废勿照走**。
- 第二大脑交接：`I:\Obsidian\vaults\第二大脑\02-Projects\wow-*.md`（独立 git 仓库，改后单独 commit）。

## 硬约束
- 不写 C 盘；不做 Windows 计划任务/启动项/服务/WMI；不引入重型服务器/数据库。
- 修改前先读文件；删除/覆盖前备份到 `.longtask\backups\`（带时间戳）。
- 改插件两步走：repo(game_addons) → 部署 `Interface\AddOns\`（备份 `tools/_bak/`）→ 升 PBVER → 验证。
- 重启产线进程前先备份日志；deploy_prod.py 有自杀 bug（PowerShell 自匹配 exit 127），
  修好前用 taskkill//PID + Start-Process。
- 键盘注入前判前台==Wow；Git Bash 调 send_cmd 需 `MSYS_NO_PATHCONV=1`。
- 不用 Windows 后台脚本常驻；先搜 GitHub 复用轻量方案，不过度设计。
- 每步 git commit（含失败记录）；大任务拆可独立验证的小步；subagent 结果必须回写任务记录。

## 验收
- `pwsh -File tools\verify-longtask.ps1` exit 0（9 项：快照≤120行/要素齐全/陈旧指令消毒/
  progress 存在/AGENTS 存在/v1 已归档/vault 交接存在/git 净/无 stop 旗标残留）。
- 代码改动：`pytest tests` 全绿 + preflight；游戏侧改动：PBVER 变化实证。
- 长程步骤完成 = 验收命令通过 + 产物存在 + 文档更新 + git commit，缺一不算。

## 写作纪律
- `current.md` ≤120 行硬上限（verify 强制）；只留当前态，历史进 `archive\`。
- `progress.md` append-only：命令、退出码、失败路线、可复用产物。
- 交接文字会失真：恢复现场一律以 verify 实测 + 文件存在性为准。
