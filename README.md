# speckit-epic

A [GitHub Spec Kit](https://github.com/github/spec-kit) extension that checks your specifications against the [EPIC framework](https://epicframework.netlify.app/) for spec quality, reports what violates it, and can revise the spec for you.

## Why

In spec-driven development, a coding agent builds from the spec. When a requirement is vague ("log in quickly"), a human developer asks a question; an agent usually picks an answer silently and moves on. EPIC describes what makes a spec precise enough to build from. This extension brings that check into the Spec Kit workflow, before any code is written.

EPIC groups 40 practices into 10 quality dimensions and 4 categories:

| Category | Dimensions |
|---|---|
| **E**xpressive | E1 Unambiguous, E2 Singular, E3 Verifiable |
| **P**recise | P1 Dependency Control, P2 Complete |
| **I**nterpretable | I1 Conforming, I2 Consistent, I3 Comprehensible |
| **C**ompartmentalized | C1 Scope Discipline, C2 Implementation-Planning Information |

## Requirements

- [Spec Kit](https://github.com/github/spec-kit) 1.4.0 or later (tested with 1.4.4)
- A Spec Kit project (`specify init`)
- A coding agent supported by Spec Kit (tested with Claude Code)

## Install

From inside your Spec Kit project:

```
specify extension add --from https://github.com/vcu-swim-lab/speckit-epic/archive/refs/tags/v1.1.1.zip
```

Spec Kit asks you to confirm installing from a URL. Answer `y`.

Or, in a new project:

```
specify init my-project --integration claude --extension https://github.com/vcu-swim-lab/speckit-epic/archive/refs/tags/v1.1.1.zip --trust-extension-urls
```

Restart your agent session afterwards so it picks up the new command.

If the download fails (for example with an SSL certificate error), download the source ZIP from the [v1.1.1 release](https://github.com/vcu-swim-lab/speckit-epic/releases/tag/v1.1.1) in your browser, unzip it, and install from the folder:

```
specify extension add --dev path/to/speckit-epic-1.1.1
```

## Command

`/speckit-epic-framework-review` checks the current feature's artifacts against EPIC and writes a new, dated report, for example `epic-review-2026-12-02-01.md`. Earlier reports are kept. By default the review looks only for high-confidence violations, which makes it faster; `--all-findings` runs a full review that also lists medium and low confidence ones. The report never proposes fixes. At the end it asks:

> Want me to apply these fixes to spec.md? (yes / no / list of V-numbers / high-only)

If you answer yes, it revises `spec.md` and shows what changed. With `--revise`, it skips the question and applies the fixes right away. If `spec.md` changed after the review was written (for example, you edited it before answering), it applies nothing and asks you to run the review again.

Options:

```
/speckit-epic-framework-review                        # current feature, then asks
/speckit-epic-framework-review specs/002-contact-form # a specific feature
/speckit-epic-framework-review 002                    # the same, by feature number
/speckit-epic-framework-review --all-findings         # full review: list medium and low findings too
/speckit-epic-framework-review --score                # also include 0-3 scores per dimension
/speckit-epic-framework-review --revise               # apply the listed fixes without asking
/speckit-epic-framework-review --revise high-only     # apply only high-confidence fixes
/speckit-epic-framework-review --revise V-001 V-020   # apply only these
/speckit-epic-framework-review 002 --revise           # feature 002, apply all fixes
```

To check every feature in `specs/` at once:

```
/speckit-epic-framework-review --all                    # review every feature, change nothing
/speckit-epic-framework-review --all --revise           # review and fix every feature
/speckit-epic-framework-review --all --revise high-only # review every feature, fix high-confidence only
```

`--all` never asks a question. It ends with a summary table, one row per feature. Each feature gets its own new report, and with `--revise` its own backup and log. V-numbers cannot be used with `--all`, because they differ per feature.

`--all` (every feature) and `--all-findings` (every finding) are different options and can be combined.

## Workflow

```
/speckit-specify ──► spec.md
        │
        ▼
/speckit-epic-framework-review ──► epic-review-<date>-<NN>.md
        │
  "Apply these fixes to spec.md?"  (skipped with --revise)
   │            │
   no          yes
   │            ▼
   │   revised spec.md + diff
   │            │
   │            ▼
   │   /speckit-clarify ──► you answer the open questions
   │            │
   │            └──► run /speckit-epic-framework-review again
   ▼
/speckit-plan ──► /speckit-tasks ──► /speckit-implement
```

`/speckit-specify`, `/speckit-clarify`, `/speckit-plan`, `/speckit-tasks` and `/speckit-implement` are Spec Kit's built-in commands.

## Files produced

All in the feature folder, for example `specs/001-user-login/`:

| File | Produced by | Contents |
|---|---|---|
| `epic-review-<date>-<NN>.md` | every review (a new file each time) | Each listed violation with its EPIC practice ID, location, exact quote, reason and confidence, plus the number of violations per category |
| `spec.md` | after yes / `--revise` | The revised specification |
| `spec.before-epic-revise.md` | after yes / `--revise` | Backup of the spec before the latest revision. Copy it back over `spec.md` to undo. |
| `epic-revise-log-<date>-<NN>.md` | after yes / `--revise` | Which violations were fixed, which need a human decision, and which were skipped. It has the same date and number as the review it used. |

## How the revise step behaves

- **It never invents values.** If a fix needs a decision (for example, how long a reset link stays valid), it inserts `[NEEDS CLARIFICATION: ...]` instead. Answer these with `/speckit-clarify`.
- **It keeps requirement IDs.** Compound requirements are split with sub-letters (`FR-004` becomes `FR-004a`, `FR-004b`), never renumbered.
- **It changes only `spec.md`.** Code, `plan.md`, `tasks.md`, checklists and the constitution are left alone.
- **It works only from a current review.** If `spec.md` no longer matches the review it was asked to apply, it stops and asks for a new review.

## Notes

- Findings are judgments made by an AI agent following the EPIC rubric, so check the quotes in the report. On 12 test specs with known problems (`tests/fixtures/`), the review found all 34 planted problems, a separate grader judged all 87 high-confidence findings correct (a person audited 15 of its verdicts), and the two clean specs got no high-confidence findings. Results vary a little between runs.
- The EPIC rubric and practice definitions are in [`references/`](references/).

## License

[MIT](LICENSE). © 2026 Virginia Commonwealth University (VCU SE Center).
