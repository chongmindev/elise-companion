from elise.ingest.descriptions import item_descriptions, rune_descriptions

ITEMS = {"data": {"3100": {"name": "Lich Bane", "description":
    "<mainText><stats><attention>100</attention> Ability Power<br><attention>10</attention>"
    " Ability Haste</stats><br><br><passive>Spellblade</passive><br>After using an Ability,"
    " your next Attack deals <magicDamage>bonus magic damage</magicDamage>.</mainText>"},
    "1001": {"name": "Boots", "description": ""}}}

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
