#!/usr/bin/env python3
"""Validate and summarize evidence-gated pipeline ledgers."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path


WORK_STATUSES = {"pending", "in-progress", "complete", "blocked"}
VALIDATOR_VERSION = "pipeline-gate-v2"
GATE_SET_VERSION = "2"
EVIDENCE_STATUSES = {"draft", "verified", "conflict", "stale", "superseded", "excluded"}
RELEASE_STATUSES = {"locked", "eligible", "approved", "published", "revoked"}
GATE_STATUSES = {"pending", "pass", "fail", "blocked", "skipped"}
EVIDENCE_ROLES = {
    "source", "answer", "audit", "test", "render",
    "decision", "deployment", "code", "note",
}
RESULT_CONTRACTS = {"single-value", "ordered", "set", "range", "rubric", "provisional"}
AUTHORING_MODES = {"source-faithful", "newly-authored", "licensed-adaptation"}
INSTRUCTIONAL_MODES = {"progressive-construction"}
PROGRESSIVE_SURFACES = {
    "interactive", "learner-print", "instruction-print", "answer-key-print",
}
AUDIO_ROLES = {"none", "support", "learning-target"}
PROGRESSIVE_BASE_GATES = {
    "instructional-sequence", "representation-fidelity", "attention",
    "render-surfaces",
}
PROGRESSIVE_GATE_EVIDENCE_ROLES = {
    "instructional-sequence": {"audit", "test"},
    "representation-fidelity": {"audit", "test"},
    "attention": {"audit"},
    "render-surfaces": {"render"},
    "negative-control": {"test"},
    "playback-controls": {"test"},
    "final-still": {"audit", "render"},
    "answer-visibility": {"audit", "test"},
    "answer-contract": {"answer", "audit", "test"},
    "language-audio-alignment": {"audit", "test"},
}
SOURCE_POINTER_ROLES = {"source", "answer", "audit", "decision", "render", "test", "code"}
LEARNER_FIT_CRITERIA = {
    "language", "representations", "prerequisites", "reasoning-load", "response-mode",
}
FORBIDDEN_KEYS = {
    "content", "raw_text", "full_text", "ocr_text", "excerpt",
    "page_image", "base64", "blob", "binary", "password",
    "api_key", "service_role", "access_token", "refresh_token",
}
PRIVATE_PATH = re.compile(
    r"(?:^|(?<![A-Za-z0-9_:/\.]))(?:[A-Za-z]:[\\/]|\\\\|/(?!/)[^\s]+)"
)
EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}(?![\w.-])")
TOKEN_VALUE = re.compile(
    r"(?:sk-|ghp_|github_pat_|glpat-|xox[baprs]-|eyJ)[A-Za-z0-9_.-]{8,}",
    re.IGNORECASE,
)


def configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="backslashreplace")


def load(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError("ledger root must be an object")
    return value


def save(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def walk(value, location="$"):
    if isinstance(value, dict):
        for key, child in value.items():
            yield location, key, child
            yield from walk(child, f"{location}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from walk(child, f"{location}[{index}]")


def validate_evidence_entry(entry, where: str) -> tuple[list[str], set[str]]:
    errors: list[str] = []
    roles: set[str] = set()
    if not isinstance(entry, dict):
        return [f"{where} must be an object"], roles

    role = entry.get("role")
    if role not in EVIDENCE_ROLES:
        errors.append(f"{where}.role must be one of {sorted(EVIDENCE_ROLES)}")
    else:
        roles.add(role)

    locator = entry.get("locator")
    if not isinstance(locator, str) or not locator.strip():
        errors.append(f"{where}.locator must be a non-empty string")
    if role == "decision":
        actor = entry.get("actor")
        if not isinstance(actor, str) or not actor.strip():
            errors.append(f"{where}.actor is required for decision evidence")
    return errors, roles


def uses_source_records(ledger: dict) -> bool:
    return any(
        isinstance(item, dict) and bool(item.get("source_records"))
        for item in ledger.get("items", [])
    )


def load_source_context(ledger_path: Path, ledger: dict) -> tuple[dict | None, str | None]:
    value = ledger.get("source_memory")
    if not isinstance(value, str) or not value.strip():
        return None, "source_memory must be a non-empty path when source_records are used"
    path = Path(value).expanduser()
    if path.is_absolute():
        candidates = [path]
    else:
        candidates = [ledger_path.parent / path]
        candidates.extend(parent / path for parent in ledger_path.parent.parents)
    path = next((candidate for candidate in candidates if candidate.is_file()), candidates[0])
    path = path.resolve()
    try:
        catalog = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, f"source memory catalog not found: {path}"
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"source memory catalog cannot be read: {path}: {exc}"
    if not isinstance(catalog, dict):
        return None, f"source memory catalog root must be an object: {path}"
    return {"path": path, "catalog": catalog}, None


def resolve_catalog_source(context: dict, source: dict) -> Path:
    catalog_path = context["path"]
    catalog = context["catalog"]
    root_value = str(catalog.get("root", "")).strip()
    if root_value:
        root = Path(root_value).expanduser()
        if not root.is_absolute():
            root = catalog_path.parent / root
    else:
        root = catalog_path.parent
    source_path = Path(str(source.get("path", ""))).expanduser()
    if not source_path.is_absolute():
        source_path = root / source_path
    return source_path.resolve()


def verify_source_records(
    record_ids: list,
    context: dict,
    fingerprint_cache: dict[str, bool],
    where: str,
) -> list[str]:
    errors: list[str] = []
    catalog = context["catalog"]
    records = {
        str(record.get("id")): record
        for record in catalog.get("records", [])
        if isinstance(record, dict)
    }
    sources = {
        str(source.get("id")): source
        for source in catalog.get("sources", [])
        if isinstance(source, dict)
    }
    for record_id_value in record_ids:
        record_id = str(record_id_value).strip()
        record = records.get(record_id)
        if record is None:
            errors.append(f"{where}.source_records references unknown record: {record_id}")
            continue
        if record.get("status") != "verified":
            errors.append(
                f"{where}.source_records record is not verified: {record_id} "
                f"({record.get('status')})"
            )
            continue
        pointers = record.get("pointers")
        if not isinstance(pointers, list):
            errors.append(
                f"{where}.source_records record pointers must be an array: {record_id}"
            )
            continue
        evidence_pointers = []
        for pointer_index, pointer in enumerate(pointers):
            pointer_where = (
                f"{where}.source_records record {record_id} pointer[{pointer_index}]"
            )
            if not isinstance(pointer, dict):
                errors.append(f"{pointer_where} must be an object")
                continue
            role = pointer.get("role")
            if role != "note" and role not in SOURCE_POINTER_ROLES:
                errors.append(f"{pointer_where} has an invalid evidence role: {role}")
                continue
            if not str(pointer.get("locator", "")).strip():
                errors.append(f"{pointer_where} locator must be non-empty")
                continue
            if role in SOURCE_POINTER_ROLES:
                evidence_pointers.append(pointer)
        if not evidence_pointers:
            errors.append(f"{where}.source_records record lacks evidence pointers: {record_id}")
            continue
        for pointer in evidence_pointers:
            source_id = str(pointer.get("source_id", "")).strip()
            source = sources.get(source_id)
            if source is None:
                errors.append(
                    f"{where}.source_records record {record_id} references "
                    f"unknown source: {source_id}"
                )
                continue
            if source_id not in fingerprint_cache:
                actual = resolve_catalog_source(context, source)
                expected = str(source.get("sha256", ""))
                fingerprint_cache[source_id] = (
                    actual.is_file()
                    and bool(re.fullmatch(r"[0-9a-fA-F]{64}", expected))
                    and sha256_file(actual).casefold() == expected.casefold()
                )
            if not fingerprint_cache[source_id]:
                errors.append(
                    f"{where}.source_records source is missing or fingerprint changed: "
                    f"{source_id}"
                )
    return errors


def validate(
    ledger: dict,
    public: bool = False,
    source_context: dict | None = None,
    source_context_error: str | None = None,
) -> list[str]:
    errors: list[str] = []
    if ledger.get("version") != 1:
        errors.append("version must be 1")

    task = ledger.get("task")
    release_authority = ""
    learner_stage = ""
    task_domain = ""
    validator_version = ""
    gate_set_version = ""
    if not isinstance(task, dict):
        errors.append("task must be an object")
    else:
        for field in (
            "id", "title", "domain", "objective", "updated",
            "learner_stage", "release_authority", "gate_set_version",
            "validator_version",
        ):
            if not isinstance(task.get(field), str) or not task[field].strip():
                errors.append(f"task.{field} must be a non-empty string")
        release_authority = str(task.get("release_authority", "")).strip()
        learner_stage = str(task.get("learner_stage", "")).strip()
        task_domain = canonical_text(str(task.get("domain", "")))
        validator_version = str(task.get("validator_version", "")).strip()
        gate_set_version = str(task.get("gate_set_version", "")).strip()

    items = ledger.get("items")
    if not isinstance(items, list):
        errors.append("items must be an array")
        items = []

    item_ids: set[str] = set()
    work_keys: set[str] = set()
    fingerprint_cache: dict[str, bool] = {}
    if uses_source_records(ledger):
        if source_context_error:
            errors.append(source_context_error)
        elif source_context is None:
            errors.append(
                "source_records cannot be verified without a loaded source memory catalog"
            )
    for index, item in enumerate(items):
        where = f"items[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where} must be an object")
            continue

        item_id = item.get("id")
        if not isinstance(item_id, str) or not item_id.strip():
            errors.append(f"{where}.id must be a non-empty string")
        elif item_id in item_ids:
            errors.append(f"duplicate item id: {item_id}")
        else:
            item_ids.add(item_id)

        work_key = item.get("work_key")
        if not isinstance(work_key, str) or not work_key.strip():
            errors.append(f"{where}.work_key must be a non-empty string")
        elif work_key in work_keys:
            errors.append(f"duplicate work key: {work_key}")
        else:
            work_keys.add(work_key)

        work_status = item.get("work_status")
        evidence_status = item.get("evidence_status")
        release_status = item.get("release_status")
        if work_status not in WORK_STATUSES:
            errors.append(f"{where}.work_status must be one of {sorted(WORK_STATUSES)}")
        if evidence_status not in EVIDENCE_STATUSES:
            errors.append(f"{where}.evidence_status must be one of {sorted(EVIDENCE_STATUSES)}")
        if release_status not in RELEASE_STATUSES:
            errors.append(f"{where}.release_status must be one of {sorted(RELEASE_STATUSES)}")

        owner = item.get("owner")
        if not isinstance(owner, str) or not owner.strip():
            errors.append(f"{where}.owner must be a non-empty string")
            owner = ""
        else:
            owner = owner.strip()

        source_records = item.get("source_records")
        if not isinstance(source_records, list):
            errors.append(f"{where}.source_records must be an array")
            source_records = []
        elif source_records and source_context is not None:
            errors.extend(
                verify_source_records(
                    source_records, source_context, fingerprint_cache, where
                )
            )

        if task_domain in {"english", "language", "reading", "writing", "ela"}:
            authoring_mode = item.get("authoring_mode")
            if not isinstance(authoring_mode, str) or authoring_mode not in AUTHORING_MODES:
                errors.append(
                    f"{where}.authoring_mode must be one of "
                    f"{sorted(AUTHORING_MODES)} for English or language work"
                )
            elif authoring_mode in {"source-faithful", "licensed-adaptation"} and not source_records:
                errors.append(
                    f"{where} {authoring_mode} work requires verified source_records"
                )

        instructional_mode = item.get("instructional_mode")
        progressive_required_gates: set[str] = set()
        if (
            instructional_mode is not None
            and (
                not isinstance(instructional_mode, str)
                or instructional_mode not in INSTRUCTIONAL_MODES
            )
        ):
            errors.append(
                f"{where}.instructional_mode must be one of "
                f"{sorted(INSTRUCTIONAL_MODES)} when present"
            )
        if instructional_mode == "progressive-construction":
            progressive_required_gates.update(PROGRESSIVE_BASE_GATES)
            if validator_version != VALIDATOR_VERSION:
                errors.append(
                    f"{where} progressive construction requires task.validator_version "
                    f"{VALIDATOR_VERSION}"
                )
            if gate_set_version != GATE_SET_VERSION:
                errors.append(
                    f"{where} progressive construction requires task.gate_set_version "
                    f"{GATE_SET_VERSION}"
                )

            delivery_surfaces = item.get("delivery_surfaces")
            surface_set: set[str] = set()
            if not isinstance(delivery_surfaces, list) or not delivery_surfaces:
                errors.append(
                    f"{where}.delivery_surfaces must be a non-empty array for "
                    "progressive construction"
                )
            else:
                for surface in delivery_surfaces:
                    if not isinstance(surface, str) or surface not in PROGRESSIVE_SURFACES:
                        errors.append(
                            f"{where}.delivery_surfaces contains unsupported surface: "
                            f"{surface!r}"
                        )
                    else:
                        surface_set.add(surface)
                if len(surface_set) != len(delivery_surfaces):
                    errors.append(f"{where}.delivery_surfaces must not contain duplicates")

            if "interactive" in surface_set:
                progressive_required_gates.add("playback-controls")
            if surface_set & {"instruction-print", "answer-key-print"}:
                progressive_required_gates.add("final-still")
            if "learner-print" in surface_set:
                progressive_required_gates.add("answer-visibility")

            requires_response = item.get("requires_response")
            if type(requires_response) is not bool:
                errors.append(
                    f"{where}.requires_response must be true or false for "
                    "progressive construction"
                )
            elif requires_response:
                progressive_required_gates.add("answer-contract")
                if "interactive" in surface_set:
                    progressive_required_gates.add("answer-visibility")

            contains_answer_steps = item.get("contains_answer_steps")
            if type(contains_answer_steps) is not bool:
                errors.append(
                    f"{where}.contains_answer_steps must be true or false for "
                    "progressive construction"
                )
            elif contains_answer_steps:
                progressive_required_gates.add("answer-contract")
                if "interactive" in surface_set:
                    progressive_required_gates.add("answer-visibility")

            has_automated_checks = item.get("has_automated_checks")
            if type(has_automated_checks) is not bool:
                errors.append(
                    f"{where}.has_automated_checks must be true or false for "
                    "progressive construction"
                )
            elif has_automated_checks:
                progressive_required_gates.add("negative-control")

            audio_role = item.get("audio_role")
            if not isinstance(audio_role, str) or audio_role not in AUDIO_ROLES:
                errors.append(
                    f"{where}.audio_role must be one of {sorted(AUDIO_ROLES)} for "
                    "progressive construction"
                )
            elif audio_role != "none":
                progressive_required_gates.add("language-audio-alignment")

        needs_reason = (
            work_status == "blocked"
            or evidence_status in {"conflict", "stale", "superseded", "excluded"}
            or release_status == "revoked"
        )
        if needs_reason and not str(item.get("reason", "")).strip():
            errors.append(f"{where} blocked/conflict/stale/history/revoked state requires a reason")

        claims = item.get("claims")
        if not isinstance(claims, list):
            errors.append(f"{where}.claims must be an array")
            claims = []
        claim_ids: set[str] = set()
        has_supported_claim = False
        has_approval = False
        has_deployment = False
        for claim_index, claim in enumerate(claims):
            claim_where = f"{where}.claims[{claim_index}]"
            if not isinstance(claim, dict):
                errors.append(f"{claim_where} must be an object")
                continue
            claim_id = claim.get("id")
            if not isinstance(claim_id, str) or not claim_id.strip():
                errors.append(f"{claim_where}.id must be a non-empty string")
            elif claim_id in claim_ids:
                errors.append(f"{where} has duplicate claim id: {claim_id}")
            else:
                claim_ids.add(claim_id)
            if claim.get("contract") not in RESULT_CONTRACTS:
                errors.append(f"{claim_where}.contract must be one of {sorted(RESULT_CONTRACTS)}")
            if not isinstance(claim.get("verifier"), str) or not claim["verifier"].strip():
                errors.append(f"{claim_where}.verifier must be a non-empty string")

            claim_evidence = claim.get("evidence")
            if not isinstance(claim_evidence, list):
                errors.append(f"{claim_where}.evidence must be an array")
                claim_evidence = []
            for evidence_index, entry in enumerate(claim_evidence):
                entry_where = f"{claim_where}.evidence[{evidence_index}]"
                entry_errors, roles = validate_evidence_entry(entry, entry_where)
                errors.extend(entry_errors)
                if roles - {"note"}:
                    has_supported_claim = True

        gates = item.get("gates")
        if not isinstance(gates, list):
            errors.append(f"{where}.gates must be an array")
            gates = []
        gate_ids: set[str] = set()
        required_pass = True
        required_gate_count = 0
        has_source_pass = False
        has_required_learner_fit = False
        has_required_rights = False
        gate_required: dict[str, bool] = {}
        gate_statuses: dict[str, str] = {}
        gate_roles: dict[str, set[str]] = {}
        for gate_index, gate in enumerate(gates):
            gate_where = f"{where}.gates[{gate_index}]"
            if not isinstance(gate, dict):
                errors.append(f"{gate_where} must be an object")
                required_pass = False
                continue
            gate_id = gate.get("id")
            if not isinstance(gate_id, str) or not gate_id.strip():
                errors.append(f"{gate_where}.id must be a non-empty string")
            elif gate_id in gate_ids:
                errors.append(f"{where} has duplicate gate id: {gate_id}")
            else:
                gate_ids.add(gate_id)
                gate_required[gate_id] = gate.get("required", True)
                gate_statuses[gate_id] = gate.get("status")
                gate_roles[gate_id] = set()

            if gate_id == "learner-fit":
                if gate.get("required", True):
                    has_required_learner_fit = True
                else:
                    errors.append(f"{gate_where} learner-fit gate must be required")
            if gate_id == "rights":
                if gate.get("required", True):
                    has_required_rights = True
                else:
                    errors.append(f"{gate_where} rights gate must be required")

            gate_status = gate.get("status")
            if gate_status not in GATE_STATUSES:
                errors.append(f"{gate_where}.status must be one of {sorted(GATE_STATUSES)}")
            if gate.get("required", True):
                required_gate_count += 1
                if gate_status != "pass":
                    required_pass = False

            gate_evidence = gate.get("evidence")
            if not isinstance(gate_evidence, list):
                errors.append(f"{gate_where}.evidence must be an array")
                gate_evidence = []
            non_note = False
            learner_fit_review = False
            rights_review = False
            for evidence_index, entry in enumerate(gate_evidence):
                entry_where = f"{gate_where}.evidence[{evidence_index}]"
                entry_errors, roles = validate_evidence_entry(entry, entry_where)
                errors.extend(entry_errors)
                if isinstance(gate_id, str) and gate_id in gate_roles:
                    gate_roles[gate_id].update(roles)
                if roles - {"note"}:
                    non_note = True
                if gate_id == "learner-fit" and roles & {"audit", "test"}:
                    evidence_stage = str(entry.get("learner_stage", "")).strip()
                    criteria = entry.get("criteria")
                    if canonical_text(evidence_stage) != canonical_text(learner_stage):
                        errors.append(
                            f"{entry_where} learner-fit evidence must name the exact "
                            "task learner_stage"
                        )
                    if not isinstance(criteria, list) or not all(
                        isinstance(value, str) and value.strip() for value in criteria
                    ):
                        errors.append(
                            f"{entry_where} learner-fit criteria must be a non-empty "
                            "string array"
                        )
                        criteria_set = set()
                    else:
                        criteria_set = {canonical_text(value) for value in criteria}
                    missing_criteria = sorted(LEARNER_FIT_CRITERIA - criteria_set)
                    if missing_criteria:
                        errors.append(
                            f"{entry_where} learner-fit evidence is missing criteria: "
                            f"{', '.join(missing_criteria)}"
                        )
                    if (
                        canonical_text(evidence_stage) == canonical_text(learner_stage)
                        and not missing_criteria
                    ):
                        learner_fit_review = True
                if gate_id == "rights" and roles & {"audit", "decision", "source"}:
                    rights_review = True
                if "decision" in roles:
                    actor = str(entry.get("actor", "")).strip()
                    actor_key = canonical_text(actor)
                    owner_key = canonical_text(owner)
                    authority_key = canonical_text(release_authority)
                    if actor_key and actor_key == owner_key:
                        errors.append(
                            f"{entry_where} self-approval is not allowed: {actor}"
                        )
                    has_approval = has_approval or (
                        gate_status == "pass"
                        and bool(actor_key)
                        and actor_key == authority_key
                        and actor_key != owner_key
                    )
                has_deployment = has_deployment or (
                    "deployment" in roles and gate_status == "pass"
                )
                if "source" in roles and gate_status == "pass":
                    has_source_pass = True
            if gate_status == "pass" and not non_note:
                errors.append(f"{gate_where} passes without non-note evidence")
            if gate_id == "learner-fit" and gate_status == "pass" and not learner_fit_review:
                errors.append(
                    f"{gate_where} learner-fit pass requires audit or test evidence"
                )
            if gate_id == "rights" and gate_status == "pass" and not rights_review:
                errors.append(
                    f"{gate_where} rights pass requires audit, decision, or source evidence"
                )

        for gate_id in sorted(progressive_required_gates):
            if gate_id not in gate_ids:
                errors.append(
                    f"{where} progressive construction requires a required "
                    f"{gate_id} gate"
                )
                continue
            if not gate_required.get(gate_id, False):
                errors.append(
                    f"{where} progressive construction gate {gate_id} must be required"
                )
            allowed_roles = PROGRESSIVE_GATE_EVIDENCE_ROLES[gate_id]
            if (
                gate_statuses.get(gate_id) == "pass"
                and not (gate_roles.get(gate_id, set()) & allowed_roles)
            ):
                errors.append(
                    f"{where} progressive construction gate {gate_id} pass requires "
                    f"evidence role from {sorted(allowed_roles)}"
                )

        if (
            evidence_status == "verified"
            or release_status in {"eligible", "approved", "published"}
        ) and not has_required_learner_fit:
            errors.append(
                f"{where} verified or releasable learner-facing work requires "
                "a required learner-fit gate"
            )
        if (
            task_domain in {"english", "language", "reading", "writing", "ela"}
            and (
                evidence_status == "verified"
                or release_status in {"eligible", "approved", "published"}
            )
            and not has_required_rights
        ):
            errors.append(
                f"{where} verified or releasable English or language work requires "
                "a required rights gate"
            )

        if evidence_status == "verified":
            if required_gate_count == 0:
                errors.append(f"{where} verified evidence requires at least one required gate")
            elif not required_pass:
                errors.append(f"{where} verified evidence requires every required gate to pass")
            if not (has_supported_claim or has_source_pass):
                errors.append(f"{where} verified evidence lacks a supported claim or passed source evidence")

        if release_status in {"eligible", "approved", "published"}:
            if work_status != "complete":
                errors.append(f"{where} release {release_status} requires complete work")
            if evidence_status != "verified":
                errors.append(f"{where} release {release_status} requires verified evidence")
            if required_gate_count == 0 or not required_pass:
                errors.append(f"{where} release {release_status} requires every required gate to pass")
        if release_status in {"approved", "published"} and not has_approval:
            errors.append(
                f"{where} release {release_status} lacks decision evidence from "
                f"the named release authority"
            )
        if release_status == "published" and not has_deployment:
            errors.append(f"{where} published release lacks deployment/delivery evidence")
        if (
            work_status == "blocked"
            or evidence_status in {"conflict", "stale", "superseded", "excluded"}
        ) and release_status not in {"locked", "revoked"}:
            errors.append(f"{where} non-releasable work/evidence state must keep release locked or revoked")

    for location, key, child in walk(ledger):
        if str(key).casefold() in FORBIDDEN_KEYS:
            errors.append(f"forbidden payload field at {location}.{key}")
        if public and isinstance(child, str):
            stripped = child.strip()
            if PRIVATE_PATH.search(stripped):
                errors.append(f"private absolute path at {location}.{key}")
            if EMAIL.search(stripped):
                errors.append(f"email-like identifier at {location}.{key}")
            if TOKEN_VALUE.search(stripped):
                errors.append(f"token-like value at {location}.{key}")
    return errors


def command_init(args) -> int:
    path = Path(args.path)
    if path.exists() and not args.force:
        raise FileExistsError(f"ledger already exists: {path}")
    source_memory = Path(args.source_memory).expanduser()
    if source_memory.is_absolute():
        stored_source_memory = str(source_memory.resolve())
    else:
        source_memory = (Path.cwd() / source_memory).resolve()
        try:
            stored_source_memory = Path(
                os.path.relpath(source_memory, path.resolve().parent)
            ).as_posix()
        except ValueError:
            stored_source_memory = str(source_memory)
    ledger = {
        "version": 1,
        "task": {
            "id": args.id,
            "title": args.title,
            "domain": args.domain,
            "objective": args.objective,
            "learner_stage": args.learner_stage,
            "release_authority": args.release_authority,
            "updated": date.today().isoformat(),
            "gate_set_version": args.gate_set_version,
            "validator_version": args.validator_version,
        },
        "source_memory": stored_source_memory,
        "items": [],
    }
    save(path, ledger)
    print(f"Created: {path}")
    return 0


def command_check(args) -> int:
    path = Path(args.path).resolve()
    ledger = load(path)
    context = None
    context_error = None
    if uses_source_records(ledger):
        context, context_error = load_source_context(path, ledger)
    errors = validate(ledger, args.public, context, context_error)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"OK: {args.path}")
    return 0


def command_summary(args) -> int:
    path = Path(args.path).resolve()
    ledger = load(path)
    context = None
    context_error = None
    if uses_source_records(ledger):
        context, context_error = load_source_context(path, ledger)
    work_counts = {status: 0 for status in sorted(WORK_STATUSES)}
    evidence_counts = {status: 0 for status in sorted(EVIDENCE_STATUSES)}
    release_counts = {status: 0 for status in sorted(RELEASE_STATUSES)}
    gate_counts = {status: 0 for status in sorted(GATE_STATUSES)}
    for item in ledger.get("items", []):
        if item.get("work_status") in work_counts:
            work_counts[item["work_status"]] += 1
        if item.get("evidence_status") in evidence_counts:
            evidence_counts[item["evidence_status"]] += 1
        if item.get("release_status") in release_counts:
            release_counts[item["release_status"]] += 1
        for gate in item.get("gates", []):
            if gate.get("status") in gate_counts:
                gate_counts[gate["status"]] += 1
    output = {
        "task": ledger.get("task", {}),
        "work": work_counts,
        "evidence": evidence_counts,
        "release": release_counts,
        "gates": gate_counts,
        "errors": validate(ledger, False, context, context_error),
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 1 if output["errors"] else 0


def canonical_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value)
    return re.sub(r"\s+", " ", normalized.strip()).casefold()


def canonical_identity(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value)
    return re.sub(r"\s+", " ", normalized.strip())


def task_contract_hash(args) -> str:
    domain = canonical_text(args.domain)
    if (
        domain in {"english", "language", "reading", "writing", "ela"}
        and args.authoring_mode not in AUTHORING_MODES
    ):
        raise ValueError(
            "English or language work keys require --authoring-mode "
            "source-faithful, newly-authored, or licensed-adaptation"
        )
    contract = {
        "domain": domain,
        "objective": canonical_text(args.objective),
        "learner_stage": canonical_text(args.learner_stage),
        "release_authority": canonical_identity(args.release_authority),
        "authoring_mode": args.authoring_mode,
        "instructional_mode": args.instructional_mode,
        "delivery_surfaces": sorted(set(args.delivery_surface)),
        "requires_response": args.requires_response,
        "contains_answer_steps": args.contains_answer_steps,
        "audio_role": args.audio_role,
        "has_automated_checks": args.has_automated_checks,
        "exclusions": sorted(
            {canonical_text(value) for value in args.exclusion if value.strip()}
        ),
        "authorized_actions": sorted(
            {
                canonical_text(value)
                for value in args.authorized_action
                if value.strip()
            }
        ),
        "approval_boundary": canonical_text(args.approval_boundary),
        "definition_of_done": canonical_text(args.definition_of_done),
    }
    encoded = json.dumps(
        contract, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def make_work_key(args) -> str:
    payload = {
        "task_contract_hash": task_contract_hash(args),
        "repository": canonical_identity(args.repository),
        "module": canonical_identity(args.module),
        "sources": sorted(
            {canonical_identity(value) for value in args.source if value.strip()}
        ),
        "gate_set_version": canonical_identity(args.gate_set_version),
    }
    encoded = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def command_work_key(args) -> int:
    try:
        print(make_work_key(args))
        return 0
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 2


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)

    init = commands.add_parser("init", help="create an empty pipeline ledger")
    init.add_argument("path")
    init.add_argument("--id", required=True)
    init.add_argument("--title", required=True)
    init.add_argument("--domain", required=True)
    init.add_argument("--objective", required=True)
    init.add_argument("--learner-stage", required=True)
    init.add_argument("--release-authority", required=True)
    init.add_argument("--source-memory", default=".source-memory/source-memory.json")
    init.add_argument("--gate-set-version", default=GATE_SET_VERSION)
    init.add_argument("--validator-version", default=VALIDATOR_VERSION)
    init.add_argument("--force", action="store_true")
    init.set_defaults(func=command_init)

    check = commands.add_parser("check", help="validate a pipeline ledger")
    check.add_argument("path")
    check.add_argument("--public", action="store_true")
    check.set_defaults(func=command_check)

    summary = commands.add_parser("summary", help="summarize states and validate")
    summary.add_argument("path")
    summary.set_defaults(func=command_summary)

    work_key = commands.add_parser("work-key", help="derive a stable duplicate-work key")
    work_key.add_argument("--objective", required=True)
    work_key.add_argument("--domain", required=True)
    work_key.add_argument("--learner-stage", required=True)
    work_key.add_argument("--release-authority", required=True)
    work_key.add_argument(
        "--authoring-mode",
        choices=["not-applicable", *sorted(AUTHORING_MODES)],
        default="not-applicable",
    )
    work_key.add_argument(
        "--instructional-mode",
        choices=["not-applicable", *sorted(INSTRUCTIONAL_MODES)],
        default="not-applicable",
    )
    work_key.add_argument(
        "--delivery-surface",
        choices=sorted(PROGRESSIVE_SURFACES),
        action="append",
        default=[],
    )
    work_key.add_argument(
        "--requires-response",
        choices=["not-applicable", "true", "false"],
        default="not-applicable",
    )
    work_key.add_argument(
        "--contains-answer-steps",
        choices=["not-applicable", "true", "false"],
        default="not-applicable",
    )
    work_key.add_argument(
        "--audio-role",
        choices=["not-applicable", *sorted(AUDIO_ROLES)],
        default="not-applicable",
    )
    work_key.add_argument(
        "--has-automated-checks",
        choices=["not-applicable", "true", "false"],
        default="not-applicable",
    )
    work_key.add_argument("--exclusion", action="append", default=[])
    work_key.add_argument("--authorized-action", action="append", default=[])
    work_key.add_argument("--approval-boundary", required=True)
    work_key.add_argument("--definition-of-done", required=True)
    work_key.add_argument("--repository", required=True)
    work_key.add_argument("--module", required=True)
    work_key.add_argument("--source", action="append", default=[])
    work_key.add_argument("--gate-set-version", default=GATE_SET_VERSION)
    work_key.set_defaults(func=command_work_key)
    return root


def main() -> int:
    configure_utf8_stdio()
    args = parser().parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
