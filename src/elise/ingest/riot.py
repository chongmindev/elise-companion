"""Riot API client for the Korean server: rate-limited, with an on-disk cache.

Games and timelines never change, so they are cached forever. Ladders and match lists are
refetched after a day, mastery after a week (it moves slowly, and a long scan that spans
several dev keys must not start over).
The API key is only ever sent in the request header; it never reaches the cache or logs.
"""

import gzip
import json
import os
import tempfile
import time
from collections import deque
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx

PLATFORM = "https://kr.api.riotgames.com"
REGION = "https://asia.api.riotgames.com"
SOLO_QUEUE = 420
DEV_KEY_LIMITS = [(20, 1.0), (100, 120.0)]  # (requests, seconds), from X-App-Rate-Limit
_MISSING = {"__missing__": True}  # cached 404
DAY = 86_400.0
_KEY_WAITED = object()
KEY_RETRY_POLLS = 4  # 4 x 30s: retry an unchanged key every 2 minutes


def _gz(path: Path) -> Path:
    return path.with_name(path.name + ".gz")


def _stored(path: Path) -> Path | None:
    """The file holding `path`'s cache: the gzipped one, or an older plain .json."""
    for p in (_gz(path), path):
        if p.exists():
            return p
    return None


def read_cached(path: Path) -> Any | None:
    """Cached JSON for `path` (stored gzipped as <path>.gz, or plain), or None."""
    try:
        if _gz(path).exists():
            return json.loads(gzip.decompress(_gz(path).read_bytes()))
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, EOFError, gzip.BadGzipFile):
        return None


def _write_gz(path: Path, data: Any) -> None:
    """Atomic gzipped write to <path>.gz; removes an older plain copy at `path`."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "wb") as f:
        f.write(gzip.compress(json.dumps(data).encode("utf-8"), 6))
    os.replace(tmp, _gz(path))
    path.unlink(missing_ok=True)


def compress_file(path: Path) -> None:
    """Replace a plain .json cache file with its gzipped copy (no data is lost)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    _write_gz(path, data)


class RiotError(Exception):
    pass


def load_api_key(env_path: Path) -> str:
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except OSError as e:
        raise RiotError(f"can't read {env_path}; put RIOT_API_KEY=... in it") from e
    for line in lines:
        name, sep, value = line.partition("=")
        if sep and name.strip() == "RIOT_API_KEY" and value.strip().strip("\"'"):
            return value.strip().strip("\"'")
    raise RiotError(f"no RIOT_API_KEY in {env_path}")


class RateLimiter:
    """Sliding windows: blocks until one more request fits every (count, seconds) limit."""

    def __init__(self, limits, clock=time.monotonic, sleep=time.sleep):
        self.limits = limits
        self.clock = clock
        self.sleep = sleep
        self.sent: deque[float] = deque()

    def wait(self) -> None:
        while True:
            now = self.clock()
            longest = max(s for _, s in self.limits)
            while self.sent and now - self.sent[0] >= longest:
                self.sent.popleft()
            delay = 0.0
            for count, seconds in self.limits:
                recent = [t for t in self.sent if now - t < seconds]
                if len(recent) >= count:
                    delay = max(delay, recent[-count] + seconds - now)
            if delay <= 0:
                self.sent.append(now)
                return
            self.sleep(delay + 0.05)


class RiotClient:
    def __init__(
        self,
        http: httpx.Client,
        api_key: str,
        cache_dir: Path,
        limiter: RateLimiter,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], float] = time.time,
        note: Callable[[str], None] = lambda s: None,
        reload_key: Callable[[], str] | None = None,
        before_write: Callable[[], None] | None = None,
    ):
        self.http = http
        self.key = api_key
        self.root = cache_dir / "riot"
        self.limiter = limiter
        self.sleep = sleep
        self.now = now
        self.note = note  # reports waits and retries, so a long pause is never silent
        self.reload_key = reload_key  # when set, an expired key waits for a new one in .env
        self.before_write = before_write  # runs before every cache save; may raise to stop
        self._key_noted = False

    def _cached(self, path: Path, url: str, params: dict | None = None,
                max_age: float | None = None) -> Any:
        """Cached response if present and younger than `max_age` seconds (None: forever)."""
        stored = _stored(path)
        try:
            if stored and (max_age is None or self.now() - stored.stat().st_mtime < max_age):
                data = read_cached(path)
                if data is not None:
                    return None if data == _MISSING else data
        except OSError:
            pass
        data = self._fetch(url, params)
        if self.before_write:
            self.before_write()
        _write_gz(path, _MISSING if data is None else data)
        return data

    def _fetch(self, url: str, params: dict | None) -> Any:
        while True:  # a loop, not recursion: a dead key may be retried for hours
            result = self._try_fetch(url, params)
            if result is not _KEY_WAITED:
                return result

    def _try_fetch(self, url: str, params: dict | None) -> Any:
        for attempt in range(6):
            self.limiter.wait()
            try:
                r = self.http.get(url, params=params, headers={"X-Riot-Token": self.key},
                                  timeout=20)
            except httpx.HTTPError as e:
                last = f"network error: {e!r}"
                self.note(f"{last}; retrying in {2 ** attempt}s")
                self.sleep(2 ** attempt)
                continue
            if r.status_code == 200:
                self._key_noted = False
                return r.json()
            if r.status_code == 404:
                return None
            if r.status_code in (401, 403) and self.reload_key:
                self._wait_for_new_key(r.status_code)
                return _KEY_WAITED
            if r.status_code in (401, 403):
                raise RiotError(f"{r.status_code} from Riot: the API key is missing, wrong or "
                                "expired (dev keys last 24 hours). Update RIOT_API_KEY in .env.")
            if r.status_code == 429:
                wait = float(r.headers.get("Retry-After", "10"))
                kind = r.headers.get("X-Rate-Limit-Type", "unknown")
                last = "rate limited"
                self.note(f"429 rate limited ({kind} limit); Riot says wait {wait:.0f}s")
                self.sleep(wait)
                continue
            if r.status_code >= 500:
                last = f"server error {r.status_code}"
                self.note(f"{last}; retrying in {2 ** attempt}s")
                self.sleep(2 ** attempt)
                continue
            raise RiotError(f"{r.status_code} from {url}")
        raise RiotError(f"gave up on {url} ({last})")

    def _wait_for_new_key(self, status: int) -> None:
        """Wait for a different key in .env; also retry the same key every 2 minutes,
        because a freshly made dev key can return 401 for a while before it works."""
        if not self._key_noted:
            self.note(f"{status} from Riot: the key has expired. Paste a new RIOT_API_KEY into "
                      ".env and save; checking every 30s.")
            self._key_noted = True
        old = self.key
        for _ in range(KEY_RETRY_POLLS):
            try:
                key = self.reload_key()
            except RiotError:
                key = old
            if key != old:
                self.key = key
                self.note("New key found; carrying on.")
                return
            self.sleep(30)

    def ladder(self, tier: str) -> list[dict]:
        """tier: challenger | grandmaster | master. Entries carry puuid."""
        url = f"{PLATFORM}/lol/league/v4/{tier}leagues/by-queue/RANKED_SOLO_5x5"
        data = self._cached(self.root / "ladder" / f"{tier}.json", url, max_age=DAY)
        return (data or {}).get("entries", [])

    def division_entries(self, tier: str, division: str) -> list[dict]:
        """All players in one division below Master (e.g. diamond, I), page by page."""
        entries: list[dict] = []
        page = 1
        while True:
            url = (f"{PLATFORM}/lol/league/v4/entries/RANKED_SOLO_5x5/{tier.upper()}/"
                   f"{division}")
            path = self.root / "ladder" / f"{tier}_{division}_p{page}.json"
            data = self._cached(path, url, {"page": page}, max_age=DAY)
            if not data:
                return entries
            entries.extend(data)
            page += 1

    def mastery(self, puuid: str, champion_key: int) -> dict | None:
        url = (f"{PLATFORM}/lol/champion-mastery/v4/champion-masteries/by-puuid/{puuid}"
               f"/by-champion/{champion_key}")
        path = self.root / "mastery" / f"{champion_key}" / f"{puuid}.json"
        return self._cached(path, url, max_age=7 * DAY)

    def match_ids(self, puuid: str, start_time: int) -> list[str]:
        url = f"{REGION}/lol/match/v5/matches/by-puuid/{puuid}/ids"
        params = {"queue": SOLO_QUEUE, "type": "ranked", "startTime": start_time, "count": 100}
        path = self.root / "match_ids" / f"{puuid}.json"
        return self._cached(path, url, params, max_age=DAY) or []

    def match(self, match_id: str) -> dict | None:
        return self._cached(self.root / "matches" / f"{match_id}.json",
                            f"{REGION}/lol/match/v5/matches/{match_id}")

    def timeline(self, match_id: str) -> dict | None:
        return self._cached(self.root / "timelines" / f"{match_id}.json",
                            f"{REGION}/lol/match/v5/matches/{match_id}/timeline")


def elise_jungler(match: dict) -> dict | None:
    """The participant playing Elise in the jungle, if any."""
    for p in match.get("info", {}).get("participants", []):
        if p.get("championName") == "Elise" and p.get("teamPosition") == "JUNGLE":
            return p
    return None
