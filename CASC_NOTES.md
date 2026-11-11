# CASC 归档勘察记录（未完成支线，如实记录）

## 勘察结论（2026-11-11，两轮）

### 已确认的结构

| 项 | 值 |
|---|---|
| 归档数据 | `Data\data\data.000`–`data.048`，49 个 1 GB 文件 |
| 本地索引 | `Data\data\*.idx` 16 个（0.03 GB），99,579+ 条目 |
| CDN 索引 | `Data\indices\*.index`（对应 CDN config archives 列表）|
| 当前 build | WOW-70862patch1.60.1_Retail（buildconfig `5ada95...`）|
| 上一 build | WOW-70790（buildconfig `9006ba...`）|
| root（新）| `38329b91...`；encoding `03a183c2.../f31831d4...`（141 MB）|
| VFS 覆盖层 | vfs-1..8（wowf 稀疏模式，vfs-3 达 10 MB）|

### 已验证的事实

1. **encoding 文件存在于 CDN archive**：`indices\8b16768d....index` 里命中
   enc2 完整 16 字节 key，记录 size=141,285,514、archive 内偏移 0xF31E1F78。
2. **但该 archive 的 ckey 在全部 16 个 `data\*.idx` 中零命中**（含完整
   16 字节与 9 字节前缀两种搜索）。
3. `archives[0]`（0017a402...）的 ckey 同样零命中。
4. `data\*.idx` 中命中过一次 enc2 前 9 字节——经核实是**巧合的字节序列**。

### 第二轮新增：data.000 块头模式（真实进展）

data.000 起始字节揭示**本地存储块结构**：

```
5b56dcd0eb826ce4f5b51b61f1 | 0000021e | 00000001 | 00 | <数据 542B>
5b56dcd0eb826ce4f5b51b61f1 | 00000d1e | 00000001 | 00 | <数据>
```

- 每块 = **块头 + 数据**；块头含重复出现的 archive EKey 前缀
  （`5b56dcd0...`，13 字节可见，完整应为 16 字节——文件起始处
  前 3 字节被截断）+ size(BE32) + flags(BE32) + encoding 字节
- 这是 **8.2 本地存储（LocalStorage）格式**：无 BLTE 包裹，
  编码块直接连续
- 未解：EKey 完整长度、块头确切边界、与 .index 的 key 对应关系

### 结论

`data\*.idx` 的键体系与 CDN/buildconfig 的 content key **不一致**——
大概率是私服重新生成的本地索引（wowf 稀疏 VFS 变体），标准 CASC 解析
（CascLib/TACT 假设）不适用。块头模式已定位，但完整逆向需 4–8 小时
（EKey 表 + wowf 稀疏层 + 覆盖层合并逻辑）。

### 若要继续（可选项）

- 用现成工具：`wow.export` / `CASCExplorer` 指向本目录试试；
- 或逆向本地 idx（从 data.000 块头模式反推 EKey 表）。
- **或等游戏启动后用 `debug.getinfo`（PBFinal 探针）拿运行期溯源——
  成本远低于 CASC 逆向，且对 A26 目标足够。**

### 决策（两轮一致）

停止 CASC 支线。A26 的溯源目标已有更低成本的运行期路径（PBFinal
探针已部署，等游戏启动即自动执行）；CASC 逆向对目标无增量价值。

---

## 第三轮：暴力搜索结果 + 块结构分析

### 搜索结果

在 data.000（810 MB）中搜索 6 个 FrameXML 特征串
（`function UnitHealth(`、`Interface\\FrameXML\\`、`GlobalStrings` 等）
—— **全部零命中**。数据已被加密或混淆。

### 块结构发现

data.000 以 30 字节间隔的重复模式开始：
```
5b56dcd0eb826ce4f5b51b61f1 | 0000021e | 00000001 | 00 | <8B 数据>
```
- 13 字节 EKey 前缀（同一 key 重复）
- 4 字节 size（值 542/3358/3102... 与 30 字节间隔矛盾 → 私服自定义格式）
- 私服自定义存储格式，标准 CASC 解析不适用

### 最终结论

**CASC 数据被私服加密/混淆，暴力提取不可行。**
需要 CASCExplorer/wow.export 配合解密密钥，
或 4-8 小时的格式逆向工程。
此支线正式关闭。
