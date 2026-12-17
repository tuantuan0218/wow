# BattleRun 注入链离线复核（2026-12-14）

只核对已有静态反汇编/报告证据；不运行、不注入、不联网。

## 结果

- 通过：63 / 63
- 失败：0
- 总体：PASS

## 核对项

| 结论 | 名称 | 位置 | 期望 | 实际 |
|---|---|---|---|---|
| PASS | `BattleRun_export@0x1001bc4b` | `BattleRun_export@0x1001bc4b` | `push ebp` | `push ebp` |
| PASS | `BattleRun_export@0x1001bc4e` | `BattleRun_export@0x1001bc4e` | `mov ecx, dword ptr [ebp + 0x10]` | `mov ecx, dword ptr [ebp + 0x10]` |
| PASS | `BattleRun_export@0x1001bc51` | `BattleRun_export@0x1001bc51` | `call 0x1001aff0` | `call 0x1001aff0` |
| PASS | `BattleRun_export@0x1001bc57` | `BattleRun_export@0x1001bc57` | `ret 0x10` | `ret 0x10` |
| PASS | `OriginalRun_export@0x1001bc3c` | `OriginalRun_export@0x1001bc3c` | `push ebp` | `push ebp` |
| PASS | `OriginalRun_export@0x1001bc3f` | `OriginalRun_export@0x1001bc3f` | `mov ecx, dword ptr [ebp + 0x10]` | `mov ecx, dword ptr [ebp + 0x10]` |
| PASS | `OriginalRun_export@0x1001bc42` | `OriginalRun_export@0x1001bc42` | `call 0x1001ae90` | `call 0x1001ae90` |
| PASS | `OriginalRun_export@0x1001bc48` | `OriginalRun_export@0x1001bc48` | `ret 0x10` | `ret 0x10` |
| PASS | `BattleRun_body@0x1001b274` | `BattleRun_body@0x1001b274` | `push 0x404` | `push 0x404` |
| PASS | `BattleRun_body@0x1001b27e` | `BattleRun_body@0x1001b27e` | `call dword ptr [0x1003f0dc]` | `call dword ptr [0x1003f0dc]` |
| PASS | `OriginalRun_body@0x1001af95` | `OriginalRun_body@0x1001af95` | `call dword ptr [0x1003f0dc]` | `call dword ptr [0x1003f0dc]` |
| PASS | `BattleRun_post@0x10018675` | `BattleRun_post@0x10018675` | `call 0x10016e1f` | `call 0x10016e1f` |
| PASS | `BattleRun_post@0x1001869f` | `BattleRun_post@0x1001869f` | `call 0x1001656b` | `call 0x1001656b` |
| PASS | `BattleRun_post@0x100186b7` | `BattleRun_post@0x100186b7` | `call dword ptr [0x1003f0d8]` | `call dword ptr [0x1003f0d8]` |
| PASS | `load_dl@0x10016e68` | `load_dl@0x10016e68` | `call dword ptr [0x1003f0e4]` | `call dword ptr [0x1003f0e4]` |
| PASS | `load_dl@0x10016e9c` | `load_dl@0x10016e9c` | `call dword ptr [0x1003f0e0]` | `call dword ptr [0x1003f0e0]` |
| PASS | `load_dl@0x10016f02` | `load_dl@0x10016f02` | `call dword ptr [0x1003f0d0]` | `call dword ptr [0x1003f0d0]` |
| PASS | `load_dl@0x10016f67` | `load_dl@0x10016f67` | `call dword ptr [0x1003f1c0]` | `call dword ptr [0x1003f1c0]` |
| PASS | `load_dl@0x10016fa6` | `load_dl@0x10016fa6` | `call dword ptr [0x1003f0c8]` | `call dword ptr [0x1003f0c8]` |
| PASS | `initialize@0x10016593` | `initialize@0x10016593` | `call dword ptr [0x1003f0c4]` | `call dword ptr [0x1003f0c4]` |
| PASS | `initialize@0x100165bd` | `initialize@0x100165bd` | `call dword ptr [0x1003f074]` | `call dword ptr [0x1003f074]` |
| PASS | `initialize@0x10016614` | `initialize@0x10016614` | `call dword ptr [0x1003f0cc]` | `call dword ptr [0x1003f0cc]` |
| PASS | `initialize@0x1001664e` | `initialize@0x1001664e` | `call dword ptr [0x1003f0d4]` | `call dword ptr [0x1003f0d4]` |
| PASS | `initialize@0x1001667d` | `initialize@0x1001667d` | `call dword ptr [0x1003f0d0]` | `call dword ptr [0x1003f0d0]` |
| PASS | `initialize@0x10016693` | `initialize@0x10016693` | `call dword ptr [0x1003f1c0]` | `call dword ptr [0x1003f1c0]` |
| PASS | `initialize@0x100166b1` | `initialize@0x100166b1` | `call dword ptr [0x1003f0c8]` | `call dword ptr [0x1003f0c8]` |
| PASS | `remote_init_once_entry@0x10016478` | `remote_init_once_entry@0x10016478` | `push 0` | `push 0` |
| PASS | `remote_init_once_entry@0x1001647c` | `remote_init_once_entry@0x1001647c` | `push 0x100164a0` | `push 0x100164a0` |
| PASS | `remote_init_once_entry@0x10016486` | `remote_init_once_entry@0x10016486` | `call dword ptr [0x1003f0c0]` | `call dword ptr [0x1003f0c0]` |
| PASS | `runexe_body@0x10016dbd` | `runexe_body@0x10016dbd` | `call dword ptr [0x1003f0dc]` | `call dword ptr [0x1003f0dc]` |
| PASS | `export BattleRun` | `nv_iat_calls.json` | `0x1001bc4b` | `0x1001bc4b` |
| PASS | `export OriginalRun` | `nv_iat_calls.json` | `0x1001bc3c` | `0x1001bc3c` |
| PASS | `CreateProcessW BattleRun` | `nv_iat_calls.json` | `0x1001b27e` | `['0x10016dbd', '0x1001af95', '0x1001b27e']` |
| PASS | `CreateProcessW OriginalRun` | `nv_iat_calls.json` | `0x1001af95` | `['0x10016dbd', '0x1001af95', '0x1001b27e']` |
| PASS | `CreateProcessW runexe` | `nv_iat_calls.json` | `0x10016dbd` | `['0x10016dbd', '0x1001af95', '0x1001b27e']` |
| PASS | `VirtualAllocEx` | `nv_iat_calls.json` | `0x10016e68` | `['0x10016e68']` |
| PASS | `WriteProcessMemory` | `nv_iat_calls.json` | `0x10016e9c` | `['0x10016e9c']` |
| PASS | `CreateRemoteThread load/init` | `nv_iat_calls.json` | `0x1001667d,0x10016f02` | `['0x1001667d', '0x10016f02']` |
| PASS | `ResumeThread` | `nv_iat_calls.json` | `0x100186b7` | `['0x100186b7', '0x100214f5', '0x100219a0']` |
| PASS | `string ROOT_CMD` | `nv_iat_calls.json` | `0x1004debc` | `0x1004debc` |
| PASS | `string ROOT_CURRENT_VAR` | `nv_iat_calls.json` | `0x1004ded0` | `0x1004ded0` |
| PASS | `string SIO_NV_LAUNCH_MODE` | `nv_iat_calls.json` | `0x1004de7c` | `0x1004de7c` |
| PASS | `js_session_add_0x10012885@0x10012908` | `js_session_add_0x10012885@0x10012908` | `call dword ptr [0x1003f160]` | `call dword ptr [0x1003f160]` |
| PASS | `js_session_add_0x10012885@0x10012945` | `js_session_add_0x10012885@0x10012945` | `call dword ptr [0x1003f020]` | `call dword ptr [0x1003f020]` |
| PASS | `js_session_add_0x10012885@0x100129b1` | `js_session_add_0x10012885@0x100129b1` | `call dword ptr [0x1003f024]` | `call dword ptr [0x1003f024]` |
| PASS | `js_session_add_0x10012885@0x100129c2` | `js_session_add_0x10012885@0x100129c2` | `mov edx, 0x534a5631` | `mov edx, 0x534a5631` |
| PASS | `nativeValue_dispatcher@0x100119c1` | `nativeValue_dispatcher@0x100119c1` | `mov edx, 0x1004d13c` | `mov edx, 0x1004d13c` |
| PASS | `nativeValue_dispatcher@0x10011b1c` | `nativeValue_dispatcher@0x10011b1c` | `mov edx, 0x1004d19c` | `mov edx, 0x1004d19c` |
| PASS | `nativeValue_dispatcher@0x10011b6a` | `nativeValue_dispatcher@0x10011b6a` | `mov edx, 0x1004d200` | `mov edx, 0x1004d200` |
| PASS | `nativeValue_dispatcher@0x10011c54` | `nativeValue_dispatcher@0x10011c54` | `mov edx, 0x1004d248` | `mov edx, 0x1004d248` |
| PASS | `nativeValue_dispatcher@0x10011c89` | `nativeValue_dispatcher@0x10011c89` | `mov edx, 0x1004d250` | `mov edx, 0x1004d250` |
| PASS | `nativeValue_dispatcher@0x10011d61` | `nativeValue_dispatcher@0x10011d61` | `call 0x10012c22` | `call 0x10012c22` |
| PASS | `nativeValue_dispatcher@0x10011bc4` | `nativeValue_dispatcher@0x10011bc4` | `call 0x10012dab` | `call 0x10012dab` |
| PASS | `nativeValue_dispatcher@0x10011ac7` | `nativeValue_dispatcher@0x10011ac7` | `call 0x1001676c` | `call 0x1001676c` |
| PASS | `report marker BattleRun @0x1001BC4B` | `SIO指令级注入链复现报告-20261213.md` | `BattleRun @0x1001BC4B` | `` |
| PASS | `report marker CreateProcessW(flags=0x404)` | `SIO指令级注入链复现报告-20261213.md` | `CreateProcessW(flags=0x404)` | `` |
| PASS | `report marker load-dll @0x10016E1F` | `SIO指令级注入链复现报告-20261213.md` | `load-dll @0x10016E1F` | `` |
| PASS | `report marker initialize @0x1001656B` | `SIO指令级注入链复现报告-20261213.md` | `initialize @0x1001656B` | `` |
| PASS | `report marker 0x100186B7` 执行 `ResumeThread`` | `SIO指令级注入链复现报告-20261213.md` | `0x100186B7` 执行 `ResumeThread`` | `` |
| PASS | `report marker OriginalRun @0x1001AE90` | `SIO指令级注入链复现报告-20261213.md` | `OriginalRun @0x1001AE90` | `` |
| PASS | `report marker `runexe` 的 native 端是普通 `CreateProcessW`` | `SIO指令级注入链复现报告-20261213.md` | ``runexe` 的 native 端是普通 `CreateProcessW`` | `` |
| PASS | `report marker 不能把节区存在等同于运行期已挂钩` | `SIO指令级注入链复现报告-20261213.md` | `不能把节区存在等同于运行期已挂钩` | `` |
| PASS | `core chain VAs appear in report` | `report` | `all core chain VAs in report` | `[]` |

## 结论

报告中的 BattleRun 链与静态证据逐项一致。

## 边界

- 本复核不验证运行期效果；真实启动效果仍标注为「未观测」。
- 本复核不执行 BattleRun、不注入、不结束任何现有进程。