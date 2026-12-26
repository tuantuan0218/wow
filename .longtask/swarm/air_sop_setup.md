# 蜂群-G4 · 艾尔 DSH SOP 记忆系统搭建报告

- 日期：2026-12-27
- 执行：G4 蜂群线（WIN 侧派单）
- 现场工具：`python tools\air_ssh.py '<命令>'`，ssh zhaozicheng@192.168.1.12，工作目录 D:\tdsh\wow

## 1. 交付物（艾尔侧 ~/.dsh/sop/）
| 文件 | 行数 | 内容 |
|---|---|---|
| current.md | 35 | 快照 v1：最终目标 / 当前状态 / 阻塞 / 下一步 / 验收方法 |
| progress.md | 18 | append-only 账本（12-26 历史迁入 + 12-27 G4 记录） |
| SOP.md | 21 | 工作协议：恢复顺序 + 硬约束（不删用户文件 / 网络冻结令原文 / commit 纪律 / VERDICT 约定） |

镜像自 wow 项目 `.longtask` 模式（current.md 快照 + progress.md 账本）。
上传方式：本地起草 → base64 → ssh 流式落盘 → 远端 head/tail 校验完整性 ✅。

## 2. KNOWLEDGE.md 登记
- 创建前两次 cat 确认不存在（G7 线未建，无合并冲突；写入采用 cat 在前 + `>>` 追加语义，即使竞态也不覆盖）。
- 登记内容：恢复入口（新会话先读 ~/.dsh/sop/current.md）、sop/ 三文件、环境速记（dshh 入口 / node 路径 / 版本）。

## 3. 现场勘实（与任务书的差异）
- **DSH 版本勘误**：任务书记 0.3.0-rc.5，实测全局包与 headless profile CUA 包均为 **0.2.0-rc.2**
  （与 wow/.longtask/current.md v29 记载一致）。快照按实测值记录并注明差异。
- 裸 `dsh` 在非交互 ssh 下 `env: node: No such file or directory`；node v22.23.2 在 ~/.local/bin/node，
  dshh 脚本自带 PATH，一切会话走 dshh。
- 冻结令原文（取自 .longtask/swarm_A.md）：「网络冻结令（只读网络，禁止任何网络改动，本机 WIN 与艾尔同）」
  —— 已原文写入 SOP.md 硬约束第 2 条。全程只读网络，无任何改动。

## 4. 验收实锤（任务 3）
命令：`dshh "读 ~/.dsh/sop/current.md，用一句话复述当前最终目标和下一步"`

问：`读 ~/.dsh/sop/current.md，用一句话复述当前最终目标和下一步`

dshh 新会话回答原文（exit code 0，stderr reasoning 流实录）：
```
最终目标是让 DSH 借助 computer-use 的手和眼，在艾尔上把 WoW 里的人物升到 60 级，
完成自动化闭环；同时由本记忆系统保证任何新会话都能在 5 分钟内恢复上下文。
下一步是先运行 `dshh "用 computer use 截一张屏，报告分辨率"`，
复测 CUA 截图链路是否已经打通，并取得实证。
```

判定：回答含关键事实 **computer use** ✅、60 级目标 ✅、下一步 CUA 复测 ✅，
且准确引用了 current.md 中写给它的验收命令 → 恢复链路真通。**验收 PASS。**

## 5. 边界遵守
- ⛔ 网络冻结令：只读网络 ✅（未改任何网络配置）
- ⛔ 不启动重任务 ✅（唯一长命令为 dshh 单问）
- ⛔ 不删任何文件 ✅（只新建 sop/ 三文件 + KNOWLEDGE.md）
- ⛔ 不写 C 盘 ✅（WIN 侧落 D:，艾尔侧落 ~）

VERDICT: PASS
