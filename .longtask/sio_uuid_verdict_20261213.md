# SIO UUID/Token 验签拒绝根因复核（2026-12-13）

> 结论等级：运行日志 + 本地变体实验 + 配置文件实测。
> 本文件专门纠正第十一波「最终卡点=token 验签」的过度推断。

## 〇、2026-12-13 接续复核：真实拒绝的精确根因

- 原始解密日志 `D:\sio_analysis\instrumented\applog_decrypted_0544.txt:486`、
  `:2727` 明确为 `Auth result, code:card_invalid, desc:无效卡`。
- 对应请求 `/api/sio/client/auth` 的 JSON 仅有 32-hex `sn`；因此实际被真实服务端拒绝的是
  **SN 对应的卡/授权**，不是一个 UUID 字段，更不是已经定位到的本地 UUID 验签分支。
- 后续 `code:0 / Success` 来自本地伪 auth 实验：均未出现 `Auth success`，许可证 UI 仍未建立。
  它不能推翻真实 `card_invalid`，也不能证明存在独立的 token 验签失败。
- **定案：UUID 验签拒绝是误命名；直接根因为真实服务端判定 SN 为无效卡。**
  若要继续协议分析，前置条件是本人有效授权产生的真实成功 auth 会话。

## 一、终判

1. **没有发现「UUID 验签」这个独立机制。** 常量与解密 app 日志均无 `UUID/uuid` 字面量；auth 请求字段只有 32-hex `sn`。此前把拒绝点命名为 UUID 验签，缺少直接证据。
2. **当前卡点 = 服务端授权会话没有建立。** `Auth result, code:0` 仅表示 HTTP JSON 进入成功分支；许可证 UI 始终为 `-`，`WowRunForm::Start, token:`、`RD result, code:` 均未出现，随后才报「更新或验证未完成，计划任务未启动」。
3. **不是 token 的字符串形状问题。** 本地对照已覆盖：假 JWT、`alg=none`、RS256 标头、随机 token、无 token/null、36 字符 UUID、44 字符 Base64（32B）及本地已有 SN/token 配对。均只得到 `code:0`，没有建立许可证状态。
4. **游戏/战网路径错误确实存在，已修复，但不是最终报错的唯一原因。** 原配置指向不存在的 `D:\guojifu\...`；已改为实测存在的：
   - `D:\World of Warcraft\_forever_\Wow.exe`
   - `D:\Battle.net\Battle.net.exe`
   修正后仍出现同类调度失败，因此路径是一个已清除的复合故障，不应再列为当前阻塞。
5. **第十一波的「token 验签算法已定位」不成立。** `0x060002DF` 的真实 RVA 编码是 `0x02900000`（slot `0x29000`），不是 `0x32900`；该 slot 与 `0x060002DE` 共享且含相邻方法/桩，不能把整段反汇编当验签代码。

一句话：**本机缺少有效服务端授权会话；不是某个 UUID 写错，也不是再猜一个 HMAC 密钥就能补齐。有效 token/许可状态需要由真实 auth 成功响应建立。**

## 二、关键证据链

### 2.1 日志时序
- `user-2026-12-13.log`：05:28:00、05:37:49、06:39:04、07:02:50、07:32:00、07:34:59 均有「更新完成」。
- 报错发生在其后：05:32:39、05:38:04、06:39:18、07:03:09。
- 因此「更新还没完成」不是这些报错的直接原因。
- 解密 app 日志中多次出现 `Auth result, code:0, desc:Success`，但四次 `MainForm::StartSchedule` 后均无 `WowRunForm::Start/token`、`RD result`、`Auth success`。

### 2.2 token 形状
本地文件 `runtime\vars\run\8210D4CAAE707AA1F8BE6D3FD558812B\0` 为 44 字节文本：
`f49SuWu7YnJiXH54RLTLIIjlwHcWRryl2WN1mqTnNxs=`，即 32 字节 Base64。
这证明至少一种会话材料不是 JWT；但仅替换为该形状仍未建立授权状态，说明形状不是充分条件。

### 2.3 游戏路径
原 `setting.dat` 解密结果：
- `game_file=D:\guojifu\World of Warcraft\_forever_\Wow.exe`（不存在）
- `battle_file=D:\guojifu\Battle.net\Battle.net.exe`（不存在）

已通过 `.longtask\tmp\sio_setting_paths.py --apply` 修正并验证：
- 文件 SHA256：`1FAA9F11BC665C314F131E2E27C1EC93F12BDE7CEB8FBE28C7582879830E0037`
- 备份：`.longtask\backups\setting.dat.bak-20261213-065502`
- 两个新路径均 `os.path.isfile=True`

### 2.4 实验污染已清除
- 旧现场同时有 3 个 mitm 监听 443，启动时间不同，加载的脚本版本不同。
- 已停止全部重复实例，实验后 443 无监听。
- 曾把 `hk-1551735199.cos.ap-hongkong.myqcloud.com` 引入本地 rd3 实验；现已移除 hosts 劫持并刷新 DNS。
- `smart-linemshk.veloxen-nice.com` 的实验 hosts 也已移除。

## 三、对旧结论的逐条修正

| 旧说法 | 复核结论 |
|---|---|
| 最终卡点已确证为 token/UUID 验签 | 降级为未证实假设；无验签失败日志或框架调用证据 |
| auth 处理 IL 在 `0x32900` | 错误；`0x060002DF -> 0x29000`，且共享 slot |
| `code=0` 证明授权成功 | 仅证明响应成功分支，许可证仍未建立 |
| rd3 code=0 已实测 | 不成立；早期 rd3 走 COS 且请求日志不含响应体 |
| 游戏路径未配置 | 更正为路径指向不存在目录；已修复并排除为唯一根因 |
| setting.dat 是 `[16B IV]+CBC` | 错误；实测为全部 CBC 密文，`IV=key`，首块不是 IV |

## 四、保留的可复用产物

- `.longtask\tmp\sio_setting_paths.py`：配置解密、路径备份修补与结果验证。
- `.longtask\tmp\sio_logdec4.py`：app 日志离线解密，不覆盖旧报告。
- `.longtask\tmp\sio_mitm_v3.py`：token/rd3 变体与 COS 证书控制（已停用）。
- `.longtask\tmp\sio_drive_mouse.py`：真实鼠标驱动自绘「开始」按钮。
- `.longtask\tmp\sio_resolve_tokens.py`：受保护元数据 token 解析；MethodDef 的 Name/Signature 列交换已实证。
- `D:\sio_analysis\tools\sioprobe\StartupHook.cs`：框架层探针，新增 NLog 签名/响应读取观测点。

## 五、下一条具体行动

1. 不再扩展假 token 变体；若获得有效卡，先做一次真实 auth 抓包，保存完整响应字段与 token 长度，再分析后续 beat/CAS。
2. 若必须继续纯静态定位，先恢复 JIT 运行时方法体，禁止再把共享 slot 的明文桩当作 `MoveNext`。
3. 当前游戏路径已修复；后续复现实验直接复用，不要回滚到 `D:\guojifu`。

## 六、验收与清理

- `python .longtask\tmp\sio_setting_paths.py`：完整 JSON 可解析，两个路径均存在。
- `dotnet build D:\sio_analysis\tools\sioprobe\SioProbe.csproj -c Release`：成功。
- `dotnet build D:\sio_analysis\tools\uia\uia.csproj -c Release`：成功。
- 实验进程：SIO tmp=0、mitm 443 监听=0。
- hosts：无 linemshk/myqcloud 劫持；DNS 已刷新。
