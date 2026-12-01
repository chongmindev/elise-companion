"""In-game item and rune descriptions from Data Dragon, as plain text for hover tooltips."""

import html
import re

_BR = re.compile(r"<br\s*/?>", re.IGNORECASE)
_TAG = re.compile(r"<[^>]+>")


def plain_text(text: str) -> str:
    text = _TAG.sub("", _BR.sub("\n", text or ""))
    lines = [" ".join(line.split()) for line in html.unescape(text).split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def item_descriptions(item_json: dict) -> dict[int, str]:
    """item.json -> {item id: description}. Items without one are left out."""
    out = {}
    for key, item in item_json["data"].items():
        text = plain_text(item.get("description", ""))
        if text:
            out[int(key)] = text
    return out


def rune_descriptions(runes_json: list[dict]) -> dict[int, str]:
    """runesReforged.json -> {rune id: short description}."""
    return {r["id"]: text for style in runes_json for slot in style["slots"]
            for r in slot["runes"] if (text := plain_text(r.get("shortDesc", "")))}


def item_short(item_json: dict) -> dict[int, str]:
    """item.json -> {item id: one-line summary ("plaintext")}. Many items have none."""
    return {int(k): t for k, item in item_json["data"].items()
            if (t := plain_text(item.get("plaintext", "")))}


def item_costs(item_json: dict) -> dict[int, int]:
    """item.json -> {item id: total gold cost}."""
    return {int(k): item["gold"]["total"] for k, item in item_json["data"].items()
            if item.get("gold", {}).get("total")}


def item_names(item_json: dict) -> dict[int, str]:
    """item.json -> {item id: name} (in the file's language)."""
    return {int(k): item["name"] for k, item in item_json["data"].items()}


def rune_names(runes_json: list[dict]) -> dict[int, str]:
    """runesReforged.json -> {rune or rune path id: name}."""
    out = {style["id"]: style["name"] for style in runes_json}
    out.update({r["id"]: r["name"] for style in runes_json for slot in style["slots"]
                for r in slot["runes"]})
    return out


def spell_names(summoner_json: dict) -> dict[int, str]:
    """summoner.json -> {summoner spell key: name}."""
    return {int(s["key"]): s["name"] for s in summoner_json["data"].values()}
