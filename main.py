import sys

from PySide6.QtWidgets import QApplication

from app.ui.main_window import MainWindow
from app.core.session_recovery import SessionRecovery

def main():

    recovery = SessionRecovery()

    recovered_sessions = (
        recovery.recover_interrupted_sessions()
    )

    if recovered_sessions:
        print(
            f"Sesiones interrumpidas recuperadas: "
            f"{len(recovered_sessions)}"
        )

    app = QApplication(sys.argv)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()