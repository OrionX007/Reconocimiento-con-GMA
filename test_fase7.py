
from pathlib import Path

from app.core.analysis_controller import (
    AnalysisController
)

base = Path(__file__).resolve().parent

production = (
    base / "data" / "samples"
    / "fase5" / "produccion"
)

backup = (
    base / "data" / "samples"
    / "fase5" / "respaldo"
)

controller = AnalysisController()

folder, session = controller.create_session(
    production_folder=production,
    backup_folder=backup,
    confidence=0.35,
    threshold=25,
    min_area=100
)

print("Sesión creada correctamente")
print("ID:", session["session_id"])
print("Estado:", session["status"])
print("Carpeta:", folder)
