"""Compatibility entry point; implementation moved to tuning/grid_search_transform_fusion.py."""

import runpy
from pathlib import Path

# Keep functions available to historical importlib-based callers.
globals().update(runpy.run_path(str(Path(__file__).parent / "tuning/grid_search_transform_fusion.py"), run_name=__name__))
