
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
    QListWidget,
    QFileDialog,
    QMessageBox,
    QGroupBox,
    QScrollArea,
    QGridLayout,
    QSpinBox
)

from app.image.image_loader import ImageLoader

from app.image.image_comparator import ImageComparator

from PySide6.QtCore import QThread
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl

from PySide6.QtWidgets import QProgressBar

from app.image.batch_image_worker import BatchImageWorker

class ImageAnalysisPage(QWidget):

    def __init__(self):
        super().__init__()

        self.loader = ImageLoader()
        self.current_folder = None
        self.current_image = None
        self.image_paths = []

        self.comparator = ImageComparator()

        self.compare_production_path = None
        self.compare_backup_path = None

        self.visual_comparison_result = None
        # =================================
        # Variables de procesamiento masivo
        self.batch_production_folder = None
        self.batch_backup_folder = None

        self.batch_thread = None
        self.batch_worker = None

        self.batch_running = False
        self.batch_results = []
        self.batch_report_folder = None
        # =================================
        self.create_ui()

    def create_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(15)

        title = QLabel("Análisis de Imágenes")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Visualización y análisis de archivos "
            "multimedia mediante OpenCV."
        )
        subtitle.setObjectName("pageSubtitle")

        main_layout.addWidget(title)
        main_layout.addWidget(subtitle)

        # Selección de carpeta
        folder_layout = QHBoxLayout()

        self.folder_label = QLabel(
            "Ninguna carpeta seleccionada"
        )

        browse_button = QPushButton(
            "Examinar carpeta"
        )

        browse_button.clicked.connect(
            self.select_folder
        )

        folder_layout.addWidget(
            self.folder_label, 1
        )
        folder_layout.addWidget(
            browse_button
        )

        main_layout.addLayout(folder_layout)

        # Paneles principales
        content_layout = QHBoxLayout()
        content_layout.setSpacing(15)

        # Lista de imágenes
        list_group = QGroupBox("Imágenes")
        list_layout = QVBoxLayout(list_group)

        self.image_list = QListWidget()
        self.image_list.currentRowChanged.connect(
            self.on_image_selected
        )

        list_layout.addWidget(self.image_list)

        self.image_counter = QLabel("0 imágenes")
        list_layout.addWidget(self.image_counter)

        content_layout.addWidget(
            list_group, 1
        )

        # Vista previa
        preview_group = QGroupBox("Vista previa")
        preview_layout = QVBoxLayout(preview_group)

        self.preview_label = QLabel(
            "Selecciona una imagen"
        )
        self.preview_label.setAlignment(
            Qt.AlignCenter
        )
        self.preview_label.setMinimumSize(300, 250)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(self.preview_label)

        preview_layout.addWidget(scroll_area)

        content_layout.addWidget(
            preview_group, 2
        )

        main_layout.addLayout(
            content_layout, 1
        )

        # Información técnica
        info_group = QGroupBox(
            "Información de la imagen"
        )

        info_layout = QVBoxLayout(info_group)

        self.info_label = QLabel(
            "No hay ninguna imagen cargada."
        )
        self.info_label.setWordWrap(True)
        self.info_label.setTextInteractionFlags(
            Qt.TextSelectableByMouse
        )

        info_layout.addWidget(
            self.info_label
        )

        main_layout.addWidget(info_group)

        # ==========================================
        # COMPARACIÓN VISUAL
        # ==========================================

        comparison_group = QGroupBox(
            "Comparación visual: Producción / Respaldo"
        )

        comparison_layout = QVBoxLayout(comparison_group)

        # Selección de imágenes
        selection_layout = QGridLayout()

        self.compare_production_label = QLabel(
            "Producción: sin imagen"
        )
        self.compare_backup_label = QLabel(
            "Respaldo: sin imagen"
        )

        self.compare_production_label.setWordWrap(True)
        self.compare_backup_label.setWordWrap(True)

        self.select_production_image_button = QPushButton(
            "Seleccionar imagen de Producción"
        )

        self.select_backup_image_button = QPushButton(
            "Seleccionar imagen de Respaldo"
        )

        selection_layout.addWidget(
            self.select_production_image_button, 0, 0
        )
        selection_layout.addWidget(
            self.select_backup_image_button, 0, 1
        )

        selection_layout.addWidget(
            self.compare_production_label, 1, 0
        )
        selection_layout.addWidget(
            self.compare_backup_label, 1, 1
        )

        comparison_layout.addLayout(selection_layout)

        # Configuración de sensibilidad
        settings_layout = QHBoxLayout()

        settings_layout.addWidget(
            QLabel("Umbral de diferencia:")
        )

        self.threshold_input = QSpinBox()
        self.threshold_input.setRange(0, 254)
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
        self.min_area_input.setSuffix(" px²")

        settings_layout.addWidget(
            self.min_area_input
        )

        settings_layout.addStretch()

        comparison_layout.addLayout(settings_layout)

        # Botón para comparar
        self.visual_compare_button = QPushButton(
            "Comparar imágenes"
        )

        self.visual_compare_button.setEnabled(False)

        comparison_layout.addWidget(
            self.visual_compare_button
        )

        # Vista de resultados
        previews_layout = QGridLayout()

        self.production_preview = QLabel(
            "Imagen de Producción"
        )
        self.backup_preview = QLabel(
            "Imagen de Respaldo"
        )
        self.highlight_preview = QLabel(
            "Diferencias detectadas"
        )
        self.difference_preview = QLabel(
            "Mapa de diferencias"
        )

        preview_widgets = [
            self.production_preview,
            self.backup_preview,
            self.highlight_preview,
            self.difference_preview
        ]

        for widget in preview_widgets:
            widget.setAlignment(Qt.AlignCenter)
            widget.setMinimumSize(220, 140)
            widget.setStyleSheet(
                "border: 1px solid #555; "
                "border-radius: 5px;"
            )

        previews_layout.addWidget(
            self.production_preview, 0, 0
        )
        previews_layout.addWidget(
            self.backup_preview, 0, 1
        )
        previews_layout.addWidget(
            self.highlight_preview, 1, 0
        )
        previews_layout.addWidget(
            self.difference_preview, 1, 1
        )

        comparison_layout.addLayout(previews_layout)

        # Resumen
        self.similarity_label = QLabel(
            "Similitud: sin calcular"
        )

        self.regions_label = QLabel(
            "Regiones diferentes: sin calcular"
        )

        comparison_layout.addWidget(
            self.similarity_label
        )
        comparison_layout.addWidget(
            self.regions_label
        )

        main_layout.addWidget(comparison_group)
        
        # ==========================================
        # PANEL DE PROCESAMIENTO MASIVO ===========>
        # ==========================================

        batch_group = QGroupBox(
            "Procesamiento masivo de imágenes"
        )

        batch_layout = QVBoxLayout(batch_group)

        # Selección de carpetas
        batch_folders_layout = QHBoxLayout()

        self.batch_production_button = QPushButton(
            "Carpeta de Producción"
        )

        self.batch_backup_button = QPushButton(
            "Carpeta de Respaldo"
        )

        batch_folders_layout.addWidget(
            self.batch_production_button
        )

        batch_folders_layout.addWidget(
            self.batch_backup_button
        )

        batch_layout.addLayout(batch_folders_layout)

        self.batch_production_label = QLabel(
            "Producción: sin carpeta"
        )

        self.batch_backup_label = QLabel(
            "Respaldo: sin carpeta"
        )

        self.batch_production_label.setWordWrap(True)
        self.batch_backup_label.setWordWrap(True)

        batch_layout.addWidget(
            self.batch_production_label
        )

        batch_layout.addWidget(
            self.batch_backup_label
        )

        # Controles
        batch_actions = QHBoxLayout()

        self.batch_start_button = QPushButton(
            "Iniciar análisis masivo"
        )

        self.batch_start_button.setEnabled(False)

        self.batch_cancel_button = QPushButton(
            "Cancelar"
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

        # Progreso
        self.batch_progress = QProgressBar()
        self.batch_progress.setRange(0, 100)
        self.batch_progress.setValue(0)

        batch_layout.addWidget(
            self.batch_progress
        )

        self.batch_current_label = QLabel(
            "Ningún análisis en ejecución"
        )

        batch_layout.addWidget(
            self.batch_current_label
        )

        # Resumen
        self.batch_summary_label = QLabel(
            "Válidos: 0 | Revisar: 0 | "
            "Inválidos: 0 | Errores: 0"
        )

        batch_layout.addWidget(
            self.batch_summary_label
        )

        # Carpeta de resultados
        self.batch_open_results_button = QPushButton(
            "Abrir carpeta de resultados"
        )

        self.batch_open_results_button.setEnabled(False)

        batch_layout.addWidget(
            self.batch_open_results_button
        )

        main_layout.addWidget(batch_group)

        # Conexiones
        self.batch_production_button.clicked.connect(
            self.select_batch_production
        )

        self.batch_backup_button.clicked.connect(
            self.select_batch_backup
        )

        self.batch_start_button.clicked.connect(
            self.start_batch_analysis
        )

        self.batch_cancel_button.clicked.connect(
            self.cancel_batch_analysis
        )

        self.batch_open_results_button.clicked.connect(
            self.open_batch_results
        )
        # ==========================================
        # PANEL DE PROCESAMIENTO MASIVO <===========
        # ==========================================

        # Conexiones
        self.select_production_image_button.clicked.connect(
            self.select_comparison_production
        )

        self.select_backup_image_button.clicked.connect(
            self.select_comparison_backup
        )

        self.visual_compare_button.clicked.connect(
            self.compare_visual_images
        )
        # ================================================

        self.status_label = QLabel(
            "Preparado para cargar imágenes"
        )
        main_layout.addWidget(
            self.status_label
        )

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta de imágenes"
        )

        if not folder:
            return

        try:
            images = self.loader.list_images(folder)

        except (OSError, ValueError) as error:
            QMessageBox.critical(
                self,
                "Error al cargar carpeta",
                str(error)
            )
            return

        self.current_folder = Path(folder)
        self.image_paths = images

        self.folder_label.setText(folder)

        self.image_list.clear()
        self.current_image = None

        self.preview_label.clear()
        self.preview_label.setText(
            "Selecciona una imagen"
        )

        self.info_label.setText(
            "No hay ninguna imagen cargada."
        )

        for image in images:
            self.image_list.addItem(
                image.name
            )

        self.image_counter.setText(
            f"{len(images)} imágenes"
        )

        self.status_label.setText(
            "Carpeta cargada correctamente"
        )

    
    def select_comparison_production(self):

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen de Producción",
            "",
            "Imágenes (*.jpg *.jpeg *.png *.bmp "
            "*.tif *.tiff *.webp)"
        )

        if not file_path:
            return

        self.compare_production_path = file_path

        self.compare_production_label.setText(
            f"Producción: {Path(file_path).name}"
        )

        self.clear_visual_results()
        self.update_visual_compare_button()


    def select_comparison_backup(self):

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen de Respaldo",
            "",
            "Imágenes (*.jpg *.jpeg *.png *.bmp "
            "*.tif *.tiff *.webp)"
        )

        if not file_path:
            return

        self.compare_backup_path = file_path

        self.compare_backup_label.setText(
            f"Respaldo: {Path(file_path).name}"
        )

        self.clear_visual_results()
        self.update_visual_compare_button()


    def update_visual_compare_button(self):

        ready = bool(
            self.compare_production_path
            and self.compare_backup_path
        )

        self.visual_compare_button.setEnabled(ready)


    def clear_visual_results(self):

        self.visual_comparison_result = None

        for widget, text in [
            (self.production_preview, "Imagen de Producción"),
            (self.backup_preview, "Imagen de Respaldo"),
            (self.highlight_preview, "Diferencias detectadas"),
            (self.difference_preview, "Mapa de diferencias")
        ]:
            widget.clear()
            widget.setText(text)

        self.similarity_label.setText(
            "Similitud: sin calcular"
        )

        self.regions_label.setText(
            "Regiones diferentes: sin calcular"
        )


    def on_image_selected(self, row):
        if row < 0 or row >= len(self.image_paths):
            return

        path = self.image_paths[row]

        try:
            image = self.loader.load_image(path)
            info = self.loader.get_image_info(path)

            self.current_image = image

            self.show_image(image)
            self.show_image_info(info)

            self.status_label.setText(
                f"Imagen cargada: {path.name}"
            )

        except (OSError, ValueError, cv2.error) as error:
            self.current_image = None

            self.preview_label.clear()
            self.preview_label.setText(
                "No se pudo cargar la imagen"
            )

            self.info_label.setText(
                "No hay información disponible."
            )

            QMessageBox.warning(
                self,
                "Error de imagen",
                str(error)
            )

    def show_image(self, image):
        rgb_image = cv2.cvtColor(
            image, cv2.COLOR_BGR2RGB
        )

        height, width, channels = rgb_image.shape

        bytes_per_line = channels * width

        qimage = QImage(
            rgb_image.data,
            width,
            height,
            bytes_per_line,
            QImage.Format_RGB888
        ).copy()

        pixmap = QPixmap.fromImage(qimage)

        scaled_pixmap = pixmap.scaled(
            750, 480,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        self.preview_label.setPixmap(
            scaled_pixmap
        )

    def show_image_info(self, info):
        size_kb = info["size_bytes"] / 1024

        self.info_label.setText(
            f"Nombre: {info['name']}\n"
            f"Resolución: {info['width']} × "
            f"{info['height']} píxeles\n"
            f"Canales: {info['channels']}\n"
            f"Formato: {info['format']}\n"
            f"Tamaño: {size_kb:.2f} KB"
        )

    
    def compare_visual_images(self):

        if (
            not self.compare_production_path
            or not self.compare_backup_path
        ):
            QMessageBox.warning(
                self,
                "Imágenes faltantes",
                "Selecciona las dos imágenes."
            )
            return

        self.clear_visual_results()

        try:
            result = self.comparator.compare(
                self.compare_production_path,
                self.compare_backup_path,
                threshold=self.threshold_input.value(),
                min_area=self.min_area_input.value()
            )

        except (OSError, ValueError, cv2.error) as error:
            QMessageBox.critical(
                self,
                "Error de comparación",
                str(error)
            )
            return

        self.visual_comparison_result = result

        self.set_comparison_preview(
            self.production_preview,
            result["production"]
        )

        self.set_comparison_preview(
            self.backup_preview,
            result["backup"]
        )

        self.set_comparison_preview(
            self.highlight_preview,
            result["highlighted"]
        )

        self.set_comparison_preview(
            self.difference_preview,
            result["difference"]
        )

        self.similarity_label.setText(
            f"Similitud de píxeles: "
            f"{result['similarity']:.2f}%"
        )

        self.regions_label.setText(
            f"Regiones diferentes detectadas: "
            f"{result['region_count']} | "
            f"Píxeles diferentes: "
            f"{result['different_pixels']:,}"
        )

        self.status_label.setText(
            "Comparación visual completada"
        )

    
    def set_comparison_preview(self, label, image):

        rgb_image = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2RGB
        )

        height, width, channels = rgb_image.shape

        bytes_per_line = channels * width

        qimage = QImage(
            rgb_image.data,
            width,
            height,
            bytes_per_line,
            QImage.Format_RGB888
        ).copy()

        pixmap = QPixmap.fromImage(qimage)

        scaled = pixmap.scaled(
            380,
            220,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        label.setPixmap(scaled)

    # posible modificacion ===========
    def select_batch_production(self):

        if self.batch_running:
            return

        folder = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta de Producción"
        )

        if not folder:
            return

        self.batch_production_folder = folder

        self.batch_production_label.setText(
            f"Producción: {folder}"
        )

        self.clear_batch_results()
        self.update_batch_start_button()


    def select_batch_backup(self):

        if self.batch_running:
            return

        folder = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta de Respaldo"
        )

        if not folder:
            return

        self.batch_backup_folder = folder

        self.batch_backup_label.setText(
            f"Respaldo: {folder}"
        )

        self.clear_batch_results()
        self.update_batch_start_button()


    def update_batch_start_button(self):

        ready = bool(
            self.batch_production_folder
            and self.batch_backup_folder
        )

        self.batch_start_button.setEnabled(
            ready
            and not self.batch_running
            and self.batch_thread is None
        )


    def clear_batch_results(self):

        self.batch_results = []
        self.batch_report_folder = None

        self.batch_progress.setValue(0)

        self.batch_summary_label.setText(
            "Válidos: 0 | Revisar: 0 | "
            "Inválidos: 0 | Errores: 0"
        )

        self.batch_current_label.setText(
            "Ningún análisis en ejecución"
        )

        self.batch_open_results_button.setEnabled(False)
  
    def start_batch_analysis(self):

        if self.batch_running or self.batch_thread is not None:
            return

        if (
            not self.batch_production_folder
            or not self.batch_backup_folder
        ):
            QMessageBox.warning(
                self,
                "Carpetas faltantes",
                "Selecciona Producción y Respaldo."
            )
            return

        production = Path(
            self.batch_production_folder
        ).resolve()

        backup = Path(
            self.batch_backup_folder
        ).resolve()

        if production == backup:
            QMessageBox.warning(
                self,
                "Carpetas incorrectas",
                "Las carpetas deben ser diferentes."
            )
            return

        self.clear_batch_results()

        output_folder = (
            Path(__file__).resolve().parents[2]
            / "data"
            / "results"
            / "fase5"
        )

        self.batch_running = True

        self.batch_start_button.setEnabled(False)
        self.batch_cancel_button.setEnabled(True)

        self.batch_production_button.setEnabled(False)
        self.batch_backup_button.setEnabled(False)

        self.batch_current_label.setText(
            "Preparando análisis..."
        )

        self.batch_thread = QThread(self)

        self.batch_worker = BatchImageWorker(
            production_folder=production,
            backup_folder=backup,
            output_folder=output_folder,
            threshold=self.threshold_input.value(),
            min_area=self.min_area_input.value()
        )

        self.batch_worker.moveToThread(
            self.batch_thread
        )

        self.batch_thread.started.connect(
            self.batch_worker.run
        )

        self.batch_worker.progress.connect(
            self.batch_progress.setValue
        )

        self.batch_worker.current_file.connect(
            self.on_batch_current_file
        )

        self.batch_worker.completed.connect(
            self.on_batch_completed
        )

        self.batch_worker.cancelled.connect(
            self.on_batch_cancelled
        )

        self.batch_worker.error.connect(
            self.on_batch_error
        )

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
            f"Analizando: {filename}"
        )

        
    def on_batch_completed(self, results, report_folder):

        self.batch_results = results
        self.batch_report_folder = report_folder

        valid = sum(
            item["status"] == "Válido"
            for item in results
        )

        review = sum(
            item["status"] == "Revisar"
            for item in results
        )

        invalid = sum(
            item["status"] == "Inválido"
            for item in results
        )

        errors = sum(
            item["status"] == "Error"
            for item in results
        )

        self.batch_summary_label.setText(
            f"Válidos: {valid} | "
            f"Revisar: {review} | "
            f"Inválidos: {invalid} | "
            f"Errores: {errors}"
        )

        self.batch_progress.setValue(100)

        self.batch_current_label.setText(
            f"Análisis completado: {len(results)} imágenes"
        )

        self.batch_open_results_button.setEnabled(True)

        QMessageBox.information(
            self,
            "Análisis completado",
            f"Se procesaron {len(results)} archivos.\n\n"
            f"Resultados guardados en:\n{report_folder}"
        )
    def cancel_batch_analysis(self):

        if (
            not self.batch_running
            or self.batch_worker is None
        ):
            return

        self.batch_cancel_button.setEnabled(False)

        self.batch_current_label.setText(
            "Cancelando análisis..."
        )

        self.batch_worker.request_cancel()


    def on_batch_cancelled(self, report_folder):

        self.batch_current_label.setText(
            "Análisis cancelado. "
            "No se generó un reporte final."
        )

        self.batch_open_results_button.setEnabled(False)


    def on_batch_error(self, message):

        self.batch_current_label.setText(
            "Error durante el análisis"
        )

        QMessageBox.critical(
            self,
            "Error de procesamiento",
            message
        )

    def on_batch_thread_finished(self):

        self.batch_running = False

        self.batch_thread = None
        self.batch_worker = None

        self.batch_cancel_button.setEnabled(False)

        self.batch_production_button.setEnabled(True)
        self.batch_backup_button.setEnabled(True)

        self.update_batch_start_button()

    def open_batch_results(self):

        if not self.batch_report_folder:
            return

        folder = Path(self.batch_report_folder)

        if not folder.is_dir():
            QMessageBox.warning(
                self,
                "Carpeta no encontrada",
                "La carpeta de resultados ya no existe."
            )
            return

        QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(folder))
        )
