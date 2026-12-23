"""Allow running via `python3 -m crosshair_lab`."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
