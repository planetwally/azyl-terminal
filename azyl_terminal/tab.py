# SPDX-FileCopyrightText: 2026 azyl.ai
# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0

"""A single terminal tab: a VTE widget running the user's shell."""

import os
import pwd

from gi.repository import Adw, Gdk, Gio, GLib, GObject, Gtk, Vte

from . import theme

# PCRE2 flags (VTE's regexes are PCRE2 and the constants aren't exposed via GI)
PCRE2_CASELESS = 0x00000008
PCRE2_MULTILINE = 0x00000400

URL_PATTERN = r"\b(?:https?|ftp|file)://[^\s<>\"'`]*[^\s<>\"'`.,;:!?)\]}]"


def user_shell():
    shell = os.environ.get("SHELL") or pwd.getpwuid(os.getuid()).pw_shell
    return shell or "/bin/sh"


class TerminalTab(Gtk.ScrolledWindow):
    title = GObject.Property(type=str, default="")

    def __init__(self, cwd=None):
        super().__init__(hscrollbar_policy=Gtk.PolicyType.NEVER, hexpand=True, vexpand=True)
        self.exited = False
        self._pid = None

        self.terminal = term = Vte.Terminal(hexpand=True, vexpand=True)
        term.set_font(theme.font())
        term.set_colors(
            theme.rgba(theme.FOREGROUND),
            theme.rgba(theme.BACKGROUND),
            [theme.rgba(c) for c in theme.PALETTE],
        )
        term.set_color_cursor(theme.rgba(theme.CURSOR))
        term.set_color_cursor_foreground(theme.rgba(theme.BACKGROUND))
        term.set_bold_is_bright(False)
        term.set_scrollback_lines(10000)
        term.set_audible_bell(False)
        term.set_mouse_autohide(True)
        term.set_allow_hyperlink(True)
        term.set_scroll_unit_is_pixels(True)
        term.set_cursor_blink_mode(Vte.CursorBlinkMode.SYSTEM)
        term.set_cursor_shape(Vte.CursorShape.BLOCK)
        term.match_add_regex(
            Vte.Regex.new_for_match(URL_PATTERN, -1, PCRE2_MULTILINE | PCRE2_CASELESS), 0
        )
        self.set_child(term)

        term.connect(f"termprop-changed::{Vte.TERMPROP_XTERM_TITLE}", self._on_title_changed)
        term.connect("child-exited", self._on_child_exited)
        term.connect("bell", self._on_bell)

        # Ctrl+click opens links
        click = Gtk.GestureClick(button=Gdk.BUTTON_PRIMARY)
        click.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        click.connect("pressed", self._on_primary_pressed)
        term.add_controller(click)

        # Right-click menu
        menu = Gio.Menu()
        edit = Gio.Menu()
        edit.append("Copy", "win.copy")
        edit.append("Paste", "win.paste")
        menu.append_section(None, edit)
        new = Gio.Menu()
        new.append("New Tab", "win.new-tab")
        new.append("New Window", "app.new-window")
        menu.append_section(None, new)
        self._menu = menu
        secondary = Gtk.GestureClick(button=Gdk.BUTTON_SECONDARY)
        secondary.connect("pressed", self._on_secondary_pressed)
        term.add_controller(secondary)

        self.title = os.path.basename(user_shell())
        self._spawn(cwd)

    # -- process ----------------------------------------------------------

    def _spawn(self, cwd):
        if not cwd or not os.path.isdir(cwd):
            cwd = os.path.expanduser("~")
        self.terminal.spawn_async(
            pty_flags=Vte.PtyFlags.DEFAULT,
            working_directory=cwd,
            argv=[user_shell()],
            envv=None,
            spawn_flags=GLib.SpawnFlags.DEFAULT,
            child_setup=None,
            timeout=-1,
            cancellable=None,
            callback=self._on_spawned,
        )

    def _on_spawned(self, _terminal, pid, error, *_):
        if error:
            self.terminal.feed(f"\r\nFailed to start shell: {error.message}\r\n".encode())
            return
        self._pid = pid

    def cwd(self):
        uri = self.terminal.ref_termprop_uri(Vte.TERMPROP_CURRENT_DIRECTORY_URI)
        if uri and uri.get_path():
            return uri.get_path()
        if self._pid:
            try:
                return os.readlink(f"/proc/{self._pid}/cwd")
            except OSError:
                pass
        return None

    def foreground_process(self):
        """Name of the program running in the shell, or None if it's idle."""
        pty = self.terminal.get_pty()
        if self.exited or pty is None or self._pid is None:
            return None
        try:
            pgrp = os.tcgetpgrp(pty.get_fd())
        except OSError:
            return None
        if pgrp <= 0 or pgrp == self._pid:
            return None
        try:
            with open(f"/proc/{pgrp}/comm") as f:
                return f.read().strip()
        except OSError:
            return "a program"

    # -- page helpers -----------------------------------------------------

    def _page(self):
        view = self.get_ancestor(Adw.TabView)
        return (view, view.get_page(self)) if view else (None, None)

    def _on_title_changed(self, term, _name):
        title, _ = term.get_termprop_string(Vte.TERMPROP_XTERM_TITLE)
        self.title = title or os.path.basename(user_shell())

    def _on_child_exited(self, _term, _status):
        self.exited = True
        view, page = self._page()
        if view:
            view.close_page(page)

    def _on_bell(self, _term):
        view, page = self._page()
        if view and not page.get_selected():
            page.set_needs_attention(True)

    # -- mouse ------------------------------------------------------------

    def _on_primary_pressed(self, gesture, _n, x, y):
        if not gesture.get_current_event_state() & Gdk.ModifierType.CONTROL_MASK:
            return
        uri = self.terminal.check_hyperlink_at(x, y)
        if not uri:
            uri, _tag = self.terminal.check_match_at(x, y)
        if uri:
            gesture.set_state(Gtk.EventSequenceState.CLAIMED)
            Gtk.UriLauncher(uri=uri).launch(self.get_root(), None, None)

    def _on_secondary_pressed(self, _gesture, _n, x, y):
        rect = Gdk.Rectangle()
        rect.x, rect.y, rect.width, rect.height = int(x), int(y), 1, 1
        popover = Gtk.PopoverMenu(menu_model=self._menu, has_arrow=False, halign=Gtk.Align.START)
        popover.set_parent(self.terminal)
        popover.set_pointing_to(rect)
        popover.connect("closed", lambda p: GLib.idle_add(p.unparent))
        popover.popup()

    # -- actions ----------------------------------------------------------

    def copy(self):
        if self.terminal.get_has_selection():
            self.terminal.copy_clipboard_format(Vte.Format.TEXT)

    def paste(self):
        self.terminal.paste_clipboard()

    def zoom(self, step):
        scale = 1.0 if step == 0 else self.terminal.get_font_scale() * (1.1 if step > 0 else 1 / 1.1)
        self.terminal.set_font_scale(max(0.4, min(scale, 4.0)))
