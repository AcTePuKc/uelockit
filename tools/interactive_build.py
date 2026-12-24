from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def ask(label: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{label}{suffix}: ").strip()
    return value or default


def build_command(values: dict[str, str], script_path: Path | None = None) -> list[str]:
    script = script_path or Path(__file__).with_name("build_locmod.py")
    targets = [item.strip() for item in values["targets"].split(",") if item.strip()]
    command = [sys.executable, str(script), "--targets", *targets]
    for name in (
        "translation_format",
        "culture_folder",
        "culture_code",
        "translation_culture",
        "package_name",
        "game_name",
        "package_mode",
        "source_pattern",
        "translation_pattern",
        "output_pattern",
    ):
        value = values.get(name, "")
        if value:
            command.extend([f"--{name.replace('_', '-')}", value])
    for name in ("workspace_root", "output_dir", "staging_dir", "game_paks_dir"):
        value = values.get(name, "")
        if value:
            command.extend([f"--{name.replace('_', '-')}", value])
    if values.get("omit_locmeta") == "true":
        command.append("--omit-locmeta")
    if values.get("deploy_to_game") == "true":
        command.append("--deploy-to-game")
    return command


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Interactive UELocKit batch build wizard.")
    parser.add_argument("--dry-run", action="store_true", help="Print the command without running it")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    values = {
        "workspace_root": ask("Workspace root", "."),
        "targets": ask("Targets, comma-separated", "Game"),
        "translation_format": ask("Translation format", "json"),
        "culture_folder": ask("Package culture folder", "bg"),
        "culture_code": ask("Package culture code", "bg-BG"),
        "translation_culture": ask("Translation filename culture", "bg"),
        "package_name": ask("Package name", "MyUnrealGame-LocMod_P"),
        "game_name": ask("Game name", "MyUnrealGame"),
        "package_mode": ask("Package mode (Auto, Loose, Pak, IOStore)", "Pak"),
        "source_pattern": ask("Source pattern", "source/{target}.en.locres"),
        "translation_pattern": ask(
            "Translation pattern", "working/{target}.{translation_culture}.json"
        ),
        "output_pattern": ask("Output pattern", "output/{target}.{culture_folder}.locres"),
        "output_dir": ask("Package output directory", "pak-output"),
        "staging_dir": ask("Staging directory", "pak-staging"),
        "game_paks_dir": ask("Game Paks directory (optional)", ""),
        "omit_locmeta": ask("Omit locmeta? (true/false)", "false").lower(),
        "deploy_to_game": ask("Deploy to game? (true/false)", "false").lower(),
    }
    command = build_command(values)
    print("\nCommand:")
    print(" ".join(f'"{part}"' if " " in part else part for part in command))
    if args.dry_run:
        return 0
    return subprocess.run(command, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
