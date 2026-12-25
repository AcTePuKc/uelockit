# UELocKit

`UELocKit` is a small Unreal Engine localization modding toolkit for workflows based on existing game strings.

Current version: `0.2.0` — see [CHANGELOG.md](./CHANGELOG.md).

It is built around a few practical goals:
- edit translations in a safe working format
- rebuild translated `.locres` files
- generate `.locmeta`
- package localization mods for Unreal games that use `.pak` and optionally IO Store
- document the process without redistributing original game files or third-party binaries

## Prerequisites

Before using `UELocKit`, make sure you have:
- Python `3.10` or newer
- PowerShell
- `UnrealLocres`
- `UnrealPak`
- `retoc` for IO Store games

See:
- [docs/tools.md](./docs/tools.md)

## Platform support

UELocKit's Python code and desktop UI are intended to be portable, but the complete packaging workflow is currently tested on Windows only. `retoc` publishes Linux and macOS binaries, while the UnrealLocres and UnrealPak tools used by this workflow are currently supplied and validated here as Windows tools. Linux/macOS users may run the UI, but native end-to-end builds are not supported until those two dependencies are validated on those platforms.

## Scope

`UELocKit` is for translating existing localization keys that already exist in a game.

It is not a general framework for inventing brand-new localization keys and assuming every Unreal game will display them.

## License

- [MIT License](./LICENSE)

## Repository structure

- [build-locres.ps1](./build-locres.ps1)
- [tools/build-standalone-locmod.ps1](./tools/build-standalone-locmod.ps1)
- [tools/init_workspace.py](./tools/init_workspace.py)
- [tools/translation_io.py](./tools/translation_io.py)
- [tools/check_translation.py](./tools/check_translation.py)
- [tools/check_source_update.py](./tools/check_source_update.py)
- [config/UELocKit.sample.config.psd1](./config/UELocKit.sample.config.psd1)
- [docs/overview.md](./docs/overview.md)
- [docs/quickstart.md](./docs/quickstart.md)
- [docs/index.md](./docs/index.md)
- [docs/workflow.md](./docs/workflow.md)
- [docs/tools.md](./docs/tools.md)
- [docs/iostore-packaging.md](./docs/iostore-packaging.md)
- [docs/release-checklist.md](./docs/release-checklist.md)
- [docs/docs-localization-plan.md](./docs/docs-localization-plan.md)

## What you bring

UELocKit provides scripts and documentation; you provide:

- your own extracted game localization files
- local copies of `UnrealLocres`, `UnrealPak`, and, when needed, `retoc`
- Python `3.10` or newer for the helper scripts

## Start here

For a guided first run, preview the generated command before executing it:

```powershell
python .\tools\interactive_build.py --dry-run
```

Then:

1. Read [docs/tools.md](./docs/tools.md)
2. Read [docs/quickstart.md](./docs/quickstart.md)
3. Copy [config/UELocKit.sample.config.psd1](./config/UELocKit.sample.config.psd1) to `config/UELocKit.config.psd1`
4. Put your extracted source files in `source/`
5. Point the config at your files and tools
6. Choose one workflow:
   - start from scratch and generate empty working files
   - continue from an existing translation and convert or refresh it into the working format
7. Edit the working JSON file
8. On game updates, compare a new `source/Game.<lang>.json` against your existing working file
9. Build and test

For a normal pak build, use `-PackageMode Pak`; use `-PackageMode IOStore` only when the game requires `.utoc` and `.ucas`, or `-PackageMode Loose` to stage files without packaging.

For games with several localization targets, use the batch mode documented in [Tools](./docs/tools.md#batch-multi-target-builds) to create one package with all target paths.

For a guided build, run `python .\tools\interactive_build.py`; use `--package-mode Auto` only when you want the tool to inspect a game's Paks directory.

For the packaging decision, see [IO Store Packaging](./docs/iostore-packaging.md). In brief: replacing an existing language often needs only the matching `.locres` in a loose folder or `.pak`; adding a new culture may also require `.locmeta`; `.utoc` and `.ucas` are only needed when the target game actually uses IO Store. Put a working `.pak` in the game's `Content/Paks/~mods` folder when that game's mod loader uses `~mods`, and follow the game's/community's signature-bypass requirements if signed pak validation blocks it.
