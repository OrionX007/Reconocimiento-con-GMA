
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget


class PageAppearance:
    """
    Aplica transparencia únicamente al contenedor
    principal de una página.

    No modifica tablas, imágenes, botones ni
    componentes internos de procesamiento.
    """

    PAGE_NAMES = {
        "image": "imageAnalysisRoot",
        "ai": "aiDetectionRoot",
        "integrated": "integratedAnalysisRoot",
        "signals": "signalsRoot"
    }

    @classmethod
    def configure(cls, page, page_type):
        if not isinstance(page, QWidget):
            raise TypeError(
                "La página debe ser un QWidget."
            )

        if page_type not in cls.PAGE_NAMES:
            raise ValueError(
                f"Tipo de página no válido: {page_type}"
            )

        object_name = cls.PAGE_NAMES[page_type]

        page.setObjectName(object_name)

        # Evitar que el QWidget principal pinte
        # un fondo sólido automáticamente.
        page.setAutoFillBackground(False)

        # Permitir que Qt pinte el fondo transparente
        # del contenedor principal.
        page.setAttribute(
            Qt.WA_StyledBackground,
            True
        )

        # El selector afecta únicamente a la raíz
        # identificada por su objectName.
        # No modifica todos los QWidget hijos.
        existing_style = page.styleSheet()

        transparent_style = f"""
            QWidget#{object_name} {{
                background-color: transparent;
                border: none;
            }}
        """

        # Aplicar la regla una sola vez por página.
        if not page.property("gma_root_transparency"):
            page.setStyleSheet(
                existing_style + "\n" + transparent_style
            )
            page.setProperty("gma_root_transparency", True)

        page.update()
