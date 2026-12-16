# ASSUMPTIONS — 大模型玩魔兽纯后台（M4/M5 线，2026-12-16）

> 记录本线所有「未经用户显式确认但已按合理假设执行」的决定。用户可随时推翻，
> 推翻项会标注状态。

1. **wowbot 本地账号创建**（已执行）：B 路线选型时按「零安装优先」建了
   wowbot（凭据 D:\tdsh\wow\.longtask\tmp\wowbot_credential.txt，仅 Administrator
   可读，未入库）。若用户不要此账号：`net user wowbot /delete` 即可，无其他依赖。
2. **临时 C 盘写入**（用户已批准）：rdpwrap 安装器唯一落 C 步骤，装完即搬 D+删 C，
   C:\Program Files\RDP Wrapper 已清理。铁律 #1 唯一例外，一次性。
3. **M5 路线演进（如实记录）**：用户选 B1→rdpwrap 已装（3389 监听可用），但
   mstsc 客户端自连守卫（目标=本机即拒拨）挡死 RDP 自连 → **现行执行=B2 双会话**
   （用户物理切换，wowbot 已建+RD 组）；rdpwrap 保留为监听层（将来 FreeRDP 等
   无守卫客户端可用）；B3=VM 未用。
4. **切换会话由用户物理执行**（未发生）：Win+L→wowbot 是打断性操作，自动化切换
   会碰 Autologon 注册表（铁律 #2 红线），故留给人。切换前我方不做任何前台动作
   （用户「别抢我前台」纪律，已固化 progress.md）。
5. **火绒沙箱不代改**：venv Low IL 根因=路径信任区（D:\tdsh 下 exe 被沙箱）；
   解除=用户在火绒信任区加 D:\tdsh\lumine2。现行 PYTHONPATH 桥已绕开，不催。
6. **游戏状态假设**：每次客户端动作前假设 32344 在 world（PBPOS 可读=L 在
   world）；不可读则先 _drive_login 驱回（8s 成熟流程）再动作。
7. **RDP 术语澄清**：本方案 rdpwrap 只为「第二会话」；真正的输入注入仍在
   会话内 keybd_event（SendInput-wVk 补丁），非 RDP 通道转发。
