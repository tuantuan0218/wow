# 2026-12-29 艾尔线攻坚复盘：问题清单（会话实录）

## 已解决（本次会话闭环）

### 1. vnc_air.py 抓屏非 (0,0) 区域必超时 ✅
- 现象：`grab 1120 700 640 480` 永远 "fbu-header 超时"，只有 (0,0) 能出图
- 根因：Apple VNC 回传比请求更大的对齐瓦片，旧完成判定 `(rx,ry)==(cx,cy)` 对非 (0,0) 请求永不满足
- 修复：判定改为「rect 完整覆盖请求区即算完成」（commit 已入 tools/vnc_air.py）

### 2. 点击坐标空间错位（点击全无效的真因）✅
- 现象：点「确定」按钮 5+ 次无任何效果
- 根因：Apple VNC framebuffer=物理像素(2880x1800)，macOS 输入=逻辑 point(1440x900, 2x Retina)。所有点击打在 point y>900=屏幕外
- 修复：click 坐标一律 fb÷2。实证：修正后成功点掉「已从服务器断开连接(WOW51900319)」弹窗
- 遗留：tools/vnc_air.py 的 click() 未内置 ÷2 转换，调用方需自行换算（应加参数或说明）

### 3. WOW51900319 断线弹窗死锁 ✅
- 现象：游戏挂断线弹窗 4+ 小时不自愈，CLOSE_WAIT 连接死握
- 修复：VNC 点击「重新连接」→ 拿到 3724 world 端口连接（47.96.139.53）
- 教训：断线后客户端不会自动重连，需人工/自动化点重连

### 4. AutoGrind60 插件被禁用 ✅
- 现象：AddOns.txt 中 `AutoGrind60: disabled`，进世界也不会自动开工
- 修复：SSH sed 改 enabled（备份 AddOns.txt.bak-agr）。插件 `enabled = true` 是默认值（AutoGrind60.lua:25），载入即自启，无需 /agr on

## 未解决（卡点，按优先级）

### 5. 🔴 目视通道缺失：读图工具在本会话不可用
- 现象：read 工具返回 "not readable / text-only model"，OCR（Windows WinRT OCR）对低清 VNC 帧识别率极差（「已从服务器断开」读成「巳 从 肢 务 器 断 开」）
- 后果：只能靠 ASCII 像素画 + 颜色统计 + OCR 碎片盲猜界面状态，效率极低（本次烧了 30+ 轮）
- 需要什么：一个可用的多模态看图通道（API 或本地模型），或至少一个针对 WoW 界面训练的模板匹配（选人界面/登录框/HUD 特征库）
- 临时缓解：operator 亲眼看一眼屏幕，一个字回报状态即可破局

### 6. 🔴 选人界面→进入世界：最后一公里未走完
- 现象：客户端重启后与 47.96.139.53:3724 ESTABLISHED（选人/进世界的服务器握手已通），屏幕右下有 3 枚按钮（白/灰/青色），青色按钮(102,219,251) fb x1543-1798 疑似「进入世界」但 OCR/目视均未确认
- 风险：未确认标签前盲点有误触风险（可能点到商城/设置）
- 下一步：operator 目视确认按钮标签 → point(约835,842) 点击 → 确认进世界 → 看 WoWChatLog.txt 出现（=插件激活）

### 7. 🟡 VNC cursor pseudo-encoding 探针失败
- 现象：请求 -239 cursor encoding 后服务器不再回 FBU（probe1/2/4 三版全挂），无法用指针位置反验坐标
- 影响：无法系统性验证点击落点，只能靠帧 diff
- 需要什么：弄清 Apple VNC 的 cursor rect 触发条件（可能需要先收一帧正常 zlib 再切 pseudo）

### 8. 🟡 air_ssh.py 引号拆参问题（本会话踩 4 次）
- 现象：`python air_ssh.py "grep -n \"AGRIND60\" ..."` 的转义引号在 Windows argv 层被拆，`\"AGRIND60\"` 变成 HOST 参数 → getaddrinfo failed
- 缓解：老配方=把命令写进 .sh 用 air_push sftp 推上去 bash 执行（_air_connlog.sh 等已验证）
- 需要什么：air_ssh.py 增加从本地文件读命令的入口（如 `air_ssh.py -f cmd.sh`），杜绝长命令行内联

### 9. 🟡 WinRT OCR 引擎状态不稳定
- 现象：同一 OCR 脚本时好时坏——pwsh 下报 "找不到 WindowsRuntime 类型"，powershell 下有时可跑；对放大 4x 的图有时反而不如原图
- 已知配方：`powershell -NoProfile -ExecutionPolicy Bypass -File .longtask/_ocr_screen.ps1 -Path <png>`（非 pwsh）
- 需要什么：更稳的 OCR 方案（PaddleOCR 本地包 / 云 OCR API / 或干脆依赖 #5 的多模态通道）

## 备忘
- 艾尔 IP 已漂移至 192.168.1.5（air_ssh.py/vnc_air.py 已跟进）
- 账号凭据在本机 .longtask/_creds/（gitignore 挡住）
- 本会话代码改动：tools/vnc_air.py（grab 覆盖判定修复）——**尚未 commit**，见卡后补
- 9761 旧 PID 已死，现役 WoW 进程 PID 77205（2026-12-29 00:53 启动）
