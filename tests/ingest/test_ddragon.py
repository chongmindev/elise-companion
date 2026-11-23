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
    assert (tmp_path / "ddragon" / "26.22.1" / "en_US" / "champion.json").exists()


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


def test_truncated_champion_cache_is_refetched(tmp_path):
    cached = tmp_path / "ddragon" / "26.22.1" / "en_US" / "champion.json"
    cached.parent.mkdir(parents=True)
    cached.write_text('{"data": {"Monk')
    reqs: list[str] = []
    assert DataDragon(fake(reqs), tmp_path).champion_names("26.22.1")["MonkeyKing"] == "Wukong"
    assert len(reqs) == 1


def test_truncated_champion_cache_offline_is_ingest_error(tmp_path):
    cached = tmp_path / "ddragon" / "26.22.1" / "en_US" / "champion.json"
    cached.parent.mkdir(parents=True)
    cached.write_text('{"data": {"Monk')
    with pytest.raises(IngestError):
        DataDragon(fake([], offline=True), tmp_path).champion_names("26.22.1")


def test_truncated_versions_cache_offline_is_ingest_error(tmp_path):
    (tmp_path / "ddragon").mkdir()
    (tmp_path / "ddragon" / "versions.json").write_text('["26.2')
    with pytest.raises(IngestError):
        DataDragon(fake([], offline=True), tmp_path).latest_version()


@pytest.mark.parametrize("payload", [[], {"a": 1}])
def test_unexpected_versions_shape_is_ingest_error(tmp_path, payload):
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=payload)))
    with pytest.raises(IngestError):
        DataDragon(client, tmp_path).latest_version()


def test_unexpected_champion_shape_is_ingest_error_and_not_cached(tmp_path):
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={})))
    with pytest.raises(IngestError):
        DataDragon(client, tmp_path).champion_names("26.22.1")
    assert not (tmp_path / "ddragon" / "26.22.1" / "en_US" / "champion.json").exists()


def test_korean_names_fetched_and_cached_separately(tmp_path):
    ko = {"data": {"MonkeyKing": {"id": "MonkeyKing", "name": "오공"}}}
    reqs: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        reqs.append(str(request.url))
        return httpx.Response(200, json=ko if "/ko_KR/" in request.url.path else CHAMPS)

    dd = DataDragon(httpx.Client(transport=httpx.MockTransport(handler)), tmp_path)
    assert dd.champion_names("26.22.1", "ko_KR") == {"MonkeyKing": "오공"}
    assert dd.champion_names("26.22.1")["MonkeyKing"] == "Wukong"
    assert reqs[0] == "https://ddragon.leagueoflegends.com/cdn/26.22.1/data/ko_KR/champion.json"
    assert dd.champion_names("26.22.1", "ko_KR") == {"MonkeyKing": "오공"}
    assert len(reqs) == 2
    assert (tmp_path / "ddragon" / "26.22.1" / "ko_KR" / "champion.json").exists()


def test_champion_keys_from_same_cached_file(tmp_path):
    data = {"data": {"Elise": {"id": "Elise", "name": "Elise", "key": "60"}}}

    def handler(request):
        return httpx.Response(200, json=data)

    dd = DataDragon(httpx.Client(transport=httpx.MockTransport(handler)), tmp_path)
    assert dd.champion_keys("26.22.1") == {"Elise": 60}


def test_data_file_fetched_once_and_cached(tmp_path):
    reqs: list[str] = []

    def handler(request):
        reqs.append(str(request.url))
        return httpx.Response(200, json={"data": {"1001": {"name": "Boots"}}})

    dd = DataDragon(httpx.Client(transport=httpx.MockTransport(handler)), tmp_path)
    assert dd.data_file("26.22.1", "item.json")["data"]["1001"]["name"] == "Boots"
    assert dd.data_file("26.22.1", "item.json")["data"]["1001"]["name"] == "Boots"
    assert reqs == ["https://ddragon.leagueoflegends.com/cdn/26.22.1/data/en_US/item.json"]
