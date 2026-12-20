# 艾尔（MacBook Air M1, macOS 26.2）深度二扫 + 创作素材治理扫描报告

- 扫描日期：2026-12-21（只读扫描，**Air 上未删除任何文件**）
- 盘况：数据卷 228Gi，已用 184Gi，剩 22Gi（90% 满）——回收空间是刚需。
- 口径：全部命令经 `/d/Git/usr/bin/ssh.exe -T air` 远程执行（zsh），**两遍独立测量**：第一遍 `du -sh`/`stat`，第二遍 `du -sk` 复核，数字互相印证一致（下表"复核"列）。
- 原始输出：`D:/tdsh/wow/.longtask/tmp/air_scan2_raw/`（p1~p14=第一遍，rA~rG=第二遍，dup_analysis.txt=重复分析全量清单）。

## 大盘去向（du 实测）
`~/Desktop` **50.4G**、`~/Music` **42.8G**（其中 Music/Logic 30.6G、Logic Pro Library.bundle 11G=音色库本体）、`~/Downloads` **29.1G**、`~/Library` 约 7.4G（Application Support 6.1G 为主）、`~/.zcode` **5.6G**、`~/Documents` 70M、`~/Movies` 483M。开发者缓存几乎为零（无 Xcode/无 Homebrew）。

---

## A. 可清项表（第一遍 | 第二遍复核 | 证据）

| # | 项 | 大小 | 复核 | 证据 | 判定 |
|---|---|---|---|---|---|
| 1 | `~/.Trash` | 4.1G | 4,341,952KB=4.14G ✓ | 内含 合成器.wav、贝斯#01/03/05.wav、超长12.wav、音频1#0x.wav 等录音废件 | 【可清-最优先】清空即回收 4.1G |
| 2 | `~/.zcode` 中 AI 会话日志 | 5.6G(总) | 单文件 stat 3,672,828,037B=3.42G ✓ | `~/.zcode/cli/rollout/model-io-sess_8dd909c6….jsonl` 3.42G（2026-12-20） | 【可清】删该 jsonl 即回收 3.4G；其余 pandoc 173M/LibreOffice 137M/computer-use app 107M×2 是工具本体，勿动 |
| 3 | `~/Music/Logic` 内 zip 残留（同名 .logicx 已在旁） | 2.6G | 逐个 du 一致 ✓ | 超长12.zip 1.7G(2026-06-04)、大切口.zip 452M(06-08)、科幻后摇.zip 466M(05-17)，各旁有同名 `.logicx` | 【可清】zip 是打包残留 |
| 4 | `~/Library/Caches`（用户缓存） | 583M | 596,600KB=582.6M ✓ | GptBrowser 125M、GeoServices 79M、Logic 60M、helpd 49M、pip 19M | 【可清】缓存可再生（GeoServices 清后会重建地图缓存） |
| 5 | `~/.rustup` | 1.41G | 1,477,416KB ✓ | Rust 工具链 | 【可清-条件】若不再用 Rust |
| 6 | `~/.cargo` | 812M | 831,524KB ✓ | cargo registry/缓存 | 【可清-条件】同上 |
| 7 | `~/Library/Logs/Douyin Webcast Mate` | 181M | Logs 总 186,960KB ✓ | 单应用日志占用户日志 99% | 【可清】 |
| 8 | `/var/log` | 291M | 298,192KB=291.2M ✓ | powermanagement 237M、install.log 31M、xpc.launchd 17M | 【可清-需 sudo】 |
| 9 | `/Library/Logs` | 86M | 87,664KB=85.6M ✓ | 系统级 | 【可清-需 sudo】 |
| 10 | `~/Library/Application Support/Caches` | 28M | 28,868KB=28.2M ✓ | | 【可清】 |
| 11 | `~/Library/Caches/pip` | 19M | 19,840KB ✓ | pip 下载缓存 | 【可清】 |
| 12 | `/Library/Caches` | 8.7M | 8,944KB ✓ | Desktop Pictures 8.7M | 【小，随缘】 |
| 13 | `/System/Library/Caches` | 172K | 172KB ✓ | SIP 下仅可见此量 | 【不可清（SIP）】 |
| 14 | 旧安装包 dmg/pkg/iso/xip | 仅 1 个 | 下载/桌面深扫 0 个 | `~/tools/installers/rustdesk-mac.dmg` 30M（2026-12-20，远控在用） | 【建议保留】 |
| 15 | iOS 备份 MobileSync / Mail | 0B / 0B | 0/0 ✓ | | 无可清 |
| 16 | 桌面 Screenshot*/截屏* | 0 个 | 0 ✓ | | 无 |
| 17 | 开发缓存：Developer(Xcode)/~/Library/pip/.npm/.cache/brew | 0/无/180K/0B/无 | 复核一致 | `~/Library/Developer` 不存在，/opt/homebrew 不存在 | 无可清（这台没装 Xcode） |
| 18 | Downloads 顶层 zip 残留 | 0 | — | Downloads 顶层无 zip | 无 |
| 19 | **Desktop 分轨邮件双份打包**（详见 B2-11） | zip 3.0G + 分段 4.0G | du 一致 | `2026.10.03 录音分轨/`（3 个 zip 共 2.97G，含 send_email.py/邮件正文）与 `录音分轨_邮件分段/`（同 4 曲的重组分段 3.97G） | 【可清-需 owner 确认邮件已发出】确认后两处均可清 ~7G |
| 20 | `Desktop/张瀚/归档.zip` | 350M | du 一致 | 旁边就是解压出的 张瀚_001-010.wav | 【可清-待复核 zip 内容】 |

**立即可安全回收 ≈ 13.4G**（1+2+3+4+7+10+11，加上 5/6 条件项则 15.6G）；sudo 项再 +0.38G；第 19/20 条待 owner 确认再 +7.3G。B2/B4 的重复工程如获 owner 裁决，另有 ~10G+ 潜力。

Application Support 大头（6.1G，多数是应用数据非垃圾，列供参考）：Microsoft 1.4G、com.apple.wallpaper 983M、Microsoft Edge 702M、Hit'n'Mix 515M、Kemper 492M、XiaoIce 451M、bilibili 450M、GptBrowser 416M、uuremote.updater 267M、mobileAssetDesktop 196M。

### A 附：>200M 大文件 Top20（共 113 个，两遍计数一致）
| 字节 | 日期 | 文件 |
|---|---|---|
| 3,672,828,037 | 2026-12-20 | `~/.zcode/cli/rollout/model-io-sess_8dd909c6….jsonl` |
| 3,551,438,585 | 2026-05-29 | `~/Desktop/12月18日 (1)(1).mp4` |
| 1,947,349,192 | 2026-10-16 | `~/Desktop/2026.10.03 录音分轨/超长12.zip` |
| 1,782,820,636 | 2026-06-04 | `~/Music/Logic/超长12.zip` |
| 1,578,306,476 | 2026-05-28 | `~/Music/Logic/全长.logicx/Media/Audio Files/12月18日 (1)(1).wav` |
| 1,572,116,747 | 2026-01-23 | `…/全长.logicx/…/12月18日 (1) (1).wav` |
| 1,572,116,747 | 2026-01-23 | `…/12月18日 (1) (1)_1.wav` |
| 1,572,116,747 | 2026-05-28 | `…/12月18日 (1) (1)_2.wav` |
| 1,572,116,747 | 2026-05-28 | `…/12月18日 (1) (1)_3.wav` |
| 1,560,687,148 | 2026-05-29 | `…/12月18日 (1)(1)_1.wav` |
| 1,349,435,392 | 2026-05-31 | `…/全长.logicx/…/贝斯 #05.wav` |
| 1,290,260,658 | 2026-01-23 | `…/12月18日 (1).wav` |
| 1,289,368,156 | 2026-01-20 | `…/一个人的宇宙演出 超低.wav` |
| 1,289,333,176 | 2026-01-19 | `…/一个人的宇宙演出 中高.wav` |
| 1,144,848,694 | 2026-01-18 | `…/一个人的宇宙演出 冯老师.wav` |
| 1,036,515,532 | 2026-06-26 | `~/Downloads/260626一个人的宇宙/R_20260626-200258.wav` |
| 860,017,368 ×2 | 2026-01-18 | `…/一个人的宇宙演出 冯老师_1.wav`、`…节拍器.wav`（同字节，疑重复） |
| 711,785,876 ×14 | 2026-06-26 | `~/Downloads/260626一个人的宇宙/Audio Files/*.aif`（同长 14 轨，非重复） |

---

## B1. 创作素材清单（顶层条目：大小 | 日期 | 名）

### ~/Desktop（合计 50.4G）
| 大小 | 日期 | 条目 |
|---|---|---|
| 20G | 2026-11-27 | pgm（专辑工程集：15 个编号 .logicx，见 B4） |
| 11G | 2026-12-17 | 超长12（分轨输出目录，42 个 266M wav=同长多轨） |
| 5.0G | 2025-11-30 | 繁星·旷野·暹罗猫（工程集合：重新观察云的形状 1.9G、仇恨之轮 3.1G 等） |
| 4.0G | 2026-10-16 | 2026.10.03 录音分轨_邮件分段（超长12 1.8G/memory 1.0G/tomoko 606M/大切口 568M） |
| 3.3G | 2026-05-29 | 12月18日 (1)(1).mp4 |
| 3.0G | 2026-10-23 | 2026.10.03 录音分轨（tomoko.zip 606M、超长12.zip 1.8G、大切口.zip 568M + send_email.py） |
| 1.4G | 2026-10-23 | 2026_副本（memory.logicx 1.0G + 分轨） |
| 1.3G | 2026-07-25 | 张瀚（张瀚_001-010.wav 101M×10 + 归档.zip 350M） |
| 439M | 2026-11-15 | 单子（含 音频/大切口.wav） |
| 92M ×2 | 2026-11-27 | 大切口.wav、大切口调整速度.wav |
| 92M | 2026-11-22 | 螺丝刀.wav |
| 221M | 2026-11-28 | 被撤回的录音备份 |
| 81M | 2026-10-08 | 9.20 |
| 14M/13M | 2026-11 | 大切口(4).mp3、大切口.mp3 |
| 14M | 2026-12-04 | 雨后初雪点地2026.mp3 |
| ≤40M | — | 讯飞母带、混音修改单.md、副本一个人的宇宙通道单.docx、longhair-presentation.pptx、后摇原理11.6.pptx(10M, 2025-11-07)、3 雨后初雪点地2023.mid、ScreenShot_2026-11-21.png |

### ~/Music（合计 42.8G；Logic/ 30.6G）
| 大小 | 日期 | 条目 |
|---|---|---|
| 11G | 2026-06-24 | Logic Pro Library.bundle（Logic 官方音色库本体，不是垃圾） |
| 548M | 2026-02-04 | Music（Apple Music 资料库） |
| 242M | 2026-05-04 | Audio Music Apps |
| 19G | 2026-11-06 | Logic/全长.logicx ⭐ 最大单工程 |
| 2.2G | 2026-10-03 | Logic/超长12.logicx（+超长12.zip 1.7G 残留） |
| 1.6G | 2026-10-03 | Logic/tomoko.logicx |
| 942M | 2026-12-04 | Logic/雨后初雪点地2026.logicx |
| 753M | 2026-11-14 | Logic/科幻后摇.logicx（+科幻后摇.zip 466M 残留） |
| 701M | 2026-10-03 | Logic/大切口.logicx（+大切口.zip 452M 残留） |
| 550M | 2025-07-05 | Logic/冒烤鸭.logicx |
| 489M | 2026-07-28 | Logic/迪斯科.logicx |
| 466M | 2026-05-17 | Logic/科幻后摇.zip |
| 452M | 2026-06-08 | Logic/大切口.zip |
| 296M | 2024-11-11 | Logic/pgm.logicx |
| 300M | 2025-07-05 | Logic/肥肠面.logicx |
| 232M | 2025-10-11 | Logic/项目 1.logicx |
| 203M | 2026-11-21 | Logic/项目.logicx |
| 163M | 2025-03-03 | Logic/敕勒歌.logicx |
| 151M | 2025-06-22 | Logic/乌兰巴托.logicx |
| 93M | 2026-11-27 | Logic/大切口调整速度.logicx |
| 46M | 2025-07-07 | Logic/新专辑钢琴.logicx |
| 0B | — | Logic/未命名.logicx、未命名 1.logicx（空壳） |

### ~/Downloads（合计 29.1G）
| 大小 | 日期 | 条目 |
|---|---|---|
| 11G | 2026-10-03 | 一个人的宇宙（详见 B5） |
| 10G | 2026-08-05 | 260626一个人的宇宙（详见 B5） |
| 1.4G | 2026-09-20 | memory0 2.logicx |
| 1.7G | 2024-10-30 | 再见 ，金黄色的树林 2.logicx |
| 899M | 2024-09-02 | 敕勒歌.logicx |
| 884M | 2024-11-19 | break off（寸止）.logicx |
| 773M | 2025-04-07 | 沙丘.logicx |
| 525M | 2025-04-07 | 执念.logicx |
| 520M | 2024-11-19 | 温州面馆.logicx |
| 448M | 2024-11-26 | 完美非弹性碰撞.logicx |
| 437M | 2024-10-21 | 乌兰巴托的夜.logicx |
| 240M | 2024-11-14 | 卷发小马.logicx |
| 208M | 2024-11-11 | 雨后初雪点地2023 2.logicx |
| 51M | 2026-05-12 | 6310.MP4 |
| 14M | 2026-05-05 | 完整(1).mp3 |
| 13M | 2017-02-01 | M-AIR-Edit.app（2017 年旧 app） |
| 0B ×10 | 2026-06-24 | 张瀚_001~010.wav（残废空文件） |
| 其余 | — | tomato_piano.mp3 6.9M、tomato_iano.mid、IMG_2655.jpeg、IMG_1073.JPG(1.9M)、回忆.pdf、TOMOKO_MV剧本.docx、新录音 34.m4a、ToDesk(空)、0513534052098057.png、f2d3328ae3fc….PNG |

### ~/Documents（合计 70.3M，全部琐碎）
Kemper Amps 69M(2025-11-30)、RipX 812K、QMacro 16K、.beacon 28K。

---

## B2. 重复候选（字节级证据；**未算 hash，跨目录"完全同字节"= 大小+mtime 旁证，标待复核**；全量 125 组见 raw/dup_analysis.txt）

1. **全长.logicx 内 4 份完全同字节的 1.46GiB take**：`12月18日 (1) (1).wav`/`_1`/`_2`/`_3` 各 1,572,117,674B（两组 2026-01-23、两组 2026-05-28）+ `(1)(1).wav` 1,578,306,476B + `(1)(1)_1.wav` 1,560,687,148B → 同名近重复 6 份 ≈ **8.9G**，重复 take 潜力 ≥4.4G。桌面上还有同名 mp4 3.55G（2026-05-29，与 wav 同日）。
2. **tomoko.logicx 双份**：`Music/Logic/tomoko.logicx` 1.6G（2026-10-03）vs `Downloads/一个人的宇宙/2026.10.03 录音/tomoko.logicx` 1.8G（2026-10-23）——Audio Files 内 20+ 对文件**字节尺寸完全一致**（如 `2 tomoko_钢琴.wav` 67,152,278B ×2、`tomato_piano.wav` 69,221,720B ×2）→ 高度疑似同一工程的两个拷贝。
3. **超长12.logicx 双份**：Music 2.2G（2026-10-03）vs 2026.10.03 录音 3.7G（2026-10-23）。`Wind Between The Chords` 系列 9 对，其中 `合并.wav` 180,979,666B×2、`合并_吉他_其他.wav` 206,297,600B×2 等 4 对**完全一致**，其余差 4~112KB（分轨微调版）→ 一份是另一份的演进版。
4. **大切口三件套**：`Music/Logic/大切口.logicx` 701M vs `2026.10.03 录音/大切口.logicx` 1.5G（`4大切口_*` 7 对尺寸一致/近一致）+ `大切口调整速度.logicx` 93M；且 Desktop/大切口.wav 与 大切口调整速度.logicx 内同名 wav **完全同字节**（96,305,290B）。
5. **张瀚_001~010.wav 三代三份 ≈3.1G**：Desktop/张瀚 101M×10（2026-06-24）+ memory0 2.logicx 内 105.6M×10（2026-06-24）+ 2026.10.03 录音/memory.logicx 内 110M×10（2026-12-04，最大最新）；Downloads 顶层另有 10 个 0B 同名残废文件。
6. **memory.logicx 双份**：`Desktop/2026_副本/memory.logicx` 1.0G（2026-07-25）vs `2026.10.03 录音/memory.logicx` 2.8G（2026-10-03）——`音频 16 #01.wav` 74,126,196/74,126,188B 等 10+ 对近一致 → 副本是旧版。
7. **pgm/10 结局总是如此 ≈ 繁星/重新观察云的形状**：`版本1_*/版本2_*` 分轨几十对**完全同字节**（52,984,188B）→ 疑似整工程拷贝，一边 2.0G 一边 1.9G；同系列分轨还近似存在于 pgm/13(2.5G)、pgm/11(1.4G)、繁星/仇恨之轮(3.1G)。
8. **跨工程拷贝的同一文件**：`Output 1-2 guitar MMM .wav` 245,965,022B **×3 完全同字节**（pgm/10、pgm/7、pgm/8，各 2025-08-10）→ 直接可省 ~0.47G；`Classic Bass Pt1/Pt2_consolidated.caf`（269M+192M）在 pgm/2 工程内嵌一份 = Logic Pro Library 正本的拷贝。
9. **pgm 工程与 Downloads 旧工程互为版本**：pgm/1 沙丘 2 ≈ Downloads/沙丘（`切开的节奏混响#01.wav` 62,809,394B ×2 完全一致、`后摇2019贝斯#02` 等近一致）；pgm/2 执念 2 ≈ Downloads/执念（`音频 2#14.wav` 36,248,675B ×2 完全一致）。
10. **同名 zip 双版本**：`超长12.zip` Music 1.7G(2026-06-04, 1,782,820,636B) vs Desktop 分轨 1.9G(2026-10-16, 1,947,349,192B)——不是同一文件，是新旧两版，都属打包残留。
11. **录音分轨双份打包**：`2026.10.03 录音分轨/` 3 个 zip（tomoko 606M+超长12 1.8G+大切口 568M=2.97G）与 `录音分轨_邮件分段/` 同 4 曲重组分段 3.97G —— 同一套材料的两种寄送形态（send_email.py/邮件正文/重组说明都在），确认邮件已发出后**两处共 ~7G 可清**。
12. ⚠️ **同字节 ≠ 重复的坑**：260626 的 14×aif（各 711,785,876B）与 Desktop/超长12 的 42×wav（各 278,759,18x B）是**同长多轨录音**，内容不同，勿当重复删。

## B3. 超过 1 年未动（mtime+365d，maxdepth≤2，取顶层条目）

| 目录 | 条目（大小 | 日期） | 小计 |
|---|---|---|
| Desktop | 后摇原理11.6.pptx 10M\|2025-11-07；副本一个人的宇宙通道单.docx 104K\|2025-12-19；**繁星·旷野·暹罗猫 5.0G\|2025-11-30**（含工程集合 5.0G）；**pgm/9 1.9G、pgm/11 1.4G、pgm/13 2.5G、pgm/1 1.5G、pgm/10 2.0G**（均 2025-12-09~19） | ≈14.3G |
| Music | Logic/乌兰巴托 151M\|2025-06-22；敕勒歌 163M\|2025-03-03；新专辑钢琴 46M；肥肠面 300M\|2025-07-05；冒烤鸭 550M\|2025-07-05；项目 1 232M\|2025-10-11；pgm.logicx 296M\|2024-11-11；未命名×2 0B；Bounces 0B | ≈1.7G |
| Downloads | **完美非弹性碰撞 448M\|2024-11-26；沙丘 773M\|2025-04-07；再见金黄色的树林2 1.7G\|2024-10-30；卷发小马 240M\|2024-11-14；雨后初雪点地2023 2 208M\|2024-11-11；敕勒歌 899M\|2024-09-02；执念 525M\|2025-04-07；break off 884M\|2024-11-19；乌兰巴托的夜 437M\|2024-10-21；温州面馆 520M\|2024-11-19**；M-AIR-Edit.app 13M\|2017；IMG_1073 1.9M\|2024-12-08；回忆.pdf；png ×2 | ≈5.9G |
| Documents | Kemper Amps 69M\|2025-11-30；RipX 812K；QMacro；.beacon | ≈70M |

**合计 ≈22G 超 1 年未动**。注意：pgm 5 首与 繁星 属专辑工程集（父目录 2026-11 仍活跃），归档需 owner 裁决；Downloads 的 10 个旧工程与 pgm 存在版本继承关系（B2-9），若 pgm 为正本，**这 10 个 ≈5.9G 是最大一块"确认后即可归档"的候选**。

## B4. .logicx 工程逐个拆包（52 个，不含 Logic 自带模板；单位 du -sh）

| 总量 | Audio Files | Freeze/Bounce/Movie | 工程 |
|---|---|---|---|
| 19G | 19G | Movie 0B | `~/Music/Logic/全长.logicx` ⭐ |
| 3.7G | 3.7G | — | `~/Downloads/一个人的宇宙/2026.10.03 录音/超长12.logicx` |
| 3.1G | 3.1G | — | `~/Desktop/繁星·旷野·暹罗猫/工程集合/仇恨之轮.logicx` |
| 2.8G | 2.8G | — | `~/Downloads/一个人的宇宙/2026.10.03 录音/memory.logicx` |
| 2.5G | 2.4G | — | `~/Desktop/pgm/13 填平命运的湖泊.logicx` |
| 2.2G | 2.2G | — | `~/Music/Logic/超长12.logicx` |
| 2.2G | 2.1G | Freeze 0B | `~/Desktop/pgm/6 为了没有眼泪的明天.logicx` |
| 2.0G | 2.0G | — | `~/Desktop/pgm/10 结局总是如此.logicx` |
| 1.9G | 1.8G | — | `~/Desktop/pgm/9 坠入行星轨道.logicx` |
| 1.9G | 1.8G | — | `~/Desktop/繁星·旷野·暹罗猫/工程集合/重新观察云的形状.logicx` |
| 1.8G | 1.8G | — | `~/Downloads/一个人的宇宙/2026.10.03 录音/tomoko.logicx` |
| 1.7G | 1.2G | Freeze 0B | `~/Desktop/pgm/2 执念 2.logicx` |
| 1.7G | 0B* | — | `~/Downloads/再见 ，金黄色的树林 2.logicx`（*媒体在 Samples 等非 Audio Files 子目录） |
| 1.6G | 1.6G | — | `~/Music/Logic/tomoko.logicx` |
| 1.5G | 1.4G | — | `~/Downloads/一个人的宇宙/2026.10.03 录音/大切口.logicx` |
| 1.5G | 1.3G | Freeze 0B | `~/Desktop/pgm/1 沙丘 2.logicx` |
| 1.4G | 1.4G | Freeze 0B | `~/Desktop/pgm/11 夙愿.logicx` |
| 1.4G | 1.4G | Freeze 0B | `~/Downloads/memory0 2.logicx` |
| 1.2G ×4 | ~1.2G | — | `pgm/8 就像雨消失在水中`、`pgm/7 一小块凝固的时间`、`pgm/12 繁星是延迟的礼物`、`pgm/4 从大海(986M)` |
| 1.0G | 1.0G | — | `2026.10.03 录音/…` 同系列：`一个人的宇宙 日出东方.logicx`；`Desktop/2026_副本/memory.logicx` |
| 976M | 908M | — | `~/Music/Logic/雨后初雪点地2026.logicx` |
| 942M | 935M | — | `~/Music/Logic/迪斯科.logicx` |
| 925M | 912M | Freeze 0B | `~/Desktop/pgm/5 人类的赞歌.logicx` |
| 899M | 543M | Freeze 0B | `~/Downloads/敕勒歌.logicx` |
| 884M | 847M | Movie 0B | `~/Downloads/break off（寸止）.logicx` |
| 782M | 670M | Freeze 0B | `~/Desktop/pgm/3 雨后初雪点地2023.logicx` |
| 773M | 622M | Freeze 0B | `~/Downloads/沙丘.logicx` |
| 753M | 751M | — | `~/Music/Logic/科幻后摇.logicx` |
| 701M | 698M | — | `~/Music/Logic/大切口.logicx` |
| 550M | 538M | — | `~/Music/Logic/冒烤鸭.logicx` |
| 525M | 491M | Freeze 0B | `~/Downloads/执念.logicx` |
| 520M | 504M | — | `~/Downloads/温州面馆.logicx` |
| 448M | 432M | — | `~/Downloads/完美非弹性碰撞.logicx` |
| 437M | 325M | Freeze 0B | `~/Downloads/乌兰巴托的夜.logicx` |
| 300M | 296M | Movie 0B | `~/Music/Logic/肥肠面.logicx` |
| 296M | 296M | — | `~/Music/Logic/pgm.logicx` |
| 240M | 236M | — | `~/Downloads/卷发小马.logicx` |
| 232M | 231M | — | `~/Music/Logic/项目 1.logicx` |
| 208M | 160M | Freeze 0B | `~/Downloads/雨后初雪点地2023 2.logicx` |
| 203M | 202M | — | `~/Music/Logic/项目.logicx` |
| 163M | 160M | — | `~/Music/Logic/敕勒歌.logicx` |
| 151M | 147M | — | `~/Music/Logic/乌兰巴托.logicx` |
| 93M | 92M | — | `~/Music/Logic/大切口调整速度.logicx` |
| 46M | 45M | — | `~/Music/Logic/新专辑钢琴.logicx` |
| 1.2M | 0B | — | `繁星/工程集合/事已至此.logicx`（软乐器工程） |
| 0B | — | — | `Music/Logic/未命名.logicx`、`未命名 1.logicx`（空壳可删） |

**Alternatives/Undo 体积普遍 1~40M**（实测：全长 27M/Undo 22M、超长12 7.2M、再见金黄 1.7M、沙丘 42M、乌兰巴托的夜 109M、敕勒歌 138M、break off 36M）——Undo 数据不是瘦身重点。**全部工程 Freeze/Bounces 均为 0B**，无冻结文件可清。

**瘦身潜力排序（需 Logic 内操作或 owner 裁决）**：
1. 全长.logicx：Audio Files 19G/仅 53 文件，内含 4 份完全同字节 1.46G take + 2 份近同名 → Logic 内「清理未使用/选段」+人工比对可回收 **~4.4-5.9G**；
2. tomoko/超长12/大切口/memory 的「Music/Logic vs 2026.10.03 录音」双份 + 2026_副本旧 memory + memory0 2 → **确认正本后可归档 ~5-7G**；
3. pgm/10 ≈ 繁星/重新观察云的形状 整工程拷贝 → **~1.9G**；pgm 各工程间互拷的分轨（版本1/2_*、Output guitar MMM ×3 等）→ **~1-2G**；
4. Downloads 10 个 2024-2025 旧工程（pgm 有继承版）→ **~5.9G**。

## B5. 「一个人的宇宙」两个大文件夹判断

| | `~/Downloads/一个人的宇宙` | `~/Downloads/260626一个人的宇宙` |
|---|---|---|
| 体积（两遍一致） | 11G / 11,380,624KB | 10G / 10,743,688KB |
| 结构 | 2 个子目录：`2026.10.03 录音` 9.8G（超长12/tomoko/大切口/memory **4 个 .logicx 工程包**）+ `一个人的宇宙 国风 日出东方` 1.0G（日出东方.logicx） | Logic **文件夹式工程**（含 `.musicapps-project-folder` 标记）：`Audio Files/` 9.3G + `R_20260626-200258.wav` 989M |
| 文件数 | 1118 文件 / 95 目录 | **17 文件 / 2 目录** |
| 日期 | 2026-04 ~ 2026-12（顶层 2026-10-23） | 全部 2026-06-26（顶层 .DS_Store 2026-11-05） |
| 内容形态 | 多首曲子的编辑工程（Audio Files 内 分轨/take/张瀚人声等） | 单场 14 轨同长原始录音（BASS/EGL/FT/HH/KI/KO/OL/OR/PGL/SB/ST/T1/T2/VOC#01.aif，各 679M）+ 一条 989M 整场 wav |

**判断：不是同一素材的新旧两版**。命名体系（工程名 vs 乐器轨名）、日期（10 月工程 vs 6-26 单场）、粒度（1118 文件工程包 vs 17 文件原始录音）全部不同。唯一不能排除的是 6-26 那场录音后来被导入 10 月的工程使用（未做音频级比对，**待复核**：建议在 Logic 里检查工程引用，或抽 R_20260626-200258.wav 与 2026.10.03 工程内音频算 md5）。若确认无引用，260626 整包 10G 可原样归档外移。

## C. Windows G 盘

存在：`G:\`，Used 175,834,214,400B（163.7 GiB），Free **38,915,194,880B（36.2 GiB）**；df 口径 201G 总量 / 已用 164G / 可用 37G（82%）。→ 作为 Air 素材的归档目的地**空间偏紧**（B2/B4 潜在迁移量 ~20G+，装得下但会挤到 ~80%+），建议清理后再迁或分批。

## 原始数据索引（`.longtask/tmp/air_scan2_raw/`）
p1 用户缓存 / p2 系统日志 / p3 开发缓存 / p4 安装包+iOS+Mail / p5 大文件 / p6 Downloads zip / p7~p10 四目录 B1 / p11 大文件清单(994 行) / p12+p12b logicx 拆包(52) / p13a+p13b 两宇宙 / p14 超1年 / rA~rG 第二遍复核 / dup_analysis.txt 重复分析全量(125 组) / airrun.sh 扫描脚本。
