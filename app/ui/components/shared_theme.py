from PySide6.QtGui import QPalette, QColor

from PySide6.QtWidgets import QApplication


class SharedTheme:

    @staticmethod
    def apply(manager):
        app = QApplication.instance()

        if app is None:
            return

        dark = manager.settings.get(
            "theme", "dark"
        ) == "dark"

        if dark:
            text = "#FAFAFA"
            muted = "#D6D6D6"
            panel = "rgba(41, 41, 41, 245)"
            field = "#333333"
            border = "#666666"
            accent = "#479EF5"
            hover = "#454545"
        else:
            text = "#242424"
            muted = "#424242"
            panel = "rgba(255, 255, 255, 245)"
            field = "#FFFFFF"
            border = "#C7C7C7"
            accent = "#0F6CBD"
            hover = "#EBF3FC"

        base = "#202020" if dark else "#F5F5F5"
        selection = "#0E4775" if dark else "#0F6CBD"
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
