import json
import math
from pathlib import Path


class PerformanceReader:
    """Lee métricas de una sesión sin modificar los archivos."""

    @staticmethod
    def read_session(session_folder):
        path = Path(session_folder) / "rendimiento.json"
        if not path.is_file():
            return None
        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
            if not isinstance(data, dict):
                return None
            stages = data.get("stages", {})
            if not isinstance(stages, dict):
                return None

            def duration(value):
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    return None
                if not math.isfinite(value) or value < 0:
                    return None
                return round(float(value), 2)

            return {
                "total": duration(data.get("total_seconds")),
                "opencv": duration(stages.get("opencv")),
                "yolo": duration(stages.get("yolo")),
                "alertas": duration(stages.get("alertas")),
                "started_at": data.get("started_at"),
                "finished_at": data.get("finished_at"),
            }
        except (OSError, UnicodeError, ValueError, TypeError):
            return None

    @staticmethod
    def format_duration(seconds):
        if seconds is None:
            return "Sin datos"
        if seconds < 60:
            return f"{seconds:.2f} s"
        minutes, remaining = divmod(seconds, 60)
        if minutes < 60:
            return f"{int(minutes)} min {remaining:.1f} s"
        hours, minutes = divmod(int(minutes), 60)
        return f"{hours} h {minutes} min {remaining:.0f} s"
