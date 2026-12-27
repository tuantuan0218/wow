> STATUS: DESIGN-SNAPSHOT(2026-12-27 · 基于 main@a38d373 · 现役状态以 tools/README.md + .longtask/current.md 为准)
> OWNER: tuantuan0218
> DATE: 2026-12-27

# 证据底账（行号铁证）2026-12-27 · 重启后恢复版

> 来源：审查工作区 只读 grep 实测 + cu-bridge/keymux-unify/acceptance 三份研究核对。
> 材料基线：repo main @ a38d373（最后推送 2026-12-27 04:41）。

## C 系列：bridge.ps1（104 行）十条指控 · 全部证实

| # | 指控 | 行号证据 |
|---|---|---|
| C1 | snap 用 CopyFromScreen 抓屏幕 | L62-68 CopyFromScreen($r.L,$r.T,...)；全文无 PrintWindow；违反 CONTRACT.md:217-218 铁律 |
| C2 | click 移真实光标+无前台判据 | L21-22 声明 SetCursorPos/mouse_event；L70-81 click 分支 L72 SetCursorPos + L76/78 mouse_event；全文 0 处 GetForegroundWindow；违反 AGENTS.md:21"注入前判前台==Wow" |
| C3 | keybd_event 不发扫描码 | L25 声明；L45-50 RawKey 两处 keybd_event($vk, 0, ...) 扫描码恒 0；L96/98 shift 键同病；正确配方在 tools_wininput.py:62-80（MapVirtualKeyW+返回值检查+40B INPUT） |
| C4 | SetProcessDPIAware 时机错误 | L24 声明 + L32 [void] 吞返回值；进程初始化后设置无效，应改 SetThreadDpiAwarenessContext(PMv2) |
| C5 | $proc='Wow' 取第一个窗口 | L11 param $proc='Wow'；L33 Get-Process ... Select -First 1；L35 $h=$wow.MainWindowHandle；无 -pid 参数，多开错窗 |
| C6 | 无前台判据 | 全文 0 处 GetForegroundWindow（grep 空） |
| C7 | 绕过 keymux | 全文 0 处 keymux/stamp/free（grep 空）；对照 pixelbridge.py:1649-1659 _stamp_press、tap_skill L1675/1680 每键必 stamp |
| C8 | type 双回车无状态检测+中文静默丢 | L89 首个 RawKey 0x0D、L101 尾部 0x0D；L92-93 VkKeyScan=-1 仅打 SKIP-CHAR 后 continue，L102 仍报 TYPED；无双 ESC 清态（send_cmd.py:142-147 教训）；对照 send_cmd.py:163-165 skipped>0 判 FAIL |
| C9 | 无账本无回执 | 仅 L68 SAVED/L80 CLICKED/L85 KEY/L102 TYPED/L60 RESTORED 纯文本；L42/L72 [void]、L76/78 mouse_event 返回值丢弃 |
| C10 | 零测试 | tools_preflight.py L40-83 无 bridge 项；AGENTS.md:26-28 验收链不含 bridge；tools_README.md:39 归档为"独立小工具" |

补：C9'（cu-bridge 核实新增）无 try/catch/finally + 无 IsIconic——L13 ErrorActionPreference=Stop 裸奔，可停在 Shift 已按下未抬起（L96-98 间）、key down 未 up（L46-48 间）。

## 发键五方与 keymux 覆盖

| 方 | 证据 | keymux 状态 |
|---|---|---|
| ① pixelbridge auto | tap_skill/_stamp_press（pixelbridge.py:1660-1680） | 已接（只 stamp 不 free） |
| ② buff_keeper | press_char/post_char | 已接（free+stamp） |
| ③ AHDriver.lua + python 配套面 | BUY 状态机 + keybd_event+SwitchToThisWindow | 未接（真钱风险） |
| ④ bridge.ps1 | RawKey/mouse_event | 未接（grep 0 命中） |
| ⑤ ah_interact(经 ah_session) | tools_ah_session.py:18-22（hw=keybd_event 默认，post 已证伪）、L57-58 PostMessageW、L96-106 post_char | 未接 |

keymux 现调用方 grep：pixelbridge.py、tools_buff_keeper.py、tools_keymux.py、tools_unlocker.py（unlocker 亦引用）。tools_keymux.py 结构：_alive(L26)/_read(L42)/free(L52)/stamp(L60)，单槽 {"pid","t"} 原子写。

## pbread RVA 硬编码（产线 DEAD 根因）

tools_pbread.py:
- L71：`_ANCHOR_RVAS = (0x817f7b8, 0x7eef978, 0x80417f8, 0x60a55f8, 0x7ff1878, 0x65481b0, 0x65481e0, 0x828b6f8)`——8 个硬编码锚槽
- L62-70：注释自证各锚对应 build（71427/71346/71309/71139/70959），**无 71542 档** → 活体读全停
- L87-113：找 L 逻辑（登录 VM 陷阱、glue 判定），重标时需复刻这些防线

## "半自动"自证（tap_skill 注释）

pixelbridge.py:1660-1666：
「技能发键（2026-11-19 用户定案终版）：技能键 5/6/7/8/9 是纯翻页宏（只有 changeactionbar），auto 只负责翻到正确技能页；**施法键 R 由用户自己按（「r不用管了 我自己按」）——auto 的 R 实证从未生效，有效施法全是用户手动 R 放的**。buff 键（. / ,）是直接施法宏，不走本函数。」
另见 L2274「翻页到灭页（R 用户自己按）」、L2422 同。
L1668-1675：SEND_MODE=post → PostSender().tap(VK[key]) + _stamp_press()。

## COMBAT 门禁相关行号

pixelbridge.py：L32 注释（HP/MAX=灭血比门+喝水；TGTEXIST=有无目标；COMBAT=战斗态）、L41 ("COMBAT",(25,25,25)) 色块定义、L66 BOOL_CELLS、L1773-1777 combat 状态机、L1801/1821 peace 门、L2072 `vals.get('combat') is not True` 判定。11-30 审计 0b-A-0 记录双 bug（大小写+类型）恒失效（细节在 docs_代码库三分类与包袱清单-20261130.md）。

## 历史包袱锚点（来自三分类/体检/progress）

- 26% 提交是自我纠错；PostMessage 定性翻转 3 次、刷新策略 5 版
- "80% 返工来自缺乏快速确定性的本地验证回环"（三分类 §6.2 原文）
- 12/13 格三度过时（CONTRACT 格表）
- COMBAT 门禁双 bug（0b-A-0 最高优先未修）
- 37 次空按风暴（体检 §2.4，死亡/蓝量门禁零门禁时期）
- 2026-11-30 实弹事故：selftest 把 '.' 发进别的窗口（pixelbridge.py:1883-1890）
- M4 三根因：①scancode（progress.md:3517-3519）②来源二进制拦截（progress.md:3521-3523，火绒嫌疑对 .venv314 python 实锤）③（见 progress M4 段）
- AH 8→5→6→7 四键挤兑（tools_keymux.py:4-6 原文）
- keeper 友善目标门误伤 15 连跳（裸奔事故）
- 12/13 格三度过时 + AUTO_BUFF 双开关事故（2026-11-19）
