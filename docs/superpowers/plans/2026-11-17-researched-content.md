# Researched Content Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every champion in a lineup shows researched tips: champion-specific tips first (filtered by the position they're played in), then tag tips, each with its source and any caveat note.

**Architecture:** Content schema grows (`Tip.source/note/roles`, `tags.yaml` → `{label, gloss}`, new `data/tag_tips.yaml`). The engine takes `{position: champion}` maps, matches tag tips through champion tags, filters by `roles`, and returns `PlanTip`s that say which tag produced them. A one-off importer turns the research report's tables into YAML so the 172 champion files and ~200 tips are generated deterministically, then committed as content.

**Tech Stack:** existing (Python 3.12, uv, pydantic v2, PyYAML, FastAPI/Jinja2, pytest, ruff). No new dependencies.

**Spec:** `docs/superpowers/specs/2026-11-17-content-research-design.md`; drafting source `docs/research/reports/Elise jungle matchup tips.md`; rules in `CLAUDE.md`.

## Global Constraints

- Every drafted tip: `patch: "26.23"`, `verified: false`, `source` set (URL(s) or `"general knowledge"`). Claude never sets `verified: true`.
- Tip text is one sentence: no newline, ≤ 240 characters. No win-rate numbers; no difficulty ratings ("hard/easy matchup") in tip text.
- Data Dragon IDs as keys; new tags go into `tags.yaml` with a short `label` and an English `gloss`.
- Positions: `Role = Literal["top", "jungle", "mid", "bot", "support"]`; allies never have `jungle` (Elise).
- `src/elise/engine` imports no web code (existing test).
- Champion-specific tips always come before tag tips.

## Review Focus

1. **Off-role champion** (Graves played top) → no `roles: [jungle]` tips shown for him; his tag tips still show. Test in Task 2.
2. **Champion with many tags** (Alistar has 7) → the list stays readable: at most `TAG_TIP_LIMIT = 3` tag tips per list (champion-specific tips uncapped), highest priority first. *(Plan's call: a loading-screen read must be short.)* Test in Task 2.
3. **One tag-tip entry matching two of a champion's tags** → shown once, labelled with the first matching tag in the entry. Test in Task 2.
4. **Side leakage** → an `ally` tag tip never appears in an enemy section and vice versa. Test in Task 2.
5. **A bad `tag_tips.yaml` entry** (unknown tag, `side: ally` with `kind: watch_out`, missing `source`) → app refuses to start naming `tag_tips.yaml` and the problem. Test in Task 1.

---

### Task 1: Content schema — tip fields, tag labels, tag tips

**Files:**
- Modify: `src/elise/content/models.py`, `src/elise/content/loader.py`, `data/tags.yaml`, `data/champions/MasterYi.yaml` (add `source: "general knowledge"` to both tips), `CLAUDE.md` (Tag system + schema snippets)
- Create: `data/tag_tips.yaml` (empty list `[]` for now)
- Test: `tests/content/test_loader.py`

**Interfaces:**
- Produces:
  - `Role = Literal["top","jungle","mid","bot","support"]` in `models.py`.
  - `Tip` adds `source: str | None = None`, `note: str | None = None`, `roles: list[Role] | None = None`.
  - `TagInfo(label: str, gloss: str)`; `Content.tags: dict[str, TagInfo]`.
  - `TagTip(tags: list[str] (min 1), side: Literal["ally","enemy"], kind: Literal["tip","watch_out","go_for"], text, patch, verified, source: str (required), note=None, priority="normal", roles=None)` with a model validator: `ally` ⇔ `kind == "tip"`.
  - `Content.tag_tips: list[TagTip]` (default `[]`); loader reads `data/tag_tips.yaml` if present (missing file → `[]`), checks every tag exists → `ContentError(tag_tips.yaml path, "unknown tags [...]")`.
- `tags.yaml` new shape, e.g. `cc.guaranteed: {label: "확정 CC", gloss: "Point-and-click or near-certain hard CC (e.g. Annie's stun, Lulu's polymorph)"}`. Add the report's new tags: `mobility.dash`, `projectile_block`, `stasis`, `threat.cheat_death`, `stealth`; widen `spellshield` gloss to "Blocks or negates Cocoon's stun: spell shields (Sivir E, Nocturne W, Banshee's Veil) and CC-immunity shields (Morgana E, Malzahar passive)".

- [ ] **Step 1: Write failing tests** in `tests/content/test_loader.py` (update `make_data` to write tags as `{tag: {"label": ..., "gloss": ...}}` and optionally `tag_tips`):

```python
def test_repo_tags_have_label_and_gloss():           # every TagInfo has non-empty label and gloss; "projectile_block" in tags
def test_tip_optional_fields(tmp_path): ...          # tip with source/note/roles: [jungle] loads; roles == ["jungle"]
def test_tip_bad_role_rejected(tmp_path): ...        # roles: [adc] -> ContentError naming Zed.yaml
def test_tag_tips_load(tmp_path): ...                # one valid entry -> content.tag_tips[0].tags == ["role.burst"]
def test_tag_tip_unknown_tag(tmp_path): ...          # ContentError, "tag_tips.yaml" and "cc.nope" in str
def test_tag_tip_ally_must_be_tip(tmp_path): ...     # side: ally, kind: watch_out -> ContentError naming tag_tips.yaml
def test_tag_tip_requires_source(tmp_path): ...      # no source -> ContentError, "source" in str
def test_old_string_tag_format_rejected(tmp_path):   # tags.yaml {"role.burst": "Burst"} -> ContentError naming tags.yaml
```

- [ ] **Step 2:** `uv run pytest tests/content -q` → new tests FAIL.
- [ ] **Step 3:** Implement models + loader; convert `data/tags.yaml` to the new shape (labels short, ≤ 16 chars, Korean term where CLAUDE.md uses one: 확정 CC); create `data/tag_tips.yaml` as `[]`; update CLAUDE.md's tag-system section and schema example (`source:`, optional `note:`/`roles:`; `tags.yaml` `{label, gloss}`; `tag_tips.yaml` entry shape).
- [ ] **Step 4:** `uv run pytest -q && uv run ruff check .` → all pass (fix fixtures in `tests/engine` / `tests/ui` that build `Content(tags=...)` to use `TagInfo`).
- [ ] **Step 5: Commit** — `feat: tip source/note/roles, tag labels, tag tips schema`

### Task 2: Engine — positions, tag matching, role filter

**Files:**
- Modify: `src/elise/engine/plan.py`
- Test: `tests/engine/test_plan.py` (rewrite lineup inputs to position maps)

**Interfaces:**
- Consumes: `Content`, `Tip`, `TagTip`, `TagInfo`, `Role` (Task 1).
- Produces:
  - `ALLY_ROLES: list[Role] = ["top","mid","bot","support"]`, `ENEMY_ROLES: list[Role] = ["top","jungle","mid","bot","support"]`, `TAG_TIP_LIMIT = 3` in `plan.py`.
  - `PlanTip(tip: Tip | TagTip, via_tag: str | None, via_label: str | None)`.
  - `AllySection(role: Role, champion: str, tips: list[PlanTip], has_data: bool)`; `EnemySection(role: Role, champion: str, watch_out: list[PlanTip], go_for: list[PlanTip], has_data: bool)`; `GamePlan` unchanged in shape.
  - `build_plan(allies: dict[Role, str], enemies: dict[Role, str], content: Content) -> GamePlan` — keys must equal `ALLY_ROLES` / `ENEMY_ROLES` sets (else `InvalidLineup`); existing Elise/duplicate checks kept. Sections come out in `ALLY_ROLES` / `ENEMY_ROLES` order.
- Algorithm per list (champion `cid` at `role`, side `ally|enemy`, kind):
  1. Champion tips of that kind whose `roles` is None or contains `role`, sorted high→normal→low → `PlanTip(via_tag=None)`.
  2. Tag tips with matching side/kind, `roles` None or containing `role`, and any tag in the champion's tags; `via_tag` = first tag in the entry's `tags` that the champion has; each entry at most once; sort by priority then by position of `via_tag` in the champion's `tags`; keep the first `TAG_TIP_LIMIT`.
  3. Result = 1 + 2. `has_data` = champion has a file.

- [ ] **Step 1: Write failing tests** (build a small `Content` in-test; existing tests adapted to dict inputs):

```python
def test_sections_follow_role_order(): ...            # plan.enemies roles == ENEMY_ROLES; allies == ALLY_ROLES
def test_missing_role_rejected(): ...                 # enemies without "jungle" -> InvalidLineup
def test_role_filter_off_role(): ...                  # Graves tip roles [jungle]; Graves at enemy top -> not shown; at jungle -> shown
def test_tag_tips_follow_champion_tips(): ...         # champ tip first, then tag tip with via_label == "확정 CC"
def test_tag_tip_matched_by_two_tags_once(): ...      # entry tags [cc.hook, cc.knockup], champion has both -> one PlanTip, via_tag == "cc.hook"
def test_tag_tip_side_does_not_leak(): ...            # ally-side tag tip absent from enemy section and vice versa
def test_tag_tip_limit(): ...                         # champion with 5 matching enemy watch_out tag tips -> 3 shown, highs first
def test_champion_without_file_gets_no_tag_tips(): ...# no file -> has_data False, lists empty
```

- [ ] **Step 2:** `uv run pytest tests/engine -q` → FAIL. Implement. Re-run → PASS (including `test_engine_has_no_web_imports`).
- [ ] **Step 3: Commit** — `feat: tag tip matching and position-aware plans`

### Task 3: Page — positions in, tag labels, notes and sources out

**Files:**
- Modify: `src/elise/ui/app.py`, `src/elise/ui/templates/plan.html`, `src/elise/ui/static/style.css`
- Test: `tests/ui/test_app.py`

**Interfaces:**
- Consumes: `build_plan(dict, dict, content)`, `ALLY_ROLES`, `ENEMY_ROLES`, `PlanTip` (Task 2). `app.py` drops its own role lists and imports them from the engine (keeps `ROLES` labels dict for display).
- `plan.html`: each tip renders text; if `via_label` → `<span class="via">via {{ via_label }}</span>`; if `tip.note` → `<small class="note">{{ tip.note }}</small>`; if `tip.source` → `<small class="source">` with each `;`-separated part rendered as a link when it starts with `http`, else text. Section role comes from `section.role`.

- [ ] **Step 1: Write failing tests:**

```python
def test_plan_shows_via_label_note_and_source(): ...  # Content with a tag tip (label "확정 CC", note "disputed: x", source "https://wiki.leagueoflegends.com/en-us/Elise") on an enemy -> body has 'via 확정 CC', 'disputed: x', 'href="https://wiki.leagueoflegends.com/en-us/Elise"'
def test_general_knowledge_source_is_text(): ...      # source "general knowledge" -> text present, no href for it
def test_off_role_tip_hidden_in_page(): ...           # jungle-only tip for Garen not shown when Garen entered as enemy_top
```

- [ ] **Step 2:** `uv run pytest tests/ui -q` → FAIL. Implement. Full suite + ruff → PASS.
- [ ] **Step 3: Commit** — `feat: show tag labels, notes and sources on the plan`

### Task 4: Research importer

**Files:**
- Create: `scripts/import_research.py`, `tests/scripts/test_import_research.py`, `tests/scripts/fixtures/mini_report.md`

**Interfaces:**
- Produces (pure functions; `main()` writes files):
  - `parse_tables(md: str) -> dict[str, list[dict[str, str]]]` — finds the tables under the report headings and returns rows keyed by section: `"tags"` (ID | Tags), `"tag_tips"` (Tag | Side / kind | Tip | Source | Confidence), `"junglers"` (ID | Kind | Tip | Source | Confidence, under "### Per-jungler tips"), `"laners"` (same columns, under "## Laners and supports"), `"allies"` (ID | Tip | Source | Confidence). Section matched by the nearest preceding `##`/`###` heading containing `Per-jungler tips` / `Laners and supports` / `Allies who` / `tag tips` / `All 172 champions`.
  - `to_source(cell: str) -> str` — all markdown-link URLs joined by `"; "`; if none, the cell text stripped.
  - `to_note(confidence: str) -> str | None` — `None` if confidence is exactly `"general knowledge"` or `"wiki-confirmed"`; otherwise the confidence text verbatim.
  - `to_priority(confidence: str) -> str` — `"high"` if it starts with `"wiki-confirmed"`, else `"normal"`.
  - `parse_tags(cell: str) -> tuple[list[str], list[str]]` — (confirmed tags, borderline tags): tokens split on `,`; anything with `?` or inside parentheses is borderline and excluded from confirmed.
  - `main(report: Path, data_dir: Path) -> None` — writes `data/champions/<ID>.yaml` for every row of `tags` (overwriting; MasterYi's old seed tips are replaced by the report's), adding jungler tips with `roles: [jungle]` into `as_enemy`, laner tips into `as_enemy`, ally tips into `as_ally`; writes `data/tag_tips.yaml`; every tip gets `patch: "26.23"`, `verified: false`. Prints borderline tags per champion and any tag not in `tags.yaml` (exit 1 if unknown tags, listing them).

- [ ] **Step 1: Write `mini_report.md`** with one small table per section (2 rows each, including a `?` tag, a markdown-link source, a "disputed" confidence) and failing tests:

```python
def test_parse_tables_finds_all_sections():          # keys == {"tags","tag_tips","junglers","laners","allies"}; len 2 each
def test_to_source_extracts_urls():                  # "[A](https://a) ; [B](https://b)" -> "https://a; https://b"; "general knowledge" -> same
def test_to_note_and_priority():                     # "wiki-confirmed" -> (None, "high"); "guide (templated)" -> ("guide (templated)", "normal")
def test_parse_tags_borderline():                    # "mobility.dash, role.burst (stealth?)" -> (["mobility.dash","role.burst"], ["stealth"])
def test_main_writes_valid_content(tmp_path):        # copy repo tags.yaml into tmp data dir; main(mini_report, tmp) ; load_content(tmp) succeeds;
                                                     # jungler tip has roles == ["jungle"]; all tips verified False and patch "26.23"
```

- [ ] **Step 2:** `uv run pytest tests/scripts -q` → FAIL. Implement. Re-run → PASS. ruff clean.
- [ ] **Step 3: Commit** — `feat: importer from research report tables to content YAML`

### Task 5: Generate and check the content

**Files:**
- Create: `tests/fixtures/ddragon_ids.txt` (172 IDs + Elise from `.cache/ddragon/16.23.1/en_US/champion.json`, one per line), `tests/content/test_repo_content.py`
- Generated/Modify: `data/champions/*.yaml` (172), `data/tag_tips.yaml`, `data/tags.yaml` (only if the importer reports unknown tags)

**Interfaces:**
- Consumes: `scripts/import_research.py main()` (Task 4), `load_content` (Task 1).

- [ ] **Step 1: Write failing repo-content tests** in `tests/content/test_repo_content.py`:

```python
def test_champion_files_are_real_ids():          # every data/champions/*.yaml stem in ddragon_ids.txt
def test_every_champion_has_a_file():            # every id in ddragon_ids.txt except "Elise" has a file
def test_all_drafted_tips_have_source():          # every Tip and TagTip in load_content(repo) has non-empty source
def test_tip_text_is_one_sentence():              # no "\n", len <= 240, for all tips and tag tips
def test_coverage_floor():                        # >= 30 tag tips; >= 30 champions with roles:[jungle] tips; >= 25 with as_ally tips; >= 25 non-jungle as_enemy
def test_no_win_rate_numbers():                   # no tip text matches r"\d+(\.\d+)?\s?%"
```

- [ ] **Step 2:** Create `ddragon_ids.txt`; `uv run pytest tests/content/test_repo_content.py -q` → FAIL (files missing).
- [ ] **Step 3:** `uv run python scripts/import_research.py "docs/research/reports/Elise jungle matchup tips.md" data`. If it exits 1 for unknown tags: add each to `data/tags.yaml` with label + gloss (from the report's tag-tips section), re-run. Save its printed borderline-tag list to `docs/research/borderline-tags.md` for the user.
- [ ] **Step 4:** `uv run pytest -q && uv run ruff check .` → all pass. If a coverage floor fails, report the actual count in the ledger as a ruling rather than inventing tips.
- [ ] **Step 5: Manual check:** `uv run elise`; enter enemies Top Garen, Jungle Lee Sin, Mid Syndra, Bot Kai'Sa, Support Morgana and allies Top Renekton, Mid Ahri, Bot Jinx, Support Leona → every section shows tips; Lee Sin shows his jungle tips; Morgana shows the Black Shield tip; at least one "via …" label visible. Then Graves at enemy top → no jungle tips for Graves.
- [ ] **Step 6: Commit** — `content: draft tags for all champions and researched tips (unverified)`
