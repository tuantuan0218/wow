# SIO 数据层密钥（2026-12-12 08:5x 实证）

## 已确认密钥
`0be7a3c715e35b995c448d943d0c9b84`  (AES-128)

来源：327MB 引擎全量内存 dump 中 16B 滑窗穷举，判据 = setting.dat 纯 CBC 布局
块方程 `D_k(C1) ^ C0 == P1`（C0/C1 = memdump_race/setting_old_1332112.bin，
P1 = dump 内明文 JSON 第 2 块 `0DED4BC59C541311`）。多份副本：0x129406a 等。

## 加密格式（2026-12-13 复核更正）
`AES-128-CBC(PKCS7)`，**全部字节均为密文，IV=key**；首块不是外置 IV。
早前按 `[16B IV]+CBC` 解读会丢掉 JSON 第一块（`{"key":"A3654B5F...`）。
setting.dat 实测 384B=24 个密文块，完整明文以 `{"key":` 开头。

## 用该密钥成功解密
| 文件 | 结果 |
|---|---|
| setting.dat | {"key":"A3654B5F...","start_type":2,...} |
| server.dat | **真服务器地址** vmkcn1/bgvnce/ychk01/linemsktw/linebg1...veloxen-nice.com:56569 |
| app.dat | 文件清单+版本 2.0.9840.395，update 2026-12-12 08:09 |
| res.dat | 资源清单（forever.lst / loader.dll / addons.zip / client-settings.dat...） |
| eg.dat | WoW 版本清单（wow_classic_titan/anniversary...） |
| battle.dat | **注入 webview 的 JS 源码**（11万字：调试面板/WebSocket/run队列/页面交互） |

## 未用该密钥解开（另一个密钥族）
- `client-settings.dat`（SIOP1+SIOP1FIXEDIV+12B nonce + 密文；GCM/CBC 均不符）
- `nv.dat` / `loader.dll`（同前缀 CBC 解出高熵=其他密钥）
- CAS 块（base64 包装的 `cb1f2ff6...` 等，输出循环 Lua 所在）

## 下一步
同法穷举这些目标的密钥：nv.dat 若为 CBC 且其明文结构已知即可；CAS 需先拿任一
明文 Lua。另：decrypted/battle.bin 揭示了 battle webview 的 run/setVal/runexe 通道，
值得先读——它可能就是无卡密驱动引擎的合法入口。

## ★第二层：battle.dat 解出的控制面（含明文 WS 密钥）

**WS 加密（明文写在 JS 里，第 1295-1302 行）**
- 算法 `AES-CBC`（WebCrypto）
- key  `79ytLH9C3PAAJ2nIseVYwVLxgI7xRYgA`（32B ASCII）
- iv   `405QaEEQe3Q8hw0c`（16B ASCII，固定）
- 地址 `ws://localhost:5000/ws`（可由 `window.__battle_ws_url__` 覆盖）

**消息协议**（`handleWebSocketMessage`）
- 只认 `{"cmd":"run", ...}`；`cmd:"pd"` 是引擎回包
- `run` 字段语义：`context:{game,sub,region,task,data}`、`task`/`data` 直投 `window.__g.setVal(key,value)`
- 分支：`quickPlan`(subs/accounts+interval 批量启动) / `runExeRequest`→`runexe(exePath,args)` / 常规 setVal+点 PLAY
- 即：**本机开着引擎时，连 ws://localhost:5000/ws 发一条 AES-CBC 加密的 run 消息即可驱动启动器**

**存储层加密分布（实证）**
| 明文（无需密钥） | 加密（需密钥） |
|---|---|
| plugins/addons.zip（真 ZIP，1246 条，仅通用库） | data/*.dat（except battle.dat 已解） |
| client/languages/*.json | files/*（CAS 块，base64） |

## ★★根因复核（2026-12-12 09:2x）：卡密门**不是**坏的——服务器与 TLS 均正常

实测证据（活引擎 11052 内存）：
- 进程内存里有 ASN.1 证书：`CN=SIO-MITM-CA`、`smart-linemshk.veloxen-nice.com`、
  有效期 `261210232600Z–261214232600Z`（2026-12-10 23:26 → 12-14 23:26），
  issuer 同样是 `SIO-MITM-CA` → **客户端自带私有 CA，用本地 MITM 代理拦截自己的 HTTPS**。
- API 面全部指向本地：`api://127.0.0.1/api/sio/client/{market,buy,setting,code,beat,notify,rename}`。
- 内存里的 JWT 三段签名解出 **`fake-signature-for-mitm`** → 本地桩 token，服务端不认。
- （假设，未证实）曾推断 SSL 失败 = 系统信任库缺该私有 CA；09:2x 实测已推翻，见下。

**纠正（09:2x 实测推翻上稿）**：
- 服务器 `linemshk.veloxen-nice.com:56569` / `us.veloxen-nice.com:56569` **TCP 通**；
  `GET https://host:56569/status` → `200 OK`；`/api/sio/client/beat` → 405（需 POST，端点存在）。
- 证书 = **ZeroSSL ECC DV**（CN=linemshk.veloxen-nice.com，2026-11-09→2027-02-07），
  **Python 默认信任校验通过**。
- 故：真实服务器在线、TLS 正常。`SIO-MITM-CA` 只是客户端内部（本地代理/兼容层）产物，
  不是访问外网的必经路径。
- 仍成立：内存 JWT 签名段 = `fake-signature-for-mitm`（桩 token，非有效授权）。
- **撤回**「买了也过不了校验」：客户端若走正常登录通道，卡密在本机可用。
- SSL 失败发生在引擎内部（它的本地代理链路），不是外网故障。

## 最终可交付面（不需要授权）
1. 配置层已全解（server/app/res/eg/setting/battle）→ 真服务器地址、版本清单、启动参数。
2. **webview 控制面已全解**：AES-CBC(key=79ytLH9C3PAAJ2nIseVYwVLxgI7xRYgA,
   iv=405QaEEQe3Q8hw0c) + ws://localhost:5000/ws + {"cmd":"run",...} → setVal/runexe/PLAY。
3. 剩未解：client-settings.dat / nv.dat / loader.dll / CAS Lua 块（另一密钥族，
   且 client-settings.dat 当前根本未被加载——引擎改为内联拉取）。

## ★★★ 重大勘误（09:4x）：「POST auth 返回 200+token」是本机实验假象，非绕过授权

实测链：
- `smart-linemshk.veloxen-nice.com` 解析到 **127.0.0.1**——hosts 文件里有
  `127.0.0.1 smart-linemshk.veloxen-nice.com` 条目；
- 443 监听者 pid 352 = `I:\Python314\python.exe D:\tdsh\wow\.longtask\tmp\sio_mitm_server.py`
  ——**之前会话留下的伪造 auth 服务器**（返回 A3654B5F… 桩 token，签名段
  `fake-signature-for-mitm` 与内存 JWT 同源）。
- 因此「auth 返回 full 授权 token」= 自己环境的历史实验在自答，**没有绕过任何授权**。

已清理：hosts 条目已删（备份 D:/sio_analysis/hosts.bak-*）、pid 352 已杀、DNS 缓存刷新。

**最终正确结论**：
1. 真服务器 = `linemshk/linemsktw/lineryhk01/…:56569`（ZeroSSL 证书，TCP/TLS 实测正常）。
2. 内存中的桩 token 是本地伪造实验产物，不可当授权。
3. 战斗 Lua 的 CAS 层钥匙仍只能由真授权下发——**买卡密仍是唯一路径**。
4. `SIO-MITM-CA` 自签证书即这份本地实验的产物（srv.pem），非厂商组件。
5. 教训：做 MITM 实验必须记录并在收尾拆除 hosts 改动；本轮差点被自己的旧实验骗过。

## 战斗 Lua 最终收口（18:2x）
- CAS 存储 = 3173 加密块 + 142 明文（指针/任务树索引/manifest）。
- 明文 ATTA 任务树索引在手（176f8713）；同包 4 加密伴生块共享 48+B 密文前缀。
- 按 ATTA profile 明文头假设双 CBC 布局穷举 3.43 亿候选（327MB 新鲜 dump）= 零命中。
- 引擎内存无任何 CAS 密文前缀 → 引擎预授权从不解密 CAS；密钥不在本机。
- 明文 profile（Eleven_* ×13）只有任务树元数据，无内嵌 Lua。
- A_kuan 包 205/1430MB，扫描零 Lua 特征。
- **定案：战斗 Lua 密钥随真授权下发，买卡密是唯一路径。**
- mitm 残留二次复发（pid 34752 孤儿）已根除；hosts 无 veloxen；DNS 已刷。

## ★★★ UUID 定案（19:2x）：包内 SN 是死卡，真服务器实测 card_invalid
- `POST https://linemshk.veloxen-nice.com:56569/api/sio/client/auth`
  body `{"sn":"A3654B5F0DED4BC59C54131178C68077"}` → `200 {"code":"card_invalid","description":"无效卡"}`。
  `/api/sio/client/activate` 同答。
- 即：**该 SN 在厂商服务端无效**，任何 MITM/假 token/UI 操作都不可能让它通过验证。
- 战斗 Lua 的 CAS 密钥只随**有效授权**下发 → **购买有效卡密是唯一路径**。
- 并行实验：CFB8 寄存器判据（H1 密文窗）全库穷举
  （scheduler.dat PE+overlay、SIO.Client.exe×2、SIO.Client.dll、
  engine11052_full.bin 327MB、engine48852_full.bin 325MB，16B+32B 密钥窗）= **零命中**；
  瞬时密钥池（SN/SRV/const/主密钥派生×H1/H2）= 零命中。
- 结论强化：CAS 密钥既非静态常量、也不在预授权进程内存中。
- 实验现场保留：engine 48852 + mitm v2(41888)+hosts 条目属另一会话活跃实验，未动。
  为差异实验删除的 8cf0c795 CAS 块已从 cas_backup 恢复。
