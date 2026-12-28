echo ===TOC===
cat '/Applications/World of Warcraft/_forever_/Interface/AddOns/AutoGrind60/AutoGrind60.toc'
echo ===LOAD_SECTION===
grep -n -B3 -A35 'SetScript("OnLoad"' '/Applications/World of Warcraft/_forever_/Interface/AddOns/AutoGrind60/AutoGrind60.lua' | head -50
echo ===ENABLED_INIT===
grep -n 'enabled\s*=' '/Applications/World of Warcraft/_forever_/Interface/AddOns/AutoGrind60/AutoGrind60.lua' | head -10
