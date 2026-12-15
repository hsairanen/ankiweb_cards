import sys
from pathlib import Path

# Make bundled dependencies available
vendor_path = Path(__file__).resolve().parent / "vendor"

if vendor_path.is_dir():
    sys.path.append(str(vendor_path))

try:
    import aqt
except ImportError:
    pass
else:
    from .ui.menu_setup import setup

    setup()