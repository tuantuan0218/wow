# SIO 离线 Token 派生爆破报告（2026-12-13 · 第十三轮）

> 范围：仅使用本机文件与已知 SN/token 配对，未向任何服务器发请求。
> 目标：判断本地 token 是否能由 SN 与现有常量/密钥材料推导，从而解释或重建授权会话。

## 一、输入

- SN：`8210D4CAAE707AA1F8BE6D3FD558812B`
- token：`f49SuWu7YnJiXH54RLTLIIjlwHcWRryl2WN1mqTnNxs=`
- token 解码后：32B，`7f8f52b96bbb6272625c7e7844b4cb2088e5c0771646bca5d963759aa4e7371b`
- 材料：`constants_dump.txt` 全部字符串、已知数据层/WS/本地密钥、setting/server/SN 等上下文。

## 二、执行结果

| 爆破面 | 规模 | 命中 | 自测 |
|---|---:|---:|---|
| 全量 SN/KDF（SHA256 拼接、HMAC-SHA256、PBKDF2 1/1000/10000/100000） | **749,400** | **0** | 独立 `.NET HMACSHA256` 正向向量通过，负例 0 |
| AES：ECB/CBC/CFB8/CFB128/OFB/CTR，常量与上下文派生 | **97,656** | **0** | 合成 AES 已知明文命中通过 |
| 直接 HMAC-SHA256 交叉验证 | **97,656** | **0** | 合成 HMAC 通过 |
| HKDF/SHA512/SHA384/SHA3-256/BLAKE2/PBKDF2-SHA512 | **1,025,388** | **0** | 通过 |
| **累计（含部分交叉覆盖）** | **1,970,100** | **0** | — |

补充：直接把该 32B token 作为 LUNI/CAS 密钥，按真实 `[12B IV]+4B zero` 布局测试，明文头不为预期 `Lua`/判据；作为 CAS 密钥也不成立。

## 三、失败路线与假阳性处理

1. AES 初版过滤器把随机明文中的 `{` 当命中，产生 10,904 条噪声。
2. 已改为「可打印文本 + 具体许可字段/SN」，重跑后 0 命中。
3. 假阳性原始结果保留：
   - `D:\sio_analysis\offline\token_aes_report.weak-filter-false-positives.json`
   - `D:\sio_analysis\offline\token_aes_hits.weak-filter-false-positives.jsonl`
4. 全量 KDF 初版计数器把 26 误写为 24，启动即中止；已修复并重跑至 exit 0。

## 四、结论

- token 不等于 `SHA256(SN)`，也不等于 `HMAC(SN,SN)`。
- 在本机常量、已知密钥和常见派生/加密模型下，**没有恢复 token 的生成关系**。
- 这与「token 是服务端签发的随机会话材料/ opaque credential」一致；本机不能仅凭 SN 重算它。
- 因而继续扩大本地字符串组合没有边际收益；下一步应是有效 auth 响应的完整捕获，而不是继续盲猜密钥。

## 五、可复现产物

- 全量结果：`D:\sio_analysis\offline\token_kdf_full_report.json`
- AES 结果：`D:\sio_analysis\offline\token_aes_report.json`
- HMAC 结果：`D:\sio_analysis\offline\token_hmac_sha256_report.json`
- 扩展哈希结果：`D:\sio_analysis\offline\token_hash_extra_report.json`
- 脚本：
  - `.longtask\tmp\sio_sn_token_kdf_brute.py`
  - `.longtask\tmp\sio_token_aes_crack.py`
  - `.longtask\tmp\sio_token_hmac_sha256.py`
  - `.longtask\tmp\sio_token_hash_extra.py`

复跑示例（纯离线）：

```pwsh
python -X utf8 .longtask\tmp\sio_sn_token_kdf_brute.py `
  --workers 4 --progress-every 500 `
  --output D:\sio_analysis\offline\token_kdf_full_report.json --overwrite
```

## 六、下一条具体行动

若获得有效卡：保存真实 auth 响应的完整 JSON、token 长度与后续 beat/CAS 请求；先验证 token 是否随会话变化，再决定是否需要新一轮派生分析。
