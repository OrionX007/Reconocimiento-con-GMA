
from pathlib import Path

from PySide6.QtCore import QThread, Qt, QUrl
from PySide6.QtGui import QDesktopServices

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QProgressBar,
    QDoubleSpinBox,
    QSpinBox
)

from app.core.analysis_controller import AnalysisController
from app.core.integrated_analysis_worker import (
    IntegratedAnalysisWorker
)
from PySide6.QtWidgets import QMessageBox
from app.core.app_logger import get_logger

class IntegratedAnalysisPage(QWidget):

    def __init__(self):
        super().__init__()

        self.logger = get_logger()
        self.controller = AnalysisController()

        self.production_folder = None
        self.backup_folder = None
        self.session_folder = None

        self.thread = None
        self.worker = None

        self.create_ui()

    def create_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)

        title = QLabel("Análisis integrado")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Comparación OpenCV, reconocimiento YOLO "
            "y generación automática de alertas."
        )
        subtitle.setObjectName("pageSubtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Carpetas
        self.production_button = QPushButton(
            "Seleccionar Producción"
        )

        self.backup_button = QPushButton(
            "Seleccionar Respaldo"
        )

        self.production_label = QLabel(
            "Producción: sin seleccionar"
        )

        self.backup_label = QLabel(
            "Respaldo: sin seleccionar"
        )

        self.production_label.setWordWrap(True)
        self.backup_label.setWordWrap(True)

        layout.addWidget(self.production_button)
        layout.addWidget(self.production_label)

        layout.addWidget(self.backup_button)
        layout.addWidget(self.backup_label)

        # Configuración
        settings_layout = QHBoxLayout()

        settings_layout.addWidget(
            QLabel("Confianza YOLO:")
        )

        self.confidence_input = QDoubleSpinBox()
        self.confidence_input.setRange(0.05, 0.95)
        self.confidence_input.setSingleStep(0.05)
        self.confidence_input.setValue(0.35)

        settings_layout.addWidget(
            self.confidence_input
        )

        settings_layout.addWidget(
            QLabel("Umbral OpenCV:")
        )

        self.threshold_input = QSpinBox()
        self.threshold_input.setRange(0, 255)
        self.threshold_input.setValue(25)

        settings_layout.addWidget(
            self.threshold_input
        )

        settings_layout.addWidget(
            QLabel("Área mínima:")
        )

        self.min_area_input = QSpinBox()
        self.min_area_input.setRange(1, 1000000)
        self.min_area_input.setValue(100)

        settings_layout.addWidget(
            self.min_area_input
        )

        layout.addLayout(settings_layout)

        # Acciones
        actions = QHBoxLayout()

        self.start_button = QPushButton(
            "Iniciar análisis integrado"
        )

        self.cancel_button = QPushButton(
            "Cancelar"
        )

        self.open_button = QPushButton(
            "Abrir resultados"
        )

        self.start_button.setEnabled(False)
        self.cancel_button.setEnabled(False)
        self.open_button.setEnabled(False)

        actions.addWidget(self.start_button)
        actions.addWidget(self.cancel_button)
        actions.addWidget(self.open_button)

        layout.addLayout(actions)

        # Progreso
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        layout.addWidget(self.progress_bar)

        self.stage_label = QLabel(
            "Esperando inicio"
        )

        self.file_label = QLabel(
            "Archivo actual: ninguno"
        )

        self.result_label = QLabel(
            "No hay resultados todavía"
        )

        self.result_label.setWordWrap(True)

        layout.addWidget(self.stage_label)
        layout.addWidget(self.file_label)
        layout.addWidget(self.result_label)

        layout.addStretch()

        # Conexiones
        self.production_button.clicked.connect(
            self.select_production
        )

        self.backup_button.clicked.connect(
            self.select_backup
        )

        self.start_button.clicked.connect(
            self.start_analysis
        )

        self.cancel_button.clicked.connect(
            self.cancel_analysis
        )

        self.open_button.clicked.connect(
            self.open_results
        )

    def select_production(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar Producción"
        )

        if folder:
            self.production_folder = folder
            self.production_label.setText(
                f"Producción: {folder}"
            )
            self.update_start_button()

    def select_backup(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar Respaldo"
        )

        if folder:
            self.backup_folder = folder
            self.backup_label.setText(
                f"Respaldo: {folder}"
            )
            self.update_start_button()

    def update_start_button(self):
        self.start_button.setEnabled(
            bool(
                self.production_folder
                and self.backup_folder
                and self.thread is None
            )
        )

    def set_running_controls(self, running):
        self.production_button.setEnabled(
            not running
        )

        self.backup_button.setEnabled(
            not running
        )

        self.confidence_input.setEnabled(
            not running
        )

        self.threshold_input.setEnabled(
            not running
        )

        self.min_area_input.setEnabled(
            not running
        )

        self.start_button.setEnabled(False)
        self.cancel_button.setEnabled(running)

    def start_analysis(self):

        # Evitar iniciar dos análisis simultáneos.
        thread = getattr(self, "thread", None)

        if thread is not None and thread.isRunning():
            QMessageBox.warning(
                self,
                "Análisis en ejecución",
                "Ya existe un análisis integrado activo."
            )
            return

        if self.thread is not None:
            return

        try:
            folder, session = (
                self.controller.create_session(
                    production_folder=(
                        self.production_folder
                    ),
                    backup_folder=(
                        self.backup_folder
                    ),
                    confidence=(
                        self.confidence_input.value()
                    ),
                    threshold=(
                        self.threshold_input.value()
                    ),
                    min_area=(
                        self.min_area_input.value()
                    )
                )
            )

        except (OSError, ValueError) as exc:
            QMessageBox.warning(
                self,
                "No se pudo iniciar",
                str(exc)
            )
            return

        self.session_folder = folder

        self.progress_bar.setValue(0)
        self.open_button.setEnabled(False)

        self.result_label.setText(
            f"Sesión: {session['session_id']}"
        )

        self.stage_label.setText(
            "Preparando análisis..."
        )

        self.file_label.setText(
            "Archivo actual: ninguno"
        )

        self.set_running_controls(True)

        self.thread = QThread(self)

        self.worker = IntegratedAnalysisWorker(
            folder
        )

        self.worker.moveToThread(self.thread)

        self.thread.started.connect(
            self.worker.run
        )

        self.worker.progress.connect(
            self.progress_bar.setValue
        )

        self.worker.stage_changed.connect(
            self.stage_label.setText
        )

        self.worker.current_file.connect(
            self.show_current_file
        )

        self.worker.completed.connect(
            self.on_completed
        )

        self.worker.cancelled.connect(
            self.on_cancelled
        )

        self.worker.error.connect(
            self.on_error
        )

        self.worker.finished.connect(
            self.thread.quit
        )

        self.worker.finished.connect(
            self.worker.deleteLater
        )

        self.thread.finished.connect(
            self.on_thread_finished
        )

        self.thread.finished.connect(
            self.thread.deleteLater
        )

        self.thread.start()

    def show_current_file(self, filename):
        self.file_label.setText(
            f"Archivo actual: {filename}"
        )

    def cancel_analysis(self):
        if self.worker is None:
            return

        self.cancel_button.setEnabled(False)
        self.stage_label.setText(
            "Solicitando cancelación..."
        )

        self.worker.request_cancel()

    def on_completed(self, session):
        self.progress_bar.setValue(100)

        self.stage_label.setText(
            "Análisis integrado completado"
        )

        self.result_label.setText(
            "Análisis completado correctamente.\n"
            f"Alertas nuevas: "
            f"{session['alerts_imported']}\n"
            f"Sesión: {session['session_id']}"
        )

        self.open_button.setEnabled(True)

        QMessageBox.information(
            self,
            "Proceso completado",
            "OpenCV y YOLO finalizaron.\n"
            "Las alertas se importaron en Señales.\n\n"
            "Abre Señales y pulsa Actualizar alertas."
        )

    def on_cancelled(self, folder):
        self.stage_label.setText(
            "Análisis cancelado"
        )

        self.result_label.setText(
            "La sesión fue cancelada. "
            "Pueden existir resultados parciales."
        )

        self.open_button.setEnabled(
            bool(self.session_folder)
        )

    def on_error(self, message):
        self.stage_label.setText(
            "Error durante el análisis"
        )

        self.result_label.setText(message)

        self.open_button.setEnabled(
            bool(self.session_folder)
        )

        QMessageBox.critical(
            self,
            "Error de análisis",
            message
        )

    def on_thread_finished(self):
        self.thread = None
        self.worker = None

        self.set_running_controls(False)
        self.update_start_button()

    def open_results(self):
        if not self.session_folder:
            return

        folder = Path(self.session_folder)

        if folder.is_dir():
            QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(folder))
            )
