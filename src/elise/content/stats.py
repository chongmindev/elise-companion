"""Read the generated high-elo summary (data/stats/elise.json, from scripts/build_stats.py)."""

import json
from pathlib import Path


def load_stats(path: Path) -> dict | None:
    """The summary, or None when it hasn't been built yet or can't be read."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and data.get("games") else None
