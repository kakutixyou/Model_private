from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class KartUnityContractTests(unittest.TestCase):
    def test_sample_settings_match_unity_runtime_and_apply_methods(self) -> None:
        data = json.loads((ROOT / "examples" / "kart-project.json").read_text(encoding="utf-8"))
        runtime = (ROOT / "unity-integration" / "Runtime" / "ToKartContentRuntime.cs").read_text(encoding="utf-8")
        for section, class_name in (("kart", "KartKartSettings"), ("race", "KartRaceSettings"),
                                    ("item_box", "KartItemBoxSettings"), ("images", "KartImageSettings")):
            self.assertIn(f"public {class_name} {section};", runtime)
            self.assertIsInstance(data[section], dict)
            for key in data[section]:
                self.assertIn(key, runtime)
        self.assertIn("ApplyKartSettings(ToKartController controller)", runtime)
        self.assertIn("ApplyRaceSettings(ToRaceCheckpoint checkpoint)", runtime)
        self.assertIn("ApplyItemBoxSettings(ToItemBoxTrigger itemBox)", runtime)
        self.assertIn("public bool CompleteStage(string stageId)", runtime)

    def test_unity_components_expose_tuning_configuration(self) -> None:
        for filename, method in (("ToKartController.cs", "Configure("), ("ToRaceCheckpoint.cs", "Configure("),
                                  ("ToItemBoxTrigger.cs", "Configure(")):
            content = (ROOT / "unity-integration" / "Runtime" / filename).read_text(encoding="utf-8")
            self.assertIn(method, content)

    def test_editor_supports_requested_tuning_and_event_fields(self) -> None:
        editor = (ROOT / "ui" / "kart-editor.html").read_text(encoding="utf-8")
        for field in ("max_speed", "acceleration", "drift_turn_multiplier", "boost_duration", "total_laps",
                      "checkpoint_count", "respawn_delay", "grant_boost_duration", "clear_event_id",
                      "play_ending", "return_to_title"):
            self.assertIn(field, editor)


if __name__ == "__main__":
    unittest.main()
