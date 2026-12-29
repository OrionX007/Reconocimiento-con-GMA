
import csv
import json
import re
from datetime import datetime
from pathlib import Path
from threading import Event
from uuid import uuid4

import cv2

from PySide6.QtCore import QObject, Signal, Slot

from app.image.image_comparator import ImageComparator
from app.image.image_loader import ImageLoader
from app.core.batch_optimizer import BatchOptimizer, BatchCancelled


class BatchImageWorker(QObject):

    COMPARISON_PATTERN = re.compile(
        r"^([A-Za-z]+)_(\d+)_(\d{6})_(\d{6})$"
    )

    progress = Signal(int)
    current_file = Signal(str)
    completed = Signal(list, str)
    cancelled = Signal(str)
    error = Signal(str)
    finished = Signal()

    def __init__(
        self,
        production_folder,
        backup_folder,
        output_folder,
        threshold=25,
        min_area=100
    ):
        super().__init__()

        self.production_folder = Path(production_folder)
        self.backup_folder = Path(backup_folder)
        self.output_folder = Path(output_folder)

        self.threshold = threshold
        self.min_area = min_area

        self.loader = ImageLoader()
        self.comparator = ImageComparator()

        self._cancel_event = Event()

    def request_cancel(self):
        self._cancel_event.set()

    def save_image(self, path, image):
        path = Path(path)
        extension = path.suffix.lower()

        success, encoded = cv2.imencode(
            extension, image
        )

        if not success:
            raise OSError(
                f"No se pudo codificar: {path.name}"
            )

        encoded.tofile(str(path))

    def export_results(self, results, folder):
        folder = Path(folder)

        csv_path = folder / "resultados.csv"

        with csv_path.open(
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Archivo",
                "Archivo Producción",
                "Archivo Respaldo",
                "Estado",
                "Similitud (%)",
                "Regiones",
                "Píxeles diferentes",
                "Detalle",
                "Evidencia"
            ])

            for item in results:
                writer.writerow([
                    item["name"],
                    item["production_file"],
                    item["backup_file"],
                    item["status"],
                    item["similarity"],
                    item["region_count"],
                    item["different_pixels"],
                    item["detail"],
                    item["evidence"]
                ])

        # JSON para futura integración con Señales/IA.
        json_path = folder / "resultados.json"

        with json_path.open(
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                {
                    "version": 1,
                    "generated_at": datetime.now().isoformat(),
                    "production_folder": str(
                        self.production_folder.resolve()
                    ),
                    "backup_folder": str(
                        self.backup_folder.resolve()
                    ),
                    "threshold": self.threshold,
                    "min_area": self.min_area,
                    "results": results
                },
                file,
                ensure_ascii=False,
                indent=2
            )

    @Slot()

    def get_comparison_key(self, file_path):

        name = Path(file_path).stem

        match = self.COMPARISON_PATTERN.fullmatch(name)

        if match:
            prefix = match.group(1).upper()
            date = match.group(3)
            time = match.group(4)

            return f"{prefix}_{date}_{time}"

        # Si el nombre no sigue el patrón,
        # conservamos su nombre completo.
        return Path(file_path).name

    def run(self):
        report_folder = None

        try:
            production = self.production_folder.resolve()
            backup = self.backup_folder.resolve()

            if production == backup:
                raise ValueError(
                    "Producción y Respaldo deben ser "
                    "carpetas diferentes."
                )

            
            production_images = {}

            for path in self.loader.list_images(production):
                BatchOptimizer.check_cancel(self._cancel_event)

                key = self.get_comparison_key(path)

                if key in production_images:
                    raise ValueError(
                        f"Clave duplicada en Producción: {key}"
                    )

                production_images[key] = path


            backup_images = {}

            for path in self.loader.list_images(backup):
                BatchOptimizer.check_cancel(self._cancel_event)

                key = self.get_comparison_key(path)

                if key in backup_images:
                    raise ValueError(
                        f"Clave duplicada en Respaldo: {key}"
                    )

                backup_images[key] = path


            names = sorted(
                set(production_images)
                | set(backup_images),
                key=str.lower
            )

            if not names:
                raise ValueError(
                    "No se encontraron imágenes para comparar."
                )

            # Carpeta exclusiva para esta ejecución.
            report_folder = self.output_folder / (
                "analisis_"
                + datetime.now().strftime("%Y%m%d_%H%M%S")
                + "_"
                + uuid4().hex[:8]
            )

            evidence_folder = report_folder / "evidencias"
            evidence_folder.mkdir(parents=True, exist_ok=False)

            results = []
            total = len(names)

            last_progress = -1

            for index, name in enumerate(names):

                BatchOptimizer.check_cancel(self._cancel_event)

                self.current_file.emit(name)

                source = production_images.get(name)
                target = backup_images.get(name)

                result_item = {
                    "name": name,
                    "production_file": source.name if source else "",
                    "backup_file": target.name if target else "",
                    "status": "",
                    "similarity": None,
                    "region_count": 0,
                    "different_pixels": None,
                    "detail": "",
                    "evidence": ""
                }

                if source is None:
                    result_item["status"] = "Inválido"
                    result_item["detail"] = (
                        "No existe en Producción"
                    )

                elif target is None:
                    result_item["status"] = "Inválido"
                    result_item["detail"] = (
                        "No existe en Respaldo"
                    )

                else:
                    try:
                        comparison = None
                        comparison = self.comparator.compare(
                            source,
                            target,
                            threshold=self.threshold,
                            min_area=self.min_area, preview=False
                        )

                        similarity = comparison["similarity"]
                        regions = comparison["region_count"]

                        result_item["similarity"] = round(
                            similarity, 4
                        )

                        result_item["region_count"] = regions
                        result_item["different_pixels"] = (
                            comparison["different_pixels"]
                        )

                        if comparison["different_pixels"] == 0:
                            result_item["status"] = "Válido"
                            result_item["detail"] = (
                                "Sin diferencias superiores "
                                "al umbral"
                            )
                        else:
                            result_item["status"] = "Revisar"
                            result_item["detail"] = (
                                "Se detectaron diferencias visuales"
                            )

                            # Nombre único para no sobrescribir.
                            evidence_name = (
                                f"{index:05d}_"
                                f"{uuid4().hex[:8]}.png"
                            )

                            evidence_path = (
                                evidence_folder / evidence_name
                            )

                            self.save_image(
                                evidence_path,
                                comparison["highlighted"]
                            )

                            result_item["evidence"] = str(
                                evidence_path.resolve()
                            )

                    except (OSError, ValueError, cv2.error) as exc:
                        result_item["status"] = "Error"
                        result_item["detail"] = str(exc)

                results.append(result_item)

                percent = int((index + 1) * 100 / total)
                if percent != last_progress:
                    self.progress.emit(percent)
                    last_progress = percent

            BatchOptimizer.check_cancel(self._cancel_event)
            self.export_results(results, report_folder)

            self.completed.emit(
                results,
                str(report_folder)
            )

        except BatchCancelled:
            self.cancelled.emit(str(report_folder) if report_folder else "")

        except Exception as exc:
            self.error.emit(str(exc))

        finally:
            self.finished.emit()
