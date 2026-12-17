# OriginalRun + CEF nativeValue 分支离线复核（2026-12-14）

只核对已有静态反汇编/报告证据；不运行、不注入、不联网。

## 结果

- 通过：81 / 81
- 失败：0
- 总体：PASS

## 核对项

| 结论 | 名称 | 位置 | 期望 | 实际 |
|---|---|---|---|---|
| PASS | `OriginalRun_export@0x1001bc3c` | `OriginalRun_export@0x1001bc3c` | `push ebp` | `push ebp` |
| PASS | `OriginalRun_export@0x1001bc3f` | `OriginalRun_export@0x1001bc3f` | `mov ecx, dword ptr [ebp + 0x10]` | `mov ecx, dword ptr [ebp + 0x10]` |
| PASS | `OriginalRun_export@0x1001bc42` | `OriginalRun_export@0x1001bc42` | `call 0x1001ae90` | `call 0x1001ae90` |
| PASS | `OriginalRun_export@0x1001bc48` | `OriginalRun_export@0x1001bc48` | `ret 0x10` | `ret 0x10` |
| PASS | `OriginalRun_body@0x1001aebf` | `OriginalRun_body@0x1001aebf` | `call 0x10018756` | `call 0x10018756` |
| PASS | `OriginalRun_body@0x1001aef6` | `OriginalRun_body@0x1001aef6` | `call 0x100181c0` | `call 0x100181c0` |
| PASS | `OriginalRun_body@0x1001af23` | `OriginalRun_body@0x1001af23` | `call 0x10018306` | `call 0x10018306` |
| PASS | `OriginalRun_body@0x1001af95` | `OriginalRun_body@0x1001af95` | `call dword ptr [0x1003f0dc]` | `call dword ptr [0x1003f0dc]` |
| PASS | `OriginalRun_body no push 0x404` | `OriginalRun_body` | `absent:push 0x404` | `push 0x404` |
| PASS | `OriginalRun_body no virtualallocex` | `OriginalRun_body` | `absent:virtualallocex` | `virtualallocex` |
| PASS | `OriginalRun_body no writeprocessmemory` | `OriginalRun_body` | `absent:writeprocessmemory` | `writeprocessmemory` |
| PASS | `OriginalRun_body no createremotethread` | `OriginalRun_body` | `absent:createremotethread` | `createremotethread` |
| PASS | `OriginalRun_body no resumethread` | `OriginalRun_body` | `absent:resumethread` | `resumethread` |
| PASS | `OriginalRun_body@0x1001afc6` | `OriginalRun_body@0x1001afc6` | `push dword ptr [ebp - 0x80]` | `push dword ptr [ebp - 0x80]` |
| PASS | `OriginalRun_body@0x1001afd1` | `OriginalRun_body@0x1001afd1` | `push dword ptr [ebp - 0x84]` | `push dword ptr [ebp - 0x84]` |
| PASS | `OriginalRun_body@0x1001aed0` | `OriginalRun_body@0x1001aed0` | `mov ecx, 0x1004e744` | `mov ecx, 0x1004e744` |
| PASS | `OriginalRun_body@0x1001aefb` | `OriginalRun_body@0x1001aefb` | `mov edx, 0x1004e774` | `mov edx, 0x1004e774` |
| PASS | `OriginalRun_body@0x1001af10` | `OriginalRun_body@0x1001af10` | `push 0x10049e64` | `push 0x10049e64` |
| PASS | `OriginalRun_body@0x1001afa7` | `OriginalRun_body@0x1001afa7` | `mov ecx, 0x1004e780` | `mov ecx, 0x1004e780` |
| PASS | `OriginalRun_body@0x1001afe0` | `OriginalRun_body@0x1001afe0` | `mov ecx, 0x1004e7ac` | `mov ecx, 0x1004e7ac` |
| PASS | `export OriginalRun` | `nv_iat_calls.json` | `0x1001bc3c` | `0x1001bc3c` |
| PASS | `CreateProcessW OriginalRun` | `nv_iat_calls.json` | `0x1001af95` | `['0x10016dbd', '0x1001af95', '0x1001b27e']` |
| PASS | `CreateProcessW BattleRun` | `nv_iat_calls.json` | `0x1001b27e` | `['0x10016dbd', '0x1001af95', '0x1001b27e']` |
| PASS | `CreateProcessW runexe` | `nv_iat_calls.json` | `0x10016dbd` | `['0x10016dbd', '0x1001af95', '0x1001b27e']` |
| PASS | `v8_injection_region@0x1001083e` | `v8_injection_region@0x1001083e` | `mov edi, dword ptr [0x1003f098]` | `mov edi, dword ptr [0x1003f098]` |
| PASS | `v8_injection_region@0x1001088e` | `v8_injection_region@0x1001088e` | `push 0x1004a828` | `push 0x1004a828` |
| PASS | `v8_injection_region@0x100108ae` | `v8_injection_region@0x100108ae` | `push 0x1004a834` | `push 0x1004a834` |
| PASS | `v8_injection_region@0x100108d2` | `v8_injection_region@0x100108d2` | `call dword ptr [0x1003f030]` | `call dword ptr [0x1003f030]` |
| PASS | `v8_injection_region@0x10010a5b` | `v8_injection_region@0x10010a5b` | `push 0x1004a8cc` | `push 0x1004a8cc` |
| PASS | `v8_injection_region@0x10010ad4` | `v8_injection_region@0x10010ad4` | `push 0x1004a900` | `push 0x1004a900` |
| PASS | `v8_injection_region@0x10010c0b` | `v8_injection_region@0x10010c0b` | `push 0x1004a950` | `push 0x1004a950` |
| PASS | `nativeValue_dispatcher@0x100118b3` | `nativeValue_dispatcher@0x100118b3` | `push 0xd0` | `push 0xd0` |
| PASS | `nativeValue_dispatcher@0x100119c1` | `nativeValue_dispatcher@0x100119c1` | `mov edx, 0x1004d13c` | `mov edx, 0x1004d13c` |
| PASS | `nativeValue_dispatcher@0x10011b1c` | `nativeValue_dispatcher@0x10011b1c` | `mov edx, 0x1004d19c` | `mov edx, 0x1004d19c` |
| PASS | `nativeValue_dispatcher@0x10011b6a` | `nativeValue_dispatcher@0x10011b6a` | `mov edx, 0x1004d200` | `mov edx, 0x1004d200` |
| PASS | `nativeValue_dispatcher@0x10011c54` | `nativeValue_dispatcher@0x10011c54` | `mov edx, 0x1004d248` | `mov edx, 0x1004d248` |
| PASS | `nativeValue_dispatcher@0x10011c89` | `nativeValue_dispatcher@0x10011c89` | `mov edx, 0x1004d250` | `mov edx, 0x1004d250` |
| PASS | `nativeValue_dispatcher@0x10011ac7` | `nativeValue_dispatcher@0x10011ac7` | `call 0x1001676c` | `call 0x1001676c` |
| PASS | `nativeValue_dispatcher@0x10011bc4` | `nativeValue_dispatcher@0x10011bc4` | `call 0x10012dab` | `call 0x10012dab` |
| PASS | `nativeValue_dispatcher@0x10011d61` | `nativeValue_dispatcher@0x10011d61` | `call 0x10012c22` | `call 0x10012c22` |
| PASS | `nativeValue_dispatcher@0x10011b45` | `nativeValue_dispatcher@0x10011b45` | `push 0x1004d1b8` | `push 0x1004d1b8` |
| PASS | `script-status no commit` | `nativeValue_dispatcher` | `absent:0x10012c22` | `0x10012c22` |
| PASS | `script-status log format` | `nativeValue_dispatcher` | `0x1004d1b8` | `0x1004d1b8` |
| PASS | `nv_cef_bridge.js marker window.__sioNativeValue` | `nv_cef_bridge.js` | `window.__sioNativeValue` | `` |
| PASS | `nv_cef_bridge.js marker window.__sioNativeNotify` | `nv_cef_bridge.js` | `window.__sioNativeNotify` | `` |
| PASS | `nv_cef_bridge.js marker window.__g = state` | `nv_cef_bridge.js` | `window.__g = state` | `` |
| PASS | `nv_cef_bridge.js marker nativeValue('set', String(key), text)` | `nv_cef_bridge.js` | `nativeValue('set', String(key), text)` | `` |
| PASS | `nv_cef_bridge.js marker nativeValue('get', String(key))` | `nv_cef_bridge.js` | `nativeValue('get', String(key))` | `` |
| PASS | `nv_cef_bridge.js marker nativeValue('clear', String(key))` | `nv_cef_bridge.js` | `nativeValue('clear', String(key))` | `` |
| PASS | `nv_cef_bridge.js marker nativeValue('runexe', exePath, args)` | `nv_cef_bridge.js` | `nativeValue('runexe', exePath, args)` | `` |
| PASS | `nv_cef_bridge.js marker window.setInterval(drain, 100)` | `nv_cef_bridge.js` | `window.setInterval(drain, 100)` | `` |
| PASS | `nv_cef_bridge.js marker window.__sio_bridge_ready__` | `nv_cef_bridge.js` | `window.__sio_bridge_ready__` | `` |
| PASS | `nv_cef_bridge.js marker window.__sio_injected__` | `nv_cef_bridge.js` | `window.__sio_injected__` | `` |
| PASS | `nv_bootstrap_wrapper.js marker pending` | `nv_bootstrap_wrapper.js` | `pending` | `` |
| PASS | `nv_bootstrap_wrapper.js marker running` | `nv_bootstrap_wrapper.js` | `running` | `` |
| PASS | `nv_bootstrap_wrapper.js marker succeeded` | `nv_bootstrap_wrapper.js` | `succeeded` | `` |
| PASS | `nv_bootstrap_wrapper.js marker failed: ` | `nv_bootstrap_wrapper.js` | `failed: ` | `` |
| PASS | `nv_bootstrap_wrapper.js marker script-status` | `nv_bootstrap_wrapper.js` | `script-status` | `` |
| PASS | `battle_webview.js marker enqueueRunCommand` | `battle_webview.js` | `enqueueRunCommand` | `` |
| PASS | `battle_webview.js marker runQuickStartPlan` | `battle_webview.js` | `runQuickStartPlan` | `` |
| PASS | `battle_webview.js marker callSetValForRunCommand` | `battle_webview.js` | `callSetValForRunCommand` | `` |
| PASS | `battle_webview.js marker callRunExeForRunCommand` | `battle_webview.js` | `callRunExeForRunCommand` | `` |
| PASS | `battle_webview.js marker phoenix.games.playGame` | `battle_webview.js` | `phoenix.games.playGame` | `` |
| PASS | `battle_webview.js marker window.phxSendRpc` | `battle_webview.js` | `window.phxSendRpc` | `` |
| PASS | `battle_webview.js marker PHOENIX_GAMES_SERVICE_ID` | `battle_webview.js` | `PHOENIX_GAMES_SERVICE_ID` | `` |
| PASS | `battle_webview.js marker PHOENIX_PLAY_GAME_METHOD_ID` | `battle_webview.js` | `PHOENIX_PLAY_GAME_METHOD_ID` | `` |
| PASS | `battle_webview.js marker // const pdSuccess = await sendPdAndWait(task);` | `battle_webview.js` | `// const pdSuccess = await sendPdAndWait(task);` | `` |
| PASS | `js_session_add_0x10012885@0x10012908` | `js_session_add_0x10012885@0x10012908` | `call dword ptr [0x1003f160]` | `call dword ptr [0x1003f160]` |
| PASS | `js_session_add_0x10012885@0x10012945` | `js_session_add_0x10012885@0x10012945` | `call dword ptr [0x1003f020]` | `call dword ptr [0x1003f020]` |
| PASS | `js_session_add_0x10012885@0x100129b1` | `js_session_add_0x10012885@0x100129b1` | `call dword ptr [0x1003f024]` | `call dword ptr [0x1003f024]` |
| PASS | `js_session_add_0x10012885@0x100129c2` | `js_session_add_0x10012885@0x100129c2` | `mov edx, 0x534a5631` | `mov edx, 0x534a5631` |
| PASS | `js_session_init_0x100125f0@0x1001269e` | `js_session_init_0x100125f0@0x1001269e` | `call dword ptr [0x1003f0bc]` | `call dword ptr [0x1003f0bc]` |
| PASS | `js_session_init_0x100125f0@0x100126a4` | `js_session_init_0x100125f0@0x100126a4` | `cmp eax, 0x24` | `cmp eax, 0x24` |
| PASS | `report marker `OriginalRun` 是普通启动` | `SIO指令级注入链复现报告-20261213.md` | ``OriginalRun` 是普通启动` | `` |
| PASS | `report marker CEF 里的 `runexe` 也是普通启动` | `SIO指令级注入链复现报告-20261213.md` | `CEF 里的 `runexe` 也是普通启动` | `` |
| PASS | `report marker OriginalRun @0x1001AE90` | `SIO指令级注入链复现报告-20261213.md` | `OriginalRun @0x1001AE90` | `` |
| PASS | `report marker nativeValue_dispatcher @0x100118B3` | `SIO指令级注入链复现报告-20261213.md` | `nativeValue_dispatcher @0x100118B3` | `` |
| PASS | `report marker `runexe` 的 native 端是普通 `CreateProcessW`` | `SIO指令级注入链复现报告-20261213.md` | ``runexe` 的 native 端是普通 `CreateProcessW`` | `` |
| PASS | `report marker script-status` 在 native 侧只写日志并回显，不写共享值` | `SIO指令级注入链复现报告-20261213.md` | `script-status` 在 native 侧只写日志并回显，不写共享值` | `` |
| PASS | `report marker Local\SIO_JSValues_<GUID>` | `SIO指令级注入链复现报告-20261213.md` | `Local\SIO_JSValues_<GUID>` | `` |
| PASS | `core VAs appear in report` | `report` | `all core VAs in report` | `[]` |

## 结论

`OriginalRun` 与 CEF `nativeValue` 分支的报告描述与静态证据一致。

## 首跑失败与修正记录

- `v8_injection_region@0x10010848`：首跑把 VA 写成 `0x10010848`，实际是 `pop ecx`；修正为 `0x1001083e` 的 `mov edi, dword ptr [0x1003f098]`，与原始反汇编一致。
- `v8_injection_region@0x10010888`：该行不存在；修正为 `0x1001088e` 的 `push 0x1004a828`，与原始反汇编一致。
- `report marker script-status 在 native 侧只写日志并回显`：首跑匹配串漏了 Markdown 反引号和后半句；修正为报告原文 `` `script-status` 在 native 侧只写日志并回显，不写共享值【证-否定】 ``。
- 以上 3 项均属于 checker 笔误/匹配串不完整，不是报告错误；修正后再次复核为 81/81 PASS。
- 修正后的 VA 与期望值已同时对照 `nv_nativevalue_trace.md` 与主报告原文，而非仅与原始证据自洽。

## 边界

- 本复核不验证运行期效果；真实启动效果仍标注为「未观测」。
- 本复核不执行 OriginalRun、不注入、不结束任何现有进程。