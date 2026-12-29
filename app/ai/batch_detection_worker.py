
import csv
import json
from datetime import datetime
from pathlib import Path
from threading import Event
from uuid import uuid4

import cv2

from PySide6.QtCore import QObject, Signal, Slot

from app.ai.object_detector import ObjectDetector
from app.image.image_loader import ImageLoader
from app.core.batch_optimizer import BatchOptimizer, BatchCancelled


class BatchDetectionWorker(QObject):

    progress = Signal(int)
    current_file = Signal(str)
    completed = Signal(list, str)
    cancelled = Signal(str)
    error = Signal(str)
    finished = Signal()

    def __init__(
        self,
        input_folder,
        output_folder,
        confidence=0.35
    ):
        super().__init__()

        self.input_folder = Path(input_folder)
        self.output_folder = Path(output_folder)
        self.confidence = confidence

        self.cancel_event = Event()

    def request_cancel(self):
        self.cancel_event.set()

    def save_image(self, path, image):
        path = Path(path)

        success, encoded = cv2.imencode(
            ".png",
            image
        )

        if not success:
            raise OSError(
                f"No se pudo codificar: {path.name}"
            )

        encoded.tofile(str(path))

    def export_results(self, results, report_folder):
        csv_path = report_folder / "detecciones.csv"

        with csv_path.open(
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:
            writer = csv.writer(file)

            writer.writerow([
                "Archivo",
                "Estado",
                "Objetos detectados",
                "Objeto",
                "Confianza",
                "Coordenadas",
                "Evidencia",
                "Detalle"
            ])

            for item in results:
                if item["detections"]:
                    for detection in item["detections"]:
                        writer.writerow([
                            item["name"],
                            item["status"],
                            item["count"],
                            detection["class_name"],
                            round(
                                detection["confidence"], 4
                            ),
                            str(detection["bbox"]),
                            item["evidence"],
                            item["detail"]
                        ])
                else:
                    writer.writerow([
                        item["name"],
                        item["status"],
                        item["count"],
                        "",
                        "",
                        "",
                        item["evidence"],
                        item["detail"]
                    ])

        json_path = report_folder / "detecciones.json"

        with json_path.open(
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                {
                    "version": 1,
                    "generated_at": datetime.now().isoformat(),
                    "input_folder": str(
                        self.input_folder.resolve()
                    ),
                    "confidence": self.confidence,
                    "model": self.model_name,
                    "device": self.device,
                    "results": results
                },
                file,
                indent=2,
                ensure_ascii=False
            )

    @Slot()
    def run(self):
        report_folder = None

        try:
            loader = ImageLoader()

            images = loader.list_images(
                self.input_folder
            )

            if not images:
                raise ValueError(
                    "No se encontraron imágenes compatibles."
                )

            BatchOptimizer.check_cancel(self.cancel_event)

            # Cargar YOLO dentro del hilo de trabajo.
            self.current_file.emit(
                "Cargando modelo YOLO..."
            )

            detector = ObjectDetector()
            self.model_name = detector.path.name if detector.path.name == "yolo11n.pt" else str(detector.path)
            self.device = detector.device

            BatchOptimizer.check_cancel(self.cancel_event)

            report_folder = self.output_folder / (
                "deteccion_"
                + datetime.now().strftime(
                    "%Y%m%d_%H%M%S"
                )
                + "_"
                + uuid4().hex[:8]
            )

            evidence_folder = (
                report_folder / "evidencias"
            )

            evidence_folder.mkdir(
                parents=True,
                exist_ok=False
            )

            results = []
            total = len(images)

            last_progress = -1

            for index, image_path in enumerate(images):

                BatchOptimizer.check_cancel(self.cancel_event)

                self.current_file.emit(
                    image_path.name
                )

                item = {
                    "name": image_path.name,
                    "status": "",
                    "count": 0,
                    "detections": [],
                    "evidence": "",
                    "detail": ""
                }

                try:
                    result = None
                    result = detector.detect(
                        image_path,
                        confidence=self.confidence
                    )

                    item["count"] = result["count"]
                    item["detections"] = (
                        result["detections"]
                    )

                    if result["count"] > 0:
                        item["status"] = "Detectado"
                        item["detail"] = (
                            "Objetos identificados durante el análisis"
                        )

                        evidence_name = (
                            f"{index:05d}_"
                            f"{uuid4().hex[:8]}.png"
                        )

                        evidence_path = (
                            evidence_folder / evidence_name
                        )

                        self.save_image(
                            evidence_path,
                            result["annotated"]
                        )

                        item["evidence"] = str(
                            evidence_path.resolve()
                        )

                    else:
                        item["status"] = "Sin detecciones"
                        item["detail"] = (
                            "No se detectaron objetos "
                            "sobre el umbral de confianza"
                        )

                except Exception as exc:
                    item["status"] = "Error"
                    item["detail"] = str(exc)

                results.append(item)

                percent = int((index + 1) * 100 / total)
                if percent != last_progress:
                    self.progress.emit(percent)
                    last_progress = percent

            BatchOptimizer.check_cancel(self.cancel_event)

            self.export_results(
                results,
                report_folder
            )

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


