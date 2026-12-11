# =================================================================
# =                  Author: Brad Heffernan                       =
# =================================================================
"""Helpers shared by the HefftorLinux Welcome App."""

import getpass
import os
import shutil
import socket
import subprocess
import threading

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

base_dir = os.path.dirname(os.path.realpath(__file__))
share_dir = "/usr/share/hefftor-welcome-app"
images_dir = os.path.join(share_dir, "images")

username = getpass.getuser()
home = os.path.expanduser("~")

config_dir = os.path.join(home, ".config", "hefftor-welcome-app")
settings_file = os.path.join(config_dir, "settings.conf")
skel_settings = "/etc/skel/.config/hefftor-welcome-app/settings.conf"
autostart_file = os.path.join(home, ".config", "autostart", "hefftor-welcome-app.desktop")
desktop_file = "/usr/share/applications/hefftor-welcome-app.desktop"

INSTALLER = "/usr/local/bin/hefftor-installer"

# Applications offered on the Applications page. Every name in "install" must
# exist in the official Arch repositories (or the HefftorLinux repos).
APPS = [
    {"name": "Discord", "install": ["discord"], "image": "discord", "cat": "Internet"},
    {"name": "Filezilla", "install": ["filezilla"], "image": "filezilla", "cat": "Internet"},
    {"name": "Firefox", "install": ["firefox"], "image": "firefox", "cat": "Internet"},
    {"name": "Spotify", "install": ["spotify-launcher"], "image": "spotify", "cat": "Internet"},
    {"name": "Telegram", "install": ["telegram-desktop"], "image": "telegram", "cat": "Internet"},
    {"name": "Thunderbird", "install": ["thunderbird"], "image": "thunderbird", "cat": "Internet"},
    {"name": "Gimp", "install": ["gimp", "gimp-plugin-gmic"], "image": "gimp", "cat": "Graphics"},
    {"name": "LibreOffice Fresh", "install": ["libreoffice-fresh"], "image": "libreoffiice", "cat": "Office"},
    {"name": "MPV Player", "install": ["mpv"], "image": "mpv", "cat": "Video"},
    {"name": "SMPlayer", "install": ["smplayer"], "image": "smplayer", "cat": "Video"},
    {"name": "VSCode", "install": ["code"], "image": "code", "cat": "Development"},
    {"name": "Plank", "install": ["plank"], "image": "plank", "cat": "Utilities"},
    {"name": "Timeshift", "install": ["timeshift"], "image": "timeshift", "cat": "Utilities"},
    {"name": "Winetricks", "install": ["winetricks"], "image": "winetricks", "cat": "Utilities"},
    {"name": "Lutris", "install": ["lutris"], "image": "lutris", "cat": "Games"},
    {"name": "Steam", "install": ["steam"], "image": "steam", "cat": "Games"},
    {"name": "SuperTux", "install": ["supertux"], "image": "supertux", "cat": "Games"},
    {"name": "SuperTuxKart", "install": ["supertuxkart"], "image": "supertuxcart", "cat": "Games"},
]

SOCIAL = [
    {"name": "Discord", "image": "discord", "link": "https://discord.gg/SZd4yng"},
    {"name": "Facebook", "image": "facebook", "link": "https://www.facebook.com/hefftorlinux"},
    {"name": "Github", "image": "Octocat", "link": "https://github.com/BradHeff"},
    {"name": "Instagram", "image": "instagram", "link": "https://www.instagram.com/hefftorlinux/"},
    {"name": "LinkedIn", "image": "linkedin", "link": "https://www.linkedin.com/company/hefftorlinux"},
    {"name": "Mastodon", "image": "mastodon", "link": "https://mastodon.online/@hefftorlinux"},
    {"name": "Telegram", "image": "tg", "link": "https://t.me/hefftor_official"},
    {"name": "Twitch", "image": "twitch", "link": "https://www.twitch.tv/bradheffernan"},
    {"name": "Twitter", "image": "twitter", "link": "https://twitter.com/hefftor"},
    {"name": "Youtube", "image": "youtube", "link": "https://www.youtube.com/c/bradheffernan"},
]

SUPPORT = [
    {"name": "HefftorLinux", "image": "hefftorlinux", "link": "https://hefftorlinux.com",
     "label": "Visit HefftorLinux"},
    {"name": "Patreon", "image": "patreon", "link": "https://www.patreon.com/hefftor",
     "label": "Become a Patreon"},
    {"name": "Paypal", "image": "paypal", "link": "https://www.paypal.me/heffserver",
     "label": "Donate to HefftorLinux"},
]


def is_live():
    """True on the live ISO session (archiso mounts /run/archiso)."""
    return os.path.isdir("/run/archiso") or username == "liveuser"


def is_connected(host="archlinux.org", port=443, timeout=3):
    try:
        socket.create_connection((host, port), timeout=timeout).close()
        return True
    except OSError:
        return False


def launch(command):
    """Start a program detached from the welcome app."""
    try:
        subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        return True
    except OSError:
        return False


def open_link(link):
    launch(["xdg-open", link])


def is_installed(packages):
    return subprocess.run(["pacman", "-Qq", *packages], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode == 0


def install_packages(packages, done):
    """Install packages with pacman through pkexec in a thread.

    done(ok, output) runs on the GTK main loop when pacman finishes.
    """
    def worker():
        proc = subprocess.run(["pkexec", "pacman", "-S", "--needed", "--noconfirm", *packages],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        GLib.idle_add(done, proc.returncode == 0, proc.stdout)

    threading.Thread(target=worker, daemon=True).start()


# ---------------------------------------------------------------- settings
def load_autostart():
    path = settings_file if os.path.isfile(settings_file) else skel_settings
    try:
        with open(path) as f:
            for line in f:
                key, _, value = line.strip().partition("=")
                if key == "autostart":
                    return value.strip().lower() == "true"
    except OSError:
        pass
    return True


def save_autostart(state):
    os.makedirs(config_dir, exist_ok=True)
    with open(settings_file, "w") as f:
        f.write("autostart={}\n".format("True" if state else "False"))
    if state:
        if not os.path.isfile(autostart_file) and os.path.isfile(desktop_file):
            os.makedirs(os.path.dirname(autostart_file), exist_ok=True)
            shutil.copy(desktop_file, autostart_file)
    elif os.path.isfile(autostart_file):
        os.unlink(autostart_file)


def message_box(parent, title, message, kind=Gtk.MessageType.INFO):
    dialog = Gtk.MessageDialog(transient_for=parent, modal=True, message_type=kind,
                               buttons=Gtk.ButtonsType.OK, text=title)
    dialog.format_secondary_markup(message)
    dialog.run()
    dialog.destroy()
