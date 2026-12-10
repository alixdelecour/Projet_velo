import pytest

from projet_velo import config as module_configuration
from projet_velo.errors import ConfigError


def test_load_config_merges_defaults_and_custom_values(monkeypatch, tmp_path):
    chemin = tmp_path / "config.yaml"
    chemin.write_text("network:\n  name: Test Network\n", encoding="utf-8")
    monkeypatch.setattr(module_configuration, "CONFIG_PATH", chemin)

    configuration_chargee = module_configuration.load_config()

    assert configuration_chargee["network"]["name"] == "Test Network"
    assert configuration_chargee["alerts"]["low_bikes"] == (
        module_configuration.DEFAULTS["alerts"]["low_bikes"]
    )


def test_load_config_rejects_missing_and_invalid_values(monkeypatch, tmp_path):
    chemin = tmp_path / "missing.yaml"
    monkeypatch.setattr(module_configuration, "CONFIG_PATH", chemin)
    with pytest.raises(ConfigError, match="introuvable"):
        module_configuration.load_config()

    chemin.write_text("collect:\n  interval_seconds: 10\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="collect.interval_seconds"):
        module_configuration.load_config()


def test_resolve_prefers_cli_value():
    assert module_configuration.resolve(None, 120) == 120
    assert module_configuration.resolve(60, 120) == 60
