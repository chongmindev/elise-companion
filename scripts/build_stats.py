"""Summarize the downloaded Elise jungle games into data/stats/elise.json.

Usage: uv run python scripts/build_stats.py

Reads every Elise jungle game saved in .cache/riot/ (from pull_elise_games.py), labelled
with its tier from the index. Games of a tier still being pulled (not yet in the index)
are left out until that tier finishes. The output has no player names, PUUIDs
or match IDs (top players appear only by mastery rank), so it is safe to commit. Never hand-edit the output; re-run this instead.
"""

import argparse
import json
import time
from pathlib import Path

import httpx

from elise import paths
from elise.ingest.ddragon import DataDragon
from elise.ingest.stats import (
    ItemKinds,
    cached_games,
    cached_mastery,
    ddragon_champion_ids,
    summarize,
    tier_label,
)

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=90, help="only games from the last N days")
    ap.add_argument("--pending", metavar="TIER",
                    help='count games of a division still being pulled, e.g. "diamond I"')
    args = ap.parse_args()
    riot = paths.cache_dir() / "riot"
    since = int(time.time() * 1000) - args.days * 86_400_000
    dd = DataDragon(httpx.Client(timeout=20), paths.cache_dir())
    version = dd.latest_version()

    index_path = riot / "elise_games.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else []
    tiers = {g["match_id"]: g.get("tier") for g in index}
    indexed_at = index_path.stat().st_mtime if index_path.exists() else None

    summary = summarize(
        cached_games(riot, since, tiers=tiers, indexed_at=indexed_at,
                      pending=args.pending),
        ItemKinds(dd.data_file(version, "item.json")),
        dd.data_file(version, "runesReforged.json"),
        dd.data_file(version, "summoner.json"),
        mastery=cached_mastery(riot, dd.champion_keys(version)["Elise"]),
    )
    summary["vs_jungler"] = ddragon_champion_ids(summary["vs_jungler"],
                                                 dd.champion_names(version))
    out = {
        "source": "Riot API (Match-V5): KR solo queue, "
                  f"{' and '.join(r['tier'] for r in summary['tiers'])} players "
                  "with 20,000+ Elise mastery, Elise played in the jungle, "
                  f"last {args.days} days"
                  + (f" ({tier_label(args.pending)} still downloading)" if args.pending else ""),
        "names_from_ddragon": version,
        **summary,
    }
    path = paths.data_dir() / "stats" / "elise.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {path.relative_to(ROOT)}: {summary['games']} games ({summary['wins']} wins)")


if __name__ == "__main__":
    main()
