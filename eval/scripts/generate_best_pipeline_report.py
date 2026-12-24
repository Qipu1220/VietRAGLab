"""Compatibility entry point; implementation moved to reporting/generate_best_pipeline_report.py."""

import runpy
from pathlib import Path

# Keep functions available to historical importlib-based callers.
globals().update(runpy.run_path(str(Path(__file__).parent / "reporting/generate_best_pipeline_report.py"), run_name=__name__))
