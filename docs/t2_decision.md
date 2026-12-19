# T2 决策卡：GUGU 饿死修复方案推荐（2026-12-20，worker ah-t2-gugu）

> 结论先行：**推荐方案 B（AHDriver 持久化 per-item 聚合统计表）**，GUGU autoScan 保持现状不动。
> 关键新发现：**方案 A（仅关 GUGU autoScan）在代码上不成立**——关掉后 GUGU 对 AHDriver
> 请求的回复流只记事件不落盘（`SHARED_RESULT_READY` 分支无保存动作），价格史断供依旧。

## 1. 双插件 ReplicateItems 竞争时序（源码实证）

调用点全集（本客户端仅两处调用 `C_AuctionHouse.ReplicateItems`）：
- `AHDriver.lua:55`（`begin_scan`），自动触发链 `AHDriver.lua:333-369`（AUCTION_HOUSE_SHOW，
  缓存空且距上次请求 ≥ COOLDOWN_S=16min，`:162`）
- `AuctionArbitrageScanner.lua:972`（GUGU `startScan`），自动触发链 `:1079-1089`（SHOW→
  `automaticInterest=getDb().autoScan`→`attemptAutoScan`，autoScan 默认 true `:326`）

时序（每次打开拍卖行）：
```
AUCTION_HOUSE_SHOW
 ├─ AHDriver OnEvent 先触发（AHDriver < GUGU 按字母序先加载注册，先分发——推断，未实弹）
 │   ├─ replicate 缓存非空 → start_parse("open_with_cache") 直接吃缓存（:338-348）
 │   └─ 缓存空且 CD 过 → begin_scan() → ReplicateItems()  ★唯一先手消耗服务端 CD
 │        └─ GUGU 的 hooksecurefunc 同步记 sharedRequestedAt（Scanner:470-488）
 ├─ GUGU OnEvent 后触发
 │   ├─ autoScan=true → startScan(automatic) → 见 sharedRequestedAt 新鲜 →
 │   │    「接管已观察到的全量请求；未重复发送」（:908-918）→ ownCallInvoked=false
 │   └─ REPLICATE_ITEM_LIST_UPDATE 流（39.9万条≈31s）→ 静止8s → acceptReplyWhenQuiet(:1040)
 │        ├─ scanning=true（自己请求或接管成功）→ beginPacking → db.scans 落盘 ✓(:1059-1062)
 │        └─ 否则 → D.Finish('observed','SHARED_RESULT_READY',…) 仅记事件，★不落盘(:1064)
 └─ 双方都收同一条流：AHDriver 解析→top120 报告即弃（:212-259，byItem 用完即弃）；
    GUGU 仅在自己 scanning 时落盘
```

饿死实证（SavedVariables 实勘，2026-12-20）：
- `GUGU.lua`（74.6MB）：`lastScanAt=1796051636`=2026-11-30 23:13:56；`lastScanFailure`
  =2026-12-09 04:04:15，`source="shared_request"`、`ownCallInvoked=false`、
  `replyEventCount=49618`、`replyDecisions={streaming_wait=1, request_expired=2001}`——
  GUGU 从未先手调用，一直骑 AHDriver 的请求，且该请求多次 300s 内无完整数据返回。
- `AHDriver.lua`（450KB）：`scanSeq=842`（12-01 上线以来 842 代成功数据）、
  `replicateCount=609797`、`lastRequestAt=1797617760`=2026-12-19 02:16——AHDriver 请求
  在实战中持续成功，是现役唯一可靠扫描源。

## 2. 方案 A 评估：关 GUGU autoScan —— ★不成立（单选时）

控制权开关已找到，且改 SavedVariables 即可零代码 diff：
- `AuctionArbitrageDB.autoScan`（默认 true，`Scanner:326`）；运行时
  `NS.SetAutoScanEnabled(false)`（`:331-343`）；UI 按钮 autoScanToggle（`:1009-1011`）；
  设置面板 GuGuSettings.lua:137。最小 diff = GUGU.lua SV 里一行 `["autoScan"] = false`。

**但关闭后数据链断裂（代码实锤）**：`acceptReplyWhenQuiet` 的落盘条件是
`scanning or (automaticInterest and not queryBusy)`（`:1059`）。autoScan=false 时
`automaticInterest=false`（SHOW 处 `:1085`），且无人调用 startScan → `scanning=false`
→ 走 else 分支 `SHARED_RESULT_READY`（`:1064`）——**注释说"可直接保存"，代码不保存**。
即：关 autoScan 后 GUGU 变成纯旁观者，scans 永不新增，`ah_price_archive.py` 读
GUGU.lua 的管线彻底断供（比现在更彻底）。方案 A 要成立必须再加一条 GUGU 代码改动
（`:1064` else 分支改为 beginPacking）——那就不是"最小 diff"，而是改第三方插件行为。

## 3. 方案 B 评估：AHDriver 持久化 per-item 聚合统计表 —— ★推荐

设计：在 `do_evaluate_parsed`（AHDriver.lua:212-259，byItem 尚在作用域）尾部，把
byItem 聚合成 per-item {n, low, p25, med, p75, max}（与 ah_price_history.jsonl 行结构
同构），写入 `db.itemStats`，带 market_key() 与 ts；环形保留最近 8 代。

- **写入成本**：只存聚合不存 61 万原始 lot。61 万挂单的去重 itemID 约 1.5-2.5 万
  （GUGU itemCatalog 同量级），每项 ~50-70 字节 SV 文本 → 单代 1-2MB，8 代 ≤16MB。
  参照物：GUGU.lua 74.6MB 日常读写无碍；AHDriverDB 现 450KB。登出序列化增加 ~1-2s，
  可接受；PLAYER_LOGOUT 兜底已有解析上限（`AHDriver.lua:379-389`）同风格防护。
- **SavedVariables 上限风险**：无硬上限，唯一软约束是登出写盘耗时；16MB 量级安全。
- **价格史管线**：`ah_price_archive.py` 加 `--src ahdriver` 模式（同一套状态机改读
  AHDriverDB.itemStats，~40 行 + selftest）。从此底座不依赖 GUGU 扫描成败。
- **预估 diff**：`AHDriver.lua` +20~30 行（聚合 + 环形上限，含 pcall 防炸）；
  `tools/ah_price_archive.py` +40 行；`tests/selftest_ahdriver_lua.py` 补断言。
  全部自有代码，走既有 repo→部署→PBVER→selftest 流程。
  ★挂载点注意（reviewer 复核）：`do_evaluate_parsed` 内 `:218-221`/`:223-229` 有两个
  提前 return（空缓存/0 解析），聚合不能放「函数尾部」否则被早退跳过——应放 pcall 内
  早退之前（或挂到 `:247` onScanPersisted 附近），不触碰 :255-258 的状态清理。
- **★附带实锤（GUGU 权威消费方对账）**：GUGU 官方解析 scan.data 的 `G.CacheScan`
  （GuGuCore.lua:344-352）把列 3 当**整堆 buyout**：`local unit=b/q`（b=列3，q=列2）。
  而 readListing 写入的正是 GetReplicateItemInfo 原始 buyout（`Scanner:593-601`）。
  对照 `ah_price_archive.py:53-65`（parse_data 把列 3 直接当单件价聚合，docstring 也写
  "unit = 单件买价"）——**现役 ah_price_history.jsonl 的 unit/p25/med 对 stack>1 的挂单
  系统性偏大 stack 倍，是实锤语义错误**（stack=1 的装备候选不受影响，故 WATCH 首单
  结论不翻）。方案 B 落地时：AHDriver 侧以单件价 buyout/stack（AHDriver.lua:85 已有
  该语义）为准；ah_price_archive 改造时同步修正列 3 语义并对历史行标注 caveat。

## 4. 风险表

| 风险 | 等级 | 缓解 |
|---|---|---|
| AHDriver 自身请求偶发 300s 无数据（12-09 GUGU 侧同款现象） | 中 | itemStats 只在解析成功后代际推进，失败代自动缺失；jsonl 幂等按 (ts,market) 去重 |
| SV 膨胀拖慢登出 | 低 | 8 代环形上限 + 聚合而非原始 lot；实弹后实测登出耗时 |
| 改动踩 AHDriver 旧坑（字段位次/evalTimer 断链） | 低 | 聚合代码在 do_evaluate_parsed 尾部，不碰解析链；selftest 全绿再部署 |
| GUGU autoScan 保持开启继续 300s 空转 | 低 | 纯 UI 层等待，无 CD 副作用（它不先手发请求）；保持现状零 diff |

## 5. 顺带核：GUGU 0.3.31.3 → 新版升级对 scans 结构的影响

对照源：`_incoming/guguah/GUGU_extracted/`（**0.3.73**，是手上最新插件源；0.3.82/0.3.83
只有 GuGuAssistant 桌面端 exe，无插件 Lua 可对照——0.3.83 结论以 0.3.73 外推，留 caveat）。
- SV 键完全一致（两版 GUGU.toc 的 SavedVariables 行相同）；autoScan 默认逻辑不变
  （0.3.73 `:369`）。
- scan 元素结构变化：0.3.73 新增 `serverGuidPrefix/rulesetKey/rulesetLabel/guguSupply`，
  **去掉** `itemCatalog/auctionFacts/auctionFactDictionary`（0.3.31.3 特有）；核心
  `data` 格式不变，仍为 `itemID:stack:buyout:0:timeLeft` 以 `;` 分隔（0.3.73
  `:593-601` vs 现役 `readListing`）→ `ah_price_archive.parse_data` 兼容。
- **最大行为差异**：0.3.73 引入 `retainedScans`（`:335-350` 定义，落盘 `:762-767`
  调用）——按规范化 market 键只保留**每市场最新一份** full 扫描，且丢弃
  `full~=true` 或 `skipped>0` 的记录。★reviewer 复核加码：`getDb()`（0.3.73
  `:365-368`）在**首次访问时**就对 `AuctionArbitrageDB.scans` 做全量压缩——升级部署
  后插件一加载（不必等新扫描落盘），旧 5 份历史 scans 的 SV 副本即被清掉。价格史
  已提取入库（jsonl 5 行），无数据损失；但**补归档动作（`ah_price_archive.py --all`）
  必须发生在升级部署之前**，不能只赶在「首次成功保存」之前。

## 6. 落地顺序建议（供编排器/owner 拍板）

1. 方案 B 编码（AHDriver.lua + ah_price_archive.py + selftest）→ pytest/preflight 全绿。
   聚合挂载点必须在 do_evaluate_parsed 的 pcall 内早退 return 之前（见 §3）。
2. 实弹：下次 AH 会话验证 AHDriverDB.itemStats 出现代 ≥1、jsonl 从 AHDriver 源长出新行。
3. （可选，独立决策）GUGU 0.3.73+ 升级：**升级部署前**必须先 `ah_price_archive.py --all`
   补归档——0.3.73 的 getDb() 加载即压缩旧 scans（见 §5），「首次保存前归档」来不及。
4. （伴随修正）ah_price_archive.py 列 3 语义改单件价（b/q 或改读 AHDriver itemStats）
   + 历史 jsonl 行标注 caveat（见 §3 ★附带实锤）。
4. WATCH apply 仍按 progress.md 2026-12-19 21:3x 定的顺序：新扫描积累 → ah_fairprice
   重算 → owner 拍板。

—— 本卡仅决策，未改任何现役插件行为（AHDriver.lua / GUGU 均未动）。
