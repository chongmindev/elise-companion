"""Turn whatever the user typed into a Data Dragon champion ID."""

import re


class UnknownChampion(ValueError):
    def __init__(self, raw: str):
        self.raw = raw
        super().__init__(f'Unknown champion: "{raw}"')


def _normalize(name: str) -> str:
    return re.sub(r"[^0-9a-z]", "", name.casefold())


def resolve_champion(raw: str, names: dict[str, str]) -> str:
    """Match `raw` against both IDs and display names, ignoring case, spaces and punctuation."""
    key = _normalize(raw)
    if key:
        for cid, display in names.items():
            if key in (_normalize(cid), _normalize(display)):
                return cid
    raise UnknownChampion(raw)
