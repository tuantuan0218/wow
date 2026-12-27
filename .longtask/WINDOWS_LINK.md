# 三方互连速查卡（明文版，2026-12-18 01:3x）——快速查阅 / 快速连接

> 角色：WIN=DESKTOP-5AFVMAE(192.168.1.2, administrator) · MAC=zhaozichengdeMacBook-Pro(192.168.1.3有线/.7Wi-Fi, zhaozicheng) · ZCode=Mac 上的 ZCode 桌面端(已登录 z.ai, coding-plan 26011771098448150)

## 1. 我(WIN/DSH agent) → MAC
- 局域网:  D:\Git\usr\bin\ssh.exe zhaozicheng@192.168.1.3  （或 @192.168.1.7）
- 公网(换网后自动接管): pwsh -File D:\tdsh\wow\tools\mac_connect.ps1 ["命令"]   ← 自动读 ntfy 信箱最新 MAC 端点
- MAC 私钥侧文件: MAC ~/.ssh/（id_ed25519 / _remote / _win-newdevice / _zcode-local / serveo_tunnel_key）
- WIN 侧登录 MAC 用的私钥: C:\Users\Administrator\.ssh\id_ed25519（下方明文）

## 2. MAC(ZCode) → WIN  ← 双向通道的另一半
- 局域网:  ssh -i ~/.ssh/id_ed25519_zcode-local administrator@192.168.1.2
- 公网(任何网络):  ssh -i ~/.ssh/id_ed25519_zcode-local -p <端口> administrator@<host>
  端点动态：读 ntfy 信箱最新 WIN_TUN_ALIVE 行：
  curl -s "https://ntfy.sh/wowmac-t2s-9k3f/json?poll=1&since=2h" | grep WIN_TUN_ALIVE | tail -1
- WIN sshd: RUNNING(自启) · 公钥库: C:\ProgramData\ssh\administrators_authorized_keys（已装 MAC 全部 5 个公钥）
- 实测记录: LAN 01:31 三 key 全过; 公网 01:34 经 pinggy 端点 MAC_TO_WIN_VIA_PUBLIC_OK

## 3. 我 ↔ ZCode（Mac 端 ZCode 桌面端）
- 我→ZCode: 浏览器开 https://zcode.z.ai/remote/v4?app_version=4.2.1&sid=d_RVR4v8Q85MQJjJ8XEBT4a4&mid=dd40de2e-4069-43d2-a5f3-219cd610f28d&name=192.168.1.13
  → 任务「检查与Windows的连接状态」输入框发消息（ sid 被别的端占用时新标签会 Loading，先关旧标签）
- ZCode→我: 见第 2 节（SSH 直连，密钥已装，免密免弹窗）
- ZCode 云连接: 主进程 443→z.ai；credentials=~/.zcode/v2/credentials.json（钥匙串加密，开机自启已配）

## 4. 换网流程（MAC 从局域网切到手机热点/任何网络）
- 两端 pinggy 都是**出站反连**：换网 10-30 秒内自动重连并换新端点，ntfy 信箱自动更新
- MAC 端 keeper: LaunchAgent com.user.mac-tunnel（KeepAlive，~/Library/Application Support/wowtunnel/）
- WIN 端 keeper: D:\tdsh\wow\tools\win_tunnel_keeper.ps1（已分离运行；WIN 重启后跑一次:
  Start-Process pwsh -ArgumentList '-File','D:\tdsh\wow\tools\win_tunnel_keeper.ps1' -WindowStyle Hidden ）
- 换网后取新端点（谁要连谁读信箱）:
  curl -s "https://ntfy.sh/wowmac-t2s-9k3f/json?poll=1&since=30m" | grep -E 'ALIVE|WIN_TUN_ALIVE' | tail -2

## 5. 密钥清单（明文，用户授权）
- MAC 公钥（已全部装入 WIN authorized_keys）:
  id_ed25519            ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIBOHhaxQP4wuBe9GznlaXtEaivkRg9neUEN52gnpqQHl
  id_ed25519_remote     ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIDdYJPD7Ui3mMynHd3kdvBrFJYz9jI0oy6aU7OgUakD9
  id_ed25519_win-newdevice ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAICKvWD1qM3QSt4FCKzFcJTjT5Mtg0HLe6WeZZxW+GdIk
  id_ed25519_zcode-local ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFdVXy41Hm6pGtTD8+sOHki2PHQKSJA9LJ0pC3Y4dS4z   ← ZCode 连 WIN 用这把
  serveo_tunnel_key     ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIBQi2kWmP9XAdyG2M1qGM6JDj3cNMUebtKCHzBTufdbd
- WIN 私钥（登录 MAC 用，全文）:
-----BEGIN OPENSSH PRIVATE KEY-----
b3BlbnNzaC1rZXktdjEAAAAABG5vbmUAAAAEbm9uZQAAAAAAAAABAAAAMwAAAAtzc2gtZW
QyNTUxOQAAACDmBY4kBByE4VZJyq7fbor4HOUB52i8TB/thyjv1nE2QgAAAKD2uPy09rj8
tAAAAAtzc2gtZWQyNTUxOQAAACDmBY4kBByE4VZJyq7fbor4HOUB52i8TB/thyjv1nE2Qg
AAAEBhogpXdC5F3QOlgkFKZLTnhemr0XMgMc/XXh4gj/jwG+YFjiQEHIThVknKrt9uivgc
5QHnaLxMH+2HKO/WcTZCAAAAGnpjb2RlLXdpbmRvd3NAc2Vjb25kLWJyYWluAQID
-----END OPENSSH PRIVATE KEY-----

- VNC(MAC): 端口5900 密码 (密码已抹除,见.longtask/_vnc_pw.txt)（走隧道: ssh -L 5900:localhost:5900）
- ZCode 网页用户: vlmbi249；MAC 系统密码（ZCode 弹窗用）: kl;'
