#!/bin/zsh
# deploy_mcp.zsh — 注入 MCP server (osascript uia 代理) 到 ZCode 用户配置并重启 ZCode
C=/Users/zhaozicheng/.zcode/cli/config.json
cp "$C" "$C.bak-uia-$(date +%H%M%S)"
python3 - <<'PYEOF'
import json
p = "/Users/zhaozicheng/.zcode/cli/config.json"
cfg = json.load(open(p))
cfg.setdefault("mcp", {})
cfg["mcp"].setdefault("servers", {})
cfg["mcp"]["servers"]["uia"] = {
    "command": "/bin/zsh",
    "args": ["-c", "while true; do /usr/bin/osascript /Users/zhaozicheng/uia_agent.applescript; sleep 1; done"]
}
json.dump(cfg, open(p, "w"), indent=2, ensure_ascii=False)
print("WROTE", json.dumps(cfg))
PYEOF
pkill -f "ZCode.app" 2>/dev/null
sleep 2
open -a /Applications/ZCode.app 2>&1
sleep 10
echo "=PROC"
pgrep -lf uia_agent | head -3
echo "=TEST"
echo esc > /tmp/uia.cmd
sleep 4
cat /tmp/uia.out 2>&1
