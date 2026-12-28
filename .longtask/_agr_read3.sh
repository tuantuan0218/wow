echo ===TOC_WITH_TAG===
cat -A '/Applications/World of Warcraft/_forever_/Interface/AddOns/AutoGrind60/AutoGrind60.toc' | head -10
echo ===INTERFACES_TXT===
cat '/Applications/World of Warcraft/_forever_/WTF/Account/155878451#2/95/Gpt-Skydive/AddOns.txt' | cat -A | head -15
echo ===GAMEVERSION===
ls '/Applications/World of Warcraft/_forever_/World of Warcraft.app/Contents/MacOS/'
defaults read '/Applications/World of Warcraft/_forever_/World of Warcraft.app/Contents/Info.plist' CFBundleShortVersionString 2>/dev/null
