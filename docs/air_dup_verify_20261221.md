# 艾尔重复候选 md5 实锤复核（2026-12-21 01:3x）

> 二扫报告（air_clean_scan2_20261221.md）B2 的「完全同字节」全部只是**大小+mtime 旁证，未算 hash**。
> 本轮对最有裁决价值的组跑 `/sbin/md5`（Air 上只读执行），结论如下。**大小相同 ≠ 内容相同，本轮实锤推翻一组。**

## ★ 勘误：B2-1「全长.logicx 4 份完全同字节 take」不成立

| 文件（全长.logicx/Media/Audio Files/） | 大小 | md5 |
|---|---|---|
| 12月18日 (1) (1).wav | 1,572,116,747 | 3e5a80124c3404cb025a5a21e81a1252 |
| 12月18日 (1) (1)_1.wav | 1,572,116,747 | d7c2964ff3f992d02a66e1d89c75fdcf |
| 12月18日 (1) (1)_2.wav | 1,572,116,747 | 55c35009065a83189951b3e82f0c5b22 |
| 12月18日 (1) (1)_3.wav | 1,572,116,747 | 2d484c0da26c294e0dd4cdb537cfde3c |

**四份 md5 互不相同 = 四个不同的录音 take，不是重复。**
「全长.logicx 可回收 ~4.4-5.9G」的估计**作废**；这 ~6G 是真实素材，owner 要留。
另两份近同名（(1)(1).wav 1,578,306,476 / (1)(1)_1.wav 1,560,687,148）尺寸即不同，必不同内容。
Desktop 的 12月18日 (1)(1).mp4（3.55G）与 wav 尺寸不同，是视频版，非重复。

## ✅ 实锤重复（md5 一致，可裁决）

### G2：pgm 三工程互拷同一吉他轨 —— 可省 2×245,965,022B ≈ 0.46G
`Output 1-2 guitar MMM .wav`（245,965,022B，2025-08-10）三份 md5 全同：
`f7244c0bdede176fea2b372d34cf55ce`
- Desktop/pgm/10 结局总是如此.logicx/Media/Audio Files/
- Desktop/pgm/7 一小块凝固的时间.logicx/Media/Audio Files/
- Desktop/pgm/8 就像雨消失在水中.logicx/Media/Audio Files/

处置建议：**不直接删**（工程按相对路径引用音频，删了下次打开弹文件丢失）。
可选方案：Logic 内「文件→项目整理→合并」或 owner 确认三工程不再打开后，留一份删两份。

### G3：pgm/2 内嵌 Library 音色拷贝 —— 可省 269M+192M ≈ 0.44G
`Classic Bass Finger Pt1_consolidated.caf`（269,479,534B）与 `Classic Bass Pt2_consolidated.caf`（191,723,320B）：
- pgm/2 执念 2.logicx/Media/Samples/Classic Bass Finger/ 内嵌份
- Music/Logic Pro Library.bundle/Samples/Bass/Studio Bass/Classic Bass/ 正本
两对 md5 分别一致（abfd7c61… / b50d9054…）。
Library 正本在，工程内嵌份是冗余拷贝；但删除需 Logic 重新指向 Library，**owner 在 Logic 里操作最稳**。

### G4：超长12 双份工程中 4 对真重复 —— 潜在 ~0.75G（取决于删哪份）
`Wind Between The Chords` 系列 4 对 md5 完全一致：
| 文件 | md5 |
|---|---|
| Wind Between The Chords.wav（180,979,666B） | e19ade4e3235a9573786e1f56b19e97c |
| Wind Between The Chords 合并.wav（206,416,852B） | df3bfd1fd18d2bb6cafe76c5ef1c2d72 |
| …合并_吉他_其他.wav（206,297,600B） | b1b0fe1e1c2de709ae9767c9ebb0b194 |
| …合并_吉他_吉他.wav（206,297,600B） | 402105440cb8e56ca61083b87ab2f25e |

位置：Downloads/一个人的宇宙/2026.10.03 录音/超长12.logicx（DL，2026-10 演进版）vs Music/Logic/超长12.logicx（MU，2026-05 旧版）。
其余 Wind 系列对尺寸差 4~112KB = 微调版，非重复。
**整工程双份的裁决仍待 owner**：DL 是演进版（更新），MU 是旧版；若确认 MU 旧版可归档，整包 2.2G 迁 G。

### G6：张瀚三代 —— 非重复（尺寸即不同，md5 抽验证实）
Desktop/张瀚（105,441,072B）vs memory0 2.logicx（105,578,382B）_001/_010 md5 均不同。
三代是不同处理版本，最新最大在 2026.10.03 录音/memory.logicx（114,957,248B，2026-12-04）。

## B5 两宇宙：R_20260626 整场 md5 = c1ee562c85642d77ebc460c31ff86a5b
10 月工程 Audio Files 是「414 #01~xx.wav」命名体系，与 260626 的乐器轨名（BASS/EGL/…）完全不同体系。
引用扫描（.logicx 内 <60M 文件 grep "260626|R_20260626"）上一会话被中断，**待补跑**。
当前证据仍支持「不是同一素材两版」；若补跑确认无引用，260626 整包 10G 可原样归档外移（owner 拍板）。

## 本轮净结论
- **推翻**：全长.logicx「重复 take 可回收 4.4-5.9G」→ 0（真实素材）。
- **实锤可省**：G2 ≈0.46G + G3 ≈0.44G + G4 ≈0.75G ≈ **1.6G**，且都需 Logic 内操作或 owner 确认工程去留，**不能裸删**。
- 二扫报告「重复候选 125 组」中其余组同样只是旁证，**凡要删的必须先 md5**。