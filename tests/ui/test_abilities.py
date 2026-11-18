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
