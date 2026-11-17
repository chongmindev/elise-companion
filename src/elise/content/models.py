"""Schemas for the hand-written content under data/."""

from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Patch = Annotated[str, Field(pattern=r"^\d+\.\d+$")]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Tip(_Strict):
    text: str
    patch: Patch
    verified: bool
    priority: Literal["high", "normal", "low"] = "normal"


class EnemyTips(_Strict):
    watch_out: list[Tip] = []
    go_for: list[Tip] = []


class ChampionFile(_Strict):
    champion: str
    tags: list[str]
    as_enemy: EnemyTips = EnemyTips()
    as_ally: list[Tip] = []


class Trick(_Strict):
    id: str
    title: str
    category: Literal["mobility", "tower", "combo", "jungle_clear", "vision", "misc"]
    description: str
    how_to: list[str]
    patch: Patch
    verified: bool
    source: str


class Content(_Strict):
    tags: dict[str, str]
    champions: dict[str, ChampionFile]
    tricks: list[Trick]


class ContentError(Exception):
    def __init__(self, path: Path, problem: str):
        self.path = path
        self.problem = problem
        super().__init__(f"{path}: {problem}")
