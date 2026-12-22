# =================================================================
# =                  Author: Brad Heffernan                       =
# =================================================================
"""System helpers: live session, packages, launching programs, settings."""

import getpass
import pwd
import os
import shutil
import subprocess

from gi.repository import Gio, GLib

APP_ID = "com.hefftorlinux.Welcome"
SHARE_DIR = os.environ.get("HEFFTOR_WELCOME_SHARE", "/usr/share/hefftor-welcome-app")
IMAGES_DIR = os.path.join(SHARE_DIR, "images")
INSTALLER = "/usr/local/bin/hefftor-installer"

HOME = os.path.expanduser("~")
CONFIG_DIR = os.path.join(HOME, ".config", "hefftor-welcome-app")
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.conf")
SKEL_SETTINGS = "/etc/skel/.config/hefftor-welcome-app/settings.conf"
AUTOSTART_FILE = os.path.join(HOME, ".config", "autostart", "hefftor-welcome-app.desktop")
DESKTOP_FILE = "/usr/share/applications/hefftor-welcome-app.desktop"


def username():
    return getpass.getuser()


def display_name():
    """The account's full name (GECOS), else the login name capitalised."""
    try:
        full = pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0].strip()
    except (KeyError, OSError):
        full = ""
    return full or username().capitalize()


def is_live():
    """True on the live ISO (archiso mounts /run/archiso)."""
    if os.environ.get("HEFFTOR_WELCOME_LIVE") in ("0", "1"):
        return os.environ["HEFFTOR_WELCOME_LIVE"] == "1"
    return os.path.isdir("/run/archiso") or username() == "liveuser"


def have(program):
    """True if program (a name or an absolute path) can be run."""
    if os.path.isabs(program):
        return os.access(program, os.X_OK)
    return shutil.which(program) is not None


def launch(argv):
    """Start a program detached from the app. Returns False if it can't start."""
    if not argv or not have(argv[0]):
        return False
    try:
        subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        return True
    except OSError:
        return False


def open_uri(uri, parent=None):
    """Open a link in the default browser."""
    try:
        Gio.AppInfo.launch_default_for_uri(uri, None)
        return True
    except GLib.Error:
        return launch(["xdg-open", uri])


# ---------------------------------------------------------------- terminal
# Terminal programs in order of preference, with their command argument syntax.
TERMINALS = {
    "ptyxis": ["--"],
    "kgx": ["--"],
    "gnome-terminal": ["--"],
    "xfce4-terminal": ["-x"],
    "konsole": ["-e"],
    "alacritty": ["-e"],
    "kitty": [],
    "urxvt": ["-e"],
    "xterm": ["-e"],
}


def run_in_terminal(argv):
    """Run argv in a terminal that displays errors and waits for Enter."""
    script = """
"$@"
status=$?
if [ "$status" -ne 0 ]; then
    printf '\\nCommand failed (exit status %s). Review the output above.\\n' "$status"
fi
printf '\\nPress Enter to close this window '
IFS= read -r reply
exit "$status"
"""
    term = os.environ.get("TERMINAL")
    candidates = [term, *TERMINALS] if term else TERMINALS
    for prog in candidates:
        args = TERMINALS.get(os.path.basename(prog), ["-e"])
        if launch([prog, *args, "sh", "-c", script, "sh", *argv]):
            return True
    return False


# ---------------------------------------------------------------- packages
def installed_packages():
    """Names of installed packages, or None if the local query fails."""
    try:
        out = subprocess.run(["pacman", "-Qq"], check=True, capture_output=True,
                             text=True, timeout=2)
        return set(out.stdout.split())
    except (OSError, subprocess.SubprocessError):
        return None


def run_package_transaction(packages=()):
    """Refresh and upgrade together, with an interactive transaction review."""
    argv = ["sudo", "pacman", "-Syu"]
    if packages:
        argv.extend(["--needed", "--", *packages])
    return run_in_terminal(argv)


# ---------------------------------------------------------------- settings
def load_autostart():
    path = SETTINGS_FILE if os.path.isfile(SETTINGS_FILE) else SKEL_SETTINGS
    try:
        with open(path) as f:
            for line in f:
                key, _, value = line.strip().partition("=")
                if key.strip() == "autostart":
                    return value.strip().lower() == "true"
    except OSError:
        pass
    return True


def save_autostart(state):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(SETTINGS_FILE, "w") as f:
        f.write("autostart={}\n".format("True" if state else "False"))
    if state:
        if not os.path.isfile(AUTOSTART_FILE) and os.path.isfile(DESKTOP_FILE):
            os.makedirs(os.path.dirname(AUTOSTART_FILE), exist_ok=True)
            shutil.copy(DESKTOP_FILE, AUTOSTART_FILE)
    elif os.path.isfile(AUTOSTART_FILE):
        os.unlink(AUTOSTART_FILE)
