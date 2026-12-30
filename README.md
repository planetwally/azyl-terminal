# Azyl Terminal

A clean, minimal, GPU-accelerated terminal for GNOME, from azyl.ai.

![Azyl Terminal with two tabs open](docs/screenshot.png)

Built on GTK 4, libadwaita and VTE, the same stack as Fedora's default terminal,
so it looks and behaves like a native GNOME app. Text is drawn by GTK's GPU
renderer (Vulkan, or OpenGL as a fallback).

## Install

### Requirements

GTK 4, libadwaita ≥ 1.8, VTE ≥ 0.78 (GTK 4 build) and PyGObject. Fedora
Workstation 43+ already ships all of them. On other distros:

```sh
sudo dnf install gtk4 libadwaita vte291-gtk4 python3-gobject                # Fedora
sudo apt install gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-vte-3.91 python3-gi     # Ubuntu / Debian
sudo pacman -S gtk4 libadwaita vte4 python-gobject                          # Arch
```

### For your user (no root)

```sh
git clone https://github.com/planetwally/azyl-terminal.git
cd azyl-terminal
./install.sh             # installs into ~/.local and adds it to Activities
./install.sh uninstall
```

### As a Fedora RPM

```sh
git clone https://github.com/planetwally/azyl-terminal.git
cd azyl-terminal
mkdir -p ~/rpmbuild/SOURCES
git archive --prefix=azyl-terminal-0.1.0/ -o ~/rpmbuild/SOURCES/azyl-terminal-0.1.0.tar.gz v0.1.0
rpmbuild -ba packaging/fedora/azyl-terminal.spec
sudo dnf install ~/rpmbuild/RPMS/noarch/azyl-terminal-0.1.0-1.*.noarch.rpm
```

### Run without installing

```sh
python3 -m azyl_terminal
```

## Keyboard shortcuts

| Action              | Shortcut                 |
| ------------------- | ------------------------ |
| New tab             | Ctrl+T                   |
| New window          | Ctrl+N                   |
| Close tab           | Ctrl+Shift+W             |
| Close all tabs      | Ctrl+Q                   |
| Next / previous tab | Ctrl+PgDn / Ctrl+PgUp    |
| Move tab            | Ctrl+Shift+PgDn / PgUp   |
| Go to tab           | Alt+1 … Alt+9            |
| Copy / paste        | Ctrl+Shift+C / V         |
| Zoom                | Ctrl+plus / minus / 0    |
| Open link           | Ctrl+click               |
| All shortcuts       | Ctrl+?                   |

Ctrl+Shift+T, Ctrl+Shift+N and Ctrl+Shift+Q work too. The terminal handles
Ctrl+T, Ctrl+N and Ctrl+Q itself, so programs running inside it never receive
those keys. Ctrl+W is left alone, so the shell's delete-word still works.

## Tabs and windows

- Tabs have no close button, and closing one always asks first. You close a tab
  with Ctrl+Shift+W or by right-clicking the tab. Typing `exit` closes it
  without asking.
- Closing a window asks first if it has more than one tab or a running program.
- Ctrl+Q (or **Close All Tabs** in the menu) always asks, then closes every tab
  in every window.
- Drag a tab out of the window to give it its own window, or drag it into
  another window. Right-click a tab → **Move to New Window** does the same.
- The header bar always stays visible, so you can drag the window from it no
  matter how many tabs are open.
- New tabs open in the current tab's folder.

## Configuration

Optional file `~/.config/azyl-terminal/config.toml`:

```toml
font = "Adwaita Mono 11"
```

Colours live in `azyl_terminal/theme.py`: the azyl.ai background `#1A1917`,
and the lime `#DCFF2E` as the terminal's "green". Most distros draw the prompt
in green, so the prompt comes out lime.

## Project layout

```
azyl_terminal/
  application.py   app, global actions, About and Shortcuts dialogs
  window.py        header bar, tab bar, tab management, close confirmation
  tab.py           one terminal (VTE widget + shell process)
  theme.py         palette, font, CSS
data/              desktop entry, AppStream metadata, icon
packaging/fedora/  RPM spec
install.sh         per-user install
```

## Contributing

Issues are welcome. The license doesn't allow changing the code without
permission, so please open an issue before starting on anything.

## License

Source-available under the [PolyForm Strict License 1.0.0](LICENSE). Free for
noncommercial use: personal projects, research, education, charities and
government.

Commercial use needs a license: write to [wally@azyl.ai](mailto:wally@azyl.ai).
So do redistributing Azyl Terminal, changing it, or building something new from
its code, commercial or not.

Version 0.1.0 was first released under the GNU General Public License v3.0 or
later. Copies obtained under it keep it.
