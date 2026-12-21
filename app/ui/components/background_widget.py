
from PySide6.QtCore import Qt, QRectF, QTimer
from PySide6.QtGui import (
    QColor,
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
                "Tipo de fondo no vÃ¡lido."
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

        self.pixmap = (
            QPixmap(str(path))
            if path else QPixmap()
        )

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

        dark = (
            self.manager.settings["theme"] == "dark"
        )

        base_color = (
            QColor("#202020")
            if dark else QColor("#F5F5F5")
        )

        painter.fillRect(
            self.rect(),
            base_color
        )

        if self.pixmap.isNull():
            return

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

        overlay_color = (
            QColor(0, 0, 0)
            if dark else QColor(255, 255, 255)
        )

        overlay_color.setAlpha(
            round(opacity * 255 / 100)
        )

        painter.fillRect(
            self.rect(),
            overlay_color
        )
