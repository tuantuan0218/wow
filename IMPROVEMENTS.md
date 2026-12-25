# IMPROVEMENTS.md — loop 待办（有文件路径+验收标准）

- [x] M1 验收预备：verify_buckets.py 已加 EXPECTED 静态字节数第三重校验（b0-b4 与 current.md 一致，py_compile 过）
- [x] salvage_merge.ps1 增加自动防呆：CHAIN_ACTIVE 守卫（最新块<10min 禁合并，-Force 可越过）+ STATIC_SIZE_MISMATCH 静态字节校验；干跑 -DryRun -Force 绿（b1 62 块+esha 提取），exit 0/3 语义正确
- [ ] tperf.bin 清理后确认 verify-longtask 仍 9/9（tools/verify-longtask.ps1；exit=0）
- [x] b1 合并预演 → 升级为 tools/airbak/bucket_status.ps1 本地零ssh六桶看板（chunks/字节/覆盖率/停滞告警/READY-TO-MERGE 判定），实测输出正确（b1 86.5% TRANSFERRING）
- [ ] 观察 b1 停滞：061 后 ~18min 无新满块（b1_062 0B 占位中），π-A 看守 stall 5 临界；若 stall≥30 触发自愈则不用管，>40min 无新块再 orchestration 提醒 π-A
- [x] 验收 Runbook 落盘 tools/airbak/RUNBOOK_verify.md（四重判定+FINAL_MISMATCH决策树+收尾清单），71/71 信号到达即照本执行
- [x] codex/omp 分工回执均已记录 progress.md（codex=msg_508ac252 盲操作实验中；omp=msg_a8da2dca 接产线+Lumine2+tests）
- [x] 等 codex 盲操作实验结论 → 已回填 M3=BLOCKED 于硬件层（iter34, commit 534c833/82bdf23）
- [ ] M3 等 owner 三选一（开盖/外接屏/接受纯盲操作）——外部依赖，loop 只记不催
- [ ] b1 71/71 或 FINAL_MISMATCH 信号到达 → 照 RUNBOOK_verify.md 执行验收
- [ ] bucket_history.csv 采样积累后（≥30 点）算 b1 填充速率/ETA 回写 current.md
