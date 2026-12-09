---
description: "Report the parts of the current feature's spec, plan, and tasks that violate EPIC practices, then optionally revise spec.md to address them"
---

# EPIC Review

Check the current feature's Spec Kit artifacts against the EPIC framework and write a report of the parts that **violate** EPIC practices. By default the report lists only the high-confidence violations; `--all-findings` lists every violation. The report itself never proposes fixes. After the report, the command asks whether to apply fixes to `spec.md`, and only changes `spec.md` if the user says yes or passed `--revise`.

## User Input

```text
$ARGUMENTS
```

The input is optional. It may contain:

- Which feature to review. One of:
  - nothing: the current feature.
  - a feature directory, for example `specs/002-contact-form`.
  - a feature number, for example `002`: the directory under `specs/` whose name starts with `002-`.
  - `--all`: every feature under `specs/` (see "Reviewing all features" below).
- `--all-findings`: do a full review and list every violation (high, medium and low confidence). Without it, the review looks only for high-confidence violations, so it is faster; medium and low ones are not searched for or counted. Do not confuse it with `--all`, which selects every feature.
- `--score`: also include the 0–3 dimension scores. Without it, the report lists violations only.
- `--revise`: after writing the report, apply the fixes without asking (the same as answering "yes"). It can be followed by `high-only` or a list of V-numbers (for example `--revise high-only` or `--revise V-001 V-004`) to limit which violations are applied. With `--all`, only `--revise` or `--revise high-only` is allowed, because V-numbers differ per feature.

## Reference material

The EPIC definitions live next to this command, in the installed extension:

- `.specify/extensions/epic-framework/references/epic-skill.md`: the EPIC categories, dimensions, rubric, and the 40 practices in short form. Its **"Writing and revising artifacts"** section is the rulebook for the revise step.
- `.specify/extensions/epic-framework/references/practices.md`: full definitions, signals, and examples for each practice.

Read both before reviewing. Use them as the **only** source for what counts as a violation. Do not invent rules that are not in EPIC.

For the report (Steps 3 and 4), ignore the "Writing and revising artifacts" section and the "Recommended revisions" part of the output template in `epic-skill.md`. The report does not revise.

## Step 1: Find the feature

1. If the user gave `--all`, follow "Reviewing all features" at the end of this command instead.
2. If the user gave a feature directory, use it.
3. If the user gave a feature number (digits only, for example `002`), list the directories under `specs/` and use the one whose name starts with that number followed by `-`. If none matches, or more than one matches, list the available feature directories and stop.
4. Otherwise read `.specify/feature.json` and use its `feature_directory`.
5. If none of these gives a directory, tell the user to run the specify command first, and stop.

Set `FEATURE_DIR` to that directory.

## Step 2: Collect the artifact set

Find every file that exists among the following (when Step 3 uses a sub-agent, only list them; the sub-agent reads them):

- `FEATURE_DIR/spec.md` (required: stop if missing)
- `FEATURE_DIR/plan.md`, `tasks.md`, `research.md`, `data-model.md`, `quickstart.md`
- `FEATURE_DIR/contracts/` and `FEATURE_DIR/checklists/`
- `.specify/memory/constitution.md`

Record which files were read and which are absent. An unfilled template (for example a constitution still containing `[PRINCIPLE_1_NAME]` placeholders) is not evidence; say so.

## Step 3: Review independently

The review must be a **fresh check**, not influenced by whoever wrote the artifacts.

- If your agent can start an independent sub-agent, delegate Steps 3, 4 and 5's message to it, and keep the hand-off short. Do not restate the rules of this command and do not read the artifacts yourself first. Send only this, filled in:

  > Follow Steps 3, 4 and 5 (only the message to the user, not the question) of `.specify/extensions/epic-framework/commands/speckit.epic-framework.review.md`. Read that file first. FEATURE_DIR: <path>. Options: <the options the user gave, or "none">. Artifacts: <paths of the files found in Step 2>. Missing: <absent files>. Return the Step 5 message as your final answer.

  Do **not** pass it the conversation history. When it returns, show its message to the user as it is: do not re-read or change the report, and do not write your own summary. Then continue with the rest of Step 5 (the question or `--revise`).
- If it cannot, base the review **only** on the file contents. Ignore anything said earlier in this conversation about why the artifacts were written the way they were.

Then:

1. Read the whole artifact set once before judging anything.
2. For each of the ten dimensions (E1, E2, E3, P1, P2, I1, I2, I3, C1, C2), look for places where a practice is violated: vague terms, compound requirements, missing verification, contradictions, misplaced content, and so on, as defined in the references.
3. For each violation, record:
   - **Practice**: the practice ID and name (for example `E1.2 Quantified / Measurable Requirements`)
   - **Location**: the file and the most specific anchor available (requirement ID such as `FR-015`, success criterion `SC-006`, user story `US2`, section heading, or line)
   - **Quote**: the exact text from the artifact: one continuous piece, copied character for character. Do not add or remove punctuation, change capitalization, or shorten it with "..."; to keep it short, quote a shorter continuous part. You may leave out markdown marks such as `**` and backticks. For something missing, write `(missing)` and name where it was expected.
   - **Why**: one or two sentences on how it violates the practice, and what an implementing agent would have to guess.
4. Report only what is actually in the files. Quote verbatim. Check every dimension in both modes, but how far to go depends on the mode:
   - **Default (no `--all-findings`):** look only for high-confidence violations: clear breaks of a practice that would make an implementing agent guess, with a quote that shows it. Do not spend time on borderline cases, and do not record or count medium or low ones.
   - **With `--all-findings`:** do the full review. If you are unsure whether something is a violation, include it with `Confidence: low` rather than dropping it or overstating it.
   - **With `--score`:** the 0–3 scores need the full review, so review fully even without `--all-findings`. The report still lists only high-confidence violations unless `--all-findings` was given.
5. Do not report a practice as violated when it does not apply to this feature (for example E2.5 when no sensitive data is handled). List those under "Not applicable".
6. Absent files (for example no `plan.md` yet) are reported once under "Missing artifacts", not repeated as many separate violations.
7. `[NEEDS CLARIFICATION: ...]` markers are how Spec Kit tracks open decisions, and `/speckit-clarify` is their resolution path. Do not report them as untracked open items (P2.5) or ask for a separate list of open questions. The open decision itself may still be reported where it applies (for example, a requirement with no value yet).

## Step 4: Write the report

Write the report to a **new** file. Never overwrite or delete an earlier review:

- The file name is `epic-review-<YYYY-MM-DD>-<NN>.md`, using today's date and the next unused two-digit number for that date in `FEATURE_DIR` (for example `epic-review-2026-12-02-01.md`, then `epic-review-2026-12-02-02.md`). This name is the report's **stamp**; Step 6 uses it.
- In this command, `REPORT` means this new file. The newest `epic-review-*.md` in `FEATURE_DIR` is the current review.

Use this structure:

```markdown
# EPIC review: <feature name>

**Date:** <YYYY-MM-DD>
**Artifacts reviewed:** <files>
**Missing artifacts:** <files, or "none">
**Violations found:** <n> (E <n> | P <n> | I <n> | C <n>)
**Listed:** high confidence only. Run again with `--all-findings` for a full review that also lists medium and low confidence violations. | all violations, of which <n> high confidence

## Violations

### E1 Unambiguous

**V-001**: E1.2 Quantified / Measurable Requirements
- Location: spec.md, FR-015
- Quote: "after a threshold of consecutive failures"
- Why: <how it violates the practice>
- Confidence: high | medium | low

<Repeat for each listed violation, numbered V-001, V-002, ... in dimension order E1, E2, E3, P1, P2, I1, I2, I3, C1, C2. Without --all-findings, list only `Confidence: high` violations, and the header counts only those. Put each violation under the heading of its own dimension, given by its practice ID (for example P2.2 goes under `### P2 Complete`, not under P1). Omit a dimension heading if it has no listed violations.>

## Missing artifacts

- <file>: <which dimensions cannot be fully assessed without it>

## Not applicable

- <practice ID>: <why it does not apply>

## Notes

- This report lists violations only. It does not propose fixes.
- EPIC findings are judgments by an AI reviewer and are not calibrated against human raters. Check the quotes.
```

If `--score` was given, add a `## Scores` table after the header with each dimension's 0–3 score from the EPIC rubric and the total out of 30. The total is the sum of the ten scores: add them up, then add them up again to check, before writing it.

Report rules:

- While reviewing and writing the report, **never modify** `spec.md`, `plan.md`, `tasks.md`, earlier reviews, or any other artifact. The only file Steps 1–4 write is the new `REPORT`.
- **The report never proposes fixes**: no "Recommended revisions", no rewritten requirements, no suggested wording.
- **Never quote text that is not in the artifacts.**
- Phrase findings about the artifacts, not about the people who wrote them.

## Step 5: Report and ask

(With `--all`, see "Reviewing all features" instead: it never asks.)

Tell the user:

- The path to `REPORT`
- The number of listed violations per category (E, P, I, C). With `--all-findings`, also how many are high confidence.
- Without `--all-findings`: that this review looked only for high-confidence violations, and that `--all-findings` runs a full review that also lists medium and low ones. Do not give a number of medium or low violations.
- The three listed violations most likely to make an implementing agent guess, by V-number

When naming a dimension or practice in this message, use the exact ID and name from the report (for example `E1 Unambiguous`, `P2.5 Specification Completeness Management`). Do not rename or regroup them.

Then decide whether to revise:

- **If `--revise` was given**: do not ask. Go to Step 6 with the selection given after `--revise` (`high-only`, a list of V-numbers, or all listed violations if nothing follows).
- **Otherwise, ask:**

  > Want me to apply these fixes to spec.md? (yes / no / list of V-numbers / high-only)

  - **No**: stop. Tell the user they can run this command again with `--revise` later.
  - **Yes**, a list of V-numbers, or `high-only`: go to Step 6 with that selection.
- **In automated or non-interactive mode without `--revise`**: do not ask and do not revise. Stop after the report.

Run Step 6 in the main session, not a sub-agent, so the user sees the diff.

## Step 6: Revise spec.md (only after "yes" or `--revise`)

### 6.1 Select the violations

Apply the selection from Step 5: specific V-numbers, `high-only` (only violations marked `Confidence: high`), or all violations listed in `REPORT`. Without `--all-findings`, the listed violations are already the high-confidence ones. Only violations whose **Location** is in `spec.md` can be applied. Violations located in other files (checklists, constitution, missing plan or tasks) are skipped and listed as skipped.

### 6.2 Check that the review is still current

Fixes must come from a review of the spec as it is **now**. Before changing anything, re-read `FEATURE_DIR/spec.md` and check that it has not changed since `REPORT` was written: every selected violation located in `spec.md` must still have its quote in `spec.md` exactly as written in `REPORT` (except quotes marked `(missing)`; ignore markdown marks such as `**` and backticks when comparing).

If any quote is no longer there, the spec changed after the review (for example, the user edited it before answering "yes"). Do **not** apply anything. Tell the user that `REPORT` is out of date and that they should run this command again to review the current spec. Stop.

### 6.3 Back up the current spec

Before changing anything, copy `FEATURE_DIR/spec.md` to `FEATURE_DIR/spec.before-epic-revise.md`, replacing any older backup. This is the "before" version for the diff and lets the user undo the revision.

### 6.4 Revise

For each selected violation, make the **smallest change** to `spec.md` that resolves it, following these rules:

- **Do not guess at decisions the user has not made.** If resolving a violation needs a value, threshold, scope choice, or behavior that is not already stated somewhere in the artifacts, insert a marker instead, for example `[NEEDS CLARIFICATION: reset link validity window?]`. An invented number reads as a requirement and will be implemented as one.
  - If the value already exists elsewhere in the spec (for example a number in a success criterion or assumption), you may move or repeat it into the requirement, and say where it came from.
- **Keep existing IDs.** Never renumber. When splitting a compound requirement, use sub-letters (`FR-004` becomes `FR-004a`, `FR-004b`, ...). New entries get the next unused number.
- **Keep the Spec Kit template.** Do not remove or reorder mandatory sections.
- **Keep behavior, not mechanism.** When moving implementation detail out of the spec (C1), restate the requirement as an observable property, and add a `[NEEDS CLARIFICATION]` or a note that the mechanism belongs in the plan. Do not create `plan.md`.
- **Keep the meaning.** Change how a statement is written, never what it requires. Do not delete or weaken a condition, qualifier, limit, or exception, even a vague one (for example "under normal load" or "except for format errors"): keep its words and add a marker next to them asking what it means; do not replace the words with the marker. Do not delete statements, except when you split one into sub-lettered parts or move implementation detail out under the rule above.
- **Do not settle conflicts.** If two statements in the artifacts conflict, never pick one or reword either to make them agree. Keep both as they are and add a marker that names both, for example `[NEEDS CLARIFICATION: conflicts with FR-007 (30-day retention); which applies?]`.
- **Do not add new scope.** Only resolve the selected violations. Do not add behavior, messages, options, or outcomes that the artifacts do not already state.
- **Check before saving.** For each change, ask: would someone building or testing from the new text do anything that the old text did not ask for, or skip anything it did ask for? If yes, undo that change and insert a `[NEEDS CLARIFICATION]` marker instead.
- **Do not repeat markers.** Do not add an "Open Questions" list or table that copies `[NEEDS CLARIFICATION]` markers already in the spec.
- **Missing content** (for example missing failure behavior): add the requirement or scenario if its behavior is clear from the spec; otherwise add a `[NEEDS CLARIFICATION]` stating the open question.

### 6.5 Show what changed

1. Show a diff between `spec.before-epic-revise.md` and the new `spec.md`. If `git` is available, `git diff --no-index -- <before> <after>` works even outside a repository. Otherwise show the changed passages as before/after pairs.
2. Write a change log to a new file, `FEATURE_DIR/epic-revise-log-<stamp>.md`, using the same stamp as `REPORT` (for example `epic-revise-log-2026-12-02-01.md` for `epic-review-2026-12-02-01.md`). Never overwrite an earlier log. Copy each violation's practice and a short description of the problem into the log, so the log stays readable even when later reviews number their findings differently.

   Put each selected violation in **exactly one** table:
   - **Applied**: `spec.md` was changed and the violation is resolved with no open question.
   - **Needs a decision**: the change adds a `[NEEDS CLARIFICATION]` marker, even if it also split or reworded the text. Describe both in the Question column.
   - **Skipped**: nothing was changed, with the reason.

   The log must account for **every** difference between the backup and the new `spec.md`, including deleted lines. After writing it, compare the diff from step 1 with the log, and add any change that is missing. Use this structure:

```markdown
# EPIC revise log: <feature name>

**Date:** <YYYY-MM-DD>
**Review used:** epic-review-<stamp>.md
**Backup of previous spec:** spec.before-epic-revise.md

## Applied

| Violation | Practice | Location | Problem | Change |
|---|---|---|---|---|
| V-001 | E1.2 | FR-015 | No lockout threshold | Moved "10 attempts per 15 minutes" from SC-006 into FR-015 |

## Needs a decision

| Violation | Practice | Location | Problem | Question |
|---|---|---|---|---|
| V-002 | E1.2 | FR-012 | No validity window for reset links | Reset link validity window? |

## Skipped

| Violation | Practice | Location | Reason |
|---|---|---|---|
| V-006 | C2.2 | tasks.md | Located in tasks.md, not spec.md |
```

### 6.6 Revise rules

- The only files Step 6 writes are `spec.md`, `spec.before-epic-revise.md`, and the new `epic-revise-log-<stamp>.md`.
- Never modify code, `plan.md`, `tasks.md`, checklists, the constitution, or any `epic-review-*.md` or earlier `epic-revise-log-*.md`.
- Never invent values. Use `[NEEDS CLARIFICATION]`.
- Never renumber existing IDs.

### 6.7 Tell the user

- How many violations were applied, how many need a decision, and how many were skipped.
- The path to the change log and the backup.
- How to undo: copy `spec.before-epic-revise.md` back over `spec.md`.
- If any `[NEEDS CLARIFICATION]` markers were added, suggest answering them with `/speckit-clarify`, then running this command again to check the revised spec.

## Reviewing all features (`--all`)

Use this section only when the user gave `--all`.

1. **Find the features.** List every directory directly under `specs/` that contains a `spec.md`, in name order. If there are none, tell the user and stop. Directories without a `spec.md` are listed as skipped.
2. **Check the options.** If `--revise` is followed by V-numbers, tell the user that V-numbers cannot be used with `--all` (they differ per feature) and stop. `--revise` and `--revise high-only` are allowed.
3. **Review each feature.** For each feature directory, set `FEATURE_DIR` to it and run Steps 2–4 exactly as for a single feature, writing that feature's own new `epic-review-<stamp>.md`. Use a separate, fresh sub-agent for each feature when your agent supports it, so one review cannot influence another. Respect `--score` and `--all-findings` if given.
4. **Do not ask.** With `--all`, never ask "Want me to apply these fixes?".
   - **Without `--revise`:** do not change any spec. Stop after the summary.
   - **With `--revise`:** for each feature, run Step 6 with that feature's review and selection (all listed violations, or `high-only`), in the main session, one feature at a time. Each feature gets its own `spec.before-epic-revise.md` and `epic-revise-log-<stamp>.md` in its own directory. Step 6 rules apply to each feature separately: never change a feature's files because of another feature's review.
5. **Summarize.** Show one table at the end:

   | Feature | Violations (E / P / I / C) | High confidence | Applied | Needs a decision | Skipped |
   |---|---|---|---|---|---|
   | 001-user-login | 26 (13 / 7 / 5 / 1) | 6 | 5 | 10 | 21 |

   Without `--all-findings`, the Violations column counts only high-confidence violations, so leave the High confidence column out. Leave the Applied, Needs a decision and Skipped columns out when `--revise` was not given. Then list the path to each new review (and each new revise log if fixes were applied).
6. **Next steps.** Without `--revise`: suggest fixing one feature at a time, for example `/speckit-epic-framework-review 002 --revise`. With `--revise`: say how to undo per feature (copy that feature's `spec.before-epic-revise.md` back over its `spec.md`), and suggest answering the `[NEEDS CLARIFICATION]` markers with `/speckit-clarify`, one feature at a time.
