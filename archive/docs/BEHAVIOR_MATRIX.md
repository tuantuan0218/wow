# 行为矩阵 —— 静态标注 vs 动态行为（可证伪交叉验证）

> 命题：若机密机制规格（SECRET_SPEC.md）为真，
> 则运行期行为必须呈现以下模式。任何一处不符即可证伪。

## 一、光环封锁的行为模式（PBReader 实测，200 采样）

| 状态 | 官方预言 | 实测 | 判定 |
|---|---|---|---|
| 脱战 | `SecretWhenAurasRestricted` 不触发 → 光环可读 | 119 采样，0 错误 | ✓ 一致 |
| 战斗+有目标 | `RequiresUnitAuraAccess` → **Error** | 45 采样，45 次 THROW | ✓ 一致 |
| 战斗+无目标 | 无 unit token → 不触发 aura 查询 → 无错 | 36 采样，0 错误 | ✓ 一致 |

实测错误文本：`GetAuraDataByIndex(): Auras cannot be accessed when secret while tainted by PBReader` —— 与官方文档 `Auras cannot be accessed when secret` 措辞吻合。

## 二、战斗/脱战状态门（SecretWhenInCombat）

| 断言 | 实测 |
|---|---|
| `UnitAffectingCombat` 返回布尔 | ✓（脱战 false，战斗 true，跨 200 采样无一例外）|
| 数值字段战斗中变机密 | ✓（PBRotate.lua:52 对 startTime 比较抛错，isActive 布尔可读）|

## 三、二进制证据链（PE 级）

- 479/479 官方 API 名位于 **`.rdata` 节区**（只读数据，静态注册表的经典位置）
- 名字按字母序紧邻排列，后随指向 `.text` 的函数指针 —— 经典 `luaL_Reg {name, func}` 注册表结构
- 邻域指针命中样例 3/60（C_CooldownViewer 三函数演示完整指针链）
- 全部 271 个 C_* 命名空间二进制命中率 100%

## 四、双 exe 差分 —— 6.7 MB 之谜的解答

| 节区 | 新版 | 旧版(.bak) | 差 |
|---|---|---|---|
| .text | 70,210,560 | 72,015,360 | -1,804,800 |
| .rdata | 26,686,464 | 27,632,640 | -946,176 |
| .data | 2,351,104 | 6,555,136 | -4,204,032 |
| .pdata | 2,637,312 | 2,635,776 | +1,536 |
| _RDATA | 140,800 | 140,800 | +0 |
| .rsrc | 559,616 | 559,616 | +0 |
| .reloc | 398,336 | 398,336 | +0 |
| **合计** | 102,984,192 | 109,937,664 | -6,953,472 |

| 证据 | 值 | 结论 |
|---|---|---|
| API 名差分 | **0** | 私服未增删任何 API（两 build 相同）|
| 时间戳 | 新 1794004569 vs 旧 1793312317（相隔约 9 天）| 官方补丁周期 |
| .text 变化 | 缩小 1.8 MB | 若私服注入应变大 —— 被证伪 |
| 节区合计差 | -6,953,472 ≈ 文件差 6.7 MB | 计数守恒 |

**修正此前解读**：本地多出的 WotLK 风格 API（`IsActiveSpell`、`IsSpellBookItemLowRank` 等）**不是私服添加**——两个 build 都有，它们是 16001 build 的真实 API 面。

## 五、三方对账（继承自上一轮，口径不变）

- RB（三方齐全）469 / 479 = 97.9%
- -B（编译在内未暴露）10 —— 与差分名单逐个吻合

## 六、可证伪命题清单（本轮新增）

| # | 命题 | 判定 |
|---|---|---|
| P1 | 脱战时 aura API 全部无错 | ✓ |
| P2 | 战斗+有目标时 aura API 必抛 Error | ✓（45/45）|
| P3 | 战斗+无目标不触发 aura Error | ✓ |
| P4 | 错误文本含官方措辞 'Auras cannot be accessed when secret' | ✓ |
| P5 | 官方 15 个 SecretReturns 函数在二进制有注册名 | ✓（479/479）|
| P6 | 双 exe 的 API 名集合相同 | ✓（差分=0）|
| P7 | 节区大小差合计 = 文件大小差 | ✓（-6.95 MB ≈ -6.7 MB）|
