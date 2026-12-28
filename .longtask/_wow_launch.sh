# 重启 WoW（原命令行）
nohup '/Applications/World of Warcraft/_forever_/World of Warcraft.app/Contents/MacOS/World of Warcraft' -launcherlogin -uid wowf > /dev/null 2>&1 &
sleep 3
ps aux | grep 'World of Warcraft' | grep -v grep | head -2
echo LAUNCH_DONE
