# 交接：全自动循环补 Buff（真言术:韧 / 心灵之火 / 神圣之灵）

写给下一个对话。上文：2026-11-13 全自动打怪循环（`auto` 模式）已稳定，
README.md「全自动打怪循环」与「2026-11-13 轮事故与经验」两节是本轮结论，
**先读那两节再动手**，不要重复踩坑。

## 目标

在现有全自动循环里加三个自体 buff 的维护：

| Buff | 键 | 现有设施 |
|---|---|---|
| 真言术：韧（PW:F） | `.`（点号） | BUFFMISS 位 1 + PWFDUR 格（格 9）已有 |
| 心灵之火（IF） | `/`（斜杠） | BUFFMISS 位 2 + IFDUR 格（格 10）已有 |
| 神圣之灵（DS） | **未定，要问用户** | **没有任何格子，要新加** |

## 硬边界（沿用，不可违反）

- 只允许：插件沙箱内 + 读屏（截屏解码）+ keybd_event 模拟按键。**进程内注入/内存读取 = 永不**（用户明确拒绝，零封号风险是硬边界）
- 用户不碰终端：一切服务化（`proc://auto`），出问题看 `proc://auto` 日志
- 用户消息极简，中文；用户报告的现象 = ground truth，不要重跑验证推翻

## 现状关键事实（全部实证过，别再验证一遍）

### 渲染/解码链
- 26 格布局见 `CONTRACT.md`；`game_addons/PixelBridge/PixelBridge.lua` 是渲染端，
  `pixelbridge.py` 是解码+发键端
- 部署目录 = `D:\World of Warcraft\_forever_\Interface\AddOns\{PixelBridge,PBRotate}\`，
  contract 校验用的就是这个路径（改完必须 cp 过去）
- **BUFFMISS（格 7）位码：1=缺韧 2=缺火 4=骑乘 8=喝水**（机密态渲染 `--`）
- PWFDUR/IFDUR（格 9/10）：**脱战可读、战斗中恒 `--`**（Secret 遮罩）
- Python 侧解码字段：`vals.get('buffmiss')` / `'pwfdur'` / `'ifdur'`；
  `BOOL_CELLS` 与格子表在 `pixelbridge.py` 顶部（~行 29-65）

### 决策/发键链（本轮定型，勿回退）
- 决策全在 `game_addons/PBRotate/PBRotate.lua`：痛只看目标在不在；
  瘟疫/拥抱 CD 回执自记（`sp.cdUntil`，24s/30s）；心爆无 CD 恒 ready；
  **GCD 完全不看**（GetSpellCooldown 已从决策链整体删除——战斗中它和
  GCD/机密值搅死，阈值调参三连败，README 事故五）
- 计时双通道：`UNIT_SPELLCAST_SUCCEEDED` 主通道（实证能跑）+ CLEU
  SPELL_MISSED/ABSORBED 纠错清零。CLEU 过滤**只能用
  destGUID == UnitGUID("target")**（sourceGUID 是机密值，比较即抛，README 事故七）
- 技能 ID 表**必须收全阶**（本服痛用 10953-10957 高阶；回执匹配对不上号
  = 反复挂痛，README 事故八）。PixelBridge `PB_IF_NAMES`/InnerFire 相关表
  里已有本服实证的 IF 现代阶 id：**252862/252863/252864**——韧/神圣之灵
  的全阶 id 先在 PixelBridge 现有表里找，找不到让用户在游戏里
  `/dump GetSpellInfo` 或者截图技能书
- 发键：`pixelbridge.py` `run_auto()`（~行 1169）+ `press_macro.py`
  `tap()/VK/find_wow()/foreground_is_wow()/focus()`。keybd_event 实证；
  PostMessage/WoWKeys 已证伪。**OEM 键必须换算真实字符**（`.`=`0xBE`、
  `/`=`0xBF`，`_OEM_VK_TO_CHAR` 已处理，直投 VK 会变 `¾` 游戏收不到）
- 发键节奏：决策变即按，重按 `retry_gap×0.7~1.15` 随机（默认 0.35s）。
  End 键 = 紧急停止（GetAsyncKeyState 轮询）
- 运行中服务：`proc://auto`（persistent）。停：write `proc://auto/kill`；
  起：`bash` 带 `name=auto, ready={"log":"全自动","timeout":20}, timeout=20`

### 可直接复用的旧资产
旧 `run --attack` brain（pixelbridge.py，CONTRACT §5/§6 标 legacy）里有一套
**已实证的 buff 维护规则**，别重写，搬进 auto 或独立维护循环：

- `RULES`：pwf（`.`，3s 冷却）、innerfire（`/`，3s 冷却）
- 失败退避 `BACKOFF_STEPS = (0,3,6,12,24,60)`，成功清零（事故三的根治）
- 速率门 `_OK`/`_PEND`（防单帧字形误识/基准过期死锁，事故一/二/四的根治，
  README「_soon_ok 双门控」一节）
- 门控：`buffmiss & 4`（骑乘）、`& 8`（喝水）→ 全跳过（客户端拒收）；
  刚脱战 `peace < 2` → buff 类跳过；读条中（`CASTLEFT>0`）→ 跳过

## 神圣之灵的缺口（本轮唯一的新渲染工作）

BUFFMISS 位码只到 8，DS 没有位。两条路：

1. **扩位**：BUFFMISS fn 加位 16=缺神圣之灵。注意 contract 铁律：
   **CELLS fn 内禁止嵌套 `{}`**（正则解析跨不了），常量表提为 CELLS 前 local
2. 或新开一格（26→27，contract 双端同步，动作大，不推荐）

同时 `pixelbridge.py` `BOOL_CELLS`/`CELLS` 同步，`contract`/`test`/`selftest`
三连必须全 PASS 后才部署。

## 战斗中的现实约束

BUFFMISS/PWFDUR/IFDUR **战斗中全部 `--`** → auto 循环战斗中看不到 buff 缺失。
可行策略（给下一个对话的决策起点，用户没定过案）：

- **脱战维护**：脱战时用 buffmiss/dur 做全套补 buff（复用旧 RULES 退避逻辑）；
  战斗中 buff 缺了不补（看不到就是补不了，硬实话要告诉用户）
- 进阶（未验证）：CLEU `SPELL_AURA_APPLIED/REMOVED` + `destGUID == 玩家GUID`
  自追 buff——**玩家自己的 GUID 比较是否撞机密值未知**（targetGUID 路子
  实证能走，self 不一定），要实验；先别押宝

## 建议动工顺序

1. 问用户：DS 键位（他给一个键）+ 战斗中不补 buff 是否接受
2. 脱战 buff 维护先做（韧+火，纯复用旧 RULES，改动最小）
3. PixelBridge 加 DS 位 → contract 三连 → 部署 → 用户 /reload
4. `once` 实测解码 buffmiss 位码（脱战丢 buff 试解码）
5. auto 循环接入：脱战且位码缺 → 按 → 退避（复用 BACKOFF_STEPS）
6. 验证命令：`python pixelbridge.py contract` / `test` / `selftest` / `once`；
   Lua 改动用 `python -c "from luaparser import ast; ast.parse(open(...).read())"`
7. 全流程稳定后 git 提交（工作树有大量用户脏文件，只 add 本任务相关）

## 本仓库铁律（违者炸）

- secret 值不可比较/运算（连 `v ~= nil` 都抛，只靠 pcall 布尔判成败）
- pcall 匿名函数不可含 `...`（先打包表）
- OnUpdate/OnEvent 全体包 pcall（ForeverHub 令牌桶）
- local 先声明后用；CELLS fn 内禁止嵌套 `{}`
- 每次编辑后立即 `py_compile` / luaparser 验证；改前必须 read 拿当前 hash tag
