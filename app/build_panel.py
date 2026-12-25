from __future__ import annotations

from pathlib import Path

from uelockit.models import ProjectSettings


def create_build_panel(settings: ProjectSettings, command_args: list[str], command: str, parent=None):
    try:
        from PySide6.QtCore import QProcess, Qt
        from PySide6.QtGui import QTextCursor
        from PySide6.QtWidgets import (
            QApplication,
            QHBoxLayout,
            QLabel,
            QMessageBox,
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
            self.setAttribute(Qt.WA_DeleteOnClose)
            self.command_args = command_args
            self.command = command
            self.process = QProcess(self)
            self.process.setWorkingDirectory(str(Path(settings.workspace_root).resolve()))
            self.process.readyReadStandardOutput.connect(self.read_output)
            self.process.readyReadStandardError.connect(self.read_output)
            self.process.finished.connect(self.build_finished)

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
            self.run_button = QPushButton("Run build")
            self.run_button.clicked.connect(self.confirm_build)
            close_button = QPushButton("Close")
            close_button.clicked.connect(self.close)
            self.status = QLabel("Ready. Running a build may create files in the configured output folders.")
            self.output = QTextEdit()
            self.output.setReadOnly(True)

            buttons = QHBoxLayout()
            buttons.addWidget(copy_button)
            buttons.addWidget(self.run_button)
            buttons.addWidget(close_button)
            layout = QVBoxLayout(self)
            layout.addWidget(summary)
            layout.addWidget(QLabel("No build or deployment has been performed."))
            layout.addWidget(command_text)
            layout.addWidget(self.status)
            layout.addWidget(self.output)
            layout.addLayout(buttons)

        def confirm_build(self) -> None:
            answer = QMessageBox.question(
                self,
                "Confirm build",
                "Run this command now? It may create or replace files in the output and staging folders.",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer == QMessageBox.Yes:
                self.run_button.setEnabled(False)
                self.status.setText("Build running…")
                self.process.start(self.command_args[0], self.command_args[1:])

        def read_output(self) -> None:
            output = bytes(self.process.readAllStandardOutput()).decode(errors="replace")
            output += bytes(self.process.readAllStandardError()).decode(errors="replace")
            if output:
                self.output.moveCursor(QTextCursor.End)
                self.output.insertPlainText(output)

        def build_finished(self, exit_code: int, _exit_status) -> None:
            self.run_button.setEnabled(True)
            if exit_code == 0:
                self.status.setText("Build finished successfully. No deployment was performed.")
            else:
                self.status.setText(f"Build failed with exit code {exit_code}.")

    return BuildPanel(parent)
