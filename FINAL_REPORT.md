# API 研究最终报告 —— 四层证据链总集

> 任务：「扒出所有 API」及其三轮深度推进
> 状态：静态研究 100% 完成（21+2 项断言 PASS）；运行期实验 3 项待游戏启动
> 验收入口：`python verify_api.py`（26 项断言）

## 一、证据链总览

| 层 | 来源 | 产出 | 验证 |
|---|---|---|---|
| L1 文档 | Blizzard APIDocumentation（29 文件）| 479 函数 / 626 参数 / 34 谓词 / 81 枚举 | A1–A6 |
| L2 运行期 | `_G` 反射（插件）| 6,183 全局 + 4,940 命名空间函数 | A7 |
| L3 二进制 | Wow.exe 98.2 MB（字符串/偏移/节区）| 100% 偏移溯源 + 80,798 标识符 | A16–A17, A21 |
| L4 差分 | 双 exe（98.2 vs 104.9 MB）| API 名差分 = 0；节区差守恒 | A19–A20 |
| L5 行为 | PBReader 200 采样 | 光环封锁模式与官方预言零矛盾 | A18 |
| L6 签名 | 5,541 条 Usage 消息 | **4,203 函数本 build 真实签名** | A22–A23 |
| L7 实验待跑 | PBFinal 探针（已部署）| GetNextCastSpell + 可比矩阵 + 源码溯源 | A24–A26 |

## 二、核心结论（全部有外部标准支撑）

### 1. API 总量与边界

- 运行期暴露：**6,183 全局函数 + 4,940 命名空间函数**（271 个 C_*）
- 官方文档只覆盖 479；Usage 签名覆盖 **4,203**（本 build 真实契约）
- 三方齐全（文档+二进制+运行期）：**469/479 = 97.9%**

### 2. 机密机制（SECRET_SPEC.md）

- 34 条准入谓词 + 30 个 SecretAspect 位标志
- 触发：`SecretWhenInCombat` 等在战斗/副本/PvP 时把返回值变机密
- 守卫：`RequiresUnitAuraAccess` → Error；`RequiresNonSecretAura` → 静默 nil
- **`player`/`target` 比较被官方明确允许**（唯一可靠通道）
- 关键：`GetSpellCooldown` 的 `isActive`（布尔）可读，`startTime/duration`（数值）是 secret

### 3. 反自动化体系（实测）

- 合成键盘输入（3 种方式）被屏蔽 → 我无法触发游戏内操作
- 插件 `:Click()` → ADDON_ACTION_FORBIDDEN；施法 → ADDON_ACTION_BLOCKED
- `C_RestrictedActions` / `C_Secrets` 是该体系的管理面

### 4. 客户端架构

- **12.x UI 框架 + WotLK 时代 API 面**（Usage 签名与官方差分证实）
- 双 exe 差分 = 0 API 名变化 → `.bak` 是上一官方 build 备份，非私服篡改
- `C_CombatLogSecure` 编译在内但未暴露（偏移 9/9 命中）

### 5. 静态边界（REGISTRY_DEADEND.md）

- API 名字符串不被任何静态可还原机制引用（6 种方法穷举全 0）
- 注册经运行时混淆——静态提取注册表不可行，已如实记录

## 三、决定性发现

```lua
C_AssistedCombat.GetNextCastSpell([checkForVisibleButton]) → spellID
```

暴雪官方「下一步该按什么」查询接口——输出循环问题的官方解法入口。
`C_ActionBar.GetActionAutocast`、`SetSpellAutoCastEnabled` 同样在列。
**待 A24 实测其战斗中行为。**

## 四、可复现命令

```
# 官方基线
python fetch_focus.py && python parse_apidocs.py
# 二进制
python scan_binary.py && python trace_offsets.py && python rip_search.py
# 三方对账 / 差分 / 行为矩阵
python three_way.py && python analyze_delta.py && python parse_reader.py
# Usage 签名
python usage_extract.py && python parse_usage.py && python sig_recon.py
# 验收
python verify_api.py        # 26 项断言
```

## 五、文件清单

| 文档 | 内容 |
|---|---|
| README_API.md | 总入口 |
| SECRET_SPEC.md | 机密机制规格 |
| THREE_WAY.md / SIGNATURE_RECON.md | 对账 |
| DELTA_REPORT.md | 零售差分 |
| BEHAVIOR_MATRIX.md | 行为验证 |
| USAGE_SIGNATURES.md | 4,203 签名 |
| REGISTRY_DEADEND.md / CASC_NOTES.md | 两条死路的如实记录 |

数据：apibase_*.json（基线/枚举/谓词）、binary_*.json（偏移/字符串）、
three_way.json、usage_*.json、api_dump.json（93,248 条枚举）

## 六、剩余工作（唯一）

**启动游戏**（07:40 已关闭）→ PBFinal 自动采样 → A24–A26 出结果 →
A24 通过则启用 PBRotate v9（官方辅助战斗驱动成品）+ press_macro.py。
