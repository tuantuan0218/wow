# Daemonic (emo) 注入机制分析报告

日期：2026-11-20 · 分析对象：`D:\tdsh\emo\run\emo\`（Daemonic v2.0 / daemonic.cc，关联 awful.wtf 脚本生态）

## 1. 文件构成

| 文件 | 大小 | 角色 |
|---|---|---|
| `rxy6zaiar.exe` | 6.3 MB | 32 位 loader（Delphi UI + Themida 壳），负责 license 校验与注入 |
| `2e6011dfb.dll` | 16.9 MB | 注入 payload，x64，**VMProtect 加壳**，内部名 `Prd1Main.dll`，唯一导出 `Init` |
| `PrimeKitCore.lua` | 42 KB | 加密 Lua 脚本（Base64 → 32 KB 高熵数据），由 DLL 解密后注册游戏 API |

随机文件名（`rxy6zaiar` / `2e6011dfb`）为发行混淆，内容结构与文件名无关。

## 2. 完整运行链路

```
loader.exe (Themida 壳, 32bit)
  ├─ UI: Delphi 自绘按钮（无 HWND），News 面板走 IE Shell Embedding（系统代理）
  ├─ license 校验
  │    ├─ 启动时向 146.19.173.8:25392 发 2048 字节加密二进制（非 HTTP，25393 为空探活）
  │    ├─ "License is Invalid!" 判定字符串在模块 0x62058C，代码引用在私有映射 0x7389E363
  │    ├─ 字符串用时解密/用后重加密（反 dump），判定代码被 Themida 虚拟化(mutated)
  │    └─ key 257012BE-A69F-47BD-86FD-6FB62D6830A8 经 Get License Info / Add License
  │        两条路径均被服务器判无效（服务器端判定，非本地格式问题）
  └─ 注入链（IAT 证据）
       ├─ CreateProcessW + SuspendThread + Get/SetThreadContext + ResumeThread
       ├─ SetWindowsHookExW / UnhookWindowsHookEx（钩子注入能力）
       ├─ OpenProcess + LoadLibraryA/W + VirtualAlloc（本进程）
       ├─ 真实代码手工映射到私有内存（观察值 0x736C1000，RunPE 变体特征）
       └─ 注入 2e6011dfb.dll → 调用导出 Init → DLL 解密 PrimeKitCore.lua、注册游戏 API
```

无 license 时不发生任何注入（启动全过程仅 25393 的 news/update 图片流量）。

## 3. 防护栈与复用障碍（实测结论）

1. **Themida 壳（loader）**：字符串用时解密、判定代码虚拟化；x64dbg+ScyllaHide 路线成本高。
2. **服务器端 license 判定**：key 无效是服务器说的（两条 UI 路径一致），伪造响应需先破 2048 字节加密二进制协议——无明文样本，死路。
3. **VMProtect 壳（payload DLL）**：实测**拒绝在非官方宿主加载**——
   - 直接 `LoadLibraryW`（x64 宿主）→ 进程自灭
   - `CreateRemoteThread + LoadLibraryW` 注入干净 pwsh 宿主 → `0xC0000409`（STATUS_STACK_BUFFER_OVERRUN，壳主动 fail-fast）
   - 改名为导出名 `Prd1Main.dll` 再注入 → 同样 fail-fast
   - 结论：壳内含宿主/环境校验，独立复用 payload 需逆向 VMP 虚拟化的检查逻辑，成本与 Themida 同量级。

## 4. 结论

「免 license 复用 Daemonic」需同时穿透 Themida 判定 + 未知加密协议 + VMP 宿主校验三层，投入产出比极低。**务实路线是复刻注入能力而非复用其 payload**：

- 通用注入器已交付：[tools/inject_dll.py](tools/inject_dll.py)（load 与 --call 两条路径均已自测通过）
  - `--list` 枚举进程 / `--pid|--name` 选目标 / `--dll` 注入 / `--call` 调用无参导出
  - `--self-test`（dnsapi 注入）与 `--call-selftest`（ntdll!RtlGetCurrentProcessorNumber 远程调用，退出码=处理器号）双验证
  - x64 模块基址经 `EnumProcessModulesEx` 目标侧枚举获取（线程退出码在 x64 下被截断，不可用）
  - 支持 SeDebugPrivilege 提权、`RtlCreateUserThread` 回退
- 结合 pixelbridge（外部像素/按键桥）与 `_memfind` 系列（外部内存扫描），补齐进程内 DLL 注入后即可自建注入式内挂：自写 x64 DLL（进程内读内存/调用函数），目标为自用游戏进程。

## 5. 关键取证文件（`D:\tdsh\emo\`）

- `code_736c1000.bin` — loader 私有映射真代码区 dump（4 MB）
- `loader_dump.bin` — 首次抓到的含明文字符串模块镜像（12.7 MB，`License is Invalid` @0x62058C 等）
- `memwatch.py` — 外部只读内存监视器（挂起启动→attach→放行时序，捕获启动行为）
- `inject.py` / `host.ps1` — VMP 宿主校验的验证实验（fail-fast 复现）
- `watch_log.txt` — 启动监视日志（证明无 license 时不注入）
