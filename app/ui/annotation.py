from app.ui.drawing import Canvas
from uuid import uuid4

from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog, QComboBox, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QMessageBox
)

from app.image.image_loader import ImageLoader


class AnnotationDialog(QDialog):
    def __init__(self, parent, root, names, folder, step, split):
        from ultralytics.utils import YAML
        super().__init__(parent)
        self.setWindowTitle("Etiquetar capturas · " + split)
        self.resize(900, 640)
        self.paths = ImageLoader().list_images(folder)[::step]
        if not self.paths:
            raise ValueError("No hay imágenes compatibles.")
        self.root = root
        self.split = split
        file = root / "data.yaml"
        if file.exists():
            if YAML.load(file)["names"] != names:
                raise ValueError("Conserva las clases y el orden originales o crea otro conjunto.")
        else:
            YAML.save(file, dict(names=names, train="images/train", val="images/val"))
        for part in ("images", "labels"):
            (root / part / split).mkdir(parents=True, exist_ok=True)
        self.index = 0
        layout = QVBoxLayout(self)
        self.info = QLabel()
        layout.addWidget(self.info)
        classes = QComboBox()
        classes.addItems(names)
        layout.addWidget(classes)
        layout.addWidget(QLabel("YOLO usa el rectángulo que rodea cada figura. Guarda sin marcas solo si la imagen es normal."))
        self.canvas = Canvas(classes)
        layout.addLayout(self.canvas.toolbar())
        layout.addWidget(self.canvas, 1)
        row = QHBoxLayout()
        layout.addLayout(row)
        for title, action in [("Saltar", self.advance),
                              ("Guardar y seguir", self.save)]:
            button = QPushButton(title)
            button.clicked.connect(action)
            row.addWidget(button)
        self.load()

    def load(self):
        path = self.paths[self.index]
        self.canvas.image = QPixmap(str(path))
        self.canvas.clear()
        self.canvas.update()
        self.info.setText(f"{self.index+1} / {len(self.paths)} · {path.name}")

    def advance(self):
        self.index += 1
        if self.index == len(self.paths):
            self.accept()
        else:
            self.load()

    def save(self):
        if self.canvas.pending:
            QMessageBox.warning(self, "Trazado", "Cierra el trazado antes de guardar.")
            return
        stem = uuid4().hex
        image = self.root / "images" / self.split / (stem + ".png")
        label = self.root / "labels" / self.split / (stem + ".txt")
        try:
            if not self.canvas.image.save(str(image)):
                raise ValueError("No se pudo guardar la imagen.")
            label.write_text("".join(" ".join(map(str, box)) + "\n"
                                     for box in self.canvas.boxes), "utf8")
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, "Captura", str(exc))
            return
        self.advance()
