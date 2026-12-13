# =================================================================
# =                  Author: Brad Heffernan                       =
# =================================================================
"""System helpers: live session, packages, launching programs, settings.

Nothing here blocks the GTK main loop for long. Package installs run as
an async Gio.Subprocess and report back through callbacks.
"""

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
PACMAN_LOCK = "/var/lib/pacman/db.lck"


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
# (program, arguments that come before the command)
TERMINALS = [
    ("ptyxis", ["--"]),
    ("kgx", ["--"]),
    ("gnome-terminal", ["--"]),
    ("xfce4-terminal", ["-x"]),
    ("alacritty", ["-e"]),
    ("kitty", []),
    ("xterm", ["-e"]),
]


def run_in_terminal(shell_command):
    """Run a shell command in a terminal window that waits for Enter at the end."""
    script = shell_command + '; echo; read -r -p "Press Enter to close this window" _'
    term = os.environ.get("TERMINAL")
    candidates = ([(term, ["-e"])] if term else []) + TERMINALS
    for prog, args in candidates:
        if prog and have(prog):
            return launch([prog, *args, "sh", "-c", script])
    return False


# ---------------------------------------------------------------- packages
def installed_packages():
    """Names of every installed package (empty when pacman is missing)."""
    try:
        out = subprocess.run(["pacman", "-Qq"], capture_output=True, text=True, timeout=20)
        return set(out.stdout.split())
    except (OSError, subprocess.SubprocessError):
        return set()


def pacman_busy():
    return os.path.exists(PACMAN_LOCK)


class PackageInstall:
    """Install packages with pkexec pacman, without blocking the UI.

    on_line(text) gets each line pacman prints; on_done(ok, message) runs
    once at the end. Both run on the GTK main loop.
    """

    def __init__(self, packages, on_line, on_done):
        self.packages = list(packages)
        self.on_line = on_line
        self.on_done = on_done
        self.tail = []

    def start(self):
        if pacman_busy():
            self.on_done(False, "Another program is installing software right now. "
                                "Try again when it has finished.")
            return
        argv = ["pkexec", "pacman", "-S", "--needed", "--noconfirm", *self.packages]
        try:
            self.proc = Gio.Subprocess.new(
                argv, Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE)
        except GLib.Error as e:
            self.on_done(False, e.message)
            return
        self.stream = Gio.DataInputStream.new(self.proc.get_stdout_pipe())
        self.stream.read_line_async(GLib.PRIORITY_DEFAULT, None, self._on_line)

    def _on_line(self, stream, result):
        try:
            line, _ = stream.read_line_finish_utf8(result)
        except GLib.Error:
            line = None
        if line is None:
            self.proc.wait_check_async(None, self._on_exit)
            return
        line = line.strip()
        if line:
            self.tail = (self.tail + [line])[-25:]
            self.on_line(line)
        stream.read_line_async(GLib.PRIORITY_DEFAULT, None, self._on_line)

    def _on_exit(self, proc, result):
        try:
            proc.wait_check_finish(result)
        except GLib.Error:
            pass
        code = proc.get_exit_status() if proc.get_if_exited() else -1
        if code == 0:
            self.on_done(True, "")
        elif code in (126, 127):
            # pkexec: the password dialog was dismissed or not authorised
            self.on_done(False, "cancelled")
        else:
            self.on_done(False, "\n".join(self.tail) or "pacman exited with code %d" % code)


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
