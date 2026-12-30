# SPDX-FileCopyrightText: 2026 azyl.ai
# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0

import sys

from .application import Application


def main():
    return Application().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
