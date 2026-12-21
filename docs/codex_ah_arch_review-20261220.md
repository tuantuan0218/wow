# Codex 架构咨询（2026-12-20 22:4x，codex-cli 0.179.0-alpha.5.1 / gpt-6.3-astra，只读沙盒）
# 输入：.longtask/tmp/codex_ah_consult/（README 六痛点 + AHDriver/AHInteract/ah_price_archive/ah_fairprice/ahd_watch_sync + 数据样本）
# 落地记录见 progress.md 2026-12-20/21 AH 线条目

# 拍卖行市场分析与定价助手架构评审

## 一、总体结论

**建议保留现有 Lua + Python 双端架构，本周优先解决数据断供、市场混算、过期价格和成交校准四个问题。** 暂时没有必要引入独立服务端、复杂机器学习模型或新的常驻进程。

现阶段最大的风险是数据质量。即使公平价算法再精细，输入的是 19 天前的挂单数据，也无法支撑可靠的市场判断。

建议采用以下目标架构。

```text
游戏内
 ┌─────────────────────────────────────────┐
 │ GUGU                                    │
 │ 唯一全量扫描所有者                       │
 │ ReplicateItems → 完整订单簿 → SV        │
 └──────────────┬──────────────────────────┘
                │ 共享客户端缓存 / 事件
                ▼
 ┌─────────────────────────────────────────┐
 │ AHDriver                                │
 │ 被动观察、分片解析、状态显示、成交记录   │
 └──────────────┬──────────────────────────┘
                │ 登出 / reload 后落盘
────────────────┼────────────────────────────
桌面侧          ▼
 ┌─────────────────────────────────────────┐
 │ ah_price_archive.py                     │
 │ 数据校验 → 增量归档 → SQLite            │
 └──────────────┬──────────────────────────┘
                ▼
 ┌─────────────────────────────────────────┐
 │ ah_fairprice.py                         │
 │ 分市场估值 + 时间衰减 + 成交校准         │
 └──────────────┬──────────────────────────┘
                ▼
 ┌─────────────────────────────────────────┐
 │ 风控过滤 → 候选报告 → 人工审核           │
 │ ahd_watch_sync.py → 版本化 WATCH        │
 └─────────────────────────────────────────┘
```

### 源码核查发现

我阅读了本目录提供的两份 Lua、三份 Python 和 JSONL 样本。以下几处实际行为与 README 的描述存在重要差异。

| 位置 | 实际行为 | 影响 |
|---|---|---|
| `ah_price_archive.main()` | `list(iter_scan_blocks(...))` 一次收集全部扫描 | 并未实现注释所说的单 scan 内存占用 |
| `ah_price_archive.aggregate()` | 读取了 `full`、`listingCount`，未用于完整性校验 | 不完整快照可能进入价格史 |
| `ah_fairprice.fair_prices()` | 全市场共用一个 `latest_ts` | 不仅混算价格，还可能错误排除另一市场的最新数据 |
| `ahd_watch_sync.py` | 直接改写 `game_addons/AHDriver/AHDriver.lua` | 实际操作的是插件源码，未见 SHA 校验和持久备份 |
| `AHDriver.do_evaluate_parsed()` | 只保存最多 120 条 `deals` | 当前 AHD 无法独立替代 GUGU 的完整价格史 |
| `AHDriver.lua:459` | `BUY.ENABLED = true` | WATCH 更新具有实际交易影响 |
| `AHDriver.market_key()` | `realm\|side\|map` | 与 GUGU 的 `realm\|side\|region` 不能直接关联 |
| `AHDriver.schedule_quiet_eval()` | 将 `C_Timer.After()` 返回值当作可取消句柄 | 定时器管理逻辑存在可靠性风险 |
| `AHDriver.record_purchase()` | 仅保留最近 20 笔 | 不足以支持长期成交校准和预算审计 |

还有一处时间勘误：样本中的 `1796051636` 转换为北京时间是 **2026-11-30 23:13:56**。建议统一数据库时间口径，避免跨日统计错误。

样本只有 **1 个 scan、80 个 itemID**。按当前 Python 默认筛选条件复算，得到 **19 个候选，占 23.75%**。这 19 个候选的最低单价全部低于 Lua `CFG.MIN_UNIT_VALUE_G = 
1` 的门槛，意味着两端当前筛选口径存在明显脱节。

README 中约 1390 个候选、5 份完整扫描以及 19 天抢占的因果关系，无法仅凭本目录裁剪样本独立复现。下文将其作为项目提供的现场事实使用。

---

# 1. 数据层

## 结论

**SQLite 作为主存储，JSONL 作为可回放的归档与交换格式，原始数据按月压缩分区。**

现有 JSONL 可以继续使用，不需要立即废弃。先增加 SQLite 增量导入层，再逐步迁移查询。

## 理由

假设按照每个市场每天 24 次扫描、每次 3.5 万个物品计算：

| 指标 | 每市场规模 |
|---|---:|
| 每日扫描数 | 24 |
| 每日物品快照行数 | 84 万 |
| 30 天物品快照行数 | 2520 万 |
| 90 天物品快照行数 | 7560 万 |
| 每 scan 按 500KB 估算的月 JSONL | 约 360MB |

实际磁盘占用应以完整生产数据测量。当前样本平均每个物品约 75 字节，简单外推到 3.5 万物品会超过 2MB/scan，README 中的 500KB 可能偏低。

继续使用单个 JSONL 会遇到三个问题：

- `existing_keys()` 每次重新读取并反序列化全部历史。
- `load_history()` 把全部历史物品加载进内存。
- 查询某个物品最近 7 天的价格也必须遍历整个文件。

### 存储方案比较

| 方案 | 增量写入 | 单物品查询 | 幂等约束 | 推荐用途 |
|---|---|---|---|---|
| 单文件 JSONL | 好 | 差 | 应用层实现 | 过渡期 |
| 月分区 JSONL.gz | 好 | 一般 | 应用层实现 | 冷归档 |
| SQLite | 好 | 好 | 唯一索引 | 主存储 |
| Parquet + DuckDB | 好 | 好 | 另行实现 | 将来大规模研究 |
| PostgreSQL | 好 | 好 | 好 | 当前无需引入 |

## 具体改动

### 1.1 建立两张核心表

```sql
CREATE TABLE scans (
    scan_id         INTEGER PRIMARY KEY,
    source          TEXT NOT NULL,
    market_id       TEXT NOT NULL,
    market_raw      TEXT NOT NULL,
    ts              INTEGER NOT NULL,
    received_at     INTEGER,
    imported_at     INTEGER NOT NULL,
    listing_count   INTEGER,
    parsed_count    INTEGER,
    item_count      INTEGER,
    is_full         INTEGER NOT NULL,
    quality         TEXT NOT NULL,
    content_hash    TEXT,
    build           TEXT,
    algo_version    INTEGER NOT NULL DEFAULT 1,

    UNIQUE(source, market_id, ts)
);

CREATE TABLE item_prices (
    scan_id       INTEGER NOT NULL,
    item_id       INTEGER NOT NULL,
    n             INTEGER NOT NULL,
    units         INTEGER,
    low           INTEGER NOT NULL,
    p10           INTEGER,
    p25           INTEGER NOT NULL,
    med           INTEGER NOT NULL,
    p75           INTEGER NOT NULL,
    high          INTEGER NOT NULL,

    PRIMARY KEY(scan_id, item_id),
    FOREIGN KEY(scan_id)
        REFERENCES scans(scan_id) ON DELETE CASCADE
) WITHOUT ROWID;

CREATE INDEX idx_scans_market_time
    ON scans(market_id, ts DESC);

CREATE INDEX idx_prices_item_scan
    ON item_prices(item_id, scan_id);
```

价格全部使用整数铜币，时间统一 Unix 秒。

建议启用：

```sql
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA foreign_keys = ON;
PRAGMA busy_timeout = 5000;
```

每个扫描使用独立事务。`scans` 与 `item_prices` 必须同时提交，避免半份数据入库。

### 1.2 修正市场标识

当前至少存在四种市场表示。

```text
CN5 Realm 1 PvP|Alliance|cn
|Alliance|cn
|Neutral|cn
realm|Alliance|mapID
```

增加统一函数：

```python
normalize_market(raw_market, source_context)
```

内部标准格式建议为：

```text
cn|realm_id|Alliance
cn|realm_id|Horde
cn|realm_id|Neutral
```

规则如下：

- 服务器名称缺失时，仅允许通过明确的账号、角色、服务器配置补齐。
- 无法确定服务器的数据标记 `UNKNOWN`，禁止进入正式估值池。
- `mapID` 单独保存为观测信息。
- 不同市场只在有明确共享市场证据时合并。
- 保留 `market_raw`，便于将来修正映射。

尤其不能直接把 `|Alliance|cn` 当成任意服务器的联盟市场。

### 1.3 修改归档流程

当前：

```python
scans = list(iter_scan_blocks(args.src))
targets = scans if args.all else scans[-1:]
```

这里既存在额外内存开销，也假设最后一个元素就是时间最新的扫描。

建议改为：

```python
for scan in iter_scan_blocks(src):
    meta = extract_metadata(scan)

    if already_imported(meta):
        continue

    rec = aggregate(scan)
    quality = validate_scan(scan, rec)

    with db:
        insert_scan(meta, quality)
        insert_prices(rec)
```

默认归档所有尚未导入的 scan，取消依赖数组顺序的 `scans[-1:]`。

`already_imported()` 应放在 `parse_data()` 前面，避免重复拆分几十万挂单。

另建议修复 `iter_scan_blocks()` 的嵌套深度处理。目前 `depth == 0` 分支没有实际处理首次进入子表的情况，未来 GUGU 数据结构变化时可能提前结束元素。

### 1.4 增加完整性检查

建议将快照分成 `GOOD / SUSPECT / REJECTED / LEGACY` 四类。

| 检查项 | 初始规则 |
|---|---|
| `full` | 明确为 false 的快照不得进入全量估值 |
| 时间 | 拒绝非法时间、明显未来时间 |
| 价格 | `0 < low ≤ p25 ≤ med ≤ p75 ≤ high` |
| 挂单数量 | 与同市场最近 7 份完整快照中位数比较 |
| 物品覆盖 | 低于历史中位数的 60% 时标记可疑 |
| 解析失败率 | 超过 1% 时标记可疑 |
| 市场 | 无法确认时隔离 |
| 旧历史 | 元数据缺失时标记 `LEGACY` |

`listingCount` 与有效可买断挂单数的统计口径可能不同，先记录差异分布，再决定硬拒绝阈值。不要简单要求二者完全相等。

### 1.5 保留策略

| 数据 | 建议保留 |
|---|---|
| 完整原始扫描数据 | 最近 7 天或最近 10 份，取覆盖更多的范围 |
| SQLite 逐 scan 快照 | 30 天 |
| 每小时聚合 | 90 天 |
| 每日聚合 | 365 天 |
| 月分区压缩 JSONL | 180 天 |
| 实际交易及成本账本 | 长期保留 |
| 异常扫描及失败记录 | 90 天 |

初期数据稀缺时，不主动清除现存 5 份历史。达到足够覆盖后再启用清理。

---

# 2. 公平价引擎

## 结论

**将公平价拆成三个不同含义的价格。**

| 字段 | 含义 | 用途 |
|---|---|---|
| `book_fair` | 历史订单簿合理挂价 | 行情观察 |
| `exit_price` | 保守预计可售价格 | 收益计算 |
| `buy_ceiling` | 考虑成本和风险后的最高买价 | 人工买入审核 |

目前的 `fair` 同时承担了上述三种职责，导致挂单中位价偏高时，买入和卖出定价同时失真。

## 理由

现有算法：

\[
Fair_i=\operatorname{median}(med_{i,1},\ldots,med_{i,k})
\]

它能够抵抗少量极端挂单，却无法解决：

1. 多个扫描持续存在相同的高价滞销单。
2. 相邻扫描高度相关，重复看到同一批挂单。
3. 市场行情已经变化。
4. 最新快照本身参与公平价计算，产生自我影响。
5. 同一 itemID 下存在不同属性、品质或变体。

### 样本中的实际案例

以下单位均为铜。

| itemID | 挂单数 | 最低价 | P25 | 中位价 | P75 | 最高价 | 最低/中位 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 12205 | 251 | 188 | 400 | 916 | 1719 | 46419989 | 20.5% |
| 10592 | 111 | 344 | 637 | 2748 | 7100 | 4211100 | 12.5% |
| 14529 | 42 | 1000 | 5731 | 10350 | 17292 | 4211100 | 9.7% |
| 7457 | 73 | 2511 | 2511 | 8011 | 12500 | 19911 | 31.3% |
| 264143 | 343 | 1 | 25 | 988 | 5000 | 220025 | 0.1% |

其中 `7457` 非常值得关注。

```text
最低价 = 2511
P25    = 2511
中位价 = 8011
```

当前算法认为它存在约 69% 折价，但最低价已经等于 P25，说明低价区可能存在相当多的竞争挂单。即使买下最低价，也未必能以接近中位价的价格卖出。

## 具体改动

### 2.1 按市场和物品分池

修改 `ah_fairprice.fair_prices()`。

```python
# 原来
per_item.setdefault(int(iid_s), []).append((ts, st))

# 建议
key = (market_id, int(iid_s))
per_item.setdefault(key, []).append((ts, st))
```

`latest_ts` 同样改为按市场维护。

```python
latest_by_market[market_id] = max(
    latest_by_market.get(market_id, 0),
    ts,
)
```

装备后续应支持：

```text
market_id + itemID + variant_key
```

如果历史数据缺少随机属性等变体信息，则将此类装备标为低置信度，避免不同属性装备共用定价。

### 2.2 单次扫描使用保守价格锚点

建议初版使用：

\[
A_t=P25_t^{0.7}\times Med_t^{0.3}
\]

对应实现：

```python
anchor = math.exp(
    0.7 * math.log(st["p25"])
    + 0.3 * math.log(st["med"])
)
```

采用几何加权，降低高价长尾对估值的影响。

样本中三件物品的变化：

| itemID | 原中位价 | 新锚点约值 | 最低价/新锚点 |
|---|---:|---:|---:|
| 12205 | 916 | 513 | 36.6% |
| 10592 | 2748 | 988 | 34.8% |
| 7457 | 8011 | 3556 | 70.6% |

`7457` 会自然退出原有的 40% 折价候选。

这套公式属于可以直接上线做影子评估的初始假设，尚未经过成交数据验证。

### 2.3 时间衰减

对同市场历史快照赋予权重：

\[
w_t=
2^{-\frac{age_t}{H}}
\times \min\left(1,\sqrt{\frac{n_t}{30}}\right)
\times q_t
\]

其中：

- \(age_t\) 为快照年龄，单位小时。
- \(H\) 为半衰期。
- \(n_t\) 为有效挂单数。
- \(q_t\) 为数据质量权重。

建议参数：

| 类型 | 半衰期 H | 最大历史窗口 |
|---|---:|---:|
| 高频消耗品 | 24 小时 | 7 天 |
| 普通材料 | 48 小时 | 14 天 |
| 普通装备 | 72 小时 | 21 天 |
| 稀有装备 | 7 天 | 30 天，仅供参考 |

质量权重初值：

```python
QUALITY_WEIGHT = {
    "GOOD": 1.0,
    "LEGACY": 0.5,
    "SUSPECT": 0.0,
    "REJECTED": 0.0,
}
```

同一小时内多份高度相关快照建议先合并，或者限制每小时累计权重，避免密集扫描形成虚假置信度。

### 2.4 跨扫描使用加权分位数

历史估值采用：

\[
BookFair=Q_w(0.5,A_t)
\]

保守退出价采用：

\[
BookExit=Q_w(0.35,A_t)
\]

Python 可直接实现：

```python
def weighted_quantile(values, q):
    pairs = sorted(
        (v, w) for v, w in values if w > 0
    )
    if not pairs:
        return None

    target = sum(w for _, w in pairs) * q
    acc = 0.0

    for value, weight in pairs:
        acc += weight
        if acc >= target:
            return int(value)

    return int(pairs[-1][0])
```

**计算历史参考价时排除当前用于发现候选的那份扫描。**

当独立历史样本达到 8 份以上，可在对数价格上增加 MAD 异常检测。若最新价格连续发生结构性变化，标记 `REGIME_CHANGE`，暂停使用旧历史指导买入。

### 2.5 新鲜度与冷启动

建议计算有效样本量：

\[
N_{\mathrm{eff}}=
\frac{(\sum w_t)^2}{\sum w_t^2}
\]

| 状态 | 条件 | 行为 |
|---|---|---|
| `HIGH` | 有效样本 ≥ 6，覆盖至少 2 天 | 进入正常评估 |
| `MEDIUM` | 有效样本 ≥ 3 | 保守估值，人工复核 |
| `LOW` | 仅 1～2 份历史 | 展示 P25，禁止正式推荐 |
| `STALE` | 最新市场扫描超过 2 小时 | 不生成可执行候选 |
| `EXPIRED` | 最新市场扫描超过 24 小时 | 禁止 WATCH 发布 |

当前 19 天断供时，即使 `latest_is_current=True`，也必须判为 `EXPIRED`。

这是本周最值得立即修复的逻辑之一。

### 2.6 统一 Lua 与 Python 的分位数

目前：

```lua
math.floor((m + 1) * 0.25)
```

与：

```python
round(0.25 * (n - 1))
```

并不等价。

建议统一采用 nearest-rank：

```python
prices[math.ceil(n * p) - 1]
```

```lua
sorted[math.ceil(n * p)]
```

并在扫描元数据中记录 `algo_version`，避免后续跨版本统计时混淆。

---

# 3. 候选风控与成交校准

## 结论

**将候选筛选目标从最大折价改为保守预期净收益，并建立实际成交闭环。**

现有 `ratio ≤ 0.4` 可以继续作为初筛条件，但不能独立决定买入价值。

## 理由

当前 `evaluate()` 中：

```lua
roi = 1 - lowest / med
```

这个变量实际表示相对中位价的折扣率。

例如买入 4G，预计卖出 10G：

- 折扣率为 60%。
- 未计成本的投资收益率为 150%。

建议将现有 `roi` 改名为 `discount`，另行计算真实 ROI，避免后续阈值误用。

### 3.1 建立交易事件账本

现有源码已经提供了三个值得复用的入口：

- `record_purchase()`。
- `sell_one()` / `sell_try()`。
- `mail_take_try()`。

其中邮箱逻辑当前主要识别买入附件，不能直接提供卖方成交价格。

建议增加以下事件类型：

| 事件 | 数据来源 | 可信程度 |
|---|---|---|
| `BUY_CONFIRMED` | 购买成功记录与买方发票 | 高 |
| `POST_CONFIRMED` | 挂单确认与 OWNED | 高 |
| `SALE_CONFIRMED` | 卖方成交发票 | 最高 |
| `EXPIRED` | 到期退回邮件 | 高 |
| `CANCELLED` | 明确取消操作或回执 | 高 |
| `OWNED_DISAPPEARED` | 自有挂单消失 | 待核实 |
| `UNKNOWN` | 无法关联的事件 | 不进入成交训练 |

OWNED 中挂单消失可能对应成交、撤销或过期。必须保留未确认状态，避免把消失全部统计成卖出。

账本至少记录：

```text
event_id
event_ts
market_id
item_id
variant_key
auction_id
event_type
quantity
gross_copper
fee_copper
deposit_copper
net_copper
source
confidence
```

用交易标识、发票信息和时间进行幂等去重。仅以 itemID 和价格去重会误删多笔相同交易。

现有 `db.purchases` 最近 20 笔可以继续作为游戏内工作队列。长期账本通过独立的 `tradeEvents` 保存，离线归档后再清理已确认导出的历史。

### 3.2 用真实成交修正挂单偏差

对每笔确认成交计算：

\[
r_j=
\frac{实际成交单价_j}
{挂单时已知的BookFair_j}
\]

以历史成交比率的加权中位数估计该物品的可兑现比例。

样本不足时向同市场、同品类结果收缩：

\[
\alpha=\frac{n_{\mathrm{sale}}}{n_{\mathrm{sale}}+10}
\]

\[
K_i=\alpha K_{\mathrm{item}}
+(1-\alpha)K_{\mathrm{category}}
\]

最终：

\[
ExitPrice=\min(BookExit,\ BookFair\times K_i)
\]

以 README 的反例为例：

```text
订单簿中位价    28G
实际成交价      2.4G
可兑现比例      8.57%
```

如果多笔成交持续证明该物品的兑现比例只有约 9%，就应显著下调退出价，不能继续把 28G 当成可卖价格。

没有真实成交样本时，标记 `UNCALIBRATED`。可以生成研究候选，但不要赋予高置信度。

### 3.3 流动性与收益模型

增加 48 小时售出概率 \(p\)。

初始可采用 Beta 平滑：

\[
p_{48}=\frac{S+2}{N+4}
\]

其中 \(N\) 为具有完整 48 小时观察窗口的独立库存批次，\(S\) 为其中成功售出的批次。未观察完整的批次暂不参与统计。

同一件装备反复重新挂单不能重复算成多个独立库存样本。

预期净收益：

\[
EV=p_{48}P_{\mathrm{exit}}(1-f)
+(1-p_{48})P_{\mathrm{salvage}}
-C_{\mathrm{buy}}-C_{\mathrm{relist}}
\]

其中：

- \(f\) 为实际市场手续费率。
- \(P_{\mathrm{salvage}}\) 为超期后保守变现价值。
- \(C_{\mathrm{relist}}\) 为预计损失的保证金及其他重挂成本。

手续费和保证金建议使用当前客户端、当前市场实测值，按市场配置。卖方到账金额如果已经扣费，避免重复扣除。

最高买入价：

\[
BuyCeiling=
\frac{
p_{48}P_{\mathrm{exit}}(1-f)
+(1-p_{48})P_{\mathrm{salvage}}
-C_{\mathrm{relist}}
}{1+ROI_{\min}}
\]

初始建议：

```python
MIN_EXPECTED_ROI = 0.30
MIN_EXPECTED_PROFIT_G = 1.0
```

将候选按 `expected_profit × confidence` 排序，避免一铜单长期霸占报告顶部。

### 3.4 买入前风控清单

以下参数建议先用于影子模式。

| 风控项 | 初始值 |
|---|---|
| 单件价格上限 | 20G，沿用现值 |
| 单笔总支出上限 | 20G，包含整组数量 |
| 每日总预算 | 可支配资金的 5%，且不超过 100G |
| 单物品库存敞口 | 可支配资金的 1% |
| 同类商品库存敞口 | 可支配资金的 10% |
| 最低有效挂单数 | 15 |
| 历史独立样本 | ≥3 |
| 最新行情年龄 | ≤2 小时 |
| 估值折扣 | `lowest / exit_price ≤ 0.4` |
| 低价区检查 | `lowest / p25 ≤ 0.7` |
| 极端离散 | `p75 / p25 > 8` 时人工复核 |
| 最低预期净收益 | 1G |
| 最低预期 ROI | 30% |
| 首次出现的异常低价 | 人工复核 |
| 长期未售库存 | 暂停继续新增 |

应建立 `risk_blacklist.json`，至少包含：

- 绑定或无法再交易的物品。
- 不同属性混合且缺少变体标识的装备。
- NPC 存在稳定低价供应的商品。
- 历史高频误报物品。
- 已有较多未售库存的物品。
- 无可靠成交证据的异常高价物品。

特别注意，`BUY.MAX_BUYS = 2` 是每次 reload 生命周期上限，无法代替跨 reload 的每日预算。

另外，`parse_data()` 当前丢弃了 `stack`，建议保留总件数和低价区数量。15 个挂单可能是 15 件，也可能是几千件，流动性含义差异很大。

### 3.5 回测方案

采用按时间滚动的 walk-forward 回测。

```text
第 1～14 天    构建历史估值
第 15 天       生成模拟候选
第 16～17 天   跟踪成交和库存结果

窗口向前移动一天，重复
```

严格限制每个时间点只能访问当时已经存在的数据。

同时比较四组策略：

| 组别 | 估值与风控 |
|---|---|
| A | 当前跨 scan 中位 + 0.4 |
| B | 分市场 + 时间衰减 |
| C | B + P25 保守锚点 + 离散过滤 |
| D | C + 实际成交校准 + 库存风险 |

核心指标：

- 24h、48h、7d 售出率。
- 已实现净利润。
- 每 100G 投入的已实现收益。
- 中位售出耗时。
- 超过 7 天的资金占用比例。
- 每日候选数量及前 20 名命中率。
- 预测退出价与实际成交价的偏差。

历史订单簿可以验证价格变化、候选稳定性和潜在误报，无法单独证明真实成交收益。没有成交标签的回测结果必须与真实交易结果分开报告。

---

# 4. 会话编排可靠性

## 结论

**低侵入首选插件可视状态条，配合会话后 SavedVariables 对账。聊天日志适合作为经过实测确认的辅助信号。**

本目录没有提供 `ah_session.py`，因此这一部分依据 README 描述和 Lua 事件处理代码给出接口设计，未对编排器实现做逐行审查。

## 理由

当前存在三个不同的完成时刻：

```text
服务端数据接收完成
        ↓
Lua 分片解析完成
        ↓
SavedVariables 实际写入磁盘
```

这三个时刻不能合并成一个 `DONE`。

`do_evaluate_parsed()` 更新 `db.lastScan` 时，数据仍然可能只存在游戏内存中。此时桌面归档程序读取文件，可能再次得到旧扫描。

### 4.1 进度信号比较

| 信号 | 实时性 | 可靠性 | 实现成本 | 建议 |
|---|---|---|---|---|
| 插件固定位置状态条 | 高 | 较高 | 低 | 首选 |
| 小区域截图识别 | 高 | 较高 | 中 | 桌面辅助观察 |
| 聊天日志 | 取决于实际写盘 | 待验证 | 低 | 实测后启用 |
| SavedVariables | 低 | 落盘后高 | 低 | 最终对账 |
| 窗口是否响应 | 高 | 只能判断卡死 | 低 | 看门狗 |
| 窗口消息 | 低 | 缺乏业务语义 | 中 | 不建议 |
| 固定等待时间 | 无 | 低 | 最低 | 最终兜底 |

当前 `msg()` 使用：

```lua
DEFAULT_CHAT_FRAME:AddMessage(...)
```

不能仅凭聊天窗口显示了文字，就假定其一定进入 `WoWChatLog.txt`。需要针对实际客户端测试日志记录和刷新延迟。

不建议为此向公共聊天频道发送机器生成的消息。

### 4.2 插件提供明确状态机

建议增加：

```lua
local progress = {
    sessionId = 0,
    state = "IDLE",
    startedAt = 0,
    lastEventAt = 0,
    total = 0,
    parsed = 0,
    valid = 0,
    generation = 0,
    reason = "",
}
```

状态流：

```text
IDLE
  └─ AH_OPEN
       ├─ COOLDOWN
       ├─ CACHE_ONLY
       └─ WAIT_REPLY
            └─ RECEIVING
                 └─ QUIET_WAIT
                      └─ PARSING
                           └─ EVALUATING
                                └─ READY_IN_MEMORY
                                     └─ ARCHIVED
```

其中 `ARCHIVED` 由桌面侧对账确认。

推荐状态更新位置：

| 函数或事件 | 更新字段 |
|---|---|
| `AUCTION_HOUSE_SHOW` | 市场、会话编号 |
| `REPLICATE_ITEM_LIST_UPDATE` | `lastEventAt`、接收数量 |
| `schedule_quiet_eval()` | 静止等待状态 |
| `start_parse()` | 总条数 |
| `step_parse()` | 已解析数、有效条数 |
| `do_evaluate_parsed()` | 完成状态、候选数量 |
| 异常处理分支 | 错误类型 |
| Python 归档成功 | `scan_id`、归档时间 |

状态条示例：

```text
AHD  #184  Alliance
PARSING  372000 / 614238  60.6%
有效 369821    用时 12.8s
```

显示频率限制在每秒 2～4 次即可，无需每处理一条挂单就刷新界面。

### 4.3 修复分片与定时器隐患

当前实现：

```lua
evalTimer = C_Timer.After(QUIET_S, function()
    ...
end)
```

同时存在：

```lua
if evalTimer then evalTimer:Cancel() end
```

如果需要真正可取消的定时器，应改用支持取消的 `C_Timer.NewTimer()`，并在回调中清理句柄。

还建议引入 `generation` 校验，防止上一轮静止等待的回调进入下一轮解析。

现有 `parseState` 与 `evalTimer` 分离的设计应当保留。

另外，目前分片只覆盖了 `parse_lot()`。`evaluate()` 中仍然会集中排序全部物品的价格数组，存在尾段单帧耗时风险。

建议增加：

```text
RECEIVING → PARSING → EVALUATING → READY
```

并对 `evaluate()` 增加分阶段耗时统计。先测量，再决定是否进一步分片。

建议分片预算初值：

```text
最大 4000 条/帧
目标 3～5ms/帧
每 256 条检查一次耗时
```

这样在较慢机器上也能降低单帧卡顿风险。

### 4.4 看门狗与退避

建议采用按状态判断的超时策略。

| 状态 | 初始超时 | 超时行为 |
|---|---:|---|
| 等待 AH 打开 | 10 秒 | 记录未打开，结束本轮 |
| 等待首个数据事件 | 60 秒 | 标记请求结果未知 |
| 接收尾部静止 | 8 秒 | 沿用现值 |
| 解析进度停滞 | 30 秒 | 标记 `STALLED` |
| 评估阶段 | 30 秒 | 标记异常耗时 |
| 整体会话 | 300 秒 | 停止本轮观察并告警 |

这些是初始保护阈值，积累至少 20 次会话后改为基于 P95/P99 的动态阈值。

重试分两类：

- **文件读取、截图和观察重试**：允许短暂退避，例如 1、2、4 秒。
- **全量扫描请求**：结果未知时按可能已经消耗 CD 处理，不在本轮重复请求。

保留 README 的单次交互原则。前台丢失、用户接管、状态不明时停止后续输入，尤其不要盲目发送 ESC。

`AHInteract.auto_bind()` 也建议在 `SetBinding` 后使用 `GetBindingAction()` 回读确认。`pcall()` 成功只表示调用没有抛错。

---

# 5. 快照 CD 抢占

## 结论

**本周直接指定 GUGU 为唯一全量扫描所有者，AHDriver 进入被动观察模式。**

这是当前性价比最高的架构调整。

## 理由

两端能力对比：

| 能力 | GUGU | 当前 AHDriver |
|---|---|---|
| 全量扫描 | 有 | 有 |
| 完整订单簿保存 | 有 | 无 |
| 历史扫描保存 | 有 | 主要为 `lastScan` |
| 现有 Python 归档支持 | 有 | 无完整归档链 |
| 低价候选实时评估 | 未在本目录验证 | 有 |
| 分片解析 | 未在本目录验证 | 有 |

如果现在让 AHDriver 独占扫描，就必须先完成全量快照持久化、历史留存和归档协议的开发。

而让 GUGU 独占扫描，只需要关闭 AHDriver 的请求入口，保留已有事件观察能力。

## 具体改动

### 5.1 增加扫描角色配置

```lua
local CFG = {
    SCAN_ROLE = "observer",
    ...
}
```

支持三个值：

```text
owner       允许发起扫描
observer    仅接收事件与读取缓存
disabled    不参与扫描
```

在 `begin_scan()` 内集中拦截：

```lua
local function begin_scan()
    if CFG.SCAN_ROLE ~= "owner" then
        return nil, "当前为被动观察模式"
    end

    -- 原请求逻辑
end
```

必须同时处理以下入口：

1. `AUCTION_HOUSE_SHOW` 的自动请求。
2. `/ahd scan` 的手动请求。
3. `begin_scan()` 的最终防线。

当前 `/ahd scan` 分支还缺少和自动入口一致的 CD 限制。将来重新启用 owner 角色时，所有入口都应共用同一套检查。

### 5.2 保留事件消费逻辑

现有代码已经具备：

```lua
schedule_quiet_eval(
    scan and "own_request" or "observed"
)
```

这意味着 AHDriver 已经接近被动消费者架构。

保留：

```text
REPLICATE_ITEM_LIST_UPDATE
    → schedule_quiet_eval("observed")
    → start_parse()
    → step_parse()
    → do_evaluate_parsed()
```

首次联调必须验证目标客户端中 GUGU 发起的全量请求，确实能够被 AHDriver 通过事件与缓存完整观察。

如果不能，就让 AHDriver 只承担状态展示和人工分析，历史数据仍由 GUGU SV 直接归档。

### 5.3 防止缓存被误认为新扫描

当前代码存在一个值得优先修正的问题：

```lua
if reason ~= "open_with_cache" then
    db.scanSeq = db.scanSeq + 1
end
```

这会让 `manual_eval`、部分 `logout` 兜底评估也产生新的数据代数。

建议区分：

```text
snapshotSeq    真正的新快照
evaluationSeq  对已有数据的重新分析
```

`open_with_cache`、`manual_eval`、`logout` 不应仅凭执行了一次评估就刷新快照时间和版本。

同时区分：

```lua
snapshotAt
evaluatedAt
```

否则旧缓存每次重新打开拍卖行都会获得一个新的 `at`，进而影响新鲜度判断。

### 5.4 数据共享方式

优先级建议：

1. 游戏内使用现有共享客户端缓存与事件。
2. 桌面侧从 GUGU SavedVariables 获取完整历史。
3. AHDriver SavedVariables 只保存分析报告、诊断和交易账本。
4. 如双方插件未来需要明确协作，再通过公开的 Lua 接口传递扫描元数据。

不建议：

- 两个插件轮流尝试 `ReplicateItems()`。
- 两个插件各自维护独立的 15 分钟 CD。
- 两个插件写入同一个 SavedVariables 表。
- 游戏运行时直接从外部改写其即将保存的 SV 文件。

### 5.5 验收标准

至少连续完成三个有效扫描周期，检查：

```text
AHD 主动请求次数                    = 0
GUGU 新完整扫描                    ≥ 3
价格史新增成功扫描                  ≥ 3
AHD 收到 observed 事件              有记录
重复归档                           = 0
缓存重评导致 snapshotSeq 增加       = 0
```

若停止 AHD 主动请求后，GUGU 依然持续出现 `request_expired=2001`，则应进一步排查 GUGU 自身请求流程、限流、缓存和版本兼容性，不能继续把全部失败归因于 CD 抢占。

---

# 6. 扫描调度

## 结论

**15 分钟 CD 应视为最小请求间隔。常规采样建议从 60 分钟开始，高峰缩短至 30 分钟，低峰延长至 120 分钟。**

数据进入桌面价格史还依赖 SV 落盘，因此扫描频率与归档频率需要分别管理。

## 理由

扫描间隔越短，相邻快照的重复率通常越高，客户端解析和玩家操作成本也越高。

对于跨日公平价研究，覆盖不同市场时段往往比连续采集大量相似订单簿更有价值。

### 6.1 推荐初始采样计划

以下时间为北京时间的初始研究配置，后续根据实际挂单变化率调整。

| 时段 | 建议间隔 | 目的 |
|---|---:|---|
| 00:00–08:00 | 120～180 分钟 | 低峰基线 |
| 08:00–17:00 | 60～90 分钟 | 日间行情 |
| 17:00–23:00 | 30～45 分钟 | 高峰变化 |
| 23:00–24:00 | 60 分钟 | 收盘观察 |

预计每天约 18～26 份有效快照。

没有必要为了达到采样数打断玩家正常游戏。建议采用玩家在场、拍卖行自然打开时的机会式采样，桌面侧提供下一个建议采样时间和缺口提醒。

### 6.2 CD 与错峰

保留现有：

```lua
local COOLDOWN_S = 16 * 60
```

计划时间可按以下方式计算：

```python
next_due = max(
    last_request_at + 16 * 60,
    last_success_at + desired_interval,
    retry_not_before,
)
```

研究采样时允许计划时间增加 0～120 秒的小幅偏移，减少固定整点造成的采样偏差。

所有者只有一个。其他插件无须再自行计算请求时机。

### 6.3 根据市场变化动态调整

对相邻有效扫描计算：

\[
D_t=\operatorname{median}_i
\left|\log\frac{P25_{i,t}}{P25_{i,t-1}}\right|
\]

仅比较两个扫描都存在且挂单充足的物品。

| 市场变化 | 建议间隔 |
|---|---:|
| \(D_t < 0.02\)，连续 3 次 | 120 分钟 |
| \(0.02 \le D_t < 0.08\) | 60 分钟 |
| \(D_t \ge 0.08\) | 30 分钟 |
| 大量物品突然消失 | 先检查快照完整性 |
| 新市场、无历史 | 60 分钟 |

初期保持固定配置即可。动态调度应在取得至少一周可靠数据后启用。

### 6.4 失败退避

| 失败类型 | 处理策略 |
|---|---|
| 拍卖行未打开 | 本轮结束 |
| 请求是否成功未知 | 至少等待完整 CD |
| 第一次请求超时 | 20 分钟后允许下一轮 |
| 第二次连续失败 | 40 分钟 |
| 第三次连续失败 | 80 分钟 |
| 连续失败 ≥4 次 | 暂停并报告 |
| 解析字段错误 | 暂停该版本的数据入库 |
| SV 尚未更新 | 等待落盘，不触发重新扫描 |

这里最重要的是区分：

```text
扫描失败
扫描成功但未落盘
已落盘但归档失败
已归档但估值失败
```

只有第一种可能需要重新扫描。其余三种都应在对应环节恢复。

### 6.5 玩家时间共享

建议定义三种运行状态：

```text
PLAYING    玩家正常游玩，暂停会话操作
RESEARCH   玩家主动开启行情研究
PAUSED     异常或人工暂停
```

任何时候玩家操作优先。不要主动抢焦点，不要为了归档强制 reload，不要将游戏窗口无响应直接等同于需要重启。

---

# 7. 本周可落地的最小改动集

按性价比排序，共 8 项。

| 优先级 | 改动 | 涉及文件 | 预估工作量 | 验收标准 |
|---|---|---|---:|---|
| P0-1 | 市场隔离、过期熔断、研究模式关闭交易执行 | `ah_fairprice.py`、`AHDriver.lua` | 2～3h | 19 天旧数据生成 0 条可执行候选 |
| P0-2 | GUGU 独占扫描，AHD 被动观察 | `AHDriver.lua` | 1～2h | AHD 主动请求为 0，GUGU 恢复新快照 |
| P0-3 | 修复增量归档与完整性检查 | `ah_price_archive.py` | 3～4h | 重跑零重复、不完整数据隔离 |
| P0-4 | WATCH 发布安全改造 | `ahd_watch_sync.py` | 2～3h | 校验先于写入，支持备份、回滚和过期失效 |
| P1-5 | P25 锚点、时间衰减、有效样本量 | `ah_fairprice.py` | 3～5h | 新旧算法双跑，输出差异报告 |
| P1-6 | 状态条、定时器修复、快照代数修正 | `AHDriver.lua` | 3～5h | 能区分接收、解析、缓存重评和完成 |
| P1-7 | SQLite 最小归档及 JSONL 迁移 | 新增 `ah_price_store.py` | 4～6h | 历史数据一致、事务可回滚 |
| P1-8 | 成交事件账本与初版风控 | `AHDriver.lua`、新增 `ah_trade_archive.py` | 5～8h | 成交、退回、未知事件分离，预算跨会话保留 |

合计约 **23～36 工时**，不含等待真实市场扫描及成交结果的自然时间。

## WATCH 发布需要特别处理

当前 `ahd_watch_sync.py` 在候选为空时：

```python
if not rows:
    print("候选为空：不刷新 WATCH（保留现状）")
    return 0
```

这个行为在行情过期时存在风险。价格引擎即使拒绝生成新候选，旧 WATCH 仍然可能继续生效。

建议给 WATCH 增加元数据：

```lua
WATCH_META = {
    schema = 2,
    market = "...",
    source_ts = 0,
    generated_at = 0,
    expires_at = 0,
    approved = false,
    model_version = "fair_v2",
}
```

并明确区分三种结果：

| 结果 | 处理 |
|---|---|
| 正常扫描，确实没有候选 | 生成有效空表，供审核 |
| 数据过期 | 禁止使用旧 WATCH 进行交易 |
| 解析或估值异常 | 保留原文件供回滚，同时禁止执行 |

`candidate_targets()` 和 `sell_price_for()` 都需要检查 WATCH 有效性。商品白名单通道还需要独立的研究模式总开关，不能只拦截装备 WATCH。

写回顺序建议为：

```text
生成新源码字符串
→ Lua load 语法校验
→ 检查市场与数据有效期
→ 输出差异与摘要
→ owner 审核
→ 时间戳备份
→ 临时文件 + 原子替换
→ 部署前备份
→ 版本及哈希验证
```

---

# 8. 最小验收测试

建议首批增加以下测试，保证这轮重构可以安全回滚。

| 测试 | 期望 |
|---|---|
| 同 itemID、联盟 10G、中立 100G | 分别计算，禁止混算 |
| 两市场最新时间不同 | 各自正确识别最新快照 |
| 19 天前扫描 | 可展示历史，不产生有效 WATCH |
| 单份扫描 | 标记冷启动 |
| 同一 SV 连续归档两次 | 第二次写入 0 条 |
| SV 扫描顺序倒置 | 最新时间识别正确 |
| `full=false` | 不进入正式估值 |
| 样本 `7457` | 保守锚点下退出 40% 折价候选 |
| 样本 `264143` | 极端离散告警 |
| 缓存重复评估 | 不增加快照代数 |
| observer 模式手动 `/ahd scan` | 不请求全量扫描 |
| WATCH 过期 | 不参与后续交易定价 |
| OWNED 挂单消失 | 未确认前不计成交 |
| reload 后再次检查预算 | 已消费预算仍保留 |

---

## 最终建议

如果本周只能完成三件事，我会选择：

1. **恢复数据供给** —— GUGU 独占扫描，AHDriver 被动观察。
2. **阻止错误价格进入决策** —— 分市场、新鲜度熔断、WATCH 有效期。
3. **开始积累真实成交证据** —— 卖方发票、退回记录、库存批次和净成本。

这三件事完成后，公平价优化才具备可靠的输入和可验证的反馈。SQLite、时间衰减和动态调度都可以在此基础上逐步上线。

---

**评审范围说明**：本次为只读架构咨询，没有修改源码、部署插件或触发游戏操作。目录中缺少 `ah_session.py`、`ahd_rescreen.py`、GUGU 完整源码及实际成交账本，因此相关建议属于待现场验证的设计方案。项目验
收脚本也尝试执行过，但当前环境缺少 `pwsh`，Windows PowerShell 又受执行策略限制，未取得验收绿灯。

