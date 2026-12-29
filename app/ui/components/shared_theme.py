from app.core.themes import THEMES
from PySide6.QtGui import QPalette, QColor

from PySide6.QtWidgets import QApplication


class SharedTheme:

    @staticmethod
    def apply(manager):
        app = QApplication.instance()

        if app is None:
            return

        theme = THEMES[manager.settings["theme"]]
        text, muted, panel = theme.text, theme.muted, theme.panel
        field, border, accent = theme.field, theme.border, theme.accent
        hover, base, selection = theme.hover, theme.base, theme.selection
        palette = QPalette()
        for role, color in {
            QPalette.Window: base, QPalette.WindowText: text, QPalette.Text: text,
            QPalette.Base: field, QPalette.AlternateBase: hover, QPalette.Button: field,
            QPalette.ButtonText: text, QPalette.Highlight: selection,
            QPalette.HighlightedText: "#FFFFFF", QPalette.PlaceholderText: muted,
            QPalette.ToolTipBase: field, QPalette.ToolTipText: text, QPalette.Link: accent
        }.items():
            palette.setColor(role, QColor(color))
        app.setPalette(palette)
        app.setStyleSheet(f"""
            QWidget {{ font-family: "Segoe UI"; }}
            QDialog, QMessageBox {{ background: {base}; color: {text}; }}
            QScrollArea, QScrollArea > QWidget#qt_scrollarea_viewport {{ background: transparent; }}
            QTabWidget::pane {{ background: {panel}; border: 1px solid {border}; border-radius: 8px; }}
            QTabBar::tab {{
                padding: 9px 15px; color: {muted}; background: {field};
                border-bottom: 3px solid transparent;
            }}
            QTabBar::tab:hover {{ background: {hover}; }}
            QTabBar::tab:selected {{ color: {text}; border-bottom: 3px solid {accent}; }}
            QDialog QLabel, QCheckBox, QRadioButton {{ color: {text}; }}
            QToolTip {{ color: {text}; background: {field}; border: 1px solid {border}; }}
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
                border-bottom: 2px solid {accent};
            }}
            QAbstractItemView {{ alternate-background-color: {hover}; }}

            QLabel {{
                color: {text};
            }}

            QLabel#pageSubtitle {{
                color: {muted};
            }}

            QGroupBox {{
                color: {text};
                background-color: {panel};
                border: 1px solid {border};
                border-radius: 10px;
                margin-top: 12px;
                padding: 12px;
                font-weight: bold;
            }}

            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 5px;
            }}

            QLineEdit,
            QTextEdit,
            QPlainTextEdit,
            QComboBox,
            QSpinBox,
            QDoubleSpinBox {{
                color: {text};
                background-color: {field};
                border: 1px solid {border};
                border-radius: 5px;
                padding: 6px;
            }}

            QComboBox QAbstractItemView {{
                color: {text};
                background-color: {field};
                selection-background-color: {selection};
            }}

            QTableWidget,
            QTableView,
            QListWidget,
            QTreeWidget {{
                color: {text};
                background-color: {panel};
                alternate-background-color: {field};
                gridline-color: {border};
                border: 1px solid {border};
                selection-background-color: {selection};
            }}

            QAbstractItemView::item:selected {{
                background-color: {selection};
                color: white;
            }}
            QHeaderView::section {{
                color: {text};
                background-color: {field};
                border: 1px solid {border};
                padding: 6px;
            }}

            QPushButton {{
                color: {text};
                background-color: {field};
                border: 1px solid {border};
                border-radius: 6px;
                padding: 7px 12px;
            }}

            QPushButton:hover {{
                background-color: {hover};
            }}

            QPushButton#primaryAction:enabled {{
                background-color: {selection};
                color: white;
                font-weight: bold;
                border: 1px solid {accent};
            }}
            QPushButton:disabled {{
                color: {muted};
            }}

            QCheckBox,
            QRadioButton {{
                color: {text};
            }}

            QProgressBar {{
                color: {text};
                background-color: {field};
                border: 1px solid {border};
                border-radius: 5px;
                text-align: center;
            }}

            QProgressBar::chunk {{
                background-color: {accent};
                border-radius: 4px;
            }}
        """)
