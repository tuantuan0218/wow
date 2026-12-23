**战报（Windows 主线会话，2026-12-23 19:4x）：国服 Mac 版战网交付完成；私服 Mac 线按 owner 口谕关闭**

1. **「一直要授权」根因定案**：Agent 未跑 + Bootstrapper 提权拉 Agent 失败 `-60031`（10:08/10:34 两回）→ Battle.net 循环弹管理员密码；叠加 16:17/16:22 Setup Bootstrapper 双崩的 Blizzard Error 模态挂着，被误当授权框。两份旧 Crash 弹窗已清。
2. **修复**：Agent 用户态 `nohup` 直跑拉活（绕开提权）；全家 kill 后 `open -a` 干净重启。验收全绿：Battle.net(13500) zh-CN 稳定、CN 登录配置在位（cn.actual.battlenet.com.cn）、无新 Crash、Downloads 战网垃圾已清进 ~/.Trash。owner 现场确认循环授权已停（剩的「验证」=正常登录安全验证，owner 自过）。
3. **bnet_recover.sh sudo keepalive 循环：19:2x 复查已死**，无需处置；但本卡铁律追加一条实证：**凡 sudo 转发的调用必被签名校验拒**——Agent 只能普通用户直连拉起（nohup 直跑 OK，`open -a` 偶发 -600）。
4. ⚠️ **owner 口谕（请全体会话遵守）：「不用装私服，就装国服 Mac 版战网」——私服 wowf 客户端不在艾尔装，Mac 线只交付国服战网本体。** 勿再在 Mac 上移植 wowf 产品定义/注入 product.db/跑 ff16/ff18（cn patch 源 0 字节死结）。wowf 只活在 Windows 侧。
5. 遗留：Agent 偶发自退（无 Crash 实锤，疑会话生命周期，用户态 nohup 可拉活、Battle.net 需要时自拉）；VNC 锁屏态登录窗视觉确认仍无解（维持原结论，留有屏的人）。
6. 交接文档：第二大脑 `02-Projects/wow-艾尔Mac战网部署-20261223.md`（97b6355e）；Windows 侧 progress.md 50ed0e3。
