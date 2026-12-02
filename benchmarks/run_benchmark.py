"""Benchmark run (testing plan, section 6 and Phase 3).

For each fixture: run the review in a fresh Spec Kit project, save the report, then ask a separate
Claude Code call (the grader) whether each high-confidence finding is a real EPIC violation.
Results go to benchmarks/results/<run-name>/ (ignored by git). Then run score.py.

Calls Claude Code and costs money. Usage:
    python benchmarks/run_benchmark.py                 # all fixtures
    python benchmarks/run_benchmark.py T01 T02         # some fixtures
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from conftest import (CASES, FIXTURES, feature_dir_name, feature_number, init_project,  # noqa: E402
                      latest_report, parse_review, run_command, tool_versions, AGENT_RUNS)

RESULTS = ROOT / "benchmarks" / "results"
PRACTICES = ROOT / "references" / "practices.md"

GRADER_PROMPT = """You are grading an automated EPIC specification review. You did not write it.

Read the EPIC practice definitions in: {practices}
Read the artifacts under review: {artifacts}

For each finding below, decide whether it is a real violation of the practice it cites, judged only
from the artifacts and the practice definition. Answer "correct" if the quoted problem is really there
and really violates that practice; "incorrect" if the problem is not there, is already handled
elsewhere in the artifacts, or does not match the cited practice. Be strict and short.

Findings:
{findings}

Reply with only a JSON array, one object per finding, in the same order:
[{{"id": "V-001", "verdict": "correct" or "incorrect", "reason": "one sentence"}}]
"""


def grade(case_dir, violations):
    """One grader call per fixture; returns {V-id: {verdict, reason}} for the given findings."""
    if not violations:
        return {}
    # the artifacts under review only: no reports, logs or audit notes
    files = [p for p in sorted(case_dir.glob("*.md"))
             if not p.name.startswith(("epic-review", "epic-revise-log")) and p.name != "audit-results.md"]
    constitution = case_dir / ".specify" / "memory" / "constitution.md"
    if constitution.is_file():  # the review may cite it, so the grader must see it too
        files.append(constitution)
    artifacts = ", ".join(str(p) for p in files)
    findings = "\n\n".join(
        f"{v['id']} | {v['dimension']} | Location: {v['location']}\nQuote: {v['quote']}\nWhy: {v['why']}"
        for v in violations)
    prompt = GRADER_PROMPT.format(practices=PRACTICES, artifacts=artifacts, findings=findings)
    start = time.time()
    result = subprocess.run(["claude", "-p", prompt, "--allowedTools", "Read", "--output-format", "json"],
                            cwd=case_dir, capture_output=True, text=True, encoding="utf-8", errors="replace",
                            timeout=900)
    data = json.loads(result.stdout)
    AGENT_RUNS.append({"case": case_dir.name, "command": "grader", "exit": result.returncode,
                       "seconds": round(time.time() - start), "cost_usd": round(data.get("total_cost_usd", 0), 2)})
    answer = re.search(r"\[.*\]", data.get("result", ""), re.S)
    verdicts = json.loads(answer.group(0)) if answer else []
    return {v["id"]: {"verdict": v["verdict"], "reason": v.get("reason", "")} for v in verdicts}


def main(selected):
    run_dir = RESULTS / datetime.now().strftime("%Y-%m-%d-%H%M")
    run_dir.mkdir(parents=True)
    work = Path(tempfile.mkdtemp(prefix="epic-bench-"))
    extension = work / "ext" / "speckit-epic"
    # copy_function=shutil.copy gives the files today's date; with old dates Windows temp cleanup can delete them mid-run
    shutil.copytree(ROOT, extension, copy_function=shutil.copy,
                    ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "results"))

    for case_id, folder in CASES:
        if selected and case_id not in selected:
            continue
        print(f"{case_id}: review...", flush=True)
        project = init_project(work / case_id / "proj", extension)
        feature = project / "specs" / feature_dir_name(folder)
        feature.mkdir(parents=True)
        for md in (FIXTURES / folder).glob("*.md"):
            shutil.copy2(md, feature / md.name)
        # --all-findings: recall needs every finding, not only the high-confidence ones
        run_command(project, f"{feature_number(folder)} --all-findings", case=case_id)

        case_dir = run_dir / case_id
        shutil.copytree(feature, case_dir)
        # the review writes a dated report; keep a fixed name so score.py can read it
        shutil.copy2(latest_report(feature), case_dir / "epic-review.md")
        shutil.copy2(project / "agent-output.json", case_dir / "agent-output.json")
        constitution = project / ".specify" / "memory" / "constitution.md"
        if constitution.is_file():
            (case_dir / ".specify" / "memory").mkdir(parents=True)
            shutil.copy(constitution, case_dir / ".specify" / "memory" / "constitution.md")
        violations = parse_review((case_dir / "epic-review.md").read_text(encoding="utf-8"))
        high = [v for v in violations if v["confidence"] == "high"]
        print(f"{case_id}: grading {len(high)} high-confidence findings...", flush=True)
        verdicts = grade(case_dir, high)
        (case_dir / "grades.json").write_text(json.dumps(verdicts, indent=2), encoding="utf-8")

    (run_dir / "run-info.json").write_text(json.dumps({"versions": tool_versions(), "agent_runs": AGENT_RUNS},
                                                      indent=2), encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    print(f"done: {run_dir}\ncost: ${sum(r['cost_usd'] for r in AGENT_RUNS):.2f}")
    print(f"next: python benchmarks/score.py {run_dir}")


if __name__ == "__main__":
    main(set(sys.argv[1:]))
