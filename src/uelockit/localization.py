from __future__ import annotations

import json
from pathlib import Path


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
