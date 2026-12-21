
import hashlib
from pathlib import Path


class ComparisonCancelled(Exception):
    """Indica que el usuario canceló la comparación."""


class ComparisonEngine:

    def get_files(self, folder):
        folder = Path(folder)

        if not folder.is_dir():
            raise NotADirectoryError(
                f"Carpeta no válida: {folder}"
            )

        return sorted(
            (file for file in folder.iterdir()
             if file.is_file()),
            key=lambda file: file.name.lower()
        )

    def get_folder_info(self, folder):
        files = self.get_files(folder)

        return {
            "path": str(Path(folder).resolve()),
            "total_files": len(files),
            "total_bytes": sum(
                file.stat().st_size for file in files
            )
        }

    def calculate_hash(self, file_path, should_cancel=None):
        sha256 = hashlib.sha256()

        with open(file_path, "rb") as file:
            while True:
                if should_cancel and should_cancel():
                    raise ComparisonCancelled()

                block = file.read(1024 * 1024)

                if not block:
                    break

                sha256.update(block)

        return sha256.hexdigest()

    def compare_folders(
        self,
        production_folder,
        backup_folder,
        progress_callback=None,
        should_cancel=None
    ):
        production_folder = Path(production_folder).resolve()
        backup_folder = Path(backup_folder).resolve()

        if production_folder == backup_folder:
            raise ValueError(
                "Producción y respaldo deben ser carpetas diferentes."
            )

        production_files = self.get_files(production_folder)
        backup_files = self.get_files(backup_folder)

        production_map = {
            file.name: file for file in production_files
        }

        backup_map = {
            file.name: file for file in backup_files
        }

        all_names = sorted(
            set(production_map) | set(backup_map),
            key=str.lower
        )

        results = []
        total = len(all_names)

        for index, name in enumerate(all_names):
            if should_cancel and should_cancel():
                raise ComparisonCancelled()

            production = production_map.get(name)
            backup = backup_map.get(name)

            production_size = (
                production.stat().st_size
                if production is not None else None
            )

            backup_size = (
                backup.stat().st_size
                if backup is not None else None
            )

            if production is None:
                status = "Inválido"
                detail = "No existe en producción"

            elif backup is None:
                status = "Inválido"
                detail = "No existe en respaldo"

            elif production_size != backup_size:
                status = "Revisar"
                detail = "Tamaño diferente"

            else:
                production_hash = self.calculate_hash(
                    production, should_cancel
                )

                backup_hash = self.calculate_hash(
                    backup, should_cancel
                )

                if production_hash == backup_hash:
                    status = "Válido"
                    detail = "Contenido SHA-256 idéntico"
                else:
                    status = "Revisar"
                    detail = "Contenido diferente (SHA-256)"

            results.append({
                "name": name,
                "production_size": production_size,
                "backup_size": backup_size,
                "status": status,
                "detail": detail
            })

            if progress_callback:
                progress_callback(
                    int((index + 1) * 100 / total)
                )

        if progress_callback:
            progress_callback(100)

        return results
