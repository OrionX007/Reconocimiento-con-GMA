
from pathlib import Path

from app.core.analysis_controller import AnalysisController
from app.core.alert_repository import AlertRepository


class SupervisionService:

    def __init__(self):
        self.controller = AnalysisController()
        self.repository = AlertRepository()

    def get_sessions(self):
        return self.controller.list_sessions()

    def get_statistics(self, sessions=None):
        if sessions is None:
            sessions = self.get_sessions()

        total = len(sessions)

        completed = sum(
            session.get("status") == "Completada"
            for session in sessions
        )

        errors = sum(
            session.get("status") == "Error"
            for session in sessions
        )

        cancelled = sum(
            session.get("status") == "Cancelada"
            for session in sessions
        )

        running = sum(
            session.get("status") == "En ejecución"
            for session in sessions
        )

        prepared = sum(
            session.get("status") == "Preparada"
            for session in sessions
        )

        alerts_imported = sum(
            int(session.get("alerts_imported") or 0)
            for session in sessions
        )

        alerts = self.repository.load()

        pending_alerts = sum(
            item.get("status") == "Pendiente"
            for item in alerts
        )

        validated_alerts = sum(
            item.get("status") == "Validada"
            for item in alerts
        )

        discarded_alerts = sum(
            item.get("status") == "Descartada"
            for item in alerts
        )

        return {
            "total": total,
            "completed": completed,
            "errors": errors,
            "cancelled": cancelled,
            "running": running,
            "prepared": prepared,
            "alerts_imported": alerts_imported,
            "pending_alerts": pending_alerts,
            "validated_alerts": validated_alerts,
            "discarded_alerts": discarded_alerts
        }

    def get_session_folder(self, session):
        session_id = str(
            session.get("session_id", "")
        )

        if not session_id:
            raise ValueError(
                "La sesión no tiene identificador."
            )

        folder = (
            self.controller.results_folder
            / session_id
        ).resolve()

        if folder.parent != (
            self.controller.results_folder.resolve()
        ):
            raise ValueError(
                "Identificador de sesión no válido."
            )

        if not folder.is_dir():
            raise FileNotFoundError(
                "No existe la carpeta de la sesión."
            )

        return folder

    def get_report_path(self, session, report_type):
        if report_type not in (
            "opencv_report",
            "yolo_report"
        ):
            raise ValueError(
                "Tipo de reporte no permitido."
            )

        report = session.get(report_type)

        if not report:
            return None

        path = Path(report).resolve()
        folder = self.get_session_folder(session)

        if not path.is_relative_to(folder):
            raise ValueError(
                "El reporte está fuera de la sesión."
            )

        if not path.is_file():
            return None

        return path
