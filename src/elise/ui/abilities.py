"""Swap Elise's ability names in tip text for icon chips (key letter + form)."""

import re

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
_PATTERN = re.compile(
    r"\b(" + "|".join(sorted(map(re.escape, _SPELLS), key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)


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
