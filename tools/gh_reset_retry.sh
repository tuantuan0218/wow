#!/bin/bash
# gh_reset_retry.sh — 每5分钟重试触发 GitHub 密码重置邮件，成功即报
cd "$(dirname "$0")/../.longtask" || exit 1
while true; do
  sleep 300
  curl -s -m 30 --retry 2 -c gh_jar.txt https://github.com/password_reset -o gh_pr.html || continue
  TOK=$(grep -o 'name="authenticity_token" value="[^"]*"' gh_pr.html | head -1 | sed 's/.*value="//;s/"//')
  [ -z "$TOK" ] && continue
  CODE=$(curl -s -m 30 -b gh_jar.txt -d "authenticity_token=$TOK" -d "login=tuantuan0218" --data-urlencode "type=password" https://github.com/password_reset -o gh_pr2.html -w "%{http_code}")
  if [ "$CODE" = "200" ] && grep -q "email" gh_pr2.html; then
    echo "RESET_EMAIL_TRIGGERED $(date +%H:%M)"
  fi
done
