import re
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QProcess, QProcessEnvironment, Signal, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QLineEdit, QSpinBox,
    QComboBox, QPlainTextEdit, QFileDialog, QMessageBox
)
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

        self.file = QLineEdit()
        self.file.setReadOnly(True)
        self.file.setPlaceholderText("Elige una carpeta para empezar o abre un conjunto guardado")
        row("1   Datos", self.file, button("Crear conjunto", self.create),
            button("Abrir YAML", self.open))
        self.classes = QLineEdit("sin_senal, barras_color, pixelacion, publicidad")
        row("Clases", self.classes)
        self.classes.setToolTip("Separa las clases con comas antes de etiquetar.")
        self.train_button = button("Etiquetar entrenamiento", lambda: self.annotate("train"))
        self.val_button = button("Etiquetar validación", lambda: self.annotate("val"))
        row("2   Capturas", self.train_button, self.val_button)
        self.hint = QLabel("Usa grabaciones distintas. Por defecto se toma 1 de cada 30 imágenes.")
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        self.epochs = number(1, 1000, 30)
        self.batch = number(1, 128, 2)
        self.size = number(64, 2048, 640, 32)
        self.interval = number(1, 3600, 30)
        self.interval.valueChanged.connect(lambda n: self.hint.setText(
            f"Usa grabaciones distintas. Se toma 1 de cada {n} imágenes."))
        advanced = QPushButton("Opciones avanzadas")
        advanced.setCheckable(True)
        options = QWidget()
        fields = QHBoxLayout(options)
        fields.setContentsMargins(0, 0, 0, 0)
        for label, field in [("Cada N imágenes", self.interval), ("Épocas", self.epochs),
                             ("Lote", self.batch), ("Resolución", self.size)]:
            fields.addWidget(QLabel(label))
            fields.addWidget(field)
        options.hide()
        advanced.toggled.connect(options.setVisible)
        self.start = button("Entrenar", self.run)
        self.start.setObjectName("primaryAction")
        self.stop = button("Cancelar", self.cancel)
        self.stop.setEnabled(False)
        self.results = button("Ver resultados", self.show_results)
        self.results.setEnabled(False)
        row("3   Entrenamiento", self.start, self.stop, self.results, advanced)
        layout.addWidget(options)
        self.models = QComboBox()
        self.refresh(active_model())
        row("Modelo", self.models, button("Activar modelo", self.use_model))
        self.status = QLabel("Se entrenará el modelo activo indicado arriba.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        details = QPushButton("Registro técnico")
        details.setCheckable(True)
        layout.addWidget(details)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(100)
        self.log.hide()
        details.toggled.connect(self.log.setVisible)
        self.details = details
        layout.addWidget(self.log, 1)
        layout.addStretch()
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.error)

    def description(self):
        torch = sys.modules.get("torch")
        name = "GPU / CPU automática"
        if torch and hasattr(torch, "cuda"):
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
            self.status.setText("Modelo activo para nuevos análisis: " + self.description())
        except OSError as exc:
            self.status.setText(str(exc))

    def create(self):
        folder = QFileDialog.getExistingDirectory(self, "Destino del nuevo conjunto", str(ROOT/"dataset"))
        if folder:
            root = Path(folder) / datetime.now().strftime("tv_%Y%m%d_%H%M%S")
            self.file.setText(str(root / "data.yaml"))
            self.classes.setReadOnly(False)
            self.status.setText("Revisa las clases y etiqueta las dos carpetas.")
            self.update_counts()

    def open(self):
        path, _ = QFileDialog.getOpenFileName(self, "Datos YOLO", str(ROOT/"dataset"), "YOLO (*.yaml *.yml)")
        if path:
            try:
                from ultralytics.utils import YAML
                names = YAML.load(path)["names"]
                if isinstance(names, dict):
                    names = [names[i] for i in range(len(names))]
                self.classes.setText(", ".join(names))
                self.classes.setReadOnly(True)
                self.file.setText(path)
                self.update_counts()
            except Exception as exc:
                self.status.setText(f"Datos inválidos: {exc}")

    def update_counts(self):
        root = Path(self.file.text()).parent
        for split, label, button in (("train", "entrenamiento", self.train_button),
                                     ("val", "validación", self.val_button)):
            count = sum(1 for _ in (root / "labels" / split).glob("*.txt"))
            button.setText(f"Etiquetar {label} ({count})")

    def annotate(self, split):
        try:
            if not self.file.text():
                self.create()
            if not self.file.text():
                return
            file = Path(self.file.text())
            if file.exists():
                from ultralytics.utils import YAML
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
                                          split)
                self.classes.setReadOnly(True)
                editor.exec()
                editor.deleteLater()
                self.update_counts()
        except Exception as exc:
            QMessageBox.warning(self, "Etiquetado", str(exc))

    def running(self):
        return self.process.state() != QProcess.NotRunning

    def run(self):
        if not Path(self.file.text()).is_file():
            self.status.setText("Abre un YAML o etiqueta las capturas de ambos grupos.")
            return
        self.output = RUNS / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        self.cancelled = False
        self.status.setText("Entrenando… Puedes seguir usando la aplicación.")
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
        epochs = re.findall(r"(?:^|\s)(\d+)/(\d+)\s+\S*G", text)
        if epochs:
            current, total = epochs[-1]
            self.status.setText(f"Entrenando · Época {current} de {total}")
        self.log.appendPlainText(re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", text).strip())

    def cancel(self):
        self.cancelled = True
        self.process.kill()

    def error(self, code):
        if code == QProcess.FailedToStart:
            self.start.setEnabled(True)
            self.stop.setEnabled(False)
            self.status.setText(self.process.errorString())

    def finished(self, code, status):
        self.read()
        self.start.setEnabled(True)
        self.stop.setEnabled(False)
        self.results.setEnabled(self.output.is_dir())
        best = self.output / "weights/best.pt"
        if self.cancelled:
            self.status.setText("Entrenamiento cancelado.")
        elif code == 0 and best.is_file():
            self.refresh(best)
            self.status.setText("Finalizado. Pulsa Activar modelo para usar el resultado.")
        else:
            self.status.setText("Error de entrenamiento. Revisa el registro técnico.")
            self.details.setChecked(True)

    def show_results(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.output)))
