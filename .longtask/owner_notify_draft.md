# 艾尔清理通知草稿（六桶 ALL_PASS 后发 owner）

> 触发条件：verify_buckets.py 输出 ALL_PASS ✅（六桶字节/sha/静态/tar 四重全过）。
> 未触发前本草稿不发送。

## 通知正文（模板）
艾尔（MacBookAir10,1）外补备份已全部落 J:\AirBackup\b20261223 并通过验收：

- 六桶齐：b0 misc / b1 一个人的宇宙 / b2 Music+Logic / b3 Desktop余 / b4 pgm / b5 downloads余
- 验收报告：J:\AirBackup\b20261223\VERIFY_REPORT.md（字节/sha256/tar 全读四重全过）
- 总量 ≈ 41GB；验收时间：<时间戳>；执行会话：wow 主线 π-B

可以清理艾尔了。建议清理顺序：
1. 先清大头：~/Music/Logic(18G)、Desktop(33G)、Downloads/一个人的宇宙(9.8G)
2. Documents/Pictures/Movies 次之
3. ~/.air_backup_staging 内 staging 与 .done 清单最后清（留 24h 反悔期）
4. 清理后我们可做一次空桶复扫（verify_buckets 会报缺失=预期）

注意事项：
- 260626.tar.gz 双失件仍在重建等待（明文音频），与本次清理无关，勿混。
- 艾尔侧 WoW 线等你登录解锁（VNC 192.168.1.12:5900 自输密码）后继续。

## 发送渠道
Orca mail → owner（或聊天直接贴）。
