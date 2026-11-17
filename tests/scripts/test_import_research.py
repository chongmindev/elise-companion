import shutil
from pathlib import Path

import pytest
import yaml

from elise import paths
from elise.content.loader import load_content
from scripts.import_research import (
    main,
    parse_tables,
    parse_tags,
    to_note,
    to_priority,
    to_source,
)

MINI = Path(__file__).parent / "fixtures" / "mini_report.md"


@pytest.fixture(autouse=True)
def no_overrides(monkeypatch):
    """The real overrides target the full report; the mini report uses none unless a test sets them."""
    import scripts.import_research as ir

    monkeypatch.setattr(ir, "TAG_TIP_ROLES", {})
    monkeypatch.setattr(ir, "TAG_TIP_DROP", set())


def test_parse_tables_finds_all_sections():
    tables = parse_tables(MINI.read_text())
    assert set(tables) == {"tags", "tag_tips", "junglers", "laners", "allies"}
    assert {k: len(v) for k, v in tables.items()} == {
        "tags": 6, "tag_tips": 2, "junglers": 3, "laners": 2, "allies": 3}
    assert tables["junglers"][0]["ID"] == "LeeSin"
    assert tables["tag_tips"][1]["Side / kind"] == "enemy / watch_out"


def test_to_source_extracts_urls():
    assert to_source("[A](https://a) ; [B](https://b)") == "https://a; https://b"
    assert to_source("general knowledge") == "general knowledge"
    assert to_source("general knowledge; [W](https://w)") == "general knowledge; https://w"


def test_to_note_and_priority():
    assert (to_note("wiki-confirmed"), to_priority("wiki-confirmed")) == (None, "high")
    assert to_priority("wiki-confirmed rule") == "high"
    assert to_priority("guide (templated)") == "normal"


@pytest.mark.parametrize("label", [
    "general knowledge", "guide", "wiki-confirmed rule", "wiki-confirmed (Data Dragon) mechanic",
    "guide + general knowledge", "general knowledge; difficulty **disputed**",
    "guide; difficulty **disputed**", "guide (two sources agree)",
])
def test_to_note_drops_labels_without_a_caveat(label):
    assert to_note(label) is None


def test_to_note_keeps_caveats_cleanly():
    snippet = to_note("search-snippet")
    assert "search snippet" in snippet
    disputed = to_note("**disputed** for Rappel: the wiki says X ([Untargetability wiki](https://w))")
    assert disputed.startswith("Disputed") and "**" not in disputed and "](" not in disputed
    assert "Untargetability wiki" in disputed
    shaco = to_note('**disputed**: no source confirms it. (The original note said "Deceive", but no.)')
    assert "original note" not in shaco and shaco.startswith("Disputed")
    assert "pre-rework" in to_note("general knowledge (**pre-rework assumption**; recheck)")
    assert "older guide" in to_note("guide (pre-15 patch)").lower()
    assert to_note("search-snippet; difficulty **disputed**") == to_note("search-snippet")


def test_parse_tags_borderline():
    assert parse_tags("mobility.dash, role.burst (stealth?)") == (
        ["mobility.dash", "role.burst"], ["stealth"])
    assert parse_tags("spellshield, cc.guaranteed?") == (["spellshield"], ["cc.guaranteed"])


def test_main_writes_valid_content(tmp_path, capsys):
    data = tmp_path / "data"
    data.mkdir()
    shutil.copy(paths.data_dir() / "tags.yaml", data / "tags.yaml")
    main(MINI, data)
    c = load_content(data)
    assert set(c.champions) == {"LeeSin", "MasterYi", "Sivir", "Morgana", "Leona", "Nautilus"}
    lee = c.champions["LeeSin"]
    assert lee.as_enemy.watch_out[0].roles == ["jungle"]
    assert lee.as_enemy.watch_out[0].source == "https://www.aussyelo.com/guides/elise-guide"
    assert "older guide" in lee.as_enemy.watch_out[0].note.lower()
    sivir = c.champions["Sivir"].as_enemy.watch_out[0]
    assert sivir.roles is None and sivir.priority == "high" and sivir.note is None
    assert c.champions["Leona"].as_ally[0].text.startswith("When Leona")
    assert c.tag_tips[1].tags == ["mobility.dash"] and c.tag_tips[1].kind == "watch_out"
    all_tips = [t for ch in c.champions.values()
                for t in ch.as_ally + ch.as_enemy.watch_out + ch.as_enemy.go_for] + c.tag_tips
    assert all(t.verified is False and t.patch == "26.23" for t in all_tips)
    out = capsys.readouterr().out
    assert "MasterYi" in out and "stealth" in out


def test_main_rejects_unknown_tags(tmp_path, capsys):
    data = tmp_path / "data"
    data.mkdir()
    tags = yaml.safe_load((paths.data_dir() / "tags.yaml").read_text())
    del tags["mobility.dash"]
    (data / "tags.yaml").write_text(yaml.safe_dump(tags, allow_unicode=True))
    try:
        main(MINI, data)
        raise AssertionError("expected SystemExit")
    except SystemExit as e:
        assert e.code == 1
    assert "mobility.dash" in capsys.readouterr().out
    assert not (data / "champions").exists()


def test_multi_champion_row_applies_to_each(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    shutil.copy(paths.data_dir() / "tags.yaml", data / "tags.yaml")
    main(MINI, data)
    c = load_content(data)
    for cid in ("Leona", "Nautilus"):
        assert "When their engage lands, follow with Cocoon." in [
            t.text for t in c.champions[cid].as_ally]


def test_written_yaml_has_no_anchors(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    shutil.copy(paths.data_dir() / "tags.yaml", data / "tags.yaml")
    main(MINI, data)
    for f in [*(data / "champions").glob("*.yaml"), data / "tag_tips.yaml"]:
        text = f.read_text()
        assert "&id" not in text and "*id" not in text, f.name


def test_tag_tip_overrides(tmp_path, monkeypatch):
    import scripts.import_research as ir
    monkeypatch.setattr(ir, "TAG_TIP_ROLES", {"When their dash is up, hold Cocoon.": ["jungle"]})
    monkeypatch.setattr(ir, "TAG_TIP_DROP", {"When their hook lands, Cocoon the pulled target."})
    data = tmp_path / "data"
    data.mkdir()
    shutil.copy(paths.data_dir() / "tags.yaml", data / "tags.yaml")
    main(MINI, data)
    c = load_content(data)
    assert [t.text for t in c.tag_tips] == ["When their dash is up, hold Cocoon."]
    assert c.tag_tips[0].roles == ["jungle"]


def test_stale_override_is_an_error(tmp_path, monkeypatch, capsys):
    import scripts.import_research as ir
    monkeypatch.setattr(ir, "TAG_TIP_DROP", {"No such tip."})
    data = tmp_path / "data"
    data.mkdir()
    shutil.copy(paths.data_dir() / "tags.yaml", data / "tags.yaml")
    with pytest.raises(SystemExit):
        main(MINI, data)
    assert "No such tip." in capsys.readouterr().out
