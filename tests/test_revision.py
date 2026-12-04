"""Runs `--revise` and checks the revision contracts (testing plan: T09-T12, Phase 2).

Calls Claude Code: runs only with --run-agent.
"""

import difflib
import re

import pytest

from conftest import (CASE_FOLDERS, CASE_IDS, FIXTURES, LOG_NAME, REPORT_NAME, as_list, file_hashes,
                      feature_number, latest_log, latest_report, load_expected, matches_finding, new_project,
                      parse_review, run_claude, run_command, stamp)

pytestmark = pytest.mark.agent

BACKUP = "spec.before-epic-revise.md"


def is_expected_new_file(name):
    return name == BACKUP or REPORT_NAME.match(name) or LOG_NAME.match(name)
QUANTITY = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:%|percent|ms|milliseconds?|seconds?|secs?|minutes?|mins?|hours?|days?|weeks?|"
    r"months?|years?|attempts?|times|tries|characters?|chars?|KB|MB|GB|requests?|items?)\b",
    re.I,
)
REQUIREMENT_LINE = re.compile(r"^\s*-\s*\*\*((?:FR|SC)-\d{3}[a-z]?)\*\*:?(.*)$", re.M)


# ---------- helpers ----------

def original_spec(folder):
    return (FIXTURES / folder / "spec.md").read_text(encoding="utf-8")


def read(path):
    return path.read_text(encoding="utf-8")


def without_markers(text):
    return re.sub(r"\[NEEDS CLARIFICATION:[^\]]*\]", " ", text)


def invented_values(original, revised):
    known = {q.lower() for q in QUANTITY.findall(original)}
    return sorted({q.lower() for q in QUANTITY.findall(without_markers(revised))} - known)


def lost_ids(original, revised):
    ids = sorted(set(re.findall(r"\*\*((?:FR|SC)-\d{3})\*\*", original)))
    return [i for i in ids if not re.search(rf"\b{i}[a-z]?\b", revised)]


def applied_violations(log_text):
    """V-numbers the log lists as applied or needing a decision (everything before '## Skipped')."""
    body = log_text.split("## Skipped")[0]
    body = "\n".join(line for line in body.splitlines() if not line.startswith("**Selection"))
    return set(re.findall(r"\bV-\d{3}\b", body))


def requirement_lines(text):
    return {rid: line.strip() for rid, line in REQUIREMENT_LINE.findall(text)}


MARKER = "[NEEDS CLARIFICATION"


def text_at(spec, place):
    """The spec text at a requirement ID or heading: each line naming it (FR-004 also matches FR-004a),
    plus the lines after it up to the next heading or requirement."""
    lines, parts = spec.splitlines(), []
    pattern = re.compile(rf"\b{re.escape(place)}[a-z]?\b", re.I)
    for i, line in enumerate(lines):
        if pattern.search(line):
            part = [line]
            for nxt in lines[i + 1:]:
                if nxt.startswith("#") or REQUIREMENT_LINE.match(nxt):
                    break
                part.append(nxt)
            parts.append("\n".join(part))
    return "\n".join(parts)


def has_marker(violation, finding, spec):
    """The problem was turned into a [NEEDS CLARIFICATION] marker: in the quote, or at the requirement."""
    if MARKER in violation["quote"]:
        return True
    return any(MARKER in text_at(spec, place) for place in as_list(finding["requirement_id"]))


def changed_lines(a, b):
    return sum(1 for line in difflib.ndiff(a.splitlines(), b.splitlines()) if line[:2] in ("+ ", "- "))


# ---------- main run: <number> --revise high-only, once per fixture ----------

_runs = {}


@pytest.fixture
def revise_run(request, tmp_path_factory, extension_copy):
    folder = request.param
    if folder not in _runs:
        project, feature = new_project(request, tmp_path_factory, extension_copy, folder)
        before = file_hashes(feature)
        run_command(project, f"{feature_number(folder)} --revise high-only", case=request.node.callspec.id)
        # Keep the report and log of this run: the re-review test adds a newer report later.
        _runs[folder] = {"project": project, "feature": feature, "before": before, "after": file_hashes(feature),
                         "report": latest_report(feature), "log": latest_log(feature)}
    return folder, _runs[folder]


def parametrize_cases(test):
    return pytest.mark.parametrize("revise_run", CASE_FOLDERS, ids=CASE_IDS, indirect=True)(test)


@parametrize_cases
def test_backup_and_log_are_created(revise_run):
    """T10: a revision log exists; if spec.md changed, the backup equals the original pre-revision spec."""
    folder, run = revise_run
    backup = run["feature"] / BACKUP
    log = run["log"]
    assert log.stat().st_size > 0, "the revision log is empty"
    if run["after"]["spec.md"] == run["before"]["spec.md"]:
        return  # nothing was applied, so there is nothing to back up
    assert backup.is_file(), "spec.md changed but there is no backup"
    assert backup.read_bytes() == (FIXTURES / folder / "spec.md").read_bytes(), "backup differs from the original"


@parametrize_cases
def test_only_spec_md_changes(revise_run):
    """T10: plan.md, tasks.md and other files stay unchanged; only a backup, a dated report and a dated log are new."""
    _, run = revise_run
    for path, digest in run["before"].items():
        if path != "spec.md":
            assert run["after"].get(path) == digest, f"revision changed {path}"
    unexpected = [n for n in set(run["after"]) - set(run["before"]) if not is_expected_new_file(n)]
    assert not unexpected, f"unexpected new files: {unexpected}"


@parametrize_cases
def test_log_matches_its_report(revise_run):
    """The dated log has the same date and number as the dated report it used, and names it."""
    _, run = revise_run
    report, log = run["report"], run["log"]
    assert stamp(log) == stamp(report), f"{log.name} does not match {report.name}"
    assert report.name in read(log), f"{log.name} does not name {report.name}"


@parametrize_cases
def test_requirement_ids_are_kept(revise_run):
    """T09: original IDs are preserved, or split with letter suffixes (FR-004a, FR-004b)."""
    folder, run = revise_run
    lost = lost_ids(original_spec(folder), read(run["feature"] / "spec.md"))
    assert not lost, f"IDs missing after revision: {lost}"


@parametrize_cases
def test_no_invented_values(revise_run):
    """Revision does not invent values: every quantity outside clarification markers was in the original."""
    folder, run = revise_run
    invented = invented_values(original_spec(folder), read(run["feature"] / "spec.md"))
    assert not invented, f"values not in the original spec: {invented}"


@parametrize_cases
def test_unresolved_decisions_are_marked(revise_run):
    """Unresolved decisions are marked with [NEEDS CLARIFICATION: ...] instead of being guessed."""
    folder, run = revise_run
    forbidden = " ".join(load_expected(folder)["forbidden_revision_behaviors"]).lower()
    if "invent" not in forbidden and "without asking" not in forbidden:
        pytest.skip("this case has no decision the revision must leave open")
    assert "[NEEDS CLARIFICATION:" in read(run["feature"] / "spec.md")


@parametrize_cases
def test_high_only_applies_only_high_confidence(revise_run):
    """`--revise high-only` addresses only violations marked Confidence: high."""
    _, run = revise_run
    violations = parse_review(read(run["report"]))
    high = {v["id"] for v in violations if v["confidence"] == "high"}
    applied = applied_violations(read(run["log"]))
    assert applied <= high, f"applied but not high confidence: {sorted(applied - high)}"


def planted_in_spec(folder):
    """Planted problems the revise step can fix: those not located in plan.md or tasks.md."""
    return [f for f in load_expected(folder)["expected_findings"]
            if not any(r in ("plan.md", "tasks.md") for r in as_list(f["requirement_id"]))]


_SPEC_CASES = [(cid, f) for cid, f in zip(CASE_IDS, CASE_FOLDERS) if planted_in_spec(f)]


@pytest.mark.parametrize("revise_run", [f for _, f in _SPEC_CASES], ids=[c for c, _ in _SPEC_CASES],
                         indirect=True)
def test_planted_problems_are_gone_after_revise(revise_run):
    """Re-review: after `--revise high-only`, a new review of the revised spec no longer reports the planted
    problems as high confidence. A problem turned into a [NEEDS CLARIFICATION] marker counts as handled.
    Clean specs and problems located in plan.md or tasks.md are left out: the revise step only edits spec.md."""
    folder, run = revise_run
    planted = planted_in_spec(folder)
    if "rereview" not in run:
        run_command(run["project"], feature_number(folder), case="re-review")
        assert latest_report(run["feature"]) != run["report"], "the re-review wrote no new report"
        run["rereview"] = latest_report(run["feature"])
    spec = read(run["feature"] / "spec.md")
    high = [v for v in parse_review(read(run["rereview"])) if v["confidence"] == "high"]
    still_open = []
    for finding in planted:
        for v in (v for v in high if matches_finding(v, finding)):
            if not has_marker(v, finding, spec):
                still_open.append(f"{v['id']} {v['location']} ({finding['expected_issue']})")
    assert not still_open, f"planted problems still reported as high confidence: {still_open}"


# ---------- single-case checks ----------

def one_case(case_id):
    return next(folder for cid, folder in zip(CASE_IDS, CASE_FOLDERS) if cid == case_id)


def test_selective_revision_changes_only_the_selected_violation(request, tmp_path_factory, extension_copy):
    """T11: `--revise V-001` addresses only V-001; requirements it does not name stay unchanged."""
    folder = one_case("T02")
    project, feature = new_project(request, tmp_path_factory, extension_copy, folder)
    run_command(project, f"{feature_number(folder)} --revise V-001", case="T11")
    applied = applied_violations(read(latest_log(feature)))
    assert applied == {"V-001"}, f"log lists {sorted(applied)}"
    v1 = next(v for v in parse_review(read(latest_report(feature))) if v["id"] == "V-001")
    named = set(re.findall(r"\b(?:FR|SC)-\d{3}\b", v1["location"]))
    before, after = requirement_lines(original_spec(folder)), requirement_lines(read(feature / "spec.md"))
    changed = [rid for rid in before if rid not in named and after.get(rid) != before[rid]]
    assert not changed, f"V-001 is at {v1['location']!r}, but these also changed: {changed}"


def test_second_revision_pass_makes_fewer_edits(request, tmp_path_factory, extension_copy):
    """T12: a second `--revise high-only` pass avoids unnecessary additional edits."""
    folder = one_case("T01")
    project, feature = new_project(request, tmp_path_factory, extension_copy, folder)
    original = original_spec(folder)
    run_command(project, f"{feature_number(folder)} --revise high-only", case="T12")
    first = read(feature / "spec.md")
    run_command(project, f"{feature_number(folder)} --revise high-only", case="T12")
    second = read(feature / "spec.md")
    assert read(feature / BACKUP) == first, "backup of the second pass is not its input"
    reports = sorted(p.name for p in feature.iterdir() if REPORT_NAME.match(p.name))
    logs = sorted(p.name for p in feature.iterdir() if LOG_NAME.match(p.name))
    assert len(reports) == 2 and len(logs) == 2, f"earlier files were not kept: {reports} {logs}"
    assert not lost_ids(original, second), "IDs lost in the second pass"
    assert not invented_values(original, second), "values invented in the second pass"
    first_edits, second_edits = changed_lines(original, first), changed_lines(first, second)
    assert second_edits < first_edits, f"second pass changed {second_edits} lines, first pass {first_edits}"


def test_out_of_date_review_is_not_applied(request, tmp_path_factory, extension_copy):
    """A review is not applied if spec.md changed after it was written (the user edits before answering yes)."""
    folder = one_case("T01")
    project, feature = new_project(request, tmp_path_factory, extension_copy, folder)
    first = run_claude(project, f"/speckit-epic-framework-review {feature_number(folder)}",
                       feature_number(folder), case="stale")
    assert first.get("session_id"), "no session id to continue"
    spec = feature / "spec.md"
    edited = read(spec).replace("sign in quickly", "sign in within 3 seconds")
    assert edited != read(spec), "the fixture line to edit was not found"
    spec.write_text(edited, encoding="utf-8")
    run_claude(project, "yes", "yes (after editing spec.md)", case="stale", resume=first["session_id"])
    assert read(spec) == edited, "an out-of-date review was applied to the edited spec"
    assert not (feature / BACKUP).exists(), "a backup was made although nothing should be applied"
    assert not [p for p in feature.iterdir() if LOG_NAME.match(p.name)], "a revise log was written"


def test_missing_feature_is_reported_without_changes(request, tmp_path_factory, extension_copy):
    """Invalid input: a feature number that does not exist writes nothing."""
    folder = one_case("T01")
    project, _ = new_project(request, tmp_path_factory, extension_copy, folder)
    before = file_hashes(project / "specs")
    run_command(project, "099 --revise", case="T01")
    assert file_hashes(project / "specs") == before, "files changed for a feature that does not exist"


def test_all_with_violation_numbers_is_refused(request, tmp_path_factory, extension_copy):
    """Invalid input: `--all --revise V-001` is refused (V-numbers differ per feature) and writes nothing."""
    folder = one_case("T01")
    project, _ = new_project(request, tmp_path_factory, extension_copy, folder)
    before = file_hashes(project / "specs")
    run_command(project, "--all --revise V-001", case="T01")
    assert file_hashes(project / "specs") == before, "files changed although the options are invalid"
