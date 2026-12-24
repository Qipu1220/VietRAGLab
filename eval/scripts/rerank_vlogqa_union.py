"""Compatibility entry point; implementation moved to runners/rerank_union.py."""

import runpy
from pathlib import Path

# Keep functions available to historical importlib-based callers.
globals().update(runpy.run_path(str(Path(__file__).parent / "runners/rerank_union.py"), run_name=__name__))
