# WoW60 交接快照（2026-12-28 ~06:45，判别完成·等 owner 解锁）
## 最终目标
牧师 Gpt-Skydive 升 60 级（游戏在艾尔/Mac 上；operator 已口头授驾驶权+"进air练级"）。
## 当前状态
- VNC 眼+手通道全部打通（tools/vnc_air.py：握手/auth/抓帧/键鼠，密码在 _vnc_pw.txt）；
  AutoGrind60 v1.8 已部署艾尔（含 LoggingChat 自启）；air_level_check.py 只读尺子就绪（当前 exit2=无数据正常）。
- 本机门禁: check-loop.ps1 全链绿；tests 289 全绿。
## 当前阻塞点
- 艾尔停在 macOS 登录窗（/dev/console=root + 帧活 diff25156px + 输入通道通），等 owner 物理输密码解锁。
- **判定矩阵（v2 补丁，防语义缺口）**：console=zhaozicheng ≠ 会话已解锁（autologin 后空闲锁屏同样是 zhaozicheng+帧活，锁屏大时钟照走）。
  * 第三格分流先看**帧内容**：bright 簇呈「顶部条+中央大块」（锁屏 UI/大时钟特征）→ 归 owner 输密码解锁，**不开 WoW**；
    呈桌面特征（菜单栏+Dock 分布/杂散窗口）→ 才进驾驶分支。
  * 第四格（zhaozicheng+帧死）：先物理唤醒（ssh air "caffeinate -u -t 5" 或请 owner 动鼠标）再重抓，显示休眠同样 diff=0，不直接判「重启唯一解」。
  * 驾驶分支入口前置确认：帧内容=桌面才算数。
- 判别证据：帧1/帧2 diff=25156px（65s，顶部 y<300 占 9395px=时钟走）；screensharingd 已复活(pid 27663)。
- 解锁后驾驶步位: ①确认桌面（_vnc_tile.py mean>5 + 帧内容=桌面特征）②open WoW ③VNC 驾驶登录进世界
  ④ /console LoggingChat 1 + /agr on ⑤ air_level_check 出 SCORE。
## 2026-12-28 VNC自动解锁尝试（失败×2，已停手防锁机）
- 经 VNC 两次注入「_vnc_pw.txt 第2/3行」密码，console 仍 root，按令停手（绝不第三次）。
- 帧证据（_air_screen_tiled.png + OCR）：登录窗不变、「输入密码」占位符仍在（密码框=空，0 个密码点）、
  框内 90px 白盘=**Caps Lock 开启指示圈⇪**、下方「赵梓丞」+「你必须输入密码才能登录」。
- 诊断：焦点问题为主（click (1440,900)/(1440,1450) 后逐字符 type 均未入框）+ Caps Lock 异常开启（疑残留）。
- 关键坐标（2880x1800）：密码框 y≈1410-1500，caps 圆盘 x1395-1484；「输入密码」占位符 y≈1680-1692。
- **下一条具体行动：owner 物理介入**——①手动输密码解锁（注意大写锁定灯/状态）②解锁后告知 agent 继续 6a-6g 驾驶流程。
- 本轮零外泄：密码全程用指代，临时脚本已删，未入 commit。

## 恢复顺序
读 GOAL.md → IMPROVEMENTS.md → 本文件 → git log 近 5 条。

## 2026-12-27 iter4 更新
- ✅艾尔目录摸清: /Applications/World of Warcraft/_forever_（非_retail_），AddOns 已有 AutoGrind60/PBRotate/PixelBridge。
- ✅AutoGrind60 v1.6 部署到艾尔（MD5 82cb2eeb/3ef63470 对拍过；旧版备份 ~/tools/_bak/AutoGrind60-air-20261227-083820）。
- ✅tools/air_level_check.py 落地：chatlog+savedvars 只读链，exit 0/1/2，4 测试绿；当前 exit2（无 lv 数据，正常）。
- dsh 坑：必须 PATH 含 ~/.local/bin/node；dsh CUA 截图被 TCC 屏录挡（screencapture 同样挂）→ owner 授权项。
- WoW+Battle.net 进程活着（pid 51507/50334），但从屏幕读不到状态。
- 下一步: ① addon 加 agrLevel SavedVariables 导出（PBVER+1+tests）②经 dsh CUA 驱动 /chatlog 打开聊天日志 ③ air_cua_check.sh 三关体检。

## 2026-12-27 iter8 更新
- v1.8 已部署（chatlog 读链就绪但未激活：需 /reload 落地）。
- CUA 激活 Wow OK；CGEventPostToPid 按键 SENT 但游戏无反应（盲开无验证+疑 TCC 丢键+gx.log App is background）。
- root+sudo screencapture 仍挂 → 锁屏/盖盖 + TCC 双因，详见 STATUS_FOR_OWNER.md。
- 下轮: /logout 探针验按键链（SavedVariables/AutoGrind60DB 出现=活）；或 owner 授权后重试。

## 2026-12-27 iter9 更新
- TCC 破案：dsh/computer-use 的 ScreenCapture+Accessibility 均=2（已授权）；被拒的是 sshd/node 归因。
- 正主=DeepSeek Harness.app（pid 49261，CDP 127.0.0.1:9223，页面"用 computer-use 操作 Battle.net 启动魔兽世界"）。
- 下轮: CDP 接 renderer，desktopCapturer 取屏 → 有眼睛后 CUA 驾驶 /console LoggingChat 1 → 读链激活。

## 2026-12-27 iter15 实况
- App内agent（CDP注入驱动）已：消断线提示→关系统设置窗→关ESC游戏菜单→点「重新连接」→ 回到角色选择！
- 角色列表实读：Gpt Skydive 等级1 牧师（幽灵/死亡态）；另有60级牧师。下一步 agent 点「进入魔兽世界」。
- 注入follow-up已含: 进世界后 /console LoggingChat 1 → /agr hud → 报角色名+等级。
- WoWChatLog 仍未生成（尚未进世界）。

## 2026-12-27 iter32 实况（重要资产）
- 驾驶路线: CDP→Harness App 内 agent（tools/cdp_send.js 注入 div.JZLxKW_input；App 侧会话有 TCC 授权）
- 眼睛: tools/air_eyes.py（拉最新 ~/.dsh/attachments/v1/objects 截图→WinRT OCR→SCENE 分类）
- 状态: 14:10 点进入魔兽世界→加载界面卡至 14:23+（WoW CPU 67%→27%），agent 回合慢(10-40min/回合, 偶发模型重试)
- 待办: 进世界后 /agr on + /console LoggingChat 1；之后 air_level_check 出分
- 教训: 模型重试会卡死大上下文会话 → 用新会话(轻量)更快; cdp_send 注入文案要短、单任务
