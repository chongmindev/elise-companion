"""Summarize the downloaded Elise jungle games into data/stats/elise.json.

Usage: uv run python scripts/build_stats.py

Reads .cache/riot/ (from pull_elise_games.py). The output has no player names, PUUIDs
or match IDs, so it is safe to commit. Never hand-edit the output; re-run this instead.
"""

import json
from pathlib import Path

import httpx

from elise import paths
from elise.ingest.ddragon import DataDragon
from elise.ingest.stats import ItemKinds, summarize

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    riot = paths.cache_dir() / "riot"
    index = json.loads((riot / "elise_games.json").read_text(encoding="utf-8"))
    dd = DataDragon(httpx.Client(timeout=20), paths.cache_dir())
    version = dd.latest_version()

    def games():
        for g in index:
            mid = g["match_id"]
            try:
                match = json.loads((riot / "matches" / f"{mid}.json").read_text("utf-8"))
                timeline = json.loads((riot / "timelines" / f"{mid}.json").read_text("utf-8"))
            except (OSError, ValueError):
                continue
            if "__missing__" in match or "__missing__" in timeline:
                continue
            yield {"patch": g["patch"], "match": match, "timeline": timeline}

    summary = summarize(
        games(),
        ItemKinds(dd.data_file(version, "item.json")),
        dd.data_file(version, "runesReforged.json"),
        dd.data_file(version, "summoner.json"),
    )
    out = {
        "source": "Riot API (Match-V5): KR solo queue, Challenger/Grandmaster/Master players "
                  "with 50,000+ Elise mastery, Elise played in the jungle, last 60 days",
        "names_from_ddragon": version,
        **summary,
    }
    path = paths.data_dir() / "stats" / "elise.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {path.relative_to(ROOT)}: {summary['games']} games ({summary['wins']} wins)")


if __name__ == "__main__":
    main()
