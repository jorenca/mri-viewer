import sys
from pathlib import Path


def resource_path(relative_path: str | Path) -> Path:
    """Get absolute path to resource, works for dev and for PyInstaller."""
    if hasattr(sys, '_MEIPASS'):
        # We are running in a PyInstaller bundle, points to _internal (in onedir mode)
        base_path = Path(sys._MEIPASS)
    else:
        # We are running in a normal Python environment
        base_path = Path(__file__).parent.parent

    return base_path / 'resources' / 'runtime' / relative_path
