#!/usr/bin/env python3
"""mihomo 节点全量测速 + 自动切换可用节点 + OpenAI 连通回测"""
import json, urllib.request, urllib.parse

BASE = "http://127.0.0.1:9090"
GROUP = "三毛机场"

def api(path, method="GET", body=None):
    req = urllib.request.Request(BASE + path, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
        req.data = json.dumps(body).encode()
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)

def delay(node, url, timeout=4000):
    p = "/proxies/" + urllib.parse.quote(node, safe="") + "/delay?" + urllib.parse.urlencode({"url": url, "timeout": timeout})
    try:
        return api(p).get("delay")
    except Exception:
        return None

g = api("/proxies/" + urllib.parse.quote(GROUP, safe=""))
nodes = [n for n in g.get("all", []) if n not in ("DIRECT", "REJECT", "被动")]
print("group:", GROUP, "nodes:", len(nodes))

alive = []
for n in nodes:
    d = delay(n, "https://www.google.com/generate_204")
    if d:
        alive.append((n, d))
        print("ALIVE", n, d, "ms")
    else:
        print("dead ", n)

print("--- alive nodes vs OpenAI ---")
good = []
for n, d in alive:
    o = delay(n, "https://api.openai.com/v1/models")
    print(n, "openai_delay:", o)
    if o:
        good.append((o, n))

if good:
    good.sort()
    pick = good[0][1]
    print("SWITCH", GROUP, "->", pick)
    api("/proxies/" + urllib.parse.quote(GROUP, safe=""), "PUT", {"name": pick})
    print("switched")
else:
    print("NO_WORKING_NODE")
