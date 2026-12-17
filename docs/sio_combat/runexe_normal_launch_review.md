# runexe 普通启动分支离线复核（2026-12-14）

只核对已有静态反汇编/报告证据；不运行、不注入、不联网。

## 结果

- 通过：44 / 44
- 失败：0
- 总体：PASS

## 核对项

| 结论 | 名称 | 位置 | 期望 | 实际 |
|---|---|---|---|---|
| PASS | `nv.dat sha256` | `D:\sio_analysis\runtime\data\nv.dat` | `945eb4fcd3c6576652c53cd239777e5fabeedcba78470842e180f227255d3944` | `945eb4fcd3c6576652c53cd239777e5fabeedcba78470842e180f227255d3944` |
| PASS | `nv.dat size` | `D:\sio_analysis\runtime\data\nv.dat` | `367616` | `367616` |
| PASS | `dispatcher runexe string` | `nativeValue_dispatcher` | `0x1004d13c` | `0x1004d13c` |
| PASS | `dispatcher edge to runexe body` | `nativeValue_dispatcher` | `call 0x1001676c` | `call 0x1001676c` |
| PASS | `runexe_body@0x1001676c` | `runexe_body@0x1001676c` | `push 0x11c` | `push 0x11c` |
| PASS | `runexe_body@0x10016785` | `runexe_body@0x10016785` | `cmp dword ptr [esi + 0x10], 0` | `cmp dword ptr [esi + 0x10], 0` |
| PASS | `runexe_body@0x1001678f` | `runexe_body@0x1001678f` | `cmp dword ptr [esi + 0x10], 0x7ffc` | `cmp dword ptr [esi + 0x10], 0x7ffc` |
| PASS | `WideCharToMultiByte call` | `runexe_body@0x10016894` | `call dword ptr [0x1003f038]` | `call dword ptr [0x1003f038]` |
| PASS | `.exe suffix check` | `runexe_body@0x10016c4e` | `push 0x1004ddd0` | `push 0x1004ddd0` |
| PASS | `GetFileAttributesW call` | `runexe_body@0x10016c74` | `call dword ptr [0x1003f04c]` | `call dword ptr [0x1003f04c]` |
| PASS | `STARTUPINFOW.cb=0x44` | `runexe_body@0x10016d60` | `mov dword ptr [ebp - 0xd0], 0x44` | `mov dword ptr [ebp - 0xd0], 0x44` |
| PASS | `zero arg 0x10016db6` | `runexe_body@0x10016db6` | `push ebx` | `push ebx` |
| PASS | `zero arg 0x10016db7` | `runexe_body@0x10016db7` | `push ebx` | `push ebx` |
| PASS | `zero arg 0x10016db8` | `runexe_body@0x10016db8` | `push ebx` | `push ebx` |
| PASS | `zero arg 0x10016db9` | `runexe_body@0x10016db9` | `push ebx` | `push ebx` |
| PASS | `zero arg 0x10016dba` | `runexe_body@0x10016dba` | `push ebx` | `push ebx` |
| PASS | `CreateProcessW call` | `runexe_body@0x10016dbd` | `call dword ptr [0x1003f0dc]` | `call dword ptr [0x1003f0dc]` |
| PASS | `GetLastError on launch failure` | `runexe_body@0x10016dc7` | `call dword ptr [0x1003f104]` | `call dword ptr [0x1003f104]` |
| PASS | `CloseHandle IAT preload` | `runexe_body@0x10016ded` | `mov esi, dword ptr [0x1003f01c]` | `mov esi, dword ptr [0x1003f01c]` |
| PASS | `CloseHandle process handle` | `runexe_body@0x10016df3` | `call esi` | `call esi` |
| PASS | `CloseHandle thread handle` | `runexe_body@0x10016dfb` | `call esi` | `call esi` |
| PASS | `runexe_body no push 0x404` | `runexe_body` | `absent:push 0x404` | `push 0x404` |
| PASS | `runexe_body no virtualallocex` | `runexe_body` | `absent:virtualallocex` | `virtualallocex` |
| PASS | `runexe_body no writeprocessmemory` | `runexe_body` | `absent:writeprocessmemory` | `writeprocessmemory` |
| PASS | `runexe_body no createremotethread` | `runexe_body` | `absent:createremotethread` | `createremotethread` |
| PASS | `runexe_body no resumethread` | `runexe_body` | `absent:resumethread` | `resumethread` |
| PASS | `runexe_body no call 0x10016e1f` | `runexe_body` | `absent:call 0x10016e1f` | `call 0x10016e1f` |
| PASS | `runexe_body no call 0x1001656b` | `runexe_body` | `absent:call 0x1001656b` | `call 0x1001656b` |
| PASS | `runexe_body no call 0x100186b7` | `runexe_body` | `absent:call 0x100186b7` | `call 0x100186b7` |
| PASS | `CreateProcessW within captured body` | `runexe_body` | `0x10016dbd <= last VA` | `last=0x10016e1e` |
| PASS | `IAT CreateProcessW includes runexe` | `nv_iat_calls.json` | `0x10016dbd` | `['0x10016dbd', '0x1001af95', '0x1001b27e']` |
| PASS | `IAT VirtualAllocEx remains BattleRun-only` | `nv_iat_calls.json` | `0x10016e68` | `['0x10016e68']` |
| PASS | `IAT WriteProcessMemory remains BattleRun-only` | `nv_iat_calls.json` | `0x10016e9c` | `['0x10016e9c']` |
| PASS | `IAT CreateRemoteThread remains BattleRun-only` | `nv_iat_calls.json` | `0x1001667d,0x10016f02` | `['0x1001667d', '0x10016f02']` |
| PASS | `IAT ResumeThread remains coordinator-side` | `nv_iat_calls.json` | `0x100186b7` | `['0x100186b7', '0x100214f5', '0x100219a0']` |
| PASS | `bridge runexe call` | `nv_cef_bridge.js` | `nativeValue('runexe', exePath, args)` | `` |
| PASS | `battle_webview.js marker callRunExeForRunCommand` | `battle_webview.js` | `callRunExeForRunCommand` | `` |
| PASS | `battle_webview.js marker --run-game` | `battle_webview.js` | `--run-game` | `` |
| PASS | `battle_webview.js marker --task` | `battle_webview.js` | `--task` | `` |
| PASS | `report marker CEF 里的 `runexe` 也是普通启动` | `SIO指令级注入链复现报告-20261213.md` | `CEF 里的 `runexe` 也是普通启动` | `` |
| PASS | `report marker | `0x10016DBD` | CEF `nativeValue("runexe")` | `0` | 普通启动` | `SIO指令级注入链复现报告-20261213.md` | `| `0x10016DBD` | CEF `nativeValue("runexe")` | `0` | 普通启动` | `` |
| PASS | `report marker `runexe` 主体 `0x1001676C` 到 `0x10016DBD` 是同一函数内连续控制流` | `SIO指令级注入链复现报告-20261213.md` | ``runexe` 主体 `0x1001676C` 到 `0x10016DBD` 是同一函数内连续控制流` | `` |
| PASS | `report marker `runexe` 的 native 端是普通 `CreateProcessW`，不是注入器` | `SIO指令级注入链复现报告-20261213.md` | ``runexe` 的 native 端是普通 `CreateProcessW`，不是注入器` | `` |
| PASS | `report marker `runexe` 仍只是普通进程启动，不构成注入` | `SIO指令级注入链复现报告-20261213.md` | ``runexe` 仍只是普通进程启动，不构成注入` | `` |

## 结论

`runexe` 主体到普通启动函数的报告描述与静态证据一致：`0x100119C1 → 0x1001676C → 0x10016DBD`，`dwCreationFlags=0`，无 `VirtualAllocEx / WriteProcessMemory / CreateRemoteThread / ResumeThread` 边。

## 边界

- 本复核不验证运行期效果；真实启动效果仍标注为「未观测」。
- 本复核不执行 runexe、不启动战网或 SIO.Client，不注入，不结束任何现有进程。
- 已确认样本 `nv.dat` SHA256 与第十八轮报告基线一致。
