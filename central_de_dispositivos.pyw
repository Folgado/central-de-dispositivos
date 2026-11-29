"""Starts Device Hub (no console window)."""
import os
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from central.app import main
    codigo = main()
except Exception:   # pythonw has no console: keep the error somewhere people can find it
    pasta = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "CentralDeDispositivos"
    pasta.mkdir(parents=True, exist_ok=True)
    with open(pasta / "erro.log", "a", encoding="utf-8") as f:
        f.write(f"--- {sys.argv[1:]}\n{traceback.format_exc()}\n")
    raise
sys.exit(codigo)
