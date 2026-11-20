"""Pull high-elo Korean solo-queue Elise jungle games (and their timelines) into .cache/riot/.

Usage: uv run python scripts/pull_elise_games.py [--min-points 50000] [--days 60] [--master]

Safe to stop and re-run: every response is cached, so a re-run picks up where it left off.
Writes an index of the games found to .cache/riot/elise_games.json.
"""

import argparse
import json
import sys
import time
from pathlib import Path

import httpx

from elise import paths
from elise.ingest.ddragon import DataDragon
from elise.ingest.pull import DAY_MS, collect, pick_players
from elise.ingest.riot import DEV_KEY_LIMITS, RateLimiter, RiotClient, RiotError, load_api_key

ROOT = Path(__file__).resolve().parents[1]


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-points", type=int, default=50_000)
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--master", action="store_true", help="also scan Master (10k players, slow)")
    args = ap.parse_args()

    http = httpx.Client(timeout=20)
    try:
        key = load_api_key(ROOT / ".env")
        dd = DataDragon(http, paths.cache_dir())
        elise = dd.champion_keys(dd.latest_version())["Elise"]
        riot = RiotClient(http, key, paths.cache_dir(), RateLimiter(DEV_KEY_LIMITS), note=log,
                          reload_key=lambda: load_api_key(ROOT / ".env"))

        tiers = ["challenger", "grandmaster"] + (["master"] if args.master else [])
        puuids = [e["puuid"] for t in tiers for e in riot.ladder(t) if e.get("puuid")]
        log(f"{len(puuids)} players on the {'/'.join(tiers)} ladder; checking Elise mastery")
        masteries = {}
        for n, p in enumerate(puuids, 1):
            masteries[p] = riot.mastery(p, elise)
            if n % 50 == 0:
                log(f"mastery {n}/{len(puuids)}")

        now = int(time.time() * 1000)
        players = pick_players(masteries, now, args.min_points, args.days)
        log(f"{len(players)} players with {args.min_points:,}+ Elise points who played her "
            f"in the last {args.days} days")
        games = collect(riot, players, start_time=(now - args.days * DAY_MS) // 1000,
                        progress=log)
    except RiotError as e:
        log(f"Stopped: {e}")
        sys.exit(1)

    out = paths.cache_dir() / "riot" / "elise_games.json"
    out.write_text(json.dumps(games, indent=1), encoding="utf-8")
    wins = sum(1 for g in games if g["win"])
    log(f"Done: {len(games)} Elise jungle games ({wins} wins) from {len(players)} players. "
        f"Index: {out}")


if __name__ == "__main__":
    main()
