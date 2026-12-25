from __future__ import annotations

import sys
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parent.parent / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from uelockit.models import ProjectSettings
from uelockit.discovery import detect_package_mode


def game_name_from_folder(folder: str) -> str:
    """Return a readable default game name while leaving the field editable."""
    selected = Path(folder).expanduser()
    return selected.name or selected.resolve().name


def command_arguments(settings: ProjectSettings) -> list[str]:
    repo_root = Path(__file__).resolve().parent.parent
    script = repo_root / "tools" / "build_locmod.py"
    args = [
        sys.executable,
        str(script),
        "--targets",
        *settings.targets,
        "--workspace-root",
        settings.workspace_root,
        "--translation-format",
        settings.translation_format,
        "--culture-folder",
        settings.culture_folder,
        "--culture-code",
        settings.culture_code,
        "--translation-culture",
        settings.translation_culture,
        "--package-name",
        settings.package_name,
        "--game-name",
        settings.game_name,
        "--package-mode",
        settings.package_mode,
        "--source-pattern",
        settings.source_pattern,
        "--translation-pattern",
        settings.translation_pattern,
        "--output-pattern",
        settings.output_pattern,
        "--output-dir",
        settings.output_dir,
        "--staging-dir",
        settings.staging_dir,
    ]
    for option, value in (
        ("--unreal-locres", settings.unreal_locres),
        ("--unreal-pak", settings.unreal_pak),
        ("--retoc", settings.retoc),
    ):
        if value:
            args.extend([option, value])
    if settings.game_paks_dir:
        args.extend(["--game-paks-dir", settings.game_paks_dir])
    return args


def command_preview(settings: ProjectSettings) -> str:
    return " ".join(f'"{arg}"' if " " in arg else arg for arg in command_arguments(settings))


def run_app() -> int:
    try:
        from PySide6.QtWidgets import (
            QApplication,
            QFileDialog,
            QFormLayout,
            QHBoxLayout,
            QLabel,
            QLineEdit,
            QMainWindow,
            QPushButton,
            QTextEdit,
            QVBoxLayout,
            QWidget,
            QComboBox,
            QGroupBox,
            QMessageBox,
        )
    except ImportError:
        print("PySide6 is not installed. Install the optional GUI dependencies with: uv sync --extra gui")
        return 2

    class SetupWindow(QMainWindow):
        def __init__(self) -> None:
            super().__init__()
            self.setWindowTitle("UELocKit Project Setup")
            self.resize(680, 520)
            self.settings = ProjectSettings()
            self.suggested_game_name = self.settings.game_name

            central = QWidget()
            outer = QVBoxLayout(central)
            form = QFormLayout()
            self.workspace = QLineEdit(self.settings.workspace_root)
            workspace_row = QHBoxLayout()
            workspace_row.addWidget(self.workspace)
            browse = QPushButton("Browse")
            browse.clicked.connect(self.browse_workspace)
            workspace_row.addWidget(browse)
            form.addRow("Game/workspace folder", workspace_row)
            self.game_name = QLineEdit(self.settings.game_name)
            form.addRow("Game name", self.game_name)
            self.targets = QLineEdit(", ".join(self.settings.targets))
            form.addRow("Targets", self.targets)
            self.culture_folder = QLineEdit(self.settings.culture_folder)
            form.addRow("Package culture folder", self.culture_folder)
            self.culture_code = QLineEdit(self.settings.culture_code)
            form.addRow("Package culture code", self.culture_code)
            self.translation_culture = QLineEdit(self.settings.translation_culture)
            form.addRow("Translation filename culture", self.translation_culture)
            self.package_name = QLineEdit(self.settings.package_name)
            form.addRow("Package name", self.package_name)
            self.package_mode = QComboBox()
            self.package_mode.addItems(["Auto", "Loose", "Pak", "IOStore"])
            self.package_mode.setCurrentText(self.settings.package_mode)
            form.addRow("Package mode", self.package_mode)
            self.game_paks_dir = self.path_row(
                form, "Game Paks folder", self.settings.game_paks_dir, self.browse_game_paks
            )
            outer.addLayout(form)

            tools_group = QGroupBox("External tools (required to build)")
            tools_form = QFormLayout(tools_group)
            self.unreal_locres = self.tool_row(tools_form, "UnrealLocres", self.settings.unreal_locres)
            self.unreal_pak = self.tool_row(tools_form, "UnrealPak", self.settings.unreal_pak)
            self.retoc = self.tool_row(tools_form, "retoc", self.settings.retoc)
            outer.addWidget(tools_group)
            outer.addWidget(QLabel("Choose the tools used by this computer. They are saved with the project file."))

            buttons = QHBoxLayout()
            preview = QPushButton("Preview command")
            preview.clicked.connect(self.preview)
            save = QPushButton("Save project")
            save.clicked.connect(self.save_project)
            grid = QPushButton("Open translation grid")
            grid.clicked.connect(self.open_translation_grid)
            diff = QPushButton("Compare source update")
            diff.clicked.connect(self.open_update_diff)
            build = QPushButton("Build preview")
            build.clicked.connect(self.open_build_panel)
            buttons.addWidget(preview)
            buttons.addWidget(save)
            buttons.addWidget(grid)
            buttons.addWidget(diff)
            buttons.addWidget(build)
            outer.addLayout(buttons)
            self.status = QLabel("Configure the project, then preview the command before building.")
            outer.addWidget(self.status)
            self.preview_text = QTextEdit()
            self.preview_text.setReadOnly(True)
            outer.addWidget(self.preview_text)
            self.setCentralWidget(central)

        def collect_settings(self) -> ProjectSettings:
            return ProjectSettings(
                workspace_root=self.workspace.text(),
                game_name=self.game_name.text(),
                targets=[item.strip() for item in self.targets.text().split(",") if item.strip()],
                culture_folder=self.culture_folder.text(),
                culture_code=self.culture_code.text(),
                translation_culture=self.translation_culture.text(),
                package_name=self.package_name.text(),
                package_mode=self.package_mode.currentText(),
                game_paks_dir=self.game_paks_dir.text(),
                unreal_locres=self.unreal_locres.text(),
                unreal_pak=self.unreal_pak.text(),
                retoc=self.retoc.text(),
            )

        def path_row(self, form: QFormLayout, label: str, value: str, callback) -> QLineEdit:
            field = QLineEdit(value)
            row = QHBoxLayout()
            row.addWidget(field)
            browse = QPushButton("Browse")
            browse.clicked.connect(callback)
            row.addWidget(browse)
            form.addRow(label, row)
            return field

        def tool_row(self, form: QFormLayout, label: str, value: str) -> QLineEdit:
            field = QLineEdit(value)
            row = QHBoxLayout()
            row.addWidget(field)
            browse = QPushButton("Browse")
            browse.clicked.connect(lambda: self.browse_tool(field, label))
            row.addWidget(browse)
            form.addRow(label, row)
            return field

        def browse_tool(self, field: QLineEdit, label: str) -> None:
            selected, _ = QFileDialog.getOpenFileName(
                self, f"Select {label}", "", "Executable files (*.exe);;All files (*.*)"
            )
            if selected:
                field.setText(selected)

        def browse_workspace(self) -> None:
            selected = QFileDialog.getExistingDirectory(self, "Select game/workspace folder")
            if selected:
                self.workspace.setText(selected)
                if self.game_name.text().strip() in {"", self.suggested_game_name}:
                    self.game_name.setText(game_name_from_folder(selected))
                self.suggested_game_name = game_name_from_folder(selected)

        def browse_game_paks(self) -> None:
            selected = QFileDialog.getExistingDirectory(self, "Select game Paks folder")
            if selected:
                self.game_paks_dir.setText(selected)
                self.detect_packaging_mode()

        def detect_packaging_mode(self) -> None:
            folder = self.game_paks_dir.text().strip()
            if not folder:
                self.status.setText("Choose a game Paks folder to detect its packaging mode.")
                return
            try:
                detected = detect_package_mode(folder)
            except (ValueError, FileNotFoundError) as exc:
                self.status.setText(str(exc))
                return
            self.status.setText(
                f"Detected packaging mode: {detected}. Auto remains a heuristic; choose an explicit mode to override it."
            )

        def preview(self) -> None:
            self.settings = self.collect_settings()
            errors = self.settings.validate(require_tools=True)
            if errors:
                self.status.setText("; ".join(errors))
                return
            self.status.setText("Command preview ready. No build or deployment was performed.")
            self.preview_text.setPlainText(command_preview(self.settings))

        def save_project(self) -> None:
            self.settings = self.collect_settings()
            errors = self.settings.validate(require_tools=True)
            if errors:
                self.status.setText("; ".join(errors))
                return
            project_path = Path(self.settings.workspace_root) / "uelockit.project.json"
            self.settings.save(project_path)
            self.status.setText(f"Saved {project_path}")

        def open_translation_grid(self) -> None:
            from app.translation_grid import create_translation_grid

            self.grid_window = create_translation_grid(self)
            self.grid_window.setWindowTitle("UELocKit Translation Grid")
            self.grid_window.resize(900, 560)
            self.grid_window.show()

        def open_update_diff(self) -> None:
            from app.update_diff import create_update_diff

            self.diff_window = create_update_diff(self)
            self.diff_window.setWindowTitle("UELocKit Source Update Diff")
            self.diff_window.resize(700, 480)
            self.diff_window.show()

        def open_build_panel(self) -> None:
            from app.build_panel import create_build_panel

            self.settings = self.collect_settings()
            errors = self.settings.validate(require_tools=True)
            if errors:
                self.status.setText("; ".join(errors))
                return
            if self.settings.package_mode in {"Auto", "Pak", "IOStore"} and not self.settings.game_paks_dir.strip():
                answer = QMessageBox.warning(
                    self,
                    "Game Paks folder not selected",
                    "The build can continue, but deployment will remain unavailable until a game Paks folder is selected.\n\nContinue with build preview?",
                    QMessageBox.Yes | QMessageBox.Cancel,
                    QMessageBox.Yes,
                )
                if answer != QMessageBox.Yes:
                    return
            self.build_window = create_build_panel(
                self.settings, command_arguments(self.settings), command_preview(self.settings), self
            )
            self.build_window.resize(760, 430)
            self.build_window.show()

    application = QApplication(sys.argv)
    window = SetupWindow()
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(run_app())
