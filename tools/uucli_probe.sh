#!/bin/bash
set -x
U='/Applications/UURemote.app/Contents/Helpers/uuyc-cli'
"$U" --help 2>&1 | head -50
echo '=== device/assist sub'
"$U" device --help 2>&1 | head -20
"$U" assist --help 2>&1 | head -20
echo '=== assist status ==='
"$U" assist status 2>&1 | head -10
