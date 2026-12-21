from PySide6.QtWidgets import (
    QScrollArea, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QLabel, QStackedWidget, QFrame, QStackedLayout
)
from PySide6.QtCore import Qt

from app.ui.home_page import HomePage
from app.ui.image_analysis_page import ImageAnalysisPage
from app.ui.ai_detection_page import AIDetectionPage
from app.ui.signals_page import SignalsPage
from app.ui.rename_offset_page import RenameOffsetPage
from app.ui.settings_page import SettingsPage
from app.ui.production_backup_page import ProductionBackupPage
from app.ui.integrated_analysis_page import IntegratedAnalysisPage
from app.ui.supervision_page import SupervisionPage
from app.core.appearance_manager import AppearanceManager
from app.ui.components.background_widget import BackgroundWidget
from app.ui.components.page_appearance import PageAppearance

from app.ui.components.shared_theme import SharedTheme

class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.appearance_manager = AppearanceManager()
        self.setWindowTitle("Gestor Multimedia IA")
        self.resize(1200, 700)
        self.create_ui()
        self.apply_styles()
        self.change_page(0)

        # Tema compartido
        SharedTheme.apply(self.appearance_manager)

        self.appearance_manager.changed.connect(
            self.refresh_theme
        )

    def create_ui(self):
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # FONDO LATERAL: los botones son hijos del propio fondo.
        self.sidebar_background = BackgroundWidget(
            self.appearance_manager, "sidebar_image"
        )
        self.sidebar_background.setObjectName("sidebarBackground")
        self.sidebar_background.setFixedWidth(232)
        sidebar_layout = QVBoxLayout(self.sidebar_background)
        sidebar_layout.setContentsMargins(15, 20, 15, 20)
        sidebar_layout.setSpacing(10)

        logo = QLabel("GMA")
        logo.setObjectName("logo")
        logo.setAlignment(Qt.AlignCenter)
        sidebar_layout.addWidget(logo)

        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setObjectName("separator")
        sidebar_layout.addWidget(separator)

        self.home_button = QPushButton("⌂   Inicio")
        self.image_button = QPushButton("▧   Análisis de imágenes")
        self.ai_button = QPushButton("◈   Reconocimiento IA")
        self.integrated_button = QPushButton("◈   Análisis integrado")
        self.supervision_button = QPushButton("◈   Supervisión")
        self.signals_button = QPushButton("◉   Señales")
        self.rename_button = QPushButton("↔   Renombrar")
        self.production_button = QPushButton("⇄   Producción / Respaldo")
        self.settings_button = QPushButton("⚙   Ajustes")

        self.menu_buttons = [
            self.home_button,
            self.image_button,
            self.ai_button,
            self.integrated_button,
            self.supervision_button,
            self.signals_button,
            self.rename_button,
            self.production_button,
            self.settings_button,
        ]
        for button in self.menu_buttons:
            button.setObjectName("menuButton")
            sidebar_layout.addWidget(button)
        # Version visible de la aplicacion
        sidebar_layout.addStretch()
        version = QLabel("Gestor Multimedia IA\nv0.6")
        version.setObjectName("version")
        version.setAlignment(Qt.AlignCenter)
        sidebar_layout.addWidget(version)

        # FONDO PRINCIPAL: una capa detrás del QStackedWidget.
        content_container = QWidget()
        content_layout = QStackedLayout(content_container)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setStackingMode(QStackedLayout.StackAll)

        self.main_background = BackgroundWidget(
            self.appearance_manager, "main_image"
        )
        self.pages = QStackedWidget()
        self.pages.setAttribute(Qt.WA_TranslucentBackground, True)
        self.pages.setStyleSheet("QStackedWidget { background: transparent; }")

        # Conservar las nueve páginas originales.
        self.home_page = HomePage()
        self.image_page = ImageAnalysisPage()
        self.ai_page = AIDetectionPage()
        self.integrated_page = IntegratedAnalysisPage()
        self.supervision_page = SupervisionPage(self.appearance_manager)
        self.signals_page = SignalsPage()
        self.rename_page = RenameOffsetPage()
        self.production_page = ProductionBackupPage()
        self.settings_page = SettingsPage(self.appearance_manager)
        
        self.configure_page_appearance()
        
        self.page_widgets = [
            self.home_page,
            self.image_page,
            self.ai_page,
            self.integrated_page,
            self.supervision_page,
            self.signals_page,
            self.rename_page,
            self.production_page,
            self.settings_page,
        ]
        for page in self.page_widgets:
            area = QScrollArea()
            area.setFrameShape(QFrame.NoFrame)
            area.setWidgetResizable(True)
            area.setWidget(page)
            area.viewport().setAutoFillBackground(False)
            page.setAutoFillBackground(False)
            self.pages.addWidget(area)

        content_layout.addWidget(self.main_background)
        content_layout.addWidget(self.pages)

        content_layout.setCurrentIndex(1)

        main_layout.addWidget(self.sidebar_background)
        main_layout.addWidget(content_container, 1)

        # Una conexión por botón: elimina el índice 9 incorrecto.
        for index, button in enumerate(self.menu_buttons):
            button.clicked.connect(
                lambda checked=False, page_index=index:
                self.change_page(page_index)
            )
 
    def configure_page_appearance(self):
        """
        Configura la apariencia de las páginas
        sin alterar sus procesos internos.
        """

        pages_to_configure = [
            (self.image_page, "image"),
            (self.ai_page, "ai"),
            (self.integrated_page, "integrated"),
            (self.signals_page, "signals")
        ]

        for page, page_type in pages_to_configure:
            PageAppearance.configure(
                page,
                page_type
            )

    def change_page(self, index):
        if not 0 <= index < self.pages.count():
            return

        self.pages.setCurrentIndex(index)

        if self.page_widgets[index] is self.supervision_page:
            self.supervision_page.refresh_data()

        for button_index, button in enumerate(self.menu_buttons):
            button.setProperty("selected", button_index == index)
            button.style().unpolish(button)
            button.style().polish(button)
            button.update()

    def closeEvent(self, event):
        from PySide6.QtWidgets import QMessageBox

        active_processes = []
        if self.ai_page.training.running():
            active_processes.append("Entrenamiento YOLO")

        # =========================================
        # ANÁLISIS INTEGRADO
        # =========================================

        integrated_page = getattr(
            self, "integrated_page", None
        )

        if integrated_page is not None:
            thread = getattr(
                integrated_page, "thread", None
            )

            if (
                thread is not None
                and thread.isRunning()
            ):
                active_processes.append(
                    "Análisis integrado"
                )

        # =========================================
        # RECONOCIMIENTO IA MASIVO
        # =========================================

        ai_page = getattr(
            self, "ai_page", None
        )

        if ai_page is not None:
            thread = getattr(
                ai_page, "batch_thread", None
            )

            if (
                thread is not None
                and thread.isRunning()
            ):
                active_processes.append(
                    "Reconocimiento IA masivo"
                )

        # =========================================
        # IMPEDIR CIERRE INSEGURO
        # =========================================

        if active_processes:
            QMessageBox.warning(
                self,
                "Procesos activos",
                "No se puede cerrar Gestor Multimedia IA "
                "mientras existen análisis activos.\n\n"
                "Procesos:\n- "
                + "\n- ".join(active_processes)
                + "\n\nCancela los análisis y espera "
                "a que terminen."
            )

            event.ignore()
            return

        event.accept()

    def refresh_theme(self):
        """Actualiza el tema compartido y el menú lateral."""
        SharedTheme.apply(self.appearance_manager)
        self.apply_styles()

        for button in self.menu_buttons:
            button.style().unpolish(button)
            button.style().polish(button)
            button.update()

    def apply_styles(self):
        """Estilos propios de la ventana; no sobrescribe las páginas."""
        dark = self.appearance_manager.settings.get("theme", "dark") == "dark"

        if dark:
            window = "#202020"
            text = "#FAFAFA"
            muted = "#D6D6D6"
            hover = "#414141"
            selected = "#0E4775"
            separator = "rgba(184, 196, 212, 90)"
        else:
            window = "#F5F5F5"
            text = "#242424"
            muted = "#424242"
            hover = "#EBF3FC"
            selected = "#CFE4FA"
            separator = "rgba(24, 37, 56, 70)"

        menu = "rgba(32,32,32,190)" if dark else "rgba(255,255,255,205)"
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {window};
            }}

            QLabel#logo {{
                color: {text};
                font-size: 22px;
                font-weight: bold;
                padding: 15px;
            }}

            QFrame#separator {{
                color: {separator};
            }}

            QPushButton#menuButton {{
                background-color: {menu};
                color: {muted};
                border: none;
                border-radius: 8px;
                padding: 8px;
                text-align: left;
                font-size: 14px;
            }}

            QPushButton#menuButton:hover {{
                background-color: {hover};
                color: {text};
            }}

            QPushButton#menuButton[selected="true"] {{
                background-color: {selected};
                border-left: 3px solid #479EF5;
                color: {text};
                font-weight: bold;
            }}

            QLabel#version {{
                color: {muted};
                font-size: 11px;
            }}

            QLabel#pageTitle {{
                color: {text};
                font-size: 28px;
                font-weight: bold;
            }}

            QLabel#pageSubtitle {{
                color: {muted};
                font-size: 14px;
            }}

            QWidget#welcomePanel,
            QWidget#infoPanel {{
                background-color: {selected};
                border-radius: 12px;
                border: 1px solid {separator};
            }}

            QLabel#panelTitle {{
                color: {text};
                font-size: 18px;
                font-weight: bold;
            }}

            QLabel#systemStatus {{
                color: #1FAD70;
                font-weight: bold;
            }}
        """)
