# Live Market Verification Report — Blender SceneLint & GameExport Guard (`blender-scenelint-guard`)

- **Verification Date:** 2026-12-08 (Cycle 43 — Autonomous Discovery)
- **Domain:** `blender-extensions-superhive` (Official Blender Extensions Platform + Superhive Market)
- **Primary Live Sources Verified via Built-in Browser:**
  1. `https://extensions.blender.org/add-ons/` — Only **1,267 total Add-ons** listed in Blender's built-in "Get Extensions" repository (low supply competition), yet top utility tools achieve massive organic installs: `Ucupaint` (**343K**), `Mio3 UV` (**332K**), `Node Arrange` (**263K**), `Texel Density Checker` (**117K**), `ND` (**116K**), `Quick Groups` (**41K**).
  2. `https://superhivemarket.com/` (formerly Blender Market) — **76,110 products**, **$54M+ cumulative creator payouts**. Live "New & Rising" and "Top Selling This Week" utility add-ons validate the **$17–$20 one-time price sweet spot**: `AI Texturing` ($20), `Image to 3D` ($20), `Smart Remesh` ($17), `Auto Unwrap` ($18–$85), `Materialify Pro` ($0–$9.90).
  3. Screened Alternatives:
     - `app.opire.dev`: `agent402-dev/agent402-toolkit` $100 bounty issue #2 was already merged earlier in the day (`gh api` verified).
     - `hanzo.ai/bounty`: 137 open GitHub issues, but rewards are Hanzo AI Credits ($20–$500 credits) rather than cash.

## Market Gap & Product Strategy
3D artists exporting Blender assets to **Unreal Engine 5, Unity, Godot, glTF/WebGL, and Fab.com** repeatedly hit preventable QA rejections: unapplied/negative scale, N-gon faces, missing UV channels, default `Cube.001` names, non-power-of-two textures, empty material slots, and exceeded triangle budgets.

**SceneLint & GameExport Guard** solves this with a **pure-Python Blender 4.2+ / 5.0 Extension** (`blender_manifest.toml`) featuring:
- **8 Deterministic Preflight Rules** across 4 target profiles (`UE5`, `Unity`, `Godot`, `WebGL/Mobile`).
- **1-Click Safe Auto-Fix** inside Blender's 3D View N-Panel (applies scale, removes empty material slots, normalizes `SM_` / clean snake_case names).
- **Zero External Dependencies:** Pure Python stdlib core (`core_linter.py`) decoupled from `bpy` for headless CI audits and 100% automated unit testing.

## Monetization Plan (Zero Upfront Cost)
- **Free Open-Core (GPLv3 on `extensions.blender.org` + GitHub Release `.zip`):** Built-in organic funnel inside Blender's "Get Extensions" UI with all 8 preflight checks + safe auto-fix.
- **Pro Pack ($19 one-time on Superhive / Gumroad):** Studio custom rule JSON profiles, batch multi-collection FBX/glTF export pipeline, and headless CI JSON/CSV compliance reporting.
- **Cycle 44 Live Shipping Plan:** Package Blender Extension `.zip`, publish `OnTechnologyCo/blender-scenelint-guard` + Release `v1.0.0` + interactive GitHub Pages 3D Scene Preflight Playground (`innerHTML` = 0).
