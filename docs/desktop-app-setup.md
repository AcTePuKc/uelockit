# Desktop App Development Setup

The desktop app is developed on `feature/desktop-app` and keeps the CLI dependencies optional.

Install the GUI dependencies with `uv`:

```powershell
uv sync --extra gui
```

Run the setup window with:

```powershell
uv run python .\app\main.py
```

Run the headless test suite with:

```powershell
uv run python -m unittest discover -s tests -v
```

PySide6 is intentionally an optional dependency. CLI users can continue using the repository without installing the desktop GUI stack.
