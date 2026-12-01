"""Turn downloaded Elise jungle games into a summary with no player details.

Every list is sorted by games played, and each row carries `games` and `wins` so the
reader can work out the win rate and judge the sample size.
"""

from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from itertools import combinations
from pathlib import Path
from typing import Any

from elise.ingest.riot import elise_jungler, read_cached

SKILLS = {1: "Q", 2: "W", 3: "E"}
START_SECONDS = 60  # purchases before this count as the starting items
POSITION_ROLES = {"TOP": "top", "JUNGLE": "jungle", "MIDDLE": "mid", "BOTTOM": "bot",
                  "UTILITY": "support"}  # Match-V5 teamPosition -> content role
CORE_SIZE = 3
# Match-V5 team objectives, in roughly the order they happen in a game.
OBJECTIVES = {"champion": "First blood", "tower": "First tower", "horde": "First grub",
              "dragon": "First dragon", "riftHerald": "Rift Herald", "baron": "First Baron",
              "inhibitor": "First inhibitor"}
MAX_RANK = 5


class ItemKinds:
    """Classifies items using Data Dragon's item.json."""

    def __init__(self, item_json: dict):
        self.items = {int(k): v for k, v in item_json["data"].items()}

    def name(self, item_id: int) -> str:
        return self.items.get(item_id, {}).get("name", str(item_id))

    def tags(self, item_id: int) -> set[str]:
        return set(self.items.get(item_id, {}).get("tags", []))

    def boots(self, item_id: int) -> bool:
        """Tier-2 boots: the ones built straight from plain Boots (1001)."""
        return "1001" in self.items.get(item_id, {}).get("from", [])

    def completed(self, item_id: int) -> bool:
        """A finished item: builds into nothing, isn't boots, a consumable or a trinket."""
        item = self.items.get(item_id)
        if not item or item.get("into"):
            return False
        if self.tags(item_id) & {"Boots", "Consumable", "Trinket", "Jungle"}:
            return False
        return item["gold"]["total"] >= 2000


def _events(timeline: dict, pid: int) -> list[dict]:
    return [e for f in timeline["info"]["frames"] for e in f["events"]
            if e.get("participantId") == pid]


def purchases(timeline: dict, pid: int) -> list[tuple[int, int]]:
    """[(seconds, item id)] in order, with undone purchases removed."""
    bought: list[tuple[int, int]] = []
    for e in _events(timeline, pid):
        if e["type"] == "ITEM_PURCHASED":
            bought.append((e["timestamp"] // 1000, e["itemId"]))
        elif e["type"] == "ITEM_UNDO" and e.get("beforeId"):
            for i in range(len(bought) - 1, -1, -1):
                if bought[i][1] == e["beforeId"]:
                    del bought[i]
                    break
    return bought


def skill_order(timeline: dict, pid: int) -> list[int]:
    return [e["skillSlot"] for e in _events(timeline, pid) if e["type"] == "SKILL_LEVEL_UP"]


def max_order(slots: list[int]) -> str:
    """Order Q/W/E reach max rank; skills not maxed are ranked by points, then by first pick."""
    points: Counter[int] = Counter()
    maxed: list[int] = []
    for s in slots:
        if s in SKILLS:
            points[s] += 1
            if points[s] == MAX_RANK:
                maxed.append(s)
    first = {s: slots.index(s) if s in slots else len(slots) for s in SKILLS}
    rest = sorted((s for s in SKILLS if s not in maxed), key=lambda s: (-points[s], first[s]))
    return "".join(SKILLS[s] for s in maxed + rest)


class _Tally:
    def __init__(self) -> None:
        self.games: Counter = Counter()
        self.wins: Counter = Counter()

    def add(self, key: Any, win: bool) -> None:
        self.games[key] += 1
        self.wins[key] += win

    def rows(self, top: int | None, fmt) -> list[dict]:
        """fmt(key) -> the row's descriptive fields; games and wins are added."""
        ranked = sorted(self.games, key=lambda k: (-self.games[k], str(k)))
        return [{**fmt(k), "games": self.games[k], "wins": self.wins[k]} for k in ranked[:top]]


def summarize(games: Iterable[dict], items: ItemKinds, runes: list[dict], spells: dict,
              top: int = 10, mastery: Callable[[str], int | None] | None = None,
              top_players: int = 10, min_player_games: int = 20,
              shards: dict[int, str] | None = None) -> dict:
    """games: [{"patch", "match", "timeline"}] for Elise jungle games.

    With `mastery` (PUUID -> Elise mastery points), "top_players" lists the `top_players`
    highest-mastery players with `min_player_games`+ games, each with their usual build.
    Rank is among every player in the games; rows carry no PUUID.
    `shards` names the stat shards (stat shard id -> name, from CommunityDragon).
    """
    rune_names = {r["id"]: r["name"] for style in runes for slot in style["slots"]
                  for r in slot["runes"]}
    style_names = {style["id"]: style["name"] for style in runes}
    # Riot lists a style's runes in the order the player clicked them; sort by slot so the
    # same page always has the same key.
    rune_slot = {r["id"]: i for style in runes for i, slot in enumerate(style["slots"])
                 for r in slot["runes"]}
    spell_names = {int(s["key"]): s["name"] for s in spells["data"].values()}
    names = {k: _Tally() for k in ("patches", "keystones", "rune_pages", "summoner_spells",
                                   "starting_items", "first_item", "core_items", "boots",
                                   "skill_max", "first_three_skills", "vs_jungler", "with_ally",
                                   "tiers")}
    ally_positions: dict[str, Counter] = {}
    firsts = {k: {side: _Tally() for side in ("us", "them")} for k in OBJECTIVES}
    grubs = _Tally()
    by_player: dict[str, list[dict]] = {}
    total = wins = 0
    for g in games:
        parts = g["match"]["info"]["participants"]
        me = next(p for p in parts if p["championName"] == "Elise" and p["teamPosition"] == "JUNGLE")
        win = bool(me["win"])
        total += 1
        wins += win
        names["patches"].add(g["patch"], win)
        if "tier" in g:
            names["tiers"].add(g["tier"], win)

        primary, secondary = me["perks"]["styles"][0], me["perks"]["styles"][1]
        picks = [s["perk"] for style in (primary, secondary)
                 for s in sorted(style["selections"],
                                 key=lambda s: rune_slot.get(s["perk"], 99))]
        names["keystones"].add(picks[0], win)
        stat = me["perks"].get("statPerks", {})
        shard_ids = tuple(stat[k] for k in ("offense", "flex", "defense") if k in stat)
        names["rune_pages"].add((primary["style"], secondary["style"], tuple(picks), shard_ids),
                                win)
        names["summoner_spells"].add(tuple(sorted((me["summoner1Id"], me["summoner2Id"]),
                                                  key=lambda i: spell_names.get(i, str(i)))), win)

        bought = purchases(g["timeline"], me["participantId"])
        start = sorted((i for t, i in bought
                        if t < START_SECONDS and "Trinket" not in items.tags(i)),
                       key=items.name)
        if start:
            names["starting_items"].add(tuple(start), win)
        core: list[int] = []
        for _, i in bought:
            if items.completed(i) and i not in core:
                core.append(i)
        if core:
            names["first_item"].add(core[0], win)
        if len(core) >= CORE_SIZE:
            names["core_items"].add(tuple(core[:CORE_SIZE]), win)
        boots = next((i for _, i in bought if items.boots(i)), None)
        if boots:
            names["boots"].add(boots, win)
        if mastery and me.get("puuid"):
            by_player.setdefault(me["puuid"], []).append(
                {"win": win, "keystone": picks[0], "first": core[0] if core else None,
                 "core": tuple(core[:CORE_SIZE]) if len(core) >= CORE_SIZE else None,
                 "tier": g.get("tier")})

        slots = skill_order(g["timeline"], me["participantId"])
        names["skill_max"].add(max_order(slots), win)
        first3 = "".join(SKILLS.get(s, "R") for s in slots[:3])
        if len(first3) == 3:
            names["first_three_skills"].add(first3, win)

        enemy = next((p for p in parts if p["teamId"] != me["teamId"]
                      and p["teamPosition"] == "JUNGLE"), None)
        if enemy:
            names["vs_jungler"].add(enemy["championName"], win)
        teams = {t["teamId"]: t.get("objectives", {})
                 for t in g["match"]["info"].get("teams", [])}
        if me["teamId"] in teams:
            ours = teams[me["teamId"]]
            theirs = next((o for t, o in teams.items() if t != me["teamId"]), {})
            for k in OBJECTIVES:
                for side, objs in (("us", ours), ("them", theirs)):
                    if objs.get(k, {}).get("first"):
                        firsts[k][side].add(k, win)
            if "horde" in ours:
                grubs.add(ours["horde"].get("kills", 0), win)
        for ally in parts:
            if ally["teamId"] == me["teamId"] and ally is not me:
                names["with_ally"].add(ally["championName"], win)
                ally_positions.setdefault(ally["championName"], Counter())[
                    ally["teamPosition"]] += 1

    def page(key: tuple) -> dict:
        p, sec, picks, shard_ids = key
        return {"primary": style_names.get(p, str(p)), "primary_id": p,
                "secondary": style_names.get(sec, str(sec)), "secondary_id": sec,
                "runes": [rune_names.get(r, str(r)) for r in picks], "rune_ids": list(picks),
                "shards": [(shards or {}).get(i, str(i)) for i in shard_ids],
                "shard_ids": list(shard_ids)}

    def one(names_of):
        return lambda k: {"id": k, "name": names_of(k)}

    def many(field, names_of):
        return lambda k: {field: [names_of(i) for i in k], "ids": list(k)}

    def rune_name(r: int) -> str:
        return rune_names.get(r, str(r))

    def spell_name(i: int) -> str:
        return spell_names.get(i, str(i))

    return {
        "games": total,
        "wins": wins,
        "patches": sorted(names["patches"].rows(None, lambda k: {"patch": k}),
                          key=lambda r: tuple(int(x) for x in r["patch"].split("."))),
        "tiers": sorted(names["tiers"].rows(None, lambda k: {"tier": k}),
                        key=lambda r: _tier_rank(r["tier"])),
        "keystones": names["keystones"].rows(top, one(rune_name)),
        "rune_pages": names["rune_pages"].rows(top, page),
        "summoner_spells": names["summoner_spells"].rows(top, many("spells", spell_name)),
        "starting_items": names["starting_items"].rows(top, many("items", items.name)),
        "first_item": names["first_item"].rows(top, one(items.name)),
        "core_items": names["core_items"].rows(top, many("items", items.name)),
        "boots": names["boots"].rows(top, one(items.name)),
        "skill_max": names["skill_max"].rows(top, lambda k: {"order": k}),
        "first_three_skills": names["first_three_skills"].rows(top, lambda k: {"order": k}),
        "vs_jungler": names["vs_jungler"].rows(None, lambda k: {"champion": k}),
        "with_ally": names["with_ally"].rows(None, lambda k: {
            "champion": k, "role": _usual_role(ally_positions[k])}),
        "objectives": [
            {"key": k, "objective": label,
             **{side: {"games": t.games.get(k, 0), "wins": t.wins.get(k, 0)}
                for side, t in firsts[k].items()}}
            for k, label in OBJECTIVES.items()
            if any(t.games.get(k) for t in firsts[k].values())],
        "grubs": sorted(grubs.rows(None, lambda k: {"grubs": k}), key=lambda r: r["grubs"]),
        "top_players": _top_players(by_player, mastery, items, rune_name, top_players,
                                    min_player_games) if mastery else [],
    }


def _usual(values: Iterable) -> tuple[Any, int] | None:
    """The most common non-empty value and how many times it appears."""
    counts = Counter(v for v in values if v is not None)
    return counts.most_common(1)[0] if counts else None


def _top_players(by_player: dict[str, list[dict]], mastery: Callable[[str], int | None],
                 items: ItemKinds, rune_name: Callable[[int], str], count: int,
                 min_games: int) -> list[dict]:
    points = {p: mastery(p) or 0 for p in by_player}
    ranked = sorted(by_player, key=lambda p: -points[p])
    out = []
    for rank, p in enumerate(ranked, 1):
        games = by_player[p]
        if len(games) < min_games:
            continue
        keystone = _usual(g["keystone"] for g in games)
        first = _usual(g["first"] for g in games)
        core = _usual(g["core"] for g in games)
        tier = _usual(g["tier"] for g in games)
        out.append({
            "rank": rank, "mastery": round(points[p] / 1_000_000, 1),
            "tier": tier[0] if tier else None,
            "games": len(games), "wins": sum(g["win"] for g in games),
            "keystone": {"id": keystone[0], "name": rune_name(keystone[0]), "games": keystone[1]},
            "first_item": first and {"id": first[0], "name": items.name(first[0]),
                                     "games": first[1]},
            "core": core and {"ids": list(core[0]), "items": [items.name(i) for i in core[0]],
                              "games": core[1]},
        })
        if len(out) == count:
            break
    return out


APEX_LABEL = "Master+"  # games from the Challenger/Grandmaster/Master pulls, before tiers were saved
TIER_ORDER = [APEX_LABEL] + [f"{t} {d}" for t in ("Diamond", "Emerald", "Platinum")
                             for d in ("I", "II", "III", "IV")]


MASTERY_STEPS = [100_000, 300_000, 500_000, 1_000_000]  # stats page "Elise mastery" filter


def mastery_label(points: int) -> str:
    """100_000 -> "100k+", 1_000_000 -> "1M+"."""
    if points >= 1_000_000:
        return f"{points / 1_000_000:g}M+"
    return f"{points / 1_000:g}k+"


def _tier_rank(label: str) -> tuple:
    return (TIER_ORDER.index(label) if label in TIER_ORDER else len(TIER_ORDER), label)


def tiers_key(labels) -> str:
    """Key for a mix of tiers in "by_tier": labels best first, joined by "|"."""
    return "|".join(sorted(set(labels), key=_tier_rank))


def tier_subsets(labels: list[str]) -> list[tuple[str, ...]]:
    """Every mix of `labels` (each best first) except all of them, smallest mixes first."""
    ordered = sorted(set(labels), key=_tier_rank)
    return [c for n in range(1, len(ordered)) for c in combinations(ordered, n)]


def _usual_role(positions: Counter) -> str | None:
    """Most common Match-V5 position ("UTILITY") as a content role ("support")."""
    pos = min(positions, key=lambda p: (-positions[p], p))
    return POSITION_ROLES.get(pos)


def slim_game(g: dict) -> dict:
    """A game cut down to what summarize reads (Elise's team, the enemy jungler and
    Elise's events), so many games fit in memory at once."""
    everyone = g["match"]["info"]["participants"]
    me = next(p for p in everyone if p["championName"] == "Elise"
              and p["teamPosition"] == "JUNGLE")
    parts = [p for p in everyone if p["teamId"] == me["teamId"] or p["teamPosition"] == "JUNGLE"]
    events = _events(g["timeline"], me["participantId"])
    info = {"participants": parts}
    if "teams" in g["match"]["info"]:
        info["teams"] = [{"teamId": t["teamId"], "objectives": t.get("objectives", {})}
                         for t in g["match"]["info"]["teams"]]
    return {**g, "match": {"info": info},
           "timeline": {"info": {"frames": [{"events": events}]}}}


def tier_label(tier: str | None) -> str:
    """Index tier ("diamond I", "master", or None for old games) as shown on the page."""
    if tier is None or tier in ("challenger", "grandmaster", "master"):
        return APEX_LABEL
    name, _, division = tier.partition(" ")
    return f"{name.title()} {division}".strip()


def cached_games(riot_dir: Path, since_ms: int, tiers: dict[str, str] | None = None,
                 indexed_at: float | None = None, pending: str | None = None,
                 only_tier: str | None = None) -> Iterator[dict]:
    """Elise jungle games saved under riot_dir, played at or after `since_ms`.

    A timeline is only downloaded for an Elise jungle game, so each one marks a game.
    With `tiers` (match ID -> index tier), each game gets a "tier" label, and a game not in
    the index whose timeline was saved after `indexed_at` is skipped: its tier's pull is
    still running, unless `pending` names that tier: then it is counted under it.
    `only_tier` (a label such as "Diamond I") keeps just that tier's games.
    """
    for tl_path in sorted((riot_dir / "timelines").glob("*.json*")):
        mid = tl_path.name.split(".")[0]
        tier = tiers.get(mid) if tiers is not None else None
        if (tiers is not None and mid not in tiers and indexed_at is not None
                and tl_path.stat().st_mtime > indexed_at):
            if pending is None:
                continue
            tier = pending
        if only_tier is not None and tier_label(tier) != only_tier:
            continue
        match = read_cached(riot_dir / "matches" / f"{mid}.json")
        if not match or "__missing__" in match or not elise_jungler(match):
            continue
        if match["info"].get("gameCreation", 0) < since_ms:
            continue
        timeline = read_cached(riot_dir / "timelines" / f"{mid}.json")
        if not timeline or "__missing__" in timeline:
            continue
        patch = ".".join(match["info"]["gameVersion"].split(".")[:2])
        game = {"patch": patch, "match": match, "timeline": timeline}
        if tiers is not None:
            game["tier"] = tier_label(tier)
        yield game


def ddragon_champion_ids(rows: list[dict], ids: Iterable[str]) -> list[dict]:
    """Match-V5 champion names can differ from Data Dragon IDs in case ("FiddleSticks")."""
    by_lower = {i.lower(): i for i in ids}
    return [{**r, "champion": by_lower.get(r["champion"].lower(), r["champion"])} for r in rows]


def cached_mastery(riot_dir: Path, champion_key: int) -> Callable[[str], int | None]:
    """PUUID -> mastery points on that champion, from the mastery checks the pull saved."""
    def points(puuid: str) -> int | None:
        data = read_cached(riot_dir / "mastery" / str(champion_key) / f"{puuid}.json")
        return data.get("championPoints") if isinstance(data, dict) else None
    return points
