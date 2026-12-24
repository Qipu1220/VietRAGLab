"""Compatibility entry point; implementation moved to reporting/summarize_vlogqa_full_methods.py."""

import runpy
from pathlib import Path

# Keep functions available to historical importlib-based callers.
globals().update(runpy.run_path(str(Path(__file__).parent / "reporting/summarize_vlogqa_full_methods.py"), run_name=__name__))
