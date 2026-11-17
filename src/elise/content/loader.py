"""Load and validate everything under data/."""

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, TypeAdapter, ValidationError

from elise.content.models import ChampionFile, Content, ContentError, TagInfo, TagTip, Trick


def _read_yaml(path: Path) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise ContentError(path, "file not found") from e
    except UnicodeDecodeError as e:
        raise ContentError(path, "not valid UTF-8; re-save the file as UTF-8") from e
    except OSError as e:
        raise ContentError(path, f"cannot read file: {e}") from e
    except yaml.YAMLError as e:
        raise ContentError(path, f"invalid YAML: {e}") from e


def _validate[M: BaseModel](model: type[M], path: Path) -> M:
    return _validate_as(TypeAdapter(model), path)


def _validate_as(adapter: TypeAdapter, path: Path) -> Any:
    try:
        return adapter.validate_python(_read_yaml(path))
    except ValidationError as e:
        problems = "; ".join(
            f"{'.'.join(str(p) for p in err['loc']) or '(file)'}: {err['msg']}"
            for err in e.errors()
        )
        raise ContentError(path, problems) from e


def _yaml_files(directory: Path) -> list[Path]:
    return sorted(directory.glob("*.yaml")) if directory.is_dir() else []


def load_content(data_dir: Path) -> Content:
    tags_path = data_dir / "tags.yaml"
    tags = _validate_as(TypeAdapter(dict[str, TagInfo]), tags_path)

    champions: dict[str, ChampionFile] = {}
    for path in _yaml_files(data_dir / "champions"):
        champ = _validate(ChampionFile, path)
        if champ.champion != path.stem:
            raise ContentError(
                path, f"champion '{champ.champion}' must match the file name '{path.stem}'"
            )
        unknown = [t for t in champ.tags if t not in tags]
        if unknown:
            raise ContentError(path, f"unknown tags {unknown}; add them to tags.yaml first")
        champions[champ.champion] = champ

    tricks = [_validate(Trick, path) for path in _yaml_files(data_dir / "tricks")]

    tag_tips_path = data_dir / "tag_tips.yaml"
    tag_tips: list[TagTip] = []
    if tag_tips_path.exists():
        tag_tips = _validate_as(TypeAdapter(list[TagTip]), tag_tips_path) or []
        unknown = sorted({t for tip in tag_tips for t in tip.tags if t not in tags})
        if unknown:
            raise ContentError(tag_tips_path, f"unknown tags {unknown}; add them to tags.yaml first")
    return Content(tags=tags, champions=champions, tricks=tricks, tag_tips=tag_tips)
