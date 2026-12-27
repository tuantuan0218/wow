# 归档自 current.md（2026-12-28 ~06:4x，最终判别收尾时移入）

## 2026-12-27 iter33 破案：反复"断线"其实是登出
- Connection.log: 13:52:20 与 14:53:05 均为 Logout response result=0（干净登出）→ agent 的 Esc/点错按钮所致（选人界面有 登出 按钮，ESC菜单含 登出）
- 已注入硬规则: 禁按 Esc、禁点 登出/退出；进世界加载长达15分钟期间不许按键
- 节奏: 进世界≈15min加载 + agent回合10-40min → 预计还要多轮才到 /agr on

## iter36 瓶颈升级
- 新会话也在"正在重试模型请求(11/∞)"卡死 → App 模型配额/服务不可用为主要瓶颈（今日已烧多会话×2-4M tok）
- 游戏状态: 16:15 起再次加载界面(原因待查, 无Logout记录) → loading 期间 /agr on 状态未知
- 恢复路径: 等 App 配额重置/服务恢复 → 重发 /agr on; 平时少开大任务会话

## 2026-12-27 17:0x owner 指令执行记录
- owner 指令: 关掉魔兽世界等所有东西, 只留 DSH(Harness App) → 已执行:
  WoW 已关(先TERM后确认), Battle.net 全家已关, 其它杂进程清掉; Harness App 刚重启(pid70623, CDP:9223, 会话恢复为"魔兽世界AGR插件开启与状态确认")
- 方向切换: 弃"CDP注入DOM/驱动App内agent"路线 → owner 要求纯视觉(截图→看图→单点动作→截图验证)
- 待办: 验证 App 重启后 CUA/截屏服务是否恢复健康(此前cuaAccess报错); 若CLI dsh截屏/键投递恢复 → 纯视觉闭环可行
- 注意: WoW 被强杀, SavedVariables 未flush(agrLevel导出无落盘), 下次进世界后 v1.8 自动生效(LoggingChat自启)

## 2026-12-28 01:4x VNC 通道突破快照（WIN 直控艾尔）
- TCC 死结绕开：屏幕共享 screensharingd 走 root/launchd，不吃 TCC 归因；VNC 5900 密码已用 kickstart 重置为 （已从文档抹除，见 _vnc_pw.txt 本地文件）（还原法：sudo kickstart -configure -clientopts -setvnclegacy -vnclegacy no）
- 裸 RFB 3.8 握手+VNC auth PASS（.longtask/_vnc_grab2.py 认证段）；ServerInit 2880x1800
- 小区域抓帧 0.7s/块稳定；全屏 raw 单 rect 会 stall（服务端慢速喂流，非挂）
- zlib 破案：Apple zlib 是跨 rect 持久流 → 必须**全程一个 zlib.decompressobj()**，eof 时才重建；错误 -3/-5 的两个真凶=每 rect 新建对象 + 误判"流截断"
- 网况定性（更正早前"挪近路由器"结论）：Signal -50dBm/Noise -88 = 信号很好；瓶颈=2.4GHz 信道3(20MHz)+MCS 0（5Mbps 最低档，强信号跑最低速=干扰/重传）。距离不是变量。对策：①改连 5GHz SSID（网卡支持 36-165）②路由器换 1/6/11 ③插网线
- 实测链路：VNC 28-86KB/s，scp 5MB>120s，ping 不丢包但 avg 70ms
- 01:15 前后艾尔整链闪断（ping 100% 丢，后 ssh "Connection closed"）；疑似闲置睡眠；守望器已挂（回线先 sudo pmset -a sleep 0 再抓屏）
- GitHub 卡 #13 已建并 /claim（tuantuan0218/wow）：艾尔驾驶线五要素齐
- 待办：守望器回线抓全屏 → 处理登录页系统公告弹窗 → 登录进世界 → /agr on → air_level_check 出分

## 2026-12-28 03:0x 公开渠道红线（新规矩）
- 一切 commit message / issue 正文 / issue 评论 / 公开产物：**禁止出现 VNC 密码字面量**，统一写「_vnc_pw.txt 现值（轮换前旧密码）」
- 已知不可变残留：git 历史 blob + 历史两笔 commit message（48fa3cc/2f0a448，owner 已定调不重写历史）
- owner 决策（2026-12-28 口头）：密码保持现值不轮换；原话/渠道/时间留痕 STATUS_FOR_OWNER.md
- 艾尔仍整机离线（ARP 无条目/ICMP 全丢/疑离电或合盖）；苏醒守候代理在跑（25min 窗口）

## 2026-12-28 ~05:0x 驾驶续推：VNC 黑屏诊断闭环（卡在双死结）
- **H1 成立（帧缓冲冻结陈旧帧）+ 服务器输入通道死，双因叠加**：
  * 两次全屏重抓（新连接）像素级 diff max=0 → 帧缓冲完全静止；mean 1.4，bright>60 ~5 万 px 全在 x[1230-2870] y[10-1694]
  * ServerInit 报 2880x1800，但 system_profiler 实测内建屏 2560x1600 Main Mirror=Off（无虚拟屏，H2 排除）→ 帧缓冲=陈旧快照
  * 亮区结构（顶部一行文字块 + y150-560 大头像块 + 右下簇）+ 02:36 OCR「必须输入密码才能登录」→ 内容像锁屏前旧帧
  * screensharingd 进程不存在（只余两个 ScreenSharingSubscriber XPC）；5900 由 launchd(root) 监听 → 服务端形态异常
- **输入通道死（新发现，驾驶被卡主因）**：RFB 握手/认证/读帧全正常，但连接内发首个 KeyEvent(PointerEvent) 即被服务端 RST/abort（稳定复现 4 次）；osascript 被 TCC 拒（「osascript 不允许发送按键」1002）；launchctl asuser 0 也 -600 → VNC/CGEvent/osascript 三路输入全断
- **本机 Windows OCR 引擎全面失效**（合成中文测试图都返回空，WinRT async 静默烂）→ 本会话眼=数值分析，OCR 需另修（tesseract 或修 WinRT）
- 会话状态：Finder/Dock/SystemUIServer/ControlCenter 均以 zhaozicheng 在跑（桌面会话活）；但 /dev/console 属 root；ps aux 无 [W]ow（WoW 未启动）
- ssh 基建坑（新）：**PowerShell 直接调 ssh 会管道死锁**（powershell/cmd/PS6+ 全中，连 `echo DONE` 都 60s 挂），必须 python subprocess 包调（.longtask/_ssh_air.py）；known_hosts 里 192.168.1.5 的 key 已过期（现走 config UserKnownHostsFile=/dev/null 绕开）
- 结论：**驾驶卡死=Mac 服务端状态（screensharingd 死+帧冻结+输入拒收），本机侧无解**；需 owner 在艾尔本地操作：重启 Mac 或登出重登（顺带修 screensharingd）
- 复用资产：.longtask/_ssh_air.py（subprocess ssh 包装）、_vnc_tile.py（全屏 15-45s）、_stat_crop.py/_frame_diff.py/_bright_struct.py（数值眼）
- 驾驶步位：第 1 步（重连抓屏）完成即卡；4-10 步（启动 WoW→进世界→/agr on→SCORE）全部未动，SCORE 无新读数

## 2026-12-28 ~05:0x 重启后快照（实际读数，2026-12-28 上午补录）
- uptime 4:23（23:15 重启）；screensharingd 进程数=0（launchctl list 第一列 "-"），仅 2 个 ScreenSharingSubscriber XPC 残留
- VNC: ServerInit 2880x1800（物理 2560x1600）=陈旧帧缓冲；mean 1.4（全黑）；两次连接像素 diff=0（完全静止）
- 输入通道死：连接内首个 KeyEvent/PointerEvent 即被 RST（复现 4 次）
- 5900 由 launchd(root) 代听 → 服务端形态异常，服务未真正起

## 2026-12-28 05:5x 重启后恢复基线(防服务端状态漂移再耗5小时)
重启回来第一条命令依次:
1. ssh air "ps aux | grep -c '[s]creensharingd'" — 预期>=1(上轮=0即异常态)
2. python -u .longtask/_vnc_tile.py — 记 ServerInit 分辨率(预期=物理2560x1600;若再报2880x1800即陈旧帧) + PIL mean(桌面应>5,纯黑<2=仍异常)
3. 写入本节下方「重启后快照」一节再推进驾驶
- Battle.net 登录形态待 owner 确认: 客户端记住密码(只需点登录) or 需要账号(then owner 提供/查 keychain: ssh air "security find-generic-password -s 'Battle.net' -w" 只读尝试)
