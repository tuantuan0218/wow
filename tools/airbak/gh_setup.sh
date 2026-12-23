#!/bin/sh
# gh_setup.sh — 艾尔 gh 离线安装 + token 登录 + git 配置（owner 项目卡对齐版）
L=/tmp/gh_setup.log
{
echo "start $(date)"
cd /Users/zhaozicheng/.air_backup_staging || { echo "NO_STAGING"; exit 1; }
ls -la gh.zip
unzip -o gh.zip
echo "unzip rc=$?"
sudo -n mkdir -p /usr/local/bin
sudo -n mv -f gh_2.108.0_macOS_arm64/bin/gh /usr/local/bin/gh
echo "mv rc=$?"
/usr/local/bin/gh --version
/usr/local/bin/gh auth login --with-token < /Users/zhaozicheng/.air_backup_staging/gh_token
echo "login rc=$?"
/usr/local/bin/gh auth setup-git
/usr/local/bin/gh api user -q .login
echo "user_rc=$?"
git config --global user.name zhaozicheng
git config --global user.email zhaozicheng@users.noreply.github.com
/usr/local/bin/gh auth status
rm -f /Users/zhaozicheng/.air_backup_staging/gh_token
echo "done $(date)"
} >> $L 2>&1
