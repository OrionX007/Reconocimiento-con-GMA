from app.core.themes import THEMES

from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QComboBox,
    QSlider,
    QGroupBox,
    QScrollArea
)

from app.core.appearance_manager import (
    AppearanceManager
)
from app.ui.components.background_widget import (
    BackgroundWidget
)


class SettingsPage(QWidget):

    def __init__(self, manager=None, parent=None):
        super().__init__(parent)

        self.manager = manager or AppearanceManager()

        self.create_ui()
        self.load_values()

    def create_ui(self):
        outer_layout = QVBoxLayout(self)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(
            QScrollArea.NoFrame
        )

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(18)

        title = QLabel("Ajustes")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Personaliza los fondos y la apariencia "
            "de Gestor Multimedia IA."
        )

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # =====================================
        # TEMA Y ESCALADO
        # =====================================

        general_group = QGroupBox(
            "Configuración general"
        )

        general_layout = QGridLayout(
            general_group
        )

        self.theme_combo = QComboBox()
        for key, theme in THEMES.items():
            self.theme_combo.addItem(theme.name, key)
        self.theme_sample = QLabel()
        self.theme_combo.currentIndexChanged.connect(self.preview_theme)
        self.preview_theme()
        general_layout.addWidget(self.theme_sample, 0, 2)

        self.mode_combo = QComboBox()
        self.mode_combo.addItem(
            "Rellenar espacio", "cover"
        )
        self.mode_combo.addItem(
            "Mostrar imagen completa", "contain"
        )

        general_layout.addWidget(
            QLabel("Tema:"), 0, 0
        )
        general_layout.addWidget(
            self.theme_combo, 0, 1
        )
        general_layout.addWidget(
            QLabel("Escalado:"), 1, 0
        )
        general_layout.addWidget(
            self.mode_combo, 1, 1
        )

        layout.addWidget(general_group)

        # =====================================
        # FONDO LATERAL
        # =====================================

        sidebar_group = QGroupBox(
            "Imagen de fondo lateral"
        )

        sidebar_layout = QVBoxLayout(
            sidebar_group
        )

        self.sidebar_preview = BackgroundWidget(
            self.manager,
            "sidebar_image"
        )

        self.sidebar_preview.setMinimumHeight(180)

        sidebar_layout.addWidget(
            self.sidebar_preview
        )

        self.sidebar_path = QLabel(
            "Sin imagen personalizada"
        )

        self.sidebar_path.setWordWrap(True)

        sidebar_layout.addWidget(
            self.sidebar_path
        )

        self.sidebar_select = QPushButton(
            "Seleccionar imagen lateral"
        )

        self.sidebar_remove = QPushButton(
            "Quitar imagen lateral"
        )

        sidebar_layout.addWidget(
            self.sidebar_select
        )

        sidebar_layout.addWidget(
            self.sidebar_remove
        )

        sidebar_layout.addWidget(
            QLabel("Oscurecimiento / aclarado:")
        )

        self.sidebar_slider = QSlider(
            Qt.Horizontal
        )

        self.sidebar_slider.setRange(0, 100)

        self.sidebar_value = QLabel("55%")

        sidebar_layout.addWidget(
            self.sidebar_slider
        )

        sidebar_layout.addWidget(
            self.sidebar_value
        )

        layout.addWidget(sidebar_group)

        # =====================================
        # FONDO PRINCIPAL
        # =====================================

        main_group = QGroupBox(
            "Imagen de fondo principal"
        )

        main_layout = QVBoxLayout(
            main_group
        )

        self.main_preview = BackgroundWidget(
            self.manager,
            "main_image"
        )

        self.main_preview.setMinimumHeight(180)

        main_layout.addWidget(
            self.main_preview
        )

        self.main_path = QLabel(
            "Sin imagen personalizada"
        )

        self.main_path.setWordWrap(True)

        main_layout.addWidget(
            self.main_path
        )

        self.main_select = QPushButton(
            "Seleccionar imagen principal"
        )

        self.main_remove = QPushButton(
            "Quitar imagen principal"
        )

        main_layout.addWidget(
            self.main_select
        )

        main_layout.addWidget(
            self.main_remove
        )

        main_layout.addWidget(
            QLabel("Oscurecimiento / aclarado:")
        )

        self.main_slider = QSlider(
            Qt.Horizontal
        )

        self.main_slider.setRange(0, 100)

        self.main_value = QLabel("65%")

        main_layout.addWidget(
            self.main_slider
        )

        main_layout.addWidget(
            self.main_value
        )

        layout.addWidget(main_group)

        # =====================================
        # BOTONES INFERIORES
        # =====================================

        buttons = QHBoxLayout()

        self.save_button = QPushButton(
            "Guardar ajustes"
        )

        self.reset_button = QPushButton(
            "Restaurar valores"
        )

        buttons.addWidget(
            self.save_button
        )

        buttons.addWidget(
            self.reset_button
        )

        layout.addLayout(buttons)
        layout.addStretch()

        scroll.setWidget(content)
        outer_layout.addWidget(scroll)

        # =====================================
        # CONEXIONES
        # =====================================

        self.sidebar_select.clicked.connect(
            lambda: self.select_image(
                "sidebar_image"
            )
        )

        self.main_select.clicked.connect(
            lambda: self.select_image(
                "main_image"
            )
        )

        self.sidebar_remove.clicked.connect(
            lambda: self.remove_image(
                "sidebar_image"
            )
        )

        self.main_remove.clicked.connect(
            lambda: self.remove_image(
                "main_image"
            )
        )

        self.sidebar_slider.valueChanged.connect(
            lambda value: self.sidebar_value.setText(
                f"{value}%"
            )
        )

        self.main_slider.valueChanged.connect(
            lambda value: self.main_value.setText(
                f"{value}%"
            )
        )

        self.save_button.clicked.connect(
            self.save_settings
        )

        self.reset_button.clicked.connect(
            self.reset_settings
        )

    def preview_theme(self):
        theme = THEMES[self.theme_combo.currentData()]
        colors = (theme.base, theme.field, theme.accent, theme.selection)
        self.theme_sample.setText(" ".join(
            f'<span style="background-color:{color}">&nbsp;&nbsp;&nbsp;&nbsp;</span>'
            for color in colors))
        self.theme_sample.setToolTip("Fondo, controles, acento y selección")

    def load_values(self):
        settings = self.manager.settings

        theme_index = self.theme_combo.findData(
            settings["theme"]
        )

        mode_index = self.mode_combo.findData(
            settings["image_mode"]
        )

        self.theme_combo.setCurrentIndex(
            theme_index
        )

        self.mode_combo.setCurrentIndex(
            mode_index
        )

        self.sidebar_slider.setValue(
            settings["sidebar_overlay"]
        )

        self.main_slider.setValue(
            settings["main_overlay"]
        )

        self.update_image_labels()

    def update_image_labels(self):
        sidebar = self.manager.image_path(
            "sidebar_image"
        )

        main = self.manager.image_path(
            "main_image"
        )

        self.sidebar_path.setText(
            sidebar.name
            if sidebar else "Sin imagen personalizada"
        )

        self.main_path.setText(
            main.name
            if main else "Sin imagen personalizada"
        )

    def select_image(self, key):
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen de fondo",
            "",
            "Imágenes (*.png *.jpg *.jpeg *.webp)"
        )

        if not filename:
            return

        try:
            self.manager.import_image(
                key, filename
            )

            self.update_image_labels()

        except (OSError, ValueError) as exc:
            QMessageBox.warning(
                self,
                "Imagen no válida",
                str(exc)
            )

    def remove_image(self, key):
        try:
            self.manager.update(**{key: ""})
            self.update_image_labels()

        except (OSError, ValueError) as exc:
            QMessageBox.warning(
                self,
                "Error",
                str(exc)
            )

    def save_settings(self):
        try:
            self.manager.update(
                theme=self.theme_combo.currentData(),
                image_mode=self.mode_combo.currentData(),
                sidebar_overlay=(
                    self.sidebar_slider.value()
                ),
                main_overlay=(
                    self.main_slider.value()
                )
            )

            QMessageBox.information(
                self,
                "Configuración guardada",
                "Los ajustes se guardaron correctamente."
            )

        except (OSError, ValueError) as exc:
            QMessageBox.warning(
                self,
                "Error al guardar",
                str(exc)
            )

    def reset_settings(self):
        response = QMessageBox.question(
            self,
            "Restaurar ajustes",
            "¿Deseas restaurar la apariencia "
            "predeterminada?",
            QMessageBox.Yes | QMessageBox.No
        )

        if response != QMessageBox.Yes:
            return

        try:
            self.manager.reset()
            self.load_values()

        except OSError as exc:
            QMessageBox.warning(
                self,
                "Error",
                str(exc)
            )
