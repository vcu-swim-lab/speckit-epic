# Changelog

All notable changes to this extension are listed here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions follow [Semantic Versioning](https://semver.org/).

## [1.1.1] - 2026-12-09

### Fixed
- The revise step no longer makes decisions for you. It keeps vague words and puts a
  `[NEEDS CLARIFICATION]` marker next to them, marks conflicting requirements instead of
  picking one side, and does not add new behavior or scope.
- The revise log lists every change, including deleted lines, and puts each item in
  exactly one table (Applied, Needs a decision, or Skipped).
- Review quotes are copied exactly from the spec, each finding appears under the right
  dimension heading, and the `--score` total is checked before it is reported.

## [1.1.0] - 2026-12-04

### Changed
- The review looks only for high-confidence violations by default, which makes it faster.
  `--score` still reviews every practice.
- The main agent hands the review to the sub-agent with a much shorter message.
  A typical review now takes about 1 minute instead of 1.5 minutes.

### Added
- Test that a second review no longer finds the planted problems after a revise.

## [1.0.0] - 2026-12-02

First stable release. Same features as 0.5.0.

## [0.5.0] - 2026-12-02

### Changed
- Reports list only high-confidence violations and count the rest.
  `--all-findings` lists all of them.

### Fixed
- A new review no longer overwrites the previous report. Each review writes
  `epic-review-<date>-<NN>.md`, and each revise log uses the same stamp, so the log
  always points at the right findings.

### Added
- The revise step refuses to apply a review if `spec.md` changed after the review was written.

## [0.4.1] - 2026-11-28

### Fixed
- `[NEEDS CLARIFICATION]` markers are no longer reported as new problems, and a second
  revise no longer adds a duplicate Open Questions list.
- The chat summary uses the exact EPIC dimension names from the report.

## [0.4.0] - 2026-11-22

### Added
- Feature number shortcut: `/speckit-epic-framework-review 002`.
- `--all` reviews every feature. `--all --revise` fixes each one, with its own backup and log.

## [0.3.0] - 2026-11-22

### Changed
- The separate revise command was merged into the review. After the report, the review asks
  whether to apply the fixes. `--revise [high-only | V-numbers]` applies them without asking.

## [0.2.0] - 2026-11-21

### Added
- First public version: an EPIC review of the current feature's spec, plan and tasks,
  and a revise step that rewrites `spec.md` with a backup and a log. The revise never invents
  values; it adds `[NEEDS CLARIFICATION]` markers instead.

[1.1.1]: https://github.com/vcu-swim-lab/speckit-epic/releases/tag/v1.1.1
[1.1.0]: https://github.com/vcu-swim-lab/speckit-epic/releases/tag/v1.1.0
[1.0.0]: https://github.com/vcu-swim-lab/speckit-epic/releases/tag/v1.0.0
