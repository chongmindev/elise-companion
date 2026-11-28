"""Icon images (champion squares, Elise's ability icons) with an on-disk cache.

Champion icons come from Data Dragon. Data Dragon only has Elise's human-form spells, so
ability icons come from CommunityDragon, which has both forms.
"""

import os
import tempfile
from pathlib import Path

import httpx

from elise.ingest.ddragon import BASE, IngestError

CDRAGON = "https://raw.communitydragon.org/latest/game/assets/characters/elise/hud/icons2d"
ABILITY_ICONS = frozenset({
    "elisehumanq", "elisehumanw", "elisehumane", "elisespiderq", "elisespiderw",
    "elisespidere", "eliser", "elisepassive",
})


def spell_image_names(summoner_json: dict) -> dict[int, str]:
    """{summoner spell key (the number the Riot API uses): image name, e.g. "SummonerFlash"}."""
    return {int(s["key"]): s["image"]["full"].removesuffix(".png")
            for s in summoner_json["data"].values()}


def rune_icon_paths(runes_json: list) -> dict[int, str]:
    """{rune or rune-tree id: icon path under {BASE}/cdn/img/} from runesReforged.json."""
    paths = {style["id"]: style["icon"] for style in runes_json}
    for style in runes_json:
        for slot in style["slots"]:
            paths |= {r["id"]: r["icon"] for r in slot["runes"]}
    return paths


class IconCache:
    def __init__(self, client: httpx.Client, cache_dir: Path, version: str | None,
                 spells: dict[int, str] | None = None, runes: dict[int, str] | None = None,
                 shards: dict[int, str] | None = None):
        self.client = client
        self.cache_dir = cache_dir
        self.version = version
        self.spells = spells or {}  # from spell_image_names()
        self.runes = runes or {}  # from rune_icon_paths()
        self.shards = shards or {}  # stat shard id: CommunityDragon icon URL

    def _versioned(self, kind: str, name: str) -> Path:
        if self.version is None:
            raise IngestError(f"no Data Dragon version (offline), so no {kind} icons")
        return self._get(
            f"{BASE}/cdn/{self.version}/img/{kind}/{name}.png",
            self.cache_dir / "ddragon" / self.version / "img" / kind / f"{name}.png",
        )

    def _get(self, url: str, path: Path) -> Path:
        if path.is_file() and path.stat().st_size > 0:
            return path
        try:
            response = self.client.get(url)
            response.raise_for_status()
        except httpx.HTTPError as e:
            raise IngestError(f"could not fetch {url}: {e}") from e
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        with os.fdopen(fd, "wb") as f:
            f.write(response.content)
        os.replace(tmp, path)
        return path

    def ability(self, name: str) -> Path:
        """One of ABILITY_ICONS; anything else raises KeyError before any fetch."""
        if name not in ABILITY_ICONS:
            raise KeyError(name)
        return self._get(f"{CDRAGON}/{name}.png", self.cache_dir / "cdragon" / "elise" / f"{name}.png")

    def champion(self, champion_id: str) -> Path:
        """Square icon for a Data Dragon champion ID (the caller checks the ID is real)."""
        return self._versioned("champion", champion_id)

    def champion_ability(self, kind: str, image: str) -> Path:
        """Another champion's spell or passive icon from Data Dragon (the caller checks
        `image` against championFull.json)."""
        if kind not in ("spell", "passive"):
            raise KeyError(kind)
        return self._versioned(kind, image)

    def item(self, item_id: int) -> Path:
        return self._versioned("item", str(int(item_id)))

    def spell(self, key: int) -> Path:
        """Summoner spell by its numeric key; unknown keys raise KeyError before any fetch."""
        return self._versioned("spell", self.spells[key])

    def rune(self, rune_id: int) -> Path:
        """Rune, rune tree or stat shard by id; unknown ids raise KeyError before any fetch."""
        if rune_id in self.shards:
            return self._get(self.shards[rune_id],
                             self.cache_dir / "cdragon" / "perk" / f"{int(rune_id)}.png")
        icon = self.runes[rune_id]
        return self._get(f"{BASE}/cdn/img/{icon}",
                         self.cache_dir / "ddragon" / "img" / "perk" / f"{int(rune_id)}.png")
