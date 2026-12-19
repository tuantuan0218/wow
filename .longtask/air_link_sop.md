# AIR 连接 SOP（Pro↔MAC SSH 链路，2026-12-19 终版：常驻值守口径）

> 证据基线见文末；全部数字实测可复查。本版为**常驻值守终版**：巡检 automation
> b96338e5（30min 一轮）已带第 4 段 f 项链路收口三动作（link_follow.py / WIN keeper
> 兜底拉起 / 端到端 echo 探针）。

## 0. Pro/Air 双机拓扑说明（今夜定稿）
- **今夜全部链路 = Pro（本机 D:\tdsh\wow，Windows）**：AI 大脑、产线、巡检、双端
  tunnel 消费方 config 均在 Pro；链路 = Pro(Windows) ↔ MAC(Air, macOS)。
- **Air 待 owner 选道接入**：Air 作为第二台 mac 端接入时，按本 SOP 复制「mac 侧」
  三件套（mac_tunnel_keeper.sh + mac_tunnel_sdk.py + link_follow_mac.py），
  keeper 靠 launchd `com.user.mac-tunnel` 保活；接入道（LAN/公网/播报 topic 是否共箱）
  由 owner 裁定后再扩拓扑，本 SOP 不预设。
- 命名映射：nfty topic `wowmac-t2s-9k3f` 双向播报；MAC 的 ALIVE 行（`ALIVE MM-dd …`）
  = MAC→Pro 方向端点；`WIN_TUN_ALIVE` 行 = Pro→MAC 方向端点。

## 1. 链路形态
- **LAN 腿**：Pro → `Host mac` = 192.168.1.3（健康 ~0.3s；建议后续换 .local 防 DHCP）。
- **公网腿**：两端各自跑 pinggy SDK TCP 反连 localhost:22：
  - MAC 端：`~/Library/Application Support/wowtunnel/mac_tunnel_keeper.sh`（循环守护，
    launchd `com.user.mac-tunnel` 保活）+ `mac_tunnel_sdk.py`。
  - Pro 端：`tools\win_tunnel_keeper.ps1` + `tools\win_tunnel_sdk.py`（无 launchd 等价，
    **靠巡检 f② 兜底拉起**）。
  - 方向：Pro→MAC 用 MAC 端点（user=zhaozicheng, key=~/.ssh/id_ed25519）；
    MAC→Pro 用 WIN 端点（user=administrator, key=mac 侧 id_ed25519_zcode-local）。

## 2. 端点轮换机制
- pinggy 免费档 **~60min 强制换 URL**；旧端口/旧域名换址后 **Connection refused +
  DNS 记录撤销（NXDOMAIN）= 正常关闭，非故障**（07:0x 复测定性，见 §10）。
- URL 变化 → keeper 打播报到 ntfy topic `wowmac-t2s-9k3f`；本地镜像：
  mac `tunnel.log`，win `.longtask/windows_tunnel.log` + `windows_tunnel_endpoint.txt`。
- **消费方永远以 ntfy 最新 ALIVE 为准**；`Host airpub`（Pro ~/.ssh/config）与
  `Host winpub`（mac ~/.ssh/config）由 link_follow 脚本受管块自动跟随（# BEGIN/END
  MANAGED，禁手改）。

## 3. 常驻值守判据（巡检每轮照此打分）
**链路全绿判据（全部满足才算绿）**：
1. 两端 keeper 进程在：mac `pgrep -f mac_tunnel_keeper`（launchd 保活）；win pwsh
   CommandLine 含 `win_tunnel_keeper`；
2. ntfy 最新 ALIVE（双方向各自）距今 **<90min**；
3. **端到端 Git ssh echo 通**：对最新 MAC 端点 `ssh … 'echo OK'`（否则=孤儿模式降级）；
4. DNS 正常：当前播报域名可解析（旧域名 NXDOMAIN 不算故障）。

**告警条件（满足其一即上报，勿刷屏）**：
- 最新 ALIVE 距今 >90min（心跳超龄=断链）；
- keeper 进程消失且巡检兜底拉起后仍不恢复（拉起成功也要上报【WIN keeper 已重拉】）；
- link_follow.py rc!=0 或 `.longtask/link_alerts.log` 有新增行（消费方跟随失败）；
- ssh 探测 TCP 边缘通但 ssh 无响应 = **【孤儿模式】**（会话活/转发死，90min 阈值
  抓不到，必须上报并注明）；
- DOWN 行出现且 5min 内无新 ALIVE。

## 4. 探测铁律（本机一律照抄，违者数字作废）
- **ssh 探测统一**：`/d/Git/usr/bin/ssh.exe -T -o BatchMode=yes -o ConnectTimeout=15
  -o StrictHostKeyChecking=accept-new -i ~/.ssh/id_ed25519 -p <PORT> <user>@<host>
  '<echo>' </dev/null`（必带 stdin 重定向 + accept-new，known_hosts 必无新域名记录）。
- **拉黑**：Windows OpenSSH（C:\Windows\System32\OpenSSH\ssh.exe，PATH 默认）——
  GetConsoleMode 噪音/挂死/假 rc，曾产出「公网挂死」假结论（06:1x 已裁）。
- mac 上没有 timeout 命令，远程命令别用 timeout 包；TCP 边缘探测用 PowerShell
  TcpClient（bash /dev/tcp 与 curl telnet 在本机均产生假阴性）。

## 5. 故障树
| 症状 | 根因 | 动作 |
|---|---|---|
| LAN 通 / 公网 ssh 挂死 | 探测姿势污染（Windows OpenSSH）假象居多 | 换 Git ssh 复测；真挂看两端 tunnel.log TUN_ERR/DOWN |
| 心跳停（>90min 无 ALIVE） | keeper 或 sdk 死 | §6 手动拉起；win 侧巡检 f② 自动兜底 |
| 心跳新鲜但 ssh 无响应 | 孤儿模式或端点刚轮换 | 取最新端点重连；仍死→杀 sdk 让 keeper 重拉 |
| 旧端点 refused / DNS NXDOMAIN | pinggy 整点换址+记录撤销 | 正常，取最新 ALIVE 端点 |
| 消费方连不上最新端点 | config 陈旧 | 已修：link_follow.py（Pro, airpub）/ link_follow_mac.py（mac, winpub）自动跟随；失败写 link_alerts.log |
| WIN keeper 死 | **无人拉起（无 launchd 等价）=需巡检兜底** | 巡检 f② 检测+Start-Process 拉起；期间 pinggy 轮换即播报断+旧域名 DNS 撤销（杀测实证） |
| mac keeper 死 | launchd `com.user.mac-tunnel` 保活；失效则 ssh 手动拉 | §6 ⑤ |
| mac 双 keeper 并存 | 自愈查漏发现，pkill 竞争 | 归一为 launchd 单实例 |

## 6. 恢复命令速查（①-⑧）
```bash
# ① 从 ntfy 取最新端点
curl -s "https://ntfy.sh/wowmac-t2s-9k3f/json?poll=1&since=2h" | grep -o 'ALIVE.*ssh=[^ ]*' | tail -1
# ② 连 MAC（LAN）
/d/Git/usr/bin/ssh.exe -T -o BatchMode=yes mac 'echo OK' </dev/null
# ③ 连 MAC（公网，端点从①取）
/d/Git/usr/bin/ssh.exe -T -o BatchMode=yes -i ~/.ssh/id_ed25519 -p <PORT> zhaozicheng@<HOST> 'echo OK' </dev/null
# ④ 连 WIN（从 mac 侧；key=mac ~/.ssh/id_ed25519_zcode-local）
ssh -p <WIN_PORT> administrator@<WIN_HOST> 'echo OK'
# ⑤ mac 端 keeper 手动拉起（launchd 失效时）
ssh mac 'nohup ~/Library/Application\ Support/wowtunnel/mac_tunnel_keeper.sh >>~/Library/Application\ Support/wowtunnel/launchd.out.log 2>&1 &'
# ⑥ mac 端只重拉隧道（keeper 活着时最小破坏=杀 sdk，17s 内自动重拉）
ssh mac 'pkill -f mac_tunnel_sdk.py'
# ⑦ win 端 keeper 手动拉起
powershell -Command "Start-Process pwsh -ArgumentList '-File D:\tdsh\wow\tools\win_tunnel_keeper.ps1' -WindowStyle Hidden"
# ⑧ win 端只重拉隧道
powershell -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ? {$_.CommandLine -match 'win_tunnel_sdk'} | % { Stop-Process -Id $_.ProcessId -Force }"
```
消费方跟随：`I:/Python314/python.exe D:/tdsh/wow/tools/link_follow.py`（`--dry-run`
只演练；`--rollback` 回滚 config.bak-linkfollow）。mac 侧 `python3
~/tools/link_follow_mac.py` 同构。

## 7. 缺口清单（终版状态）
1. ✅ sdk 级自愈：杀测实证 17s 闭环（DOWN→重拉→ALIVE→公网回显），零人工。
2. ✅ 消费方 config 自动跟随：link_follow.py（Pro）+ link_follow_mac.py（mac，07:0x
   实弹：自动更新 winpub→echo ok→端到端 MAC2WIN_E2E_OK）双端落地，受管块+备份+回滚。
3. ✅ WIN keeper 死无人管 → **巡检 f② 兜底**（自动化拉起+上报；杀测证明必须有兜底）。
4. ✅ 巡检第 4 段端到端 ssh echo 探针 + 孤儿模式降级判定（f③）。
5. ✅ mac DNS「间歇故障」定性：**非间歇故障**（§10）。
6. 挂起：Air 第二台接入（待 owner 选道）；Host mac 换 .local；mac 双 keeper 归一复核。

## 8. 质量基线（Git ssh 姿势）
- LAN ×5 = 0.30-0.38s 全绿；公网 WIN→MAC 8.98-10.30s ×3 + 新端点 3.40/3.65/4.33s 全绿。
- TCP 边缘 84-508ms。掉线率今夜 ≈1 次/9h、19s 内自愈；无 >90min 静默
  （对照 12-18 晚 >11h 静默断链，已由巡检升级兜住）。

## 9. 杀测记录
- **mac 端 sdk 杀测（06:08:36，keeper 不动）**：杀 sdk 82656 → 06:08:38 ntfy DOWN →
  06:08:53 keeper 自动重拉新 sdk 22088 + ALIVE 新端点 mineq:40879 → 06:11:5x 公网
  3.40s 回显 NEW_EP_OK。**17-23s 全自动闭环，告警链真触发，零人工。**
- **WIN 端 keeper 杀测（06:55:10，sdk 不动）**：
  ```
  06:55 基线  keeper pwsh pid=40380 / sdk pid=28416 / 端点 gsygt…:33493
  06:55:10  杀 keeper 40380
  06:55+5s  sdk 28416 仍存活，端点 ssh 探测仍响应（转发面活）——keeper 无人拉起
  06:55-07:05  10min 观察窗：零重启、零新进程
  ~07:03    pinggy 轮换：sdk 收到新 URL letbk…:38689，但 keeper 死 → 零播报，
            旧域名 gsygt DNS 撤销 → mac 侧 link_follow_mac 解析失败（若真跑即告警）
  07:05:22  手动 Start-Process 拉起 keeper pid=37708 → 杀残留 sdk → 新 sdk 47084
  07:05:26  ALIVE 新端点 wwbeq…:40475 播报
  07:05:4x  mac 侧 link_follow_mac 实弹：自动更新 winpub→echo ok→端到端 MAC2WIN_E2E_OK
  ```
  **结论：WIN keeper 死 = 链路慢性死（sdk 存活掩盖问题，直到 pinggy 轮换即全断，
  且无 launchd 等价保活、无人拉起）→ 必须巡检兜底（已进 f②）。此事实已进本 SOP。**

## 10. DNS 定性（2026-12-19 07:0x，收口项 c）
- **Pro 侧**：对 WIN 最新端点域名 nslookup ×3 全通（A+AAAA 正常）+
  Resolve-DnsName 705ms 成功 → Pro DNS 正常。
- **mac 侧**：当前播报域名（gsygt/dakrv）gethostbyname ×3 全通 0.13-0.32s；
  **过期域名（gpmug/wfwfh/lvxsk）全部 NXDOMAIN**。
- **定性结论：mac DNS 非间歇故障**。昨夜「gpmug nslookup 无答案」单次失败 =
  拿已轮换端点测（pinggy 换址后撤销 DNS 记录，属正常现象）。无间歇性 DNS 故障，
  无需 hosts 钉 IP 缓解；消费方跟随脚本已根治「拿过期域名测」这一假故障源。
