# SavedVariables 格式规范 —— 无限私服 (build 16001)

## 概述

WoW 客户端将插件数据以 **Lua 表序列化** 格式写入
`WTF\Account\<account>\SavedVariables\<AddonName>.lua`。

**写入时机**：仅在 `/reload` 或退出游戏时。
**读取方式**：任何外部程序都可直接读文件（纯文本）。
**这是插件向外部输出数据的唯一可行通道。**

## 文件结构

```lua
AddonDB = {
    ["string_key"] = "string_value",
    ["number_key"] = 123,
    ["boolean_key"] = true,
    ["nested_table"] = {
        ["sub_key"] = "value",
        [1] = "array_item",          -- 数字键 = 数组
        [2] = "another_item",
    },
    ["array_table"] = {
        "item1",                      -- 无键 = 数组项
        "item2",
    },
    ["empty_table"] = {
    },
    ["nil_value"] = nil,              -- nil 值不写入（键消失）
}
```

## 语法规则

| 规则 | 示例 |
|---|---|
| 字符串键 | `["key_name"] = ` |
| 数字键 | `[1] = ` 或 `[42] = ` |
| 字符串值 | `"text"` |
| 数字值 | `123` 或 `1.5` |
| 布尔值 | `true` / `false` |
| 嵌套表 | `{ ... }` |
| 空表 | `{ }` |
| nil | **不写入**（键从文件中消失） |
| 逗号分隔 | 每个键值对后加 `,` |
| 最后一个条目 | 可有可无逗号 |

## 编码

- 文件编码：**UTF-8**（无 BOM）
- 中文字符：直接 UTF-8 存储（非转义）
- 特殊字符：`"` 转义为 `\"`，`\` 转义为 `\\`
- 换行符：`\n` 转义为 `\n`

## 落盘时序

```
玩家登录 → 插件加载 → PBFinalDB 在内存中更新
    ↓
玩家执行 /reload 或退出游戏
    ↓
引擎序列化所有 ## SavedVariables 声明的表
    ↓
写入 WTF\Account\<account>\SavedVariables\<Addon>.lua
```

**关键**：内存中的数据在 `/reload` 之前对外部不可见。

## 声明方式

在 .toc 文件中：
```
## SavedVariables: DatabaseName1 DatabaseName2
```

多个插件可共享同一个 SavedVariables 文件名（不推荐）。
每个插件必须有独立的 SavedVariables 名。

## 解析方法（Python）

```python
import re

def parse_saved_variables(path):
    text = open(path, encoding="utf-8").read()
    # 提取所有 "key" = value 对
    entries = re.findall(r'\["([^"]+)"\] = ("[^"]*"|[\w.]+)', text)
    return dict(entries)
```

## 已验证的 SavedVariables 文件

| 文件 | 大小 | 内容 |
|---|---|---|
| PBRotate.lua | 0.7-1.9 KB | 决策历史、统计、宏内容 |
| PBReader.lua | 27.2 KB | aura 探测结果 |
| PBAPI.lua | 5,399 KB | API 枚举数据（93,248 条）|
| PureApiTest.lua | 3.0 KB | C_Secrets 开关值 |
| BagDump.lua | 0.6 KB | 背包快照 |
| !ForeverHub.lua | 137 KB | 错误日志 |

## 注意事项

1. **只在 /reload 或退出时写入** —— 运行中读到的数据可能是旧的
2. **nil 值不写入** —— 如果键从上一版本消失，说明值被设为 nil
3. **表引用不写入** —— 循环引用会导致序列化失败
4. **函数不写入** —— Lua 函数无法序列化
5. **大文件写入耗时** —— 5 MB 的 PBAPI.lua 写入约 1-2 秒
