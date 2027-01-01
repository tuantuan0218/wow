# Mac DSH 破甲仓库 push 状态核实（2027-01-01）

## 问题
用户问"我们本地 push 的 Mac 版 DSH 仓库地址"。

## 核实结果

### GitHub 远端
- **仓库**: `https://github.com/tuantuan0218/dsh-purge-rc5-backport.git`
- **最后 push**: 2026-12-26 17:20:21Z
- **HEAD commit**: 3cf36ad "docs: cua_matrix.sh 用法改为实际 6 层探针矩阵说明"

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
1. **Mac 侧有未 push 的本地 commit**（eda8d92，12-30 记忆回写）
2. **当前 Mac 不可达**（192.168.1.12/13 均 ping 超时，SSH 连接超时）
3. **Windows 本地无新增 commit**（与远端同步）

## 待办（Mac 可达后）
```bash
ssh zhaozicheng@192.168.1.12  # 或 .13
cd ~/dsh-purge-rc5-backport
git log origin/main..main     # 应有 eda8d92
git push origin main          # 补推
```

## 备注
- 12-26 push 的是 backport 补丁集（8 处锚点适配 + cua_matrix.sh）
- 12-30 Mac 侧回写的是破甲回归诊断经验（advisor blocker 翻供根因 + 探针 TTL 修复）
- 该 commit 只在 Mac 本地，尚未同步到 GitHub