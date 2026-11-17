# Tech stack — design (short)

## Intent
Pick the stack for the Elise jungle companion described in `CLAUDE.md`. It is a personal tool: one user, on their own PC, alt-tabbed from League. No hosting, no other users, no production Riot key.

## Goals / non-goals
- **Goals:** run locally with one command; features 1, 2, 6 work offline from `data/`; stats pipeline (feature 5) is a batch job using the user's dev key; leave room to read the League client (LCU) later.
- **Non-goals:** hosting, accounts, multi-user, an installer, a desktop window.
- **Anti-goals:** a second language/toolchain for the UI; content baked into code.

## Approaches considered
| | Approach | Trade-off |
|---|---|---|
| A | Local web app, all TypeScript (Node + React) | One language, easy LCU later; needs Node/npm + frontend build |
| **B (picked)** | **Python backend, light frontend** | Best for crunching match data; risk of a second language for UI — avoided below |
| C | Desktop app now (Tauri/Electron) | Packaging work before features; heavy or adds Rust |

Picked **B** "for now". Dropped: pure static site (can never reach the LCU).

## The stack
- **Python 3.12** (installed), project and deps managed with **uv** (installed).
- **FastAPI** serves the app on `localhost`; `uv run` starts it.
- **UI: server-rendered Jinja2 templates + htmx** (htmx loaded as one script file, vendored locally so it works offline). No JS build step, no npm — keeps the project essentially single-language. *My call; the reason is to keep B one language.*
- **Content:** YAML in `data/`, loaded with **PyYAML** and validated with **pydantic** models (catches typos in tags, missing `patch:`/`verified:`).
- **Ingest:** **httpx** for Data Dragon / CommunityDragon / Riot API, every response cached on disk; Riot key read from `.env`.
- **Stats:** **pandas** for aggregation in feature 5; output written to `data/stats/`.
- **Tests:** **pytest**. **Lint/format:** **ruff**.
- Layout follows `CLAUDE.md` (`src/ingest`, `src/engine`, `src/ui`, `scripts/`, `tests/`).

## Keeping "for now" cheap
The engine is plain Python (10 champion IDs in → game plan object out) with no web code in it, and content stays in YAML. Swapping the UI or wrapping it in a desktop shell later means replacing `src/ui` only.

## Left to the builder
Exact module names, pydantic model shapes beyond the schemas in `CLAUDE.md`, page styling.
