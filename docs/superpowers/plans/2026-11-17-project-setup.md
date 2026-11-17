# Project Setup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A thin working slice through every layer of the chosen stack: YAML content is validated on load, Data Dragon is fetched and cached, the engine turns 9 champion names into a (minimal) game plan, and a localhost page shows it.

**Architecture:** One Python package `elise` under `src/` with four subpackages: `content` (pydantic models + YAML loader), `ingest` (Data Dragon client with on-disk cache), `engine` (name resolution + plan building, no web code), `ui` (FastAPI + Jinja2 + vendored htmx). The engine returns plain pydantic objects; the UI only renders them. Tag matching, builds, playstyles, stats and the tricks page are **out of scope** — later plans.

**Tech Stack:** Python 3.12, uv, FastAPI, uvicorn, Jinja2, htmx 2.0.4 (vendored), PyYAML, pydantic v2, httpx, pytest, ruff. (pandas is deferred until the stats plan — YAGNI.)

**Spec:** `docs/superpowers/specs/2026-11-17-tech-stack-design.md` (and `CLAUDE.md` for content schemas and rules)

## Global Constraints

- Python `>=3.12`; deps managed with `uv` only (`uv add`, `uv run`). No npm, no JS build step.
- `src/elise/engine` must not import FastAPI, Jinja2, or anything under `elise.ui`.
- Champion keys are Data Dragon IDs (`MasterYi`, `MonkeyKing`); display names only in the UI.
- Never hardcode Riot-published numbers. Content never has `verified: true` unless the user set it.
- Every network response is cached on disk under the cache dir; a cached per-version file is never re-fetched.
- Server binds `127.0.0.1:8000` only.
- Data dir defaults to `<repo>/data`, overridable by env `ELISE_DATA_DIR`; cache dir defaults to `<repo>/.cache`, overridable by `ELISE_CACHE_DIR`.

## Review Focus

1. **User types display names, not IDs** ("Master Yi", "wukong", "kai'sa") → resolves to `MasterYi`, `MonkeyKing`, `Kaisa`. Test in Task 4.
2. **Champion with no data file yet** (almost all of them at first) → plan still renders, that champion shows "No tips yet", no crash. Tests in Task 4 and Task 5.
3. **Broken content file** (bad YAML, unknown tag, missing `verified:`) → app refuses to start with an error naming the file and the problem, not a bare traceback. Tests in Task 2.
4. **Offline with an empty cache** → app still starts using champion IDs from content files; ingest raises `IngestError`, not an httpx exception. Tests in Task 3 and Task 5.
5. **Bad lineup** (Elise entered as an enemy, a duplicate, a typo, an empty box) → the page shows a message naming the bad input; HTTP 422, not 500. Tests in Task 4 and Task 5.

---

### Task 1: Project scaffold

**Files:**
- Create: `pyproject.toml` (via `uv init --package`, then edited), `src/elise/__init__.py`, `src/elise/{content,ingest,engine,ui}/__init__.py`, `src/elise/paths.py`, `tests/test_smoke.py`
- Modify: `.gitignore`, `CLAUDE.md` (Repository layout block)

**Interfaces:**
- Produces: `elise.paths.data_dir() -> Path`, `elise.paths.cache_dir() -> Path` (read env vars per Global Constraints, defaults relative to repo root = `Path(__file__).resolve().parents[2]`).

- [ ] **Step 1:** In the repo root run `uv init --package --name elise --python 3.12 .`, then `uv add fastapi "uvicorn[standard]" jinja2 python-multipart pyyaml pydantic httpx` and `uv add --dev pytest ruff`. Expected: `uv.lock` created, `uv run python -c "import fastapi"` exits 0.
- [ ] **Step 2:** In `pyproject.toml` set `[tool.pytest.ini_options] testpaths = ["tests"]`, `[tool.ruff] line-length = 100`, and `[project.scripts] elise = "elise.ui.server:main"` (module created in Task 5).
- [ ] **Step 3: Write the failing test** `tests/test_smoke.py`:

```python
def test_paths_respect_env(monkeypatch, tmp_path):
    from elise import paths
    monkeypatch.setenv("ELISE_DATA_DIR", str(tmp_path / "d"))
    monkeypatch.setenv("ELISE_CACHE_DIR", str(tmp_path / "c"))
    assert paths.data_dir() == tmp_path / "d"
    assert paths.cache_dir() == tmp_path / "c"

def test_paths_default_to_repo(monkeypatch):
    from elise import paths
    monkeypatch.delenv("ELISE_DATA_DIR", raising=False)
    assert paths.data_dir().name == "data"
    assert (paths.data_dir().parent / "pyproject.toml").exists()
```

- [ ] **Step 4:** `uv run pytest tests/test_smoke.py -v` → FAIL (module missing). Implement `src/elise/paths.py` and the empty subpackage `__init__.py` files. Re-run → PASS.
- [ ] **Step 5:** Append `.venv/`, `__pycache__/`, `.cache/`, `.pytest_cache/`, `.ruff_cache/` to `.gitignore` (keep the existing `.env` lines). In `CLAUDE.md`'s layout block replace the `src/` lines with `src/elise/{content,ingest,engine,ui}/`. Run `uv run ruff check .` → no errors.
- [ ] **Step 6: Commit** — `git add -A && git commit -m "chore: scaffold elise package with uv"`

### Task 2: Content models and loader

**Files:**
- Create: `src/elise/content/models.py`, `src/elise/content/loader.py`, `data/tags.yaml`, `data/champions/MasterYi.yaml`, `data/tricks/plant-rappel.yaml`, `tests/content/test_loader.py`

**Interfaces:**
- Produces (all pydantic v2, `model_config = ConfigDict(extra="forbid")`):
  - `Tip(text: str, patch: str, verified: bool, priority: Literal["high","normal","low"] = "normal")` — `patch` must match `^\d+\.\d+$`; `verified` required (no default).
  - `EnemyTips(watch_out: list[Tip] = [], go_for: list[Tip] = [])`
  - `ChampionFile(champion: str, tags: list[str], as_enemy: EnemyTips = EnemyTips(), as_ally: list[Tip] = [])`
  - `Trick(id: str, title: str, category: Literal["mobility","tower","combo","jungle_clear","vision","misc"], description: str, how_to: list[str], patch: str, verified: bool, source: str)`
  - `Content(tags: dict[str, str], champions: dict[str, ChampionFile], tricks: list[Trick])` — `champions` keyed by Data Dragon ID.
  - `class ContentError(Exception)` with attributes `path: Path`, `problem: str`; `str()` is `f"{path}: {problem}"`.
  - `load_content(data_dir: Path) -> Content` in `loader.py`.
- `data/tags.yaml` format: mapping `tag: "English gloss"`.

- [ ] **Step 1: Seed data.** `data/tags.yaml` with the tags listed in CLAUDE.md's Tag system section plus `role.healing`, each with a one-line English gloss (`cc.guaranteed: "확정 CC — point-and-click or near-certain hard CC"`). `data/champions/MasterYi.yaml` = the CLAUDE.md schema example verbatim (`verified: false`). `data/tricks/plant-rappel.yaml` from the CLAUDE.md trick template, `verified: false`, `source: "user"`, real one-sentence description and 2 `how_to` steps.
- [ ] **Step 2: Write the failing tests** in `tests/content/test_loader.py`. Each error test writes a temp data dir (helper `make_data(tmp_path, champions={...}, tags={...})`) and asserts `ContentError` with the file name in `str(e)`:

```python
def test_loads_repo_seed_data():
    c = load_content(paths.data_dir())
    assert "MasterYi" in c.champions
    assert c.champions["MasterYi"].as_enemy.go_for[0].priority == "high"
    assert c.tricks[0].id == "plant-rappel"

def test_unknown_tag_names_file_and_tag(tmp_path): ...      # tags: [cc.nope] -> "cc.nope" in message
def test_missing_verified_is_error(tmp_path): ...            # tip without verified -> "verified" in message
def test_invalid_yaml_names_file(tmp_path): ...              # "tags: [" -> file name in message
def test_filename_must_match_champion(tmp_path): ...         # Yi.yaml containing champion: MasterYi
def test_bad_patch_format(tmp_path): ...                     # patch: "latest"
```

- [ ] **Step 3:** `uv run pytest tests/content -v` → all FAIL (import error).
- [ ] **Step 4:** Implement models and `load_content`. Loader reads `tags.yaml`, every `champions/*.yaml` and `tricks/*.yaml` with `yaml.safe_load`; wraps `yaml.YAMLError` and `pydantic.ValidationError` in `ContentError(path, ...)`; checks file stem == `champion` and every tag ∈ `tags`. Missing `champions/` or `tricks/` dir → empty, not an error.
- [ ] **Step 5:** `uv run pytest tests/content -v` → PASS. `uv run ruff check .` → clean.
- [ ] **Step 6: Commit** — `git add -A && git commit -m "feat: validated YAML content loader with seed data"`

### Task 3: Data Dragon client with disk cache

**Files:**
- Create: `src/elise/ingest/ddragon.py`, `tests/ingest/test_ddragon.py`

**Interfaces:**
- Produces:
  - `class IngestError(Exception)`
  - `class DataDragon: __init__(self, client: httpx.Client, cache_dir: Path)`
  - `DataDragon.latest_version(self) -> str` — GET `https://ddragon.leagueoflegends.com/api/versions.json`, take `[0]`, write to `cache_dir/ddragon/versions.json`; on network error fall back to the cached file; neither available → `IngestError`.
  - `DataDragon.champion_names(self, version: str) -> dict[str, str]` — `{id: display name}` from `https://ddragon.leagueoflegends.com/cdn/{version}/data/en_US/champion.json` (`data[*].id`, `data[*].name`), cached at `cache_dir/ddragon/{version}/champion.json`; if that file exists, no request is made. Network failure with no cache → `IngestError`.

- [ ] **Step 1: Write the failing tests** using `httpx.MockTransport` (handler records request URLs; no real network in tests):

```python
def test_champion_names_parses_and_caches(tmp_path): ...
    # payload {"data": {"MonkeyKing": {"id": "MonkeyKing", "name": "Wukong"}}}
    # assert names == {"MonkeyKing": "Wukong"}; second call -> still exactly 1 request recorded
def test_cached_version_never_refetched(tmp_path): ...       # new DataDragon on same cache_dir -> 0 requests
def test_latest_version_falls_back_to_cache(tmp_path): ...   # 1st ok ["26.22.1", ...], 2nd transport raises httpx.ConnectError -> "26.22.1"
def test_offline_empty_cache_raises_ingest_error(tmp_path): ...  # pytest.raises(IngestError) for both methods
```

- [ ] **Step 2:** `uv run pytest tests/ingest -v` → FAIL. Implement. Re-run → PASS.
- [ ] **Step 3:** Manual check with real network: `uv run python -c "import httpx; from elise.ingest.ddragon import DataDragon; from elise import paths; d=DataDragon(httpx.Client(timeout=10), paths.cache_dir()); v=d.latest_version(); print(v, d.champion_names(v)['MonkeyKing'])"` → prints a version and `Wukong`; `.cache/ddragon/<v>/champion.json` exists.
- [ ] **Step 4: Commit** — `git add -A && git commit -m "feat: Data Dragon client with on-disk cache"`

### Task 4: Engine — name resolution and minimal game plan

**Files:**
- Create: `src/elise/engine/resolve.py`, `src/elise/engine/plan.py`, `tests/engine/test_resolve.py`, `tests/engine/test_plan.py`

**Interfaces:**
- Consumes: `Content`, `Tip` (Task 2).
- Produces:
  - `class UnknownChampion(ValueError)` with attribute `raw: str`
  - `resolve_champion(raw: str, names: dict[str, str]) -> str` — normalize = casefold and drop every non-alphanumeric char; match against both IDs and display names in `names`. Empty/whitespace or no match → `UnknownChampion(raw)`.
  - `class InvalidLineup(ValueError)` (message is user-facing English)
  - `AllySection(champion: str, tips: list[Tip], has_data: bool)`, `EnemySection(champion: str, watch_out: list[Tip], go_for: list[Tip], has_data: bool)`, `GamePlan(allies: list[AllySection], enemies: list[EnemySection])` — pydantic models in `plan.py`.
  - `build_plan(allies: list[str], enemies: list[str], content: Content) -> GamePlan` — inputs are already-resolved IDs. Requires exactly 4 allies and 5 enemies, no duplicate across all 9, and `"Elise"` in none of them (she's implicit). Output keeps input order; `go_for` sorted high → normal → low (stable).

- [ ] **Step 1: Write the failing tests:**

```python
NAMES = {"MasterYi": "Master Yi", "MonkeyKing": "Wukong", "Kaisa": "Kai'Sa", "Elise": "Elise"}

@pytest.mark.parametrize("raw,expected", [
    ("Master Yi", "MasterYi"), ("masteryi", "MasterYi"), ("wukong", "MonkeyKing"),
    ("MonkeyKing", "MonkeyKing"), ("kai'sa", "Kaisa"), ("  KAISA ", "Kaisa")])
def test_resolve(raw, expected): assert resolve_champion(raw, NAMES) == expected

def test_resolve_unknown_and_empty(): ...   # "Yii" and "" -> UnknownChampion, .raw preserved

def test_plan_uses_champion_tips(): ...      # enemy MasterYi -> has_data True, watch_out non-empty, go_for[0].priority == "high"
def test_plan_champion_without_file(): ...   # enemy with no file -> has_data False, empty lists
def test_go_for_sorted_by_priority(): ...
def test_elise_as_enemy_rejected(): ...      # InvalidLineup, "Elise" in str
def test_duplicate_rejected(): ...           # InvalidLineup naming the duplicate
def test_wrong_counts_rejected(): ...        # 3 allies -> InvalidLineup
def test_engine_has_no_web_imports():
    import ast, pathlib, elise.engine as e
    for f in pathlib.Path(e.__file__).parent.glob("*.py"):
        mods = {n.module or "" for n in ast.walk(ast.parse(f.read_text())) if isinstance(n, ast.ImportFrom)}
        mods |= {a.name for n in ast.walk(ast.parse(f.read_text())) if isinstance(n, ast.Import) for a in n.names}
        assert not any(m.split(".")[0] in {"fastapi", "jinja2", "starlette"} or m.startswith("elise.ui") for m in mods), f
```

- [ ] **Step 2:** `uv run pytest tests/engine -v` → FAIL. Implement. Re-run → PASS.
- [ ] **Step 3: Commit** — `git add -A && git commit -m "feat: champion name resolution and minimal game plan"`

### Task 5: Web UI and `elise` command

**Files:**
- Create: `src/elise/ui/app.py`, `src/elise/ui/server.py`, `src/elise/ui/templates/{base.html,index.html,plan.html,error.html}`, `src/elise/ui/static/htmx.min.js`, `src/elise/ui/static/style.css`, `tests/ui/test_app.py`

**Interfaces:**
- Consumes: `load_content`, `ContentError` (Task 2); `DataDragon`, `IngestError` (Task 3); `resolve_champion`, `UnknownChampion`, `build_plan`, `InvalidLineup` (Task 4); `paths` (Task 1).
- Produces:
  - `create_app(content: Content, names: dict[str, str]) -> FastAPI` in `app.py`. Routes: `GET /` → `index.html` (form with inputs `ally1..ally4`, `enemy1..enemy5`, `hx-post="/plan"`, `hx-target="#plan"`); `POST /plan` (form fields) → resolve each field, `build_plan`, render `plan.html` partial (200). `UnknownChampion` / `InvalidLineup` → `error.html` partial, status 422, message names the offending input (e.g. `Unknown champion: "Yii" (enemy 3)`). Static files mounted at `/static`.
  - `main() -> None` in `server.py`: `load_content(paths.data_dir())` — on `ContentError` print `str(e)` to stderr and `sys.exit(1)`; get names via `DataDragon(httpx.Client(timeout=10), paths.cache_dir())`, on `IngestError` print a one-line warning and fall back to `{cid: cid for cid in content.champions} | {"Elise": "Elise"}`; `uvicorn.run(create_app(...), host="127.0.0.1", port=8000)`.
- `plan.html` shows display names (`names[id]`), each tip's text, and for `verified: false` a `<span class="badge-unverified">unverified · patch {{ tip.patch }}</span>`; champions with `has_data` false show "No tips yet".

- [ ] **Step 1:** Vendor htmx: `curl -fsSL https://unpkg.com/htmx.org@2.0.4/dist/htmx.min.js -o src/elise/ui/static/htmx.min.js`; check file starts with `var htmx` or `(function` and is > 40 KB. `base.html` loads it from `/static/htmx.min.js` (no CDN at runtime).
- [ ] **Step 2: Write the failing tests** with `fastapi.testclient.TestClient` and a fixture `content = load_content(paths.data_dir())`, `names = NAMES` from Task 4 plus 7 more fake IDs so a full lineup exists:

```python
def test_index_has_nine_inputs_and_local_htmx(client): ...   # 4 ally*, 5 enemy* inputs; "/static/htmx.min.js" in html; no "unpkg" in html
def test_plan_renders_tips_and_badge(client): ...            # enemy "master yi" -> "Master Yi" and Alpha Strike text and "badge-unverified" in body
def test_plan_no_data_champion(client): ...                  # "No tips yet" in body
def test_unknown_champion_is_422_naming_input(client): ...   # enemy3="Yii" -> 422, "Yii" and "enemy 3" in body
def test_elise_enemy_is_422(client): ...
def test_static_htmx_served(client): ...                     # GET /static/htmx.min.js -> 200
def test_main_exits_on_bad_content(tmp_path, monkeypatch, capsys): ...  # ELISE_DATA_DIR -> broken file; SystemExit code 1; file name in stderr
def test_main_offline_falls_back(tmp_path, monkeypatch): ...  # patch DataDragon.latest_version to raise IngestError, patch uvicorn.run to capture app; app built, names include "MasterYi"
```

- [ ] **Step 3:** `uv run pytest tests/ui -v` → FAIL. Implement app, server, templates; `style.css` minimal and readable in light and dark (`prefers-color-scheme`). Re-run → PASS.
- [ ] **Step 4:** Full suite + lint: `uv run pytest -q && uv run ruff check .` → all pass, no lint errors.
- [ ] **Step 5: Manual run:** `uv run elise`, open `http://127.0.0.1:8000`, enter allies `Leona, Ahri, Jinx, Darius` and enemies `Master Yi, Thresh, Kai'Sa, Syndra, Garen` → Master Yi section shows both tips with unverified badges; others say "No tips yet". Enter `Elise` as an enemy → inline error, page not reloaded. Stop with Ctrl-C.
- [ ] **Step 6:** Add a "Running" section to `CLAUDE.md` with `uv run elise`, `uv run pytest`, `uv run ruff check .`.
- [ ] **Step 7: Commit** — `git add -A && git commit -m "feat: localhost UI for minimal game plan"`
