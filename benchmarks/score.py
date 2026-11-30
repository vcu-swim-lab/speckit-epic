"""Scores a benchmark run (testing plan, section 6): recall, precision, false positives, per dimension.

    python benchmarks/score.py benchmarks/results/<run-name>

- Recall: labeled (planted) problems found / all labeled problems. Matching is the same as the tests
  (requirement ID + dimension + evidence).
- Precision: high-confidence findings the grader judged correct / all graded high-confidence findings.
- False positives on clean specs: high-confidence findings on fixtures with no labeled problems.
Writes summary.json, summary.csv and summary.md into the run folder.
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from conftest import CASES, load_expected, matches_finding, parse_review  # noqa: E402

DIMENSIONS = ["E1", "E2", "E3", "P1", "P2", "I1", "I2", "I3", "C1", "C2"]
# The dimension each fixture was written to test (recall is reported under it).
TARGET = {"T01": "E1", "T02": "E2", "T03": "E3", "T04": "I2", "T05": "P1", "T06": "P2",
          "T13": "I1", "T14": "I3", "T15": "C1", "T16": "C2"}


def pct(n, d):
    return f"{100 * n / d:.0f}%" if d else "n/a"


def main(run_dir):
    run_dir = Path(run_dir)
    per_dim = {d: {"labeled": 0, "found": 0, "graded": 0, "correct": 0} for d in DIMENSIONS}
    clean, cases, incorrect = {}, [], []

    for case_id, folder in CASES:
        case_dir = run_dir / case_id
        if not (case_dir / "epic-review.md").is_file():
            continue
        violations = parse_review((case_dir / "epic-review.md").read_text(encoding="utf-8"))
        grades = json.loads((case_dir / "grades.json").read_text(encoding="utf-8"))
        labeled = load_expected(folder)["expected_findings"]
        found = sum(any(matches_finding(v, f) for v in violations) for f in labeled)
        if case_id in TARGET:
            per_dim[TARGET[case_id]]["labeled"] += len(labeled)
            per_dim[TARGET[case_id]]["found"] += found
        high = [v for v in violations if v["confidence"] == "high"]
        if not labeled:
            clean[case_id] = len(high)
        for v in high:
            g = grades.get(v["id"])
            if not g or v["dimension"] not in per_dim:
                continue
            per_dim[v["dimension"]]["graded"] += 1
            if g["verdict"] == "correct":
                per_dim[v["dimension"]]["correct"] += 1
            else:
                incorrect.append({"case": case_id, "id": v["id"], "dimension": v["dimension"],
                                  "location": v["location"], "reason": g["reason"]})
        cases.append({"case": case_id, "findings": len(violations), "high": len(high),
                      "labeled": len(labeled), "labeled_found": found,
                      "high_correct": sum(grades.get(v["id"], {}).get("verdict") == "correct" for v in high)})

    total = {k: sum(d[k] for d in per_dim.values()) for k in ("labeled", "found", "graded", "correct")}
    summary = {"per_dimension": per_dim, "total": total, "clean_spec_high_findings": clean,
               "cases": cases, "graded_incorrect": incorrect}
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    with open(run_dir / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["dimension", "labeled", "found", "recall", "high_graded", "high_correct", "precision"])
        for d in DIMENSIONS + ["total"]:
            r = total if d == "total" else per_dim[d]
            w.writerow([d, r["labeled"], r["found"], pct(r["found"], r["labeled"]),
                        r["graded"], r["correct"], pct(r["correct"], r["graded"])])

    lines = ["# EPIC benchmark summary", "", f"Run: `{run_dir.name}`", "",
             "| Dimension | Recall (planted found) | Precision (high findings correct) |", "|---|---|---|"]
    for d in DIMENSIONS + ["total"]:
        r = total if d == "total" else per_dim[d]
        lines.append(f"| {d} | {r['found']}/{r['labeled']} ({pct(r['found'], r['labeled'])}) "
                     f"| {r['correct']}/{r['graded']} ({pct(r['correct'], r['graded'])}) |")
    lines += ["", "**High-confidence findings on clean specs (false positives):** "
              + (", ".join(f"{c}: {n}" for c, n in clean.items()) or "none run"), "",
              "## High-confidence findings the grader judged incorrect", ""]
    lines += [f"- {i['case']} {i['id']} ({i['dimension']}, {i['location']}): {i['reason']}" for i in incorrect] or ["- none"]
    lines += ["", "Precision is judged by an AI grader; audit a sample by hand (testing plan, section 4)."]
    audit = run_dir / "audit-results.md"
    if audit.is_file():  # the human audit of the grader, written after the run
        lines += ["", "## Human audit of the grader", "",
                  "See `audit-results.md` for every audited finding."]
        for line in audit.read_text(encoding="utf-8").splitlines():
            if line.startswith(("**Why this matters:**", "**Result:**", "**Corrected precision estimate:**")):
                lines += ["", line]
    (run_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1])
