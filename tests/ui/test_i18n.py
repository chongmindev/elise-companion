import re

import pytest
from fastapi.testclient import TestClient

from elise import paths
from elise.content.loader import load_content
from elise.ui import i18n
from elise.ui.app import HERE, create_app
from tests.ui.test_app import LINEUP, NAMES
from tests.ui.test_stats_page import STATS

KO_NAMES = {"MasterYi": "마스터 이", "MonkeyKing": "오공", "Kaisa": "카이사", "Elise": "엘리스",
            "Leona": "레오나", "Ahri": "아리", "Jinx": "징크스", "Darius": "다리우스",
            "Thresh": "쓰레쉬", "Syndra": "신드라", "Garen": "가렌"}


@pytest.fixture
def korean(monkeypatch):
    monkeypatch.setattr(i18n, "DEFAULT_LANG", "ko")


def client(**kw):
    return TestClient(create_app(load_content(paths.data_dir()), NAMES, KO_NAMES, stats=STATS,
                                 **kw), follow_redirects=False)


def test_korean_is_the_default(korean):
    text = client().get("/").text
    assert '<html lang="ko">' in text and "게임 플랜" in text
    assert 'href="/lang/en?next=/"' in text and "English" in text


def test_language_button_sets_a_cookie_and_returns_to_the_page(korean):
    c = client()
    r = c.get("/lang/en", params={"next": "/stats?tier=Master%2B"})
    assert r.status_code == 303 and r.headers["location"] == "/stats?tier=Master%2B"
    assert "lang=en" in r.headers["set-cookie"]
    text = c.get("/").text
    assert '<html lang="en">' in text and "Game plan" in text
    assert 'href="/lang/ko?next=/"' in text and "한국어" in text


@pytest.mark.parametrize("bad", ["https://evil.example", "//evil.example", "stats"])
def test_language_button_only_returns_to_this_site(bad):
    r = client().get("/lang/en", params={"next": bad})
    assert r.headers["location"] == "/"


def test_unknown_language_is_404():
    assert client().get("/lang/fr").status_code == 404


def test_korean_mode_uses_korean_champion_names(korean):
    c = client()
    assert "마스터 이" in c.get("/stats").text
    plan = c.post("/plan", data=LINEUP).text
    assert "레오나" in plan and "<h2>적</h2>" in plan


def test_korean_mode_uses_korean_riot_names_and_descriptions(korean):
    text = client(ko_riot={"item": {3100: "리치베인"}, "rune": {8128: "어둠의 수확"}},
                  ko_descriptions={"rune": {8128: "영혼을 수확합니다."}}).get("/stats").text
    assert 'alt="리치베인"' in text
    assert 'alt="어둠의 수확"' in text and 'data-short="영혼을 수확합니다."' in text


def test_every_template_string_has_a_korean_translation():
    calls = re.compile(r"""\bt\(\s*(["'])(.+?)\1""", re.DOTALL)
    missing = [m.group(2) for p in HERE.glob("templates/*.html")
               for m in calls.finditer(p.read_text(encoding="utf-8"))
               if m.group(2) not in i18n.KO]
    assert not missing, missing
    assert not [k for k in i18n.KO if not i18n.KO[k]]


def test_t_formats_and_falls_back_to_english():
    token = i18n.current.set("ko")
    try:
        assert i18n.t("Stats") == "통계"
        assert i18n.t("not translated {n}", n=3) == "not translated 3"
    finally:
        i18n.current.reset(token)
