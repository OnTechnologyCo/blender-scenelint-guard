import pathlib
import unittest

from addon.core_linter import (
    format_markdown_report,
    is_power_of_two,
    lint_scene_snapshot,
    suggest_clean_name,
)


class TestSceneLintGuard(unittest.TestCase):
    def test_detects_all_major_game_export_issues(self):
        snapshot = {
            "objects": [
                {
                    "name": "Cube.001",
                    "type": "MESH",
                    "scale": [-1.0, 1.0, 1.0],
                    "ngon_count": 4,
                    "triangle_count": 120_000,
                    "uv_layers": 0,
                    "empty_material_slots": 2,
                },
                {
                    "name": "My Hero Prop!",
                    "type": "MESH",
                    "scale": [1.0, 2.5, 1.0],
                    "ngon_count": 0,
                    "triangle_count": 500,
                    "uv_layers": 1,
                    "empty_material_slots": 0,
                },
            ],
            "textures": [
                {"name": "albedo_bad.png", "width": 1500, "height": 1024},
                {"name": "normal_ok.png", "width": 2048, "height": 2048},
            ],
        }
        res = lint_scene_snapshot(snapshot, target="UE5")
        rules = {f["rule"] for f in res["findings"]}
        self.assertIn("NEGATIVE_SCALE", rules)
        self.assertIn("UNAPPLIED_SCALE", rules)
        self.assertIn("NGON_FACES", rules)
        self.assertIn("MISSING_UV_MAP", rules)
        self.assertIn("POLYCOUNT_BUDGET", rules)
        self.assertIn("EMPTY_MATERIAL_SLOT", rules)
        self.assertIn("NAMING_HYGIENE", rules)
        self.assertIn("NON_POT_TEXTURE", rules)
        self.assertEqual(res["grade"], "BLOCKED")
        self.assertEqual(res["score"], 0)

    def test_clean_ue5_scene_scores_100(self):
        snapshot = {
            "objects": [
                {
                    "name": "SM_Crate_01",
                    "type": "MESH",
                    "scale": [1.0, 1.0, 1.0],
                    "ngon_count": 0,
                    "triangle_count": 1240,
                    "uv_layers": 2,
                    "empty_material_slots": 0,
                }
            ],
            "textures": [{"name": "T_Crate_D.png", "width": 2048, "height": 2048}],
        }
        res = lint_scene_snapshot(snapshot, target="UE5")
        self.assertEqual(res["score"], 100)
        self.assertEqual(res["grade"], "READY")
        self.assertEqual(res["finding_count"], 0)

    def test_webgl_stricter_polycount_budget(self):
        snapshot = {
            "objects": [
                {
                    "name": "HeroCharacter",
                    "type": "MESH",
                    "scale": [1.0, 1.0, 1.0],
                    "ngon_count": 0,
                    "triangle_count": 32_000,
                    "uv_layers": 1,
                    "empty_material_slots": 0,
                }
            ],
            "textures": [],
        }
        res = lint_scene_snapshot(snapshot, target="WEBGL")
        self.assertTrue(any(f["rule"] == "POLYCOUNT_BUDGET" for f in res["findings"]))

    def test_suggest_clean_name_and_pot_helper(self):
        self.assertEqual(suggest_clean_name("My Crate 01!", "UE5"), "SM_My_Crate_01")
        self.assertEqual(suggest_clean_name("My Crate 01!", "GODOT"), "My_Crate_01")
        self.assertTrue(is_power_of_two(1024))
        self.assertFalse(is_power_of_two(1500))

    def test_markdown_report_and_manifest_present(self):
        res = lint_scene_snapshot({"objects": [], "textures": []}, target="UNITY")
        md = format_markdown_report(res, "Demo.blend")
        self.assertIn("100/100", md)
        manifest = pathlib.Path(__file__).parent / "addon" / "blender_manifest.toml"
        text = manifest.read_text(encoding="utf-8")
        self.assertIn('schema_version = "1.0.0"', text)
        self.assertIn('blender_version_min = "4.2.0"', text)


if __name__ == "__main__":
    unittest.main()
