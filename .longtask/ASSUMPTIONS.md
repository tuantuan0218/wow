# ASSUMPTIONS — 大模型玩魔兽纯后台（M4/M5 线，2026-12-16）

> 记录本线所有「未经用户显式确认但已按合理假设执行」的决定。用户可随时推翻，
> 推翻项会标注状态。

1. **wowbot 本地账号创建**（已执行）：B 路线选型时按「零安装优先」建了
   wowbot（凭据 D:\tdsh\wow\.longtask\tmp\wowbot_credential.txt，仅 Administrator
   可读，未入库）。若用户不要此账号：`net user wowbot /delete` 即可，无其他依赖。
2. **临时 C 盘写入**（用户已批准）：rdpwrap 安装器唯一落 C 步骤，装完即搬 D+删 C，
   C:\Program Files\RDP Wrapper 已清理。铁律 #1 唯一例外，一次性。
3. **M5 路线终态（用户裁决 22:5x）**：双会话实验完成后用户裁决「都不要了」——wowbot 已删、rdpwrap 已完全回滚（ServiceDll 原值/3389 关/RDP 禁用/目录清 338MB）、FreeRDP 下载全清。重装可按台账 21:3x-22:0x 流程复原。
4. **切换会话由用户物理执行**（未发生）：Win+L→wowbot 是打断性操作，自动化切换
   会碰 Autologon 注册表（铁律 #2 红线），故留给人。切换前我方不做任何前台动作
   （用户「别抢我前台」纪律，已固化 progress.md）。
5. **火绒沙箱不代改**：venv Low IL 根因=路径信任区（D:\tdsh 下 exe 被沙箱）；
   解除=用户在火绒信任区加 D:\tdsh\lumine2。现行 PYTHONPATH 桥已绕开，不催。
6. **游戏状态假设**：每次客户端动作前假设 32344 在 world（PBPOS 可读=L 在
   world）；不可读则先 _drive_login 驱回（8s 成熟流程）再动作。
7. **RDP 术语澄清**：本方案 rdpwrap 只为「第二会话」；真正的输入注入仍在
   会话内 keybd_event（SendInput-wVk 补丁），非 RDP 通道转发。

7. **vlx_watch 死亡反应用 Enter 键**（2026-12-30，本轮）：死亡弹窗处置走键盘通道 Enter（PointerEvent 无效、键盘有效已实证），每场死亡只发一次，播报请 owner 目视复核。若 Enter 默认键不是「现在复活」，改回纯播报即可（VLX_WATCH_NTFY=0 或删 enter_revive 分支）。
8. **vlx_watch 心跳判死线=120s**：插件 60s 一抛 AGSTATE，2 倍余量；General.log 时间戳用本地时间，误差由倍率吸收。
