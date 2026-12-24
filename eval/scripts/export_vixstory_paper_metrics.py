"""Compatibility entry point; implementation moved to reporting/export_vixstory_paper_metrics.py."""

import runpy
from pathlib import Path

# Keep functions available to historical importlib-based callers.
globals().update(runpy.run_path(str(Path(__file__).parent / "reporting/export_vixstory_paper_metrics.py"), run_name=__name__))
