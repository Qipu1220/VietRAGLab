"""Compatibility entry point; implementation moved to status/run_status.py."""

import runpy
from pathlib import Path

# Keep functions available to historical importlib-based callers.
globals().update(runpy.run_path(str(Path(__file__).parent / "status/run_status.py"), run_name=__name__))
