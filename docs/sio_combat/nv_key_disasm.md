# nv.dat 关键注入路径静态反汇编

来源：`D:/sio_analysis/runtime/data/nv.dat`；工具：pefile + capstone，只读反汇编。

## OriginalRun_export @ `0x1001bc3c`

```asm
0x1001bc3c  55                   push ebp
0x1001bc3d  8bec                 mov ebp, esp
0x1001bc3f  8b4d10               mov ecx, dword ptr [ebp + 0x10]
0x1001bc42  e849f2ffff           call 0x1001ae90
0x1001bc47  5d                   pop ebp
0x1001bc48  c21000               ret 0x10
0x1001bc4b  55                   push ebp
0x1001bc4c  8bec                 mov ebp, esp
0x1001bc4e  8b4d10               mov ecx, dword ptr [ebp + 0x10]
0x1001bc51  e89af3ffff           call 0x1001aff0
0x1001bc56  5d                   pop ebp
0x1001bc57  c21000               ret 0x10
0x1001bc5a  55                   push ebp
0x1001bc5b  8bec                 mov ebp, esp
0x1001bc5d  33c0                 xor eax, eax
0x1001bc5f  40                   inc eax
0x1001bc60  39450c               cmp dword ptr [ebp + 0xc], eax
0x1001bc63  7509                 jne 0x1001bc6e
0x1001bc65  8b4d08               mov ecx, dword ptr [ebp + 8]
```

## BattleRun_export @ `0x1001bc4b`

```asm
0x1001bc4b  55                   push ebp
0x1001bc4c  8bec                 mov ebp, esp
0x1001bc4e  8b4d10               mov ecx, dword ptr [ebp + 0x10]
0x1001bc51  e89af3ffff           call 0x1001aff0
0x1001bc56  5d                   pop ebp
0x1001bc57  c21000               ret 0x10
0x1001bc5a  55                   push ebp
0x1001bc5b  8bec                 mov ebp, esp
0x1001bc5d  33c0                 xor eax, eax
0x1001bc5f  40                   inc eax
0x1001bc60  39450c               cmp dword ptr [ebp + 0xc], eax
0x1001bc63  7509                 jne 0x1001bc6e
0x1001bc65  8b4d08               mov ecx, dword ptr [ebp + 8]
0x1001bc68  890da86e0510         mov dword ptr [0x10056ea8], ecx
0x1001bc6e  5d                   pop ebp
0x1001bc6f  c20c00               ret 0xc
0x1001bc72  8339ff               cmp dword ptr [ecx], -1
0x1001bc75  7408                 je 0x1001bc7f
0x1001bc77  ff31                 push dword ptr [ecx]
0x1001bc79  ff151cf00310         call dword ptr [0x1003f01c]   ; KERNEL32.dll!CloseHandle
0x1001bc7f  c3                   ret
0x1001bc80  55                   push ebp
0x1001bc81  8bec                 mov ebp, esp
0x1001bc83  83ec0c               sub esp, 0xc
0x1001bc86  a140500510           mov eax, dword ptr [0x10055040]
```

## OriginalRun_body @ `0x1001ae90`

```asm
0x1001ae90  68bc000000           push 0xbc
0x1001ae95  b822e30310           mov eax, 0x1003e322
0x1001ae9a  e853fd0100           call 0x1003abf2
0x1001ae9f  8bf1                 mov esi, ecx
0x1001aea1  33db                 xor ebx, ebx
0x1001aea3  8d4dbc               lea ecx, [ebp - 0x44]
0x1001aea6  895dfc               mov dword ptr [ebp - 4], ebx
0x1001aea9  e80b6efeff           call 0x10001cb9
0x1001aeae  8d4dd4               lea ecx, [ebp - 0x2c]
0x1001aeb1  e8036efeff           call 0x10001cb9
0x1001aeb6  8d55bc               lea edx, [ebp - 0x44]
0x1001aeb9  c645fc01             mov byte ptr [ebp - 4], 1
0x1001aebd  8bce                 mov ecx, esi
0x1001aebf  e892d8ffff           call 0x10018756
0x1001aec4  84c0                 test al, al
0x1001aec6  7528                 jne 0x1001aef0
0x1001aec8  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x1001aece  8bd0                 mov edx, eax
0x1001aed0  b944e70410           mov ecx, 0x1004e744
0x1001aed5  e87dfbffff           call 0x1001aa57
0x1001aeda  8d4dd4               lea ecx, [ebp - 0x2c]
0x1001aedd  e8446ffeff           call 0x10001e26
0x1001aee2  8d4dbc               lea ecx, [ebp - 0x44]
0x1001aee5  e83c6ffeff           call 0x10001e26
0x1001aeea  e855fc0100           call 0x1003ab44
0x1001aeef  c3                   ret
0x1001aef0  8d55bc               lea edx, [ebp - 0x44]
0x1001aef3  8d4d8c               lea ecx, [ebp - 0x74]
0x1001aef6  e8c5d2ffff           call 0x100181c0
0x1001aefb  ba74e70410           mov edx, 0x1004e774
0x1001af00  c645fc02             mov byte ptr [ebp - 4], 2
0x1001af04  8d4dd4               lea ecx, [ebp - 0x2c]
0x1001af07  e8c904ffff           call 0x1000b3d5
0x1001af0c  84c0                 test al, al
0x1001af0e  740d                 je 0x1001af1d
0x1001af10  68649e0410           push 0x10049e64
0x1001af15  8d4d8c               lea ecx, [ebp - 0x74]
0x1001af18  e8287cfeff           call 0x10002b45
0x1001af1d  8d55bc               lea edx, [ebp - 0x44]
0x1001af20  8d4da4               lea ecx, [ebp - 0x5c]
0x1001af23  e8ded3ffff           call 0x10018306
0x1001af28  6a40                 push 0x40
0x1001af2a  8d853cffffff         lea eax, [ebp - 0xc4]
0x1001af30  c645fc03             mov byte ptr [ebp - 4], 3
0x1001af34  53                   push ebx
0x1001af35  50                   push eax
0x1001af36  c78538ffffff44000000 mov dword ptr [ebp - 0xc8], 0x44
0x1001af40  e82b800000           call 0x10022f70
0x1001af45  33c0                 xor eax, eax
0x1001af47  8dbd7cffffff         lea edi, [ebp - 0x84]
0x1001af4d  ab                   stosd dword ptr es:[edi], eax
0x1001af4e  83c40c               add esp, 0xc
0x1001af51  837db400             cmp dword ptr [ebp - 0x4c], 0
0x1001af55  ab                   stosd dword ptr es:[edi], eax
0x1001af56  ab                   stosd dword ptr es:[edi], eax
0x1001af57  ab                   stosd dword ptr es:[edi], eax
0x1001af58  7504                 jne 0x1001af5e
0x1001af5a  8bd3                 mov edx, ebx
0x1001af5c  eb0b                 jmp 0x1001af69
0x1001af5e  837db807             cmp dword ptr [ebp - 0x48], 7
0x1001af62  8d55a4               lea edx, [ebp - 0x5c]
0x1001af65  0f4755a4             cmova edx, dword ptr [ebp - 0x5c]
0x1001af69  837da007             cmp dword ptr [ebp - 0x60], 7
0x1001af6d  8db57cffffff         lea esi, [ebp - 0x84]
0x1001af73  56                   push esi
0x1001af74  8db538ffffff         lea esi, [ebp - 0xc8]
0x1001af7a  56                   push esi
0x1001af7b  52                   push edx
0x1001af7c  53                   push ebx
0x1001af7d  53                   push ebx
0x1001af7e  53                   push ebx
0x1001af7f  53                   push ebx
0x1001af80  8d4d8c               lea ecx, [ebp - 0x74]
0x1001af83  0f474d8c             cmova ecx, dword ptr [ebp - 0x74]
0x1001af87  8d45bc               lea eax, [ebp - 0x44]
0x1001af8a  837dd007             cmp dword ptr [ebp - 0x30], 7
0x1001af8e  53                   push ebx
0x1001af8f  0f4745bc             cmova eax, dword ptr [ebp - 0x44]
0x1001af93  51                   push ecx
0x1001af94  50                   push eax
0x1001af95  ff15dcf00310         call dword ptr [0x1003f0dc]   ; KERNEL32.dll!CreateProcessW
0x1001af9b  85c0                 test eax, eax
0x1001af9d  7527                 jne 0x1001afc6
0x1001af9f  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x1001afa5  8bd0                 mov edx, eax
0x1001afa7  b980e70410           mov ecx, 0x1004e780
0x1001afac  e8a6faffff           call 0x1001aa57
0x1001afb1  8d4da4               lea ecx, [ebp - 0x5c]
0x1001afb4  e86d6efeff           call 0x10001e26
0x1001afb9  8d4d8c               lea ecx, [ebp - 0x74]
0x1001afbc  e8656efeff           call 0x10001e26
0x1001afc1  e914ffffff           jmp 0x1001aeda
0x1001afc6  ff7580               push dword ptr [ebp - 0x80]
0x1001afc9  8b351cf00310         mov esi, dword ptr [0x1003f01c]
0x1001afcf  ffd6                 call esi
0x1001afd1  ffb57cffffff         push dword ptr [ebp - 0x84]
0x1001afd7  ffd6                 call esi
0x1001afd9  ebd6                 jmp 0x1001afb1
0x1001afdb  ba3e020000           mov edx, 0x23e
0x1001afe0  b9ace70410           mov ecx, 0x1004e7ac
0x1001afe5  e86dfaffff           call 0x1001aa57
0x1001afea  b8eaae0110           mov eax, 0x1001aeea
0x1001afef  c3                   ret
0x1001aff0  68b8010000           push 0x1b8
0x1001aff5  b8d7e30310           mov eax, 0x1003e3d7
0x1001affa  e8f3fb0100           call 0x1003abf2
0x1001afff  8bf1                 mov esi, ecx
0x1001b001  33db                 xor ebx, ebx
0x1001b003  8d8de8feffff         lea ecx, [ebp - 0x118]
0x1001b009  895dfc               mov dword ptr [ebp - 4], ebx
0x1001b00c  e83edeffff           call 0x10018e4f
0x1001b011  8d95e8feffff         lea edx, [ebp - 0x118]
0x1001b017  c645fc01             mov byte ptr [ebp - 4], 1
0x1001b01b  8bce                 mov ecx, esi
0x1001b01d  e810d9ffff           call 0x10018932
0x1001b022  84c0                 test al, al
0x1001b024  750d                 jne 0x1001b033
0x1001b026  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x1001b02c  b944e70410           mov ecx, 0x1004e744
0x1001b031  eb42                 jmp 0x1001b075
0x1001b033  51                   push ecx
0x1001b034  e8ccbfffff           call 0x10017005
0x1001b039  8bc8                 mov ecx, eax
0x1001b03b  e840c0ffff           call 0x10017080
0x1001b040  84c0                 test al, al
0x1001b042  750d                 jne 0x1001b051
0x1001b044  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x1001b04a  b9c8e70410           mov ecx, 0x1004e7c8
0x1001b04f  eb24                 jmp 0x1001b075
0x1001b051  83bd40ffffff00       cmp dword ptr [ebp - 0xc0], 0
0x1001b058  7433                 je 0x1001b08d
0x1001b05a  e8a6bfffff           call 0x10017005
0x1001b05f  8bd0                 mov edx, eax
0x1001b061  8d8d30ffffff         lea ecx, [ebp - 0xd0]
0x1001b067  e8b7faffff           call 0x1001ab23
0x1001b06c  85c0                 test eax, eax
0x1001b06e  741d                 je 0x1001b08d
0x1001b070  b9f0e70410           mov ecx, 0x1004e7f0
0x1001b075  8bd0                 mov edx, eax
0x1001b077  e8dbf9ffff           call 0x1001aa57
0x1001b07c  8d8de8feffff         lea ecx, [ebp - 0x118]
0x1001b082  e82e2effff           call 0x1000deb5
0x1001b087  e8b8fa0100           call 0x1003ab44
0x1001b08c  c3                   ret
0x1001b08d  6a0a                 push 0xa
0x1001b08f  59                   pop ecx
0x1001b090  33c0                 xor eax, eax
0x1001b092  8d7d90               lea edi, [ebp - 0x70]
0x1001b095  f3ab                 rep stosd dword ptr es:[edi], eax
0x1001b097  8d8dccfeffff         lea ecx, [ebp - 0x134]
0x1001b09d  e84e75ffff           call 0x100125f0
0x1001b0a2  6a01                 push 1
0x1001b0a4  50                   push eax
0x1001b0a5  8d4d90               lea ecx, [ebp - 0x70]
0x1001b0a8  c645fc02             mov byte ptr [ebp - 4], 2
0x1001b0ac  e8d477ffff           call 0x10012885
0x1001b0b1  8d8dccfeffff         lea ecx, [ebp - 0x134]
0x1001b0b7  c645fc04             mov byte ptr [ebp - 4], 4
0x1001b0bb  e8666dfeff           call 0x10001e26
0x1001b0c0  807db400             cmp byte ptr [ebp - 0x4c], 0
0x1001b0c4  7517                 jne 0x1001b0dd
0x1001b0c6  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x1001b0cc  8bd0                 mov edx, eax
0x1001b0ce  b91ce80410           mov ecx, 0x1004e81c
0x1001b0d3  e87ff9ffff           call 0x1001aa57
0x1001b0d8  e91d020000           jmp 0x1001b2fa
0x1001b0dd  33c0                 xor eax, eax
0x1001b0df  8d7de0               lea edi, [ebp - 0x20]
0x1001b0e2  ab                   stosd dword ptr es:[edi], eax
0x1001b0e3  ab                   stosd dword ptr es:[edi], eax
0x1001b0e4  ab                   stosd dword ptr es:[edi], eax
0x1001b0e5  895de0               mov dword ptr [ebp - 0x20], ebx
0x1001b0e8  895de4               mov dword ptr [ebp - 0x1c], ebx
0x1001b0eb  895de8               mov dword ptr [ebp - 0x18], ebx
```

## BattleRun_body @ `0x1001aff0`

```asm
0x1001aff0  68b8010000           push 0x1b8
0x1001aff5  b8d7e30310           mov eax, 0x1003e3d7
0x1001affa  e8f3fb0100           call 0x1003abf2
0x1001afff  8bf1                 mov esi, ecx
0x1001b001  33db                 xor ebx, ebx
0x1001b003  8d8de8feffff         lea ecx, [ebp - 0x118]
0x1001b009  895dfc               mov dword ptr [ebp - 4], ebx
0x1001b00c  e83edeffff           call 0x10018e4f
0x1001b011  8d95e8feffff         lea edx, [ebp - 0x118]
0x1001b017  c645fc01             mov byte ptr [ebp - 4], 1
0x1001b01b  8bce                 mov ecx, esi
0x1001b01d  e810d9ffff           call 0x10018932
0x1001b022  84c0                 test al, al
0x1001b024  750d                 jne 0x1001b033
0x1001b026  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x1001b02c  b944e70410           mov ecx, 0x1004e744
0x1001b031  eb42                 jmp 0x1001b075
0x1001b033  51                   push ecx
0x1001b034  e8ccbfffff           call 0x10017005
0x1001b039  8bc8                 mov ecx, eax
0x1001b03b  e840c0ffff           call 0x10017080
0x1001b040  84c0                 test al, al
0x1001b042  750d                 jne 0x1001b051
0x1001b044  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x1001b04a  b9c8e70410           mov ecx, 0x1004e7c8
0x1001b04f  eb24                 jmp 0x1001b075
0x1001b051  83bd40ffffff00       cmp dword ptr [ebp - 0xc0], 0
0x1001b058  7433                 je 0x1001b08d
0x1001b05a  e8a6bfffff           call 0x10017005
0x1001b05f  8bd0                 mov edx, eax
0x1001b061  8d8d30ffffff         lea ecx, [ebp - 0xd0]
0x1001b067  e8b7faffff           call 0x1001ab23
0x1001b06c  85c0                 test eax, eax
0x1001b06e  741d                 je 0x1001b08d
0x1001b070  b9f0e70410           mov ecx, 0x1004e7f0
0x1001b075  8bd0                 mov edx, eax
0x1001b077  e8dbf9ffff           call 0x1001aa57
0x1001b07c  8d8de8feffff         lea ecx, [ebp - 0x118]
0x1001b082  e82e2effff           call 0x1000deb5
0x1001b087  e8b8fa0100           call 0x1003ab44
0x1001b08c  c3                   ret
0x1001b08d  6a0a                 push 0xa
0x1001b08f  59                   pop ecx
0x1001b090  33c0                 xor eax, eax
0x1001b092  8d7d90               lea edi, [ebp - 0x70]
0x1001b095  f3ab                 rep stosd dword ptr es:[edi], eax
0x1001b097  8d8dccfeffff         lea ecx, [ebp - 0x134]
0x1001b09d  e84e75ffff           call 0x100125f0
0x1001b0a2  6a01                 push 1
0x1001b0a4  50                   push eax
0x1001b0a5  8d4d90               lea ecx, [ebp - 0x70]
0x1001b0a8  c645fc02             mov byte ptr [ebp - 4], 2
0x1001b0ac  e8d477ffff           call 0x10012885
0x1001b0b1  8d8dccfeffff         lea ecx, [ebp - 0x134]
0x1001b0b7  c645fc04             mov byte ptr [ebp - 4], 4
0x1001b0bb  e8666dfeff           call 0x10001e26
0x1001b0c0  807db400             cmp byte ptr [ebp - 0x4c], 0
0x1001b0c4  7517                 jne 0x1001b0dd
0x1001b0c6  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x1001b0cc  8bd0                 mov edx, eax
0x1001b0ce  b91ce80410           mov ecx, 0x1004e81c
0x1001b0d3  e87ff9ffff           call 0x1001aa57
0x1001b0d8  e91d020000           jmp 0x1001b2fa
0x1001b0dd  33c0                 xor eax, eax
0x1001b0df  8d7de0               lea edi, [ebp - 0x20]
0x1001b0e2  ab                   stosd dword ptr es:[edi], eax
0x1001b0e3  ab                   stosd dword ptr es:[edi], eax
0x1001b0e4  ab                   stosd dword ptr es:[edi], eax
0x1001b0e5  895de0               mov dword ptr [ebp - 0x20], ebx
0x1001b0e8  895de4               mov dword ptr [ebp - 0x1c], ebx
0x1001b0eb  895de8               mov dword ptr [ebp - 0x18], ebx
0x1001b0ee  68bcde0410           push 0x1004debc
0x1001b0f3  8d8d3cfeffff         lea ecx, [ebp - 0x1c4]
0x1001b0f9  c645fc05             mov byte ptr [ebp - 4], 5
0x1001b0fd  e8de77feff           call 0x100028e0
0x1001b102  8d8500ffffff         lea eax, [ebp - 0x100]
0x1001b108  c645fc06             mov byte ptr [ebp - 4], 6
0x1001b10c  50                   push eax
0x1001b10d  8d8d54feffff         lea ecx, [ebp - 0x1ac]
0x1001b113  e8ab7afeff           call 0x10002bc3
0x1001b118  68d0de0410           push 0x1004ded0
0x1001b11d  8d8d6cfeffff         lea ecx, [ebp - 0x194]
0x1001b123  c645fc07             mov byte ptr [ebp - 4], 7
0x1001b127  e8b477feff           call 0x100028e0
0x1001b12c  8d8518ffffff         lea eax, [ebp - 0xe8]
0x1001b132  c645fc08             mov byte ptr [ebp - 4], 8
0x1001b136  50                   push eax
0x1001b137  8d8d84feffff         lea ecx, [ebp - 0x17c]
0x1001b13d  e8817afeff           call 0x10002bc3
0x1001b142  c645fc09             mov byte ptr [ebp - 4], 9
0x1001b146  8d8d9cfeffff         lea ecx, [ebp - 0x164]
0x1001b14c  83bd48ffffff01       cmp dword ptr [ebp - 0xb8], 1
0x1001b153  b8b4de0410           mov eax, 0x1004deb4
0x1001b158  bea4de0410           mov esi, 0x1004dea4
0x1001b15d  687cde0410           push 0x1004de7c
0x1001b162  0f45f0               cmovne esi, eax
0x1001b165  e87677feff           call 0x100028e0
0x1001b16a  56                   push esi
0x1001b16b  8d8db4feffff         lea ecx, [ebp - 0x14c]
0x1001b171  c645fc0a             mov byte ptr [ebp - 4], 0xa
0x1001b175  e86677feff           call 0x100028e0
0x1001b17a  8d8d3cfeffff         lea ecx, [ebp - 0x1c4]
0x1001b180  c645fc0b             mov byte ptr [ebp - 4], 0xb
0x1001b184  51                   push ecx
0x1001b185  8d85ccfeffff         lea eax, [ebp - 0x134]
0x1001b18b  50                   push eax
0x1001b18c  51                   push ecx
0x1001b18d  8d8dd8feffff         lea ecx, [ebp - 0x128]
0x1001b193  e8e7e7ffff           call 0x1001997f
0x1001b198  8d85d8feffff         lea eax, [ebp - 0x128]
0x1001b19e  c645fc0c             mov byte ptr [ebp - 4], 0xc
0x1001b1a2  50                   push eax
0x1001b1a3  8d45e0               lea eax, [ebp - 0x20]
0x1001b1a6  33d2                 xor edx, edx
0x1001b1a8  50                   push eax
0x1001b1a9  6a01                 push 1
0x1001b1ab  8d4d90               lea ecx, [ebp - 0x70]
0x1001b1ae  e89975ffff           call 0x1001274c
0x1001b1b3  83c40c               add esp, 0xc
0x1001b1b6  8d8dd8feffff         lea ecx, [ebp - 0x128]
0x1001b1bc  8ad8                 mov bl, al
0x1001b1be  e8e784ffff           call 0x100136aa
0x1001b1c3  68035d0110           push 0x10015d03
0x1001b1c8  6a03                 push 3
0x1001b1ca  6a30                 push 0x30
0x1001b1cc  8d853cfeffff         lea eax, [ebp - 0x1c4]
0x1001b1d2  c645fc05             mov byte ptr [ebp - 4], 5
0x1001b1d6  50                   push eax
0x1001b1d7  e8ab1b0000           call 0x1001cd87
0x1001b1dc  84db                 test bl, bl
0x1001b1de  752c                 jne 0x1001b20c
0x1001b1e0  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x1001b1e6  8bd0                 mov edx, eax
0x1001b1e8  b940e80410           mov ecx, 0x1004e840
0x1001b1ed  e865f8ffff           call 0x1001aa57
0x1001b1f2  8b4de0               mov ecx, dword ptr [ebp - 0x20]
0x1001b1f5  85c9                 test ecx, ecx
0x1001b1f7  0f84fd000000         je 0x1001b2fa
0x1001b1fd  8b45e8               mov eax, dword ptr [ebp - 0x18]
0x1001b200  2bc1                 sub eax, ecx
0x1001b202  83e0fe               and eax, 0xfffffffe
0x1001b205  50                   push eax
0x1001b206  51                   push ecx
0x1001b207  e9e7000000           jmp 0x1001b2f3
0x1001b20c  8d95e8feffff         lea edx, [ebp - 0x118]
0x1001b212  8d4db8               lea ecx, [ebp - 0x48]
0x1001b215  e8a6cfffff           call 0x100181c0
0x1001b21a  6a40                 push 0x40
0x1001b21c  33db                 xor ebx, ebx
0x1001b21e  c645fc0d             mov byte ptr [ebp - 4], 0xd
0x1001b222  8d8550ffffff         lea eax, [ebp - 0xb0]
0x1001b228  c7854cffffff44000000 mov dword ptr [ebp - 0xb4], 0x44
0x1001b232  53                   push ebx
0x1001b233  50                   push eax
0x1001b234  e8377d0000           call 0x10022f70
0x1001b239  33c0                 xor eax, eax
0x1001b23b  8d7dd0               lea edi, [ebp - 0x30]
0x1001b23e  83c40c               add esp, 0xc
0x1001b241  ab                   stosd dword ptr es:[edi], eax
0x1001b242  837dcc07             cmp dword ptr [ebp - 0x34], 7
0x1001b246  8d55d0               lea edx, [ebp - 0x30]
0x1001b249  8d4db8               lea ecx, [ebp - 0x48]
0x1001b24c  0f474db8             cmova ecx, dword ptr [ebp - 0x48]
0x1001b250  83bdfcfeffff07       cmp dword ptr [ebp - 0x104], 7
0x1001b257  ab                   stosd dword ptr es:[edi], eax
0x1001b258  52                   push edx
0x1001b259  8d954cffffff         lea edx, [ebp - 0xb4]
0x1001b25f  52                   push edx
0x1001b260  ab                   stosd dword ptr es:[edi], eax
0x1001b261  53                   push ebx
0x1001b262  ab                   stosd dword ptr es:[edi], eax
0x1001b263  8d85e8feffff         lea eax, [ebp - 0x118]
0x1001b269  8b7de0               mov edi, dword ptr [ebp - 0x20]
0x1001b26c  0f4785e8feffff       cmova eax, dword ptr [ebp - 0x118]
0x1001b273  57                   push edi
0x1001b274  6804040000           push 0x404
0x1001b279  53                   push ebx
0x1001b27a  53                   push ebx
0x1001b27b  53                   push ebx
0x1001b27c  51                   push ecx
0x1001b27d  50                   push eax
0x1001b27e  ff15dcf00310         call dword ptr [0x1003f0dc]   ; KERNEL32.dll!CreateProcessW
0x1001b284  85c0                 test eax, eax
0x1001b286  7514                 jne 0x1001b29c
0x1001b288  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x1001b28e  b964e80410           mov ecx, 0x1004e864
0x1001b293  8bd0                 mov edx, eax
0x1001b295  e8bdf7ffff           call 0x1001aa57
0x1001b29a  eb41                 jmp 0x1001b2dd
0x1001b29c  8d85e4feffff         lea eax, [ebp - 0x11c]
0x1001b2a2  899de4feffff         mov dword ptr [ebp - 0x11c], ebx
0x1001b2a8  50                   push eax
0x1001b2a9  32d2                 xor dl, dl
0x1001b2ab  8d4dd0               lea ecx, [ebp - 0x30]
0x1001b2ae  e889d3ffff           call 0x1001863c
0x1001b2b3  59                   pop ecx
0x1001b2b4  85c0                 test eax, eax
0x1001b2b6  7415                 je 0x1001b2cd
0x1001b2b8  399de4feffff         cmp dword ptr [ebp - 0x11c], ebx
0x1001b2be  b998e80410           mov ecx, 0x1004e898
0x1001b2c3  baf4e80410           mov edx, 0x1004e8f4
0x1001b2c8  0f44ca               cmove ecx, edx
0x1001b2cb  ebc6                 jmp 0x1001b293
0x1001b2cd  ff75d4               push dword ptr [ebp - 0x2c]
0x1001b2d0  8b351cf00310         mov esi, dword ptr [0x1003f01c]
0x1001b2d6  ffd6                 call esi
0x1001b2d8  ff75d0               push dword ptr [ebp - 0x30]
0x1001b2db  ffd6                 call esi
0x1001b2dd  8d4db8               lea ecx, [ebp - 0x48]
0x1001b2e0  e8416bfeff           call 0x10001e26
0x1001b2e5  85ff                 test edi, edi
0x1001b2e7  7411                 je 0x1001b2fa
0x1001b2e9  8b45e8               mov eax, dword ptr [ebp - 0x18]
0x1001b2ec  2bc7                 sub eax, edi
0x1001b2ee  83e0fe               and eax, 0xfffffffe
0x1001b2f1  50                   push eax
0x1001b2f2  57                   push edi
0x1001b2f3  e8d570feff           call 0x100023cd
0x1001b2f8  59                   pop ecx
0x1001b2f9  59                   pop ecx
0x1001b2fa  8d4d90               lea ecx, [ebp - 0x70]
0x1001b2fd  e82677ffff           call 0x10012a28
0x1001b302  e975fdffff           jmp 0x1001b07c
0x1001b307  ba3e020000           mov edx, 0x23e
0x1001b30c  b918e90410           mov ecx, 0x1004e918
0x1001b311  e841f7ffff           call 0x1001aa57
0x1001b316  b887b00110           mov eax, 0x1001b087
0x1001b31b  c3                   ret
0x1001b31c  55                   push ebp
0x1001b31d  8bec                 mov ebp, esp
0x1001b31f  8b4508               mov eax, dword ptr [ebp + 8]
0x1001b322  8bd1                 mov edx, ecx
0x1001b324  c7400800000000       mov dword ptr [eax + 8], 0
0x1001b32b  83791407             cmp dword ptr [ecx + 0x14], 7
0x1001b32f  7602                 jbe 0x1001b333
0x1001b331  8b11                 mov edx, dword ptr [ecx]
0x1001b333  8b4910               mov ecx, dword ptr [ecx + 0x10]
0x1001b336  8910                 mov dword ptr [eax], edx
0x1001b338  894804               mov dword ptr [eax + 4], ecx
0x1001b33b  5d                   pop ebp
0x1001b33c  c3                   ret
0x1001b33d  55                   push ebp
0x1001b33e  8bec                 mov ebp, esp
0x1001b340  51                   push ecx
0x1001b341  53                   push ebx
0x1001b342  56                   push esi
0x1001b343  8bc2                 mov eax, edx
0x1001b345  57                   push edi
0x1001b346  8bf0                 mov esi, eax
0x1001b348  8945fc               mov dword ptr [ebp - 4], eax
0x1001b34b  6a02                 push 2
0x1001b34d  8bf9                 mov edi, ecx
0x1001b34f  5a                   pop edx
0x1001b350  8d4e02               lea ecx, [esi + 2]
0x1001b353  668b06               mov ax, word ptr [esi]
0x1001b356  03f2                 add esi, edx
0x1001b358  6685c0               test ax, ax
0x1001b35b  75f6                 jne 0x1001b353
0x1001b35d  2bf1                 sub esi, ecx
0x1001b35f  d1fe                 sar esi, 1
0x1001b361  6aff                 push -1
0x1001b363  59                   pop ecx
0x1001b364  8d4601               lea eax, [esi + 1]
0x1001b367  f7e2                 mul edx
0x1001b369  0f42c1               cmovb eax, ecx
0x1001b36c  50                   push eax
0x1001b36d  e8ae360100           call 0x1002ea20
0x1001b372  8bd8                 mov ebx, eax
0x1001b374  59                   pop ecx
0x1001b375  85db                 test ebx, ebx
0x1001b377  7420                 je 0x1001b399
0x1001b379  8d0c7502000000       lea ecx, [esi*2 + 2]
0x1001b380  51                   push ecx
0x1001b381  ff75fc               push dword ptr [ebp - 4]
0x1001b384  53                   push ebx
0x1001b385  e8a67d0000           call 0x10023130
0x1001b38a  83c40c               add esp, 0xc
0x1001b38d  891f                 mov dword ptr [edi], ebx
0x1001b38f  897704               mov dword ptr [edi + 4], esi
0x1001b392  c747089eb30110       mov dword ptr [edi + 8], 0x1001b39e
0x1001b399  5f                   pop edi
0x1001b39a  5e                   pop esi
0x1001b39b  5b                   pop ebx
0x1001b39c  c9                   leave
0x1001b39d  c3                   ret
0x1001b39e  e90d2f0100           jmp 0x1002e2b0
0x1001b3a3  6a44                 push 0x44
0x1001b3a5  b816e40310           mov eax, 0x1003e416
0x1001b3aa  e8d7f70100           call 0x1003ab86
0x1001b3af  8bc2                 mov eax, edx
0x1001b3b1  8945c8               mov dword ptr [ebp - 0x38], eax
0x1001b3b4  894dc0               mov dword ptr [ebp - 0x40], ecx
0x1001b3b7  8b5d08               mov ebx, dword ptr [ebp + 8]
0x1001b3ba  8d4db0               lea ecx, [ebp - 0x50]
0x1001b3bd  51                   push ecx
0x1001b3be  8bc8                 mov ecx, eax
0x1001b3c0  e857ffffff           call 0x1001b31c
0x1001b3c5  8bf0                 mov esi, eax
0x1001b3c7  8d7dd8               lea edi, [ebp - 0x28]
0x1001b3ca  8d45b0               lea eax, [ebp - 0x50]
0x1001b3cd  8bcb                 mov ecx, ebx
0x1001b3cf  50                   push eax
0x1001b3d0  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x1001b3d1  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x1001b3d2  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x1001b3d3  e844ffffff           call 0x1001b31c
0x1001b3d8  8bf0                 mov esi, eax
0x1001b3da  8d7de4               lea edi, [ebp - 0x1c]
0x1001b3dd  33c0                 xor eax, eax
0x1001b3df  837b1407             cmp dword ptr [ebx + 0x14], 7
0x1001b3e3  59                   pop ecx
0x1001b3e4  59                   pop ecx
0x1001b3e5  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x1001b3e6  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x1001b3e7  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x1001b3e8  8945d0               mov dword ptr [ebp - 0x30], eax
0x1001b3eb  8945d4               mov dword ptr [ebp - 0x2c], eax
0x1001b3ee  8bc3                 mov eax, ebx
0x1001b3f0  7602                 jbe 0x1001b3f4
0x1001b3f2  8b03                 mov eax, dword ptr [ebx]
0x1001b3f4  8b75c0               mov esi, dword ptr [ebp - 0x40]
0x1001b3f7  8b3da8f00310         mov edi, dword ptr [0x1003f0a8]
0x1001b3fd  50                   push eax
0x1001b3fe  8b45c8               mov eax, dword ptr [ebp - 0x38]
0x1001b401  ff7010               push dword ptr [eax + 0x10]
0x1001b404  56                   push esi
0x1001b405  ffd7                 call edi
0x1001b407  50                   push eax
0x1001b408  ff1598f00310         call dword ptr [0x1003f098]   ; KERNEL32.dll!GetCurrentProcessId
0x1001b40e  50                   push eax
```

## BattleRun_post @ `0x10018630`

```asm
0x10018630  5f                   pop edi
0x10018631  5e                   pop esi
0x10018632  c9                   leave
0x10018633  c20400               ret 4
0x10018636  e8b4fefeff           call 0x100084ef
0x1001863b  cc                   int3
0x1001863c  6a24                 push 0x24
0x1001863e  b88dde0310           mov eax, 0x1003de8d
0x10018643  e874250200           call 0x1003abbc
0x10018648  8855ef               mov byte ptr [ebp - 0x11], dl
0x1001864b  8bf9                 mov edi, ecx
0x1001864d  897de8               mov dword ptr [ebp - 0x18], edi
0x10018650  8b4508               mov eax, dword ptr [ebp + 8]
0x10018653  85c0                 test eax, eax
0x10018655  7406                 je 0x1001865d
0x10018657  c70000000000         mov dword ptr [eax], 0
0x1001865d  bec0df0410           mov esi, 0x1004dfc0
0x10018662  c745fc00000000       mov dword ptr [ebp - 4], 0
0x10018669  8975e0               mov dword ptr [ebp - 0x20], esi
0x1001866c  e894e9ffff           call 0x10017005
0x10018671  8b0f                 mov ecx, dword ptr [edi]
0x10018673  8bd0                 mov edx, eax
0x10018675  e8a5e7ffff           call 0x10016e1f
0x1001867a  84c0                 test al, al
0x1001867c  7513                 jne 0x10018691
0x1001867e  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10018684  8bd8                 mov ebx, eax
0x10018686  85db                 test ebx, ebx
0x10018688  756d                 jne 0x100186f7
0x1001868a  bb5a040000           mov ebx, 0x45a
0x1001868f  eb48                 jmp 0x100186d9
0x10018691  bed4df0410           mov esi, 0x1004dfd4
0x10018696  e86ae9ffff           call 0x10017005
0x1001869b  8b0f                 mov ecx, dword ptr [edi]
0x1001869d  8bd0                 mov edx, eax
0x1001869f  e8c7deffff           call 0x1001656b
0x100186a4  8bd8                 mov ebx, eax
0x100186a6  85db                 test ebx, ebx
0x100186a8  754d                 jne 0x100186f7
0x100186aa  beecdf0410           mov esi, 0x1004dfec
0x100186af  3845ef               cmp byte ptr [ebp - 0x11], al
0x100186b2  7525                 jne 0x100186d9
0x100186b4  ff7704               push dword ptr [edi + 4]
0x100186b7  ff15d8f00310         call dword ptr [0x1003f0d8]   ; KERNEL32.dll!ResumeThread
0x100186bd  8bd8                 mov ebx, eax
0x100186bf  83fbff               cmp ebx, -1
0x100186c2  750a                 jne 0x100186ce
0x100186c4  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x100186ca  8bd8                 mov ebx, eax
0x100186cc  eb0b                 jmp 0x100186d9
0x100186ce  4b                   dec ebx
0x100186cf  f7db                 neg ebx
0x100186d1  1bdb                 sbb ebx, ebx
0x100186d3  81e39f130000         and ebx, 0x139f
0x100186d9  85db                 test ebx, ebx
0x100186db  751a                 jne 0x100186f7
0x100186dd  33c0                 xor eax, eax
0x100186df  eb6a                 jmp 0x1001874b
0x100186e1  c745e43e020000       mov dword ptr [ebp - 0x1c], 0x23e
0x100186e8  b8ee860110           mov eax, 0x100186ee
0x100186ed  c3                   ret
0x100186ee  8b5de4               mov ebx, dword ptr [ebp - 0x1c]
0x100186f1  8b75e0               mov esi, dword ptr [ebp - 0x20]
0x100186f4  8b7de8               mov edi, dword ptr [ebp - 0x18]
0x100186f7  8b0f                 mov ecx, dword ptr [edi]
0x100186f9  e8fedfffff           call 0x100166fc
0x100186fe  50                   push eax
0x100186ff  53                   push ebx
0x10018700  ff7708               push dword ptr [edi + 8]
0x10018703  8945e0               mov dword ptr [ebp - 0x20], eax
0x10018706  56                   push esi
0x10018707  6800e00410           push 0x1004e000
0x1001870c  e83f3a0000           call 0x1001c150
0x10018711  8b351cf00310         mov esi, dword ptr [0x1003f01c]
0x10018717  83c414               add esp, 0x14
0x1001871a  ff7704               push dword ptr [edi + 4]
0x1001871d  ffd6                 call esi
0x1001871f  ff37                 push dword ptr [edi]
0x10018721  ffd6                 call esi
0x10018723  33c0                 xor eax, eax
0x10018725  8d7dd0               lea edi, [ebp - 0x30]
0x10018728  ab                   stosd dword ptr es:[edi], eax
0x10018729  8d75d0               lea esi, [ebp - 0x30]
0x1001872c  ab                   stosd dword ptr es:[edi], eax
0x1001872d  ab                   stosd dword ptr es:[edi], eax
0x1001872e  ab                   stosd dword ptr es:[edi], eax
0x1001872f  8b7de8               mov edi, dword ptr [ebp - 0x18]
0x10018732  8b4508               mov eax, dword ptr [ebp + 8]
0x10018735  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10018736  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10018737  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10018738  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10018739  85c0                 test eax, eax
0x1001873b  7405                 je 0x10018742
0x1001873d  8b4de0               mov ecx, dword ptr [ebp - 0x20]
0x10018740  8908                 mov dword ptr [eax], ecx
0x10018742  53                   push ebx
0x10018743  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x10018749  8bc3                 mov eax, ebx
0x1001874b  e8d1230200           call 0x1003ab21
0x10018750  c3                   ret
0x10018751  cc                   int3
0x10018752  cc                   int3
0x10018753  cc                   int3
0x10018754  cc                   int3
0x10018755  cc                   int3
0x10018756  6a78                 push 0x78
0x10018758  b8d2de0310           mov eax, 0x1003ded2
0x1001875d  e890240200           call 0x1003abf2
0x10018762  895594               mov dword ptr [ebp - 0x6c], edx
0x10018765  33d2                 xor edx, edx
0x10018767  8d7d98               lea edi, [ebp - 0x68]
0x1001876a  8955fc               mov dword ptr [ebp - 4], edx
0x1001876d  33c0                 xor eax, eax
0x1001876f  ab                   stosd dword ptr es:[edi], eax
0x10018770  ab                   stosd dword ptr es:[edi], eax
0x10018771  ab                   stosd dword ptr es:[edi], eax
0x10018772  895598               mov dword ptr [ebp - 0x68], edx
0x10018775  89559c               mov dword ptr [ebp - 0x64], edx
0x10018778  8955a0               mov dword ptr [ebp - 0x60], edx
0x1001877b  85c9                 test ecx, ecx
0x1001877d  c645fc01             mov byte ptr [ebp - 4], 1
0x10018781  b80d880410           mov eax, 0x1004880d
0x10018786  0f45c1               cmovne eax, ecx
0x10018789  8d8d7cffffff         lea ecx, [ebp - 0x84]
0x1001878f  50                   push eax
0x10018790  e80fb4feff           call 0x10003ba4
0x10018795  8d957cffffff         lea edx, [ebp - 0x84]
0x1001879b  c645fc02             mov byte ptr [ebp - 4], 2
0x1001879f  8d4dd4               lea ecx, [ebp - 0x2c]
0x100187a2  e8ac390000           call 0x1001c153
0x100187a7  8d8d7cffffff         lea ecx, [ebp - 0x84]
```

## remote_init_once_entry @ `0x10016478`

```asm
0x10016478  6a00                 push 0
0x1001647a  6a00                 push 0
0x1001647c  68a0640110           push 0x100164a0
0x10016481  68ac6e0510           push 0x10056eac
0x10016486  ff15c0f00310         call dword ptr [0x1003f0c0]   ; KERNEL32.dll!InitOnceExecuteOnce
0x1001648c  85c0                 test eax, eax
0x1001648e  7508                 jne 0x10016498
0x10016490  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10016496  eb05                 jmp 0x1001649d
0x10016498  a1e05a0510           mov eax, dword ptr [0x10055ae0]
0x1001649d  c20400               ret 4
0x100164a0  6a04                 push 4
0x100164a2  b8cddb0310           mov eax, 0x1003dbcd
0x100164a7  e810470200           call 0x1003abbc
0x100164ac  51                   push ecx
0x100164ad  c745fc00000000       mov dword ptr [ebp - 4], 0
0x100164b4  e84c0b0000           call 0x10017005
0x100164b9  8bc8                 mov ecx, eax
0x100164bb  e8c00b0000           call 0x10017080
0x100164c0  84c0                 test al, al
0x100164c2  7516                 jne 0x100164da
0x100164c4  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x100164ca  a3e05a0510           mov dword ptr [0x10055ae0], eax
0x100164cf  33c0                 xor eax, eax
0x100164d1  40                   inc eax
0x100164d2  e84a460200           call 0x1003ab21
0x100164d7  c20c00               ret 0xc
0x100164da  e8260b0000           call 0x10017005
0x100164df  8bc8                 mov ecx, eax
0x100164e1  e84c0c0000           call 0x10017132
0x100164e6  84c0                 test al, al
0x100164e8  74da                 je 0x100164c4
0x100164ea  e84b93ffff           call 0x1000f83a
0x100164ef  8bf0                 mov esi, eax
0x100164f1  8bce                 mov ecx, esi
0x100164f3  e84894ffff           call 0x1000f940
0x100164f8  84c0                 test al, al
0x100164fa  750c                 jne 0x10016508
0x100164fc  c705e05a05100d000000 mov dword ptr [0x10055ae0], 0xd
0x10016506  ebc7                 jmp 0x100164cf
0x10016508  e8f80a0000           call 0x10017005
0x1001650d  80784800             cmp byte ptr [eax + 0x48], 0
0x10016511  7409                 je 0x1001651c
0x10016513  8bce                 mov ecx, esi
0x10016515  e8cc94ffff           call 0x1000f9e6
0x1001651a  eb0c                 jmp 0x10016528
0x1001651c  e880500000           call 0x1001b5a1
0x10016521  8bc8                 mov ecx, eax
0x10016523  e82b510000           call 0x1001b653
0x10016528  84c0                 test al, al
0x1001652a  751b                 jne 0x10016547
0x1001652c  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10016532  a3e05a0510           mov dword ptr [0x10055ae0], eax
0x10016537  85c0                 test eax, eax
0x10016539  7594                 jne 0x100164cf
0x1001653b  c705e05a05105a040000 mov dword ptr [0x10055ae0], 0x45a
0x10016545  eb88                 jmp 0x100164cf
0x10016547  c705e05a051000000000 mov dword ptr [0x10055ae0], 0
0x10016551  e979ffffff           jmp 0x100164cf
0x10016556  c705e05a05105a040000 mov dword ptr [0x10055ae0], 0x45a
0x10016560  b8cf640110           mov eax, 0x100164cf
0x10016565  c3                   ret
0x10016566  cc                   int3
0x10016567  cc                   int3
0x10016568  cc                   int3
0x10016569  cc                   int3
0x1001656a  cc                   int3
0x1001656b  55                   push ebp
0x1001656c  8bec                 mov ebp, esp
0x1001656e  83e4f8               and esp, 0xfffffff8
0x10016571  81ec3c040000         sub esp, 0x43c
0x10016577  a140500510           mov eax, dword ptr [0x10055040]
0x1001657c  33c4                 xor eax, esp
0x1001657e  89842438040000       mov dword ptr [esp + 0x438], eax
0x10016585  53                   push ebx
0x10016586  56                   push esi
0x10016587  8bc1                 mov eax, ecx
0x10016589  8954240c             mov dword ptr [esp + 0xc], edx
0x1001658d  57                   push edi
0x1001658e  50                   push eax
0x1001658f  89442418             mov dword ptr [esp + 0x18], eax
```

## remote_init_once_callback @ `0x100164a0`

```asm
0x100164a0  6a04                 push 4
0x100164a2  b8cddb0310           mov eax, 0x1003dbcd
0x100164a7  e810470200           call 0x1003abbc
0x100164ac  51                   push ecx
0x100164ad  c745fc00000000       mov dword ptr [ebp - 4], 0
0x100164b4  e84c0b0000           call 0x10017005
0x100164b9  8bc8                 mov ecx, eax
0x100164bb  e8c00b0000           call 0x10017080
0x100164c0  84c0                 test al, al
0x100164c2  7516                 jne 0x100164da
0x100164c4  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x100164ca  a3e05a0510           mov dword ptr [0x10055ae0], eax
0x100164cf  33c0                 xor eax, eax
0x100164d1  40                   inc eax
0x100164d2  e84a460200           call 0x1003ab21
0x100164d7  c20c00               ret 0xc
0x100164da  e8260b0000           call 0x10017005
0x100164df  8bc8                 mov ecx, eax
0x100164e1  e84c0c0000           call 0x10017132
0x100164e6  84c0                 test al, al
0x100164e8  74da                 je 0x100164c4
0x100164ea  e84b93ffff           call 0x1000f83a
0x100164ef  8bf0                 mov esi, eax
0x100164f1  8bce                 mov ecx, esi
0x100164f3  e84894ffff           call 0x1000f940
0x100164f8  84c0                 test al, al
0x100164fa  750c                 jne 0x10016508
0x100164fc  c705e05a05100d000000 mov dword ptr [0x10055ae0], 0xd
0x10016506  ebc7                 jmp 0x100164cf
0x10016508  e8f80a0000           call 0x10017005
0x1001650d  80784800             cmp byte ptr [eax + 0x48], 0
0x10016511  7409                 je 0x1001651c
0x10016513  8bce                 mov ecx, esi
0x10016515  e8cc94ffff           call 0x1000f9e6
0x1001651a  eb0c                 jmp 0x10016528
0x1001651c  e880500000           call 0x1001b5a1
0x10016521  8bc8                 mov ecx, eax
0x10016523  e82b510000           call 0x1001b653
0x10016528  84c0                 test al, al
0x1001652a  751b                 jne 0x10016547
0x1001652c  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10016532  a3e05a0510           mov dword ptr [0x10055ae0], eax
0x10016537  85c0                 test eax, eax
0x10016539  7594                 jne 0x100164cf
0x1001653b  c705e05a05105a040000 mov dword ptr [0x10055ae0], 0x45a
0x10016545  eb88                 jmp 0x100164cf
0x10016547  c705e05a051000000000 mov dword ptr [0x10055ae0], 0
0x10016551  e979ffffff           jmp 0x100164cf
0x10016556  c705e05a05105a040000 mov dword ptr [0x10055ae0], 0x45a
0x10016560  b8cf640110           mov eax, 0x100164cf
0x10016565  c3                   ret
0x10016566  cc                   int3
0x10016567  cc                   int3
0x10016568  cc                   int3
0x10016569  cc                   int3
0x1001656a  cc                   int3
0x1001656b  55                   push ebp
0x1001656c  8bec                 mov ebp, esp
0x1001656e  83e4f8               and esp, 0xfffffff8
0x10016571  81ec3c040000         sub esp, 0x43c
0x10016577  a140500510           mov eax, dword ptr [0x10055040]
0x1001657c  33c4                 xor eax, esp
0x1001657e  89842438040000       mov dword ptr [esp + 0x438], eax
0x10016585  53                   push ebx
0x10016586  56                   push esi
0x10016587  8bc1                 mov eax, ecx
0x10016589  8954240c             mov dword ptr [esp + 0xc], edx
0x1001658d  57                   push edi
0x1001658e  50                   push eax
0x1001658f  89442418             mov dword ptr [esp + 0x18], eax
0x10016593  ff15c4f00310         call dword ptr [0x1003f0c4]   ; KERNEL32.dll!GetProcessId
0x10016599  8944240c             mov dword ptr [esp + 0xc], eax
0x1001659d  85c0                 test eax, eax
0x1001659f  0f843f010000         je 0x100166e4
0x100165a5  833da86e051000       cmp dword ptr [0x10056ea8], 0
0x100165ac  0f8432010000         je 0x100166e4
0x100165b2  8b3d04f10310         mov edi, dword ptr [0x1003f104]
0x100165b8  33f6                 xor esi, esi
0x100165ba  50                   push eax
0x100165bb  6a18                 push 0x18
```

## load_dl @ `0x10016e10`

```asm
0x10016e10  3e0200               add al, byte ptr ds:[eax]
0x10016e13  00eb                 add bl, ch
0x10016e15  036a57               add ebp, dword ptr [edx + 0x57]
0x10016e18  58                   pop eax
0x10016e19  e8263d0200           call 0x1003ab44
0x10016e1e  c3                   ret
0x10016e1f  55                   push ebp
0x10016e20  8bec                 mov ebp, esp
0x10016e22  83ec14               sub esp, 0x14
0x10016e25  a140500510           mov eax, dword ptr [0x10055040]
0x10016e2a  33c5                 xor eax, ebp
0x10016e2c  8945fc               mov dword ptr [ebp - 4], eax
0x10016e2f  53                   push ebx
0x10016e30  56                   push esi
0x10016e31  57                   push edi
0x10016e32  8bfa                 mov edi, edx
0x10016e34  894dec               mov dword ptr [ebp - 0x14], ecx
0x10016e37  8bc7                 mov eax, edi
0x10016e39  837f1407             cmp dword ptr [edi + 0x14], 7
0x10016e3d  7602                 jbe 0x10016e41
0x10016e3f  8b07                 mov eax, dword ptr [edi]
0x10016e41  50                   push eax
0x10016e42  68e4dd0410           push 0x1004dde4
0x10016e47  e804530000           call 0x1001c150
0x10016e4c  8b4710               mov eax, dword ptr [edi + 0x10]
0x10016e4f  83c408               add esp, 8
0x10016e52  33f6                 xor esi, esi
0x10016e54  6a04                 push 4
0x10016e56  6800300000           push 0x3000
0x10016e5b  8d044502000000       lea eax, [eax*2 + 2]
0x10016e62  50                   push eax
0x10016e63  56                   push esi
0x10016e64  51                   push ecx
0x10016e65  8945f0               mov dword ptr [ebp - 0x10], eax
0x10016e68  ff15e4f00310         call dword ptr [0x1003f0e4]   ; KERNEL32.dll!VirtualAllocEx
0x10016e6e  8bd8                 mov ebx, eax
0x10016e70  85db                 test ebx, ebx
0x10016e72  7508                 jne 0x10016e7c
0x10016e74  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10016e7a  eb3e                 jmp 0x10016eba
0x10016e7c  53                   push ebx
0x10016e7d  6804de0410           push 0x1004de04
0x10016e82  e8c9520000           call 0x1001c150
0x10016e87  83c408               add esp, 8
0x10016e8a  837f1407             cmp dword ptr [edi + 0x14], 7
0x10016e8e  7602                 jbe 0x10016e92
0x10016e90  8b3f                 mov edi, dword ptr [edi]
0x10016e92  56                   push esi
0x10016e93  ff75f0               push dword ptr [ebp - 0x10]
0x10016e96  57                   push edi
0x10016e97  8b7dec               mov edi, dword ptr [ebp - 0x14]
0x10016e9a  53                   push ebx
0x10016e9b  57                   push edi
0x10016e9c  ff15e0f00310         call dword ptr [0x1003f0e0]   ; KERNEL32.dll!WriteProcessMemory
0x10016ea2  85c0                 test eax, eax
0x10016ea4  7525                 jne 0x10016ecb
0x10016ea6  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10016eac  6800800000           push 0x8000
0x10016eb1  56                   push esi
0x10016eb2  53                   push ebx
0x10016eb3  57                   push edi
0x10016eb4  ff15e8f00310         call dword ptr [0x1003f0e8]   ; KERNEL32.dll!VirtualFreeEx
0x10016eba  32c0                 xor al, al
0x10016ebc  8b4dfc               mov ecx, dword ptr [ebp - 4]
0x10016ebf  5f                   pop edi
0x10016ec0  5e                   pop esi
0x10016ec1  33cd                 xor ecx, ebp
0x10016ec3  5b                   pop ebx
0x10016ec4  e87b5a0000           call 0x1001c944
0x10016ec9  c9                   leave
0x10016eca  c3                   ret
0x10016ecb  6838a00410           push 0x1004a038
0x10016ed0  ff15b4f00310         call dword ptr [0x1003f0b4]   ; KERNEL32.dll!GetModuleHandleW
0x10016ed6  85c0                 test eax, eax
0x10016ed8  74d2                 je 0x10016eac
0x10016eda  6868a00410           push 0x1004a068
0x10016edf  50                   push eax
0x10016ee0  ff1530f00310         call dword ptr [0x1003f030]   ; KERNEL32.dll!GetProcAddress
0x10016ee6  8945f0               mov dword ptr [ebp - 0x10], eax
0x10016ee9  85c0                 test eax, eax
0x10016eeb  74bf                 je 0x10016eac
0x10016eed  50                   push eax
0x10016eee  6824de0410           push 0x1004de24
0x10016ef3  e858520000           call 0x1001c150
0x10016ef8  83c408               add esp, 8
0x10016efb  56                   push esi
0x10016efc  56                   push esi
0x10016efd  53                   push ebx
0x10016efe  50                   push eax
0x10016eff  56                   push esi
0x10016f00  56                   push esi
0x10016f01  57                   push edi
0x10016f02  ff15d0f00310         call dword ptr [0x1003f0d0]   ; KERNEL32.dll!CreateRemoteThread
0x10016f08  8945f4               mov dword ptr [ebp - 0xc], eax
0x10016f0b  85c0                 test eax, eax
0x10016f0d  7552                 jne 0x10016f61
0x10016f0f  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10016f15  6854de0410           push 0x1004de54
0x10016f1a  ff15b4f00310         call dword ptr [0x1003f0b4]   ; KERNEL32.dll!GetModuleHandleW
0x10016f20  85c0                 test eax, eax
0x10016f22  7488                 je 0x10016eac
0x10016f24  6868de0410           push 0x1004de68
0x10016f29  50                   push eax
0x10016f2a  ff1530f00310         call dword ptr [0x1003f030]   ; KERNEL32.dll!GetProcAddress
0x10016f30  85c0                 test eax, eax
0x10016f32  0f8474ffffff         je 0x10016eac
0x10016f38  56                   push esi
0x10016f39  56                   push esi
0x10016f3a  56                   push esi
0x10016f3b  56                   push esi
0x10016f3c  56                   push esi
0x10016f3d  53                   push ebx
0x10016f3e  ff75f0               push dword ptr [ebp - 0x10]
0x10016f41  8d4df4               lea ecx, [ebp - 0xc]
0x10016f44  57                   push edi
0x10016f45  56                   push esi
0x10016f46  68ffff1f00           push 0x1fffff
0x10016f4b  51                   push ecx
0x10016f4c  ffd0                 call eax
0x10016f4e  85c0                 test eax, eax
0x10016f50  0f8556ffffff         jne 0x10016eac
0x10016f56  8b45f4               mov eax, dword ptr [ebp - 0xc]
0x10016f59  85c0                 test eax, eax
0x10016f5b  0f844bffffff         je 0x10016eac
0x10016f61  6830750000           push 0x7530
0x10016f66  50                   push eax
0x10016f67  ff15c0f10310         call dword ptr [0x1003f1c0]   ; KERNEL32.dll!WaitForSingleObject
0x10016f6d  85c0                 test eax, eax
0x10016f6f  742b                 je 0x10016f9c
0x10016f71  3d02010000           cmp eax, 0x102
0x10016f76  7507                 jne 0x10016f7f
0x10016f78  beb4050000           mov esi, 0x5b4
0x10016f7d  eb08                 jmp 0x10016f87
0x10016f7f  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10016f85  8bf0                 mov esi, eax
0x10016f87  ff75f4               push dword ptr [ebp - 0xc]
0x10016f8a  ff151cf00310         call dword ptr [0x1003f01c]   ; KERNEL32.dll!CloseHandle
0x10016f90  56                   push esi
0x10016f91  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x10016f97  e91effffff           jmp 0x10016eba
0x10016f9c  8d45f8               lea eax, [ebp - 8]
0x10016f9f  8975f8               mov dword ptr [ebp - 8], esi
0x10016fa2  50                   push eax
0x10016fa3  ff75f4               push dword ptr [ebp - 0xc]
0x10016fa6  ff15c8f00310         call dword ptr [0x1003f0c8]   ; KERNEL32.dll!GetExitCodeThread
0x10016fac  85c0                 test eax, eax
0x10016fae  740f                 je 0x10016fbf
0x10016fb0  33c0                 xor eax, eax
0x10016fb2  bf5a040000           mov edi, 0x45a
0x10016fb7  3945f8               cmp dword ptr [ebp - 8], eax
0x10016fba  0f45f8               cmovne edi, eax
0x10016fbd  eb08                 jmp 0x10016fc7
0x10016fbf  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10016fc5  8bf8                 mov edi, eax
0x10016fc7  ff75f4               push dword ptr [ebp - 0xc]
0x10016fca  ff151cf00310         call dword ptr [0x1003f01c]   ; KERNEL32.dll!CloseHandle
0x10016fd0  8b4dec               mov ecx, dword ptr [ebp - 0x14]
0x10016fd3  6800800000           push 0x8000
0x10016fd8  56                   push esi
0x10016fd9  53                   push ebx
0x10016fda  51                   push ecx
0x10016fdb  ff15e8f00310         call dword ptr [0x1003f0e8]   ; KERNEL32.dll!VirtualFreeEx
0x10016fe1  8bd8                 mov ebx, eax
0x10016fe3  85db                 test ebx, ebx
0x10016fe5  7508                 jne 0x10016fef
0x10016fe7  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10016fed  8bf0                 mov esi, eax
0x10016fef  85ff                 test edi, edi
0x10016ff1  750d                 jne 0x10017000
0x10016ff3  85db                 test ebx, ebx
0x10016ff5  7407                 je 0x10016ffe
0x10016ff7  b001                 mov al, 1
0x10016ff9  e9befeffff           jmp 0x10016ebc
0x10016ffe  85ff                 test edi, edi
0x10017000  0f45f7               cmovne esi, edi
0x10017003  eb8b                 jmp 0x10016f90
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
```

## initialize @ `0x10016560`

```asm
0x10016560  b8cf640110           mov eax, 0x100164cf
0x10016565  c3                   ret
0x10016566  cc                   int3
0x10016567  cc                   int3
0x10016568  cc                   int3
0x10016569  cc                   int3
0x1001656a  cc                   int3
0x1001656b  55                   push ebp
0x1001656c  8bec                 mov ebp, esp
0x1001656e  83e4f8               and esp, 0xfffffff8
0x10016571  81ec3c040000         sub esp, 0x43c
0x10016577  a140500510           mov eax, dword ptr [0x10055040]
0x1001657c  33c4                 xor eax, esp
0x1001657e  89842438040000       mov dword ptr [esp + 0x438], eax
0x10016585  53                   push ebx
0x10016586  56                   push esi
0x10016587  8bc1                 mov eax, ecx
0x10016589  8954240c             mov dword ptr [esp + 0xc], edx
0x1001658d  57                   push edi
0x1001658e  50                   push eax
0x1001658f  89442418             mov dword ptr [esp + 0x18], eax
0x10016593  ff15c4f00310         call dword ptr [0x1003f0c4]   ; KERNEL32.dll!GetProcessId
0x10016599  8944240c             mov dword ptr [esp + 0xc], eax
0x1001659d  85c0                 test eax, eax
0x1001659f  0f843f010000         je 0x100166e4
0x100165a5  833da86e051000       cmp dword ptr [0x10056ea8], 0
0x100165ac  0f8432010000         je 0x100166e4
0x100165b2  8b3d04f10310         mov edi, dword ptr [0x1003f104]
0x100165b8  33f6                 xor esi, esi
0x100165ba  50                   push eax
0x100165bb  6a18                 push 0x18
0x100165bd  ff1574f00310         call dword ptr [0x1003f074]   ; KERNEL32.dll!CreateToolhelp32Snapshot
0x100165c3  8bd8                 mov ebx, eax
0x100165c5  83fbff               cmp ebx, -1
0x100165c8  7518                 jne 0x100165e2
0x100165ca  ffd7                 call edi
0x100165cc  83f818               cmp eax, 0x18
0x100165cf  750a                 jne 0x100165db
0x100165d1  8b44240c             mov eax, dword ptr [esp + 0xc]
0x100165d5  46                   inc esi
0x100165d6  83fe08               cmp esi, 8
0x100165d9  7cdf                 jl 0x100165ba
0x100165db  ffd7                 call edi
0x100165dd  e905010000           jmp 0x100166e7
0x100165e2  b878640110           mov eax, 0x10016478
0x100165e7  33f6                 xor esi, esi
0x100165e9  2b05a86e0510         sub eax, dword ptr [0x10056ea8]
0x100165ef  6824040000           push 0x424
0x100165f4  89442410             mov dword ptr [esp + 0x10], eax
0x100165f8  8d442420             lea eax, [esp + 0x20]
0x100165fc  56                   push esi
0x100165fd  50                   push eax
0x100165fe  e86dc90000           call 0x10022f70
0x10016603  83c40c               add esp, 0xc
0x10016606  c744241828040000     mov dword ptr [esp + 0x18], 0x428
0x1001660e  8d442418             lea eax, [esp + 0x18]
0x10016612  50                   push eax
0x10016613  53                   push ebx
0x10016614  ff15ccf00310         call dword ptr [0x1003f0cc]   ; KERNEL32.dll!Module32FirstW
0x1001661a  eb38                 jmp 0x10016654
0x1001661c  8b4c2410             mov ecx, dword ptr [esp + 0x10]
0x10016620  8bc1                 mov eax, ecx
0x10016622  83791407             cmp dword ptr [ecx + 0x14], 7
0x10016626  7602                 jbe 0x1001662a
0x10016628  8b01                 mov eax, dword ptr [ecx]
0x1001662a  50                   push eax
0x1001662b  8d84243c020000       lea eax, [esp + 0x23c]
0x10016632  50                   push eax
0x10016633  e8087d0100           call 0x1002e340
0x10016638  59                   pop ecx
0x10016639  59                   pop ecx
0x1001663a  85c0                 test eax, eax
0x1001663c  750a                 jne 0x10016648
0x1001663e  8b4c240c             mov ecx, dword ptr [esp + 0xc]
0x10016642  3b4c2430             cmp ecx, dword ptr [esp + 0x30]
0x10016646  7212                 jb 0x1001665a
0x10016648  8d442418             lea eax, [esp + 0x18]
0x1001664c  50                   push eax
0x1001664d  53                   push ebx
0x1001664e  ff15d4f00310         call dword ptr [0x1003f0d4]   ; KERNEL32.dll!Module32NextW
0x10016654  85c0                 test eax, eax
0x10016656  75c4                 jne 0x1001661c
0x10016658  eb06                 jmp 0x10016660
0x1001665a  8b74242c             mov esi, dword ptr [esp + 0x2c]
0x1001665e  03f1                 add esi, ecx
0x10016660  53                   push ebx
0x10016661  8b1d1cf00310         mov ebx, dword ptr [0x1003f01c]
0x10016667  ffd3                 call ebx
0x10016669  85f6                 test esi, esi
0x1001666b  7504                 jne 0x10016671
0x1001666d  6a7e                 push 0x7e
0x1001666f  eb75                 jmp 0x100166e6
0x10016671  33c0                 xor eax, eax
0x10016673  50                   push eax
0x10016674  50                   push eax
0x10016675  50                   push eax
0x10016676  56                   push esi
0x10016677  50                   push eax
0x10016678  50                   push eax
0x10016679  ff74242c             push dword ptr [esp + 0x2c]
0x1001667d  ff15d0f00310         call dword ptr [0x1003f0d0]   ; KERNEL32.dll!CreateRemoteThread
0x10016683  8bf0                 mov esi, eax
0x10016685  85f6                 test esi, esi
0x10016687  0f844effffff         je 0x100165db
0x1001668d  6830750000           push 0x7530
0x10016692  56                   push esi
0x10016693  ff15c0f10310         call dword ptr [0x1003f1c0]   ; KERNEL32.dll!WaitForSingleObject
0x10016699  c78424400400005a040000 mov dword ptr [esp + 0x440], 0x45a
0x100166a4  85c0                 test eax, eax
0x100166a6  7528                 jne 0x100166d0
0x100166a8  8d842440040000       lea eax, [esp + 0x440]
0x100166af  50                   push eax
0x100166b0  56                   push esi
0x100166b1  ff15c8f00310         call dword ptr [0x1003f0c8]   ; KERNEL32.dll!GetExitCodeThread
0x100166b7  85c0                 test eax, eax
0x100166b9  7509                 jne 0x100166c4
0x100166bb  ffd7                 call edi
0x100166bd  89842440040000       mov dword ptr [esp + 0x440], eax
0x100166c4  56                   push esi
0x100166c5  ffd3                 call ebx
0x100166c7  8b842440040000       mov eax, dword ptr [esp + 0x440]
0x100166ce  eb17                 jmp 0x100166e7
0x100166d0  3d02010000           cmp eax, 0x102
0x100166d5  75e4                 jne 0x100166bb
0x100166d7  c7842440040000b4050000 mov dword ptr [esp + 0x440], 0x5b4
0x100166e2  ebe0                 jmp 0x100166c4
0x100166e4  6a06                 push 6
0x100166e6  58                   pop eax
0x100166e7  8b8c2444040000       mov ecx, dword ptr [esp + 0x444]
0x100166ee  5f                   pop edi
0x100166ef  5e                   pop esi
0x100166f0  5b                   pop ebx
0x100166f1  33cc                 xor ecx, esp
0x100166f3  e84c620000           call 0x1001c944
0x100166f8  8be5                 mov esp, ebp
0x100166fa  5d                   pop ebp
0x100166fb  c3                   ret
0x100166fc  53                   push ebx
0x100166fd  56                   push esi
0x100166fe  57                   push edi
0x100166ff  8b3dc0f10310         mov edi, dword ptr [0x1003f1c0]
0x10016705  8bf1                 mov esi, ecx
0x10016707  6a00                 push 0
0x10016709  56                   push esi
0x1001670a  ffd7                 call edi
0x1001670c  85c0                 test eax, eax
0x1001670e  7456                 je 0x10016766
0x10016710  83f8ff               cmp eax, -1
0x10016713  7509                 jne 0x1001671e
0x10016715  5f                   pop edi
0x10016716  5e                   pop esi
0x10016717  5b                   pop ebx
0x10016718  ff2504f10310         jmp dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x1001671e  682b040000           push 0x42b
0x10016723  56                   push esi
0x10016724  ff1568f00310         call dword ptr [0x1003f068]   ; KERNEL32.dll!TerminateProcess
0x1001672a  85c0                 test eax, eax
0x1001672c  7515                 jne 0x10016743
0x1001672e  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10016734  6a00                 push 0
0x10016736  56                   push esi
0x10016737  8bd8                 mov ebx, eax
0x10016739  ffd7                 call edi
0x1001673b  85c0                 test eax, eax
0x1001673d  7427                 je 0x10016766
0x1001673f  8bc3                 mov eax, ebx
0x10016741  eb25                 jmp 0x10016768
0x10016743  6888130000           push 0x1388
0x10016748  56                   push esi
0x10016749  ffd7                 call edi
0x1001674b  85c0                 test eax, eax
0x1001674d  7417                 je 0x10016766
0x1001674f  3d02010000           cmp eax, 0x102
0x10016754  7507                 jne 0x1001675d
0x10016756  b8b4050000           mov eax, 0x5b4
0x1001675b  eb0b                 jmp 0x10016768
0x1001675d  5f                   pop edi
0x1001675e  5e                   pop esi
0x1001675f  5b                   pop ebx
0x10016760  ff2504f10310         jmp dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10016766  33c0                 xor eax, eax
0x10016768  5f                   pop edi
0x10016769  5e                   pop esi
0x1001676a  5b                   pop ebx
0x1001676b  c3                   ret
0x1001676c  681c010000           push 0x11c
0x10016771  b81ddc0310           mov eax, 0x1003dc1d
0x10016776  e877440200           call 0x1003abf2
0x1001677b  8bc2                 mov eax, edx
0x1001677d  89850cffffff         mov dword ptr [ebp - 0xf4], eax
0x10016783  8bf1                 mov esi, ecx
0x10016785  837e1000             cmp dword ptr [esi + 0x10], 0
0x10016789  0f8487060000         je 0x10016e16
0x1001678f  817e10fc7f0000       cmp dword ptr [esi + 0x10], 0x7ffc
0x10016796  0f877a060000         ja 0x10016e16
0x1001679c  51                   push ecx
0x1001679d  33db                 xor ebx, ebx
0x1001679f  8bc8                 mov ecx, eax
0x100167a1  53                   push ebx
0x100167a2  e868c3feff           call 0x10002b0f
0x100167a7  83cfff               or edi, 0xffffffff
0x100167aa  3bc7                 cmp eax, edi
0x100167ac  0f8564060000         jne 0x10016e16
0x100167b2  8b8d0cffffff         mov ecx, dword ptr [ebp - 0xf4]
0x100167b8  8b4910               mov ecx, dword ptr [ecx + 0x10]
0x100167bb  85c9                 test ecx, ecx
0x100167bd  7417                 je 0x100167d6
```

## detours_init @ `0x1001b640`

```asm
0x1001b640  17                   pop ss
0x1001b641  0000                 add byte ptr [eax], al
0x1001b643  56                   push esi
0x1001b644  e86a130000           call 0x1001c9b3
0x1001b649  59                   pop ecx
0x1001b64a  59                   pop ecx
0x1001b64b  5f                   pop edi
0x1001b64c  5e                   pop esi
0x1001b64d  b8846f0510           mov eax, 0x10056f84
0x1001b652  c3                   ret
0x1001b653  53                   push ebx
0x1001b654  56                   push esi
0x1001b655  57                   push edi
0x1001b656  6838a00410           push 0x1004a038
0x1001b65b  8bf9                 mov edi, ecx
0x1001b65d  ff15b4f00310         call dword ptr [0x1003f0b4]   ; KERNEL32.dll!GetModuleHandleW
0x1001b663  8b1d30f00310         mov ebx, dword ptr [0x1003f030]
0x1001b669  8d7730               lea esi, [edi + 0x30]
0x1001b66c  85c0                 test eax, eax
0x1001b66e  740a                 je 0x1001b67a
0x1001b670  6850ec0410           push 0x1004ec50
0x1001b675  50                   push eax
0x1001b676  ffd3                 call ebx
0x1001b678  8906                 mov dword ptr [esi], eax
0x1001b67a  6860ec0410           push 0x1004ec60
0x1001b67f  ff15b4f00310         call dword ptr [0x1003f0b4]   ; KERNEL32.dll!GetModuleHandleW
0x1001b685  85c0                 test eax, eax
0x1001b687  740b                 je 0x1001b694
0x1001b689  6878ec0410           push 0x1004ec78
0x1001b68e  50                   push eax
0x1001b68f  ffd3                 call ebx
0x1001b691  894734               mov dword ptr [edi + 0x34], eax
0x1001b694  833e00               cmp dword ptr [esi], 0
0x1001b697  0f8481000000         je 0x1001b71e
0x1001b69d  83c734               add edi, 0x34
0x1001b6a0  833f00               cmp dword ptr [edi], 0
0x1001b6a3  7479                 je 0x1001b71e
0x1001b6a5  e8965e0000           call 0x10021540
0x1001b6aa  85c0                 test eax, eax
0x1001b6ac  7403                 je 0x1001b6b1
0x1001b6ae  50                   push eax
0x1001b6af  eb6f                 jmp 0x1001b720
0x1001b6b1  ff15b0f00310         call dword ptr [0x1003f0b0]   ; KERNEL32.dll!GetCurrentThread
0x1001b6b7  50                   push eax
0x1001b6b8  e863630000           call 0x10021a20
0x1001b6bd  8bd8                 mov ebx, eax
0x1001b6bf  85db                 test ebx, ebx
0x1001b6c1  7412                 je 0x1001b6d5
0x1001b6c3  e8685d0000           call 0x10021430
0x1001b6c8  53                   push ebx
0x1001b6c9  6888ec0410           push 0x1004ec88
0x1001b6ce  e859000000           call 0x1001b72c
0x1001b6d3  eb53                 jmp 0x1001b728
0x1001b6d5  68adb70110           push 0x1001b7ad
0x1001b6da  56                   push esi
0x1001b6db  e800570000           call 0x10020de0
0x1001b6e0  8bf0                 mov esi, eax
0x1001b6e2  85f6                 test esi, esi
0x1001b6e4  740d                 je 0x1001b6f3
0x1001b6e6  e8455d0000           call 0x10021430
0x1001b6eb  56                   push esi
0x1001b6ec  68b0ec0410           push 0x1004ecb0
0x1001b6f1  ebdb                 jmp 0x1001b6ce
0x1001b6f3  6851b70110           push 0x1001b751
0x1001b6f8  57                   push edi
0x1001b6f9  e8e2560000           call 0x10020de0
0x1001b6fe  8bf0                 mov esi, eax
0x1001b700  85f6                 test esi, esi
0x1001b702  740d                 je 0x1001b711
0x1001b704  e8275d0000           call 0x10021430
0x1001b709  56                   push esi
0x1001b70a  68d0ec0410           push 0x1004ecd0
0x1001b70f  ebbd                 jmp 0x1001b6ce
0x1001b711  e88a5e0000           call 0x100215a0
0x1001b716  85c0                 test eax, eax
0x1001b718  7594                 jne 0x1001b6ae
0x1001b71a  b001                 mov al, 1
0x1001b71c  eb0a                 jmp 0x1001b728
0x1001b71e  6a7f                 push 0x7f
0x1001b720  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x1001b726  32c0                 xor al, al
0x1001b728  5f                   pop edi
0x1001b729  5e                   pop esi
0x1001b72a  5b                   pop ebx
0x1001b72b  c3                   ret
0x1001b72c  55                   push ebp
0x1001b72d  8bec                 mov ebp, esp
0x1001b72f  ff750c               push dword ptr [ebp + 0xc]
0x1001b732  ff7508               push dword ptr [ebp + 8]
0x1001b735  6808ec0410           push 0x1004ec08
0x1001b73a  e8110a0000           call 0x1001c150
```

## 关键函数的直接调用 xref

| 目标 | 调用源 |
|---|---|
| `0x100164a0` | 无 |
| `0x10016560` | 无 |
| `0x1001b640` | 无 |
| `0x1001bc4b` | 无 |
| `0x1001ae90` | `0x1001bc42` |
| `0x1001aff0` | `0x1001bc51` |
| `0x10018630` | 无 |
| `0x10016e10` | 无 |
| `0x10016478` | 无 |
| `0x1001bc3c` | 无 |