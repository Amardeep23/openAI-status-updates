"""Add poller folder to path so local modules are importable."""
import sys
from pathlib import Path

poller_dir = Path(__file__).resolve().parent.parent
if str(poller_dir) not in sys.path:
    sys.path.insert(0, str(poller_dir))
