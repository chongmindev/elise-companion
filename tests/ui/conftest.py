import pytest

from elise.ui import i18n


@pytest.fixture(autouse=True)
def english_by_default(monkeypatch):
    """Most UI tests check English text; Korean (the app's default) has its own tests."""
    monkeypatch.setattr(i18n, "DEFAULT_LANG", "en")
