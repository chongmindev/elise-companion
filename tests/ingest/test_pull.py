from elise.ingest.pull import EARLY_SKIP, collect, pick_players

DAY = 86_400_000
NOW = 100 * DAY


def m(points, days_ago):
    return {"championPoints": points, "lastPlayTime": NOW - days_ago * DAY}


def test_pick_players_by_points_and_recency():
    masteries = {"a": m(80_000, 5), "b": m(300_000, 1), "c": m(20_000, 1), "d": m(500_000, 90),
                 "e": None}
    assert pick_players(masteries, NOW, min_points=50_000, days=60) == ["b", "a"]


def game(mid, elise_jg):
    champ, pos = ("Elise", "JUNGLE") if elise_jg else ("LeeSin", "JUNGLE")
    return {"metadata": {"matchId": mid}, "info": {"gameVersion": "16.23.1", "participants": [
        {"championName": champ, "teamPosition": pos, "puuid": "x", "win": True}]}}


class Fake:
    def __init__(self, ids, elise_ids):
        self.ids = ids
        self.elise = set(elise_ids)
        self.fetched: list[str] = []
        self.timelines: list[str] = []

    def match_ids(self, puuid, start_time):
        return self.ids[puuid]

    def match(self, mid):
        self.fetched.append(mid)
        return game(mid, mid in self.elise)

    def timeline(self, mid):
        self.timelines.append(mid)
        return {}


def test_collect_keeps_elise_jungle_games_and_timelines():
    f = Fake({"a": ["1", "2", "3"]}, elise_ids={"2"})
    games = collect(f, ["a"], start_time=0)
    assert [g["match_id"] for g in games] == ["2"]
    assert f.timelines == ["2"]
    assert games[0]["win"] is True and games[0]["patch"] == "16.23"


def test_collect_skips_player_without_early_elise_games():
    ids = [str(i) for i in range(50)]
    f = Fake({"a": ids}, elise_ids={"40"})
    assert collect(f, ["a"], start_time=0) == []
    assert len(f.fetched) == EARLY_SKIP


def test_collect_dedupes_shared_games():
    f = Fake({"a": ["1"], "b": ["1"]}, elise_ids={"1"})
    assert len(collect(f, ["a", "b"], start_time=0)) == 1
    assert f.fetched == ["1"]


def test_collect_stops_on_player_with_few_elise_games():
    from elise.ingest.pull import RARE_CHECK
    ids = [str(i) for i in range(100)]
    f = Fake({"a": ids}, elise_ids={"3", "90"})
    games = collect(f, ["a"], start_time=0)
    assert [g["match_id"] for g in games] == ["3"]
    assert len(f.fetched) == RARE_CHECK == 30


def test_collect_keeps_going_for_real_mains():
    ids = [str(i) for i in range(100)]
    f = Fake({"a": ids}, elise_ids={str(i) for i in range(0, 100, 10)})
    assert len(collect(f, ["a"], start_time=0)) == 10
    assert len(f.fetched) == 100


def test_merge_index_keeps_old_games_and_adds_new():
    from elise.ingest.pull import merge_index
    old = [{"match_id": "KR_1", "win": True}, {"match_id": "KR_2", "win": False}]
    new = [{"match_id": "KR_2", "win": False, "tier": "diamond"}, {"match_id": "KR_3", "win": True}]
    assert merge_index(old, new) == [old[0], new[0], new[1]]
