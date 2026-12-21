
from pathlib import Path

import cv2
import numpy as np


class ImageLoader:

    SUPPORTED_EXTENSIONS = {
        ".jpg", ".jpeg", ".png",
        ".bmp", ".tif", ".tiff", ".webp"
    }

    def is_supported(self, path):
        return (
            Path(path).suffix.lower()
            in self.SUPPORTED_EXTENSIONS
        )

    def load_image(self, path):
        path = Path(path)

        if not path.is_file():
            raise FileNotFoundError(
                f"No existe la imagen: {path}"
            )

        if not self.is_supported(path):
            raise ValueError(
                f"Formato no admitido: {path.suffix}"
            )

        # Compatible con rutas Unicode en Windows.
        image_bytes = np.fromfile(
            str(path), dtype=np.uint8
        )

        image = cv2.imdecode(
            image_bytes,
            cv2.IMREAD_COLOR
        )

        if image is None:
            raise ValueError(
                f"No se pudo decodificar: {path.name}"
            )

        return image

    def get_image_info(self, path):
        image = self.load_image(path)

        height, width = image.shape[:2]

        return {
            "name": Path(path).name,
            "width": width,
            "height": height,
            "channels": image.shape[2],
            "size_bytes": Path(path).stat().st_size,
            "format": Path(path).suffix.lower()
        }

    def list_images(self, folder):
        folder = Path(folder)

        if not folder.is_dir():
            raise NotADirectoryError(
                f"Carpeta no válida: {folder}"
            )

        return sorted(
            (
                file for file in folder.iterdir()
                if file.is_file()
                and self.is_supported(file)
            ),
            key=lambda file: file.name.lower()
        )
