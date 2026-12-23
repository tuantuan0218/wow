
## 2026-12-24 07:1x 艾尔全链实测验收（owner 令：都测试完都能跑）
- 四件套真推理全绿：claude CLAUDE_OK / codex CODEX_OK / qwen QWEN_OK / omp OMP_OK（全部经 tuan 公网网关 tuan.covland.com）
- codex 修复：缺 TUAN_API_KEY env → key 自 Mac 本地 pi models.json 写 ~/.zshenv(600)，真跑通过（587 tokens）
- git 鉴权 ✅ ls-remote HTTP/1.1 取到 HEAD（a38d3734）
- Orca 1.4.319/CLI 1.4.316 + runtime 6768=200；pi 0.73.1、Python 3.14.6、sop-md 0.3.13、node 22.16
- 结论：艾尔设施与 WIN 对齐完成，四件套无需账号登录即真跑（tuan 网关承载）

## 2026-12-24 07:3x 三机 SSH 互信网格（owner 令：我进他/他进我全配好）
- 6 向实测全绿：WIN↔Air、WIN↔MBP、Air↔MBP（BatchMode 密钥免密）
- WIN sshd：Running/Automatic，0.0.0.0:22，OpenSSH Server Installed，administrators_authorized_keys 10 key（含 .10/.12 主机键）
- 本次新增：Air authorized_keys +MBP 公钥（3→4 行）、MBP +Air 公钥（9→10 行），双端 chmod 600
- Mac 互信修复后实测：MBP_IN_FROM_AIR_OK / AIR_IN_FROM_MBP_OK
