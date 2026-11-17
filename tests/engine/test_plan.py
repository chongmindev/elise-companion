import ast
import pathlib

import pytest

import elise.engine as engine_pkg
from elise import paths
from elise.content.loader import load_content
from elise.content.models import ChampionFile, Content, EnemyTips, Tip
from elise.engine.plan import InvalidLineup, build_plan

ALLIES = ["Leona", "Ahri", "Jinx", "Darius"]
ENEMIES = ["MasterYi", "Thresh", "Kaisa", "Syndra", "Garen"]


@pytest.fixture
def content() -> Content:
    return load_content(paths.data_dir())


def tip(text, priority="normal"):
    return Tip(text=text, patch="26.22", verified=False, priority=priority)


def test_plan_uses_champion_tips(content):
    plan = build_plan(ALLIES, ENEMIES, content)
    yi = plan.enemies[0]
    assert yi.champion == "MasterYi" and yi.has_data
    assert yi.watch_out and yi.go_for[0].priority == "high"


def test_plan_keeps_input_order(content):
    plan = build_plan(ALLIES, ENEMIES, content)
    assert [a.champion for a in plan.allies] == ALLIES
    assert [e.champion for e in plan.enemies] == ENEMIES


def test_plan_champion_without_file(content):
    thresh = build_plan(ALLIES, ENEMIES, content).enemies[1]
    assert not thresh.has_data and thresh.watch_out == [] and thresh.go_for == []
    assert not build_plan(ALLIES, ENEMIES, content).allies[0].has_data


def test_ally_tips_come_from_as_ally():
    c = Content(tags={}, tricks=[], champions={
        "Leona": ChampionFile(champion="Leona", tags=[], as_ally=[tip("Cocoon after her E lands.")])})
    leona = build_plan(ALLIES, ENEMIES, c).allies[0]
    assert leona.has_data and leona.tips[0].text == "Cocoon after her E lands."


def test_go_for_sorted_by_priority():
    tips = [tip("a", "low"), tip("b", "normal"), tip("c", "high"), tip("d", "normal")]
    c = Content(tags={}, tricks=[], champions={
        "Garen": ChampionFile(champion="Garen", tags=[], as_enemy=EnemyTips(go_for=tips))})
    garen = build_plan(ALLIES, ENEMIES, c).enemies[4]
    assert [t.text for t in garen.go_for] == ["c", "b", "d", "a"]


def test_elise_as_enemy_rejected(content):
    with pytest.raises(InvalidLineup, match="Elise"):
        build_plan(ALLIES, ["Elise", *ENEMIES[1:]], content)


def test_elise_as_ally_rejected(content):
    with pytest.raises(InvalidLineup, match="Elise"):
        build_plan(["Elise", *ALLIES[1:]], ENEMIES, content)


def test_duplicate_rejected(content):
    with pytest.raises(InvalidLineup, match="Thresh"):
        build_plan([*ALLIES[:3], "Thresh"], ENEMIES, content)


@pytest.mark.parametrize("allies,enemies", [(ALLIES[:3], ENEMIES), (ALLIES, ENEMIES[:4])])
def test_wrong_counts_rejected(content, allies, enemies):
    with pytest.raises(InvalidLineup):
        build_plan(allies, enemies, content)


def test_engine_has_no_web_imports():
    for f in pathlib.Path(engine_pkg.__file__).parent.glob("*.py"):
        tree = ast.parse(f.read_text())
        mods = {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        mods |= {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        bad = [m for m in mods
               if m.split(".")[0] in {"fastapi", "jinja2", "starlette"} or m.startswith("elise.ui")]
        assert not bad, f"{f.name} imports {bad}"
