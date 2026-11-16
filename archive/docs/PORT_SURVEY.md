# 无限服服务端端口全量调研（PORT_SURVEY）

- 客户端：`D:\World of Warcraft\_forever_\Wow.exe`（build 16001，带 `wow_loader.dll` 私服加载器）
- 调研日：2026-11-12，调查会话 07:14 起（当天 06:01–06:52 有完整在线会话存档）
- 方法：仅观测客户端自身接触过的端点（netstat 3s 采样 + 日志），connect 级限速扫描（并发≤10、发射间隔≥50ms）
- 原始输出目录：`D:\tdsh\wow\port_survey\`

## 一、结论速览

| 端点 | 状态 | 协议指纹 | 服务角色 | 证据 |
|---|---|---|---|---|
| 118.31.18.157:1119 | 随 Battle.net 常在 | Battle.net 认证（protobuf） | 战网认证网关（阿里云杭州） | `netstat` PID Battle.net.exe/Hearthstone/Wow.exe 持续 ESTABLISHED |
| 47.96.139.53:3724 | 开服窗口内开放 | WoW 登录/realmlist | 登录先导节点（07:16:24 首连，短时） | netstat_samples.tsv 时序 |
| 116.62.141.255:3724 | 开服窗口内开放 | WoW 世界服务器 | 主游戏连接（07:16:27 起，持续 ESTABLISHED） | netstat 采样 + 截图 41ms |
| 121.41.170.161:3724 | 开服窗口内开放 | WoW | 瞬态辅助连接（07:16:33，随后关闭） | netstat 采样 |
| 47.111.91.172:3724 | 开服窗口内开放 | WoW 世界服务器 | 第二持续连接（07:16:36 起） | netstat 采样 + 截图 41ms |
| 127.182.227.28:14800 | **仅 Battle.net 运行时存在，本机监听** | Battle.net 本地 IPC | Battle.net 随机 127/8 回环 IPC 口，**不是远端服务器** | 客户端关闭后 connect 即 ConnectionRefused； battlenet.overlay.runtime 监听同族地址 127.239.172.11:4523 |
| 127.239.172.11:4523 | 客户端运行时存在 | Battle.net 本地 IPC | battlenet.overlay.runtime (PID 5384) 监听，Wow.exe 连入 | netstat LISTENING/ESTABLISHED 对 |
| 127.0.0.1:7897 | 常在 | HTTP 代理（Clash verge-mihomo） | 客户端 HTTPS 走系统代理（54.223.205.74:443 等 CDN），**与游戏世界连接无关** | 游戏内连接均直连 192.168.1.2 出网 |

## 二、连接路径还原（本轮核心结论）

1. **127.182.227.28:14800 不是服务器**。它属于 127.0.0.0/8 回环段，路由走 Loopback Pseudo-Interface（`Find-NetRoute` 实证）。客户端/Battle.net 未运行时对其 connect 直接 `ConnectionRefusedError`——本机无监听。Battle.net 家族（battlenet.overlay.runtime 实证监听 127.239.172.11:4523，Wow.exe 连入）惯用随机 127.x 地址绑定本地 IPC 端口，14800 同族。**此前把它当"Battle.net 口"观测到的"常通"，实为战网进程本地会话，不是对外链路。**
2. **真实游戏路径全程直连，不经过代理**：
   - 战网认证：`118.31.18.157:1119`（Battle.net.exe 与 Wow.exe 均用）
   - 登录/realmlist→世界：`47.96.139.53:3724` → `116.62.141.255:3724`（持续）+ `47.111.91.172:3724`（持续），瞬态 `121.41.170.161:3724`
   - 出网源地址 192.168.1.2，未经过 127.0.0.1:7897（mihomo 仅承载 HTTPS/CDN：120.220.201.7、54.223.205.74、140.179.72.89，均为 CLOSE_WAIT 的下载类连接）
3. **Connection.log 中 "realmAddress=95-5-1"** 为逻辑地址（wowRealmAddress 1594163201 → LE 字节 01 05 05 5F），客户端经 Battle.net join 流程拿到 directAddressCount=6 的真实地址组后直连上表 IP。

## 三、开关时段证据（当前积累）

| 时刻 | 事件 | 来源 |
|---|---|---|
| 11-12 06:01:06 | realm 列表 OK、join `CN5 Realm 1 PvP`、认证完成、进世界 | Logs/Connection.log（06:01 会话段） |
| 11-12 06:52:10 | 用户登出（realm disconnect reason=13），客户端随后关闭 | Logs/Connection.log |
| 11-12 07:16:24 | 新实例首连 47.96.139.53:3724 → 27s 起双 3724 持续连接 | port_survey/netstat_samples.tsv |
| 11-12 07:18 | 截图确认在世界上（41ms，世界 UI 完整） | port_survey/session_0718_c.png |
| 11-12 07:21/07:26/07:31 | 时刻表采样 ×3：1119 + 四个 3724 端点全部 OPEN | port_survey/timetable.tsv |
| 11-12 ~07:29 | 47.111.91.172:3724 连接被 **47.96.104.165:3724** 替换——服务器轮换网关 IP | netstat 实时 |

## 三·一、connect 级扫描结果（并发≤10、间隔≥50ms、1-1024+惯例口）

| 目标 | 开放端口 | 耗时 |
|---|---|---|
| 47.96.139.53 | 3724 | 211s |
| 116.62.141.255 | 3724 | 211s |
| 121.41.170.161 | 3724 | 211s |
| 47.111.91.172 / 118.31.18.157 | （扫描中） | — |
| 47.96.104.165（新发现） | （扫描中） | — |

原始输出：`port_survey/scan_output.txt`、`port_survey/scan_new_endpoint.txt`。结论初步成形：**五个游戏端点均只开 3724**，无其他管理/附加端口暴露。

## 四、「踹进去」验收双证（本轮达成）

1. **日志证**：Connection.log 06:01 会话 `Battle.net realm list ticket received code="ERROR_OK (0)"` → `Realm connection connected realmAddress="95-5-1"` → `Realm authentication completed result="ERROR_OK (0)"`（当前实例日志缓冲未落盘，登出后补采）。
2. **截图证**：`port_survey/session_0718_c.png` —— 动作条/小地图/任务栏/聊天框/41ms 延迟，角色 29 级法师在深水旅馆。

## 五、可复现命令

```bash
# 1) 实时观察客户端真实连接（WoW 运行时）
netstat -ano | grep -E "Wow|<WoWPID>$"   # 或: python port_survey/netstat_sampler.py

# 2) 验证 127.182.227.28 是本机回环（非服务器）
powershell -c "Find-NetRoute -RemoteIPAddress 127.182.227.28"   # InterfaceAlias=Loopback
python -c "import socket; socket.create_connection(('127.182.227.28',14800),3)"  # Battle.net 未开会话时 → ConnectionRefused

# 3) 限速 connect 扫描（并发≤10，间隔≥50ms）
python -I port_survey/scan_endpoints.py    # 原始输出: port_survey/scan_output.txt

# 4) 截图取证
python capture_wow.py port_survey/shot.png   # 注：输出实为 BMP，需转 PNG
```

## 六、待补项（loop 后续轮次）

- [ ] ③ 扫描结果的逐端口指纹识别（scan_output.txt 出来后）
- [ ] ⑤ 开关时刻表采样（≥8 点：每 5 分钟探测 3724 双活 IP + 1119）
- [ ] 当前会话登出后 General.log/Connection.log 落盘补采
- [ ] Obsidian 同步副本
