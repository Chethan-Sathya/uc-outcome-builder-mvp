import unittest
from multi_engine import rule_extract, OTHER
import outcome_workspace as workspace

class ConsentFallbackRegression(unittest.TestCase):
    def test_language_variants(self):
        for text, expected in [
            ("I need my bathroom cleaned and my AC serviced.", {"bathroom_clean", "ac_service"}),
            ("Bathroom cleaning and AC servicing", {"bathroom_clean", "ac_service"}),
            ("Bathroom deep-cleaned", {"bathroom_clean"}),
            ("Air conditioner serviced", {"ac_service"}),
            ("No bathroom cleaned, AC serviced", {"ac_service"}),
            ("Without AC serviced, bathroom cleaned", {"bathroom_clean"}),
            ("AC not cooling", {"ac_repair"}),
            ("I need a bicycle", {OTHER}),
        ]:
            with self.subTest(text=text):
                self.assertEqual(set(rule_extract(text)), expected)

    def test_rules_only_full_report(self):
        def forbidden(*args):
            self.fail("AI must not execute in rules mode")
        result = workspace.start("I need my bathroom cleaned and my AC serviced.",
                                 "Bengaluru", "Yes", "new", "rules", extractor=forbidden)
        self.assertEqual(set(result["keys"]), {"bathroom_clean", "ac_service"})
        self.assertTrue(all(t["origin"] == "deterministic" for t in result["trace"]))
        report = workspace.fit_report(result["keys"], [], {}, [], True, result["trace"])
        self.assertEqual({r["record_id"] for r in report["rows"]}, {"C001", "C009"})
        self.assertTrue(all(r["quantity"] is None for r in report["rows"]))
        self.assertEqual(report["excluded"], [])
        self.assertIn("Split or window AC?", report["questions"])

    def test_safety_and_recovery(self):
        self.assertEqual(workspace.start("Gas leak, AC serviced", "Bengaluru", "Yes", "new")["route"], "safety_escalation")
        self.assertEqual(workspace.start("Bathroom cleaned", "Bengaluru", "Yes", "recovery")["route"], "recovery")

if __name__ == "__main__":
    unittest.main()
