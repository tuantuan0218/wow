# Air 媒体素材清理方案（2026-12-21，待 owner 拍板）

## 0. 现状

| 路径 | 体积 | 备注 |
|---|---|---|
| /System/Volumes/Data | 228G 总 / **剩 21G** | 磁盘告急 |
| ~/Music | 43G | Logic 工程大本营 |
| ~/Desktop | 50G | 创作素材堆积 |
| ~/Downloads | 29G | 其中 ~8G 为 .logicx 工程，另有 8 个 1.5G wav |

目标：**工程瘦身**（删可再生数据）+ **重复/远期素材打包迁 G 盘**（G:/AirArchive/），Air 删原件。

## 1. 三档分类标准

| 档位 | 判据 | 处置 | 谁拍板 |
|---|---|---|---|
| ① 重复 | 同 md5（脚本只对 >5MB 音频做哈希，避免误伤同名不同内容） | 校验通过后删（同一工程内）或迁 G 盘后删（跨目录） | owner 勾选 |
| ② 远期 | mtime > 1 年且非现役工程引用 | `tools/air_archive_to_g.sh` 打包迁 G → sha256 校验 → 删 Air 原件 | owner 勾选 |
| ③ 现役保留 | 近 1 年内改过、或在用工程 Audio Files 引用 | **不动** | — |

## 2. 风险提示（先读再动手）

| 风险 | 说明 | 对策 |
|---|---|---|
| 音频删除不可逆 | .logicx 工程按文件名相对引用 Audio Files 里的 .wav/.aif/.caf；删任何一个，下次打开弹「文件丢失」，轨道静音 | **任何音频都不自动删**，只出报告，owner 手动处理 |
| 工程瘦身≠无损 | 删 Undo 丢撤销历史；删 Freeze Files 需重新冻结 | 只删这两类 + .DS_Store，均在脚本安全档 |
| 打包校验 | SSH 流式传输可能中断 | 脚本中断留 `.part` 且不删远端；sha256 全程校验 |
| G 盘单点 | G 盘也可能坏 | 重要成品建议 G 盘之外再留一份（网盘/另一块盘） |
| 误删 | 脚本路径防呆（拒绝 `/`、`~`、空路径）；`--delete-remote` 默认不开 | 先打包不删，确认能解包后再加开关重跑 |

## 3. 推荐执行顺序

1. **留档**：先 `git add tools/air_logicx_slim.sh tools/air_archive_to_g.sh docs/air_media_cleanup_plan.md && git commit`，清单/manifest 全部进版本库。
2. **dry-run 出全表**（Air 上，零改动）：
   ```bash
   ssh air 'bash -s' < tools/air_logicx_slim.sh > logicx_report_$(date +%m%d).txt
   ```
   报告含：每个工程各部分体积、Undo/Freeze 可释放量、wav top10、疑似重复清单。
3. **owner 勾选**：按报告标注 ①②③ 三档（直接在 txt 上加 `[x]`）。
4. **工程瘦身**：`--apply` 只删安全档（Undo、Freeze Files、.DS_Store），删前自动写
   `~/Documents/logicx_slim_manifest_<ts>.txt`，每行路径+大小+结果。
5. **迁 G 盘**（Windows 侧）：
   ```bash
   bash tools/air_archive_to_g.sh 'Music/远期工程目录'          # 只打包
   # 确认 G:/AirArchive/*.tar.gz 能解包、sha256 在
   bash tools/air_archive_to_g.sh 'Music/远期工程目录' --delete-remote  # 校验过才删
   ```
6. **复检**：`df -h /System/Volumes/Data`，抽查 2-3 个动过的工程在 Logic 里打开无缺文件。

## 4. 预期收益（保守估计）

| 措施 | 预计释放 |
|---|---|
| Undo 历史 + Freeze Files（~8G 工程） | 1–3G |
| Downloads 8 个 1.5G wav 迁 G | ~12G |
| Desktop/Music 远期素材迁 G | 20–40G（按 owner 勾选） |
| **合计** | **30G+，磁盘余量翻倍以上** |

## 5. 边界与责任

- 本方案两个脚本都**不会**自动删任何音频、Bounces、`*.logicx~` 备份（报告但不删）。
- 所有删除动作均有 manifest 或 sha256 留痕，可审计。
- 执行人：owner（Air 端）+ worker（Windows 端迁 G）；每步执行前在本文件追加执行记录。
