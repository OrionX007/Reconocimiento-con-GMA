
from pathlib import Path

import cv2

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QDoubleSpinBox
)

from app.ui.training import TrainingPanel
from app.ui.reference_panel import ReferencePanel
from PySide6.QtWidgets import QTabWidget, QSizePolicy
from app.ai.object_detector import ObjectDetector

from PySide6.QtCore import QThread, QUrl
from PySide6.QtGui import QDesktopServices

from PySide6.QtWidgets import (
    QGroupBox,
    QProgressBar
)

from app.ai.batch_detection_worker import BatchDetectionWorker


class AIDetectionPage(QWidget):

    def __init__(self):
        super().__init__()

        self.detector = None
        self.image_path = None

        # ==========================================
        # VARIABLES DE DETECCIÓN MASIVA
        # ==========================================

        self.batch_input_folder = None

        self.batch_thread = None
        self.batch_worker = None

        self.batch_running = False

        self.batch_results = []
        self.batch_report_folder = None

        self.create_ui()

    def create_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)

        title = QLabel("Reconocimiento mediante IA")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Detección de objetos mediante YOLO."
        )
        subtitle.setObjectName("pageSubtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        tabs = QTabWidget()
        layout.addWidget(tabs)
        single = QWidget()
        layout = QVBoxLayout(single)
        tabs.addTab(single, "Imagen")
        self.training = TrainingPanel()
        self.training.model_changed.connect(self.reset_detector)
        self.subtitle = subtitle
        self.reset_detector()

        # Selección de imagen
        actions = QHBoxLayout()

        self.select_button = QPushButton(
            "Seleccionar imagen"
        )

        self.detect_button = QPushButton(
            "Detectar objetos"
        )
        self.detect_button.setEnabled(False)

        actions.addWidget(self.select_button)
        actions.addWidget(self.detect_button)

        actions.addWidget(
            QLabel("Confianza mínima:")
        )

        self.confidence_input = QDoubleSpinBox()
        self.confidence_input.setRange(0.05, 0.95)
        self.confidence_input.setSingleStep(0.05)
        self.confidence_input.setValue(0.35)

        actions.addWidget(self.confidence_input)
        actions.addStretch()

        layout.addLayout(actions)

        self.image_name_label = QLabel(
            "Ninguna imagen seleccionada"
        )
        layout.addWidget(self.image_name_label)

        # Vista previa
        previews = QHBoxLayout()

        self.original_preview = QLabel(
            "Imagen original"
        )
        self.annotated_preview = QLabel(
            "Detecciones de IA"
        )

        for preview in [
            self.original_preview,
            self.annotated_preview
        ]:
            preview.setAlignment(Qt.AlignCenter)
            preview.setMinimumSize(280, 220)
            preview.setStyleSheet(
                "border: 1px solid #555; "
                "border-radius: 5px;"
            )

        previews.addWidget(
            self.original_preview
        )

        previews.addWidget(
            self.annotated_preview
        )

        layout.addLayout(previews, 1)

        # Tabla de objetos detectados
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(3)

        self.results_table.setHorizontalHeaderLabels([
            "Objeto",
            "Confianza",
            "Coordenadas"
        ])

        self.results_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        layout.addWidget(self.results_table, 1)

        # ==========================================
        # DETECCIÓN MASIVA CON YOLO
        # ==========================================

        batch_group = QGroupBox(
            "Detección masiva de objetos"
        )

        batch_layout = QVBoxLayout(batch_group)

        # Selección de carpeta
        folder_layout = QHBoxLayout()

        self.batch_folder_button = QPushButton(
            "Seleccionar carpeta de imágenes"
        )

        self.batch_folder_label = QLabel(
            "Ninguna carpeta seleccionada"
        )

        self.batch_folder_label.setWordWrap(True)

        folder_layout.addWidget(
            self.batch_folder_button
        )

        folder_layout.addWidget(
            self.batch_folder_label, 1
        )

        batch_layout.addLayout(folder_layout)

        # Botones de control
        batch_actions = QHBoxLayout()

        self.batch_start_button = QPushButton(
            "Iniciar detección masiva"
        )

        self.batch_start_button.setEnabled(False)

        self.batch_cancel_button = QPushButton(
            "Cancelar análisis"
        )

        self.batch_cancel_button.setEnabled(False)

        batch_actions.addWidget(
        self.batch_start_button
        )

        batch_actions.addWidget(
            self.batch_cancel_button
        )

        batch_actions.addStretch()

        batch_layout.addLayout(batch_actions)

        # Barra de progreso
        self.batch_progress = QProgressBar()
        self.batch_progress.setRange(0, 100)
        self.batch_progress.setValue(0)

        batch_layout.addWidget(
        self.batch_progress
        )

        # Archivo actual
        self.batch_current_label = QLabel(
            "Esperando inicio del análisis"
        )

        batch_layout.addWidget(
            self.batch_current_label
        )

        # Resumen de resultados
        self.batch_summary_label = QLabel(
            "Procesadas: 0 | "
            "Con detecciones: 0 | "
            "Sin detecciones: 0 | "
            "Errores: 0"
        )

        self.batch_summary_label.setWordWrap(True)

        batch_layout.addWidget(
            self.batch_summary_label
        )

        # Abrir resultados
        self.batch_open_button = QPushButton(
            "Abrir carpeta de resultados"
        )

        self.batch_open_button.setEnabled(False)

        batch_layout.addWidget(
            self.batch_open_button
        )

        tabs.addTab(batch_group, "Por carpeta")
        self.references = ReferencePanel()
        self.references.changed.connect(self.reset_detector)
        tabs.addTab(self.references, "Dibujar referencias")
        tabs.addTab(self.training, "Entrenar YOLO")

        # Conectar botones
        self.batch_folder_button.clicked.connect(
            self.select_batch_folder
        )

        self.batch_start_button.clicked.connect(
            self.start_batch_detection
        )

        self.batch_cancel_button.clicked.connect(
            self.cancel_batch_detection
        )

        self.batch_open_button.clicked.connect(
            self.open_batch_results
        )
        # ========================================

        self.status_label = QLabel(
            "Preparado para seleccionar una imagen"
        )

        layout.addWidget(self.status_label)

        # Conexiones
        self.select_button.clicked.connect(
            self.select_image
        )

        self.detect_button.clicked.connect(
            self.detect_objects
        )

    def select_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen",
            "",
            "Imágenes (*.jpg *.jpeg *.png "
            "*.bmp *.webp *.tif *.tiff)"
        )

        if not path:
            return

        self.image_path = path

        self.image_name_label.setText(
            Path(path).name
        )

        self.detect_button.setEnabled(True)

        for preview in (self.original_preview, self.annotated_preview):
            if hasattr(preview, "source"):
                del preview.source
        self.original_preview.clear()
        self.original_preview.setText(
            "Imagen seleccionada"
        )

        self.annotated_preview.clear()
        self.annotated_preview.setText(
            "Esperando detección"
        )

        self.results_table.setRowCount(0)

        self.status_label.setText(
            "Imagen lista para analizar"
        )

    def detect_objects(self):
        if not self.image_path:
            return

        self.detect_button.setEnabled(False)
        self.status_label.setText(
            "Procesando imagen con YOLO..."
        )

        try:
            # Carga diferida para no ralentizar
            # el inicio de la aplicación.
            if self.detector is None:
                self.detector = ObjectDetector()

            result = self.detector.detect(
                self.image_path,
                confidence=self.confidence_input.value()
            )

            self.show_image(
                self.original_preview,
                result["original"]
            )

            self.show_image(
                self.annotated_preview,
                result["annotated"]
            )

            self.show_detections(
                result["detections"]
            )

            self.status_label.setText(
                f"Detección completada: "
                f"{result['count']} objetos"
            )

        except Exception as error:
            self.status_label.setText(
                "Error durante la detección"
            )

            QMessageBox.critical(
                self,
                "Error de IA",
                str(error)
            )

        finally:
            self.detect_button.setEnabled(True)
    
    def select_batch_folder(self):

        if self.batch_running:
            return

        folder = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta para detección IA"
        )

        if not folder:
            return

        self.batch_input_folder = folder

        self.batch_folder_label.setText(folder)

        self.clear_batch_results()
        self.update_batch_start_button()

    def clear_batch_results(self):

        self.batch_results = []
        self.batch_report_folder = None

        self.batch_progress.setValue(0)

        self.batch_current_label.setText(
            "Esperando inicio del análisis"
        )

        self.batch_summary_label.setText(
            "Procesadas: 0 | "
            "Con detecciones: 0 | "
            "Sin detecciones: 0 | "
            "Errores: 0"
        )

        self.batch_open_button.setEnabled(False)

    def update_batch_start_button(self):

        ready = bool(self.batch_input_folder)

        self.batch_start_button.setEnabled(
            ready
            and not self.batch_running
            and self.batch_thread is None
        )

    def reset_detector(self):
        self.detector = None
        self.subtitle.setText(self.training.description())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        for label in (self.original_preview, self.annotated_preview):
            if hasattr(label, "source"):
                label.setPixmap(label.source.scaled(label.size(), Qt.KeepAspectRatio))

    def show_image(self, label, image):
        rgb = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2RGB
        )

        height, width, channels = rgb.shape

        qimage = QImage(
            rgb.data,
            width,
            height,
            channels * width,
            QImage.Format_RGB888
        ).copy()

        pixmap = QPixmap.fromImage(qimage)

        label.source = pixmap
        label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        label.setPixmap(
            pixmap.scaled(
                label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
        )

    def show_detections(self, detections):
        self.results_table.setRowCount(
            len(detections)
        )

        for row, item in enumerate(detections):
            values = [
                item["class_name"],
                f"{item['confidence']:.2%}",
                str(item["bbox"])
            ]

            for column, value in enumerate(values):
                self.results_table.setItem(
                    row,
                    column,
                    QTableWidgetItem(value)
                )
    
    def start_batch_detection(self):

        if self.batch_running or self.batch_thread is not None:
            return

        if not self.batch_input_folder:
            QMessageBox.warning(
                self,
                "Carpeta faltante",
                "Selecciona una carpeta de imágenes."
            )
            return

        input_folder = Path(
            self.batch_input_folder
        ).resolve()

        if not input_folder.is_dir():
            QMessageBox.warning(
                self,
                "Carpeta incorrecta",
                "La carpeta seleccionada no existe."
            )
            return

        self.clear_batch_results()

        project_root = (
            Path(__file__).resolve().parents[2]
        )

        output_folder = (
            project_root
            / "data"
            / "results"
            / "fase6"
        )

        self.batch_running = True

        self.batch_start_button.setEnabled(False)
        self.batch_cancel_button.setEnabled(True)
        self.batch_folder_button.setEnabled(False)

        # Evitar dos inferencias simultáneas
        # desde la misma página.
        self.select_button.setEnabled(False)
        self.detect_button.setEnabled(False)

        self.batch_current_label.setText(
            "Preparando modelo YOLO..."
        )

        # Crear hilo
        self.batch_thread = QThread(self)

        # Crear worker
        self.batch_worker = BatchDetectionWorker(
            input_folder=input_folder,
            output_folder=output_folder,
            confidence=self.confidence_input.value()
        )

        self.batch_worker.moveToThread(
            self.batch_thread
        )

        # Iniciar procesamiento
        self.batch_thread.started.connect(
            self.batch_worker.run
        )

        # Progreso
        self.batch_worker.progress.connect(
            self.batch_progress.setValue
        )

        self.batch_worker.current_file.connect(
            self.on_batch_current_file
        )

        # Resultados
        self.batch_worker.completed.connect(
            self.on_batch_completed
        )

        self.batch_worker.cancelled.connect(
            self.on_batch_cancelled
        )

        self.batch_worker.error.connect(
            self.on_batch_error
        )

        # Limpieza del hilo
        self.batch_worker.finished.connect(
            self.batch_thread.quit
        )

        self.batch_worker.finished.connect(
            self.batch_worker.deleteLater
        )

        self.batch_thread.finished.connect(
            self.on_batch_thread_finished
        )

        self.batch_thread.finished.connect(
            self.batch_thread.deleteLater
        )

        self.batch_thread.start()

    def on_batch_current_file(self, filename):

        self.batch_current_label.setText(
            f"Procesando: {filename}"
        )

    
    def on_batch_completed(self, results, report_folder):

        self.batch_results = results
        self.batch_report_folder = report_folder

        detected = sum(
            item["status"] == "Detectado"
            for item in results
        )

        no_detections = sum(
            item["status"] == "Sin detecciones"
            for item in results
        )

        errors = sum(
            item["status"] == "Error"
            for item in results
        )

        self.batch_summary_label.setText(
            f"Procesadas: {len(results)} | "
            f"Con detecciones: {detected} | "
            f"Sin detecciones: {no_detections} | "
            f"Errores: {errors}"
        )

        self.batch_progress.setValue(100)

        self.batch_current_label.setText(
            "Detección masiva completada"
        )

        self.batch_open_button.setEnabled(True)

        QMessageBox.information(
            self,
            "Análisis completado",
            f"Se procesaron {len(results)} imágenes.\n\n"
            f"Con detecciones: {detected}\n"
            f"Sin detecciones: {no_detections}\n"
            f"Errores: {errors}\n\n"
            f"Resultados:\n{report_folder}"
        )

    def cancel_batch_detection(self):

        if (
            not self.batch_running
            or self.batch_worker is None
        ):
            return

        self.batch_cancel_button.setEnabled(False)

        self.batch_current_label.setText(
            "Solicitando cancelación..."
        )

        self.batch_worker.request_cancel()

    def on_batch_cancelled(self, report_folder):

        self.batch_current_label.setText(
            "Análisis cancelado"
        )

        self.batch_open_button.setEnabled(False)

        self.status_label.setText(
            "Detección masiva cancelada"
        )


    def on_batch_error(self, message):

        self.batch_current_label.setText(
            "Error durante el análisis"
        )

        self.status_label.setText(
            "No se pudo completar la detección masiva"
        )

        QMessageBox.critical(
            self,
            "Error de reconocimiento IA",
            message
        )

    def on_batch_thread_finished(self):

        self.batch_running = False

        self.batch_thread = None
        self.batch_worker = None

        self.batch_cancel_button.setEnabled(False)
        self.batch_folder_button.setEnabled(True)

        self.select_button.setEnabled(True)

        self.detect_button.setEnabled(
            bool(self.image_path)
        )

        self.update_batch_start_button()

    def open_batch_results(self):

        if not self.batch_report_folder:
            return

        folder = Path(self.batch_report_folder)

        if not folder.is_dir():
            QMessageBox.warning(
                self,
                "Carpeta no encontrada",
                "No existe la carpeta de resultados."
            )
            return

        QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(folder))
        )    