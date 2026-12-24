"""Compatibility entry point; implementation moved to validation/docker_smoke.py."""

import runpy
from pathlib import Path

# Keep functions available to historical importlib-based callers.
globals().update(runpy.run_path(str(Path(__file__).parent / "validation/docker_smoke.py"), run_name=__name__))
