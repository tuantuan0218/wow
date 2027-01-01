# 指针：0.2 闭环；艾尔线暂停（operator 令换方向）

## 最终目标
大模型自主玩 WoW 练到 60 级（Route A），epic 卡 #14。

## 当前状态（2027-01-02 00:5x）
- **0.2 线**：闭环无待办（host 22252 / 19387，工具链+UI 全好，verify PASS 9/9，git 净 @663c743）。
- **艾尔线（暂停）**：operator 令「停一下，换方向」。停手时状态：
  - 艾尔 IP 漂到 **192.168.1.4**（.5 已不响应；工具已支持 `AIR_HOST` 环境变量覆盖，commit 663c743）。
  - WoW 进程在跑（pid 78036），**已到角色选择界面**（不再卡登录页）：选中 **Gpt Skydive 等级1 牧师（幽灵）**，有「进入魔兽世界」按钮；另有满级 60 牧师号（非验收目标）。
  - SavedVariables AutoGrind60.lua 仍 24B 空壳；General.log 停 1/1 23:38；插件循环未启动。
  - **卡点已从「等 owner 登录」变为「幽灵态需复活→进世界→/agr on」**（跑尸/灵魂医者链路，#13 有 iter163 复活先例）。
  - 停手时未向游戏发过任何输入（只做过只读 SSH 巡检 + VNC 抓图 air_login_check.png）。
- **print 疑虑已闭环**：关掉的周期 print 属 chatlog 通道（本 build 无 chatLogging、通道早已死）；产线心跳走 General.log `error("AGSTATE")` 独立路径，未受影响；pytest 7/7。

## 当前阻塞点
- 无技术阻塞；等 operator 给新方向（艾尔线冻结，勿自行恢复）。

## 下一条具体行动
- 等 operator 指令。若回艾尔线：从「角色选择界面点进入 → 幽灵复活 → /agr on → air_level_check 出分」续跑（#13 清单）。

## 验收方法
`pwsh -File tools\verify-longtask.ps1` exit 0；艾尔侧以 SSH 只读巡检 + VNC 抓图为准。

## 恢复顺序
gh issue list → 本文件 → progress.md 尾部 → verify-longtask.ps1。