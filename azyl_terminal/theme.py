# SPDX-FileCopyrightText: 2026 azyl.ai
# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0

"""Colours, font and stylesheet. Everything visual lives here."""

import os
import tomllib

from gi.repository import Gdk, Pango

DEFAULT_FONT = "Adwaita Mono 11"

# azyl.ai brand colours
BACKGROUND = "#1a1917"
ACCENT = "#dcff2e"

FOREGROUND = "#dddad3"
CURSOR = "#ebe8e1"

# black, red, green, yellow, blue, magenta, cyan, white — then the bright variants.
# Green is the brand lime: Fedora's (and most distros') default prompt is green.
PALETTE = [
    "#2b2a27", "#e8707a", ACCENT,    "#f0c674",
    "#6cb0ef", "#c68ae0", "#5cbcc6", "#cfccc5",
    "#6b6862", "#f5848d", "#e8ff7a", "#f7d68f",
    "#86c1f5", "#d6a2ec", "#76ccd5", "#f5f3ee",
]

CSS = f"""
window.azyl {{
    --window-bg-color: {BACKGROUND};
    --headerbar-bg-color: {BACKGROUND};
    --headerbar-backdrop-color: {BACKGROUND};
    --headerbar-shade-color: transparent;
    background-color: {BACKGROUND};
}}

window.azyl headerbar {{
    min-height: 38px;
}}

vte-terminal {{
    padding: 6px 12px 8px 12px;
}}

/* Tabs have no close button: close with Ctrl+Shift+W or the tab menu. */
tabbar tab button.tab-close-button {{
    opacity: 0;
    min-width: 0;
    min-height: 0;
    padding: 0;
    margin: 0;
    -gtk-icon-size: 1px;
}}

tabbar tab {{
    min-height: 24px;
}}

tabbar tab .tab-title {{
    font-size: 0.92em;
}}
"""


def rgba(value):
    color = Gdk.RGBA()
    color.parse(value)
    return color


def _load_config():
    path = os.path.join(
        os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")),
        "azyl-terminal",
        "config.toml",
    )
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except FileNotFoundError:
        return {}
    except (OSError, tomllib.TOMLDecodeError) as e:
        print(f"azyl-terminal: ignoring {path}: {e}")
        return {}


def font():
    return Pango.FontDescription.from_string(_load_config().get("font", DEFAULT_FONT))
