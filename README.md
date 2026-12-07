# SceneLint & GameExport Guard (`blender-scenelint-guard`)

**Zero-dependency Blender 4.2+ / 5.0 Extension** for preflight QA linting and safe auto-fixing before exporting 3D scenes to **Unreal Engine 5, Unity, Godot, WebGL, or Fab.com**.

- **Live Interactive Web Playground:** https://ontechnologyco.github.io/blender-scenelint-guard/
- **Blender Extension Manifest:** [`addon/blender_manifest.toml`](./addon/blender_manifest.toml)

## 8 Deterministic Preflight Checks
1. **Negative Scale (`NEGATIVE_SCALE`):** Flags negative scale axes that invert mesh normals.
2. **Unapplied Scale (`UNAPPLIED_SCALE`):** Detects non-unit scale before export.
3. **N-Gon Faces (`NGON_FACES`):** Counts polygons with >4 vertices that break engine triangulation.
4. **Missing UV Map (`MISSING_UV_MAP`):** Catches meshes with 0 UV layers.
5. **Naming Hygiene (`NAMING_HYGIENE` / `MISSING_ENGINE_PREFIX`):** Flags `Cube.001`, non-ASCII/space characters, and missing `SM_` UE5 prefixes.
6. **Polycount Budget (`POLYCOUNT_BUDGET`):** Enforces engine-specific triangle ceilings (`UE5`: 100k, `Unity`/`Godot`: 65,535, `WebGL`: 25k).
7. **Empty Material Slots (`EMPTY_MATERIAL_SLOT`):** Detects unused empty material slots.
8. **Non-Power-of-Two Textures (`NON_POT_TEXTURE`):** Flags textures whose dimensions break GPU mipmaps and BC7 compression.

## Installation (Blender 4.2+ / 5.0)
1. Download `scenelint-gameexport-guard-1.0.0.zip` from [Releases](https://github.com/OnTechnologyCo/blender-scenelint-guard/releases/latest).
2. In Blender: `Edit > Preferences > Get Extensions > Install from Disk...` and select the `.zip`.
3. Open **3D View > Sidebar (`N`) > SceneLint**, select your target engine, and click **Run Export Preflight**.

## Run Automated Tests (No Blender Required)
```bash
python -m unittest -v test_linter.py
```

## Editions
- **Free Open-Core (GPL-3.0-or-later):** All 8 preflight rules, 4 engine profiles, safe auto-fix (naming + empty material slots), and Markdown report export.
- **Pro Pack ($19 one-time):** Custom studio JSON rule profiles, batch multi-collection FBX/glTF export pipeline, and headless CI JSON/CSV reports.
