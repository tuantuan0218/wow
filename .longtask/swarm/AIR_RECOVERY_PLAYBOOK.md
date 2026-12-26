# 艾尔离线恢复剧本（2026-12-26 14:5x 起草，Air 离线 2h+ 期间预备）

## 触发条件
operator 物理处置艾尔（开盖/插电/按电源）后，S6b 的 5min ping 守候发现恢复。

## 回归序列（按序执行，每步验证后再下一步）
1. **基础健康**（S6b 职责）：`df -h`（磁盘 <5GB 报警）、`memory_pressure`（空闲 <20% 报警）、`sysctl vm.swapusage`
2. **launchd 常驻确认**：`launchctl list | grep -E 'clickbroker|shotcleaner|autounlock|lidwatch|addonguard'`
   —— 睡眠唤醒应全在；重启则开机自启全回（都是 RunAtLoad）。
3. **ZCode 复活**（若离线前被杀/未随开机）：
   `sudo -n launchctl asuser 501 /usr/bin/open -a /Applications/ZCode.app --args --remote-debugging-port=9222`
   等 12s → `curl -s http://127.0.0.1:9222/json` 确认 targets。
4. **eye_server 复活**：检查 /tmp/eye_server.log；若 twin 死，经 ZCode 任务重拉（B 的配方）或直接
   `echo 'ping' > /tmp/vision2.cmd` 测响应。
5. **游戏复活**（大概率死透了）：
   - `pgrep -f 'World of Warcraft.app/Contents/MacOS/World of Warcraft'`
   - 无进程 → ZCode 任务点战网「进入游戏」(155,773) 或 `open -a "/Applications/World of Warcraft/_forever_/World of Warcraft.app"`
   - 等 auto-login 直达世界（上次实证无适龄无选人，pid 38506 路径）
6. **插件状态**：AddOns/ 应有 AutoGrind60 v1.5 + PBRotate + PixelBridge（守护链 com.s7.addonguard 每 60s 补）；
   游戏内确认 AutoGrind60 勾选启用（10:48 禁用态若持久化，面板重新勾选）→ /reload → 聊天框应见
   「GRIND=true:created」或 /agr hud 兜底。
7. **施法闭环验证**：宏编辑器走 UI 建 GRIND 宏（新建 174,394 → 名字 → /cast 惩击 → 保存 226,264）
   或 drag GRIND 上动作条 → 按槽位键 → 目标框出现即通。
8. **S1 复岗**：通知 S1 恢复驾驶（坐标/任务链从 level_pilot_log.md 续），S2 恢复 5min 审计。

## 教训登记（离线 2h 暴露的缺口）
- 艾尔无看门狗：整机离线只能靠 S6b 的 ping 守候发现（12:49 掉线，14:40 才由交接暴露——守候间隔可再密）
- 若离线因合盖睡眠：lidwatch 只关显示不拦系统睡眠——待回归后查证是否需要 pmset 调整（需 operator 批）