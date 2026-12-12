# =================================================================
# =                  Author: Brad Heffernan                       =
# =================================================================
"""Application setup: style, colours and the app menu actions."""

import os

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from . import VERSION, desktop, system  # noqa: E402
from .window import Window  # noqa: E402

HERE = os.path.dirname(os.path.realpath(__file__))


class WelcomeApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id=system.APP_ID,
                         flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        GLib.set_application_name("HefftorLinux Welcome")
        # Window class / app id, so docks and WM rules can find the window.
        GLib.set_prgname(system.APP_ID)
        self.window = None

    def do_startup(self):
        Adw.Application.do_startup(self)
        style = Adw.StyleManager.get_default()
        # GNOME tells us the user's light/dark choice. The window manager
        # editions are themed dark and have no portal to ask, so go dark there.
        if desktop.detect() != desktop.GNOME:
            style.set_color_scheme(Adw.ColorScheme.PREFER_DARK)

        css = Gtk.CssProvider()
        css.load_from_path(os.path.join(HERE, "style.css"))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        self.add_simple("quit", lambda *_: self.quit(), ["<Ctrl>q", "<Ctrl>w"])
        self.add_simple("about", self.on_about)
        autostart = Gio.SimpleAction.new_stateful(
            "autostart", None, GLib.Variant.new_boolean(system.load_autostart()))
        autostart.connect("change-state", self.on_autostart)
        self.add_action(autostart)

    def add_simple(self, name, callback, accels=None):
        action = Gio.SimpleAction.new(name, None)
        action.connect("activate", callback)
        self.add_action(action)
        if accels:
            self.set_accels_for_action("app." + name, accels)

    def do_activate(self):
        if not self.window:
            self.window = Window(self)
        self.window.present()

    def on_autostart(self, action, value):
        action.set_state(value)
        try:
            system.save_autostart(value.get_boolean())
        except OSError as e:
            self.window.toast("Couldn't save the setting: %s" % e.strerror)

    def on_about(self, *_):
        kwargs = dict(application_name="HefftorLinux Welcome", application_icon="hefftorlinux",
                      developer_name="Brad Heffernan", version=VERSION,
                      website="https://hefftorlinux.com",
                      issue_url="https://github.com/BradHeff/hefftor-welcome-app/issues",
                      license_type=Gtk.License.CUSTOM,
                      license="Creative Commons Attribution-NonCommercial-ShareAlike 4.0")
        if hasattr(Adw, "AboutDialog"):
            Adw.AboutDialog(**kwargs).present(self.window)
        else:
            Adw.AboutWindow(transient_for=self.window, **kwargs).present()


def main(argv):
    return WelcomeApp().run(argv)
