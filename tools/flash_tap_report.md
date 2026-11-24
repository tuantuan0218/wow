# 闪修 c.f tap（flash tap）实验报告 — 2026-11-24

## 0. 结论

**闪修 tap 机制本身已实证成立**（c.f 直连 patch → 游戏自己 precall 分发 → tap 命中 → 透传还原，多 boot 零击杀），但**端到端施法连发验收被环境阻断**：稳定世界内 Lua 流量为零（779 个 C 闭包 census 全零 + hook 计数零），按需触发所需的键盘输入通道在近期 boot 中死亡（客户端渲染但输入管线无响应）。所有已完成的验证环节、失败归因与最终工具形态见下。

## 1. 架构定案（flash_tap.py v-final）

**直连 c.f 架构**（放弃 slot 间接层，理由见 §3）：

```
闪修窗口（<2s/命令）：
  WPM closure+0x30 = shellcode 页地址        ← c.f 直接指向页，无 gadget/slot
  WPM cmd block: target_closure/arg/flag=1
  [游戏自然调用该函数] → precallC（令牌守卫盖章 ✓，游戏自己发起）
    → call c.f = 我们的 tap（rcx=L）
      tap: 计数++ → flag? → setjmp 节点（[L+0xd0]=node）
        → func/arg TValue @ L->top → luaD_call(L, 槽, 0)（嵌套施法）
        → 恢复 top/errorJmp → done/errcode
      → passthrough: mov rcx,L; jmp [cb+0x48]=原 c.f（透传返回值）
  WPM closure+0x30 = 原 c.f（立即还原）
```

- **c.f 无需映像内**：0x4402f0 校验器失败路径 = `add rsp,0x78; ret`（良性，0x440460 实测），非映像 c.f 直接可用——slot/gadget 间接层整个删除。
- 嵌套 luaD_call 的令牌守卫继承：tap 由游戏自己 precall 分发（0x42c2630 盖章在先），pump 时代 511+ 零击杀实证。
- 错误保护：手工 setjmp 节点（0x446fa00/0x446f8f0 协议，v2.4 已验证），施法 throw 不逃逸。

## 2. 已验证环节（证据）

| 环节 | 证据 | Boot |
|---|---|---|
| c.f patch 粘性 | 写 0xDEADBEEF0000 后 1s 读回不变 | 34616 |
| tap 命中 | UnitHealth probe 0.4-0.6s 增量 1（多次） | 26240/40904/31792 |
| patch→disarm 循环无害 | 探测+终态窗口 <2s，游戏存活 3 分钟（步骤 1 通过） | 26240 |
| passthrough 透传 | 探测期游戏持续正常运行（UnitHealth 被调后返回值正常消费） | 26240/40904 |
| 手工 setjmp 节点无害 | hook_arm2 v2.4 noop done=1/errcode=0/allowhook 正常恢复 | 39404 |
| 多副本处理 | gt 走查列出全部同名闭包，活跃度探测选点 | 各 boot |

## 3. 关键新发现：slot 0x874a708 被多态引擎秒级清零（38684 dump 实证）

/script 触发实验（38684，14:27:42 崩溃日志 + dump）：

- 崩溃签名：`AV 执行 0x0` ← precall `call rdi`（0x42c329c）→ **Rdi = gadget(0x7ff7c43be79d)**、Rcx = L —— precall 正常调用了我们 patch 的 c.f。
- gadget = `jmp [0x874a708]` → **dump 时刻 slot 内容 = 0**（chatrun 早已写入页地址）→ jmp 0 → AV。
- 结论：**壳的多态引擎会在秒级重写/失效 slot 表内容**。c.f patch 后到 tap 命中间隔 >1-2s 即可能踩中 slot 被清。pump 时代未踩中 = 其 patch 窗口更短或当时重排周期未命中。
- 修复：**c.f 直连页地址**（本次定稿），slot 彻底移出链路。副作用：无（校验器良性）。

## 4. 端到端验收被环境阻断（决定性归因）

### 4.1 挂机世界 Lua 流量为零
- census：779 个 gt C 闭包分组批量 patch（0.4-0.8s/组），**全部零命中**（多 boot，含进世界后立即跑与加载后跑）。
- hook 计数探针：登录风暴期 ~46 万次/2s，风暴结束后 **0**。
- 原因：UnitHealth 等世界函数是**条件触发**（血量平滑条只在数值变化时 tick），挂机无伤害 → 无调用；PBRotate 在该角色未加载（41552 日志 Unloaded 列表）。
- 推论：**tap 目标必须按需触发**（见 §5 复现步骤的 /script 触发器）。

### 4.2 按需触发的输入通道死亡
- /script 触发方案：聊天框预输入 `/script UnitHealth("player")` → 闪修 patch+flag（毫秒窗）→ 回车执行 → precall UnitHealth 命中 tap。**/script 执行本身已被实证**（38684：崩溃链 = 引擎帧更新 → chat 处理 → luaD_call → precall(c.f=gadget)，正是 /script 的调用）。
- 但近 6 个 boot 的客户端进入**输入死亡僵尸态**：前台=游戏、CPU 渲染中（5s 内 2.67s）、Enter/Esc/B/鼠标点击全部零视觉响应（像素 diff=0）→ 聊天框无法打开 → /script 无法触发。
- 登录自动化也不稳定：Enter 序列时灵时不灵（37176/34480 卡登录白屏；26240/40904 成功进世界后数分钟被踢回 glue 白屏）。

### 4.3 时间线（本轮 12+ boots）
成功窗口窗口期实测：进世界后 ~1-3 分钟内 Lua 热（登录风暴），之后归零或被踢。全部实验必须在进世界后 ~2 分钟内完成——本轮后期环境（登录失败/秒踢/僵尸）不再提供该窗口。

## 5. 环境恢复后的复现步骤（flash_tap.py v-final）

```
# 前置：角色在世界内、有任意 Lua 活动（人操作或 PBRotate 加载）
python flash_tap.py <pid> scan                      # 列 tap 候选（strfind/UnitHealth/...）
python flash_tap.py <pid> arm [closure_hex]         # 探测选点（重试至命中）或指定闭包；patch 生效
python flash_tap.py <pid> call 1006 <CastSpellByID_closure_hex>
    # 1.5s 窗口内等 done；finally 无条件还原 c.f
python flash_tap.py <pid> disarm                    # 终态还原
```
触发器三选一：
1. 真人正常游戏（任意字符串处理/血量变化即命中 strfind/UnitHealth）。
2. `/script UnitHealth("player")` 聊天触发（预输入→patch→回车，窗口毫秒级；工具 `tools/_flash_chatrun3.py` 已含双门控：白屏世界检测 + `/script XXProbeYY=1337` gt 读回打字自检）。
3. PBRotate 生产流：由像素桥驱动真实施法循环自然命中。

## 6. 若 tap 内嵌套调用仍被守卫杀（备选案）

与 pump 时代 511+ 零击杀证据矛盾时才启用：tap 内只置 mailbox（cmd block 落盘 + flag 清除），嵌套 luaD_call 改为由 passthrough 返回后的**下一个游戏帧**消费（tap 闭包的宿主函数每帧被调 → 下一次 tap 执行消费逻辑）。本次未启用（主案优先）。

## 7. 产物

- `tools/flash_tap.py` — v-final（直连 c.f 架构；scan/arm/status/call/hotscan/disarm）。
- `tools/hook_arm2.py` — v2.4 hook 通道（可选监视器；noop 已验证可靠）。
- `tools/hook_arm2_report.md` — v2 战役报告（调度器 fiber 语义、令牌守卫逆向）。
- `tools/crash_41552_analysis.md` — 41552 根因分析（§10 含 v2 结论）。
- `tools/_flash_chatrun3.py` — /script 触发器（含打字回环自检；需健康输入管线）。
- `tools/_exitcode_test.py` — 退出码抓取（0xC0000094 归因用）。

## 8. 增量（2026-11-24 会话二）：嵌套调用被守卫证伪，e2e 首发定案

**bootstrap 修复**：build_shellcode_v3 的 .threw 路径 b2af5f5 临场补丁存在槽位重叠
（ci@[rsp+0x130] 8B 与 nCcalls@[rsp+0x132] 2B 重叠，还原时 ci 第 2~3 字节被污染）。
已修：帧 0x138→0x148，nCcalls 独立槽 [rsp+0x140]（提取式单测验证通过）。

**hotscan 批量 patch 致命**：本 boot 跑 hotscan（40 闭包/组闪 patch 0.8s×20 组），
~2 分钟后 ERROR #134 "Invalid function pointer: <shellcode 页地址>"（Errors/
2026-11-24_19.31.45_Error_30340.txt）。壳缓存了函数指针，周期校验器抓到非映像地址。
→ **hotscan 废弃，单闭包 0.4s 闪修纪律保持**（多 boot 零击杀的暴露面）。

**FlashTapDriver.lua addon 部署生效**：game_addons/FlashTapDriver/（OnUpdate 0.5s
轮询五个候选：strfind/GetTime/UnitHealth/UnitCastingInfo/GetSpellCooldown，全部
pcall 只读，/ftd 看计数）。arm 探测一次命中（strfind 0.4s 增量 1）——挂机零流量
问题解除，触发不再依赖键盘/输入管线。

**环境解封**：relaunch_game.py + _drive_login.py（Enter 盲驱，t=6s 进世界）——本
boot 输入管线健康，登录不再依赖用户手动。

**e2e 首发定案（关键证伪）**：arm ✓ → call 1006 → **stage=0xc（pre-call）退出码
0xC0000094（div-trap）**。tap 命中合法（游戏自己调 strfind、令牌已盖），但 tap 内
嵌套 luaD_call(CastSpellByID) 被令牌守卫拦截——**嵌套调用不继承令牌**，「pump 时代
零击杀」的继承假设在 addon 上下文不成立。§6 备选案（mailbox 下一帧消费）同样会死
（消费时仍是嵌套调用）。报告 §6 作废。

**转向（待实证）——偷梁换柱**：不嵌套新调用。tap 内改写当前这次已盖章调用的栈帧：
ci=[L+0x40]，ci->func 指向的栈 TValue value.gc 改为 CastSpellByID 闭包（tt 不动），
func+0x10 写参数 TValue（1006, tt=3），ci->base=func+0x10、L->top=func+0x20，尾跳
CastSpellByID 的 c.f（rcx=L）。precall 已过守卫，返回由引擎 poscall 正常收算。
同构 emo「引擎边界执行」。已派 reviewer 复核（CallInfo 布局/守卫二次校验/返回值语义）。

新增工具：tools/_paste_probe.py（剪贴板+Ctrl+V 输入通道探针，本 boot 未完成验证）、
tools/_drive_login.py（Enter 盲驱登录）、tools/_addon_e2e.py（arm→call→disarm→
连发→存活观察编排器）、tools/_flash_chatrun3.py（路径改为脚本相对）。

## 9. v4 偷梁换柱（2026-11-24 会话三）：实现 + 复核定稿

**设计**（替代 §8 已证伪的嵌套调用）：tap 作为被闪 patch 的 c.f 被游戏 precallC
分发进来（令牌已盖章），改写当前 CallInfo：ci->func 槽 value.gc 换目标闭包（tt
不动）、栈上写 arg1（number 位型）+ arg2=nil 化，直调目标 c.f（无 precall 无守
卫），eax 原样 ret 交还 precallC，poscall 正常收算。可行性机理：CastSpellByID
的 c.f 是包装器，经 -10003 伪索引读 ci->func 取真身（crash_41552 §6.3）——换柱
后协议天然成立。

**实现**（commit 97ece44 + 160bd58）：
- `build_shellcode_v4`：149B，无 setjmp/luaD_call/nCcalls 接触面；arm 已切换 v4
- stage 标记：0x20=swap 完成、0x21=c.f 已返回（done=1）；throw 不装 setjmp，
  longjmp 回游戏 errorJmp（驱动 pcall 吸收），终态 stage=0x20/done=0
- call 命令防御校验：目标闭包 tt==6、isC==1、nupvalues≥3（包装器 -10003 读
  upvalue 门）、c.f 在映像内；先清 flag 再写参（防上次超时残留 flag 的间隙误
  触发）、幂等重挂 tap c.f
- 提取式单测 `tools/_test_shellcode_v4.py`（capstone）：字节/分支/栈平衡/数据流
  全量校验——首跑抓到 pass_start 标签越界真 bug（je/jne 跳到代码尾部外 15B）
- **reviewer 复核结论**：shellcode 本体无阻塞问题（编码/ABI/栈平衡/数据流/throw
  路径全数核实），4 个非阻塞项已修
- **固有权衡（接受）**：偷梁换柱使游戏本次 strfind 调用拿到 CastSpellByID 返回值
  （0 results → poscall 补 nil），若该调用点消费返回值会抛单次瞬态 Lua error，
  由游戏侧 pcall 链吸收；探针只测活跃度，无法选"返回值被丢弃"的调用点

## 10. e2e 验收通过（2026-11-24 会话三，boot pid=28148）

**结果：端到端全部通过——偷梁换柱方案实证成立。**

| 验收项 | 结果 |
|---|---|
| 首发 arm→call→disarm | ✅ stage=0x21 errcode=0x0 耗时 42ms |
| 连发 5 发（独立 arm/disarm） | ✅ **5/5** stage=0x21 errcode=0x0，窗口 42~392ms |
| 5 分钟存活观察 | ✅ ALIVE（此前同 boot 还经历了 7 轮 arm/disarm 循环） |

- **嵌套调用被守卫证伪的困境已解决**：v4 换柱调用从未触发 div-trap——包装器
  （rva 0x6965e0）在游戏自己的已盖章上下文中干净返回，v3 的 stage=0xc 死亡
  点不复存在
- **插曲**：e2e 首轮 5 发全被 reviewer 建议的 nupvalues>=3 校验误挡
  （CastSpellByID 实际 nup=2，-10003 读 upvalue[1]，nup>=1 即可，crash_41552
  §6.2 本就实证过）——但恰验证了 arm/disarm 循环 7 轮 + 存活无恙的窗口纪律
- **遗留观察项**：stage=0x21 只证明包装器干净返回，未证明法术真发出（服务端
  ADDON_ACTION_FORBIDDEN 是否拦截、1006 是否有效法术，需游戏内观察施法条）
