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


def to_note(confidence: str) -> str | None:
    c = confidence.strip()
    return None if c in ("general knowledge", "wiki-confirmed") else c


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
    for row in tables["tag_tips"]:
        side, kind = (s.strip() for s in row["Side / kind"].split("/"))
        tags = [_tag_name(t) for t in row["Tag"].split(",")]
        tag_tips.append({"tags": tags, "side": side, "kind": kind, **_tip(row)})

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
