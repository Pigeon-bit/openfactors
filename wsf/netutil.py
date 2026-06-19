"""
Network plumbing shared by the fetchers: rate limiting, retry-with-backoff,
a descriptive-UA SEC session, and a tiny on-disk JSON cache.

Be a good citizen: SEC's hard limit is 10 req/s/IP (exceed it and you get a
~10-minute 403 block); Yahoo is unofficial and bans aggressively. Defaults here
stay well under both.
"""
from __future__ import annotations

import hashlib
import json
import random
import threading
import time
from pathlib import Path

import requests

from config import (SEC_USER_AGENT, SEC_MAX_RPS, HTTP_TIMEOUT, HTTP_RETRIES,
                    CACHE_DIR, CACHE_TTL_SECONDS)


class RateLimiter:
    """Thread-safe minimum-interval limiter (token-bucket-lite)."""

    def __init__(self, max_per_sec: float):
        self.min_interval = 1.0 / max_per_sec
        self._lock = threading.Lock()
        self._last = 0.0

    def wait(self):
        with self._lock:
            dt = time.monotonic() - self._last
            if dt < self.min_interval:
                time.sleep(self.min_interval - dt)
            self._last = time.monotonic()


sec_limiter = RateLimiter(SEC_MAX_RPS)

_SEC_HEADERS = {
    "User-Agent": SEC_USER_AGENT,
    "Accept-Encoding": "gzip, deflate",
}


def _cache_path(key: str) -> Path:
    h = hashlib.md5(key.encode()).hexdigest()
    return CACHE_DIR / f"{h}.json"


def cache_get(key: str, ttl: int = CACHE_TTL_SECONDS):
    p = _cache_path(key)
    if p.exists() and (time.time() - p.stat().st_mtime) < ttl:
        try:
            return json.loads(p.read_text())
        except (json.JSONDecodeError, OSError):
            return None
    return None


def cache_put(key: str, value):
    try:
        _cache_path(key).write_text(json.dumps(value))
    except (TypeError, OSError):
        pass


def get_json(url: str, headers=None, limiter: RateLimiter | None = None,
             retries: int = HTTP_RETRIES, use_cache: bool = True):
    """GET JSON with caching, rate limiting, and exponential backoff.

    Returns parsed JSON, or None on a clean 404 / exhausted retries.
    """
    if use_cache:
        cached = cache_get(url)
        if cached is not None:
            return cached

    hdrs = headers or {}
    for attempt in range(retries):
        if limiter:
            limiter.wait()
        try:
            r = requests.get(url, headers=hdrs, timeout=HTTP_TIMEOUT)
            if r.status_code == 200:
                data = r.json()
                if use_cache:
                    cache_put(url, data)
                return data
            if r.status_code == 404:
                return None                      # legitimately absent; don't retry
            if r.status_code in (403, 429, 500, 502, 503, 504):
                time.sleep(min(60, 2 ** attempt) + random.uniform(0, 1))
                continue
            r.raise_for_status()
        except (requests.Timeout, requests.ConnectionError, ValueError):
            time.sleep(min(60, 2 ** attempt) + random.uniform(0, 1))
    return None


def sec_get_json(url: str, **kw):
    return get_json(url, headers=_SEC_HEADERS, limiter=sec_limiter, **kw)
