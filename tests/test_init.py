from unittest.mock import Mock

from projet_velo import gbfs


def test_init_uses_mocked_responses_and_writes_data(monkeypatch, tmp_path):
    configuration_locale = {
        "data": {"folder": str(tmp_path / "data")},
        "network": {"gbfs_url": "https://example.test/gbfs.json"},
    }
    monkeypatch.setattr(gbfs, "write_default_config", lambda force: True)
    monkeypatch.setattr(gbfs, "load_config", lambda: configuration_locale)
    monkeypatch.setattr(gbfs, "telecharger_flux", lambda nom: {"feed": nom})
    reponse = Mock()
    reponse.json.return_value = {"manifest": "fixture"}
    monkeypatch.setattr(gbfs.requests, "get", lambda *arguments, **options: reponse)

    gbfs.init(force=True)

    dossier_donnees = tmp_path / "data"
    assert (dossier_donnees / "gbfs.json").exists()
    assert (dossier_donnees / "vlille" / "station_information.json").exists()
    assert (dossier_donnees / "vlille" / "system_information.json").exists()
    assert (dossier_donnees / "vlille" / "vehicle_types.json").exists()
