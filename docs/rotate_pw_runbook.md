# 艾尔密码轮换 Runbook（泄露止血方案）

> ⚠️ 状态：未批准（owner 2026-12-28 拍板密码不轮换）。本 runbook 仅当 owner 改主意时启用。

> 背景：轮换前旧密码（值见 .longtask/_vnc_pw.txt）同时是艾尔 ①VNC 屏幕共享密码 ②macOS 账户 `zhaozicheng` 登录密码，
> 已随 git 历史公开在 PUBLIC 仓库 tuantuan0218/wow，不可救，只能轮换作废。
> 通道事实：ssh 免密（密钥认证）+ sudo 免密均可用 → 轮换不会断 ssh，只会断所有"密码认证"通道。
> 顺序铁律：**先 VNC（影响小）后 macOS（影响大）；每步验证通过才进下一步；macOS 步失败立即停。**

---

## 步骤 0：前置——回线确认 + 状态快照

执行命令原文：
```bash
ssh -o ConnectTimeout=10 air "echo ALIVE"
ssh air "pmset -g | grep -Ei 'autorestart|sleep'; sudo /System/Library/CoreServices/RemoteManagement/ARDAgent.app/Contents/Resources/kickstart -testpriv"
ssh air "sudo launchctl list | grep -E 'ssh|ARDAgent'"
```
成功判据：第一条输出 `ALIVE`；kickstart 返回测试通过；ssh launchd 服务在列。
失败怎么办：**任何一条不通即整本 runbook 挂起**，只做只读诊断并写报告给 owner（网络冻结令：禁止在本机/艾尔上改网络）。等回线后重跑本步。

## 步骤 1：生成两个不同的新密码

要求：各 16 位，含大小写+数字+符号，**排除 shell 特殊字符 `' " $ ` \ /`**（避免引号转义地狱）。两次生成必须独立，且肉眼确认两值不同。
执行命令原文（本机 Git Bash / python 均可）：
```bash
python -c "import secrets,string; s=string.ascii_letters+string.digits+'!@%^*-_+=?'; print(''.join(secrets.choice(s) for _ in range(16)))"
# 跑两次，分别记为 VNC_NEW 与 MAC_NEW
```
成功判据：得到两个 16 位互不相同的字符串，且不含 `' " $ ` \` 字符。
失败怎么办：重复生成直到满足要求；禁止手写弱密码。

## 步骤 2：先写临时文件 _vnc_pw_new.txt

> ⚠️ **警告：在步骤 3（kickstart）和步骤 4（sysadminctl）都实测成功之前，严禁改动 `.longtask/_vnc_pw.txt`**。
> 该文件是 kcpassword_gen.py 的输入源，提前改会导致自动登录文件与真实密码错位 → 重启卡登录屏。

执行命令原文：
```bash
printf '%s\n%s\n' '<VNC_NEW>' '<MAC_NEW>' > D:/tdsh/wow/.longtask/_vnc_pw_new.txt
cat D:/tdsh/wow/.longtask/_vnc_pw_new.txt   # 确认第1行=VNC_NEW, 第2行=MAC_NEW
```
成功判据：临时文件两行分别为两个新值；`_vnc_pw.txt` 仍为两行旧值（轮换前旧密码，值见 .longtask/_vnc_pw.txt；未被触碰）。
失败怎么办：删掉 `_vnc_pw_new.txt` 重写；确认 `_vnc_pw.txt` mtime 未变。

## 步骤 3：VNC 密码轮换（kickstart）

执行命令原文：
```bash
ssh air "sudo /System/Library/CoreServices/RemoteManagement/ARDAgent.app/Contents/Resources/kickstart -configure -clientopts -setvnclegacy -vnclegacy yes -setvncpw -vncpw '<VNC_NEW>'"
```
验证：
- 裸 RFB auth 用**新密码** → 期望 `PASS`；
- 裸 RFB auth 用**旧密码（轮换前旧密码，值见 .longtask/_vnc_pw.txt）** → 期望 `FAIL`。
（沿用本仓库已验证的裸 RFB VNC auth 脚本，见 .longtask/ 下历史脚本；只验 auth，不需进桌面。）
成功判据：新 PASS 且旧 FAIL。
失败怎么办：kickstart 可随时幂等重跑；连续失败则回滚（见步骤 7 之 VNC 回滚），并停止后续步骤。

## 步骤 4：macOS 账户密码轮换（sysadminctl）

执行命令原文：
```bash
ssh air "sudo sysadminctl -resetPasswordFor zhaozicheng -newPassword '<MAC_NEW>'"
ssh air "sudo dscl . -authonly zhaozicheng '<MAC_NEW>'" && echo MAC_AUTH_OK
```
验证：
- `dscl -authonly` 新密码退出码 0（`MAC_AUTH_OK` 打印）；
- 旧密码 authonly 应失败；
- **ssh 密钥通道回归**：`ssh air "echo KEY_OK"` 仍通（密钥认证不受密码轮换影响，实测确认）。
成功判据：三关全过。
失败怎么办：**立即停**。不要继续步骤 5（自动登录文件绝不能在密码状态不明时硬闯）。若 ssh 密钥通道也断，联系 owner 现场处理。

## 步骤 5：同步重写自动登录 kcpassword（防登录屏卡死，最关键一步）

> 已知代码修正点：`tools/kcpassword_gen.py` 目前从 `_vnc_pw.txt` **第 1 行**读密码，
> 但自动登录需要的是 **第 2 行（macOS 账户密码）**。执行时临时按"读第 2 行"语义取值
> （可 `sed -n '2p'` 或临时改副本），**不要真改代码**——此修正点待回线后正式修。

执行命令原文：
```bash
# 本机：用第2行(MAC_NEW)生成 XOR 编码 kcpassword 的 base64
python - <<'EOF'
key = bytes([0x7D,0x89,0x73,0x74,0x90,0x4A,0x9C,0x8F])
pw = open(r'D:/tdsh/wow/.longtask/_vnc_pw_new.txt',encoding='utf8').read().splitlines()[1].strip()
enc = bytearray(pw[i]^key[i%8] for i in range(len(pw)))
while len(enc)%12 or len(enc)<12: enc.append(key[len(enc)%8])
import base64; open(r'D:/tdsh/wow/.longtask/kcpassword.b64','w').write(base64.b64encode(bytes(enc)).decode())
EOF

# 艾尔侧：macOS base64 解码用大写 -D 参数
B64=$(cat D:/tdsh/wow/.longtask/kcpassword.b64)
ssh air "echo '$B64' | base64 -D | sudo tee /etc/kcpassword >/dev/null && sudo chmod 600 /etc/kcpassword && sudo chown root:wheel /etc/kcpassword"
# 验证：sudo 路径下读回哈希对拍（本地同法算哈希）
ssh air "sudo sh -c 'md5 -q /etc/kcpassword'"
certutil -hashfile <(本地解码出的二进制文件) MD5   # 或本地 python hashlib 对拍
```
成功判据：艾尔侧 md5 与本地解码二进制 md5 一致；权限 600 / 属主 root:wheel。
失败怎么办：**不要重试超过 2 次**；失败即停并回滚 kcpassword（见步骤 7），绝不能留下与真实密码不符的 kcpassword。

## 步骤 6：全链回归 + 临时文件转正

执行命令原文：
```bash
ssh -o ConnectTimeout=10 air "echo ALIVE"                    # ssh 通
# 裸 RFB auth 用 VNC_NEW → PASS                               # VNC 新密码生效
ssh air "sudo dscl . -authonly zhaozicheng '<MAC_NEW>'"      # macOS 新密码生效
ssh air "sudo ls -l /etc/kcpassword"                         # -rw------- root wheel
cp D:/tdsh/wow/.longtask/_vnc_pw_new.txt D:/tdsh/wow/.longtask/_vnc_pw.txt && rm D:/tdsh/wow/.longtask/_vnc_pw_new.txt
```
成功判据：以上 4 项全过，`_vnc_pw.txt` 两行为两个新值（该文件被 .gitignore 挡住，不会入库）。
失败怎么办：转正动作撤回（`git checkout` 不适用——文件不入库，用备份恢复旧值并重跑失败步骤）。

## 步骤 7：回滚方案（任一步失败时）

- **VNC 回滚**：kickstart 重设回旧值（旧密码虽已泄露，但作回滚态安全，之后可再轮换）：
  # OLD_PW=轮换前旧密码，值见 .longtask/_vnc_pw.txt（勿写入本文件）
  `ssh air "sudo .../kickstart -configure -clientopts -setvnclegacy -vnclegacy yes -setvncpw -vncpw '$OLD_PW'"`
- **macOS 回滚**：`ssh air "sudo sysadminctl -resetPasswordFor zhaozicheng -newPassword '$OLD_PW'"`，再 `dscl -authonly` 验证。
- **kcpassword 回滚**：改 sysadminctl 回旧值后，用旧密码重跑步骤 5 生成并写回 `/etc/kcpassword`（保持三处一致）。
- 回滚原则：**三个落点（VNC 密码 / macOS 密码 / kcpassword）必须始终一致指向同一个 macOS 密码值**，不一致比全旧更危险。

## 步骤 8：执行顺序与止损警告（重申）

1. 顺序：步骤 0 → 1 → 2 → 3(VNC) → 验证 → 4(macOS) → 验证 → 5(kcpassword) → 验证 → 6。
2. 每两步之间必须验证，验证不过不前进。
3. **macOS 步（步骤 4）失败立即停**，不要硬闯自动登录文件；卡登录屏 = 驾驶线整个停摆。
4. 全程不改网络环境（网络冻结令）；异常只写报告交 owner。
5. 完成后在 .longtask/progress.md 记录各步命令、退出码与时间，并 git commit 交接文档。

---
*给 owner：本 runbook 由 agent 回线后执行；执行前请确认艾尔本人在场或确认自动登录已验证可用。*
