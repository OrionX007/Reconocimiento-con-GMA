
from pathlib import Path

from app.ai.runtime import active_model, device
import cv2
import numpy as np


from app.ai.references import load_patterns, match


class ObjectDetector:

    def __init__(self):
        from ultralytics import YOLO

        project_root = Path(__file__).resolve().parents[2]

        models_folder = project_root / "models"
        models_folder.mkdir(
            parents=True,
            exist_ok=True
        )

        model_path = self.path = active_model()
        self.device = device()
        self.patterns = load_patterns()

        # Primera ejecución: descarga el modelo
        # si todavía no existe en models/.
        if model_path.is_file():
            self.model = YOLO(str(model_path))
        else:
            self.model = YOLO("yolo11n.pt")

            # Guardar una copia en models/ para
            # las siguientes ejecuciones.
            downloaded = Path("yolo11n.pt")
            if downloaded.is_file():
                import shutil
                shutil.copy2(downloaded, model_path)

    def load_image(self, path):
        path = Path(path)

        if not path.is_file():
            raise FileNotFoundError(
                f"No existe la imagen: {path}"
            )

        data = np.fromfile(
            str(path),
            dtype=np.uint8
        )

        image = cv2.imdecode(
            data,
            cv2.IMREAD_COLOR
        )

        if image is None:
            raise ValueError(
                "No se pudo abrir la imagen."
            )

        return image

    def detect(self, image_path, confidence=0.35):
        image = self.load_image(image_path)

        predictions = self.model.predict(
            source=image,
            conf=confidence,
            verbose=False,
            device=self.device
        )

        result = predictions[0]

        annotated = image.copy()
        detections = []

        for box in result.boxes:
            class_id = int(box.cls[0])
            score = float(box.conf[0])

            x1, y1, x2, y2 = [
                int(value)
                for value in box.xyxy[0].tolist()
            ]

            class_name = self.model.names[class_id]

            detections.append({
                "class_id": class_id,
                "class_name": class_name,
                "confidence": score,
                "bbox": [x1, y1, x2, y2]
            })

            cv2.rectangle(
                annotated,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2
            )

            label = f"{class_name} {score:.2f}"

            cv2.putText(
                annotated,
                label,
                (x1, max(20, y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 255, 0),
                2
            )

        detections.extend(match(image, annotated, self.patterns, confidence))
        return {
            "original": image,
            "annotated": annotated,
            "detections": detections,
            "count": len(detections)
        }

