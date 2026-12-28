import sys
from importlib.util import find_spec
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for folder in (ROOT / "app", ROOT / "src"):
    sys.path.insert(0, str(folder))

# The dashboard has its own environment (.venv-app). In the simulator's, these tests are left out.
collect_ignore = [] if find_spec("streamlit") else ["test_app.py"]
