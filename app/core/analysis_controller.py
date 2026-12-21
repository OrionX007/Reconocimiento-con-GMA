
import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4


class AnalysisController:
    """
    Prepara y registra las ejecuciones
    del análisis integrado.
    """

    def __init__(self):
        self.project_root = (
            Path(__file__).resolve().parents[2]
        )

        self.results_folder = (
            self.project_root
            / "data"
            / "results"
            / "fase7"
        )

        self.results_folder.mkdir(
            parents=True,
            exist_ok=True
        )

    def create_session(
        self,
        production_folder,
        backup_folder,
        confidence=0.35,
        threshold=25,
        min_area=100
    ):
        production = Path(
            production_folder
        ).resolve()

        backup = Path(
            backup_folder
        ).resolve()

        if not production.is_dir():
            raise ValueError(
                "La carpeta de Producción no existe."
            )

        if not backup.is_dir():
            raise ValueError(
                "La carpeta de Respaldo no existe."
            )

        if production == backup:
            raise ValueError(
                "Producción y Respaldo deben "
                "ser carpetas diferentes."
            )

        if not 0.05 <= confidence <= 0.95:
            raise ValueError(
                "Confianza fuera de rango."
            )

        if not 0 <= threshold <= 255:
            raise ValueError(
                "Umbral fuera de rango."
            )

        if min_area < 1:
            raise ValueError(
                "El área mínima debe ser positiva."
            )

        session_id = uuid4().hex

        session_folder = (
            self.results_folder / session_id
        )

        session_folder.mkdir(
            parents=True,
            exist_ok=False
        )

        session = {
            "session_id": session_id,
            "created_at": datetime.now().isoformat(
                timespec="seconds"
            ),
            "status": "Preparada",
            "production_folder": str(production),
            "backup_folder": str(backup),
            "settings": {
                "confidence": confidence,
                "threshold": threshold,
                "min_area": min_area
            },
            "opencv_report": None,
            "yolo_report": None,
            "alerts_imported": 0
        }

        self.save_session(
            session_folder,
            session
        )

        return session_folder, session

    def save_session(self, folder, session):
        folder = Path(folder)

        metadata_path = (
            folder / "session.json"
        )

        with metadata_path.open(
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                session,
                file,
                indent=2,
                ensure_ascii=False
            )

    def load_session(self, folder):
        metadata_path = (
            Path(folder) / "session.json"
        )

        with metadata_path.open(
            "r",
            encoding="utf-8"
        ) as file:
            return json.load(file)

    
    def update_session(self, folder, **changes):
        folder = Path(folder).resolve()

        if folder.parent != self.results_folder.resolve():
            raise ValueError(
                "La sesión no pertenece a Fase 7."
            )

        session = self.load_session(folder)

        allowed = {
            "status",
            "opencv_report",
            "yolo_report",
            "alerts_imported",
            "error",
            "completed_at"
        }

        unknown = set(changes) - allowed

        if unknown:
            raise ValueError(
                f"Campos no permitidos: {unknown}"
            )

        session.update(changes)

        # Evitar dejar session.json incompleto.
        import os
        import tempfile

        temporary = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=folder,
                prefix=".session_",
                suffix=".tmp",
                delete=False
            ) as file:
                temporary = Path(file.name)

                json.dump(
                    session,
                    file,
                    indent=2,
                    ensure_ascii=False
                )

                file.flush()
                os.fsync(file.fileno())

            os.replace(
                temporary,
                folder / "session.json"
            )

        finally:
            if temporary and temporary.exists():
                temporary.unlink()

        return session


    def list_sessions(self):
        sessions = []

        for folder in self.results_folder.iterdir():
            if not folder.is_dir():
                continue

            metadata = folder / "session.json"

            if not metadata.is_file():
                continue

            try:
                session = self.load_session(folder)
                sessions.append(session)
            except (OSError, ValueError):
                continue

        return sorted(
            sessions,
            key=lambda item: item.get(
                "created_at", ""
            ),
            reverse=True
        )
