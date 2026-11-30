"""Global Fishing Watch API client for TRACE, with a usage budget, caching and backoff.

GFW limits (Terms of Use, section 1C and "Rate Limits"): 50,000 requests a day and
1,500,000 a month per user, counted across all of the user's tokens. Going over blocks
every token for 24 hours (daily) or 30 days (monthly). This client keeps TRACE far below
both limits:

* Its own caps, lower than GFW's: by default 10,000 requests per UTC day and 150,000 per
  month (20% and 10% of GFW's limits). They are counted in a ledger file that persists
  across runs, so a crashed or repeated run cannot overspend.
* GFW's own counters: every response's x-ratelimit-*-remaining headers are read; if fewer
  than 10,000 daily or 100,000 monthly requests remain, the client stops. GFW refreshes
  these counters every 30 minutes, which is why the margins are wide.
* Pacing: at least 0.5 s between requests (at most 7,200 an hour).
* Cache: every successful response is stored on disk, keyed by URL and parameters. A
  repeated call is served from the cache and costs nothing.
* Errors: a 429 stops the run at once (retrying would risk a 24-hour lockout); 5xx and
  network errors are retried at most 4 times with exponential backoff.

The token is read from the environment variable GFW_TOKEN, or from the file named by
GFW_TOKEN_FILE (default ~/.trace_secrets/gfw_token). It is never printed, logged, cached
or written into the repository.

Attribution (Terms section 3): outputs that use these data must say
"Powered by Global Fishing Watch" or give the dataset citation; see README.md.
"""

from __future__ import annotations

import http.client
import datetime as dt
import gzip
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://gateway.api.globalfishingwatch.org/v3"
REPO = Path(__file__).resolve().parents[1]
CACHE_DIR = Path(os.environ.get("TRACE_GFW_CACHE", REPO / "cache" / "gfw"))
LEDGER = Path(os.environ.get("TRACE_GFW_LEDGER", REPO / "cache" / "gfw_usage.json"))

DAILY_CAP = int(os.environ.get("TRACE_GFW_DAILY_CAP", 10_000))
MONTHLY_CAP = int(os.environ.get("TRACE_GFW_MONTHLY_CAP", 150_000))
DAILY_FLOOR = 10_000      # stop if GFW says fewer than this many remain today
MONTHLY_FLOOR = 100_000   # stop if GFW says fewer than this many remain this month
MIN_INTERVAL_S = 0.5
MAX_RETRIES = 4


class BudgetExceeded(RuntimeError):
    """Raised before a request that would break TRACE's own usage caps."""


class RateLimited(RuntimeError):
    """Raised on a 429 or when GFW's remaining counters fall below the safety floor."""


def _token() -> str:
    tok = os.environ.get("GFW_TOKEN")
    if tok:
        return tok.strip()
    path = Path(os.environ.get("GFW_TOKEN_FILE", Path.home() / ".trace_secrets" / "gfw_token"))
    if not path.exists():
        raise RuntimeError(
            "No GFW token: set GFW_TOKEN or put the token in ~/.trace_secrets/gfw_token "
            "(never inside the repository)."
        )
    return path.read_text().strip()


class _Ledger:
    """Request counts per UTC day and month, kept on disk."""

    def __init__(self, path: Path):
        self.path = path
        self.data = json.loads(path.read_text()) if path.exists() else {"day": {}, "month": {}}

    @staticmethod
    def _keys() -> tuple[str, str]:
        now = dt.datetime.now(dt.timezone.utc)
        return now.strftime("%Y-%m-%d"), now.strftime("%Y-%m")

    def used(self) -> tuple[int, int]:
        d, m = self._keys()
        return self.data["day"].get(d, 0), self.data["month"].get(m, 0)

    def add(self, n: int = 1) -> None:
        d, m = self._keys()
        self.data["day"][d] = self.data["day"].get(d, 0) + n
        self.data["month"][m] = self.data["month"].get(m, 0) + n
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=1, sort_keys=True))
        tmp.replace(self.path)


class GFW:
    def __init__(self, cache_only: bool = False, verbose: bool = True):
        self.cache_only = cache_only
        self.verbose = verbose
        self.ledger = _Ledger(LEDGER)
        self._last = 0.0
        self.network_calls = 0
        self.cache_hits = 0
        self.last_headers: dict[str, str] = {}

    # ---- public -------------------------------------------------------------------
    def get(self, path: str, params: list[tuple[str, str]] | dict) -> dict:
        """GET BASE+path with query params; cached; counts against the budget."""
        items = sorted(params.items()) if isinstance(params, dict) else list(params)
        query = urllib.parse.urlencode(items, doseq=True)
        url = f"{BASE}{path}?{query}"
        key = hashlib.sha256(url.encode()).hexdigest()
        cpath = CACHE_DIR / key[:2] / f"{key}.json.gz"
        if cpath.exists():
            self.cache_hits += 1
            with gzip.open(cpath, "rt") as f:
                return json.load(f)["body"]
        if self.cache_only:
            raise RuntimeError(f"cache_only and not cached: {path}")
        body = self._fetch(url)
        cpath.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(cpath, "wt") as f:
            json.dump({"url": url, "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                       "body": body}, f)
        return body

    def post(self, path: str, params: list[tuple[str, str]], body: dict) -> dict:
        """POST BASE+path with query params and a JSON body; cached and budgeted like get()."""
        query = urllib.parse.urlencode(params, doseq=True)
        url = f"{BASE}{path}?{query}"
        payload = json.dumps(body, sort_keys=True)
        key = hashlib.sha256((url + "|" + payload).encode()).hexdigest()
        cpath = CACHE_DIR / key[:2] / f"{key}.json.gz"
        if cpath.exists():
            self.cache_hits += 1
            with gzip.open(cpath, "rt") as f:
                return json.load(f)["body"]
        if self.cache_only:
            raise RuntimeError(f"cache_only and not cached: {path}")
        resp = self._fetch(url, data=payload.encode())
        cpath.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(cpath, "wt") as f:
            json.dump({"url": url, "post": body,
                       "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "body": resp}, f)
        return resp

    def get_all(self, path: str, params: list[tuple[str, str]], limit: int = 100,
                max_pages: int = 50) -> list[dict]:
        """Page through an endpoint that uses limit/offset and returns 'entries'."""
        out: list[dict] = []
        offset = 0
        for _ in range(max_pages):
            body = self.get(path, list(params) + [("limit", str(limit)), ("offset", str(offset))])
            entries = body.get("entries", [])
            out.extend(entries)
            nxt = body.get("nextOffset")
            if not entries or nxt in (None, 0) or nxt <= offset:
                break
            offset = nxt
        return out

    def status(self) -> str:
        d, m = self.ledger.used()
        return (f"GFW usage (TRACE ledger): today {d}/{DAILY_CAP}, month {m}/{MONTHLY_CAP}; "
                f"this run: {self.network_calls} network calls, {self.cache_hits} cache hits")

    # ---- internals ----------------------------------------------------------------
    def _check_budget(self) -> None:
        d, m = self.ledger.used()
        if d + 1 > DAILY_CAP:
            raise BudgetExceeded(f"TRACE daily cap reached ({d}/{DAILY_CAP}); resume tomorrow (UTC).")
        if m + 1 > MONTHLY_CAP:
            raise BudgetExceeded(f"TRACE monthly cap reached ({m}/{MONTHLY_CAP}).")
        h = self.last_headers
        try:
            if "x-ratelimit-daily-remaining-requests" in h and \
                    int(h["x-ratelimit-daily-remaining-requests"]) < DAILY_FLOOR:
                raise RateLimited("GFW reports fewer than %d daily requests left; stopping." % DAILY_FLOOR)
            if "x-ratelimit-monthly-remaining-requests" in h and \
                    int(h["x-ratelimit-monthly-remaining-requests"]) < MONTHLY_FLOOR:
                raise RateLimited("GFW reports fewer than %d monthly requests left; stopping." % MONTHLY_FLOOR)
        except ValueError:
            pass

    def _fetch(self, url: str, data: bytes | None = None) -> dict:
        delay = 2.0
        for attempt in range(MAX_RETRIES + 1):
            self._check_budget()
            wait = MIN_INTERVAL_S - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            headers = {
                "Authorization": f"Bearer {_token()}",
                "User-Agent": "TRACE research (non-commercial; github.com/a-student-for-life/TRACE)",
            }
            if data is not None:
                headers["Content-Type"] = "application/json"
            req = urllib.request.Request(url, data=data, headers=headers,
                                         method="POST" if data is not None else "GET")
            self._last = time.monotonic()
            self.ledger.add(1)          # count every attempt that reaches the network
            self.network_calls += 1
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    self.last_headers = {k.lower(): v for k, v in r.headers.items()}
                    return json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                self.last_headers = {k.lower(): v for k, v in (e.headers or {}).items()}
                if e.code == 429:
                    raise RateLimited("GFW returned 429 Too Many Requests; stopping the run.") from e
                if e.code in (500, 502, 503, 504) and attempt < MAX_RETRIES:
                    ra = self.last_headers.get("retry-after")
                    time.sleep(float(ra) if ra and ra.isdigit() else delay)
                    delay *= 2
                    continue
                detail = e.read().decode(errors="ignore")[:300]
                raise RuntimeError(f"GFW HTTP {e.code} for {url.split('?')[0]}: {detail}") from e
            except (urllib.error.URLError, TimeoutError, ConnectionResetError, http.client.IncompleteRead) as e:
                if attempt < MAX_RETRIES:
                    time.sleep(delay)
                    delay *= 2
                    continue
                raise
        raise RuntimeError("unreachable")


DATASETS = {
    "identity": "public-global-vessel-identity:latest",
    "port_visits": "public-global-port-visits-events:latest",
    "gaps": "public-global-gaps-events:latest",
    "loitering": "public-global-loitering-events:latest",
    "encounters": "public-global-encounters-events:latest",
}
