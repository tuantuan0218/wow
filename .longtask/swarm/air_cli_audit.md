# 蜂群-G5：艾尔（192.168.1.12，Mac）CLI 账号/路由审计

- 日期：2026-12-27
- 执行：本机 tools/air_ssh.py，全程只读探针 + 零改动（所有 CLI 已合规）
- 网络冻结令：遵守，仅 curl 只读探针；key 明文未出现在任何输出

## 1. CLI 盘点（~/.local/bin）

| CLI | 版本 | 备注 |
|---|---|---|
| claude | 2.1.358 (Claude Code) | symlink → @anthropic-ai/claude-code |
| codex | codex-cli 0.180.0 | 非交互 PATH 需含 node（zshrc 已 source env） |
| dsh | 0.2.0-rc.2 | @deepseek-ai/dsh；dshh 包装器 = dsh --profile headless |
| pi | 0.73.1 | @mariozechner/pi-coding-agent（omp 同体） |
| qwen | 0.31.0 | @qwen-code/qwen-code |
| node | v22.23.2 | |
| pnpm | （corepack 链） | |
| uv / maturin / orca / sop-md | 存在 | 非 LLM CLI |

## 2. 各 CLI 路由配置（改前即合规）

| CLI | 配置文件 | provider/baseURL | model | 判定 |
|---|---|---|---|---|
| claude | ~/.claude/settings.json `env` | ANTHROPIC_BASE_URL=http://tuan.covland.com | ANTHROPIC_MODEL=Tuan | ✅ Tuan |
| codex | ~/.codex/config.toml | model_providers.tuan base_url=http://tuan.covland.com/v1（env_key=TUAN_API_KEY） | model="Tuan" | ✅ Tuan |
| qwen | ~/.qwen/settings.json | modelProviders.openai[*].baseUrl=http://tuan.covland.com/v1 | model.name="Tuan" | ✅ Tuan |
| pi | ~/.pi/agent/models.json | providers.tuan.baseUrl=http://tuan.covland.com/v1 | models[0].id="Tuan" | ✅ Tuan |
| dsh | ~/.dsh/profiles/headless/cordis.patch.yml | provider a → http://192.168.1.3:3425/v1（apiKeyEnv=A_API_KEY） | group/fastest-first | ✅ 最快优先 |

## 3. 端点探针（从艾尔 curl，只读）

| 端点 | 无 key | 带 key（credentials refs 注入，不回显） | 结论 |
|---|---|---|---|
| http://192.168.1.3:3425/v1/models | 401 | **200**（A_API_KEY = MAGPIE_API_KEY 同值 sk-ma***ffc8） | ✅ 活（magpie 网关，WIN 侧 192.168.1.3） |
| http://192.168.1.3:3425/v1/chat/completions (model=group/fastest-first) | — | **200**，回复 "ok"，reasoning 正常 | ✅ 可用 |
| http://192.168.1.3:8090/v1/models | 401 | **401**（A_API_KEY 与 MAGPIE_API_KEY 均拒） | ⚠️ 活但现持 key 无效（key 域不匹配；8090 需专属 key） |
| https://tuan.covland.com/v1/models | 401 | —（chat 直测通过） | ✅ 活 |
| https://tuan.covland.com/v1/chat/completions (model=Tuan) | — | **200**，实际后端 model=deepseek-v4.1-flash | ✅ 可用 |

- dsh credentials（~/.dsh/.credentials.yaml）refs 可用 key：A_API_KEY、AIO_API_KEY、BAQI2_API_KEY、BQ_API_KEY、GPT_API_KEY、MAGPIE_API_KEY、WB_API_KEY、YQYQ_API_KEY（均仅脱敏展示）。
- YQYQ_API_KEY（sk-d7***0e21）= claude/codex/qwen/pi 正在用的 tuan.covland key，验证有效。

## 4. 改动清单

**无改动。** 五个 agent CLI（claude/codex/qwen/pi/dsh）在审计时点已全部路由到「最快优先 group/fastest-first 或 Tuan」，符合 G5 目标，未做任何写操作（无 .bak 生成）。

既有历史备份（非本次产生）：~/.claude/settings.json.bak、~/.codex/config.toml.bak、~/.local/bin/env.bak-tuan-20261224-0606。

## 5. 账号状态全绿表

| CLI | 账号/key | 端点 | 模型路由 | 探针 | 状态 |
|---|---|---|---|---|---|
| claude | YQYQ（tuan） | tuan.covland.com | Tuan | 200 | 🟢 |
| codex | TUAN_API_KEY（tuan） | tuan.covland.com/v1 | Tuan | 200 | 🟢 |
| qwen | OPENAI_API_KEY（tuan） | tuan.covland.com/v1 | Tuan | 200 | 🟢 |
| pi | 内嵌 tuan key | tuan.covland.com/v1 | Tuan | 200 | 🟢 |
| dsh | A_API_KEY（magpie） | 192.168.1.3:3425/v1 | group/fastest-first | 200 | 🟢 |
| 附：8090 端点 | 现持 key 均拒 | 192.168.1.3:8090/v1 | — | 401 | 🟡 需专属 key（不阻塞 G5） |

VERDICT: PASS
