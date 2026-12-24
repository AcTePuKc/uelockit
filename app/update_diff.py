from __future__ import annotations

from pathlib import Path

from uelockit.localization import compare_source_update, load_flat_source_rows, load_json_rows


def create_update_diff(parent=None):
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import (
            QFileDialog,
            QHBoxLayout,
            QPushButton,
            QTableWidget,
            QTableWidgetItem,
            QVBoxLayout,
            QWidget,
        )
    except ImportError as exc:
        raise RuntimeError('Install the GUI dependencies with "uv sync --extra gui"') from exc

    class UpdateDiff(QWidget):
        def __init__(self, owner=None):
            super().__init__(owner)
            self.setWindowFlags(Qt.Window)
            self.working_path: Path | None = None
            self.source_path: Path | None = None
            self.rows: list[dict[str, str]] = []
            open_working = QPushButton("Open working JSON")
            open_working.clicked.connect(self.open_working)
            open_source = QPushButton("Open source Game.json")
            open_source.clicked.connect(self.open_source)
            close_button = QPushButton("Close")
            close_button.clicked.connect(self.close)
            toolbar = QHBoxLayout()
            toolbar.addWidget(open_working)
            toolbar.addWidget(open_source)
            toolbar.addWidget(close_button)
            self.table = QTableWidget(0, 2)
            self.table.setHorizontalHeaderLabels(["Category", "Key"])
            layout = QVBoxLayout(self)
            layout.addLayout(toolbar)
            layout.addWidget(self.table)

        def open_working(self) -> None:
            filename, _ = QFileDialog.getOpenFileName(self, "Open working translation", "", "JSON files (*.json)")
            if filename:
                self.working_path = Path(filename)
                self.rows = load_json_rows(self.working_path)
                self.refresh()

        def open_source(self) -> None:
            filename, _ = QFileDialog.getOpenFileName(self, "Open extracted source", "", "JSON files (*.json)")
            if filename:
                self.source_path = Path(filename)
                self.refresh()

        def refresh(self) -> None:
            if self.working_path is None or self.source_path is None:
                return
            diff = compare_source_update(self.rows, load_flat_source_rows(self.source_path))
            self.table.setRowCount(0)
            for category in ("added", "removed", "changed"):
                for key in diff[category]:
                    row = self.table.rowCount()
                    self.table.insertRow(row)
                    self.table.setItem(row, 0, QTableWidgetItem(category))
                    self.table.setItem(row, 1, QTableWidgetItem(key))
            self.table.resizeColumnsToContents()

    return UpdateDiff(parent)
