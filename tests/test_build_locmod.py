import argparse
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from tools import build_locmod
from tools import check_source_update
from tools import interactive_build
from tools import translation_io
from app.main import command_arguments, game_name_from_folder
from uelockit.discovery import detect_package_mode
from uelockit.localization import (
    compare_source_update,
    load_json_rows,
    row_status,
    save_json_rows,
)
from uelockit.deployment import deployment_files, deploy_files
from uelockit.backends import (
    UnsupportedBackendError,
    build_locres_import_command,
    build_pak_pack_command,
    build_repak_pack_command,
)
from uelockit.models import ProjectSettings


class BuildLocmodTests(unittest.TestCase):
    def test_parser_exposes_packaging_modes(self):
        parser = build_locmod.build_parser()
        args = parser.parse_args([
            "--source-locres", "source.locres",
            "--output-locres", "output.locres",
            "--translation-json", "translation.json",
            "--package-mode", "Loose",
        ])
        self.assertEqual(args.package_mode, "Loose")

    def test_auto_mode_requires_a_game_paks_directory(self):
        with self.assertRaises(ValueError):
            detect_package_mode(None)

    def test_auto_mode_detects_iostore_only_with_both_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            paks_dir = Path(temp_dir)
            (paks_dir / "pakchunk0.utoc").write_bytes(b"")
            self.assertEqual(detect_package_mode(str(paks_dir)), "Pak")
            (paks_dir / "pakchunk0.ucas").write_bytes(b"")
            self.assertEqual(detect_package_mode(str(paks_dir)), "IOStore")

    def test_interactive_wizard_builds_batch_command(self):
        values = {
            "workspace_root": ".",
            "targets": "101,Shared",
            "translation_format": "json",
            "culture_folder": "ru",
            "culture_code": "ru-RU",
            "translation_culture": "bg",
            "package_name": "Dispatch_BG_P",
            "game_name": "Dispatch",
            "package_mode": "Pak",
            "source_pattern": "source/{target}.en.locres",
            "translation_pattern": "working/{target}.{translation_culture}.json",
            "output_pattern": "output/{target}.{culture_folder}.locres",
            "output_dir": "pak-output",
            "staging_dir": "pak-staging",
            "omit_locmeta": "true",
            "deploy_to_game": "false",
        }
        command = interactive_build.build_command(values, Path("build_locmod.py"))
        self.assertIn("--targets", command)
        self.assertIn("101", command)
        self.assertIn("Shared", command)
        self.assertIn("--omit-locmeta", command)

    def test_project_settings_round_trip_and_validation(self):
        settings = ProjectSettings(targets=["101", "Shared"], package_mode="Pak")
        self.assertEqual(settings.validate(), [])
        restored = ProjectSettings.from_dict(settings.to_dict())
        self.assertEqual(restored.targets, ["101", "Shared"])
        invalid = ProjectSettings(targets=[], package_mode="Unknown")
        self.assertEqual(len(invalid.validate()), 2)
        self.assertIn("UnrealLocres path is required for the desktop app", ProjectSettings().validate(require_tools=True))

    def test_game_name_defaults_to_selected_folder_name(self):
        self.assertEqual(game_name_from_folder(r"C:\Games\Example Game"), "Example Game")

    def test_project_settings_preserves_game_paks_folder(self):
        settings = ProjectSettings(game_paks_dir=r"C:\Games\Example\Content\Paks")
        restored = ProjectSettings.from_dict(settings.to_dict())
        self.assertEqual(restored.game_paks_dir, settings.game_paks_dir)

    def test_backend_commands_preserve_current_tool_contracts(self):
        locres = build_locres_import_command("UnrealLocres", "locres", "source.locres", "translation.csv", "out.locres")
        pak = build_pak_pack_command("UnrealPak", "pak", "out.pak", "files.txt")
        self.assertEqual(locres.as_list(), ["locres", "import", "-f", "csv", "source.locres", "translation.csv", "-o", "out.locres"])
        self.assertEqual(pak.as_list(), ["pak", "out.pak", "-create=files.txt"])
        repak = build_repak_pack_command("repak", "staging", "out.pak")
        self.assertEqual(
            repak.as_list(),
            ["repak", "pack", "staging", "out.pak", "-m", "../../../", "--version", "V11"],
        )

    def test_unvalidated_backends_are_rejected(self):
        with self.assertRaises(UnsupportedBackendError):
            build_locres_import_command("PyLocres", "pylocres", "source", "translation", "output")
        with self.assertRaises(UnsupportedBackendError):
            build_pak_pack_command("repak", "repak", "output", "files")

    def test_command_arguments_are_executable_without_shell_parsing(self):
        settings = ProjectSettings(
            workspace_root=r"C:\Game Projects\Example",
            unreal_locres=r"C:\Tools\UnrealLocres.exe",
            unreal_pak=r"C:\Tools\UnrealPak.exe",
            retoc=r"C:\Tools\retoc.exe",
        )
        args = command_arguments(settings)
        self.assertTrue(args[0].endswith("python.exe") or args[0].endswith("python"))
        self.assertIn("--workspace-root", args)
        self.assertIn(r"C:\Game Projects\Example", args)
        self.assertIn(r"C:\Tools\UnrealLocres.exe", args)
        self.assertIn(r"C:\Tools\UnrealPak.exe", args)
        self.assertIn(r"C:\Tools\retoc.exe", args)

    def test_deployment_copies_built_package_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            output = root / "output"
            destination = root / "Game" / "Content" / "Paks"
            output.mkdir()
            (output / "Example.pak").write_bytes(b"pak")
            files = deployment_files(output, "Example", "Pak")
            copied = deploy_files(files, destination)
            self.assertEqual([path.name for path in copied], ["Example.pak"])
            self.assertEqual((destination / "Example.pak").read_bytes(), b"pak")

    def test_localization_rows_round_trip_and_status(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "working.json"
            rows = [
                {"key": "A", "source": "Hello", "target": ""},
                {"key": "B", "source": "World", "target": "World"},
                {"key": "C", "source": "Play", "target": "Играй"},
            ]
            save_json_rows(path, rows)
            self.assertEqual(load_json_rows(path), rows)
            self.assertEqual([row_status(row) for row in rows], ["empty", "unchanged", "translated"])

    def test_source_update_core_diff(self):
        rows = [
            {"key": "Menu/Play", "source": "Play", "target": "Играй"},
            {"key": "Menu/Quit", "source": "Quit", "target": "Изход"},
        ]
        diff = compare_source_update(rows, {"Menu/Play": "Start", "Menu/New": "New"})
        self.assertEqual(diff, {"added": ["Menu/New"], "removed": ["Menu/Quit"], "changed": ["Menu/Play"]})

    def test_loose_mode_stages_files_without_external_packaging_tools(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            output_locres = root / "output" / "Game.bg.locres"
            output_locres.parent.mkdir(parents=True)
            output_locres.write_bytes(b"locres")

            args = argparse.Namespace(
                output_dir=str(root / "pak-output"),
                staging_dir=str(root / "pak-staging"),
                game_name="ExampleGame",
                localization_target="Game",
                culture_folder="bg",
                culture_code="bg-BG",
                package_name="ExampleGame-LocMod_P",
                package_mode="Loose",
                unreal_pak=None,
                retoc=None,
                ue_version="UE5_6",
                deploy_to_game=False,
                game_paks_dir=None,
                include_locmeta=True,
            )

            build_locmod.build_package(args, root, output_locres)

            staged = root / "pak-staging" / "ExampleGame-LocMod_P" / "ExampleGame" / "Content" / "Localization" / "Game"
            self.assertTrue((staged / "Game.locmeta").is_file())
            self.assertTrue((staged / "bg" / "Game.locres").is_file())
            self.assertFalse((root / "pak-output" / "ExampleGame-LocMod_P.pak").exists())

    def test_translation_json_rejects_missing_fields(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "translation.json"
            path.write_text('[{"key": "Menu.Play", "source": "Play"}]', encoding="utf-8")
            with self.assertRaises(ValueError):
                translation_io.load_json_rows(path)

    def test_translation_json_csv_round_trip(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            rows = [{"key": "Menu.Play", "source": "Play", "target": "Играй"}]
            json_path = root / "translation.json"
            csv_path = root / "translation.csv"
            translation_io.write_json_rows(json_path, rows)
            translation_io.write_csv_rows(csv_path, translation_io.load_json_rows(json_path))
            self.assertEqual(translation_io.load_csv_rows(csv_path), rows)

    def test_source_update_detects_added_removed_and_changed_keys(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            working_path = root / "working.json"
            source_path = root / "source.json"
            working_path.write_text(
                '[{"key": "Menu/Play", "source": "Play", "target": "Играй"}, '
                '{"key": "Menu/Quit", "source": "Quit", "target": "Изход"}]',
                encoding="utf-8",
            )
            source_path.write_text(
                '{"Menu": {"Play": "Start", "New": "New"}}',
                encoding="utf-8",
            )
            working = check_source_update.load_working_rows(working_path)
            source = check_source_update.load_flat_source_rows(source_path)
            working_map = {row["key"]: row for row in working}
            self.assertEqual(set(source) - set(working_map), {"Menu/New"})
            self.assertEqual(set(working_map) - set(source), {"Menu/Quit"})
            self.assertEqual(source["Menu/Play"], "Start")

    def test_pak_mode_does_not_invoke_retoc(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "tools").mkdir()
            output_locres = root / "Game.bg.locres"
            output_locres.write_bytes(b"locres")
            args = self._package_args(root, "Pak")

            with patch("tools.build_locmod.run_command") as run_command:
                build_locmod.build_package(args, root, output_locres)

            self.assertEqual(run_command.call_count, 1)
            self.assertIn("UnrealPak.exe", run_command.call_args.args[0][0])

    def test_iostore_mode_invokes_retoc_after_unrealpak(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "tools").mkdir()
            output_locres = root / "Game.bg.locres"
            output_locres.write_bytes(b"locres")
            args = self._package_args(root, "IOStore")

            with patch("tools.build_locmod.run_command") as run_command:
                build_locmod.build_package(args, root, output_locres)

            self.assertEqual(run_command.call_count, 2)
            self.assertIn("UnrealPak.exe", run_command.call_args_list[0].args[0][0])
            self.assertIn("retoc.exe", run_command.call_args_list[1].args[0][0])

    def test_response_file_uses_localization_target_mount_path(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "tools").mkdir()
            output_locres = root / "Shared.ru.locres"
            output_locres.write_bytes(b"locres")
            args = self._package_args(root, "Pak")
            args.localization_target = "Shared"
            args.culture_folder = "ru"

            with patch("tools.build_locmod.run_command"):
                build_locmod.build_package(args, root, output_locres)

            response = (root / "tools" / "filelist-ExampleGame-LocMod_P.txt").read_text(encoding="ascii")
            self.assertIn("Content/Localization/Shared/ru/Shared.locres", response)
            self.assertIn("Content/Localization/Shared/Shared.locmeta", response)

    def test_batch_targets_share_one_package_and_mount_root(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "tools").mkdir()
            shared_locres = root / "Shared.ru.locres"
            episode_locres = root / "101.ru.locres"
            shared_locres.write_bytes(b"shared")
            episode_locres.write_bytes(b"episode")
            args = self._package_args(root, "Pak")
            args.package_name = "Dispatch_BG_P"
            args.game_name = "Dispatch"
            args.culture_folder = "ru"
            args.include_locmeta = False

            with patch("tools.build_locmod.run_command") as run_command:
                build_locmod.build_package_targets(
                    args,
                    root,
                    [("Shared", shared_locres), ("101", episode_locres)],
                )

            response = (root / "tools" / "filelist-Dispatch_BG_P.txt").read_text(encoding="ascii")
            self.assertIn("Localization/Shared/ru/Shared.locres", response)
            self.assertIn("Localization/101/ru/101.locres", response)
            self.assertEqual(run_command.call_count, 1)

    @staticmethod
    def _package_args(root: Path, package_mode: str) -> argparse.Namespace:
        return argparse.Namespace(
            output_dir=str(root / "pak-output"),
            staging_dir=str(root / "pak-staging"),
            game_name="ExampleGame",
            localization_target="Game",
            culture_folder="bg",
            culture_code="bg-BG",
            package_name="ExampleGame-LocMod_P",
            package_mode=package_mode,
            unreal_pak="UnrealPak.exe",
            retoc="retoc.exe",
            ue_version="UE5_6",
            deploy_to_game=False,
            game_paks_dir=None,
                include_locmeta=True,
        )


if __name__ == "__main__":
    unittest.main()
