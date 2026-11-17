"""Build a game plan from a resolved lineup. Pure Python; no web code here."""

from pydantic import BaseModel

from elise.content.models import Content, Tip

ELISE = "Elise"
_PRIORITY = {"high": 0, "normal": 1, "low": 2}


class InvalidLineup(ValueError):
    pass


class AllySection(BaseModel):
    champion: str
    tips: list[Tip]
    has_data: bool


class EnemySection(BaseModel):
    champion: str
    watch_out: list[Tip]
    go_for: list[Tip]
    has_data: bool


class GamePlan(BaseModel):
    allies: list[AllySection]
    enemies: list[EnemySection]


def _check_lineup(allies: list[str], enemies: list[str]) -> None:
    if len(allies) != 4 or len(enemies) != 5:
        raise InvalidLineup(
            f"Enter 4 allies and 5 enemies (got {len(allies)} and {len(enemies)})."
        )
    everyone = allies + enemies
    if ELISE in everyone:
        raise InvalidLineup("Elise is you. Leave her out; she's always on your team.")
    dupes = sorted({c for c in everyone if everyone.count(c) > 1})
    if dupes:
        raise InvalidLineup(f"Each champion can only appear once: {', '.join(dupes)}.")


def build_plan(allies: list[str], enemies: list[str], content: Content) -> GamePlan:
    _check_lineup(allies, enemies)
    champs = content.champions
    ally_sections = [
        AllySection(
            champion=cid,
            tips=list(champs[cid].as_ally) if cid in champs else [],
            has_data=cid in champs,
        )
        for cid in allies
    ]
    enemy_sections = []
    for cid in enemies:
        data = champs.get(cid)
        enemy_sections.append(
            EnemySection(
                champion=cid,
                watch_out=list(data.as_enemy.watch_out) if data else [],
                go_for=sorted(data.as_enemy.go_for, key=lambda t: _PRIORITY[t.priority])
                if data
                else [],
                has_data=data is not None,
            )
        )
    return GamePlan(allies=ally_sections, enemies=enemy_sections)
