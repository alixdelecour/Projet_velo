import sys

from projet_velo import cli


def test_main_dispatches_history_command(monkeypatch):
    calls = []
    monkeypatch.setattr(sys, "argv", ["velo", "history"])
    monkeypatch.setattr(cli, "configurer_journalisation", lambda: None)
    monkeypatch.setattr(cli.history, "run", lambda args: calls.append(args))

    cli.main()

    assert len(calls) == 1
