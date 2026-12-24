from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote


LINK_PATTERN = re.compile(r"(?<!!)\[[^\]]+\]\(([^)\s]+)(?:\s+[^)]*)?\)")


def find_broken_links(root: Path) -> list[str]:
    broken: list[str] = []
    markdown_files = [root / "README.md", *sorted((root / "docs").rglob("*.md"))]
    for markdown_file in markdown_files:
        text = markdown_file.read_text(encoding="utf-8")
        for raw_target in LINK_PATTERN.findall(text):
            target = raw_target.strip("<>")
            if not target or target.startswith(("http://", "https://", "mailto:", "{{")):
                continue
            target_path = unquote(target.split("#", 1)[0])
            if not target_path:
                continue
            resolved = (markdown_file.parent / target_path).resolve()
            if not resolved.exists():
                broken.append(f"{markdown_file.relative_to(root)} -> {target}")
    return broken


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    broken = find_broken_links(root)
    if broken:
        print("Broken documentation links:")
        print("\n".join(f"- {item}" for item in broken))
        return 1
    print("Documentation links are valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
