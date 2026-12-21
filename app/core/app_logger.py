
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def get_logger():
    logger = logging.getLogger("GestorMultimediaIA")

    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    logger.propagate = False

    project_root = Path(__file__).resolve().parents[2]
    logs_folder = project_root / "data" / "logs"
    logs_folder.mkdir(parents=True, exist_ok=True)

    handler = RotatingFileHandler(
        logs_folder / "gestor_multimedia.log",
        maxBytes=2 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8"
    )

    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(levelname)s | "
            "%(name)s | %(message)s"
        )
    )

    logger.addHandler(handler)
    return logger
