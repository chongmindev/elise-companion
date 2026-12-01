"""`uv run elise`: load content, look up champion names, serve on localhost."""

import sys

import httpx
import uvicorn

from elise import paths
from elise.content.loader import load_content
from elise.content.models import Content, ContentError
from elise.content.stats import load_stats
from elise.engine.resolve import UnknownChampion, resolve_champion
from elise.ingest.cdragon import perks, stat_shards
from elise.ingest.ddragon import DataDragon, IngestError
from elise.ingest.descriptions import (
    item_costs,
    item_descriptions,
    item_names,
    item_short,
    rune_descriptions,
    rune_names,
    spell_names,
)
from elise.ingest.icons import IconCache, rune_icon_paths, spell_image_names
from elise.ui.abilities import champion_abilities, champion_ability_names
from elise.ui.app import create_app


def _warn_unknown_champion_files(content: Content, names: dict[str, str]) -> None:
    """A tip file keyed by a non-ID name would be silently ignored, so say so at startup."""
    for cid in content.champions:
        if cid in names:
            continue
        try:
            hint = f' Did you mean "{resolve_champion(cid, names)}"?'
        except UnknownChampion:
            hint = ""
        print(
            f'Warning: champions/{cid}.yaml uses "{cid}", which is not a Data Dragon ID, '
            f"so its tips will never show.{hint}",
            file=sys.stderr,
        )


def main() -> None:
    try:
        content = load_content(paths.data_dir())
    except ContentError as e:
        print(f"Content error: {e}", file=sys.stderr)
        sys.exit(1)

    client = httpx.Client(timeout=10)
    try:
        dd = DataDragon(client, paths.cache_dir())
        version = dd.latest_version()
        names = dd.champion_names(version)
        _warn_unknown_champion_files(content, names)
    except IngestError as e:
        print(
            f"Warning: offline and no cached champion list ({e}). "
            "Only champions with tip files can be entered.",
            file=sys.stderr,
        )
        names = {cid: cid for cid in content.champions} | {"Elise": "Elise"}
        version = None

    korean_names: dict[str, str] = {}
    if version is not None:
        try:
            korean_names = dd.champion_names(version, "ko_KR")
        except IngestError as e:
            print(f"Warning: Korean champion names unavailable ({e}). "
                  "English names still work.", file=sys.stderr)

    # Offline, ability icons still work from the cache; the rest need a version.
    spells: dict[int, str] = {}
    runes: dict[int, str] = {}
    if version is not None:
        try:
            spells = spell_image_names(dd.data_file(version, "summoner.json"))
            runes = rune_icon_paths(dd.data_file(version, "runesReforged.json"))
        except (IngestError, KeyError, TypeError, ValueError) as e:
            print(f"Warning: rune and spell icons unavailable ({e}).", file=sys.stderr)
    abilities: dict[str, list[dict]] = {}
    ko_abilities: dict[str, dict[str, str]] = {}
    if version is not None:
        try:
            abilities = champion_abilities(dd.data_file(version, "championFull.json"))
            ko_abilities = champion_ability_names(
                dd.data_file(version, "championFull.json", "ko_KR"))
        except (IngestError, KeyError, TypeError, ValueError) as e:
            print(f"Warning: other champions' ability icons unavailable ({e}).", file=sys.stderr)
    descriptions: dict[str, dict[int, str]] = {}
    if version is not None:
        try:
            item_json = dd.data_file(version, "item.json")
            descriptions = {
                "item": item_descriptions(item_json),
                "item_short": item_short(item_json),
                "item_cost": item_costs(item_json),
                "rune": rune_descriptions(dd.data_file(version, "runesReforged.json"))}
        except (IngestError, KeyError, TypeError, ValueError) as e:
            print(f"Warning: item and rune descriptions unavailable ({e}).", file=sys.stderr)
    shards: dict[int, dict[str, str]] = {}
    try:
        shards = stat_shards(perks(client, paths.cache_dir()))
    except (IngestError, KeyError, TypeError, ValueError) as e:
        print(f"Warning: rune stat shards unavailable ({e}).", file=sys.stderr)
    descriptions.setdefault("rune", {}).update({i: s["desc"] for i, s in shards.items()})
    # Korean names and descriptions for the Korean page (the default language).
    ko_riot: dict[str, dict[int, str]] = {}
    ko_descriptions: dict[str, dict[int, str]] = {}
    if version is not None:
        try:
            ko_items = dd.data_file(version, "item.json", "ko_KR")
            ko_runes = dd.data_file(version, "runesReforged.json", "ko_KR")
            ko_riot = {"item": item_names(ko_items), "rune": rune_names(ko_runes),
                       "spell": spell_names(dd.data_file(version, "summoner.json", "ko_KR"))}
            ko_descriptions = {"item": item_descriptions(ko_items),
                               "item_short": item_short(ko_items),
                               "rune": rune_descriptions(ko_runes)}
        except (IngestError, KeyError, TypeError, ValueError) as e:
            print(f"Warning: Korean item and rune text unavailable ({e}).", file=sys.stderr)
    try:
        ko_shards = stat_shards(perks(client, paths.cache_dir(), "ko_kr"))
        ko_riot.setdefault("rune", {}).update({i: s["name"] for i, s in ko_shards.items()})
        ko_descriptions.setdefault("rune", {}).update(
            {i: s["desc"] for i, s in ko_shards.items()})
    except (IngestError, KeyError, TypeError, ValueError) as e:
        print(f"Warning: Korean stat shard text unavailable ({e}).", file=sys.stderr)
    icons = IconCache(client, paths.cache_dir(), version, spells=spells, runes=runes,
                      shards={i: s["icon"] for i, s in shards.items()})
    stats = load_stats(paths.data_dir() / "stats" / "elise.json")
    app = create_app(content, names, korean_names, icons=icons, stats=stats,
                     abilities=abilities, descriptions=descriptions, ko_riot=ko_riot,
                     ko_descriptions=ko_descriptions, ko_abilities=ko_abilities)
    uvicorn.run(app, host="127.0.0.1", port=8000)
