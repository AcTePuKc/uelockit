from __future__ import annotations

import sys
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parent.parent / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from uelockit.localization import load_json_rows, row_status, save_json_rows


def create_translation_grid(parent=None):
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import (
            QCheckBox,
            QFileDialog,
            QHBoxLayout,
            QLineEdit,
            QPushButton,
            QTableWidget,
            QTableWidgetItem,
            QVBoxLayout,
            QWidget,
        )
    except ImportError as exc:
        raise RuntimeError('Install the GUI dependencies with "uv sync --extra gui"') from exc

    class TranslationGrid(QWidget):
        def __init__(self, owner=None):
            super().__init__(owner)
            self.setWindowFlags(Qt.Window)
            self.rows: list[dict[str, str]] = []
            self.current_path: Path | None = None
            self.search = QLineEdit()
            self.search.setPlaceholderText("Search key, source, or target")
            self.search.textChanged.connect(self.refresh_table)
            self.untranslated_only = QCheckBox("Untranslated only")
            self.untranslated_only.stateChanged.connect(self.refresh_table)
            open_button = QPushButton("Open JSON")
            open_button.clicked.connect(self.open_json)
            save_button = QPushButton("Save JSON")
            save_button.clicked.connect(self.save_json)
            close_button = QPushButton("Close")
            close_button.clicked.connect(self.close)

            toolbar = QHBoxLayout()
            toolbar.addWidget(self.search)
            toolbar.addWidget(self.untranslated_only)
            toolbar.addWidget(open_button)
            toolbar.addWidget(save_button)
            toolbar.addWidget(close_button)

            self.table = QTableWidget(0, 4)
            self.table.setHorizontalHeaderLabels(["Key", "Source", "Target", "Status"])
            self.table.itemChanged.connect(self.capture_target_change)
            layout = QVBoxLayout(self)
            layout.addLayout(toolbar)
            layout.addWidget(self.table)

        def open_json(self) -> None:
            filename, _ = QFileDialog.getOpenFileName(self, "Open working translation", "", "JSON files (*.json)")
            if filename:
                self.load_path(Path(filename))

        def load_path(self, path: Path) -> None:
            self.current_path = path
            self.rows = load_json_rows(path)
            self.refresh_table()

        def capture_target_change(self, item) -> None:
            if item.column() != 2:
                return
            row_index = item.data(Qt.UserRole)
            if row_index is not None:
                self.rows[int(row_index)]["target"] = item.text()
                status_item = self.table.item(item.row(), 3)
                status_item.setText(row_status(self.rows[int(row_index)]))

        def refresh_table(self) -> None:
            query = self.search.text().casefold()
            show_untranslated = self.untranslated_only.isChecked()
            self.table.blockSignals(True)
            self.table.setRowCount(0)
            for source_index, row in enumerate(self.rows):
                status = row_status(row)
                haystack = " ".join((row["key"], row["source"], row["target"])).casefold()
                if query and query not in haystack:
                    continue
                if show_untranslated and status != "empty":
                    continue
                display_row = self.table.rowCount()
                self.table.insertRow(display_row)
                for column, value in enumerate((row["key"], row["source"], row["target"], status)):
                    item = QTableWidgetItem(value)
                    item.setData(Qt.UserRole, source_index)
                    if column in (0, 1, 3):
                        item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                    self.table.setItem(display_row, column, item)
            self.table.blockSignals(False)
            self.table.resizeColumnsToContents()

        def save_json(self) -> None:
            path = self.current_path
            if path is None:
                filename, _ = QFileDialog.getSaveFileName(self, "Save working translation", "", "JSON files (*.json)")
                if not filename:
                    return
                path = Path(filename)
                self.current_path = path
            save_json_rows(path, self.rows)

    return TranslationGrid(parent)
