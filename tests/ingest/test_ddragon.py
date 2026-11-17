import httpx
import pytest

from elise.ingest.ddragon import DataDragon, IngestError

VERSIONS = ["26.22.1", "26.21.1"]
CHAMPS = {"data": {"MonkeyKing": {"id": "MonkeyKing", "name": "Wukong"},
                   "MasterYi": {"id": "MasterYi", "name": "Master Yi"}}}


def fake(requests: list[str], offline: bool = False) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(str(request.url))
        if offline:
            raise httpx.ConnectError("offline", request=request)
        if request.url.path.endswith("versions.json"):
            return httpx.Response(200, json=VERSIONS)
        return httpx.Response(200, json=CHAMPS)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_champion_names_parses_and_caches(tmp_path):
    reqs: list[str] = []
    dd = DataDragon(fake(reqs), tmp_path)
    names = dd.champion_names("26.22.1")
    assert names == {"MonkeyKing": "Wukong", "MasterYi": "Master Yi"}
    assert reqs == ["https://ddragon.leagueoflegends.com/cdn/26.22.1/data/en_US/champion.json"]
    assert dd.champion_names("26.22.1") == names
    assert len(reqs) == 1
    assert (tmp_path / "ddragon" / "26.22.1" / "champion.json").exists()


def test_cached_version_never_refetched(tmp_path):
    DataDragon(fake([]), tmp_path).champion_names("26.22.1")
    reqs: list[str] = []
    assert DataDragon(fake(reqs), tmp_path).champion_names("26.22.1")["MonkeyKing"] == "Wukong"
    assert reqs == []


def test_latest_version_from_network(tmp_path):
    reqs: list[str] = []
    assert DataDragon(fake(reqs), tmp_path).latest_version() == "26.22.1"
    assert reqs == ["https://ddragon.leagueoflegends.com/api/versions.json"]


def test_latest_version_falls_back_to_cache(tmp_path):
    DataDragon(fake([]), tmp_path).latest_version()
    assert DataDragon(fake([], offline=True), tmp_path).latest_version() == "26.22.1"


def test_offline_empty_cache_raises_ingest_error(tmp_path):
    dd = DataDragon(fake([], offline=True), tmp_path)
    with pytest.raises(IngestError):
        dd.latest_version()
    with pytest.raises(IngestError):
        dd.champion_names("26.22.1")


def test_http_error_is_ingest_error(tmp_path):
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    with pytest.raises(IngestError):
        DataDragon(client, tmp_path).champion_names("26.22.1")
