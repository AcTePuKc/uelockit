from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class ProjectSettings:
    workspace_root: str = "."
    game_name: str = "MyUnrealGame"
    targets: list[str] = field(default_factory=lambda: ["Game"])
    translation_format: str = "json"
    culture_folder: str = "bg"
    culture_code: str = "bg-BG"
    translation_culture: str = "bg"
    package_name: str = "MyUnrealGame-LocMod_P"
    package_mode: str = "Pak"
    source_pattern: str = "source/{target}.en.locres"
    translation_pattern: str = "working/{target}.{translation_culture}.json"
    output_pattern: str = "output/{target}.{culture_folder}.locres"
    output_dir: str = "pak-output"
    staging_dir: str = "pak-staging"
    game_paks_dir: str = ""
    unreal_locres: str = ""
    unreal_pak: str = ""
    retoc: str = ""

    def validate(self, require_tools: bool = False) -> list[str]:
        errors: list[str] = []
        if not self.workspace_root.strip():
            errors.append("Workspace root is required")
        if not self.game_name.strip():
            errors.append("Game name is required")
        if not self.targets or any(not target.strip() for target in self.targets):
            errors.append("At least one localization target is required")
        if self.package_mode not in {"Auto", "Loose", "Pak", "IOStore"}:
            errors.append("Package mode must be Auto, Loose, Pak, or IOStore")
        if self.translation_format not in {"json", "csv"}:
            errors.append("Translation format must be json or csv")
        if not self.culture_folder.strip() or not self.culture_code.strip():
            errors.append("Package culture folder and code are required")
        if require_tools:
            if not self.unreal_locres.strip():
                errors.append("UnrealLocres path is required for the desktop app")
            if self.package_mode in {"Auto", "Pak", "IOStore"} and not self.unreal_pak.strip():
                errors.append("UnrealPak path is required for this packaging mode")
            if self.package_mode in {"Auto", "IOStore"} and not self.retoc.strip():
                errors.append("retoc path is required for this packaging mode")
        return errors

    def to_dict(self) -> dict[str, object]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "ProjectSettings":
        fields = {field_name for field_name in cls.__dataclass_fields__}
        values = {key: value for key, value in data.items() if key in fields}
        if "targets" in values and isinstance(values["targets"], str):
            values["targets"] = [item.strip() for item in values["targets"].split(",") if item.strip()]
        return cls(**values)

    def save(self, path: str | Path) -> None:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "ProjectSettings":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Project file must contain a JSON object")
        return cls.from_dict(data)
