from PySide6.QtCore import Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QFileDialog, QInputDialog, QCheckBox, QSpinBox, QMessageBox
)
from app.ai import references
from app.ui.drawing import Canvas


class ReferencePanel(QWidget):
    changed = Signal()

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)

        def row(*widgets):
            line = QHBoxLayout()
            for widget in widgets:
                line.addWidget(widget)
            layout.addLayout(line)

        def button(title, action):
            btn = QPushButton(title)
            btn.clicked.connect(action)
            return btn

        self.classes = QComboBox()
        self.classes.addItems(["publicidad", "sin_senal", "barras_color", "pixelacion", "logo"])
        self.canvas = Canvas(self.classes)
        row(button("Abrir imagen", self.open), QLabel("Clase"), self.classes,
            button("Nueva clase", self.add_class))
        layout.addLayout(self.canvas.toolbar())
        hint = QLabel("Marca un logo o aviso estable. Para un polígono, haz clic en cada vértice y cierra con el botón derecho. Seleccionar permite mover figuras.")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addWidget(self.canvas, 1)
        self.anywhere = QCheckBox("Buscar en toda la imagen")
        self.anywhere.setToolTip("Desactivado compara solo la zona dibujada. Buscar en toda la imagen es más lento.")
        self.score = QSpinBox()
        self.score.setRange(50,100)
        self.score.setSuffix(" %")
        self.score.setValue(95)
        row(self.anywhere, QLabel("Similitud mínima"), self.score, button("Guardar referencia", self.save))
        self.list = QComboBox()
        self.toggle = button("Desactivar", self.switch)
        self.list.currentIndexChanged.connect(self.sync)
        row(QLabel("Guardadas"), self.list, self.toggle, button("Ver referencia", self.view))
        self.refresh()

    def add_class(self):
        name, ok = QInputDialog.getText(self, "Clase", "Nombre del objeto")
        if ok and name.strip():
            self.choose(name.strip())

    def choose(self, name):
        if self.classes.findText(name) < 0:
            self.classes.addItem(name)
        self.classes.setCurrentText(name)
        return self.classes.currentIndex()

    def open(self):
        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar captura", "", "Imágenes (*.jpg *.jpeg *.png *.bmp *.webp)")
        if path:
            pixmap = QPixmap(path)
            if pixmap.isNull():
                QMessageBox.warning(self, "Imagen", "No se pudo leer la captura.")
                return
            self.canvas.image = pixmap
            self.canvas.clear()

    def save(self):
        if self.canvas.pending:
            QMessageBox.warning(self, "Trazado", "Cierra el trazado antes de guardar.")
            return
        try:
            shapes = [(self.classes.itemText(i), pts) for i, pts in self.canvas.shapes]
            references.save_reference(self.canvas.image, shapes, self.anywhere.isChecked(), self.score.value()/100)
            self.refresh()
            self.changed.emit()
            self.canvas.clear()
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, "Referencia", str(exc))

    def refresh(self):
        self.list.clear()
        self.entries = list(references.records())
        for path, data in self.entries:
            status = "Activa" if data["enabled"] else "Inactiva"
            names = ", ".join(dict.fromkeys(name for name, _ in data["shapes"]))
            self.list.addItem(f"{status} · {names[:34]} · {path.stem[:6]}")
        self.sync()

    def sync(self):
        index = self.list.currentIndex()
        self.toggle.setEnabled(index >= 0)
        if index >= 0:
            self.toggle.setText("Desactivar" if self.entries[index][1]["enabled"] else "Activar")

    def switch(self):
        index = self.list.currentIndex()
        path, data = self.entries[index]
        data["enabled"] = not data["enabled"]
        references.write(path, data)
        self.refresh()
        self.changed.emit()

    def view(self):
        index = self.list.currentIndex()
        if index < 0:
            return
        path, data = self.entries[index]
        self.canvas.image = QPixmap(str(path.with_suffix(".png")))
        self.canvas.clear()
        self.canvas.shapes = [(self.choose(name), points.copy()) for name, points in data["shapes"]]
        self.score.setValue(round(data["threshold"]*100))
        self.anywhere.setChecked(data["anywhere"])
