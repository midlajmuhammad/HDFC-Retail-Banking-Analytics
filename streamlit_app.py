"""Root entry point used by Streamlit Community Cloud."""

from pathlib import Path
import runpy


runpy.run_path(str(Path(__file__).resolve().parent / "dashboard" / "app.py"))
