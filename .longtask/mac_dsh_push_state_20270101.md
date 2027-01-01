# Mac DSH 破甲仓库 push 状态核实（2027-01-01）

## 问题
用户问"我们本地 push 的 Mac 版 DSH 仓库地址"。

## 核实结果

### GitHub 远端（✅ 已同步，2027-01-01 18:3x 实证）
- **仓库**: `https://github.com/tuantuan0218/dsh-purge-rc5-backport.git`
- **远端 main HEAD**: f36a28f（gh api 实证）= Air 本地 HEAD
- 同步路径：Air 出网到 github 不稳 → Air 侧 `git bundle create`（2207B）→ scp 回 Windows → `git fetch bundle` → Windows 侧 `git push origin air-sync:main`（3cf36ad..f36a28f）→ gh api 验证远端 SHA=f36a28f ✓
- 补推的 2 commit：eda8d92（advisor层对齐+probe TTL备忘）、f36a28f（dsh-probe-renew一键续期），均只改 README.zh.md
- Air 侧 origin/main ref 因 Air fetch 超时暂显 ahead 2（假象），Air 网络好时 fetch 即消；临时分支 air-sync 与 bundle 已清理

### 本地仓库（Windows）
- **路径**: `D:\tdsh\backports\dsh-purge-rc5-backport`
- **分支**: `main`
- **与 origin/main 同步**: 是（无 diff）
- **本地 HEAD**: 3cf36ad（同远端）

### Mac（艾尔）侧
- **路径**: `~/dsh-purge-rc5-backport/`
- **progress.md 记录**（12-30 03:0x）: "Mac ~/dsh-purge-rc5-backport/README.zh.md §6 + commit eda8d92"
- **远端状态**: eda8d92 在 GitHub 不存在（gh api 返回 422）

## 结论
1. ~~Mac 侧有未 push 的本地 commit~~ → **已解决**：eda8d92+f36a28f 经 bundle 中转推上 GitHub，远端 main=f36a28f 实证。
2. Air IP 漂移记录：12-26 为 .12 → 12-28 漂到 .5 → 本次（01-01）为 **.4**（hostname=zhaozichengdeMacBook-Air.local / macOS 26.2 / MacBookAir10,1 实证）。
3. Air 出网到 github.com 持续不稳（fetch/push 均超时），本机 Windows 到 GitHub 也偶发 TLS 握手失败——跨机 bundle 中转是可靠路线。

## 后续若再出现 Air 领先 commit
```bash
# Air 侧打 bundle
ssh zhaozicheng@<air当前IP> "cd ~/dsh-purge-rc5-backport && git bundle create /tmp/x.bundle origin/main..main"
scp zhaozicheng@<air当前IP>:/tmp/x.bundle D:\tdsh\backports\
# Windows 侧推
cd D:\tdsh\backports\dsh-purge-rc5-backport
git fetch <bundle> main:refs/heads/tmp-sync && git push origin tmp-sync:main && git branch -D tmp-sync
```

## 备注
- 12-26 push 的是 backport 补丁集（8 处锚点适配 + cua_matrix.sh）
- 12-30 Mac 侧回写的是破甲回归诊断经验（advisor blocker 翻供根因 + 探针 TTL 修复）
- 该 commit 只在 Mac 本地，尚未同步到 GitHub