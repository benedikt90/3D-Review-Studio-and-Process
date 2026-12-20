"""Keep existing Studio commands pointed at the shared Blender audit."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parents[1] / "skills/reconstruct-building/scripts/audit.py"), run_name="__main__")
