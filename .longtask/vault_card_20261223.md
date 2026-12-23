# 艾尔备份复检（2026-12-23 22:0x）

> 来源：Windows 主线 D:\tdsh\wow（owner 令：「检查一下备份好了没有，我要去清理那台机器」）。
> 结论先行：**批次级备份全绿；260626 整包双失待重建；艾尔本体还有 ~61G 从未归档。**

## 已验证落地（J: 盘，今晚全量复检）

| 包 | 位置 | 验证 |
|---|---|---|
| 再见金黄色的树林2.tar.gz (1.77G) | J:\Apple Mac Air 的备份\工程批次1\ | sha256=91648d0c… + tar 全读 62 条 ✓ |
| 批次2_敕勒歌_breakoff_沙丘_执念_温州面馆.tar.gz (3.07G) | J:\AirBackup\ | tar 全读 1661 条（gzip CRC）✓；MANIFEST 原表 sha 漏一个 f 已修正 |
| 超长12分轨.tar.gz.stream (2.36G) | J:\Apple Mac Air 的备份\分轨\ | sha=5956237a… + tar 全读 90 条 ✓（= Desktop/超长12 的压缩包） |
| 大切口 / 科幻后摇 / 超长12 .zip.stream | J:\Apple Mac Air 的备份\zip残留\ | 边车 sha + zip CRC 全读（91/58/113 条）✓ |

任务书（艾尔 ~/air_backup_task.md）点名五项全部落地核对完毕。

## 事故件：260626.tar.gz（8.57G，sha=6a26d344…）
- **J: 上不存在**：12-22 04:33 被 Windows 侧 Remove-Item 误删（当时误以为还是 3.8G 旧断点）；
  艾尔原件此前已按铁律删除 → **双失**。
- 存活资产：zk_partial_3p8G_old（完整有效 gzip 前 3.8G）+ D:\tdsh\salvage_260626\
  （tar 前缀 4.89G、14 个完整小文件、39 条 entry 名单）+ j_mft.bin/j_bitmap/matches.txt。
- 已知内容（tar 前 5.3G）：R_20260626-200258.wav(1.04G) + HH/VOC/T2/EGL/KO/BASS 六分轨
  各 711,785,876B；尾部还有 ~5.7G 未知 entry。
- **重建只差明文音频**（任一原文 wav/aif）：录音笔 SD 卡 / ZCode 云（Pro 侧已排除）→
  放 D:\tdsh\plaintext_wav\ → `python D:\tdsh\wow\tools\carve_stitch8_auto_260626.py`
  全自动重建 → sha256=6a26d344… 复验 → 移回 J:\AirBackup\260626.tar.gz。
- 值守 shortwork_watch / tail_autovet 已死（sw_status 停 12-23 18:03）——卡明文，重启无意义。

## 清理艾尔前的缺口（未归档，需 owner 决断）
- Downloads/一个人的宇宙（2026.10.03 录音工程：memory + 大切口 + 国风日出东方）**9.8G**
- ~/Music/Logic 全目录 **18G**（约 20 个 .logicx）
- Desktop **33G**（pgm 20G、繁星·旷野·暹罗猫 5G、张瀚 1.3G、2026_副本 1.4G、单子 439M）
- 次要：Documents 70M / Pictures 70M / Movies 462M
- Downloads 里的 .logicx 源件（批次1/2 原件）仍在艾尔，J: 已有副本，可随清理丢失。

## 其它
- J:\AirBackup\超长12_目录.tar.gz（11MB 截断残段）、两个空占位目录（260626一个人的宇宙 /
  工程批次2）：非数据损失，可清。
- gist win 字段还压着一张 owner 卡（艾尔 GitHub 登录配置，派给 Mac 侧）未回。
- wow 仓已收编战网线遗留工作树（commit 11b194e）并推送；本卡同步入第二大脑仓。
