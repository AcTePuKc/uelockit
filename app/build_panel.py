from __future__ import annotations

from pathlib import Path
import sys

SRC_ROOT = Path(__file__).resolve().parent.parent / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from uelockit.deployment import deployment_files, deploy_files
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
            self.built_successfully = False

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
            self.deploy_button = QPushButton("Deploy output")
            self.deploy_button.clicked.connect(self.confirm_deploy)
            self.deploy_button.setEnabled(False)
            if settings.package_mode not in {"Pak", "IOStore"} or not settings.game_paks_dir:
                self.deploy_button.setToolTip("Set a game Paks folder and use Pak or IOStore mode first")
            close_button = QPushButton("Close")
            close_button.clicked.connect(self.close)
            self.status = QLabel("Ready. Running a build may create files in the configured output folders.")
            self.output = QTextEdit()
            self.output.setReadOnly(True)

            buttons = QHBoxLayout()
            buttons.addWidget(copy_button)
            buttons.addWidget(self.run_button)
            buttons.addWidget(self.deploy_button)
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
                self.built_successfully = True
                self.deploy_button.setEnabled(
                    settings.package_mode in {"Pak", "IOStore"} and bool(settings.game_paks_dir)
                )
                self.status.setText("Build finished successfully. No deployment was performed.")
            else:
                self.status.setText(f"Build failed with exit code {exit_code}.")

        def confirm_deploy(self) -> None:
            if not self.built_successfully:
                return
            try:
                output_dir = Path(settings.output_dir)
                if not output_dir.is_absolute():
                    output_dir = Path(settings.workspace_root) / output_dir
                files = deployment_files(output_dir, settings.package_name, settings.package_mode)
            except ValueError as exc:
                QMessageBox.warning(self, "Deployment unavailable", str(exc))
                return
            if not settings.game_paks_dir:
                QMessageBox.warning(self, "Deployment unavailable", "Choose a game Paks folder first.")
                return
            if not files:
                QMessageBox.warning(self, "Deployment unavailable", "No package files were found in the output folder.")
                return
            names = "\n".join(f"  {path.name}" for path in files)
            answer = QMessageBox.question(
                self,
                "Confirm deployment",
                f"Copy these files to:\n{Path(settings.game_paks_dir)}\n\n{names}",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer == QMessageBox.Yes:
                try:
                    copied = deploy_files(files, settings.game_paks_dir)
                except OSError as exc:
                    QMessageBox.critical(self, "Deployment failed", str(exc))
                    return
                self.status.setText(f"Deployed {len(copied)} package file(s).")

    return BuildPanel(parent)
