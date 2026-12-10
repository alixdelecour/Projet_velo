import pytest

from projet_velo import config
from projet_velo.errors import ConfigError


def test_load_config_merges_defaults_and_custom_values(monkeypatch, tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("network:\n  name: Test Network\n", encoding="utf-8")
    monkeypatch.setattr(config, "CONFIG_PATH", path)

    loaded = config.load_config()

    assert loaded["network"]["name"] == "Test Network"
    assert loaded["alerts"]["low_bikes"] == config.DEFAULTS["alerts"]["low_bikes"]


def test_load_config_rejects_missing_and_invalid_values(monkeypatch, tmp_path):
    path = tmp_path / "missing.yaml"
    monkeypatch.setattr(config, "CONFIG_PATH", path)
    with pytest.raises(ConfigError, match="introuvable"):
        config.load_config()

    path.write_text("collect:\n  interval_seconds: 10\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="collect.interval_seconds"):
        config.load_config()


def test_resolve_prefers_cli_value():
    assert config.resolve(None, 120) == 120
    assert config.resolve(60, 120) == 60
