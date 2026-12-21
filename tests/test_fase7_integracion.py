
import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from app.core.analysis_controller import AnalysisController
from app.core.report_validator import ReportValidator
from app.core.session_recovery import SessionRecovery
from app.core.alert_repository import AlertRepository


class TestFase7Integracion(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)

        self.production = self.base / "produccion"
        self.backup = self.base / "respaldo"

        self.production.mkdir()
        self.backup.mkdir()

        self.controller = AnalysisController()

        self.controller.results_folder = (
            self.base / "results"
        )

        self.controller.results_folder.mkdir(
            parents=True,
            exist_ok=True
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_crear_sesion(self):
        folder, session = (
            self.controller.create_session(
                self.production,
                self.backup
            )
        )

        self.assertTrue(
            (folder / "session.json").is_file()
        )

        self.assertEqual(
            session["status"],
            "Preparada"
        )

    def test_actualizar_sesion(self):
        folder, _ = (
            self.controller.create_session(
                self.production,
                self.backup
            )
        )

        updated = self.controller.update_session(
            folder,
            status="Completada",
            alerts_imported=5
        )

        self.assertEqual(
            updated["status"],
            "Completada"
        )

        self.assertEqual(
            updated["alerts_imported"],
            5
        )

    def test_validar_reporte_yolo(self):
        report = self.base / "detecciones.json"

        report.write_text(
            json.dumps({
                "results": [
                    {
                        "name": "imagen.jpg",
                        "detections": []
                    }
                ]
            }),
            encoding="utf-8"
        )

        result = ReportValidator().validate(
            report,
            "yolo"
        )

        self.assertTrue(result["valid"])

    def test_rechazar_reporte_invalido(self):
        report = self.base / "invalido.json"

        report.write_text(
            "{contenido incorrecto",
            encoding="utf-8"
        )

        with self.assertRaises(
            json.JSONDecodeError
        ):
            ReportValidator().validate(
                report,
                "yolo"
            )

    def test_recuperar_sesion_interrumpida(self):
        folder, session = (
            self.controller.create_session(
                self.production,
                self.backup
            )
        )

        self.controller.update_session(
            folder,
            status="En ejecución"
        )

        recovery = SessionRecovery()
        recovery.controller = self.controller

        recovered = (
            recovery.recover_interrupted_sessions()
        )

        self.assertIn(
            session["session_id"],
            recovered
        )

        updated = self.controller.load_session(
            folder
        )

        self.assertEqual(
            updated["status"],
            "Interrumpida"
        )

    def test_persistencia_alertas(self):
        repository = AlertRepository()
        repository.path = (
            self.base / "alerts.json"
        )

        alert = {
            "id": "alerta_prueba",
            "source_report": "prueba.json",
            "file_name": "imagen.jpg",
            "class_name": "person",
            "confidence": 0.90,
            "bbox": [10, 20, 100, 150],
            "status": "Pendiente"
        }

        added = repository.add_alerts([alert])

        self.assertEqual(added, 1)

        updated = repository.update_status(
            "alerta_prueba",
            "Validada"
        )

        self.assertTrue(updated)

        alerts = repository.load()

        self.assertEqual(
            alerts[0]["status"],
            "Validada"
        )

    def test_no_duplicar_alertas(self):
        repository = AlertRepository()
        repository.path = (
            self.base / "alerts.json"
        )

        alert = {
            "id": "alerta_prueba",
            "source_report": "prueba.json",
            "file_name": "imagen.jpg",
            "class_name": "car",
            "confidence": 0.85,
            "bbox": [1, 2, 3, 4],
            "status": "Pendiente"
        }

        self.assertEqual(
            repository.add_alerts([alert]), 1
        )

        self.assertEqual(
            repository.add_alerts([alert]), 0
        )


if __name__ == "__main__":
    unittest.main()
