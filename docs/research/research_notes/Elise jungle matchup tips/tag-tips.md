# Tag-level tips for Elise jungle (patch 26.23)

Scope: advice that applies to every champion that has a given tag in `data/tags.yaml`, for Elise jungle, written as tips for when the tagged champion is an ALLY (`tip`) and when it is an ENEMY (`watch_out` / `go_for`). Tips are paraphrased. Each one cites a source URL or "general knowledge" (meaning standard League play that I could not tie to a fetched page). No win rates and no Riot numbers appear.

**Source reliability, in brief.** Most of the main Elise guide sites could not be fetched: Mobafire, Mobalytics and ExitLag returned 403, Reddit is blocked, and two more fetches (dodge.gg and a Reddit mirror) were refused by the tool permission system. The pages I read in full are the League wiki (Elise, Spell shield, Cleanse), Skill Capped's Elise jungle page (patch 26.22) and esports.net (May 2025). Claims marked "(search snippet)" come only from a search-result summary, so their wording and attribution may be loose. Many of the tag tips below are therefore "general knowledge", and the user should check them in game, which the `verified: false` workflow already requires.

---

## 1. General Elise principles (the basis for the tag tips)

### Takeaway
Cocoon is an Elise gank's whole win condition. It stuns the first enemy it touches and does no damage, and spell shields and projectile blockers stop it. So the core principle is to make the enemy use their escape, shield or blocker first, then throw Cocoon. Rappel makes Elise untargetable and is the answer to one big threat ability. She is strongest early to mid game and falls off, so she should snowball and end before scaling champions come online.

### Cited Findings
- Cocoon stuns the **first enemy hit** and grants true sight of that target while the stun lasts. [League wiki: Elise](https://wiki.leagueoflegends.com/en-us/Elise)
- Spell shields and projectile-blocking effects block Cocoon. [League wiki: Elise](https://wiki.leagueoflegends.com/en-us/Elise)
- Cocoon fires from where Elise stands when the cast time ends, not where the cast began. [League wiki: Elise](https://wiki.leagueoflegends.com/en-us/Elise)
- Cocoon deals no damage, so it does not draw turret aggro, but it does put Elise in combat. [League wiki: Elise](https://wiki.leagueoflegends.com/en-us/Elise)
- During Rappel, Elise and her spiderlings are untargetable and cannot use abilities, items or summoner spells. Recasting on an enemy drops her behind that target. Dying interrupts Rappel. [League wiki: Elise](https://wiki.leagueoflegends.com/en-us/Elise)
- Skill Capped's summary of Rappel is that it "dodges everything", meaning its main use is avoiding an incoming ability. [Skill Capped Elise jungle (26.22)](https://www.skill-capped.com/lol/guides/m/builds/elise/jungle)
- Skill Capped's flank rule: when you have a flank, open with human E (Cocoon); without one, open in spider form. Human W can be fired behind you. [Skill Capped](https://www.skill-capped.com/lol/guides/m/builds/elise/jungle)
- Skill Capped says to treat Zhonya's Hourglass mainly as a disengage tool unless a kill is certain, to buy Banshee's Veil against AP-heavy teams, and to buy Void Staff against high-MR teams. [Skill Capped](https://www.skill-capped.com/lol/guides/m/builds/elise/jungle)
- Elise falls off quickly late, and her value drops around the 25-minute mark. The article advises playing for lanes that scale better than she does and rushing core items. [esports.net (May 2025)](https://www.esports.net/news/lol/how-to-play-elise-jungle-to-carry-your-team/)
- Use E (Rappel) to avoid turret shots while diving. [esports.net](https://www.esports.net/news/lol/how-to-play-elise-jungle-to-carry-your-team/). Rising with Rappel is also said to drop turret aggro. [dodge.gg 2026 guide (search snippet, fetch refused)](https://www.dodge.gg/lol/news/elise-build-2026)
- Elise has little to offer once Cocoon is on cooldown, so enemies can counter-gank her in that window. After a Cocoon catch, call for a nearby objective. Elise can gank from level 3. [Mobalytics Elise guide (search snippet; page returned 403)](https://mobalytics.gg/lol/champions/elise/guide)
- Elise is not strong in teamfights, so use the stun and Rappel mainly to reposition. [esports.net](https://www.esports.net/news/lol/how-to-play-elise-jungle-to-carry-your-team/); Mobalytics (search snippet), same URL as above.
- Holding Cocoon instead of throwing it at once makes opponents panic and misjudge where it will land. [r/Elisemains wiki, Combos page (search snippet; Reddit blocked)](https://www.reddit.com/r/Elisemains/wiki/howtoplay/Combos)
- A MOBAFire guide says Rappel can dodge enemy abilities and gives Fizz's Playful/Trickster and a Zhonya's-related case as examples. The search summary garbled the attribution and wording, so treat this as unconfirmed. [MOBAFire Elise guides (search snippet; 403)](https://www.mobafire.com/league-of-legends/build/elise-in-depth-guide-580603)

### Inferences
- "Don't Cocoon through minions" follows directly from "first enemy hit": an enemy minion counts as an enemy unit and takes the stun. Gank from an angle that has no minions in the way, such as from behind or through a lane brush. (inference from the League wiki)
- Because Cocoon does no damage, Elise can throw it at a target under turret without drawing aggro. Aggro comes from the damage that follows, which Rappel can then shed. (inference from the wiki plus esports.net and dodge.gg)
- Rappel disables summoner spells and items, so Elise cannot Flash or Zhonya during it. Using Rappel to dodge one ability means committing to it as her escape. (inference from the wiki)

### Gaps
- No readable source covers playing into poke comps, anti-dive comps or tanky comps specifically for Elise. Mobafire and Mobalytics returned 403, and Reddit and r/summonerschool were blocked. The comp-level tips below are therefore marked general knowledge.
- I could not confirm from a fetched page whether Rappel drops turret aggro. Only the dodge.gg search snippet says so.
- I found no source on Grievous Wounds items specific to Elise (Skill Capped does not mention it). The anti-heal tips are general knowledge.

---

## 2. Draft tag tips: existing 16 tags

Format: `tag | side | kind | text | source`. These are drafts, all `verified: false`, and the patch for all of them is "26.23".

### cc.guaranteed (확정 CC)
- ally | tip | Gank lanes where this ally has its 확정 CC up, and throw Cocoon only after their CC lands so the stuns chain instead of overlapping. | general knowledge; supported by the "Cocoon is the gank" framing in [Mobalytics (snippet)](https://mobalytics.gg/lol/champions/elise/guide)
- ally | tip | If you miss Cocoon, don't back off: Rappel onto the target and let this ally's point-and-click CC finish the lockdown. | general knowledge
- enemy | watch_out | Before you dive their lane, check whether their point-and-click CC is up, because one stun on you while Rappel is on cooldown turns your dive into a death. | general knowledge
- enemy | go_for | Bait their point-and-click CC onto a frontliner or a minion-side angle before committing, then go in while it is on cooldown. | general knowledge

### cc.knockup
- ally | tip | Throw Cocoon so it lands just as their knock-up ends, which extends the lockdown instead of wasting the stun on a target that is already airborne. | general knowledge
- enemy | watch_out | Keep Rappel for their knock-up when you dive, since Rappel's untargetability lets you dodge the engage, and Cleanse (the summoner spell) cannot remove airborne if you are caught. | [League wiki: Cleanse](https://wiki.leagueoflegends.com/en-us/Cleanse) (Cleanse does not remove airborne); [Skill Capped](https://www.skill-capped.com/lol/guides/m/builds/elise/jungle) ("Rappel dodges everything")

### cc.hook
- ally | tip | When their hook lands, throw Cocoon right away at the pulled target, before the target's teammates can step in front with body blocks or minions. | general knowledge
- enemy | watch_out | Never stand where their hook can reach you while Rappel is on cooldown, and keep a minion between you and them when you are pathing through a lane. | general knowledge
- enemy | go_for | Gank their lane right after the hook misses, since a hook champion without it has little else to stop a dive. | general knowledge

### cc.aoe_engage
- ally | tip | Let this ally start the fight first, then use Cocoon on the carry that flashes or dashes out of their area engage. | general knowledge; fits "Elise isn't a teamfighter, reposition" in [esports.net](https://www.esports.net/news/lol/how-to-play-elise-jungle-to-carry-your-team/)
- enemy | watch_out | Once their area engage is on the map, don't group in a choke, and save Rappel to dodge the engage instead of spending it on damage. | [Skill Capped](https://www.skill-capped.com/lol/guides/m/builds/elise/jungle) (Rappel as a dodge) + general knowledge

### mobility.untargetable
- enemy | watch_out | Don't throw Cocoon while their untargetable ability is up, because they can phase through it. Wait until they use it, then Cocoon where they land. | general knowledge; the MOBAFire snippet names Fizz's Playful/Trickster in this context [MOBAFire (snippet)](https://www.mobafire.com/league-of-legends/build/elise-in-depth-guide-580603)
- enemy | go_for | When they go untargetable in a duel, Rappel at the same moment so their follow-up has nothing to hit, then drop back on them as they come out. | general knowledge; mechanics from [League wiki: Elise](https://wiki.leagueoflegends.com/en-us/Elise)
- ally | tip | Expect this ally to reset fights by becoming untargetable, so keep Cocoon for the enemy that turns to chase them. | general knowledge

### spellshield
- enemy | watch_out | Make their spell shield (Sivir, Nocturne, Banshee's Veil, Edge of Night) pop with Neurotoxin or a spiderling before you throw Cocoon, because the shield blocks the stun. | [League wiki: Spell shield](https://wiki.leagueoflegends.com/en-us/Spell_shield); [League wiki: Elise](https://wiki.leagueoflegends.com/en-us/Elise)
- enemy | go_for | Gank right after they use their spell shield on a laner's ability, since that is your window to land Cocoon. | general knowledge, based on the wiki rule above
- ally | tip | Buy Banshee's Veil yourself against AP-heavy pick comps so your own spell shield eats their first catch ability. | [Skill Capped](https://www.skill-capped.com/lol/guides/m/builds/elise/jungle)

### cleanse
- enemy | watch_out | Expect them to remove Cocoon's stun with Cleanse or QSS, so have your burst ready before you throw it, or throw it second after another ally's CC has pulled the cleanse. | [League wiki: Cleanse](https://wiki.leagueoflegends.com/en-us/Cleanse) (Cleanse removes stun) + general knowledge
- enemy | go_for | Gank them while their Cleanse summoner spell is on cooldown, and track the timer after they use it in lane. | general knowledge
- ally | tip | Don't throw Cocoon at a target that one cleanse-type CC is already about to hit (anti-cleanse insurance); stagger your stun after theirs. | general knowledge

### tenacity_high
- enemy | watch_out | Expect Cocoon to hold them only briefly, so throw it from close range and start your full combo the instant it lands instead of walking up first. | general knowledge
- enemy | go_for | Gank these targets only when your laner has follow-up damage ready, since a short Cocoon alone won't give you a kill. | general knowledge

### role.engage
- ally | tip | Play near this ally's lane in the mid game and follow their engage with Cocoon on whoever tries to peel, instead of starting fights yourself. | [esports.net](https://www.esports.net/news/lol/how-to-play-elise-jungle-to-carry-your-team/) (Elise is not a teamfight initiator) + general knowledge
- enemy | watch_out | When this champion is missing from the map, don't face-check river or brush in human form, because a fight they start is one Elise cannot escape without Rappel. | general knowledge

### role.peel
- enemy | watch_out | Don't dive their carry while this champion is next to them; Cocoon their peeler first or pick a side lane where they are absent. | general knowledge
- ally | tip | Count on this ally to protect your carry, and spend your Cocoon on picks at the edge of the fight rather than on peeling yourself. | general knowledge

### role.burst
- enemy | watch_out | Hold Rappel until they commit their burst combo, then Rappel to dodge it, because you lose the duel if you spend Rappel first. | [Skill Capped](https://www.skill-capped.com/lol/guides/m/builds/elise/jungle) ("Rappel dodges everything") + general knowledge
- enemy | go_for | Gank them before their first item, while their burst is still low and Elise's early damage spike is ahead of them. | [esports.net](https://www.esports.net/news/lol/how-to-play-elise-jungle-to-carry-your-team/) (strongest early to mid) + general knowledge

### role.poke
- enemy | watch_out | Don't wait out a siege when they are poking your team down. Rotate to a side gank or flank, since Elise's value comes from picks, not from standing in a poke war. | general knowledge
- enemy | go_for | Flank their poke carry from fog and open with human Cocoon, because poke champions are fragile and alone once they are caught. | [Skill Capped](https://www.skill-capped.com/lol/guides/m/builds/elise/jungle) (flank rule: human E first) + general knowledge

### role.healing
- enemy | watch_out | Buy a Grievous Wounds item early when this champion's healing outlasts your burst, or your Spider Q execute damage will be healed away. | general knowledge
- enemy | go_for | Throw Cocoon on the healer, not on the target being healed, when you need to stop their sustain in a skirmish. | general knowledge

### threat.counter_jungle (카정)
- enemy | watch_out | Ward your buff entrances early and leave your jungle for the side whose lane has prio, so this champion's invade (카정) runs into your laners. | general knowledge
- enemy | go_for | When your mid and one side lane have prio, invade (카정) their jungle first with Cocoon from fog, because Elise wins early skirmishes she starts herself. | general knowledge; early-skirmish strength per [Mobalytics (snippet)](https://mobalytics.gg/lol/champions/elise/guide)

### threat.anti_dive
- enemy | watch_out | Don't tower-dive their lane until their anti-dive tool is spent. Rappel can shed turret shots but not their CC once you land. | [esports.net](https://www.esports.net/news/lol/how-to-play-elise-jungle-to-carry-your-team/) (Rappel vs turret shots) + general knowledge
- enemy | go_for | Gank them before the wave crashes, or catch them in river, instead of diving them under their tower. | general knowledge

### threat.out_scales
- enemy | watch_out | When this champion out-scales you, don't farm for long stretches. Every gank or invade before the 25-minute mark is worth more than full clears. | [esports.net](https://www.esports.net/news/lol/how-to-play-elise-jungle-to-carry-your-team/) (fall-off timing)
- enemy | go_for | Gank this champion's lane early and often, and turn each kill into an objective to end before they scale. | [Mobalytics (snippet)](https://mobalytics.gg/lol/champions/elise/guide) (call objectives after a Cocoon catch) + esports.net
- ally | tip | Play to help this ally scale safely, by ganking their lane and covering their side, since they will carry the game once Elise falls off. | [esports.net](https://www.esports.net/news/lol/how-to-play-elise-jungle-to-carry-your-team/) ("play for lanes that scale better")

Count: 44 drafted tag tips (enemy-heavy, as Elise gameplay requires). Trim to ~30 by dropping the weaker ally tips for role.peel, mobility.untargetable and cleanse if needed.

---

## 3. Proposed NEW tags

| Tag | English gloss (for tags.yaml) | Tips it would carry |
|---|---|---|
| `mobility.dash` | "Has a short-cooldown dash or blink that sidesteps Cocoon" | enemy watch_out: "Hold Cocoon until they use their dash, then throw it where they land; a Cocoon thrown into an unused dash is a wasted gank." (general knowledge, the task's core principle) · enemy go_for: "Make them use their dash by threatening with spider form or Neurotoxin, then throw Cocoon." (general knowledge) |
| `projectile_block` | "Can block projectiles such as Cocoon (e.g. Yasuo's Wind Wall, Samira's Blade Whirl, Braum's Unbreakable)" | enemy watch_out: "Don't throw Cocoon while their projectile block is up or about to come up; wait for it to end or angle Cocoon around it." ([League wiki: Elise](https://wiki.leagueoflegends.com/en-us/Elise), which says projectile-blocking effects block Cocoon) · enemy go_for: "Gank right after they use their wall or block on your laner's ability." (general knowledge) |
| `stasis` | "Can go into stasis (Zhonya's users, Bard ult) to waste Elise's combo" | enemy watch_out: "If they go into stasis under your combo, stop and keep your spider abilities for when it ends instead of spending them on the stasis." (general knowledge) · enemy note: Cleanse does not remove stasis, so a Bard ult on you can't be cleansed. ([League wiki: Cleanse](https://wiki.leagueoflegends.com/en-us/Cleanse)) |
| `threat.cheat_death` | "Has a revive or death-denial ultimate (Kindred, Zilean, Tryndamere, Kayle, Taric, etc.)" | enemy watch_out: "Before you dive, check whether their death-denial ult is up; if it is, Cocoon them and back off rather than use Rappel to commit." (general knowledge) |
| `stealth` | "Can go invisible or camouflaged, so Elise gets ambushed in jungle" | enemy watch_out: "Carry a control ward and path with a vision trinket through river when this champion is missing, since they punish Elise in human form." (general knowledge) · go_for: "Cocoon grants true sight of the target it hits, so a landed Cocoon keeps them visible for the follow-up." ([League wiki: Elise](https://wiki.leagueoflegends.com/en-us/Elise)) |
| `escape.point_click` | "Has a targeted escape, such as a dash or blink onto a unit, that Elise can't easily cut off" | enemy watch_out: "Gank them from the side their escape points toward (allies or wards), or Rappel onto a minion behind them to block the escape." ([search-result summary](https://www.dodge.gg/lol/news/elise-build-2026): Rappel onto a minion behind the enemy cuts off their escape; snippet only) |

Note: `spellshield` already covers Sivir and Nocturne. Consider having its gloss name the items too (Banshee's Veil, Edge of Night, Verdant Barrier), since any champion can buy them. That makes it a build-time tag more than a champion tag. [League wiki: Spell shield](https://wiki.leagueoflegends.com/en-us/Spell_shield)

### Gaps
- Which champions belong under each new tag is not researched here. That is part of the per-champion tagging pass.
- The `projectile_block` champion examples (Yasuo, Samira, Braum) are general knowledge. The Elise wiki page only states the general rule.

---

## 4. Sources I could not read (for the user to help with)
- https://www.reddit.com/r/Elisemains/wiki/TipsandTricks: Reddit blocked by the fetch tool. A Reddit mirror (reddit.birdcat.cafe) was refused by the tool permission system.
- https://www.reddit.com/r/Elisemains/wiki/howtoplay/Combos: Reddit blocked. Seen only as a search snippet.
- https://www.mobafire.com/league-of-legends/build/elise-in-depth-guide-580603: HTTP 403.
- https://mobalytics.gg/lol/champions/elise/guide and https://mobalytics.gg/lol/champions/elise/guide/jungle: HTTP 403.
- https://mobalytics.gg/lol/champions/elise/expert-videoguide/jungle: video guide, not readable.
- https://www.exitlag.com/blog/elise-league-of-legends/: HTTP 403.
- https://www.dodge.gg/lol/news/elise-build-2026: fetch refused by the tool permission system. Seen only as a search snippet.
- https://tacter.com/lol/guides/elise-176188f: HTTP 404.
- No r/summonerschool threads on Elise into poke, anti-dive or tank comps were reachable.
