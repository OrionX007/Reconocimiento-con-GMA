
from threading import Event

from PySide6.QtCore import QObject, Signal, Slot

from app.core.comparison_engine import (
    ComparisonEngine,
    ComparisonCancelled
)


class ComparisonWorker(QObject):

    progress = Signal(int)
    completed = Signal(list)
    cancelled = Signal()
    error = Signal(str)
    finished = Signal()

    def __init__(self, production_folder, backup_folder):
        super().__init__()

        self.production_folder = production_folder
        self.backup_folder = backup_folder

        self.engine = ComparisonEngine()
        self._cancel_event = Event()

    def request_cancel(self):
        # Seguro para llamar desde el hilo de la interfaz.
        self._cancel_event.set()

    @Slot()
    def run(self):
        try:
            results = self.engine.compare_folders(
                self.production_folder,
                self.backup_folder,
                progress_callback=self.progress.emit,
                should_cancel=self._cancel_event.is_set
            )

            if self._cancel_event.is_set():
                self.cancelled.emit()
            else:
                self.completed.emit(results)

        except ComparisonCancelled:
            self.cancelled.emit()

        except (OSError, ValueError) as exc:
            self.error.emit(str(exc))

        except Exception as exc:
            self.error.emit(
                f"Error inesperado: {exc}"
            )

        finally:
            self.finished.emit()
