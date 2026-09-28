# SPDX-FileCopyrightText: 2026 azyl.ai
# SPDX-License-Identifier: GPL-3.0-or-later

import sys

from .application import Application


def main():
    return Application().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
