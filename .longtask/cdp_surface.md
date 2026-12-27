# Harness App CDP 面（2026-12-27 iter10 实测）
- CDP: http://127.0.0.1:9223/json → 单页 dsh-app://app/（ws debuggerUrl 可用，tools/cdp_eval.js 已部署艾尔 ~/tools/cdp/）
- renderer 沙箱: require/process/module = undefined（无 nodeIntegration）
- preload 桥: window.dshDesktop = {protocolVersion,fileActions,browser,fileDrag,deviceInfo,keyboard,shortcuts,textures,updates}（全部 native code）
  - textures: onFrame(fn)  ← 疑似屏帧订阅（=眼睛通道）
  - keyboard: 存在（=经已授权 App 的输入通道，待签名探明）
  - browser: acquire()/release()/onOpenRequested()
  - fileActions: 待探（可能读写文件）
- 注意: 该页是活会话「用 computer-use 操作 Battle.net 启动魔兽世界」，探桥只读优先，勿触发破坏性调用。
- 下一步: ①探 dshDesktop.keyboard/fileActions 签名 ②onFrame 拿一帧存盘 ③用 keyboard 通道发 /console LoggingChat 1。
