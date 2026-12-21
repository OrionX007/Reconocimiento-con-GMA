
import json
import time
from datetime import datetime
from pathlib import Path
from threading import Lock


class PerformanceMonitor:
    """
    Registra la duración de las etapas de análisis.

    Utiliza perf_counter para medir intervalos.
    Guarda los resultados en un JSON independiente.
    """

    def __init__(self, session_folder):
        self.session_folder = Path(session_folder)
        self._lock = Lock()

        self._started_at = None
        self._started_clock = None

        self._active_stages = {}
        self._durations = {}

        self._finished_at = None
        self._total_seconds = None

    def start(self):
        """Inicia la medición de la sesión."""
        with self._lock:
            if self._started_clock is not None:
                raise RuntimeError(
                    "La medición ya fue iniciada."
                )

            self._started_at = datetime.now().isoformat(
                timespec="seconds"
            )
            self._started_clock = time.perf_counter()

    def start_stage(self, stage_name):
        """Inicia la medición de una etapa."""
        with self._lock:
            if self._started_clock is None:
                raise RuntimeError(
                    "Primero debes iniciar el monitor."
                )

            if self._finished_at is not None:
                raise RuntimeError(
                    "La medición ya finalizó."
                )

            if stage_name in self._active_stages:
                raise RuntimeError(
                    f"Etapa ya iniciada: {stage_name}"
                )

            self._active_stages[stage_name] = (
                time.perf_counter()
            )

    def finish_stage(self, stage_name):
        """Finaliza una etapa y devuelve su duración."""
        with self._lock:
            started = self._active_stages.pop(
                stage_name, None
            )

            if started is None:
                raise RuntimeError(
                    f"Etapa no iniciada: {stage_name}"
                )

            elapsed = (
                time.perf_counter() - started
            )

            self._durations[stage_name] = (
                self._durations.get(stage_name, 0.0)
                + elapsed
            )

            return round(elapsed, 4)

    def finish(self):
        """Finaliza la medición total."""
        with self._lock:
            if self._started_clock is None:
                raise RuntimeError(
                    "El monitor no fue iniciado."
                )

            if self._finished_at is None:
                self._total_seconds = (
                    time.perf_counter()
                    - self._started_clock
                )

                self._finished_at = (
                    datetime.now().isoformat(
                        timespec="seconds"
                    )
                )

            return round(self._total_seconds, 4)

    def get_report(self):
        """Devuelve las métricas disponibles."""
        with self._lock:
            if self._started_clock is None:
                total = None
            elif self._total_seconds is not None:
                total = self._total_seconds
            else:
                total = (
                    time.perf_counter()
                    - self._started_clock
                )

            return {
                "version": 1,
                "session_folder": str(
                    self.session_folder.resolve()
                ),
                "started_at": self._started_at,
                "finished_at": self._finished_at,
                "total_seconds": (
                    round(total, 4)
                    if total is not None
                    else None
                ),
                "stages": {
                    name: round(duration, 4)
                    for name, duration
                    in self._durations.items()
                },
                "active_stages": list(
                    self._active_stages.keys()
                )
            }

    def save_report(self):
        """Guarda las métricas en rendimiento.json."""
        report = self.get_report()

        self.session_folder.mkdir(
            parents=True,
            exist_ok=True
        )

        destination = (
            self.session_folder / "rendimiento.json"
        )

        temporary = destination.with_suffix(
            ".json.tmp"
        )

        try:
            with temporary.open(
                "w", encoding="utf-8"
            ) as file:
                json.dump(
                    report,
                    file,
                    ensure_ascii=False,
                    indent=2
                )

            temporary.replace(destination)

        finally:
            if temporary.exists():
                temporary.unlink()

        return destination
