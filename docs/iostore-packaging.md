---
layout: page
title: IO Store Packaging
permalink: /iostore-packaging/
---

<nav class="doc-nav">
  <a href="{{ '/' | relative_url }}">EN</a>
  <a href="{{ '/i18n/bg/' | relative_url }}">BG</a>
  <a href="{{ '/quickstart/' | relative_url }}">Quickstart</a>
  <a href="{{ '/workflow/' | relative_url }}">Workflow</a>
  <a href="{{ '/tools/' | relative_url }}">Tools</a>
</nav>

# IO Store Packaging

Some Unreal Engine games expect localization content inside IO Store packaging rather than as loose files alone.

`UELocKit` supports that pattern by building:
- a translated `.locres`
- a generated `.locmeta`
- a `.pak`
- converted `.utoc` and `.ucas`

## Packaging matrix

There are two separate decisions: whether the culture already exists in the game, and whether the game reads loose/`.pak` content or IO Store content.

| Situation | Localization files | Packaging | Usually needed |
| --- | --- | --- | --- |
| Replace an existing language | Reuse the game's existing culture folder and replace its `.locres` | Loose files or a normal `.pak` | `.locres`; `.locmeta` only if the game needs it |
| Add a new culture | Add a new culture folder and register its culture | Loose files or a normal `.pak` | `.locres` and usually `.locmeta` |
| Any of the above on an IO Store game | Same localization layout | Convert the `.pak` to IO Store | `.utoc` and `.ucas` via `retoc` |

These are starting points, not universal Unreal rules. Some games require `.locmeta` even when replacing an existing culture, while others accept a loose folder or `.pak` without it. Likewise, do not create or deploy `.utoc`/`.ucas` merely because the build script can create them: use IO Store conversion only when the target game actually loads that content through IO Store.

Some games do not discover newly added cultures at runtime, even when the new culture is present in `.locmeta`. For example, Dispatch does not expose the added `bg` culture in its language dropdown; its practical localization workflow must override the existing `ru` culture instead. Treat a culture-test pak as diagnostic evidence, not proof that the game supports selectable new cultures.

UnrealPak chooses a common mount root from the response-file entries. For a single-target pak, keeping `.locmeta` gives the packer an anchor alongside the culture file. If a game does not use `.locmeta`, package multiple localization targets together or verify the pak listing with `UnrealPak -List`; the expected path must still resolve to `Content/Localization/<target>/<culture>/<target>.locres`.

`build-standalone-locmod.ps1` defaults to `Pak`. Select `IOStore` when the target requires `.utoc` and `.ucas`; select `Loose` when you only need the staged localization folder. This prevents a normal pak workflow from requiring `retoc` or producing unnecessary IO Store files.

## Current flow

1. Build `Game.locres`
2. Generate `Game.locmeta` when the target game needs it
3. Stage both files into the expected Unreal localization folder layout
4. Create a `.pak` with `UnrealPak.exe`
5. Convert the `.pak` to `.utoc` and `.ucas` with `retoc` only for an IO Store target
6. Optionally deploy the results to the game `Paks` directory

For a mod pak, the game's mod-loader convention commonly uses `Content/Paks/~mods`; verify the exact location and package naming for the target title. If the game enforces pak signatures, a correctly built package may still be ignored until the game's supported signature-bypass or mod-loading setup is enabled. UELocKit does not provide that bypass.

## Important limitation

Packaging rules are not universal across every Unreal title.

The pattern is reusable, but each game may differ in:
- naming conventions
- package priority
- mount paths
- required culture codes
- whether IO Store conversion is needed at all

<nav class="doc-nav">
  <a href="{{ '/tools/' | relative_url }}">Previous: Tools</a>
  <a href="{{ '/i18n/bg/' | relative_url }}">Open Bulgarian version</a>
  <a href="https://github.com/AcTePuKc/uelockit">GitHub Repo</a>
  <a href="{{ '/' | relative_url }}">Back to Home</a>
</nav>
