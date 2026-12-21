
import json
import os
import tempfile

from datetime import datetime
from pathlib import Path


class AlertRepository:

    VALID_STATUSES = {
        "Pendiente",
        "Validada",
        "Descartada"
    }

    def __init__(self):
        project_root = Path(__file__).resolve().parents[2]

        self.path = (
            project_root
            / "data"
            / "alerts"
            / "alerts.json"
        )

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    def load(self):
        if not self.path.exists():
            return []

        with self.path.open(
            "r", encoding="utf-8"
        ) as file:
            data = json.load(file)

        if not isinstance(data, list):
            raise ValueError(
                "El repositorio de alertas no es válido."
            )

        return data

    def save(self, alerts):
        # Escritura temporal y reemplazo atómico
        # para reducir el riesgo de corrupción.
        temporary_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=".alerts_",
                suffix=".tmp",
                delete=False
            ) as file:
                temporary_path = Path(file.name)

                json.dump(
                    alerts,
                    file,
                    ensure_ascii=False,
                    indent=2
                )

                file.flush()
                os.fsync(file.fileno())

            os.replace(
                temporary_path,
                self.path
            )

        finally:
            if (
                temporary_path is not None
                and temporary_path.exists()
            ):
                temporary_path.unlink()

    def add_alerts(self, new_alerts):
        alerts = self.load()

        # Evitar importar dos veces las mismas
        # detecciones del mismo reporte.
        existing = {
            self.alert_key(item)
            for item in alerts
        }

        added = 0

        for item in new_alerts:
            key = self.alert_key(item)

            if key in existing:
                continue

            alerts.append(item)
            existing.add(key)
            added += 1

        if added:
            self.save(alerts)

        return added

    def alert_key(self, item):
        bbox = item.get("bbox", [])

        return (
            item.get("source_report", ""),
            item.get("file_name", ""),
            item.get("class_name", ""),
            item.get("confidence", 0),
            json.dumps(bbox, sort_keys=True)
        )

    def update_status(self, alert_id, status):
        if status not in self.VALID_STATUSES:
            raise ValueError(
                f"Estado no permitido: {status}"
            )

        alerts = self.load()

        for item in alerts:
            if item.get("id") == alert_id:
                if item.get("status") != "Pendiente":
                    raise ValueError(
                        "Esta alerta ya fue revisada."
                    )

                item["status"] = status
                item["reviewed_at"] = (
                    datetime.now().isoformat(
                        timespec="seconds"
                    )
                )

                self.save(alerts)
                return True

        return False
