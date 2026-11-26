"""Swap ability names in tip text for icon chips (key letter + icon, name on hover).

Elise's abilities are matched in any case and ringed by form. Other champions' abilities
come from Data Dragon's championFull.json and are matched only in that champion's own
tips, with exact capitalization, so ordinary words ("charm", "flurry") stay text.
"""

import re
from collections.abc import Callable

from markupsafe import Markup, escape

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
_PATTERN = re.compile(r"(?<!\w)(" + _ELISE_ALTS + r")(?!\w)", re.IGNORECASE)
KEYS = "QWER"


def _chip(match: re.Match) -> str:
    form, key, icon, name = _SPELLS[match.group(1).lower()]
    label = f"{name} ({form} {key})"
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


def make_ability_filter(abilities: dict[str, list[dict]],
                        names: dict[str, str]) -> Callable[..., Markup]:
    """A Jinja filter: text | ability_icons(champion_id). Elise's abilities always become
    icons; the champion's own abilities do too when its ID is given."""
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
                compiled[cid] = (re.compile(r"(?<!\w)((?i:" + _ELISE_ALTS + r")|" + alts
                                            + r")(?!\w)"), by_text)
        return compiled[cid]

    def chip(by_text: dict[str, dict], cid: str) -> Callable[[re.Match], str]:
        def sub(m: re.Match) -> str:
            a = by_text.get(m.group(1))
            if a is None:
                return _chip(m)
            label = escape(f"{a['name']} ({names.get(cid, cid)} {a['key']})")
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
