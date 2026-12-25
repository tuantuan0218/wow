# IMPROVEMENTS.md — loop 待办（有文件路径+验收标准）

- [x] tperf.bin 清理后 verify-longtask 9/9 复核（iter39-40 多次 PASS）
- [x] b1 停滞观察收口：062 经自愈+重试落满（iter35），未到 stall=30；bucket_status ph 列已可观测
- [x] M3 决策：owner 授权 → 选 3 纯盲操作 → 实锤 console 无人登录 → BLOCKED 等 owner VNC 自登（证据链四处落档，codex 待命）
- [x] bucket_history.csv 已积累 44+ 点（停滞期）；ETA 自动线就位（相邻采样有差值即输出）
- [ ] b1 71/71 或 FINAL_MISMATCH 信号到达 → 照 RUNBOOK_verify.md 执行验收（verify_buckets 四重 + VERIFY_REPORT）
- [ ] b1 合并后（pi-A 通知 VERIFIED_OK）→ 抽查 b1_universe.tar.gz 本地 sha 前缀记录 progress（对照 b1_manifest 71 块）
- [ ] b2/b3/b4 轮转期：每桶首块出现时记录转桶时间点（bucket_history.csv 自动，人工核对转桶顺序 b1→b2→b3→b4）
- [ ] 六桶 FILE-PRESENT 全齐 → 通知 owner 可清艾尔（附 VERIFY_REPORT.md 路径）
