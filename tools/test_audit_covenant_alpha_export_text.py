"""Tests for the generated Covenant Alpha text audit, using synthetic exports.

Run: python3 -m unittest tools.test_audit_covenant_alpha_export_text
"""
import json
import tempfile
import unittest
from pathlib import Path
from tools.audit_covenant_alpha_export_text import audit


class GeneratedAlphaTextAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "gameplay").mkdir()
        (self.root / "map").mkdir()
        self.write("gameplay/dialogue.json", {"line": "Welcome to Millhaven."})
        self.write("gameplay/quest.json", {"offer": "Deliver freight by wagon."})

    def write(self, path, data):
        (self.root / path).write_text(json.dumps(data), encoding="utf-8")

    def test_manifest_named_profiles(self):
        self.write("gameplay.manifest.json", {
            "schema": 1, "id": "test", "revision": 1,
            "dialogue": "gameplay/npc-lines.json",
            "quest": "gameplay/quest-lines.json"})
        self.write("gameplay/npc-lines.json", {"line": "Welcome to Tidehold."})
        self.write("gameplay/quest-lines.json", {"offer": "Meet the High Ruler."})
        result = audit(self.root)
        self.assertTrue(result["pass"])
        self.assertTrue(any(f["path"] == "gameplay/npc-lines.json" for f in result["files"]))

    def test_manifest_missing_quest_fails(self):
        self.write("gameplay.manifest.json", {"dialogue": "gameplay/dialogue.json"})
        with self.assertRaisesRegex(ValueError, "Missing generated gameplay exports"):
            audit(self.root)

    def test_manifest_path_traversal_rejected(self):
        self.write("gameplay.manifest.json", {
            "dialogue": "../secret.json", "quest": "gameplay/quest.json"})
        with self.assertRaisesRegex(ValueError, "Unsafe gameplay profile path"):
            audit(self.root)

    def test_clean_export_passes(self):
        result = audit(self.root)
        self.assertTrue(result["pass"])
        self.assertEqual(result["string_values"], 2)
        self.assertFalse(result["hits"])

    def test_generated_dialogue_spoiler_fails(self):
        self.write("gameplay/dialogue.json", {"branches": ["Meet Nhal."]})
        result = audit(self.root)
        self.assertFalse(result["pass"])
        self.assertTrue(any(h["rule"] == "premature_revelation" for h in result["hits"]))

    def test_map_label_coach_service_fails(self):
        self.write("map/labels.json", {"locations": [{"name": "Coach Station"}]})
        result = audit(self.root)
        self.assertFalse(result["pass"])
        self.assertTrue(any(h["file"] == "map/labels.json" for h in result["hits"]))

    def test_missing_export_fails_closed(self):
        (self.root / "gameplay/quest.json").unlink()
        with self.assertRaisesRegex(ValueError, "Missing generated gameplay exports"):
            audit(self.root)

    def test_wagons_and_caravans_are_allowed(self):
        self.write("gameplay/quest.json", {"text": "Freight wagons and caravans arrive."})
        self.assertTrue(audit(self.root)["pass"])


if __name__ == "__main__":
    unittest.main()
