from __future__ import annotations

from pathlib import Path

from uelockit.models import ProjectSettings


def create_build_panel(settings: ProjectSettings, command: str, parent=None):
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import (
            QApplication,
            QHBoxLayout,
            QLabel,
            QPushButton,
            QTextEdit,
            QVBoxLayout,
            QWidget,
        )
    except ImportError as exc:
        raise RuntimeError('Install the GUI dependencies with "uv sync --extra gui"') from exc

    class BuildPanel(QWidget):
        def __init__(self, owner=None):
            super().__init__(owner)
            self.setWindowFlags(Qt.Window)
            self.setWindowTitle("UELocKit Build Preview")
            self.command = command

            summary = QLabel(
                f"Workspace: {Path(settings.workspace_root)}\n"
                f"Targets: {', '.join(settings.targets)}  |  Mode: {settings.package_mode}"
            )
            summary.setTextInteractionFlags(Qt.TextSelectableByMouse)
            command_text = QTextEdit()
            command_text.setReadOnly(True)
            command_text.setPlainText(command)
            copy_button = QPushButton("Copy command")
            copy_button.clicked.connect(lambda: QApplication.clipboard().setText(self.command))
            close_button = QPushButton("Close")
            close_button.clicked.connect(self.close)

            buttons = QHBoxLayout()
            buttons.addWidget(copy_button)
            buttons.addWidget(close_button)
            layout = QVBoxLayout(self)
            layout.addWidget(summary)
            layout.addWidget(QLabel("No build or deployment has been performed."))
            layout.addWidget(command_text)
            layout.addLayout(buttons)

    return BuildPanel(parent)
