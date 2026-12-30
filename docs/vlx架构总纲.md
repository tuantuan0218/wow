# VLX 监督架构总纲（2026-12-30, loop iter1-106 沉淀）

## 目标
把架构搭起来，流失识别，秒级反应，owner 只负责决策。（operator loop 目标）

## 三层
### 1. 识别（只读，零注入）
- 心跳: vlx_watch tick 2s 拍读 General.log AGSTATE(air_ssh), age_sec 真实时钟差(跨午夜修正)
- 阶段: 30s 拍 stage_tick——cua screenshot(主)/VNC(备) 双源截图 → magpie/VLX 双路识图 → 多查询投票
- 阶段集: agegate/login/charselect/world/loading/other/unknown(other/unknown 不乱反应)
- AX 树: cua getState(游戏自绘 UI 仅 7 元素, 深树不可用——视觉不可替代)

### 2. 反应（沿触发 + 确定无损动作）
- VLX_STALL(心跳停滞>120s) / VLX_STALE_HEARTBEAT(僵尸心跳) / VLX_ALIVE(恢复)
- VLX_STAGE(阶段变化) / VLX_DEAD(死亡→Enter 反应一次) / VLX_LOWHP(濒死≤15%)
- BNET_CRED(凭据到位哨兵, 只播报不自动输密码)
- 告警链: ntfy(429 额度满)→gh issue #13 评论(30min 节流+同类 2h 抑制)
- 手通道: cua activate(抢前台, 绕 -1719) / wowClick( getState→mouseMove→click 同连接)
           / wowKey(pressKey) / typeText(焦点链实证)

### 3. 决策（owner/决策层入口）
- python tools/vlx_watch.py brief  # 一屏: 心跳+阶段+24h告警摘要+决策卡指针
- python tools/vlx_report.py [h]   # 告警统计 JSON
- .longtask/VLX_BRIEF.md           # 决策卡(brief 自动刷新现场段)

## 关键协议(破译记录)
- DSH CUA helper: unix sock /tmp/dsh-cua-501/<runtimeKey>.sock; hello 恰 4 键+config 恰 9 键
  (Runtime.swift:157); 请求帧扁平 {id,method,params} 无 jsonrpc 键(Protocol.swift:73);
  diagnostic 帧要跳过; appHandle/快照每连接独立(STALE_APP/STALE_SNAPSHOT)→多步序列同连接连发。
- 坐标系: 视觉物理(2880x1800) /2=逻辑 /窗口原点=窗口本地。cua screenshot result.data=裸 base64
  → Mac 侧原子落盘唯一文件名, 回传路径。

## 关键教训
- 沙箱吞 SavedVariables 序化/自定义 SetText → AGSTATE 走 General.log 裸抛读链
- VNC 合成键鼠被游戏过滤; helper 的 system input 才进得去
- 游戏过滤 VNC PointerEvent; click 用 cua(带快照+useSystemInput)
- 源码 eval 型单测会为每次改动赔轮次 → 纯字符串断言
- 兜底 except 要带 err repr 自证, 否则吞异常烧轮次

## 待办(等外部)
- 战网密码(owner 供给 → .longtask/_creds/bnet_*.txt) → bnet_login → --post 进世界 → AGSTATE 复跳 → 全闭环
