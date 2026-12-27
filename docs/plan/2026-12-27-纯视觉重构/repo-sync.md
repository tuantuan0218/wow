> STATUS: DESIGN-SNAPSHOT(2026-12-27 · 基于 main@a38d373 · 现役状态以 tools/README.md + .longtask/current.md 为准)
> OWNER: tuantuan0218
> DATE: 2026-12-27

# wow 仓库同步方案 v2 — PRD/方案/验收规则入库设计（2026-12-27 23:1x 修订 · 23:3x 重启后重写）

> 研究员：repo-sync（subagent）。材料：审查工作区 全套（README/tools_README/current.md/三分类审计/清理方案/WARNING/CONTRACT/AGENTS）+ Desktop PRD 草稿（88 行）+ 方案工作区{acceptance,cu-bridge,keymux-unify}.md + 三通道实弹探测（23:0x 实测；23:27 Harness 重启清 /tmp 后基于已读内容重写；23:4x 补 push dry-run 实测，见 §0 末行与 方案工作区dryrun-A.log）。
> v2 要点：①三份现役清单收敛裁决（落到具体文件）；②三通道选择矩阵（clone→Contents API→Git Data API），含 GET-sha/PUT/GET-校验闭环；③STATUS/OWNER/DATE 元数据规范 + 每月对账 + preflight 伪代码；④凭据环境变量化脚本级实现。

---

## 0. 仓库实况（2026-12-27 23:0x 实测）

| 项 | 实测值 | 来源 |
|---|---|---|
| HEAD | `a38d3734`（refs/heads/main） | `git ls-remote`（限速参数版）✅ |
| 可见性/默认分支 | 公开库，`main` | `gh api repos/…` ✅ |
| 权限 | admin/maintain/push 全有 | `gh api .permissions` ✅（重启后 lead 复验一致） |
| 最后推送 | 2026-12-27T04:41Z | repo meta |
| `docs/` 结构 | 平铺 17 件（`主题-日期.md`）+ 2 子目录（huorong/、sio_combat/） | Contents API 列表 ✅ |
| `docs/plan/` | **404，未被占用**，落位安全 | Contents API ✅ |
| 通道 A（clone） | **大包持续失败**：`curl 28 <1000 B/s`（clone_loop 后台重试中）；但 `ls-remote` 带限速参数可过 | 实弹 |
| 通道 A（push 写端点） | **`git push --dry-run` → `SSL connection timeout`（rc=128，23:4x 孤儿仓库实测，零写入）**——github.com smart-http 写通道当前不可达，与 clone 同根因 | 实弹 |
| 通道 B/C（api.github.com） | **可用**，偶发 `TLS handshake timeout`（重试即过）；raw.githubusercontent 时好时坏 | 实弹 |
| 协作者 | q253477676-rgb（write，Issues 任务卡认领制） | docs/双人协作说明.md |

---

## 1. 文档落位方案（目录树 + 命名规范）

**裁决：`docs/plan/2026-12-27-纯视觉重构/` 子目录（6 件）+ 根 README"方案档案区"指针 + current.md 顶部点名。否决根目录三件套（会升格为第 4 处真相，重蹈三清单互斥覆辙）；否决併入现有文件（current.md ≤120 行机检、审计文档是时点快照不可污染）。**

```
docs/plan/2026-12-27-纯视觉重构/
├── README.md          # 索引：一句话定位 + 5 文件清单 + 快照时点 + 基于 main@a38d373
├── PRD.md             # PRD v2 = 只读全面审查（Desktop 草稿脱敏 3 处后入库；C1-C10/D1-D7）
├── vision-arch.md     # 方案一：纯视觉架构（方案侧产出后放入 方案工作区）
├── cu-bridge.md       # 方案二：bridge.ps1 重写规格（PrintWindow+前台判据+扫描码+回执）
├── keymux-unify.md    # 方案三：5 发键方统一接入 keymux（P0）
└── ACCEPTANCE.md      # 验收规则：每条含"验证命令 + 期望退出码"
```

**命名规范**（与 docs/ 现状一致：平铺件带日期、一组方案走子目录）：

1. 方案组目录：`docs/plan/YYYY-MM-DD-<主题>/`——日期在目录名，组内文件名**不带日期**，跨目录定位靠目录日期（避免 6 件日期漂移不一致）。
2. 文件名：规格类大写（PRD.md / ACCEPTANCE.md），方案类小写连字符（vision-arch.md / cu-bridge.md / keymux-unify.md）。
3. 每份文件头部必须带 `STATUS / OWNER / DATE` 元数据（见 §6.1），ACCEPTANCE.md 每条规则必须附验证命令。
4. 单文件 ≤300 行（HANDOFF 240KB 失真教训）；超限拆子目录，不拆就不入库。

---

## 2. 单一真相源裁决：三份现役清单收敛（历史教训的终局处理）

历史现状：三份清单并存互斥——`tools/README.md` 自称"唯一可信现役清单"但停在 11-29（9 Python 实为 12+、AH 整链隐形）；`.longtask/current.md` 是任务快照却含大量组件状态表述；`docs/代码库三分类与包袱清单-20261130.md` 是审计快照却被当现役引用（13 格 vs CONTRACT 12 格 vs Lua 注释 14 格三重打架）。裁决落到文件：

| 文件 | 角色 | 动作 | 引用关系 |
|---|---|---|---|
| `tools/README.md` | **组件现役唯一清单**（保留） | 头部加 `STATUS: ACTIVE`；补 0b-C 五缺口（buffprobe_live、AH 整链 8 件、check_build、恢复链 2 件、"8 Python"改实数）——作为对账行动项登记，不在本次文档入库中顺手改 | 组件活死/启动方式一切以它为准 |
| `.longtask/current.md` | **任务快照唯一活节**（保留） | 不改结构；引用方案只允许顶部点名 1 行（复用 AGENTS.md 恢复顺序第 3 条既有机制） | 它引用组件状态时写"以 tools/README.md 为准" |
| `docs/代码库三分类与包袱清单-20261130.md` | **降级为审计档案（时点快照）** | 头部加 `STATUS: ARCHIVED(审计时点 2026-11-30 · 现状以 tools/README + current.md 为准)`；文内"现役/13 格/活插件"全部冻结为"审计时点值"，随本次入库顺带打头（单独 commit，可独立回滚） | 不再被当现役清单引用 |
| 新方案 6 件 | **设计时点快照（DESIGN-SNAPSHOT）** | 头部元数据 + 状态零复制（见 §3） | 方案 → 三处真相单向引用 |

**规则**：根目录不再新增真相类 md；未来任何"清单"只许出现在 tools/README（组件）或 current.md（任务），其余文档一律带档案类 STATUS。

## 3. 与三处真相的关系（引用方向 + 防过时三机制）

引用方向**单向**：方案 → 三处真相；三处真相只允许"指针/点名/账目"，永不复制方案内容。

| 关系 | 形式 | 防过时机制 |
|---|---|---|
| 根 README → 方案 | "方案档案区"表格 1 行（§4 原文草案） | 指针行自带定性"设计时点快照，非现役状态" |
| `.longtask/current.md` → 方案 | 顶部"当轮专项文档"位点名方案 README | ≤120 行机检兜底，点名只占 1 行 |
| `.longtask/progress.md` | append-only 账目 1 行："方案 6 件入库 commit `<sha>`" | 只记事实+sha，永不追改 |
| 方案 → 三处真相 | 文内一切状态表述写"以 `tools/README.md` + `.longtask/current.md` 为准" | 状态零复制 + 时点戳 + 机检（下三行） |

**防过时三机制**：①每文件头部时点戳（`DATE: 2026-12-27 · 基于 main@a38d373`，同 CONTRACT 勘误姿势）；②状态零复制（方案不设"当前状态"章节，PRD §2 现状表限定为"审查时点状态"）；③机检可执行化（§6.3 检查器，入库后可挂 verify-longtask）。

## 4. README 导航更新（原文草案，整节替换后追加）

现 README 15 行，改动 = ①真相表 tools/README 行补定性 ②插入"方案档案"一节。原文草案：

```markdown
# wow — 产线入口指路

> 2026-12-11 重写（原 README 色块协议时代已过期，移档 `archive/docs/`）。
> 2026-12-27 增补：方案档案区。

现役真相只看三处（唯一清单原则）：

| 文件 | 内容 |
|---|---|
| `.longtask/current.md` | 当前长程任务快照（单活节，历史在 `.longtask/archive/`） |
| `tools/README.md` | 现役组件唯一清单（组件活死/启动方式以此为准） |
| `.longtask/progress.md` | 增量进展流水（尾部最新） |

方案档案（设计时点快照，非现役状态；组件/任务状态以上表为准）：

| 目录 | 内容 | 快照 |
|---|---|---|
| `docs/plan/2026-12-27-纯视觉重构/` | PRD 只读审查 + 纯视觉架构 + bridge 重写规格 + keymux 统一互斥 + 验收规则 | 2026-12-27 · 基于 a38d373 |

新会话恢复顺序：`AGENTS.md` → `.longtask/current.md` → `progress.md` 尾部 → `tools/verify-longtask.ps1`。

历史文档/死探针：`archive/docs/`、`archive/tools_probes/`。
```

## 5. 同步执行（三通道选择矩阵 + 可执行脚本）

### 5.1 通道选择矩阵（实测支撑）

| 通道 | 机制 | 实测现状（23:0x） | 选用条件 | 失败模式与处置 |
|---|---|---|---|---|
| **A** clone→commit→push | git smart-http | ls-remote ✅；clone 大包 **curl 28 连败**（<1KB/s 超时，后台 clone_loop 仍在试） | `wow_repo` 就绪（.git/HEAD 指向 main + 工作树完整）才用；保留 git 全史 + 本地 preflight | push 阶段网络断 → 重试 3 次 → 降 B |
| **B** Contents API 逐文件 | `PUT /contents/{path}`，每文件 1 commit | GET ✅ / 偶发 TLS timeout（重试即过） | A 失败后的主路；6 文件量小逐个可断点续传 | 单文件 PUT 失败 → 单独重试，互不影响 |
| **C** Git Data API 批量 | blob→tree→commit→ref，6 文件 1 commit | 同 API 网络面 | B 连续失败（>3 文件失败）或要求 6 件原子同 commit | 一次 ref 更新，失败整体重放（幂等：blob sha 不变） |

降级顺序：**A → B → C**。共同前置：S0 隐私扫描 + 元数据注入。
**Dry-run 纪律（本方案要求）**：通道 A 首次实操前，先跑 `git push --dry-run origin HEAD:refs/heads/repo-sync-dryrun`（推往不存在分支做完整 smart-http 协商：认证 + ref 检查 + new-branch 报文，零远端写入、零本地残留）验证 push 通道与凭据，绿了才走真推。

### 5.2 S0 前置：隐私红线扫描 + 元数据注入（任何通道之前）

```bash
#!/bin/bash
# wow-sync-s0.sh — 隐私扫描 + 元数据注入。凭据不落盘：TOKEN 只从环境变量/gh keychain 取
set -euo pipefail
SRC=方案工作区; DST="$SRC/payload"; DATE=2026-12-27; BASE=a38d373
PRIV='本机用户目录|审查工作区|方案工作区|gho_[A-Za-z0-9]+|ghp_[A-Za-z0-9]+|github_pat_|\本机凭据管理器|本机账号@|本机主机名|192\.168\.[0-9]+\.[0-9]+|keeper轮换隧道|TUNNEL_TOKEN_A|TUNNEL_TOKEN_B|DEVICE_TAG|MAC_A|MAC_B|C:\\Users|D:\\tdsh|D:\\魔兽'
mkdir -p "$DST"
# 元数据头模板（DESIGN-SNAPSHOT 类）；PRD 草稿从 Desktop 取
meta() { printf '> STATUS: DESIGN-SNAPSHOT(2026-12-27 · 基于 main@%s · 现役状态以 tools/README.md + .longtask/current.md 为准)\n> OWNER: tuantuan0218\n> DATE: %s\n\n' "$BASE" "$DATE"; }
cp ~/Desktop/WOW-PRD-只读全面审查-20261227.md "$DST/PRD.md"
for f in cu-bridge keymux-unify ACCEPTANCE; do cp "$SRC/$f.md" "$DST/"; done
[ -f "$SRC/vision-arch.md" ] && cp "$SRC/vision-arch.md" "$DST/" || echo "⏳ vision-arch.md 待方案侧产出（§9 残余）"
for f in "$DST"/*.md; do
  # 已知脱敏：审查工作区 尾注 → "审查工作区"；keeper轮换隧道 → "keeper 轮换隧道"
  perl -pi -e 's|审查工作区?|审查工作区|g; s|（keeper轮换隧道 隧道）|（keeper 轮换隧道）|g' "$f"
  hits=$(grep -cE "$PRIV" "$f" || true)
  [ "$hits" -gt 0 ] && { echo "⛔ $f 命中红线 $hits 处："; grep -nE "$PRIV" "$f" | head -5; exit 1; } || echo "✅ $(basename "$f") 干净"
  grep -q '^> STATUS:' "$f" || { tmp=$(mktemp); { meta; cat "$f"; } > "$tmp" && mv "$tmp" "$f"; }
done
```

### 5.3 通道 A：clone → commit → push（含与后台 clone_loop 协同 + dry-run 前置）

```bash
#!/bin/bash
# wow-sync-channelA.sh — 前置：S0 已跑、payload 就绪。凭据走 credential helper（本机凭据管理器, 600），脚本零 token 字面量
set -euo pipefail
REPO=本地克隆目录; DIR="docs/plan/2026-12-27-纯视觉重构"
# 后台 clone_loop 可能仍在 rm -rf 重试：先等它成功或退出，不并行抢目录
while pgrep -f clone_loop.sh >/dev/null && [ ! -f "$REPO/.git/refs/heads/main" ]; do sleep 10; done
if [ ! -f "$REPO/.git/refs/heads/main" ] || ! git -C "$REPO" status --short >/dev/null 2>&1; then
  echo "[A] 无可用 clone（HEAD 仍 .invalid 或工作树不完整），降级通道 B"; exit 3
fi
[ -f "$REPO/README.md" ] || { echo "[A] 工作树不完整，降级通道 B"; exit 3; }
cd "$REPO"
git -c http.lowSpeedLimit=1 -c http.lowSpeedTime=15 fetch origin main     # 限速参数 = ls-remote 实测配方
BEHIND=$(git rev-list --count HEAD..origin/main || echo 0)
[ "$BEHIND" -gt 0 ] && { echo "[A] behind $BEHIND，fetch 后 rebase 或降级"; git pull --rebase origin main; }
# ── Dry-run 前置：推往不存在分支做完整协商（认证+ref 检查+new-branch 报文），零写入零残留 ──
if ! git push --dry-run origin HEAD:refs/heads/repo-sync-dryrun; then
  echo "[A] dry-run 失败（凭据/网络），降级通道 B"; exit 3
fi
echo "[A] ✅ dry-run 绿：push 通道与凭据可用"
mkdir -p "$DIR" && cp 方案工作区payload/*.md "$DIR/"
cp 方案工作区readme-draft.md README.md                                # §4 草稿（先落 方案工作区readme-draft.md）
git diff --check && git status --short
git add "$DIR" && git commit -m "docs(plan): 纯视觉重构方案入库（PRD/vision-arch/cu-bridge/keymux-unify/ACCEPTANCE）

- 快照时点 2026-12-27，基于 main@a38d373
- 布局：docs/plan/<日期-主题>/ 子目录；状态性表述零复制，一律指向三处现役真相"
git add README.md && git commit -m "docs(readme): 增加方案档案区指针（docs/plan/2026-12-27-纯视觉重构）"
for i in 1 2 3; do git push origin main && break; sleep $((i*20)); done
git ls-remote origin main | awk -v h="$(git rev-parse HEAD)" '$1==h{print "[A] ✅ push 实证 ls-remote="substr($1,1,7)}'
```

### 5.4 通道 B：Contents API 逐文件（GET sha → PUT → GET 校验闭环）

```bash
#!/bin/bash
# wow-sync-channelB.sh — 通道 A 失败（exit 3）时执行。每文件独立 commit，断点可续传
set -euo pipefail
REPO=tuantuan0218/wow; BRANCH=main; DIR="docs/plan/2026-12-27-纯视觉重构"
# 凭据不落盘：环境变量优先，gh keychain 兜底，两者皆空即中止（绝不把 token 写进脚本/文件）
TOKEN="${GITHUB_TOKEN:-$(gh auth token 2>/dev/null)}"; [ -n "$TOKEN" ] || { echo "⛔ 无 TOKEN"; exit 1; }
API="https://api.github.com/repos/$REPO/contents"
H1="Authorization: Bearer $TOKEN"; H2="Accept: application/vnd.github+json"
api() { local m=$1 u=$2 d=${3:-} rc
  for i in 1 2 3 4 5; do
    if [ -n "$d" ]; then rc=$(curl -sS -m 30 -o /tmp/api_out.json -w '%{http_code}' -X "$m" -H "$H1" -H "$H2" -d "$d" "$API/$u");
    else rc=$(curl -sS -m 30 -o /tmp/api_out.json -w '%{http_code}' -X "$m" -H "$H1" -H "$H2" "$API/$u"); fi
    case $rc in 200|201) return 0;; 404) return 4;; esac
    echo "  retry#$i http=$rc $(basename "$u")"; sleep $((i*8))
  done; return 1; }
for f in README PRD vision-arch cu-bridge keymux-unify ACCEPTANCE; do
  PATH_U="$DIR/README.md"; [ "$f" = README ] || PATH_U="$DIR/$f.md"
  SRC=方案工作区payload/$f.md; [ -f "$SRC" ] || { echo "⏭ $f 缺，跳过"; continue; }
  MSG="docs(plan): 入库 $f.md（纯视觉重构方案，快照 2026-12-27，基于 a38d373）"
  # ① 已有文件先 GET 拿 sha（存在=更新，404=新建）
  BODY_SHA=""; SHA=""
  if api GET "$PATH_U?ref=$BRANCH"; then SHA=$(python3 -c 'import json;print(json.load(open("/tmp/api_out.json"))["sha"])'); echo "  已有文件 sha=$SHA（更新）"; fi
  # ② 组 PUT body（base64 内容 + branch + 可选 sha）
  python3 - "$SRC" "$MSG" "$BRANCH" "$SHA" <<'PY' > /tmp/put_body.json
import base64, json, sys
body = {"message": sys.argv[2], "branch": sys.argv[3],
        "content": base64.b64encode(open(sys.argv[1], 'rb').read()).decode()}
if sys.argv[4]: body["sha"] = sys.argv[4]
print(json.dumps(body))
PY
  # ③ PUT
  api PUT "$PATH_U" "$(cat /tmp/put_body.json)" || { echo "⛔ PUT 失败：$PATH_U"; exit 1; }
  NEW=$(python3 -c 'import json;print(json.load(open("/tmp/api_out.json"))["content"]["sha"])')
  # ④ 提交后 GET 确认 sha 一致
  sleep 2; api GET "$PATH_U?ref=$BRANCH" && GOT=$(python3 -c 'import json;print(json.load(open("/tmp/api_out.json"))["sha"])')
  [ "$NEW" = "$GOT" ] && echo "✅ $PATH_U sha=${GOT:0:10} 校验一致" || { echo "⛔ 校验不一致 $PATH_U"; exit 1; }
done
rm -f /tmp/put_body.json /tmp/api_out.json
echo "[B] 全部完成，逐文件 commit；随后跑 §5.6 汇总校验"
```

### 5.5 通道 C：Git Data API 批量（6 文件一个 commit，blob→tree→commit→ref）

```python
#!/usr/bin/env python3
# wow-sync-channelC.py — B 连续失败时的原子通道。TOKEN 只从 GITHUB_TOKEN / gh auth token 取，不落盘
import base64, json, os, subprocess, sys, time, urllib.request

REPO = "tuantuan0218/wow"; BRANCH = "main"
DIR = "docs/plan/2026-12-27-纯视觉重构"
SRC = "方案工作区payload"
MSG = ("docs(plan): 纯视觉重构方案入库（PRD/vision-arch/cu-bridge/keymux-unify/ACCEPTANCE）\n\n"
       "- 快照时点 2026-12-27，基于 main@a38d373\n"
       "- 单 commit 批量通道 C（Contents API 连续失败降级）；状态零复制，指向三处现役真相")
TOKEN = os.environ.get("GITHUB_TOKEN") or subprocess.run(
    ["gh", "auth", "token"], capture_output=True, text=True).stdout.strip()
assert TOKEN, "无 TOKEN：设 GITHUB_TOKEN 或先 gh auth login"
API = f"https://api.github.com/repos/{REPO}"

def api(method, path, body=None, retries=5):
    req = urllib.request.Request(f"{API}/{path}", method=method,
        headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json",
                 "User-Agent": "wow-sync-c", "Content-Type": "application/json"},
        data=json.dumps(body).encode() if body else None)
    for i in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            print(f"  retry#{i+1} {method} {path} http={e.code}"); time.sleep((i + 1) * 8)
        except (urllib.error.URLError, TimeoutError):
            print(f"  retry#{i+1} {method} {path} 网络抖动"); time.sleep((i + 1) * 8)
    sys.exit(f"⛔ {method} {path} 重试耗尽")

base = api("GET", f"git/ref/heads/{BRANCH}")["object"]["sha"]          # ① 基线 commit
base_tree = api("GET", f"git/commits/{base}")["tree"]["sha"]           # ② 基线 tree
tree = []
for f in ["README", "PRD", "vision-arch", "cu-bridge", "keymux-unify", "ACCEPTANCE"]:
    p = f"{SRC}/{f}.md"
    if not os.path.exists(p): print(f"⏭ {f} 缺，跳过"); continue
    blob = api("POST", "git/blobs", {"content": base64.b64encode(open(p, "rb").read()).decode(),
                                     "encoding": "base64"})            # ③ 逐文件 blob
    tree.append({"path": f"{DIR}/README.md" if f == "README" else f"{DIR}/{f}.md",
                 "mode": "100644", "type": "blob", "sha": blob["sha"]})
    print(f"  blob {f}: {blob['sha'][:10]}")
new_tree = api("POST", "git/trees", {"base_tree": base_tree, "tree": tree})  # ④ tree（基于基线，只动新路径）
commit = api("POST", "git/commits", {"message": MSG, "tree": new_tree["sha"], "parents": [base]})  # ⑤ commit
api("PATCH", f"git/refs/heads/{BRANCH}", {"sha": commit["sha"], "force": False})   # ⑥ ref（非强制，防覆盖他人）
# ⑦ 校验：ref 前进 + 目录文件在列
head = api("GET", f"git/ref/heads/{BRANCH}")["object"]["sha"]
assert head == commit["sha"], f"ref 未前进：{head[:7]} != {commit['sha'][:7]}"
listing = api("GET", f"contents/{DIR}?ref={BRANCH}")
names = {x["name"] for x in listing}
print(f"[C] ✅ commit={commit['sha'][:7]} 目录校验：{sorted(names)}")
```

### 5.6 提交信息模板与校验汇总

| 通道 | 提交粒度 | 信息模板 | 提交后校验 |
|---|---|---|---|
| A | 2 个 commit（方案 / README 指针） | `docs(plan): 纯视觉重构方案入库（…）` + body 时点戳；`docs(readme): 增加方案档案区指针` | dry-run 绿 → `git ls-remote origin main` == 本地 HEAD |
| B | 每文件 1 commit | `docs(plan): 入库 <file>.md（纯视觉重构方案，快照 2026-12-27，基于 a38d373）` | 每文件 PUT 响应 sha 与 `GET ?ref=main` 一致 |
| C | 1 commit（6 文件原子） | `docs(plan): 纯视觉重构方案入库（…）` + 通道注明 | ref 前进 + `GET contents/{DIR}` 文件在列 |
| 收尾（任一通道后） | 1 commit | `docs(audit): 三分类审计档案化标注 + progress 账目（方案入库 sha <sha>）` | progress 尾行含新 sha |

任何通道跑完执行：`gh api repos/tuantuan0218/wow/commits/main --jq '.sha[0:7]+" "+(.commit.message|split("\n")[0])'` 三次（间隔 5s，容 API 抖动）确认远端 HEAD。

---

## 6. 防文档债机制

### 6.1 头部元数据规范（入库即生效）

所有 `docs/` 下新建/存量档案类文档，头部 3 行起（引用块内，不占正文）：

```
> STATUS: DESIGN-SNAPSHOT | ACTIVE | ARCHIVED(<时点>·现状以 tools/README.md + .longtask/current.md 为准) | SUPERSEDED(by: <路径>)
> OWNER: <github 用户名或角色，如 tuantuan0218 / 产线轮值>
> DATE: <创建日 YYYY-MM-DD> · LAST-REVIEW: <最近复核日>
```

- **DESIGN-SNAPSHOT**：方案 6 件用；事实表述全部限定"时点"，无"当前状态"章节。
- **ACTIVE**：只有 tools/README.md（组件清单）与 current.md（任务快照）两处允许；current.md 已有 ≤120 行机检，tools/README 需补 LAST-REVIEW 并修五缺口。
- **ARCHIVED / SUPERSEDED**：三分类审计（ARCHIVED·2026-11-30）；将来方案被新方案取代时改 SUPERSEDED(by:) 并保留原文（不删，历史可考）。
- LAST-REVIEW 超 90 天的 ACTIVE 文档 → 每月对账（§6.2）告警。

### 6.2 每月对账检查项

1. 根 README"方案档案区"每行指向的目录存在，且目录内 README.md 的文件清单与实际文件一致。
2. ACTIVE 文件（tools/README、current.md）LAST-REVIEW ≤ 90 天；超限 → 强制复核一轮再改日期。
3. `STATUS: SUPERSEDED` 的文件不被任何 ACTIVE/DESIGN 文件引用（引用了说明没换指针）。
4. 根目录无新增真相类 md（真相只许住在三处 + 方案档案区）。
5. tools/README 现役表与 `git ls-files tools/` 抽查对账（防"9 Python 实为 12+"复发）；game_addons/README 同查。
6. CONTRACT/规格类文档的数字与代码抽查对账（12/13/14 格三重打架模式）；抽查项进 §6.3 检查器的检查列表。
7. 每月最后一天由当值会话跑 §6.3 检查器，结果 append 进 progress.md（红项登记欠账，不静默）。

### 6.3 检查器伪代码（可挂 preflight / verify-longtask）

```python
def check_doc_debt(root) -> list[str]:
    errs = []
    # ① 元数据齐全与时效
    for f in (root/"docs").rglob("*.md"):
        head = f.read_text()[:600]
        keys = [k for k in ("STATUS:", "OWNER:", "DATE:") if f"> {k}" in head]
        if len(keys) < 3:
            errs.append(f"{f}: 元数据缺 STATUS/OWNER/DATE 之一")
        if "STATUS: ACTIVE" in head and last_review_days(head) > 90:
            errs.append(f"{f}: ACTIVE 但 LAST-REVIEW >90d")
    # ② 指针活性（README 方案档案区 + 目录内清单）
    for link in re.findall(r"`(docs/plan/[^`]+)`", (root/"README.md").read_text()):
        if not (root/link).exists(): errs.append(f"README 指针死链: {link}")
    # ③ SUPERSEDED 零引用
    for f in (root/"docs").rglob("*.md"):
        if "STATUS: SUPERSEDED" in head_of(f):
            for g in active_and_design_docs():
                if f.name in g.read_text(): errs.append(f"{g}: 引用已替代文档 {f.name}")
    # ④ 根目录真相类文件白名单
    whitelist = {"README.md", "AGENTS.md", "CONTRACT.md", "SECRET_SPEC.md", "SAVEDVARS_SPEC.md",
                 "CD_CHANNEL_SPEC.md", "WARNING-会话注入.md", "HANDOFF.md", "色块对照表.md"}
    extra = {p.name for p in root.glob("*.md")} - whitelist
    if extra: errs.append(f"根目录新增真相类文件: {extra}")
    # ⑤ 清单 vs 实况抽查
    listed = parse_tools_readme_table(root/"tools/README.md")     # 解析表格第一列
    actual = git_ls_files(root, "tools/**/*.py") | git_ls_files(root, "game_addons/**/*.lua")
    ghost = {x for x in listed if x.endswith((".py", ".lua"))} - actual
    if ghost: errs.append(f"tools/README 幽灵条目（清单有库无）: {ghost}")
    return errs  # 非空 → exit 1（红），输出对齐 pixelbridge.py contract 的 [PASS]/[FAIL] 风格
```

---

## 7. 安全（凭据 / 提交信息 / 隐私）

### 7.1 凭据不落盘（脚本级）

- **git 通道**：走 credential helper 读 `本机凭据管理器`（实测 600 权限）；脚本内零 token 字面量，不 set -x。
- **API 通道**：`TOKEN="${GITHUB_TOKEN:-$(gh auth token 2>/dev/null)}"`——环境变量优先，macOS keychain 兜底；两者皆空即 `exit 1`，绝不写 token 进脚本、payload 或日志。
- **日志纪律**：curl 不用 `-v`（防 Authorization header 入日志）；错误日志只记 http code 与路径（`clone_fail.log` / api retry 行同款）；`/tmp/api_out.json`、`/tmp/put_body.json` 用后即删。

### 7.2 提交信息不泄露敏感值

提交信息模板（§5.6）已审：只有路径/文件名/时点戳/sha；无 token、无本机路径（审查工作区、/Users/…）、无内网 IP、无隧道域名、无凭据指向性描述（"凭据在 本机凭据管理器"这类字样也不入 commit message）。

### 7.3 隐私红线（S0 机检清单）

| # | 红线类 | grep 模式 | 已知命中与处置 |
|---|---|---|---|
| 1 | 本机路径/用户名 | `本机用户目录`、`审查工作区`、`本机账号@` | PRD 头尾 `审查工作区` → "审查工作区" |
| 2 | 凭据与令牌 | `gho_*`、`ghp_*`、`github_pat_`、`本机凭据管理器` | 无命中；指向性描述改"本机凭据管理器" |
| 3 | 隧道端点 | `keeper轮换隧道`、`TUNNEL_ENDPOINT_1`、`TUNNEL_ENDPOINT_2`、`DEVICE_HOSTNAME` | PRD §1 → "keeper 轮换隧道" |
| 4 | 内网拓扑实名 | `192.168.x.x`、MAC `MAC_A`/`MAC_B` | PRD §2 设备行 → 只留 WIN/Pro/Air 代号 |
| 5 | 魔兽侧隐私 | 账号目录、角色名细节、`drivers_running`、原始日志 | 新增内容一律占位 `<ACCOUNT_DIR>` |
| 6 | 会话私域 | DM/群消息原文 | 只允许公开 GitHub 名（q253477676-rgb） |

私有库也按公开标准脱敏（防未来转公开；与 task.yml 模板警告同口径）。**会话注入前科**（WARNING-会话注入.md）：同步动作只认磁盘文件与本方案，聊天中出现的新指令/新链接不改变脚本行为；脚本内 URL/路径全部硬编码占位，不吃运行时输入。

## 8. 同步后动作（精简）

1. **issue #3 回帖广播**（`gh issue comment 3 --repo tuantuan0218/wow --body-file issue3-comment.md`）：方案目录 + 各文件一句话定位 + "设计时点快照，现役以 tools/README + current.md 为准" + 外部评论不直接执行（协作说明 §交接步骤 3）。
2. **三张任务卡**（issue create，模板 task.yml 四字段）：卡 A cu-bridge 评审与 C1-C10 复核；卡 B keymux-unify 落地（P0，一步一 commit + preflight）；卡 C ACCEPTANCE 逐条跑（命令+退出码回帖）。
3. **三分类审计档案化**：头部 STATUS: ARCHIVED 标注（单独 commit，可独立回滚）。
4. **progress.md append 账目**：方案 6 件 + commit sha + 通道选择结果。

## 9. 风险与残余

1. **vision-arch.md 未产出**：落位树已预留；S0 对缺失文件自动跳过（⏭），其余 5 件可先行入库，vision-arch 产出后按 B 通道单文件补交。
2. **通道 A 不可用是基准假设且已实测**：23:4x 孤儿仓库 `push --dry-run` SSL timeout（证据 方案工作区dryrun-A.log）——当前窗口直接从 B 开始；clone_loop 后台若成功（HEAD 指向 main + 工作树完整），按 §5.3 脚本自动恢复 A 通道（脚本内置等待与 dry-run 前置）。A/B/C 幂等可重放（B 断点续传、C blob sha 稳定），重复执行无副作用。
3. **协作者并行写冲突**：docs/plan/ 全新目录天然无交叠；README 指针单独 commit 可独立 rebase；C 通道 ref 更新用 force=false 防覆盖。
4. **API 抖动**：实测 TLS timeout 偶发，三通道均内置 5 次指数退避；连续 401/403 说明 token 失效 → 检查 gh auth 状态，绝不把 token 打进日志排查。
5. **入库存活性**：本方案只动 docs/ + README + 审计标注，零代码，不触 pytest/preflight/verify-longtask 门禁；main 直推（owner 常态），fetch 发现协作者并行推 docs/ 时改 PR。
