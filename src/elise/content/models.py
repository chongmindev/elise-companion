"""Schemas for the hand-written content under data/."""

from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Patch = Annotated[str, Field(pattern=r"^\d+\.\d+$")]
Role = Literal["top", "jungle", "mid", "bot", "support"]
Priority = Literal["high", "normal", "low"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Tip(_Strict):
    text: str
    text_ko: str | None = None  # Korean version; ability names stay in English for icons
    patch: Patch
    verified: bool
    priority: Priority = "normal"
    source: str | None = None
    note: str | None = None
    note_ko: str | None = None
    roles: list[Role] | None = None


class TagTip(_Strict):
    """A tip written once for a tag; applies to every champion with any of `tags`."""

    tags: Annotated[list[str], Field(min_length=1)]
    side: Literal["ally", "enemy"]
    kind: Literal["tip", "watch_out", "go_for"]
    text: str
    text_ko: str | None = None
    patch: Patch
    verified: bool
    source: str
    note: str | None = None
    note_ko: str | None = None
    priority: Priority = "normal"
    roles: list[Role] | None = None

    @model_validator(mode="after")
    def _side_matches_kind(self) -> "TagTip":
        if (self.side == "ally") != (self.kind == "tip"):
            raise ValueError("ally tips use kind 'tip'; enemy tips use 'watch_out' or 'go_for'")
        return self


class TagInfo(_Strict):
    label: str
    gloss: str
    label_ko: str | None = None


class EnemyTips(_Strict):
    watch_out: list[Tip] = []
    go_for: list[Tip] = []


DUEL_LEVELS = (1, 2, 3, 6)


class DuelLevel(_Strict):
    rating: Literal["favored", "even", "unfavored"]  # from Elise's side
    why: str | None = None
    why_ko: str | None = None


class Duel(_Strict):
    """Who wins a fair 1v1 between Elise and this jungler, by level."""

    levels: dict[Literal[1, 2, 3, 6], DuelLevel]
    patch: Patch
    verified: bool
    source: str
    note: str | None = None
    note_ko: str | None = None

    @model_validator(mode="after")
    def _all_levels(self) -> "Duel":
        if set(self.levels) != set(DUEL_LEVELS):
            raise ValueError(f"duel needs exactly levels {', '.join(map(str, DUEL_LEVELS))}")
        self.levels = {lv: self.levels[lv] for lv in DUEL_LEVELS}
        return self


class ChampionFile(_Strict):
    champion: str
    tags: list[str]
    as_enemy: EnemyTips = EnemyTips()
    as_ally: list[Tip] = []
    duel: Duel | None = None


class Trick(_Strict):
    id: str
    title: str
    title_ko: str | None = None
    category: Literal["mobility", "tower", "combo", "jungle_clear", "vision", "misc"]
    description: str
    description_ko: str | None = None
    how_to: list[str]
    how_to_ko: list[str] | None = None
    patch: Patch
    verified: bool
    source: str


class Content(_Strict):
    tags: dict[str, TagInfo]
    champions: dict[str, ChampionFile]
    tricks: list[Trick]
    tag_tips: list[TagTip] = []


class ContentError(Exception):
    def __init__(self, path: Path, problem: str):
        self.path = path
        self.problem = problem
        super().__init__(f"{path}: {problem}")
