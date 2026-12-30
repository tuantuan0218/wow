# -*- coding: utf-8 -*-
"""_vision_read2.py — 直连 /v1/chat/completions group/fastest-first 读图，带重试。
用法: python _vision_read2.py <img> [prompt] [maxtries]
上一会话实录：同请求反复出现 502/裸挂/content=null（上游抽卡），必须重试循环；
finish_reason=length 是 max_tokens 不够，不是模型不会。"""
import base64, json, os, sys, time, urllib.request, urllib.error

img_path = sys.argv[1]
prompt = sys.argv[2] if len(sys.argv) > 2 else (
    "这是屏幕截图。请转写所有可见文字，并描述界面状态。")
max_tries = int(sys.argv[3]) if len(sys.argv) > 3 else 4

KEY = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        '.longtask', '_magpie_key.txt')).read().strip()

ext = os.path.splitext(img_path)[1].lower().lstrip('.')
mime = {'jpg': 'jpeg', 'jpeg': 'jpeg', 'png': 'png', 'gif': 'gif', 'webp': 'webp'}.get(ext, 'png')
b64 = base64.b64encode(open(img_path, 'rb').read()).decode()

BAD_MARKS = ('base64', 'text-only', '无法读取', '不可读', '无法查看', '未读取',
             'not readable', "can't see", 'cannot see', '无法看到', '没有收到')

def is_bad(text):
    t = text.lower()
    return any(m.lower() in t for m in BAD_MARKS)

VSION_MODEL = "auto/qwen3.8-27b-free"  # 2026-12-29 实证：稳定识图；group/fastest-first 抽卡严重（多半假回答/超时）

for i in range(max_tries):
    body = {
        "model": VSION_MODEL,
        "max_tokens": 3000,
        "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": "data:image/%s;base64,%s" % (mime, b64)}},
            {"type": "text", "text": prompt}]}],
    }
    req = urllib.request.Request(
        "http://192.168.1.3:3425/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + KEY,
                 "Content-Type": "application/json"})
    try:
        raw = urllib.request.urlopen(req, timeout=180).read().decode()
        d = json.loads(raw)
        choice = d.get("choices", [{}])[0]
        msg = choice.get("message", {})
        text = msg.get("content") or ""
        fr = choice.get("finish_reason")
        if not text and fr == "length":
            print("try %d: finish=length content空, max_tokens 不够" % i)
            continue
        if not text:
            print("try %d: content=null finish=%s" % (i, fr))
            continue
        if is_bad(text):
            print("try %d: 上游不能识图(假回答), 抽卡重试" % i)
            continue
        print(text)
        sys.exit(0)
    except Exception as e:
        print("try %d ERR: %s" % (i, str(e)[:150]))
    time.sleep(2)
print("ALL %d tries failed" % max_tries)
sys.exit(1)
