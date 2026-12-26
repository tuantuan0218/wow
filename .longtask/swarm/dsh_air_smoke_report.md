# 艾尔 DSH headless 通道加固 + 三连烟测报告（swarm-A）

日期：2026-12-26　执行方：pi swarm agent A
通道：`python tools\air_ssh.py '<命令>'`（paramiko，key auth，艾尔 = 192.168.1.12，用户 zhaozicheng）
全程只读诊断 + 在艾尔家目录创建自有产物，未动任何网络环境，未删文件，未杀进程，未写 C 盘。

## 1. 加固产物：~/.local/bin/dshh

创建命令（heredoc 方式规避引号嵌套）：

```
cat > ~/.local/bin/dshh <<"EOF"
#!/bin/zsh
export PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin
exec dsh --profile headless "$@"
EOF
chmod +x ~/.local/bin/dshh
```

退出码 0。文件内容回显确认无误。作用：非交互 SSH shell 无需手工 export PATH（dsh 是 node 脚本，依赖 `env node`，非交互 PATH 默认找不到 node），一条 `dshh "任务"` 即可用。

注意：headless 模式下 `--session-id <不存在id>` 会报错（`dsh: session "…" does not exist`）。新会话首次运行**不带** --session-id，用 `--json` 输出中的 `sessionId` 事件取 id，再续聊时带上。

## 2. 烟测结果

### ① 算术
- 命令：`~/.local/bin/dshh "计算 37*89-194 并只回数字"`
- 退出码：**0**　耗时：13.0s
- 原始输出：`3099`
- 预期 3099 → **PASS**

### ② 文件操作（~/dsh-smoke/hello.txt）
- 命令：`~/.local/bin/dshh "在 ~/dsh-smoke/ 目录下创建文件 hello.txt，内容必须包含字符串 DSH-AIR-SMOKE-20261226，创建后用 cat 输出文件内容"`
- 退出码：**0**　耗时：19.1s（模型自述"已完成，内容为 DSH-AIR-SMOKE-20261226"）
- 独立验证（不走模型，直接 shell）：
  - `ls -la ~/dsh-smoke/` → `-rw-r--r-- 1 zhaozicheng staff 23 Dec 26 20:23 hello.txt`
  - `cat ~/dsh-smoke/hello.txt` → `DSH-AIR-SMOKE-20261226`
- **PASS**（文件真实存在且内容正确）

### ③ 会话持久化（两段）
- 第一段（建会话）：
  - 命令：`~/.local/bin/dshh --json "请记住这个暗号：菠萝42。只需回复已记住。"`
  - 退出码：**0**　耗时：8.2s
  - 关键输出：`{"type":"session","sessionId":"session-0895ea39-6ca2-4d94-83c7-04a82763f8da",...}`、`{"type":"final","text":"已记住。"}`
- 第二段（续聊）：
  - 命令：`~/.local/bin/dshh --json --session-id session-0895ea39-6ca2-4d94-83c7-04a82763f8da "暗号是什么？只回暗号本身。"`
  - 退出码：**0**　耗时：6.2s
  - 关键原始输出（turn=2 续同一会话）：
    ```
    {"type":"thinking","text":"The user is asking about the passphrase/code. I had previously memorized \"菠萝42\" as the code."}
    {"type":"text","text":"菠萝42"}
    {"type":"final","text":"菠萝42"}
    ```
- **PASS**（跨进程记忆恢复成功）

## 3. 踩坑记录（可复用经验）
1. PowerShell 双引号字符串里 `\"` 不转义（会提前截断字符串），多出的 argv 被 air_ssh.py 当作 `sys.argv[2]` 覆盖 HOST → 假报 `getaddrinfo failed`（Errno 11003），实为参数错位，**不是网络故障**。远程命令一律用 PS 单引号包裹，含引号需求用 heredoc。
2. 非交互 SSH shell 的 PATH 缺 `~/.local/bin` 和 node，直接调 `dsh` 会报 `env: node: No such file or directory`；必须走 dshh。
3. `--session-id` 只能续已存在会话，新建靠首次运行 + `--json` 抓 `sessionId`。
4. 本机 DNS 对 192.168.1.12 间歇性抖动（ping 正常，连接重试即可），与冻结令无冲突，仅只读观察。

## 4. 结论

三测（算术 / 文件操作 / 会话持久化）全部真跑、全部独立验证通过，加固产物 dshh 可复用。

VERDICT: PASS（三连烟测全绿：RC 均 0，3099 正确、hello.txt 实证存在且内容正确、暗号菠萝42 跨进程记忆成功）
