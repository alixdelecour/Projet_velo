from unittest.mock import Mock

from projet_velo import gbfs


def test_init_uses_mocked_responses_and_writes_data(monkeypatch, tmp_path):
    configuration = {
        "data": {"folder": str(tmp_path / "data")},
        "network": {"gbfs_url": "https://example.test/gbfs.json"},
    }
    monkeypatch.setattr(gbfs, "write_default_config", lambda force: True)
    monkeypatch.setattr(gbfs, "load_config", lambda: configuration)
    monkeypatch.setattr(gbfs, "telecharger_flux", lambda name: {"feed": name})
    response = Mock()
    response.json.return_value = {"manifest": "fixture"}
    monkeypatch.setattr(gbfs.requests, "get", lambda *args, **kwargs: response)

    gbfs.init(force=True)

    data_dir = tmp_path / "data"
    assert (data_dir / "gbfs.json").exists()
    assert (data_dir / "vlille" / "station_information.json").exists()
    assert (data_dir / "vlille" / "system_information.json").exists()
    assert (data_dir / "vlille" / "vehicle_types.json").exists()
