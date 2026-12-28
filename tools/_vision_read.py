# -*- coding: utf-8 -*-
"""用 magpie vision MCP (analyze_image) 读一张图。用法: python _vision_read.py <img> [prompt]"""
import base64, json, os, sys, urllib.request

img_path = sys.argv[1]
prompt = sys.argv[2] if len(sys.argv) > 2 else (
    "这是一个屏幕截图。请描述:1)当前在哪个界面 2)可见的大按钮及文字 3)值得注意的状态。")

ext = os.path.splitext(img_path)[1].lower().lstrip('.')
mime = {'jpg': 'jpeg', 'jpeg': 'jpeg', 'png': 'png', 'gif': 'gif', 'webp': 'webp'}.get(ext, 'png')
b64 = base64.b64encode(open(img_path, 'rb').read()).decode()

body = {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
    "name": "analyze_image",
    "arguments": {"image": "data:image/%s;base64,%s" % (mime, b64), "prompt": prompt}}}

req = urllib.request.Request(
    "http://192.168.1.3:3425/mcp/magpie/vision",
    data=json.dumps(body).encode(),
    headers={"Authorization": "Bearer " + os.environ["MAGPIE_API_KEY"],
             "Content-Type": "application/json",
             "Accept": "application/json, text/event-stream"})
raw = urllib.request.urlopen(req, timeout=180).read().decode()
try:
    d = json.loads(raw)
    print(d["result"]["content"][0]["text"])
except Exception:
    print("RAW:", raw[:1000])
