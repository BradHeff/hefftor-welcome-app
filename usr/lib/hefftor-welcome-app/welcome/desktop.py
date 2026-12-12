# =================================================================
# =                  Author: Brad Heffernan                       =
# =================================================================
"""Work out which HefftorLinux edition is running and what it offers.

Each edition gets a Profile: a friendly name, the tools worth showing on
the Desktop page and a list of keyboard shortcuts. Tools only appear when
their program is installed, so one list can serve every edition.
"""

import os
import re
import subprocess
from dataclasses import dataclass, field

from . import system

GNOME, XFCE, BSPWM, HLWM, OTHER = "gnome", "xfce", "bspwm", "herbstluftwm", "other"


def detect():
    """Return GNOME, XFCE, BSPWM, HLWM or OTHER for the running session."""
    forced = os.environ.get("HEFFTOR_WELCOME_DESKTOP")
    if forced:
        return forced
    values = []
    for var in ("XDG_CURRENT_DESKTOP", "XDG_SESSION_DESKTOP", "DESKTOP_SESSION"):
        values += [v.strip().lower() for v in re.split(r"[:;]", os.environ.get(var, "")) if v.strip()]
    for value in values:
        for name in (HLWM, BSPWM, XFCE, GNOME):
            if name in value:
                return name
    # Plain window managers started from .xinitrc often set nothing at all.
    for name, proc in ((BSPWM, "bspwm"), (HLWM, "herbstluftwm"),
                       (XFCE, "xfce4-session"), (GNOME, "gnome-shell")):
        try:
            if subprocess.run(["pgrep", "-x", proc], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode == 0:
                return name
        except OSError:
            break
    return OTHER


@dataclass
class Tool:
    title: str
    subtitle: str
    icon: str
    argv: list

    @property
    def available(self):
        return system.have(self.argv[0])


@dataclass
class Profile:
    key: str
    name: str
    tagline: str
    is_wm: bool
    tools: list = field(default_factory=list)
    shortcut_hint: str = ""

    def shortcuts(self):
        """[(section, [(keys, description), ...]), ...]"""
        if self.key == BSPWM:
            return parse_sxhkd(find_first(SXHKD_FILES)) or WM_FALLBACK
        if self.key == HLWM:
            return parse_hlwm(find_first(HLWM_FILES)) or WM_FALLBACK
        if self.key == GNOME:
            return GNOME_SHORTCUTS
        if self.key == XFCE:
            return XFCE_SHORTCUTS
        return []


# Tools shared by every edition. Missing programs are hidden.
COMMON_TOOLS = [
    Tool("Restore default settings", "Copy HefftorLinux defaults back into your home folder",
         "edit-undo-symbolic", ["hefftor-skel-gui"]),
    Tool("Login screen", "Change the login screen background and theme",
         "avatar-default-symbolic", ["hefftor-sddm-gui"]),
    Tool("Snapshots", "Back up and roll back your system with Timeshift",
         "document-open-recent-symbolic", ["timeshift-launcher"]),
]

WM_TOOLS = [
    Tool("Lock screen", "Pick the image and effect for your lock screen",
         "system-lock-screen-symbolic", ["hefftor-betterlockscreen-gui"]),
    Tool("Bar style", "Switch between the polybar layouts",
         "view-continuous-symbolic", ["hefftor-polybar-switcher"]),
    Tool("Wallpaper", "Change your desktop wallpaper",
         "image-x-generic-symbolic", ["hefftor-twm-wallpaper-changer"]),
    Tool("Appearance", "GTK theme, icons, fonts and cursor",
         "applications-graphics-symbolic", ["lxappearance"]),
    Tool("Displays", "Screen resolution and layout",
         "video-display-symbolic", ["arandr"]),
    Tool("Power menu", "Log out, lock, restart or shut down",
         "system-shutdown-symbolic", ["hefflogout"]),
]

GNOME_TOOLS = [
    Tool("Settings", "Wi-Fi, displays, sound, users and more",
         "emblem-system-symbolic", ["gnome-control-center"]),
    Tool("Tweaks", "Fonts, themes, window buttons and startup apps",
         "preferences-other-symbolic", ["gnome-tweaks"]),
    Tool("Extensions", "Turn GNOME Shell extensions on and off",
         "application-x-addon-symbolic", ["extension-manager"]),
    Tool("Extensions", "Turn GNOME Shell extensions on and off",
         "application-x-addon-symbolic", ["gnome-extensions-app"]),
]

XFCE_TOOLS = [
    Tool("Settings Manager", "Every XFCE setting in one place",
         "emblem-system-symbolic", ["xfce4-settings-manager"]),
    Tool("Appearance", "Theme, icons and fonts",
         "applications-graphics-symbolic", ["xfce4-appearance-settings"]),
    Tool("Panel layouts", "Save and switch panel layouts",
         "view-continuous-symbolic", ["xfce4-panel-profiles"]),
    Tool("Power menu", "Log out, lock, restart or shut down",
         "system-shutdown-symbolic", ["hefflogout"]),
]


def profile(key=None):
    key = key or detect()
    if key == GNOME:
        tools, seen = [], set()
        for t in GNOME_TOOLS + COMMON_TOOLS:
            if t.title not in seen and t.available:
                seen.add(t.title)
                tools.append(t)
        return Profile(GNOME, "GNOME", "A clean, modern desktop that stays out of your way.",
                       False, tools, "Press Super to see your windows and search for apps.")
    if key == XFCE:
        return Profile(XFCE, "XFCE", "A light, familiar desktop that's easy to make your own.",
                       False, [t for t in XFCE_TOOLS + COMMON_TOOLS if t.available])
    if key in (BSPWM, HLWM):
        name = "bspwm" if key == BSPWM else "herbstluftwm"
        return Profile(key, name, "A fast tiling window manager driven by the keyboard.",
                       True, [t for t in WM_TOOLS + COMMON_TOOLS if t.available],
                       "Windows tile automatically. Super + Enter opens a terminal.")
    return Profile(OTHER, "HefftorLinux", "Arch Linux, ready to use.", False,
                   [t for t in COMMON_TOOLS if t.available])


# ---------------------------------------------------------------- shortcuts
SXHKD_FILES = ["~/.config/bspwm/sxhkd/sxhkdrc", "~/.config/sxhkd/sxhkdrc",
               "/etc/skel/.config/bspwm/sxhkd/sxhkdrc"]
HLWM_FILES = ["~/.config/herbstluftwm/autostart", "/etc/skel/.config/herbstluftwm/autostart"]


def find_first(paths):
    for p in paths:
        p = os.path.expanduser(p)
        if os.path.isfile(p):
            return p
    return None


def pretty_keys(keys):
    parts = [k.strip() for k in keys.split("+")]
    names = {"super": "Super", "alt": "Alt", "ctrl": "Ctrl", "shift": "Shift",
             "return": "Enter", "space": "Space", "escape": "Esc", "mod4": "Super",
             "mod1": "Alt", "control": "Ctrl", "print": "Print"}
    return " + ".join(names.get(p.lower(), p if len(p) > 1 else p.upper()) for p in parts if p)


def parse_sxhkd(path):
    """Read 'comment / key line / indented command' blocks from an sxhkdrc."""
    if not path:
        return []
    sections, current, items, comment = [], "Shortcuts", [], None
    try:
        lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    except OSError:
        return []
    for i, raw in enumerate(lines):
        line = raw.strip()
        if not line:
            comment = None
            continue
        if line.startswith("#"):
            text = line.strip("#").strip()
            if not text:
                continue
            # "#####\n# SECTION NAME\n#####" marks a heading
            prev = lines[i - 1].strip() if i else ""
            if prev.startswith("###") and text.isupper():
                if items:
                    sections.append((current, items))
                current, items, comment = text.title(), [], None
            else:
                comment = text
            continue
        if raw[:1] in (" ", "\t"):
            continue  # the command for the key line above
        if comment:
            items.append((pretty_keys(line), comment))
        comment = None
    if items:
        sections.append((current, items))
    return sections


def parse_hlwm(path):
    """Read 'hc keybind KEYS command' lines from a herbstluftwm autostart."""
    if not path:
        return []
    items, comment = [], None
    try:
        lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    except OSError:
        return []
    for raw in lines:
        line = raw.strip()
        if line.startswith("#"):
            comment = line.lstrip("#").strip() or comment
            continue
        m = re.match(r"hc\s+keybind\s+(\S+)\s+(.+)", line)
        if m:
            keys = m.group(1).replace("$Mod", "Super").replace("-", " + ")
            items.append((pretty_keys(keys), comment or m.group(2)))
        comment = None
    return [("Shortcuts", items)] if items else []


WM_FALLBACK = [("Essentials", [
    ("Super + Enter", "Open a terminal"),
    ("Super + D", "Drop-down scratchpad terminal"),
    ("Super + Q", "Close the focused window"),
    ("Super + 1 to 9", "Switch workspace"),
    ("Super + X", "Log out or shut down"),
])]

GNOME_SHORTCUTS = [
    ("Essentials", [
        ("Super", "Show your windows and search"),
        ("Super + A", "Show all applications"),
        ("Alt + Tab", "Switch between applications"),
        ("Super + Page Up / Page Down", "Move between workspaces"),
        ("Super + Up / Down", "Maximise or restore a window"),
        ("Super + Left / Right", "Snap a window to half of the screen"),
        ("Super + L", "Lock the screen"),
        ("Super + V", "Show notifications"),
        ("Print", "Take a screenshot"),
    ]),
]

XFCE_SHORTCUTS = [
    ("Essentials", [
        ("Super", "Open the applications menu"),
        ("Ctrl + Alt + T", "Open a terminal"),
        ("Alt + Tab", "Switch between windows"),
        ("Ctrl + Alt + Left / Right", "Move between workspaces"),
        ("Ctrl + Alt + L", "Lock the screen"),
        ("Print", "Take a screenshot"),
    ]),
]
