import os
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "usr", "lib", "hefftor-welcome-app"))

from welcome import system  # noqa: E402


@pytest.mark.parametrize("terminal, options", [
    ("urxvt", ["-e"]),
    ("xfce4-terminal", ["-x"]),
    ("kgx", ["--"]),
    ("konsole", ["-e"]),
    ("kitty", []),
])
def test_update_launches_in_shipped_terminal(monkeypatch, terminal, options):
    monkeypatch.delenv("TERMINAL", raising=False)
    launched = []

    def launch(argv):
        if argv[0] != terminal:
            return False
        launched.append(argv)
        return True

    monkeypatch.setattr(system, "launch", launch)
    assert system.run_package_transaction()
    assert launched[0][:len(options) + 3] == [terminal, *options, "sh", "-c"]
    assert launched[0][-3:] == ["sudo", "pacman", "-Syu"]


def test_terminal_keeps_update_failure_visible(monkeypatch):
    monkeypatch.setenv("TERMINAL", "/usr/bin/xfce4-terminal")
    launched = []
    monkeypatch.setattr(system, "launch", lambda argv: launched.append(argv) or True)
    assert system.run_in_terminal(["sh", "-c", "echo 'repo unavailable' >&2; exit 1"])
    assert launched[0][:2] == ["/usr/bin/xfce4-terminal", "-x"]

    result = subprocess.run(launched[0][2:], input="\n", capture_output=True, text=True)
    assert result.returncode == 1
    assert "repo unavailable" in result.stderr
    assert "Command failed (exit status 1)" in result.stdout
    assert "Press Enter to close this window" in result.stdout


def test_install_proposes_full_interactive_transaction(monkeypatch):
    launched = []
    monkeypatch.setattr(system, "run_in_terminal", lambda argv: launched.append(argv) or True)
    assert system.run_package_transaction(["gimp", "core/some-dependency"])
    assert launched == [["sudo", "pacman", "-Syu", "--needed", "--", "gimp",
                         "core/some-dependency"]]


def test_failed_package_query_has_no_installed_result(monkeypatch, tmp_path):
    pacman = tmp_path / "pacman"
    pacman.write_text("#!/bin/sh\necho firefox\nexit 1\n")
    pacman.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    assert system.installed_packages() is None
