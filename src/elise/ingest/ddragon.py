"""Data Dragon (Riot's static data CDN) client with an on-disk cache."""

import json
from pathlib import Path
from typing import Any

import httpx

BASE = "https://ddragon.leagueoflegends.com"


class IngestError(Exception):
    pass


class DataDragon:
    def __init__(self, client: httpx.Client, cache_dir: Path):
        self.client = client
        self.root = cache_dir / "ddragon"

    def _get_json(self, url: str) -> Any:
        try:
            response = self.client.get(url)
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as e:
            raise IngestError(f"could not fetch {url}: {e}") from e

    @staticmethod
    def _write(path: Path, data: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    def latest_version(self) -> str:
        """Newest patch version; falls back to the last cached list when offline."""
        cached = self.root / "versions.json"
        try:
            versions = self._get_json(f"{BASE}/api/versions.json")
            self._write(cached, versions)
        except IngestError:
            if not cached.exists():
                raise
            versions = json.loads(cached.read_text(encoding="utf-8"))
        return versions[0]

    def champion_names(self, version: str) -> dict[str, str]:
        """{Data Dragon ID: display name}. Cached per version and never re-fetched."""
        cached = self.root / version / "champion.json"
        if cached.exists():
            payload = json.loads(cached.read_text(encoding="utf-8"))
        else:
            payload = self._get_json(f"{BASE}/cdn/{version}/data/en_US/champion.json")
            self._write(cached, payload)
        return {c["id"]: c["name"] for c in payload["data"].values()}
