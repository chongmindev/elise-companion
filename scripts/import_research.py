"""One-off: turn the research report's tables into content YAML.

Usage: uv run python scripts/import_research.py "docs/research/reports/<report>.md" data

Overwrites data/champions/*.yaml for every champion in the report's tag table and
data/tag_tips.yaml. Every tip is written as patch 26.23, verified: false.
"""

import re
import sys
from pathlib import Path

import yaml

PATCH = "26.23"
_LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")

# Tag tips the report wrote without positions. Lane-gank / tower-dive advice makes no sense
# for an enemy jungler, and 카정 advice makes no sense for a laner.
_LANES = ["top", "mid", "bot", "support"]
TAG_TIP_ROLES: dict[str, list[str]] = {
    "Before you dive their lane, check that their point-and-click CC is down, because one stun "
    "on you with Rappel on cooldown means death.": _LANES,
    "When you set up a gank, bait their point-and-click CC onto a frontliner first, then go in "
    "while it is on cooldown.": _LANES,
    "When Rappel is on cooldown, keep a minion between you and their hook as you path through "
    "lane.": _LANES,
    "When their hook misses, gank right away, because they have little else to stop a dive.": _LANES,
    "When they spend their spell shield on a laner's ability, gank right away.": _LANES,
    "When they have just used their cleanse in lane, gank before it comes back.": _LANES,
    "When your laner has follow-up damage ready, gank them, because a short Cocoon alone won't "
    "kill.": _LANES,
    "Before their first item, gank them while your early damage is ahead of theirs.": _LANES,
    "When their anti-dive tool is up, don't tower-dive them, because Rappel sheds turret shots "
    "but not their CC after you land.": _LANES,
    "When you want a kill on them, gank before the wave crashes or catch them in river instead "
    "of diving.": _LANES,
    "When you get a kill on their lane, turn it into an objective so the game ends before they "
    "scale.": _LANES,
    "When they spend their wall or block on your laner's ability, gank immediately.": _LANES,
    "Early in the game, ward your buff entrances and farm on the side whose lane has priority, "
    "so their 카정 runs into your laners.": ["jungle"],
    "When your mid and one side lane have priority, 카정 them first with Cocoon from fog.": [
        "jungle"
    ],
}
# Out of scope (builds are a non-goal) or not about the tagged ally.
TAG_TIP_DROP: set[str] = {
    (
        "When the enemy has an AP-heavy pick comp, buy Banshee's Veil so your own shield eats "
        "their first catch."
    ),
    "When their healing outlasts your burst, buy Grievous Wounds early.",
    "When an ally's CC is about to land, stagger your Cocoon after it instead of on top of it.",
}

# (section key, heading substring, header row) — a table belongs to the section of the
# nearest preceding heading, and must have exactly this header.
_SECTIONS = [
    ("junglers", "Per-jungler tips", ["ID", "Kind", "Tip", "Source", "Confidence"]),
    ("laners", "Laners and supports", ["ID", "Kind", "Tip", "Source", "Confidence"]),
    ("allies", "Allies who", ["ID", "Tip", "Source", "Confidence"]),
    ("tag_tips", "tag tips", ["Tag", "Side / kind", "Tip", "Source", "Confidence"]),
    ("tags", "All 172 champions", ["ID", "Tags"]),
]


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_tables(md: str) -> dict[str, list[dict[str, str]]]:
    tables: dict[str, list[dict[str, str]]] = {}
    heading = ""
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("#"):
            heading = line
        elif line.startswith("|") and i + 1 < len(lines) and set(lines[i + 1]) <= set("|-: "):
            header = _cells(line)
            rows = []
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(dict(zip(header, _cells(lines[i]))))
                i += 1
            for key, needle, expected in _SECTIONS:
                if needle in heading and header == expected:
                    tables.setdefault(key, []).extend(rows)
            continue
        i += 1
    return tables


def to_source(cell: str) -> str:
    text = _LINK.sub(lambda m: m.group(1), cell)
    return "; ".join(p.strip() for p in text.split(";") if p.strip())


_LINK_TEXT = re.compile(r"\[([^\]]*)\]\([^)]+\)")
# A note is shown to the player only when it carries a real caveat.
_CAVEATS = ("disputed", "unconfirmed", "untested", "unverified", "snippet", "pre-", "recheck")


def to_note(confidence: str) -> str | None:
    """Player-facing caveat from the report's confidence label, or None if there's none."""
    c = _LINK_TEXT.sub(r"\1", confidence).replace("**", "")
    c = re.sub(r"\(The original note[^)]*\)\.?", "", c)  # reviewer remark, not a caveat
    c = re.sub(r";?\s*difficulty disputed", "", c)  # difficulty is never shown
    c = c.strip(" ;")
    if "pre-15 patch" in c:
        return "From an older guide (before patch 15); may be outdated."
    c = c.replace("search-snippet", "search snippet only")
    if c == "search snippet only":
        return "From a search snippet only; the full source couldn't be read."
    if not any(k in c.lower() for k in _CAVEATS):
        return None
    return c[0].upper() + c[1:]


def to_priority(confidence: str) -> str:
    return "high" if confidence.strip().startswith("wiki-confirmed") else "normal"


def parse_tags(cell: str) -> tuple[list[str], list[str]]:
    confirmed: list[str] = []
    borderline: list[str] = []
    for inner in re.findall(r"\(([^)]*)\)", cell):
        borderline += [t.strip(" ?") for t in inner.split(",") if t.strip(" ?")]
    for token in re.sub(r"\([^)]*\)", "", cell).split(","):
        token = token.strip()
        if not token:
            continue
        (borderline if "?" in token else confirmed).append(token.strip(" ?"))
    return confirmed, borderline


def _tag_name(cell: str) -> str:
    return re.sub(r"\*?\(new\)\*?", "", cell).strip(" *")


def _tip(row: dict[str, str], roles: list[str] | None = None) -> dict:
    tip: dict = {"text": row["Tip"], "patch": PATCH, "verified": False}
    if (priority := to_priority(row["Confidence"])) != "normal":
        tip["priority"] = priority
    tip["source"] = to_source(row["Source"])
    if note := to_note(row["Confidence"]):
        tip["note"] = note
    if roles:
        tip["roles"] = list(roles)  # a fresh list, so YAML has no &id anchors
    return tip


def main(report: Path, data_dir: Path) -> None:
    tables = parse_tables(Path(report).read_text(encoding="utf-8"))
    known = set(yaml.safe_load((data_dir / "tags.yaml").read_text(encoding="utf-8")))

    champions: dict[str, dict] = {}
    borderline: dict[str, list[str]] = {}
    for row in tables["tags"]:
        tags, maybe = parse_tags(row["Tags"])
        champions[row["ID"]] = {
            "champion": row["ID"],
            "tags": tags,
            "as_enemy": {"watch_out": [], "go_for": []},
            "as_ally": [],
        }
        if maybe:
            borderline[row["ID"]] = maybe

    tag_tips = []
    seen: set[str] = set()
    for row in tables["tag_tips"]:
        text = row["Tip"]
        seen.add(text)
        if text in TAG_TIP_DROP:
            continue
        side, kind = (p.strip() for p in row["Side / kind"].split("/"))
        tags = [_tag_name(t) for t in row["Tag"].split(",")]
        tag_tips.append(
            {"tags": tags, "side": side, "kind": kind, **_tip(row, TAG_TIP_ROLES.get(text))}
        )
    stale = sorted((set(TAG_TIP_ROLES) | TAG_TIP_DROP) - seen)
    if stale:
        print("Overrides that match no tag tip in the report (update the importer):")
        for text in stale:
            print(f"- {text}")
        sys.exit(1)

    unknown = sorted(
        {t for c in champions.values() for t in c["tags"]}
        | {t for tt in tag_tips for t in tt["tags"]}
    )
    unknown = [t for t in unknown if t not in known]
    if unknown:
        print(f"Unknown tags (add them to tags.yaml first): {', '.join(unknown)}")
        sys.exit(1)

    def targets(row: dict[str, str]) -> list[dict]:
        """A row may name several champions ("Karma, Zyra"); the tip goes to each."""
        ids = [i.strip() for i in row["ID"].split(",") if i.strip()]
        missing = [i for i in ids if i not in champions]
        if missing:
            print(f"Tips for champions missing from the tag table: {', '.join(missing)}")
            sys.exit(1)
        return [champions[i] for i in ids]

    for section, roles in (("junglers", ["jungle"]), ("laners", None)):
        for row in tables[section]:
            for champ in targets(row):
                champ["as_enemy"][row["Kind"]].append(_tip(row, roles))
    for row in tables["allies"]:
        for champ in targets(row):
            champ["as_ally"].append(_tip(row))

    out = data_dir / "champions"
    out.mkdir(exist_ok=True)
    for cid, champ in champions.items():
        (out / f"{cid}.yaml").write_text(
            yaml.safe_dump(champ, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8"
        )
    (data_dir / "tag_tips.yaml").write_text(
        yaml.safe_dump(tag_tips, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8"
    )

    print(f"Wrote {len(champions)} champion files and {len(tag_tips)} tag tips.")
    if borderline:
        print("Borderline tags left out (need your call):")
        for cid, tags in sorted(borderline.items()):
            print(f"- {cid}: {', '.join(tags)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
