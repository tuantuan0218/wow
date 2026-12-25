#!/bin/bash
# try_hint_variants.sh — kl + 全/半角分号+引号组合穷举（本地 authonly）
exec > /Users/zhaozicheng/try_hint.log 2>&1
seps=(';' '；' '﹔')
quotes=("'" '’' '＇' '‘' '"')
for s in "${seps[@]}"; do
  for q in "${quotes[@]}"; do
    pw="kl$s$q"
    sudo dscl . -authonly zhaozicheng "$pw" >/dev/null 2>&1
    rc=$?
    echo "rc=$rc pw=[$pw]"
    if [ $rc -eq 0 ]; then echo "HIT: [$pw]"; exit 0; fi
  done
done
echo "no hit"
