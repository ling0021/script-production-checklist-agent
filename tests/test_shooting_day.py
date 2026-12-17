"""Regression checks for multi-scene evidence, grouping and partial results."""
import unittest

from shooting_day import build_checklist
from evaluate_final import evaluate


def report(scene, value, quote):
    return {"scene_id": scene, "verified_completion": True, "stop_reason": "finish_verified",
            "trace": [], "elapsed_seconds": 0,
            "result": {"checklist": {"locations": [], "props": [{"value": value, "evidence": quote}]},
                       "questions": [], "status": "ready_for_human_review"}}


class ShootingDayTests(unittest.TestCase):
    def setUp(self):
        self.packing = report("packing", "blue folder", "EVA puts the blue folder beside the wooden table.")
        self.returned = report("return", "blue production folder",
                               "EVA sets the blue production folder on the wooden table.")
        self.repair = report("repair", "blue folder", "MIA opens the blue folder beside the workbench.")
        self.manifest = {"confirmed_assets": [{"category": "props", "label": "Studio folder",
                         "mentions": [["packing", "blue folder"], ["return", "blue production folder"]]}]}

    def test_approved_alias_merges_but_same_name_stays_separate(self):
        out = build_checklist([self.packing, self.returned, self.repair], self.manifest)
        self.assertEqual([s["scene"] for s in out["confirmed_groups"][0]["sources"]], ["packing", "return"])
        self.assertEqual([s["scene"] for s in out["separate_mentions"]], ["repair"])
        self.assertTrue(any(r["type"] == "possible_match" for r in out["review"]))

    def test_cross_scene_quote_is_rejected(self):
        self.returned["result"]["checklist"]["props"][0]["evidence"] = (
            "EVA puts the blue folder beside the wooden table."
        )
        with self.assertRaisesRegex(ValueError, "Unsupported evidence"):
            build_checklist([self.packing, self.returned], self.manifest)

    def test_failed_scene_cannot_create_a_partial_merge(self):
        self.returned["verified_completion"] = False
        self.returned["stop_reason"] = "model_unavailable"
        out = build_checklist([self.packing, self.returned], self.manifest)
        self.assertEqual(out["status"], "partial")
        self.assertEqual(out["confirmed_groups"], [])
        self.assertEqual(out["failed_scenes"][0]["scene"], "return")
        self.assertEqual(out["review"][0]["type"], "missing_approved_evidence")

    def test_comparison_holds_extraction_fixed(self):
        result = evaluate({"reports": [self.packing, self.returned, self.repair],
                           "manifest": self.manifest},
                          {"props": [[["packing", "blue folder"], ["return", "blue production folder"]],
                                     [["repair", "blue folder"]]]})
        self.assertEqual(result["exact_name"], {"correct_merges": 0, "wrong_merges": 1, "missed_merges": 1})
        self.assertEqual(result["approved_identity"], {"correct_merges": 1, "wrong_merges": 0, "missed_merges": 0})
