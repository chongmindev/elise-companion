import pytest

from elise.engine.resolve import UnknownChampion, resolve_champion

NAMES = {"MasterYi": "Master Yi", "MonkeyKing": "Wukong", "Kaisa": "Kai'Sa", "Elise": "Elise"}


@pytest.mark.parametrize(
    "raw,expected",
    [("Master Yi", "MasterYi"), ("masteryi", "MasterYi"), ("wukong", "MonkeyKing"),
     ("MonkeyKing", "MonkeyKing"), ("kai'sa", "Kaisa"), ("  KAISA ", "Kaisa")],
)
def test_resolve(raw, expected):
    assert resolve_champion(raw, NAMES) == expected


@pytest.mark.parametrize("raw", ["Yii", "", "   "])
def test_resolve_unknown_and_empty(raw):
    with pytest.raises(UnknownChampion) as e:
        resolve_champion(raw, NAMES)
    assert e.value.raw == raw
