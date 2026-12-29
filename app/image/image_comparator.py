
import cv2
import numpy as np

from app.image.image_loader import ImageLoader


class ImageComparator:

    def __init__(self):
        self.loader = ImageLoader()

    def compare(
        self,
        production_path,
        backup_path,
        threshold=25,
        min_area=100,
        preview=True
    ):
        production = self.loader.load_image(
            production_path
        )

        backup = self.loader.load_image(
            backup_path
        )

        # Evitamos comparar resoluciones distintas
        # sin advertirlo al usuario.
        if production.shape != backup.shape:
            raise ValueError(
                "Las imágenes tienen resoluciones "
                "diferentes. Utiliza imágenes del "
                "mismo tamaño para esta comparación."
            )

        # Diferencia absoluta entre imágenes BGR
        difference = cv2.absdiff(
            production, backup
        )

        # Convertir diferencia a escala de grises
        gray_difference = cv2.cvtColor(
            difference,
            cv2.COLOR_BGR2GRAY
        )

        # Máscara binaria de diferencias
        _, mask = cv2.threshold(
            gray_difference,
            threshold,
            255,
            cv2.THRESH_BINARY
        )

        # Reducir puntos aislados de ruido
        kernel = np.ones(
            (3, 3), dtype=np.uint8
        )

        mask = cv2.morphologyEx(
            mask,
            cv2.MORPH_OPEN,
            kernel
        )

        # Encontrar regiones diferentes
        contours, _ = cv2.findContours(
            mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        highlighted = backup.copy()
        regions = []

        for contour in contours:
            area = cv2.contourArea(contour)

            if area < min_area:
                continue

            x, y, width, height = (
                cv2.boundingRect(contour)
            )

            cv2.rectangle(
                highlighted,
                (x, y),
                (x + width, y + height),
                (0, 0, 255),
                2
            )

            regions.append({
                "x": x,
                "y": y,
                "width": width,
                "height": height,
                "area": float(area)
            })

        # Porcentaje de píxeles sin diferencias
        # superiores al umbral configurado.
        total_pixels = mask.size

        different_pixels = cv2.countNonZero(
            mask
        )

        similarity = (
            100.0 * (
                1.0 - different_pixels / total_pixels
            )
        )

        # Crear imagen de diferencia más visible
        if not preview:
            return dict(similarity=similarity, different_pixels=different_pixels,
                        region_count=len(regions), highlighted=highlighted)
        difference_visual = cv2.applyColorMap(
            gray_difference,
            cv2.COLORMAP_JET
        )

        return {
            "production": production,
            "backup": backup,
            "highlighted": highlighted,
            "difference": difference_visual,
            "mask": mask,
            "similarity": similarity,
            "different_pixels": different_pixels,
            "total_pixels": total_pixels,
            "regions": regions,
            "region_count": len(regions)
        }
