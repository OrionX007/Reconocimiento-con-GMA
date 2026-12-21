
import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4


class AlertEngine:

    VALID_PRIORITIES = {"Alta", "Media", "Baja"}

    def __init__(self):
        self.project_root = Path(__file__).resolve().parents[2]
        self.config_path = (
            self.project_root
            / "data"
            / "config"
            / "alert_rules.json"
        )

    def load_rules(self):
        with self.config_path.open(
            "r", encoding="utf-8"
        ) as file:
            config = json.load(file)

        if not isinstance(config, dict):
            raise ValueError("Configuración de reglas inválida.")

        minimum = float(
            config.get("minimum_confidence", 0.50)
        )

        if not 0 <= minimum <= 1:
            raise ValueError(
                "La confianza mínima debe estar entre 0 y 1."
            )

        rules = {}

        for rule in config.get("rules", []):
            if not rule.get("enabled", False):
                continue

            class_name = str(
                rule["class_name"]
            ).strip().lower()

            priority = rule["priority"]

            if priority not in self.VALID_PRIORITIES:
                raise ValueError(
                    f"Prioridad no válida: {priority}"
                )

            if class_name in rules:
                raise ValueError(
                    f"Regla duplicada: {class_name}"
                )

            rules[class_name] = priority

        return minimum, rules

    def generate_alerts(self, report_path):
        report_path = Path(report_path).resolve()

        with report_path.open(
            "r", encoding="utf-8"
        ) as file:
            report = json.load(file)

        if (
            not isinstance(report, dict)
            or not isinstance(report.get("results"), list)
        ):
            raise ValueError(
                "El archivo no tiene el formato "
                "de resultados de YOLO esperado."
            )

        minimum, rules = self.load_rules()
        alerts = []

        for item in report["results"]:
            if item.get("status") != "Detectado":
                continue

            detections = item.get("detections", [])

            if not isinstance(detections, list):
                continue

            # Una alerta por objeto detectado.
            for detection in detections:
                class_name = str(
                    detection.get("class_name", "")
                ).strip().lower()

                confidence = float(
                    detection.get("confidence", 0)
                )

                if class_name not in rules:
                    continue

                if not minimum <= confidence <= 1:
                    continue

                evidence = item.get("evidence", "")

                # Las evidencias deben pertenecer a
                # la carpeta del reporte importado.
                evidence_path = ""

                if evidence:
                    candidate = Path(evidence).resolve()
                    report_folder = report_path.parent

                    if (
                        candidate.is_file()
                        and candidate.is_relative_to(
                            report_folder
                        )
                    ):
                        evidence_path = str(candidate)

                alerts.append({
                    "id": uuid4().hex,
                    "created_at": datetime.now().isoformat(
                        timespec="seconds"
                    ),
                    "source_report": str(report_path),
                    "file_name": str(
                        item.get("name", "")
                    ),
                    "class_name": class_name,
                    "confidence": round(confidence, 4),
                    "bbox": detection.get("bbox", []),
                    "priority": rules[class_name],
                    "status": "Pendiente",
                    "evidence": evidence_path,
                    "reviewed_at": None
                })

        return alerts
