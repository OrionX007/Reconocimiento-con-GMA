
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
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
    QComboBox,
    QGroupBox,
    QSplitter,
    QAbstractItemView
)

from app.ai.alert_engine import AlertEngine
from app.core.alert_repository import AlertRepository


class SignalsPage(QWidget):

    def __init__(self):
        super().__init__()

        self.engine = AlertEngine()
        self.repository = AlertRepository()

        self.alerts = []
        self.visible_alerts = []

        self.page = 0
        self.create_ui()

    def create_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)

        title = QLabel("Señales")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Revisión y validación de alertas "
            "generadas a partir del reconocimiento IA."
        )
        subtitle.setObjectName("pageSubtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Controles superiores
        actions = QHBoxLayout()

        self.import_button = QPushButton(
            "Importar resultados YOLO"
        )

        self.refresh_button = QPushButton(
            "Actualizar alertas"
        )

        self.status_filter = QComboBox()
        self.status_filter.addItems([
            "Todas",
            "Pendiente",
            "Validada",
            "Descartada"
        ])

        actions.addWidget(self.import_button)
        actions.addWidget(self.refresh_button)
        actions.addStretch()
        actions.addWidget(QLabel("Estado:"))
        actions.addWidget(self.status_filter)

        layout.addLayout(actions)

        self.summary_label = QLabel(
            "Pendientes: 0 | Validadas: 0 | "
            "Descartadas: 0"
        )

        layout.addWidget(self.summary_label)

        # Tabla y evidencia
        splitter = QSplitter(Qt.Horizontal)

        table_group = QGroupBox("Alertas")
        table_layout = QVBoxLayout(table_group)

        self.alert_table = QTableWidget()
        self.alert_table.setColumnCount(6)

        self.alert_table.setHorizontalHeaderLabels([
            "Fecha",
            "Archivo",
            "Objeto",
            "Confianza",
            "Prioridad",
            "Estado"
        ])

        self.alert_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents
        )

        self.alert_table.horizontalHeader().setStretchLastSection(
            True
        )

        self.alert_table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        self.alert_table.setSelectionMode(
            QAbstractItemView.SingleSelection
        )

        self.alert_table.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        table_layout.addWidget(self.alert_table)
        splitter.addWidget(table_group)

        evidence_group = QGroupBox(
            "Evidencia de la alerta"
        )

        evidence_layout = QVBoxLayout(evidence_group)

        self.evidence_label = QLabel(
            "Selecciona una alerta"
        )

        self.evidence_label.setAlignment(
            Qt.AlignCenter
        )

        self.evidence_label.setMinimumSize(250, 220)

        evidence_layout.addWidget(
            self.evidence_label, 1
        )

        self.details_label = QLabel(
            "Sin alerta seleccionada"
        )

        self.details_label.setWordWrap(True)
        self.details_label.setTextInteractionFlags(
            Qt.TextSelectableByMouse
        )

        evidence_layout.addWidget(
            self.details_label
        )

        splitter.addWidget(evidence_group)
        splitter.setSizes([650, 350])

        layout.addWidget(splitter, 1)

        # Decisiones del operador
        review_actions = QHBoxLayout()

        self.validate_button = QPushButton(
            "Validar alerta"
        )

        self.discard_button = QPushButton(
            "Descartar alerta"
        )

        self.validate_button.setEnabled(False)
        self.discard_button.setEnabled(False)

        review_actions.addWidget(
            self.validate_button
        )

        review_actions.addWidget(
            self.discard_button
        )

        review_actions.addStretch()

        layout.addLayout(review_actions)

        self.status_label = QLabel(
            "Preparado para importar resultados"
        )

        navigation = QHBoxLayout()
        self.previous = QPushButton("Anterior")
        self.next_page = QPushButton("Siguiente")
        self.position = QLabel()
        self.previous.clicked.connect(lambda: self.show_page(self.page - 1))
        self.next_page.clicked.connect(lambda: self.show_page(self.page + 1))
        navigation.addWidget(self.status_label, 1)
        for control in (self.previous, self.position, self.next_page):
            navigation.addWidget(control)
        layout.addLayout(navigation)

        # Conexiones
        self.import_button.clicked.connect(
            self.import_yolo_results
        )

        self.refresh_button.clicked.connect(
            self.refresh_alerts
        )

        self.status_filter.currentTextChanged.connect(
            self.apply_filter
        )

        self.alert_table.itemSelectionChanged.connect(
            self.show_selected_alert
        )

        self.validate_button.clicked.connect(
            lambda: self.review_selected("Validada")
        )

        self.discard_button.clicked.connect(
            lambda: self.review_selected("Descartada")
        )

    def import_yolo_results(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Importar resultados de YOLO",
            "",
            "Archivos JSON (*.json)"
        )

        if not path:
            return

        try:
            alerts = self.engine.generate_alerts(path)

            added = self.repository.add_alerts(
                alerts
            )

            self.refresh_alerts()

            QMessageBox.information(
                self,
                "Importación completada",
                f"Alertas generadas: {len(alerts)}\n"
                f"Alertas nuevas: {added}\n"
                f"Duplicadas: {len(alerts) - added}"
            )

            self.status_label.setText(
                f"Se importaron {added} alertas nuevas"
            )

        except (
            OSError,
            ValueError,
            KeyError,
            TypeError
        ) as error:
            QMessageBox.critical(
                self,
                "Error de importación",
                str(error)
            )

    def refresh_alerts(self):
        try:
            self.alerts = self.repository.load()

        except (OSError, ValueError) as error:
            QMessageBox.critical(
                self,
                "Error de repositorio",
                str(error)
            )
            return

        pending = sum(
            item.get("status") == "Pendiente"
            for item in self.alerts
        )

        validated = sum(
            item.get("status") == "Validada"
            for item in self.alerts
        )

        discarded = sum(
            item.get("status") == "Descartada"
            for item in self.alerts
        )

        self.summary_label.setText(
            f"Pendientes: {pending} | "
            f"Validadas: {validated} | "
            f"Descartadas: {discarded}"
        )

        self.apply_filter(keep_page=True)

    def apply_filter(self, *_, keep_page=False):
        selected_status = self.status_filter.currentText()

        self.visible_alerts = [
            item for item in self.alerts
            if selected_status == "Todas"
            or item.get("status") == selected_status
        ]

        priority_order = {
            "Alta": 0,
            "Media": 1,
            "Baja": 2
        }

        self.visible_alerts.sort(
            key=lambda item: (
                priority_order.get(
                    item.get("priority"), 99
                ),
                item.get("created_at", "")
            )
        )

        self.show_page(self.page if keep_page else 0)

    def show_page(self, page):
        size = 100
        total = len(self.visible_alerts)
        pages = max(1, (total + size - 1) // size)
        self.page = max(0, min(page, pages - 1))
        start = self.page * size
        self.page_alerts = self.visible_alerts[start:start + size]
        self.position.setText(f"{self.page + 1} de {pages} · {total} alertas")
        self.previous.setEnabled(self.page > 0)
        self.next_page.setEnabled(self.page + 1 < pages)
        self.alert_table.setCurrentCell(-1, -1)
        self.alert_table.setRowCount(len(self.page_alerts))
        for row, alert in enumerate(self.page_alerts):
            values = [
                alert.get("created_at", ""),
                alert.get("file_name", ""),
                alert.get("class_name", ""),
                f"{alert.get('confidence', 0):.2%}",
                alert.get("priority", ""),
                alert.get("status", "")
            ]

            for column, value in enumerate(values):
                self.alert_table.setItem(
                    row,
                    column,
                    QTableWidgetItem(str(value))
                )

        self.alert_table.clearSelection()
        self.clear_selection_details()

    def selected_alert(self):
        row = self.alert_table.currentRow()

        if row < 0 or row >= len(self.page_alerts):
            return None

        return self.page_alerts[row]

    def clear_selection_details(self):
        self.evidence_label.clear()
        self.evidence_label.setText(
            "Selecciona una alerta"
        )

        self.details_label.setText(
            "Sin alerta seleccionada"
        )

        self.validate_button.setEnabled(False)
        self.discard_button.setEnabled(False)

    def show_selected_alert(self):
        alert = self.selected_alert()

        if alert is None:
            self.clear_selection_details()
            return

        self.details_label.setText(
            f"Archivo: {alert.get('file_name', '')}\n"
            f"Objeto: {alert.get('class_name', '')}\n"
            f"Confianza: "
            f"{alert.get('confidence', 0):.2%}\n"
            f"Prioridad: {alert.get('priority', '')}\n"
            f"Estado: {alert.get('status', '')}\n"
            f"Coordenadas: {alert.get('bbox', [])}\n"
            f"Revisada: "
            f"{alert.get('reviewed_at') or 'No'}"
        )

        evidence = alert.get("evidence", "")

        self.evidence_label.clear()

        if evidence and Path(evidence).is_file():
            pixmap = QPixmap(evidence)

            if not pixmap.isNull():
                self.evidence_label.setPixmap(
                    pixmap.scaled(
                        400, 300,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation
                    )
                )
            else:
                self.evidence_label.setText(
                    "No se pudo abrir la evidencia"
                )
        else:
            self.evidence_label.setText(
                "Evidencia no disponible"
            )

        pending = (
            alert.get("status") == "Pendiente"
        )

        self.validate_button.setEnabled(pending)
        self.discard_button.setEnabled(pending)

    def review_selected(self, new_status):
        alert = self.selected_alert()

        if alert is None:
            return

        if alert.get("status") != "Pendiente":
            return

        response = QMessageBox.question(
            self,
            "Confirmar revisión",
            f"¿Deseas marcar esta alerta como "
            f"{new_status.lower()}?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if response != QMessageBox.Yes:
            return

        try:
            updated = self.repository.update_status(
                alert["id"],
                new_status
            )

            if not updated:
                raise ValueError(
                    "La alerta ya no existe."
                )

            self.refresh_alerts()

            self.status_label.setText(
                f"Alerta marcada como {new_status}"
            )

        except (OSError, ValueError) as error:
            QMessageBox.critical(
                self,
                "Error al revisar alerta",
                str(error)
            )
