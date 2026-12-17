# SIO nv.dat nativeValue/runexe 静态指令轨迹

坐标为 VA（ImageBase=0x10000000）；仅静态分析。

## v8_injection_region @ `0x10010802`

```asm
0x10010802  c745d007000000       mov dword ptr [ebp - 0x30], 7
0x10010809  668945bc             mov word ptr [ebp - 0x44], ax
0x1001080d  c645fc02             mov byte ptr [ebp - 4], 2
0x10010811  394104               cmp dword ptr [ecx + 4], eax
0x10010814  7413                 je 0x10010829
0x10010816  ff7104               push dword ptr [ecx + 4]
0x10010819  ff31                 push dword ptr [ecx]
0x1001081b  8d4dbc               lea ecx, [ebp - 0x44]
0x1001081e  e8c513ffff           call 0x10001be8
0x10010823  8b8d98feffff         mov ecx, dword ptr [ebp - 0x168]
0x10010829  51                   push ecx
0x1001082a  c745fc01000000       mov dword ptr [ebp - 4], 1
0x10010831  ff95a4feffff         call dword ptr [ebp - 0x15c]
0x10010837  837dd007             cmp dword ptr [ebp - 0x30], 7
0x1001083b  8d45bc               lea eax, [ebp - 0x44]
0x1001083e  8b3d98f00310         mov edi, dword ptr [0x1003f098]
0x10010844  0f4745bc             cmova eax, dword ptr [ebp - 0x44]
0x10010848  59                   pop ecx
0x10010849  50                   push eax
0x1001084a  ffd7                 call edi
0x1001084c  50                   push eax
0x1001084d  68e8a70410           push 0x1004a7e8   ; UTF16 0x1004a7e8='[SIO] PID=%lu main-frame URL=%s'
0x10010852  e8f9b80000           call 0x1001c150   ; UTF16 0x1001c150='Â唀\uec8b\uec83ꄤ偀စ씳䖉囼\uf28b譗㏹觉\ue07d綉㧠၎\u0e75汨ҟ謐\ue8cf杞\ufffe瓫纃༔욋ɶڋ兑ｪ児ｑ㐕ϰ樐倀䶍觤\ue045巨ﹹ菿\uf87d贇\ue44d䜏\ue44d纃༔ɶ㚋痿几ｪ橖樀\uff00㐕ϰ謐\uf44d䖍䧤綃߸䶉\u0ff4䕇㏤曒ᒉ赈\ue445譐\ue8cf媅\ufffe䶍\ue8e4尮\ufffe䶋诼忇촳\ue85eܾ'
0x10010857  83c408               add esp, 8
0x1001085a  8d4dbc               lea ecx, [ebp - 0x44]
0x1001085d  6a3a                 push 0x3a
0x1001085f  e8ab22ffff           call 0x10002b0f
0x10010864  83f8ff               cmp eax, -1
0x10010867  0f844b080000         je 0x100110b8
0x1001086d  85c0                 test eax, eax
0x1001086f  0f8443080000         je 0x100110b8
0x10010875  50                   push eax
0x10010876  56                   push esi
0x10010877  8d45a4               lea eax, [ebp - 0x5c]
0x1001087a  50                   push eax
0x1001087b  8d4dbc               lea ecx, [ebp - 0x44]
0x1001087e  e8f7aaffff           call 0x1000b37a
0x10010883  c645fc04             mov byte ptr [ebp - 4], 4
0x10010887  8d45a4               lea eax, [ebp - 0x5c]
0x1001088a  837db807             cmp dword ptr [ebp - 0x48], 7
0x1001088e  6828a80410           push 0x1004a828   ; UTF16 0x1004a828='http'
0x10010893  0f4745a4             cmova eax, dword ptr [ebp - 0x5c]
0x10010897  50                   push eax
0x10010898  e8a3da0100           call 0x1002e340
0x1001089d  59                   pop ecx
0x1001089e  59                   pop ecx
0x1001089f  85c0                 test eax, eax
0x100108a1  0f8409080000         je 0x100110b0
0x100108a7  837db807             cmp dword ptr [ebp - 0x48], 7
0x100108ab  8d45a4               lea eax, [ebp - 0x5c]
0x100108ae  6834a80410           push 0x1004a834   ; UTF16 0x1004a834='https'
0x100108b3  0f4745a4             cmova eax, dword ptr [ebp - 0x5c]
0x100108b7  50                   push eax
0x100108b8  e883da0100           call 0x1002e340
0x100108bd  59                   pop ecx
0x100108be  59                   pop ecx
0x100108bf  85c0                 test eax, eax
0x100108c1  0f84e9070000         je 0x100110b0
0x100108c7  6858a60410           push 0x1004a658   ; UTF16 0x1004a658='散彦㡶潣瑮硥彴敧彴畣牲湥彴潣瑮硥t'
0x100108cc  ffb58cfeffff         push dword ptr [ebp - 0x174]
0x100108d2  ff1530f00310         call dword ptr [0x1003f030]   ; KERNEL32.dll!GetProcAddress
0x100108d8  85c0                 test eax, eax
0x100108da  0f84d0070000         je 0x100110b0
0x100108e0  0f57c0               xorps xmm0, xmm0
0x100108e3  c685a3feffff00       mov byte ptr [ebp - 0x15d], 0
0x100108ea  660f13855cfeffff     movlpd qword ptr [ebp - 0x1a4], xmm0
0x100108f2  ffd0                 call eax
0x100108f4  8bf0                 mov esi, eax
0x100108f6  c78560feffff40a80410 mov dword ptr [ebp - 0x1a0], 0x1004a840   ; UTF16 0x1004a840='currentContext'
0x10010900  89b55cfeffff         mov dword ptr [ebp - 0x1a4], esi
0x10010906  c645fc05             mov byte ptr [ebp - 4], 5
0x1001090a  85f6                 test esi, esi
0x1001090c  742b                 je 0x10010939
0x1001090e  833e38               cmp dword ptr [esi], 0x38
0x10010911  7526                 jne 0x10010939
0x10010913  8b4618               mov eax, dword ptr [esi + 0x18]
0x10010916  85c0                 test eax, eax
0x10010918  741f                 je 0x10010939
0x1001091a  837e3000             cmp dword ptr [esi + 0x30], 0
0x1001091e  7419                 je 0x10010939
0x10010920  56                   push esi
0x10010921  ffd0                 call eax
0x10010923  85c0                 test eax, eax
0x10010925  7412                 je 0x10010939
0x10010927  53                   push ebx
0x10010928  ff5304               call dword ptr [ebx + 4]
0x1001092b  53                   push ebx
0x1001092c  56                   push esi
0x1001092d  ff5630               call dword ptr [esi + 0x30]
0x10010930  85c0                 test eax, eax
0x10010932  0f9585a3feffff       setne byte ptr [ebp - 0x15d]
0x10010939  ffd7                 call edi
0x1001093b  80bda3feffff00       cmp byte ptr [ebp - 0x15d], 0
0x10010942  0f845d070000         je 0x100110a5
0x10010948  ffd7                 call edi
0x1001094a  8b859cfeffff         mov eax, dword ptr [ebp - 0x164]
0x10010950  8b7010               mov esi, dword ptr [eax + 0x10]
0x10010953  8b4014               mov eax, dword ptr [eax + 0x14]
0x10010956  898598feffff         mov dword ptr [ebp - 0x168], eax
0x1001095c  3bf0                 cmp esi, eax
0x1001095e  7422                 je 0x10010982   ; UTF16 0x10010982='薋ﺌ\uffff薉ﺌ\uffff\ud7ff౪믨¿謀姰떉ﺘ\uffff䗆ۼ襓윞ц'
0x10010960  53                   push ebx
0x10010961  ff5304               call dword ptr [ebx + 4]
0x10010964  8b06                 mov eax, dword ptr [esi]
0x10010966  53                   push ebx
0x10010967  8b00                 mov eax, dword ptr [eax]
0x10010969  50                   push eax
0x1001096a  ff5030               call dword ptr [eax + 0x30]
0x1001096d  85c0                 test eax, eax
0x1001096f  0f8530070000         jne 0x100110a5
0x10010975  83c604               add esi, 4
0x10010978  3bb598feffff         cmp esi, dword ptr [ebp - 0x168]
0x1001097e  75e0                 jne 0x10010960
0x10010980  eb0c                 jmp 0x1001098e   ; UTF16 0x1001098e='\ud7ff౪믨¿謀姰떉ﺘ\uffff䗆ۼ襓윞ц'
0x10010982  8b858cfeffff         mov eax, dword ptr [ebp - 0x174]
0x10010988  89858cfeffff         mov dword ptr [ebp - 0x174], eax
0x1001098e  ffd7                 call edi
0x10010990  6a0c                 push 0xc
0x10010992  e8bbbf0000           call 0x1001c952
0x10010997  8bf0                 mov esi, eax
0x10010999  59                   pop ecx
0x1001099a  89b598feffff         mov dword ptr [ebp - 0x168], esi
0x100109a0  c645fc06             mov byte ptr [ebp - 4], 6
0x100109a4  53                   push ebx
0x100109a5  891e                 mov dword ptr [esi], ebx
0x100109a7  c7460400000000       mov dword ptr [esi + 4], 0
0x100109ae  c7460800000000       mov dword ptr [esi + 8], 0
0x100109b5  ff5304               call dword ptr [ebx + 4]
0x100109b8  8b06                 mov eax, dword ptr [esi]
0x100109ba  50                   push eax
0x100109bb  ff501c               call dword ptr [eax + 0x1c]
0x100109be  894608               mov dword ptr [esi + 8], eax
0x100109c1  89b5a4feffff         mov dword ptr [ebp - 0x15c], esi
0x100109c7  c645fc07             mov byte ptr [ebp - 4], 7
0x100109cb  ffd7                 call edi
0x100109cd  8b8d9cfeffff         mov ecx, dword ptr [ebp - 0x164]
0x100109d3  83c110               add ecx, 0x10
0x100109d6  8b5104               mov edx, dword ptr [ecx + 4]
0x100109d9  3b5108               cmp edx, dword ptr [ecx + 8]
0x100109dc  7416                 je 0x100109f4   ; UTF16 0x100109f4='薍ﺤ\uffff剐䏨\t謀꒵\ufffe\uffff࿗쁗晓ጏ邅\ufffe\uffff\u2453\ud88b藇ﺔ\uffffꡠင鶉ﺐ\uffff왓ﱅ（僗灨Ҩ\ue810뜔'
0x100109de  8b8598feffff         mov eax, dword ptr [ebp - 0x168]
0x100109e4  33f6                 xor esi, esi
0x100109e6  8902                 mov dword ptr [edx], eax
0x100109e8  83410404             add dword ptr [ecx + 4], 4
0x100109ec  89b5a4feffff         mov dword ptr [ebp - 0x15c], esi
0x100109f2  eb13                 jmp 0x10010a07   ; UTF16 0x10010a07='\ud7ff圏叀ས蔓ﺐ\uffff叿謤쟘钅\ufffe惿Ҩ褐邝\ufffe叿䗆ࣼ\ud7ff桐ꡰငᓨ·茀ೄ\udb85ၵ趍ﺐ\uffff엨\n\ue900ؽ'
0x100109f4  8d85a4feffff         lea eax, [ebp - 0x15c]
0x100109fa  50                   push eax
0x100109fb  52                   push edx
0x100109fc  e843090000           call 0x10011344   ; UTF16 0x10011344='譕菬⣬䖋匌譖ࡵ\ude8b譗觹ﱅ䞋⬄⬇섟˸﯁㴂\uffff㿿萏ď'
0x10010a01  8bb5a4feffff         mov esi, dword ptr [ebp - 0x15c]
0x10010a07  ffd7                 call edi
0x10010a09  0f57c0               xorps xmm0, xmm0
0x10010a0c  53                   push ebx
0x10010a0d  660f138590feffff     movlpd qword ptr [ebp - 0x170], xmm0
0x10010a15  ff5324               call dword ptr [ebx + 0x24]
0x10010a18  8bd8                 mov ebx, eax
0x10010a1a  c78594feffff60a80410 mov dword ptr [ebp - 0x16c], 0x1004a860   ; UTF16 0x1004a860='global'
0x10010a24  899d90feffff         mov dword ptr [ebp - 0x170], ebx
0x10010a2a  53                   push ebx
0x10010a2b  c645fc08             mov byte ptr [ebp - 4], 8
0x10010a2f  ffd7                 call edi
0x10010a31  50                   push eax
0x10010a32  6870a80410           push 0x1004a870   ; UTF16 0x1004a870='[SIO] PID=%lu get_global returned; object=%p'
0x10010a37  e814b70000           call 0x1001c150   ; UTF16 0x1001c150='Â唀\uec8b\uec83ꄤ偀စ씳䖉囼\uf28b譗㏹觉\ue07d綉㧠၎\u0e75汨ҟ謐\ue8cf杞\ufffe瓫纃༔욋ɶڋ兑ｪ児ｑ㐕ϰ樐倀䶍觤\ue045巨ﹹ菿\uf87d贇\ue44d䜏\ue44d纃༔ɶ㚋痿几ｪ橖樀\uff00㐕ϰ謐\uf44d䖍䧤綃߸䶉\u0ff4䕇㏤曒ᒉ赈\ue445譐\ue8cf媅\ufffe䶍\ue8e4尮\ufffe䶋诼忇촳\ue85eܾ'
0x10010a3c  83c40c               add esp, 0xc
0x10010a3f  85db                 test ebx, ebx
0x10010a41  7510                 jne 0x10010a53   ; UTF16 0x10010a53='㮁Ü'
0x10010a43  8d8d90feffff         lea ecx, [ebp - 0x170]
0x10010a49  e8c50a0000           call 0x10011513   ; UTF16 0x10011513='譕櫬棿슗ဃꅤ'
0x10010a4e  e93d060000           jmp 0x10011090   ; UTF16 0x10011090='\uf685ᅴ캋䃨\uffe7櫿嘌\udfe8¸夀赙岍\ufffe\ue8ffѣ'
0x10010a53  813bdc000000         cmp dword ptr [ebx], 0xdc
0x10010a59  75e8                 jne 0x10010a43   ; UTF16 0x10010a43='趍ﺐ\uffff엨\n\ue900ؽ'
0x10010a5b  68cca80410           push 0x1004a8cc   ; UTF16 0x1004a8cc='__sio_injected__'
0x10010a60  8d8d74ffffff         lea ecx, [ebp - 0x8c]
0x10010a66  e8751effff           call 0x100028e0   ; UTF16 0x100028e0='譕囬譗㏱诀ࡍﺋ趫ɑꮫ㎫觿ၾ纉昔Ƌ솃昂윻\uf575쨫六ｑࡵ캋惨\ufff7忿욋嵞ӂ唀\uec8b\ue483菠壬䂡Ր㌐规⑄噔警㏂诶译ࡍ譗曺䒉Ḥ璉堤㔹溘စ䙴旅爐ཁ삷ၪས쁮\ue2c4祽엀翾⑄堤\uf8c5앷濾씇痽⑄씠\ud7fd览\u244c蕘诉ࡍ㍵삃茐\u10c6잃㬠엁矸흶䚍㬄࿁芇'
0x10010a6b  8d8578feffff         lea eax, [ebp - 0x188]
0x10010a71  c645fc09             mov byte ptr [ebp - 4], 9
0x10010a75  50                   push eax
0x10010a76  8d8d74ffffff         lea ecx, [ebp - 0x8c]
0x10010a7c  e89ba80000           call 0x1001b31c
0x10010a81  8bf0                 mov esi, eax
0x10010a83  8dbda8feffff         lea edi, [ebp - 0x158]
0x10010a89  59                   pop ecx
0x10010a8a  8d85a8feffff         lea eax, [ebp - 0x158]
0x10010a90  0f57c0               xorps xmm0, xmm0
0x10010a93  50                   push eax
0x10010a94  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10010a95  53                   push ebx
0x10010a96  660f138584feffff     movlpd qword ptr [ebp - 0x17c], xmm0
0x10010a9e  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10010a9f  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10010aa0  ff9390000000         call dword ptr [ebx + 0x90]
0x10010aa6  8bf0                 mov esi, eax
0x10010aa8  c78588fefffff0a80410 mov dword ptr [ebp - 0x178], 0x1004a8f0   ; UTF16 0x1004a8f0='marker'
0x10010ab2  89b584feffff         mov dword ptr [ebp - 0x17c], esi
0x10010ab8  c645fc0a             mov byte ptr [ebp - 4], 0xa
0x10010abc  85f6                 test esi, esi
0x10010abe  7414                 je 0x10010ad4   ; UTF16 0x10010ad4='hҩ贐岍\uffff\ue8ff᷼\uffff薍ﹸ\uffff䗆\u0bfc赐岍\uffff\ue8ffꠢ'
0x10010ac0  56                   push esi
0x10010ac1  ff5620               call dword ptr [esi + 0x20]
0x10010ac4  85c0                 test eax, eax
0x10010ac6  740c                 je 0x10010ad4   ; UTF16 0x10010ad4='hҩ贐岍\uffff\ue8ff᷼\uffff薍ﹸ\uffff䗆\u0bfc赐岍\uffff\ue8ffꠢ'
0x10010ac8  56                   push esi
0x10010ac9  ff5650               call dword ptr [esi + 0x50]
0x10010acc  85c0                 test eax, eax
0x10010ace  0f8595050000         jne 0x10011069
0x10010ad4  6800a90410           push 0x1004a900   ; UTF16 0x1004a900='__sioNativeValue'
0x10010ad9  8d8d5cffffff         lea ecx, [ebp - 0xa4]
0x10010adf  e8fc1dffff           call 0x100028e0   ; UTF16 0x100028e0='譕囬譗㏱诀ࡍﺋ趫ɑꮫ㎫觿ၾ纉昔Ƌ솃昂윻\uf575쨫六ｑࡵ캋惨\ufff7忿욋嵞ӂ唀\uec8b\ue483菠壬䂡Ր㌐规⑄噔警㏂诶译ࡍ譗曺䒉Ḥ璉堤㔹溘စ䙴旅爐ཁ삷ၪས쁮\ue2c4祽엀翾⑄堤\uf8c5앷濾씇痽⑄씠\ud7fd览\u244c蕘诉ࡍ㍵삃茐\u10c6잃㬠엁矸흶䚍㬄࿁芇'
0x10010ae4  8d8578feffff         lea eax, [ebp - 0x188]
0x10010aea  c645fc0b             mov byte ptr [ebp - 4], 0xb
0x10010aee  50                   push eax
0x10010aef  8d8d5cffffff         lea ecx, [ebp - 0xa4]
0x10010af5  e822a80000           call 0x1001b31c
0x10010afa  8bf0                 mov esi, eax
0x10010afc  8dbd14ffffff         lea edi, [ebp - 0xec]
0x10010b02  59                   pop ecx
0x10010b03  8d8514ffffff         lea eax, [ebp - 0xec]
0x10010b09  0f57c0               xorps xmm0, xmm0
0x10010b0c  50                   push eax
0x10010b0d  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10010b0e  53                   push ebx
0x10010b0f  660f138570feffff     movlpd qword ptr [ebp - 0x190], xmm0
0x10010b17  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10010b18  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10010b19  ff9390000000         call dword ptr [ebx + 0x90]
0x10010b1f  898570feffff         mov dword ptr [ebp - 0x190], eax
0x10010b25  c78574feffff24a90410 mov dword ptr [ebp - 0x18c], 0x1004a924   ; UTF16 0x1004a924='existingValueFunction'
0x10010b2f  c645fc0c             mov byte ptr [ebp - 4], 0xc
0x10010b33  85c0                 test eax, eax
0x10010b35  740c                 je 0x10010b43
0x10010b37  50                   push eax
0x10010b38  ff5044               call dword ptr [eax + 0x44]
0x10010b3b  85c0                 test eax, eax
0x10010b3d  0f85c1000000         jne 0x10010c04   ; UTF16 0x10010c04='\udb33㫨¬栀ꥐင趍ﻼ\uffff薉ﺜ\uffff뿨＜跿碅\ufffe웿ﱅ倎趍ﻼ\uffff\ue5e8¦謀跰傽\uffff姿薍ｐ\uffff圏僀ꖥ讥邵\ufffe囿ས蔓ﹼ\uffff雿\x90'
0x10010b43  6a34                 push 0x34
0x10010b45  e808be0000           call 0x1001c952
0x10010b4a  6a34                 push 0x34
0x10010b4c  8bf0                 mov esi, eax
0x10010b4e  33db                 xor ebx, ebx
0x10010b50  53                   push ebx
0x10010b51  56                   push esi
0x10010b52  89b59cfeffff         mov dword ptr [ebp - 0x164], esi
0x10010b58  e813240100           call 0x10022f70
0x10010b5d  83c410               add esp, 0x10
0x10010b60  8bce                 mov ecx, esi
0x10010b62  ffb58cfeffff         push dword ptr [ebp - 0x174]
0x10010b68  e8320a0000           call 0x1001159f
0x10010b6d  8bf0                 mov esi, eax
0x10010b6f  395e1c               cmp dword ptr [esi + 0x1c], ebx
0x10010b72  0f84b9060000         je 0x10011231
0x10010b78  395e20               cmp dword ptr [esi + 0x20], ebx
0x10010b7b  0f84b0060000         je 0x10011231
0x10010b81  395e24               cmp dword ptr [esi + 0x24], ebx
0x10010b84  0f84a7060000         je 0x10011231
0x10010b8a  395e28               cmp dword ptr [esi + 0x28], ebx
0x10010b8d  0f849e060000         je 0x10011231
0x10010b93  0f57c0               xorps xmm0, xmm0
0x10010b96  56                   push esi
0x10010b97  660f13857cfeffff     movlpd qword ptr [ebp - 0x184], xmm0
0x10010b9f  ff5604               call dword ptr [esi + 4]
0x10010ba2  8d8514ffffff         lea eax, [ebp - 0xec]
0x10010ba8  56                   push esi
0x10010ba9  50                   push eax
0x10010baa  ff9564feffff         call dword ptr [ebp - 0x19c]
0x10010bb0  59                   pop ecx
0x10010bb1  8bf8                 mov edi, eax
0x10010bb3  899d80feffff         mov dword ptr [ebp - 0x180], ebx
0x10010bb9  59                   pop ecx
0x10010bba  89bd7cfeffff         mov dword ptr [ebp - 0x184], edi
0x10010bc0  56                   push esi
0x10010bc1  c645fc0d             mov byte ptr [ebp - 4], 0xd
0x10010bc5  ff5608               call dword ptr [esi + 8]
0x10010bc8  85ff                 test edi, edi
0x10010bca  0f8451060000         je 0x10011221
0x10010bd0  57                   push edi
0x10010bd1  ff5704               call dword ptr [edi + 4]
0x10010bd4  6a07                 push 7
0x10010bd6  57                   push edi
0x10010bd7  8d8514ffffff         lea eax, [ebp - 0xec]
0x10010bdd  50                   push eax
0x10010bde  8b8590feffff         mov eax, dword ptr [ebp - 0x170]
0x10010be4  50                   push eax
0x10010be5  ff9098000000         call dword ptr [eax + 0x98]
0x10010beb  85c0                 test eax, eax
0x10010bed  0f842e060000         je 0x10011221
0x10010bf3  8d8d7cfeffff         lea ecx, [ebp - 0x184]
0x10010bf9  c645fc0c             mov byte ptr [ebp - 4], 0xc
0x10010bfd  e811090000           call 0x10011513   ; UTF16 0x10011513='譕櫬棿슗ဃꅤ'
0x10010c02  eb02                 jmp 0x10010c06   ; UTF16 0x10010c06='㫨¬栀ꥐင趍ﻼ\uffff薉ﺜ\uffff뿨＜跿碅\ufffe웿ﱅ倎趍ﻼ\uffff\ue5e8¦謀跰傽\uffff姿薍ｐ\uffff圏僀ꖥ讥邵\ufffe囿ས蔓ﹼ\uffff雿\x90'
0x10010c04  33db                 xor ebx, ebx
0x10010c06  e83aac0000           call 0x1001b845
0x10010c0b  6850a90410           push 0x1004a950   ; UTF16 0x1004a950='__sioNativeNotify'
0x10010c10  8d8dfcfeffff         lea ecx, [ebp - 0x104]
0x10010c16  89859cfeffff         mov dword ptr [ebp - 0x164], eax
0x10010c1c  e8bf1cffff           call 0x100028e0   ; UTF16 0x100028e0='譕囬譗㏱诀ࡍﺋ趫ɑꮫ㎫觿ၾ纉昔Ƌ솃昂윻\uf575쨫六ｑࡵ캋惨\ufff7忿욋嵞ӂ唀\uec8b\ue483菠壬䂡Ր㌐规⑄噔警㏂诶译ࡍ譗曺䒉Ḥ璉堤㔹溘စ䙴旅爐ཁ삷ၪས쁮\ue2c4祽엀翾⑄堤\uf8c5앷濾씇痽⑄씠\ud7fd览\u244c蕘诉ࡍ㍵삃茐\u10c6잃㬠엁矸흶䚍㬄࿁芇'
0x10010c21  8d8578feffff         lea eax, [ebp - 0x188]
0x10010c27  c645fc0e             mov byte ptr [ebp - 4], 0xe
0x10010c2b  50                   push eax
0x10010c2c  8d8dfcfeffff         lea ecx, [ebp - 0x104]
0x10010c32  e8e5a60000           call 0x1001b31c
0x10010c37  8bf0                 mov esi, eax
0x10010c39  8dbd50ffffff         lea edi, [ebp - 0xb0]
0x10010c3f  59                   pop ecx
0x10010c40  8d8550ffffff         lea eax, [ebp - 0xb0]
0x10010c46  0f57c0               xorps xmm0, xmm0
0x10010c49  50                   push eax
0x10010c4a  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10010c4b  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10010c4c  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10010c4d  8bb590feffff         mov esi, dword ptr [ebp - 0x170]
0x10010c53  56                   push esi
0x10010c54  660f13857cfeffff     movlpd qword ptr [ebp - 0x184], xmm0
0x10010c5c  ff9690000000         call dword ptr [esi + 0x90]
0x10010c62  89857cfeffff         mov dword ptr [ebp - 0x184], eax
0x10010c68  c78580feffff74a90410 mov dword ptr [ebp - 0x180], 0x1004a974   ; UTF16 0x1004a974='existingNotifyFunction'
0x10010c72  c645fc0f             mov byte ptr [ebp - 4], 0xf
0x10010c76  85c0                 test eax, eax
0x10010c78  740c                 je 0x10010c86
0x10010c7a  50                   push eax
0x10010c7b  ff5044               call dword ptr [eax + 0x44]
0x10010c7e  85c0                 test eax, eax
0x10010c80  0f85a3000000         jne 0x10010d29   ; UTF16 0x10010d29='ꡨҩ贐\ue48d\ufffe\ue8ffᮧ\uffff䗆ᇼ쏨b謀跐첍\ufffe\ue8ff疷'
0x10010c86  6a28                 push 0x28
0x10010c88  e8c5bc0000           call 0x1001c952
0x10010c8d  59                   pop ecx
0x10010c8e  6a0a                 push 0xa
0x10010c90  8bd0                 mov edx, eax
0x10010c92  33c0                 xor eax, eax
0x10010c94  59                   pop ecx
0x10010c95  ffb59cfeffff         push dword ptr [ebp - 0x164]
0x10010c9b  8bfa                 mov edi, edx
0x10010c9d  8955e8               mov dword ptr [ebp - 0x18], edx
0x10010ca0  ffb58cfeffff         push dword ptr [ebp - 0x174]
0x10010ca6  f3ab                 rep stosd dword ptr es:[edi], eax
0x10010ca8  8bca                 mov ecx, edx
0x10010caa  e88218ffff           call 0x10002531
0x10010caf  8bf8                 mov edi, eax
0x10010cb1  57                   push edi
0x10010cb2  395f1c               cmp dword ptr [edi + 0x1c], ebx
0x10010cb5  7508                 jne 0x10010cbf
0x10010cb7  ff5708               call dword ptr [edi + 8]
0x10010cba  e97e030000           jmp 0x1001103d
0x10010cbf  8b8598feffff         mov eax, dword ptr [ebp - 0x168]
0x10010cc5  897804               mov dword ptr [eax + 4], edi
0x10010cc8  ff5704               call dword ptr [edi + 4]
0x10010ccb  0f57c0               xorps xmm0, xmm0
0x10010cce  57                   push edi
0x10010ccf  660f1345e4           movlpd qword ptr [ebp - 0x1c], xmm0
0x10010cd4  ff5704               call dword ptr [edi + 4]
0x10010cd7  8d8550ffffff         lea eax, [ebp - 0xb0]
0x10010cdd  57                   push edi
0x10010cde  50                   push eax
0x10010cdf  ff9564feffff         call dword ptr [ebp - 0x19c]
0x10010ce5  59                   pop ecx
0x10010ce6  59                   pop ecx
0x10010ce7  8945e4               mov dword ptr [ebp - 0x1c], eax
0x10010cea  895de8               mov dword ptr [ebp - 0x18], ebx
0x10010ced  57                   push edi
0x10010cee  c645fc10             mov byte ptr [ebp - 4], 0x10
0x10010cf2  ff5708               call dword ptr [edi + 8]
0x10010cf5  8b5de4               mov ebx, dword ptr [ebp - 0x1c]
0x10010cf8  85db                 test ebx, ebx
0x10010cfa  0f8414050000         je 0x10011214   ; UTF16 0x10011214='䶍\ue8e4˷'
0x10010d00  53                   push ebx
0x10010d01  ff5304               call dword ptr [ebx + 4]
0x10010d04  6a07                 push 7
0x10010d06  53                   push ebx
0x10010d07  8d8550ffffff         lea eax, [ebp - 0xb0]
0x10010d0d  50                   push eax
0x10010d0e  56                   push esi
0x10010d0f  ff9698000000         call dword ptr [esi + 0x98]
0x10010d15  85c0                 test eax, eax
0x10010d17  0f84f7040000         je 0x10011214   ; UTF16 0x10011214='䶍\ue8e4˷'
0x10010d1d  8d4de4               lea ecx, [ebp - 0x1c]
0x10010d20  c645fc0f             mov byte ptr [ebp - 4], 0xf
0x10010d24  e8ea070000           call 0x10011513   ; UTF16 0x10011513='譕櫬棿슗ဃꅤ'
0x10010d29  68a8a90410           push 0x1004a9a8   ; UTF16 0x1004a9a8="\n(function(processId, runPath, clientFilename) {\n    if (window.__sio_bridge_ready__) return;\n    var nativeValue = window.__sioNativeValue;\n    if (typeof nativeValue !== 'functio"
0x10010d2e  8d8de4feffff         lea ecx, [ebp - 0x11c]
0x10010d34  e8a71bffff           call 0x100028e0   ; UTF16 0x100028e0='譕囬譗㏱诀ࡍﺋ趫ɑꮫ㎫觿ၾ纉昔Ƌ솃昂윻\uf575쨫六ｑࡵ캋惨\ufff7忿욋嵞ӂ唀\uec8b\ue483菠壬䂡Ր㌐规⑄噔警㏂诶译ࡍ譗曺䒉Ḥ璉堤㔹溘စ䙴旅爐ཁ삷ၪས쁮\ue2c4祽엀翾⑄堤\uf8c5앷濾씇痽⑄씠\ud7fd览\u244c蕘诉ࡍ㍵삃茐\u10c6잃㬠엁矸흶䚍㬄࿁芇'
0x10010d39  c645fc11             mov byte ptr [ebp - 4], 0x11
0x10010d3d  e8c3620000           call 0x10017005   ; UTF16 0x10017005='ꅤ,'
0x10010d42  8bd0                 mov edx, eax
0x10010d44  8d8dccfeffff         lea ecx, [ebp - 0x134]
0x10010d4a  e8b7750000           call 0x10018306   ; UTF16 0x10018306='譕凬噑兗懲\uf18b譑觏ﱵ绨'
0x10010d4f  e8b1620000           call 0x10017005   ; UTF16 0x10017005='ꅤ,'
0x10010d54  8bd0                 mov edx, eax
0x10010d56  8d8db4feffff         lea ecx, [ebp - 0x14c]
0x10010d5c  e8ef670000           call 0x10017550   ; UTF16 0x10017550='譕櫬棿\udd44ဃꅤ'
0x10010d61  6890c60410           push 0x1004c690   ; UTF16 0x1004c690='sio://bridge'
0x10010d66  8d4dd4               lea ecx, [ebp - 0x2c]
0x10010d69  c645fc13             mov byte ptr [ebp - 4], 0x13
0x10010d6d  e86e1bffff           call 0x100028e0   ; UTF16 0x100028e0='譕囬譗㏱诀ࡍﺋ趫ɑꮫ㎫觿ၾ纉昔Ƌ솃昂윻\uf575쨫六ｑࡵ캋惨\ufff7忿욋嵞ӂ唀\uec8b\ue483菠壬䂡Ր㌐规⑄噔警㏂诶译ࡍ譗曺䒉Ḥ璉堤㔹溘စ䙴旅爐ཁ삷ၪས쁮\ue2c4祽엀翾⑄堤\uf8c5앷濾씇痽⑄씠\ud7fd览\u244c蕘诉ࡍ㍵삃茐\u10c6잃㬠엁矸흶䚍㬄࿁芇'
0x10010d72  8d95b4feffff         lea edx, [ebp - 0x14c]
0x10010d78  c645fc14             mov byte ptr [ebp - 4], 0x14
0x10010d7c  8d8d0cfeffff         lea ecx, [ebp - 0x1f4]
0x10010d82  e873a70000           call 0x1001b4fa
0x10010d87  8bd8                 mov ebx, eax
0x10010d89  8d95ccfeffff         lea edx, [ebp - 0x134]
```

## nativeValue_dispatcher @ `0x100118b3`

```asm
0x100118b3  68d0000000           push 0xd0
0x100118b8  b8b8d30310           mov eax, 0x1003d3b8
0x100118bd  e830930200           call 0x1003abf2   ; UTF16 0x1003abf2='摐㗿'
0x100118c2  8b4508               mov eax, dword ptr [ebp + 8]
0x100118c5  8dbd44ffffff         lea edi, [ebp - 0xbc]
0x100118cb  8b5518               mov edx, dword ptr [ebp + 0x18]
0x100118ce  33db                 xor ebx, ebx
0x100118d0  8b4d1c               mov ecx, dword ptr [ebp + 0x1c]
0x100118d3  8b7520               mov esi, dword ptr [ebp + 0x20]
0x100118d6  898560ffffff         mov dword ptr [ebp - 0xa0], eax
0x100118dc  33c0                 xor eax, eax
0x100118de  899d54ffffff         mov dword ptr [ebp - 0xac], ebx
0x100118e4  ab                   stosd dword ptr es:[edi], eax
0x100118e5  89955cffffff         mov dword ptr [ebp - 0xa4], edx
0x100118eb  898d58ffffff         mov dword ptr [ebp - 0xa8], ecx
0x100118f1  898d40ffffff         mov dword ptr [ebp - 0xc0], ecx
0x100118f7  ab                   stosd dword ptr es:[edi], eax
0x100118f8  89b550ffffff         mov dword ptr [ebp - 0xb0], esi
0x100118fe  89b53cffffff         mov dword ptr [ebp - 0xc4], esi
0x10011904  ab                   stosd dword ptr es:[edi], eax
0x10011905  8b4510               mov eax, dword ptr [ebp + 0x10]
0x10011908  8b7d14               mov edi, dword ptr [ebp + 0x14]
0x1001190b  898544ffffff         mov dword ptr [ebp - 0xbc], eax
0x10011911  89bd48ffffff         mov dword ptr [ebp - 0xb8], edi
0x10011917  89954cffffff         mov dword ptr [ebp - 0xb4], edx
0x1001191d  895dfc               mov dword ptr [ebp - 4], ebx
0x10011920  8919                 mov dword ptr [ecx], ebx
0x10011922  c645fc01             mov byte ptr [ebp - 4], 1
0x10011926  e80fdfffff           call 0x1000f83a   ; UTF16 0x1000f83a='ꅤ,'
0x1001192b  898554ffffff         mov dword ptr [ebp - 0xac], eax
0x10011931  83ff02               cmp edi, 2
0x10011934  7409                 je 0x1001193f   ; UTF16 0x1001193f='薋｜\uffff\x8bｐ㑐삅萏ѧ'
0x10011936  83ff03               cmp edi, 3
0x10011939  0f857b040000         jne 0x10011dba   ; UTF16 0x10011dba='\ud8baӐ謐\ue8ce長'
0x1001193f  8b855cffffff         mov eax, dword ptr [ebp - 0xa4]
0x10011945  8b00                 mov eax, dword ptr [eax]
0x10011947  50                   push eax
0x10011948  ff5034               call dword ptr [eax + 0x34]
0x1001194b  85c0                 test eax, eax
0x1001194d  0f8467040000         je 0x10011dba   ; UTF16 0x10011dba='\ud8baӐ謐\ue8ce長'
0x10011953  8b855cffffff         mov eax, dword ptr [ebp - 0xa4]
0x10011959  8b4004               mov eax, dword ptr [eax + 4]
0x1001195c  50                   push eax
0x1001195d  ff5034               call dword ptr [eax + 0x34]
0x10011960  85c0                 test eax, eax
0x10011962  0f8452040000         je 0x10011dba   ; UTF16 0x10011dba='\ud8baӐ謐\ue8ce長'
0x10011968  83ff03               cmp edi, 3
0x1001196b  7515                 jne 0x10011982
0x1001196d  8b855cffffff         mov eax, dword ptr [ebp - 0xa4]
0x10011973  8b4008               mov eax, dword ptr [eax + 8]
0x10011976  50                   push eax
0x10011977  ff5034               call dword ptr [eax + 0x34]
0x1001197a  85c0                 test eax, eax
0x1001197c  0f8438040000         je 0x10011dba   ; UTF16 0x10011dba='\ud8baӐ謐\ue8ce長'
0x10011982  8b8560ffffff         mov eax, dword ptr [ebp - 0xa0]
0x10011988  8d8d64ffffff         lea ecx, [ebp - 0x9c]
0x1001198e  898564ffffff         mov dword ptr [ebp - 0x9c], eax
0x10011994  8b855cffffff         mov eax, dword ptr [ebp - 0xa4]
0x1001199a  ff30                 push dword ptr [eax]
0x1001199c  8d4580               lea eax, [ebp - 0x80]
0x1001199f  50                   push eax
0x100119a0  e84d040000           call 0x10011df2
0x100119a5  8b855cffffff         mov eax, dword ptr [ebp - 0xa4]
0x100119ab  8d8d64ffffff         lea ecx, [ebp - 0x9c]
0x100119b1  c645fc02             mov byte ptr [ebp - 4], 2
0x100119b5  ff7004               push dword ptr [eax + 4]
0x100119b8  8d4598               lea eax, [ebp - 0x68]
0x100119bb  50                   push eax
0x100119bc  e831040000           call 0x10011df2
0x100119c1  ba3cd10410           mov edx, 0x1004d13c   ; UTF16 0x1004d13c='runexe'
0x100119c6  c645fc03             mov byte ptr [ebp - 4], 3
0x100119ca  8d4d80               lea ecx, [ebp - 0x80]
0x100119cd  e8039affff           call 0x1000b3d5   ; UTF16 0x1000b3d5='譓囚\uf38b譗㏹跉ɖ警茆ˆ㭦痁⯵诲퇗菾ᑿ瘇謂謗၇옻᩵삅ѵƱያ卐\ue852ﶋ\uffff쒃\uf70c\u1ad8跀ň幟솊썛譕菬㣬䂡Ր㌐觅ﱅ譖跱祉疉觌챵튅ቹ\udaf7ꓨ'
0x100119d2  84c0                 test al, al
0x100119d4  0f8442010000         je 0x10011b1c   ; UTF16 0x10011b1c='鲺ӑ贐聍골ﾘ蓿瓀茽˿㡵綃ެ䖍\u0f98䕇傘ᗿ\uf098ဃ桐톸ငǨ¦謀悅\uffff櫿！᱐붋ｘ\uffff쒃褐\ue907Ȫ'
0x100119da  83ff02               cmp edi, 2
0x100119dd  7409                 je 0x100119e8   ; UTF16 0x100119e8='薋｠\uffff圏櫀昁ጏ쁅僿謜觰쑝襙쁵薋｠\uffff圏움ﱅ匄ས䔓ￌ᱐襙咅\uffff觿책嶉원ﱅ蔅\u0ff6힄'
0x100119df  83ff03               cmp edi, 3
0x100119e2  0f8534010000         jne 0x10011b1c   ; UTF16 0x10011b1c='鲺ӑ贐聍골ﾘ蓿瓀茽˿㡵綃ެ䖍\u0f98䕇傘ᗿ\uf098ဃ桐톸ငǨ¦謀悅\uffff櫿！᱐붋ｘ\uffff쒃褐\ue907Ȫ'
0x100119e8  8b8560ffffff         mov eax, dword ptr [ebp - 0xa0]
0x100119ee  0f57c0               xorps xmm0, xmm0
0x100119f1  6a01                 push 1
0x100119f3  660f1345c0           movlpd qword ptr [ebp - 0x40], xmm0
0x100119f8  ff501c               call dword ptr [eax + 0x1c]
0x100119fb  8bf0                 mov esi, eax
0x100119fd  895dc4               mov dword ptr [ebp - 0x3c], ebx
0x10011a00  59                   pop ecx
0x10011a01  8975c0               mov dword ptr [ebp - 0x40], esi
0x10011a04  8b8560ffffff         mov eax, dword ptr [ebp - 0xa0]
0x10011a0a  0f57c0               xorps xmm0, xmm0
0x10011a0d  c645fc04             mov byte ptr [ebp - 4], 4
0x10011a11  53                   push ebx
0x10011a12  660f1345cc           movlpd qword ptr [ebp - 0x34], xmm0
0x10011a17  ff501c               call dword ptr [eax + 0x1c]
0x10011a1a  59                   pop ecx
0x10011a1b  898554ffffff         mov dword ptr [ebp - 0xac], eax
0x10011a21  8945cc               mov dword ptr [ebp - 0x34], eax
0x10011a24  895dd0               mov dword ptr [ebp - 0x30], ebx
0x10011a27  c645fc05             mov byte ptr [ebp - 4], 5
0x10011a2b  85f6                 test esi, esi
0x10011a2d  0f84d7000000         je 0x10011b0a   ; UTF16 0x10011b0a='趋ｐ\uffff傺ӑ\ue810頣'
0x10011a33  85c0                 test eax, eax
0x10011a35  0f84cf000000         je 0x10011b0a   ; UTF16 0x10011b0a='趋ｐ\uffff傺ӑ\ue810頣'
0x10011a3b  83ff03               cmp edi, 3
0x10011a3e  7520                 jne 0x10011a60
0x10011a40  8b855cffffff         mov eax, dword ptr [ebp - 0xa4]
0x10011a46  8d8d64ffffff         lea ecx, [ebp - 0x9c]
0x10011a4c  ff7008               push dword ptr [eax + 8]
0x10011a4f  8d8524ffffff         lea eax, [ebp - 0xdc]
0x10011a55  50                   push eax
0x10011a56  e897030000           call 0x10011df2
0x10011a5b  33db                 xor ebx, ebx
0x10011a5d  43                   inc ebx
0x10011a5e  eb1f                 jmp 0x10011a7f
0x10011a60  33c0                 xor eax, eax
0x10011a62  8d7dd4               lea edi, [ebp - 0x2c]
0x10011a65  ab                   stosd dword ptr es:[edi], eax
0x10011a66  6a02                 push 2
0x10011a68  ab                   stosd dword ptr es:[edi], eax
0x10011a69  ab                   stosd dword ptr es:[edi], eax
0x10011a6a  ab                   stosd dword ptr es:[edi], eax
0x10011a6b  33c0                 xor eax, eax
0x10011a6d  895de4               mov dword ptr [ebp - 0x1c], ebx
0x10011a70  668945d4             mov word ptr [ebp - 0x2c], ax
0x10011a74  8d45d4               lea eax, [ebp - 0x2c]
0x10011a77  c745e807000000       mov dword ptr [ebp - 0x18], 7
0x10011a7e  5b                   pop ebx
0x10011a7f  50                   push eax
0x10011a80  8d8d68ffffff         lea ecx, [ebp - 0x98]
0x10011a86  e8ea01ffff           call 0x10001c75   ; UTF16 0x10001c75='譕囬譗㏑诀櫺夆ꮫꮫ䖋謈쟺၂'
0x10011a8b  c645fc06             mov byte ptr [ebp - 4], 6
0x10011a8f  f6c302               test bl, 2
0x10011a92  740b                 je 0x10011a9f
0x10011a94  8d4dd4               lea ecx, [ebp - 0x2c]
0x10011a97  83e3fd               and ebx, 0xfffffffd
0x10011a9a  e88703ffff           call 0x10001e26
0x10011a9f  f6c301               test bl, 1
0x10011aa2  740b                 je 0x10011aaf
0x10011aa4  8d8d24ffffff         lea ecx, [ebp - 0xdc]
0x10011aaa  e87703ffff           call 0x10001e26
0x10011aaf  8b8d60ffffff         mov ecx, dword ptr [ebp - 0xa0]
0x10011ab5  e8a5fbffff           call 0x1001165f
0x10011aba  84c0                 test al, al
0x10011abc  7410                 je 0x10011ace   ; UTF16 0x10011ace='ժ蕘࿀땅ｔ\uffff\uf685Ѵｖі붋ｘ\uffff趍ｨ\uffff㞉\u31e8＃跿챍ᛨ\ufffa跿쁍\u0ee8\ufffa\ue9ffʊ'
0x10011abe  8d9568ffffff         lea edx, [ebp - 0x98]
0x10011ac4  8d4d98               lea ecx, [ebp - 0x68]
0x10011ac7  e8a04c0000           call 0x1001676c
0x10011acc  eb03                 jmp 0x10011ad1
0x10011ace  6a05                 push 5
0x10011ad0  58                   pop eax
0x10011ad1  85c0                 test eax, eax
0x10011ad3  0f45b554ffffff       cmovne esi, dword ptr [ebp - 0xac]
0x10011ada  85f6                 test esi, esi
0x10011adc  7404                 je 0x10011ae2   ; UTF16 0x10011ae2='붋ｘ\uffff趍ｨ\uffff㞉\u31e8＃跿챍ᛨ\ufffa跿쁍\u0ee8\ufffa\ue9ffʊ'
0x10011ade  56                   push esi
0x10011adf  ff5604               call dword ptr [esi + 4]
0x10011ae2  8bbd58ffffff         mov edi, dword ptr [ebp - 0xa8]
0x10011ae8  8d8d68ffffff         lea ecx, [ebp - 0x98]
0x10011aee  8937                 mov dword ptr [edi], esi
0x10011af0  e83103ffff           call 0x10001e26
0x10011af5  8d4dcc               lea ecx, [ebp - 0x34]
0x10011af8  e816faffff           call 0x10011513   ; UTF16 0x10011513='譕櫬棿슗ဃꅤ'
0x10011afd  8d4dc0               lea ecx, [ebp - 0x40]
0x10011b00  e80efaffff           call 0x10011513   ; UTF16 0x10011513='譕櫬棿슗ဃꅤ'
0x10011b05  e98a020000           jmp 0x10011d94
0x10011b0a  8b8d50ffffff         mov ecx, dword ptr [ebp - 0xb0]
0x10011b10  ba50d10410           mov edx, 0x1004d150   ; UTF16 0x1004d150='could not allocate the native result'
0x10011b15  e823980000           call 0x1001b33d   ; UTF16 0x1001b33d='譕凬噓슋譗觰ﱅɪ曆赚Ɏ警̆曲삅\uf675\uf12bﻑｪ赙ņ\ue2f7䈏僁껨Ķ謀姘\udb85⁴\u0c8dɵ'
0x10011b1a  ebd9                 jmp 0x10011af5
0x10011b1c  ba9cd10410           mov edx, 0x1004d19c   ; UTF16 0x1004d19c='script-status'
0x10011b21  8d4d80               lea ecx, [ebp - 0x80]
0x10011b24  e8ac98ffff           call 0x1000b3d5   ; UTF16 0x1000b3d5='譓囚\uf38b譗㏹跉ɖ警茆ˆ㭦痁⯵诲퇗菾ᑿ瘇謂謗၇옻᩵삅ѵƱያ卐\ue852ﶋ\uffff쒃\uf70c\u1ad8跀ň幟솊썛譕菬㣬䂡Ր㌐觅ﱅ譖跱祉疉觌챵튅ቹ\udaf7ꓨ'
0x10011b29  84c0                 test al, al
0x10011b2b  743d                 je 0x10011b6a   ; UTF16 0x10011b6a='ºӒ贐聍廨ﾘ蓿࿀햄'
0x10011b2d  83ff02               cmp edi, 2
0x10011b30  7538                 jne 0x10011b6a   ; UTF16 0x10011b6a='ºӒ贐聍廨ﾘ蓿࿀햄'
0x10011b32  837dac07             cmp dword ptr [ebp - 0x54], 7
0x10011b36  8d4598               lea eax, [ebp - 0x68]
0x10011b39  0f474598             cmova eax, dword ptr [ebp - 0x68]
0x10011b3d  50                   push eax
0x10011b3e  ff1598f00310         call dword ptr [0x1003f098]   ; KERNEL32.dll!GetCurrentProcessId
0x10011b44  50                   push eax
0x10011b45  68b8d10410           push 0x1004d1b8   ; UTF16 0x1004d1b8='[SIO] PID=%lu battle.dat status=%s'
0x10011b4a  e801a60000           call 0x1001c150   ; UTF16 0x1001c150='Â唀\uec8b\uec83ꄤ偀စ씳䖉囼\uf28b譗㏹觉\ue07d綉㧠၎\u0e75汨ҟ謐\ue8cf杞\ufffe瓫纃༔욋ɶڋ兑ｪ児ｑ㐕ϰ樐倀䶍觤\ue045巨ﹹ菿\uf87d贇\ue44d䜏\ue44d纃༔ɶ㚋痿几ｪ橖樀\uff00㐕ϰ謐\uf44d䖍䧤綃߸䶉\u0ff4䕇㏤曒ᒉ赈\ue445譐\ue8cf媅\ufffe䶍\ue8e4尮\ufffe䶋诼忇촳\ue85eܾ'
0x10011b4f  8b8560ffffff         mov eax, dword ptr [ebp - 0xa0]
0x10011b55  6a01                 push 1
0x10011b57  ff501c               call dword ptr [eax + 0x1c]
0x10011b5a  8bbd58ffffff         mov edi, dword ptr [ebp - 0xa8]
0x10011b60  83c410               add esp, 0x10
0x10011b63  8907                 mov dword ptr [edi], eax
0x10011b65  e92a020000           jmp 0x10011d94
0x10011b6a  ba00d20410           mov edx, 0x1004d200   ; UTF16 0x1004d200='get'
0x10011b6f  8d4d80               lea ecx, [ebp - 0x80]
0x10011b72  e85e98ffff           call 0x1000b3d5   ; UTF16 0x1000b3d5='譓囚\uf38b譗㏹跉ɖ警茆ˆ㭦痁⯵诲퇗菾ᑿ瘇謂謗၇옻᩵삅ѵƱያ卐\ue852ﶋ\uffff쒃\uf70c\u1ad8跀ň幟솊썛譕菬㣬䂡Ր㌐觅ﱅ譖跱祉疉觌챵튅ቹ\udaf7ꓨ'
0x10011b77  84c0                 test al, al
0x10011b79  0f84d5000000         je 0x10011c54
0x10011b7f  83ff02               cmp edi, 2
0x10011b82  0f85cc000000         jne 0x10011c54
0x10011b88  33c0                 xor eax, eax
0x10011b8a  8d7dd4               lea edi, [ebp - 0x2c]
0x10011b8d  ab                   stosd dword ptr es:[edi], eax
0x10011b8e  ab                   stosd dword ptr es:[edi], eax
0x10011b8f  ab                   stosd dword ptr es:[edi], eax
0x10011b90  ab                   stosd dword ptr es:[edi], eax
0x10011b91  33c0                 xor eax, eax
0x10011b93  895de4               mov dword ptr [ebp - 0x1c], ebx
0x10011b96  c745e807000000       mov dword ptr [ebp - 0x18], 7
0x10011b9d  668945d4             mov word ptr [ebp - 0x2c], ax
0x10011ba1  c645fc07             mov byte ptr [ebp - 4], 7
0x10011ba5  8b8d54ffffff         mov ecx, dword ptr [ebp - 0xac]
0x10011bab  8b494c               mov ecx, dword ptr [ecx + 0x4c]
0x10011bae  85c9                 test ecx, ecx
0x10011bb0  750a                 jne 0x10011bbc
0x10011bb2  6a06                 push 6
0x10011bb4  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x10011bba  eb11                 jmp 0x10011bcd
0x10011bbc  8d45d4               lea eax, [ebp - 0x2c]
0x10011bbf  50                   push eax
0x10011bc0  8d4598               lea eax, [ebp - 0x68]
0x10011bc3  50                   push eax
0x10011bc4  e8e2110000           call 0x10012dab
0x10011bc9  84c0                 test al, al
0x10011bcb  752e                 jne 0x10011bfb
0x10011bcd  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10011bd3  3d90040000           cmp eax, 0x490
0x10011bd8  750b                 jne 0x10011be5   ; UTF16 0x10011be5='ࢺӒ謐\ue8ce靌'
0x10011bda  8b8560ffffff         mov eax, dword ptr [ebp - 0xa0]
0x10011be0  ff5024               call dword ptr [eax + 0x24]
0x10011be3  eb4a                 jmp 0x10011c2f
0x10011be5  ba08d20410           mov edx, 0x1004d208   ; UTF16 0x1004d208='failed to read the native value'
0x10011bea  8bce                 mov ecx, esi
0x10011bec  e84c970000           call 0x1001b33d   ; UTF16 0x1001b33d='譕凬噓슋譗觰ﱅɪ曆赚Ɏ警̆曲삅\uf675\uf12bﻑｪ赙ņ\ue2f7䈏僁껨Ķ謀姘\udb85⁴\u0c8dɵ'
0x10011bf1  8bbd58ffffff         mov edi, dword ptr [ebp - 0xa8]
0x10011bf7  8b07                 mov eax, dword ptr [edi]
0x10011bf9  eb3c                 jmp 0x10011c37
0x10011bfb  837de807             cmp dword ptr [ebp - 0x18], 7
0x10011bff  8d45d4               lea eax, [ebp - 0x2c]
0x10011c02  895dc4               mov dword ptr [ebp - 0x3c], ebx
0x10011c05  8d75bc               lea esi, [ebp - 0x44]
0x10011c08  0f4745d4             cmova eax, dword ptr [ebp - 0x2c]
0x10011c0c  8d7dc8               lea edi, [ebp - 0x38]
0x10011c0f  8945bc               mov dword ptr [ebp - 0x44], eax
0x10011c12  8b45e4               mov eax, dword ptr [ebp - 0x1c]
0x10011c15  8945c0               mov dword ptr [ebp - 0x40], eax
0x10011c18  8d45c8               lea eax, [ebp - 0x38]
0x10011c1b  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10011c1c  50                   push eax
0x10011c1d  8b8560ffffff         mov eax, dword ptr [ebp - 0xa0]
0x10011c23  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10011c24  a5                   movsd dword ptr es:[edi], dword ptr [esi]
0x10011c25  ff5020               call dword ptr [eax + 0x20]
0x10011c28  8bb550ffffff         mov esi, dword ptr [ebp - 0xb0]
0x10011c2e  59                   pop ecx
0x10011c2f  8bbd58ffffff         mov edi, dword ptr [ebp - 0xa8]
0x10011c35  8907                 mov dword ptr [edi], eax
0x10011c37  85c0                 test eax, eax
0x10011c39  7511                 jne 0x10011c4c   ; UTF16 0x10011c4c='䶍\ue9d4ĭ'
0x10011c3b  395e04               cmp dword ptr [esi + 4], ebx
0x10011c3e  750c                 jne 0x10011c4c   ; UTF16 0x10011c4c='䶍\ue9d4ĭ'
0x10011c40  ba50d10410           mov edx, 0x1004d150   ; UTF16 0x1004d150='could not allocate the native result'
0x10011c45  8bce                 mov ecx, esi
0x10011c47  e8f1960000           call 0x1001b33d   ; UTF16 0x1001b33d='譕凬噓슋譗觰ﱅɪ曆赚Ɏ警̆曲삅\uf675\uf12bﻑｪ赙ņ\ue2f7䈏僁껨Ķ謀姘\udb85⁴\u0c8dɵ'
0x10011c4c  8d4dd4               lea ecx, [ebp - 0x2c]
0x10011c4f  e92d010000           jmp 0x10011d81
0x10011c54  ba48d20410           mov edx, 0x1004d248   ; UTF16 0x1004d248='set'
0x10011c59  8d4d80               lea ecx, [ebp - 0x80]
0x10011c5c  e87497ffff           call 0x1000b3d5   ; UTF16 0x1000b3d5='譓囚\uf38b譗㏹跉ɖ警茆ˆ㭦痁⯵诲퇗菾ᑿ瘇謂謗၇옻᩵삅ѵƱያ卐\ue852ﶋ\uffff쒃\uf70c\u1ad8跀ň幟솊썛譕菬㣬䂡Ր㌐觅ﱅ譖跱祉疉觌챵튅ቹ\udaf7ꓨ'
0x10011c61  84c0                 test al, al
0x10011c63  7424                 je 0x10011c89   ; UTF16 0x10011c89='傺Ӓ贐聍㿨ﾗ蓿࿀\uea84'
0x10011c65  83ff03               cmp edi, 3
0x10011c68  751f                 jne 0x10011c89   ; UTF16 0x10011c89='傺Ӓ贐聍㿨ﾗ蓿࿀\uea84'
0x10011c6a  8b855cffffff         mov eax, dword ptr [ebp - 0xa4]
0x10011c70  8d8d64ffffff         lea ecx, [ebp - 0x9c]
0x10011c76  ff7008               push dword ptr [eax + 8]
0x10011c79  8d8524ffffff         lea eax, [ebp - 0xdc]
0x10011c7f  50                   push eax
0x10011c80  e86d010000           call 0x10011df2
0x10011c85  6a04                 push 4
0x10011c87  eb3c                 jmp 0x10011cc5
0x10011c89  ba50d20410           mov edx, 0x1004d250   ; UTF16 0x1004d250='clear'
0x10011c8e  8d4d80               lea ecx, [ebp - 0x80]
0x10011c91  e83f97ffff           call 0x1000b3d5   ; UTF16 0x1000b3d5='譓囚\uf38b譗㏹跉ɖ警茆ˆ㭦痁⯵诲퇗菾ᑿ瘇謂謗၇옻᩵삅ѵƱያ卐\ue852ﶋ\uffff쒃\uf70c\u1ad8跀ň幟솊썛譕菬㣬䂡Ր㌐觅ﱅ譖跱祉疉觌챵튅ቹ\udaf7ꓨ'
0x10011c96  84c0                 test al, al
0x10011c98  0f84ea000000         je 0x10011d88   ; UTF16 0x10011d88='낺Ӓ謐\ue8ce閩'
0x10011c9e  83ff02               cmp edi, 2
0x10011ca1  0f85e1000000         jne 0x10011d88   ; UTF16 0x10011d88='낺Ӓ謐\ue8ce閩'
0x10011ca7  33c0                 xor eax, eax
0x10011ca9  8d7dd4               lea edi, [ebp - 0x2c]
0x10011cac  ab                   stosd dword ptr es:[edi], eax
0x10011cad  6a08                 push 8
0x10011caf  ab                   stosd dword ptr es:[edi], eax
0x10011cb0  ab                   stosd dword ptr es:[edi], eax
0x10011cb1  ab                   stosd dword ptr es:[edi], eax
0x10011cb2  33c0                 xor eax, eax
0x10011cb4  668945d4             mov word ptr [ebp - 0x2c], ax
0x10011cb8  8d45d4               lea eax, [ebp - 0x2c]
0x10011cbb  895de4               mov dword ptr [ebp - 0x1c], ebx
0x10011cbe  c745e807000000       mov dword ptr [ebp - 0x18], 7
0x10011cc5  59                   pop ecx
0x10011cc6  898d64ffffff         mov dword ptr [ebp - 0x9c], ecx
0x10011ccc  8d4db0               lea ecx, [ebp - 0x50]
0x10011ccf  50                   push eax
0x10011cd0  e8a0fffeff           call 0x10001c75   ; UTF16 0x10001c75='譕囬譗㏑诀櫺夆ꮫꮫ䖋謈쟺၂'
0x10011cd5  c645fc08             mov byte ptr [ebp - 4], 8
0x10011cd9  8b8564ffffff         mov eax, dword ptr [ebp - 0x9c]
0x10011cdf  a808                 test al, 8
0x10011ce1  7417                 je 0x10011cfa   ; UTF16 0x10011cfa='Ҩ୴趍Ｄ\uffffᷨ！诿悅\uffff櫿！᱐붋ｘ\uffff襙蔇痀먇텐င俫䢺Ӓ贐聍ꃨﾖ诿咍\uffff诿䱉삄ᙴ즅\u0c75٪ᗿ\uf1c8ဃ쎊ᓫ䖍傰\u05eb즅\uea74赓顅\ue850ຼ'
0x10011ce3  83e0f7               and eax, 0xfffffff7
0x10011ce6  8d4dd4               lea ecx, [ebp - 0x2c]
0x10011ce9  898564ffffff         mov dword ptr [ebp - 0x9c], eax
0x10011cef  e83201ffff           call 0x10001e26
0x10011cf4  8b8564ffffff         mov eax, dword ptr [ebp - 0x9c]
0x10011cfa  a804                 test al, 4
0x10011cfc  740b                 je 0x10011d09
0x10011cfe  8d8d24ffffff         lea ecx, [ebp - 0xdc]
0x10011d04  e81d01ffff           call 0x10001e26
0x10011d09  8b8560ffffff         mov eax, dword ptr [ebp - 0xa0]
0x10011d0f  6a01                 push 1
0x10011d11  ff501c               call dword ptr [eax + 0x1c]
0x10011d14  8bbd58ffffff         mov edi, dword ptr [ebp - 0xa8]
0x10011d1a  59                   pop ecx
0x10011d1b  8907                 mov dword ptr [edi], eax
0x10011d1d  85c0                 test eax, eax
0x10011d1f  7507                 jne 0x10011d28   ; UTF16 0x10011d28='䢺Ӓ贐聍ꃨﾖ诿咍\uffff诿䱉삄ᙴ즅\u0c75٪ᗿ\uf1c8ဃ쎊ᓫ䖍傰\u05eb즅\uea74赓顅\ue850ຼ'
0x10011d21  ba50d10410           mov edx, 0x1004d150   ; UTF16 0x1004d150='could not allocate the native result'
0x10011d26  eb4f                 jmp 0x10011d77
0x10011d28  ba48d20410           mov edx, 0x1004d248   ; UTF16 0x1004d248='set'
0x10011d2d  8d4d80               lea ecx, [ebp - 0x80]
0x10011d30  e8a096ffff           call 0x1000b3d5   ; UTF16 0x1000b3d5='譓囚\uf38b譗㏹跉ɖ警茆ˆ㭦痁⯵诲퇗菾ᑿ瘇謂謗၇옻᩵삅ѵƱያ卐\ue852ﶋ\uffff쒃\uf70c\u1ad8跀ň幟솊썛譕菬㣬䂡Ր㌐觅ﱅ譖跱祉疉觌챵튅ቹ\udaf7ꓨ'
0x10011d35  8b8d54ffffff         mov ecx, dword ptr [ebp - 0xac]
0x10011d3b  8b494c               mov ecx, dword ptr [ecx + 0x4c]
0x10011d3e  84c0                 test al, al
0x10011d40  7416                 je 0x10011d58   ; UTF16 0x10011d58='즅\uea74赓顅\ue850ຼ'
0x10011d42  85c9                 test ecx, ecx
0x10011d44  750c                 jne 0x10011d52   ; UTF16 0x10011d52='䖍傰\u05eb즅\uea74赓顅\ue850ຼ'
0x10011d46  6a06                 push 6
0x10011d48  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x10011d4e  8ac3                 mov al, bl
0x10011d50  eb14                 jmp 0x10011d66   ; UTF16 0x10011d66='삄ᑵދｐࡐᾉ悺Ӓ謐\ue8ce閿'
0x10011d52  8d45b0               lea eax, [ebp - 0x50]
0x10011d55  50                   push eax
0x10011d56  eb05                 jmp 0x10011d5d
0x10011d58  85c9                 test ecx, ecx
0x10011d5a  74ea                 je 0x10011d46   ; UTF16 0x10011d46='٪ᗿ\uf1c8ဃ쎊ᓫ䖍傰\u05eb즅\uea74赓顅\ue850ຼ'
0x10011d5c  53                   push ebx
0x10011d5d  8d4598               lea eax, [ebp - 0x68]
0x10011d60  50                   push eax
0x10011d61  e8bc0e0000           call 0x10012c22
0x10011d66  84c0                 test al, al
0x10011d68  7514                 jne 0x10011d7e   ; UTF16 0x10011d7e='䶍\ue8b0\xa0\uffff೫낺Ӓ謐\ue8ce閩'
0x10011d6a  8b07                 mov eax, dword ptr [edi]
0x10011d6c  50                   push eax
0x10011d6d  ff5008               call dword ptr [eax + 8]
0x10011d70  891f                 mov dword ptr [edi], ebx
0x10011d72  ba60d20410           mov edx, 0x1004d260   ; UTF16 0x1004d260='native value update was not committed'
0x10011d77  8bce                 mov ecx, esi
0x10011d79  e8bf950000           call 0x1001b33d   ; UTF16 0x1001b33d='譕凬噓슋譗觰ﱅɪ曆赚Ɏ警̆曲삅\uf675\uf12bﻑｪ赙ņ\ue2f7䈏僁껨Ķ謀姘\udb85⁴\u0c8dɵ'
0x10011d7e  8d4db0               lea ecx, [ebp - 0x50]
0x10011d81  e8a000ffff           call 0x10001e26
0x10011d86  eb0c                 jmp 0x10011d94
0x10011d88  bab0d20410           mov edx, 0x1004d2b0   ; UTF16 0x1004d2b0='invalid native value operation or argument count'
0x10011d8d  8bce                 mov ecx, esi
0x10011d8f  e8a9950000           call 0x1001b33d   ; UTF16 0x1001b33d='譕凬噓슋譗觰ﱅɪ曆赚Ɏ警̆曲삅\uf675\uf12bﻑｪ赙ņ\ue2f7䈏僁껨Ķ謀姘\udb85⁴\u0c8dɵ'
0x10011d94  8d4d98               lea ecx, [ebp - 0x68]
0x10011d97  e88a00ffff           call 0x10001e26
0x10011d9c  8d4d80               lea ecx, [ebp - 0x80]
0x10011d9f  e88200ffff           call 0x10001e26
0x10011da4  8d8d44ffffff         lea ecx, [ebp - 0xbc]
0x10011daa  e8ec06ffff           call 0x1000249b   ; UTF16 0x1000249b='譕櫬棿똢ဃꅤ'
0x10011daf  33c0                 xor eax, eax
0x10011db1  40                   inc eax
0x10011db2  e88d8d0200           call 0x1003ab44   ; UTF16 0x1003ab44='䶋㏬\ue8cd᷶\ufffe컩\uffff僿､5'
0x10011db7  c21c00               ret 0x1c
0x10011dba  bad8d00410           mov edx, 0x1004d0d8   ; UTF16 0x1004d0d8='expected operation, key and optional string value'
0x10011dbf  8bce                 mov ecx, esi
0x10011dc1  e877950000           call 0x1001b33d   ; UTF16 0x1001b33d='譕凬噓슋譗觰ﱅɪ曆赚Ɏ警̆曲삅\uf675\uf12bﻑｪ赙ņ\ue2f7䈏僁껨Ķ謀姘\udb85⁴\u0c8dɵ'
0x10011dc6  ebdc                 jmp 0x10011da4
0x10011dc8  8bb540ffffff         mov esi, dword ptr [ebp - 0xc0]
0x10011dce  33db                 xor ebx, ebx
0x10011dd0  391e                 cmp dword ptr [esi], ebx
0x10011dd2  7408                 je 0x10011ddc   ; UTF16 0x10011ddc='趋＼\uffffᒺӓ\ue810镑'
0x10011dd4  8b06                 mov eax, dword ptr [esi]
0x10011dd6  50                   push eax
0x10011dd7  ff5008               call dword ptr [eax + 8]
0x10011dda  891e                 mov dword ptr [esi], ebx
0x10011ddc  8b8d3cffffff         mov ecx, dword ptr [ebp - 0xc4]
0x10011de2  ba14d30410           mov edx, 0x1004d314   ; UTF16 0x1004d314='native value operation failed'
0x10011de7  e851950000           call 0x1001b33d   ; UTF16 0x1001b33d='譕凬噓슋譗觰ﱅɪ曆赚Ɏ警̆曲삅\uf675\uf12bﻑｪ赙ņ\ue2f7䈏僁껨Ķ謀姘\udb85⁴\u0c8dɵ'
0x10011dec  b8a41d0110           mov eax, 0x10011da4
0x10011df1  c3                   ret
```

## runexe_body @ `0x1001676c`

```asm
0x1001676c  681c010000           push 0x11c
0x10016771  b81ddc0310           mov eax, 0x1003dc1d   ; UTF16 0x1003dc1d='邐咋ࠤ䊍謌풊\ufffe㏿\ue8c8\ued11�䪋㏸\ue8c8\ued07�ꂸԧ\ue910乇\ufffe䶍\ue9e0\ud850￼쳌쳌郌讐\u2454贈ూ䪋㏘\ue8c8\uecdd�䪋㏸\ue8c8\uecd3�㲸Ԩ\ue910专\ufffe䶍\ue9b8㾳￼䶍\ue9d4㾫￼䶍\ue9c4퇣￼䶍\ue99c㾛￼䶍\ue99c㾓￼쳌쳌郌讐\u2454贈ూ䪋㎀\ue8c8\uec89�䪋㏸\ue8c8\uec7f�ꂸԨ\ue910䶿\ufffe趍＼\uffff죩ﱤ쳿쳌쳌邐咋ࠤ䊍謌ಊ\uffff㏿\ue8c8\uec4f�䪋㏼\ue8c8\uec45�Ⲹԩ\ue910䶅\ufffe䶍\ue998㼥￼䶍\ue9c8㼝￼趍ﴼ\uffffứﶘ跿\ue04d䫩ﳑ跿끍˩ﰿ跿₍�\ue9ff㻷￼쳌쳌郌讐\u2454贈ూ誋ﴜ\uffff젳\ueae8\ufdeb诿\uf84a젳\ue0e8\ufdeb룿⥘စ⃩﹍跿챍쏩ﳓ쳿쳌쳌邐咋ࠤ䊍謌'
0x10016776  e877440200           call 0x1003abf2   ; UTF16 0x1003abf2='摐㗿'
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
0x100167bd  7417                 je 0x100167d6   ; UTF16 0x100167d6='赖푍嶉\ue8fc쏡\ufffe䗆Ǽ䖍菔\ue87d贇푍疋诔\ue455䜏࿆칇ҍ譐\ue855젻獴屪藇４\uffff '
0x100167bf  b8fb7f0000           mov eax, 0x7ffb
0x100167c4  3bc8                 cmp ecx, eax
0x100167c6  7707                 ja 0x100167cf
0x100167c8  2bc1                 sub eax, ecx
0x100167ca  394610               cmp dword ptr [esi + 0x10], eax
0x100167cd  7607                 jbe 0x100167d6   ; UTF16 0x100167d6='赖푍嶉\ue8fc쏡\ufffe䗆Ǽ䖍菔\ue87d贇푍疋诔\ue455䜏࿆칇ҍ譐\ue855젻獴屪藇４\uffff '
0x100167cf  6a18                 push 0x18
0x100167d1  e942060000           jmp 0x10016e18
0x100167d6  56                   push esi
0x100167d7  8d4dd4               lea ecx, [ebp - 0x2c]
0x100167da  895dfc               mov dword ptr [ebp - 4], ebx
0x100167dd  e8e1c3feff           call 0x10002bc3
0x100167e2  c645fc01             mov byte ptr [ebp - 4], 1
0x100167e6  8d45d4               lea eax, [ebp - 0x2c]
0x100167e9  837de807             cmp dword ptr [ebp - 0x18], 7
0x100167ed  8d4dd4               lea ecx, [ebp - 0x2c]
0x100167f0  8b75d4               mov esi, dword ptr [ebp - 0x2c]
0x100167f3  8b55e4               mov edx, dword ptr [ebp - 0x1c]
0x100167f6  0f47c6               cmova eax, esi
0x100167f9  0f47ce               cmova ecx, esi
0x100167fc  8d0450               lea eax, [eax + edx*2]
0x100167ff  8b55e8               mov edx, dword ptr [ebp - 0x18]
0x10016802  3bc8                 cmp ecx, eax
0x10016804  7473                 je 0x10016879   ; UTF16 0x10016879='卓卓痿菤ߺ䖍࿔왇桐\x80'
0x10016806  6a5c                 push 0x5c
0x10016808  c78514ffffff20000000 mov dword ptr [ebp - 0xec], 0x20
0x10016812  8bd0                 mov edx, eax
0x10016814  5e                   pop esi
0x10016815  0fb701               movzx eax, word ptr [ecx]
0x10016818  663b8514ffffff       cmp ax, word ptr [ebp - 0xec]
0x1001681f  0f82dc030000         jb 0x10016c01   ; UTF16 0x10016c01='筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016825  83f87f               cmp eax, 0x7f
0x10016828  0f84d3030000         je 0x10016c01   ; UTF16 0x10016c01='筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x1001682e  83f822               cmp eax, 0x22
0x10016831  0f84ca030000         je 0x10016c01   ; UTF16 0x10016c01='筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016837  83f83c               cmp eax, 0x3c
0x1001683a  0f84c1030000         je 0x10016c01   ; UTF16 0x10016c01='筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016840  83f83e               cmp eax, 0x3e
0x10016843  0f84b8030000         je 0x10016c01   ; UTF16 0x10016c01='筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016849  83f87c               cmp eax, 0x7c
0x1001684c  0f84af030000         je 0x10016c01   ; UTF16 0x10016c01='筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016852  83f83f               cmp eax, 0x3f
0x10016855  0f84a6030000         je 0x10016c01   ; UTF16 0x10016c01='筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x1001685b  83f82a               cmp eax, 0x2a
0x1001685e  0f849d030000         je 0x10016c01   ; UTF16 0x10016c01='筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016864  83f82f               cmp eax, 0x2f
0x10016867  7503                 jne 0x1001686c   ; UTF16 0x1001686c='솃㬂痊订\ue855疋叔卓ｓ\ue475廙贇푅䜏僆聨'
0x10016869  668931               mov word ptr [ecx], si
0x1001686c  83c102               add ecx, 2
0x1001686f  3bca                 cmp ecx, edx
0x10016871  75a2                 jne 0x10016815   ; UTF16 0x10016815='뜏昁蔻４\uffff舏Ϝ'
0x10016873  8b55e8               mov edx, dword ptr [ebp - 0x18]
0x10016876  8b75d4               mov esi, dword ptr [ebp - 0x2c]
0x10016879  53                   push ebx
0x1001687a  53                   push ebx
0x1001687b  53                   push ebx
0x1001687c  53                   push ebx
0x1001687d  ff75e4               push dword ptr [ebp - 0x1c]
0x10016880  83fa07               cmp edx, 7
0x10016883  8d45d4               lea eax, [ebp - 0x2c]
0x10016886  0f47c6               cmova eax, esi
0x10016889  50                   push eax
0x1001688a  6880000000           push 0x80
0x1001688f  68e9fd0000           push 0xfde9
0x10016894  ff1538f00310         call dword ptr [0x1003f038]   ; KERNEL32.dll!WideCharToMultiByte
0x1001689a  85c0                 test eax, eax
0x1001689c  0f845f030000         je 0x10016c01   ; UTF16 0x10016c01='筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x100168a2  8b75e4               mov esi, dword ptr [ebp - 0x1c]
0x100168a5  8b4de8               mov ecx, dword ptr [ebp - 0x18]
0x100168a8  8b55d4               mov edx, dword ptr [ebp - 0x2c]
0x100168ab  83fe03               cmp esi, 3
0x100168ae  766d                 jbe 0x1001691d   ; UTF16 0x1001691d='鶈？\uffffﺃ瘂茫߹䖍櫔ཛྷ쉇晞〹疋痤茗߹䖍櫔ཛྷ쉇晙䠹됂謁\ue84dɴ\ue38a薊？\uffffꖈ＞\uffff삄ࡵ\ue484萏ˏ'
0x100168b0  83f907               cmp ecx, 7
0x100168b3  8d45d4               lea eax, [ebp - 0x2c]
0x100168b6  0f47c2               cmova eax, edx
0x100168b9  66833841             cmp word ptr [eax], 0x41
0x100168bd  720f                 jb 0x100168ce
0x100168bf  83f907               cmp ecx, 7
0x100168c2  8d45d4               lea eax, [ebp - 0x2c]
0x100168c5  0f47c2               cmova eax, edx
0x100168c8  6683385a             cmp word ptr [eax], 0x5a
0x100168cc  761e                 jbe 0x100168ec
0x100168ce  83f907               cmp ecx, 7
0x100168d1  8d45d4               lea eax, [ebp - 0x2c]
0x100168d4  0f47c2               cmova eax, edx
0x100168d7  66833861             cmp word ptr [eax], 0x61
0x100168db  7240                 jb 0x1001691d   ; UTF16 0x1001691d='鶈？\uffffﺃ瘂茫߹䖍櫔ཛྷ쉇晞〹疋痤茗߹䖍櫔ཛྷ쉇晙䠹됂謁\ue84dɴ\ue38a薊？\uffffꖈ＞\uffff삄ࡵ\ue484萏ˏ'
0x100168dd  83f907               cmp ecx, 7
0x100168e0  8d45d4               lea eax, [ebp - 0x2c]
0x100168e3  0f47c2               cmova eax, edx
0x100168e6  6683387a             cmp word ptr [eax], 0x7a
0x100168ea  7731                 ja 0x1001691d   ; UTF16 0x1001691d='鶈？\uffffﺃ瘂茫߹䖍櫔ཛྷ쉇晞〹疋痤茗߹䖍櫔ཛྷ쉇晙䠹됂謁\ue84dɴ\ue38a薊？\uffffꖈ＞\uffff삄ࡵ\ue484萏ˏ'
0x100168ec  83f907               cmp ecx, 7
0x100168ef  8d45d4               lea eax, [ebp - 0x2c]
0x100168f2  6a3a                 push 0x3a
0x100168f4  0f47c2               cmova eax, edx
0x100168f7  5e                   pop esi
0x100168f8  66397002             cmp word ptr [eax + 2], si
0x100168fc  8b75e4               mov esi, dword ptr [ebp - 0x1c]
0x100168ff  751c                 jne 0x1001691d   ; UTF16 0x1001691d='鶈？\uffffﺃ瘂茫߹䖍櫔ཛྷ쉇晞〹疋痤茗߹䖍櫔ཛྷ쉇晙䠹됂謁\ue84dɴ\ue38a薊？\uffffꖈ＞\uffff삄ࡵ\ue484萏ˏ'
0x10016901  83f907               cmp ecx, 7
0x10016904  c6851fffffff01       mov byte ptr [ebp - 0xe1], 1
0x1001690b  8d45d4               lea eax, [ebp - 0x2c]
0x1001690e  0f47c2               cmova eax, edx
0x10016911  6a5c                 push 0x5c
0x10016913  5e                   pop esi
0x10016914  66397004             cmp word ptr [eax + 4], si
0x10016918  8b75e4               mov esi, dword ptr [ebp - 0x1c]
0x1001691b  7406                 je 0x10016923   ; UTF16 0x10016923='ﺃ瘂茫߹䖍櫔ཛྷ쉇晞〹疋痤茗߹䖍櫔ཛྷ쉇晙䠹됂謁\ue84dɴ\ue38a薊？\uffffꖈ＞\uffff삄ࡵ\ue484萏ˏ'
0x1001691d  889d1fffffff         mov byte ptr [ebp - 0xe1], bl
0x10016923  83fe02               cmp esi, 2
0x10016926  762b                 jbe 0x10016953   ; UTF16 0x10016953='\ue38a薊？\uffffꖈ＞\uffff삄ࡵ\ue484萏ˏ'
0x10016928  83f907               cmp ecx, 7
0x1001692b  8d45d4               lea eax, [ebp - 0x2c]
0x1001692e  6a5c                 push 0x5c
0x10016930  0f47c2               cmova eax, edx
0x10016933  5e                   pop esi
0x10016934  663930               cmp word ptr [eax], si
0x10016937  8b75e4               mov esi, dword ptr [ebp - 0x1c]
0x1001693a  7517                 jne 0x10016953   ; UTF16 0x10016953='\ue38a薊？\uffffꖈ＞\uffff삄ࡵ\ue484萏ˏ'
0x1001693c  83f907               cmp ecx, 7
0x1001693f  8d45d4               lea eax, [ebp - 0x2c]
0x10016942  6a5c                 push 0x5c
0x10016944  0f47c2               cmova eax, edx
0x10016947  59                   pop ecx
0x10016948  66394802             cmp word ptr [eax + 2], cx
0x1001694c  b401                 mov ah, 1
0x1001694e  8b4de8               mov ecx, dword ptr [ebp - 0x18]
0x10016951  7402                 je 0x10016955   ; UTF16 0x10016955='薊？\uffffꖈ＞\uffff삄ࡵ\ue484萏ˏ'
0x10016953  8ae3                 mov ah, bl
0x10016955  8a851fffffff         mov al, byte ptr [ebp - 0xe1]
0x1001695b  88a51effffff         mov byte ptr [ebp - 0xe2], ah
0x10016961  84c0                 test al, al
0x10016963  7508                 jne 0x1001696d   ; UTF16 0x1001696d='똏菀ˀ鶉（\uffff薉４\uffff藇０\uffff.'
0x10016965  84e4                 test ah, ah
0x10016967  0f84cf020000         je 0x10016c3c
0x1001696d  0fb6c0               movzx eax, al
0x10016970  83c002               add eax, 2
0x10016973  899d08ffffff         mov dword ptr [ebp - 0xf8], ebx
0x10016979  898514ffffff         mov dword ptr [ebp - 0xec], eax
0x1001697f  c78510ffffff2e000000 mov dword ptr [ebp - 0xf0], 0x2e
0x10016989  898518ffffff         mov dword ptr [ebp - 0xe8], eax
0x1001698f  3bc6                 cmp eax, esi
0x10016991  0f8793020000         ja 0x10016c2a   ; UTF16 0x10016c2a='부＞\uffff琀茐ࢽ\uffffϿݳꆻ'
0x10016997  7428                 je 0x100169c1   ; UTF16 0x100169c1='趋４\uffff섫児䖍傤䶍\ue8d4䦣\uffff薋８\uffff와ﱅ＂ࢅ\uffff诿둍薉４\uffff즅萏Ț'
0x10016999  8bb518ffffff         mov esi, dword ptr [ebp - 0xe8]
0x1001699f  8d45d4               lea eax, [ebp - 0x2c]
0x100169a2  83f907               cmp ecx, 7
0x100169a5  6a5c                 push 0x5c
0x100169a7  0f47c2               cmova eax, edx
0x100169aa  59                   pop ecx
0x100169ab  66390c70             cmp word ptr [eax + esi*2], cx
0x100169af  8b4de8               mov ecx, dword ptr [ebp - 0x18]
0x100169b2  8b75e4               mov esi, dword ptr [ebp - 0x1c]
0x100169b5  0f852a020000         jne 0x10016be5   ; UTF16 0x10016be5='薋８\uffff\ue940ﶘ\uffff䶍\ue8bc눭\ufffe䶍\ue8a4눥\ufffe筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x100169bb  8b8518ffffff         mov eax, dword ptr [ebp - 0xe8]
0x100169c1  8b8d14ffffff         mov ecx, dword ptr [ebp - 0xec]
0x100169c7  2bc1                 sub eax, ecx
0x100169c9  50                   push eax
0x100169ca  51                   push ecx
0x100169cb  8d45a4               lea eax, [ebp - 0x5c]
0x100169ce  50                   push eax
0x100169cf  8d4dd4               lea ecx, [ebp - 0x2c]
0x100169d2  e8a349ffff           call 0x1000b37a
0x100169d7  8b8518ffffff         mov eax, dword ptr [ebp - 0xe8]
0x100169dd  40                   inc eax
0x100169de  c645fc02             mov byte ptr [ebp - 4], 2
0x100169e2  ff8508ffffff         inc dword ptr [ebp - 0xf8]
0x100169e8  8b4db4               mov ecx, dword ptr [ebp - 0x4c]
0x100169eb  898514ffffff         mov dword ptr [ebp - 0xec], eax
0x100169f1  85c9                 test ecx, ecx
0x100169f3  0f841a020000         je 0x10016c13
0x100169f9  81f9ff000000         cmp ecx, 0xff
0x100169ff  0f870e020000         ja 0x10016c13
0x10016a05  8b9510ffffff         mov edx, dword ptr [ebp - 0xf0]
0x10016a0b  8d45a4               lea eax, [ebp - 0x5c]
0x10016a0e  6a07                 push 7
0x10016a10  5e                   pop esi
0x10016a11  3975b8               cmp dword ptr [ebp - 0x48], esi
0x10016a14  0f4745a4             cmova eax, dword ptr [ebp - 0x5c]
0x10016a18  66395448fe           cmp word ptr [eax + ecx*2 - 2], dx
0x10016a1d  0f84f0010000         je 0x10016c13
0x10016a23  3975b8               cmp dword ptr [ebp - 0x48], esi
0x10016a26  8d45a4               lea eax, [ebp - 0x5c]
0x10016a29  6a20                 push 0x20
0x10016a2b  0f4745a4             cmova eax, dword ptr [ebp - 0x5c]
0x10016a2f  5a                   pop edx
0x10016a30  66395448fe           cmp word ptr [eax + ecx*2 - 2], dx
0x10016a35  0f84d8010000         je 0x10016c13
0x10016a3b  51                   push ecx
0x10016a3c  6a3a                 push 0x3a
0x10016a3e  8d4da4               lea ecx, [ebp - 0x5c]
0x10016a41  e8c9c0feff           call 0x10002b0f
0x10016a46  3bc7                 cmp eax, edi
0x10016a48  0f85c5010000         jne 0x10016c13
0x10016a4e  51                   push ecx
0x10016a4f  ffb510ffffff         push dword ptr [ebp - 0xf0]
0x10016a55  8d4da4               lea ecx, [ebp - 0x5c]
0x10016a58  e8b2c0feff           call 0x10002b0f
0x10016a5d  50                   push eax
0x10016a5e  53                   push ebx
0x10016a5f  8d45bc               lea eax, [ebp - 0x44]
0x10016a62  50                   push eax
0x10016a63  8d4da4               lea ecx, [ebp - 0x5c]
0x10016a66  e80f49ffff           call 0x1000b37a
0x10016a6b  3975d0               cmp dword ptr [ebp - 0x30], esi
0x10016a6e  8d45bc               lea eax, [ebp - 0x44]
0x10016a71  68709a0410           push 0x10049a70   ; UTF16 0x10049a70='CON'
0x10016a76  0f4745bc             cmova eax, dword ptr [ebp - 0x44]
0x10016a7a  50                   push eax
0x10016a7b  e8c0780100           call 0x1002e340
0x10016a80  59                   pop ecx
0x10016a81  59                   pop ecx
0x10016a82  85c0                 test eax, eax
0x10016a84  0f8467010000         je 0x10016bf1   ; UTF16 0x10016bf1='䶍\ue8bc눭\ufffe䶍\ue8a4눥\ufffe筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016a8a  3975d0               cmp dword ptr [ebp - 0x30], esi
0x10016a8d  8d45bc               lea eax, [ebp - 0x44]
0x10016a90  68789a0410           push 0x10049a78   ; UTF16 0x10049a78='PRN'
0x10016a95  0f4745bc             cmova eax, dword ptr [ebp - 0x44]
0x10016a99  50                   push eax
0x10016a9a  e8a1780100           call 0x1002e340
0x10016a9f  59                   pop ecx
0x10016aa0  59                   pop ecx
0x10016aa1  85c0                 test eax, eax
0x10016aa3  0f8448010000         je 0x10016bf1   ; UTF16 0x10016bf1='䶍\ue8bc눭\ufffe䶍\ue8a4눥\ufffe筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016aa9  3975d0               cmp dword ptr [ebp - 0x30], esi
0x10016aac  8d45bc               lea eax, [ebp - 0x44]
0x10016aaf  68809a0410           push 0x10049a80   ; UTF16 0x10049a80='AUX'
0x10016ab4  0f4745bc             cmova eax, dword ptr [ebp - 0x44]
0x10016ab8  50                   push eax
0x10016ab9  e882780100           call 0x1002e340
0x10016abe  59                   pop ecx
0x10016abf  59                   pop ecx
0x10016ac0  85c0                 test eax, eax
0x10016ac2  0f8429010000         je 0x10016bf1   ; UTF16 0x10016bf1='䶍\ue8bc눭\ufffe䶍\ue8a4눥\ufffe筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016ac8  3975d0               cmp dword ptr [ebp - 0x30], esi
0x10016acb  8d45bc               lea eax, [ebp - 0x44]
0x10016ace  68889a0410           push 0x10049a88   ; UTF16 0x10049a88='NUL'
0x10016ad3  0f4745bc             cmova eax, dword ptr [ebp - 0x44]
0x10016ad7  50                   push eax
0x10016ad8  e863780100           call 0x1002e340
0x10016add  59                   pop ecx
0x10016ade  59                   pop ecx
0x10016adf  85c0                 test eax, eax
0x10016ae1  0f840a010000         je 0x10016bf1   ; UTF16 0x10016bf1='䶍\ue8bc눭\ufffe䶍\ue8a4눥\ufffe筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016ae7  3975d0               cmp dword ptr [ebp - 0x30], esi
0x10016aea  8d45bc               lea eax, [ebp - 0x44]
0x10016aed  68909a0410           push 0x10049a90   ; UTF16 0x10049a90='CONIN$'
0x10016af2  0f4745bc             cmova eax, dword ptr [ebp - 0x44]
0x10016af6  50                   push eax
0x10016af7  e844780100           call 0x1002e340
0x10016afc  59                   pop ecx
0x10016afd  59                   pop ecx
0x10016afe  85c0                 test eax, eax
0x10016b00  0f84eb000000         je 0x10016bf1   ; UTF16 0x10016bf1='䶍\ue8bc눭\ufffe䶍\ue8a4눥\ufffe筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016b06  3975d0               cmp dword ptr [ebp - 0x30], esi
0x10016b09  8d45bc               lea eax, [ebp - 0x44]
0x10016b0c  68a09a0410           push 0x10049aa0   ; UTF16 0x10049aa0='CONOUT$'
0x10016b11  0f4745bc             cmova eax, dword ptr [ebp - 0x44]
0x10016b15  50                   push eax
0x10016b16  e825780100           call 0x1002e340
0x10016b1b  59                   pop ecx
0x10016b1c  59                   pop ecx
0x10016b1d  85c0                 test eax, eax
0x10016b1f  0f84cc000000         je 0x10016bf1   ; UTF16 0x10016bf1='䶍\ue8bc눭\ufffe䶍\ue8a4눥\ufffe筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016b25  837dcc04             cmp dword ptr [ebp - 0x34], 4
0x10016b29  0f8599000000         jne 0x10016bc8
0x10016b2f  3975d0               cmp dword ptr [ebp - 0x30], esi
0x10016b32  8d45bc               lea eax, [ebp - 0x44]
0x10016b35  6a03                 push 3
0x10016b37  0f4745bc             cmova eax, dword ptr [ebp - 0x44]
0x10016b3b  68b09a0410           push 0x10049ab0   ; UTF16 0x10049ab0='COM'
0x10016b40  50                   push eax
0x10016b41  e8ca7c0100           call 0x1002e810
0x10016b46  83c40c               add esp, 0xc
0x10016b49  85c0                 test eax, eax
0x10016b4b  741e                 je 0x10016b6b   ; UTF16 0x10016b6b='䶋跐뱅喋㮼࿎쉇荦ٸ爰㬏跎뱅䜏曂碃㤆扶츻䖍뺼¹'
0x10016b4d  3975d0               cmp dword ptr [ebp - 0x30], esi
0x10016b50  8d45bc               lea eax, [ebp - 0x44]
0x10016b53  6a03                 push 3
0x10016b55  0f4745bc             cmova eax, dword ptr [ebp - 0x44]
0x10016b59  68b89a0410           push 0x10049ab8   ; UTF16 0x10049ab8='LPT'
0x10016b5e  50                   push eax
0x10016b5f  e8ac7c0100           call 0x1002e810
0x10016b64  83c40c               add esp, 0xc
0x10016b67  85c0                 test eax, eax
0x10016b69  755d                 jne 0x10016bc8
0x10016b6b  8b4dd0               mov ecx, dword ptr [ebp - 0x30]
0x10016b6e  8d45bc               lea eax, [ebp - 0x44]
0x10016b71  8b55bc               mov edx, dword ptr [ebp - 0x44]
0x10016b74  3bce                 cmp ecx, esi
0x10016b76  0f47c2               cmova eax, edx
0x10016b79  6683780630           cmp word ptr [eax + 6], 0x30
0x10016b7e  720f                 jb 0x10016b8f   ; UTF16 0x10016b8f='츻䖍뺼¹'
0x10016b80  3bce                 cmp ecx, esi
0x10016b82  8d45bc               lea eax, [ebp - 0x44]
0x10016b85  0f47c2               cmova eax, edx
0x10016b88  6683780639           cmp word ptr [eax + 6], 0x39
0x10016b8d  7662                 jbe 0x10016bf1   ; UTF16 0x10016bf1='䶍\ue8bc눭\ufffe䶍\ue8a4눥\ufffe筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016b8f  3bce                 cmp ecx, esi
0x10016b91  8d45bc               lea eax, [ebp - 0x44]
0x10016b94  beb9000000           mov esi, 0xb9
0x10016b99  0f47c2               cmova eax, edx
0x10016b9c  66397006             cmp word ptr [eax + 6], si
0x10016ba0  744f                 je 0x10016bf1   ; UTF16 0x10016bf1='䶍\ue8bc눭\ufffe䶍\ue8a4눥\ufffe筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016ba2  83f907               cmp ecx, 7
0x10016ba5  8d45bc               lea eax, [ebp - 0x44]
0x10016ba8  0f47c2               cmova eax, edx
0x10016bab  83c6f9               add esi, -7
0x10016bae  66397006             cmp word ptr [eax + 6], si
0x10016bb2  743d                 je 0x10016bf1   ; UTF16 0x10016bf1='䶍\ue8bc눭\ufffe䶍\ue8a4눥\ufffe筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016bb4  83f907               cmp ecx, 7
0x10016bb7  8d45bc               lea eax, [ebp - 0x44]
0x10016bba  b9b3000000           mov ecx, 0xb3
0x10016bbf  0f47c2               cmova eax, edx
0x10016bc2  66394806             cmp word ptr [eax + 6], cx
0x10016bc6  7429                 je 0x10016bf1   ; UTF16 0x10016bf1='䶍\ue8bc눭\ufffe䶍\ue8a4눥\ufffe筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016bc8  8d4dbc               lea ecx, [ebp - 0x44]
0x10016bcb  e856b2feff           call 0x10001e26
0x10016bd0  8d4da4               lea ecx, [ebp - 0x5c]
0x10016bd3  c645fc01             mov byte ptr [ebp - 4], 1
0x10016bd7  e84ab2feff           call 0x10001e26
0x10016bdc  8b4de8               mov ecx, dword ptr [ebp - 0x18]
0x10016bdf  8b75e4               mov esi, dword ptr [ebp - 0x1c]
0x10016be2  8b55d4               mov edx, dword ptr [ebp - 0x2c]
0x10016be5  8b8518ffffff         mov eax, dword ptr [ebp - 0xe8]
0x10016beb  40                   inc eax
0x10016bec  e998fdffff           jmp 0x10016989   ; UTF16 0x10016989='薉８\uffff옻蜏ʓ'
0x10016bf1  8d4dbc               lea ecx, [ebp - 0x44]
0x10016bf4  e82db2feff           call 0x10001e26
0x10016bf9  8d4da4               lea ecx, [ebp - 0x5c]
0x10016bfc  e825b2feff           call 0x10001e26
0x10016c01  6a7b                 push 0x7b
0x10016c03  5b                   pop ebx
0x10016c04  8d4dd4               lea ecx, [ebp - 0x2c]
0x10016c07  e81ab2feff           call 0x10001e26
0x10016c0c  8bc3                 mov eax, ebx
0x10016c0e  e906020000           jmp 0x10016e19   ; UTF16 0x10016e19='⛨Ƚ쌀譕菬ᓬ䂡Ր㌐觅ﱅ噓譗觺\uec4d잋羃ܔɶދ桐\udde4ငӨS謀၇쒃㌈櫶栄\u3000'
0x10016c13  8d4da4               lea ecx, [ebp - 0x5c]
0x10016c16  e80bb2feff           call 0x10001e26
0x10016c1b  8d4dd4               lea ecx, [ebp - 0x2c]
0x10016c1e  e803b2feff           call 0x10001e26
0x10016c23  6a7b                 push 0x7b
0x10016c25  e9ee010000           jmp 0x10016e18
0x10016c2a  80bd1effffff00       cmp byte ptr [ebp - 0xe2], 0
0x10016c31  7410                 je 0x10016c43
0x10016c33  83bd08ffffff03       cmp dword ptr [ebp - 0xf8], 3
0x10016c3a  7307                 jae 0x10016c43
0x10016c3c  bba1000000           mov ebx, 0xa1
0x10016c41  ebc1                 jmp 0x10016c04
0x10016c43  83fe04               cmp esi, 4
0x10016c46  72b9                 jb 0x10016c01   ; UTF16 0x10016c01='筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016c48  83f907               cmp ecx, 7
0x10016c4b  8d45d4               lea eax, [ebp - 0x2c]
0x10016c4e  68d0dd0410           push 0x1004ddd0   ; UTF16 0x1004ddd0='.exe'
0x10016c53  0f47c2               cmova eax, edx
0x10016c56  8d0470               lea eax, [eax + esi*2]
0x10016c59  83c0f8               add eax, -8
0x10016c5c  50                   push eax
0x10016c5d  e8de760100           call 0x1002e340
0x10016c62  59                   pop ecx
0x10016c63  59                   pop ecx
0x10016c64  85c0                 test eax, eax
0x10016c66  7599                 jne 0x10016c01   ; UTF16 0x10016c01='筪赛푍\u1ae8ﺲ诿\ue9c3Ȇ'
0x10016c68  837de807             cmp dword ptr [ebp - 0x18], 7
0x10016c6c  8d45d4               lea eax, [ebp - 0x2c]
0x10016c6f  0f4745d4             cmova eax, dword ptr [ebp - 0x2c]
0x10016c73  50                   push eax
0x10016c74  ff154cf00310         call dword ptr [0x1003f04c]   ; KERNEL32.dll!GetFileAttributesW
0x10016c7a  3bc7                 cmp eax, edi
0x10016c7c  750d                 jne 0x10016c8b
0x10016c7e  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10016c84  8bd8                 mov ebx, eax
0x10016c86  e979ffffff           jmp 0x10016c04
0x10016c8b  a810                 test al, 0x10
0x10016c8d  740a                 je 0x10016c99
0x10016c8f  bb0b010000           mov ebx, 0x10b
0x10016c94  e96bffffff           jmp 0x10016c04
0x10016c99  8d45d4               lea eax, [ebp - 0x2c]
0x10016c9c  bedcdd0410           mov esi, 0x1004dddc
0x10016ca1  50                   push eax
0x10016ca2  8bd6                 mov edx, esi
0x10016ca4  8d8df0feffff         lea ecx, [ebp - 0x110]
0x10016caa  e8ccbdfeff           call 0x10002a7b
0x10016caf  59                   pop ecx
0x10016cb0  56                   push esi
0x10016cb1  8bd0                 mov edx, eax
0x10016cb3  c645fc03             mov byte ptr [ebp - 4], 3
0x10016cb7  8d4d8c               lea ecx, [ebp - 0x74]
0x10016cba  e8d1aefeff           call 0x10001b90
0x10016cbf  59                   pop ecx
0x10016cc0  8d8df0feffff         lea ecx, [ebp - 0x110]
0x10016cc6  c645fc05             mov byte ptr [ebp - 4], 5
0x10016cca  e857b1feff           call 0x10001e26
0x10016ccf  8b850cffffff         mov eax, dword ptr [ebp - 0xf4]
0x10016cd5  83781000             cmp dword ptr [eax + 0x10], 0
0x10016cd9  742e                 je 0x10016d09   ; UTF16 0x10016d09='綃ߨ喍诔\ue445䜏푕閉，\uffff삅⍴譈㯏櫇ཛྷ졂赁䨴剖諨\x84㬀瓆謊⯸ಽ\uffff퇿跿Ň卐薍ｴ\uffff赐푍⋨ｆ櫿赀㒅\uffff쟿ゅ\uffff䓿'
0x10016cdb  50                   push eax
0x10016cdc  bae0dd0410           mov edx, 0x1004dde0
0x10016ce1  8d8dd8feffff         lea ecx, [ebp - 0x128]
0x10016ce7  e88fbdfeff           call 0x10002a7b
0x10016cec  59                   pop ecx
0x10016ced  50                   push eax
0x10016cee  8d4d8c               lea ecx, [ebp - 0x74]
0x10016cf1  c645fc06             mov byte ptr [ebp - 4], 6
0x10016cf5  e8e6c2feff           call 0x10002fe0   ; UTF16 0x10002fe0='譕诬ࡅ킋碃ܔɶႋ烿刐\ue9e8\ufff1巿ӂ嘀\uf18b䚋茔\u0ff8୶偀㛿볨\ufff3姿읙၆'
0x10016cfa  8d8dd8feffff         lea ecx, [ebp - 0x128]
0x10016d00  c645fc05             mov byte ptr [ebp - 4], 5
0x10016d04  e81db1feff           call 0x10001e26
0x10016d09  837de807             cmp dword ptr [ebp - 0x18], 7
0x10016d0d  8d55d4               lea edx, [ebp - 0x2c]
0x10016d10  8b45e4               mov eax, dword ptr [ebp - 0x1c]
0x10016d13  0f4755d4             cmova edx, dword ptr [ebp - 0x2c]
0x10016d17  89950cffffff         mov dword ptr [ebp - 0xf4], edx
0x10016d1d  85c0                 test eax, eax
0x10016d1f  7423                 je 0x10016d44   ; UTF16 0x10016d44='䞍倁赓璅\uffff僿䶍\ue8d4䘢\uffff䁪薍Ｔ\uffff藇Ｐ\uffffD'
0x10016d21  48                   dec eax
0x10016d22  8bcf                 mov ecx, edi
0x10016d24  3bc7                 cmp eax, edi
0x10016d26  6a5c                 push 0x5c
0x10016d28  0f42c8               cmovb ecx, eax
0x10016d2b  41                   inc ecx
0x10016d2c  8d344a               lea esi, [edx + ecx*2]
0x10016d2f  56                   push esi
0x10016d30  52                   push edx
0x10016d31  e88a840000           call 0x1001f1c0
0x10016d36  3bc6                 cmp eax, esi
0x10016d38  740a                 je 0x10016d44   ; UTF16 0x10016d44='䞍倁赓璅\uffff僿䶍\ue8d4䘢\uffff䁪薍Ｔ\uffff藇Ｐ\uffffD'
0x10016d3a  8bf8                 mov edi, eax
0x10016d3c  2bbd0cffffff         sub edi, dword ptr [ebp - 0xf4]
0x10016d42  d1ff                 sar edi, 1
0x10016d44  8d4701               lea eax, [edi + 1]
0x10016d47  50                   push eax
0x10016d48  53                   push ebx
0x10016d49  8d8574ffffff         lea eax, [ebp - 0x8c]
0x10016d4f  50                   push eax
0x10016d50  8d4dd4               lea ecx, [ebp - 0x2c]
0x10016d53  e82246ffff           call 0x1000b37a
0x10016d58  6a40                 push 0x40
0x10016d5a  8d8534ffffff         lea eax, [ebp - 0xcc]
0x10016d60  c78530ffffff44000000 mov dword ptr [ebp - 0xd0], 0x44
0x10016d6a  53                   push ebx
0x10016d6b  50                   push eax
0x10016d6c  e8ffc10000           call 0x10022f70
0x10016d71  33c0                 xor eax, eax
0x10016d73  8dbd20ffffff         lea edi, [ebp - 0xe0]
0x10016d79  83c40c               add esp, 0xc
0x10016d7c  ab                   stosd dword ptr es:[edi], eax
0x10016d7d  837de807             cmp dword ptr [ebp - 0x18], 7
0x10016d81  8d55d4               lea edx, [ebp - 0x2c]
0x10016d84  8d4d8c               lea ecx, [ebp - 0x74]
0x10016d87  0f4755d4             cmova edx, dword ptr [ebp - 0x2c]
0x10016d8b  8db520ffffff         lea esi, [ebp - 0xe0]
0x10016d91  837da007             cmp dword ptr [ebp - 0x60], 7
0x10016d95  ab                   stosd dword ptr es:[edi], eax
0x10016d96  0f474d8c             cmova ecx, dword ptr [ebp - 0x74]
0x10016d9a  837d8807             cmp dword ptr [ebp - 0x78], 7
0x10016d9e  56                   push esi
0x10016d9f  ab                   stosd dword ptr es:[edi], eax
0x10016da0  8db530ffffff         lea esi, [ebp - 0xd0]
0x10016da6  56                   push esi
0x10016da7  ab                   stosd dword ptr es:[edi], eax
0x10016da8  8d8574ffffff         lea eax, [ebp - 0x8c]
0x10016dae  0f478574ffffff       cmova eax, dword ptr [ebp - 0x8c]
0x10016db5  50                   push eax
0x10016db6  53                   push ebx
0x10016db7  53                   push ebx
0x10016db8  53                   push ebx
0x10016db9  53                   push ebx
0x10016dba  53                   push ebx
0x10016dbb  51                   push ecx
0x10016dbc  52                   push edx
0x10016dbd  ff15dcf00310         call dword ptr [0x1003f0dc]   ; KERNEL32.dll!CreateProcessW
0x10016dc3  85c0                 test eax, eax
0x10016dc5  7520                 jne 0x10016de7
0x10016dc7  ff1504f10310         call dword ptr [0x1003f104]   ; KERNEL32.dll!GetLastError
0x10016dcd  8bd8                 mov ebx, eax
0x10016dcf  8d8d74ffffff         lea ecx, [ebp - 0x8c]
0x10016dd5  e84cb0feff           call 0x10001e26
0x10016dda  8d4d8c               lea ecx, [ebp - 0x74]
0x10016ddd  e844b0feff           call 0x10001e26
0x10016de2  e91dfeffff           jmp 0x10016c04
0x10016de7  ffb524ffffff         push dword ptr [ebp - 0xdc]
0x10016ded  8b351cf00310         mov esi, dword ptr [0x1003f01c]
0x10016df3  ffd6                 call esi
0x10016df5  ffb520ffffff         push dword ptr [ebp - 0xe0]
0x10016dfb  ffd6                 call esi
0x10016dfd  ebd0                 jmp 0x10016dcf
0x10016dff  b8056e0110           mov eax, 0x10016e05
0x10016e04  c3                   ret
0x10016e05  6a08                 push 8
0x10016e07  eb0f                 jmp 0x10016e18
0x10016e09  b80f6e0110           mov eax, 0x10016e0f
0x10016e0e  c3                   ret
0x10016e0f  b83e020000           mov eax, 0x23e
0x10016e14  eb03                 jmp 0x10016e19   ; UTF16 0x10016e19='⛨Ƚ쌀譕菬ᓬ䂡Ր㌐觅ﱅ噓譗觺\uec4d잋羃ܔɶދ桐\udde4ငӨS謀၇쒃㌈櫶栄\u3000'
0x10016e16  6a57                 push 0x57
0x10016e18  58                   pop eax
0x10016e19  e8263d0200           call 0x1003ab44   ; UTF16 0x1003ab44='䶋㏬\ue8cd᷶\ufffe컩\uffff僿､5'
0x10016e1e  c3                   ret
```

## jsvalues_commit @ `0x10012c22`

```asm
0x10012c22  6888000000           push 0x88
0x10012c27  b83dd50310           mov eax, 0x1003d53d
0x10012c2c  e8c17f0200           call 0x1003abf2   ; UTF16 0x1003abf2='摐㗿'
0x10012c31  8bf1                 mov esi, ecx
0x10012c33  8b4508               mov eax, dword ptr [ebp + 8]
0x10012c36  33db                 xor ebx, ebx
0x10012c38  8b7d0c               mov edi, dword ptr [ebp + 0xc]
0x10012c3b  8945c0               mov dword ptr [ebp - 0x40], eax
0x10012c3e  385e24               cmp byte ptr [esi + 0x24], bl
0x10012c41  7512                 jne 0x10012c55
0x10012c43  6a06                 push 6
0x10012c45  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x10012c4b  32c0                 xor al, al
0x10012c4d  e8f27e0200           call 0x1003ab44   ; UTF16 0x1003ab44='䶋㏬\ue8cd᷶\ufffe컩\uffff僿､5'
0x10012c52  c20800               ret 8
0x10012c55  68d0070000           push 0x7d0
0x10012c5a  895dfc               mov dword ptr [ebp - 4], ebx
0x10012c5d  8d4db0               lea ecx, [ebp - 0x50]
0x10012c60  ff761c               push dword ptr [esi + 0x1c]
0x10012c63  e8e8e3feff           call 0x10001050   ; UTF16 0x10001050='譕诬ࡅ噓\uf18b\udb33ډ襦ў삅㥴痿倌ᗿ\uf1c0ဃ좋肸'
0x10012c68  c645fc01             mov byte ptr [ebp - 4], 1
0x10012c6c  807db400             cmp byte ptr [ebp - 0x4c], 0
0x10012c70  74d9                 je 0x10012c4b
0x10012c72  c645fc02             mov byte ptr [ebp - 4], 2
0x10012c76  8d4de4               lea ecx, [ebp - 0x1c]
0x10012c79  53                   push ebx
0x10012c7a  885ddc               mov byte ptr [ebp - 0x24], bl
0x10012c7d  e82b57ffff           call 0x100083ad
0x10012c82  8d45dc               lea eax, [ebp - 0x24]
0x10012c85  c645fc03             mov byte ptr [ebp - 4], 3
0x10012c89  50                   push eax
0x10012c8a  8bce                 mov ecx, esi
0x10012c8c  e8cffdffff           call 0x10012a60   ; UTF16 0x10012a60='譕菬\uf8e4\uec83ꄬ偀စ쐳䒉⠤噓譗㏹㏶诀⁗슃\uf008넏謲菐Ǻ蜏»'
0x10012c91  84c0                 test al, al
0x10012c93  7509                 jne 0x10012c9e   ; UTF16 0x10012c9e='痿跀ꁍ⫨ﾹ웿ﱅ贅쑍痿冼좋ᣨﾼ웿ﱅ贈ꡍ痿\ue8a0⮗\uffff䗆\u07fcﾅ㕴\uec83謐觌뱥\ue857룳\uffff\uec83옘ﱅ贉쑅첋\ue850ﾥ\ufffe䶍\ue8dcӌ'
0x10012c95  c645fc04             mov byte ptr [ebp - 4], 4
0x10012c99  e9a5000000           jmp 0x10012d43
0x10012c9e  ff75c0               push dword ptr [ebp - 0x40]
0x10012ca1  8d4da0               lea ecx, [ebp - 0x60]
0x10012ca4  e82ab9ffff           call 0x1000e5d3
0x10012ca9  c645fc05             mov byte ptr [ebp - 4], 5
0x10012cad  8d4dc4               lea ecx, [ebp - 0x3c]
0x10012cb0  ff75bc               push dword ptr [ebp - 0x44]
0x10012cb3  51                   push ecx
0x10012cb4  8bc8                 mov ecx, eax
0x10012cb6  e818bcffff           call 0x1000e8d3
0x10012cbb  c645fc08             mov byte ptr [ebp - 4], 8
0x10012cbf  8d4da8               lea ecx, [ebp - 0x58]
0x10012cc2  ff75a0               push dword ptr [ebp - 0x60]
0x10012cc5  e8972bffff           call 0x10005861
0x10012cca  c645fc07             mov byte ptr [ebp - 4], 7
0x10012cce  85ff                 test edi, edi
0x10012cd0  7435                 je 0x10012d07   ; UTF16 0x10012d07='綀ǜ彵䶋跤쑅赐롅\ue850⡤'
0x10012cd2  83ec10               sub esp, 0x10
0x10012cd5  8bcc                 mov ecx, esp
0x10012cd7  8965bc               mov dword ptr [ebp - 0x44], esp
0x10012cda  57                   push edi
0x10012cdb  e8f3b8ffff           call 0x1000e5d3
0x10012ce0  83ec18               sub esp, 0x18
0x10012ce3  c645fc09             mov byte ptr [ebp - 4], 9
0x10012ce7  8d45c4               lea eax, [ebp - 0x3c]
0x10012cea  8bcc                 mov ecx, esp
0x10012cec  50                   push eax
0x10012ced  e8a5fffeff           call 0x10002c97
0x10012cf2  8d4ddc               lea ecx, [ebp - 0x24]
0x10012cf5  e8cc040000           call 0x100131c6
0x10012cfa  8bc8                 mov ecx, eax
0x10012cfc  c645fc07             mov byte ptr [ebp - 4], 7
0x10012d00  e8570dffff           call 0x10003a5c   ; UTF16 0x10003a5c='譕櫬棿롸ဃꅤ'
0x10012d05  eb23                 jmp 0x10012d2a   ; UTF16 0x10012d2a='䖍诜僎㛨\ufffe跿쑍\ud88a뻨＂웿ﱅ＋\udc75䶍\ue8e4⬓\uffff痿ﾰ搕ϱ訐\ue9c3ﻯ\uffff൪ᗿ\uf1c8ဃ䮸Ĭ쌐䶍\ue8dcⵥ\uffff䖉跀沍\uffff跿쁅\ue850嶪\uffff兙멐ĳ'
0x10012d07  807ddc01             cmp byte ptr [ebp - 0x24], 1
0x10012d0b  755f                 jne 0x10012d6c   ; UTF16 0x10012d6c='䶍\ue8dcⵥ\uffff䖉跀沍\uffff跿쁅\ue850嶪\uffff兙멐ĳ'
0x10012d0d  8b4de4               mov ecx, dword ptr [ebp - 0x1c]
0x10012d10  8d45c4               lea eax, [ebp - 0x3c]
0x10012d13  50                   push eax
0x10012d14  8d45b8               lea eax, [ebp - 0x48]
0x10012d17  50                   push eax
0x10012d18  e864280000           call 0x10015581
0x10012d1d  8b4de4               mov ecx, dword ptr [ebp - 0x1c]
0x10012d20  ff7004               push dword ptr [eax + 4]
0x10012d23  ff30                 push dword ptr [eax]
0x10012d25  e8852d0000           call 0x10015aaf   ; UTF16 0x10015aaf='譕菬წ䂡Ր㌐觅ﱅ譓ౝ솋譖ࡵ䖉觴\uf875䗇ð'
0x10012d2a  8d45dc               lea eax, [ebp - 0x24]
0x10012d2d  8bce                 mov ecx, esi
0x10012d2f  50                   push eax
0x10012d30  e836feffff           call 0x10012b6b
0x10012d35  8d4dc4               lea ecx, [ebp - 0x3c]
0x10012d38  8ad8                 mov bl, al
0x10012d3a  e8be02ffff           call 0x10002ffd
0x10012d3f  c645fc0b             mov byte ptr [ebp - 4], 0xb
0x10012d43  ff75dc               push dword ptr [ebp - 0x24]
0x10012d46  8d4de4               lea ecx, [ebp - 0x1c]
0x10012d49  e8132bffff           call 0x10005861
0x10012d4e  ff75b0               push dword ptr [ebp - 0x50]
0x10012d51  ff1564f10310         call dword ptr [0x1003f164]   ; KERNEL32.dll!ReleaseMutex
0x10012d57  8ac3                 mov al, bl
0x10012d59  e9effeffff           jmp 0x10012c4d
0x10012d5e  6a0d                 push 0xd
0x10012d60  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x10012d66  b84b2c0110           mov eax, 0x10012c4b
0x10012d6b  c3                   ret
0x10012d6c  8d4ddc               lea ecx, [ebp - 0x24]
0x10012d6f  e8652dffff           call 0x10005ad9
0x10012d74  8945c0               mov dword ptr [ebp - 0x40], eax
0x10012d77  8d8d6cffffff         lea ecx, [ebp - 0x94]
0x10012d7d  8d45c0               lea eax, [ebp - 0x40]
0x10012d80  50                   push eax
0x10012d81  e8aa5dffff           call 0x10008b30
0x10012d86  59                   pop ecx
0x10012d87  51                   push ecx
0x10012d88  50                   push eax
0x10012d89  ba33010000           mov edx, 0x133
0x10012d8e  c645fc0a             mov byte ptr [ebp - 4], 0xa
0x10012d92  8d4d84               lea ecx, [ebp - 0x7c]
0x10012d95  e8e115ffff           call 0x1000437b
0x10012d9a  59                   pop ecx
0x10012d9b  59                   pop ecx
0x10012d9c  68f43c0510           push 0x10053cf4
0x10012da1  8d4584               lea eax, [ebp - 0x7c]
0x10012da4  50                   push eax
0x10012da5  e857010100           call 0x10022f01   ; UTF16 0x10022f01='譕菬ᓬ䖋匈譗౽₻錅褙\uf045ﾅ\u2e74߶琐謞茈ө兖Ƌ炋謠诎ᡸᗿ\uf2c0ဃ훿蕞瓿\uf60bࠇ¸饀༁\ud845䖋觰\uf845䖍僴ͪŪ捨浳觠\uf45d綉￼됕ϱ弐쥛ࣂ찀诌\u244c༌䒶ࠤ힋粋Ф즅萏ļ'
0x10012daa  cc                   int3
0x10012dab  6a68                 push 0x68
0x10012dad  b884d50310           mov eax, 0x1003d584   ; UTF16 0x1003d584='邐咋ࠤ䊍謌衊젳귨ﷳ诿\uf84a젳ꏨﷳ룿\u20f8စ\ue3e9﹔跿푍\uf4e9ﰺ跿\udc4d嫩ﱤ跿鑍雩ﱖ跿쑍䫩ﱤ쳿쳌쳌邐咋ࠤ䊍謌遊젳懨ﷳ诿\uf84a젳埨ﷳ룿↘စ韩﹔跿ᑍ훩ﱠ诿\ue045\ue083༁಄'
```

## jsvalues_get @ `0x10012dab`

```asm
0x10012dab  6a68                 push 0x68
0x10012dad  b884d50310           mov eax, 0x1003d584   ; UTF16 0x1003d584='邐咋ࠤ䊍謌衊젳귨ﷳ诿\uf84a젳ꏨﷳ룿\u20f8စ\ue3e9﹔跿푍\uf4e9ﰺ跿\udc4d嫩ﱤ跿鑍雩ﱖ跿쑍䫩ﱤ쳿쳌쳌邐咋ࠤ䊍謌遊젳懨ﷳ诿\uf84a젳埨ﷳ룿↘စ韩﹔跿ᑍ훩ﱠ诿\ue045\ue083༁಄'
0x10012db2  e83b7e0200           call 0x1003abf2   ; UTF16 0x1003abf2='摐㗿'
0x10012db7  8bf1                 mov esi, ecx
0x10012db9  8b450c               mov eax, dword ptr [ebp + 0xc]
0x10012dbc  33db                 xor ebx, ebx
0x10012dbe  8b7d08               mov edi, dword ptr [ebp + 8]
0x10012dc1  8945c0               mov dword ptr [ebp - 0x40], eax
0x10012dc4  385e24               cmp byte ptr [esi + 0x24], bl
0x10012dc7  7512                 jne 0x10012ddb
0x10012dc9  6a06                 push 6
0x10012dcb  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x10012dd1  32c0                 xor al, al
0x10012dd3  e86c7d0200           call 0x1003ab44   ; UTF16 0x1003ab44='䶋㏬\ue8cd᷶\ufffe컩\uffff僿､5'
0x10012dd8  c20800               ret 8
0x10012ddb  68d0070000           push 0x7d0
0x10012de0  895dfc               mov dword ptr [ebp - 4], ebx
0x10012de3  8d4dc4               lea ecx, [ebp - 0x3c]
0x10012de6  ff761c               push dword ptr [esi + 0x1c]
0x10012de9  e862e2feff           call 0x10001050   ; UTF16 0x10001050='譕诬ࡅ噓\uf18b\udb33ډ襦ў삅㥴痿倌ᗿ\uf1c0ဃ좋肸'
0x10012dee  c645fc01             mov byte ptr [ebp - 4], 1
0x10012df2  807dc800             cmp byte ptr [ebp - 0x38], 0
0x10012df6  74d9                 je 0x10012dd1
0x10012df8  c645fc02             mov byte ptr [ebp - 4], 2
0x10012dfc  8d4de4               lea ecx, [ebp - 0x1c]
0x10012dff  53                   push ebx
0x10012e00  885ddc               mov byte ptr [ebp - 0x24], bl
0x10012e03  e8a555ffff           call 0x100083ad
0x10012e08  8d45dc               lea eax, [ebp - 0x24]
0x10012e0b  c645fc03             mov byte ptr [ebp - 4], 3
0x10012e0f  50                   push eax
0x10012e10  8bce                 mov ecx, esi
0x10012e12  e849fcffff           call 0x10012a60   ; UTF16 0x10012a60='譕菬\uf8e4\uec83ꄬ偀စ쐳䒉⠤噓譗㏹㏶诀⁗슃\uf008넏謲菐Ǻ蜏»'
0x10012e17  84c0                 test al, al
0x10012e19  751a                 jne 0x10012e35
0x10012e1b  c645fc04             mov byte ptr [ebp - 4], 4
0x10012e1f  8d4de4               lea ecx, [ebp - 0x1c]
0x10012e22  ff75dc               push dword ptr [ebp - 0x24]
0x10012e25  e8372affff           call 0x10005861
0x10012e2a  ff75c4               push dword ptr [ebp - 0x3c]
0x10012e2d  ff1564f10310         call dword ptr [0x1003f164]   ; KERNEL32.dll!ReleaseMutex
0x10012e33  eb9c                 jmp 0x10012dd1
0x10012e35  57                   push edi
0x10012e36  8d4db0               lea ecx, [ebp - 0x50]
0x10012e39  e895b7ffff           call 0x1000e5d3
0x10012e3e  c645fc05             mov byte ptr [ebp - 4], 5
0x10012e42  8d4d98               lea ecx, [ebp - 0x68]
0x10012e45  ff75c8               push dword ptr [ebp - 0x38]
0x10012e48  51                   push ecx
0x10012e49  8bc8                 mov ecx, eax
0x10012e4b  e883baffff           call 0x1000e8d3
0x10012e50  33c0                 xor eax, eax
0x10012e52  8d7dcc               lea edi, [ebp - 0x34]
0x10012e55  ab                   stosd dword ptr es:[edi], eax
0x10012e56  8d4ddc               lea ecx, [ebp - 0x24]
0x10012e59  ab                   stosd dword ptr es:[edi], eax
0x10012e5a  ab                   stosd dword ptr es:[edi], eax
0x10012e5b  ab                   stosd dword ptr es:[edi], eax
0x10012e5c  8d45cc               lea eax, [ebp - 0x34]
0x10012e5f  50                   push eax
0x10012e60  e83e59ffff           call 0x100087a3   ; UTF16 0x100087a3='譕囬疋㌈埀ﺋ譑ꯎꮫ\ue8ab\u0b4e'
0x10012e65  807ddc01             cmp byte ptr [ebp - 0x24], 1
0x10012e69  7528                 jne 0x10012e93
0x10012e6b  8b7de4               mov edi, dword ptr [ebp - 0x1c]
0x10012e6e  8d4598               lea eax, [ebp - 0x68]
0x10012e71  50                   push eax
0x10012e72  8d458c               lea eax, [ebp - 0x74]
0x10012e75  8bcf                 mov ecx, edi
0x10012e77  50                   push eax
0x10012e78  e88b66ffff           call 0x10009508   ; UTF16 0x10009508='譕诬嘁譗ࡽ炋褄윷ч'
0x10012e7d  8b7594               mov esi, dword ptr [ebp - 0x6c]
0x10012e80  8d4598               lea eax, [ebp - 0x68]
0x10012e83  50                   push eax
0x10012e84  56                   push esi
0x10012e85  e8ca66ffff           call 0x10009554
0x10012e8a  84c0                 test al, al
0x10012e8c  7502                 jne 0x10012e90   ; UTF16 0x10012e90='疉跐額拨！웿ﱅ贆롍痿\ue8b0⦷\uffff䖍우ﱅ倃䶍\ue8dc壩\uffff赐챍\u31e8｛蓿瓀树Ґ'
0x10012e8e  8b37                 mov esi, dword ptr [edi]
0x10012e90  8975d0               mov dword ptr [ebp - 0x30], esi
0x10012e93  8d4d98               lea ecx, [ebp - 0x68]
0x10012e96  e86201ffff           call 0x10002ffd
0x10012e9b  c645fc06             mov byte ptr [ebp - 4], 6
0x10012e9f  8d4db8               lea ecx, [ebp - 0x48]
0x10012ea2  ff75b0               push dword ptr [ebp - 0x50]
0x10012ea5  e8b729ffff           call 0x10005861
0x10012eaa  8d45b0               lea eax, [ebp - 0x50]
0x10012ead  c645fc03             mov byte ptr [ebp - 4], 3
0x10012eb1  50                   push eax
0x10012eb2  8d4ddc               lea ecx, [ebp - 0x24]
0x10012eb5  e8e958ffff           call 0x100087a3   ; UTF16 0x100087a3='譕囬疋㌈埀ﺋ譑ꯎꮫ\ue8ab\u0b4e'
0x10012eba  50                   push eax
0x10012ebb  8d4dcc               lea ecx, [ebp - 0x34]
0x10012ebe  e8315bffff           call 0x100089f4
0x10012ec3  84c0                 test al, al
0x10012ec5  7411                 je 0x10012ed8
0x10012ec7  6890040000           push 0x490
0x10012ecc  ff15c8f10310         call dword ptr [0x1003f1c8]   ; KERNEL32.dll!SetLastError
0x10012ed2  c645fc07             mov byte ptr [ebp - 4], 7
0x10012ed6  eb2a                 jmp 0x10012f02
0x10012ed8  8d4dcc               lea ecx, [ebp - 0x34]
0x10012edb  e8b256ffff           call 0x10008592
0x10012ee0  8d4d98               lea ecx, [ebp - 0x68]
0x10012ee3  51                   push ecx
0x10012ee4  8bc8                 mov ecx, eax
0x10012ee6  e8907fffff           call 0x1000ae7b
0x10012eeb  8b4dc0               mov ecx, dword ptr [ebp - 0x40]
0x10012eee  50                   push eax
0x10012eef  e847edfeff           call 0x10001c3b   ; UTF16 0x10001c3b='譕召\ud98b崻琈嘨\ue857Ǚ'
0x10012ef4  8d4d98               lea ecx, [ebp - 0x68]
0x10012ef7  e82aeffeff           call 0x10001e26
0x10012efc  c645fc08             mov byte ptr [ebp - 4], 8
0x10012f00  b301                 mov bl, 1
0x10012f02  ff75dc               push dword ptr [ebp - 0x24]
0x10012f05  8d4de4               lea ecx, [ebp - 0x1c]
0x10012f08  e85429ffff           call 0x10005861
0x10012f0d  ff75c4               push dword ptr [ebp - 0x3c]
0x10012f10  ff1564f10310         call dword ptr [0x1003f164]   ; KERNEL32.dll!ReleaseMutex
0x10012f16  8ac3                 mov al, bl
```

## session_publish @ `0x10019bd9`

```asm
0x10019bd9  6a4c                 push 0x4c
0x10019bdb  b8b7e10310           mov eax, 0x1003e1b7   ; UTF16 0x1003e1b7='邐咋ࠤ䊍謌ꑊ젳竨\ufde7诿\uf84a젳烨\ufde7룿⹔စ냩﹈跿\ud84d僩ﰺ跿끍䣩ﰺ쳿쳌쳌邐咋ࠤ䊍謌걊젳㻨\ufde7诿ﱊ젳㓨\ufde7룿⻄စ瓩﹈郿讐\u2454贈ూ䪋㎴\ue8c8\ue717�\uf8b8Ԯ\ue910䡗\ufffe趍ｴ\uffff\uf4e9ﰹ跿豍\uece9ﰹ跿ꑍ\ue4e9ﰹ跿뱍\udce9ﰹ쳿쳌쳌邐咋ࠤ䊍謌炊\uffff㏿\ue8c8\ue6cf�䪋㏼\ue8c8\ue6c5�䲸ԯ\ue910䠅\ufffe趍ﭰ\uffffꋩﰹ跿傍\ufffb\ue9ff㦗￼趍\ufbc4\uffff\uf8e9ﱞ跿傍\ufffb\ue9ff㦁￼趍\ufbd0\uffff\ue2e9ﱞ跿㢍\ufffb\ue9ff㥫￼趍ﮠ\uffff惩ﰹ쳿쳌쳌邐咋ࠤ䊍謌㒊\ufffb㏿\ue8c8\ue653�䪋㏼\ue8c8\ue649�邸ԯ\ue910䞉\ufffe䶍\ue9bc秶�䶍\ue98c㤡￼䶍\ue9a4㤙￼쳌'
0x10019be0  e80d100200           call 0x1003abf2   ; UTF16 0x1003abf2='摐㗿'
0x10019be5  894db4               mov dword ptr [ebp - 0x4c], ecx
0x10019be8  8b4508               mov eax, dword ptr [ebp + 8]
0x10019beb  33db                 xor ebx, ebx
0x10019bed  8945a8               mov dword ptr [ebp - 0x58], eax
0x10019bf0  8b450c               mov eax, dword ptr [ebp + 0xc]
0x10019bf3  8945b8               mov dword ptr [ebp - 0x48], eax
0x10019bf6  895db0               mov dword ptr [ebp - 0x50], ebx
0x10019bf9  895dfc               mov dword ptr [ebp - 4], ebx
0x10019bfc  85c9                 test ecx, ecx
0x10019bfe  751a                 jne 0x10019c1a   ; UTF16 0x10019c1a='쀳綍ꯠ\uf38bꮫ쎋嶉觠\ue475䖉웨ﱅ樁弘튄䥴䶉暬᤹萏ŗ'
0x10019c00  ff1508f10310         call dword ptr [0x1003f108]   ; KERNEL32.dll!GetEnvironmentStringsW
0x10019c06  8bd0                 mov edx, eax
0x10019c08  8955b0               mov dword ptr [ebp - 0x50], edx
0x10019c0b  85d2                 test edx, edx
0x10019c0d  0f841e010000         je 0x10019d31   ; UTF16 0x10019d31='쀲೨Ȏ쌀䶋跌뱅草큽複챍䜏뱅툳襦䠔䶍讼\ue445㭑\ue845\u0c74좋ᇨﹿǿ\ue47d৫赐\ue04d\ue1e8２诿跎őƊ葁痀⯹웊ﱅ䘁\uf103䶍覼둵铨ﺀ诿\ue475䶋\ue9b4ﻦ\uffff喋薰瓒刍ᗿ\uf1c4ဃ疋觤끝䖍觠걅䖋许謸р䖉㮸瓸荙ၿ琀兆瑨Ӧ謐\ue8cf購\ufffe\uf883痿儴譓\ue8cf质\ufffe\uf883痿儦瞍匘캋៨ﺍ菿\ufff8ᕵ坖䶍\ue8acŨ'
0x10019c13  8bca                 mov ecx, edx
0x10019c15  8955b4               mov dword ptr [ebp - 0x4c], edx
0x10019c18  b201                 mov dl, 1
0x10019c1a  33c0                 xor eax, eax
0x10019c1c  8d7de0               lea edi, [ebp - 0x20]
0x10019c1f  ab                   stosd dword ptr es:[edi], eax
0x10019c20  8bf3                 mov esi, ebx
0x10019c22  ab                   stosd dword ptr es:[edi], eax
0x10019c23  ab                   stosd dword ptr es:[edi], eax
0x10019c24  8bc3                 mov eax, ebx
0x10019c26  895de0               mov dword ptr [ebp - 0x20], ebx
0x10019c29  8975e4               mov dword ptr [ebp - 0x1c], esi
0x10019c2c  8945e8               mov dword ptr [ebp - 0x18], eax
0x10019c2f  c645fc01             mov byte ptr [ebp - 4], 1
0x10019c33  6a18                 push 0x18
0x10019c35  5f                   pop edi
0x10019c36  84d2                 test dl, dl
0x10019c38  7449                 je 0x10019c83
0x10019c3a  894dac               mov dword ptr [ebp - 0x54], ecx
0x10019c3d  663919               cmp word ptr [ecx], bx
0x10019c40  0f8457010000         je 0x10019d9d   ; UTF16 0x10019d9d='喋薰瓒刍ᗿ\uf1c4ဃ疋觤끝䖍觠걅䖋许謸р䖉㮸瓸荙ၿ琀兆瑨Ӧ謐\ue8cf購\ufffe\uf883痿儴譓\ue8cf质\ufffe\uf883痿儦瞍匘캋៨ﺍ菿\ufff8ᕵ坖䶍\ue8acŨ'
0x10019c46  3bf0                 cmp esi, eax
0x10019c48  7415                 je 0x10019c5f
0x10019c4a  51                   push ecx
0x10019c4b  8bce                 mov ecx, esi
0x10019c4d  e88e8cfeff           call 0x100028e0   ; UTF16 0x100028e0='譕囬譗㏱诀ࡍﺋ趫ɑꮫ㎫觿ၾ纉昔Ƌ솃昂윻\uf575쨫六ｑࡵ캋惨\ufff7忿욋嵞ӂ唀\uec8b\ue483菠壬䂡Ր㌐规⑄噔警㏂诶译ࡍ譗曺䒉Ḥ璉堤㔹溘စ䙴旅爐ཁ삷ၪས쁮\ue2c4祽엀翾⑄堤\uf8c5앷濾씇痽⑄씠\ud7fd览\u244c蕘诉ࡍ㍵삃茐\u10c6잃㬠엁矸흶䚍㬄࿁芇'
0x10019c52  8b75e4               mov esi, dword ptr [ebp - 0x1c]
0x10019c55  8b4db4               mov ecx, dword ptr [ebp - 0x4c]
0x10019c58  03f7                 add esi, edi
0x10019c5a  8975e4               mov dword ptr [ebp - 0x1c], esi
0x10019c5d  eb13                 jmp 0x10019c72   ; UTF16 0x10019c72='䚋跸䄌䖋菨ˁ䶉\uebb4肷9萏đ'
0x10019c5f  8d45ac               lea eax, [ebp - 0x54]
0x10019c62  50                   push eax
0x10019c63  56                   push esi
0x10019c64  8d4de0               lea ecx, [ebp - 0x20]
0x10019c67  e8ae070000           call 0x1001a41a
0x10019c6c  8b75e4               mov esi, dword ptr [ebp - 0x1c]
0x10019c6f  8b4dac               mov ecx, dword ptr [ebp - 0x54]
0x10019c72  8b46f8               mov eax, dword ptr [esi - 8]
0x10019c75  8d0c41               lea ecx, [ecx + eax*2]
0x10019c78  8b45e8               mov eax, dword ptr [ebp - 0x18]
0x10019c7b  83c102               add ecx, 2
0x10019c7e  894db4               mov dword ptr [ebp - 0x4c], ecx
0x10019c81  ebb7                 jmp 0x10019c3a   ; UTF16 0x10019c3a='䶉暬᤹萏ŗ'
0x10019c83  803900               cmp byte ptr [ecx], 0
0x10019c86  0f8411010000         je 0x10019d9d   ; UTF16 0x10019d9d='喋薰瓒刍ᗿ\uf1c4ဃ疋觤끝䖍觠걅䖋许謸р䖉㮸瓸荙ၿ琀兆瑨Ӧ謐\ue8cf購\ufffe\uf883痿儴譓\ue8cf质\ufffe\uf883痿儦瞍匘캋៨ﺍ菿\ufff8ᕵ坖䶍\ue8acŨ'
0x10019c8c  53                   push ebx
0x10019c8d  53                   push ebx
0x10019c8e  6aff                 push -1
0x10019c90  51                   push ecx
0x10019c91  53                   push ebx
0x10019c92  53                   push ebx
0x10019c93  ff1534f00310         call dword ptr [0x1003f034]   ; KERNEL32.dll!MultiByteToWideChar
0x10019c99  8bf0                 mov esi, eax
0x10019c9b  85f6                 test esi, esi
0x10019c9d  752b                 jne 0x10019cca
0x10019c9f  8b45b0               mov eax, dword ptr [ebp - 0x50]
0x10019ca2  85c0                 test eax, eax
0x10019ca4  7407                 je 0x10019cad   ; UTF16 0x10019cad='疋藠瓶譽\ue45d\uf33b扴캋擨ﺁϿ㯷痳\uebf3卐赖뱍㋨ﺞ웿ﱅ贂뱅綃ߐབ䕇讼둵橐囿卓ᗿ\uf034ဃ삅䉵䶍\ue8bc脧\ufffe疋藠瓶謫\ue45d\uf33bၴ캋የﺁϿ㯷痳诳\ue075䖋⯨駆\ufff7쁫倘\ue856蚞\ufffe奙쀲೨Ȏ쌀䶋跌뱅草큽複챍䜏뱅툳襦䠔䶍讼\ue445㭑\ue845\u0c74좋ᇨﹿǿ\ue47d৫赐\ue04d\ue1e8２诿跎őƊ葁痀⯹웊ﱅ䘁\uf103䶍覼둵铨ﺀ诿\ue475䶋\ue9b4ﻦ\uffff喋薰瓒刍ᗿ\uf1c4ဃ疋觤끝䖍觠걅䖋许謸р䖉㮸瓸荙ၿ琀兆瑨Ӧ謐\ue8cf購\ufffe\uf883痿儴譓\ue8cf质\ufffe\uf883痿儦瞍匘캋៨ﺍ菿\ufff8ᕵ坖䶍\ue8acŨ'
0x10019ca6  50                   push eax
0x10019ca7  ff15c4f10310         call dword ptr [0x1003f1c4]   ; KERNEL32.dll!FreeEnvironmentStringsW
0x10019cad  8b75e0               mov esi, dword ptr [ebp - 0x20]
0x10019cb0  85f6                 test esi, esi
0x10019cb2  747d                 je 0x10019d31   ; UTF16 0x10019d31='쀲೨Ȏ쌀䶋跌뱅草큽複챍䜏뱅툳襦䠔䶍讼\ue445㭑\ue845\u0c74좋ᇨﹿǿ\ue47d৫赐\ue04d\ue1e8２诿跎őƊ葁痀⯹웊ﱅ䘁\uf103䶍覼둵铨ﺀ诿\ue475䶋\ue9b4ﻦ\uffff喋薰瓒刍ᗿ\uf1c4ဃ疋觤끝䖍觠걅䖋许謸р䖉㮸瓸荙ၿ琀兆瑨Ӧ謐\ue8cf購\ufffe\uf883痿儴譓\ue8cf质\ufffe\uf883痿儦瞍匘캋៨ﺍ菿\ufff8ᕵ坖䶍\ue8acŨ'
0x10019cb4  8b5de4               mov ebx, dword ptr [ebp - 0x1c]
0x10019cb7  3bf3                 cmp esi, ebx
0x10019cb9  7462                 je 0x10019d1d   ; UTF16 0x10019d1d='䖋⯨駆\ufff7쁫倘\ue856蚞\ufffe奙쀲೨Ȏ쌀䶋跌뱅草큽複챍䜏뱅툳襦䠔䶍讼\ue445㭑\ue845\u0c74좋ᇨﹿǿ\ue47d৫赐\ue04d\ue1e8２诿跎őƊ葁痀⯹웊ﱅ䘁\uf103䶍覼둵铨ﺀ诿\ue475䶋\ue9b4ﻦ\uffff喋薰瓒刍ᗿ\uf1c4ဃ疋觤끝䖍觠걅䖋许謸р䖉㮸瓸荙ၿ琀兆瑨Ӧ謐\ue8cf購\ufffe\uf883痿儴譓\ue8cf质\ufffe\uf883痿儦瞍匘캋៨ﺍ菿\ufff8ᕵ坖䶍\ue8acŨ'
0x10019cbb  8bce                 mov ecx, esi
0x10019cbd  e86481feff           call 0x10001e26
0x10019cc2  03f7                 add esi, edi
0x10019cc4  3bf3                 cmp esi, ebx
0x10019cc6  75f3                 jne 0x10019cbb   ; UTF16 0x10019cbb='캋擨ﺁϿ㯷痳\uebf3卐赖뱍㋨ﺞ웿ﱅ贂뱅綃ߐབ䕇讼둵橐囿卓ᗿ\uf034ဃ삅䉵䶍\ue8bc脧\ufffe疋藠瓶謫\ue45d\uf33bၴ캋የﺁϿ㯷痳诳\ue075䖋⯨駆\ufff7쁫倘\ue856蚞\ufffe奙쀲೨Ȏ쌀䶋跌뱅草큽複챍䜏뱅툳襦䠔䶍讼\ue445㭑\ue845\u0c74좋ᇨﹿǿ\ue47d৫赐\ue04d\ue1e8２诿跎őƊ葁痀⯹웊ﱅ䘁\uf103䶍覼둵铨ﺀ诿\ue475䶋\ue9b4ﻦ\uffff喋薰瓒刍ᗿ\uf1c4ဃ疋觤끝䖍觠걅䖋许謸р䖉㮸瓸荙ၿ琀兆瑨Ӧ謐\ue8cf購\ufffe\uf883痿儴譓\ue8cf质\ufffe\uf883痿儦瞍匘캋៨ﺍ菿\ufff8ᕵ坖䶍\ue8acŨ'
0x10019cc8  eb50                 jmp 0x10019d1a
0x10019cca  53                   push ebx
0x10019ccb  56                   push esi
0x10019ccc  8d4dbc               lea ecx, [ebp - 0x44]
0x10019ccf  e8329efeff           call 0x10003b06   ; UTF16 0x10003b06='譕囬ｗࡵ\uf18b쀳痿謌\uabfeꮫ잫၆'
0x10019cd4  c645fc02             mov byte ptr [ebp - 4], 2
```