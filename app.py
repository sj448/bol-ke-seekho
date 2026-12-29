"""Entry point for Vercel, which looks for `app` in a top-level app.py.

The real app is in src/bol_ke_seekho/app.py.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from bol_ke_seekho.app import app  # noqa: E402
