import logging

from pathlib import Path


LOG_FOLDER = Path("logs")

LOG_FOLDER.mkdir(
    exist_ok=True
)

LOG_FILE = (
    LOG_FOLDER
    / "gestor_multimedia.log"
)


logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(message)s"
    ),
    encoding="utf-8"
)


logger = logging.getLogger(
    "GestorMultimediaIA"
)