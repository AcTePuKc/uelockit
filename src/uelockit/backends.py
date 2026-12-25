from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


class UnsupportedBackendError(ValueError):
    """Raised when a backend has not passed UELocKit's command contract tests."""


@dataclass(frozen=True)
class BackendCommand:
    backend: str
    executable: str
    arguments: tuple[str, ...]

    def as_list(self) -> list[str]:
        return [self.executable, *self.arguments]


def build_locres_import_command(
    backend: str,
    executable: str,
    source_locres: str | Path,
    translation_csv: str | Path,
    output_locres: str | Path,
) -> BackendCommand:
    if backend != "UnrealLocres":
        raise UnsupportedBackendError(
            f"Locres backend {backend!r} is not validated yet; use UnrealLocres"
        )
    return BackendCommand(
        backend=backend,
        executable=executable,
        arguments=(
            "import",
            "-f",
            "csv",
            str(source_locres),
            str(translation_csv),
            "-o",
            str(output_locres),
        ),
    )


def build_pak_pack_command(
    backend: str,
    executable: str,
    pak_output: str | Path,
    response_file: str | Path,
) -> BackendCommand:
    if backend != "UnrealPak":
        raise UnsupportedBackendError(
            f"Pak backend {backend!r} is not validated yet; use UnrealPak"
        )
    return BackendCommand(
        backend=backend,
        executable=executable,
        arguments=(str(pak_output), f"-create={response_file}"),
    )


def build_repak_pack_command(
    executable: str,
    input_directory: str | Path,
    pak_output: str | Path,
    mount_point: str = "../../../",
    version: str = "V11",
) -> BackendCommand:
    return BackendCommand(
        backend="repak",
        executable=executable,
        arguments=(
            "pack",
            str(input_directory),
            str(pak_output),
            "-m",
            mount_point,
            "--version",
            version,
        ),
    )
