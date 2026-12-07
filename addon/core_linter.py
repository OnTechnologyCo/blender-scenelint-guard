"""Pure-Python deterministic 3D scene preflight linter for Blender 4.2+/5.0.

Decoupled from `bpy` so it runs both inside Blender and in headless CI/unit tests.
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List

TARGET_PROFILES: Dict[str, Dict[str, Any]] = {
    "UE5": {
        "label": "Unreal Engine 5",
        "max_tris_per_mesh": 100_000,
        "mesh_prefix": "SM_",
        "require_pot_textures": True,
        "allow_ngons": False,
    },
    "UNITY": {
        "label": "Unity 6 / URP",
        "max_tris_per_mesh": 65_535,
        "mesh_prefix": "",
        "require_pot_textures": True,
        "allow_ngons": False,
    },
    "GODOT": {
        "label": "Godot 4 (glTF 2.0)",
        "max_tris_per_mesh": 65_535,
        "mesh_prefix": "",
        "require_pot_textures": True,
        "allow_ngons": False,
    },
    "WEBGL": {
        "label": "WebGL / Mobile glTF",
        "max_tris_per_mesh": 25_000,
        "mesh_prefix": "",
        "require_pot_textures": True,
        "allow_ngons": False,
    },
}

DEFAULT_NAME_RE = re.compile(
    r"^(?:Cube|Sphere|Plane|Cylinder|Cone|Torus|Icosphere|Circle|Grid|Monkey|Suzanne|Mesh|Object)(?:\.\d{3})?$",
    re.IGNORECASE,
)
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")


def is_power_of_two(value: int) -> bool:
    return isinstance(value, int) and value > 0 and (value & (value - 1)) == 0


def suggest_clean_name(raw_name: str, target: str = "UE5") -> str:
    profile = TARGET_PROFILES.get(target.upper(), TARGET_PROFILES["UE5"])
    prefix = profile.get("mesh_prefix", "")
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", (raw_name or "Asset").strip()).strip("_")
    cleaned = re.sub(r"_+", "_", cleaned) or "Asset"
    if prefix and not cleaned.startswith(prefix):
        cleaned = f"{prefix}{cleaned}"
    return cleaned


def lint_scene_snapshot(snapshot: Dict[str, Any], target: str = "UE5") -> Dict[str, Any]:
    """Run 8 deterministic preflight QA checks on a serialized Blender scene snapshot."""
    target_key = target.upper() if target and target.upper() in TARGET_PROFILES else "UE5"
    profile = TARGET_PROFILES[target_key]
    objects: List[Dict[str, Any]] = snapshot.get("objects", []) or []
    textures: List[Dict[str, Any]] = snapshot.get("textures", []) or []

    findings: List[Dict[str, Any]] = []
    penalty = 0

    def add_finding(rule: str, severity: str, item: str, message: str, autofix: str, weight: int) -> None:
        nonlocal penalty
        penalty += weight
        findings.append(
            {
                "rule": rule,
                "severity": severity,
                "item": item,
                "message": message,
                "autofix": autofix,
            }
        )

    for obj in objects:
        name = str(obj.get("name", "Unnamed"))
        obj_type = str(obj.get("type", "MESH")).upper()
        scale = obj.get("scale", [1.0, 1.0, 1.0])

        # 1. Negative scale (inverted normals)
        if any(float(s) < 0.0 for s in scale):
            add_finding(
                "NEGATIVE_SCALE",
                "CRITICAL",
                name,
                f'Object "{name}" has negative scale {tuple(round(float(s), 3) for s in scale)} (causes inverted normals).',
                "Apply Scale (Ctrl+A) and Recalculate Normals Outside.",
                20,
            )
        # 2. Unapplied non-uniform / non-unit scale
        elif any(not math.isclose(float(s), 1.0, abs_tol=1e-3) for s in scale):
            add_finding(
                "UNAPPLIED_SCALE",
                "HIGH",
                name,
                f'Object "{name}" has unapplied scale {tuple(round(float(s), 3) for s in scale)}.',
                "Apply Scale to (1.0, 1.0, 1.0).",
                12,
            )

        # 3. Default or non-ASCII/space object naming
        if DEFAULT_NAME_RE.match(name) or not SAFE_NAME_RE.match(name):
            suggested = suggest_clean_name(name, target_key)
            add_finding(
                "NAMING_HYGIENE",
                "MEDIUM",
                name,
                f'Object "{name}" uses default or unsafe characters for {profile["label"]}.',
                f'Rename to "{suggested}".',
                8,
            )
        elif profile["mesh_prefix"] and obj_type == "MESH" and not name.startswith(profile["mesh_prefix"]):
            suggested = suggest_clean_name(name, target_key)
            add_finding(
                "MISSING_ENGINE_PREFIX",
                "LOW",
                name,
                f'Mesh "{name}" is missing {profile["label"]} prefix "{profile["mesh_prefix"]}".',
                f'Rename to "{suggested}".',
                4,
            )

        if obj_type != "MESH":
            continue

        # 4. N-gon faces (> 4 vertices)
        ngon_count = int(obj.get("ngon_count", 0))
        if not profile["allow_ngons"] and ngon_count > 0:
            add_finding(
                "NGON_FACES",
                "HIGH",
                name,
                f'Mesh "{name}" contains {ngon_count} N-gon face(s) (>4 vertices), risking triangulation artifacts.',
                "Triangulate or convert N-gons to quads before export.",
                14,
            )

        # 5. Missing UV map
        uv_layers = int(obj.get("uv_layers", 0))
        if uv_layers <= 0:
            add_finding(
                "MISSING_UV_MAP",
                "CRITICAL",
                name,
                f'Mesh "{name}" has 0 UV layers (textures/lightmaps will fail in {profile["label"]}).',
                "Add a UVMap and run Smart UV Project or manual unwrap.",
                18,
            )

        # 6. Polycount / triangle budget
        tri_count = int(obj.get("triangle_count", 0))
        max_tris = int(profile["max_tris_per_mesh"])
        if tri_count > max_tris:
            add_finding(
                "POLYCOUNT_BUDGET",
                "HIGH",
                name,
                f'Mesh "{name}" has {tri_count:,} triangles (exceeds {profile["label"]} budget of {max_tris:,}).',
                "Add Decimate modifier or generate LOD0/LOD1 chain.",
                15,
            )

        # 7. Empty material slots
        empty_slots = int(obj.get("empty_material_slots", 0))
        if empty_slots > 0:
            add_finding(
                "EMPTY_MATERIAL_SLOT",
                "MEDIUM",
                name,
                f'Mesh "{name}" has {empty_slots} empty material slot(s).',
                "Remove unused/empty material slots.",
                6,
            )

    # 8. Non-Power-Of-Two (POT) textures
    if profile["require_pot_textures"]:
        for tex in textures:
            tname = str(tex.get("name", "Texture"))
            w = int(tex.get("width", 0))
            h = int(tex.get("height", 0))
            if w > 0 and h > 0 and (not is_power_of_two(w) or not is_power_of_two(h)):
                add_finding(
                    "NON_POT_TEXTURE",
                    "HIGH",
                    tname,
                    f'Texture "{tname}" is {w}x{h} (non-power-of-two breaks mipmaps/BC7 GPU compression).',
                    "Resize to nearest power-of-two (e.g., 1024x1024 or 2048x2048).",
                    12,
                )

    score = max(0, 100 - min(100, penalty))
    grade = "READY" if score >= 85 else ("NEEDS_FIX" if score >= 55 else "BLOCKED")

    return {
        "target": target_key,
        "target_label": profile["label"],
        "objects_checked": len(objects),
        "textures_checked": len(textures),
        "score": score,
        "grade": grade,
        "finding_count": len(findings),
        "findings": findings,
    }


def format_markdown_report(result: Dict[str, Any], scene_name: str = "Untitled.blend") -> str:
    lines = [
        f"# SceneLint & GameExport Report — {scene_name}",
        "",
        f"- **Target Engine:** {result['target_label']} (`{result['target']}`)",
        f"- **Export Readiness Score:** **{result['score']}/100** (`{result['grade']}`)",
        f"- **Checked:** {result['objects_checked']} objects, {result['textures_checked']} textures, {result['finding_count']} findings",
        "",
        "## Findings",
    ]
    if not result["findings"]:
        lines.append("- All preflight checks passed! Ready for clean export.")
    else:
        for f in result["findings"]:
            lines.append(f"- **[{f['severity']}] {f['rule']}** (`{f['item']}`): {f['message']} *Fix: {f['autofix']}*")
    return "\n".join(lines)
