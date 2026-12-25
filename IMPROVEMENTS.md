# IMPROVEMENTS.md — loop 待办（有文件路径+验收标准）

- [x] M1 验收预备：verify_buckets.py 已加 EXPECTED 静态字节数第三重校验（b0-b4 与 current.md 一致，py_compile 过）
- [x] salvage_merge.ps1 增加自动防呆：CHAIN_ACTIVE 守卫（最新块<10min 禁合并，-Force 可越过）+ STATIC_SIZE_MISMATCH 静态字节校验；干跑 -DryRun -Force 绿（b1 62 块+esha 提取），exit 0/3 语义正确
- [ ] tperf.bin 清理后确认 verify-longtask 仍 9/9（tools/verify-longtask.ps1；exit=0）
- [ ] b1 合并就绪脚本：71 块齐后一键 copy /b chunks\B1\B_*.bin → b1_universe.tar.gz 的预演（只打命令不执行）
- [ ] 收到 π-A 71/71 或 FINAL_MISMATCH 信号 → 跑 verify_buckets.py（验收=VERIFY_REPORT.md 生成）
- [ ] codex 回信后把不开盖子线进展记 progress.md（.longtask/progress.md）
