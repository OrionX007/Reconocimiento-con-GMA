
import tempfile
import unittest

from pathlib import Path
from threading import Event

from app.core.batch_optimizer import (
    BatchOptimizer,
    BatchCancelled
)


class TestBatchOptimizer(unittest.TestCase):

    def test_list_images(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)

            (folder / "imagen1.jpg").touch()
            (folder / "imagen2.PNG").touch()
            (folder / "documento.txt").touch()

            images = BatchOptimizer.list_images(
                folder
            )

            self.assertEqual(len(images), 2)

    def test_iteration(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)

            (folder / "imagen1.jpg").touch()
            (folder / "imagen2.jpg").touch()

            results = list(
                BatchOptimizer.iter_images(folder)
            )

            self.assertEqual(len(results), 2)
            self.assertEqual(results[0][1], 2)

    def test_cancellation(self):
        cancel_event = Event()
        cancel_event.set()

        with self.assertRaises(BatchCancelled):
            BatchOptimizer.check_cancel(
                cancel_event
            )

if __name__ == "__main__":
    unittest.main()
