"""Start Caleon from the project folder:  python start.py"""
import runpy
import sys
from pathlib import Path

ui = Path(__file__).resolve().parent / "caleon_ui"
sys.path.insert(0, str(ui))
runpy.run_path(str(ui / "server.py"), run_name="__main__")
