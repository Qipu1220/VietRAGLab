"""Compatibility entry point; implementation moved to recovery/recover_transform_failures.py."""

import runpy
from pathlib import Path

# Keep functions available to historical importlib-based callers.
globals().update(runpy.run_path(str(Path(__file__).parent / "recovery/recover_transform_failures.py"), run_name=__name__))
