from __future__ import annotations

import json
import unittest
from pathlib import Path

from workbench_core.kart_characters import validate_character_catalog


class KartCharacterCatalogTests(unittest.TestCase):
    def setUp(self) -> None:
        path = Path(__file__).resolve().parents[1] / "examples" / "kart-characters.json"
        self.catalog = json.loads(path.read_text(encoding="utf-8"))

    def test_sample_has_editable_appearance_stats_unlock_and_explanation(self) -> None:
        result = validate_character_catalog(self.catalog)
        self.assertEqual(result["default_character_id"], "mira")
        self.assertEqual(result["characters"][1]["unlock_reward_id"], "star_kart")
        self.assertIn("直線", result["characters"][1]["description"])
        self.assertEqual(result["characters"][0]["visual_asset"], "Kart/Characters/Mira/Model")
        self.assertIn("max_speed", result["characters"][0]["stats"])

    def test_rejects_duplicate_ids_unknown_default_and_unsafe_resources(self) -> None:
        self.catalog["characters"][1]["id"] = "mira"
        with self.assertRaisesRegex(ValueError, "duplicate character ID"):
            validate_character_catalog(self.catalog)
        self.catalog["characters"][1]["id"] = "goro"
        self.catalog["default_character_id"] = "missing"
        with self.assertRaisesRegex(ValueError, "default_character_id"):
            validate_character_catalog(self.catalog)
        self.catalog["default_character_id"] = "mira"
        self.catalog["characters"][0]["selection_image"] = "../../outside"
        with self.assertRaisesRegex(ValueError, "Resources-relative"):
            validate_character_catalog(self.catalog)

    def test_rejects_invalid_stats_and_requires_explanation_string(self) -> None:
        self.catalog["characters"][0]["stats"]["handling"] = 0
        with self.assertRaisesRegex(ValueError, "handling"):
            validate_character_catalog(self.catalog)
        self.catalog["characters"][0]["stats"]["handling"] = 70
        self.catalog["characters"][0]["description"] = 3
        with self.assertRaisesRegex(ValueError, "description"):
            validate_character_catalog(self.catalog)

    def test_unity_selection_runtime_exposes_editor_contract(self) -> None:
        root = Path(__file__).resolve().parents[1]
        runtime = (root / "unity-integration" / "Runtime" / "ToKartCharacterSelect.cs").read_text(encoding="utf-8")
        editor = (root / "ui" / "kart-character-editor.html").read_text(encoding="utf-8")
        for field in ("visual_asset", "selection_image", "unlock_reward_id", "description", "stats"):
            self.assertIn(field, runtime)
            self.assertIn(field, editor)
        self.assertIn("CharacterSelected", runtime)
        self.assertIn("SetOwnedRewards", runtime)


if __name__ == "__main__":
    unittest.main()
