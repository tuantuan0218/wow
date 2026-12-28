grep -n -B2 -A25 'SLASH_AGRIND601' '/Applications/World of Warcraft/_forever_/Interface/AddOns/AutoGrind60/AutoGrind60.lua' | head -50
echo ===LOADBODY===
grep -n -A 30 'PLAYER_LOGIN\|PLAYER_ENTERING_WORLD\|OnLoad\|C_Timer.After' '/Applications/World of Warcraft/_forever_/Interface/AddOns/AutoGrind60/AutoGrind60.lua' | head -60
