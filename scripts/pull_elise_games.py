"""Pull high-elo Korean solo-queue Elise jungle games (and their timelines) into .cache/riot/.

Usage: uv run python scripts/pull_elise_games.py [--min-points 50000] [--days 60]
           [--tiers challenger,grandmaster,master,diamond]

Tiers are done one group at a time, best first (Diamond goes I, II, III, IV), so the top
players' games arrive first. Safe to stop and re-run: every response is cached, so a re-run
picks up where it left off. Games are added to the index at .cache/riot/elise_games.json,
each tagged with the tier the player was in when pulled.
"""

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import httpx

from elise import paths
from elise.ingest.ddragon import DataDragon
from elise.ingest.pull import DAY_MS, collect, merge_index, pick_players
from elise.ingest.riot import DEV_KEY_LIMITS, RateLimiter, RiotClient, RiotError, load_api_key

ROOT = Path(__file__).resolve().parents[1]
APEX = ("challenger", "grandmaster", "master")
DIVISIONS = ("I", "II", "III", "IV")
MIN_FREE_GB = 0.5


class DiskFull(Exception):
    pass


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def check_disk() -> None:
    free = shutil.disk_usage(paths.cache_dir()).free / 1e9
    if free < MIN_FREE_GB:
        raise DiskFull(f"only {free:.2f} GB free on disk; stopping before it fills up")


def groups(tiers: list[str]) -> list[tuple[str, str | None]]:
    """(tier, division) in the order to pull them; division is None for apex tiers."""
    out: list[tuple[str, str | None]] = []
    for t in tiers:
        out += [(t, None)] if t in APEX else [(t, d) for d in DIVISIONS]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-points", type=int, default=50_000)
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--tiers", default="challenger,grandmaster",
                    help="comma-separated: challenger, grandmaster, master, diamond, emerald...")
    args = ap.parse_args()
    tiers = [t.strip().lower() for t in args.tiers.split(",") if t.strip()]

    out = paths.cache_dir() / "riot" / "elise_games.json"
    index = json.loads(out.read_text(encoding="utf-8")) if out.exists() else []

    def save(games: list[dict]) -> None:
        nonlocal index
        check_disk()
        index = merge_index(index, games)
        out.write_text(json.dumps(index, indent=1), encoding="utf-8")

    def progress(msg: str) -> None:
        log(msg)
        check_disk()

    http = httpx.Client(timeout=20)
    now = int(time.time() * 1000)
    start_time = (now - args.days * DAY_MS) // 1000
    total = 0
    try:
        key = load_api_key(ROOT / ".env")
        dd = DataDragon(http, paths.cache_dir())
        elise = dd.champion_keys(dd.latest_version())["Elise"]
        riot = RiotClient(http, key, paths.cache_dir(), RateLimiter(DEV_KEY_LIMITS), note=log,
                          reload_key=lambda: load_api_key(ROOT / ".env"),
                         before_write=check_disk)

        for tier, division in groups(tiers):
            name = f"{tier} {division}" if division else tier
            entries = riot.division_entries(tier, division) if division else riot.ladder(tier)
            puuids = [e["puuid"] for e in entries if e.get("puuid")]
            log(f"{name}: {len(puuids)} players; checking Elise mastery")
            masteries = {}
            for n, p in enumerate(puuids, 1):
                masteries[p] = riot.mastery(p, elise)
                if n % 50 == 0:
                    progress(f"{name} mastery {n}/{len(puuids)}")
            players = pick_players(masteries, now, args.min_points, args.days)
            log(f"{name}: {len(players)} players with {args.min_points:,}+ Elise points who "
                f"played her in the last {args.days} days")
            games = collect(riot, players, start_time, progress=progress)
            save([{**g, "tier": name} for g in games])
            total += len(games)
            log(f"{name} done: {len(games)} Elise jungle games. Index: {out}")
    except (RiotError, DiskFull) as e:
        log(f"Stopped: {e}")
        sys.exit(1)

    log(f"Done: {total} Elise jungle games from {', '.join(tiers)}. Index has {len(index)}.")


if __name__ == "__main__":
    main()
