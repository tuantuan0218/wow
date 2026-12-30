# -*- coding: utf-8 -*-
"""vision_ask.py — 直连 group/fastest-first 识图 fallback（#15 实证配方，2026-12-30 转正）。

为什么: magpie vision MCP 当前"Image recognition is off"(未选识图模型),
tools/_vision_read.py 不可用 → 本脚本直连 magpie /v1/chat/completions 兜底。
用法: python tools/vision_ask.py <img> <prompt>   （重试3次, finish=length 视为失败）
返回: 打印模型文本; exit 0=拿到回答, 1=三次都失败。
"""
import base64, json, os, sys, time, urllib.request

MAGPIE = os.environ.get('MAGPIE_API_KEY', '')
assert MAGPIE, 'MAGPIE_API_KEY 缺失'

def ask(img, prompt, tries=3):
    b64 = base64.b64encode(open(img, 'rb').read()).decode()
    body = json.dumps({"model": "group/fastest-first", "max_tokens": 3000,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": "data:image/png;base64," + b64}}]}]}).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request("http://192.168.1.3:3425/v1/chat/completions",
                data=body, headers={"Authorization": "Bearer " + MAGPIE,
                                    "Content-Type": "application/json"})
            d = json.loads(urllib.request.urlopen(req, timeout=180).read().decode())
            ch = d["choices"][0]
            if ch.get("finish_reason") == "length":
                print("[len-trunc, try %d]" % i); time.sleep(2); continue
            txt = ch["message"].get("content") or ""
            if txt.strip():
                print(txt); return 0
        except Exception as e:
            print("[try %d err] %s" % (i, str(e)[:120])); time.sleep(3)
    return 1

if __name__ == "__main__":
    sys.exit(ask(sys.argv[1], sys.argv[2]))
