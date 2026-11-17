def test_paths_respect_env(monkeypatch, tmp_path):
    from elise import paths

    monkeypatch.setenv("ELISE_DATA_DIR", str(tmp_path / "d"))
    monkeypatch.setenv("ELISE_CACHE_DIR", str(tmp_path / "c"))
    assert paths.data_dir() == tmp_path / "d"
    assert paths.cache_dir() == tmp_path / "c"


def test_paths_default_to_repo(monkeypatch):
    from elise import paths

    monkeypatch.delenv("ELISE_DATA_DIR", raising=False)
    monkeypatch.delenv("ELISE_CACHE_DIR", raising=False)
    assert paths.data_dir().name == "data"
    assert (paths.data_dir().parent / "pyproject.toml").exists()
    assert paths.cache_dir() == paths.data_dir().parent / ".cache"
