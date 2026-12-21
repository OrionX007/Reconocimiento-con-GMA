
import json
import time
from datetime import datetime
from pathlib import Path


class IntegrationDiagnostics:
    """
    Verifica reportes de OpenCV y YOLO.

    Solo lectura: no modifica reportes,
    imágenes, sesiones ni alertas.
    """

    REPORT_NAMES = {
        "opencv": "resultados.json",
        "yolo": "detecciones.json"
    }

    def __init__(self):
        self.project_root = (
            Path(__file__).resolve().parents[2]
        )

    def check_report(self, report_path, report_type):
        if report_type not in self.REPORT_NAMES:
            raise ValueError(
                f"Tipo de reporte desconocido: {report_type}"
            )

        started = time.perf_counter()
        path = Path(report_path).resolve()

        result = {
            "type": report_type,
            "path": str(path),
            "valid": False,
            "total": 0,
            "errors": [],
            "warnings": [],
            "statuses": {},
            "duration_seconds": 0.0
        }

        try:
            if not path.is_file():
                result["errors"].append(
                    "No existe el archivo JSON."
                )
                return result

            if path.name != self.REPORT_NAMES[report_type]:
                result["warnings"].append(
                    "El nombre del archivo no es el esperado."
                )

            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)

            if not isinstance(data, dict):
                result["errors"].append(
                    "La raíz del JSON debe ser un objeto."
                )
                return result

            items = data.get("results")

            if not isinstance(items, list):
                result["errors"].append(
                    "'results' debe ser una lista."
                )
                return result

            result["total"] = len(items)

            if not items:
                result["warnings"].append(
                    "El reporte no contiene resultados."
                )

            for index, item in enumerate(items, start=1):
                if not isinstance(item, dict):
                    result["errors"].append(
                        f"Resultado {index}: estructura inválida."
                    )
                    continue

                name = item.get("name")
                status = item.get("status")

                if not isinstance(name, str) or not name:
                    result["errors"].append(
                        f"Resultado {index}: falta el nombre."
                    )

                if not isinstance(status, str) or not status:
                    result["errors"].append(
                        f"Resultado {index}: falta el estado."
                    )
                else:
                    result["statuses"][status] = (
                        result["statuses"].get(status, 0) + 1
                    )

                if report_type == "opencv":
                    self._check_opencv(item, index, result)
                else:
                    self._check_yolo(item, index, result)

                evidence = item.get("evidence", "")

                if evidence:
                    self._check_evidence(
                        evidence, path.parent, index, result
                    )

            result["valid"] = not result["errors"]
            return result

        except (OSError, UnicodeError, ValueError) as exc:
            result["errors"].append(str(exc))
            return result

        finally:
            result["duration_seconds"] = round(
                time.perf_counter() - started, 4
            )

    @staticmethod
    def _check_opencv(item, index, result):
        required = (
            "production_file",
            "backup_file",
            "similarity",
            "region_count",
            "different_pixels",
            "detail",
            "evidence"
        )

        for key in required:
            if key not in item:
                result["errors"].append(
                    f"Resultado {index}: falta '{key}'."
                )

    @staticmethod
    def _check_yolo(item, index, result):
        detections = item.get("detections")

        if not isinstance(detections, list):
            result["errors"].append(
                f"Resultado {index}: detections inválido."
            )
            return

        if item.get("count") != len(detections):
            result["errors"].append(
                f"Resultado {index}: cantidad de "
                "detecciones inconsistente."
            )

        for number, detection in enumerate(
            detections, start=1
        ):
            if not isinstance(detection, dict):
                result["errors"].append(
                    f"Resultado {index}, detección "
                    f"{number}: estructura inválida."
                )
                continue

            for key in ("class_name", "confidence", "bbox"):
                if key not in detection:
                    result["errors"].append(
                        f"Resultado {index}, detección "
                        f"{number}: falta '{key}'."
                    )

    @staticmethod
    def _check_evidence(evidence, folder, index, result):
        evidence_path = Path(evidence)

        if not evidence_path.is_absolute():
            evidence_path = folder / evidence_path

        evidence_path = evidence_path.resolve()

        # Las evidencias deben pertenecer al reporte.
        if not evidence_path.is_relative_to(folder.resolve()):
            result["errors"].append(
                f"Resultado {index}: evidencia fuera "
                "de la carpeta del reporte."
            )
            return

        if not evidence_path.is_file():
            result["errors"].append(
                f"Resultado {index}: evidencia inexistente."
            )

    def check_session(self, session_folder):
        folder = Path(session_folder).resolve()
        session_file = folder / "session.json"

        summary = {
            "session_folder": str(folder),
            "checked_at": datetime.now().isoformat(
                timespec="seconds"
            ),
            "status": None,
            "reports": {},
            "errors": []
        }

        try:
            with session_file.open(
                "r", encoding="utf-8"
            ) as file:
                session = json.load(file)

            if not isinstance(session, dict):
                raise ValueError(
                    "session.json debe contener un objeto."
                )

            summary["status"] = session.get("status")

            for report_type, key in (
                ("opencv", "opencv_report"),
                ("yolo", "yolo_report")
            ):
                report = session.get(key)

                if not report:
                    summary["reports"][report_type] = None
                    continue

                report_path = Path(report)

                if not report_path.is_absolute():
                    report_path = folder / report_path

                report_path = report_path.resolve()

                if not report_path.is_relative_to(folder):
                    summary["errors"].append(
                        f"Ruta de {report_type} fuera "
                        "de la sesión."
                    )
                    continue

                summary["reports"][report_type] = (
                    self.check_report(
                        report_path, report_type
                    )
                )

            if summary["status"] == "Completada":
                for report_type in ("opencv", "yolo"):
                    report = summary["reports"].get(
                        report_type
                    )

                    if not report or not report["valid"]:
                        summary["errors"].append(
                            f"Sesión completada sin reporte "
                            f"{report_type} válido."
                        )

        except (OSError, UnicodeError, ValueError) as exc:
            summary["errors"].append(str(exc))

        return summary
