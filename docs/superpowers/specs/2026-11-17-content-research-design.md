# Researched content: tag tips + champion tips — design

**Status:** approved by the user 2026-11-17.

## Intent and why
Features 1 (ally synergy tips) and 2 (enemy tips) from `CLAUDE.md` currently show "No tips yet" for almost every champion. The user wants Claude to **research** the content deeply online and draft it, with the user helping where Claude can't reach a source (e.g. fetching video/stream transcripts). The user then tests tips in game and flips `verified: true` themselves. Success: loading into a real game produces a plan where most of the 9 champions have specific, actionable tips, each traceable to a source.

## Decided by the user
- **Approach A:** qualitative research now (forums, guides, wiki, one-trick players, general League knowledge); win-rate / synergy numbers later from the Riot API (stats feature, #4), which will re-rank tips. Not B (stats pipeline first).
- Sources wanted: forums, tips pages, matchup pages, Elise one-trick players (OTPs), and general League knowledge that applies. The user will help with transcripts if a source can't be read directly.

- **Draft right away** (approved 2026-11-17): content is drafted from the research report now; transcripts and pasted sources the user supplies later are backfilled as additional or corrected tips. No review gate between research and drafting.
- Research report: `docs/research/reports/Elise jungle matchup tips.md` (the drafting source). Its conclusion stands: tag tips carry the reliable content; champion files hold confirmed interactions plus the clearly-labelled guide/general-knowledge tips; difficulty ratings stay out of tip text.

## Goals
1. **Tags for every champion** (all of Data Dragon's roster except Elise, 172 today): a champion file per champion with `tags:` from `data/tags.yaml`, tips optional.
2. **Tag tips:** tips written once per tag that apply to every champion with that tag (e.g. `cc.guaranteed` ally → "Hold Cocoon until their CC lands, then chain it").
3. **Champion-specific tips**, in this priority order:
   1. Enemy junglers commonly seen in solo queue (Elise's direct matchup), both `watch_out` and `go_for`.
   2. Laners/supports whose kit directly beats or punishes Cocoon/Rappel/dives (spell shields, untargetability, dashes that dodge Cocoon, strong anti-dive).
   3. Ally synergies for champions with engage/guaranteed CC (mostly supports and some top/mid).
4. **Engine:** a champion's section shows its champion-specific tips first, then matching tag tips (CLAUDE.md: "Champion-specific tips always outrank tag-generated tips"). The page shows which tag produced a tag tip.
5. **Every drafted tip records its source.**

## Non-goals
- Win rates, synergy %, builds, runes, playstyle, the tricks page, the stats pipeline. (Tricks found during research are saved to the research notes for feature #6, not built now.)
- Korean translations of tip text.

## Anti-goals (failure even if it "works")
- Generic tips ("be careful of Master Yi") — CLAUDE.md says reject them.
- Copying guide/forum text verbatim; tips are rewritten in Claude's own words.
- Any tip set `verified: true` by Claude.
- Hardcoded Riot numbers (cooldowns, damage). Refer to abilities by name/key.
- Scraping or copying data from OP.GG, U.GG, LoLalytics or similar stat sites (their terms forbid it; CLAUDE.md). Claude does not fetch those sites at all.
- Inventing sources, or attributing advice to a named player without a real source.

## Constraints
- Content rules in `CLAUDE.md` (one-sentence imperative tips with a trigger; Data Dragon IDs as keys; reuse tags, add new ones to `tags.yaml` in the same change with an English gloss; Korean terms allowed).
- **Patch strings:** player-facing patch = Data Dragon major + 10 (Data Dragon `16.23.1` → patch `"26.23"`). New tips use the current patch at drafting time, `"26.23"`.
- Engine stays free of web code (existing test enforces it).

## Approaches considered (how to build)
| | Approach | Trade-off |
|---|---|---|
| **A (picked)** | Research now, numbers later from Riot API | Tips quickly, no API key needed; tips rest on expert opinion until stats land |
| B | Stats pipeline first | Data-backed from day one; weeks before any tips (24h dev key, slow sample) |

## Design
### Research pass (before any content is written)
- Output: `docs/research/research_notes/Elise jungle matchup tips/` — Markdown notes per area (`junglers.md`, `anti-elise-kits.md`, `ally-synergy.md`, `tag-tips.md`, `otp-and-tricks.md`, `tags-a-m.md`, `tags-n-z.md`) and a synthesized report in `docs/research/reports/` that includes the source list and unreadable sources. Every finding lists its source URL or "general knowledge"; `sources.md` lists sources and anything Claude could not read (videos, paywalled, blocked) for the user to help with.
- Sources: Reddit (r/EliseMains, r/summonerschool, r/leagueoflegends), written guides (e.g. Mobafire/Mobalytics guide text, not stats), the League of Legends wiki for exact interactions (spell shields, untargetability, what Rappel dodges), Elise OTP content (guides, VOD/stream notes, transcripts the user provides).
- Mechanical claims that sources disagree on are noted as disputed and drafted with `verified: false` and the disagreement in the source note.

### Schema changes
- `Tip` gains optional `source: str | None` (URL, "general knowledge", or "user"; drafted tips always set it), optional `note: str | None` (e.g. "disputed: wiki says X, r/EliseMains says Y"; shown under the tip), and optional `roles: list[top|jungle|mid|bot|support] | None` — when set, the tip only shows if the champion is in one of those positions (e.g. jungle-matchup tips are `roles: [jungle]`, so Graves top doesn't get "track his invade"). *(Claude's call: the form already knows positions.)*
- `tags.yaml` values become `{label, gloss}`: `label` is short for the page ("확정 CC", "Spell shield"), `gloss` the English explanation CLAUDE.md requires. *(Claude's call.)*
- New file `data/tag_tips.yaml`: list of entries
  `{tags: [..], side: ally|enemy, kind: tip|watch_out|go_for, text, patch, verified, source, note?, priority?, roles?}`.
  An entry may list several tags; it matches if the champion has any of them and appears once (labelled with the first matching tag in the entry's order). `side: ally` uses `kind: tip`; `side: enemy` uses `watch_out` or `go_for`. Validated: tags exist in `tags.yaml`, side/kind combination valid. *(Claude's call.)*
- Tags themselves carry no `verified` flag; each champion's tags are justified with a source in the research notes. Tag tips count toward coverage. *(Claude's call.)*
- Champion files for all champions; a champion with only tags is valid (`as_enemy`/`as_ally` empty).
- Startup check (already exists) warns about champion files whose ID isn't in Data Dragon. Add a committed snapshot `tests/fixtures/ddragon_ids.txt` (16.23.1 IDs) and a pytest that every champion file name is in it. Not the reverse (a new champion release must not fail tests). *(Claude's call.)*

### Engine
- `build_plan` receives each champion with its position (the UI already has them) and filters tips by `roles`.
- `AllySection.tips` / `EnemySection.watch_out` / `go_for` become lists of "plan tips": the `Tip` plus `from_tag: str | None`; sections carry their position.
- Order within each list: champion-specific tips (sorted by priority) first, then tag tips (sorted by priority, then tag order in the champion file).
- A tag tip entry matching several of a champion's tags appears once.
- `has_data` means "has a champion file" (tags count); a champion with a file but no matching tips still shows "No tips yet".

### Page
- Tag tips show a small label from the tag's `label` (e.g. "via 확정 CC") so the user sees why it appeared. A tip's `note` shows as small text under it.
- Existing unverified badge unchanged; source shown as a small link/text after the tip.

## Volume targets (Claude's call; adjustable)
- Tags: all champions.
- Tag tips: ~20–30 across the existing 16 tags plus any added.
- Champion-specific: ~35 junglers; ~30 anti-Elise laners/supports; ~20 ally-synergy champions.

## Left to the builder
File-by-file ordering of content work, exact research note formatting, how the source is rendered, pydantic shapes beyond the fields above.
