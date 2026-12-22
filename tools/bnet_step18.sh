#!/bin/bash
# bnet_step18.sh — agent product/cdn config
B=http://blzdist-phx.necdn.leihuo.netease.com/tpr/bnt001/config
PC=bf4bddf3db7a5e2eb9f36b9304b47816
CC=9710d23d3e98a0472b78f7639f2da290
echo "== product config =="
curl -sS --max-time 15 -o /tmp/agent_pc.txt -w 'HTTP:%{http_code} size:%{size_download}\n' "$B/$PC" 2>&1
head -c 1500 /tmp/agent_pc.txt; echo; echo "..."
echo "== cdn config =="
curl -sS --max-time 15 -o /tmp/agent_cc.txt -w 'HTTP:%{http_code} size:%{size_download}\n' "$B/$CC" 2>&1
head -c 800 /tmp/agent_cc.txt; echo
