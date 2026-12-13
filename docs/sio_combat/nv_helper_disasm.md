# nv.dat BattleRun 辅助函数静态反汇编

## get_config_0x10017005 @ `0x10017005`

```asm
0x10017005  64a12c000000         mov eax, dword ptr fs:[0x2c]
0x1001700b  8b0dc4630510         mov ecx, dword ptr [0x100563c4]
0x10017011  57                   push edi
0x10017012  bf306f0510           mov edi, 0x10056f30
0x10017017  8b0c88               mov ecx, dword ptr [eax + ecx*4]
0x1001701a  a1806f0510           mov eax, dword ptr [0x10056f80]
0x1001701f  3b8104000000         cmp eax, dword ptr [ecx + 4]
0x10017025  7e55                 jle 0x1001707c
0x10017027  56                   push esi
0x10017028  be806f0510           mov esi, 0x10056f80
0x1001702d  56                   push esi
0x1001702e  e8d1590000           call 0x1001ca04
0x10017033  833d806f0510ff       cmp dword ptr [0x10056f80], -1
0x1001703a  59                   pop ecx
0x1001703b  753e                 jne 0x1001707b
0x1001703d  8bcf                 mov ecx, edi
0x1001703f  e875acfeff           call 0x10001cb9
0x10017044  b9486f0510           mov ecx, 0x10056f48
0x10017049  e86bacfeff           call 0x10001cb9
0x1001704e  b9606f0510           mov ecx, 0x10056f60
0x10017053  e861acfeff           call 0x10001cb9
0x10017058  68a1e70310           push 0x1003e7a1
0x1001705d  c605786f051000       mov byte ptr [0x10056f78], 0
0x10017064  c7057c6f051000000000 mov dword ptr [0x10056f7c], 0
0x1001706e  e8ff5c0000           call 0x1001cd72
0x10017073  56                   push esi
0x10017074  e83a590000           call 0x1001c9b3
0x10017079  59                   pop ecx
0x1001707a  59                   pop ecx
0x1001707b  5e                   pop esi
0x1001707c  8bc7                 mov eax, edi
0x1001707e  5f                   pop edi
0x1001707f  c3                   ret
0x10017080  6a18                 push 0x18
0x10017082  b854dc0310           mov eax, 0x1003dc54
0x10017087  e8663b0200           call 0x1003abf2
0x1001708c  8bf1                 mov esi, ecx
0x1001708e  a1a86e0510           mov eax, dword ptr [0x10056ea8]
0x10017093  33db                 xor ebx, ebx
0x10017095  8945dc               mov dword ptr [ebp - 0x24], eax
0x10017098  895dfc               mov dword ptr [ebp - 4], ebx
0x1001709b  85c0                 test eax, eax
0x1001709d  7512                 jne 0x100170b1
0x1001709f  6a06                 push 6
```
## init_dll_path_0x10017080 @ `0x10017080`

```asm
0x10017080  6a18                 push 0x18
0x10017082  b854dc0310           mov eax, 0x1003dc54
0x10017087  e8663b0200           call 0x1003abf2
0x1001708c  8bf1                 mov esi, ecx
0x1001708e  a1a86e0510           mov eax, dword ptr [0x10056ea8]
0x10017093  33db                 xor ebx, ebx
0x10017095  8945dc               mov dword ptr [ebp - 0x24], eax
0x10017098  895dfc               mov dword ptr [ebp - 4], ebx
0x1001709b  85c0                 test eax, eax
0x1001709d  7512                 jne 0x100170b1
0x1001709f  6a06                 push 6
0x100170a1  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x100170a7  32c0                 xor al, al
0x100170a9  e8963a0200           call 0x1003ab44
0x100170ae  c20400               ret 4
0x100170b1  395e10               cmp dword ptr [esi + 0x10], ebx
0x100170b4  7404                 je 0x100170ba
0x100170b6  b001                 mov al, 1
0x100170b8  ebef                 jmp 0x100170a9
0x100170ba  33c0                 xor eax, eax
0x100170bc  8d7de0               lea edi, [ebp - 0x20]
0x100170bf  ab                   stosd dword ptr es:[edi], eax
0x100170c0  51                   push ecx
0x100170c1  51                   push ecx
0x100170c2  8d4de0               lea ecx, [ebp - 0x20]
0x100170c5  ab                   stosd dword ptr es:[edi], eax
0x100170c6  ab                   stosd dword ptr es:[edi], eax
0x100170c7  e8d843ffff           call 0x1000b4a4
0x100170cc  c645fc01             mov byte ptr [ebp - 4], 1
0x100170d0  8b45e4               mov eax, dword ptr [ebp - 0x1c]
0x100170d3  2b45e0               sub eax, dword ptr [ebp - 0x20]
0x100170d6  d1f8                 sar eax, 1
0x100170d8  50                   push eax
0x100170d9  ff75e0               push dword ptr [ebp - 0x20]
0x100170dc  ff75dc               push dword ptr [ebp - 0x24]
0x100170df  ff15a4f00310         call dword ptr [0x1003f0a4]   ; KERNEL32.dll!GetModuleFileNameW
0x100170e5  8bc8                 mov ecx, eax
0x100170e7  85c9                 test ecx, ecx
0x100170e9  750a                 jne 0x100170f5
0x100170eb  8d4de0               lea ecx, [ebp - 0x20]
0x100170ee  e84e44ffff           call 0x1000b541
0x100170f3  ebb2                 jmp 0x100170a7
0x100170f5  8b45e4               mov eax, dword ptr [ebp - 0x1c]
0x100170f8  2b45e0               sub eax, dword ptr [ebp - 0x20]
0x100170fb  d1f8                 sar eax, 1
0x100170fd  3bc8                 cmp ecx, eax
0x100170ff  720a                 jb 0x1001710b
0x10017101  6a7a                 push 0x7a
0x10017103  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x10017109  eb0d                 jmp 0x10017118
0x1001710b  51                   push ecx
0x1001710c  ff75e0               push dword ptr [ebp - 0x20]
0x1001710f  8bce                 mov ecx, esi
0x10017111  e8d2aafeff           call 0x10001be8
0x10017116  b301                 mov bl, 1
0x10017118  8d4de0               lea ecx, [ebp - 0x20]
0x1001711b  e82144ffff           call 0x1000b541
0x10017120  8ac3                 mov al, bl
0x10017122  eb85                 jmp 0x100170a9
0x10017124  6a08                 push 8
0x10017126  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x1001712c  b8a7700110           mov eax, 0x100170a7
0x10017131  c3                   ret
0x10017132  6a70                 push 0x70
0x10017134  b8a8dc0310           mov eax, 0x1003dca8
0x10017139  e8b43a0200           call 0x1003abf2
0x1001713e  894db4               mov dword ptr [ebp - 0x4c], ecx
0x10017141  33db                 xor ebx, ebx
0x10017143  8d4db8               lea ecx, [ebp - 0x48]
0x10017146  68bcde0410           push 0x1004debc
0x1001714b  895dfc               mov dword ptr [ebp - 4], ebx
0x1001714e  e88db7feff           call 0x100028e0
0x10017153  8d55b8               lea edx, [ebp - 0x48]
0x10017156  c645fc01             mov byte ptr [ebp - 4], 1
0x1001715a  8d4dd4               lea ecx, [ebp - 0x2c]
0x1001715d  e8a6500000           call 0x1001c208
0x10017162  8d4db8               lea ecx, [ebp - 0x48]
0x10017165  c645fc03             mov byte ptr [ebp - 4], 3
0x10017169  e8b8acfeff           call 0x10001e26
0x1001716e  395de4               cmp dword ptr [ebp - 0x1c], ebx
0x10017171  751b                 jne 0x1001718e
0x10017173  68cb000000           push 0xcb
0x10017178  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x1001717e  8d4dd4               lea ecx, [ebp - 0x2c]
0x10017181  e8a0acfeff           call 0x10001e26
0x10017186  32c0                 xor al, al
0x10017188  e8b7390200           call 0x1003ab44
0x1001718d  c3                   ret
0x1001718e  33c0                 xor eax, eax
0x10017190  8d7dc4               lea edi, [ebp - 0x3c]
0x10017193  ab                   stosd dword ptr es:[edi], eax
0x10017194  ab                   stosd dword ptr es:[edi], eax
0x10017195  ab                   stosd dword ptr es:[edi], eax
0x10017196  895dc4               mov dword ptr [ebp - 0x3c], ebx
0x10017199  895dc8               mov dword ptr [ebp - 0x38], ebx
0x1001719c  895dcc               mov dword ptr [ebp - 0x34], ebx
0x1001719f  c645fc04             mov byte ptr [ebp - 4], 4
0x100171a3  ff15ecf00310         call dword ptr [0x1003f0ec]   ; KERNEL32.dll!GetCommandLineW
0x100171a9  8d55c4               lea edx, [ebp - 0x3c]
0x100171ac  8bc8                 mov ecx, eax
0x100171ae  e8a70e0000           call 0x1001805a
0x100171b3  84c0                 test al, al
0x100171b5  7524                 jne 0x100171db
0x100171b7  837dc400             cmp dword ptr [ebp - 0x3c], 0
0x100171bb  0f846e010000         je 0x1001732f
0x100171c1  8b7dc4               mov edi, dword ptr [ebp - 0x3c]
0x100171c4  6a18                 push 0x18
0x100171c6  5e                   pop esi
0x100171c7  3b7dc8               cmp edi, dword ptr [ebp - 0x38]
0x100171ca  0f84a4000000         je 0x10017274
0x100171d0  8bcf                 mov ecx, edi
0x100171d2  e84facfeff           call 0x10001e26
0x100171d7  03fe                 add edi, esi
0x100171d9  ebec                 jmp 0x100171c7
0x100171db  687cde0410           push 0x1004de7c
0x100171e0  8d4d9c               lea ecx, [ebp - 0x64]
0x100171e3  e8f8b6feff           call 0x100028e0
0x100171e8  8d559c               lea edx, [ebp - 0x64]
0x100171eb  c645fc05             mov byte ptr [ebp - 4], 5
0x100171ef  8d4d84               lea ecx, [ebp - 0x7c]
0x100171f2  e811500000           call 0x1001c208
0x100171f7  8bf0                 mov esi, eax
0x100171f9  837e1000             cmp dword ptr [esi + 0x10], 0
0x100171fd  742e                 je 0x1001722d
0x100171ff  bab4de0410           mov edx, 0x1004deb4
0x10017204  8bce                 mov ecx, esi
0x10017206  e8ca41ffff           call 0x1000b3d5
0x1001720b  84c0                 test al, al
0x1001720d  751e                 jne 0x1001722d
0x1001720f  baa4de0410           mov edx, 0x1004dea4
0x10017214  8bce                 mov ecx, esi
0x10017216  e8ba41ffff           call 0x1000b3d5
0x1001721b  84c0                 test al, al
0x1001721d  7405                 je 0x10017224
0x1001721f  33f6                 xor esi, esi
0x10017221  46                   inc esi
0x10017222  eb0b                 jmp 0x1001722f
0x10017224  8b75b4               mov esi, dword ptr [ebp - 0x4c]
0x10017227  c645d301             mov byte ptr [ebp - 0x2d], 1
0x1001722b  eb05                 jmp 0x10017232
0x1001722d  8bf3                 mov esi, ebx
0x1001722f  885dd3               mov byte ptr [ebp - 0x2d], bl
0x10017232  8d4d84               lea ecx, [ebp - 0x7c]
0x10017235  e8ecabfeff           call 0x10001e26
0x1001723a  8d4d9c               lea ecx, [ebp - 0x64]
0x1001723d  c645fc04             mov byte ptr [ebp - 4], 4
0x10017241  e8e0abfeff           call 0x10001e26
0x10017246  807dd300             cmp byte ptr [ebp - 0x2d], 0
0x1001724a  7444                 je 0x10017290
0x1001724c  6a57                 push 0x57
0x1001724e  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x10017254  837dc400             cmp dword ptr [ebp - 0x3c], 0
0x10017258  0f84d1000000         je 0x1001732f
0x1001725e  8b7dc4               mov edi, dword ptr [ebp - 0x3c]
0x10017261  6a18                 push 0x18
0x10017263  5e                   pop esi
0x10017264  3b7dc8               cmp edi, dword ptr [ebp - 0x38]
0x10017267  740b                 je 0x10017274
0x10017269  8bcf                 mov ecx, edi
0x1001726b  e8b6abfeff           call 0x10001e26
0x10017270  03fe                 add edi, esi
0x10017272  ebf0                 jmp 0x10017264
0x10017274  8b45cc               mov eax, dword ptr [ebp - 0x34]
0x10017277  2b45c4               sub eax, dword ptr [ebp - 0x3c]
0x1001727a  99                   cdq
0x1001727b  f7fe                 idiv esi
0x1001727d  6bc018               imul eax, eax, 0x18
0x10017280  50                   push eax
0x10017281  ff75c4               push dword ptr [ebp - 0x3c]
0x10017284  e844b1feff           call 0x100023cd
0x10017289  59                   pop ecx
0x1001728a  59                   pop ecx
0x1001728b  e99f000000           jmp 0x1001732f
0x10017290  8b7db4               mov edi, dword ptr [ebp - 0x4c]
0x10017293  8d45d4               lea eax, [ebp - 0x2c]
0x10017296  50                   push eax
0x10017297  8d4f18               lea ecx, [edi + 0x18]
0x1001729a  e89ca9feff           call 0x10001c3b
0x1001729f  68d0de0410           push 0x1004ded0
0x100172a4  8d4d9c               lea ecx, [ebp - 0x64]
0x100172a7  e834b6feff           call 0x100028e0
0x100172ac  8d559c               lea edx, [ebp - 0x64]
0x100172af  c645fc06             mov byte ptr [ebp - 4], 6
0x100172b3  8d4d84               lea ecx, [ebp - 0x7c]
0x100172b6  e84d4f0000           call 0x1001c208
0x100172bb  50                   push eax
0x100172bc  8d4f30               lea ecx, [edi + 0x30]
0x100172bf  e877a9feff           call 0x10001c3b
0x100172c4  8d4d84               lea ecx, [ebp - 0x7c]
0x100172c7  e85aabfeff           call 0x10001e26
0x100172cc  8d4d9c               lea ecx, [ebp - 0x64]
0x100172cf  e852abfeff           call 0x10001e26
0x100172d4  89774c               mov dword ptr [edi + 0x4c], esi
0x100172d7  8b7dc4               mov edi, dword ptr [ebp - 0x3c]
0x100172da  6a18                 push 0x18
0x100172dc  5e                   pop esi
0x100172dd  eb12                 jmp 0x100172f1
```
## prepare_engine_config_0x1001ab23 @ `0x1001ab23`

```asm
0x1001ab23  68bc040000           push 0x4bc
0x1001ab28  b8dbe20310           mov eax, 0x1003e2db
0x1001ab2d  e854000200           call 0x1003ab86
0x1001ab32  8bfa                 mov edi, edx
0x1001ab34  8bf1                 mov esi, ecx
0x1001ab36  33db                 xor ebx, ebx
0x1001ab38  8bc6                 mov eax, esi
0x1001ab3a  837e1407             cmp dword ptr [esi + 0x14], 7
0x1001ab3e  7602                 jbe 0x1001ab42
0x1001ab40  8b06                 mov eax, dword ptr [esi]
0x1001ab42  6683385c             cmp word ptr [eax], 0x5c
0x1001ab46  742f                 je 0x1001ab77
0x1001ab48  837e1407             cmp dword ptr [esi + 0x14], 7
0x1001ab4c  8bc6                 mov eax, esi
0x1001ab4e  7602                 jbe 0x1001ab52
0x1001ab50  8b06                 mov eax, dword ptr [esi]
0x1001ab52  6683382f             cmp word ptr [eax], 0x2f
0x1001ab56  741f                 je 0x1001ab77
0x1001ab58  837e1001             cmp dword ptr [esi + 0x10], 1
0x1001ab5c  7611                 jbe 0x1001ab6f
0x1001ab5e  837e1407             cmp dword ptr [esi + 0x14], 7
0x1001ab62  8bc6                 mov eax, esi
0x1001ab64  7602                 jbe 0x1001ab68
0x1001ab66  8b06                 mov eax, dword ptr [esi]
0x1001ab68  668378023a           cmp word ptr [eax + 2], 0x3a
0x1001ab6d  7408                 je 0x1001ab77
0x1001ab6f  889d6ffbffff         mov byte ptr [ebp - 0x491], bl
0x1001ab75  eb07                 jmp 0x1001ab7e
0x1001ab77  c6856ffbffff01       mov byte ptr [ebp - 0x491], 1
0x1001ab7e  56                   push esi
0x1001ab7f  8d8d70fbffff         lea ecx, [ebp - 0x490]
0x1001ab85  e83980feff           call 0x10002bc3
0x1001ab8a  80bd6ffbffff00       cmp byte ptr [ebp - 0x491], 0
0x1001ab91  895dfc               mov dword ptr [ebp - 4], ebx
0x1001ab94  756a                 jne 0x1001ac00
0x1001ab96  51                   push ecx
0x1001ab97  51                   push ecx
0x1001ab98  8bcf                 mov ecx, edi
0x1001ab9a  e8fcd7ffff           call 0x1001839b
0x1001ab9f  83f8ff               cmp eax, -1
0x1001aba2  7508                 jne 0x1001abac
0x1001aba4  6a03                 push 3
0x1001aba6  5b                   pop ebx
0x1001aba7  e9d1020000           jmp 0x1001ae7d
0x1001abac  40                   inc eax
0x1001abad  8bcf                 mov ecx, edi
0x1001abaf  50                   push eax
0x1001abb0  53                   push ebx
0x1001abb1  8d8550fbffff         lea eax, [ebp - 0x4b0]
0x1001abb7  50                   push eax
0x1001abb8  e8bd07ffff           call 0x1000b37a
0x1001abbd  56                   push esi
0x1001abbe  8bc8                 mov ecx, eax
0x1001abc0  c645fc01             mov byte ptr [ebp - 4], 1
0x1001abc4  e81784feff           call 0x10002fe0
0x1001abc9  50                   push eax
0x1001abca  8d8db8fbffff         lea ecx, [ebp - 0x448]
0x1001abd0  e8a070feff           call 0x10001c75
0x1001abd5  8d85b8fbffff         lea eax, [ebp - 0x448]
0x1001abdb  50                   push eax
0x1001abdc  8d8d70fbffff         lea ecx, [ebp - 0x490]
0x1001abe2  e85470feff           call 0x10001c3b
0x1001abe7  8d8db8fbffff         lea ecx, [ebp - 0x448]
0x1001abed  e83472feff           call 0x10001e26
0x1001abf2  8d8d50fbffff         lea ecx, [ebp - 0x4b0]
0x1001abf8  885dfc               mov byte ptr [ebp - 4], bl
0x1001abfb  e82672feff           call 0x10001e26
0x1001ac00  33c0                 xor eax, eax
0x1001ac02  8dbdc4fbffff         lea edi, [ebp - 0x43c]
0x1001ac08  ab                   stosd dword ptr es:[edi], eax
0x1001ac09  8d9570fbffff         lea edx, [ebp - 0x490]
0x1001ac0f  8d8dc4fbffff         lea ecx, [ebp - 0x43c]
0x1001ac15  ab                   stosd dword ptr es:[edi], eax
0x1001ac16  ab                   stosd dword ptr es:[edi], eax
0x1001ac17  e895160000           call 0x1001c2b1
0x1001ac1c  c645fc02             mov byte ptr [ebp - 4], 2
0x1001ac20  8b85c4fbffff         mov eax, dword ptr [ebp - 0x43c]
0x1001ac26  3b85c8fbffff         cmp eax, dword ptr [ebp - 0x438]
0x1001ac2c  7508                 jne 0x1001ac36
0x1001ac2e  6a1e                 push 0x1e
0x1001ac30  5b                   pop ebx
0x1001ac31  e93c020000           jmp 0x1001ae72
0x1001ac36  33c0                 xor eax, eax
0x1001ac38  8dbdd0fbffff         lea edi, [ebp - 0x430]
0x1001ac3e  ab                   stosd dword ptr es:[edi], eax
0x1001ac3f  8d8d50fbffff         lea ecx, [ebp - 0x4b0]
0x1001ac45  6894990410           push 0x10049994
0x1001ac4a  ab                   stosd dword ptr es:[edi], eax
0x1001ac4b  ab                   stosd dword ptr es:[edi], eax
0x1001ac4c  e88f7cfeff           call 0x100028e0
0x1001ac51  8d8550fbffff         lea eax, [ebp - 0x4b0]
0x1001ac57  c645fc03             mov byte ptr [ebp - 4], 3
0x1001ac5b  50                   push eax
0x1001ac5c  8d95c4fbffff         lea edx, [ebp - 0x43c]
0x1001ac62  8d8dd0fbffff         lea ecx, [ebp - 0x430]
0x1001ac68  e84e44ffff           call 0x1000f0bb
0x1001ac6d  59                   pop ecx
0x1001ac6e  8d8d50fbffff         lea ecx, [ebp - 0x4b0]
0x1001ac74  c645fc05             mov byte ptr [ebp - 4], 5
0x1001ac78  e8a971feff           call 0x10001e26
0x1001ac7d  8bb5d4fbffff         mov esi, dword ptr [ebp - 0x42c]
0x1001ac83  39b5d0fbffff         cmp dword ptr [ebp - 0x430], esi
0x1001ac89  7508                 jne 0x1001ac93
0x1001ac8b  6a0d                 push 0xd
0x1001ac8d  5b                   pop ebx
0x1001ac8e  e9d4010000           jmp 0x1001ae67
0x1001ac93  6808020000           push 0x208
0x1001ac98  8d85e0fbffff         lea eax, [ebp - 0x420]
0x1001ac9e  53                   push ebx
0x1001ac9f  50                   push eax
0x1001aca0  e8cb820000           call 0x10022f70
0x1001aca5  83c40c               add esp, 0xc
0x1001aca8  8d85e0fbffff         lea eax, [ebp - 0x420]
0x1001acae  bf04010000           mov edi, 0x104
0x1001acb3  57                   push edi
0x1001acb4  50                   push eax
0x1001acb5  68ece60410           push 0x1004e6ec
0x1001acba  ff15bcf00310         call dword ptr [0x1003f0bc]   ; KERNEL32.dll!GetEnvironmentVariableW
0x1001acc0  85c0                 test eax, eax
```
## js_session_init_0x100125f0 @ `0x100125f0`

```asm
0x100125f0  55                   push ebp
0x100125f1  8bec                 mov ebp, esp
0x100125f3  83ec6c               sub esp, 0x6c
0x100125f6  a140500510           mov eax, dword ptr [0x10055040]
0x100125fb  33c5                 xor eax, ebp
0x100125fd  8945fc               mov dword ptr [ebp - 4], eax
0x10012600  56                   push esi
0x10012601  6a50                 push 0x50
0x10012603  8bf1                 mov esi, ecx
0x10012605  8d45ac               lea eax, [ebp - 0x54]
0x10012608  6a00                 push 0
0x1001260a  897598               mov dword ptr [ebp - 0x68], esi
0x1001260d  50                   push eax
0x1001260e  897598               mov dword ptr [ebp - 0x68], esi
0x10012611  e85a090100           call 0x10022f70
0x10012616  83c40c               add esp, 0xc
0x10012619  8d459c               lea eax, [ebp - 0x64]
0x1001261c  50                   push eax
0x1001261d  ff15b4f20310         call dword ptr [0x1003f2b4]   ; ole32.dll!CoCreateGuid
0x10012623  85c0                 test eax, eax
0x10012625  7823                 js 0x1001264a
0x10012627  6a28                 push 0x28
0x10012629  8d45ac               lea eax, [ebp - 0x54]
0x1001262c  50                   push eax
0x1001262d  8d459c               lea eax, [ebp - 0x64]
0x10012630  50                   push eax
0x10012631  ff15b8f20310         call dword ptr [0x1003f2b8]   ; ole32.dll!StringFromGUID2
0x10012637  85c0                 test eax, eax
0x10012639  740f                 je 0x1001264a
0x1001263b  6a24                 push 0x24
0x1001263d  8d45ae               lea eax, [ebp - 0x52]
0x10012640  8bce                 mov ecx, esi
0x10012642  50                   push eax
0x10012643  e84b05ffff           call 0x10002b93
0x10012648  eb0c                 jmp 0x10012656
0x1001264a  686c9f0410           push 0x10049f6c
0x1001264f  8bce                 mov ecx, esi
0x10012651  e88a02ffff           call 0x100028e0
0x10012656  8b4dfc               mov ecx, dword ptr [ebp - 4]
0x10012659  8bc6                 mov eax, esi
0x1001265b  33cd                 xor ecx, ebp
0x1001265d  5e                   pop esi
0x1001265e  e8e1a20000           call 0x1001c944
0x10012663  c9                   leave
0x10012664  c3                   ret
0x10012665  68a0000000           push 0xa0
0x1001266a  b85bd40310           mov eax, 0x1003d45b
0x1001266f  e812850200           call 0x1003ab86
0x10012674  8bf1                 mov esi, ecx
0x10012676  897584               mov dword ptr [ebp - 0x7c], esi
0x10012679  6a4a                 push 0x4a
0x1001267b  8d45a4               lea eax, [ebp - 0x5c]
0x1001267e  897584               mov dword ptr [ebp - 0x7c], esi
0x10012681  6a00                 push 0
0x10012683  50                   push eax
0x10012684  c7458800000000       mov dword ptr [ebp - 0x78], 0
0x1001268b  e8e0080100           call 0x10022f70
0x10012690  83c40c               add esp, 0xc
0x10012693  8d45a4               lea eax, [ebp - 0x5c]
0x10012696  6a25                 push 0x25
0x10012698  50                   push eax
0x10012699  6860d30410           push 0x1004d360
0x1001269e  ff15bcf00310         call dword ptr [0x1003f0bc]   ; KERNEL32.dll!GetEnvironmentVariableW
0x100126a4  83f824               cmp eax, 0x24
0x100126a7  7411                 je 0x100126ba
0x100126a9  686c9f0410           push 0x10049f6c
0x100126ae  8bce                 mov ecx, esi
0x100126b0  e82b02ffff           call 0x100028e0
0x100126b5  e98a000000           jmp 0x10012744
0x100126ba  6a24                 push 0x24
0x100126bc  8d45a4               lea eax, [ebp - 0x5c]
0x100126bf  50                   push eax
0x100126c0  8d4d8c               lea ecx, [ebp - 0x74]
0x100126c3  e8cb04ffff           call 0x10002b93
0x100126c8  8d4d8c               lea ecx, [ebp - 0x74]
0x100126cb  c745fc00000000       mov dword ptr [ebp - 4], 0
0x100126d2  e8c1feffff           call 0x10012598
0x100126d7  84c0                 test al, al
0x100126d9  7416                 je 0x100126f1
0x100126db  8bc1                 mov eax, ecx
0x100126dd  8d8d54ffffff         lea ecx, [ebp - 0xac]
0x100126e3  50                   push eax
0x100126e4  e8da04ffff           call 0x10002bc3
0x100126e9  c645fc01             mov byte ptr [ebp - 4], 1
0x100126ed  6a02                 push 2
0x100126ef  eb19                 jmp 0x1001270a
0x100126f1  686c9f0410           push 0x10049f6c
0x100126f6  8d8d6cffffff         lea ecx, [ebp - 0x94]
0x100126fc  e8df01ffff           call 0x100028e0
0x10012701  c745fc02000000       mov dword ptr [ebp - 4], 2
0x10012708  6a04                 push 4
0x1001270a  5b                   pop ebx
0x1001270b  50                   push eax
0x1001270c  8bce                 mov ecx, esi
0x1001270e  895d88               mov dword ptr [ebp - 0x78], ebx
0x10012711  e8ad04ffff           call 0x10002bc3
0x10012716  83cb01               or ebx, 1
0x10012719  f6c304               test bl, 4
0x1001271c  740e                 je 0x1001272c
0x1001271e  8d8d6cffffff         lea ecx, [ebp - 0x94]
0x10012724  83e3fb               and ebx, 0xfffffffb
0x10012727  e8faf6feff           call 0x10001e26
0x1001272c  f6c302               test bl, 2
```
## js_session_add_0x10012885 @ `0x10012885`

```asm
0x10012885  6a3c                 push 0x3c
0x10012887  b8ded40310           mov eax, 0x1003d4de
0x1001288c  e8f5820200           call 0x1003ab86
0x10012891  8bf1                 mov esi, ecx
0x10012893  8975bc               mov dword ptr [ebp - 0x44], esi
0x10012896  8b7d08               mov edi, dword ptr [ebp + 8]
0x10012899  57                   push edi
0x1001289a  8975b8               mov dword ptr [ebp - 0x48], esi
0x1001289d  e82103ffff           call 0x10002bc3
0x100128a2  33c0                 xor eax, eax
0x100128a4  8bcf                 mov ecx, edi
0x100128a6  8945fc               mov dword ptr [ebp - 4], eax
0x100128a9  894618               mov dword ptr [esi + 0x18], eax
0x100128ac  89461c               mov dword ptr [esi + 0x1c], eax
0x100128af  894620               mov dword ptr [esi + 0x20], eax
0x100128b2  884624               mov byte ptr [esi + 0x24], al
0x100128b5  e8defcffff           call 0x10012598
0x100128ba  84c0                 test al, al
0x100128bc  750d                 jne 0x100128cb
0x100128be  6a57                 push 0x57
0x100128c0  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x100128c6  e953010000           jmp 0x10012a1e
0x100128cb  57                   push edi
0x100128cc  ba80d30410           mov edx, 0x1004d380
0x100128d1  8d4dd8               lea ecx, [ebp - 0x28]
0x100128d4  e8a201ffff           call 0x10002a7b
0x100128d9  33db                 xor ebx, ebx
0x100128db  8d55d8               lea edx, [ebp - 0x28]
0x100128de  43                   inc ebx
0x100128df  8d4dc0               lea ecx, [ebp - 0x40]
0x100128e2  885dfc               mov byte ptr [ebp - 4], bl
0x100128e5  c70424a8d30410       mov dword ptr [esp], 0x1004d3a8
0x100128ec  e840f2feff           call 0x10001b31
0x100128f1  807d0c00             cmp byte ptr [ebp + 0xc], 0
0x100128f5  8d45c0               lea eax, [ebp - 0x40]
0x100128f8  59                   pop ecx
0x100128f9  7464                 je 0x1001295f
0x100128fb  837dd407             cmp dword ptr [ebp - 0x2c], 7
0x100128ff  0f4745c0             cmova eax, dword ptr [ebp - 0x40]
0x10012903  50                   push eax
0x10012904  6a00                 push 0
0x10012906  6a00                 push 0
0x10012908  ff1560f10310         call dword ptr [0x1003f160]   ; KERNEL32.dll!CreateMutexW
0x1001290e  89461c               mov dword ptr [esi + 0x1c], eax
0x10012911  85c0                 test eax, eax
0x10012913  0f84f5000000         je 0x10012a0e
0x10012919  8b3d04f10310         mov edi, dword ptr [0x1003f104]
0x1001291f  ffd7                 call edi
0x10012921  3db7000000           cmp eax, 0xb7
0x10012926  0f84e2000000         je 0x10012a0e
0x1001292c  837dec07             cmp dword ptr [ebp - 0x14], 7
0x10012930  8d45d8               lea eax, [ebp - 0x28]
0x10012933  0f4745d8             cmova eax, dword ptr [ebp - 0x28]
0x10012937  50                   push eax
0x10012938  6814000002           push 0x2000014
0x1001293d  6a00                 push 0
0x1001293f  6a04                 push 4
0x10012941  6a00                 push 0
0x10012943  6aff                 push -1
0x10012945  ff1520f00310         call dword ptr [0x1003f020]   ; KERNEL32.dll!CreateFileMappingW
0x1001294b  894618               mov dword ptr [esi + 0x18], eax
0x1001294e  85c0                 test eax, eax
0x10012950  0f84b8000000         je 0x10012a0e
0x10012956  ffd7                 call edi
0x10012958  3db7000000           cmp eax, 0xb7
0x1001295d  eb3f                 jmp 0x1001299e
0x1001295f  837dd407             cmp dword ptr [ebp - 0x2c], 7
0x10012963  0f4745c0             cmova eax, dword ptr [ebp - 0x40]
0x10012967  50                   push eax
0x10012968  6a00                 push 0
0x1001296a  6801001000           push 0x100001
0x1001296f  ff1528f00310         call dword ptr [0x1003f028]   ; KERNEL32.dll!OpenMutexW
0x10012975  89461c               mov dword ptr [esi + 0x1c], eax
0x10012978  85c0                 test eax, eax
0x1001297a  0f848e000000         je 0x10012a0e
0x10012980  837dec07             cmp dword ptr [ebp - 0x14], 7
0x10012984  8d45d8               lea eax, [ebp - 0x28]
0x10012987  0f4745d8             cmova eax, dword ptr [ebp - 0x28]
0x1001298b  50                   push eax
0x1001298c  6a00                 push 0
0x1001298e  681f000f00           push 0xf001f
0x10012993  ff1558f10310         call dword ptr [0x1003f158]   ; KERNEL32.dll!OpenFileMappingW
0x10012999  894618               mov dword ptr [esi + 0x18], eax
0x1001299c  85c0                 test eax, eax
0x1001299e  746e                 je 0x10012a0e
0x100129a0  6814000002           push 0x2000014
0x100129a5  6a00                 push 0
0x100129a7  6a00                 push 0
0x100129a9  681f000f00           push 0xf001f
0x100129ae  ff7618               push dword ptr [esi + 0x18]
0x100129b1  ff1524f00310         call dword ptr [0x1003f024]   ; KERNEL32.dll!MapViewOfFile
0x100129b7  894620               mov dword ptr [esi + 0x20], eax
0x100129ba  85c0                 test eax, eax
0x100129bc  7450                 je 0x10012a0e
0x100129be  807d0c00             cmp byte ptr [ebp + 0xc], 0
0x100129c2  ba31564a53           mov edx, 0x534a5631
0x100129c7  7428                 je 0x100129f1
0x100129c9  895804               mov dword ptr [eax + 4], ebx
0x100129cc  b97b7d0000           mov ecx, 0x7d7b
0x100129d1  8b4620               mov eax, dword ptr [esi + 0x20]
0x100129d4  c7400c02000000       mov dword ptr [eax + 0xc], 2
0x100129db  8b4620               mov eax, dword ptr [esi + 0x20]
0x100129de  66894814             mov word ptr [eax + 0x14], cx
0x100129e2  33c9                 xor ecx, ecx
0x100129e4  8b4620               mov eax, dword ptr [esi + 0x20]
0x100129e7  83c008               add eax, 8
0x100129ea  8708                 xchg dword ptr [eax], ecx
0x100129ec  8b4620               mov eax, dword ptr [esi + 0x20]
0x100129ef  8910                 mov dword ptr [eax], edx
0x100129f1  8b4620               mov eax, dword ptr [esi + 0x20]
0x100129f4  3910                 cmp dword ptr [eax], edx
0x100129f6  7505                 jne 0x100129fd
0x100129f8  395804               cmp dword ptr [eax + 4], ebx
0x100129fb  7402                 je 0x100129ff
0x100129fd  32db                 xor bl, bl
0x100129ff  885e24               mov byte ptr [esi + 0x24], bl
0x10012a02  84db                 test bl, bl
0x10012a04  7508                 jne 0x10012a0e
0x10012a06  6a0d                 push 0xd
0x10012a08  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x10012a0e  8d4dc0               lea ecx, [ebp - 0x40]
0x10012a11  e810f4feff           call 0x10001e26
0x10012a16  8d4dd8               lea ecx, [ebp - 0x28]
0x10012a19  e808f4feff           call 0x10001e26
0x10012a1e  8bc6                 mov eax, esi
0x10012a20  e810810200           call 0x1003ab35
0x10012a25  c20800               ret 8
0x10012a28  56                   push esi
0x10012a29  8bf1                 mov esi, ecx
0x10012a2b  837e2000             cmp dword ptr [esi + 0x20], 0
0x10012a2f  7409                 je 0x10012a3a
0x10012a31  ff7620               push dword ptr [esi + 0x20]
0x10012a34  ff1554f10310         call dword ptr [0x1003f154]   ; KERNEL32.dll!UnmapViewOfFile
0x10012a3a  837e1800             cmp dword ptr [esi + 0x18], 0
0x10012a3e  7409                 je 0x10012a49
0x10012a40  ff7618               push dword ptr [esi + 0x18]
0x10012a43  ff151cf00310         call dword ptr [0x1003f01c]   ; KERNEL32.dll!CloseHandle
0x10012a49  837e1c00             cmp dword ptr [esi + 0x1c], 0
0x10012a4d  7409                 je 0x10012a58
0x10012a4f  ff761c               push dword ptr [esi + 0x1c]
0x10012a52  ff151cf00310         call dword ptr [0x1003f01c]   ; KERNEL32.dll!CloseHandle
0x10012a58  8bce                 mov ecx, esi
0x10012a5a  5e                   pop esi
0x10012a5b  e9c6f3feff           jmp 0x10001e26
0x10012a60  55                   push ebp
0x10012a61  8bec                 mov ebp, esp
0x10012a63  83e4f8               and esp, 0xfffffff8
0x10012a66  83ec2c               sub esp, 0x2c
0x10012a69  a140500510           mov eax, dword ptr [0x10055040]
0x10012a6e  33c4                 xor eax, esp
0x10012a70  89442428             mov dword ptr [esp + 0x28], eax
0x10012a74  53                   push ebx
0x10012a75  56                   push esi
0x10012a76  57                   push edi
0x10012a77  8bf9                 mov edi, ecx
0x10012a79  33f6                 xor esi, esi
0x10012a7b  33c0                 xor eax, eax
0x10012a7d  8b5720               mov edx, dword ptr [edi + 0x20]
0x10012a80  83c208               add edx, 8
0x10012a83  f00fb132             lock cmpxchg dword ptr [edx], esi
0x10012a87  8bd0                 mov edx, eax
0x10012a89  83fa01               cmp edx, 1
0x10012a8c  0f87bb000000         ja 0x10012b4d
0x10012a92  8b4f20               mov ecx, dword ptr [edi + 0x20]
0x10012a95  8d1c950c000000       lea ebx, [edx*4 + 0xc]
0x10012a9c  813c0b00000001       cmp dword ptr [ebx + ecx], 0x1000000
0x10012aa3  0f87a4000000         ja 0x10012b4d
0x10012aa9  83ec10               sub esp, 0x10
0x10012aac  c1e218               shl edx, 0x18
0x10012aaf  8bf4                 mov esi, esp
0x10012ab1  83ec28               sub esp, 0x28
0x10012ab4  8bc4                 mov eax, esp
0x10012ab6  6a00                 push 0
0x10012ab8  c7402400000000       mov dword ptr [eax + 0x24], 0
0x10012abf  8b4f20               mov ecx, dword ptr [edi + 0x20]
0x10012ac2  6a01                 push 1
0x10012ac4  8b0419               mov eax, dword ptr [ecx + ebx]
0x10012ac7  83c014               add eax, 0x14
0x10012aca  03c2                 add eax, edx
0x10012acc  03c1                 add eax, ecx
0x10012ace  83c114               add ecx, 0x14
0x10012ad1  03d1                 add edx, ecx
0x10012ad3  8bce                 mov ecx, esi
0x10012ad5  50                   push eax
0x10012ad6  e841050000           call 0x1001301c
0x10012adb  8b7508               mov esi, dword ptr [ebp + 8]
0x10012ade  83c434               add esp, 0x34
0x10012ae1  8bce                 mov ecx, esi
0x10012ae3  e8740fffff           call 0x10003a5c
0x10012ae8  803e01               cmp byte ptr [esi], 1
0x10012aeb  7560                 jne 0x10012b4d
0x10012aed  33c0                 xor eax, eax
0x10012aef  8d7c2414             lea edi, [esp + 0x14]
0x10012af3  ab                   stosd dword ptr es:[edi], eax
0x10012af4  8bce                 mov ecx, esi
0x10012af6  ab                   stosd dword ptr es:[edi], eax
0x10012af7  ab                   stosd dword ptr es:[edi], eax
0x10012af8  ab                   stosd dword ptr es:[edi], eax
0x10012af9  8d442414             lea eax, [esp + 0x14]
0x10012afd  50                   push eax
0x10012afe  e80a5dffff           call 0x1000880d
0x10012b03  33c0                 xor eax, eax
0x10012b05  8d7c2424             lea edi, [esp + 0x24]
0x10012b09  ab                   stosd dword ptr es:[edi], eax
0x10012b0a  8bce                 mov ecx, esi
0x10012b0c  ab                   stosd dword ptr es:[edi], eax
0x10012b0d  ab                   stosd dword ptr es:[edi], eax
0x10012b0e  ab                   stosd dword ptr es:[edi], eax
0x10012b0f  8d442424             lea eax, [esp + 0x24]
0x10012b13  50                   push eax
0x10012b14  e88a5cffff           call 0x100087a3
0x10012b19  8d442424             lea eax, [esp + 0x24]
0x10012b1d  50                   push eax
0x10012b1e  eb1c                 jmp 0x10012b3c
0x10012b20  8d4c2414             lea ecx, [esp + 0x14]
```
## env_builder_0x1001997f @ `0x1001997f`

```asm
0x1001997f  6a04                 push 4
0x10019981  b87de10310           mov eax, 0x1003e17d
0x10019986  e8c8110200           call 0x1003ab53
0x1001998b  8bf1                 mov esi, ecx
0x1001998d  8b7d0c               mov edi, dword ptr [ebp + 0xc]
0x10019990  33c0                 xor eax, eax
0x10019992  8b5d08               mov ebx, dword ptr [ebp + 8]
0x10019995  8906                 mov dword ptr [esi], eax
0x10019997  894604               mov dword ptr [esi + 4], eax
0x1001999a  894608               mov dword ptr [esi + 8], eax
0x1001999d  8bc7                 mov eax, edi
0x1001999f  2bc3                 sub eax, ebx
0x100199a1  6a30                 push 0x30
0x100199a3  99                   cdq
0x100199a4  59                   pop ecx
0x100199a5  f7f9                 idiv ecx
0x100199a7  85c0                 test eax, eax
0x100199a9  7423                 je 0x100199ce
0x100199ab  50                   push eax
0x100199ac  8bce                 mov ecx, esi
0x100199ae  e8a5b8ffff           call 0x10015258
0x100199b3  8975f0               mov dword ptr [ebp - 0x10], esi
0x100199b6  c745fc00000000       mov dword ptr [ebp - 4], 0
0x100199bd  8bd7                 mov edx, edi
0x100199bf  56                   push esi
0x100199c0  ff36                 push dword ptr [esi]
0x100199c2  8bcb                 mov ecx, ebx
0x100199c4  e83ca5ffff           call 0x10013f05
0x100199c9  59                   pop ecx
0x100199ca  59                   pop ecx
0x100199cb  894604               mov dword ptr [esi + 4], eax
0x100199ce  8bc6                 mov eax, esi
0x100199d0  e84c110200           call 0x1003ab21
0x100199d5  c20c00               ret 0xc
0x100199d8  55                   push ebp
0x100199d9  8bec                 mov ebp, esp
0x100199db  81ec04020000         sub esp, 0x204
0x100199e1  a140500510           mov eax, dword ptr [0x10055040]
0x100199e6  33c5                 xor eax, ebp
0x100199e8  8945fc               mov dword ptr [ebp - 4], eax
0x100199eb  56                   push esi
0x100199ec  57                   push edi
0x100199ed  6800020000           push 0x200
0x100199f2  8d85fcfdffff         lea eax, [ebp - 0x204]
0x100199f8  8bf1                 mov esi, ecx
0x100199fa  6a00                 push 0
0x100199fc  50                   push eax
0x100199fd  e86e950000           call 0x10022f70
0x10019a02  83c40c               add esp, 0xc
0x10019a05  8d85fcfdffff         lea eax, [ebp - 0x204]
0x10019a0b  6800010000           push 0x100
0x10019a10  50                   push eax
0x10019a11  56                   push esi
0x10019a12  ff1574f20310         call dword ptr [0x1003f274]   ; USER32.dll!GetClassNameW
0x10019a18  85c0                 test eax, eax
0x10019a1a  0f84cc000000         je 0x10019aec
0x10019a20  b988e50410           mov ecx, 0x1004e588
0x10019a25  8d85fcfdffff         lea eax, [ebp - 0x204]
0x10019a2b  668b10               mov dx, word ptr [eax]
0x10019a2e  663b11               cmp dx, word ptr [ecx]
0x10019a31  751e                 jne 0x10019a51
0x10019a33  6685d2               test dx, dx
0x10019a36  7415                 je 0x10019a4d
0x10019a38  668b5002             mov dx, word ptr [eax + 2]
0x10019a3c  663b5102             cmp dx, word ptr [ecx + 2]
0x10019a40  750f                 jne 0x10019a51
0x10019a42  83c004               add eax, 4
0x10019a45  83c104               add ecx, 4
0x10019a48  6685d2               test dx, dx
0x10019a4b  75de                 jne 0x10019a2b
0x10019a4d  33c0                 xor eax, eax
0x10019a4f  eb05                 jmp 0x10019a56
0x10019a51  1bc0                 sbb eax, eax
0x10019a53  83c801               or eax, 1
0x10019a56  85c0                 test eax, eax
0x10019a58  0f858e000000         jne 0x10019aec
0x10019a5e  8b3d7cf20310         mov edi, dword ptr [0x1003f27c]
0x10019a64  eb79                 jmp 0x10019adf
0x10019a66  56                   push esi
0x10019a67  ff1570f20310         call dword ptr [0x1003f270]   ; USER32.dll!IsWindow
0x10019a6d  85c0                 test eax, eax
0x10019a6f  747b                 je 0x10019aec
0x10019a71  6800010000           push 0x100
0x10019a76  8d85fcfdffff         lea eax, [ebp - 0x204]
0x10019a7c  50                   push eax
0x10019a7d  56                   push esi
0x10019a7e  ff1574f20310         call dword ptr [0x1003f274]   ; USER32.dll!GetClassNameW
0x10019a84  85c0                 test eax, eax
0x10019a86  7457                 je 0x10019adf
0x10019a88  b9c0e50410           mov ecx, 0x1004e5c0
0x10019a8d  8d85fcfdffff         lea eax, [ebp - 0x204]
0x10019a93  668b10               mov dx, word ptr [eax]
0x10019a96  663b11               cmp dx, word ptr [ecx]
0x10019a99  751e                 jne 0x10019ab9
0x10019a9b  6685d2               test dx, dx
0x10019a9e  7415                 je 0x10019ab5
0x10019aa0  668b5002             mov dx, word ptr [eax + 2]
0x10019aa4  663b5102             cmp dx, word ptr [ecx + 2]
0x10019aa8  750f                 jne 0x10019ab9
0x10019aaa  83c004               add eax, 4
0x10019aad  83c104               add ecx, 4
0x10019ab0  6685d2               test dx, dx
0x10019ab3  75de                 jne 0x10019a93
0x10019ab5  33c0                 xor eax, eax
0x10019ab7  eb05                 jmp 0x10019abe
0x10019ab9  1bc0                 sbb eax, eax
0x10019abb  83c801               or eax, 1
0x10019abe  85c0                 test eax, eax
0x10019ac0  751d                 jne 0x10019adf
0x10019ac2  56                   push esi
0x10019ac3  ffd7                 call edi
0x10019ac5  85c0                 test eax, eax
0x10019ac7  7516                 jne 0x10019adf
0x10019ac9  56                   push esi
0x10019aca  ff1568f20310         call dword ptr [0x1003f268]   ; USER32.dll!IsWindowVisible
0x10019ad0  85c0                 test eax, eax
0x10019ad2  740b                 je 0x10019adf
0x10019ad4  56                   push esi
0x10019ad5  ff1560f20310         call dword ptr [0x1003f260]   ; USER32.dll!GetWindowTextLengthW
0x10019adb  85c0                 test eax, eax
0x10019add  751d                 jne 0x10019afc
0x10019adf  56                   push esi
0x10019ae0  ffd7                 call edi
0x10019ae2  8bf0                 mov esi, eax
0x10019ae4  85f6                 test esi, esi
0x10019ae6  0f857affffff         jne 0x10019a66
0x10019aec  33c0                 xor eax, eax
0x10019aee  8b4dfc               mov ecx, dword ptr [ebp - 4]
0x10019af1  5f                   pop edi
0x10019af2  33cd                 xor ecx, ebp
0x10019af4  5e                   pop esi
0x10019af5  e84a2e0000           call 0x1001c944
0x10019afa  c9                   leave
0x10019afb  c3                   ret
0x10019afc  8bc6                 mov eax, esi
0x10019afe  ebee                 jmp 0x10019aee
0x10019b00  55                   push ebp
0x10019b01  8bec                 mov ebp, esp
0x10019b03  56                   push esi
0x10019b04  57                   push edi
0x10019b05  8bf9                 mov edi, ecx
0x10019b07  837f0400             cmp dword ptr [edi + 4], 0
0x10019b0b  7535                 jne 0x10019b42
0x10019b0d  8b7508               mov esi, dword ptr [ebp + 8]
0x10019b10  56                   push esi
0x10019b11  ff1570f20310         call dword ptr [0x1003f270]   ; USER32.dll!IsWindow
0x10019b17  85c0                 test eax, eax
0x10019b19  7427                 je 0x10019b42
0x10019b1b  68619b0110           push 0x10019b61
0x10019b20  6afc                 push -4
0x10019b22  56                   push esi
0x10019b23  ff1578f20310         call dword ptr [0x1003f278]   ; USER32.dll!SetWindowLongW
0x10019b29  85c0                 test eax, eax
0x10019b2b  751d                 jne 0x10019b4a
0x10019b2d  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10019b33  50                   push eax
0x10019b34  56                   push esi
0x10019b35  68e8e50410           push 0x1004e5e8
0x10019b3a  e811260000           call 0x1001c150
0x10019b3f  83c40c               add esp, 0xc
0x10019b42  32c0                 xor al, al
0x10019b44  5f                   pop edi
0x10019b45  5e                   pop esi
0x10019b46  5d                   pop ebp
0x10019b47  c20400               ret 4
0x10019b4a  56                   push esi
0x10019b4b  6840e60410           push 0x1004e640
0x10019b50  8907                 mov dword ptr [edi], eax
0x10019b52  897704               mov dword ptr [edi + 4], esi
0x10019b55  e8f6250000           call 0x1001c150
0x10019b5a  83c408               add esp, 8
0x10019b5d  b001                 mov al, 1
0x10019b5f  ebe3                 jmp 0x10019b44
0x10019b61  55                   push ebp
0x10019b62  8bec                 mov ebp, esp
0x10019b64  8b4d0c               mov ecx, dword ptr [ebp + 0xc]
0x10019b67  8b5508               mov edx, dword ptr [ebp + 8]
0x10019b6a  56                   push esi
0x10019b6b  8b35b46e0510         mov esi, dword ptr [0x10056eb4]
0x10019b71  81f912010000         cmp ecx, 0x112
0x10019b77  751c                 jne 0x10019b95
0x10019b79  8b4510               mov eax, dword ptr [ebp + 0x10]
```
## env_set_0x1001274c @ `0x1001274c`

```asm
0x1001274c  6a24                 push 0x24
0x1001274e  b8a2d40310           mov eax, 0x1003d4a2
0x10012753  e89a840200           call 0x1003abf2
0x10012758  8955d0               mov dword ptr [ebp - 0x30], edx
0x1001275b  8bd9                 mov ebx, ecx
0x1001275d  8b450c               mov eax, dword ptr [ebp + 0xc]
0x10012760  8945d4               mov dword ptr [ebp - 0x2c], eax
0x10012763  8b4510               mov eax, dword ptr [ebp + 0x10]
0x10012766  8945dc               mov dword ptr [ebp - 0x24], eax
0x10012769  e82afeffff           call 0x10012598
0x1001276e  84c0                 test al, al
0x10012770  7510                 jne 0x10012782
0x10012772  6a57                 push 0x57
0x10012774  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x1001277a  32c0                 xor al, al
0x1001277c  e8c3830200           call 0x1003ab44
0x10012781  c3                   ret
0x10012782  33c0                 xor eax, eax
0x10012784  8d7de0               lea edi, [ebp - 0x20]
0x10012787  33f6                 xor esi, esi
0x10012789  8975fc               mov dword ptr [ebp - 4], esi
0x1001278c  8bce                 mov ecx, esi
0x1001278e  ab                   stosd dword ptr es:[edi], eax
0x1001278f  ab                   stosd dword ptr es:[edi], eax
0x10012790  ab                   stosd dword ptr es:[edi], eax
0x10012791  8b7ddc               mov edi, dword ptr [ebp - 0x24]
0x10012794  c745dc30000000       mov dword ptr [ebp - 0x24], 0x30
0x1001279b  8975e0               mov dword ptr [ebp - 0x20], esi
0x1001279e  8975e4               mov dword ptr [ebp - 0x1c], esi
0x100127a1  8b4704               mov eax, dword ptr [edi + 4]
0x100127a4  2b07                 sub eax, dword ptr [edi]
0x100127a6  99                   cdq
0x100127a7  f77ddc               idiv dword ptr [ebp - 0x24]
0x100127aa  894de8               mov dword ptr [ebp - 0x18], ecx
0x100127ad  85c0                 test eax, eax
0x100127af  742b                 je 0x100127dc
0x100127b1  50                   push eax
0x100127b2  8d4de0               lea ecx, [ebp - 0x20]
0x100127b5  e89e2a0000           call 0x10015258
0x100127ba  8d45e0               lea eax, [ebp - 0x20]
0x100127bd  8945d8               mov dword ptr [ebp - 0x28], eax
0x100127c0  c645fc01             mov byte ptr [ebp - 4], 1
0x100127c4  8b5704               mov edx, dword ptr [edi + 4]
0x100127c7  8b0f                 mov ecx, dword ptr [edi]
0x100127c9  50                   push eax
0x100127ca  ff75e0               push dword ptr [ebp - 0x20]
0x100127cd  e833170000           call 0x10013f05
0x100127d2  59                   pop ecx
0x100127d3  59                   pop ecx
0x100127d4  8b4de8               mov ecx, dword ptr [ebp - 0x18]
0x100127d7  8bf0                 mov esi, eax
0x100127d9  8975e4               mov dword ptr [ebp - 0x1c], esi
0x100127dc  c645fc02             mov byte ptr [ebp - 4], 2
0x100127e0  b860d30410           mov eax, 0x1004d360
0x100127e5  8945d8               mov dword ptr [ebp - 0x28], eax
0x100127e8  3bf1                 cmp esi, ecx
0x100127ea  7424                 je 0x10012810
0x100127ec  50                   push eax
0x100127ed  8bce                 mov ecx, esi
0x100127ef  8975d8               mov dword ptr [ebp - 0x28], esi
0x100127f2  e8e900ffff           call 0x100028e0
0x100127f7  53                   push ebx
0x100127f8  8d4e18               lea ecx, [esi + 0x18]
0x100127fb  c645fc03             mov byte ptr [ebp - 4], 3
0x100127ff  e8bf03ffff           call 0x10002bc3
0x10012804  8b45dc               mov eax, dword ptr [ebp - 0x24]
0x10012807  c645fc02             mov byte ptr [ebp - 4], 2
0x1001280b  0145e4               add dword ptr [ebp - 0x1c], eax
0x1001280e  eb0e                 jmp 0x1001281e
0x10012810  53                   push ebx
0x10012811  8d45d8               lea eax, [ebp - 0x28]
0x10012814  50                   push eax
0x10012815  56                   push esi
0x10012816  8d4de0               lea ecx, [ebp - 0x20]
0x10012819  e8bd150000           call 0x10013ddb
0x1001281e  8a5508               mov dl, byte ptr [ebp + 8]
0x10012821  8d45e0               lea eax, [ebp - 0x20]
0x10012824  8b4dd0               mov ecx, dword ptr [ebp - 0x30]
0x10012827  50                   push eax
0x10012828  ff75d4               push dword ptr [ebp - 0x2c]
0x1001282b  e8a9730000           call 0x10019bd9
0x10012830  8b75e0               mov esi, dword ptr [ebp - 0x20]
0x10012833  8ad8                 mov bl, al
0x10012835  59                   pop ecx
0x10012836  59                   pop ecx
0x10012837  85f6                 test esi, esi
0x10012839  7435                 je 0x10012870
0x1001283b  8b7de4               mov edi, dword ptr [ebp - 0x1c]
0x1001283e  3bf7                 cmp esi, edi
0x10012840  7419                 je 0x1001285b
0x10012842  8d4e18               lea ecx, [esi + 0x18]
0x10012845  e8dcf5feff           call 0x10001e26
0x1001284a  8bce                 mov ecx, esi
0x1001284c  e8d5f5feff           call 0x10001e26
0x10012851  0375dc               add esi, dword ptr [ebp - 0x24]
0x10012854  3bf7                 cmp esi, edi
0x10012856  75ea                 jne 0x10012842
0x10012858  8b75e0               mov esi, dword ptr [ebp - 0x20]
0x1001285b  8b45e8               mov eax, dword ptr [ebp - 0x18]
0x1001285e  2bc6                 sub eax, esi
0x10012860  99                   cdq
0x10012861  f77ddc               idiv dword ptr [ebp - 0x24]
0x10012864  6bc030               imul eax, eax, 0x30
0x10012867  50                   push eax
0x10012868  56                   push esi
0x10012869  e85ffbfeff           call 0x100023cd
0x1001286e  59                   pop ecx
0x1001286f  59                   pop ecx
0x10012870  8ac3                 mov al, bl
0x10012872  e905ffffff           jmp 0x1001277c
0x10012877  6a08                 push 8
0x10012879  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x1001287f  b87a270110           mov eax, 0x1001277a
0x10012884  c3                   ret
0x10012885  6a3c                 push 0x3c
0x10012887  b8ded40310           mov eax, 0x1003d4de
```
## env_cleanup_0x100136aa @ `0x100136aa`

```asm
0x100136aa  55                   push ebp
0x100136ab  8bec                 mov ebp, esp
0x100136ad  51                   push ecx
0x100136ae  56                   push esi
0x100136af  57                   push edi
0x100136b0  8bf9                 mov edi, ecx
0x100136b2  897dfc               mov dword ptr [ebp - 4], edi
0x100136b5  8b37                 mov esi, dword ptr [edi]
0x100136b7  85f6                 test esi, esi
0x100136b9  7446                 je 0x10013701
0x100136bb  53                   push ebx
0x100136bc  8b5f04               mov ebx, dword ptr [edi + 4]
0x100136bf  3bf3                 cmp esi, ebx
0x100136c1  741b                 je 0x100136de
0x100136c3  6a30                 push 0x30
0x100136c5  5f                   pop edi
0x100136c6  8d4e18               lea ecx, [esi + 0x18]
0x100136c9  e858e7feff           call 0x10001e26
0x100136ce  8bce                 mov ecx, esi
0x100136d0  e851e7feff           call 0x10001e26
0x100136d5  03f7                 add esi, edi
0x100136d7  3bf3                 cmp esi, ebx
0x100136d9  75eb                 jne 0x100136c6
0x100136db  8b7dfc               mov edi, dword ptr [ebp - 4]
0x100136de  8b4708               mov eax, dword ptr [edi + 8]
0x100136e1  2b07                 sub eax, dword ptr [edi]
0x100136e3  6a30                 push 0x30
0x100136e5  59                   pop ecx
0x100136e6  99                   cdq
0x100136e7  f7f9                 idiv ecx
0x100136e9  6bc030               imul eax, eax, 0x30
0x100136ec  50                   push eax
0x100136ed  ff37                 push dword ptr [edi]
0x100136ef  e8d9ecfeff           call 0x100023cd
0x100136f4  33c0                 xor eax, eax
0x100136f6  59                   pop ecx
0x100136f7  8907                 mov dword ptr [edi], eax
0x100136f9  59                   pop ecx
0x100136fa  894704               mov dword ptr [edi + 4], eax
0x100136fd  894708               mov dword ptr [edi + 8], eax
0x10013700  5b                   pop ebx
0x10013701  5f                   pop edi
0x10013702  5e                   pop esi
0x10013703  c9                   leave
0x10013704  c3                   ret
0x10013705  55                   push ebp
0x10013706  8bec                 mov ebp, esp
0x10013708  83e4f8               and esp, 0xfffffff8
0x1001370b  83ec14               sub esp, 0x14
0x1001370e  53                   push ebx
0x1001370f  8b5d08               mov ebx, dword ptr [ebp + 8]
0x10013712  56                   push esi
0x10013713  57                   push edi
0x10013714  8bf9                 mov edi, ecx
0x10013716  0fb603               movzx eax, byte ptr [ebx]
0x10013719  83f809               cmp eax, 9
0x1001371c  0f87d8050000         ja 0x10013cfa
0x10013722  ff2485053d0110       jmp dword ptr [eax*4 + 0x10013d05]
```