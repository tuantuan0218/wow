# WoW Forever 牧师全自动打怪循环 — 交接文档（2026-11-13）

## 目标
牧师全自动打怪：缺什么补什么（痛→瘟疫→拥抱→心爆）+ 斩杀灭。
决策在游戏内插件 PBRotate；Python 只把决策变成按键（keybd_event）。
硬边界：只读屏（截屏解码）+ 模拟按键，绝不注入/读内存。

## 当前状态（截至本文）
- **v7 痛原生容器已实现并部署，待实战验证**（本轮核心成果）
- `auto` 服务运行中：`pixelbridge.py auto`，等游戏窗口，上线自动接管
- 验证全绿：luaparser ✓ py_compile ✓ contract 28 格 ✓ test 27/27 ✓ selftest ✓

## v7 是什么（本轮挖通的关键）
痛（暗言术：痛）的"在位"判定，此前全部失败：
- 光环 API 战斗中全被 Secret Values 加密（痛 12 阶保密级=2 定案）
- CLEU spellId 战斗中 secret；UnitGUID/UnitName 也机密 → 同名怪无法区分
  （~~UnitName 战斗中机密~~ → **11-20 改判**：探针 v1.3 实证战斗中明文
  （账本 #19，范围限定：当前目标、插件 OnUpdate 调用）；UnitGUID 未复检
  仍按机密对待）
- v2.5 试过原生 AuraSlot 但战斗中失效（当时以为原生路死了）

本轮挖 Musca Auras（Forever 官方 WeakAuras 移植，GPL-2.0，
github.com/dldvlpr-addons-wow/Musca-Auras）源码定案：
**暴雪原生 AuraContainer 不受 Secret Values 限制**（与暴雪目标框同源的
"安全显示代码"，Musca 战斗中目标 debuff HUD 全靠它）。

v2.5 失败根因（Musca 源码逐条对照实证）：
1. 容器 SetAlpha(0)+屏幕外（必须保持可见）
2. 缺 `SetAuraSlotEnabled(slotKey, true)`
3. 缺 `SetUnit` 后的 `UpdateAllAuras()`
4. `includeSpellIDs` 传数组（必须 `[id]=true` 集合）

v7 实现（PBRotate.lua，版本 v10.4）：
```lua
cont = CreateFrame("AuraContainer", nil, UIParent,
  "CustomAuraContainerTemplate, DisableUntrustedLayoutScriptsTemplate")
cont:AddAuraSlot("PAIN", "HARMFUL", {
  candidateFilters = { includeSpellIDs = PAIN_IDSET },  -- 痛12阶 [589]=true...
  initializeFrame = function(button) painBtn = button end,
})
cont:SetAuraSlotFilterString / SetAuraSlotCandidateFilters
cont:SetAuraSlotSortMethod("PAIN", AuraContainerSortMethod.Default, Normal)
cont:SetAuraSlotEnabled("PAIN", true)
cont:SetUnit("target"); cont:UpdateAllAuras()
```
每 0.25s 轮询 `painBtn:IsShown()`（普通布尔）→ `painActive()` 进决策 →
`_G.PBRPainSeen` → PixelBridge 第 28 格 `PBRTGTPAIN`（bg 40,160,220）→
Python 重映射 SKILLMASK。切目标 `SetUnit+UpdateAllAuras` 重评 → 同名怪根除。

驱散覆盖（用户 2026-11-13 定案）：**只有痛进容器**——痛无 CD，被驱散
= 按钮隐藏 = 旗标变缺 → ≤0.25s 补痛；瘟疫 24s/拥抱 30s 有 CD 兜着，
不做驱散检测（曾实现过三旗标 v7.1，用户拍板回滚，勿再加）。

## 判定层链（痛）
1. **v7 容器旗标**（首选，战斗中精确，防驱散）
2. v6 像素模板（pixelbridge.py：TM_CCOEFF_NORMED，阈值 0.72，自标定；
   旗标格未知 "--" 时才启用）——用户不喜欢的"视觉方案"，降级为兜底
3. v5 回执窗口（16s；UNIT_SPELLCAST_SUCCEEDED 记 painT）——最后兜底

## 决策表
| 键 | 技能 | 判据 |
|---|---|---|
| 5 | 痛 | 三层如上 |
| 6 | 瘟疫 | 回执自记 CD 24s |
| 7 | 拥抱 | 回执自记 CD 30s |
| 8 | 心爆 | 无真 CD，恒 ready（Python 侧 1.5s GCD 节流） |
| 9 | 灭 | Python 侧：tgthp < min(20%×tgthpmax, 280)，连续 2 帧+半血门 |
| — | 脱战补 buff | BUFFMISS 位码（韧. 火/ 灵，） |

PBRNEXT 静态宏 = `/run CastSpellByID(PBRNextSpellID)`；战斗中绝不 EditMacro。

## 文件地图
- `D:/tdsh/wow/pixelbridge.py` — 主程序：28 格截屏解码 + 规则 + run_auto 发键
  - 子命令：auto / contract / test / selftest / once / replay
  - v6 像素：calibrate_pain_icon / pain_pixel_present / pain_template.npz（不入库）
- `D:/tdsh/wow/game_addons/PBRotate/PBRotate.lua` — v10.4 决策插件
- `D:/tdsh/wow/game_addons/PixelBridge/PixelBridge.lua` — 28 格渲染插件
- **部署目录 = `D:\World of Warcraft\_forever_\Interface\AddOns\{PBRotate,PixelBridge}\`**
  （改完必须 cp 过去再验证；contract 读部署副本，LUA_PATH_DEFAULT 写死）
- `D:/tdsh/wow/CONTRACT.md` — 格位契约（28 格）+ 编码语义
- `D:/tdsh/wow/README.md` — 全部历史定案与事故记录
- `D:/tdsh/wow/tmp_ref/` — Musca 源码副本 + DoTimer 拆解（参考资料，不入库）
  - Musca 关键文件：sat2.lua / SecretAuraSingleRemaining.lua / bad.lua(BlizzardAuraDisplay)
    / BlizzardAuraDisplayButtons.lua(CandidateFilters) / BlizzardAuraDisplayTrigger.lua(FilterString)
  - DoTimer Forever（tmp_ref/dtsrc/）：纯回执+tooltip 推定的多目标 DoT 追踪器，
    副本内用 nameplate 序列键（"NP:nameplate3:7"）+UnitIsUnit 关联——v8 多目标可借鉴
- SavedVariables：`D:\World of Warcraft\_forever_\WTF\Account\155878451#2\SavedVariables\`
  （仅 /reload 或退出时落盘）

## 服务与验证
- 启动：`cd /d/tdsh/wow && I:/Python314/python.exe -X utf8 -u pixelbridge.py auto`
  （bash 带 name=auto, ready={"log":"重试|全自动","timeout":20}, timeout=20）
- 验证三连：`I:/Python314/python.exe -X utf8 pixelbridge.py contract|test|selftest`
- Lua 校验：`python -c "from luaparser import ast; ast.parse(open('game_addons/PBRotate/PBRotate.lua', encoding='utf-8').read())"`
  （luaparser 用系统 python；pixelbridge 用 I:/Python314）
- 紧急停止：游戏内 End 键（run_auto 轮询 GetAsyncKeyState）

## 上线验收清单（用户操作）
1. `/reload`（加载 v10.4）
2. 目标一个怪 → `/pbrf` → 看「容器=table 按钮=table 旗标=true/false」
   ——容器活着的直接证据；旗标恒 nil = 容器在此 build 不 populate
3. 同名怪 A 打痛 → 切 B → 切回 A **不按 5**；切 fresh 怪 C **立即按 5**
4. 找会驱散的怪打痛 → 被驱散后 ≤0.25s+GCD 自动补挂
5. 通过 → git 提交（只 add：pixelbridge.py、两个 game_addons/*.lua、
   CONTRACT.md、README.md；pain_template.npz 和 tmp_ref/ 不入库；
   工作树有大量用户脏文件勿动）

## 若 v7 实战失败（旗标恒 nil）
- v6 像素已自动兜底（无需动作）；再不行 v5 窗口
- 如实告知：这是服务器加密机制的边界（Musca/DoTimer 都只做"显示给人看"，
  无人把战斗中真值交给外部程序——我们的 28 格网格是唯一机器可读通道）

## 踩坑备忘（新会话必读）
- pcall 匿名函数不可含 `...`；OnUpdate/OnEvent 全包 pcall
- 判空一律 `pcall(type)`——本服代理对象 `x == nil` 会误判真
- secret 值不可比较/运算（只靠 pcall 布尔 / issecretvalue / SetText 透传）
- 战斗中 /reload 时 RegisterEvent 被 ADDON_ACTION_FORBIDDEN 静默拦截
  → ensureEventRegs 补注册模式（登录后+每次脱战校验）
- ForeverHub 令牌桶：OnUpdate 每拍抛错会打爆 → 错误处理已全兜
- `/tmp` 不可用（Windows）；raw.githubusercontent.com 被墙，
  **ghproxy.net 前缀可用**；data.jsdelivr.com API 可用；CurseForge 下载走
  `edge.forgecdn.net/files/<id前4>/<id后3>/<文件名>`
- 本机 node 常驻：dsh web（790MB）+ pi-web Next 服务器（30141，CPU 大户）
  + pachat 值守计划任务——与本项目无关，用户已知情
