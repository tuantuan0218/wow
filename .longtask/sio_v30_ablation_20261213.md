# SIO v30 字段消融矩阵报告（2026-12-13）

> 范围：本地 127.0.0.1:443 MITM，未请求实时服务器。
> 目标：定位假 auth 响应中哪个字段是授权状态建立的判别量。

## 一、实验设计

- 引擎：`SIO.Client.exe` 本地启动，服务器 `ST-04`。
- 基线响应：完整 JWT + 常见授权字段簇（token/expires/limit/type/plan/data/user/license/auth/result/sn/message/msg/success/ok）。
- 每轮仅删除一个字段（含嵌套对象内的同名字段），点击「验证登录」，采集 UI 授权字段与引擎日志。
- 16 轮全部成功发出 auth，响应 HTTP OK，`Auth result, code:0, desc:Success`。

## 二、结果

| 变体 | 帐户类型 | 到期时间 | 有效开数 | 许可证号 |
|---|---:|---:|---:|---:|
| v0_baseline | - | - | 空 | 空 |
| v30_ablate_token | - | - | 空 | 空 |
| v30_ablate_expires | - | - | 空 | 空 |
| v30_ablate_limit | - | - | 空 | 空 |
| v30_ablate_type | - | - | 空 | 空 |
| v30_ablate_plan | - | - | 空 | 空 |
| v30_ablate_data | - | - | 空 | 空 |
| v30_ablate_user | - | - | 空 | 空 |
| v30_ablate_license | - | - | 空 | 空 |
| v30_ablate_auth | - | - | 空 | 空 |
| v30_ablate_result | - | - | 空 | 空 |
| v30_ablate_sn | - | - | 空 | 空 |
| v30_ablate_message | - | - | 空 | 空 |
| v30_ablate_msg | - | - | 空 | 空 |
| v30_ablate_success | - | - | 空 | 空 |
| v30_ablate_ok | - | - | 空 | 空 |

## 三、结论

1. **单独删除以上 16 个字段，没有一个是授权状态判别量。** UI 全部保持 `-`，没有一次进入许可证状态。
2. 结合第十三轮 1,970,100 次离线派生/加密测试零命中，**继续改假 auth 响应字段形态没有边际收益**。
3. 结论进一步收敛：缺失的不是响应 JSON 的某个字段，而是**有效授权凭证**。有效凭证应由真实 auth 成功响应建立。

## 四、产物

- 原始 UI 树/点击/日志：`D:\sio_analysis\offline\v30_ablate_results.jsonl`
- 提取字段结果：`D:\sio_analysis\offline\v30_ablate_fields.json`
- 实验脚本：`.longtask\tmp\sio_v30_ablate_run.py`、`.longtask\tmp\sio_v30_ablate_parse.py`

## 五、清理

- 实验后 443 无监听，hosts 中 `smart-linemshk.veloxen-nice.com` 已移除并刷新 DNS。
- SIO tmp 引擎=0，mitm 进程=0。
- hosts 备份：`.longtask\backups\hosts.bak-v30-ablate-20261213-0910`
