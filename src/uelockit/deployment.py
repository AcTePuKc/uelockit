from __future__ import annotations

import shutil
from pathlib import Path


def deployment_files(output_dir: str | Path, package_name: str, package_mode: str) -> list[Path]:
    if package_mode not in {"Pak", "IOStore"}:
        raise ValueError("Only Pak and IOStore outputs can be deployed to a game Paks folder")
    output = Path(output_dir)
    suffixes = [".pak"] if package_mode == "Pak" else [".pak", ".utoc", ".ucas"]
    files = [output / f"{package_name}{suffix}" for suffix in suffixes]
    return [path for path in files if path.exists()]


def deploy_files(files: list[Path], game_paks_dir: str | Path) -> list[Path]:
    destination = Path(game_paks_dir)
    if not files:
        raise FileNotFoundError("No built package files were found to deploy")
    destination.mkdir(parents=True, exist_ok=True)
    copied: list[Path] = []
    for source in files:
        target = destination / source.name
        shutil.copy2(source, target)
        copied.append(target)
    return copied
