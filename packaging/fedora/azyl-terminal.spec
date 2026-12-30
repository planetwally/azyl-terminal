# SPDX-FileCopyrightText: 2026 azyl.ai
# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0

Name:           azyl-terminal
Version:        0.1.0
Release:        1%{?dist}
Summary:        Clean, minimal, GPU-accelerated terminal for GNOME

License:        LicenseRef-PolyForm-Strict-1.0.0
URL:            https://github.com/planetwally/azyl-terminal
Source:         %{url}/archive/v%{version}/%{name}-%{version}.tar.gz

BuildArch:      noarch
BuildRequires:  python3-devel
BuildRequires:  desktop-file-utils
BuildRequires:  appstream

Requires:       gtk4
Requires:       libadwaita >= 1.8
Requires:       vte291-gtk4 >= 0.78
Requires:       python3-gobject
Requires:       hicolor-icon-theme

%description
A terminal that stays out of your way. Azyl Terminal is built with GTK 4,
libadwaita and VTE, so it looks and feels like part of GNOME, and all drawing
happens on the GPU. It has tabs that can't be closed by accident and that can
be dragged between windows.

%prep
%autosetup

%generate_buildrequires
%pyproject_buildrequires

%build
%pyproject_wheel

%install
%pyproject_install
%pyproject_save_files -l azyl_terminal

sed 's|@BINDIR@|%{_bindir}|g' data/ai.azyl.Terminal.desktop.in > ai.azyl.Terminal.desktop
desktop-file-install --dir=%{buildroot}%{_datadir}/applications ai.azyl.Terminal.desktop
install -Dpm 0644 data/icons/ai.azyl.Terminal.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/ai.azyl.Terminal.svg
install -Dpm 0644 data/ai.azyl.Terminal.metainfo.xml \
    %{buildroot}%{_metainfodir}/ai.azyl.Terminal.metainfo.xml

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/ai.azyl.Terminal.desktop
appstreamcli validate --no-net %{buildroot}%{_metainfodir}/ai.azyl.Terminal.metainfo.xml

%files -f %{pyproject_files}
%doc README.md
%{_bindir}/azyl-terminal
%{_datadir}/applications/ai.azyl.Terminal.desktop
%{_datadir}/icons/hicolor/scalable/apps/ai.azyl.Terminal.svg
%{_metainfodir}/ai.azyl.Terminal.metainfo.xml

%changelog
* Mon Sep 28 2026 planetwally <wk@qpgf.com> - 0.1.0-1
- First release
