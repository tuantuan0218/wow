# 启用 AutoGrind60（备份先）
cp '/Applications/World of Warcraft/_forever_/WTF/Account/155878451#2/95/Gpt-Skydive/AddOns.txt' '/Applications/World of Warcraft/_forever_/WTF/Account/155878451#2/95/Gpt-Skydive/AddOns.txt.bak-agr'
sed -i '' 's/AutoGrind60: disabled/AutoGrind60: enabled/' '/Applications/World of Warcraft/_forever_/WTF/Account/155878451#2/95/Gpt-Skydive/AddOns.txt'
echo ===AFTER===
cat '/Applications/World of Warcraft/_forever_/WTF/Account/155878451#2/95/Gpt-Skydive/AddOns.txt'
