from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QFrame
)
from PySide6.QtCore import Qt


class HomePage(QWidget):

    def __init__(self):
        super().__init__()

        layout = QVBoxLayout()
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)

        # Título
        title = QLabel("Gestor Multimedia IA")
        title.setObjectName("pageTitle")

        # Subtítulo
        subtitle = QLabel(
            "Administración, procesamiento y análisis inteligente "
            "de archivos multimedia."
        )
        subtitle.setWordWrap(True)
        subtitle.setObjectName("pageSubtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Panel de bienvenida
        welcome = QFrame()
        welcome.setObjectName("welcomePanel")

        welcome_layout = QVBoxLayout()
        welcome_layout.setContentsMargins(30, 30, 30, 30)

        welcome_title = QLabel("Bienvenido")
        welcome_title.setObjectName("panelTitle")

        welcome_text = QLabel(
            "Desde este panel podrás acceder a las diferentes "
            "herramientas del sistema."
        )
        welcome_text.setWordWrap(True)

        welcome_layout.addWidget(welcome_title)
        welcome_layout.addWidget(welcome_text)

        welcome.setLayout(welcome_layout)

        layout.addWidget(welcome)

        # Espacio inferior
        layout.addStretch()

        self.setLayout(layout)