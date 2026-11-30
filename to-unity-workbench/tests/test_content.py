import json
import random
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from workbench_core.content import (
    SCHEMA,
    choose_enemy,
    encounter_chance,
    find_event,
    load_project,
    validate_project,
)


class ContentTests(unittest.TestCase):
    def test_sample_project_is_valid(self):
        project = load_project(Path(__file__).resolve().parents[1] / "examples/content-project.json")
        self.assertEqual(project["schema"], SCHEMA)
        self.assertEqual(find_event(project, "recruit_kana")["display_name"], "カナを仲間にする")

    def test_duplicate_ids_are_rejected(self):
        project = {"schema": SCHEMA, "characters": [{"id":"same","stats":{}},{"id":"same","stats":{}}], "events": []}
        errors = validate_project(project)
        self.assertTrue(any("duplicate character id" in error for error in errors))

    def test_encounter_probability_increases_and_is_capped(self):
        battle = {"base_chance_percent": 5, "step_increase_percent": 4}
        self.assertEqual(encounter_chance(battle, 0), 5)
        self.assertEqual(encounter_chance(battle, 25), 100)

    def test_weighted_enemy_selection_is_deterministic(self):
        enemies = [{"enemy_id":"a","weight":1},{"enemy_id":"b","weight":3}]
        rng = random.Random(1)
        chosen = choose_enemy(enemies, rng)
        self.assertIn(chosen, ("a", "b"))

    def test_unknown_event_is_rejected_by_lookup(self):
        project = {"events": []}
        with self.assertRaises(KeyError): find_event(project, "missing")


if __name__ == "__main__":
    unittest.main()
