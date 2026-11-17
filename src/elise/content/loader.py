"""Load and validate everything under data/."""

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ValidationError

from elise.content.models import ChampionFile, Content, ContentError, Trick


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
    try:
        return model.model_validate(_read_yaml(path))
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
    tags = _read_yaml(tags_path)
    if not isinstance(tags, dict) or not all(isinstance(v, str) for v in tags.values()):
        raise ContentError(tags_path, "must be a mapping of tag: English gloss")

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
    return Content(tags=tags, champions=champions, tricks=tricks)
