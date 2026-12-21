
from pathlib import Path
from uuid import uuid4

from PySide6.QtCore import QObject, Signal, Slot

from app.utils.logger import logger


class FileWorker(QObject):

    progress = Signal(int)
    file_processed = Signal(str, str, bool, str)
    finished = Signal()
    error = Signal(str)

    def __init__(self, operations):
        super().__init__()
        self.operations = operations
        self.cancelled = False

    @Slot()
    def run(self):
        try:
            self.safe_rename()
        except Exception as exc:
            logger.exception("Error general del worker")
            self.error.emit(str(exc))
        finally:
            self.finished.emit()

    def safe_rename(self):
        operations = []

        # Validación previa: no modificar nada
        sources = set()
        destinations = set()

        for item in self.operations:
            source = Path(item["source"])
            destination = Path(item["destination"])

            if source.parent != destination.parent:
                raise ValueError(
                    "Solo se permite renombrar dentro "
                    "de la misma carpeta."
                )

            if not source.is_file():
                raise FileNotFoundError(str(source))

            if source.name.lower() in sources:
                raise ValueError("Origen duplicado.")

            if destination.name.lower() in destinations:
                raise ValueError("Destino duplicado.")

            sources.add(source.name.lower())
            destinations.add(destination.name.lower())

            operations.append({
                "source": source,
                "destination": destination,
                "temporary": None
            })

        for item in operations:
            destination = item["destination"]

            if (
                destination.exists()
                and destination.name.lower() not in sources
            ):
                raise FileExistsError(
                    f"Destino ocupado: {destination}"
                )

        # No es necesario mover archivos sin cambios.
        operations = [
            item for item in operations
            if item["source"] != item["destination"]
        ]

        if not operations:
            self.progress.emit(100)
            return

        moved = []
        completed = []

        try:
            # ETAPA 1: originales a nombres temporales
            for item in operations:
                source = item["source"]

                temporary = source.with_name(
                    f".__gma_{uuid4().hex}{source.suffix}"
                )

                while temporary.exists():
                    temporary = source.with_name(
                        f".__gma_{uuid4().hex}{source.suffix}"
                    )

                source.rename(temporary)
                item["temporary"] = temporary
                moved.append(item)

            # ETAPA 2: temporales a nombres definitivos
            total = len(operations)

            for index, item in enumerate(operations):
                temporary = item["temporary"]
                destination = item["destination"]

                if destination.exists():
                    raise FileExistsError(
                        f"Destino ocupado: {destination}"
                    )

                temporary.rename(destination)
                completed.append(item)

                self.progress.emit(
                    int((index + 1) / total * 100)
                )

        except Exception:
            logger.exception(
                "Falló el lote. Iniciando recuperación."
            )

            # Recuperación de los destinos ya completados:
            # primero regresan a sus temporales.
            for item in reversed(completed):
                destination = item["destination"]
                temporary = item["temporary"]

                if destination.exists():
                    destination.rename(temporary)

            # Restaurar todos los originales.
            recovery_errors = []

            for item in reversed(moved):
                temporary = item["temporary"]
                source = item["source"]

                try:
                    if temporary.exists():
                        if source.exists():
                            raise FileExistsError(
                                f"Origen ocupado: {source}"
                            )
                        temporary.rename(source)
                except OSError as exc:
                    recovery_errors.append(str(exc))

            if recovery_errors:
                logger.error(
                    "Recuperación incompleta: %s",
                    recovery_errors
                )
                raise RuntimeError(
                    "El lote falló y algunos archivos "
                    "no pudieron restaurarse. "
                    "Revisa los logs y los archivos "
                    "temporales antes de continuar."
                )

            raise

        # Solo comunicar éxito después de completar
        # todo el lote.
        for item in operations:
            source = item["source"]
            destination = item["destination"]

            logger.info(
                "RENOMBRADO | %s -> %s",
                source,
                destination
            )

            self.file_processed.emit(
                source.name,
                destination.name,
                True,
                "Procesado"
            )

        self.progress.emit(100)

    @Slot()
    def cancel(self):
        self.cancelled = True
