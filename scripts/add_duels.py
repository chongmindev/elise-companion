"""One-off: append drafted 1v1 ratings to jungler files (general knowledge, unverified)."""
import sys
from pathlib import Path

import yaml

F, E, U = "favored", "even", "unfavored"
# champion: (lv1, lv2, lv3, lv6, {level: why})
DUELS = {
    "Amumu": (E, F, F, E, {2: "His early damage is low; trade with full combos.",
                           6: "His ult locks you in place; fight him away from his team."}),
    "Belveth": (E, E, F, U, {3: "Cocoon stops her dash-heavy trades.",
                             6: "Her attack speed stacks out-duel you late."}),
    "Briar": (U, E, E, U, {1: "Her self-heal out-sustains your early trades.",
                           3: "Cocoon stops her frenzy chase.",
                           6: "Her ult engages from far; don't fight her healthy."}),
    "Diana": (E, F, F, E, {3: "Cocoon her before she can dash in.",
                           6: "Her ult burst evens it out; dodge her Q."}),
    "Ekko": (E, E, F, E, {3: "Cocoon after his dash, while his escape is down.",
                          6: "His ult undoes your burst; bait it first."}),
    "Evelynn": (F, F, F, E, {1: "She is weak before 6; invade and fight her.",
                             6: "She strikes from camouflage; keep Cocoon for her."}),
    "Fiddlesticks": (F, F, F, E, {2: "He is slow and squishy early; punish him.",
                                  6: "His ult from fog flips fights; keep Rappel for it."}),
    "Graves": (U, U, E, U, {1: "His shotgun trades harder early.",
                            3: "Land Cocoon or don't fight him.",
                            6: "His burst and dash win a fair fight."}),
    "Hecarim": (E, F, F, E, {3: "Cocoon him before his charge lands.",
                             6: "His ult fear wins if you can't Rappel it."}),
    "Ivern": (F, F, F, F, {1: "He has almost no 1v1 damage; invade him."}),
    "JarvanIV": (E, E, F, E, {3: "Cocoon after his flag-and-drag is used.",
                              6: "His ult traps you; Rappel out of it."}),
    "Karthus": (F, F, F, F, {1: "He has no escape; dive him whenever you see him."}),
    "Kayn": (F, F, F, E, {2: "Fight him before he gets his form.",
                          6: "His ult can dodge Cocoon; bait it first."}),
    "Kindred": (E, E, F, U, {3: "Cocoon her before she jumps away.",
                             6: "Her ult stops anyone dying; back off while it's up."}),
    "Khazix": (E, E, E, U, {3: "Fight him in open space, not near walls.",
                            6: "Isolated, he out-bursts you; fight only with help."}),
    "LeeSin": (U, E, E, E, {1: "His level 1 Q trades harder.",
                            3: "Cocoon him after he dashes in."}),
    "Lillia": (E, F, F, E, {3: "Cocoon stops her kiting.",
                            6: "Her sleep ult catches you after a trade."}),
    "MasterYi": (F, F, E, U, {1: "Fight him early, before his double-strike stacks.",
                              6: "Alpha Strike dodges Cocoon; fight only with a teammate's CC."}),
    "MonkeyKing": (E, E, E, U, {3: "Cocoon the real one, not his clone.",
                                6: "His knock-up ult wins an extended fight."}),
    "Nidalee": (E, E, E, E, {2: "Both are early junglers; whoever lands their skillshot wins."}),
    "Nocturne": (E, E, F, U, {3: "Bait his spell shield before Cocoon.",
                              6: "His ult blinds you and dives you; don't fight alone."}),
    "Nunu": (F, F, F, E, {2: "He trades poorly early; take his camps.",
                          6: "His ult zones you; Rappel out of it."}),
    "RekSai": (U, E, E, E, {1: "Her knock-up and early damage win level 1.",
                            3: "Cocoon her when she surfaces."}),
    "Rengar": (U, E, E, U, {1: "His leap burst wins early skirmishes.",
                            6: "His ult finds you in fog; keep Cocoon for his leap."}),
    "Sejuani": (F, F, F, E, {2: "Her early damage is low; trade with full combos.",
                             6: "Her ult stun swings fights; dodge it."}),
    "Shaco": (E, E, F, E, {2: "His boxes fear you; fight away from box spots.",
                           6: "Cocoon the real Shaco, not his clone."}),
    "Shyvana": (F, F, F, U, {2: "She is weak before her items; take her camps.",
                             6: "Dragon form out-tanks your burst."}),
    "Skarner": (E, F, F, E, {3: "Cocoon him before he grabs you.",
                             6: "His ult drags you to his team; keep Rappel."}),
    "Taliyah": (F, F, F, E, {2: "She is fragile early; dive her.",
                             6: "Her wall splits fights; don't chase over it."}),
    "Udyr": (U, U, E, U, {1: "His stances out-duel you early.",
                          6: "His sustain wins long fights; don't take them."}),
    "Vi": (E, E, E, E, {6: "Her ult can't be stopped; Rappel after it lands."}),
    "Viego": (E, E, F, U, {3: "Cocoon him before he resets.",
                           6: "His possession resets win teamfights."}),
    "XinZhao": (U, U, E, U, {1: "His knock-up and sustain win early trades.",
                             6: "His ult blocks ranged damage; fight him later."}),
    "Warwick": (U, U, E, U, {1: "His heal at low health wins long trades.",
                             6: "His ult suppresses you; dodge it, then fight."}),
    "Zac": (F, F, F, E, {2: "His early damage is low; burst him.",
                         6: "His blobs keep him alive; kill him fast."}),
    "Rammus": (F, F, F, E, {2: "He is slow before his rolls; burst him early.",
                            6: "His taunt locks you in; Rappel his engage."}),
    "Volibear": (U, E, E, U, {1: "His early damage and stun win level 1.",
                              6: "His ult turns off towers and wins fights."}),
    "Gragas": (E, E, F, E, {3: "Cocoon him after he uses his body slam.",
                            6: "His ult knocks you away from fights."}),
    "Jax": (U, U, E, U, {1: "His dodge and burst win early trades.",
                         6: "He out-scales you; fight only with your team."}),
    "Poppy": (E, E, E, U, {3: "Her W stops your Venomous Bite dash.",
                           6: "Her ult throws you out of fights."}),
    "Pantheon": (U, U, E, E, {1: "His early damage is very high.",
                              3: "Cocoon him before his stun lands."}),
    "Naafiri": (E, E, E, E, {3: "Cocoon her before her pack burst.",
                             6: "Her burst can kill you before you swap forms."}),
    "Talon": (E, F, F, E, {2: "He clears fast but duels poorly early.",
                           6: "His roam burst kills you if you're caught."}),
    "Trundle": (U, U, E, U, {1: "His pillar and bite win early trades.",
                             6: "His ult steals your resistances."}),
    "Maokai": (E, F, F, E, {3: "Cocoon him before his root lands.",
                            6: "His ult roots you; dodge it with Rappel."}),
    "Brand": (F, F, F, F, {1: "He has no escape; dive him."}),
    "Zyra": (F, F, F, F, {1: "She has no escape; dive her."}),
}


def main(data: Path) -> None:
    for cid, (*ratings, why) in DUELS.items():
        path = data / "champions" / f"{cid}.yaml"
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        if "duel" in doc:
            sys.exit(f"{cid} already has a duel block")
        levels = {}
        for lv, r in zip((1, 2, 3, 6), ratings):
            levels[lv] = {"rating": r, **({"why": why[lv]} if lv in why else {})}
        doc["duel"] = {"levels": levels, "patch": "26.23", "verified": False,
                       "source": "general knowledge"}
        path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000),
                        encoding="utf-8")
    print(f"Added duel ratings to {len(DUELS)} champions")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
