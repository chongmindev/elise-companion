# CLAUDE.md — Elise Jungle Companion

## What this project is
A game-prep companion for **Elise jungle** in League of Legends (LoL). The user enters the 10 champions in the game they just loaded into (4 allies + 5 enemies, with Elise always on the user's team), and the tool returns a game plan built for that matchup:

1. **Ally synergy tips**: how to combo Elise with each ally
2. **Enemy tips**: what to watch out for and what to go for against each enemy
3. **Build**: items and runes for this game
4. **Playstyle**: what role Elise should play this game (frontline dive, flank pick, early snowball, and so on)
5. **Pro/high-elo data**: patterns from top Elise jungle players to back up 1–4
6. **잡기술 (tricks) page**: a separate reference of mechanics and tech (for example, leaving plants unpopped so you can rappel onto them)

Features 1, 2 and 6 are **encyclopedia content**. They don't depend on live data and should work fully offline. Features 3–5 can draw on data that changes from patch to patch.

---

## Core principles
- **Content is data, not code.** Tips, matchups, synergies and tricks live in structured files under `data/` (YAML or Markdown with front matter). The engine only selects and ranks them. Adding a champion should never require a code change.
- **Every mechanical claim carries a patch and a verification flag.** League changes every two weeks. Anything that could be wrong (a cooldown, an interaction, "Rappel dodges X") needs `patch:` and `verified: true|false`. Unverified tricks are shown with a warning badge.
- **Never hardcode numbers that Riot publishes.** Base stats, cooldowns, ratios and item stats come from Data Dragon or CommunityDragon (see Data sources). Hand-written content refers to abilities by key (`E_human`), not by numbers.
- **Specific beats generic.** "Cocoon after Master Yi's Alpha Strike ends, not during" is a good tip. "Be careful of Master Yi" is not; reject it.
- **Stay inside Riot's developer policies** (see Compliance).

---

## Elise basics (reference; check the current kit against Data Dragon)
Elise has two forms and swaps between them with R. Each form has its own Q, W and E with separate cooldowns, so the core loop is to use one form's spells, swap, and use the other form's spells while the first set is on cooldown.

| Key | Human form | Spider form |
|---|---|---|
| Passive | **Spider Queen**: human-form abilities that hit enemies build up Spiderlings | Spider-form attacks deal bonus magic damage and heal Elise |
| Q | **Neurotoxin**: targeted, damage scales with the target's current health | **Venomous Bite**: dash to the target, damage scales with the target's missing health |
| W | **Volatile Spiderling**: spiderling travels and explodes | **Skittering Frenzy**: attack speed buff for Elise and her spiderlings |
| E | **Cocoon**: skillshot stun, **blocked by minions and monsters** | **Rappel**: Elise becomes untargetable in the air, then can drop onto a nearby enemy |
| R | **Spider Form**: switch to spider form and summon spiderlings | **Human Form**: switch back |

**Identity:** early-game, burst-heavy, dive-capable jungler. She falls off if the game goes late without a lead, so tempo and early pressure matter. Cocoon is her main way to set up kills, and Rappel is her main way to escape, dodge abilities and drop tower aggro.

**Standard combo:** human E (Cocoon) → Q → W → R → spider Q → W → auto attacks → E (Rappel) to chase or escape.

---

## Repository layout (proposed)
```
data/
  elise/            # kit notes, combos, clear paths (the content, not numbers)
  champions/        # one file per champion: tags + ally tips + enemy tips
  tags.yaml         # shared tag vocabulary (see below)
  builds/           # item/rune templates + rules for picking between them
  playstyles.yaml   # playstyle archetypes + rules for when they apply
  tricks/           # 잡기술 entries, one file per trick
  stats/            # generated: aggregated high-elo Elise data (never hand-edited)
src/elise/
  content/          # pydantic models + YAML loader for data/
  ingest/           # Data Dragon / CommunityDragon / Riot API fetchers
  engine/           # takes 10 champs → selects tips, build, playstyle
  ui/               # input screen + game plan screen + tricks page
scripts/            # one-off jobs (refresh patch data, rebuild stats)
tests/
```
**Tech stack** (decided 2026-11-17, see `docs/superpowers/specs/2026-11-17-tech-stack-design.md`): Python 3.12 + uv, FastAPI on localhost, Jinja2 templates + htmx (vendored, no npm/JS build), PyYAML + pydantic for content, httpx for ingest with on-disk cache, pandas for stats, pytest, ruff. Keep `src/elise/engine` free of web code. Ask the user before adding a new framework or language.

### Running
- `uv run elise`: start the app at http://127.0.0.1:8000
- `uv run pytest`: run the tests
- `uv run ruff check .`: lint
- Env overrides: `ELISE_DATA_DIR` (default `data/`), `ELISE_CACHE_DIR` (default `.cache/`)

---

## Tag system (how synergy and matchup logic works)
Every champion file declares **tags**, and the engine matches tips through them. That way a tip like "wait for 확정 CC, then Cocoon" applies to every champion that has the right tag, and nobody has to write it 160 times.

Each tag in `data/tags.yaml` has a short `label` (shown on the page as "via <label>") and an English `gloss`:
```yaml
cc.guaranteed:
  label: "확정 CC"
  gloss: "Point-and-click or near-certain hard CC (e.g. Annie's stun, Lulu's polymorph)"
```
Tags include `cc.guaranteed`, `cc.knockup`, `cc.hook`, `cc.aoe_engage`, `mobility.untargetable`, `mobility.dash`, `projectile_block`, `spellshield`, `stasis`, `threat.cheat_death`, `stealth`, `cleanse`, `tenacity_high`, `role.*`, `threat.*`. The file is the source of truth.

**Ally tips** (feature 1) match on ally tags. Example: an ally with `cc.guaranteed` → "Hold Cocoon until their CC lands, then Cocoon to chain the stuns instead of overlapping them."

**Enemy tips** (feature 2) match on enemy tags **plus** per-champion overrides for specifics. Example: Master Yi → "Don't throw Cocoon while he's in Alpha Strike. Wait until he comes out, then Cocoon." Lee Sin → "He can ward-hop over your Cocoon angle, so track his ward usage."

Champion-specific tips always outrank tag-generated tips. At most 3 tag tips show per list.

**Tag tips** live in `data/tag_tips.yaml`, written once per tag:
```yaml
- tags: [spellshield]          # matches a champion with any of these tags; shown once
  side: enemy                  # ally (kind: tip) | enemy (kind: watch_out | go_for)
  kind: watch_out
  text: "When their spell shield is up, bait it with human Q before throwing Cocoon."
  patch: "26.23"
  verified: false
  source: "https://wiki.leagueoflegends.com/en-us/Spell_shield"   # required
  note: "disputed: ..."        # optional caveat shown under the tip
  roles: [jungle]              # optional: only when the champion plays these positions
```

### Champion file schema
```yaml
champion: MasterYi
tags: [mobility.untargetable, threat.out_scales, role.burst]
as_enemy:
  watch_out:
    - text: "Alpha Strike makes him untargetable. Cocoon cast into it is wasted."
      patch: "26.22"
      verified: false
      source: "general knowledge"     # URL(s) separated by "; ", "general knowledge", or "user"
  go_for:
    - text: "Cocoon right after Alpha Strike ends. His escape is on cooldown."
      priority: high
      patch: "26.22"
      verified: false
      source: "general knowledge"
      roles: [jungle]                 # optional: only shown when he's played in these positions
      note: "..."                     # optional caveat (e.g. disputed, search-snippet only)
as_ally: []
duel:                                 # optional; shown only when they're the enemy jungler
  levels:                             # exactly levels 1, 2, 3 and 6
    1: {rating: favored, why: "Fight him early, before his double-strike stacks."}
    2: {rating: favored}
    3: {rating: even}
    6: {rating: unfavored, why: "Alpha Strike dodges Cocoon; fight only with a teammate's CC."}
  patch: "26.23"                      # rating is from Elise's side: favored | even | unfavored
  verified: false
  source: "general knowledge"
```

---

## Build and playstyle logic
- **Builds** (feature 3): keep a small set of templates (for example, standard burst build, Tank-heavy enemy adjustment, Anti-heal adjustment) plus rules triggered by the enemy comp, such as "≥2 enemies tagged `role.healing` → add Grievous Wounds item". Defaults should follow `data/stats/` once that data exists.
- **Playstyle** (feature 4): archetypes in `playstyles.yaml`, each with conditions and a short description. Examples:
  - `frontline_dive`: the team has engage and the enemy backline lacks peel
  - `flank_pick`: the enemy has strong frontline or anti-dive. Hold a side flank and only go for the attack-damage carry (ADC) or mage
  - `early_snowball`: the enemy jungler out-scales Elise. Invade and gank early
  - `peel_support`: rare. Elise protects a hyper-carry ally
- The engine scores each archetype against the 10 champions and shows the top pick with **why** (which tags triggered it).

---

## Data sources
| Source | Used for | Notes |
|---|---|---|
| **Data Dragon** (Riot's official static data CDN) | champion list, abilities, items, runes, icons | versioned by patch; pull `versions.json` first |
| **CommunityDragon** | more detailed ability data than Data Dragon | community-run; cache locally |
| **Riot API: League-V4** | find top-ranked players (Challenger, Grandmaster, Master) | needs an API key |
| **Riot API: Match-V5** | matches + timelines for Elise games | filter `championName == "Elise"` and `teamPosition == "JUNGLE"` |

- Feature 5 pipeline: ladder → players → match IDs → keep Elise jungle games → aggregate item order, rune pages, win rate by enemy comp, and first-clear paths from the timeline → write to `data/stats/`.
- Start with the top Elise players filtered to jungle. If the sample is too small, widen to all high-elo Elise jungle games.
- **Respect rate limits.** Development keys expire every 24 hours and have strict limits. Cache every response on disk and never re-fetch a match ID you already have.
- **Do not scrape** OP.GG, U.GG, LoLalytics or similar sites. Their terms forbid it. Use the Riot API.
- API keys go in `.env` (git-ignored) and are never committed.

## Compliance
- Champ-select input is fine: manual entry, or later the local League Client API (LCU), which is unofficial but widely used.
- If an in-game mode is ever added, use only the official **Live Client Data API** (localhost:2999). Never read game memory, never automate inputs, and never show information the player couldn't otherwise know (such as enemy cooldowns not visible on screen).

---

## 잡기술 (tricks) page
One file per trick in `data/tricks/`:
```yaml
id: plant-rappel
title: "Leave plants unpopped so you can Rappel onto them"
category: mobility        # mobility | tower | combo | jungle_clear | vision | misc
description: "..."
how_to: ["...", "..."]
patch: "26.22"
verified: false           # test in Practice Tool before flipping to true
source: "user / video link / pro VOD"
```
Seed list (**all unverified until tested in Practice Tool**):
- Rappel onto plants you didn't pop (user-reported)
- Rappel to drop tower aggro during a dive
- Spiderlings soak tower shots during a dive
- Rappel to dodge skillshots and some targeted abilities (check each ability)
- Cocoon → Flash, and Flash → Cocoon angles
- Spider Q (Venomous Bite) as a gap-closer during a chase
- Pre-placing human W in brush to scout or as a zoning tool

---

## Working conventions for Claude
- Before writing champion content, check `data/tags.yaml` and reuse existing tags. Add a new tag only if none fits, and add it to `tags.yaml` in the same change.
- Never set `verified: true` on your own. Only the user does, after testing in game.
- Tips are short and actionable: one sentence, imperative, with a clear trigger ("when X, do Y").
- Use Data Dragon champion IDs (`MasterYi`, `MonkeyKing` for Wukong) as keys. Display names go only in the UI.
- When the patch changes, run the refresh script and flag content whose `patch:` is more than 2 patches old for review. Don't silently update or delete it.
- The user writes in a mix of English and Korean. Korean gaming terms (확정 CC, 잡기술, 갱, 카정) are fine in content but get an English gloss in `tags.yaml`.
