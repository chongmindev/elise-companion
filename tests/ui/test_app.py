import json

import pytest
from fastapi.testclient import TestClient

from elise import paths
from elise.content.loader import load_content
from elise.ingest.ddragon import IngestError
from elise.ui import server
from elise.ui.app import create_app

NAMES = {
    "MasterYi": "Master Yi", "MonkeyKing": "Wukong", "Kaisa": "Kai'Sa", "Elise": "Elise",
    "Leona": "Leona", "Ahri": "Ahri", "Jinx": "Jinx", "Darius": "Darius",
    "Thresh": "Thresh", "Syndra": "Syndra", "Garen": "Garen",
}
LINEUP = {
    "ally_top": "Darius", "ally_mid": "Ahri", "ally_bot": "Jinx", "ally_support": "Leona",
    "enemy_top": "wukong", "enemy_jungle": "master yi", "enemy_mid": "Syndra",
    "enemy_bot": "kai'sa", "enemy_support": "Thresh",
}


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(load_content(paths.data_dir()), NAMES))


def test_index_has_nine_inputs_and_local_htmx(client):
    html = client.get("/").text
    for role in ("top", "mid", "bot", "support"):
        assert f'name="ally_{role}"' in html
    for role in ("top", "jungle", "mid", "bot", "support"):
        assert f'name="enemy_{role}"' in html
    assert 'name="ally_jungle"' not in html
    assert "/static/htmx.min.js" in html and "unpkg" not in html


def test_htmx_configured_to_show_422(client):
    html = client.get("/").text
    start = html.index("htmx-config")
    content = html[html.index("content='", start) + 9 : html.index("'>", start)]
    codes = [r["code"] for r in json.loads(content)["responseHandling"] if r.get("swap")]
    assert "422" in codes


def test_plan_renders_tips_and_badge(client):
    r = client.post("/plan", data=LINEUP)
    assert r.status_code == 200
    assert "Master Yi" in r.text and "Alpha Strike" in r.text
    assert "badge-unverified" in r.text and "26.23" in r.text
    assert "Wukong" in r.text and "MonkeyKing" not in r.text


def test_plan_no_data_champion():
    app = create_app(_content_with([]), NAMES)
    assert "No tips yet" in TestClient(app).post("/plan", data=LINEUP).text


def test_unknown_champion_is_422_naming_input(client):
    r = client.post("/plan", data={**LINEUP, "enemy_mid": "Yii"})
    assert r.status_code == 422
    assert "Yii" in r.text and "Enemy Mid" in r.text


def test_empty_box_is_422(client):
    r = client.post("/plan", data={**LINEUP, "ally_support": ""})
    assert r.status_code == 422 and "Your Support" in r.text


def test_elise_enemy_is_422(client):
    r = client.post("/plan", data={**LINEUP, "enemy_jungle": "Elise"})
    assert r.status_code == 422 and "Elise" in r.text


def test_static_htmx_served(client):
    assert client.get("/static/htmx.min.js").status_code == 200


def test_main_exits_on_bad_content(tmp_path, monkeypatch, capsys):
    (tmp_path / "tags.yaml").write_text("{}")
    (tmp_path / "champions").mkdir()
    (tmp_path / "champions" / "Zed.yaml").write_text("tags: [")
    monkeypatch.setenv("ELISE_DATA_DIR", str(tmp_path))
    with pytest.raises(SystemExit) as e:
        server.main()
    assert e.value.code == 1
    assert "Zed.yaml" in capsys.readouterr().err


def test_main_offline_falls_back(monkeypatch, capsys):
    def offline(self):
        raise IngestError("offline")

    captured = {}
    monkeypatch.setattr(server.DataDragon, "latest_version", offline)
    monkeypatch.setattr(server.uvicorn, "run", lambda app, **kw: captured.update(app=app, **kw))
    server.main()
    assert captured["host"] == "127.0.0.1" and captured["port"] == 8000
    assert {"MasterYi", "Elise"} <= set(captured["app"].state.names)
    assert TestClient(captured["app"]).get("/").status_code == 200
    assert "offline" in capsys.readouterr().err.lower()


def test_main_warns_on_non_ddragon_champion_file(tmp_path, monkeypatch, capsys):
    (tmp_path / "tags.yaml").write_text("{}")
    (tmp_path / "champions").mkdir()
    (tmp_path / "champions" / "Wukong.yaml").write_text("champion: Wukong\ntags: []\n")
    monkeypatch.setenv("ELISE_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(server.DataDragon, "latest_version", lambda self: "26.22.1")
    monkeypatch.setattr(server.DataDragon, "champion_names", lambda self, v, locale="en_US": NAMES)
    monkeypatch.setattr(server.uvicorn, "run", lambda app, **kw: None)
    server.main()
    err = capsys.readouterr().err
    assert "Wukong.yaml" in err and "MonkeyKing" in err


KO = {"MasterYi": "마스터 이", "MonkeyKing": "오공", "Kaisa": "카이사", "Elise": "엘리스",
      "Leona": "레오나", "Ahri": "아리", "Jinx": "징크스", "Darius": "다리우스",
      "Thresh": "쓰레쉬", "Syndra": "신드라", "Garen": "가렌"}


def test_plan_accepts_korean_names():
    app = create_app(load_content(paths.data_dir()), NAMES, KO)
    data = {**LINEUP, "enemy_jungle": "마스터 이", "enemy_top": "오공", "ally_support": "레오나"}
    r = TestClient(app).post("/plan", data=data)
    assert r.status_code == 200 and "Alpha Strike" in r.text


def test_main_loads_korean_names(monkeypatch):
    captured = {}
    monkeypatch.setattr(server.DataDragon, "latest_version", lambda self: "26.22.1")
    monkeypatch.setattr(server.DataDragon, "champion_names",
                        lambda self, v, locale="en_US": KO if locale == "ko_KR" else NAMES)
    monkeypatch.setattr(server.uvicorn, "run", lambda app, **kw: captured.update(app=app))
    server.main()
    r = TestClient(captured["app"]).post("/plan", data={**LINEUP, "enemy_jungle": "마스터 이"})
    assert "Alpha Strike" in r.text
    assert captured["app"].state.icons.version == "26.22.1"


def test_main_offline_still_has_ability_icons(monkeypatch):
    def offline(self):
        raise IngestError("offline")

    captured = {}
    monkeypatch.setattr(server.DataDragon, "latest_version", offline)
    monkeypatch.setattr(server.uvicorn, "run", lambda app, **kw: captured.update(app=app))
    server.main()
    icons = captured["app"].state.icons
    assert icons is not None and icons.version is None


def test_main_korean_fetch_failure_keeps_english(monkeypatch, capsys):
    def names(self, v, locale="en_US"):
        if locale == "ko_KR":
            raise IngestError("ko down")
        return NAMES

    captured = {}
    monkeypatch.setattr(server.DataDragon, "latest_version", lambda self: "26.22.1")
    monkeypatch.setattr(server.DataDragon, "champion_names", names)
    monkeypatch.setattr(server.uvicorn, "run", lambda app, **kw: captured.update(app=app))
    server.main()
    assert TestClient(captured["app"]).post("/plan", data=LINEUP).status_code == 200
    assert "korean" in capsys.readouterr().err.lower()


def _champion_data(html: str) -> list[dict]:
    start = html.index('<script type="application/json" id="champion-data">')
    body = html[html.index(">", start) + 1 : html.index("</script>", start)]
    return json.loads(body)


def test_inputs_use_custom_dropdown():
    html = TestClient(create_app(load_content(paths.data_dir()), NAMES, KO)).get("/").text
    assert "<datalist" not in html and 'list="champions"' not in html
    assert html.count("data-combobox") == 9
    assert "/static/combobox.js" in html
    data = _champion_data(html)
    assert {"id": "MasterYi", "en": "Master Yi", "ko": "마스터 이"} in data
    assert {"id": "MonkeyKing", "en": "Wukong", "ko": "오공"} in data
    assert all(c["id"] != "Elise" for c in data)
    assert [c["en"] for c in data] == sorted(c["en"] for c in data)


def test_champion_data_is_script_safe():
    names = {**NAMES, "Garen": "</script><b>x"}
    html = TestClient(create_app(load_content(paths.data_dir()), names)).get("/").text
    assert "</script><b>x" not in html
    assert {"id": "Garen", "en": "</script><b>x", "ko": ""} in _champion_data(html)


def test_static_combobox_served(client):
    assert client.get("/static/combobox.js").status_code == 200


def test_index_rows_follow_positions(client):
    html = client.get("/").text
    order = [html.index(f'name="enemy_{r}"') for r in ("top", "jungle", "mid", "bot", "support")]
    assert order == sorted(order)
    for label in ("Top", "Jungle", "Mid", "Bot", "Support"):
        assert f">{label}<" in html
    jungle_row = html[html.index(">Jungle<"):html.index('name="enemy_jungle"')]
    assert "Elise (you)" in jungle_row


def test_plan_labels_positions(client):
    html = client.post("/plan", data=LINEUP).text
    assert html.index("Top") < html.index("Wukong") < html.index("Jungle") < html.index("Master Yi")
    assert "Support" in html


def _content_with(champions, tag_tips=()):
    from elise.content.models import Content, TagInfo
    tags = {"cc.guaranteed": TagInfo(label="확정 CC", gloss="g")}
    return Content(tags=tags, tricks=[], champions={c.champion: c for c in champions},
                   tag_tips=list(tag_tips))


def test_plan_shows_via_label_and_note_but_no_source():
    from elise.content.models import ChampionFile, TagTip
    garen = ChampionFile(champion="Garen", tags=["cc.guaranteed"])
    tt = TagTip(tags=["cc.guaranteed"], side="enemy", kind="watch_out", text="Tag tip text.",
                patch="26.23", verified=False, note="disputed: x",
                source="https://wiki.leagueoflegends.com/en-us/Elise; general knowledge")
    app = create_app(_content_with([garen], [tt]), NAMES)
    body = TestClient(app).post("/plan", data={**LINEUP, "enemy_top": "Garen"}).text
    assert "Tag tip text." in body and "via 확정 CC" in body and "disputed: x" in body
    assert "wiki.leagueoflegends.com" not in body and "general knowledge" not in body
    assert "Source" not in body


def test_plan_shows_ability_icons_in_tips():
    from elise.content.models import ChampionFile, EnemyTips, Tip
    garen = ChampionFile(champion="Garen", tags=[], as_enemy=EnemyTips(watch_out=[
        Tip(text="Rappel his ult, then Cocoon.", patch="26.23", verified=False)]))
    body = TestClient(create_app(_content_with([garen]), NAMES)).post(
        "/plan", data={**LINEUP, "enemy_top": "Garen"}).text
    assert 'aria-label="Rappel (spider E)"' in body and 'aria-label="Cocoon (human E)"' in body
    assert "ab-legend" in body


PNG = b"\x89PNG fake"


def _icon_app(requests: list[str]):
    import httpx

    from elise.ingest.icons import IconCache

    def handler(request):
        requests.append(str(request.url))
        return httpx.Response(200, content=PNG)

    def build(tmp_path):
        icons = IconCache(httpx.Client(transport=httpx.MockTransport(handler)), tmp_path,
                          version="16.23.1")
        return TestClient(create_app(load_content(paths.data_dir()), NAMES, icons=icons))
    return build


def test_icon_routes_serve_cached_png(tmp_path):
    reqs: list[str] = []
    client = _icon_app(reqs)(tmp_path)
    r = client.get("/icons/ability/elisehumane.png")
    assert r.status_code == 200 and r.content == PNG and r.headers["content-type"] == "image/png"
    r = client.get("/icons/champion/MasterYi.png")
    assert r.status_code == 200 and r.content == PNG
    assert "max-age" in r.headers["cache-control"]


def test_icon_routes_reject_unknown_names(tmp_path):
    reqs: list[str] = []
    client = _icon_app(reqs)(tmp_path)
    assert client.get("/icons/ability/nope.png").status_code == 404
    assert client.get("/icons/champion/NotAChamp.png").status_code == 404
    assert reqs == []


def test_icon_routes_404_without_icon_cache(client):
    assert client.get("/icons/ability/eliser.png").status_code == 404


def test_off_role_tip_hidden_in_page():
    from elise.content.models import ChampionFile, EnemyTips, Tip
    garen = ChampionFile(champion="Garen", tags=[], as_enemy=EnemyTips(watch_out=[
        Tip(text="Jungle only tip.", patch="26.23", verified=False, roles=["jungle"])]))
    app = create_app(_content_with([garen]), NAMES)
    body = TestClient(app).post("/plan", data={**LINEUP, "enemy_top": "Garen"}).text
    assert "Jungle only tip." not in body
    body = TestClient(app).post(
        "/plan", data={**LINEUP, "enemy_top": "wukong", "enemy_jungle": "Garen"}).text
    assert "Jungle only tip." in body


def test_plan_shows_duel_row_for_enemy_jungler():
    from elise.content.models import ChampionFile, Duel
    d = Duel(patch="26.23", verified=False, source="general knowledge", levels={
        1: {"rating": "favored"}, 2: {"rating": "favored"}, 3: {"rating": "even"},
        6: {"rating": "unfavored", "why": "Alpha Strike dodges Cocoon."}})
    yi = ChampionFile(champion="MasterYi", tags=[], duel=d)
    body = TestClient(create_app(_content_with([yi]), NAMES)).post("/plan", data=LINEUP).text
    assert body.count('class="duel"') == 1
    row = body[body.index('class="duel"'):]
    for level in ("Lv 1", "Lv 2", "Lv 3", "Lv 6"):
        assert level in row
    assert "duel-favored" in row and "duel-even" in row and "duel-unfavored" in row
    assert 'aria-label="Cocoon (human E)"' in row
    assert "unverified" in row


def test_plan_says_when_jungler_has_no_duel(client):
    body = TestClient(create_app(_content_with([]), NAMES)).post("/plan", data=LINEUP).text
    assert "No 1v1 rating yet" in body
