# Changelog

## 0.2.0 - 2026-12-24

- Added batch multi-target packaging with configurable source, translation, and output patterns.
- Added `Auto` packaging-mode detection and an interactive terminal build wizard.

## 0.1.1 - 2026-12-24

### Added

- Explicit `Loose`, `Pak`, and `IOStore` packaging modes.
- Optional `.locmeta` generation for game-specific packaging workflows.
- Configuration validation with `tools/validate_config.ps1`.
- Unit tests, PowerShell parsing checks, documentation-link checks, and GitHub Actions CI.
- Packaging troubleshooting guidance and an explicit culture-discovery limitation note.

### Fixed

- Target-specific localization mount paths now use `LocalizationTargetName` instead of assuming `Game`.
- Python staging now matches the PowerShell package layout and preserves UnrealPak mount paths.
- Generated `.locmeta` files now reference the actual localization target.
- Deployment defaults to disabled for safer first builds.
- GitHub Pages navigation paths now match the `docs/` build source.

### Documentation

- Added packaging guidance for replacing an existing culture versus adding a new one.
- Documented `~mods`, signature validation, IO Store requirements, and fixed-culture games such as Dispatch.
- Added JSON examples, expected folder layouts, and Bulgarian documentation updates.

## 0.1.0 - Initial release

- Introduced the UELocKit workflow for translating existing Unreal localization keys.
- Added workspace initialization, JSON/CSV conversion, source-update comparison, and translation validation helpers.
- Added `.locres` rebuilding and standalone `.pak`/IO Store packaging scripts.
- Added sample configuration, quickstart documentation, and the Subnautica 2 helper example.
