from __future__ import annotations

import sys
from pathlib import Path

try:
    from .ui.app_gui import AppGUI
except ImportError:
    # Allow running as: python app/main.py from project root
    project_root = Path(__file__).resolve().parents[1]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    from app.ui.app_gui import AppGUI  # type: ignore


def main() -> None:
    app = AppGUI()
    app.mainloop()

if __name__ == '__main__':
    main()


