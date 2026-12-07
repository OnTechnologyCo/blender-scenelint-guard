"""Blender 4.2+ / 5.0 Extension entry point for SceneLint & GameExport Guard."""

from __future__ import annotations

import json
import os
from typing import Any, Dict

from .core_linter import TARGET_PROFILES, format_markdown_report, lint_scene_snapshot, suggest_clean_name

try:
    import bpy
except ImportError:  # Allows importing module metadata outside Blender
    bpy = None

_LAST_REPORT: Dict[str, Any] = {}


def build_scene_snapshot(context) -> Dict[str, Any]:
    objects_data = []
    for obj in context.scene.objects:
        entry: Dict[str, Any] = {
            "name": obj.name,
            "type": obj.type,
            "scale": [float(obj.scale.x), float(obj.scale.y), float(obj.scale.z)],
        }
        if obj.type == "MESH" and obj.data is not None:
            mesh = obj.data
            ngons = sum(1 for p in mesh.polygons if len(p.vertices) > 4)
            tris = sum(max(1, len(p.vertices) - 2) for p in mesh.polygons)
            empty_slots = sum(1 for slot in obj.material_slots if slot.material is None)
            entry.update(
                {
                    "ngon_count": ngons,
                    "triangle_count": tris,
                    "uv_layers": len(mesh.uv_layers),
                    "empty_material_slots": empty_slots,
                }
            )
        objects_data.append(entry)

    textures_data = []
    for img in bpy.data.images:
        w, h = int(img.size[0]), int(img.size[1])
        if w > 0 and h > 0:
            textures_data.append({"name": img.name, "width": w, "height": h})

    return {"objects": objects_data, "textures": textures_data}


if bpy is not None:

    class SCENELINT_OT_run_audit(bpy.types.Operator):
        bl_idname = "scenelint.run_audit"
        bl_label = "Run Export Preflight"
        bl_description = "Audit active scene against target game engine export rules"

        def execute(self, context):
            global _LAST_REPORT
            target = context.scene.scenelint_target
            snap = build_scene_snapshot(context)
            _LAST_REPORT = lint_scene_snapshot(snap, target=target)
            self.report(
                {"INFO"},
                f"SceneLint ({target}): {_LAST_REPORT['score']}/100 ({_LAST_REPORT['finding_count']} findings)",
            )
            return {"FINISHED"}

    class SCENELINT_OT_autofix_safe(bpy.types.Operator):
        bl_idname = "scenelint.autofix_safe"
        bl_label = "Safe Auto-Fix (Names & Empty Slots)"
        bl_description = "Normalize unsafe object names and remove empty material slots"
        bl_options = {"REGISTER", "UNDO"}

        def execute(self, context):
            target = context.scene.scenelint_target
            fixed = 0
            for obj in context.scene.objects:
                new_name = suggest_clean_name(obj.name, target)
                if obj.type == "MESH" and new_name != obj.name:
                    obj.name = new_name
                    fixed += 1
                if obj.type == "MESH" and obj.material_slots:
                    for idx in reversed(range(len(obj.material_slots))):
                        if obj.material_slots[idx].material is None:
                            obj.active_material_index = idx
                            with context.temp_override(object=obj):
                                bpy.ops.object.material_slot_remove()
                            fixed += 1
            self.report({"INFO"}, f"SceneLint applied {fixed} safe fix(es). Re-run audit to verify.")
            return {"FINISHED"}

    class SCENELINT_OT_export_report(bpy.types.Operator):
        bl_idname = "scenelint.export_report"
        bl_label = "Save Markdown Report"
        bl_description = "Write SceneLint preflight report next to the current .blend file"

        def execute(self, context):
            if not _LAST_REPORT:
                self.report({"WARNING"}, "Run Export Preflight first.")
                return {"CANCELLED"}
            base_dir = bpy.path.abspath("//") or os.path.expanduser("~")
            out_path = os.path.join(base_dir, "SCENELINT_REPORT.md")
            md = format_markdown_report(_LAST_REPORT, os.path.basename(bpy.data.filepath) or "Unsaved.blend")
            with open(out_path, "w", encoding="utf-8") as fh:
                fh.write(md)
            self.report({"INFO"}, f"Saved report to {out_path}")
            return {"FINISHED"}

    class VIEW3D_PT_scenelint_guard(bpy.types.Panel):
        bl_label = "SceneLint Guard"
        bl_idname = "VIEW3D_PT_scenelint_guard"
        bl_space_type = "VIEW_3D"
        bl_region_type = "UI"
        bl_category = "SceneLint"

        def draw(self, context):
            layout = self.layout
            layout.prop(context.scene, "scenelint_target", text="Target")
            layout.operator("scenelint.run_audit", icon="CHECKMARK")
            layout.operator("scenelint.autofix_safe", icon="TOOL_SETTINGS")
            layout.operator("scenelint.export_report", icon="TEXT")

            if _LAST_REPORT:
                box = layout.box()
                box.label(text=f"Score: {_LAST_REPORT['score']}/100 ({_LAST_REPORT['grade']})")
                box.label(text=f"Findings: {_LAST_REPORT['finding_count']}")
                for f in _LAST_REPORT["findings"][:8]:
                    box.label(text=f"[{f['severity']}] {f['rule']}: {f['item']}")

    _CLASSES = (
        SCENELINT_OT_run_audit,
        SCENELINT_OT_autofix_safe,
        SCENELINT_OT_export_report,
        VIEW3D_PT_scenelint_guard,
    )

    def register():
        for cls in _CLASSES:
            bpy.utils.register_class(cls)
        bpy.types.Scene.scenelint_target = bpy.props.EnumProperty(
            name="Target Engine",
            items=[(k, v["label"], f"Lint for {v['label']}") for k, v in TARGET_PROFILES.items()],
            default="UE5",
        )

    def unregister():
        del bpy.types.Scene.scenelint_target
        for cls in reversed(_CLASSES):
            bpy.utils.unregister_class(cls)
