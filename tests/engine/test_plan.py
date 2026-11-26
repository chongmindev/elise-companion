import ast
import pathlib

import pytest

import elise.engine as engine_pkg
from elise import paths
from elise.content.loader import load_content
from elise.content.models import ChampionFile, Content, EnemyTips, TagInfo, TagTip, Tip
from elise.engine.plan import (
    ALLY_ROLES,
    ENEMY_ROLES,
    TAG_TIP_LIMIT,
    InvalidLineup,
    build_plan,
)

ALLIES = {"top": "Darius", "mid": "Ahri", "bot": "Jinx", "support": "Leona"}
ENEMIES = {"top": "Garen", "jungle": "MasterYi", "mid": "Syndra", "bot": "Kaisa",
           "support": "Thresh"}
TAGS = {
    "cc.guaranteed": TagInfo(label="확정 CC", gloss="g"),
    "cc.hook": TagInfo(label="Hook", gloss="g"),
    "cc.knockup": TagInfo(label="Knock-up", gloss="g"),
    "role.burst": TagInfo(label="Burst", gloss="g"),
}


@pytest.fixture
def repo() -> Content:
    return load_content(paths.data_dir())


def tip(text, priority="normal", roles=None):
    return Tip(text=text, patch="26.23", verified=False, priority=priority, roles=roles)


def tag_tip(text, tags, side="enemy", kind="watch_out", priority="normal", roles=None):
    return TagTip(tags=tags, side=side, kind=kind, text=text, patch="26.23", verified=False,
                  source="general knowledge", priority=priority, roles=roles)


def content(champions=(), tag_tips=()) -> Content:
    return Content(tags=TAGS, tricks=[], champions={c.champion: c for c in champions},
                   tag_tips=list(tag_tips))


def texts(plan_tips):
    return [p.tip.text for p in plan_tips]


def test_sections_follow_role_order(repo):
    plan = build_plan(ALLIES, ENEMIES, repo)
    assert [e.role for e in plan.enemies] == ENEMY_ROLES
    assert [a.role for a in plan.allies] == ALLY_ROLES
    assert [e.champion for e in plan.enemies] == [ENEMIES[r] for r in ENEMY_ROLES]


def test_plan_uses_champion_tips(repo):
    yi = build_plan(ALLIES, ENEMIES, repo).enemies[1]
    assert yi.champion == "MasterYi" and yi.has_data and yi.watch_out


def test_missing_role_rejected(repo):
    with pytest.raises(InvalidLineup):
        build_plan(ALLIES, {k: v for k, v in ENEMIES.items() if k != "jungle"}, repo)


def test_ally_jungle_rejected(repo):
    with pytest.raises(InvalidLineup):
        build_plan({**ALLIES, "jungle": "Vi"}, ENEMIES, repo)


def test_elise_rejected(repo):
    with pytest.raises(InvalidLineup, match="Elise"):
        build_plan(ALLIES, {**ENEMIES, "jungle": "Elise"}, repo)


def test_duplicate_rejected(repo):
    with pytest.raises(InvalidLineup, match="Thresh"):
        build_plan({**ALLIES, "support": "Thresh"}, ENEMIES, repo)


def test_role_filter_off_role():
    graves = ChampionFile(champion="Graves", tags=[], as_enemy=EnemyTips(
        watch_out=[tip("jungle only", roles=["jungle"]), tip("anywhere")]))
    c = content([graves])
    top = build_plan(ALLIES, {**ENEMIES, "top": "Graves"}, c).enemies[0]
    assert texts(top.watch_out) == ["anywhere"]
    jg = build_plan(ALLIES, {**ENEMIES, "jungle": "Graves"}, c).enemies[1]
    assert texts(jg.watch_out) == ["jungle only", "anywhere"]


def test_tag_tip_role_filter():
    garen = ChampionFile(champion="Garen", tags=["role.burst"])
    c = content([garen], [tag_tip("jg tag tip", ["role.burst"], roles=["jungle"])])
    assert build_plan(ALLIES, ENEMIES, c).enemies[0].watch_out == []


def test_tag_tips_follow_champion_tips():
    garen = ChampionFile(champion="Garen", tags=["cc.guaranteed"],
                         as_enemy=EnemyTips(watch_out=[tip("own tip")]))
    c = content([garen], [tag_tip("tag tip", ["cc.guaranteed"], priority="high")])
    wo = build_plan(ALLIES, ENEMIES, c).enemies[0].watch_out
    assert texts(wo) == ["own tip", "tag tip"]
    assert wo[0].via_tag is None
    assert (wo[1].via_tag, wo[1].via_label) == ("cc.guaranteed", "확정 CC")


def test_tag_tip_matched_by_two_tags_once():
    garen = ChampionFile(champion="Garen", tags=["cc.knockup", "cc.hook"])
    c = content([garen], [tag_tip("t", ["cc.hook", "cc.knockup"])])
    wo = build_plan(ALLIES, ENEMIES, c).enemies[0].watch_out
    assert texts(wo) == ["t"] and wo[0].via_tag == "cc.hook"


def test_tag_tip_side_does_not_leak():
    leona = ChampionFile(champion="Leona", tags=["cc.guaranteed"])
    garen = ChampionFile(champion="Garen", tags=["cc.guaranteed"])
    c = content([leona, garen], [
        tag_tip("ally side", ["cc.guaranteed"], side="ally", kind="tip"),
        tag_tip("enemy side", ["cc.guaranteed"]),
    ])
    plan = build_plan(ALLIES, ENEMIES, c)
    assert texts(plan.allies[3].tips) == ["ally side"]
    assert texts(plan.enemies[0].watch_out) == ["enemy side"]
    assert plan.enemies[0].go_for == []


def test_tag_tip_limit():
    garen = ChampionFile(champion="Garen", tags=["role.burst"])
    tips = [tag_tip(f"n{i}", ["role.burst"]) for i in range(4)] + [
        tag_tip("h", ["role.burst"], priority="high")]
    wo = build_plan(ALLIES, ENEMIES, content([garen], tips)).enemies[0].watch_out
    assert len(wo) == TAG_TIP_LIMIT == 3
    assert texts(wo) == ["h", "n0", "n1"]


def test_tag_tips_ordered_by_champion_tag_order():
    garen = ChampionFile(champion="Garen", tags=["cc.hook", "role.burst"])
    c = content([garen], [tag_tip("burst", ["role.burst"]), tag_tip("hook", ["cc.hook"])])
    assert texts(build_plan(ALLIES, ENEMIES, c).enemies[0].watch_out) == ["hook", "burst"]


def test_champion_tips_uncapped():
    garen = ChampionFile(champion="Garen", tags=[],
                         as_enemy=EnemyTips(go_for=[tip(f"g{i}") for i in range(5)]))
    assert len(build_plan(ALLIES, ENEMIES, content([garen])).enemies[0].go_for) == 5


def test_go_for_sorted_by_priority():
    tips = [tip("a", "low"), tip("b"), tip("c", "high"), tip("d")]
    garen = ChampionFile(champion="Garen", tags=[], as_enemy=EnemyTips(go_for=tips))
    assert texts(build_plan(ALLIES, ENEMIES, content([garen])).enemies[0].go_for) == [
        "c", "b", "d", "a"]


def test_champion_without_file_gets_no_tag_tips():
    c = content([], [tag_tip("t", ["role.burst"])])
    garen = build_plan(ALLIES, ENEMIES, c).enemies[0]
    assert not garen.has_data and garen.watch_out == [] and garen.go_for == []


def test_engine_has_no_web_imports():
    for f in pathlib.Path(engine_pkg.__file__).parent.glob("*.py"):
        tree = ast.parse(f.read_text())
        mods = {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        mods |= {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        bad = [m for m in mods
               if m.split(".")[0] in {"fastapi", "jinja2", "starlette"} or m.startswith("elise.ui")]
        assert not bad, f"{f.name} imports {bad}"


def duel(*ratings):
    from elise.content.models import Duel
    return Duel(patch="26.23", verified=False, source="general knowledge",
                levels={lv: {"rating": r} for lv, r in zip((1, 2, 3, 6), ratings)})


def test_duel_shown_only_for_enemy_jungler():
    d = duel("even", "favored", "favored", "unfavored")
    yi = ChampionFile(champion="MasterYi", tags=[], duel=d)
    graves = ChampionFile(champion="Graves", tags=[], duel=d)
    plan = build_plan(ALLIES, {**ENEMIES, "top": "Graves"}, content([yi, graves]))
    assert plan.enemies[1].duel == d
    assert plan.enemies[0].duel is None


def test_jungler_without_duel_is_none():
    plan = build_plan(ALLIES, ENEMIES, content([ChampionFile(champion="MasterYi", tags=[])]))
    assert plan.enemies[1].duel is None


def test_enemy_section_matches_the_jungler_in_a_game_plan(repo):
    from elise.engine.plan import enemy_section
    plan = build_plan(
        {"top": "Garen", "mid": "Ahri", "bot": "Jinx", "support": "Thresh"},
        {"top": "Darius", "jungle": "MasterYi", "mid": "Zed", "bot": "Caitlyn", "support": "Lux"},
        repo)
    assert enemy_section("MasterYi", "jungle", repo) == plan.enemies[1]
    assert enemy_section("MasterYi", "jungle", repo).duel is not None
