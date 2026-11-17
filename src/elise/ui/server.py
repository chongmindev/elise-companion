"""`uv run elise`: load content, look up champion names, serve on localhost."""

import sys

import httpx
import uvicorn

from elise import paths
from elise.content.loader import load_content
from elise.content.models import ContentError
from elise.ingest.ddragon import DataDragon, IngestError
from elise.ui.app import create_app


def main() -> None:
    try:
        content = load_content(paths.data_dir())
    except ContentError as e:
        print(f"Content error: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        dd = DataDragon(httpx.Client(timeout=10), paths.cache_dir())
        names = dd.champion_names(dd.latest_version())
    except IngestError as e:
        print(
            f"Warning: offline and no cached champion list ({e}). "
            "Only champions with tip files can be entered.",
            file=sys.stderr,
        )
        names = {cid: cid for cid in content.champions} | {"Elise": "Elise"}

    uvicorn.run(create_app(content, names), host="127.0.0.1", port=8000)
