import httpx
import pytest

from elise.ingest.cdragon import GAME_DATA, perks, stat_shards
from elise.ingest.ddragon import IngestError

PERKS = [
    {"id": 5008, "name": "Adaptive Force",
     "iconPath": "/lol-game-data/assets/v1/perk-images/StatMods/StatModsAdaptiveForceIcon.png",
     "shortDesc": "+9 <lol-uikit-tooltipped-keyword key='x'><font color='#48C4B7'>Adaptive Force"
                  "</font></lol-uikit-tooltipped-keyword>"},
    {"id": 8128, "name": "Dark Harvest",
     "iconPath": "/lol-game-data/assets/v1/perk-images/Styles/Domination/DarkHarvest/DarkHarvest.png",
     "shortDesc": "Harvest souls."},
]


def test_stat_shards_only_with_icon_url_and_plain_text():
    assert stat_shards(PERKS) == {5008: {
        "name": "Adaptive Force", "desc": "+9 Adaptive Force",
        "icon": f"{GAME_DATA}/v1/perk-images/statmods/statmodsadaptiveforceicon.png"}}


def test_perks_cached_on_disk(tmp_path):
    calls = []

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(200, json=PERKS)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert perks(client, tmp_path) == PERKS
    assert perks(client, tmp_path) == PERKS
    assert calls == [f"{GAME_DATA}/v1/perks.json"]


def test_perks_offline_without_cache_raises(tmp_path):
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(503)))
    with pytest.raises(IngestError):
        perks(client, tmp_path)


def test_perks_in_korean_use_their_own_url_and_cache(tmp_path):
    import httpx

    from elise.ingest.cdragon import perks
    seen = []

    def handler(request):
        seen.append(str(request.url))
        return httpx.Response(200, json=[{"id": 5008, "name": "적응형 능력치"}])

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert perks(client, tmp_path, "ko_kr")[0]["name"] == "적응형 능력치"
    assert seen == ["https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/ko_kr/v1/perks.json"]
    assert (tmp_path / "cdragon" / "perks.ko_kr.json").exists()
