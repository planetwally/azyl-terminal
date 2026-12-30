# SPDX-FileCopyrightText: 2026 azyl.ai
# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0

from gi.repository import Adw, Gdk, Gio, Gtk

from . import APP_ID, APP_NAME, VERSION, WEBSITE, theme
from .window import SHORTCUTS, Window, confirm_dialog, describe_running


class Application(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def do_startup(self):
        Adw.Application.do_startup(self)
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        Gtk.Window.set_default_icon_name(APP_ID)

        css = Gtk.CssProvider()
        css.load_from_string(theme.CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        for name, callback in (
            ("new-window", lambda *_: self.new_window()),
            ("shortcuts", lambda *_: self._show_shortcuts()),
            ("about", lambda *_: self._show_about()),
            ("quit", lambda *_: self._confirm_quit()),
        ):
            action = Gio.SimpleAction(name=name)
            action.connect("activate", callback)
            self.add_action(action)

    def do_activate(self):
        self.new_window()

    def new_window(self):
        window = Window(self)
        window.new_tab()
        window.present()
        return window

    def _confirm_quit(self):
        """Ctrl+Q: close every tab in every window, after a warning."""
        parent = self.get_active_window()
        if parent is None or parent.get_visible_dialog():
            return
        windows = [w for w in self.get_windows() if isinstance(w, Window)]
        n_tabs = sum(len(w.tabs()) for w in windows)
        running = [p for w in windows for p in w.running_programs()]

        body = f"{n_tabs} tab{'s' if n_tabs != 1 else ''}"
        if len(windows) > 1:
            body += f" in {len(windows)} windows"
        body += " will be closed."
        if running:
            body += " " + describe_running(running)

        dialog = confirm_dialog("Close All Tabs?", body, "C_lose All")
        dialog.choose(parent, None, self._on_quit_response)

    def _on_quit_response(self, dialog, result):
        if dialog.choose_finish(result) == "close":
            for window in self.get_windows():
                window.force_close()

    def _show_shortcuts(self):
        dialog = Adw.ShortcutsDialog()
        for title, items in (
            ("Tabs", (
                ("New tab", SHORTCUTS["win.new-tab"]),
                ("Close tab", SHORTCUTS["win.close-tab"]),
                ("Close all tabs", SHORTCUTS["app.quit"]),
                ("Next tab", "<Control>Page_Down"),
                ("Previous tab", "<Control>Page_Up"),
                ("Move tab right", "<Control><Shift>Page_Down"),
                ("Move tab left", "<Control><Shift>Page_Up"),
                ("Go to tab 1–9", "<Alt>1...9"),
            )),
            ("Windows", (
                ("New window", SHORTCUTS["app.new-window"]),
            )),
            ("Terminal", (
                ("Copy", SHORTCUTS["win.copy"]),
                ("Paste", SHORTCUTS["win.paste"]),
                ("Zoom in", "<Control>plus"),
                ("Zoom out", "<Control>minus"),
                ("Reset zoom", "<Control>0"),
            )),
        ):
            section = Adw.ShortcutsSection(title=title)
            for label, accel in items:
                section.add(Adw.ShortcutsItem(title=label, accelerator=accel.split("|")[0]))
            dialog.add(section)
        dialog.present(self.get_active_window())

    def _show_about(self):
        Adw.AboutDialog(
            application_name=APP_NAME,
            application_icon=APP_ID,
            version=VERSION,
            developer_name="azyl.ai",
            comments="A clean, minimal, GPU-accelerated terminal for GNOME.",
            website=WEBSITE,
            issue_url=f"{WEBSITE}/issues",
            license_type=Gtk.License.CUSTOM,
            license="Free for noncommercial use under the "
            f'<a href="{WEBSITE}/blob/main/LICENSE">PolyForm Strict License 1.0.0</a>.',
            copyright="© 2026 azyl.ai",
        ).present(self.get_active_window())
