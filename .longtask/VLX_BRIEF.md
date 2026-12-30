# VLX 决策卡（loop 自动维护，owner/决策层只看这里）

## 现状（2026-12-30 10:2x）
- 客户端: 艾尔 PID 1427，06:42 重启，卡在**适龄提示页**（agegate）至今
- AGSTATE 心跳: 停滞（General.log 空）→ 监督层持续报 VLX_STALL
- 阻塞 A（外部，待 owner）: sshd-keygen-wrapper 辅助访问被拒（-1719）→ frontmost 切换失效
- 阻塞 B（技术）: 游戏过滤合成键鼠，适龄页「确定」点不掉（VNC click 逻辑坐标 + space/enter/esc 均无效）

## 决策项（等拍板，任一即可解锁）
1. owner 在 Mac 系统设置给 sshd-keygen-wrapper 授辅助访问 → frontmost 通道复活
2. owner 手动点一次适龄页「确定」→ 进登录页，键盘/识图链路接手
3. 换 cliclick/CGEvent 路线点「确定」（未验证，需辅助功能权限，同 A）

## 告警链路（已自愈闭环）
ntfy(429 额度满) → gh issue #13 评论（30min 节流）→ owner 通知 ✓ 实测通
