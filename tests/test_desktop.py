"""Run with: python3 -m pytest tests (needs python-gobject)."""
import os
import sys
import textwrap

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "usr", "lib", "hefftor-welcome-app"))

from welcome import desktop  # noqa: E402


def test_detect_from_environment(monkeypatch):
    monkeypatch.delenv("HEFFTOR_WELCOME_DESKTOP", raising=False)
    monkeypatch.delenv("HYPRLAND_INSTANCE_SIGNATURE", raising=False)
    for value, expected in (("GNOME", "gnome"), ("ubuntu:GNOME", "gnome"), ("XFCE", "xfce"),
                            ("bspwm", "bspwm"), ("herbstluftwm", "herbstluftwm")):
        monkeypatch.setenv("XDG_CURRENT_DESKTOP", value)
        assert desktop.detect() == expected


def test_detect_hyprland(monkeypatch):
    monkeypatch.delenv("HEFFTOR_WELCOME_DESKTOP", raising=False)
    monkeypatch.delenv("HYPRLAND_INSTANCE_SIGNATURE", raising=False)
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "Hyprland")
    assert desktop.detect() == "hyprland"
    # The compositor's own variable wins even when XDG_CURRENT_DESKTOP is unset.
    monkeypatch.delenv("XDG_CURRENT_DESKTOP", raising=False)
    monkeypatch.setenv("HYPRLAND_INSTANCE_SIGNATURE", "abc_123")
    assert desktop.detect() == "hyprland"


def test_hyprland_profile(monkeypatch):
    monkeypatch.setattr(desktop.system, "have", lambda prog: True)
    p = desktop.profile("hyprland")
    assert p.is_wm and p.name == "Hyprland"
    titles = [t.title for t in p.tools]
    assert titles[0] == "Hefftor Remix"
    assert "Login screen" not in titles
    assert [s for s, _ in p.shortcuts()] == ["Apps", "Shell", "Windows", "Workspaces"]
    power = [t for t in p.tools if t.title == "Power menu"][0]
    assert power.argv == ["qs", "-c", "hefftor", "ipc", "call", "power", "toggle"]


def test_remix_offered_on_tiling_editions(monkeypatch):
    monkeypatch.setattr(desktop.system, "have", lambda prog: True)
    for key in ("bspwm", "herbstluftwm"):
        assert "Hefftor Remix" in [t.title for t in desktop.profile(key).tools]
    for key in ("gnome", "xfce", "plasma"):
        assert "Hefftor Remix" not in [t.title for t in desktop.profile(key).tools]
    monkeypatch.setattr(desktop.system, "have", lambda prog: prog != "hefftor-remix")
    assert "Hefftor Remix" not in [t.title for t in desktop.profile("bspwm").tools]


def test_detect_plasma(monkeypatch):
    monkeypatch.delenv("HEFFTOR_WELCOME_DESKTOP", raising=False)
    monkeypatch.delenv("HYPRLAND_INSTANCE_SIGNATURE", raising=False)
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "KDE")
    monkeypatch.setattr(desktop, "hyprkwin_enabled", lambda: False)
    assert desktop.detect() == "plasma"
    monkeypatch.setattr(desktop, "hyprkwin_enabled", lambda: True)
    assert desktop.detect() == "plasma-tiling"
    assert desktop.profile("plasma-tiling").shortcuts()[0][0] == "Apps"


def test_parse_sxhkd(tmp_path):
    rc = tmp_path / "sxhkdrc"
    rc.write_text(textwrap.dedent("""\
        #################################################################
        # SUPER + FUNCTION KEYS
        #################################################################

        # Web browser
        super + F1
        \tfirefox

        super + F2
        \tno comment so skipped

        #urxvt
        super + Return
        \turxvt
        """))
    sections = desktop.parse_sxhkd(str(rc))
    assert sections == [("Super + Function Keys",
                         [("Super + F1", "Web browser"), ("Super + Enter", "urxvt")])]


def test_parse_hlwm(tmp_path):
    rc = tmp_path / "autostart"
    rc.write_text("# open a terminal\nhc keybind $Mod-Return spawn alacritty\n")
    assert desktop.parse_hlwm(str(rc)) == [("Shortcuts", [("Super + Enter", "open a terminal")])]


def test_profiles_have_names():
    for key in ("gnome", "xfce", "bspwm", "herbstluftwm", "plasma", "plasma-tiling", "hyprland",
                "other"):
        p = desktop.profile(key)
        assert p.name and p.tagline


def test_display_name_prefers_full_name(monkeypatch):
    import pwd
    from welcome import system

    class Pw:
        pw_gecos = ""
    monkeypatch.setattr(pwd, "getpwuid", lambda uid: Pw)
    monkeypatch.setattr(system, "username", lambda: "biostest")
    assert system.display_name() == "Biostest"
    Pw.pw_gecos = "Bios Tester,,,"
    assert system.display_name() == "Bios Tester"


def test_hlwm_reads_sxhkd_and_autostart(tmp_path, monkeypatch):
    cfg = tmp_path / ".config" / "herbstluftwm"
    (cfg / "sxhkd").mkdir(parents=True)
    (cfg / "sxhkd" / "sxhkdrc").write_text(textwrap.dedent("""\
        #Screenshot menu
        super + c
            hefftor-capture-menu
        """))
    (cfg / "autostart").write_text(textwrap.dedent("""\
        # Close the window
        hc keybind $Mod-q close
        """))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(desktop, "HLWM_SXHKD_FILES", [str(cfg / "sxhkd" / "sxhkdrc")])
    monkeypatch.setattr(desktop, "HLWM_FILES", [str(cfg / "autostart")])
    keys = [k for _, items in desktop.Profile(desktop.HLWM, "herbstluftwm", "", True).shortcuts() for k, _ in items]
    assert "Super + C" in keys and "Super + Q" in keys
