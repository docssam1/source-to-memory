import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "domain-holdout.json"


class DomainHoldoutTests(unittest.TestCase):
    def test_each_domain_has_pass_fail_and_blocked_cases(self):
        data = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(1, data["version"])
        cases = data["cases"]
        for domain in ("math", "english", "science"):
            outcomes = {
                case["expected"] for case in cases if case["domain"] == domain
            }
            self.assertEqual({"pass", "fail", "blocked"}, outcomes)

    def test_every_case_records_learner_stage_and_boundary(self):
        cases = json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]
        self.assertEqual(len(cases), len({case["id"] for case in cases}))
        for case in cases:
            self.assertTrue(case["learner_stage"].strip())
            self.assertGreaterEqual(len(case["condition"].split()), 8)

    def test_new_english_authoring_is_not_misclassified_as_blocked(self):
        cases = {
            case["id"]: case
            for case in json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]
        }
        self.assertEqual("pass", cases["english-pass-newly-authored"]["expected"])
        self.assertFalse(
            cases["english-pass-newly-authored"]["original_source_available"]
        )
        self.assertEqual(
            "fail",
            cases["english-fail-newly-authored-learner-mismatch"]["expected"],
        )
        self.assertEqual(
            "blocked", cases["english-blocked-source-restoration"]["expected"]
        )

    def test_english_cases_record_authoring_mode_and_source_boundary(self):
        cases = json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]
        english_cases = [case for case in cases if case["domain"] == "english"]
        for case in english_cases:
            self.assertIn(
                case["authoring_mode"],
                {"source-faithful", "newly-authored", "licensed-adaptation"},
            )
            self.assertIsInstance(case["original_source_available"], bool)

        source_missing = [
            case for case in english_cases if not case["original_source_available"]
        ]
        self.assertTrue(
            any(
                case["authoring_mode"] == "newly-authored"
                and case["expected"] in {"pass", "fail"}
                for case in source_missing
            )
        )
        self.assertTrue(
            any(
                case["authoring_mode"] == "source-faithful"
                and case["expected"] == "blocked"
                for case in source_missing
            )
        )


if __name__ == "__main__":
    unittest.main()
