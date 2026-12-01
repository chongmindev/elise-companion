from elise.ingest.descriptions import (
    item_costs,
    item_descriptions,
    item_short,
    rune_descriptions,
)

ITEMS = {"data": {"3100": {"name": "Lich Bane", "description":
    "<mainText><stats><attention>100</attention> Ability Power<br><attention>10</attention>"
    " Ability Haste</stats><br><br><passive>Spellblade</passive><br>After using an Ability,"
    " your next Attack deals <magicDamage>bonus magic damage</magicDamage>.</mainText>",
    "plaintext": "Grants a bonus to next attack after spell cast", "gold": {"total": 2900}},
    "1001": {"name": "Boots", "description": "", "plaintext": "", "gold": {"total": 300}}}}

RUNES = [{"id": 8100, "name": "Domination", "slots": [{"runes": [
    {"id": 8128, "name": "Dark Harvest", "shortDesc":
     "Damaging a low health champion deals <lol-uikit-tooltipped-keyword key='x'>adaptive"
     " damage</lol-uikit-tooltipped-keyword> and harvests a soul."}]}]}]


def test_item_descriptions_are_plain_text_with_line_breaks():
    d = item_descriptions(ITEMS)
    assert d[3100] == ("100 Ability Power\n10 Ability Haste\n\nSpellblade\n"
                       "After using an Ability, your next Attack deals bonus magic damage.")
    assert 1001 not in d


def test_rune_descriptions_strip_tags():
    assert rune_descriptions(RUNES) == {
        8128: "Damaging a low health champion deals adaptive damage and harvests a soul."}


def test_item_short_lines_and_costs():
    assert item_short(ITEMS) == {3100: "Grants a bonus to next attack after spell cast"}
    assert item_costs(ITEMS) == {3100: 2900, 1001: 300}


def test_riot_names_by_id():
    from elise.ingest.descriptions import item_names, rune_names, spell_names
    assert item_names(ITEMS) == {3100: "Lich Bane", 1001: "Boots"}
    assert rune_names(RUNES) == {8100: "Domination", 8128: "Dark Harvest"}
    assert spell_names({"data": {"SummonerFlash": {"key": "4", "name": "점멸"}}}) == {4: "점멸"}
