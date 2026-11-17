"""Turn whatever the user typed into a Data Dragon champion ID."""

class UnknownChampion(ValueError):
    def __init__(self, raw: str):
        self.raw = raw
        super().__init__(f'Unknown champion: "{raw}"')


def _normalize(name: str) -> str:
    """Casefold and keep only letters and digits (any script, so Korean survives)."""
    return "".join(ch for ch in name.casefold() if ch.isalnum())


def resolve_champion(raw: str, *name_maps: dict[str, str]) -> str:
    """Match `raw` against IDs and display names in every {ID: name} map given
    (e.g. English and Korean), ignoring case, spaces and punctuation."""
    key = _normalize(raw)
    if key:
        for names in name_maps:
            for cid, display in names.items():
                if key in (_normalize(cid), _normalize(display)):
                    return cid
    raise UnknownChampion(raw)
