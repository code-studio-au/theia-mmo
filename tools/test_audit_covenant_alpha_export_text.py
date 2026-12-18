"""Tests for the generated Covenant Alpha text audit, using synthetic exports.

Run: python3 -m unittest tools.test_audit_covenant_alpha_export_text
"""
from io import StringIO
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

    def test_full_realm_requires_export_and_uses_runtime_text(self):
        with self.assertRaisesRegex(ValueError, "exported gameplay manifest"):
            audit(self.root, full_realm=True)
        folder = "playtest/world/gameplay/"
        (self.root / folder).mkdir(parents=True)
        self.write(folder + "gameplay.manifest.json", {"dialogue": "speech.json", "quest": "q.json"})
        self.write(folder + "speech.json", {"line": "Coach station"})
        self.write(folder + "q.json", {"title": "Local work"})
        self.write("playtest/zone.json", {"markers": [{"name": "Coach driver"}]})
        with self.assertRaisesRegex(ValueError, "overview.json"):
            audit(self.root, full_realm=True)
        self.write("map/overview.json", {"label": "Coach service"})
        inventory = StringIO()
        report = audit(self.root, full_realm=True, inventory=inventory)
        values = [json.loads(row) for row in inventory.getvalue().splitlines()]
        self.assertEqual(len(values), report["string_values"])
        self.assertIn({"file": "playtest/zone.json", "pointer": "$.markers[0].name", "value": "Coach driver"}, values)
        self.assertFalse(report["pass"])
        self.assertEqual({h["file"] for h in report["hits"]},
                         {folder + "speech.json", "playtest/zone.json", "map/overview.json"})
        self.assertNotIn("gameplay/quest.json", {f["path"] for f in report["files"]})

    def test_manifest_missing_quest_fails(self):
        self.write("gameplay.manifest.json", {"dialogue": "gameplay/dialogue.json"})
        with self.assertRaisesRegex(ValueError, "Missing generated gameplay exports"):
            audit(self.root)

    def test_seven_roads_bounty_text_is_specific_to_the_old_draft(self):
        labels = ["Defeat three ordinary enemies of the Seven Roads, excluding wolves",
                  "Any of the twenty-one camp leaders will earn you the bounty.",
                  "Defeat one named camp boss anywhere in the seven regions",
                  "Defeat one named boss anywhere in the realm"]
        self.write("gameplay/quest.json", labels)
        self.assertTrue(audit(self.root)["pass"])
        folder = "playtest/world/gameplay/"
        (self.root / folder).mkdir(parents=True)
        self.write(folder + "gameplay.manifest.json", {"dialogue": "speech.json", "quest": "q.json"})
        self.write(folder + "speech.json", {})
        self.write(folder + "q.json", labels)
        self.write("playtest/zone.json", {})
        self.write("map/overview.json", {})
        report = audit(self.root, full_realm=True)
        self.assertFalse(report["pass"])
        self.assertEqual([(h["rule"], h["pointer"]) for h in report["hits"]],
                         [("superseded_bounty_scope", f"$[{i}]") for i in range(3)])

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
