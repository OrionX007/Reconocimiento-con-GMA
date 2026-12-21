import re
from PySide6.QtCore import QThread

from pathlib import Path
from datetime import datetime, timedelta

from PySide6.QtWidgets import (
    QComboBox,
    QProgressBar
)
from app.core.file_worker import FileWorker

from app.utils.logger import logger

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QFileDialog,
    QMessageBox,
    QGroupBox,
    QHeaderView,
    QAbstractItemView
)


class RenameOffsetPage(QWidget):

    def __init__(self):
        super().__init__()

        self.current_folder = None

        self.all_files = []
        self.thread = None
        self.worker = None

        #Recuerdameeee mama coco :v
        self.last_operation = []
        #operacion actual
        self.current_operations = []
        self.successful_operations = []
        self.worker_error_message = None
        self.create_ui()
        self.undo_failed = False
        self.undo_success_count = 0

    # ==========================================================
    # INTERFAZ
    # ==========================================================

    def create_ui(self):

        main_layout = QVBoxLayout()
        folder_layout = QHBoxLayout()
        #actializacion 1
        main_layout.addLayout(folder_layout)
        main_layout.setContentsMargins(
                    30, 30, 30, 30
                )
        
        main_layout.setSpacing(15)
        
        # ======================================================
        # TÍTULO
        # ======================================================
        
        title = QLabel("Renombrar y Desfase")
        title.setObjectName("pageTitle")
        
        subtitle = QLabel(
            "Procesamiento masivo de archivos y modificación "
            "de horarios."
        )
        
        subtitle.setObjectName("pageSubtitle")
        
        main_layout.addWidget(title)
        main_layout.addWidget(subtitle)

        # ======================================================
        # SELECCIÓN DE CARPETA
        # ======================================================

        folder_layout = QHBoxLayout()

        folder_label = QLabel("Carpeta:")

        self.folder_input = QLineEdit()
        self.folder_input.setPlaceholderText(
            "Selecciona una carpeta..."
        )

        self.folder_input.setReadOnly(True)

        browse_button = QPushButton("Examinar")

        browse_button.clicked.connect(
            self.select_folder
        )

        folder_layout.addWidget(folder_label)
        folder_layout.addWidget(self.folder_input)
        folder_layout.addWidget(browse_button)

        main_layout.addLayout(folder_layout)

        #main folder actualizacion 2===>
        # ======================================================
        # BÚSQUEDA Y FILTROS
        # ======================================================

        filter_layout = QHBoxLayout()

        search_label = QLabel("Buscar:")

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Buscar archivo por nombre..."
        )

        extension_label = QLabel("Tipo:")

        self.extension_filter = QComboBox()

        self.extension_filter.addItem(
            "Todos",
            "*"
        )

        self.extension_filter.addItem(
            "Imágenes",
            "images"
        )

        self.extension_filter.addItem(
            "Videos",
            "videos"
        )

        self.extension_filter.addItem(
            "Audio",
            "audio"
        )

        self.extension_filter.addItem(
            "Otros",
            "others"
        )

        self.file_counter = QLabel(
            "0 archivos"
        )

        self.file_counter.setObjectName(
            "fileCounter"
        )

        filter_layout.addWidget(search_label)

        filter_layout.addWidget(
            self.search_input,
            1
        )

        filter_layout.addWidget(extension_label)

        filter_layout.addWidget(
            self.extension_filter
        )

        filter_layout.addWidget(
            self.file_counter
        )

        main_layout.addLayout(filter_layout)

        self.search_input.textChanged.connect(
            self.apply_filters
        )

        self.extension_filter.currentIndexChanged.connect(
            self.apply_filters
        )
        #main folder Actualizacion2<==

        # ======================================================
        # RENOMBRADO
        # ======================================================

        rename_group = QGroupBox("Renombrado")

        rename_layout = QGridLayout()

        # Prefijo
        prefix_label = QLabel("Prefijo:")

        self.prefix_input = QLineEdit()
        self.prefix_input.setPlaceholderText(
            "Ejemplo: CANAL"
        )

        # Número inicial
        start_label = QLabel("Desde:")

        self.start_number = QSpinBox()
        self.start_number.setMinimum(0)
        self.start_number.setMaximum(999999)
        self.start_number.setValue(1)

        # Cantidad de dígitos
        digits_label = QLabel("Dígitos:")

        self.digits_spin = QSpinBox()
        self.digits_spin.setMinimum(1)
        self.digits_spin.setMaximum(10)
        self.digits_spin.setValue(4)

        # Separador
        separator_label = QLabel("Separador:")

        self.separator_input = QLineEdit("_")
        self.separator_input.setMaxLength(5)

        rename_layout.addWidget(
            prefix_label, 0, 0
        )

        rename_layout.addWidget(
            self.prefix_input, 0, 1
        )

        rename_layout.addWidget(
            start_label, 0, 2
        )

        rename_layout.addWidget(
            self.start_number, 0, 3
        )

        rename_layout.addWidget(
            digits_label, 1, 0
        )

        rename_layout.addWidget(
            self.digits_spin, 1, 1
        )

        rename_layout.addWidget(
            separator_label, 1, 2
        )

        rename_layout.addWidget(
            self.separator_input, 1, 3
        )

        rename_group.setLayout(rename_layout)

        main_layout.addWidget(rename_group)

        # ======================================================
        # DESFASE
        # ======================================================

        offset_group = QGroupBox("Desfase")

        offset_layout = QHBoxLayout()

        offset_label = QLabel(
            "Desfase (±HH:MM:SS):"
        )

        self.offset_input = QLineEdit()
        self.offset_input.setPlaceholderText(
            "Ejemplo: +00:05:00"
        )

        self.offset_input.setText(
            "+00:00:00"
        )

        offset_layout.addWidget(offset_label)
        offset_layout.addWidget(self.offset_input)

        offset_group.setLayout(offset_layout)

        main_layout.addWidget(offset_group)

        # ======================================================
        # BOTONES
        # ======================================================

        buttons_layout = QHBoxLayout()

        select_all_button = QPushButton(
            "Seleccionar todos"
        )

        clear_selection_button = QPushButton(
            "Limpiar selección"
        )

        self.undo_button = QPushButton(
            "Deshacer"
        )

        self.undo_button.setEnabled(
            False
        )

        preview_button = QPushButton(
            "Generar vista previa"
        )

        rename_button = QPushButton(
            "Aplicar renombrado"
        )

        offset_button = QPushButton(
            "Aplicar desfase"
        )

        select_all_button.clicked.connect(
            self.select_all
        )

        clear_selection_button.clicked.connect(
            self.clear_selection
        )

        self.undo_button.clicked.connect(
            self.undo_last_operation
            )

        preview_button.clicked.connect(
            self.generate_preview
        )

        rename_button.clicked.connect(
            self.apply_rename
        )

        offset_button.clicked.connect(
            self.apply_offset
        )

        buttons_layout.addWidget(
            select_all_button
        )

        buttons_layout.addWidget(
            clear_selection_button
        )
        #nuevo boton
        buttons_layout.addWidget(
            self.undo_button
        )
        #nuevo boton

        buttons_layout.addStretch()

        buttons_layout.addWidget(
            preview_button
        )

        buttons_layout.addWidget(
            rename_button
        )

        buttons_layout.addWidget(
            offset_button
        )


        main_layout.addLayout(buttons_layout)

        # ======================================================
        # TABLA
        # ======================================================

        self.table = QTableWidget()

        self.table.setColumnCount(4)

        self.table.setHorizontalHeaderLabels([
            "Nombre original",
            "Nuevo nombre",
            "Desfase",
            "Estado"
        ])

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.ExtendedSelection
        )

        self.table.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        header = self.table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.Stretch
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.Stretch
        )

        header.setSectionResizeMode(
            2,
            QHeaderView.ResizeToContents
        )

        header.setSectionResizeMode(
            3,
            QHeaderView.ResizeToContents
        )

        main_layout.addWidget(self.table)

        #Actualizacion1===>
        # ======================================================
        # PROGRESO
        # ======================================================

        progress_layout = QHBoxLayout()

        self.progress_bar = QProgressBar()

        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)

        self.progress_bar.setTextVisible(True)

        self.process_status = QLabel(
            "Preparado"
        )

        progress_layout.addWidget(
            self.process_status
        )

        progress_layout.addWidget(
            self.progress_bar,
        1
        )

        main_layout.addLayout(
            progress_layout
        )
        #Actualizacion1<===

        self.setLayout(main_layout)

    # ==========================================================
    # SELECCIONAR CARPETA
    # ==========================================================

    def select_folder(self):

        folder = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta"
        )

        if not folder:
            return

        self.current_folder = Path(folder)

        self.folder_input.setText(
            str(self.current_folder)
        )

        self.load_files()

    # ==========================================================
    # CARGAR ARCHIVOS
    # ==========================================================

    #Actualizacion1
    def load_files(self):

        self.table.setRowCount(0)

        self.all_files = []

        if not self.current_folder:
            return

        try:

            self.all_files = sorted(
                [
                    file
                    for file in self.current_folder.iterdir()
                    if file.is_file()
                ],
                key=lambda file: file.name.lower()
            )

        except OSError as error:

            QMessageBox.critical(
                self,
                "Error",
                f"No se pudo leer la carpeta:\n{error}"
            )

            return

        self.apply_filters()
    
    # ==========================================================
    # SELECCIONAR TODOS
    # ==========================================================

    def select_all(self):

        self.table.selectAll()

    # ==========================================================
    # LIMPIAR SELECCIÓN
    # ==========================================================

    def clear_selection(self):

        self.table.clearSelection()

    # ==========================================================
    # GENERAR VISTA PREVIA
    # ==========================================================

    def generate_preview(self):

        selected_rows = self.get_selected_rows()

        if not selected_rows:

            QMessageBox.warning(
                self,
                "Sin selección",
                "Selecciona al menos un archivo."
            )

            return

        prefix = self.prefix_input.text().strip()

        separator = self.separator_input.text()

        start = self.start_number.value()

        digits = self.digits_spin.value()

        if not prefix:

            QMessageBox.warning(
                self,
                "Prefijo vacío",
                "Introduce un prefijo para el renombrado."
            )

            return

        for index, row in enumerate(selected_rows):

            original_item = self.table.item(
                row,
                0
            )

            original_name = original_item.text()

            original_path = Path(original_name)

            extension = original_path.suffix

            number = start + index

            formatted_number = str(number).zfill(
                digits
            )

            new_name = (
                prefix
                + separator
                + formatted_number
                + extension
            )

            self.table.setItem(
                row,
                1,
                QTableWidgetItem(new_name)
            )

            self.table.setItem(
                row,
                3,
                QTableWidgetItem(
                    "Vista previa"
                )
            )

    # ==========================================================
    # OBTENER FILAS SELECCIONADAS
    # ==========================================================

    def get_selected_rows(self):

        rows = set()

        for item in self.table.selectedItems():

            rows.add(item.row())

        return sorted(rows)

    # ==========================================================
    # APLICAR RENOMBRADO
    # ==========================================================

    def apply_rename(self):

        if not self.current_folder:

            QMessageBox.warning(
                self,
                "Carpeta no seleccionada",
                "Selecciona primero una carpeta."
            )

            return

        selected_rows = self.get_selected_rows()

        if not selected_rows:

            QMessageBox.warning(
                self,
                "Sin selección",
                "Selecciona al menos un archivo."
            )

            return

        # =================================
        # Verificar que exista vista previa
        # =================================
        for row in selected_rows:

            new_item = self.table.item(
                row,
                1
            )

            if not new_item or not new_item.text():

                QMessageBox.warning(
                    self,
                    "Vista previa requerida",
                    "Primero genera la vista previa."
                )

                return

        # ============
        # Confirmacion
        # ============
        confirmation = QMessageBox.question(
            self,
            "Confirmar renombrado",
            (
                f"¿Deseas renombrar "
                f"{len(selected_rows)} archivo(s)?"
            ),
            QMessageBox.Yes | QMessageBox.No
        )

        if confirmation != QMessageBox.Yes:
            return

        # ======================================================
        # VALIDAR DESTINOS
        # ======================================================

        # Archivos originales incluidos en la selección
        selected_original_names = {
            self.table.item(row, 0).text().lower()
            for row in selected_rows
        }

        destination_names = set()

        for row in selected_rows:

            original_name = self.table.item(row,0).text()
            new_name = self.table.item(row,1).text()

            destination = self.current_folder / new_name

            normalized_name = new_name.lower()

            if normalized_name in destination_names:

                QMessageBox.critical(
                    self,
                    "Nombres duplicados",
                    f"Destino repetido: {new_name}"
                )

                return

            destination_names.add(normalized_name)

            if (
                destination.exists()
                and normalized_name not in selected_original_names
            ):

                QMessageBox.warning(
                    self,
                    "Archivo existente",
                    f"Ya existe un archivo llamado: {new_name}"
                    
                )

                return

        # ======================================================
        # RENOMBRAR
        # ======================================================

        for row in selected_rows:

            original_name = self.table.item(
                row,
                0
            ).text()

            new_name = self.table.item(
                row,
                1
            ).text()

            source = (
                self.current_folder / original_name
            )

            destination = (
                self.current_folder / new_name
            )

            try:

                #source.rename(destination)

                #confirmacion actualizacion 1==>
                operations = []

                for row in selected_rows:

                    original_name = self.table.item(
                        row,
                        0
                    ).text()

                    new_name = self.table.item(
                        row,
                        1
                    ).text()

                    source = (
                            self.current_folder
                            / original_name
                    )

                    destination = (
                        self.current_folder
                        / new_name
                    )

                    operations.append({
                        "source": str(source),
                        "destination": str(destination)
                    })
                #Guardar operacion
                self.current_operations = [
                    operation.copy()
                    for operation in operations
                ]
                #Iniciar worker
                self.start_file_worker(
                    operations
                )
              
                #confirmacion actualizacion 1<==
                self.table.setItem(
                    row,
                    0,
                    QTableWidgetItem(new_name)
                )

                self.table.setItem(
                    row,
                    3,
                    QTableWidgetItem("Renombrado")
                )

            except OSError as error:

                self.table.setItem(
                    row,
                    3,
                    QTableWidgetItem("Error")
                )

                QMessageBox.critical(
                    self,
                    "Error",
                    (
                        f"No se pudo renombrar "
                        f"{original_name}:\n{error}"
                    )
                )

                return

        QMessageBox.information(
            self,
            "Proceso completado",
            "El renombrado terminó correctamente."
        )

    # ==========================================================
    # PARSEAR DESFASE
    # ==========================================================

    def parse_offset(self):

        text = self.offset_input.text().strip()

        pattern = (
            r"^([+-])?"
            r"(\d{2}):"
            r"(\d{2}):"
            r"(\d{2})$"
        )

        match = re.match(
            pattern,
            text
        )

        if not match:

            raise ValueError(
                "Formato inválido. Usa ±HH:MM:SS"
            )

        sign = match.group(1) or "+"

        hours = int(match.group(2))
        minutes = int(match.group(3))
        seconds = int(match.group(4))

        if minutes >= 60 or seconds >= 60:

            raise ValueError(
                "Los minutos y segundos deben ser menores a 60."
            )

        total_seconds = (
            hours * 3600
            + minutes * 60
            + seconds
        )

        if sign == "-":
            total_seconds *= -1

        return timedelta(
            seconds=total_seconds
        )

    # ==========================================================
    # APLICAR DESFASE
    # ==========================================================

    def apply_offset(self):

        if not self.current_folder:

            QMessageBox.warning(
                self,
                "Carpeta no seleccionada",
                "Selecciona primero una carpeta."
            )

            return

        selected_rows = self.get_selected_rows()

        if not selected_rows:

            QMessageBox.warning(
                self,
                "Sin selección",
                "Selecciona al menos un archivo."
            )

            return

        try:

            offset = self.parse_offset()

        except ValueError as error:

            QMessageBox.warning(
                self,
                "Desfase inválido",
                str(error)
            )

            return

        # ======================================================
        # PREVISUALIZAR DESFASE
        # ======================================================

        changes = []

        for row in selected_rows:

            item = self.table.item(
                row,
                0
            )

            if not item:
                continue

            original_name = item.text()

            new_name = self.apply_offset_to_name(
                original_name,
                offset
            )

            changes.append(
                (
                    row,
                    original_name,
                    new_name
                )
            )

        # Verificar si se encontraron horas

        changed = [
            item
            for item in changes
            if item[1] != item[2]
        ]

        if not changed:

            QMessageBox.information(
                self,
                "Sin cambios",
                (
                    "No se encontraron horarios "
                    "válidos en los nombres seleccionados."
                )
            )

            return

        # Mostrar cambios

        for row, original, new_name in changes:

            self.table.setItem(
                row,
                1,
                QTableWidgetItem(new_name)
            )

            if original != new_name:

                self.table.setItem(
                    row,
                    3,
                    QTableWidgetItem(
                        "Desfase listo"
                    )
                )

        confirmation = QMessageBox.question(
            self,
            "Confirmar desfase",
            (
                f"Se modificará el horario de "
                f"{len(changed)} archivo(s).\n\n"
                f"Desfase aplicado: "
                f"{self.offset_input.text()}\n\n"
                f"¿Deseas continuar?"
            ),
            QMessageBox.Yes | QMessageBox.No
        )

        if confirmation != QMessageBox.Yes:
            return

        # ======================================================
        # APLICAR CAMBIOS
        # ======================================================

        for row, original, new_name in changed:

            source = (
                self.current_folder / original
            )

            destination = (
                self.current_folder / new_name
            )

            if destination.exists():

                self.table.setItem(
                    row,
                    3,
                    QTableWidgetItem(
                        "Destino existente"
                    )
                )

                continue

            try:

                source.rename(destination)

                self.table.setItem(
                    row,
                    0,
                    QTableWidgetItem(new_name)
                )

                self.table.setItem(
                    row,
                    1,
                    QTableWidgetItem(new_name)
                )

                self.table.setItem(
                    row,
                    2,
                    QTableWidgetItem(
                        self.offset_input.text()
                    )
                )

                self.table.setItem(
                    row,
                    3,
                    QTableWidgetItem(
                        "Desfase aplicado"
                    )
                )

            except OSError as error:

                self.table.setItem(
                    row,
                    3,
                    QTableWidgetItem(
                        f"Error: {error}"
                    )
                )

        QMessageBox.information(
            self,
            "Proceso completado",
            "El desfase terminó correctamente."
        )

    # ==========================================================
    # MODIFICAR HORA DENTRO DEL NOMBRE
    # ==========================================================

    def apply_offset_to_name(
        self,
        filename,
        offset
    ):

        # Busca una hora HHMM dentro del nombre.
        #
        # Ejemplo:
        # CANAL_0800_PROGRAMA.jpg
        #
        # 0800 -> 0830

        pattern = (
            r"(?<!\d)"
            r"([01]\d|2[0-3])"
            r"([0-5]\d)"
            r"(?!\d)"
        )

        match = re.search(
            pattern,
            filename
        )

        if not match:
            return filename

        hours = int(match.group(1))
        minutes = int(match.group(2))

        original_time = datetime(
            2000,
            1,
            1,
            hours,
            minutes
        )

        new_time = original_time + offset

        # Mantener la hora dentro de 24 horas

        new_time = (
            datetime(
                2000,
                1,
                1
            )
            + timedelta(
                seconds=(
                    (
                        new_time
                        - datetime(
                            2000,
                            1,
                            1
                        )
                    ).total_seconds()
                    % 86400
                )
            )
        )

        new_time_text = (
            f"{new_time.hour:02d}"
            f"{new_time.minute:02d}"
        )

        start = match.start()
        end = match.end()

        return (
            filename[:start]
            + new_time_text
            + filename[end:]
        )

    #POSIBLE DEPURACION 
    #============================
    #Filtros
    #============================

    def apply_filters(self):

        search_text = (
            self.search_input
            .text()
            .strip()
            .lower()
        )

        filter_type = (
            self.extension_filter.currentData()
        )

        image_extensions = {
            ".jpg",
            ".jpeg",
            ".png",
            ".bmp",
            ".gif",
            ".webp",
            ".tif",
            ".tiff"
        }

        video_extensions = {
            ".mp4",
            ".mkv",
            ".avi",
            ".mov",
            ".wmv",
            ".m4v",
            ".ts",
            ".mpeg",
            ".mpg"
        }

        audio_extensions = {
            ".mp3",
            ".wav",
            ".aac",
            ".flac",
            ".ogg",
            ".m4a"
        }

        multimedia_extensions = (
            image_extensions
            | video_extensions
            | audio_extensions
        )

        filtered_files = []

        for file in self.all_files:

            # Búsqueda por nombre
                #nombre_archivo = str(file.name).lower() intento 1
            if (
                search_text
                and search_text not in file.name.lower()
            ):
                continue

            extension = file.suffix.lower()

            # Filtro por tipo
            if filter_type == "images":

                if extension not in image_extensions:
                    continue

            elif filter_type == "videos":

                if extension not in video_extensions:
                    continue

            elif filter_type == "audio":

                if extension not in audio_extensions:
                    continue

            elif filter_type == "others":

                if extension in multimedia_extensions:
                    continue

            filtered_files.append(file)

        self.populate_table(filtered_files)
    #POSIBLE DEPURACION

    #====
    #Filto2
    #====
    def populate_table(self, files):

        self.table.setRowCount(0)

        for file in files:

            row = self.table.rowCount()

            self.table.insertRow(row)

            self.table.setItem(
                row,
                0,
                QTableWidgetItem(file.name)
            )

            self.table.setItem(
                row,
                1,
                QTableWidgetItem("")
            )

            self.table.setItem(
                row,
                2,
                QTableWidgetItem("")
            )

            self.table.setItem(
                row,
                3,
                QTableWidgetItem("Pendiente")
            )

        count = len(files)

        self.file_counter.setText(
            f"{count} archivo"
            if count == 1
            else f"{count} archivos"
        )

    #crearmos un prosesamiento :v
    def start_file_worker(self, operations):

        if self.thread is not None:
            return

        self.successful_operations = []

        self.progress_bar.setValue(0)

        self.process_status.setText(
            "Procesando..."
        )

        self.thread = QThread()

        self.worker = FileWorker(
            operations
        )

        self.worker.moveToThread(
            self.thread
        )

        # Iniciar trabajo
        self.thread.started.connect(
            self.worker.run
        )

        # Progreso
        self.worker.progress.connect(
            self.progress_bar.setValue
        )

        # Archivo procesado
        self.worker.file_processed.connect(
            self.on_file_processed
        )

        # Error general
        self.worker.error.connect(
            self.on_worker_error
        )

        # Finalización
        self.worker.finished.connect(
            self.thread.quit
        )

        self.worker.finished.connect(
            self.worker.deleteLater
        )

        self.thread.finished.connect(
            self.thread.deleteLater
        )

        self.thread.finished.connect(
            self.on_worker_finished
        )

        self.thread.start()

        self.worker_error_message = None
        self.successful_operations = []
        self.undo_button.setEnabled(False)
    #crearmos un prosesamiento :v
    #resultados

    def on_file_processed(
        self,
        old_name,
        new_name,
        success,
        message
    ):

        if success:

            self.successful_operations.append({
                "source": str(
                    self.current_folder
                    / old_name
                ),
                "destination": str(
                    self.current_folder
                    / new_name
                )
            })

        # Buscar archivo en tabla
        for row in range(
            self.table.rowCount()
        ):

            item = self.table.item(
                row,
                0
            )

            if (
                item
                and item.text() == old_name
            ):

                if success:

                    self.table.setItem(
                        row,
                        0,
                        QTableWidgetItem(
                        new_name
                        )
                    )

                    self.table.setItem(
                        row,
                        1,
                        QTableWidgetItem(
                            new_name
                        )
                    )

                    self.table.setItem(
                        row,
                        3,
                        QTableWidgetItem(
                            "Procesado"
                     )
                    )

                else:

                    self.table.setItem(
                        row,
                        3,
                        QTableWidgetItem(
                            "Error"
                        )
                    )

                break
    #resultados

    #Finalizar correctamente

    def on_worker_finished(self):

        # La señal finished de QThread confirma
        # que el hilo ya terminó.
        self.thread = None
        self.worker = None

        if self.worker_error_message:

            self.process_status.setText(
                "Proceso fallido"
            )

            self.undo_button.setEnabled(
                bool(self.last_operation)
            )

            self.refresh_file_list()
            return

        self.progress_bar.setValue(100)
        self.process_status.setText("Completado")

        # Solo registrar operaciones exitosas.
        if self.successful_operations:

            self.last_operation = [
                operation.copy()
                for operation in self.successful_operations
            ]

        self.undo_button.setEnabled(
            bool(self.last_operation)
        )

        self.refresh_file_list()

        QMessageBox.information(
            self,
            "Proceso completado",
            (
                "Archivos modificados: "
                f"{len(self.successful_operations)}"
            )
        )
        # finalizacion worker (.w.)
        # self.worker_error_message = None

    def refresh_file_list(self):

        if not self.current_folder:
            return

        try:

            self.all_files = sorted(
                [
                    file
                    for file
                    in self.current_folder.iterdir()
                    if file.is_file()
                ],
                key=lambda file: file.name.lower()
            )

            self.apply_filters()

        except OSError as error:

            QMessageBox.critical(
                self,
                "Error",
                f"No se pudo actualizar la carpeta:\n{error}"
            )
    def on_worker_error(self, message):

        self.worker_error_message = message

        self.process_status.setText(
            "Error de precesamiento"
        )

        QMessageBox.critical(
            self,
            "Error",
         message
        )
    #Finalizar correctamente

    # =================
    # Deshacer =======>
    # =================

    def undo_last_operation(self):

        if not self.last_operation:

            QMessageBox.information(
                self,
                "Deshacer",
                "No existe ninguna operación para deshacer."
            )

            return

        if self.thread is not None:

            QMessageBox.warning(
                self,
                "Proceso activo",
                (
                    "Espera a que termine el proceso "
                    "actual antes de deshacer."
                )
            )

            return

        confirmation = QMessageBox.question(
            self,
            "Deshacer última operación",
            (
                f"Se restaurarán "
                f"{len(self.last_operation)} "
                f"archivo(s).\n\n"
                "¿Deseas continuar?"
            ),
            QMessageBox.Yes
            | QMessageBox.No
        )

        if confirmation != QMessageBox.Yes:
            return

        reverse_operations = []

        for operation in reversed(
            self.last_operation
        ):

            reverse_operations.append({
                "source":
                    operation["destination"],

                "destination":
                    operation["source"]
            })

        # IMPORTANTE:
        # vaciamos antes para que el proceso de deshacer
        # no vuelva a registrarse como otra operación normal.

        self.undo_failed = False
        self.undo_success_count = 0

        self.undo_button.setEnabled(
            False
        )

        self.start_undo_worker(
            reverse_operations
        )
    # =================
    # Deshacer <=======
    # =================

    def start_undo_worker(
        self,
        operations
    ):

        self.worker_error_message = None

        if self.thread is not None:
            return

        self.progress_bar.setValue(
            0
        )

        self.process_status.setText(
            "Deshaciendo..."
        )

        # Crear Thread
        self.thread = QThread()

        # Crear Worker
        self.worker = FileWorker(
            operations
        )

        # Mover Worker al Thread
        self.worker.moveToThread(
            self.thread
        )

        # Iniciar
        self.thread.started.connect(
            self.worker.run
        )

        # Barra de progreso
        self.worker.progress.connect(
            self.progress_bar.setValue
        )

        # Resultado individual
        self.worker.file_processed.connect(
            self.on_undo_file_processed
        )

        # Errores
        self.worker.error.connect(
            self.on_worker_error
        )

        # Terminar Thread
        self.worker.finished.connect(
            self.thread.quit
        )

        self.worker.finished.connect(
            self.worker.deleteLater
        )

        self.thread.finished.connect(
            self.thread.deleteLater
        )

        self.thread.finished.connect(
            self.on_undo_finished
        )

        # Iniciar Thread
        self.thread.start()

    def on_undo_file_processed(
        self,
        old_name,
        new_name,
        success,
        message
    ):

        if success:

            self.undo_success_count += 1

            logger.info(
                "DESHACER | %s -> %s",
                old_name,
                new_name
            )

        else:

            self.undo_failed = True

            logger.error(
                "ERROR DESHACER | %s -> %s | %s",
                old_name,
                new_name,
                message
            )

    def on_undo_finished(self):

        self.thread = None
        self.worker = None

        if self.worker_error_message or self.undo_failed:

            self.process_status.setText(
            "Error al deshacer"
            )

            self.undo_button.setEnabled(
                bool(self.last_operation)
            )

            self.refresh_file_list()
            return

        self.progress_bar.setValue(100)

        self.process_status.setText(
            "Operación deshecha"
        )

        # Ahora sí podemos limpiar el historial.
        self.last_operation = []

        self.undo_button.setEnabled(False)

        self.refresh_file_list()

        QMessageBox.information(
            self,
            "Deshacer",
            (
                "Se restauraron correctamente "
                f"{self.undo_success_count} archivos."
            )
        )