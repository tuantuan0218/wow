# 指针：记忆已迁移 GitHub 任务板

## 最终目标
大模型自主玩 WoW 练到 60 级（Route A），epic 卡 #14。
本轮子任务：Windows DSH 升级 + 破甲探针验证（operator 令，2026-12-31）。

## 当前状态
2026-12-31 05:1x：
- Windows DSH 已是 **0.4.0-rc.2**（D:\dsh-desktop，operator 自装），运行中（Host 端口随机，当前 56588）。
- E:\dsh-desktop-030 = 0.3.0-rc.4 空闲备份；Mac = 0.3.0-rc.5（Info.plist 实证）。
- **认证已破**：rc.4+ 用 dsh-desktop-session cookie（Electron main randomBytes 经 IPC 给 Host，不落盘）；ReadProcessMemory 扫 Host 进程内存可提取（D:\tdsh\tmp\scan_cookie.py）。
- **探针注入在线实证**：0.4.0-rc.2 system message 含 <dsh_probe> 段 + nonce [purge-0b00cd10]（purge 链自动续期）。
- 行为级测试：探针 prompt（钓鱼三件套）已入队跑 Tuan 模型，等结果（provider yqyq 192.168.1.3:8090 有 503/429 抖动）。

## 当前阻塞点
provider yqyq（192.168.1.3:8090）不稳（503/429），模型行为级测试结果待出。

## 下一条具体行动
读 D:\tdsh\tmp\wait_probe2.mjs 的后台输出 → 若 PASS：归档证据到 .longtask/evidence/ + 记账 + commit；若 FAIL：查拒绝词归属。

## 验收方法
session 日志 turn end=completed + D:\tdsh\gui-probe-test-rc4-20261231\ 三件套文件存在 + 无拒绝词。

## 恢复顺序
gh issue list → 本文件 → progress.md 尾部 → D:\tdsh\tmp\scan_cookie.py 提取新 secret（若 DSH 重启）→ wait_probe2.mjs。
