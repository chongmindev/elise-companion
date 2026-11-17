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
