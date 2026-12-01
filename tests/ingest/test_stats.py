import json

from elise.ingest.stats import (
    ItemKinds,
    cached_mastery,
    max_order,
    purchases,
    skill_order,
    summarize,
)

ITEMS = {"data": {
    "1101": {"name": "Gustwalker Hatchling", "gold": {"total": 450}, "tags": ["Jungle"]},
    "2003": {"name": "Health Potion", "gold": {"total": 50}, "tags": ["Consumable"]},
    "1001": {"name": "Boots", "gold": {"total": 300}, "into": ["3020"], "tags": ["Boots"]},
    "3020": {"name": "Sorcerer's Shoes", "gold": {"total": 1100}, "from": ["1001"],
             "into": ["3175"], "tags": ["Boots"]},
    "3175": {"name": "Spellslinger's Shoes", "gold": {"total": 1100}, "from": ["3020"],
             "tags": ["Boots"]},
    "1026": {"name": "Blasting Wand", "gold": {"total": 850}, "into": ["3100"], "tags": []},
    "3100": {"name": "Lich Bane", "gold": {"total": 2900}, "tags": []},
    "4645": {"name": "Shadowflame", "gold": {"total": 3200}, "tags": []},
    "3157": {"name": "Zhonya's Hourglass", "gold": {"total": 3250}, "tags": []},
    "3364": {"name": "Oracle Lens", "gold": {"total": 0}, "tags": ["Trinket"]},
}}
RUNES = [{"id": 8100, "name": "Domination", "slots": [
    {"runes": [{"id": 8112, "name": "Electrocute"}, {"id": 8128, "name": "Dark Harvest"}]},
    {"runes": [{"id": 8143, "name": "Sudden Impact"}]}]},
    {"id": 8000, "name": "Precision", "slots": [{"runes": [{"id": 9111, "name": "Triumph"}]},
                                                {"runes": [{"id": 8014, "name": "Coup de Grace"}]}]}]
SPELLS = {"data": {"SummonerFlash": {"key": "4", "name": "Flash"},
                   "SummonerSmite": {"key": "11", "name": "Smite"}}}


def ev(kind, sec, **kw):
    return {"type": kind, "timestamp": sec * 1000, "participantId": 1, **kw}


def timeline(events):
    return {"info": {"frames": [{"events": events}]}}


def buy(sec, item):
    return ev("ITEM_PURCHASED", sec, itemId=item)


def lvl(sec, slot):
    return ev("SKILL_LEVEL_UP", sec, skillSlot=slot)


def test_purchases_skip_undone_items_and_other_players():
    t = timeline([buy(10, 1101), buy(11, 2003), ev("ITEM_UNDO", 12, beforeId=2003, afterId=0),
                  {**buy(13, 3020), "participantId": 2}, buy(300, 1026)])
    assert purchases(t, 1) == [(10, 1101), (300, 1026)]


def test_skill_order_and_max_order():
    slots = [2, 3, 1, 1, 1, 4, 1, 1, 2, 2, 4, 2, 2, 3, 3]
    t = timeline([lvl(i * 60, s) for i, s in enumerate(slots)])
    assert skill_order(t, 1) == slots
    assert max_order(slots) == "QWE"


def test_max_order_for_short_game_ranks_by_points():
    assert max_order([1, 3, 2, 3, 3]) == "EQW"


def test_item_kinds():
    kinds = ItemKinds(ITEMS)
    assert kinds.completed(3100) and not kinds.completed(1026) and not kinds.completed(3020)
    assert not kinds.completed(3364) and not kinds.completed(2003)
    assert kinds.boots(3020) and not kinds.boots(1001) and not kinds.boots(3175)
    assert not kinds.completed(3175)
    assert kinds.name(3157) == "Zhonya's Hourglass" and kinds.name(9999) == "9999"


def participant(pid, champ, team, pos="JUNGLE", win=True):
    return {"participantId": pid, "championName": champ, "teamId": team, "teamPosition": pos,
            "win": win, "puuid": f"secret-{pid}", "riotIdGameName": f"name-{pid}",
            "summoner1Id": 11, "summoner2Id": 4,
            "perks": {"styles": [
                {"style": 8100, "selections": [{"perk": 8112}, {"perk": 8143}]},
                {"style": 8000, "selections": [{"perk": 9111}]}]}}


def game(win, enemy="LeeSin", core=(1026, 3100, 3020, 4645, 3157), ally="Leona",
         ally_pos="UTILITY"):
    match = {"info": {"participants": [
        participant(1, "Elise", 100, win=win), participant(2, enemy, 200, win=not win),
        participant(3, "Ahri", 200, pos="MIDDLE", win=not win),
        participant(4, ally, 100, pos=ally_pos, win=win)]}}
    events = [buy(15, 1101), buy(15, 2003), buy(16, 3364), lvl(40, 2), lvl(80, 3), lvl(140, 1)]
    events += [buy(200 + i * 100, item) for i, item in enumerate(core)]
    return {"patch": "16.23", "match": match, "timeline": timeline(events)}


def summary(games):
    return summarize(games, ItemKinds(ITEMS), RUNES, SPELLS)


def test_summarize_counts_build_and_wins():
    s = summary([game(True), game(True), game(False, enemy="Graves", core=(3157, 4645))])
    assert (s["games"], s["wins"]) == (3, 2)
    assert s["patches"] == [{"patch": "16.23", "games": 3, "wins": 2}]
    assert s["keystones"][0] == {"id": 8112, "name": "Electrocute", "games": 3, "wins": 2}
    page = s["rune_pages"][0]
    assert page["primary"] == "Domination" and page["secondary"] == "Precision"
    assert page["runes"] == ["Electrocute", "Sudden Impact", "Triumph"]
    assert page["rune_ids"] == [8112, 8143, 9111]
    assert (page["primary_id"], page["secondary_id"]) == (8100, 8000)
    assert s["summoner_spells"][0]["spells"] == ["Flash", "Smite"]
    assert s["summoner_spells"][0]["ids"] == [4, 11]
    assert s["starting_items"][0]["items"] == ["Gustwalker Hatchling", "Health Potion"]
    assert s["starting_items"][0]["ids"] == [1101, 2003]
    assert s["first_item"][0] == {"id": 3100, "name": "Lich Bane", "games": 2, "wins": 2}
    assert s["core_items"][0] == {"items": ["Lich Bane", "Shadowflame", "Zhonya's Hourglass"],
                                  "ids": [3100, 4645, 3157], "games": 2, "wins": 2}
    assert s["boots"][0] == {"id": 3020, "name": "Sorcerer's Shoes", "games": 2, "wins": 2}
    assert s["first_three_skills"][0]["order"] == "WEQ"
    assert {r["champion"]: (r["games"], r["wins"]) for r in s["vs_jungler"]} == {
        "LeeSin": (2, 2), "Graves": (1, 0)}


def test_summary_has_no_player_details():
    text = repr(summary([game(True)]))
    assert "secret" not in text and "name-" not in text


def test_lists_sorted_by_games_and_capped():
    s = summarize([game(True, core=(i,)) for i in range(20)], ItemKinds(ITEMS), RUNES, SPELLS,
                  top=5)
    assert len(s["first_item"]) <= 5
    assert all(a["games"] >= b["games"] for a, b in zip(s["vs_jungler"], s["vs_jungler"][1:]))


def test_cached_games_keeps_recent_elise_jungle_games(tmp_path):
    from elise.ingest.riot import _write_gz
    from elise.ingest.stats import cached_games

    day = 86_400_000
    now = 100 * day

    def save(mid, created, champ="Elise", pos="JUNGLE"):
        info = {"gameCreation": created, "gameVersion": "16.23.512.1234",
                "participants": [participant(1, champ, 100, pos)]}
        _write_gz(tmp_path / "matches" / f"{mid}.json", {"info": info})
        _write_gz(tmp_path / "timelines" / f"{mid}.json", timeline([]))

    save("KR_1", now - 5 * day)
    save("KR_2", now - 200 * day)                  # too old
    save("KR_3", now - 5 * day, pos="MIDDLE")      # Elise, not jungle
    _write_gz(tmp_path / "matches" / "KR_4.json", {"info": {}})  # no timeline: not Elise
    games = list(cached_games(tmp_path, since_ms=now - 90 * day))
    assert [g["patch"] for g in games] == ["16.23"]
    assert games[0]["match"]["info"]["gameCreation"] == now - 5 * day


def test_champion_ids_match_data_dragon_case():
    from elise.ingest.stats import ddragon_champion_ids
    rows = [{"champion": "FiddleSticks", "games": 3, "wins": 1},
            {"champion": "LeeSin", "games": 2, "wins": 1}]
    assert [r["champion"] for r in ddragon_champion_ids(rows, ["Fiddlesticks", "LeeSin"])] == [
        "Fiddlesticks", "LeeSin"]


def test_cached_games_label_tiers_and_skip_games_not_yet_indexed(tmp_path):
    import os

    from elise.ingest.riot import _write_gz
    from elise.ingest.stats import cached_games

    def save(mid, mtime):
        info = {"gameCreation": 1, "gameVersion": "16.23.1",
                "participants": [participant(1, "Elise", 100, "JUNGLE")]}
        _write_gz(tmp_path / "matches" / f"{mid}.json", {"info": info})
        _write_gz(tmp_path / "timelines" / f"{mid}.json", timeline([]))
        os.utime(tmp_path / "timelines" / f"{mid}.json.gz", (mtime, mtime))

    save("KR_1", 2_000)   # in the index
    save("KR_2", 500)     # older than the index, not in it: an earlier Master+ pull
    save("KR_3", 2_000)   # newer and not in it: a division still downloading
    games = cached_games(tmp_path, 0, tiers={"KR_1": "diamond I"}, indexed_at=1_000)
    assert sorted((g["match"]["info"]["gameCreation"], g["tier"]) for g in games) == [
        (1, "Diamond I"), (1, "Master+")]
    only = cached_games(tmp_path, 0, tiers={"KR_1": "diamond I"}, indexed_at=1_000,
                        only_tier="Master+")
    assert [g["tier"] for g in only] == ["Master+"]


def test_summarize_counts_tiers_best_first():
    games = [{**game(True), "tier": "Diamond I"}, {**game(False), "tier": "Master+"},
             {**game(True), "tier": "Diamond II"}]
    assert [(r["tier"], r["games"], r["wins"]) for r in summary(games)["tiers"]] == [
        ("Master+", 1, 0), ("Diamond I", 1, 1), ("Diamond II", 1, 1)]


def test_summarize_without_tiers_has_empty_tier_list():
    assert summary([game(True)])["tiers"] == []


def test_cached_games_can_count_a_division_still_downloading(tmp_path):
    import os

    from elise.ingest.riot import _write_gz
    from elise.ingest.stats import cached_games

    info = {"gameCreation": 1, "gameVersion": "16.23.1",
            "participants": [participant(1, "Elise", 100, "JUNGLE")]}
    _write_gz(tmp_path / "matches" / "KR_3.json", {"info": info})
    _write_gz(tmp_path / "timelines" / "KR_3.json", timeline([]))
    os.utime(tmp_path / "timelines" / "KR_3.json.gz", (2_000, 2_000))
    games = cached_games(tmp_path, 0, tiers={}, indexed_at=1_000, pending="diamond I")
    assert [g["tier"] for g in games] == ["Diamond I"]


def player_game(puuid, win=True, core=(3100, 4645, 3157), keystone=8112, tier=None):
    g = game(win, core=core)
    me = g["match"]["info"]["participants"][0]
    me["puuid"] = puuid
    me["perks"]["styles"][0]["selections"][0]["perk"] = keystone
    if tier:
        g["tier"] = tier
    return g


MASTERY = {"secret-a": 2_340_000, "secret-b": 900_000, "secret-c": 5_000_000}


def test_top_players_ranked_by_mastery_with_their_usual_build():
    games = ([player_game("secret-a", tier="Diamond I") for _ in range(3)]
             + [player_game("secret-a", win=False, keystone=8128, core=(4645, 3100))]
             + [player_game("secret-b", keystone=8128, core=(3157, 4645, 3100))
                for _ in range(2)])
    s = summarize(games, ItemKinds(ITEMS), RUNES, SPELLS, mastery=MASTERY.get,
                  top_players=10, min_player_games=2)
    a, b = s["top_players"]
    assert (a["rank"], a["mastery"], a["tier"], a["games"], a["wins"]) == (1, 2.3, "Diamond I", 4, 3)
    assert a["keystone"] == {"id": 8112, "name": "Electrocute", "games": 3}
    assert a["first_item"] == {"id": 3100, "name": "Lich Bane", "games": 3}
    assert a["core"] == {"ids": [3100, 4645, 3157],
                         "items": ["Lich Bane", "Shadowflame", "Zhonya's Hourglass"], "games": 3}
    assert (b["rank"], b["mastery"], b["tier"]) == (2, 0.9, None)
    assert b["keystone"]["name"] == "Dark Harvest" and b["core"]["ids"] == [3157, 4645, 3100]
    assert "secret" not in repr(s["top_players"])


def test_top_players_skips_players_with_few_games_but_keeps_their_rank():
    games = [player_game("secret-c")] + [player_game("secret-a") for _ in range(2)]
    s = summarize(games, ItemKinds(ITEMS), RUNES, SPELLS, mastery=MASTERY.get,
                  top_players=10, min_player_games=2)
    assert [p["rank"] for p in s["top_players"]] == [2]


def test_top_players_capped_and_empty_without_mastery():
    games = [player_game(p) for p in ("secret-a", "secret-b", "secret-c")]
    s = summarize(games, ItemKinds(ITEMS), RUNES, SPELLS, mastery=MASTERY.get,
                  top_players=2, min_player_games=1)
    assert [p["rank"] for p in s["top_players"]] == [1, 2]
    assert summary(games)["top_players"] == []


def test_cached_mastery_reads_saved_points(tmp_path):
    (tmp_path / "mastery" / "60").mkdir(parents=True)
    (tmp_path / "mastery" / "60" / "secret-a.json").write_text(
        json.dumps({"championPoints": 1234}))
    points = cached_mastery(tmp_path, 60)
    assert points("secret-a") == 1234 and points("secret-x") is None


def test_slim_game_keeps_only_what_the_summary_needs():
    from elise.ingest.stats import slim_game
    games = [game(True), {**game(False, enemy="Shaco"), "tier": "Diamond I"}]
    slim = [slim_game(g) for g in games]
    assert summary(slim) == summary(games)
    assert len(slim[0]["match"]["info"]["participants"]) == 3  # Elise, ally, enemy jungler
    assert all(e["participantId"] == 1 for f in slim[0]["timeline"]["info"]["frames"]
               for e in f["events"])
    assert slim[1]["tier"] == "Diamond I"


def test_tier_subsets_are_every_mix_but_all_keyed_best_first():
    from elise.ingest.stats import tier_subsets, tiers_key
    assert tiers_key(["Diamond I", "Master+"]) == "Master+|Diamond I"
    subsets = tier_subsets(["Master+", "Diamond I", "Diamond II"])
    assert [tiers_key(s) for s in subsets] == [
        "Master+", "Diamond I", "Diamond II", "Master+|Diamond I", "Master+|Diamond II",
        "Diamond I|Diamond II"]


def test_rune_pages_include_stat_shards():
    g = game(True)
    g["match"]["info"]["participants"][0]["perks"]["statPerks"] = {
        "offense": 5008, "flex": 5008, "defense": 5011}
    s = summarize([g], ItemKinds(ITEMS), RUNES, SPELLS,
                  shards={5008: "Adaptive Force", 5011: "Health"})
    page = s["rune_pages"][0]
    assert page["shard_ids"] == [5008, 5008, 5011]
    assert page["shards"] == ["Adaptive Force", "Adaptive Force", "Health"]
    assert summary([game(True)])["rune_pages"][0]["shard_ids"] == []


def test_mastery_steps_and_labels():
    from elise.ingest.stats import MASTERY_STEPS, mastery_label
    assert MASTERY_STEPS == [100_000, 300_000, 500_000, 1_000_000]
    assert [mastery_label(m) for m in MASTERY_STEPS] == ["100k+", "300k+", "500k+", "1M+"]


def test_summarize_counts_allies_with_their_usual_position():
    s = summary([game(True), game(False), game(True, ally="Sett", ally_pos="TOP"),
                 game(True, ally="Sett", ally_pos="UTILITY"),
                 game(False, ally="Sett", ally_pos="TOP")])
    assert s["with_ally"] == [
        {"champion": "Sett", "role": "top", "games": 3, "wins": 2},
        {"champion": "Leona", "role": "support", "games": 2, "wins": 1}]


def objectives(first=(), grubs=0):
    names = ("champion", "tower", "horde", "dragon", "riftHerald", "baron", "inhibitor")
    return {k: {"first": k in first, "kills": grubs if k == "horde" else int(k in first)}
            for k in names}


def with_teams(g, ours, theirs):
    g["match"]["info"]["teams"] = [{"teamId": 100, "objectives": ours},
                                   {"teamId": 200, "objectives": theirs}]
    return g


def test_summarize_win_rate_by_who_took_each_objective_first():
    s = summary([
        with_teams(game(True), objectives({"dragon", "horde"}, grubs=3), objectives(grubs=0)),
        with_teams(game(False), objectives({"horde"}, grubs=2), objectives({"dragon"}, grubs=1)),
        with_teams(game(True), objectives(grubs=1), objectives({"horde"}, grubs=2)),
        game(True)])  # no team data: left out
    rows = {r["key"]: r for r in s["objectives"]}
    assert rows["dragon"] == {"key": "dragon", "objective": "First dragon",
                              "us": {"games": 1, "wins": 1}, "them": {"games": 1, "wins": 0}}
    assert rows["horde"]["us"] == {"games": 2, "wins": 1}
    assert rows["horde"]["them"] == {"games": 1, "wins": 1}
    assert "baron" not in rows  # nobody took one
    assert [r["key"] for r in s["objectives"]][:2] == ["horde", "dragon"]
    assert s["grubs"] == [{"grubs": 1, "games": 1, "wins": 1}, {"grubs": 2, "games": 1, "wins": 0},
                          {"grubs": 3, "games": 1, "wins": 1}]


def test_slim_game_keeps_team_objectives():
    from elise.ingest.stats import slim_game
    g = with_teams(game(True), objectives({"dragon"}), objectives())
    assert slim_game(g)["match"]["info"]["teams"] == g["match"]["info"]["teams"]


def test_rune_pages_ignore_the_order_secondary_runes_were_picked_in():
    # Riot lists secondary runes in click order; the same page must count once, in slot order.
    games = []
    for order in ((9111, 8014), (8014, 9111)):
        g = game(True)
        g["match"]["info"]["participants"][0]["perks"]["styles"][1]["selections"] = [
            {"perk": r} for r in order]
        games.append(g)
    pages = summary(games)["rune_pages"]
    assert len(pages) == 1
    assert pages[0]["games"] == 2
    assert pages[0]["runes"][-2:] == ["Triumph", "Coup de Grace"]
