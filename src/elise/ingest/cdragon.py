"""Rune stat shards (Adaptive Force, Health, ...) from CommunityDragon.

Data Dragon's runesReforged.json leaves out the three stat shards on a rune page, so their
names, icons and in-game text come from CommunityDragon's perks.json, cached on disk.
"""

from pathlib import Path
from typing import Any

import httpx

from elise.ingest.ddragon import DataDragon, IngestError
from elise.ingest.descriptions import plain_text

GAME_DATA = "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/default"
_ASSETS = "/lol-game-data/assets/"


def perks(client: httpx.Client, cache_dir: Path,
          locale: str = "default") -> list[dict[str, Any]]:
    """Every rune, from cache_dir/cdragon/perks.json or downloaded once. `locale` like
    "ko_kr" gives names and descriptions in that language."""
    suffix = "" if locale == "default" else f".{locale}"
    path = cache_dir / "cdragon" / f"perks{suffix}.json"
    cached = DataDragon._read(path)
    if cached is not None:
        return cached
    url = f"{GAME_DATA.removesuffix('/default')}/{locale}/v1/perks.json"
    try:
        response = client.get(url)
        response.raise_for_status()
        data = response.json()
    except (httpx.HTTPError, ValueError) as e:
        raise IngestError(f"could not fetch {url}: {e}") from e
    DataDragon._write(path, data)
    return data


def stat_shards(perks_json: list[dict]) -> dict[int, dict[str, str]]:
    """{shard id: {"name", "desc" (plain text), "icon" (URL)}} for the stat shards only."""
    out = {}
    for p in perks_json:
        icon = p.get("iconPath", "")
        if "/StatMods/" not in icon:
            continue
        out[p["id"]] = {"name": p["name"], "desc": plain_text(p.get("shortDesc", "")),
                        "icon": f"{GAME_DATA}/{icon.removeprefix(_ASSETS).lower()}"}
    return out
