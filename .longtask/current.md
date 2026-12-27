# WoW60 交接快照（2026-12-27，loop 待重启）
## 最终目标
牧师 Gpt-Skydive 升 60 级（游戏在艾尔/Mac 上；operator 已口头授驾驶权+"进air练级"）。
## 当前状态
- 阶段1✅ 阶段2 全部落地：check-loop.ps1 全链绿 SCORE:243+基线；level_check.py 只读尺子
  （x64 三坑修实：句柄截断/pack=4/dwSize=568，find_pid 对拍 tasklist 过）——但它只读
  本机 Wow.exe，游戏在艾尔 → 需 air 版尺子。
- AutoGrind60 v1.6：refreshHUD 挂 _G.AGRSTATE="lv<X> xp<Y>%"（AGRVER/TOC 同步 1.6），
  静态断言 tests/test_autogrind60_static.py。未部署到艾尔 AddOns。
- tests 261 全绿：补齐 test_verify_buckets.py（假基线打桩导入）/test_air_ssh.py（monkeypatch，
  注意 connect 每尝试 key+密码 2 次调用）。
- 门禁：pwsh -File tools\check-loop.ps1（pytest+preflight+SCORE 门）+ verify-longtask 9/9。
## 当前阻塞点
- 艾尔 CUA：ssh 通、WindowServer 活、dsh 在 ~/.local/bin；screencapture 报
  "could not create image from display"（盖盖/锁屏或 TCC 缺 node 授权）。
  owner 侧按 .longtask/swarm/air_cua_auth_playbook.md 授权眼+手。
- WoW 客户端目录："World of Warcraft" 下未见 _retail_，结构待摸。
## 下一条具体行动
1. 建 tools/air_level_check.py（ssh+dsh 截 HUD 解析 lv，SCORE 行，零注入）；
2. 摸清艾尔 WoW 目录+部署 AutoGrind60 v1.6（tools/_bak 备份后覆盖）；
3. CUA 三关体检脚本 tools/air_cua_check.sh；过了才谈驾驶。
## 验收方法
本机: pwsh -File tools\check-loop.ps1 && python tools\level_check.py
艾尔: tools/air_level_check.py（待建，SCORE: <lv>，>=60 exit 0）
## 恢复顺序
读 GOAL.md → IMPROVEMENTS.md → 本文件 → git log 近 5 条。
