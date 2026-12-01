"""Checks on the committed content in data/ (not on code)."""

import re
from pathlib import Path

import pytest

from elise import paths
from elise.content.loader import load_content

IDS = set((Path(__file__).parents[1] / "fixtures" / "ddragon_ids.txt").read_text().split())


@pytest.fixture(scope="module")
def content():
    return load_content(paths.data_dir())


def all_tips(content):
    for champ in content.champions.values():
        yield from champ.as_ally + champ.as_enemy.watch_out + champ.as_enemy.go_for
    yield from content.tag_tips


def test_champion_files_are_real_ids():
    stems = {p.stem for p in (paths.data_dir() / "champions").glob("*.yaml")}
    assert stems - IDS == set()


def test_every_champion_has_a_file(content):
    assert IDS - {"Elise"} - set(content.champions) == set()


def test_all_drafted_tips_have_source(content):
    assert all(t.source for t in all_tips(content))


def test_tip_text_is_one_sentence(content):
    bad = [t.text for t in all_tips(content) if "\n" in t.text or len(t.text) > 240]
    assert bad == []


def test_no_win_rate_numbers(content):
    assert [t.text for t in all_tips(content) if re.search(r"\d+(\.\d+)?\s?%", t.text)] == []


def test_coverage_floor(content):
    champs = content.champions.values()
    jungle = [c for c in champs
              if any(t.roles == ["jungle"] for t in c.as_enemy.watch_out + c.as_enemy.go_for)]
    allies = [c for c in champs if c.as_ally]
    laners = [c for c in champs
              if any(t.roles is None for t in c.as_enemy.watch_out + c.as_enemy.go_for)]
    assert len(content.tag_tips) >= 30
    assert len(jungle) >= 30
    assert len(allies) >= 25
    assert len(laners) >= 25


def test_repo_yaml_has_no_anchors():
    for f in paths.data_dir().rglob("*.yaml"):
        assert "&id" not in f.read_text(), f.name


def _plan_texts(content, enemies):
    from elise.engine.plan import build_plan
    allies = {"top": "Renekton", "mid": "Ahri", "bot": "Jinx", "support": "Leona"}
    plan = build_plan(allies, enemies, content)
    return {e.role: [p.tip.text for p in e.watch_out + e.go_for] for e in plan.enemies}


def test_laner_gets_no_invade_tag_tips(content):
    enemies = {"top": "Graves", "jungle": "Nocturne", "mid": "Syndra", "bot": "Kaisa",
               "support": "Morgana"}
    for role, tips in _plan_texts(content, enemies).items():
        if role != "jungle":
            assert not [t for t in tips if "카정" in t], role


def test_jungler_gets_no_lane_gank_tag_tips(content):
    lane_only = {t.text for t in content.tag_tips if t.roles and "jungle" not in t.roles}
    assert lane_only, "expected lane-only tag tips"
    for jungler in ("Nocturne", "Khazix", "Rengar", "Graves", "Evelynn"):
        enemies = {"top": "Garen", "jungle": jungler, "mid": "Syndra", "bot": "Kaisa",
                   "support": "Morgana"}
        assert not lane_only & set(_plan_texts(content, enemies)["jungle"]), jungler


def test_no_build_advice_tag_tips(content):
    assert not [t.text for t in content.tag_tips if "buy " in t.text.lower()]


def test_notes_have_no_markdown(content):
    bad = [t.note for t in all_tips(content) if t.note and ("**" in t.note or "](" in t.note)]
    assert bad == []


COMMON_JUNGLERS = {"Rammus", "Volibear", "Gragas", "Jax", "Poppy", "Pantheon", "Naafiri",
                   "Talon", "Trundle", "Maokai", "Brand", "Zyra"}


def test_every_jungler_has_a_duel_rating(content):
    junglers = {cid for cid, c in content.champions.items()
                if any(t.roles == ["jungle"] for t in c.as_enemy.watch_out + c.as_enemy.go_for)}
    missing = sorted((junglers | COMMON_JUNGLERS) - {cid for cid, c in content.champions.items()
                                                      if c.duel})
    assert missing == []


def test_duel_reasons_are_short_and_unverified(content):
    for cid, c in content.champions.items():
        if not c.duel:
            continue
        assert not c.duel.verified, cid
        assert any(lv.why for lv in c.duel.levels.values()), f"{cid}: give at least one reason"
        for lv in c.duel.levels.values():
            assert lv.why is None or (len(lv.why) <= 90 and "%" not in lv.why), (cid, lv.why)


def test_every_tip_has_korean_text(content):
    missing = [t.text for t in all_tips(content)
               if not t.text_ko or (t.note and not t.note_ko)]
    assert missing == []
    for champ in content.champions.values():
        if champ.duel:
            assert not champ.duel.note or champ.duel.note_ko, champ.champion
            assert all(not lv.why or lv.why_ko for lv in champ.duel.levels.values()), champ.champion
    assert all(t.title_ko and t.description_ko and t.how_to_ko for t in content.tricks)
    assert all(info.label_ko or re.search("[가-힣]", info.label)
               for info in content.tags.values())


def test_korean_tips_keep_elise_ability_names_in_english_for_icons(content):
    """Korean tips write Cocoon, Rappel, ... in English so they render as ability icons."""
    korean_names = ("고치", "줄타기", "신경독", "독이빨")
    assert [t.text_ko for t in all_tips(content)
            if any(n in t.text_ko for n in korean_names)] == []
