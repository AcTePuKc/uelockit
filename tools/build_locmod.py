from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parent.parent / "src"
if SRC_ROOT.is_dir() and str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from uelockit.discovery import detect_package_mode
from uelockit.backends import build_locres_import_command, build_pak_pack_command, build_repak_pack_command


def resolve_tool(explicit: str | None, env_name: str, local_candidate: Path | None) -> str:
    if explicit:
        return explicit
    if os.environ.get(env_name):
        return os.environ[env_name]
    if local_candidate and local_candidate.exists():
        return str(local_candidate)
    raise FileNotFoundError(f"Could not locate tool. Pass an explicit path or set {env_name}.")


def load_rows_from_json(path: Path) -> list[dict[str, str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"JSON must contain a list: {path}")
    rows: list[dict[str, str]] = []
    for index, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"JSON row {index} is not an object: {path}")
        rows.append(
            {
                "key": str(item["key"]),
                "source": str(item["source"]),
                "target": str(item["target"]),
            }
        )
    return rows


def write_rows_to_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["key", "source", "target"])
        writer.writeheader()
        writer.writerows(rows)


def run_command(command: list[str]) -> None:
    completed = subprocess.run(command, check=False)
    if completed.returncode != 0:
        raise RuntimeError(f"Command failed with exit code {completed.returncode}: {' '.join(command)}")


def wait_file_ready(path: Path, timeout_seconds: float = 5.0) -> None:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            with path.open("rb+"):
                return
        except OSError:
            time.sleep(0.2)
    raise TimeoutError(f"Timed out waiting for file lock to clear: {path}")


def write_ue_ascii_string(handle, value: str) -> None:
    encoded = (value + "\0").encode("ascii")
    handle.write(struct.pack("<i", len(encoded)))
    handle.write(encoded)


def build_locmeta(path: Path, culture_code: str, localization_target: str) -> None:
    magic = bytes([0x4F, 0xEE, 0x4C, 0xA1, 0x68, 0x48, 0x55, 0x83, 0x6C, 0x4C, 0x46, 0xBD, 0x70, 0xDA, 0x50, 0x7C])
    cultures = [
        "de-DE",
        "en",
        "es-419",
        "fr-FR",
        "it",
        "ja-JP",
        "ko-KR",
        "pt-BR",
        "ru-RU",
        "uk-UA",
        "zh-Hans",
        culture_code,
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as handle:
        handle.write(magic)
        handle.write(bytes([1]))
        write_ue_ascii_string(handle, "en")
        write_ue_ascii_string(handle, f"en/{localization_target}.locres")
        handle.write(struct.pack("<I", len(cultures)))
        for culture in cultures:
            write_ue_ascii_string(handle, culture)


def build_locres(args: argparse.Namespace, workspace_root: Path) -> Path:
    source_locres = Path(args.source_locres)
    output_locres = Path(args.output_locres)
    unreal_locres = resolve_tool(
        args.unreal_locres,
        "UNREALLOCRES_EXE",
        workspace_root / "tools" / "UnrealLocres.exe",
    )

    output_locres.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(dir=output_locres.parent) as temp_dir_name:
        temp_dir = Path(temp_dir_name)
        temp_csv = temp_dir / f"{output_locres.stem}.tmp.csv"
        temp_locres = temp_dir / f"{output_locres.stem}.tmp{output_locres.suffix}"

        if args.translation_format == "csv":
            input_csv = Path(args.translation_csv)
        else:
            rows = load_rows_from_json(Path(args.translation_json))
            write_rows_to_csv(temp_csv, rows)
            input_csv = temp_csv

        command = build_locres_import_command("UnrealLocres", unreal_locres, source_locres, input_csv, temp_locres)
        run_command(command.as_list())
        wait_file_ready(temp_locres)
        shutil.copy2(temp_locres, output_locres)

    return output_locres


def _resolve_pattern(workspace_root: Path, pattern: str, target: str, culture_folder: str, translation_culture: str) -> Path:
    value = pattern.format(
        target=target,
        culture_folder=culture_folder,
        translation_culture=translation_culture,
    )
    path = Path(value)
    return path if path.is_absolute() else workspace_root / path


def build_package_targets(
    args: argparse.Namespace,
    workspace_root: Path,
    target_outputs: list[tuple[str, Path]],
) -> None:
    include_locmeta = getattr(args, "include_locmeta", True)
    output_dir = Path(args.output_dir)
    staging_root = Path(args.staging_dir) / args.package_name
    response_file = workspace_root / "tools" / f"filelist-{args.package_name}.txt"
    pak_output = output_dir / f"{args.package_name}.pak"
    utoc_output = output_dir / f"{args.package_name}.utoc"
    ucas_output = output_dir / f"{args.package_name}.ucas"

    output_dir.mkdir(parents=True, exist_ok=True)

    response_lines: list[str] = []
    for localization_target, output_locres in target_outputs:
        staging_localization_dir = staging_root / args.game_name / "Content" / "Localization" / localization_target
        staging_culture_dir = staging_localization_dir / args.culture_folder
        staging_culture_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(output_locres, staging_culture_dir / f"{localization_target}.locres")

        if include_locmeta:
            locmeta_output = output_dir / f"{localization_target}.locmeta"
            build_locmeta(locmeta_output, args.culture_code, localization_target)
            shutil.copy2(locmeta_output, staging_localization_dir / f"{localization_target}.locmeta")
            response_lines.append(
                f'"{staging_localization_dir / f"{localization_target}.locmeta"}" "../../../{args.game_name}/Content/Localization/{localization_target}/{localization_target}.locmeta"'
            )

        response_lines.append(
            f'"{staging_culture_dir / f"{localization_target}.locres"}" "../../../{args.game_name}/Content/Localization/{localization_target}/{args.culture_folder}/{localization_target}.locres"'
        )

    if args.package_mode == "Loose":
        print(f"Staged loose localization files: {staging_root}")
        return

    pak_backend = getattr(args, "pak_backend", "UnrealPak")
    repak_version = getattr(args, "repak_version", "V11")
    if pak_backend == "repak":
        pak_tool = resolve_tool(args.unreal_pak, "REPAK_EXE", workspace_root / "tools" / "repak.exe")
    else:
        pak_tool = resolve_tool(args.unreal_pak, "UNREALPAK_EXE", workspace_root / "tools" / "UnrealPak.exe")
        response_file.write_text("\n".join(response_lines) + "\n", encoding="ascii")

    for path in (pak_output, utoc_output, ucas_output):
        if path.exists():
            path.unlink()

    if pak_backend == "repak":
        command = build_repak_pack_command(pak_tool, staging_root, pak_output, version=repak_version)
    else:
        command = build_pak_pack_command("UnrealPak", pak_tool, pak_output, response_file)
    run_command(command.as_list())

    if args.package_mode == "IOStore":
        retoc = resolve_tool(
            args.retoc,
            "RETOC_EXE",
            workspace_root / "tools" / "retoc" / "retoc.exe",
        )
        run_command([retoc, "to-zen", "--version", args.ue_version, str(pak_output), str(utoc_output)])

    if args.deploy_to_game and args.game_paks_dir:
        game_paks_dir = Path(args.game_paks_dir)
        game_paks_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(pak_output, game_paks_dir / pak_output.name)
        if args.package_mode == "IOStore":
            shutil.copy2(utoc_output, game_paks_dir / utoc_output.name)
            shutil.copy2(ucas_output, game_paks_dir / ucas_output.name)


def build_package(args: argparse.Namespace, workspace_root: Path, output_locres: Path) -> None:
    build_package_targets(args, workspace_root, [(args.localization_target, output_locres)])


def build_batch(args: argparse.Namespace, workspace_root: Path) -> list[Path]:
    translation_culture = args.translation_culture or args.culture_folder
    output_locres_paths: list[Path] = []
    target_outputs: list[tuple[str, Path]] = []

    for target in args.targets:
        target_args = argparse.Namespace(**vars(args))
        target_args.source_locres = _resolve_pattern(
            workspace_root, args.source_pattern, target, args.culture_folder, translation_culture
        )
        target_args.output_locres = _resolve_pattern(
            workspace_root, args.output_pattern, target, args.culture_folder, translation_culture
        )
        translation_path = _resolve_pattern(
            workspace_root, args.translation_pattern, target, args.culture_folder, translation_culture
        )
        if args.translation_format == "json":
            target_args.translation_json = translation_path
            target_args.translation_csv = None
        else:
            target_args.translation_csv = translation_path
            target_args.translation_json = None

        output_locres = build_locres(target_args, workspace_root)
        output_locres_paths.append(output_locres)
        target_outputs.append((target, output_locres))

    build_package_targets(args, workspace_root, target_outputs)
    return output_locres_paths


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Cross-platform-ish orchestration for UELocKit builds.")
    parser.add_argument("--workspace-root", default=".")
    parser.add_argument("--translation-format", choices=["json", "csv"], default="json")
    parser.add_argument("--source-locres")
    parser.add_argument("--translation-json")
    parser.add_argument("--translation-csv")
    parser.add_argument("--output-locres")
    parser.add_argument("--localization-target", default="Game")
    parser.add_argument("--targets", nargs="+", help="Build multiple localization targets into one package")
    parser.add_argument("--source-pattern", default="source/{target}.en.locres")
    parser.add_argument("--translation-pattern", default="working/{target}.{translation_culture}.json")
    parser.add_argument("--output-pattern", default="output/{target}.{culture_folder}.locres")
    parser.add_argument("--translation-culture")
    parser.add_argument("--culture-folder", default="bg")
    parser.add_argument("--culture-code", default="bg-BG")
    parser.add_argument("--package-name", default="MyUnrealGame-LocMod_P")
    parser.add_argument("--game-name", default="MyUnrealGame")
    parser.add_argument("--output-dir", default="./pak-output")
    parser.add_argument("--staging-dir", default="./pak-staging/locmod")
    parser.add_argument("--package-mode", choices=["Auto", "Loose", "Pak", "IOStore"], default="Pak")
    parser.add_argument("--omit-locmeta", action="store_false", dest="include_locmeta", default=True)
    parser.add_argument("--game-paks-dir")
    parser.add_argument("--ue-version", default="UE5_6")
    parser.add_argument("--unreal-locres")
    parser.add_argument("--unreal-pak")
    parser.add_argument("--retoc")
    parser.add_argument("--pak-backend", choices=["UnrealPak", "repak"], default="UnrealPak")
    parser.add_argument("--repak-version", default="V11", help="repak Pak format version when --pak-backend repak is used")
    parser.add_argument("--deploy-to-game", action="store_true")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.targets:
        if args.source_locres or args.output_locres or args.translation_json or args.translation_csv:
            parser.error("Batch mode uses --source-pattern, --translation-pattern, and --output-pattern")
    else:
        if not args.source_locres or not args.output_locres:
            parser.error("--source-locres and --output-locres are required unless --targets is used")
        if args.translation_format == "json" and not args.translation_json:
            parser.error("--translation-json is required when --translation-format json is used")
        if args.translation_format == "csv" and not args.translation_csv:
            parser.error("--translation-csv is required when --translation-format csv is used")

    workspace_root = Path(args.workspace_root).resolve()
    if args.package_mode == "Auto":
        try:
            if not args.game_paks_dir:
                raise ValueError("PackageMode Auto requires --game-paks-dir")
            args.package_mode = detect_package_mode(args.game_paks_dir)
        except (ValueError, FileNotFoundError) as exc:
            parser.error(str(exc))
        print(f"Auto-detected packaging mode: {args.package_mode}")
    if args.package_mode == "Loose" and args.deploy_to_game:
        parser.error("--deploy-to-game is only supported for Pak and IOStore modes")
    if args.targets:
        output_locres_paths = build_batch(args, workspace_root)
        print(f"Built batch localization package for {len(output_locres_paths)} targets")
    else:
        output_locres = build_locres(args, workspace_root)
        build_package(args, workspace_root, output_locres)
        print(f"Built localization package from {args.translation_format}: {output_locres}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
