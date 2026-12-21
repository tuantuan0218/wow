#!/bin/bash
set -x
BIN=/tmp/bnet_setup/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup
strings -a "$BIN" | grep -oE 'https?://[a-zA-Z0-9./_%?=&-]+' | sort -u | head -40
echo '=== flag-like args ==='
strings -a "$BIN" | grep -E '\-\-(install|lang|path|silent|agree|accept|auto)' | head -20
echo '=== zip/app name hints ==='
strings -a "$BIN" | grep -iE 'battlenet.*\.(zip|pkg|dmg)|/Applications' | head -10
