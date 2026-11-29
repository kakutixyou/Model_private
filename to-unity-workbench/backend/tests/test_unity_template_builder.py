from __future__ import annotations

import unittest

from api.services.unity_template_builder import (
    TEMPLATES,
    build_unity_template_bundle,
    list_unity_templates,
)


class UnityTemplateBuilderTests(unittest.TestCase):
    def test_list_templates_contains_all_four_genres(self) -> None:
        ids = {item["template_id"] for item in list_unity_templates()}
        self.assertEqual(
            ids,
            {"shooter_vertical", "shooter_horizontal", "kart_racer", "slowlife_village"},
        )

    def test_every_bundle_includes_auto_prefab_generator_and_quick_setup(self) -> None:
        for template_id in TEMPLATES:
            with self.subTest(template_id=template_id):
                bundle = build_unity_template_bundle(template_id, project_name="My Test 2026!")
                self.assertEqual(bundle["project_name"], "MyTest2026")
                paths = [f["path"] for f in bundle["blueprint_files"]]
                self.assertIn("Assets/Editor/ToAutoPrefabGenerator.cs", paths)
                self.assertTrue(any(p.startswith("Assets/Editor/To") and "QuickSetup" in p for p in paths))
                for f in bundle["blueprint_files"]:
                    self.assertIn("namespace MyTest2026", f["content"])

    def test_shooter_vertical_and_horizontal_directions_differ(self) -> None:
        vert = build_unity_template_bundle("shooter_vertical")
        horiz = build_unity_template_bundle("shooter_horizontal")
        vert_bullet = next(f["content"] for f in vert["blueprint_files"] if f["path"].endswith("ToShooterBullet.cs"))
        horiz_bullet = next(f["content"] for f in horiz["blueprint_files"] if f["path"].endswith("ToShooterBullet.cs"))
        self.assertIn("Vector3.up", vert_bullet)
        self.assertIn("Vector3.right", horiz_bullet)

    def test_slowlife_supports_touch_click_and_button_interactions(self) -> None:
        bundle = build_unity_template_bundle("slowlife_village")
        interactable = next(
            f["content"] for f in bundle["blueprint_files"] if f["path"].endswith("ToInteractablePrefab.cs")
        )
        player = next(
            f["content"] for f in bundle["blueprint_files"] if f["path"].endswith("ToSlowLifePlayer.cs")
        )
        self.assertIn("OnTriggerEnter", interactable)
        self.assertIn("OnMouseDown", interactable)
        self.assertIn("TriggerByButton", interactable)
        self.assertIn("TriggerByClick", interactable)
        self.assertIn("Physics.Raycast", player)
        self.assertIn("KeyCode.E", player)

    def test_kart_racer_includes_drift_boost_and_item_box(self) -> None:
        bundle = build_unity_template_bundle("kart_racer")
        kart = next(f["content"] for f in bundle["blueprint_files"] if f["path"].endswith("ToKartController.cs"))
        box = next(f["content"] for f in bundle["blueprint_files"] if f["path"].endswith("ToItemBoxTrigger.cs"))
        self.assertIn("TriggerBoost", kart)
        self.assertIn("driftChargeThreshold", kart)
        self.assertIn("OnTriggerEnter", box)


if __name__ == "__main__":
    unittest.main(verbosity=2)
