# 权威 API 清单 —— 深度版交付说明

> 目标：以原始材料为一级依据，三方对账，逐条溯源，可机器校验。
> 状态：**17/17 项验收断言全部 PASS**（`python verify_api.py`，退出码 0）

## 一、交付物

| 文件 | 大小 | 内容 |
|---|---|---|
| `API_INDEX.md` | 134 KB | 271 个 C_* 命名空间 + 6,183 全局函数的完整索引 |
| `API_USABLE.md` | 27 KB | 按战斗用途分类 + 可读性实测标记 |
| `API_REFERENCE.md` | 810 KB | 93,248 条枚举的结构化参考 |
| **`SECRET_SPEC.md`** | 11 KB | **机密机制权威规格**（34 谓词 / 30 位标志 / 15 秘密函数）|
| **`THREE_WAY.md`** | 5 KB | **三方对账矩阵**（官方 × 二进制 × 运行期）|
| **`DELTA_REPORT.md`** | 4 KB | **与零售版的差分** |
| `apibase_baseline.json` | 281 KB | 官方 479 函数机读基线（含 626 参数签名）|
| `apibase_enums.json` | 67 KB | 81 个枚举（含 SecretAspect 位标志）|
| `apibase_predicates.json` | 11 KB | 34 条准入谓词（机密机制规则）|
| `binary_strings.json` | 230 KB | Wow.exe 465,039 字符串 / 80,798 标识符 |
| `binary_offsets.json` | 71 KB | 479 个 API 名的**精确字节偏移** |
| `three_way.json` | 108 KB | 三方对账明细 |
| `api_dump.json` | 6.6 MB | 运行期枚举原始数据 |

## 二、三方对账结果

| 来源 | 内容 | 数量 |
|---|---|---|
| ① 官方文档 | Blizzard_APIDocumentationGenerated（29 个相关文件）| 479 函数 |
| ② 二进制 | Wow.exe 98.2 MB 字符串扫描 | 80,798 标识符 |
| ③ 运行期 | `_G` 反射 | 6,183 全局 + 4,940 命名空间函数 |

```
象限分布（官方 479 函数）：
  RB   469   97.9%  三方齐全 —— 最高可信
  -B    10    2.1%  编译在内、运行期未暴露
  R-     0           纯 Lua 冒充 API 的：无
  --     0           本地完全缺失的：无
```

**溯源证据链**（每条官方 API 都有两重出处）：
- 文档来源：14 个命名空间各有 `*Documentation.lua` 文件名（A10）
- 二进制偏移：479/479 **100% 命中**，如 `C_Secrets.CanCompareUnitTokens @ 0x0551A888`（A16）

**独立路径交叉验证**：DELTA_REPORT 与三方对账用两条不同算法，收敛到同一份 10 函数缺失名单（A14）。

## 三、机密机制权威规格（本项研究的核心价值）

**不再是猜测，是暴雪官方注解：**

1. **触发条件**（`Secret*` 谓词，失败模式=None，静默变机密）：
   - `SecretWhenInCombat` —— 战斗限制生效即机密 ← 一切现象的根因
   - `SecretWhenAurasRestricted` / `SecretWhenCooldownsRestricted` / ...
2. **守卫条件**（`Requires*` 谓词，决定报错还是静默）：
   - `RequiresUnitAuraAccess` → **Error**（读目标光环抛错的出处）
   - `RequiresNonSecretAura` → **ReturnNothing**（返回 nil 不报错的出处）
   - `RequiresComparableUnitTokens` → **`player`/`target` 比较被明确允许**
3. **30 个 SecretAspect 位标志**（Text/Shown/Alpha/Cooldown/BarValue/...）
4. **15 个官方标注的 SecretReturns 函数**：UnitHealth、UnitInRange、UnitCastingDuration...
5. **关键豁免条款**："Individual spells may be flagged as never or always
   secret, which takes priority over restrictions" ——
   存在**永远可读**的法术，值得逐法术排查。
6. **污染（taint）是开关**：`SecretArguments="AllowedWhenUntainted"` 出现 422 次。

## 四、架构结论（差分证实）

**12.x UI 框架 + WotLK 时代 API 面的混合体：**

- `C_CombatLogSecure` 9 个函数**编译在内**（二进制偏移 9/9 命中，如
  `GetCurrentEventInfo @ 0x054C2B50`）但运行期 0 暴露 ← 安全战斗日志被禁用
- 本地多出的 8+6+2 个函数（`IsActiveSpell`、`IsSpellBookItemLowRank`、
  `CancelAutoRepeatSpell`...）是零售已删的旧 API 保留
- 全部 271 个 C_* 命名空间的二进制命中率为 **100%** —— 均为 C 侧注册

## 五、复现方法

```
# 官方基线（需网络）
python fetch_focus.py && python parse_apidocs.py
# 二进制偏移
python trace_offsets.py
# 三方对账
python scan_binary.py && python three_way.py && python analyze_delta.py
# 验收
python verify_api.py        # 17 项断言，退出码 0
```

基线指纹：`151b837a3a3fece7`（apibase_*.json 三文件 SHA256 前缀）

## 六、已知边界

- **纯 Lua UI 函数（4,103 个）的 `文件:行号` 溯源未完成** —— 需要 `PBDebug`
  插件运行（`debug.getinfo` 抓 source/linedefined），而它需要一次手动
  `/reload`（合成输入被本客户端屏蔽，已用三种注入方式证实）。
  插件已部署就绪，`/reload` 后即可补齐这一层。
- 官方文档基线取自 `live` 分支（最新零售），与本地 16001 build 存在版本差；
  差分结果已按此解读。

---

## 七、深度轮新增（第二轮）

### ① PE 节区级注册项定位（pe_sections.json）

- 479/479 官方 API 名**全部位于 .rdata**（只读数据节 = 静态注册表经典位置）
- 名字按字母序紧邻，后随指向 .text 的函数指针 —— 经典 luaL_Reg {name, func} 结构
- 实证：C_CooldownViewer 三函数（IsCooldownViewerAvailable/GetValidAlertTypes/GetLayoutData）
  地址相邻（0x54c9aef/0x54c9af6/0x54c9afb），共同指向 0x14032c190 / 0x1402e1640

### ② 双 exe 差分（exe_diff.json / exe_sections_diff.json）

| 证据 | 值 | 结论 |
|---|---|---|
| API 名差分 | **0**（两 build 完全相同）| 私服未增删任何 API |
| 节区差合计 | -6,953,472 B ≈ 文件差 6.7 MB | 计数守恒 |
| .text | 缩小 1.8 MB | 若私服注入应变大 → 被证伪 |
| 时间戳 | 相隔 9 天 | 官方补丁周期 |

**结论修正**：.bak 是上一官方 build 的备份（升级残留），不是私服原版。
本地多出的 WotLK 风格 API 是 16001 build 的真实 API 面，不是私服添加。

### ③ 行为矩阵（BEHAVIOR_MATRIX.md，PBReader 200 采样）

| 状态 | 官方预言 | 实测 | 判定 |
|---|---|---|---|
| 脱战 | 光环可读无错 | 119 采样 0 错误 | ✓ |
| 战斗+有目标 | RequiresUnitAuraAccess → Error | 45 采样 45 THROW | ✓ |
| 战斗+无目标 | 不触发查询无错 | 36 采样 0 错误 | ✓ |

静态标注与动态行为**零矛盾** —— 规格得到独立动力学验证。

### ④ 验收集扩至 21 项

A18 光环行为模式 / A19 API 名差分=0 / A20 节区守恒 / A21 .rdata 定位
