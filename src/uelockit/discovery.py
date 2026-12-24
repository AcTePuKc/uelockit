from __future__ import annotations

from pathlib import Path


def detect_package_mode(game_paks_dir: str | Path | None) -> str:
    """Choose a packaging mode from a game's existing Paks directory.

    This is intentionally a heuristic. Explicit ``Loose``, ``Pak``, or
    ``IOStore`` configuration should take precedence when the game is known.
    """

    if not game_paks_dir:
        raise ValueError("PackageMode Auto requires --game-paks-dir")
    paks_dir = Path(game_paks_dir)
    if not paks_dir.is_dir():
        raise FileNotFoundError(f"Game Paks directory not found: {paks_dir}")
    has_utoc = any(paks_dir.glob("*.utoc"))
    has_ucas = any(paks_dir.glob("*.ucas"))
    return "IOStore" if has_utoc and has_ucas else "Pak"
