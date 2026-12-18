"""Static guardrails for the four-zone Human Alpha campaign source text.

Run: python -m unittest tools/test_covenant_alpha_lore.py
This checks the committed campaign scripts only, NOT generated resident dialogue,
map labels, services or runtime visibility. Do not use alone to sign off Alpha lore.
"""
import json
import re
import unittest
from pathlib import Path

if __package__:
    from .verify_covenant_alpha import (kill_receipts, verify_dialogue, verify_dialogue_receipts,
                                        verify_route, verify_witnesses)
else:
    from verify_covenant_alpha import (kill_receipts, verify_dialogue, verify_dialogue_receipts,
                                       verify_route, verify_witnesses)

SOURCE = Path(__file__).resolve().parents[1] / "content/zones/covenant/campaign"
ZONES = ("millhaven", "stoneford", "valecrown", "tidehold")
EXPECTED = (8, 9, 17, 2)
# Explicit canon terms that would prematurely disclose later-campaign revelations.
SPOILERS = re.compile(r"\b(?:kel[’']?vari|nhal|oth[’']?varen|thes[’']?var|su[’']vareth|oma[’']vira|khor[’']vun|veilbreaker)\b", re.I)
# The coach service was superseded. This excludes legitimate wagons/caravans.
COACH = re.compile(r"\b(?:coach(?:es)?|coach[- ](?:service|route|station|travel))\b", re.I)


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for child in value:
            yield from strings(child)
    elif isinstance(value, dict):
        for child in value.values():
            yield from strings(child)


class HumanAlphaLoreSourceTests(unittest.TestCase):
    def test_guardrails_match_known_bad_text(self):
        self.assertIsNotNone(SPOILERS.search("Nhal"))
        self.assertIsNotNone(SPOILERS.search("Kel’vari"))
        self.assertIsNotNone(COACH.search("coach service"))
        self.assertIsNone(COACH.search("freight wagons and caravans"))

    def test_four_zone_source_inventory_and_no_early_revelations(self):
        all_ids = set()
        for zone, count in zip(ZONES, EXPECTED):
            with self.subTest(zone=zone):
                path = SOURCE / (zone + ".json")
                quests = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(len(quests), count)
                self.assertFalse(all_ids.intersection(quests), "Quest ID appears in multiple zones")
                all_ids.update(quests)
                for line in strings(quests):
                    self.assertIsNone(SPOILERS.search(line), f"{zone}: premature revelation: {line}")
                    self.assertIsNone(COACH.search(line), f"{zone}: obsolete coach travel: {line}")
        self.assertEqual(all_ids, {f"Q{i:03}" for i in range(1, 37)})


    def test_authored_contact_and_resident_text_no_early_revelations(self):
        # Committed source inventories, not the final compiled/exported dialogue.
        paths = [
            SOURCE / "contacts.json",
            SOURCE.parent / "contacts.json",
            SOURCE.parent / "residents-waysides.json",
            SOURCE.parent / "residents-neighbours.json",
            SOURCE.parent / "residents.json",
        ]
        for path in paths:
            with self.subTest(path=path.name):
                doc = json.loads(path.read_text(encoding="utf-8"))
                for line in strings(doc):
                    self.assertIsNone(SPOILERS.search(line), f"{path.name}: {line}")
                    self.assertIsNone(COACH.search(line), f"{path.name}: {line}")

    def test_valecrown_handoff_and_witnesses(self):
        quests = json.loads((SOURCE / "valecrown.json").read_text(encoding="utf-8"))
        self.assertEqual(quests["Q021"][:2], ["garrick", "mara"])
        self.assertEqual(quests["Q021"][-1][0], quests["Q022"][0])
        self.assertIn("witness", [stage[0] for stage in quests["Q022"][3:]])
        self.assertEqual(quests["Q025"][4][:2], ["check", "hal"])

    def test_optional_practice_cannot_replace_or_gate_case_evidence(self):
        case = dict(id="case", stages=[dict(objectives=[dict(npc="theia.people.witness")])])
        practice = dict(id="exercise", prerequisites=[],
                        stages=[dict(objectives=[dict(npc="theia.covenant.hal")])])
        payment = dict(prerequisites=["case"])
        verify_witnesses(case, practice, payment)
        with self.assertRaisesRegex(ValueError, "Wrong witness"):
            verify_witnesses(case, dict(practice, stages=case["stages"]), payment)
        for prerequisites in ([], ["exercise"], ["case", "exercise"]):
            with self.subTest(prerequisites=prerequisites), self.assertRaisesRegex(ValueError, "independent"):
                verify_witnesses(case, practice, dict(prerequisites=prerequisites))

    def test_human_alpha_quest_script_structure(self):
        for zone in ZONES:
            quests = json.loads((SOURCE / (zone + ".json")).read_text(encoding="utf-8"))
            for quest_id, entry in quests.items():
                with self.subTest(zone=zone, quest=quest_id):
                    self.assertIsInstance(entry, list)
                    self.assertGreaterEqual(len(entry), 4)
                    self.assertIsInstance(entry[0], str)  # giver alias
                    self.assertIsInstance(entry[1], str)  # turn-in alias
                    self.assertIsInstance(entry[2], str)  # offer text
                    self.assertTrue(entry[2].strip())

    def test_tidehold_government_terms_and_non_human_gate_not_claimed(self):
        quests = json.loads((SOURCE / "tidehold.json").read_text(encoding="utf-8"))
        self.assertEqual(set(quests), {"Q035", "Q036"})
        q35 = " ".join(strings(quests["Q035"])).lower()
        q36 = " ".join(strings(quests["Q036"])).lower()
        self.assertIn("high ruler", q35)
        self.assertIn("high ruler", q36)
        self.assertIn("member peoples keep authority", q36)
        self.assertIn("none has surrendered a kingdom", q36)


class CovenantEvidenceTests(unittest.TestCase):
    def test_register_rejects_wrong_actor_and_optional_or_foreign_gate(self):
        rows = {"a": ("Extra", "Optional", "Ann", "Bob"), "b": ("Finish", "Main", "Bob", "Ann")}
        bindings = {"a": {"id": "extra"}, "b": {"id": "end"}}
        route = dict(order=["extra", "end"], main=["end"])
        quests = dict(extra=dict(title="Extra", giver="a", turn_in="b", prerequisites=[]),
                      end=dict(title="Finish", giver="b", turn_in="a", experience=19, prerequisites=[]))
        args = (route, rows, bindings, quests, {"a": {"name": "Ann"}, "b": {"name": "Bob"}}, range(20))
        self.assertEqual(verify_route(*args)["required"], 1)
        for bad in ({"turn_in": "b"}, {"prerequisites": ["extra"]}, {"prerequisites": ["foreign"]}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                verify_route(*args[:3], dict(quests, end=dict(quests["end"], **bad)), *args[4:])

    def test_wrong_objective_cannot_satisfy_dialogue(self):
        choice = dict(id="ask", label="Ask", next="reply", requires_objective="one")
        contacts = {"npc": dict(start="start", nodes=[dict(id="start", text="Hi", choices=[choice]),
                                                      dict(id="reply", text="Hello")])}
        objective = dict(id="one", kind="npc_interaction", interaction="ask", npc="npc")
        quests = [dict(stages=[dict(objectives=[objective])])]
        self.assertEqual(verify_dialogue(quests, contacts, {"npc": {}}), 1)
        choice["requires_objective"] = "two"
        with self.assertRaisesRegex(ValueError, "Wrong dialogue gate"):
            verify_dialogue(quests, contacts, {"npc": {}})

    def test_dialogue_receipts_must_match_saved_actions_including_repeats(self):
        lines = ['  dialogue "first"', 'Incorrect response left retry pending',
                 '  dialogue "second"', '  dialogue "first"']
        self.assertEqual(verify_dialogue_receipts(lines, ["first", "first", "second"]),
                         dict(actions=3, distinct=2))
        for expected in (["first", "second"], ["first", "second", "second"]):
            with self.subTest(expected=expected), self.assertRaisesRegex(ValueError, "Dialogue log"):
                verify_dialogue_receipts(lines, expected)
        with self.assertRaisesRegex(ValueError, "Malformed"):
            verify_dialogue_receipts(['  dialogue "truncated'], [])

    def test_recognise_kill_xp_and_reject_duplicate_capture(self):
        epochs = set()
        lines = ['Group kill 1 group 1 KillEvent { WorldEpoch(4), creature: ContentId("rat") }',
                 'PASS First', 'PASS Second']
        self.assertEqual(kill_receipts(lines, {"rat": 25}, epochs), [25, 0])
        with self.assertRaisesRegex(ValueError, "duplicated"):
            kill_receipts(lines, {"rat": 25}, epochs)


if __name__ == "__main__":
    unittest.main()
