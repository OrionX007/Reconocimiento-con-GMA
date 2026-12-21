
import json
import tempfile
import time
import unittest
from pathlib import Path

from app.core.performance_monitor import (
    PerformanceMonitor
)


class TestPerformanceMonitor(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)
        self.monitor = PerformanceMonitor(
            self.folder
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_start_and_finish(self):
        self.monitor.start()
        self.monitor.finish()

        report = self.monitor.get_report()

        self.assertIsNotNone(
            report["total_seconds"]
        )
        self.assertGreaterEqual(
            report["total_seconds"], 0
        )

    def test_stage_duration(self):
        self.monitor.start()
        self.monitor.start_stage("opencv")

        time.sleep(0.02)

        duration = self.monitor.finish_stage(
            "opencv"
        )

        self.assertGreater(
            duration, 0
        )

        self.monitor.finish()

        report = self.monitor.get_report()

        self.assertIn(
            "opencv",
            report["stages"]
        )

    def test_save_report(self):
        self.monitor.start()
        self.monitor.start_stage("yolo")
        self.monitor.finish_stage("yolo")
        self.monitor.finish()

        path = self.monitor.save_report()

        self.assertTrue(path.is_file())

        with path.open(
            "r", encoding="utf-8"
        ) as file:
            data = json.load(file)

        self.assertIn(
            "total_seconds", data
        )
        self.assertIn(
            "yolo", data["stages"]
        )

    def test_stage_without_start(self):
        with self.assertRaises(RuntimeError):
            self.monitor.start_stage("opencv")

    def test_double_start(self):
        self.monitor.start()

        with self.assertRaises(RuntimeError):
            self.monitor.start()


if __name__ == "__main__":
    unittest.main()
