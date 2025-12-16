"""CLI-level tests for core flows (add/list and duplicate checkoff messaging)."""

import sys
from habit_tracker.main import main


def run_cli(argv):
    """Helper to run the CLI entrypoint with a temporary argv."""
    old_argv = sys.argv[:]
    try:
        sys.argv = ["habit"] + argv
        main()
    finally:
        sys.argv = old_argv


def test_cli_add_and_list(tmp_path, capsys):
    """Adding a habit via CLI should make it appear in `list` output."""
    db = tmp_path / "h.db"
    run_cli(["--db", str(db), "add",
             "--name", "Hydrate",
             "--category", "health",
             "--period", "daily",
             "--duration", "8w"])
    run_cli(["--db", str(db), "list"])
    out = capsys.readouterr().out
    assert "Hydrate" in out
    assert "[daily]" in out


def test_cli_checkoff_duplicate_message(tmp_path, capsys):
    """Checking off twice in the same day shows a friendly, period-aware message."""
    db = tmp_path / "h.db"
    # add habit
    run_cli(["--db", str(db), "add",
             "--name", "Hydrate",
             "--category", "health",
             "--period", "daily",
             "--duration", "8w"])
    # check off now
    run_cli(["--db", str(db), "checkoff", "--name", "Hydrate"])
    # check off again in same day -> friendly message
    run_cli(["--db", str(db), "checkoff", "--name", "Hydrate"])
    out = capsys.readouterr().out.lower()
    assert "already checked off" in out
    assert "today" in out or "that day" in out
