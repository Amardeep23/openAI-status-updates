"""Add worker folder to path so local modules are importable."""
import sys
from pathlib import Path

worker_dir = Path(__file__).resolve().parent.parent
if str(worker_dir) not in sys.path:
    sys.path.insert(0, str(worker_dir))
