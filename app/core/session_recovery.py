
from datetime import datetime
from pathlib import Path

from app.core.analysis_controller import AnalysisController
from app.core.app_logger import get_logger


class SessionRecovery:

    def __init__(self):
        self.controller = AnalysisController()
        self.logger = get_logger()

    def recover_interrupted_sessions(self):
        recovered = []

        for session in self.controller.list_sessions():
            status = session.get("status")

            if status != "En ejecución":
                continue

            session_id = session.get("session_id", "")

            # Los identificadores generados por
            # create_session son UUID hexadecimales.
            if (
                len(session_id) != 32
                or any(
                    char not in "0123456789abcdef"
                    for char in session_id
                )
            ):
                self.logger.warning(
                    "Identificador de sesión inválido: %s",
                    session_id
                )
                continue

            folder = (
                self.controller.results_folder
                / session_id
            )

            try:
                self.controller.update_session(
                    folder,
                    status="Interrumpida",
                    error=(
                        "La aplicación terminó antes "
                        "de completar esta sesión."
                    )
                )

                recovered.append(session_id)

                self.logger.warning(
                    "Sesión recuperada: %s",
                    session_id
                )

            except Exception:
                self.logger.exception(
                    "No se pudo recuperar la sesión %s",
                    session_id
                )

        return recovered
