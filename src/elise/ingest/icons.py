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


class IconCache:
    def __init__(self, client: httpx.Client, cache_dir: Path, version: str | None):
        self.client = client
        self.cache_dir = cache_dir
        self.version = version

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
        if self.version is None:
            raise IngestError("no Data Dragon version (offline), so no champion icons")
        return self._get(
            f"{BASE}/cdn/{self.version}/img/champion/{champion_id}.png",
            self.cache_dir / "ddragon" / self.version / "img" / "champion" / f"{champion_id}.png",
        )
