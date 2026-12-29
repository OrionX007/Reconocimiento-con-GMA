import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import cv2
import numpy as np
from PySide6.QtWidgets import QApplication
from app.core.appearance_manager import AppearanceManager
from app.core.themes import THEMES
from app.ui.signals_page import SignalsPage
from app.image.image_comparator import ImageComparator


class TestAppOptions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_theme_persistence(self):
        manager = AppearanceManager()
        with tempfile.TemporaryDirectory() as temp:
            manager.config_dir = Path(temp)
            manager.config_file = Path(temp) / "appearance.json"
            for key in THEMES:
                manager.update(theme=key)
                self.assertEqual(manager.load()["theme"], key)
            with self.assertRaises(ValueError):
                manager.update(theme="desconocido")

    def test_alert_pages(self):
        page = SignalsPage()
        page.alerts = [dict(id=i, status="Pendiente") for i in range(250)]
        page.status_filter.setCurrentText("Todas")
        page.apply_filter()
        self.assertEqual(page.alert_table.rowCount(), 100)
        page.show_page(2)
        page.alert_table.selectRow(2)
        self.assertEqual(page.selected_alert()["id"], 202)
        page.alerts.clear()
        page.apply_filter()
        self.assertIsNone(page.selected_alert())
        page.close()

    def test_lightweight_comparison(self):
        comparator = ImageComparator()
        with tempfile.TemporaryDirectory() as temp:
            a, b = [Path(temp) / n for n in ("a.png", "b.png")]
            img = np.zeros((80, 80, 3), np.uint8)
            cv2.imencode(".png", img)[1].tofile(a)
            img[20:60, 10:45] = 255
            cv2.imencode(".png", img)[1].tofile(b)
            full = comparator.compare(a, b)
            batch = comparator.compare(a, b, preview=False)
            self.assertNotIn("difference", batch)
            for key in ("different_pixels", "similarity", "region_count"):
                self.assertEqual(batch[key], full[key])
            np.testing.assert_array_equal(batch["highlighted"], full["highlighted"])
