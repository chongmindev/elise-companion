from pathlib import Path

import pytest
import yaml

from elise import paths
from elise.content.loader import load_content
from elise.content.models import ContentError

TIP = {"text": "Cocoon after X.", "patch": "26.22", "verified": False}


def make_data(tmp_path: Path, champions: dict[str, str | dict], tags: dict | None = None) -> Path:
    d = tmp_path / "data"
    (d / "champions").mkdir(parents=True)
    (d / "tags.yaml").write_text(yaml.safe_dump(tags or {"role.burst": "Burst"}))
    for name, body in champions.items():
        text = body if isinstance(body, str) else yaml.safe_dump(body)
        (d / "champions" / f"{name}.yaml").write_text(text)
    return d


def champ(cid="Zed", tags=("role.burst",), tip=TIP):
    return {"champion": cid, "tags": list(tags), "as_enemy": {"watch_out": [tip]}}


def test_loads_repo_seed_data():
    c = load_content(paths.data_dir())
    assert "MasterYi" in c.champions
    assert c.champions["MasterYi"].as_enemy.go_for[0].priority == "high"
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
