
from pathlib import Path
from datetime import datetime
from threading import Event

from PySide6.QtCore import QObject, Signal, Slot

from app.core.analysis_controller import AnalysisController
from app.core.alert_repository import AlertRepository
from app.ai.alert_engine import AlertEngine
from app.ai.batch_detection_worker import BatchDetectionWorker
from app.image.batch_image_worker import BatchImageWorker
from app.core.app_logger import get_logger
from app.core.report_validator import ReportValidator
from app.core.performance_monitor import PerformanceMonitor


class IntegratedAnalysisWorker(QObject):

    progress = Signal(int)
    stage_changed = Signal(str)
    current_file = Signal(str)

    completed = Signal(dict)
    cancelled = Signal(str)
    error = Signal(str)
    finished = Signal()

    def __init__(self, session_folder):
        super().__init__()

        self.session_folder = Path(session_folder)
        self.cancel_event = Event()
        self.active_worker = None

        self.controller = AnalysisController()

        self.logger = get_logger()
        self.validator = ReportValidator()
        self.performance_monitor = None

    def request_cancel(self):
        self.cancel_event.set()

        worker = self.active_worker

        if worker is not None:
            worker.request_cancel()

        self.logger.info(
            "Cancelación solicitada: %s",
            self.session_folder.name
        )

    def execute_stage(
        self,
        worker,
        stage_name,
        progress_start,
        progress_end
    ):
        result = {
            "completed": None,
            "cancelled": False,
            "error": None
        }

        self.active_worker = worker

        def on_completed(*args):
            result["completed"] = args

        def on_cancelled(*args):
            result["cancelled"] = True

        def on_error(message):
            result["error"] = message

        def on_progress(value):
            percentage = (
                progress_start
                + (progress_end - progress_start)
                * value / 100
            )

            self.progress.emit(int(percentage))

        worker.completed.connect(on_completed)
        worker.cancelled.connect(on_cancelled)
        worker.error.connect(on_error)
        worker.progress.connect(on_progress)

        worker.current_file.connect(
            self.current_file.emit
        )

        self.stage_changed.emit(stage_name)

        try:
            if self.cancel_event.is_set():
                return None

            # Se ejecuta dentro del hilo del
            # orquestador, no en el hilo gráfico.
            worker.run()

        finally:
            self.active_worker = None

        if result["error"] is not None:
            raise RuntimeError(result["error"])

        if result["cancelled"] or self.cancel_event.is_set():
            return None

        if result["completed"] is None:
            raise RuntimeError(
                f"La etapa {stage_name} "
                "no devolvió resultados."
            )

        return result["completed"]

    def _finish_performance_report(self):
        """Guarda métricas sin ocultar errores del análisis principal."""
        monitor = self.performance_monitor
        if monitor is None:
            return

        try:
            monitor.finish()
            path = monitor.save_report()
            self.logger.info("Métricas guardadas: %s", path)
        except Exception:
            self.logger.exception(
                "No se pudo guardar rendimiento.json: %s",
                self.session_folder.name
            )

    @Slot()
    def run(self):
        try:
            self.performance_monitor = PerformanceMonitor(
                self.session_folder
            )
            self.performance_monitor.start()

            session = self.controller.load_session(
                self.session_folder
            )

            self.logger.info(
                "Iniciando análisis integrado: %s",
                session["session_id"]
            )

            production = Path(
                session["production_folder"]
            )

            backup = Path(
                session["backup_folder"]
            )

            settings = session["settings"]

            self.controller.update_session(
                self.session_folder,
                status="En ejecución"
            )

            # ==================================
            # ETAPA 1: OPENCV
            # ==================================

            opencv_worker = BatchImageWorker(
                production_folder=production,
                backup_folder=backup,
                output_folder=(
                    self.session_folder / "opencv"
                ),
                threshold=settings["threshold"],
                min_area=settings["min_area"]
            )

            self.performance_monitor.start_stage("opencv")
            try:
                opencv_result = self.execute_stage(
                    opencv_worker,
                    "Comparación visual con OpenCV",
                    0,
                    45
                )
            finally:
                self.performance_monitor.finish_stage("opencv")

            if opencv_result is None:
                self.finish_cancelled()
                return

            _, opencv_folder = opencv_result

            opencv_report = (
                Path(opencv_folder) / "resultados.json"
            )

            self.validator.validate(
                opencv_report,
                "opencv"
            )

            self.logger.info(
                "Reporte OpenCV validado: %s",
                opencv_report
            )

            self.controller.update_session(
                self.session_folder,
                opencv_report=str(opencv_report.resolve())
            )

            # ==================================
            # ETAPA 2: YOLO
            # ==================================

            yolo_worker = BatchDetectionWorker(
                input_folder=production,
                output_folder=(
                    self.session_folder / "yolo"
                ),
                confidence=settings["confidence"]
            )

            self.performance_monitor.start_stage("yolo")
            try:
                yolo_result = self.execute_stage(
                    yolo_worker,
                    "Reconocimiento mediante YOLO",
                    45,
                    90
                )
            finally:
                self.performance_monitor.finish_stage("yolo")

            if yolo_result is None:
                self.finish_cancelled()
                return

            _, yolo_folder = yolo_result

            yolo_report = (
                Path(yolo_folder)
                / "detecciones.json"
            )

            self.validator.validate(
                yolo_report,
                "yolo"
            )

            self.logger.info(
                "Reporte YOLO validado: %s",
                yolo_report
            )

            self.controller.update_session(
                self.session_folder,
                yolo_report=str(yolo_report)
            )

            # ==================================
            # ETAPA 3: ALERTAS
            # ==================================

            if self.cancel_event.is_set():
                self.finish_cancelled()
                return

            self.stage_changed.emit(
                "Generando e importando alertas"
            )

            self.performance_monitor.start_stage("alertas")
            try:
                engine = AlertEngine()
                repository = AlertRepository()

                alerts = engine.generate_alerts(
                    yolo_report
                )

                if self.cancel_event.is_set():
                    self.finish_cancelled()
                    return

                added = repository.add_alerts(
                    alerts
                )

                if self.cancel_event.is_set():
                    self.finish_cancelled()
                    return
            finally:
                self.performance_monitor.finish_stage("alertas")

            self.progress.emit(100)

            final_session = (
                self.controller.update_session(
                    self.session_folder,
                    status="Completada",
                    alerts_imported=added,
                    completed_at=(
                        datetime.now().isoformat(
                            timespec="seconds"
                        )
                    )
                )
            )

            self.logger.info(
                "Sesión completada: %s | Alertas nuevas: %s",
                final_session["session_id"],
                added
            )

            # Guardar métricas antes de notificar la finalización.
            self._finish_performance_report()
            self.completed.emit(final_session)

        except Exception as exc:

            self.logger.exception(
                "Error en la sesión: %s",
                self.session_folder.name
            )
            try:
                self.controller.update_session(
                    self.session_folder,
                    status="Error",
                    error=str(exc)
                )
            except Exception:
                pass

            self.error.emit(str(exc))

        finally:
            # También guarda tiempos parciales si hubo error o cancelación.
            self._finish_performance_report()
            self.finished.emit()

    def finish_cancelled(self):
        self.controller.update_session(
            self.session_folder,
            status="Cancelada"
        )

        self.cancelled.emit(
            str(self.session_folder)
        )

        self.logger.warning(
            "Sesión cancelada: %s",
            self.session_folder.name
        )
