from __future__ import annotations

import json
import unittest
from pathlib import Path

from workbench_core.kart_content import validate_kart_project


class KartContentTests(unittest.TestCase):
    def setUp(self) -> None:
        sample = Path(__file__).resolve().parents[1] / "examples" / "kart-project.json"
        self.project = json.loads(sample.read_text(encoding="utf-8"))

    def test_sample_defines_stage_rewards_images_and_event_flow(self) -> None:
        result = validate_kart_project(self.project)
        self.assertEqual(result["schema"], "to.unity.kart.v1")
        self.assertEqual(result["stages"][0]["clear_reward_ids"], ["tour_coins_100", "sunny_skin"])
        self.assertEqual(result["events"][2]["actions"][-1]["type"], "return_to_title")
        self.assertEqual(result["rewards"][0]["image"], "Kart/UI/Rewards/Coin")

    def test_handling_race_and_item_box_settings_are_normalized(self) -> None:
        result = validate_kart_project(self.project)
        self.assertEqual(result["kart"]["max_speed"], 28.0)
        self.assertEqual(result["race"]["total_laps"], 3)
        self.assertEqual(result["item_box"]["grant_boost_duration"], 2.0)

    def test_rejects_invalid_handling_values(self) -> None:
        self.project["kart"]["acceleration"] = 0
        with self.assertRaisesRegex(ValueError, "greater than 0"):
            validate_kart_project(self.project)
        self.project["kart"]["acceleration"] = 20
        self.project["race"]["total_laps"] = 2.5
        with self.assertRaisesRegex(ValueError, "must be an integer"):
            validate_kart_project(self.project)

    def test_rejects_unknown_reward_reference(self) -> None:
        self.project["stages"][0]["clear_reward_ids"] = ["missing_reward"]
        with self.assertRaisesRegex(ValueError, "unknown rewards"):
            validate_kart_project(self.project)

    def test_rejects_arbitrary_or_unsafe_image_paths(self) -> None:
        self.project["rewards"][0]["image"] = "../../outside.png"
        with self.assertRaisesRegex(ValueError, "Resources-relative"):
            validate_kart_project(self.project)

    def test_rejects_unknown_event_action(self) -> None:
        self.project["events"][0]["actions"][0] = {"type": "run_script", "code": "anything"}
        with self.assertRaisesRegex(ValueError, "unsupported"):
            validate_kart_project(self.project)

    def test_rejects_duplicate_ids_and_negative_quantities(self) -> None:
        self.project["rewards"][1]["id"] = self.project["rewards"][0]["id"]
        with self.assertRaisesRegex(ValueError, "duplicate reward ID"):
            validate_kart_project(self.project)
        self.project["rewards"][1]["id"] = "other_coin"
        self.project["rewards"][0]["amount"] = -1
        with self.assertRaisesRegex(ValueError, "non-negative integer"):
            validate_kart_project(self.project)


if __name__ == "__main__":
    unittest.main()
