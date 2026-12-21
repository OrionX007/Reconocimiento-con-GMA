
import json
from pathlib import Path


class ReportValidator:

    def validate(self, report_path, report_type):
        if report_type not in ("opencv", "yolo"):
            raise ValueError(
                "Tipo de reporte no permitido."
            )

        path = Path(report_path)

        if not path.is_file():
            raise FileNotFoundError(
                f"No existe el reporte: {path}"
            )

        if path.stat().st_size == 0:
            raise ValueError(
                f"El reporte está vacío: {path.name}"
            )

        with path.open(
            "r", encoding="utf-8"
        ) as file:
            data = json.load(file)

        if not isinstance(data, (dict, list)):
            raise ValueError(
                "La estructura principal no es válida."
            )

        if report_type == "yolo":
            if not isinstance(data, dict):
                raise ValueError(
                    "El reporte YOLO debe ser un objeto JSON."
                )

            results = data.get("results")

            if not isinstance(results, list):
                raise ValueError(
                    "El reporte YOLO no contiene "
                    "una lista 'results' válida."
                )

            for index, item in enumerate(results):
                if not isinstance(item, dict):
                    raise ValueError(
                        f"Resultado YOLO {index} inválido."
                    )

                if not isinstance(
                    item.get("detections"), list
                ):
                    raise ValueError(
                        f"Detecciones inválidas en "
                        f"resultado {index}."
                    )

        return {
            "valid": True,
            "type": report_type,
            "path": str(path.resolve()),
            "size_bytes": path.stat().st_size
        }
