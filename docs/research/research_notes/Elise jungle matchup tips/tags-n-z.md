# Champion gameplay tags, Morgana through Zyra (champion_ids.txt lines 87–172, 86 champions)

## What does each champion's CURRENT kit do (patch 26.23 / Data Dragon 16.23.1), and which tags apply?

### Takeaway
All 86 IDs exist in Data Dragon 16.23.1 (latest version on the versions endpoint as of 2026-11-17). I checked every kit against the 16.23.1 `championFull.json` ability names, descriptions and tooltips. Most kits match long-standing knowledge. Things to note: **Shyvana has a reworked kit** (Emberstrike / Inferno Aegis / Molten Burst / Dragon's Descent; R makes her Unstoppable and makes enemies Flee). The new champions **Yunara** (ADC) and **Zaahen** (Darkin fighter) are present. **Naafiri's W makes her briefly Untargetable.** **Skarner** has his 2024 rework kit (E wall-slam stun, R suppress-and-drag).

### Cited Findings

Source key:
- **DD** = Data Dragon 16.23.1 champion JSON, `https://ddragon.leagueoflegends.com/cdn/16.23.1/data/en_US/champion/<ID>.json`. I read the bundled [championFull.json](https://ddragon.leagueoflegends.com/cdn/16.23.1/data/en_US/championFull.json).
- **GK** = general League knowledge, used for role, scaling and jungle-habit judgments, which Data Dragon does not state.

Every row's ability names and CC types were checked against DD. Role, `threat.*` and `mobility.dash` cooldown judgments are GK.

| ID | tags | justifications | source |
|---|---|---|---|
| Morgana | spellshield, cc.aoe_engage, role.peel, threat.anti_dive | spellshield — E Black Shield blocks CC on self/ally; cc.aoe_engage — R Soul Shackles AoE tether stun; role.peel — Q Dark Binding long root, E shield; threat.anti_dive — Black Shield negates Cocoon, Q root on divers | DD + GK |
| Naafiri | mobility.untargetable, mobility.dash, role.burst | mobility.untargetable — W Call of the Pack briefly Untargetable; mobility.dash — E Eviscerate dash (7–11s); role.burst — Q bleed + R pack dash assassination | DD (W tooltip "Untargetable for # second") + GK |
| Nami | cc.knockup, cc.aoe_engage, role.peel, role.healing | cc.knockup — R Tidal Wave knocks up; cc.aoe_engage — R wave hits whole team; role.peel — Q Aqua Prison bubble stun; role.healing — W Ebb and Flow bouncing heal | DD + GK |
| Nasus | role.healing, threat.out_scales | role.healing — passive Soul Eater lifesteal; threat.out_scales — Q Siphoning Strike infinite stacking | DD + GK |
| Nautilus | cc.guaranteed, cc.hook, cc.knockup, cc.aoe_engage, role.engage, role.peel | cc.guaranteed — R Depth Charge point-and-click, passive auto root; cc.hook — Q Dredge Line pulls; cc.knockup — R knocks up target and path; cc.aoe_engage — R path + E slows; role.engage — Q/R hook-and-lockdown; role.peel — passive root on autos | DD + GK |
| Neeko | cc.knockup, cc.aoe_engage, role.engage, role.burst | cc.knockup — R Pop Blossom knockup then stun; cc.aoe_engage — disguised R AoE stun; role.engage — hidden R prep in disguise; role.burst — Q Blooming Burst + R combo | DD + GK |
| Nidalee | mobility.dash, role.poke, role.healing, threat.counter_jungle | mobility.dash — Cougar W Pounce, reset on hunted; role.poke — Human Q Javelin Toss; role.healing — Human E Primal Surge heal; threat.counter_jungle — classic early invader, fast tempo clear | DD + GK |
| Nilah | mobility.dash, role.healing | mobility.dash — E Slipstream 2 charges, unit-targeted; role.healing — passive amplifies and shares ally heals/shields. Also W Jubilant Veil dodges basic attacks only, so it does not block Cocoon. | DD + GK |
| Nocturne | spellshield, role.engage, role.burst | spellshield — W Shroud of Darkness blocks a spell (Cocoon); role.engage — R Paranoia global dive; role.burst — Q + E + R assassination. E Unspeakable Horror tether fear is near-certain but delayed, so cc.guaranteed is left off. | DD + GK |
| Nunu | cc.knockup, cc.aoe_engage, role.engage, role.healing | cc.knockup — W snowball knockup + stun; cc.aoe_engage — R Absolute Zero AoE; role.engage — W snowball gank from fog; role.healing — Q Consume heal | DD + GK |
| Olaf | cleanse, tenacity_high, threat.counter_jungle | cleanse — R Ragnarok removes CC on cast; tenacity_high — R grants CC immunity; threat.counter_jungle — strong early dueler, invades | DD (R tooltip "cleanses") + GK |
| Orianna | cc.aoe_engage, role.peel, role.poke, threat.anti_dive, threat.out_scales | cc.aoe_engage — R Command: Shockwave AoE pull; role.peel — E Protect shield on ally; role.poke — Q ball poke; threat.anti_dive — E/R on diver; threat.out_scales — late-game teamfight mage | DD + GK |
| Ornn | cc.knockup, cc.aoe_engage, role.engage | cc.knockup — E Searing Charge on terrain / brittle knockup; cc.aoe_engage — R Call of the Forge God ram; role.engage — R + E initiation | DD + GK |
| Pantheon | cc.guaranteed, mobility.dash, role.burst, role.engage | cc.guaranteed — W Shield Vault point-and-click stun; mobility.dash — W targeted leap; role.burst — empowered Q; role.engage — R Grand Starfall long-range engage. E Aegis Assault blocks frontal damage, including projectiles, but only from one direction (borderline projectile_block, not tagged). | DD + GK |
| Poppy | cc.knockup, role.peel, threat.anti_dive | cc.knockup — R Keeper's Verdict knock-away/knockup; role.peel — W Steadfast Presence stops dashes; threat.anti_dive — W grounds dashers, E wall stun. E Heroic Charge is a point-and-click stun only with a wall, so cc.guaranteed is left off. | DD + GK |
| Pyke | cc.hook, mobility.dash, role.engage, role.burst | cc.hook — Q Bone Skewer pulls; mobility.dash — E Phantom Undertow dash that stuns; role.engage — Q/E pick tools; role.burst — R Death From Below execute | DD + GK |
| Qiyana | cc.aoe_engage, mobility.dash, role.burst | cc.aoe_engage — R Supreme Display terrain-stun wave; mobility.dash — W Terrashape + E Audacity dashes; role.burst — assassin combo | DD + GK |
| Quinn | mobility.dash, role.burst | mobility.dash — E Vault point-and-click dash + knockback; role.burst — Q/passive burst. Vault interrupts briefly but is not hard CC. | DD + GK |
| Rakan | cc.knockup, cc.aoe_engage, mobility.dash, role.engage, role.peel | cc.knockup — W Grand Entrance knockup; cc.aoe_engage — R The Quickness AoE charm; mobility.dash — E Battle Dance to ally; role.engage — W + R; role.peel — E shield + W knockup | DD + GK |
| Rammus | cc.guaranteed, cc.knockup, role.engage, threat.anti_dive | cc.guaranteed — E Frenzying Taunt point-and-click; cc.knockup — Q Powerball knockback / R; role.engage — Q roll engage; threat.anti_dive — taunt + W thorns punish auto-attackers | DD + GK |
| RekSai | cc.knockup, mobility.untargetable, mobility.dash, threat.counter_jungle | cc.knockup — W Un-burrow knockup; mobility.untargetable — R Void Rush untargetable dash; mobility.dash — E Tunnel; threat.counter_jungle — tremorsense early invader/skirmisher | DD + GK |
| Rell | cc.knockup, cc.hook, cc.aoe_engage, role.engage, threat.anti_dive | cc.knockup — W Crash Down knockup; cc.hook — R Magnet Storm pulls; cc.aoe_engage — W + R AoE; role.engage — E Full Tilt + W; threat.anti_dive — Q stun + R vs divers | DD + GK |
| Renata | cc.hook, role.peel, threat.anti_dive | cc.hook — Q Handshake root then pull/throw; role.peel — W Bailout saves ally, E shield; threat.anti_dive — R Hostile Takeover berserks divers | DD + GK |
| Renekton | cc.guaranteed, mobility.dash | cc.guaranteed — W Ruthless Predator point-and-click stun; mobility.dash — E Slice and Dice double dash | DD + GK |
| Rengar | cleanse, mobility.dash, role.burst, threat.counter_jungle | cleanse — empowered W Battle Roar removes CC; mobility.dash — passive bush leap; role.burst — one-shot assassin; threat.counter_jungle — early invader/duelist | DD (W tooltip "cleanses") + GK |
| Riven | cc.knockup, mobility.dash | cc.knockup — Q3 Broken Wings knockup; mobility.dash — Q (x3) + E Valor dashes. W Ki Burst is an instant AoE stun, near-certain in melee range. E shield blocks damage, not CC. | DD + GK |
| Rumble | role.poke | role.poke — R The Equalizer zone + E harpoons. Mostly zone/slow, little hard CC. | DD + GK |
| Ryze | cc.guaranteed, threat.out_scales | cc.guaranteed — W Rune Prison point-and-click root; threat.out_scales — late-game scaling mage | DD + GK |
| Samira | projectile_block, mobility.dash, role.burst | projectile_block — W Blade Whirl destroys projectiles; mobility.dash — E Wild Rush dash; role.burst — R Inferno Trigger | DD (W tooltip "destroying") + GK |
| Sejuani | cc.guaranteed, cc.knockup, cc.aoe_engage, role.engage | cc.guaranteed — E Permafrost stun on Frost-stacked target; cc.knockup — Q Arctic Assault knockup; cc.aoe_engage — R Glacial Prison AoE stun; role.engage — Q + R | DD + GK |
| Senna | role.poke, role.healing, threat.out_scales | role.poke — Q Piercing Darkness long range; role.healing — Q heals allies; threat.out_scales — infinite Mist scaling. W Last Embrace is a delayed root. | DD + GK |
| Seraphine | cc.aoe_engage, role.poke, role.healing, threat.anti_dive | cc.aoe_engage — R Encore long charm; role.poke — Q High Note; role.healing — W Surround Sound heal; threat.anti_dive — E Beat Drop root on slowed divers | DD + GK |
| Sett | cc.guaranteed, cc.hook, role.engage | cc.guaranteed — R The Show Stopper point-and-click suppress; cc.hook — E Facebreaker pulls/stuns; role.engage — R suplex | DD + GK |
| Shaco | mobility.dash, role.burst, threat.counter_jungle | mobility.dash — Q Deceive blink + stealth; role.burst — backstab assassin; threat.counter_jungle — boxes and invades early. W Jack in the Box fear is a placed trap. | DD + GK |
| Shen | role.peel, role.engage | role.peel — R Stand United shields an ally globally; role.engage — E Shadow Dash taunt. W blocks basic attacks only, so it does not block Cocoon. | DD + GK |
| Shyvana | cc.aoe_engage, role.engage, role.healing, threat.out_scales | cc.aoe_engage — R Dragon's Descent AoE Flee; role.engage — R flies in Unstoppable; role.healing — dragon-form W heals; threat.out_scales — jungle scaler vs early Elise. Kit reworked: R gives Unstoppable briefly (not tagged tenacity_high). | DD (new kit) + GK |
| Singed | cc.guaranteed | cc.guaranteed — E Fling point-and-click toss (+root). Proxy farmer, no other tags clearly apply. | DD + GK |
| Sion | cc.knockup, cc.aoe_engage, role.engage | cc.knockup — Q Decimating Smash charged knockup / R; cc.aoe_engage — R Unstoppable Onslaught; role.engage — R long-range charge | DD + GK |
| Sivir | spellshield, threat.out_scales | spellshield — E Spell Shield blocks Cocoon; threat.out_scales — late-game wave/teamfight ADC | DD (E "spellshield") + GK |
| Skarner | cc.guaranteed, cc.hook, role.engage, role.peel | cc.guaranteed — R Impale suppression; cc.hook — R drags suppressed targets; role.engage — E Ixtal's Impact wall-slam stun through terrain; role.peel — R drag carries away | DD (2024 rework kit) + GK |
| Smolder | threat.out_scales, role.poke | threat.out_scales — Q stacks to execute at 225 (GK); role.poke — Q/W ranged harass. E Flap is long-cd terrain flight. | DD + GK |
| Sona | cc.aoe_engage, role.healing, role.poke | cc.aoe_engage — R Crescendo line AoE stun; role.healing — W Aria heal; role.poke — Q Hymn of Valor | DD + GK |
| Soraka | role.healing, threat.anti_dive | role.healing — W Astral Infusion + R Wish; threat.anti_dive — E Equinox silence/root zone | DD + GK |
| Swain | cc.hook, role.healing, threat.anti_dive | cc.hook — E Nevermove root then passive pull; role.healing — R drain; threat.anti_dive — E root + R tankiness vs divers | DD + GK |
| Sylas | cc.knockup, mobility.dash, role.healing | cc.knockup — E2 Abduct knockup; mobility.dash — E1 Abscond dash; role.healing — passive/W Kingslayer heal. R Hijack steals the enemy's ultimate (varies). | DD + GK |
| Syndra | cc.knockup, role.burst, role.poke, threat.anti_dive | cc.knockup — E Scatter the Weak knockback/stun; role.burst — R Unleashed Power; role.poke — Q Dark Sphere; threat.anti_dive — E stuns divers | DD + GK |
| TahmKench | cc.guaranteed, cc.knockup, role.peel, threat.anti_dive | cc.guaranteed — R Devour enemy (point-and-click); cc.knockup — W Abyssal Dive; role.peel — R swallows ally to save; threat.anti_dive — passive-stack Q stun + ally save | DD + GK |
| Taliyah | cc.knockup, cc.aoe_engage, role.poke, threat.anti_dive | cc.knockup — W Seismic Shove; cc.aoe_engage — W + E combo / R wall; role.poke — Q Threaded Volley; threat.anti_dive — E Unraveled Earth stuns dashes | DD + GK |
| Talon | mobility.dash, role.burst | mobility.dash — E Assassin's Path wall hop, Q leap; role.burst — assassin. R Shadow Assault is camouflage, not untargetable. | DD + GK |
| Taric | stasis, role.peel, threat.anti_dive | stasis — R Cosmic Radiance team invulnerability; role.peel — E Dazzle stun + W link; threat.anti_dive — invulnerability ruins dives | DD (R "invulnerable") + GK |
| Teemo | role.poke | role.poke — E Toxic Shot + R shrooms zoning. Q Blinding Dart blinds (not hard CC). | DD + GK |
| Thresh | cc.hook, cc.aoe_engage, role.engage, role.peel | cc.hook — Q Death Sentence pull; cc.aoe_engage — R The Box slow walls; role.engage — Q hook-in; role.peel — W Dark Passage lantern, E Flay | DD + GK |
| Tristana | cc.guaranteed, mobility.dash, threat.out_scales, threat.anti_dive | cc.guaranteed — R Buster Shot point-and-click knockback; mobility.dash — W Rocket Jump (resets); threat.out_scales — range-scaling ADC; threat.anti_dive — R pushes divers away | DD + GK |
| Trundle | role.healing, threat.counter_jungle | role.healing — passive heal + R Subjugate drain; threat.counter_jungle — Q/W early dueler, invades. E Pillar of Ice knocks aside. | DD + GK |
| Tryndamere | stasis, mobility.dash, role.healing | stasis — R Undying Rage cannot die (death-prevention, not Zhonya); mobility.dash — E Spinning Slash (resets on crit); role.healing — Q Bloodlust heal | DD + GK |
| TwistedFate | cc.guaranteed | cc.guaranteed — W Pick a Card gold card stun. R Destiny gives global ganks. | DD + GK |
| Twitch | threat.out_scales, role.burst | threat.out_scales — hypercarry ADC; role.burst — Q Ambush stealth + R spray | DD + GK |
| Udyr | cc.guaranteed, tenacity_high, threat.counter_jungle | cc.guaranteed — E Blazing Stampede attack-dash stun; tenacity_high — awakened E immune to CC; threat.counter_jungle — fast clear, early invader | DD (E tooltip "immunity to Immobilizing") + GK |
| Urgot | cc.hook, mobility.dash | cc.hook — R Fear Beyond Death drags executed targets; mobility.dash — E Disdain stun-dash (moderate cd). R is a suppression but only on low HP. | DD + GK |
| Varus | cc.aoe_engage, role.poke | cc.aoe_engage — R Chain of Corruption spreading root; role.poke — Q Piercing Arrow | DD + GK |
| Vayne | mobility.dash, threat.out_scales | mobility.dash — Q Tumble low cd; threat.out_scales — hypercarry with W true damage. E Condemn is point-and-click but stuns only on a wall. | DD + GK |
| Veigar | cc.aoe_engage, role.burst, threat.out_scales, threat.anti_dive | cc.aoe_engage — E Event Horizon cage stun; role.burst — R Primordial Burst; threat.out_scales — infinite AP stacks; threat.anti_dive — cage vs divers | DD + GK |
| Velkoz | cc.knockup, role.poke, role.burst | cc.knockup — E Tectonic Disruption; role.poke — Q/W long range; role.burst — true-damage passive | DD + GK |
| Vex | cc.aoe_engage, role.burst, threat.anti_dive | cc.aoe_engage — passive Doom 'n Gloom AoE fear; role.burst — R Shadow Surge; threat.anti_dive — fear punishes dashers | DD + GK |
| Vi | cc.guaranteed, cc.knockup, role.engage | cc.guaranteed — R Cease and Desist unstoppable point-and-click; cc.knockup — Q Vault Breaker / R knockup; role.engage — R lockdown | DD + GK |
| Viego | mobility.dash, threat.out_scales | mobility.dash — W Spectral Maw dash-stun; threat.out_scales — reset-based late skirmisher. Passive possession + E camouflage. Q/W are skillshots. | DD + GK |
| Viktor | role.poke, threat.out_scales, threat.anti_dive | role.poke — E Hextech Ray; threat.out_scales — late-game scaling mage; threat.anti_dive — W Gravity Field stun zone | DD + GK |
| Vladimir | mobility.untargetable, role.healing, threat.out_scales | mobility.untargetable — W Sanguine Pool untargetable; role.healing — Q Transfusion / R heal; threat.out_scales — late-game scaler | DD (W "untargetable") + GK |
| Volibear | cc.guaranteed, role.engage, role.healing | cc.guaranteed — Q Thundering Smash next-attack stun; role.engage — R Stormbringer leap disables towers; role.healing — W Frenzied Maul heal | DD + GK |
| Warwick | role.healing, threat.counter_jungle, role.engage | role.healing — passive/Q heal; threat.counter_jungle — W Blood Hunt tracks low-HP enemies, strong early duel; role.engage — R Infinite Duress suppress leap | DD + GK |
| Xayah | mobility.untargetable, threat.out_scales | mobility.untargetable — R Featherstorm untargetable; threat.out_scales — late-game ADC. E Bladecaller is a root. | DD (R "untargetable") + GK |
| Xerath | role.poke, threat.anti_dive | role.poke — Q/R artillery; threat.anti_dive — E Shocking Orb stun | DD + GK |
| XinZhao | cc.guaranteed, cc.knockup, mobility.dash, threat.counter_jungle | cc.guaranteed — Q Three Talon Strike knockup on 3rd hit; cc.knockup — same; mobility.dash — E Audacious Charge targeted dash; threat.counter_jungle — early skirmisher/invader. R Crescent Guard blocks damage from outside the circle (not tagged). | DD + GK |
| Yasuo | projectile_block, cc.knockup, cc.aoe_engage, mobility.dash, threat.out_scales | projectile_block — W Wind Wall blocks projectiles; cc.knockup — Q3 tornado; cc.aoe_engage — R Last Breath on airborne; mobility.dash — E Sweeping Blade; threat.out_scales — crit-scaling carry | DD + GK |
| Yone | cc.knockup, cc.aoe_engage, mobility.dash, threat.out_scales | cc.knockup — Q3 Mortal Steel; cc.aoe_engage — R Fate Sealed AoE knockup/pull; mobility.dash — Q3 dash + E Soul Unbound; threat.out_scales — crit-scaling carry | DD + GK |
| Yorick | role.healing | role.healing — Q Last Rites heal. W Dark Procession cage traps (not hard CC). | DD + GK |
| Yunara | mobility.dash, threat.out_scales | mobility.dash — W Untouchable Shadow dash in R Transcendent State (otherwise E Kanmei's Steps = MS + Ghosted); threat.out_scales — on-hit/crit ADC | DD (new champion) + GK. **UNSURE**: the dash is only available during R, so whether "low-cooldown dash" applies in practice is unclear. |
| Yuumi | mobility.untargetable, role.healing, role.peel | mobility.untargetable — W You and Me! attached = untargetable; role.healing — E Zoomies heal; role.peel — R Final Chapter roots | DD + GK |
| Zaahen | cc.knockup, cc.hook, mobility.dash, role.healing | cc.knockup — Q recast knockup on next attack; cc.hook — W Dreaded Return pulls; mobility.dash — E Aureate Rush dash (8–10s); role.healing — Q + R heal | DD (new champion) + GK. **UNSURE**: the passive "can revive" (Determination) works like a self-revive but is not stasis, so it is not tagged. I have no matchup data on whether he is a scaler. |
| Zac | cc.knockup, cc.aoe_engage, role.engage, role.healing | cc.knockup — E Elastic Slingshot / R Let's Bounce!; cc.aoe_engage — E long-range AoE knockup; role.engage — E slingshot; role.healing — passive blobs heal | DD + GK |
| Zed | mobility.untargetable, mobility.dash, role.burst | mobility.untargetable — R Death Mark untargetable dash; mobility.dash — W Living Shadow swap; role.burst — R assassination | DD (R "untargetable") + GK |
| Zeri | mobility.dash, threat.out_scales | mobility.dash — E Spark Surge low-cd dash; threat.out_scales — late-game hypercarry | DD + GK |
| Ziggs | role.poke | role.poke — Q Bouncing Bomb, R long-range. W Satchel Charge knockback is a self-disengage tool. | DD + GK |
| Zilean | stasis, role.peel, threat.anti_dive | stasis — R Chronoshift revive (enters stasis); role.peel — E Time Warp slow/haste, R; threat.anti_dive — double Q bomb stun + revive | DD (R "stasis") + GK |
| Zoe | mobility.dash, role.poke, role.burst | mobility.dash — R Portal Jump short-cd blink; role.poke — Q Paddle Star; role.burst — Q + E sleep combo. E Sleepy Trouble Bubble is a delayed sleep skillshot. | DD + GK |
| Zyra | cc.knockup, cc.aoe_engage, role.poke, threat.anti_dive | cc.knockup — R Stranglethorns knockup; cc.aoe_engage — R AoE; role.poke — Q / plants; threat.anti_dive — E Grasping Roots + plants punish divers | DD + GK |

### Inferences
- **spellshield** (blocks Cocoon outright): Morgana (E), Nocturne (W), Sivir (E). **projectile_block**: Yasuo (W) and Samira (W) only in this half. Pantheon E and Xin Zhao R block damage directionally, but I am not confident they stop Cocoon, so I left them untagged.
- **mobility.untargetable** in this half: Naafiri (W, short), RekSai (R), Vladimir (W), Xayah (R), Yuumi (W), Zed (R).
- **Cleanse / CC immunity**: Olaf R (cleanse + immunity), Rengar empowered W (cleanse), Udyr awakened E (immunity).
- **Likely invaders among this half's junglers** (threat.counter_jungle): Nidalee, Olaf, RekSai, Rengar, Shaco, Trundle, Udyr, Warwick, XinZhao. Volibear and Naafiri are early duelists too but I did not tag them (judgment call).
- **cc.guaranteed is a judgment call** for conditional point-and-click CC. I excluded wall-dependent stuns (Poppy E, Vayne E), Urgot R (needs low HP) and delayed effects (Nocturne E, Taric E). They could be added if the app wants a looser definition.

### Gaps
- I fetched no wiki pages. Data Dragon 16.23.1 descriptions confirmed CC types and ability names but hide numbers (cooldowns show only base values; tooltip variables are placeholders). So "low-cooldown" for mobility.dash rests on GK plus the cooldownBurn values.
- **Shyvana (rework)**, **Yunara** and **Zaahen** come from Data Dragon text only. I have no independent wiki confirmation of finer behavior, such as how long Shyvana's R Unstoppable lasts, whether Zaahen's revive has stasis-like invulnerability, or how often Yunara's R dash is available.
- threat.out_scales and threat.counter_jungle are opinion-based (GK). No stats sites were consulted, per the constraints.
