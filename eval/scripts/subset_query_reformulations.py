"""Compatibility entry point; implementation moved to common/subset_query_reformulations.py."""

import runpy
from pathlib import Path

# Keep functions available to historical importlib-based callers.
globals().update(runpy.run_path(str(Path(__file__).parent / "common/subset_query_reformulations.py"), run_name=__name__))
