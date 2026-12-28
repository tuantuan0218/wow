## 艾尔线 2026-12-29 攻坚复盘

### 已解决
- [x] vnc_air.py 抓屏非 (0,0) 区域必超时（瓦片覆盖判定修复）
- [x] 点击坐标空间错位：VNC fb=物理像素(2880x1800)，系统输入=逻辑 point(1440x900)，所有点击需 ÷2 —— 修正后成功点掉 WOW51900319 断线弹窗
- [x] 断线弹窗死锁：点「重新连接」拿到 3724 world 端口连接（客户端不会自愈重连，需外部干预）
- [x] AutoGrind60 被禁用：AddOns.txt 改 enabled（已备份），插件默认载入自启（enabled=true），无需 /agr on

### 未解决
- [ ] 🔴 目视通道缺失：read 工具本会话不可用、OCR 识别率极差 → 只能 ASCII 盲猜，烧 30+ 轮。需要可用多模态通道或 WoW 界面模板匹配库。临时缓解：operator 亲眼看屏幕一个字回报
- [ ] 🔴 选人→进入世界最后一公里：3724 已连（47.96.139.53），右下青色按钮(fb x1543-1798)疑似「进入世界」但标签未确认，盲点有误触风险。等 operator 目视确认后 point(约835,842) 点击
- [ ] 🟡 VNC cursor pseudo(-239) 探针失败（三版全挂），无法系统验证点击落点
- [ ] 🟡 air_ssh.py 引号拆参（本会话踩 4 次）：长命令写 .sh 用 air_push 推上去执行；需加 -f 文件入口
- [ ] 🟡 WinRT OCR 不稳定：必须用 powershell（非 pwsh）+ _ocr_screen.ps1；需更稳方案

### 备忘
- 艾尔 IP=192.168.1.5；现役 WoW PID 77205（29日 00:53 启动）；凭据在 .longtask/_creds/
- tools/vnc_air.py 改动尚未 commit
- 详细复盘：.longtask/_air_session_lessons_20261229.md
