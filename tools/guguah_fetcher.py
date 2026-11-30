# -*- coding: utf-8 -*-
"""guguah_fetcher.py — 咕咕交易所 Open API 客户端（个人免费版规格）。

API 规格（2026-11-30 官方 open-api 页定案）：
  · GET /open/v1/markets                          → 市场清单（snapshot_id/url 在 markets[*]）
  · GET /open/v1/markets/MARKET/snapshots/ID      → 完整快照（ready/no_snapshot/pending/stale）
  · GET /open/v1/markets/MARKET/history/24h       → 24 小时桶（P25/中位合计+次数）
  · 认证：Authorization: Bearer <KEY>
  · 配额：12 次/分钟，256 MiB/日（按响应正文字节计）；429 按 Retry-After 等
  · ETag/If-None-Match：304 不占正文配额
  · 密钥开通条件：登录 guguah.com + 同账户上传过一次有效扫描（同步器上传）

用法：
    from tools.guguah_fetcher import GuGuaClient
    c = GuGuaClient(key)                       # key 缺省读 tools/guguah_key.txt
    markets = c.markets()                      # 带本地 ETag 缓存
    snap = c.snapshot(markets["forever.pvp.horde.cn"]["url"])
    hist = c.history("forever.pvp.horde.cn")

限制说明：个人版回看 24h；商用版 30d（本客户端不实现）。
"""
from __future__ import annotations

import gzip
import json
import time
from pathlib import Path

try:
    import urllib.request
    import urllib.error
except ImportError:  # pragma: no cover
    urllib = None

HERE = Path(__file__).parent
KEY_FILE = HERE / "guguah_key.txt"
CACHE_DIR = HERE / "guguah_cache"
BASE = "https://www.guguah.com"

RATE_PER_MIN = 12
DAILY_BYTES = 256 * 1024 * 1024


class QuotaExceeded(RuntimeError):
    pass


class GuGuaClient:
    def __init__(self, key: str | None = None, base: str = BASE, cache_dir: Path | None = None):
        self.key = key or self._load_key()
        if not self.key:
            raise RuntimeError(
                "缺少 API 密钥：请登录 guguah.com/open-api 在线申请（需先上传一次扫描），"
                f"然后把密钥存到 {KEY_FILE}"
            )
        self.base = base.rstrip("/")
        self.cache_dir = Path(cache_dir or CACHE_DIR)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        # 配额记账（进程内；跨进程持久化到 cache_dir/quota.json）
        self._req_times: list[float] = []
        self._bytes_today = 0
        self._quota_day = time.strftime("%Y-%m-%d")
        self._load_quota()

    # ── 配额 ────────────────────────────────────────────────────────────────
    def _load_quota(self):
        f = self.cache_dir / "quota.json"
        if f.exists():
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
                if d.get("day") == self._quota_day:
                    self._bytes_today = int(d.get("bytes", 0))
            except Exception:
                pass

    def _save_quota(self):
        (self.cache_dir / "quota.json").write_text(
            json.dumps({"day": self._quota_day, "bytes": self._bytes_today}),
            encoding="utf-8",
        )

    def _rate_gate(self):
        now = time.time()
        self._req_times = [t for t in self._req_times if now - t < 60]
        if len(self._req_times) >= RATE_PER_MIN:
            wait = 60 - (now - self._req_times[0]) + 0.5
            raise QuotaExceeded(f"12 次/分钟限速，请 {wait:.0f}s 后重试")

    # ── HTTP ────────────────────────────────────────────────────────────────
    def _get(self, path: str, etag: str | None = None) -> tuple[dict | None, str | None]:
        """返回 (data, new_etag)。304 → (None, etag)。429 → 主动等。"""
        self._rate_gate()
        url = self.base + path
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {self.key}",
            "Accept-Encoding": "gzip",
            **({"If-None-Match": etag} if etag else {}),
        })
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                self._req_times.append(time.time())
                self._bytes_today += len(raw)
                self._save_quota()
                if self._bytes_today > DAILY_BYTES:
                    raise QuotaExceeded("256 MiB 日配额耗尽")
                new_etag = resp.headers.get("ETag")
                if resp.headers.get("Content-Encoding") == "gzip" or raw[:2] == b"\x1f\x8b":
                    raw = gzip.decompress(raw)
                return json.loads(raw.decode("utf-8")), new_etag
        except urllib.error.HTTPError as e:
            self._req_times.append(time.time())
            if e.code == 304:
                return None, etag
            if e.code == 429:
                retry = int(e.headers.get("Retry-After", "60") or 60)
                raise QuotaExceeded(f"429 限速，服务端要求等 {retry}s") from e
            if e.code == 401:
                raise RuntimeError("401 密钥无效——去 guguah.com/open-api 重新申请") from e
            raise

    # ── 三端点 ──────────────────────────────────────────────────────────────
    def markets(self) -> dict:
        """市场清单。本地缓存 5 分钟（清单变化少）。"""
        cache = self.cache_dir / "markets.json"
        if cache.exists() and time.time() - cache.stat().st_mtime < 300:
            return json.loads(cache.read_text(encoding="utf-8"))
        data, _ = self._get("/open/v1/markets")
        cache.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return data

    def snapshot(self, market_url: str):
        """按清单给的 url 下载快照；snapshot_id 未变则走本地缓存。"""
        path = market_url if market_url.startswith("/") else "/" + market_url
        cache = self.cache_dir / ("snap_" + path.rstrip("/").replace("/", "_") + ".json")
        old_etag = None
        if cache.exists():
            old = json.loads(cache.read_text(encoding="utf-8"))
            old_etag = old.get("__etag")
            if old.get("snapshot_id") == old.get("__snap_id_cached"):
                pass  # 由调用方对比 snapshot_id；这里简化为 ETag 协商
        data, etag = self._get(path, old_etag)
        if data is None:
            return json.loads(cache.read_text(encoding="utf-8"))["data"]
        cache.write_text(json.dumps({"__etag": etag, "data": data}, ensure_ascii=False), encoding="utf-8")
        return data

    def history(self, market: str, hours: int = 24) -> dict:
        path = f"/open/v1/markets/{market}/history/24h"
        cache = self.cache_dir / f"hist_{market}_{hours}h.json"
        old_etag = None
        if cache.exists():
            old = json.loads(cache.read_text(encoding="utf-8"))
            old_etag = old.get("__etag")
        data, etag = self._get(path, old_etag)
        if data is None:
            return json.loads(cache.read_text(encoding="utf-8"))["data"]
        cache.write_text(json.dumps({"__etag": etag, "data": data}, ensure_ascii=False), encoding="utf-8")
        return data

    # ── 密钥 ────────────────────────────────────────────────────────────────
    @staticmethod
    def _load_key() -> str | None:
        if KEY_FILE.exists():
            k = KEY_FILE.read_text(encoding="utf-8").strip()
            return k or None
        return None


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    c = GuGuaClient()
    ms = c.markets()
    print(json.dumps(ms, ensure_ascii=False, indent=1)[:2000])
