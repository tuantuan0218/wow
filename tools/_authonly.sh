U=zhaozicheng
test_pw() {
  local dsc="$1"
  local out
  out=$(printf "%s" "$1" | sudo -n dscl . -authonly "$U" "$1" 2>&1)
  echo "pw=[$1] -> $out"
}
test_pw "kl;'"
test_pw 'kl;"'
test_pw 'kl'
test_pw "1234"
test_pw "123456"
test_pw "000000"