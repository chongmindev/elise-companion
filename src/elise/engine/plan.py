"""Build a game plan from a resolved lineup. Pure Python; no web code here."""

from typing import Literal

from pydantic import BaseModel

from elise.content.models import ChampionFile, Content, Duel, Role, TagTip, Tip

ELISE = "Elise"
ALLY_ROLES: list[Role] = ["top", "mid", "bot", "support"]  # Elise is always your jungler
ENEMY_ROLES: list[Role] = ["top", "jungle", "mid", "bot", "support"]
TAG_TIP_LIMIT = 3  # per list; keeps a loading-screen read short
_PRIORITY = {"high": 0, "normal": 1, "low": 2}

Side = Literal["ally", "enemy"]
Kind = Literal["tip", "watch_out", "go_for"]


class InvalidLineup(ValueError):
    """`template` with {placeholders} filled from `values` (kept apart so the UI can
    translate the template)."""

    def __init__(self, template: str, **values: str):
        self.template = template
        self.values = values
        super().__init__(template.format(**values))


class PlanTip(BaseModel):
    tip: Tip | TagTip
    via_tag: str | None = None
    via_label: str | None = None
    via_label_ko: str | None = None


class AllySection(BaseModel):
    role: Role | None  # None: position unknown, so tips for every position show
    champion: str
    tips: list[PlanTip]
    has_data: bool


class EnemySection(BaseModel):
    role: Role
    champion: str
    watch_out: list[PlanTip]
    go_for: list[PlanTip]
    has_data: bool
    duel: Duel | None = None  # only for the enemy jungler, who is the one Elise fights


class GamePlan(BaseModel):
    allies: list[AllySection]
    enemies: list[EnemySection]


def _check_lineup(allies: dict[Role, str], enemies: dict[Role, str]) -> None:
    if set(allies) != set(ALLY_ROLES) or set(enemies) != set(ENEMY_ROLES):
        raise InvalidLineup(
            "Enter one ally for top, mid, bot and support, and one enemy for every position."
        )
    everyone = list(allies.values()) + list(enemies.values())
    if ELISE in everyone:
        raise InvalidLineup("Elise is you. Leave her out; she's always on your team.")
    dupes = sorted({c for c in everyone if everyone.count(c) > 1})
    if dupes:
        raise InvalidLineup("Each champion can only appear once: {names}.", names=", ".join(dupes))


def _fits_role(tip: Tip | TagTip, role: Role | None) -> bool:
    return tip.roles is None or role is None or role in tip.roles


def _tips_for(
    champ: ChampionFile | None, role: Role | None, side: Side, kind: Kind, content: Content
) -> list[PlanTip]:
    if champ is None:
        return []
    if side == "ally":
        own = champ.as_ally
    else:
        own = champ.as_enemy.watch_out if kind == "watch_out" else champ.as_enemy.go_for
    result = [
        PlanTip(tip=t)
        for t in sorted(own, key=lambda t: _PRIORITY[t.priority])
        if _fits_role(t, role)
    ]

    matched: list[tuple[int, int, PlanTip]] = []
    for entry in content.tag_tips:
        if entry.side != side or entry.kind != kind or not _fits_role(entry, role):
            continue
        via = next((t for t in entry.tags if t in champ.tags), None)
        if via is None:
            continue
        tag = content.tags[via]
        plan_tip = PlanTip(tip=entry, via_tag=via, via_label=tag.label, via_label_ko=tag.label_ko)
        matched.append((_PRIORITY[entry.priority], champ.tags.index(via), plan_tip))
    matched.sort(key=lambda m: m[:2])
    return result + [m[2] for m in matched[:TAG_TIP_LIMIT]]


def build_plan(allies: dict[Role, str], enemies: dict[Role, str], content: Content) -> GamePlan:
    _check_lineup(allies, enemies)
    return GamePlan(
        allies=[ally_section(allies[role], role, content) for role in ALLY_ROLES],
        enemies=[enemy_section(enemies[role], role, content) for role in ENEMY_ROLES],
    )


def ally_section(cid: str, role: Role | None, content: Content) -> AllySection:
    """How to play with one ally in one position (None: any position)."""
    champs = content.champions
    return AllySection(role=role, champion=cid, has_data=cid in champs,
                       tips=_tips_for(champs.get(cid), role, "ally", "tip", content))


def enemy_section(cid: str, role: Role, content: Content) -> EnemySection:
    """Tips against one enemy in one position, plus the 1v1 rating if they're the jungler."""
    champs = content.champions
    return EnemySection(
        role=role,
        champion=cid,
        watch_out=_tips_for(champs.get(cid), role, "enemy", "watch_out", content),
        go_for=_tips_for(champs.get(cid), role, "enemy", "go_for", content),
        has_data=cid in champs,
        duel=champs[cid].duel if role == "jungle" and cid in champs else None,
    )
