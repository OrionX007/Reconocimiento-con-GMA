import re
import sys
from datetime import datetime
from pathlib import Path

import torch
from PySide6.QtCore import QProcess, QProcessEnvironment, Signal, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QLineEdit, QSpinBox,
    QComboBox, QPlainTextEdit, QFileDialog, QMessageBox
)
from ultralytics.utils import YAML
from app.ai.runtime import ROOT, RUNS, BASE, device, active_model, activate
from app.ui.annotation import AnnotationDialog


def number(low, high, default, step=1):
    field = QSpinBox()
    field.setRange(low, high)
    field.setSingleStep(step)
    field.setValue(default)
    return field


class TrainingPanel(QWidget):
    model_changed = Signal()

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)

        def row(*items):
            line = QHBoxLayout()
            for item in items:
                line.addWidget(QLabel(item) if isinstance(item, str) else item)
            layout.addLayout(line)

        def button(title, action):
            btn = QPushButton(title)
            btn.clicked.connect(action)
            return btn

        self.models = QComboBox()
        self.refresh(active_model())
        row("Modelo para detección y entrenamiento", self.models,
            button("Activar modelo", self.use_model))
        self.file = QLineEdit()
        self.file.setReadOnly(True)
        self.file.setPlaceholderText("Crea un conjunto o abre un data.yaml de detección")
        row(self.file, button("Crear conjunto", self.create), button("Abrir YAML", self.open))
        self.classes = QLineEdit("sin_senal, barras_color, pixelacion, publicidad")
        self.split = QComboBox()
        self.split.addItems(["Entrenamiento", "Validación"])
        self.interval = number(1, 3600, 30)
        row("Clases separadas por comas", self.classes)
        row(self.split, "Una captura cada", self.interval, "imágenes",
            button("Etiquetar carpeta", self.annotate))
        hint = QLabel("Usa grabaciones diferentes para entrenamiento y validación. "
                      "Con un intervalo de 30 revisarás 120 de 3600 capturas. "
                      "Para fallas de pantalla completa marca todo el cuadro.")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.epochs = number(1, 1000, 30)
        self.batch = number(1, 128, 4)
        self.size = number(64, 2048, 640, 32)
        row("Épocas", self.epochs, "Lote", self.batch, "Resolución", self.size)
        self.start = button("Entrenar modelo activo", self.run)
        self.stop = button("Cancelar", self.cancel)
        self.stop.setEnabled(False)
        self.results = button("Ver resultados", self.show_results)
        self.results.setEnabled(False)
        row(self.start, self.stop, self.results)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(300)
        layout.addWidget(self.log, 1)
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.error)

    def description(self):
        name = torch.cuda.get_device_name(0) if device() != "cpu" else "CPU"
        return f"{active_model().relative_to(BASE.parent)}  ·  {name}"

    def refresh(self, selected):
        self.models.clear()
        self.models.addItem("YOLO11n original", str(BASE))
        for path in sorted(RUNS.glob("*/weights/best.pt"), reverse=True):
            if not (path.parents[1] / "completado").exists():
                continue
            self.models.addItem(path.parents[1].name, str(path))
        self.models.setCurrentIndex(max(0, self.models.findData(str(selected))))

    def use_model(self):
        try:
            activate(Path(self.models.currentData()))
            self.model_changed.emit()
            self.log.appendPlainText("Modelo activo para nuevos análisis: " + self.description())
        except OSError as exc:
            self.log.appendPlainText(str(exc))

    def create(self):
        folder = QFileDialog.getExistingDirectory(self, "Destino del nuevo conjunto", str(ROOT/"dataset"))
        if folder:
            root = Path(folder) / datetime.now().strftime("tv_%Y%m%d_%H%M%S")
            self.file.setText(str(root / "data.yaml"))
            self.classes.setReadOnly(False)

    def open(self):
        path, _ = QFileDialog.getOpenFileName(self, "Datos YOLO", str(ROOT/"dataset"), "YOLO (*.yaml *.yml)")
        if path:
            try:
                names = YAML.load(path)["names"]
                if isinstance(names, dict):
                    names = [names[i] for i in range(len(names))]
                self.classes.setText(", ".join(names))
                self.classes.setReadOnly(True)
                self.file.setText(path)
            except Exception as exc:
                self.log.appendPlainText(f"Datos inválidos: {exc}")

    def annotate(self):
        try:
            if not self.file.text():
                self.create()
            if not self.file.text():
                return
            file = Path(self.file.text())
            if file.exists():
                data = YAML.load(file)
                if file.name != "data.yaml" or data.get("path") or any(
                    data.get(k) != "images/"+k for k in ("train", "val")
                ):
                    raise ValueError("Para etiquetar crea un conjunto desde la aplicación.")
            names = [n.strip() for n in self.classes.text().split(",")]
            if not all(names) or len(set(names)) != len(names):
                raise ValueError("Introduce clases únicas y sin nombres vacíos.")
            folder = QFileDialog.getExistingDirectory(self, "Carpeta con capturas originales")
            if folder:
                editor = AnnotationDialog(self, file.parent, names, folder, self.interval.value(),
                                          ("train", "val")[self.split.currentIndex()])
                self.classes.setReadOnly(True)
                editor.exec()
        except Exception as exc:
            QMessageBox.warning(self, "Etiquetado", str(exc))

    def running(self):
        return self.process.state() != QProcess.NotRunning

    def run(self):
        if not Path(self.file.text()).is_file():
            self.log.setPlainText("Abre un YAML o etiqueta las capturas de ambos grupos.")
            return
        self.output = RUNS / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        self.cancelled = False
        self.start.setEnabled(False)
        self.stop.setEnabled(True)
        self.results.setEnabled(False)
        self.log.setPlainText("Preparando " + self.description())
        env = QProcessEnvironment.systemEnvironment()
        env.insert("PYTHONUTF8", "1")
        env.insert("YOLO_OFFLINE", "true")
        self.process.setProcessEnvironment(env)
        self.process.setWorkingDirectory(str(ROOT))
        self.process.start(sys.executable, ["-u", "-m", "app.ai.train", self.file.text(),
            str(active_model()), str(self.output), str(self.epochs.value()),
            str(self.batch.value()), str(self.size.value())])

    def read(self):
        text = bytes(self.process.readAllStandardOutput()).decode("utf8", "replace")
        self.log.appendPlainText(re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", text).strip())

    def cancel(self):
        self.cancelled = True
        self.process.kill()

    def error(self, code):
        if code == QProcess.FailedToStart:
            self.start.setEnabled(True)
            self.stop.setEnabled(False)
            self.log.appendPlainText(self.process.errorString())

    def finished(self, code, status):
        self.read()
        self.start.setEnabled(True)
        self.stop.setEnabled(False)
        self.results.setEnabled(self.output.is_dir())
        best = self.output / "weights/best.pt"
        if self.cancelled:
            self.log.appendPlainText("Entrenamiento cancelado.")
        elif code == 0 and best.is_file():
            self.refresh(best)
            self.log.appendPlainText("Finalizado. Pulsa Activar modelo para usar el resultado.")
        else:
            self.log.appendPlainText("Error de entrenamiento. Revisa el registro anterior.")

    def show_results(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.output)))
