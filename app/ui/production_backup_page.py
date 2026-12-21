
import csv
from pathlib import Path

from PySide6.QtCore import QThread

from PySide6.QtWidgets import QProgressBar

from app.core.comparison_worker import ComparisonWorker

from datetime import date

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QComboBox,
    QDateEdit,
    QSpinBox,
    QGroupBox,
    QFileDialog,
    QMessageBox,
    QFrame,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView
)

from PySide6.QtGui import QColor

from PySide6.QtCore import QDate

from app.core.comparison_engine import ComparisonEngine


class ProductionBackupPage(QWidget):

    def __init__(self):
        super().__init__()

        self.engine = ComparisonEngine()

        self.production_folder = None
        self.backup_folder = None

        self.comparison_results = []

        self.comparison_thread = None
        self.comparison_worker = None

        self.comparison_running = False

        self.create_ui()

    def create_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(18)

        # TÍTULO
        title = QLabel("Producción y Respaldo")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Configuración de origen y respaldo "
            "para comparar archivos multimedia."
        )
        subtitle.setObjectName("pageSubtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # CONFIGURACIÓN GENERAL
        config_group = QGroupBox("Configuración")

        config_layout = QGridLayout()

        self.server_combo = QComboBox()
        self.server_combo.addItems([
            "CDMX",
            "CDMX2B",
            "MONTERREY",
            "GUADALAJARA",
            "ZAPOPAN"
        ])

        self.channel_combo = QComboBox()
        self.channel_combo.setEditable(True)
        self.channel_combo.addItems([
            "7981 - PopCorn Central"
        ])

        self.date_input = QDateEdit()
        self.date_input.setDate(
            QDate.currentDate()
        )
        self.date_input.setCalendarPopup(True)
        self.date_input.setDisplayFormat(
            "dd/MM/yyyy"
        )

        self.hour_input = QSpinBox()
        self.hour_input.setRange(0, 23)
        self.hour_input.setSuffix(":00")

        config_layout.addWidget(
            QLabel("Servidor:"), 0, 0
        )
        config_layout.addWidget(
            self.server_combo, 0, 1
        )

        config_layout.addWidget(
            QLabel("Canal:"), 0, 2
        )
        config_layout.addWidget(
            self.channel_combo, 0, 3
        )

        config_layout.addWidget(
            QLabel("Fecha:"), 1, 0
        )
        config_layout.addWidget(
            self.date_input, 1, 1
        )

        config_layout.addWidget(
            QLabel("Hora:"), 1, 2
        )
        config_layout.addWidget(
            self.hour_input, 1, 3
        )

        config_group.setLayout(config_layout)
        layout.addWidget(config_group)

        # PRODUCCIÓN Y RESPALDO
        folders_layout = QHBoxLayout()
        folders_layout.setSpacing(15)

        production_group = QGroupBox("PRODUCCIÓN")
        production_layout = QVBoxLayout()

        production_layout.addWidget(
            QLabel("ID Producción:")
        )

        self.production_id = QLineEdit()
        self.production_id.setPlaceholderText(
            "Identificador de producción"
        )
        production_layout.addWidget(
            self.production_id
        )

        production_layout.addWidget(
            QLabel("Ruta de producción:")
        )

        self.production_path = QLineEdit()
        self.production_path.setReadOnly(True)

        production_layout.addWidget(
            self.production_path
        )

        production_button = QPushButton(
            "Examinar producción"
        )

        production_button.clicked.connect(
            self.select_production
        )

        production_layout.addWidget(
            production_button
        )

        self.production_info = QLabel(
            "Sin carpeta seleccionada"
        )

        production_layout.addWidget(
            self.production_info
        )

        production_group.setLayout(
            production_layout
        )

        # RESPALDO
        backup_group = QGroupBox("RESPALDO")
        backup_layout = QVBoxLayout()

        backup_layout.addWidget(
            QLabel("ID Respaldo:")
        )

        self.backup_id = QLineEdit()
        self.backup_id.setPlaceholderText(
            "Identificador de respaldo"
        )

        backup_layout.addWidget(
            self.backup_id
        )

        backup_layout.addWidget(
            QLabel("Ruta de respaldo:")
        )

        self.backup_path = QLineEdit()
        self.backup_path.setReadOnly(True)

        backup_layout.addWidget(
            self.backup_path
        )

        backup_button = QPushButton(
            "Examinar respaldo"
        )

        backup_button.clicked.connect(
            self.select_backup
        )

        backup_layout.addWidget(
            backup_button
        )

        self.backup_info = QLabel(
            "Sin carpeta seleccionada"
        )

        backup_layout.addWidget(
            self.backup_info
        )

        backup_group.setLayout(
            backup_layout
        )

        folders_layout.addWidget(
            production_group
        )
        folders_layout.addWidget(
            backup_group
        )

        layout.addLayout(folders_layout)

        # BOTONES
        actions_layout = QHBoxLayout()

        self.load_button = QPushButton(
            "Cargar información"
        )

        self.load_button.clicked.connect(
            self.load_information
        )

        self.compare_button = QPushButton(
            "Comparar archivos"
        )

        self.compare_button.setEnabled(False)

        self.compare_button.clicked.connect(
            self.compare_files
        )

        actions_layout.addWidget(
            self.load_button
        )

        actions_layout.addWidget(
            self.compare_button
        )

        actions_layout.addStretch()

        layout.addLayout(actions_layout)

        
        # ==============================
        # TABLA DE COMPARACIÓN ========>
        # ==============================

        results_title = QLabel(
            "Resultados de comparación"
        )

        results_title.setObjectName("panelTitle")

        layout.addWidget(results_title)

        counters_layout = QHBoxLayout()

        self.valid_label = QLabel("Válidos: 0")
        self.invalid_label = QLabel("Inválidos: 0")
        self.review_label = QLabel("Revisar: 0")

        counters_layout.addWidget(self.valid_label)
        counters_layout.addWidget(self.invalid_label)
        counters_layout.addWidget(self.review_label)

        counters_layout.addStretch()

        layout.addLayout(counters_layout)

        self.results_table = QTableWidget()

        self.results_table.setColumnCount(5)

        self.results_table.setHorizontalHeaderLabels([
            "Archivo",
            "Producción (bytes)",
            "Respaldo (bytes)",
            "Estado",
            "Detalle"
        ])

        self.results_table.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        self.results_table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        self.results_table.setAlternatingRowColors(True)

        header = self.results_table.horizontalHeader()

        header.setSectionResizeMode(
            0, QHeaderView.Stretch
        )

        header.setSectionResizeMode(
            1, QHeaderView.ResizeToContents
        )

        header.setSectionResizeMode(
            2, QHeaderView.ResizeToContents
        )

        header.setSectionResizeMode(
            3, QHeaderView.ResizeToContents
        )

        header.setSectionResizeMode(
            4, QHeaderView.Stretch
        )

        layout.addWidget(self.results_table, 1)
       
        # ==================================================
        # PROGRESO DE COMPARACIÓN
        # ==================================================

        self.comparison_progress = QProgressBar()
        self.comparison_progress.setRange(0, 100)
        self.comparison_progress.setValue(0)
        self.comparison_progress.setFormat("%p%")

        layout.addWidget(self.comparison_progress)

        # ==================================================
        # BOTONES DE CANCELACIÓN Y EXPORTACIÓN
        # ==================================================

        extra_actions = QHBoxLayout()

        self.cancel_compare_button = QPushButton(
            "Cancelar comparación"
        )
        self.cancel_compare_button.setEnabled(False)

        self.export_csv_button = QPushButton(
            "Exportar CSV"
        )
        self.export_csv_button.setEnabled(False)

        self.export_txt_button = QPushButton(
            "Exportar TXT"
        )
        self.export_txt_button.setEnabled(False)

        extra_actions.addWidget(self.cancel_compare_button)
        extra_actions.addStretch()
        extra_actions.addWidget(self.export_csv_button)
        extra_actions.addWidget(self.export_txt_button)

        layout.addLayout(extra_actions)

        self.cancel_compare_button.clicked.connect(
            self.cancel_comparison
        )

        self.export_csv_button.clicked.connect(
            self.export_csv
        )

        self.export_txt_button.clicked.connect(
            self.export_txt
        )

        # ==============================
        # TABLA DE COMPARACIÓN <========
        # ==============================

        # ESTADO
        self.status_label = QLabel(
            "Preparado para cargar información"
        )

        layout.addWidget(
            self.status_label
        )

        layout.addStretch()

    def select_production(self):
        
        if self.comparison_running:
            QMessageBox.information(
                self,
                "Comparación activa",
                "Espera a que termine o cancela la comparación."
            )
            return
    
        folder = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta de producción"
        )

        if folder:
            self.production_folder = folder
            self.production_path.setText(folder)
            self.production_info.setText(
                "Carpeta seleccionada"
            )
            self.compare_button.setEnabled(False)
            
            self.clear_comparison()

    def select_backup(self):

        if self.comparison_running:
            QMessageBox.information(
                self,
                "Comparación activa",
                "Espera a que termine o cancela la comparación."
            )
            return
        
        folder = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta de respaldo"
        )

        if folder:
            self.backup_folder = folder
            self.backup_path.setText(folder)
            self.backup_info.setText(
                "Carpeta seleccionada"
            )
            self.compare_button.setEnabled(False)

            self.clear_comparison()

    def load_information(self):

        if self.comparison_running:
            QMessageBox.information(
                self,
                "Comparación activa",
                "Espera a que termine o cancela la comparación."
            )
            return
        
        if not self.production_folder or not self.backup_folder:
            QMessageBox.warning(
                self,
                "Carpetas faltantes",
                "Selecciona producción y respaldo."
            )
            return

        try:
            production = self.engine.get_folder_info(
                self.production_folder
            )

            backup = self.engine.get_folder_info(
                self.backup_folder
            )

        except (OSError, ValueError) as error:
            QMessageBox.critical(
                self,
                "Error al cargar",
                str(error)
            )
            self.compare_button.setEnabled(False)
            return

        self.production_info.setText(
            f"Archivos: {production['total_files']} | "
            f"Tamaño: {production['total_bytes']:,} bytes"
        )

        self.backup_info.setText(
            f"Archivos: {backup['total_files']} | "
            f"Tamaño: {backup['total_bytes']:,} bytes"
        )

        self.status_label.setText(
            "Información cargada correctamente"
        )

        self.compare_button.setEnabled(True)

    
    def compare_files(self):

        if self.comparison_running or self.comparison_thread is not None:
            return

        if not self.production_folder or not self.backup_folder:
            QMessageBox.warning(
                self,
                "Carpetas faltantes",
                "Selecciona producción y respaldo."
            )
            return

        if (
            Path(self.production_folder).resolve()
            == Path(self.backup_folder).resolve()
        ):
            QMessageBox.warning(
                self,
                "Carpetas incorrectas",
                "Selecciona dos carpetas diferentes."
            )
            return

        # Limpiar los resultados de la comparación anterior.
        self.comparison_results = []
        self.results_table.setRowCount(0)
        self.update_counters()

        self.comparison_progress.setValue(0)

        self.comparison_running = True

        self.compare_button.setEnabled(False)
        self.load_button.setEnabled(False)

        self.cancel_compare_button.setEnabled(True)
        self.export_csv_button.setEnabled(False)
        self.export_txt_button.setEnabled(False)

        self.status_label.setText(
            "Comparando archivos..."
        )

        # Crear hilo y worker.
        self.comparison_thread = QThread(self)

        self.comparison_worker = ComparisonWorker(
            self.production_folder,
            self.backup_folder
        )

        self.comparison_worker.moveToThread(
            self.comparison_thread
        )

        # Conectar las señales.
        self.comparison_thread.started.connect(
            self.comparison_worker.run
        )

        self.comparison_worker.progress.connect(
            self.comparison_progress.setValue
        )

        self.comparison_worker.completed.connect(
            self.on_comparison_completed
        )

        self.comparison_worker.cancelled.connect(
            self.on_comparison_cancelled
        )

        self.comparison_worker.error.connect(
            self.on_comparison_error
        )

        self.comparison_worker.finished.connect(
            self.comparison_thread.quit
        )

        self.comparison_worker.finished.connect(
            self.comparison_worker.deleteLater
        )

        self.comparison_thread.finished.connect(
            self.comparison_thread.deleteLater
        )

        self.comparison_thread.finished.connect(
            self.on_comparison_thread_finished
        )

        self.comparison_thread.start()

    # ======================================================
    def on_comparison_completed(self, results):

        self.comparison_results = results

        self.show_comparison_results()
        self.update_counters()

        self.comparison_progress.setValue(100)

        self.status_label.setText(
            f"Comparación completada: {len(results)} archivos"
        )

        has_results = bool(results)

        self.export_csv_button.setEnabled(has_results)
        self.export_txt_button.setEnabled(has_results)
    # ========================================================
    
    def on_comparison_cancelled(self):

        self.comparison_results = []
        self.results_table.setRowCount(0)
        self.update_counters()

        self.status_label.setText(
            "Comparación cancelada"
        )

    def on_comparison_error(self, message):

        self.comparison_results = []
        self.results_table.setRowCount(0)
        self.update_counters()

        self.status_label.setText(
            "Error durante la comparación"
        )

        QMessageBox.critical(
            self,
            "Error de comparación",
            message
        )

    def on_comparison_thread_finished(self):

        self.comparison_running = False

        self.comparison_thread = None
        self.comparison_worker = None

        self.cancel_compare_button.setEnabled(False)
        self.compare_button.setEnabled(
            bool(self.production_folder and self.backup_folder)
        )
        self.load_button.setEnabled(True)

    def cancel_comparison(self):

        if (
            not self.comparison_running
            or self.comparison_worker is None
        ):
            return

        self.status_label.setText(
            "Cancelando comparación..."
        )

        self.cancel_compare_button.setEnabled(False)

        self.comparison_worker.request_cancel()
    # ==============================================

    def show_comparison_results(self):

        self.results_table.setRowCount(0)

        for result in self.comparison_results:

            row = self.results_table.rowCount()
            self.results_table.insertRow(row)

            production_size = (
                str(result["production_size"])
                if result["production_size"] is not None
                else "—"
            )

            backup_size = (
                str(result["backup_size"])
                if result["backup_size"] is not None
                else "—"
            )

            values = [
                result["name"],
                production_size,
                backup_size,
                result["status"],
                result["detail"]
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(value)

                self.results_table.setItem(
                    row,
                    column,
                    item
                )

            # Color de estado
            status_item = self.results_table.item(
                row, 3
            )

            if result["status"] == "Válido":
                status_item.setForeground(
                    QColor("#55CC88")
                )

            elif result["status"] == "Inválido":
                status_item.setForeground(
                    QColor("#FF6666")
                )

            else:
                status_item.setForeground(
                    QColor("#FFCC55")
                )

    def update_counters(self):

        valid = sum(
            1 for result in self.comparison_results
            if result["status"] == "Válido"
        )

        invalid = sum(
            1 for result in self.comparison_results
            if result["status"] == "Inválido"
        )

        review = sum(
            1 for result in self.comparison_results
            if result["status"] == "Revisar"
        )

        self.valid_label.setText(
            f"Válidos: {valid}"
        )

        self.invalid_label.setText(
            f"Inválidos: {invalid}"
        )

        self.review_label.setText(
            f"Revisar: {review}"
        )

    def clear_comparison(self):

        if self.comparison_running:
            return

        self.comparison_results = []
        self.results_table.setRowCount(0)

        self.update_counters()

        self.comparison_progress.setValue(0)

        self.export_csv_button.setEnabled(False)
        self.export_txt_button.setEnabled(False)

        self.compare_button.setEnabled(False)

        self.status_label.setText(
            "Selecciona las carpetas y carga información"
        )
    
    def export_csv(self):

        if not self.comparison_results:
            QMessageBox.information(
                self,
                "Sin resultados",
                "Primero realiza una comparación."
            )
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar resultados CSV",
            "comparacion_produccion_respaldo.csv",
            "Archivos CSV (*.csv)"
        )

        if not file_path:
            return

        try:
            with open(
                file_path,
                "w",
                newline="",
                encoding="utf-8-sig"
            ) as file:

                writer = csv.writer(file)

                writer.writerow([
                    "Archivo",
                    "Producción (bytes)",
                    "Respaldo (bytes)",
                    "Estado",
                    "Detalle"
                ])

                for result in self.comparison_results:
                    writer.writerow([
                        result["name"],
                        result["production_size"],
                        result["backup_size"],
                        result["status"],
                        result["detail"]
                    ])

            QMessageBox.information(
                self,
                "Exportación completada",
                f"Archivo guardado en:\n{file_path}"
            )

        except OSError as error:
            QMessageBox.critical(
                self,
                "Error al exportar",
                str(error)
            )

    
    def export_txt(self):

        if not self.comparison_results:
            QMessageBox.information(
                self,
                "Sin resultados",
                "Primero realiza una comparación."
            )
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar resultados TXT",
            "comparacion_produccion_respaldo.txt",
            "Archivos de texto (*.txt)"
        )

        if not file_path:
            return

        valid = sum(
            r["status"] == "Válido"
            for r in self.comparison_results
        )

        invalid = sum(
            r["status"] == "Inválido"
            for r in self.comparison_results
        )

        review = sum(
            r["status"] == "Revisar"
            for r in self.comparison_results
        )

        try:
            with open(
                file_path,
                "w",
                encoding="utf-8"
            ) as file:

                file.write(
                    "GESTOR MULTIMEDIA IA\n"
                    "REPORTE DE COMPARACIÓN\n"
                    + "=" * 55 + "\n\n"
                )

                file.write(
                    f"Servidor: {self.server_combo.currentText()}\n"
                    f"Canal: {self.channel_combo.currentText()}\n"
                    f"Fecha: {self.date_input.date().toString('dd/MM/yyyy')}\n"
                    f"Hora: {self.hour_input.value():02d}:00\n\n"
                )

                file.write(
                    f"Producción: {self.production_folder}\n"
                    f"Respaldo: {self.backup_folder}\n\n"
                )

                file.write(
                    f"Total: {len(self.comparison_results)}\n"
                    f"Válidos: {valid}\n"
                    f"Inválidos: {invalid}\n"
                    f"Revisar: {review}\n\n"
                )

                file.write("=" * 55 + "\n")

                for result in self.comparison_results:

                    file.write(
                        f"\nArchivo: {result['name']}\n"
                        f"Producción: {result['production_size']} bytes\n"
                        f"Respaldo: {result['backup_size']} bytes\n"
                        f"Estado: {result['status']}\n"
                        f"Detalle: {result['detail']}\n"
                        + "-" * 55 + "\n"
                    )

            QMessageBox.information(
                self,
                "Exportación completada",
                f"Reporte guardado en:\n{file_path}"
            )

        except OSError as error:
            QMessageBox.critical(
                self,
                "Error al exportar",
                str(error)
            )   
