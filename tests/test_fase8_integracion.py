
import json
import tempfile
import unittest
from pathlib import Path

from app.core.integration_diagnostics import (
    IntegrationDiagnostics
)


class TestFase8Integracion(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)
        self.diagnostics = IntegrationDiagnostics()

    def tearDown(self):
        self.temp.cleanup()

    def write_json(self, filename, data):
        path = self.folder / filename

        path.write_text(
            json.dumps(data),
            encoding="utf-8"
        )

        return path

    def test_opencv_valido(self):
        path = self.write_json(
            "resultados.json",
            {
                "results": [
                    {
                        "name": "imagen.jpg",
                        "status": "Válido",
                        "production_file": "imagen.jpg",
                        "backup_file": "imagen.jpg",
                        "similarity": 100.0,
                        "region_count": 0,
                        "different_pixels": 0,
                        "detail": "Sin diferencias",
                        "evidence": ""
                    }
                ]
            }
        )

        result = self.diagnostics.check_report(
            path, "opencv"
        )

        self.assertTrue(result["valid"])
        self.assertEqual(result["total"], 1)

    def test_yolo_valido(self):
        path = self.write_json(
            "detecciones.json",
            {
                "results": [
                    {
                        "name": "imagen.jpg",
                        "status": "Detectado",
                        "count": 1,
                        "detections": [
                            {
                                "class_name": "person",
                                "confidence": 0.91,
                                "bbox": [10, 20, 100, 150]
                            }
                        ],
                        "evidence": "",
                        "detail": "Objeto detectado"
                    }
                ]
            }
        )

        result = self.diagnostics.check_report(
            path, "yolo"
        )

        self.assertTrue(result["valid"])

    def test_yolo_cantidad_incorrecta(self):
        path = self.write_json(
            "detecciones.json",
            {
                "results": [
                    {
                        "name": "imagen.jpg",
                        "status": "Detectado",
                        "count": 2,
                        "detections": [],
                        "evidence": ""
                    }
                ]
            }
        )

        result = self.diagnostics.check_report(
            path, "yolo"
        )

        self.assertFalse(result["valid"])

    def test_evidencia_inexistente(self):
        path = self.write_json(
            "resultados.json",
            {
                "results": [
                    {
                        "name": "imagen.jpg",
                        "status": "Revisar",
                        "production_file": "imagen.jpg",
                        "backup_file": "imagen.jpg",
                        "similarity": 75,
                        "region_count": 1,
                        "different_pixels": 150,
                        "detail": "Diferencias",
                        "evidence": "evidencias/no_existe.png"
                    }
                ]
            }
        )

        result = self.diagnostics.check_report(
            path, "opencv"
        )

        self.assertFalse(result["valid"])

    def test_json_danado(self):
        path = self.folder / "detecciones.json"
        path.write_text(
            "{json incorrecto",
            encoding="utf-8"
        )

        result = self.diagnostics.check_report(
            path, "yolo"
        )

        self.assertFalse(result["valid"])

    def test_sesion_completada_sin_reportes(self):
        self.write_json(
            "session.json",
            {
                "status": "Completada",
                "opencv_report": None,
                "yolo_report": None
            }
        )

        result = self.diagnostics.check_session(
            self.folder
        )

        self.assertEqual(len(result["errors"]), 2)

    def test_sesion_cancelada_sin_reportes(self):
        self.write_json(
            "session.json",
            {
                "status": "Cancelada",
                "opencv_report": None,
                "yolo_report": None
            }
        )

        result = self.diagnostics.check_session(
            self.folder
        )

        self.assertEqual(result["errors"], [])


if __name__ == "__main__":
    unittest.main()
