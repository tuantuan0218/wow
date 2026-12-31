# 指针：记忆已迁移 GitHub 任务板

## 最终目标
大模型自主玩 WoW 练到 60 级（Route A），epic 卡 #14。本轮子任务：Windows DSH 0.2 抢救（0.2 磁盘本体残缺，换入恢复副本）。

## 当前状态（2027-01-01 02:0x 实测）
- 0.2 现役 host PID 30880 仍活着（内存旧实例），但**无任何监听端口**（19387/56588/53500 全无）→ 服务已不可用。
- E:\dsh-desktop 仅 312MB（残缺，app.asar/runtime 已被误删，勿启动）。
- 恢复副本 E:\dsh-desktop-020-restored 已校验（1024MB / 10824 文件，app.asar 121MB 头正常，version 0.2.0-rc.2）。
- 有一后台解包命令（pid 28244，父 28876，由上一会话 02:00:43 启动）正在解 asar 到 E:\dsh-desktop-020-restored\_extract_probe（进行中，已 1064 文件 / 10MB）。
- 注意：上一会话 02:00 左右可能仍在活动（本会话与之并发，勿杀其进程/勿动 E:\dsh-desktop）。
- 艾尔（192.168.1.5 SSH 通）：WoW 无进程；Logs/WoWChatLog.txt 不存在；General.log 末行 12/30 19:23 disconnect reason=13；SavedVariables AutoGrind60.lua 24B。艾尔需重新登录进世界（卡在登录，见 #13/#14）。

## 当前阻塞点
1. 0.2 换入需 operator 给窗口（关 0.2 → 备份残缺目录 → restored 换入 → 启动 → 复打 app 侧 sym-share 补丁）。
2. 艾尔 WoW 未运行，登录需 owner（UURemote 或物理键盘），见 #14。

## 下一条具体行动
1. 等上一会话的解包进程 28244/28876 自然结束（02:04:10 已 3378 文件/50.4MB，正常中间态）；判定看退出码 + extracted/unpacked-copied/skipped 计数，之前先把 `_extract_probe` 探针目录移出 restored。确认上一会话已停手后再进入换入。
2. 向 operator 要窗口换入 0.2（先备份 E:\dsh-desktop 现状到 .longtask\backups\，不得直接删）。
3. 换入启动后复打 app 侧 sym-share 补丁 → 用 .longtask/verify-02.mjs（改端口）+ scan_cookie.py 复核会话可用。
4. 回 WoW 主线 #14（艾尔仍停在未登录）。

## 验收方法
E:\dsh-desktop 换入后 host 起来 + 端口监听 + session 可用；pwsh -File tools\verify-longtask.ps1 exit 0；progress.md 记账。

## 恢复顺序
gh issue list → 本文件 → progress.md 尾部 → verify-longtask.ps1。

