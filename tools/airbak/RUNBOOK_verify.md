# 验收 Runbook（六桶 chain3 完成后执行，owner 可清艾尔依据）

> b1 期望清单：tools/airbak/b1_manifest.txt（70×100663296B + 末块 b1_071.bin=54538927B，共 71 块）。
> b2/b3/b4 期望清单：tools/airbak/b2b3b4_manifest.txt（b2=112满+471153B/113块；b3=82满+28456474B/83块；b4=143满+68010220B/144块）。
> READY-TO-MERGE 前先 diff 实际块列表（pwsh -File tools\airbak\bucket_status.ps1 看 b1 行 + Get-ChildItem chunks\B1）。

> 触发条件：π-A 通知「71/71 + VERIFIED_OK」或「FINAL_MISMATCH」。
> 前置：本 runbook 只在链空闲（bucket_status 显示六桶无 TRANSFERRING 中最新块 <10min）时执行。

## 0. 快速体检
```powershell
pwsh -File tools\airbak\bucket_status.ps1   # 六桶 done-file=Y 或 READY-TO-MERGE；watcher-ok
pwsh -File tools\airbak\preverify_local.ps1 # 本地预检：尺寸/sha256/tar 全读（零 ssh，先抓盘上问题）
```

## 1. 正式验收（主路径）
```powershell
python tools\airbak\verify_buckets.py
```
- 判定：输出 `总判定: ALL_PASS ✅ 可以清艾尔` + 生成 `J:\AirBackup\b20261223\VERIFY_REPORT.md`
- PASS 需四重全过：远端字节/远端 sha256/静态字节/tar -tzf 全读
- 注意：脚本会 ssh 艾尔拉基线（此刻 π-A 盯守可暂停探测，避免抢带宽——先 orchestration 知会）

## 2. 若某桶 FAIL（决策树）
> 链行为注意（airbak_chain3.sh 实读）：某块 5 试全败 → GIVEUP → **该桶带病继续下一桶**
> （b2 块在 b1 未满 71 时出现 = b1 GIVEUP 信号）；VERIFIED_OK 后链会 **删 J: chunks\B桶目录** 并落整桶文件。

1. `缺失` → 回 π-A 查链日志，该桶重推（勿手动造）
2. 字节对但 `sha✗` → 桶内零壳/坏块：跑
   `pwsh -File tools\airbak\salvage_merge.ps1 -Bucket <bN> -DryRun` → 看 chunks 数+esha；
   再去 -DryRun 实跑（CHAIN_ACTIVE 会拦在写桶，链空闲即可）
3. `SALVAGE_VERIFIED_OK` → 该桶过；`SALVAGE_MISMATCH` → 块级坏，回 π-A 定位坏块重推该块
4. 老六项 sha256 复扫：verify_buckets 已含全部六桶 sha，另跑 J: 盘 SMART/读全盘抽查可选

## 3. 全过后收尾
- progress.md 记验收结果 + VERIFY_REPORT 路径
- current.md ①线标完成；通知 owner：**艾尔可清**（清前再快照一次 .air_backup_staging 清单）
- git commit；vault 交接文档（I:\Obsidian\vaults\第二大脑\02-Projects\wow-*.md）同步

## 4. 铁律
- 不在艾尔侧 touch/改 staging（除 salvage 成功后的 touch done，脚本内置）
- 验收期间禁止 Battle.net/WoW 下载（与 codex 约定延续到验收完）
