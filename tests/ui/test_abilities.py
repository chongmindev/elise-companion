from markupsafe import Markup

from elise.ui.abilities import ability_icons


def test_cocoon_becomes_human_e_icon():
    out = ability_icons("Throw Cocoon from fog.")
    assert isinstance(out, Markup)
    assert out.startswith("Throw <span") and out.endswith("</span> from fog.")
    assert 'class="ab ab-human"' in out and "<b>E</b>" in out
    assert "/icons/ability/elisehumane.png" in out
    assert 'aria-label="Cocoon (human E)"' in out
    assert ">Cocoon<" not in out


def test_spider_spells_and_variants():
    for word in ("Rappel", "rappel", "Rappelling"):
        out = ability_icons(f"Use {word} now.")
        assert 'class="ab ab-spider"' in out and "elisespidere.png" in out and "<b>E</b>" in out
    assert "elisespiderq.png" in ability_icons("Venomous Bite them.")
    assert "elisehumanq.png" in ability_icons("Poke with Neurotoxin.")
    assert "elisehumanw.png" in ability_icons("Volatile Spiderling the brush.")


def test_form_swap_is_r():
    to_spider = ability_icons("threaten with spider form")
    assert "<b>R</b>" in to_spider and "eliser.png" in to_spider and "ab-human" in to_spider
    assert 'aria-label="Spider Form (human R)"' in to_spider
    to_human = ability_icons("go back to human form")
    assert "<b>R</b>" in to_human and "ab-spider" in to_human


def test_possessive_keeps_suffix():
    assert ability_icons("Cocoon's range").endswith("</span>&#39;s range")


def test_surrounding_text_is_escaped():
    out = ability_icons("<script>x</script> Cocoon")
    assert "<script>" not in out and "&lt;script&gt;" in out and "<b>E</b>" in out


def test_plain_text_untouched():
    assert ability_icons("Spiderlings tank tower shots.") == "Spiderlings tank tower shots."


FULL = {"data": {"LeeSin": {
    "spells": [{"name": "Sonic Wave / Resonating Strike", "image": {"full": "LeeSinQOne.png"}},
               {"name": "Safeguard / Iron Will", "image": {"full": "LeeSinWOne.png"}},
               {"name": "Tempest / Cripple", "image": {"full": "LeeSinEOne.png"}},
               {"name": "Dragon's Rage", "image": {"full": "LeeSinR.png"}}],
    "passive": {"name": "Flurry", "image": {"full": "LeeSinPassive.png"}}}}}


def lee_filter():
    from elise.ui.abilities import champion_abilities, make_ability_filter
    return make_ability_filter(champion_abilities(FULL), {"LeeSin": "Lee Sin"})


def test_champion_abilities_split_two_part_names_and_include_passive():
    from elise.ui.abilities import champion_abilities
    lee = {a["name"]: a for a in champion_abilities(FULL)["LeeSin"]}
    assert lee["Resonating Strike"] == {"name": "Resonating Strike", "key": "Q", "kind": "spell",
                                        "image": "LeeSinQOne"}
    assert lee["Flurry"]["key"] == "P" and lee["Flurry"]["kind"] == "passive"
    assert lee["Dragon's Rage"]["key"] == "R"


def test_champion_ability_names_become_icons_with_hover_text():
    out = lee_filter()("When Sonic Wave lands, Cocoon him.", "LeeSin")
    assert 'title="Sonic Wave (Lee Sin Q)"' in out and "<b>Q</b>" in out
    assert "/icons/champ-ability/spell/LeeSinQOne.png" in out
    assert "elisehumane.png" in out  # Elise's own abilities still work
    assert ">Sonic Wave<" not in out


def test_apostrophe_and_exact_case_only():
    f = lee_filter()
    assert 'title="Dragon&#39;s Rage (Lee Sin R)"' in f("Dodge Dragon's Rage.", "LeeSin")
    assert "<span" not in f("a sonic wave of tempest-like flurry", "LeeSin")


def test_other_champions_abilities_only_in_their_own_tips():
    f = lee_filter()
    assert "<span" not in f("Sonic Wave", None) and "<span" not in f("Sonic Wave", "Ahri")
    assert "<b>E</b>" in f("Cocoon", None)


def test_ability_names_followed_by_korean_particles_become_icons():
    out = ability_icons("Cocoon을 맞히고 Rappel로 빠지세요.")
    assert out.count('class="ab ab-') == 2 and out.endswith("</span>로 빠지세요.")
    assert "<b>E</b></span>을" in out


KO_FULL = {"data": {"LeeSin": {
    "spells": [{"name": "음파 / 공명의 일격"}, {"name": "방호 / 철갑"},
               {"name": "폭풍 / 무력화"}, {"name": "용의 분노"}],
    "passive": {"name": "연타"}}}}


def test_korean_mode_hover_text_uses_korean_names():
    from elise.ui import i18n
    from elise.ui.abilities import champion_abilities, champion_ability_names, make_ability_filter
    f = make_ability_filter(champion_abilities(FULL), {"LeeSin": "Lee Sin"},
                            ko_abilities=champion_ability_names(KO_FULL),
                            ko_names={"LeeSin": "리 신"})
    token = i18n.current.set("ko")
    try:
        out = f("Sonic Wave가 맞으면 Cocoon을 던지세요.", "LeeSin")
    finally:
        i18n.current.reset(token)
    assert 'title="음파 / 공명의 일격 (리 신 Q)"' in out
    assert 'title="고치 (인간 E)"' in out


def test_champion_ability_names_by_key():
    from elise.ui.abilities import champion_ability_names
    assert champion_ability_names(KO_FULL) == {"LeeSin": {
        "Q": "음파 / 공명의 일격", "W": "방호 / 철갑", "E": "폭풍 / 무력화", "R": "용의 분노",
        "P": "연타"}}
