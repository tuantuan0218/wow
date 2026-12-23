echo "==VD_ERR=="
cat /tmp/vdisplay.err 2>/dev/null | tail -5
cat /tmp/vdisplay.out 2>/dev/null | tail -3
ls -la /tmp/vdisplay 2>/dev/null
launchctl print gui/501/com.local.vdisplay 2>&1 | grep -E "state|pid|last exit" | head -5
echo "==AGENT_CONN=="
lsof -a -p 1341 -i 2>/dev/null | head -10
echo "==OPS_LOG=="
tail -25 "/Users/Shared/Battle.net/Agent/Agent.9922/Logs/Operations-20261223T002729.log" 2>/dev/null
echo "==NGDP_LOG=="
tail -15 "/Users/Shared/Battle.net/Agent/Agent.9922/Logs/AgentNGDP-20261223T002729.log" 2>/dev/null
echo "==BC_LOG=="
tail -10 "/Users/Shared/Battle.net/Agent/Agent.9922/Logs/bc-20261223T002729.log" 2>/dev/null
