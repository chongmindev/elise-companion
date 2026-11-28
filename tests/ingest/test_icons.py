import httpx
import pytest

from elise.ingest.ddragon import IngestError
from elise.ingest.icons import ABILITY_ICONS, CDRAGON, IconCache

PNG = b"\x89PNG fake"


def fake(requests: list[str], offline: bool = False) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(str(request.url))
        if offline:
            raise httpx.ConnectError("offline", request=request)
        return httpx.Response(200, content=PNG)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_cdragon_base_is_elise_icons():
    assert CDRAGON == (
        "https://raw.communitydragon.org/latest/game/assets/characters/elise/hud/icons2d"
    )


def test_ability_icon_fetched_once_then_cached(tmp_path):
    reqs: list[str] = []
    icons = IconCache(fake(reqs), tmp_path, version="16.23.1")
    path = icons.ability("elisespidere")
    assert path.read_bytes() == PNG
    assert reqs == [f"{CDRAGON}/elisespidere.png"]
    assert IconCache(fake(reqs), tmp_path, version="16.23.1").ability("elisespidere") == path
    assert len(reqs) == 1


def test_all_eight_ability_icons_known():
    assert set(ABILITY_ICONS) == {
        "elisehumanq", "elisehumanw", "elisehumane", "elisespiderq", "elisespiderw",
        "elisespidere", "eliser", "elisepassive"}


def test_unknown_ability_rejected(tmp_path):
    reqs: list[str] = []
    with pytest.raises(KeyError):
        IconCache(fake(reqs), tmp_path, version="16.23.1").ability("../secrets")
    assert reqs == []


def test_champion_icon_from_ddragon(tmp_path):
    reqs: list[str] = []
    path = IconCache(fake(reqs), tmp_path, version="16.23.1").champion("MasterYi")
    assert path.read_bytes() == PNG
    assert reqs == ["https://ddragon.leagueoflegends.com/cdn/16.23.1/img/champion/MasterYi.png"]


def test_offline_without_cache_raises(tmp_path):
    with pytest.raises(IngestError):
        IconCache(fake([], offline=True), tmp_path, version="16.23.1").ability("eliser")


def test_champion_icon_needs_version(tmp_path):
    with pytest.raises(IngestError):
        IconCache(fake([]), tmp_path, version=None).champion("MasterYi")


def test_item_icon_url_and_cache(tmp_path):
    reqs: list[str] = []
    icons = IconCache(fake(reqs), tmp_path, version="16.23.1")
    icons.item(3100)
    icons.item(3100)
    assert reqs == ["https://ddragon.leagueoflegends.com/cdn/16.23.1/img/item/3100.png"]


def test_spell_and_rune_icons_use_lookups(tmp_path):
    reqs: list[str] = []
    icons = IconCache(fake(reqs), tmp_path, version="16.23.1",
                      spells={4: "SummonerFlash"},
                      runes={8128: "perk-images/Styles/Domination/DarkHarvest/DarkHarvest.png"})
    icons.spell(4)
    icons.rune(8128)
    assert reqs == [
        "https://ddragon.leagueoflegends.com/cdn/16.23.1/img/spell/SummonerFlash.png",
        ("https://ddragon.leagueoflegends.com/cdn/img/perk-images/Styles/Domination/DarkHarvest/"
         "DarkHarvest.png"),
    ]


def test_unknown_spell_or_rune_is_key_error_without_fetch(tmp_path):
    reqs: list[str] = []
    icons = IconCache(fake(reqs), tmp_path, version="16.23.1")
    with pytest.raises(KeyError):
        icons.spell(4)
    with pytest.raises(KeyError):
        icons.rune(8128)
    assert reqs == []


def test_item_icon_needs_version(tmp_path):
    with pytest.raises(IngestError):
        IconCache(fake([]), tmp_path, version=None).item(3100)


def test_lookups_from_ddragon_files():
    from elise.ingest.icons import rune_icon_paths, spell_image_names
    summ = {"data": {"SummonerFlash": {"key": "4", "image": {"full": "SummonerFlash.png"}}}}
    assert spell_image_names(summ) == {4: "SummonerFlash"}
    runes = [{"id": 8100, "icon": "perk-images/Styles/7200_Domination.png", "slots": [
        {"runes": [{"id": 8112, "icon": "perk-images/Styles/Domination/Electrocute/Electrocute.png"}]}]}]
    assert rune_icon_paths(runes) == {
        8100: "perk-images/Styles/7200_Domination.png",
        8112: "perk-images/Styles/Domination/Electrocute/Electrocute.png"}


def test_champion_ability_icon_from_data_dragon(tmp_path):
    reqs: list[str] = []
    icons = IconCache(fake(reqs), tmp_path, version="16.23.1")
    icons.champion_ability("spell", "LeeSinQOne")
    icons.champion_ability("passive", "LeeSinPassive")
    assert reqs == ["https://ddragon.leagueoflegends.com/cdn/16.23.1/img/spell/LeeSinQOne.png",
                    "https://ddragon.leagueoflegends.com/cdn/16.23.1/img/passive/LeeSinPassive.png"]


def test_champion_ability_icon_bad_kind_is_keyerror(tmp_path):
    import pytest
    with pytest.raises(KeyError):
        IconCache(fake([]), tmp_path, version="16.23.1").champion_ability("item", "x")


def test_stat_shard_icons_come_from_communitydragon(tmp_path):
    reqs = []

    def handler(request):
        reqs.append(str(request.url))
        return httpx.Response(200, content=b"png")

    icons = IconCache(httpx.Client(transport=httpx.MockTransport(handler)), tmp_path, "16.23.1",
                      shards={5008: "https://cd.example/statmods/adaptive.png"})
    assert icons.rune(5008).read_bytes() == b"png"
    assert reqs == ["https://cd.example/statmods/adaptive.png"]
