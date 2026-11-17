"""Data Dragon (Riot's static data CDN) client with an on-disk cache."""

import json
import os
import tempfile
from pathlib import Path
from typing import Any

import httpx

BASE = "https://ddragon.leagueoflegends.com"


class IngestError(Exception):
    pass


def _parse_versions(data: Any) -> str:
    if isinstance(data, list) and data and isinstance(data[0], str):
        return data[0]
    raise IngestError("unexpected versions.json shape")


def _parse_champions(data: Any) -> dict[str, str]:
    try:
        return {c["id"]: c["name"] for c in data["data"].values()}
    except (KeyError, TypeError, AttributeError) as e:
        raise IngestError(f"unexpected champion.json shape: {e!r}") from e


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
        """Atomic write, so an interrupted run never leaves a truncated cache file."""
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(tmp, path)

    @staticmethod
    def _read(path: Path) -> Any | None:
        """Cached JSON, or None if missing or unreadable."""
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def latest_version(self) -> str:
        """Newest patch version; falls back to the last cached list when offline."""
        cached = self.root / "versions.json"
        try:
            data = self._get_json(f"{BASE}/api/versions.json")
            version = _parse_versions(data)
            self._write(cached, data)
            return version
        except IngestError:
            data = self._read(cached)
            if data is None:
                raise
            return _parse_versions(data)

    def champion_names(self, version: str, locale: str = "en_US") -> dict[str, str]:
        """{Data Dragon ID: display name in `locale`} (e.g. "ko_KR" for Korean).
        Cached per version and locale; a valid cache is never re-fetched."""
        cached = self.root / version / locale / "champion.json"
        data = self._read(cached)
        if data is not None:
            try:
                return _parse_champions(data)
            except IngestError:
                pass  # corrupt cache: fetch again
        data = self._get_json(f"{BASE}/cdn/{version}/data/{locale}/champion.json")
        names = _parse_champions(data)
        self._write(cached, data)
        return names
