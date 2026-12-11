#!/usr/bin/env python3
# =================================================================
# =                  Author: Brad Heffernan                       =
# =================================================================
"""HefftorLinux Welcome App.

Pages: Installer (live ISO) or Welcome (installed system), Applications,
Social and Support. Plain Python and GTK 3, so it runs on any Python 3.
"""

import os
import sys
import threading

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import Functions as fn  # noqa: E402

TITLE = "HefftorLinux Welcome App"


def image(name, size):
    """An image from the app's image folder, scaled to size x size."""
    for path in (os.path.join(fn.images_dir, name),
                 os.path.join(fn.images_dir, "Tools", name + ".png"),
                 os.path.join(fn.images_dir, "Social", name + ".png"),
                 os.path.join(fn.images_dir, name + ".png")):
        if os.path.isfile(path):
            try:
                pb = GdkPixbuf.Pixbuf.new_from_file_at_size(path, size, size)
                return Gtk.Image.new_from_pixbuf(pb)
            except GLib.Error:
                break
    return Gtk.Image.new_from_icon_name("image-missing", Gtk.IconSize.DIALOG)


def tile(img, text, tooltip, callback, *args):
    """A clickable picture with a caption."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    box.pack_start(img, False, False, 0)
    label = Gtk.Label()
    label.set_markup(text)
    label.set_justify(Gtk.Justification.CENTER)
    box.pack_start(label, False, False, 0)
    ev = Gtk.EventBox()
    ev.add(box)
    ev.set_tooltip_text(tooltip)
    ev.connect("button-press-event", lambda w, e: callback(*args))
    ev.connect("realize", lambda w: w.get_window().set_cursor(
        Gdk.Cursor.new_from_name(w.get_display(), "pointer")))
    return ev


def flowbox(name=None):
    fb = Gtk.FlowBox()
    fb.set_valign(Gtk.Align.START)
    fb.set_max_children_per_line(6)
    fb.set_selection_mode(Gtk.SelectionMode.NONE)
    fb.set_homogeneous(True)
    if name:
        fb.set_name(name)
    return fb


class Main(Gtk.Window):
    def __init__(self):
        super().__init__(title=TITLE)
        self.set_border_width(10)
        self.set_default_size(860, 560)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_icon_name("hefftorlinux")
        self.connect("delete-event", Gtk.main_quit)

        css = os.path.join(fn.base_dir, "main.css")
        if os.path.isfile(css):
            provider = Gtk.CssProvider()
            provider.load_from_path(css)
            Gtk.StyleContext.add_provider_for_screen(
                Gdk.Screen.get_default(), provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        self.live = fn.is_live()

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.add(vbox)

        # Header: logo and title
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        header.pack_start(image("hefftorlinux-logo.png", 150), False, False, 0)
        title = Gtk.Label(xalign=0)
        title.set_markup("<big>Welcome to </big><span size='xx-large'><b>HefftorLinux</b></span>")
        header.pack_start(title, False, False, 0)
        vbox.pack_start(header, False, False, 0)

        # In-app notification bar
        self.revealer = Gtk.Revealer()
        self.note = Gtk.Label()
        self.note.set_line_wrap(True)
        self.revealer.add(self.note)
        vbox.pack_start(self.revealer, False, False, 0)

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        switcher = Gtk.StackSwitcher(stack=self.stack)
        switcher.set_halign(Gtk.Align.CENTER)
        vbox.pack_start(switcher, False, False, 0)
        vbox.pack_start(self.stack, True, True, 0)

        if self.live:
            self.stack.add_titled(self.installer_page(), "installer", "Installer")
        else:
            self.stack.add_titled(self.welcome_page(), "welcome", "Welcome")
        self.stack.add_titled(self.apps_page(), "apps", "Applications")
        self.stack.add_titled(self.links_page(fn.SOCIAL, "images/Social"), "social", "Social")
        self.stack.add_titled(self.links_page(fn.SUPPORT, "images"), "support", "Support")

        vbox.pack_end(self.footer(), False, False, 0)

        threading.Thread(target=self.check_internet, daemon=True).start()

    # ------------------------------------------------------------ pages
    def installer_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        page.set_name("news")
        intro = Gtk.Label()
        intro.set_line_wrap(True)
        intro.set_justify(Gtk.Justification.CENTER)
        intro.set_markup(
            "Thanks for trying HefftorLinux. When you're ready, start the installer below.\n"
            "<b>Basic</b> installs the full HefftorLinux desktop. <b>Expert</b> also lets you "
            "pick extra browsers, office suites and software.\n"
            "You can tidy up your disks with GParted first if you need to.")
        page.pack_start(intro, False, False, 0)

        fb = flowbox("installer")
        fb.set_max_children_per_line(3)
        fb.add(tile(image("calamares", 96), "<b>Install HefftorLinux</b>\nBasic",
                    "Start the Calamares installer (basic)", self.run_installer, "basic"))
        fb.add(tile(image("calamares", 96), "<b>Install HefftorLinux</b>\nExpert",
                    "Start the Calamares installer (expert)", self.run_installer, "expert"))
        fb.add(tile(image("partition", 96), "<b>Partitioning Tool</b>\nGParted",
                    "Run GParted", self.run_gparted))
        page.pack_start(fb, False, False, 0)
        return page

    def welcome_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        page.set_name("news")
        label = Gtk.Label()
        label.set_line_wrap(True)
        label.set_justify(Gtk.Justification.CENTER)
        label.set_markup(
            "<big><b>Welcome to your new HefftorLinux system</b></big>\n\n"
            "Use the <b>Applications</b> page to add popular software with one click, "
            "and <b>Social</b> to keep up with HefftorLinux news or ask for help.\n\n"
            "We appreciate your feedback and your support.\nLearn, have fun and enjoy.\n\n"
            "Brad Heffernan")
        page.pack_start(label, False, False, 0)
        if os.path.exists("/usr/local/bin/hefftor-skel-gui"):
            btn = Gtk.Button(label="Run Hefftor Skel GUI")
            btn.set_halign(Gtk.Align.CENTER)
            btn.set_tooltip_text("Restore the default HefftorLinux settings into your home folder")
            btn.connect("clicked", lambda w: fn.launch(["/usr/local/bin/hefftor-skel-gui"]))
            page.pack_start(btn, False, False, 0)
        return page

    def apps_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.search = Gtk.SearchEntry()
        self.search.set_placeholder_text("Search applications")
        self.search.connect("search-changed", lambda w: self.apps.invalidate_filter())
        self.category = Gtk.ComboBoxText()
        self.category.append_text("All")
        for cat in sorted({a["cat"] for a in fn.APPS}):
            self.category.append_text(cat)
        self.category.set_active(0)
        self.category.connect("changed", lambda w: self.apps.invalidate_filter())
        bar.pack_start(self.search, True, True, 0)
        bar.pack_start(self.category, False, False, 0)
        page.pack_start(bar, False, False, 0)

        if self.live:
            notice = Gtk.Label()
            notice.set_markup("<span foreground='orange'>You're on the live system. Applications "
                              "can be installed after HefftorLinux is installed.</span>")
            page.pack_start(notice, False, False, 0)

        self.progress = Gtk.ProgressBar()
        self.progress.set_no_show_all(True)
        page.pack_start(self.progress, False, False, 0)

        self.apps = flowbox()
        for app in fn.APPS:
            t = tile(image(app["image"], 64), app["name"], "Install " + app["name"],
                     self.on_install, app)
            t.app = app
            self.apps.add(t)
        self.apps.set_filter_func(self.filter_app)
        scroll = Gtk.ScrolledWindow()
        scroll.add(self.apps)
        page.pack_start(scroll, True, True, 0)
        return page

    def links_page(self, entries, folder):
        fb = flowbox()
        for e in entries:
            label = e.get("label", "Visit " + e["name"])
            fb.add(tile(image(e["image"], 64), e["name"], label, fn.open_link, e["link"]))
        scroll = Gtk.ScrolledWindow()
        scroll.add(fb)
        return scroll

    def footer(self):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        if self.live:
            user = Gtk.Label()
            user.set_markup("<b>User:</b> liveuser  |  <b>Pass:</b> <i>No Password</i>")
            box.pack_start(user, False, False, 0)
        check = Gtk.CheckButton(label="Autostart")
        check.set_active(fn.load_autostart())
        check.connect("toggled", lambda w: fn.save_autostart(w.get_active()))
        box.pack_end(check, False, False, 0)
        return box

    # ------------------------------------------------------------ actions
    def notify(self, markup, seconds=6):
        self.note.set_markup(markup)
        self.revealer.set_reveal_child(True)
        GLib.timeout_add_seconds(seconds, lambda: self.revealer.set_reveal_child(False))

    def check_internet(self):
        if not fn.is_connected():
            GLib.idle_add(self.notify,
                          "<span foreground='orange'><b><i>Not connected to the internet.</i></b> "
                          "The installer will not download additional software.</span>", 15)

    def run_installer(self, mode):
        if not fn.launch([fn.INSTALLER, mode]):
            fn.message_box(self, "Could not start the installer",
                           "{} was not found.".format(fn.INSTALLER), Gtk.MessageType.ERROR)
            return
        # Get out of the way: the welcome window would float over Calamares.
        self.notify("<span foreground='green'>Starting the installer...</span>")
        GLib.timeout_add_seconds(2, Gtk.main_quit)

    def run_gparted(self):
        fn.launch(["pkexec", "/usr/bin/gparted"])

    def filter_app(self, child):
        app = child.get_child().app
        cat = self.category.get_active_text()
        text = self.search.get_text().strip().lower()
        if cat and cat != "All" and app["cat"] != cat:
            return False
        return not text or text in app["name"].lower() or text in app["cat"].lower()

    def on_install(self, app):
        if self.live:
            self.notify("<span foreground='orange'>Install HefftorLinux first, then add "
                        "applications from here.</span>")
            return
        if getattr(self, "installing", False):
            self.notify("<span foreground='orange'>Please wait for the current install to finish.</span>")
            return
        if fn.is_installed(app["install"]):
            self.notify("<span foreground='green'>{} is already installed.</span>".format(app["name"]))
            return
        self.installing = True
        self.progress.show()
        self.progress.set_text("Installing " + app["name"])
        self.progress.set_show_text(True)
        self.pulse = GLib.timeout_add(120, lambda: self.progress.pulse() or True)

        def done(ok, output):
            self.installing = False
            GLib.source_remove(self.pulse)
            self.progress.hide()
            if ok:
                self.notify("<span foreground='green'>{} installed.</span>".format(app["name"]))
            else:
                fn.message_box(self, "Could not install " + app["name"],
                               GLib.markup_escape_text(output[-1500:]), Gtk.MessageType.ERROR)

        fn.install_packages(app["install"], done)


def main():
    win = Main()
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
