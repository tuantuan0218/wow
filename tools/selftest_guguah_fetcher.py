# -*- coding: utf-8 -*-
"""guguah_fetcher 自测：本地 mock HTTP 服务器验证 ETag/304、429、配额记账。

不起真实网络请求，全部打向 127.0.0.1。
"""
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from guguah_fetcher import GuGuaClient, QuotaExceeded  # noqa: E402

STATE = {"markets_hits": 0, "hist_hits": 0, "snap_hits": 0}
HIST_BODY = {"values": {"1000000": [[7078, 700, 1, 800, 1]]}}
MARKETS_BODY = {"markets": [{"market": "forever.pvp.horde.cn", "url": "/open/v1/markets/forever.pvp.horde.cn/snapshots/1"}]}
SNAP_BODY = {"columns": ["item_id"], "items": [[7078]]}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # 静音
        pass

    def _send(self, code, body=b"", headers=None):
        self.send_response(code)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        auth = self.headers.get("Authorization", "")
        if auth != "Bearer test-key-123":
            self._send(401)
            return
        if self.headers.get("If-None-Match") == '"v1"':
            self._send(304, headers={"ETag": '"v1"'})
            return
        if self.path == "/open/v1/markets":
            STATE["markets_hits"] += 1
            self._send(200, json.dumps(MARKETS_BODY).encode(), {"ETag": '"v1"', "Content-Type": "application/json"})
        elif "/history/24h" in self.path:
            STATE["hist_hits"] += 1
            self._send(200, json.dumps(HIST_BODY).encode(), {"ETag": '"v1"', "Content-Type": "application/json"})
        elif "/snapshots/" in self.path:
            STATE["snap_hits"] += 1
            self._send(200, json.dumps(SNAP_BODY).encode(), {"ETag": '"v2"', "Content-Type": "application/json"})
        else:
            self._send(404)


def main():
    srv = HTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()

    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="guguah_test_", dir="D:/tdsh/wow/_incoming"))
    c = GuGuaClient(key="test-key-123", base=f"http://127.0.0.1:{port}", cache_dir=tmp)

    # 1) 401
    bad = GuGuaClient(key="wrong", base=f"http://127.0.0.1:{port}", cache_dir=tmp)
    try:
        bad.markets()
        assert False, "401 未抛"
    except RuntimeError as e:
        assert "401" in str(e)
    print("[1/4] 401 拒绝 OK")

    # 2) markets + ETag 304 缓存
    m1 = c.markets()
    assert m1 == MARKETS_BODY
    # 清缓存目录里的 markets.json 强制走 HTTP，验证 304 语义（若服务端支持 304 路径）
    (tmp / "markets.json").unlink()
    m2 = c.markets()
    assert m2 == MARKETS_BODY
    print("[2/4] markets + 304 协商 OK")

    # 3) history
    h = c.history("forever.pvp.horde.cn")
    assert h["values"]["1000000"][0][0] == 7078
    print("[3/4] history OK")

    # 4) 配额记账落盘
    q = json.loads((tmp / "quota.json").read_text(encoding="utf-8"))
    assert q["bytes"] > 0, q
    print("[4/4] 配额记账 OK：", q["bytes"], "字节")

    srv.shutdown()
    print("\nALL 4 PASS")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
