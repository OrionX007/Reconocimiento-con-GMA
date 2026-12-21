
from datetime import datetime

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QGroupBox,
    QMessageBox,
    QSplitter
)

from app.core.supervision_service import SupervisionService
from app.core.performance_reader import PerformanceReader


class SupervisionPage(QWidget):

    def __init__(self, appearance_manager=None):
        super().__init__()

        self.appearance_manager = appearance_manager

        self.service = SupervisionService()
        self.performance_reader = PerformanceReader()

        self.sessions = []
        self.visible_sessions = []

        self.create_ui()
        self.refresh_data()

    def create_ui(self):
        self.setObjectName("supervisionRoot")
        self.setAutoFillBackground(False)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)

        title = QLabel("Panel de supervisión")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Estadísticas e historial de "
            "las sesiones de análisis integrado."
        )
        subtitle.setObjectName("pageSubtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # =====================================
        # TARJETAS DE ESTADÍSTICAS
        # =====================================

        statistics_layout = QGridLayout()

        self.total_value = self.create_stat_card(
            statistics_layout,
            "Sesiones totales", 0, 0
        )

        self.completed_value = self.create_stat_card(
            statistics_layout,
            "Completadas", 0, 1
        )

        self.error_value = self.create_stat_card(
            statistics_layout,
            "Con errores", 0, 2
        )

        self.alerts_value = self.create_stat_card(
            statistics_layout,
            "Alertas importadas", 0, 3
        )

        self.pending_value = self.create_stat_card(
            statistics_layout,
            "Alertas pendientes", 1, 0
        )

        self.validated_value = self.create_stat_card(
            statistics_layout,
            "Alertas validadas", 1, 1
        )

        self.discarded_value = self.create_stat_card(
            statistics_layout,
            "Alertas descartadas", 1, 2
        )

        self.cancelled_value = self.create_stat_card(
            statistics_layout,
            "Sesiones canceladas", 1, 3
        )

        layout.addLayout(statistics_layout)

        # =====================================
        # FILTROS Y ACTUALIZACIÓN
        # =====================================

        actions = QHBoxLayout()

        self.refresh_button = QPushButton(
            "Actualizar información"
        )

        self.status_filter = QComboBox()

        self.status_filter.addItems([
            "Todas",
            "Preparada",
            "En ejecución",
            "Interrumpida",
            "Completada",
            "Cancelada",
            "Error"
        ])

        actions.addWidget(self.refresh_button)
        actions.addStretch()
        actions.addWidget(QLabel("Estado:"))
        actions.addWidget(self.status_filter)

        layout.addLayout(actions)

        # =====================================
        # HISTORIAL Y DETALLES
        # =====================================

        splitter = QSplitter(Qt.Horizontal)

        history_group = QGroupBox(
            "Historial de sesiones"
        )

        history_layout = QVBoxLayout(
            history_group
        )

        self.sessions_table = QTableWidget()
        self.sessions_table.setObjectName("supervisionTable")
        self.sessions_table.setColumnCount(6)

        self.sessions_table.setHorizontalHeaderLabels([
            "Fecha",
            "ID de sesión",
            "Estado",
            "Alertas",
            "Confianza",
            "Duración"
        ])

        self.sessions_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents
        )

        self.sessions_table.horizontalHeader().setStretchLastSection(
            True
        )

        self.sessions_table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        self.sessions_table.setSelectionMode(
            QAbstractItemView.SingleSelection
        )

        self.sessions_table.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        history_layout.addWidget(
            self.sessions_table
        )

        splitter.addWidget(history_group)

        details_group = QGroupBox(
            "Detalles de la sesión"
        )

        details_layout = QVBoxLayout(
            details_group
        )

        self.details_label = QLabel(
            "Selecciona una sesión del historial."
        )

        self.details_label.setWordWrap(True)

        self.details_label.setTextInteractionFlags(
            Qt.TextSelectableByMouse
        )

        self.details_label.setAlignment(
            Qt.AlignTop | Qt.AlignLeft
        )

        details_layout.addWidget(
            self.details_label, 1
        )

        # Métricas de la sesión seleccionada.
        performance_group = QGroupBox("Rendimiento de la sesión")
        performance_layout = QGridLayout(performance_group)
        self.performance_values = {}
        for index, (key, label) in enumerate((
            ("total", "Tiempo total"),
            ("opencv", "OpenCV"),
            ("yolo", "YOLO"),
            ("alertas", "Alertas"),
        )):
            title_label = QLabel(label)
            value_label = QLabel("Sin datos")
            value_label.setObjectName("performanceValue")
            value_label.setAlignment(Qt.AlignCenter)
            performance_layout.addWidget(title_label, index // 2 * 2, index % 2)
            performance_layout.addWidget(value_label, index // 2 * 2 + 1, index % 2)
            self.performance_values[key] = value_label
        details_layout.addWidget(performance_group)

        self.open_folder_button = QPushButton(
            "Abrir carpeta de sesión"
        )

        self.open_opencv_button = QPushButton(
            "Abrir reporte OpenCV"
        )

        self.open_yolo_button = QPushButton(
            "Abrir reporte YOLO"
        )

        self.open_folder_button.setEnabled(False)
        self.open_opencv_button.setEnabled(False)
        self.open_yolo_button.setEnabled(False)

        details_layout.addWidget(
            self.open_folder_button
        )

        details_layout.addWidget(
            self.open_opencv_button
        )

        details_layout.addWidget(
            self.open_yolo_button
        )

        splitter.addWidget(details_group)
        splitter.setSizes([650, 350])

        layout.addWidget(splitter, 1)

        self.status_label = QLabel(
            "Preparado para consultar sesiones."
        )

        layout.addWidget(self.status_label)

        # =====================================
        # CONEXIONES
        # =====================================

        self.refresh_button.clicked.connect(
            self.refresh_data
        )

        self.status_filter.currentTextChanged.connect(
            self.apply_filter
        )

        self.sessions_table.itemSelectionChanged.connect(
            self.show_selected_session
        )

        self.open_folder_button.clicked.connect(
            self.open_session_folder
        )

        self.open_opencv_button.clicked.connect(
            lambda: self.open_report(
                "opencv_report"
            )
        )

        self.open_yolo_button.clicked.connect(
            lambda: self.open_report(
                "yolo_report"
            )
        )

    def create_stat_card(
        self, grid, name, row, column
    ):
        group = QGroupBox(name)
        group.setObjectName("supervisionStatCard")

        card_layout = QVBoxLayout(group)

        value = QLabel("0")
        value.setAlignment(Qt.AlignCenter)

        font = value.font()
        font.setPointSize(22)
        font.setBold(True)
        value.setFont(font)

        card_layout.addWidget(value)

        grid.addWidget(
            group, row, column
        )

        return value

    def refresh_data(self):
        try:
            self.sessions = (
                self.service.get_sessions()
            )

            stats = (
                self.service.get_statistics(
                    self.sessions
                )
            )

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Error de supervisión",
                str(exc)
            )
            return

        self.total_value.setText(
            str(stats["total"])
        )

        self.completed_value.setText(
            str(stats["completed"])
        )

        self.error_value.setText(
            str(stats["errors"])
        )

        self.alerts_value.setText(
            str(stats["alerts_imported"])
        )

        self.pending_value.setText(
            str(stats["pending_alerts"])
        )

        self.validated_value.setText(
            str(stats["validated_alerts"])
        )

        self.discarded_value.setText(
            str(stats["discarded_alerts"])
        )

        self.cancelled_value.setText(
            str(stats["cancelled"])
        )

        self.apply_filter()

        self.status_label.setText(
            f"Se encontraron {len(self.sessions)} sesiones."
        )

    def read_performance(self, session):
        """Recupera métricas sin afectar sesiones antiguas o dañadas."""
        try:
            folder = self.service.get_session_folder(session)
            return self.performance_reader.read_session(folder)
        except (OSError, ValueError, TypeError, KeyError):
            return None

    def update_performance_cards(self, metrics):
        for key, label in self.performance_values.items():
            seconds = metrics.get(key) if metrics else None
            label.setText(self.performance_reader.format_duration(seconds))

    def apply_filter(self, *_):
        selected = (
            self.status_filter.currentText()
        )

        self.visible_sessions = [
            session for session in self.sessions
            if selected == "Todas"
            or session.get("status") == selected
        ]

        self.sessions_table.blockSignals(True)
        self.sessions_table.setRowCount(
            len(self.visible_sessions)
        )

        for row, session in enumerate(
            self.visible_sessions
        ):
            settings = session.get(
                "settings", {}
            )

            confidence = settings.get(
                "confidence", 0
            )

            metrics = self.read_performance(session)
            duration = self.performance_reader.format_duration(
                metrics.get("total") if metrics else None
            )

            values = [
                self.format_date(
                    session.get("created_at", "")
                ),
                session.get("session_id", "")[:12],
                session.get("status", ""),
                str(
                    session.get("alerts_imported", 0)
                ),
                f"{confidence:.0%}",
                duration
            ]

            for column, value in enumerate(values):
                self.sessions_table.setItem(
                    row,
                    column,
                    QTableWidgetItem(str(value))
                )

        self.sessions_table.clearSelection()
        self.sessions_table.blockSignals(False)
        self.clear_details()

    def format_date(self, value):
        try:
            date = datetime.fromisoformat(value)
            return date.strftime(
                "%d/%m/%Y %H:%M"
            )
        except (TypeError, ValueError):
            return str(value)

    def selected_session(self):
        row = self.sessions_table.currentRow()

        if (
            row < 0
            or row >= len(self.visible_sessions)
            or not self.sessions_table.selectedItems()
        ):
            return None

        return self.visible_sessions[row]

    def clear_details(self):
        self.update_performance_cards(None)
        self.details_label.setText(
            "Selecciona una sesión del historial."
        )

        self.open_folder_button.setEnabled(False)
        self.open_opencv_button.setEnabled(False)
        self.open_yolo_button.setEnabled(False)

    def show_selected_session(self):
        session = self.selected_session()

        if session is None:
            self.clear_details()
            return

        settings = session.get(
            "settings", {}
        )
        self.update_performance_cards(self.read_performance(session))

        self.details_label.setText(
            f"ID: {session.get('session_id', '')}\n\n"
            f"Estado: {session.get('status', '')}\n"
            f"Inicio: {self.format_date(session.get('created_at', ''))}\n"
            f"Finalización: "
            f"{self.format_date(session.get('completed_at')) if session.get('completed_at') else 'No registrada'}\n\n"
            f"Producción:\n{session.get('production_folder', '')}\n\n"
            f"Respaldo:\n{session.get('backup_folder', '')}\n\n"
            f"Confianza YOLO: {settings.get('confidence', 0)}\n"
            f"Umbral OpenCV: {settings.get('threshold', 0)}\n"
            f"Área mínima: {settings.get('min_area', 0)}\n\n"
            f"Alertas importadas: {session.get('alerts_imported', 0)}\n"
            f"Error: {session.get('error') or 'Ninguno'}"
        )

        self.open_folder_button.setEnabled(True)

        for button, report_type in [
            (self.open_opencv_button, "opencv_report"),
            (self.open_yolo_button, "yolo_report")
        ]:
            try:
                path = self.service.get_report_path(
                    session, report_type
                )
                button.setEnabled(path is not None)
            except (OSError, ValueError):
                button.setEnabled(False)

    def open_session_folder(self):
        session = self.selected_session()

        if session is None:
            return

        try:
            folder = self.service.get_session_folder(
                session
            )

            QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(folder))
            )

        except (OSError, ValueError) as exc:
            QMessageBox.warning(
                self,
                "No se pudo abrir la sesión",
                str(exc)
            )

    def open_report(self, report_type):
        session = self.selected_session()

        if session is None:
            return

        try:
            path = self.service.get_report_path(
                session, report_type
            )

            if path is None:
                raise FileNotFoundError(
                    "El reporte no está disponible."
                )

            QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(path))
            )

        except (OSError, ValueError) as exc:
            QMessageBox.warning(
                self,
                "No se pudo abrir el reporte",
                str(exc)
            )
