"""Compatibility entry point; implementation moved to validation/verify_eval.py."""

import runpy
from pathlib import Path

# Keep functions available to historical importlib-based callers.
globals().update(runpy.run_path(str(Path(__file__).parent / "validation/verify_eval.py"), run_name=__name__))
