# Air DSH 运行时资产全量上传公开仓（2027-01-01）

## 结果
- 仓库：https://github.com/tuantuan0218/dsh-purge-rc5-backport（PUBLIC）
- 新 commit：**d8c3d1b** `runtime: 艾尔 DSH 运行时资产全量入库`（578 文件，+273674 行）
- 远端实证：gh api refs/heads/main = d8c3d1b2106f6377779b69d23c45364e8088d2f2 ✓
- 同轮早先：eda8d92 + f36a28f 两 commit 已 bundle 中转推上（远端 main 曾=f36a28f）

## runtime/ 目录内容（全部来自 Air ~/.dsh，SSH 只读收集，未改现场）
- plugins/dsh-advisor（评审/顾问 0.8.3，含 operator 权威基线 cordis.patch.yml）
- plugins/dsh-client-auto-continue（自动续跑）
- plugins/dsh-notify-me、dsh-session-path、dsh-think-translate、dshmarket
- plugins/dsh-purge-community（1.7.11 lib 现场快照，比根目录 patched/ 更新）
- bin/dsh-probe-renew（探针续期脚本）
- sop-raw/（KNOWLEDGE.md + SOP 三件套，含内网 IP——公开仓可见即接受，外发需脱敏）
- MANIFEST.md + runtime/README.md（含敏感信息扫描声明）

## 入库前扫描（实证）
模式：github_pat_/ghp_/sk-/AKIA/PRIVATE KEY/Bearer/password=/内网IP。
命中仅：dshmarket 上游示例地址（192.168.1.3/1.5）、webdavPassword UI 占位文案、
log-redaction.js 的脱敏正则本身、sop-raw 内网 IP（已知悉）。无真实凭据。

## 过程要点
- Air IP 本轮=192.168.1.4（又漂；历史 .12→.5→.4）
- Air 出网到 github 不稳：收集脚本 scp 上去跑，tar 包（5.9MB）scp 回 Windows
- Windows push 前先 rebase origin/main（本地曾 behind 2）
- 清理：Windows _extract/ 与 tar 已删；Air /tmp 清理命令两次超时未确认，**待核**（下次到 Air 跑 `rm -rf /tmp/dsh_air_assets* /tmp/collect_air_assets.sh`）

## 2027-01-01 晚：operator 定调「只传插件配置」→ sop-raw 已剔除（历史重写）
- 起因：sop-raw 含生产机免密通道情报（ssh administrator@192.168.1.2 + 2223 反向隧道），公开仓不可接受。
- 处置：git filter-repo --path runtime/sop-raw/ --invert-paths 重写全历史 + README/MANIFEST 同步 + force push。
- 远端实证：main=3d8cd79；重新 clone 验证全历史无 sop-raw、无 administrator@192 残留 ✓
- 仓内仅剩：plugins/（7 插件）+ bin/dsh-probe-renew + README + MANIFEST。
- 残留告知：profile-cordis.patch.yml 里 baseURL 192.168.1.3:7863/3425（Pro 机 API 端点，非凭据），README 已注明，operator 未要求 further 处理。
- 教训：含内网拓扑/凭据情报的文档（SOP/KNOWLEDGE）永远不进公开仓；入库前扫描要包含「攻击路径」语义（免密直连/隧道/中转），不只是 token 模式。

## 下一条具体行动
- 无强制待办。可选：Air /tmp 残件清理核实（rm -rf /tmp/dsh_air_assets* /tmp/collect_air_assets.sh）。