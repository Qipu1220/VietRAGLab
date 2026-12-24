"""Compatibility entry point; implementation moved to reporting/summarize_runs.py."""

import runpy
from pathlib import Path

# Keep functions available to historical importlib-based callers.
globals().update(runpy.run_path(str(Path(__file__).parent / "reporting/summarize_runs.py"), run_name=__name__))
