"""Compatibility entry point; implementation moved to reporting/summarize_vixstory_full_configs.py."""

import runpy
from pathlib import Path

# Keep functions available to historical importlib-based callers.
globals().update(runpy.run_path(str(Path(__file__).parent / "reporting/summarize_vixstory_full_configs.py"), run_name=__name__))
