"""Find high-elo Elise junglers and collect their recent solo-queue Elise jungle games."""

from collections.abc import Callable

from elise.ingest.riot import elise_jungler

EARLY_SKIP = 15  # stop on a player whose first 15 games have no Elise jungle game
RARE_CHECK, RARE_MIN = 30, 3  # ...or fewer than 3 in their first 30: not worth 100 requests
DAY_MS = 86_400_000


def pick_players(masteries: dict[str, dict | None], now_ms: int, min_points: int,
                 days: int) -> list[str]:
    """Players with enough Elise mastery who played her recently, most points first."""
    keep = [(m["championPoints"], p) for p, m in masteries.items()
            if m and m["championPoints"] >= min_points
            and now_ms - m["lastPlayTime"] <= days * DAY_MS]
    return [p for _, p in sorted(keep, reverse=True)]


def collect(client, players: list[str], start_time: int,
            progress: Callable[[str], None] = lambda s: None) -> list[dict]:
    games: list[dict] = []
    seen: set[str] = set()
    for n, puuid in enumerate(players, 1):
        found = 0
        for i, mid in enumerate(client.match_ids(puuid, start_time)):
            if (i >= EARLY_SKIP and found == 0) or (i >= RARE_CHECK and found < RARE_MIN):
                break
            if mid in seen:
                found += 1
                continue
            match = client.match(mid)
            if match is None:
                continue
            elise = elise_jungler(match)
            if elise is None:
                continue
            seen.add(mid)
            found += 1
            client.timeline(mid)
            games.append({
                "match_id": mid,
                "puuid": elise["puuid"],
                "win": elise.get("win"),
                "patch": ".".join(match["info"]["gameVersion"].split(".")[:2]),
            })
        progress(f"player {n}/{len(players)}: {found} Elise jungle games (total {len(games)})")
    return games


def merge_index(old: list[dict], new: list[dict]) -> list[dict]:
    """Old index plus new games; a game in both takes the new entry, in its old place."""
    fresh = {g["match_id"]: g for g in new}
    merged = [fresh.pop(g["match_id"], g) for g in old]
    return merged + [g for g in new if g["match_id"] in fresh]
