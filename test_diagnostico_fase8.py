
import json
from pathlib import Path

from app.core.integration_diagnostics import (
    IntegrationDiagnostics
)


def main():
    root = Path(__file__).resolve().parent

    sessions_folder = (
        root / "data" / "results" / "fase7"
    )

    diagnostics = IntegrationDiagnostics()

    if not sessions_folder.is_dir():
        print("No existe la carpeta de sesiones.")
        return

    sessions = sorted(
        (
            folder
            for folder in sessions_folder.iterdir()
            if folder.is_dir()
            and (folder / "session.json").is_file()
        ),
        key=lambda folder: folder.stat().st_mtime,
        reverse=True
    )

    if not sessions:
        print("No se encontraron sesiones.")
        return

    # Revisar la sesión más reciente.
    session_folder = sessions[0]

    print(
        "Analizando sesión:",
        session_folder.name
    )

    result = diagnostics.check_session(
        session_folder
    )

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2
        )
    )


if __name__ == "__main__":
    main()
