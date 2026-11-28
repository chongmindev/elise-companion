import gzip
import json

import httpx
import pytest

from elise.ingest.riot import (
    RateLimiter,
    RiotClient,
    RiotError,
    compress_file,
    elise_jungler,
    load_api_key,
    read_cached,
)

KEY = "RGAPI-test-key"


class FakeClock:
    def __init__(self):
        self.now = 0.0
        self.slept: list[float] = []

    def time(self):
        return self.now

    def sleep(self, s):
        self.slept.append(s)
        self.now += s

    def wall(self):
        import time
        return time.time() + self.now


def client(handler, tmp_path, clock=None):
    clock = clock or FakeClock()
    limiter = RateLimiter([(20, 1), (100, 120)], clock.time, clock.sleep)
    http = httpx.Client(transport=httpx.MockTransport(handler))
    return RiotClient(http, KEY, tmp_path, limiter, sleep=clock.sleep, now=clock.wall)


def test_load_api_key(tmp_path):
    env = tmp_path / ".env"
    env.write_text("# comment\nRIOT_API_KEY= RGAPI-abc \n")
    assert load_api_key(env) == "RGAPI-abc"


@pytest.mark.parametrize("text", ["", "RIOT_API_KEY=\n", "OTHER=1\n"])
def test_missing_key_is_clear_error(tmp_path, text):
    env = tmp_path / ".env"
    env.write_text(text)
    with pytest.raises(RiotError, match="RIOT_API_KEY"):
        load_api_key(env)


def test_rate_limiter_waits_for_the_window():
    clock = FakeClock()
    rl = RateLimiter([(2, 1)], clock.time, clock.sleep)
    for _ in range(3):
        rl.wait()
    assert clock.slept and clock.now >= 1.0


def test_rate_limiter_long_window():
    clock = FakeClock()
    rl = RateLimiter([(20, 1), (100, 120)], clock.time, clock.sleep)
    for _ in range(101):
        rl.wait()
    assert clock.now >= 120


def test_sends_key_header_and_caches_matches(tmp_path):
    seen = []

    def handler(req):
        seen.append(req)
        return httpx.Response(200, json={"metadata": {"matchId": "KR_1"}})

    c = client(handler, tmp_path)
    assert c.match("KR_1")["metadata"]["matchId"] == "KR_1"
    assert c.match("KR_1")["metadata"]["matchId"] == "KR_1"
    assert len(seen) == 1
    assert seen[0].headers["X-Riot-Token"] == KEY
    assert str(seen[0].url) == "https://asia.api.riotgames.com/lol/match/v5/matches/KR_1"
    assert KEY not in "".join(gzip.decompress(p.read_bytes()).decode()
                              for p in tmp_path.rglob("*.json.gz"))


def test_retries_after_429(tmp_path):
    calls = []

    def handler(req):
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(429, headers={"Retry-After": "7"})
        return httpx.Response(200, json={"entries": []})

    clock = FakeClock()
    assert client(handler, tmp_path, clock).ladder("challenger") == []
    assert 7 in clock.slept and len(calls) == 2


def test_404_mastery_is_none_and_cached(tmp_path):
    calls = []

    def handler(req):
        calls.append(str(req.url))
        return httpx.Response(404, json={"status": {"status_code": 404}})

    c = client(handler, tmp_path)
    assert c.mastery("p1", 60) is None and c.mastery("p1", 60) is None
    assert len(calls) == 1
    assert calls[0] == ("https://kr.api.riotgames.com/lol/champion-mastery/v4/champion-masteries/"
                        "by-puuid/p1/by-champion/60")


def test_403_is_an_error_naming_the_key(tmp_path):
    c = client(lambda req: httpx.Response(403), tmp_path)
    with pytest.raises(RiotError, match="key"):
        c.ladder("challenger")


def test_match_ids_query(tmp_path):
    seen = []

    def handler(req):
        seen.append(req.url)
        return httpx.Response(200, json=["KR_1", "KR_2"])

    assert client(handler, tmp_path).match_ids("p1", start_time=1000) == ["KR_1", "KR_2"]
    assert seen[0].path == "/lol/match/v5/matches/by-puuid/p1/ids"
    assert dict(seen[0].params) == {"queue": "420", "type": "ranked", "startTime": "1000",
                                    "count": "100"}


def _match(*players):
    return {"info": {"participants": [
        {"championName": c, "teamPosition": pos, "puuid": f"p{i}"}
        for i, (c, pos) in enumerate(players)]}}


def test_elise_jungler_found():
    m = _match(("Garen", "TOP"), ("Elise", "JUNGLE"))
    assert elise_jungler(m)["puuid"] == "p1"


def test_elise_not_jungle_is_ignored():
    assert elise_jungler(_match(("Elise", "UTILITY"), ("LeeSin", "JUNGLE"))) is None


def test_waits_and_retries_are_reported(tmp_path):
    calls = []
    notes: list[str] = []

    def handler(req):
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(429, headers={"Retry-After": "30"})
        return httpx.Response(200, json={"entries": []})

    clock = FakeClock()
    limiter = RateLimiter([(20, 1)], clock.time, clock.sleep)
    c = RiotClient(httpx.Client(transport=httpx.MockTransport(handler)), KEY, tmp_path, limiter,
                   sleep=clock.sleep, note=notes.append)
    c.ladder("challenger")
    assert any("429" in n and "30" in n for n in notes)
    assert KEY not in " ".join(notes)


def test_mastery_reused_for_a_week_then_refetched(tmp_path):
    calls = []

    def handler(req):
        calls.append(1)
        return httpx.Response(200, json={"championPoints": 1})

    clock = FakeClock()
    c = client(handler, tmp_path, clock)
    c.mastery("p1", 60)
    clock.now += 6 * 86_400
    c.mastery("p1", 60)
    assert len(calls) == 1
    clock.now += 2 * 86_400
    c.mastery("p1", 60)
    assert len(calls) == 2


def test_match_list_refetched_after_a_day(tmp_path):
    calls = []

    def handler(req):
        calls.append(1)
        return httpx.Response(200, json=["KR_1"])

    clock = FakeClock()
    c = client(handler, tmp_path, clock)
    c.match_ids("p1", 0)
    c.match_ids("p1", 0)
    clock.now += 86_401
    c.match_ids("p1", 0)
    assert len(calls) == 2


def test_expired_key_waits_for_new_key(tmp_path):
    keys = iter(["RGAPI-test-key", "RGAPI-test-key", "RGAPI-new"])
    seen = []
    notes: list[str] = []

    def handler(req):
        seen.append(req.headers["X-Riot-Token"])
        if req.headers["X-Riot-Token"] != "RGAPI-new":
            return httpx.Response(401)
        return httpx.Response(200, json={"entries": [{"puuid": "p"}]})

    clock = FakeClock()
    limiter = RateLimiter([(20, 1)], clock.time, clock.sleep)
    c = RiotClient(httpx.Client(transport=httpx.MockTransport(handler)), KEY, tmp_path, limiter,
                   sleep=clock.sleep, note=notes.append, reload_key=lambda: next(keys))
    assert c.ladder("challenger") == [{"puuid": "p"}]
    assert seen == [KEY, "RGAPI-new"]
    assert any(".env" in n for n in notes)
    assert not any("RGAPI" in n for n in notes)


def test_new_key_that_is_not_active_yet_is_retried(tmp_path):
    """A fresh dev key can 401 for a short while; keep retrying it, not wait for another."""
    attempts = []

    def handler(req):
        attempts.append(req.headers["X-Riot-Token"])
        if len(attempts) < 3:
            return httpx.Response(401)
        return httpx.Response(200, json={"entries": [{"puuid": "p"}]})

    clock = FakeClock()
    limiter = RateLimiter([(20, 1)], clock.time, clock.sleep)
    c = RiotClient(httpx.Client(transport=httpx.MockTransport(handler)), KEY, tmp_path, limiter,
                   sleep=clock.sleep, note=lambda s: None, reload_key=lambda: KEY)
    assert c.ladder("challenger") == [{"puuid": "p"}]
    assert attempts == [KEY, KEY, KEY]


def test_cache_is_gzipped_and_readable(tmp_path):
    c = client(lambda req: httpx.Response(200, json={"info": {"x": 1}}), tmp_path)
    c.match("KR_1")
    path = tmp_path / "riot" / "matches" / "KR_1.json"
    assert not path.exists() and path.with_name("KR_1.json.gz").exists()
    assert read_cached(path) == {"info": {"x": 1}}


def test_old_plain_json_cache_still_used(tmp_path):
    path = tmp_path / "riot" / "matches" / "KR_1.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"info": {"old": True}}))
    calls = []
    c = client(lambda req: calls.append(1) or httpx.Response(200, json={}), tmp_path)
    assert c.match("KR_1") == {"info": {"old": True}}
    assert calls == []
    assert read_cached(path) == {"info": {"old": True}}


def test_compress_file_replaces_plain_json(tmp_path):
    path = tmp_path / "KR_1.json"
    path.write_text(json.dumps({"a": 1}))
    compress_file(path)
    assert not path.exists() and read_cached(path) == {"a": 1}


def test_read_cached_missing_is_none(tmp_path):
    assert read_cached(tmp_path / "nope.json") is None


def test_division_entries_reads_every_page(tmp_path):
    seen = []

    def handler(req):
        seen.append(req.url)
        page = int(req.url.params["page"])
        return httpx.Response(200, json=[{"puuid": f"p{page}"}] if page <= 2 else [])

    c = client(handler, tmp_path)
    assert c.division_entries("diamond", "I") == [{"puuid": "p1"}, {"puuid": "p2"}]
    assert seen[0].path == "/lol/league/v4/entries/RANKED_SOLO_5x5/DIAMOND/I"
    assert [u.params["page"] for u in seen] == ["1", "2", "3"]
    c.division_entries("diamond", "I")
    assert len(seen) == 3  # cached


def test_before_write_runs_before_every_cache_save_and_can_stop_it(tmp_path):
    clock = FakeClock()
    limiter = RateLimiter([(20, 1), (100, 120)], clock.time, clock.sleep)
    http = httpx.Client(transport=httpx.MockTransport(
        lambda req: httpx.Response(200, json={"championPoints": 1})))
    checks = []

    class Full(Exception):
        pass

    def before_write():
        checks.append(1)
        if len(checks) == 2:
            raise Full

    c = RiotClient(http, KEY, tmp_path, limiter, sleep=clock.sleep, now=clock.wall,
                   before_write=before_write)
    c.mastery("p1", 60)
    c.mastery("p1", 60)  # cached: no save, no check
    with pytest.raises(Full):
        c.mastery("p2", 60)
    assert len(checks) == 2
    assert read_cached(tmp_path / "riot" / "mastery" / "60" / "p1.json") == {"championPoints": 1}
    assert read_cached(tmp_path / "riot" / "mastery" / "60" / "p2.json") is None
