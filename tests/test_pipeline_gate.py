import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skill" / "evidence-gated-learning-pipeline" / "scripts" / "pipeline_gate.py"
SPEC = importlib.util.spec_from_file_location("pipeline_gate", SCRIPT)
PIPELINE_GATE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(PIPELINE_GATE)


def evidence(role="source", locator="record:item-01", actor=None):
    item = {"role": role, "locator": locator, "note": "independently checked"}
    if actor is not None:
        item["actor"] = actor
    return item


def learner_fit_evidence(stage="Grade 3", criteria=None):
    item = evidence("audit", "audit:learner-fit-grade-3")
    item["learner_stage"] = stage
    item["criteria"] = sorted(
        PIPELINE_GATE.LEARNER_FIT_CRITERIA if criteria is None else criteria
    )
    return item


def ledger(
    work_status="complete",
    evidence_status="verified",
    release_status="eligible",
    gate_status="pass",
    gate_evidence=None,
):
    return {
        "version": 1,
        "task": {
            "id": "course-audit",
            "title": "Course audit",
            "domain": "math",
            "objective": "Release verified items",
            "learner_stage": "Grade 3",
            "release_authority": "qa-lead",
            "updated": "2026-08-30",
            "gate_set_version": "1",
            "validator_version": "pipeline-gate-v1",
        },
        "source_memory": ".source-memory/source-memory.json",
        "items": [{
            "id": "item-01",
            "title": "Item 1",
            "work_key": "work-key-item-01",
            "work_status": work_status,
            "evidence_status": evidence_status,
            "release_status": release_status,
            "owner": "lead",
            "source_records": [],
            "reason": "",
            "claims": [{
                "id": "answer",
                "contract": "single-value",
                "verifier": "independent enumeration",
                "evidence": [evidence("answer", "audit:answer-01")],
            }],
            "gates": [
                {
                    "id": "source",
                    "required": True,
                    "status": gate_status,
                    "evidence": [evidence()] if gate_evidence is None else gate_evidence,
                },
                {
                    "id": "learner-fit",
                    "required": True,
                    "status": "pass",
                    "evidence": [learner_fit_evidence()],
                },
            ],
        }],
    }


class PipelineGateTests(unittest.TestCase):
    def test_verified_item_with_evidence_is_valid(self):
        self.assertEqual([], PIPELINE_GATE.validate(ledger()))

    def test_passing_gate_needs_non_note_evidence(self):
        errors = PIPELINE_GATE.validate(ledger(gate_evidence=[evidence("note")]))
        self.assertTrue(any("passes without non-note evidence" in error for error in errors))

    def test_answer_evidence_does_not_authorize_release(self):
        candidate = ledger(release_status="approved")
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("lacks decision evidence" in error for error in errors))
        candidate["items"][0]["gates"][0]["evidence"].append(
            evidence("decision", "audit:approval-01", "qa-lead")
        )
        self.assertEqual([], PIPELINE_GATE.validate(candidate))

    def test_published_item_needs_deployment_evidence(self):
        candidate = ledger(release_status="published")
        candidate["items"][0]["gates"][0]["evidence"].append(
            evidence("decision", "audit:approval-01", "qa-lead")
        )
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("lacks deployment/delivery evidence" in error for error in errors))
        candidate["items"][0]["gates"][0]["evidence"].append(
            evidence("deployment", "deploy:readback-01")
        )
        self.assertEqual([], PIPELINE_GATE.validate(candidate))

    def test_decision_on_unpassed_gate_does_not_authorize_release(self):
        candidate = ledger(release_status="approved")
        candidate["items"][0]["gates"].append({
            "id": "approval",
            "required": False,
            "status": "pending",
            "evidence": [evidence("decision", "audit:approval-01", "qa-lead")],
        })
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("lacks decision evidence" in error for error in errors))

    def test_stale_item_is_locked_and_has_reason(self):
        candidate = ledger(evidence_status="stale", release_status="eligible")
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("requires a reason" in error for error in errors))
        self.assertTrue(any("must keep release locked" in error for error in errors))
        candidate["items"][0]["release_status"] = "locked"
        candidate["items"][0]["reason"] = "source fingerprint changed"
        self.assertEqual([], PIPELINE_GATE.validate(candidate))

    def test_verified_item_needs_required_gate(self):
        candidate = ledger()
        candidate["items"][0]["gates"] = []
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("requires at least one required gate" in error for error in errors))

    def test_verified_item_needs_required_learner_fit_gate(self):
        candidate = ledger()
        candidate["items"][0]["gates"] = [candidate["items"][0]["gates"][0]]
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("requires a required learner-fit gate" in error for error in errors))

    def test_learner_fit_gate_cannot_be_optional(self):
        candidate = ledger()
        candidate["items"][0]["gates"][1]["required"] = False
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("learner-fit gate must be required" in error for error in errors))

    def test_learner_fit_pass_needs_review_evidence(self):
        candidate = ledger()
        candidate["items"][0]["gates"][1]["evidence"] = [evidence("source")]
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("requires audit or test evidence" in error for error in errors))

    def test_learner_fit_evidence_must_match_stage_and_criteria(self):
        candidate = ledger()
        candidate["items"][0]["gates"][1]["evidence"] = [
            learner_fit_evidence("Grade 6", {"language"})
        ]
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("exact task learner_stage" in error for error in errors))
        self.assertTrue(any("missing criteria" in error for error in errors))

    def test_required_skipped_gate_blocks_release(self):
        candidate = ledger(gate_status="skipped", gate_evidence=[])
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("requires every required gate to pass" in error for error in errors))

    def test_invalid_evidence_entry_is_rejected(self):
        candidate = ledger()
        candidate["items"][0]["gates"][0]["evidence"] = [{"role": "source"}]
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("locator must be a non-empty string" in error for error in errors))

    def test_self_approval_is_rejected(self):
        candidate = ledger(release_status="approved")
        candidate["items"][0]["owner"] = "qa-lead"
        candidate["items"][0]["gates"][0]["evidence"].append(
            evidence("decision", "audit:approval-01", "qa-lead")
        )
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("self-approval is not allowed" in error for error in errors))
        self.assertTrue(any("named release authority" in error for error in errors))

    def test_self_approval_is_case_insensitive(self):
        candidate = ledger(release_status="approved")
        candidate["items"][0]["owner"] = "QA-Lead"
        candidate["items"][0]["gates"][0]["evidence"].append(
            evidence("decision", "audit:approval-01", "qa-lead")
        )
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("self-approval is not allowed" in error for error in errors))
        self.assertTrue(any("named release authority" in error for error in errors))

    def test_wrong_release_authority_is_rejected(self):
        candidate = ledger(release_status="approved")
        candidate["items"][0]["gates"][0]["evidence"].append(
            evidence("decision", "audit:approval-01", "another-reviewer")
        )
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("named release authority" in error for error in errors))

    def test_source_records_must_exist_and_be_verified(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            source = directory / "source.pdf"
            source.write_bytes(b"current source")
            catalog_path = directory / "source-memory.json"
            catalog = {
                "version": 1,
                "root": ".",
                "sources": [{
                    "id": "book-v1",
                    "path": "source.pdf",
                    "sha256": PIPELINE_GATE.sha256_file(source),
                }],
                "records": [{
                    "id": "book.item-01",
                    "status": "verified",
                    "pointers": [{
                        "source_id": "book-v1",
                        "role": "source",
                        "locator": "p. 1",
                    }],
                }],
            }
            context = {"path": catalog_path, "catalog": catalog}
            candidate = ledger()
            candidate["items"][0]["source_records"] = ["book.item-01"]
            self.assertEqual([], PIPELINE_GATE.validate(candidate, source_context=context))
            catalog["records"][0]["status"] = "stale"
            errors = PIPELINE_GATE.validate(candidate, source_context=context)
            self.assertTrue(any("record is not verified" in error for error in errors))
            catalog["records"][0]["status"] = "verified"
            catalog["records"][0]["pointers"][0]["locator"] = ""
            errors = PIPELINE_GATE.validate(candidate, source_context=context)
            self.assertTrue(any("locator must be non-empty" in error for error in errors))
            catalog["records"][0]["pointers"][0]["locator"] = "p. 1"
            source.write_bytes(b"changed source")
            errors = PIPELINE_GATE.validate(candidate, source_context=context)
            self.assertTrue(any("fingerprint changed" in error for error in errors))

    def test_source_records_without_catalog_are_rejected(self):
        candidate = ledger()
        candidate["items"][0]["source_records"] = ["book.item-01"]
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("cannot be verified" in error for error in errors))

    def test_newly_authored_english_does_not_require_original_source(self):
        candidate = ledger()
        candidate["task"]["domain"] = "english"
        candidate["items"][0]["authoring_mode"] = "newly-authored"
        candidate["items"][0]["gates"].append({
            "id": "rights",
            "required": True,
            "status": "pass",
            "evidence": [evidence("audit", "audit:clean-room-authorship")],
        })
        self.assertEqual([], PIPELINE_GATE.validate(candidate))

    def test_newly_authored_english_still_requires_learner_fit(self):
        candidate = ledger()
        candidate["task"]["domain"] = "english"
        candidate["items"][0]["authoring_mode"] = "newly-authored"
        candidate["items"][0]["gates"] = [
            gate for gate in candidate["items"][0]["gates"]
            if gate["id"] != "learner-fit"
        ]
        candidate["items"][0]["gates"].append({
            "id": "rights",
            "required": True,
            "status": "pass",
            "evidence": [evidence("audit", "audit:clean-room-authorship")],
        })
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("requires a required learner-fit gate" in error for error in errors))

    def test_source_faithful_english_requires_verified_source_record(self):
        candidate = ledger()
        candidate["task"]["domain"] = "english"
        candidate["items"][0]["authoring_mode"] = "source-faithful"
        candidate["items"][0]["gates"].append({
            "id": "rights",
            "required": True,
            "status": "pass",
            "evidence": [evidence("audit", "audit:source-rights")],
        })
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("requires verified source_records" in error for error in errors))

    def test_verified_english_requires_rights_gate(self):
        candidate = ledger()
        candidate["task"]["domain"] = "english"
        candidate["items"][0]["authoring_mode"] = "newly-authored"
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("requires a required rights gate" in error for error in errors))

    def test_duplicate_work_key_is_rejected(self):
        candidate = ledger()
        duplicate = dict(candidate["items"][0])
        duplicate["id"] = "item-02"
        candidate["items"].append(duplicate)
        errors = PIPELINE_GATE.validate(candidate)
        self.assertTrue(any("duplicate work key" in error for error in errors))

    def test_work_key_is_stable_across_source_order(self):
        base = [
            "work-key", "--objective", "Build Geometry items",
            "--domain", "math",
            "--repository", "example/repo", "--module", "geometry",
            "--learner-stage", "Grade 3",
            "--release-authority", "curriculum-lead",
            "--approval-boundary", "User approves publication",
            "--definition-of-done", "All required gates pass",
            "--authorized-action", "Edit files",
            "--source", "book:p.2", "--source", "answer:p.1",
        ]
        first = PIPELINE_GATE.parser().parse_args(base)
        second = PIPELINE_GATE.parser().parse_args([
            "work-key", "--objective", " build   geometry ITEMS ",
            "--domain", "MATH",
            "--repository", "example/repo", "--module", "geometry",
            "--learner-stage", " grade 3 ",
            "--release-authority", "curriculum-lead",
            "--approval-boundary", "user approves publication",
            "--definition-of-done", "all required gates pass",
            "--authorized-action", "edit files",
            "--source", "answer:p.1", "--source", "book:p.2",
        ])
        self.assertEqual(
            PIPELINE_GATE.make_work_key(first),
            PIPELINE_GATE.make_work_key(second),
        )

    def test_work_key_changes_with_contract_or_case_sensitive_identity(self):
        def args(learner="Grade 3", repository="Owner/Repo"):
            return PIPELINE_GATE.parser().parse_args([
                "work-key", "--objective", "Build items",
                "--domain", "math",
                "--learner-stage", learner,
                "--release-authority", "curriculum-lead",
                "--approval-boundary", "User approves",
                "--definition-of-done", "Gates pass",
                "--repository", repository,
                "--module", "Module/One",
                "--source", "Source:PageA",
            ])

        baseline = PIPELINE_GATE.make_work_key(args())
        self.assertNotEqual(baseline, PIPELINE_GATE.make_work_key(args("Grade 4")))
        self.assertNotEqual(
            baseline,
            PIPELINE_GATE.make_work_key(args(repository="owner/repo")),
        )

    def test_english_work_key_requires_and_separates_authoring_mode(self):
        def args(mode=None):
            values = [
                "work-key", "--objective", "Build reading items",
                "--domain", "english",
                "--learner-stage", "Grade 5 intermediate EFL",
                "--release-authority", "english-lead",
                "--approval-boundary", "Lead approves",
                "--definition-of-done", "Rights and answer gates pass",
                "--repository", "Owner/Repo",
                "--module", "reading",
            ]
            if mode:
                values.extend(["--authoring-mode", mode])
            return PIPELINE_GATE.parser().parse_args(values)

        with self.assertRaises(ValueError):
            PIPELINE_GATE.make_work_key(args())
        self.assertNotEqual(
            PIPELINE_GATE.make_work_key(args("newly-authored")),
            PIPELINE_GATE.make_work_key(args("source-faithful")),
        )

    def test_public_check_rejects_private_path_and_payload(self):
        candidate = ledger()
        candidate["items"][0]["private_file"] = (
            "Original at C:\\Users\\alice\\private\\answer.pdf"
        )
        candidate["items"][0]["contact"] = "learner@example.com"
        candidate["items"][0]["RAW_TEXT"] = "copyrighted source"
        candidate["items"][0]["authorization"] = (
            "Bearer GHP_1234567890abcdefghijklmnop"
        )
        errors = PIPELINE_GATE.validate(candidate, public=True)
        self.assertTrue(any("private absolute path" in error for error in errors))
        self.assertTrue(any("email-like identifier" in error for error in errors))
        self.assertTrue(any("forbidden payload field" in error for error in errors))
        self.assertTrue(any("token-like value" in error for error in errors))

    def test_public_check_allows_https_and_relative_metadata_paths(self):
        candidate = ledger()
        candidate["items"][0]["gates"][0]["evidence"][0]["locator"] = (
            "https://example.org/audit/source-1"
        )
        candidate["source_memory"] = "../.source-memory/source-memory.json"
        self.assertEqual([], PIPELINE_GATE.validate(candidate, public=True))

    def test_cli_init_check_and_summary(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / ".evidence-pipeline" / "pipeline.json"

            def run(*arguments):
                return subprocess.run(
                    [sys.executable, str(SCRIPT), *map(str, arguments)],
                    check=True,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    env={**os.environ, "PYTHONIOENCODING": "ascii"},
                    cwd=temp,
                )

            run(
                "init", path,
                "--id", "science-unit",
                "--title", "과학 단원",
                "--domain", "science",
                "--objective", "Verify claims and diagrams",
                "--learner-stage", "Grade 5",
                "--release-authority", "science-lead",
            )
            self.assertIn("OK:", run("check", path).stdout)
            summary = json.loads(run("summary", path).stdout)
            self.assertEqual("science", summary["task"]["domain"])
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(
                "../.source-memory/source-memory.json",
                saved["source_memory"],
            )
            self.assertEqual(0, sum(summary["work"].values()))
            self.assertEqual(0, sum(summary["evidence"].values()))
            self.assertEqual(0, sum(summary["release"].values()))

    def test_cli_resolves_root_source_memory_and_rejects_changed_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source.pdf"
            source.write_bytes(b"current evidence")
            memory_dir = root / ".source-memory"
            memory_dir.mkdir()
            catalog_path = memory_dir / "source-memory.json"
            catalog_path.write_text(json.dumps({
                "version": 1,
                "root": "..",
                "sources": [{
                    "id": "book-v1",
                    "path": "source.pdf",
                    "sha256": PIPELINE_GATE.sha256_file(source),
                }],
                "records": [{
                    "id": "book.item-01",
                    "status": "verified",
                    "pointers": [{
                        "source_id": "book-v1",
                        "role": "source",
                        "locator": "p. 1",
                    }],
                }],
            }), encoding="utf-8")
            ledger_dir = root / ".evidence-pipeline"
            ledger_dir.mkdir()
            path = ledger_dir / "pipeline.json"
            candidate = ledger()
            candidate["source_memory"] = "../.source-memory/source-memory.json"
            candidate["items"][0]["source_records"] = ["book.item-01"]
            path.write_text(json.dumps(candidate), encoding="utf-8")

            first = subprocess.run(
                [sys.executable, str(SCRIPT), "check", str(path)],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(0, first.returncode, first.stdout + first.stderr)
            source.write_bytes(b"changed evidence")
            second = subprocess.run(
                [sys.executable, str(SCRIPT), "check", str(path)],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(1, second.returncode)
            self.assertIn("fingerprint changed", second.stdout)


if __name__ == "__main__":
    unittest.main()
