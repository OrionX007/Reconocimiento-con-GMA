from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "models/yolo11n.pt"
RUNS = ROOT / "models/entrenamientos"
CONFIG = ROOT / "data/config/yolo.json"


def device():
    import torch
    return "cuda:0" if torch.cuda.is_available() else "cpu"


def active_model():
    if CONFIG.exists():
        model = ROOT / json.loads(CONFIG.read_text("utf8"))["model"]
        if model.is_file() and model.resolve().is_relative_to(BASE.parent.resolve()):
            return model
    return BASE


def activate(model):
    temp = CONFIG.with_suffix(".tmp")
    temp.write_text(json.dumps({"model": str(model.relative_to(ROOT))}), "utf8")
    temp.replace(CONFIG)
