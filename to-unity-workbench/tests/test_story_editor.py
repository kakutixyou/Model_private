import importlib.util
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("story_editor", HERE / "story_editor.py")
story_editor = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = story_editor
spec.loader.exec_module(story_editor)


class StoryValidationTests(unittest.TestCase):
    def test_sample_story_is_valid(self):
        import json
        value = json.loads((HERE / "examples/story-meet-kana.json").read_text(encoding="utf-8"))
        self.assertEqual(story_editor.validate_story(value), [])

    def test_missing_choice_destination_is_reported(self):
        project = {"schema": story_editor.SCHEMA, "stories": [{"id":"s", "start_node":"a", "nodes":[{"id":"a", "choices":[{"label":"go", "next_node":"missing"}]}]}]}
        self.assertTrue(any("unknown choice destination" in error for error in story_editor.validate_story(project)))

    def test_invalid_schema_is_rejected(self):
        self.assertTrue(story_editor.validate_story({"schema":"wrong", "stories":[]}))


if __name__ == "__main__": unittest.main()
