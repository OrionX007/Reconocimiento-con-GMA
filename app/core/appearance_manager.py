
import json
import os
import shutil
import tempfile
from pathlib import Path
from uuid import uuid4

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QImageReader


class AppearanceManager(QObject):
    changed = Signal()

    DEFAULTS = {
        "theme": "dark",
        "sidebar_image": "",
        "main_image": "",
        "sidebar_overlay": 55,
        "main_overlay": 65,
        "image_mode": "cover"
    }

    def __init__(self, parent=None):
        super().__init__(parent)

        self.root = Path(__file__).resolve().parents[2]
        self.config_dir = self.root / "data" / "config"
        self.image_dir = (
            self.root / "data" / "assets" / "backgrounds"
        )
        self.config_file = (
            self.config_dir / "appearance.json"
        )

        self.config_dir.mkdir(
            parents=True, exist_ok=True
        )
        self.image_dir.mkdir(
            parents=True, exist_ok=True
        )

        self.settings = self.load()

    def load(self):
        settings = self.DEFAULTS.copy()

        if not self.config_file.is_file():
            return settings

        try:
            with self.config_file.open(
                "r", encoding="utf-8"
            ) as file:
                stored = json.load(file)

            if not isinstance(stored, dict):
                return settings

            if stored.get("theme") in ("dark", "light"):
                settings["theme"] = stored["theme"]

            if stored.get("image_mode") in (
                "cover", "contain"
            ):
                settings["image_mode"] = stored["image_mode"]

            for key in (
                "sidebar_overlay", "main_overlay"
            ):
                value = stored.get(key)

                if type(value) is int and 0 <= value <= 100:
                    settings[key] = value

            for key in (
                "sidebar_image", "main_image"
            ):
                value = stored.get(key, "")

                if isinstance(value, str):
                    candidate = (
                        self.image_dir / value
                    ).resolve()

                    if (
                        value
                        and candidate.parent
                        == self.image_dir.resolve()
                        and candidate.is_file()
                    ):
                        settings[key] = value

        except (OSError, ValueError):
            pass

        return settings

    def image_path(self, key):
        if key not in (
            "sidebar_image", "main_image"
        ):
            raise ValueError("Tipo de fondo no válido.")

        filename = self.settings[key]

        if not filename:
            return None

        path = (self.image_dir / filename).resolve()

        if (
            path.parent != self.image_dir.resolve()
            or not path.is_file()
        ):
            return None

        return path

    def import_image(self, key, source):
        if key not in (
            "sidebar_image", "main_image"
        ):
            raise ValueError("Tipo de fondo no válido.")

        source = Path(source).resolve()

        if (
            not source.is_file()
            or source.suffix.lower()
            not in (".jpg", ".jpeg", ".png", ".webp")
        ):
            raise ValueError(
                "Selecciona una imagen JPG, PNG o WEBP."
            )

        # Evitar archivos excesivamente grandes.
        if source.stat().st_size > 25 * 1024 * 1024:
            raise ValueError(
                "La imagen supera el límite de 25 MB."
            )

        reader = QImageReader(str(source))

        if not reader.canRead():
            raise ValueError(
                "No se pudo reconocer la imagen."
            )

        dimensions = reader.size()

        if (
            not dimensions.isValid()
            or dimensions.width() > 10000
            or dimensions.height() > 10000
        ):
            raise ValueError(
                "Dimensiones de imagen no permitidas."
            )

        filename = (
            uuid4().hex + source.suffix.lower()
        )

        destination = self.image_dir / filename

        shutil.copy2(source, destination)

        self.settings[key] = filename
        self.save()

    def update(self, **changes):
        new_settings = self.settings.copy()
        new_settings.update(changes)

        if new_settings["theme"] not in (
            "dark", "light"
        ):
            raise ValueError("Tema no válido.")

        if new_settings["image_mode"] not in (
            "cover", "contain"
        ):
            raise ValueError(
                "Modo de imagen no válido."
            )

        for key in (
            "sidebar_overlay", "main_overlay"
        ):
            value = new_settings[key]

            if type(value) is not int or not 0 <= value <= 100:
                raise ValueError(
                    f"Opacidad no válida: {key}"
                )

        self.settings = new_settings
        self.save()

    def reset(self):
        self.settings = self.DEFAULTS.copy()
        self.save()

    def save(self):
        temporary = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.config_dir,
                prefix=".appearance_",
                suffix=".tmp",
                delete=False
            ) as file:
                temporary = Path(file.name)

                json.dump(
                    self.settings,
                    file,
                    indent=2,
                    ensure_ascii=False
                )

                file.flush()
                os.fsync(file.fileno())

            os.replace(
                temporary,
                self.config_file
            )

        finally:
            if temporary and temporary.exists():
                temporary.unlink()

        self.changed.emit()
