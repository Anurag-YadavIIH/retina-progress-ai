"""Start the tracker: python -m src.tracker --automorph-python <path>"""

import argparse
import json
import threading
import webbrowser
from pathlib import Path

from src.tracker.app import create_app
from src.tracker.measure import ROOT, AutoMorph, find_problem

parser = argparse.ArgumentParser(description="Compare photos of the same eye over time.")
parser.add_argument("--automorph", type=Path, help="AutoMorph folder (default: ../AutoMorph)")
parser.add_argument("--automorph-python", type=Path,
                    help="Python of AutoMorph's environment. Remembered after the first time.")
parser.add_argument("--port", type=int, default=8321)
parser.add_argument("--no-browser", action="store_true")
args = parser.parse_args()

folder = ROOT / "outputs/tracker"
folder.mkdir(parents=True, exist_ok=True)
settings = folder / "settings.json"
saved = json.loads(settings.read_text(encoding="utf-8")) if settings.exists() else {}
for name in ("automorph", "automorph_python"):
    if getattr(args, name):
        saved[name] = str(getattr(args, name).resolve())
settings.write_text(json.dumps(saved, indent=1), encoding="utf-8")
automorph = Path(saved.get("automorph", ROOT.parent / "AutoMorph"))
python = Path(saved["automorph_python"]) if "automorph_python" in saved else None

problem = find_problem(automorph, python)
if problem:
    print(f"New photos cannot be measured yet. {problem}")
app = create_app(folder, AutoMorph(automorph, python), problem,
                 ROOT / "data/raw/GRAPE", ROOT / "outputs/grape")
address = f"http://127.0.0.1:{args.port}"
print(f"The tracker is at {address}. Press Ctrl+C to stop it.", flush=True)
if not args.no_browser:
    threading.Timer(1, webbrowser.open, [address]).start()
app.run("127.0.0.1", args.port, threaded=True)
