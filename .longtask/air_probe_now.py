# 艾尔只读状态巡检（恢复现场用）：不注入按键、不改网络，仅 SSH 只读命令
import sys
sys.path.insert(0, r'D:\tdsh\wow\tools')
import air_ssh

REMOTE = r'''
date
uptime
echo "--- procs ---"
ps -axo pid,etime,comm | grep -i -E 'wow|World of Warcraft|harness|DeepSeek' | grep -v grep | head -15
D="/Applications/World of Warcraft/_forever_"
echo "--- Logs ---"
ls -la "$D/Logs" 2>&1 | head -20
echo "--- sizes ---"
wc -c "$D/Logs/General.log" "$D/Logs/WoWChatLog.txt" 2>&1
echo "--- General.log tail ---"
tail -c 800 "$D/Logs/General.log" 2>/dev/null | tr -d '\0' | tail -8
echo "--- WoWChatLog tail ---"
tail -c 1200 "$D/Logs/WoWChatLog.txt" 2>/dev/null | tr -d '\0' | tail -12
echo "--- SavedVariables ---"
ls -la "$D/WTF/Account/155878451#2/SavedVariables/" 2>&1 | grep -i -E 'AutoGrind|AGPos|total' | head
'''

if __name__ == '__main__':
    rc, out, err = air_ssh.run(REMOTE, timeout=120)
    print('RC=', rc)
    print(out)
    if err.strip():
        print('STDERR:', err[:500])
