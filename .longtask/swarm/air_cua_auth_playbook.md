# 艾尔（MacBookAir10,1 · 192.168.1.3）CUA 授权恢复手册 + 磁盘体检报告
生成：2026-12-26（swarm-C，全程只读诊断，未改任何网络/TCC/进程）
适用：DSH headless（`~/.local/bin/dsh`，profile=headless）已通，CUA(computer-use) native 驱动被 macOS TCC 挡。

---

## 第一部分：CUA 授权恢复（owner 现场一次性操作，约 3 分钟）

### 1.1 授权对象结论（已实证）
- cua-driver native 包（`@deepseek-ai/dsh-experimental-computer-use-cua-driver-native` 0.2.0-rc.2）
  README 原文：「**原生运行时与主机共享进程**」→ 真正向 macOS 发起截屏/AX 请求的进程
  = 跑 dsh 的 **node 二进制**。
- 实测签名：
  - `~/.local/bin/node`：官方 Node.js 签名，TeamID **HX7739G8FX**，Identifier=`node`，hardened runtime ✅（可被 TCC 正常登记）
  - `dsh`：只是未签名的 JS 脚本（不是授权对象）
  - `cua_driver_node_runtime.node` / `libcua_driver_sdk.dylib`：adhoc/库文件（不是授权对象）
- TCC.db 现状（只读查询）：ScreenCapture + Accessibility 两张表里 **完全没有 node 的记录**
  （历史授权全在已退役的 dev.zcode.app / dev.zcode.cua-helper 上）。→ 这就是缺口。

### 1.2 owner 操作步骤
1. **开盖解锁**艾尔，登录桌面（无需外接）。
2. **屏幕录制**（"眼"）：
   系统设置 → 隐私与安全性 → 屏幕录制 → 点 **`+`/添加**
   → 弹出的文件选择框里按 **`Cmd+Shift+G`**，输入路径：
   ```
   /Users/zhaozicheng/.local/bin/node
   ```
   → 选中 node → 打开 → **把 node 的开关打开**。
   （列表里它显示为 "node"，路径须是 `.local/bin/node`，别选成系统自带 node。）
3. **辅助功能**（"手"，键盘/鼠标注入）：
   系统设置 → 隐私与安全性 → 辅助功能 → 同样 `+` → `Cmd+Shift+G` →
   同一个路径 `/Users/zhaozicheng/.local/bin/node` → 打开开关。
4. 授权后 macOS 会提示"退出并重新打开"——**不用手动杀进程**：dsh headless 每次任务都是
   新起的 node 进程，下一次运行自动带上权限。若系统弹了重启提示，照提示重启 node 即可。
5. 备用兜底（仅当 1.3 验证仍失败时才做）：把 `/usr/libexec/sshd-keygen-wrapper`
   也加进"屏幕录制"（SSH 派生链在部分 macOS 版本上会归因给它）。

### 1.3 授权后 agent 侧验证（SSH 远程即可，无需 owner）
```bash
# ① 眼：node 进程内截屏（经 dsh CUA，端到端验证）
ssh zhaozicheng@192.168.1.3 'export PATH=$HOME/.local/bin:$PATH; \
  dsh --profile headless "用 computer-use 截取当前屏幕，报告屏幕上最上层的窗口标题"'
# 期望：返回真实窗口描述而非 permission/facility_unavailable 错误

# ② 眼（直查，不经模型）：screencapture 本就有 TCC 记录，可做旁证
ssh zhaozicheng@192.168.1.3 '/usr/sbin/screencapture -x /tmp/air_probe.png && \
  sips -g pixelWidth -g pixelHeight /tmp/air_probe.png'
# 期望：输出分辨率数字（如 1470x956）

# ③ 手（无副作用验证，不点击不按键）：cliclick 读光标坐标
ssh zhaozicheng@192.168.1.3 '/usr/local/bin/cliclick -e 50 p'
# 期望：输出坐标（如 {123,456}）而非超时/报错
```
三项全过 = "手+眼"恢复，CUA 闭环可用。

---

## 第二部分：磁盘体检报告（数据盘 95% 满，只读实测 2026-12-26）

`df -h /System/Volumes/Data`：**228Gi 总量 / 194Gi 已用 / 11Gi 可用（95%）** ⚠️

### 2.1 清理候选清单

| 项 | 大小 | 定性 | 建议 |
|---|---|---|---|
| `~/.air_backup_staging/`（b4_pgm.tar.gz 13G + b2_music_logic.tar.gz 11G + b3_desktop_rest.tar.gz 7.7G + t2.bin 256M 等） | **32G** | **agent 产物**（agent 自建的备份 tar 包，源数据仍在原位） | ✅ 可安全清（建议 owner 确认 tar 可弃或先移外置盘）→ 一次性回收 32G |
| `~/.zcode/`（cli 2.7G + preinstalled-tools 1.6G + computer-use 250M） | **4.7G** | **agent 产物**（ZCode 已清场退役，不再运行） | ✅ 可安全清 |
| `~/Library/Application Support/ZCode/` | 38M | agent 产物（已退役） | ✅ 可安全清 |
| `~/Desktop/pgm/` | 14G | 疑似用户项目/备份 | ⚠️ 勿动，待 owner 确认 |
| `~/Downloads/一个人的宇宙/` | 9.8G | 用户数据 | ⛔ 勿动 |
| `~/Downloads/*.logicx`（memory0 2.logicx 1.4G、沙丘 773M、执念 525M 等） | ~4.5G | 用户 Logic 工程 | ⛔ 勿动 |
| `~/Music/Logic/` + `Logic Pro Library.bundle` | 28G | 用户音频库 | ⛔ 勿动 |
| `~/Library/Containers/com.tencent.xinWeChat` | 3.1G | 微信数据 | ⛔ 勿动（聊天记录） |
| `~/Library/Containers/com.bytedance.douyin.desktop` | 1.2G | 抖音缓存 | ⚠️ 可清缓存但建议 owner 处置 |
| `~/Library/Application Support/Battle.net` | 565M | 游戏启动器数据 | ⚠️ 清了要重下载，影响小 |
| `~/.local/`（含 node 1.1G + dsh） | 2.1G | **生产环境**（dsh/node 本体） | ⛔ 勿动 |
| `~/.dsh/` | 71M | 生产环境（headless profile） | ⛔ 勿动 |

### 2.2 结论
- **最低成本高收益**：清掉 `.air_backup_staging`（32G）+ `.zcode`（4.7G）≈ **回收 36.7G**，
  使用率 95% → 约 **79%**，可用空间 11G → ~48G。
- 其余大头全是用户数据（Music/Logic 28G、Desktop 17G、Downloads 14G），agent 一律不碰。
- 本报告仅列候选，**未删任何文件**；实际清理须 owner 拍板后另行执行（清前 tar 校验/移外置盘）。

---
执行边界核查：全程仅 ssh 只读命令（ls/grep/du/df/codesign/sqlite3 select/cat），未改网络、未写 C 盘、未删文件、未动 TCC.db、未杀进程。✅

VERDICT: PASS
