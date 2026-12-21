
from pathlib import Path
from threading import Event


class BatchCancelled(Exception):
    """Indica que el operador canceló un lote."""


class BatchOptimizer:
    SUPPORTED_EXTENSIONS = frozenset({
        ".jpg",
        ".jpeg",
        ".png",
        ".bmp",
        ".webp",
        ".tif",
        ".tiff"
    })

    @staticmethod
    def list_images(folder, recursive=False):
        """
        Devuelve las rutas de imágenes compatibles.

        No abre ni carga las imágenes en memoria.
        """
        folder = Path(folder)

        if not folder.is_dir():
            raise NotADirectoryError(
                f"Carpeta no válida: {folder}"
            )

        iterator = (
            folder.rglob("*")
            if recursive
            else folder.iterdir()
        )

        return sorted(
            (
                path
                for path in iterator
                if path.is_file()
                and path.suffix.lower()
                in BatchOptimizer.SUPPORTED_EXTENSIONS
            ),
            key=lambda path: str(path).casefold()
        )

    @staticmethod
    def check_cancel(cancel_event):
        """
        Comprueba si existe una solicitud de cancelación.
        """
        if (
            cancel_event is not None
            and cancel_event.is_set()
        ):
            raise BatchCancelled(
                "Procesamiento cancelado por el operador."
            )

    @staticmethod
    def iter_images(
        folder,
        cancel_event=None,
        recursive=False
    ):
        """
        Entrega una ruta por iteración.

        No carga el contenido de cada imagen.
        """
        images = BatchOptimizer.list_images(
            folder,
            recursive=recursive
        )

        total = len(images)

        for index, image_path in enumerate(
            images, start=1
        ):
            BatchOptimizer.check_cancel(
                cancel_event
            )

            yield index, total, image_path
