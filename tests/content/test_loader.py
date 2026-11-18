from pathlib import Path

import pytest
import yaml

from elise import paths
from elise.content.loader import load_content
from elise.content.models import ContentError

TIP = {"text": "Cocoon after X.", "patch": "26.22", "verified": False}


TAGS = {
    "role.burst": {"label": "Burst", "gloss": "Kills quickly"},
    "cc.hook": {"label": "Hook", "gloss": "Pulls a target"},
}


def make_data(
    tmp_path: Path,
    champions: dict[str, str | dict],
    tags: dict | None = None,
    tag_tips: list | str | None = None,
) -> Path:
    d = tmp_path / "data"
    (d / "champions").mkdir(parents=True)
    (d / "tags.yaml").write_text(yaml.safe_dump(tags or TAGS, allow_unicode=True))
    if tag_tips is not None:
        text = tag_tips if isinstance(tag_tips, str) else yaml.safe_dump(tag_tips)
        (d / "tag_tips.yaml").write_text(text)
    for name, body in champions.items():
        text = body if isinstance(body, str) else yaml.safe_dump(body)
        (d / "champions" / f"{name}.yaml").write_text(text)
    return d


def champ(cid="Zed", tags=("role.burst",), tip=TIP):
    return {"champion": cid, "tags": list(tags), "as_enemy": {"watch_out": [tip]}}


def test_loads_repo_seed_data():
    c = load_content(paths.data_dir())
    assert "MasterYi" in c.champions
    assert c.champions["MasterYi"].as_enemy.watch_out
    assert c.tricks[0].id == "plant-rappel"
    assert "cc.guaranteed" in c.tags


def test_valid_temp_data_loads(tmp_path):
    c = load_content(make_data(tmp_path, {"Zed": champ()}))
    assert c.champions["Zed"].as_enemy.watch_out[0].verified is False
    assert c.tricks == []


def test_unknown_tag_names_file_and_tag(tmp_path):
    d = make_data(tmp_path, {"Zed": champ(tags=["cc.nope"])})
    with pytest.raises(ContentError) as e:
        load_content(d)
    assert "Zed.yaml" in str(e.value) and "cc.nope" in str(e.value)


def test_missing_verified_is_error(tmp_path):
    tip = {"text": "x", "patch": "26.22"}
    d = make_data(tmp_path, {"Zed": champ(tip=tip)})
    with pytest.raises(ContentError) as e:
        load_content(d)
    assert "Zed.yaml" in str(e.value) and "verified" in str(e.value)


def test_invalid_yaml_names_file(tmp_path):
    d = make_data(tmp_path, {"Zed": "tags: ["})
    with pytest.raises(ContentError) as e:
        load_content(d)
    assert "Zed.yaml" in str(e.value)


def test_filename_must_match_champion(tmp_path):
    d = make_data(tmp_path, {"Yi": champ(cid="MasterYi")})
    with pytest.raises(ContentError) as e:
        load_content(d)
    assert "Yi.yaml" in str(e.value) and "MasterYi" in str(e.value)


def test_bad_patch_format(tmp_path):
    d = make_data(tmp_path, {"Zed": champ(tip={**TIP, "patch": "latest"})})
    with pytest.raises(ContentError) as e:
        load_content(d)
    assert "patch" in str(e.value)


def test_unknown_field_rejected(tmp_path):
    d = make_data(tmp_path, {"Zed": {**champ(), "as_enmy": {}}})
    with pytest.raises(ContentError) as e:
        load_content(d)
    assert "as_enmy" in str(e.value)


def test_missing_tags_file_is_content_error(tmp_path):
    with pytest.raises(ContentError) as e:
        load_content(tmp_path / "nowhere")
    assert "tags.yaml" in str(e.value)


def test_non_utf8_file_names_file(tmp_path):
    d = make_data(tmp_path, {})
    (d / "champions" / "Zed.yaml").write_bytes("text: '마스터 이'".encode("cp949"))
    with pytest.raises(ContentError) as e:
        load_content(d)
    assert "Zed.yaml" in str(e.value) and "UTF-8" in str(e.value)


TAG_TIP = {"tags": ["role.burst"], "side": "enemy", "kind": "watch_out", "text": "Do X.",
           "patch": "26.23", "verified": False, "source": "general knowledge"}


def test_repo_tags_have_label_and_gloss():
    c = load_content(paths.data_dir())
    assert all(t.label and t.gloss for t in c.tags.values())
    assert "projectile_block" in c.tags
    assert c.tags["cc.guaranteed"].label == "확정 CC"


def test_tip_optional_fields(tmp_path):
    tip = {**TIP, "source": "https://x", "note": "disputed: y", "roles": ["jungle"]}
    c = load_content(make_data(tmp_path, {"Zed": champ(tip=tip)}))
    t = c.champions["Zed"].as_enemy.watch_out[0]
    assert (t.source, t.note, t.roles) == ("https://x", "disputed: y", ["jungle"])


def test_tip_bad_role_rejected(tmp_path):
    d = make_data(tmp_path, {"Zed": champ(tip={**TIP, "roles": ["adc"]})})
    with pytest.raises(ContentError) as e:
        load_content(d)
    assert "Zed.yaml" in str(e.value)


def test_tag_tips_load(tmp_path):
    c = load_content(make_data(tmp_path, {}, tag_tips=[TAG_TIP]))
    assert c.tag_tips[0].tags == ["role.burst"]


def test_tag_tips_file_optional(tmp_path):
    assert load_content(make_data(tmp_path, {})).tag_tips == []


def test_tag_tip_unknown_tag(tmp_path):
    d = make_data(tmp_path, {}, tag_tips=[{**TAG_TIP, "tags": ["cc.nope"]}])
    with pytest.raises(ContentError) as e:
        load_content(d)
    assert "tag_tips.yaml" in str(e.value) and "cc.nope" in str(e.value)


def test_tag_tip_ally_must_be_tip(tmp_path):
    d = make_data(tmp_path, {}, tag_tips=[{**TAG_TIP, "side": "ally"}])
    with pytest.raises(ContentError) as e:
        load_content(d)
    assert "tag_tips.yaml" in str(e.value)


def test_tag_tip_enemy_cannot_be_tip(tmp_path):
    d = make_data(tmp_path, {}, tag_tips=[{**TAG_TIP, "kind": "tip"}])
    with pytest.raises(ContentError):
        load_content(d)


def test_tag_tip_requires_source(tmp_path):
    entry = {k: v for k, v in TAG_TIP.items() if k != "source"}
    d = make_data(tmp_path, {}, tag_tips=[entry])
    with pytest.raises(ContentError) as e:
        load_content(d)
    assert "source" in str(e.value)


def test_tag_tips_must_be_a_list(tmp_path):
    d = make_data(tmp_path, {}, tag_tips="a: 1")
    with pytest.raises(ContentError) as e:
        load_content(d)
    assert "tag_tips.yaml" in str(e.value)


def test_old_string_tag_format_rejected(tmp_path):
    d = make_data(tmp_path, {}, tags={"role.burst": "Burst"})
    with pytest.raises(ContentError) as e:
        load_content(d)
    assert "tags.yaml" in str(e.value)


DUEL = {
    "patch": "26.23", "verified": False, "source": "general knowledge",
    "levels": {
        1: {"rating": "even"},
        2: {"rating": "favored", "why": "Two spells each form."},
        3: {"rating": "favored"},
        6: {"rating": "unfavored", "why": "Their ult wins the fight."},
    },
}


def test_duel_loads(tmp_path):
    d = make_data(tmp_path, {"Zed": {**champ(), "duel": DUEL}})
    duel = load_content(d).champions["Zed"].duel
    assert [lv for lv in duel.levels] == [1, 2, 3, 6]
    assert duel.levels[6].rating == "unfavored" and duel.levels[1].why is None


def test_duel_optional(tmp_path):
    assert load_content(make_data(tmp_path, {"Zed": champ()})).champions["Zed"].duel is None


@pytest.mark.parametrize("levels", [
    {1: {"rating": "even"}, 2: {"rating": "even"}, 3: {"rating": "even"}},
    {**DUEL["levels"], 4: {"rating": "even"}},
    {**DUEL["levels"], 1: {"rating": "winning"}},
])
def test_duel_needs_exactly_levels_1_2_3_6_with_known_ratings(tmp_path, levels):
    d = make_data(tmp_path, {"Zed": {**champ(), "duel": {**DUEL, "levels": levels}}})
    with pytest.raises(ContentError, match="Zed.yaml"):
        load_content(d)


def test_duel_requires_source(tmp_path):
    duel = {k: v for k, v in DUEL.items() if k != "source"}
    with pytest.raises(ContentError):
        load_content(make_data(tmp_path, {"Zed": {**champ(), "duel": duel}}))
