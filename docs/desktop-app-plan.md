# UELocKit Desktop App Plan

Status: planning on `feature/desktop-app`.

The desktop app should make the existing UELocKit workflow approachable for translators without replacing the CLI or hiding the underlying files and commands.

## Goals

- Let a translator select a game/workspace folder through native dialogs.
- Detect or configure localization targets, cultures, and external tools.
- Show the selected packaging mode and let the user override it explicitly.
- Edit working translation rows with search, filtering, and untranslated-status indicators.
- Preview source-update differences before changing a working translation.
- Show the exact build command and support a safe dry run before execution.
- Keep the existing CLI usable independently of the GUI.

## Non-goals for the first app version

- Automatic reverse engineering of encrypted or proprietary game files.
- Automatic signature bypass or game-specific mod-loader configuration.
- A built-in replacement for FModel, UnrealPak, UnrealLocres, or retoc.
- Cloud synchronization or account-based translation storage.
- Automatic deployment into a game directory without explicit confirmation.
- Spreadsheet/cloud export in the first MVP.

## Branch and release strategy

- Keep `main` as the stable CLI line.
- Develop the app on `feature/desktop-app` through small reviewable commits.
- Do not make PySide6 a required dependency for CLI users or CI jobs.
- Merge only the reusable core refactor first if it has no GUI dependency.
- Publish the first app as a separate beta milestone, tentatively `v0.3.0-beta`.
- Do not replace the existing scripts with an executable-only distribution.

## Proposed architecture

Move reusable logic into an importable package while preserving script compatibility:

```text
src/uelockit/
├── models.py          # project, target, culture, and build settings
├── config.py          # config loading and validation
├── discovery.py       # tool and packaging-mode discovery
├── localization.py    # JSON/CSV rows and source-update operations
├── packaging.py       # loose, pak, IO Store, and batch builds
└── commands.py        # command plans and subprocess execution

tools/
├── build_locmod.py        # thin CLI wrapper
├── interactive_build.py   # thin prompt wrapper
└── ...

app/
├── main.py
├── project_setup.py
├── translation_grid.py
├── update_diff.py
└── build_panel.py
```

The GUI should call package functions and command-plan objects directly. It should not parse terminal output to determine success.

## MVP screens

### 1. Project setup

- Choose workspace/game folder.
- Choose source and working folders.
- Select one or more localization targets.
- Select package culture folder and full culture code.
- Select translation filename culture when it differs from the package culture.
- Locate `UnrealLocres`, `UnrealPak`, and optional `retoc`.
- Display `Loose`, `Pak`, `IOStore`, or `Auto` packaging mode.
- Require explicit confirmation before deployment.

### 2. Translation grid

Columns:

- key
- source text
- target text
- status: empty, unchanged, translated, or changed-source

Required interactions:

- search across key/source/target
- filter untranslated rows
- edit target text
- preserve multiline text and placeholders
- save JSON and optionally CSV

### 3. Update diff

- Select a newly extracted source JSON.
- Show added, removed, and changed-source keys.
- Let the user export the report.
- Do not automatically rewrite translations in the MVP.

### 4. Build and preview

- Show a generated command/build plan.
- Provide dry run first.
- Build locres and package outputs.
- Display output paths and the packaged mount paths.
- Make deployment a separate, explicit action.

## Packaging behavior

- Batch targets should be the default internal model, even when there is only one target.
- `Auto` may inspect a Paks directory, but it must be presented as a heuristic.
- Explicit `Loose`, `Pak`, and `IOStore` choices always override detection.
- The app must warn when a single-target package could collapse its UnrealPak mount root.
- New-culture tests must clearly distinguish metadata registration from actual in-game culture discovery.

## Dependencies and distribution

- Keep the core package standard-library-first where practical.
- Add PySide6 as an optional GUI dependency.
- Use `uv sync --extra gui` for the documented development setup and keep `uv.lock` committed on the app branch.
- Keep the first beta source-first; do not require a compiled executable distribution.
- Revisit platform-specific packaging only after the external toolchain has been validated on each target OS.
- Do not bundle proprietary game files or third-party Unreal binaries.
- Document Qt/PySide6 licensing and third-party notices before distributing an app build.

## Test plan

### Core tests

- Existing CLI unit tests remain green without PySide6 installed.
- Project/config loading and validation.
- Single-target and batch builds.
- Mount-path generation.
- Auto-detection with pak-only, IO Store, and ambiguous directories.
- Source-update diff behavior.

### GUI tests

- Project setup state validation.
- Translation filtering and editing.
- Dry-run command generation.
- Build error display without losing unsaved edits.
- No deployment without explicit confirmation.

### Integration tests

- Use synthetic tools for CI.
- Use a real non-proprietary test workspace where available.
- Keep real game-specific tests outside the default test suite when they require local binaries or installations.

### Cross-platform backend validation

- Treat the current UnrealLocres + UnrealPak workflow as Windows-tested only.
- Run backend contract tests on GitHub-hosted Windows, Linux, and macOS runners.
- Use synthetic `.locres`, `.locmeta`, and `.pak` fixtures so Linux/macOS tests do not require proprietary game files.
- Test PyLocres, locres-rs, repak, rust-u4pak, and retoc independently before exposing them as selectable GUI backends.
- Keep local Windows tests focused on command construction, path handling, and real-game smoke tests.
- Do not claim native platform support until an alternative backend passes CI and produces output validated in a real game where possible.

## Milestones

1. Extract reusable core modules without changing CLI behavior.
2. Add project/config model and discovery APIs.
3. Build the setup screen and dry-run panel.
4. Add translation grid with JSON round-trip tests.
5. Add source-update diff view.
6. Add real build/deployment confirmation flow.
7. Add backend adapters and cross-platform CI validation.
8. Validate the external toolchain on additional platforms before promising native builds.
9. Release a small `v0.3.0-beta` and collect feedback from real translators.

## Known risks

- PySide6 increases installation and distribution size.
- Unsigned Windows executables may trigger SmartScreen warnings.
- Unreal games differ in culture discovery, mount paths, encryption, and signature rules.
- A GUI can make destructive deployment feel too easy; deployment must remain opt-in and visible.
- Refactoring the current scripts could accidentally break established game-specific workflows, so each step needs CLI regression coverage.
