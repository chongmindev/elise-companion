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
