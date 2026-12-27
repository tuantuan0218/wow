#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""air_state_poll.py — 艾尔现场一眼看：chatlog 是否生成 + App agent 进度摘要。只读。"""
import sys
sys.path.insert(0, r'D:\tdsh\wow\tools')
from air_ssh import run  # noqa: E402

REMOTE = r'''
export PATH=$HOME/.local/bin:$PATH
L="/Applications/World of Warcraft/_forever_/Logs/WoWChatLog.txt"
if [ -f "$L" ]; then echo "CHATLOG: YES $(wc -c < "$L" | tr -d ' ')B"; tail -c 200 "$L" | tr -d '\r'; echo; else echo "CHATLOG: NO"; fi
node ~/tools/cdp/cdp_eval.js "var t=document.body.innerText; var m=t.match(/用时 [0-9]+分[0-9]+秒/); var s=t.match(/([0-9]+) 轮 ([0-9]+) 步/); var k=t.lastIndexOf('操作电脑'); var r=t.match(/正在重试模型请求（[0-9]+\/∞）/); JSON.stringify({time:m&&m[0],steps:s&&s[0],retry:r&&r[0],tail:t.slice(Math.max(0,k-160),k+60).replace(/\n+/g,' | ')})"
'''


def main():
    rc, out, err = run(REMOTE, timeout=120)
    print(out.strip() or err.strip())
    return 0 if rc == 0 else 2


if __name__ == '__main__':
    sys.exit(main())
