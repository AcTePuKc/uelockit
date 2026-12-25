---
layout: page
title: Tools
permalink: /tools/
---

<nav class="doc-nav">
  <a href="{{ '/' | relative_url }}">EN</a>
  <a href="{{ '/i18n/bg/tools/' | relative_url }}">BG</a>
  <a href="{{ '/quickstart/' | relative_url }}">Quickstart</a>
  <a href="{{ '/workflow/' | relative_url }}">Workflow</a>
  <a href="{{ '/iostore-packaging/' | relative_url }}">Packaging</a>
</nav>

# Tools

`UELocKit` uses a bring-your-own-tools model.

## Platform support

The UELocKit Python package and optional PySide6 desktop UI are designed to be
portable. The complete external-tool workflow is currently Windows-tested only.

- `retoc` has upstream release binaries for Windows, Linux, Intel macOS, and
  Apple Silicon macOS.
- `UnrealLocres` is currently distributed upstream as `UnrealLocres.exe` and
  has not been validated by this project as a native Linux/macOS tool.
- `UnrealPak` is an Unreal Engine tool commonly supplied as a Windows binary;
  this project has not validated a native Linux/macOS UnrealPak workflow.

Do not assume that a cross-platform UELocKit UI means that every build mode is
cross-platform. Until UnrealLocres and UnrealPak alternatives are tested, treat
Linux/macOS support as experimental and use the CLI/UI only for inspection or
non-building parts of the workflow.

The toolkit provides scripts and documentation. The user provides local copies of the external tools.

For a normal user, the simplest mental model should be:
- place the required source file in the expected folder
- make the external tools discoverable
- run the init script
- translate
- run the build scripts

## Upstream links

- `FModel`
  GitHub: [4sval/FModel](https://github.com/4sval/FModel)
  Releases: [FModel Releases](https://github.com/4sval/FModel/releases)
- `retoc`
  GitHub: [trumank/retoc](https://github.com/trumank/retoc/)
- `UnrealPak`
  Comes with Unreal Engine.
  Reference overview: [UnrealPak overview](https://unrealpak.com/)

## What to use, and when

### FModel

Use FModel when you want to:
- inspect game assets visually
- browse localization-related assets
- export contextual JSON or text views when available

FModel is mainly useful for discovery and context, not for rebuilding `.locres`.

### retoc

Use `retoc` when you want to:
- inspect or work with IO Store-based Unreal game content
- convert packaging outputs when the game expects `.utoc` and `.ucas`

In this toolkit, `retoc` is only required for the `IOStore` packaging mode. A normal `Pak` build does not need it.

### UnrealLocres and UnrealPak

These are the two external tools that currently make the supported end-to-end
workflow Windows-first. UELocKit lets users browse to their paths rather than
bundling them, and does not claim native Linux/macOS support for them yet.

### Packaging modes

The standalone builders support three modes:

- `Loose`: stage the localization folder without creating a package
- `Pak`: create a normal `.pak` with `UnrealPak`
- `IOStore`: create a `.pak`, then convert it to `.utoc` and `.ucas` with `retoc`

Deployment is opt-in. Add `-DeployToGame $true` only after checking the target game's paths and packaging requirements.

### Batch multi-target builds

Use `--targets` when one pak must contain several localization targets. The default patterns expect files such as `source/101.en.locres` and `working/101.bg.json`:

```powershell
python .\tools\build_locmod.py `
  --targets 101 102 Shared `
  --translation-format json `
  --culture-folder ru `
  --culture-code ru-RU `
  --translation-culture bg `
  --package-name Dispatch_BG_P `
  --game-name Dispatch `
  --package-mode Pak `
  --unreal-locres .\tools\UnrealLocres.exe `
  --unreal-pak .\tools\UnrealPak.exe
```

Customize the input/output naming with `--source-pattern`, `--translation-pattern`, and `--output-pattern`. Available placeholders are `{target}`, `{culture_folder}`, and `{translation_culture}`. Batch mode creates one package and one response file, preserving each target's mount path.

### Auto-detection and interactive builds

Use `--package-mode Auto` with `--game-paks-dir` to inspect the target game's Paks directory. UELocKit selects `IOStore` only when it finds both `.utoc` and `.ucas`; otherwise it selects `Pak`. Explicit `Loose`, `Pak`, or `IOStore` remains preferable when you know the game's requirements.

For a guided terminal workflow, run:

```powershell
python .\tools\interactive_build.py
```

Use `--dry-run` to review the generated command without running it.

Validate a local config before building:

```powershell
& .\tools\validate_config.ps1 -ConfigPath .\config\UELocKit.config.psd1
```

Add `-CheckToolPaths` when you want the validator to confirm the external binaries too.

### UnrealLocres

Use `UnrealLocres` when you want to:
- export or import `.locres`
- rebuild a translated `.locres` from CSV

This is the key tool for the actual localization data round-trip.

### UnrealPak

Use `UnrealPak.exe` when you want to:
- create the `.pak` that will contain the translated localization files

### Python

Use Python when you want to:
- initialize a translation workspace from a source `.locres`
- convert JSON to CSV
- convert CSV to JSON
- validate translation working files
- run lightweight helper scripts

Recommended version:
- Python `3.10` or newer

Practical requirement:
- `python` should be available from a terminal or PowerShell session

The toolkit does not install Python for the user.

Users should install Python themselves if it is not already available on their machine.

### PowerShell

Use PowerShell when you want to:
- orchestrate the full build
- stage files into the right Unreal folder structure
- generate `.locmeta`
- call the external tools in sequence

### Python build entrypoint

Use the Python build entrypoint when you want:
- a less Windows-specific orchestration layer
- a script that is easier to adapt for CI or automation
- a build flow that is not tied only to PowerShell

Current script:
- [build_locmod.py](https://github.com/AcTePuKc/uelockit/blob/main/tools/build_locmod.py)

## Tool discovery

The scripts look for tools in this order:

1. Explicit parameter
2. Environment variable
3. Local workspace convention

## Environment variables

- `UNREALLOCRES_EXE`
- `UNREALPAK_EXE`
- `RETOC_EXE`

## Config file

Sample config:
- [UELocKit.sample.config.psd1](https://github.com/AcTePuKc/uelockit/blob/main/config/UELocKit.sample.config.psd1)

Recommended local pattern:
- copy it to `config/UELocKit.config.psd1`
- keep the real config file out of version control

## Recommended public-repo policy

- document upstream tools
- link to upstream projects
- do not bundle the binaries unless you explicitly choose to vendor them later

## What the toolkit does for the user

If the user provides:
- a source `.locres`
- local tool installations
- a valid config or command-line paths

then the toolkit can:
- generate the initial working translation files
- rebuild a translated `.locres`
- generate `.locmeta`
- build `.pak`
- convert or package `.utoc` and `.ucas`

Preferred translation editing target:
- the generated JSON working file

Compatibility target:
- the generated CSV working file

What it does not provide:
- the original extracted game files
- the external binaries
- game-specific reverse engineering beyond this workflow

<nav class="doc-nav">
  <a href="{{ '/i18n/bg/tools/' | relative_url }}">Read this page in Bulgarian</a>
  <a href="{{ '/workflow/' | relative_url }}">Previous: Workflow</a>
  <a href="{{ '/iostore-packaging/' | relative_url }}">Next: Packaging</a>
  <a href="https://github.com/AcTePuKc/uelockit">GitHub Repo</a>
</nav>
