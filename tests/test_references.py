import os
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from PySide6.QtCore import Qt, QPoint
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtTest import QTest
from app.ai import references
from app.ui.reference_panel import ReferencePanel


class TestReferences(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_tools(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(references, "FOLDER", Path(folder)):
            panel = ReferencePanel()
            c = panel.canvas
            c.image = QPixmap(320, 180)
            c.image.fill(Qt.red)
            panel.show()
            self.app.processEvents()
            p = c.frame().center()
            for tool in range(5):
                c.tool.setCurrentIndex(tool)
                if tool == 3:
                    for pos in (p, p+QPoint(40,0), p+QPoint(40,50)):
                        QTest.mouseClick(c, Qt.LeftButton, pos=pos)
                    QTest.mouseClick(c, Qt.RightButton, pos=p)
                else:
                    QTest.mousePress(c, Qt.LeftButton, pos=p)
                    QTest.mouseMove(c, p+QPoint(55,0))
                    QTest.mouseRelease(c, Qt.LeftButton, pos=p+QPoint(60,60))
                self.assertEqual(len(c.boxes),tool+1)
            panel.save()
            self.assertEqual(len(references.load_patterns()),5)
            panel.view()
            self.assertEqual(len(c.shapes),5)
            panel.switch()
            self.assertFalse(references.load_patterns())
            panel.close()

    def test_mask_and_search(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(references, "FOLDER", Path(folder)):
            im = QImage(101,101,QImage.Format_RGB32)
            im.fill(Qt.red)
            points = [(0,0),(.2,0),(0,.2)]
            references.save_reference(im,[("logo",points)],True,.99)
            patterns = references.load_patterns()
            frame = np.zeros((101,101,3),np.uint8)
            self.assertFalse(list(references.match(frame,frame.copy(),patterns,.35)))
            frame[40:61,30:51][patterns[0][2]>0] = (0,0,255)
            hits = list(references.match(frame,frame.copy(),patterns,.35))
            self.assertEqual(hits[0]["bbox"],[30,40,51,61])
