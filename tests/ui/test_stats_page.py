import json

from fastapi.testclient import TestClient

from elise import paths
from elise.content.loader import load_content
from elise.content.stats import load_stats
from elise.ui.app import create_app
from tests.ui.test_app import LINEUP, NAMES

ROW = {"games": 80, "wins": 50}
STATS = {
    "source": "Riot API (Match-V5): KR solo queue", "names_from_ddragon": "16.23.1",
    "games": 100, "wins": 56,
    "patches": [{"patch": "16.22", **ROW}, {"patch": "16.23", "games": 20, "wins": 6}],
    "keystones": [{"name": "Dark Harvest", **ROW}],
    "rune_pages": [{"primary": "Domination", "secondary": "Precision",
                    "runes": ["Dark Harvest", "Sudden Impact"], **ROW}],
    "summoner_spells": [{"spells": ["Flash", "Smite"], **ROW}],
    "starting_items": [{"items": ["Health Potion", "Scorchclaw Pup"], **ROW}],
    "first_item": [{"name": "Lich Bane", **ROW}],
    "core_items": [{"items": ["Lich Bane", "Shadowflame", "Zhonya's Hourglass"], **ROW}],
    "boots": [{"name": "Sorcerer's Shoes", **ROW}],
    "skill_max": [{"order": "QWE", **ROW}],
    "first_three_skills": [{"order": "WQE", **ROW}],
    "vs_jungler": [{"champion": "MasterYi", "games": 40, "wins": 30},
                   {"champion": "MonkeyKing", "games": 3, "wins": 1}],
}


def app(stats=STATS):
    return TestClient(create_app(load_content(paths.data_dir()), NAMES, stats=stats))


def test_load_stats_reads_file(tmp_path):
    (tmp_path / "elise.json").write_text(json.dumps(STATS))
    assert load_stats(tmp_path / "elise.json")["games"] == 100


def test_load_stats_missing_or_broken_is_none(tmp_path):
    assert load_stats(tmp_path / "nope.json") is None
    (tmp_path / "bad.json").write_text("{")
    assert load_stats(tmp_path / "bad.json") is None


def test_repo_stats_file_loads():
    s = load_stats(paths.data_dir() / "stats" / "elise.json")
    assert s and s["games"] > 0 and s["keystones"]


def test_stats_page_shows_build_with_rates():
    body = app().get("/stats").text
    assert "100 games" in body and "56%" in body
    for text in ("Dark Harvest", "Flash", "Scorchclaw Pup", "Lich Bane",
                 "Zhonya&#39;s Hourglass", "Sorcerer&#39;s Shoes", "Q → W → E", "W → Q → E",
                 "Domination", "16.22"):
        assert text in body, text
    assert "63%" in body  # 50 of 80


def test_stats_page_uses_display_names_and_flags_small_samples():
    body = app().get("/stats").text
    assert "Master Yi" in body and "Wukong" in body and "MonkeyKing" not in body
    at = body.index("Wukong")
    assert "small-sample" in body[body.rindex("<tr", 0, at):at]
    at = body.index("Master Yi")
    assert "small-sample" not in body[body.rindex("<tr", 0, at):at]


def test_stats_page_without_data():
    r = app(stats=None).get("/stats")
    assert r.status_code == 200 and "build_stats.py" in r.text


def test_nav_links_both_pages():
    c = app()
    assert 'href="/stats"' in c.get("/").text
    assert 'href="/"' in c.get("/stats").text


def test_plan_shows_high_elo_record_vs_enemy_jungler():
    body = app().post("/plan", data=LINEUP).text
    assert body.count('class="hi-elo"') == 1
    row = body[body.index('class="hi-elo"'):]
    assert "30" in row[:300] and "40" in row[:300] and "75%" in row[:300]


def test_plan_without_record_says_so():
    stats = {**STATS, "vs_jungler": []}
    assert "No high-elo games vs" in app(stats).post("/plan", data=LINEUP).text
    assert 'class="hi-elo"' not in app(stats=None).post("/plan", data=LINEUP).text
