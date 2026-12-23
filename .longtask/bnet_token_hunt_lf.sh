echo ===KILL_SPIN_SETUPS===
sudo -n pkill -9 -f 'Battle.net-Setup' 2>/dev/null; echo "rc=$?"
sleep 1
ps aux | grep 'Battle.net-Setup' | grep -v grep | wc -l
echo ===AGENT_OPEN_FILES===
sudo -n lsof -p 1871 2>/dev/null | grep -vE 'TYPE|REG.*/usr/lib|/System|dyld|\.dylib' | awk '{print $NF}' | sort -u | grep -vE '^$' | head -40
echo ===AGENT_FILES===
sudo -n find /Users/Shared/Battle.net/Agent -maxdepth 2 -type f 2>/dev/null | head -30
echo ===PRODUCT_DB_STRINGS===
sudo -n strings /Users/Shared/Battle.net/Agent/product.db 2>/dev/null | grep -E '^[0-9]{10,25}$' | head -10
echo ===AGENT_DAT_DIR===
sudo -n ls -la /Users/Shared/Battle.net/Agent/ 2>/dev/null | head -15
echo ===TOKEN_GREP===
sudo -n grep -rhoE '[0-9]{17,22}' /Users/Shared/Battle.net/Agent/Agent.dat /Users/Shared/Battle.net/Agent/*.info 2>/dev/null | sort -u | head
echo ===AGENT_BIN_STRINGS===
sudo -n strings /Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent 2>/dev/null | grep -iE '^authorization|authorization[_-]|x-?auth|session[_-]?token' | sort -u | head -12
echo ===DONE===
