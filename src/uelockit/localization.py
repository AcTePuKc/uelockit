from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict


class SourceUpdateDiff(TypedDict):
    added: list[str]
    removed: list[str]
    changed: list[str]


def load_json_rows(path: str | Path) -> list[dict[str, str]]:
    source = Path(path)
    data = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"JSON must contain a list of rows: {source}")
    rows: list[dict[str, str]] = []
    for index, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"JSON row {index} is not an object: {source}")
        missing = [field for field in ("key", "source", "target") if field not in item]
        if missing:
            raise ValueError(f"JSON row {index} is missing fields {missing}: {source}")
        rows.append({field: str(item[field]) for field in ("key", "source", "target")})
    return rows


def save_json_rows(path: str | Path, rows: list[dict[str, str]]) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def row_status(row: dict[str, str]) -> str:
    target = row.get("target", "").strip()
    source = row.get("source", "").strip()
    if not target:
        return "empty"
    if target == source:
        return "unchanged"
    return "translated"


def load_flat_source_rows(path: str | Path) -> dict[str, str]:
    source = Path(path)
    data = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Source Game.json must contain a namespace dictionary: {source}")

    flat: dict[str, str] = {}
    for namespace, payload in data.items():
        if not isinstance(payload, dict):
            continue
        for key, value in payload.items():
            flat[f"{namespace}/{key}"] = "" if value is None else str(value)
    return flat


def compare_source_update(rows: list[dict[str, str]], source_map: dict[str, str]) -> SourceUpdateDiff:
    working_map = {row["key"]: row for row in rows}
    working_keys = set(working_map)
    source_keys = set(source_map)
    return {
        "added": sorted(source_keys - working_keys),
        "removed": sorted(working_keys - source_keys),
        "changed": sorted(
            key for key in (working_keys & source_keys)
            if working_map[key].get("source", "") != source_map[key]
        ),
    }
