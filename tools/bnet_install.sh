#!/bin/bash
# bnet_install.sh — 在艾尔上下载并启动 Battle.net 安装器
set -x
cd ~/Downloads || exit 1
URL1='https://downloader.battle.net/download/getInstallerForGame?os=mac&gameProgram=BATTLENET_APP&version=Live'
URL2='https://www.battle.net/download/getInstallerForGame?os=mac&gameProgram=BATTLENET_APP&version=Live'
try() {
  curl -sL --max-time 300 -o bn.bin -w "HTTP:%{http_code} SIZE:%{size_download}\n" "$1"
  file bn.bin
  head -c 200 bn.bin | strings | head -3
  case "$(file -b bn.bin)" in
    *Zip*|*zip*) echo GOT_ZIP; mv bn.bin bnet_setup.zip; return 0;;
    *"xar archive"*|*pkg*) echo GOT_PKG; mv bn.bin bnet_setup.pkg; return 0;;
    *"ISO 9660"*|*dmg*|*UDIF*) echo GOT_DMG; mv bn.bin bnet_setup.dmg; return 0;;
  esac
  return 1
}
try "$URL1" || try "$URL2" || { echo ALL_FAILED; exit 2; }
ls -lh ~/Downloads/bnet_setup.*
