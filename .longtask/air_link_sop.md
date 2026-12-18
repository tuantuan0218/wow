# AIR 连接 SOP（WIN↔MAC SSH 链路，2026-12-19 工程化收口 owner 603991e90ac3）

> 证据基线见文末「质量基线 2026-12-19 06:0x」；全部数字实测可复查。

## 1. 链路形态
- **LAN 腿**：WIN → `Host mac` = 192.168.1.3（纯 LAN，健康 ~0.3s）。
- **公网腿**：两端各自跑 pinggy SDK TCP 反连 localhost:22：
  - MAC 端：`~/Library/Application Support/wowtunnel/mac_tunnel_keeper.sh`（循环守护）+
    `mac_tunnel_sdk.py`（pinggy.start_tunnel → localhost:22）。
  - WIN 端：`tools\win_tunnel_keeper.ps1` + `tools\win_tunnel_sdk.py`（同逻辑）。
  - 方向：WIN→MAC 用 MAC 的端点；MAC→WIN 用 WIN 的端点（user=administrator, key=zcode-local）。

## 2. 端点轮换机制
- pinggy 免费档 **~60min 强制换 URL**（实测 12-18 全天 ALIVE 间隔 59-61min；
  整点边界如 04:36→05:36 偶有漂移）。旧端口换址后 **Connection refused = 正常关闭，非故障**。
- URL 变化 → keeper 打播报：`ALIVE MM-dd HH:mm:ss ssh=<host>:<port> ...` 到
  ntfy topic **`wowmac-t2s-9k3f`**（ntfy.sh/json 可回放；本地镜像 mac: tunnel.log，
  win: .longtask/windows_tunnel.log + windows_tunnel_endpoint.txt）。

## 3. 心跳语义
- **ALIVE 行**只在 URL 变化时播报（≈60min 一条）＝新鲜度心跳；
  **阈值 90min**：ntfy 末条 ALIVE 超龄 → 判链路失联（巡检 automation b96338e5 第 4 段）。
- 孤儿模式：心跳新鲜但端点 ssh 无响应 = 会话活/转发死，90min 阈值**抓不到**，
  必须配「端到端 ssh echo 探针」（Git ssh）+「边缘通但 SSH 无响应」降级判定。
- DOWN 行：sdk 进程退出即播报（自愈重拉前 ~17s 窗口）。

## 4. 探测铁律（本机一律照抄，违者数字作废）
- **ssh 探测统一**：`/d/Git/usr/bin/ssh.exe -T -o BatchMode=yes -o ConnectTimeout=15
  -o StrictHostKeyChecking=no -i ~/.ssh/id_ed25519_zcode-local -p <PORT> <user>@<host> '<echo>' </dev/null`
- **拉黑**：Windows OpenSSH（C:\Windows\System32\OpenSSH\ssh.exe，PATH 默认）——
  GetConsoleMode 噪音/挂死/假 rc，曾产出「公网挂死」假结论（06:1x 已裁）。
- mac 上**没有 timeout 命令**，远程命令别用 timeout 包。
- 巡检/自愈脚本里的 ssh 全部换 Git ssh；TCP 边缘探测可用 TcpClient ConnectAsync。

## 5. 故障树
| 症状 | 根因 | 动作 |
|---|---|---|
| LAN 通 / 公网 ssh 挂死 | 探测姿势污染（Windows OpenSSH）→ 假象；真挂=pinggy 后端 | 换 Git ssh 复测；真挂看两端 tunnel.log 有无 TUN_ERR/DOWN |
| 心跳停（>90min 无 ALIVE） | keeper 或 sdk 死 | 见 §6 手动拉起；查 mac launchd `com.user.mac-tunnel`、win win_tunnel_keeper.ps1 |
| 心跳新鲜但 ssh 无响应 | 孤儿模式（会话活转发死）或端点刚轮换 | 从 ntfy 取最新端点重连；仍死→杀 sdk 让 keeper 重拉 |
| 旧端点 Connection refused | pinggy 整点换址 | 正常，取最新 ALIVE 端点 |
| 消费方连不上最新端点 | config/缓存陈旧（实锤：主会话报 `Host air`=ehkxw…33321 早过期；mac ~/.ssh/config 现无 air 条目，陈旧源待定位） | 端点永远以 ntfy 最新 ALIVE 为准 |
| mac 侧 DNS 间歇故障打打死 outbound 腿 | 单次观测（nslookup gpmug 无答案，对照 lvxsk/ntfy.sh 正常） | 待正确姿势复测定性；缓解=重试或 hosts 钉 IP |
| mac 双 keeper 并存（82657 手动 03:54 拉起 + 84471 launchd Fri 起） | 自愈查漏发现：两实例共存，pkill 竞争 | 清理归一（launchd 为准），见缺口清单 |

## 6. 恢复命令速查
```bash
# ① 从 ntfy 取最新端点（jq 不在就 grep）
curl -s "https://ntfy.sh/wowmac-t2s-9k3f/json?poll=1&since=2h" | grep -o 'ALIVE.*ssh=[^ ]*' | tail -1

# ② 连 MAC（LAN）
/d/Git/usr/bin/ssh.exe -T -o BatchMode=yes mac 'echo OK' </dev/null
# ③ 连 MAC（公网，端点从①取）
/d/Git/usr/bin/ssh.exe -T -o BatchMode=yes -i ~/.ssh/id_ed25519_zcode-local \
  -p <PORT> zhaozicheng@<HOST> 'echo OK' </dev/null
# ④ 连 WIN（从 mac 侧；key=mac ~/.ssh/id_ed25519_zcode-local）
ssh -p <WIN_PORT> administrator@<WIN_HOST> 'echo OK'

# ⑤ mac 端 keeper 手动拉起（launchd 失效时）
ssh mac 'nohup ~/Library/Application\ Support/wowtunnel/mac_tunnel_keeper.sh >>~/Library/Application\ Support/wowtunnel/launchd.out.log 2>&1 &'
# ⑥ mac 端只重拉隧道（keeper 活着时，最小破坏=杀 sdk，keeper 17s 内自动重拉）
ssh mac 'pkill -f mac_tunnel_sdk.py'
# ⑦ win 端 keeper 手动拉起
powershell -Command "Start-Process pwsh -ArgumentList '-File D:\tdsh\wow\tools\win_tunnel_keeper.ps1' -WindowStyle Hidden"
# ⑧ win 端只重拉隧道
powershell -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ? {$_.CommandLine -match 'win_tunnel_sdk'} | % { Stop-Process -Id $_.ProcessId -Force }"
```

## 7. 自愈缺口清单（收口项 a 交付）
1. **【已实测无缺口·keeper 级】** sdk 死 → keeper 循环 17s 内自动重拉 + ntfy DOWN/ALIVE
   双播报（杀测 06:08:36→06:08:53，新端点 mineq:40879 公网 3.4s 验证通过，无需人工）。
2. **【缺口】keeper 本体死无人管**：mac launchd `com.user.mac-tunnel` 存活时 KeeperAt
   由 launchd 保活；但当前存在**双实例**（launchd 84471 + 手动 82657）且 win 端 keeper
   无 launchd 等价保活（靠人肉 Start-Process）。→ 归一为单实例 + win 侧加保活。
3. **【缺口·最优先】消费方 config 陈旧无自动更新**：端点轮换后**没有任何机制**自动更新
   消费方（ssh config / 巡检 / AI 大脑连接目标）。收口项 a 本体 =
   `ntfy ALIVE 播报 → 自动更新全部消费方 config（air 等）→ Git ssh echo 验证 → 失败才告警`。
   实锤：主会话报 `Host air`=ehkxw…33321 早已不在 ntfy 近数小时播报内
   （mac ~/.ssh/config 现无 air 条目——陈旧源在别处，待定位到具体消费方）。
4. **【缺口】巡检第 4 段只有心跳新鲜度**：抓不住「会话活/转发死」孤儿模式 →
   升级为端到端 ssh echo 探针（Git ssh）+ 边缘通/SSH 无响应降级判定（owner 已裁定）。
5. **【待定性】mac DNS 间歇故障**：nslookup gpmug 单次无答案；若坐实会打死 mac→win
   outbound 腿，SOP 故障树已列缓解。
6. **【小】`Host mac`=192.168.1.3 建议换 `.local` 名防 DHCP 换 IP**（owner 建议）。

## 8. 质量基线（2026-12-19 06:06-06:13，Git ssh 姿势）
- **LAN 路径 ssh mac 回显 ×5**：0.38 / 0.31 / 0.32 / 0.30 / 0.32 s（全绿）。
- **公网路径 WIN→MAC（旧端点 lvxsk:40763）×3**：9.08 / 10.30 / 8.98 s 全绿；
  **杀测后新端点 mineq:40763→40879**：3.40 s PUB_OK。此前「公网挂死」结论作废（探测姿势假象）。
- **TCP 边缘连接**：508 / 84 / 94 ms（首包含 DNS）。
- **掉线率（今夜日志估算）**：mac tunnel.log 12-19 段仅 1 次 DOWN（03:54:12，sdk 退出，
  19s 后 ALIVE 恢复）；windows_tunnel.log 03:56 STARTING 后无 DOWN，ALIVE 按时轮换
  3 次（03:56/04:56/05:56）→ 今夜掉线 **≈1 次/9h，且 19s 内自愈**；无 >90min 静默
  （对照 12-18 晚曾 >11h 静默断链，已由巡检升级兜住）。

## 9. 杀测时间线（b 项，只 mac 端 sdk，一次）
```
06:08:36  杀 mac sdk pid 82656（keeper 82657 本体不动）
06:08:38  tunnel.log + ntfy 播报 DOWN（退出检测 ~2s）
06:08:53  keeper 自动重拉，新 sdk pid 22088，ntfy 播报 ALIVE 新端点 mineq…:40879
06:11:5x  公网 Git ssh 新端点回显 NEW_EP_OK（3.40s）
```
**告警链结论**：真触发 ✓（DOWN+ALIVE 双播报，ntfy json 可复查）；
自愈成功 ✓（17s 全程，零人工）。心跳新鲜度巡检抓不到 17s 短闪（设计如此，靠 DOWN 行）。
