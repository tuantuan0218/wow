# 260626.tar.gz 误删重建 Runbook(短工会话 2026-12-22)
## 现状资产
- J:/AirBackup/260626.tar.gz.zk_partial_3p8G_old = **完整有效 gzip 前 3,801,481,216B**(zlib 全程验证)
- D:/tdsh/salvage_260626/tar_full_prefix.bin = 4,888,538,400B tar 明文(已解出)
- D:/tdsh/salvage_260626/files/ = 14 个完整小文件(AppleDouble/项目标记等)
- D:/tdsh/recover_260626.tar.gz = 被删件前 118MB(雕刻首簇 LCN 260,373,621)
- D:/tdsh/j_mft.bin / j_bitmap.bin / tail_matches.txt = 取证与候选(64,308)
## 缺口
gz[3,801,481,216 .. 8,572,761,508](4,771,280,292B)= tar[4,888,538,400B 起的尾部]:
BASS#01.aif 剩余 418,742,388B + 后续 entry(未知)+ tar EOF。
## 重建(唯一可靠路径)
1. owner 从录音笔 SD 卡 / DAW 工程(Audio Files/)取原始音频放入
   D:\tdsh\plaintext_wav\<tar 内相对路径>(至少含 BASS#01.aif 及其后的所有分轨)
2. python D:\tdsh\wow\tools\carve_stitch8_auto_260626.py
   (自动: 候选验证→顺读拼接→明文逐字节比对→sha256=6a26d344… 验收)
3. 通过后: 移入 J:/AirBackup/260626.tar.gz, 更新 MANIFEST.md, 写 zookeeper_note
## 已排除
- runlist 被清/VSS 无/$LogFile 回卷/USN 无覆盖/回收站无/快照无
- 盲雕刻: 64,308 候选全查, 长解码存活者均为其他已删 gz(纹理不符)
## 战网安装(并行)
- Mac Setup GUI 已就绪(--region=CN, geoip 已绕过, 代理通道已开):
  **在 Mac 屏幕点一次「安装」即可**; 或给 sshd 授辅助功能+屏幕录制权限后告知短工自动化
## Mac 侧已排查(17:2x 短工)
- ~/Music/Logic 工程清单已枚举: 无 260626 工程副本(大切口调整速度/敕勒歌/超长12 等 12 个)
- Logic SavedState/Containers/ApplicationSupport/iCloud(Mobile Documents)/Desktop/Documents/Music:
  均无 *260626*、无目标 aif/wav
- ~/Desktop/单子/*.wav 为另一工程
- 结论: Mac 本地无任何副本; 唯一来源=录音笔 SD 卡(R_ 命名)或 ZCode 云
