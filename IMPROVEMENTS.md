# IMPROVEMENTS.md — loop 待办（有文件路径+验收标准）

- [x] tperf.bin 清理后 verify-longtask 9/9 复核（iter39-40 多次 PASS）
- [x] b1 停滞观察收口：062 经自愈+重试落满（iter35），未到 stall=30；bucket_status ph 列已可观测
- [x] M3 决策：owner 授权 → 选 3 纯盲操作 → 实锤 console 无人登录 → BLOCKED 等 owner VNC 自登（证据链四处落档，codex 待命）
- [x] bucket_history.csv 已积累 44+ 点（停滞期）；ETA 自动线就位（相邻采样有差值即输出）
- [x] b1 71/71 或 FINAL_MISMATCH 信号到达 → 照 RUNBOOK_verify.md 执行验收（12-25 11:1x b1 VERIFIED_OK，sha256 413b5a735caf1910 == 艾尔基线）
- [x] b1 合并后抽查 sha 入账（同上条，progress 12-25 11:1x）
- [x] b2/b3/b4 转桶时间点记录（bucket_history.csv + 事故账）
- [x] 六桶 FILE-PRESENT 全齐 → 通知 owner 可清艾尔（12-26 08:2x U 盘全量 6/6 sha 全对 F:\buckets\manifest.sha256；18:4x U 盘已弹出）
- [ ] tests/test_verify_buckets.py：为 tools/airbak/verify_buckets.py 的 verdict 判定（ok_size+ok_sha+ok_tar+ok_static 全过才 PASS，缺一即 FAIL）与 EXPECTED 静态字节表写单测（含 FAIL 分支）；验收：pytest tests/test_verify_buckets.py -q 全绿
- [ ] tests/test_air_ssh.py：为 tools/air_ssh.py 写单测（monkeypatch 外部调用，验远端命令透传+退出码透传）；验收：pytest tests/test_air_ssh.py -q 全绿
- [ ] tools/check-loop.ps1：SCORE 门（设 $env:PYTHONUTF8='1' 后跑 pytest tests -q、python tools\preflight.py、pwsh -File tools\verify-longtask.ps1，三绿 exit 0 并打一行 "SCORE: n"）；验收：pwsh -File tools\check-loop.ps1 退出 0
