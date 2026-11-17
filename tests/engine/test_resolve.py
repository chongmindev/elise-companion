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


KO = {"MasterYi": "마스터 이", "MonkeyKing": "오공", "Kaisa": "카이사", "Elise": "엘리스"}


@pytest.mark.parametrize(
    "raw,expected",
    [("마스터 이", "MasterYi"), ("마스터이", "MasterYi"), ("오공", "MonkeyKing"),
     (" 카이사 ", "Kaisa"), ("wukong", "MonkeyKing"), ("Master Yi", "MasterYi")],
)
def test_resolve_korean_and_english(raw, expected):
    assert resolve_champion(raw, NAMES, KO) == expected


def test_korean_unknown():
    with pytest.raises(UnknownChampion):
        resolve_champion("마스터", NAMES, KO)
