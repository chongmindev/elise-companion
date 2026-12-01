# Elise Jungle Companion

A personal, local game-prep tool for **Elise jungle** in League of Legends. Enter the
other 9 champions from champion select (Elise is always your jungler) and get a game plan
for that matchup. Runs only on your own PC at http://127.0.0.1:8000.

The full spec is in [`CLAUDE.md`](CLAUDE.md). Colors and other design notes are in
[`DESIGN.md`](DESIGN.md).

## Running it

```sh
uv run elise          # start the app at http://127.0.0.1:8000
uv run pytest         # run the tests
uv run ruff check .   # lint
```

Champion names and icons come from Riot's Data Dragon and are cached in `.cache/`, so the
app still works offline after the first run.

The app opens in **Korean**; the button at the top right switches to English (remembered in
a cookie). Champion, item, rune and spell names and descriptions come from Riot's official
Korean data. Tips have a hand-written Korean version (`text_ko`, `note_ko`, `why_ko`) that
keeps Elise's ability names in English so they still show as ability icons.

## Progress (2026-11-26)

| # | Feature | Status |
|---|---|---|
| 1 | Ally synergy tips | ✅ Draft: tag-based tips for all 172 champions |
| 2 | Enemy tips (watch out / go for) | ✅ Draft, position-aware, plus 1v1 ratings vs the enemy jungler at levels 1, 2, 3 and 6 (47 junglers) |
| 3 | Build (items, runes) | ❌ Not started |
| 4 | Playstyle | ❌ Not started |
| 5 | High-elo stats from the Riot API | ✅ 11,784 games (Master+, Diamond I and Diamond II); build summary on the **Stats** page (`/stats`), filterable by any mix of tiers and by Elise mastery (100k+ to 1M+); win rates by enemy jungler and by ally (each linking to a page of tips), and by who took each objective first |
| 6 | 잡기술 (tricks) page | 🟡 One trick written; no page yet |

**All tips and ratings are drafts, marked unverified** until tested in game. They come
from guides, the official wiki and general LoL knowledge (see
[`docs/research/`](docs/research/)).

### What the app does today

- Scoreboard-style lineup input (Top / Jungle / Mid / Bot / Support for both teams).
- Custom champion dropdown with icons. Search by English name, Korean name (마스터 이),
  or Korean initials (ㅁㅅ). Champions already picked are hidden.
- Game plan per champion: specific tips first, then up to 3 tag-based tips
  ("via 확정 CC"), with caveat notes.
- Elise's ability names in tips are shown as icons with the key letter, ringed purple
  for human form and red for spider form.
- 1v1 row for the enemy jungler: you win / even / they win at levels 1, 2, 3 and 6, plus
  high-elo Elise's record against that jungler.
- **Stats** page (http://127.0.0.1:8000/stats): items, runes, spells, skill order,
  and results against each enemy jungler, with game counts and win rates.
- **How top Elise players build** (on the stats page): the 10 highest-mastery players with
  20+ games, each with their usual keystone and first 3 items. Shown by mastery rank only,
  never by name.

### High-elo data (feature 5)

`scripts/pull_elise_games.py` downloads Korean solo-queue games where Elise was played in
the jungle, with their timelines, from the Riot API.

- **Who:** KR players with 20,000+ Elise mastery points who played her in the last 90
  days. Master+ (Challenger, Grandmaster, Master): 1,304 of 11,000 players qualify.
  Diamond I: 1,774 of 21,938. Diamond II: 2,466 of 48,892. Diamond III
  and IV are on hold.
- **Downloaded:** 11,784 Elise jungle games from the last 90 days (6,478 wins, 55%),
  patches 16.17 to 16.23: 3,514 Master+ (finished 2026-11-25), 4,675 Diamond I
  (finished 2026-11-26, re-checked 2026-11-28) and 3,595 Diamond II (finished
  2026-11-29). Each game is labelled with its player's latest tier, so players who
  dropped from Diamond I to II count under Diamond II, and older games age out of the 90
  days. The stats page splits them **by tier** and can be filtered to any mix of tiers and
  by the player's Elise mastery.
- **Disk:** downloads are stored gzipped (about 10x smaller).
- **Limits:** a development key allows 100 requests every 2 minutes and expires every
  24 hours. The downloader waits for a new key in `.env` when one expires, and every
  response is cached, so it can be stopped and restarted without losing work.
- **Raw data stays local.** Downloaded games are in `.cache/riot/` (git-ignored): they
  are large and contain other players' account details. Only a summary with no player
  details will be committed, to `data/stats/`.

Most common picks in those games (`scripts/build_stats.py` writes the full summary to
`data/stats/elise.json`, with game and win counts for every row):

| | Most common | Games | Win rate |
|---|---|---|---|
| Keystone | Dark Harvest (then Electrocute, 2,395) | 8,149 | 55% |
| Spells | Flash + Smite | 11,854 | 55% |
| Start | Health Potion + Scorchclaw Pup | 6,458 | 55% |
| First item | Lich Bane (then Stormsurge, 3,657) | 7,295 | 55% |
| First 3 items | Lich Bane → Shadowflame → Zhonya's Hourglass | 1,730 | 59% |
| Boots | Sorcerer's Shoes | 10,825 | 56% |
| Skill max | Q → W → E | 11,525 | 55% |
| First 3 levels | W → Q → E | 9,667 | 55% |

```sh
# Put your key in .env first: RIOT_API_KEY=RGAPI-...
uv run python scripts/pull_elise_games.py                          # Challenger + Grandmaster
uv run python scripts/pull_elise_games.py --tiers master           # one tier (Master is slow)
uv run python scripts/pull_elise_games.py --tiers diamond --min-points 20000 --days 90
uv run python scripts/build_stats.py                 # rebuild data/stats/elise.json
uv run python scripts/build_stats.py --pending "diamond I"   # include a division mid-pull
```

## Next up

1. Add first clears and early fights against each
   jungler (to check the 1v1 ratings).
2. Tricks page (feature 6).
3. Build and playstyle (features 3 and 4).

## Rules this project follows

- No scraping of OP.GG, U.GG, LoLalytics or similar sites; data comes from the Riot API.
- The API key lives in `.env`, which is git-ignored and never committed.
- Only the user marks a tip `verified: true`, after testing it in game.
