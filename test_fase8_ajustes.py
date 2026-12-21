
import sys

from PySide6.QtWidgets import QApplication

from app.core.appearance_manager import AppearanceManager
from app.ui.settings_page import SettingsPage


def main():
    app = QApplication(sys.argv)

    manager = AppearanceManager()

    window = SettingsPage(manager)
    window.setWindowTitle(
        "Gestor Multimedia IA - Prueba de Ajustes"
    )

    window.resize(850, 750)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
