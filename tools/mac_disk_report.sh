#!/bin/bash
# Mac 磁盘盘点脚本（SSH 远端执行，输出到 /tmp/disk_report.txt）
OUT=/tmp/disk_report.txt
exec > "$OUT" 2>&1
echo "===== $(date) ====="
echo "### 0. 身份确认"
hostname; whoami
echo
echo "### 1. APFS 容器与卷"
df -h / /System/Volumes/Data
diskutil info / | grep -E "Volume Name|Container Total Space|Container Free Space|Volume Used Space"
echo
echo "### 2. 顶层占用"
du -xsh /Applications /Library /private /Users /opt /usr/local 2>/dev/null
echo
echo "### 3. 用户目录细分"
du -xsh /Users/zhaozicheng/* /Users/zhaozicheng/.[a-z]* 2>/dev/null | sort -rh | head -30
echo
echo "### 4. Library 大头"
du -xsh /Users/zhaozicheng/Library/* 2>/dev/null | sort -rh | head -15
echo
echo "### 5. Application Support 大头"
du -xsh "/Users/zhaozicheng/Library/Application Support"/* 2>/dev/null | sort -rh | head -15
echo
echo "### 6. 桌面清单"
ls -la /Users/zhaozicheng/Desktop
echo
echo "### 7. Music 细分"
du -xsh /Users/zhaozicheng/Music/* 2>/dev/null | sort -rh | head -12
echo
echo "### 8. Downloads 细分"
du -xsh /Users/zhaozicheng/Downloads/* 2>/dev/null | sort -rh | head -20
echo
echo "### 9. .omp 是什么"
ls -la /Users/zhaozicheng/.omp 2>/dev/null | head -15
du -xsh /Users/zhaozicheng/.omp/* 2>/dev/null | sort -rh | head -10
echo
echo "### 10. 大文件 >1G"
find /Users /Applications -xdev -type f -size +1G 2>/dev/null | while read -r f; do du -h "$f"; done | sort -rh | head -30
echo
echo "### 11. 应用占用"
du -xsh /Applications/*.app /Applications/*/*.app 2>/dev/null | sort -rh | head -20
echo
echo "### 12. 缓存/备份/废纸篓/战网"
du -xsh /Users/zhaozicheng/Library/Caches /Library/Caches /Users/zhaozicheng/.Trash "/Users/zhaozicheng/Library/Application Support/MobileSync/Backup" /Users/Shared/Battle.net 2>/dev/null
echo
echo "### 13. Caches 细分"
du -xsh /Users/zhaozicheng/Library/Caches/* 2>/dev/null | sort -rh | head -12
echo
echo "### 14. 系统侧大头"
du -xsh /private/var/folders /private/var/vm /Library/Developer /Library/Audio /Library/Updates 2>/dev/null
echo
echo "### 15. /opt /usr/local 细分（brew 等）"
du -xsh /opt/* /usr/local/* 2>/dev/null | sort -rh | head -12
echo
echo "### 16. 当前高占用进程"
ps aux | sort -k3 -rn | head -8
echo
echo "ALLDONE"
