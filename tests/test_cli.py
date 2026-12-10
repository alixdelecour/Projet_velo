import sys

from projet_velo import cli


def test_main_dispatches_history_command(monkeypatch):
    appels = []
    monkeypatch.setattr(sys, "argv", ["velo", "history"])
    monkeypatch.setattr(cli, "configurer_journalisation", lambda: None)
    monkeypatch.setattr(cli.history, "run", lambda arguments: appels.append(arguments))

    cli.main()

    assert len(appels) == 1
