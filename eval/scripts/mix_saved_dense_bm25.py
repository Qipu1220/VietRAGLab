"""Compatibility entry point; implementation moved to tuning/mix_saved_dense_bm25.py."""

import runpy
from pathlib import Path

# Keep functions available to historical importlib-based callers.
globals().update(runpy.run_path(str(Path(__file__).parent / "tuning/mix_saved_dense_bm25.py"), run_name=__name__))
