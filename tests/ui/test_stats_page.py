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
    "keystones": [{"id": 8128, "name": "Dark Harvest", **ROW}],
    "rune_pages": [{"primary": "Domination", "primary_id": 8100, "secondary": "Precision",
                    "secondary_id": 8000, "runes": ["Dark Harvest", "Sudden Impact"],
                    "rune_ids": [8128, 8143], **ROW}],
    "summoner_spells": [{"spells": ["Flash", "Smite"], "ids": [4, 11], **ROW}],
    "starting_items": [{"items": ["Health Potion", "Scorchclaw Pup"], "ids": [2003, 1102],
                        **ROW}],
    "first_item": [{"id": 3100, "name": "Lich Bane", **ROW}],
    "core_items": [{"items": ["Lich Bane", "Shadowflame", "Zhonya's Hourglass"],
                    "ids": [3100, 4645, 3157], **ROW}],
    "boots": [{"id": 3020, "name": "Sorcerer's Shoes", **ROW}],
    "skill_max": [{"order": "QWE", **ROW}],
    "first_three_skills": [{"order": "WQE", **ROW}],
    "vs_jungler": [{"champion": "MasterYi", "games": 40, "wins": 30},
                   {"champion": "MonkeyKing", "games": 3, "wins": 1}],
    "objectives": [{"key": "dragon", "objective": "First dragon",
                    "us": {"games": 60, "wins": 42}, "them": {"games": 35, "wins": 12}}],
    "grubs": [{"grubs": 0, "games": 30, "wins": 12}, {"grubs": 3, "games": 25, "wins": 19}],
    "with_ally": [{"champion": "Leona", "role": "support", "games": 30, "wins": 21},
                  {"champion": "Ahri", "role": "mid", "games": 4, "wins": 1}],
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
    assert "16.22" in body
    assert "63%" in body  # 50 of 80


def test_stats_page_uses_display_names_and_flags_small_samples():
    body = app().get("/stats").text
    assert 'alt="Master Yi"' in body and 'title="Wukong"' in body
    assert 'alt="MonkeyKing"' not in body and ">MonkeyKing<" not in body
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
    assert body.count("High-elo Elise vs") == 1
    row = body[body.index("High-elo Elise vs"):]
    assert "30" in row[:300] and "40" in row[:300] and "75%" in row[:300]


def test_plan_without_record_says_so():
    stats = {**STATS, "vs_jungler": []}
    assert "No high-elo games vs" in app(stats).post("/plan", data=LINEUP).text
    assert 'class="hi-elo"' not in app(stats=None).post("/plan", data=LINEUP).text


def icon(body, kind, key, name):
    """The <img> for an icon, which must carry its name as alt and hover text."""
    at = body.index(f'src="/icons/{kind}/{key}.png"')
    tag = body[body.rindex("<img", 0, at):body.index(">", at)]
    assert f'alt="{name}"' in tag and f'title="{name}"' in tag, tag
    return tag


def test_stats_page_shows_icons_with_names_on_hover():
    body = app().get("/stats").text
    icon(body, "item", 3100, "Lich Bane")
    icon(body, "item", 3157, "Zhonya&#39;s Hourglass")
    icon(body, "item", 1102, "Scorchclaw Pup")
    icon(body, "item", 3020, "Sorcerer&#39;s Shoes")
    icon(body, "rune", 8128, "Dark Harvest")
    icon(body, "rune", 8100, "Domination")
    icon(body, "spell", 4, "Flash")
    icon(body, "champion", "MasterYi", "Master Yi")
    for name in ("Lich Bane", "Dark Harvest", "Flash", "Master Yi"):
        assert f">{name}<" not in body  # shown as an icon, not as text


def test_stats_page_skills_are_ability_icons():
    body = app().get("/stats").text
    at = body.index("Skill max order")
    row = body[at:body.index("</table>", at)]
    assert row.count('class="ab ab-human"') == 3
    assert 'title="Q: Neurotoxin / Venomous Bite"' in row


def test_stat_icon_routes(tmp_path):
    import httpx

    from elise.ingest.icons import IconCache

    reqs = []

    def handler(request):
        reqs.append(str(request.url))
        return httpx.Response(200, content=b"png")

    icons = IconCache(httpx.Client(transport=httpx.MockTransport(handler)), tmp_path,
                      version="16.23.1", spells={4: "SummonerFlash"},
                      runes={8128: "perk-images/x.png"})
    c = TestClient(create_app(load_content(paths.data_dir()), NAMES, icons=icons))
    for url in ("/icons/item/3100.png", "/icons/spell/4.png", "/icons/rune/8128.png"):
        r = c.get(url)
        assert r.status_code == 200 and r.content == b"png", url
    assert c.get("/icons/spell/99.png").status_code == 404
    assert c.get("/icons/rune/1.png").status_code == 404
    assert c.get("/icons/item/abc.png").status_code in (404, 422)
    assert len(reqs) == 3



def test_no_tagline():
    c = app()
    for url in ("/", "/stats"):
        assert "#1 Tool" not in c.get(url).text


def test_stats_page_shows_tiers_when_present():
    stats = {**STATS, "tiers": [{"tier": "Master+", "games": 30, "wins": 18},
                                {"tier": "Diamond I", "games": 40, "wins": 21}]}
    text = app(stats).get("/stats").text
    assert "By tier" in text and "Diamond I" in text and "60%" in text


def test_stats_page_without_tiers_has_no_tier_table():
    assert "By tier" not in app({**STATS, "tiers": []}).get("/stats").text


def test_no_center_dots_anywhere():
    c = app()
    plan = c.post("/plan", data=LINEUP)
    assert plan.status_code == 200 and "High-elo Elise vs" in plan.text
    assert not any("·" in t for t in (c.get("/").text, c.get("/stats").text, plan.text))


def test_jungler_matchup_page():
    text = app().get("/vs/MasterYi").text
    assert "Master Yi" in text and "1v1 vs you" in text and "Watch out" in text
    assert "won 30 of 40 games" in text


def test_jungler_matchup_page_unknown_or_elise_is_404():
    c = app()
    assert c.get("/vs/Nobody").status_code == 404
    assert c.get("/vs/Elise").status_code == 404


def test_stats_junglers_link_to_their_matchup_page():
    text = app().get("/stats").text
    assert 'href="/vs/MasterYi"' in text and 'href="/vs/MonkeyKing"' in text


YI = {"MasterYi": [{"name": "Alpha Strike", "key": "Q", "kind": "spell", "image": "AlphaStrike"}]}


def yi_app():
    return TestClient(create_app(load_content(paths.data_dir()), NAMES, stats=STATS,
                                 abilities=YI))


def test_enemy_ability_names_are_icons_on_matchup_page_and_game_plan():
    c = yi_app()
    chip = 'title="Alpha Strike (Master Yi Q)"'
    assert chip in c.get("/vs/MasterYi").text
    assert chip in c.post("/plan", data=LINEUP).text


def test_champion_ability_icon_route_only_serves_known_icons():
    c = yi_app()
    assert c.get("/icons/champ-ability/spell/Nope.png").status_code == 404
    assert c.get("/icons/champ-ability/item/AlphaStrike.png").status_code == 404


TOP = [{"rank": 3, "mastery": 2.3, "tier": "Diamond I", "games": 40, "wins": 24,
        "keystone": {"id": 8128, "name": "Dark Harvest", "games": 38},
        "first_item": {"id": 3100, "name": "Lich Bane", "games": 30},
        "core": {"ids": [3100, 4645, 3157],
                 "items": ["Lich Bane", "Shadowflame", "Zhonya's Hourglass"], "games": 12}},
       {"rank": 5, "mastery": 1.1, "tier": None, "games": 22, "wins": 10,
        "keystone": {"id": 8010, "name": "Conqueror", "games": 22},
        "first_item": None, "core": None}]


def test_stats_page_shows_top_players_builds():
    text = app({**STATS, "top_players": TOP}).get("/stats").text
    section = text[text.index('id="top-players"'):]
    assert "How top Elise players build" in text
    assert "#3" in section and "2.3M" in section and "Diamond I" in section
    assert "60%" in section and "38/40" in section and "12/40" in section
    assert 'src="/icons/rune/8128.png"' in section and 'src="/icons/item/4645.png"' in section
    assert "#5" in section and "Master+" not in section.split("#5")[1].split("</tr>")[0]


def test_stats_page_without_top_players_has_no_section():
    assert 'id="top-players"' not in app({**STATS, "top_players": []}).get("/stats").text
    assert 'id="top-players"' not in app(STATS).get("/stats").text


TIER_ROWS = [{"tier": "Master+", "games": 30, "wins": 18},
             {"tier": "Diamond I", "games": 50, "wins": 26},
             {"tier": "Diamond II", "games": 20, "wins": 12}]
BY_TIER = {**STATS, "tiers": TIER_ROWS,
           "by_tier": {"Master+": {**STATS, "games": 30, "wins": 18},
                       "Diamond I": {**STATS, "games": 50, "wins": 26},
                       "Diamond II": {**STATS, "games": 20, "wins": 12},
                       "Master+|Diamond I": {**STATS, "games": 80, "wins": 44},
                       "Master+|Diamond II": {**STATS, "games": 50, "wins": 30},
                       "Diamond I|Diamond II": {**STATS, "games": 70, "wins": 38}}}


def checkbox(text, tier):
    at = text.index(f'value="{tier}"')
    return text[text.rindex("<input", 0, at):text.index(">", at)]


def test_tier_filter_is_a_dropdown_of_checkboxes_all_ticked_by_default():
    text = app(BY_TIER).get("/stats").text
    menu = text[text.index('<details class="tier-filter"'):text.index("</details>")]
    assert "<summary>Tiers: All</summary>" in menu and '<form class="filters" method="get"' in text
    for t in ("Master+", "Diamond I", "Diamond II"):
        box = checkbox(menu, t)
        assert 'type="checkbox"' in box and 'name="tier"' in box and "checked" in box
    assert "<b>100 games</b>" in text


def test_stats_page_filtered_to_one_tier():
    text = app(BY_TIER).get("/stats", params={"tier": "Diamond I"}).text
    assert "<b>50 games</b>" in text and "<summary>Tiers: Diamond I</summary>" in text
    assert "checked" in checkbox(text, "Diamond I")
    assert "checked" not in checkbox(text, "Master+")
    assert 'id="by-tier"' not in text


def test_stats_page_filtered_to_a_mix_of_tiers_in_any_order():
    text = app(BY_TIER).get("/stats", params=[("tier", "Diamond II"), ("tier", "Master+")]).text
    assert "<b>50 games</b>" in text and "<summary>Tiers: Master+, Diamond II</summary>" in text
    assert "checked" not in checkbox(text, "Diamond I")


def test_every_tier_or_none_ticked_shows_all():
    c = app(BY_TIER)
    every = [("tier", t["tier"]) for t in TIER_ROWS]
    assert "<b>100 games</b>" in c.get("/stats", params=every).text
    assert "<summary>Tiers: All</summary>" in c.get("/stats", params=every).text


def test_stats_page_unknown_tier_is_404():
    assert app(BY_TIER).get("/stats", params={"tier": "Iron IV"}).status_code == 404
    assert app(STATS).get("/stats", params={"tier": "Master+"}).status_code == 404


def test_item_and_rune_icons_carry_a_lol_style_hover_card():
    c = TestClient(create_app(load_content(paths.data_dir()), NAMES, stats=STATS,
                              descriptions={"item": {3100: "100 Ability Power\nSpellblade"},
                                            "item_short": {3100: "Bonus damage after a spell"},
                                            "item_cost": {3100: 2900},
                                            "rune": {8128: "Harvest souls."}}))
    text = c.get("/stats").text
    lich = icon(text, "item", 3100, "Lich Bane")
    assert 'data-short="Bonus damage after a spell"' in lich
    assert 'data-desc="100 Ability Power\nSpellblade"' in lich
    assert 'data-cost="2,900 gold"' in lich
    dh = icon(text, "rune", 8128, "Dark Harvest")
    assert 'data-short="Harvest souls."' in dh and "data-desc" not in dh
    assert "data-short" not in icon(text, "spell", 4, "Flash")  # no description: just the name
    assert '<script src="/static/tooltip.js" defer></script>' in text


def test_stats_page_is_just_called_stats():
    c = app()
    for url in ("/", "/stats", "/vs/MasterYi"):
        text = c.get(url).text
        assert "High-elo stats" not in text and "High-elo Elise stats" not in text
    assert '<a href="/stats">Stats</a>' in c.get("/").text
    assert "<h1>Elise stats</h1>" in c.get("/stats").text
    assert "← Stats</a>" in c.get("/vs/MasterYi").text


def test_rune_pages_show_stat_shards():
    stats = {**STATS, "rune_pages": [{**STATS["rune_pages"][0], "shard_ids": [5008, 5008, 5011],
                                      "shards": ["Adaptive Force", "Adaptive Force", "Health"]}]}
    text = app(stats).get("/stats").text
    row = text[text.index("Full rune pages"):]
    row = row[:row.index("</table>")]
    assert row.count('src="/icons/rune/5008.png"') == 2 and 'alt="Health"' in row
    assert 'class="ico ico-rune ico-shard"' in row


BY_MASTERY = {**BY_TIER, "by_mastery": {
    "300000": {**STATS, "games": 40, "wins": 25,
               "by_tier": {"Diamond I": {**STATS, "games": 15, "wins": 9},
                           "Master+|Diamond II": {**STATS, "games": 12, "wins": 7}}},
    "1000000": {**STATS, "games": 9, "wins": 6, "by_tier": {}}}}


def test_mastery_filter_is_a_dropdown_of_choices_any_by_default():
    text = app(BY_MASTERY).get("/stats").text
    menu = text[text.index('<details class="mastery-filter"'):]
    menu = menu[:menu.index("</details>")]
    assert "<summary>Elise mastery: Any</summary>" in menu
    assert 'type="radio" name="mastery" value="" checked' in menu
    assert 'value="300000"' in menu and ">300k+<" in menu and ">1M+<" in menu
    form = text[text.index("<form"):text.index("</form>")]
    assert 'name="tier"' in form and 'name="mastery"' in form  # one form: both filters apply


def test_stats_page_filtered_by_mastery():
    text = app(BY_MASTERY).get("/stats", params={"mastery": 300000}).text
    assert "<b>40 games</b>" in text and "<summary>Elise mastery: 300k+</summary>" in text
    assert 'value="300000" checked' in text
    assert "300,000+ Elise mastery" in text


def test_stats_page_filtered_by_mastery_and_tiers():
    c = app(BY_MASTERY)
    assert "<b>15 games</b>" in c.get("/stats", params={"mastery": 300000, "tier": "Diamond I"}).text
    text = c.get("/stats", params=[("mastery", "300000"), ("tier", "Diamond II"),
                                   ("tier", "Master+")]).text
    assert "<b>12 games</b>" in text


def test_stats_page_any_mastery_is_all_games():
    assert "<b>100 games</b>" in app(BY_MASTERY).get("/stats", params={"mastery": ""}).text


def test_stats_page_unknown_mastery_step_is_404():
    c = app(BY_MASTERY)
    assert c.get("/stats", params={"mastery": 12345}).status_code == 404
    assert c.get("/stats", params={"mastery": "lots"}).status_code in (404, 422)
    assert app(STATS).get("/stats", params={"mastery": 300000}).status_code == 404
    assert c.get("/stats", params={"mastery": 1000000, "tier": "Diamond I"}).status_code == 404


def test_no_mastery_filter_without_mastery_data():
    assert "mastery-filter" not in app(BY_TIER).get("/stats").text


def test_stats_allies_link_to_their_ally_page():
    text = app().get("/stats").text
    assert "With each ally" in text
    assert 'href="/with/Leona"' in text and 'href="/with/Ahri"' in text


def test_ally_page_shows_record_and_tips():
    text = app().get("/with/Leona").text
    assert "Elise with Leona" in text and "(support)" in text
    assert "won 21 of 30 games" in text
    assert "← Stats</a>" in text


def test_ally_page_without_stats_row_still_shows():
    text = app().get("/with/Garen").text
    assert "Elise with Garen" in text and "No high-elo games with Garen yet" in text


def test_ally_page_unknown_or_elise_is_404():
    c = app()
    assert c.get("/with/Nobody").status_code == 404
    assert c.get("/with/Elise").status_code == 404


def test_plan_shows_high_elo_record_with_allies():
    plan = app().post("/plan", data=LINEUP).text
    assert "High-elo Elise with Leona: won 21 of 30 games" in plan
    assert "No high-elo games with Jinx yet" in plan


def test_stats_page_shows_win_rate_by_objectives():
    text = app().get("/stats").text
    sec = text[text.index('id="objectives"'):]
    assert "First dragon" in sec[:2000]
    assert "70%" in sec[:2000] and "34%" in sec[:2000]  # 42/60 and 12/35
    grubs = text[text.index('id="grubs"'):]
    assert "76%" in grubs[:2000]  # 19/25 with all 3 grubs


def test_stats_page_without_objectives_has_no_section():
    stats = {k: v for k, v in STATS.items() if k not in ("objectives", "grubs")}
    assert 'id="objectives"' not in app(stats).get("/stats").text
