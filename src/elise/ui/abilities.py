"""Swap ability names in tip text for icon chips (key letter + icon, name on hover).

Elise's abilities are matched in any case and ringed by form. Other champions' abilities
come from Data Dragon's championFull.json and are matched only in that champion's own
tips, with exact capitalization, so ordinary words ("charm", "flurry") stay text.
"""

import re
from collections.abc import Callable

from markupsafe import Markup, escape

from elise.ui import i18n
from elise.ui.i18n import t

# (form the spell is cast from, key, icon, display name). R swaps form, so "spider form"
# is the human-form R and "human form" is the spider-form R.
_SPELLS = {
    "neurotoxin": ("human", "Q", "elisehumanq", "Neurotoxin"),
    "volatile spiderling": ("human", "W", "elisehumanw", "Volatile Spiderling"),
    "cocoon": ("human", "E", "elisehumane", "Cocoon"),
    "spider form": ("human", "R", "eliser", "Spider Form"),
    "venomous bite": ("spider", "Q", "elisespiderq", "Venomous Bite"),
    "skittering frenzy": ("spider", "W", "elisespiderw", "Skittering Frenzy"),
    "rappel": ("spider", "E", "elisespidere", "Rappel"),
    "rappelling": ("spider", "E", "elisespidere", "Rappel"),
    "human form": ("spider", "R", "eliser", "Human Form"),
}
_ELISE_ALTS = "|".join(sorted(map(re.escape, _SPELLS), key=len, reverse=True))
# Word edges are ASCII-only, so a Korean particle can follow a name ("Cocoon을").
_START, _END = r"(?<![A-Za-z0-9_])", r"(?![A-Za-z0-9_])"
_PATTERN = re.compile(_START + "(" + _ELISE_ALTS + ")" + _END, re.IGNORECASE)
KEYS = "QWER"


def _chip(match: re.Match) -> str:
    form, key, icon, name = _SPELLS[match.group(1).lower()]
    label = f"{t(name)} ({t(form)} {key})"
    return (
        f'<span class="ab ab-{form}" role="img" aria-label="{label}" title="{label}" '
        f'style="--icon:url(/icons/ability/{icon}.png)"><b>{key}</b></span>'
    )


def ability_icons(text: str) -> Markup:
    """Escape `text`, then replace each Elise ability name with its icon chip."""
    return Markup(_PATTERN.sub(_chip, str(escape(text))))


def champion_abilities(champion_full: dict) -> dict[str, list[dict]]:
    """{champion ID: [{name, key, kind, image}]} from championFull.json. Two-part names
    ("Sonic Wave / Resonating Strike") become one entry per part, sharing the icon."""
    out: dict[str, list[dict]] = {}
    for cid, champ in champion_full["data"].items():
        rows = []
        for key, spell in zip(KEYS, champ.get("spells", []), strict=False):
            image = spell["image"]["full"].removesuffix(".png")
            rows += [{"name": part.strip(), "key": key, "kind": "spell", "image": image}
                     for part in spell["name"].split("/") if part.strip()]
        passive = champ.get("passive")
        if passive:
            rows.append({"name": passive["name"].strip(), "key": "P", "kind": "passive",
                         "image": passive["image"]["full"].removesuffix(".png")})
        out[cid] = rows
    return out


def champion_ability_names(champion_full: dict) -> dict[str, dict[str, str]]:
    """{champion ID: {"Q"|"W"|"E"|"R"|"P": full name}}, e.g. from the ko_KR file."""
    out = {}
    for cid, champ in champion_full["data"].items():
        row = {k: s["name"] for k, s in zip(KEYS, champ.get("spells", []), strict=False)}
        if champ.get("passive"):
            row["P"] = champ["passive"]["name"]
        out[cid] = row
    return out


def make_ability_filter(abilities: dict[str, list[dict]], names: dict[str, str],
                        ko_abilities: dict[str, dict[str, str]] | None = None,
                        ko_names: dict[str, str] | None = None) -> Callable[..., Markup]:
    """A Jinja filter: text | ability_icons(champion_id). Elise's abilities always become
    icons; the champion's own abilities do too when its ID is given. Tips name abilities
    in English; on the Korean page the hover text uses `ko_abilities` and `ko_names`."""
    ko_abilities = ko_abilities or {}
    ko_names = ko_names or {}
    compiled: dict[str, tuple[re.Pattern, dict[str, dict]]] = {}

    def pattern_for(cid: str) -> tuple[re.Pattern, dict[str, dict]] | None:
        if cid not in compiled:
            # Match against escaped text, so "Dragon's Rage" is looked up as "Dragon&#39;s Rage".
            by_text = {str(escape(a["name"])): a for a in abilities.get(cid, [])
                       if a["name"].lower() not in _SPELLS}
            if not by_text:
                compiled[cid] = None
            else:
                alts = "|".join(sorted(map(re.escape, by_text), key=len, reverse=True))
                compiled[cid] = (re.compile(_START + "((?i:" + _ELISE_ALTS + ")|" + alts
                                            + ")" + _END), by_text)
        return compiled[cid]

    def chip(by_text: dict[str, dict], cid: str) -> Callable[[re.Match], str]:
        def sub(m: re.Match) -> str:
            a = by_text.get(m.group(1))
            if a is None:
                return _chip(m)
            name, champ = a["name"], names.get(cid, cid)
            if i18n.lang() == "ko":
                name = ko_abilities.get(cid, {}).get(a["key"], name)
                champ = ko_names.get(cid) or champ
            label = escape(f"{name} ({champ} {a['key']})")
            return (f'<span class="ab ab-champ" role="img" aria-label="{label}" '
                    f'title="{label}" style="--icon:url(/icons/champ-ability/{a["kind"]}/'
                    f'{a["image"]}.png)"><b>{a["key"]}</b></span>')
        return sub

    def ability_filter(text: str, cid: str | None = None) -> Markup:
        found = pattern_for(cid) if cid and cid != "Elise" else None
        if found is None:
            return ability_icons(text)
        pattern, by_text = found
        return Markup(pattern.sub(chip(by_text, cid), str(escape(text))))

    return ability_filter
