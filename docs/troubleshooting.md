---
layout: page
title: Troubleshooting
permalink: /troubleshooting/
---

<nav class="doc-nav">
  <a href="{{ '/' | relative_url }}">EN</a>
  <a href="{{ '/quickstart/' | relative_url }}">Quickstart</a>
  <a href="{{ '/tools/' | relative_url }}">Tools</a>
  <a href="{{ '/iostore-packaging/' | relative_url }}">Packaging</a>
</nav>

# Troubleshooting

## The build says a tool is missing

Run the config validator first:

```powershell
& .\tools\validate_config.ps1 -ConfigPath .\config\UELocKit.config.psd1
```

Use `-CheckToolPaths` to verify configured or environment-variable tool paths. `retoc` is only required for `PackageMode IOStore`.

## The game ignores a valid `.pak`

Check these in order:

1. Confirm the mount path inside the package is `Content/Localization/<target>/...` for the target game.
2. Put the package in the game's actual mod directory; `Content/Paks/~mods` is common but not universal.
3. Check the package filename and load-order convention used by that game.
4. Test with `PackageMode Pak` before converting to IO Store.
5. Check whether the game enforces pak signatures. A valid package can still be ignored until the game's supported mod-loading or signature-bypass setup is enabled.

UELocKit does not bypass signatures or determine a game's proprietary load order.

## Do I need `.locmeta`?

When replacing an existing culture, the game's existing localization metadata may be sufficient. When adding a new culture, `.locmeta` is usually needed to register it. Some games require it in both cases; test the target game rather than assuming.

## Do I need IO Store files?

Use `PackageMode IOStore` only when the game loads the relevant content through IO Store. Otherwise use `Pak` or `Loose`. Creating `.utoc` and `.ucas` files does not make a non-IO-Store game use them.

## The new culture does not appear in the language menu

Some games read only a fixed culture list or expose only cultures compiled into their UI. A `.locmeta` entry alone may not make a new culture selectable. Test with the game's culture launch option if it has one; if the culture still does not appear, use an existing-culture override such as Dispatch's working `ru` override and document that game-specific constraint.

## The translation does not appear

- Confirm `CultureFolder` matches the folder the game requests.
- Confirm `CultureCode` is the full Unreal culture code used by the target game.
- Keep localization keys unchanged.
- Check that placeholders and line breaks were preserved.
- Make sure the translation target is an existing key; UELocKit is not a general new-key injection framework.

## A game update changed the source strings

Extract the new source JSON and compare it with the working translation:

```powershell
python .\tools\check_source_update.py `
  --working .\working\Game.bg.json `
  --source-json .\source\Game.en.json
```

Review added, removed, and changed keys before rebuilding.
