# SPDX-FileCopyrightText: 2026 azyl.ai
# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0

"""A terminal window: a header bar, a tab bar and a stack of terminal tabs."""

from gi.repository import Adw, Gio, GLib, GObject, Gtk

from . import APP_NAME
from .tab import TerminalTab

# Shortcuts are handled in the capture phase, before VTE gets the key, so the
# programs inside the terminal never see these. The first one is shown in menus;
# the Ctrl+Shift variants are kept as alternatives.
SHORTCUTS = {
    "win.new-tab": "<Control>t|<Control><Shift>t",
    "app.new-window": "<Control>n|<Control><Shift>n",
    "win.close-tab": "<Control><Shift>w",
    "app.quit": "<Control>q|<Control><Shift>q",
    "win.copy": "<Control><Shift>c",
    "win.paste": "<Control><Shift>v",
    "win.zoom-in": "<Control>plus|<Control>equal|<Control>KP_Add",
    "win.zoom-out": "<Control>minus|<Control>KP_Subtract",
    "win.zoom-reset": "<Control>0|<Control>KP_0",
    "app.shortcuts": "<Control>question",
}

# Tab switching and moving, handled by Adw.TabView itself. Ctrl+Home/End are
# left out on purpose so they still reach programs running in the terminal.
TAB_SHORTCUTS = (
    Adw.TabViewShortcuts.CONTROL_TAB
    | Adw.TabViewShortcuts.CONTROL_SHIFT_TAB
    | Adw.TabViewShortcuts.CONTROL_PAGE_UP
    | Adw.TabViewShortcuts.CONTROL_PAGE_DOWN
    | Adw.TabViewShortcuts.CONTROL_SHIFT_PAGE_UP
    | Adw.TabViewShortcuts.CONTROL_SHIFT_PAGE_DOWN
    | Adw.TabViewShortcuts.ALT_DIGITS
    | Adw.TabViewShortcuts.ALT_ZERO
)


def confirm_dialog(heading, body, close_label):
    dialog = Adw.AlertDialog(heading=heading, body=body)
    dialog.add_response("cancel", "_Cancel")
    dialog.add_response("close", close_label)
    dialog.set_response_appearance("close", Adw.ResponseAppearance.DESTRUCTIVE)
    dialog.set_default_response("cancel")
    dialog.set_close_response("cancel")
    return dialog


def describe_running(programs):
    names = ", ".join(f"“{name}”" for name in dict.fromkeys(programs))
    return f"{names} {'is' if len(programs) == 1 else 'are'} still running."


def _menu_item(label, action):
    item = Gio.MenuItem.new(label, action)
    accel = SHORTCUTS.get(action)
    if accel:
        item.set_attribute_value("accel", GLib.Variant.new_string(accel.split("|")[0]))
    return item


class Window(Adw.ApplicationWindow):
    def __init__(self, application):
        super().__init__(application=application, title=APP_NAME, default_width=920, default_height=580)
        self.add_css_class("azyl")
        self._menu_page = None
        self._title_binding = None

        self.tab_view = view = Adw.TabView(shortcuts=TAB_SHORTCUTS)
        view.connect("close-page", self._on_close_page)
        view.connect("create-window", self._on_create_window)
        view.connect("page-detached", self._on_page_detached)
        view.connect("notify::selected-page", self._on_selected_page)
        view.connect("setup-menu", self._on_setup_menu)

        tab_menu = Gio.Menu()
        tab_menu.append("Move to New Window", "win.tab-to-new-window")
        tab_menu.append("Close Tab", "win.tab-close")
        view.set_menu_model(tab_menu)

        main_menu = Gio.Menu()
        section = Gio.Menu()
        section.append_item(_menu_item("New Window", "app.new-window"))
        main_menu.append_section(None, section)
        section = Gio.Menu()
        section.append_item(_menu_item("Keyboard Shortcuts", "app.shortcuts"))
        section.append_item(_menu_item(f"About {APP_NAME}", "app.about"))
        main_menu.append_section(None, section)
        section = Gio.Menu()
        section.append_item(_menu_item("Close All Tabs", "app.quit"))
        main_menu.append_section(None, section)

        self.title_widget = Adw.WindowTitle(title=APP_NAME)
        header = Adw.HeaderBar(title_widget=self.title_widget)
        header.pack_start(Gtk.Button(icon_name="tab-new-symbolic", tooltip_text="New Tab", action_name="win.new-tab"))
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", tooltip_text="Main Menu", menu_model=main_menu, primary=True))

        toolbar = Adw.ToolbarView(top_bar_style=Adw.ToolbarStyle.FLAT)
        toolbar.add_top_bar(header)
        toolbar.add_top_bar(Adw.TabBar(view=view, autohide=True))
        toolbar.set_content(view)
        self.set_content(toolbar)

        for name, callback in (
            ("new-tab", lambda *_: self.new_tab(self._current_cwd())),
            ("close-tab", lambda *_: self._close_page(view.get_selected_page())),
            ("tab-close", lambda *_: self._close_page(self._menu_page or view.get_selected_page())),
            ("tab-to-new-window", lambda *_: self._move_to_new_window(self._menu_page or view.get_selected_page())),
            ("copy", lambda *_: self._with_tab(TerminalTab.copy)),
            ("paste", lambda *_: self._with_tab(TerminalTab.paste)),
            ("zoom-in", lambda *_: self._with_tab(lambda t: t.zoom(1))),
            ("zoom-out", lambda *_: self._with_tab(lambda t: t.zoom(-1))),
            ("zoom-reset", lambda *_: self._with_tab(lambda t: t.zoom(0))),
        ):
            action = Gio.SimpleAction(name=name)
            action.connect("activate", callback)
            self.add_action(action)

        controller = Gtk.ShortcutController(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        for action, trigger in SHORTCUTS.items():
            controller.add_shortcut(Gtk.Shortcut(
                trigger=Gtk.ShortcutTrigger.parse_string(trigger),
                action=Gtk.NamedAction.new(action),
            ))
        self.add_controller(controller)

        self.connect("close-request", self._on_close_request)

    # -- tabs -------------------------------------------------------------

    def new_tab(self, cwd=None):
        tab = TerminalTab(cwd)
        page = self.tab_view.append(tab)
        tab.bind_property("title", page, "title", GObject.BindingFlags.SYNC_CREATE)
        self.tab_view.set_selected_page(page)
        return tab

    def tabs(self):
        return [self.tab_view.get_nth_page(i).get_child() for i in range(self.tab_view.get_n_pages())]

    def running_programs(self):
        return [p for p in (tab.foreground_process() for tab in self.tabs()) if p]

    def force_close(self):
        # destroy() rather than close(): while a dialog is still animating
        # out, close() would only close the dialog.
        self.destroy()

    def _current_tab(self):
        page = self.tab_view.get_selected_page()
        return page.get_child() if page else None

    def _current_cwd(self):
        tab = self._current_tab()
        return tab.cwd() if tab else None

    def _with_tab(self, fn):
        tab = self._current_tab()
        if tab:
            fn(tab)

    def _close_page(self, page):
        if page:
            self.tab_view.close_page(page)

    def _move_to_new_window(self, page):
        if not page or self.tab_view.get_n_pages() < 2:
            return
        window = Window(self.get_application())
        self.tab_view.transfer_page(page, window.tab_view, 0)
        window.present()

    def _on_selected_page(self, view, _pspec):
        if self._title_binding:
            self._title_binding.unbind()
            self._title_binding = None
        page = view.get_selected_page()
        if not page:
            return
        page.set_needs_attention(False)
        self._title_binding = page.bind_property(
            "title", self.title_widget, "title", GObject.BindingFlags.SYNC_CREATE
        )
        page.get_child().terminal.grab_focus()

    def _on_setup_menu(self, view, page):
        self._menu_page = page
        if page:
            self.lookup_action("tab-to-new-window").set_enabled(view.get_n_pages() > 1)

    def _on_create_window(self, _view):
        window = Window(self.get_application())
        window.present()
        return window.tab_view

    def _on_page_detached(self, view, _page, _position):
        if view.get_n_pages() == 0:
            self.close()

    # -- closing ----------------------------------------------------------
    # Tabs have no close button, and closing one always asks first. Only a
    # shell exiting on its own (e.g. typing `exit`) closes a tab silently.

    def _on_close_page(self, view, page):
        tab = page.get_child()
        if tab.exited:
            view.close_page_finish(page, True)
            return True

        program = tab.foreground_process()
        dialog = confirm_dialog(
            "Close Tab?",
            f"“{program}” is still running in this tab." if program else "The shell session in this tab will end.",
            "C_lose Tab",
        )
        dialog.choose(self, None, lambda d, result: view.close_page_finish(page, d.choose_finish(result) == "close"))
        return True

    def _on_close_request(self, _window):
        n_tabs = self.tab_view.get_n_pages()
        running = self.running_programs()
        if n_tabs <= 1 and not running:
            return False

        body = describe_running(running) if running else f"All {n_tabs} tabs in this window will be closed."
        dialog = confirm_dialog("Close Window?", body, "C_lose Window")
        dialog.choose(self, None, self._on_close_window_response)
        return True

    def _on_close_window_response(self, dialog, result):
        if dialog.choose_finish(result) == "close":
            self.force_close()
