echo "=== ZCode cli log 最近动作 ==="
tail -c 200000 ~/.zcode/cli/log/zcode-2026-12-18.jsonl 2>/dev/null | grep -aoE "\"(msg|message|text)\":\"[^\"]{0,120}" | tail -12
echo "=== ZCode 主进程活着? ==="
pgrep -x ZCode | head -1
echo "=== 任务系统最近 sendPrompt ==="
grep -a "sendPrompt" ~/.zcode/v2/logs/2026-12-18.log 2>/dev/null | tail -3 | cut -c1-200