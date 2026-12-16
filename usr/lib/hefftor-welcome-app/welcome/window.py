# =================================================================
# =                  Author: Brad Heffernan                       =
# =================================================================
"""The main window: a sidebar with Home, Desktop, Software and Community."""

import os

from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango

from . import catalog, desktop, system


# ---------------------------------------------------------------- helpers
# HefftorLinux ships the Tela icon themes. They have icons for apps that
# aren't installed yet, which the desktop's own theme usually doesn't.
FALLBACK_THEMES = ("Tela-purple", "Tela", "Tela-pink")
_fallback = []


def _themes():
    display = Gdk.Display.get_default()
    if not display:
        return []
    if not _fallback:
        for name in FALLBACK_THEMES:
            theme = Gtk.IconTheme()
            theme.set_theme_name(name)
            _fallback.append(theme)
    return [Gtk.IconTheme.get_for_display(display)] + _fallback


def picture(names, size, image=None):
    """An Image for the first icon name any theme has, else a bundled picture."""
    if isinstance(names, str):
        names = [names]
    for theme in _themes():
        for name in names:
            if theme.has_icon(name):
                paintable = theme.lookup_icon(name, None, size, 1, Gtk.TextDirection.NONE, 0)
                img = Gtk.Image.new_from_paintable(paintable)
                img.set_pixel_size(size)
                return img
    for base in [image] + list(names):
        if not base:
            continue
        for path in (os.path.join(system.IMAGES_DIR, "Tools", base + ".png"),
                     os.path.join(system.IMAGES_DIR, "Social", base + ".png"),
                     os.path.join(system.IMAGES_DIR, base + ".png")):
            if os.path.isfile(path):
                try:
                    img = Gtk.Image.new_from_paintable(Gdk.Texture.new_from_filename(path))
                    img.set_pixel_size(size)
                    return img
                except GLib.Error:
                    pass
    img = Gtk.Image.new_from_icon_name("package-x-generic-symbolic")
    img.set_pixel_size(size)
    return img


def image_for(app, size):
    names = app["icon"] if isinstance(app["icon"], list) else [app["icon"]]
    return picture(names, size, app["image"])


def page_scroller(child, width=760):
    clamp = Adw.Clamp(maximum_size=width, tightening_threshold=int(width * 0.8))
    clamp.set_child(child)
    scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
    scroll.set_child(clamp)
    return scroll


def vbox(spacing=24, margin=24):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)
    for side in ("top", "bottom", "start", "end"):
        getattr(box, "set_margin_" + side)(margin)
    return box


def action_card(icon, title, subtitle, callback, suggested=False):
    """A large clickable card for the Home page."""
    button = Gtk.Button()
    button.add_css_class("card")
    button.add_css_class("action-card")
    if suggested:
        button.add_css_class("suggested-card")
    inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    inner.set_margin_top(14)
    inner.set_margin_bottom(14)
    inner.set_margin_start(14)
    inner.set_margin_end(14)
    img = Gtk.Image.new_from_icon_name(icon)
    img.set_pixel_size(32)
    img.set_halign(Gtk.Align.START)
    img.add_css_class("card-icon")
    head = Gtk.Label(label=title, xalign=0, wrap=True, max_width_chars=24)
    head.add_css_class("heading")
    body = Gtk.Label(label=subtitle, xalign=0, wrap=True, max_width_chars=30, width_chars=20)
    body.add_css_class("dim-label")
    body.add_css_class("caption")
    inner.append(img)
    inner.append(head)
    inner.append(body)
    button.set_child(inner)
    button.connect("clicked", lambda *_: callback())
    return button


def card_grid(cards):
    flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True,
                       column_spacing=12, row_spacing=12, max_children_per_line=3,
                       min_children_per_line=1)
    for c in cards:
        flow.append(c)
    return flow


def link_row(title, subtitle, image, uri):
    row = Adw.ActionRow(title=title, subtitle=subtitle, activatable=True)
    row.add_prefix(picture([], 32, image))
    row.add_suffix(Gtk.Image.new_from_icon_name("adw-external-link-symbolic")
                   if Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).has_icon(
                       "adw-external-link-symbolic")
                   else Gtk.Image.new_from_icon_name("go-next-symbolic"))
    row.set_tooltip_text(uri)
    row.connect("activated", lambda *_: system.open_uri(uri))
    return row


# ---------------------------------------------------------------- window
class Window(Adw.ApplicationWindow):
    PAGES = [
        ("home", "Home", "go-home-symbolic"),
        ("desktop", "Your desktop", "computer-symbolic"),
        ("software", "Software", "view-app-grid-symbolic"),
        ("community", "Community", "emoji-people-symbolic"),
    ]

    def __init__(self, app):
        super().__init__(application=app, title="Welcome to HefftorLinux")
        self.set_default_size(980, 680)
        self.set_size_request(360, 400)
        self.live = system.is_live()
        self.profile = desktop.profile()
        self.installed = set() if self.live else system.installed_packages()
        self.busy = None  # the PackageInstall that is running, if any
        self.install_buttons = []

        self.toasts = Adw.ToastOverlay()
        self.split = Adw.NavigationSplitView(min_sidebar_width=200, max_sidebar_width=240)
        self.toasts.set_child(self.split)
        self.set_content(self.toasts)

        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self.stack.add_named(self.home_page(), "home")
        self.stack.add_named(self.desktop_page(), "desktop")
        self.stack.add_named(self.software_page(), "software")
        self.stack.add_named(self.community_page(), "community")

        self.split.set_sidebar(self.sidebar())
        self.content_page = Adw.NavigationPage(title="Home", tag="content")
        content = Adw.ToolbarView()
        header = Adw.HeaderBar()
        content.add_top_bar(header)
        content.add_top_bar(self.banners())
        content.set_content(self.stack)
        self.content_page.set_child(content)
        self.split.set_content(self.content_page)

        # Tiling window managers often hand us a narrow column: fold the
        # sidebar away instead of squashing everything.
        bp = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 640sp"))
        bp.add_setter(self.split, "collapsed", True)
        self.add_breakpoint(bp)

        self.select("home")

    # ------------------------------------------------------------ chrome
    def sidebar(self):
        self.nav = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.nav.add_css_class("navigation-sidebar")
        for key, title, icon in self.PAGES:
            row = Gtk.ListBoxRow()
            row.key = key
            box = Gtk.Box(spacing=12, margin_top=8, margin_bottom=8, margin_start=6)
            box.append(Gtk.Image.new_from_icon_name(icon))
            box.append(Gtk.Label(label=title, xalign=0))
            row.set_child(box)
            self.nav.append(row)
        self.nav.connect("row-activated", lambda lb, row: self.select(row.key))

        menu = Gio.Menu()
        if not self.live:
            menu.append("Show at startup", "app.autostart")
        menu.append("About HefftorLinux Welcome", "app.about")
        menu.append("Quit", "app.quit")
        # No centred title here: the header bar keeps equal room on both
        # sides of it, so with GNOME's close/minimize/maximize buttons on the
        # left a narrow sidebar cut "HefftorLinux" down to "HefftorLi...".
        # The name goes in its own block above the pages instead.
        header = Adw.HeaderBar(show_title=False)
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu,
                                       tooltip_text="Main menu"))

        brand = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2,
                        margin_start=18, margin_end=12, margin_top=6, margin_bottom=6)
        brand.add_css_class("sidebar-brand")
        name = Gtk.Label(label="HefftorLinux", xalign=0)
        name.add_css_class("sidebar-brand-title")
        edition = Gtk.Label(label=self.profile.name, xalign=0,
                            ellipsize=Pango.EllipsizeMode.END)
        edition.add_css_class("dim-label")
        edition.add_css_class("caption")
        brand.append(name)
        brand.append(edition)
        column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        column.append(brand)
        column.append(self.nav)

        view = Adw.ToolbarView()
        view.add_top_bar(header)
        view.set_content(Gtk.ScrolledWindow(child=column,
                                            hscrollbar_policy=Gtk.PolicyType.NEVER))
        page = Adw.NavigationPage(title="HefftorLinux", tag="sidebar")
        page.set_child(view)
        return page

    def banners(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        if self.live:
            live = Adw.Banner(title="Live session: user liveuser, no password. "
                                    "Changes are lost when you restart.", revealed=True)
            box.append(live)
        self.offline = Adw.Banner(title="You're offline. Connect to the internet to install "
                                        "software or updates.")
        box.append(self.offline)
        monitor = Gio.NetworkMonitor.get_default()
        monitor.connect("network-changed", lambda m, up: self.update_network(m))
        GLib.idle_add(self.update_network, monitor)
        return box

    def update_network(self, monitor):
        online = monitor.get_network_available()
        self.offline.set_revealed(not online)
        return False

    def select(self, key):
        self.stack.set_visible_child_name(key)
        title = dict((k, t) for k, t, _ in self.PAGES)[key]
        self.content_page.set_title(title)
        for i, (k, _, _) in enumerate(self.PAGES):
            if k == key:
                self.nav.select_row(self.nav.get_row_at_index(i))
        self.split.set_show_content(True)

    def toast(self, text, timeout=4):
        t = Adw.Toast(title=GLib.markup_escape_text(text), timeout=timeout)
        self.toasts.add_toast(t)

    # ------------------------------------------------------------ home
    def hero(self):
        hero = Gtk.Box(spacing=24)
        hero.add_css_class("hero")
        logo = picture([], 112, "hefftorlinux")
        logo.add_css_class("hero-logo")
        hero.append(logo)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6,
                       valign=Gtk.Align.CENTER, hexpand=True)
        eyebrow = Gtk.Label(label=("Live session" if self.live else "Welcome, " +
                                   system.display_name()), xalign=0)
        eyebrow.add_css_class("hero-eyebrow")
        title = Gtk.Label(label="HefftorLinux", xalign=0)
        title.add_css_class("hero-title")
        sub = Gtk.Label(label="%s edition. %s" % (self.profile.name, self.profile.tagline),
                        xalign=0, wrap=True)
        sub.add_css_class("hero-subtitle")
        for w in (eyebrow, title, sub):
            text.append(w)
        hero.append(text)
        return hero

    def home_page(self):
        box = vbox()
        box.append(self.hero())

        if self.live:
            heading = Gtk.Label(label="Install HefftorLinux", xalign=0)
            heading.add_css_class("title-3")
            box.append(heading)
            box.append(card_grid([
                action_card("drive-harddisk-symbolic", "Standard install",
                            "The full HefftorLinux desktop with our recommended apps.",
                            lambda: self.run_installer("basic"), suggested=True),
                action_card("emblem-system-symbolic", "Custom install",
                            "Also pick your kernel, browsers, office suite and extra software.",
                            lambda: self.run_installer("expert")),
                action_card("drive-multidisk-symbolic", "Prepare disks",
                            "Resize or clear partitions with GParted before you install.",
                            self.run_gparted),
            ]))

        remix = self.remix_intro()
        if remix:
            box.append(remix)

        heading = Gtk.Label(label="Get started", xalign=0)
        heading.add_css_class("title-3")
        box.append(heading)
        cards = [
            action_card("input-keyboard-symbolic", "Learn the shortcuts",
                        self.profile.shortcut_hint or "See the keys that drive your desktop.",
                        lambda: self.select("desktop")),
        ]
        if not self.live:
            cards.append(action_card("software-update-available-symbolic", "Update your system",
                                     "Get the latest fixes and features from Arch and HefftorLinux.",
                                     self.update_system))
            cards.append(action_card("view-app-grid-symbolic", "Add software",
                                     "Install popular apps with one click.",
                                     lambda: self.select("software")))
        if system.have("hefftor-skel-gui") and not self.live:
            cards.append(action_card("edit-undo-symbolic", "Restore default settings",
                                     "Put the HefftorLinux look back if something breaks.",
                                     lambda: system.launch(["hefftor-skel-gui"])))
        cards.append(action_card("emoji-people-symbolic", "Join the community",
                                 "Get help, share your setup and follow the project.",
                                 lambda: self.select("community")))
        box.append(card_grid(cards))
        return page_scroller(box, 860)

    # Hefftor Remix ships on the tiling editions it can drive.
    REMIX_EDITIONS = (desktop.BSPWM, desktop.HLWM, desktop.HYPR)
    REMIX_GUIDE = "/usr/lib/hefftor-remix/assets/guide.html"

    def remix_intro(self):
        """A short introduction to Hefftor Remix, or None where it isn't offered."""
        if self.profile.key not in self.REMIX_EDITIONS or not system.have("hefftor-remix"):
            return None
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card.add_css_class("card")
        card.add_css_class("remix-intro")
        inner = Gtk.Box(spacing=18, margin_top=18, margin_bottom=18,
                        margin_start=18, margin_end=18)
        icon = Gtk.Image.new_from_icon_name("view-dual-symbolic")
        icon.set_pixel_size(48)
        icon.set_valign(Gtk.Align.START)
        icon.add_css_class("card-icon")
        inner.append(icon)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, hexpand=True)
        eyebrow = Gtk.Label(label="New in HefftorLinux", xalign=0)
        eyebrow.add_css_class("hero-eyebrow")
        title = Gtk.Label(label="Hefftor Remix", xalign=0)
        title.add_css_class("title-2")
        body = Gtk.Label(xalign=0, wrap=True, label=(
            "Pick a layout such as Release desk or Study and Remix opens its apps side by "
            "side on free workspaces. Try it first, then keep it as a shortcut or undo to put "
            "everything back. You can also capture a layout of your own."))
        body.add_css_class("dim-label")
        keys = Gtk.Label(xalign=0, wrap=True,
                         label="Press Super + R, or use the Remix button on the bar."
                         if self.profile.key == desktop.HYPR
                         else "Find it in the app launcher as Hefftor Remix.")
        keys.add_css_class("caption")
        buttons = Gtk.Box(spacing=8, margin_top=6)
        open_btn = Gtk.Button(label="Open Remix")
        open_btn.add_css_class("suggested-action")
        open_btn.add_css_class("pill")
        open_btn.connect("clicked", lambda *_: self.launch_tool(["hefftor-remix"]))
        buttons.append(open_btn)
        if os.path.isfile(self.REMIX_GUIDE):
            guide = Gtk.Button(label="How it works")
            guide.add_css_class("pill")
            guide.connect("clicked", lambda *_: system.open_uri("file://" + self.REMIX_GUIDE))
            buttons.append(guide)
        for w in (eyebrow, title, body, keys, buttons):
            text.append(w)
        inner.append(text)
        card.append(inner)
        return card

    # ------------------------------------------------------------ desktop
    def desktop_page(self):
        page = Adw.PreferencesPage()
        intro = Adw.PreferencesGroup(title="%s on HefftorLinux" % self.profile.name,
                                     description=self.profile.tagline)
        page.add(intro)

        if self.profile.key == desktop.GNOME and not self.live:
            look = Adw.PreferencesGroup(title="Appearance")
            dark = Adw.SwitchRow(title="Dark style", subtitle="Use dark colours everywhere")
            settings = self.gnome_interface_settings()
            if settings:
                dark.set_active(settings.get_string("color-scheme") == "prefer-dark")
                dark.connect("notify::active", lambda row, _: settings.set_string(
                    "color-scheme", "prefer-dark" if row.get_active() else "default"))
                look.add(dark)
                page.add(look)

        tools = [t for t in self.profile.tools if not (self.live and t.argv[0] == "hefftor-skel-gui")]
        if tools:
            group = Adw.PreferencesGroup(title="Tools")
            for t in tools:
                row = Adw.ActionRow(title=t.title, subtitle=t.subtitle, activatable=True)
                row.add_prefix(Gtk.Image.new_from_icon_name(t.icon))
                row.add_suffix(Gtk.Image.new_from_icon_name("go-next-symbolic"))
                row.connect("activated", lambda r, argv=t.argv: self.launch_tool(argv))
                group.add(row)
            page.add(group)

        for section, items in self.profile.shortcuts():
            group = Adw.PreferencesGroup(title="Keyboard shortcuts: " + section
                                         if section != "Shortcuts" else "Keyboard shortcuts")
            for keys, what in items:
                row = Adw.ActionRow(title=GLib.markup_escape_text(what))
                key = Gtk.Label(label=keys, valign=Gtk.Align.CENTER)
                key.add_css_class("keycap")
                row.add_suffix(key)
                group.add(row)
            page.add(group)
        return page

    def gnome_interface_settings(self):
        source = Gio.SettingsSchemaSource.get_default()
        if source and source.lookup("org.gnome.desktop.interface", True):
            s = Gio.Settings.new("org.gnome.desktop.interface")
            if "color-scheme" in s.props.settings_schema.list_keys():
                return s
        return None

    def launch_tool(self, argv):
        if not system.launch(argv):
            self.toast("Couldn't start %s." % argv[0])

    # ------------------------------------------------------------ software
    def software_page(self):
        box = vbox(18)
        self.search = Gtk.SearchEntry(placeholder_text="Search software")
        self.search.connect("search-changed", self.filter_software)
        box.append(self.search)
        if self.live:
            note = Adw.Banner(title="Install HefftorLinux first, then add software from here.",
                              revealed=True)
            box.append(note)
        self.software_groups = []
        for category, apps in catalog.SOFTWARE:
            group = Adw.PreferencesGroup(title=category)
            rows = []
            for app in apps:
                row = Adw.ActionRow(title=app["name"], subtitle=app["about"])
                row.app = app
                row.add_prefix(image_for(app, 40))
                row.add_suffix(self.install_widget(app, row))
                group.add(row)
                rows.append(row)
            box.append(group)
            self.software_groups.append((group, rows))
        self.no_results = Adw.StatusPage(icon_name="edit-find-symbolic", title="No matches",
                                         description="Try another name, or use pacman for "
                                                     "anything not listed here.", visible=False)
        box.append(self.no_results)
        return page_scroller(box)

    def install_widget(self, app, row):
        stack = Gtk.Stack(valign=Gtk.Align.CENTER, hhomogeneous=False)
        button = Gtk.Button(label="Install", valign=Gtk.Align.CENTER)
        button.add_css_class("suggested-action")
        button.set_sensitive(not self.live)
        button.connect("clicked", lambda *_: self.install(app, row, stack))
        self.install_buttons.append(button)
        spinner = Gtk.Spinner(spinning=True)
        done = Gtk.Label(label="Installed")
        done.add_css_class("dim-label")
        stack.add_named(button, "install")
        stack.add_named(spinner, "busy")
        stack.add_named(done, "done")
        installed = all(p in self.installed for p in app["packages"])
        stack.set_visible_child_name("done" if installed else "install")
        return stack

    def filter_software(self, entry):
        text = entry.get_text().strip().lower()
        any_shown = False
        for group, rows in self.software_groups:
            shown = 0
            for row in rows:
                hay = (row.app["name"] + " " + row.app["about"]).lower()
                visible = not text or text in hay or text in group.get_title().lower()
                row.set_visible(visible)
                shown += visible
            group.set_visible(shown > 0)
            any_shown = any_shown or shown > 0
        self.no_results.set_visible(not any_shown)

    def install(self, app, row, stack):
        if self.busy:
            self.toast("Please wait for the current install to finish.")
            return
        subtitle = app["about"]
        stack.set_visible_child_name("busy")
        for b in self.install_buttons:
            b.set_sensitive(False)

        def on_line(line):
            row.set_subtitle(GLib.markup_escape_text(line[:90]))

        def on_done(ok, message):
            self.busy = None
            row.set_subtitle(subtitle)
            for b in self.install_buttons:
                b.set_sensitive(True)
            if ok:
                self.installed.update(app["packages"])
                stack.set_visible_child_name("done")
                self.toast("%s is installed." % app["name"])
                return
            stack.set_visible_child_name("install")
            if message == "cancelled":
                self.toast("Install cancelled.")
            else:
                self.error_dialog("Couldn't install %s" % app["name"], message)

        self.busy = system.PackageInstall(app["packages"], on_line, on_done)
        self.busy.start()

    def error_dialog(self, heading, body):
        dialog = Adw.MessageDialog(transient_for=self, heading=heading,
                                   body=body[-1500:])
        dialog.add_response("ok", "OK")
        dialog.present()

    # ------------------------------------------------------------ community
    def community_page(self):
        page = Adw.PreferencesPage()
        group = Adw.PreferencesGroup(title="Follow HefftorLinux",
                                     description="News, help and a friendly community.")
        for title, sub, image, uri in catalog.SOCIAL:
            group.add(link_row(title, sub, image, uri))
        page.add(group)
        support = Adw.PreferencesGroup(title="Support the project",
                                       description="HefftorLinux is made by volunteers. "
                                                   "Every bit of help keeps it going.")
        for title, sub, image, uri in catalog.SUPPORT:
            support.add(link_row(title, sub, image, uri))
        page.add(support)
        return page

    # ------------------------------------------------------------ actions
    def run_installer(self, mode):
        if not system.launch([system.INSTALLER, mode]):
            self.error_dialog("Couldn't start the installer",
                              "%s was not found." % system.INSTALLER)
            return
        # The installer needs the screen: get out of its way.
        self.toast("Starting the installer...")
        GLib.timeout_add_seconds(2, lambda: self.get_application().quit())

    def run_gparted(self):
        if not system.launch(["pkexec", "/usr/bin/gparted"]):
            self.toast("GParted isn't available.")

    def update_system(self):
        if not system.run_in_terminal("sudo pacman -Syu"):
            self.toast("No terminal found. Run 'sudo pacman -Syu' to update.")
