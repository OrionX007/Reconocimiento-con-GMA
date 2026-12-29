from app.core.themes import THEMES

from PySide6.QtCore import Qt, QRectF, QTimer
from PySide6.QtGui import (
    QColor, QImageReader, QPen,
    QPainter,
    QPixmap
)
from PySide6.QtWidgets import QWidget


class BackgroundWidget(QWidget):

    def __init__(
        self,
        manager,
        image_key="main_image",
        parent=None
    ):
        super().__init__(parent)

        if image_key not in (
            "main_image", "sidebar_image"
        ):
            raise ValueError(
                "Tipo de fondo no válido."
            )

        self.manager = manager
        self.image_key = image_key

        self.pixmap = QPixmap()
        self.resize_timer = QTimer(self)
        self.resize_timer.setSingleShot(True)
        self.resize_timer.timeout.connect(self.update)

        self.manager.changed.connect(
            self.reload_background
        )

        self.reload_background()

    def reload_background(self):
        path = self.manager.image_path(
            self.image_key
        )

        self.pixmap = QPixmap()
        if path:
            reader = QImageReader(str(path))
            size = reader.size()
            maximum = 1600 if self.image_key == "sidebar_image" else 2560
            if max(size.width(), size.height()) > maximum:
                reader.setScaledSize(size.scaled(maximum, maximum, Qt.KeepAspectRatio))
            self.pixmap = QPixmap.fromImage(reader.read())
        self.update()

    def resizeEvent(self, event):
        # Escalado rápido durante el arrastre y suavizado al soltar.
        self.resize_timer.start(120)
        super().resizeEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.SmoothPixmapTransform, not self.resize_timer.isActive()
        )

        key = self.manager.settings["theme"]
        theme = THEMES[key]
        painter.fillRect(self.rect(), QColor(theme.base))
        if not self.pixmap.isNull():
            self.paint_image(painter, theme)
        if key == "christmas":
            self.paint_garland(painter)

    def paint_garland(self, painter):
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor("#497965"), 2))
        painter.drawLine(0, 3, self.width(), 3)
        for i, x in enumerate(range(16, self.width(), 38)):
            color = ("#FFD485", "#EF6675", "#E0FFF1")[i % 3]
            painter.setPen(QPen(QColor("#739484"), 1))
            y = (10, 15, 12)[i % 3]
            painter.drawLine(x, 3, x, y)
            painter.setBrush(QColor(color))
            painter.drawEllipse(QRectF(x-4, y-2, 8, 9))

    def paint_image(self, painter, theme):
        target = QRectF(self.rect())

        image_width = self.pixmap.width()
        image_height = self.pixmap.height()

        if image_width <= 0 or image_height <= 0:
            return

        scale_x = target.width() / image_width
        scale_y = target.height() / image_height

        mode = self.manager.settings["image_mode"]

        scale = (
            max(scale_x, scale_y)
            if mode == "cover"
            else min(scale_x, scale_y)
        )

        width = image_width * scale
        height = image_height * scale

        destination = QRectF(
            (target.width() - width) / 2,
            (target.height() - height) / 2,
            width,
            height
        )

        painter.drawPixmap(
            destination,
            self.pixmap,
            QRectF(self.pixmap.rect())
        )

        overlay_key = (
            "sidebar_overlay"
            if self.image_key == "sidebar_image"
            else "main_overlay"
        )

        opacity = self.manager.settings[
            overlay_key
        ]

        overlay_color = QColor(theme.base)

        overlay_color.setAlpha(
            round(opacity * 255 / 100)
        )

        painter.fillRect(
            self.rect(),
            overlay_color
        )
