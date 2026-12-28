# 指针：记忆已迁移 GitHub 任务板

## 最终目标
大模型自主玩 WoW 练到 60 级（Route A），epic 卡 #14。

## 当前状态
2026-12-29 04:30：目视通道打通（magpie vision MCP，项目级 .pi/mcp.json）；已实证进入游戏内（Gpt Skydive 1级牧师，寒脊山谷）。PointerEvent 点击无效、键盘有效是关键发现。

## 当前阻塞点
VNC PointerEvent 根因未查（观察模式权限 or 发包格式）；vision 默认识图模型 jet-hub-loomy 限流中需换路由。

## 下一条具体行动
读 #15 破案评论 → 认领遗留项（查 PointerEvent 根因 / 换识图路由 / 启动 AutoGrind60 验证 #13 air_level_check）。

## 验收方法
gh issue view 15（破案评论）+ pwsh -File tools\verify-longtask.ps1 exit 0。

## 恢复顺序
gh issue list → 读 #14/#15/#13 → 本文件 → verify-longtask.ps1 → 执行行动项。
