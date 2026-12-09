# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.4.0] - 2026-12-09

### Added

- A one-page brief for campus IT teams at `docs/brief-campus-it.md`, linked from
  the top of the README. It leads with the university finding (9 of 46 sampled
  domains publish `p=reject`), explains the student impact, recommends a sender
  inventory before tightening, and states what the measurement cannot prove. It
  is backed by the dated report, scored dataset, raw answers, and method.
- A second snapshot at `data/2026-12-08/`, collected with the same population and
  measurement method, plus its `diff.md` and `diff.json`. The diff found 78
  unchanged domains, no policy transitions, and no collection errors. It is
  published as a reproducibility check, not a trend. The collection logic is the
  same as 2026-12-06; only the tool version and the diff layer changed.
- `observatory rescore --snapshot DIR [--diff-against PREVIOUS]`: reapplies the
  current rubric to an already-collected snapshot without querying DNS, rewrites
  its artifacts, and records the scoring version as `rescored_with` in metadata.

### Changed

- The rubric no longer scales DMARC points by `pct`. RFC 9989 (May 2026) removed
  the tag, so a published `pct` is retained as an observed value in `results.csv`
  and `records.json` but is no longer read as partial enforcement.
- The report table shows the DMARC policy only. When a domain still publishes a
  legacy `pct` below 100, a note points to the raw value without implying partial
  enforcement.
- Reports and diffs record collection and scoring separately: a rescored snapshot
  names both the collecting tool and the scoring version.
- Both committed snapshots were rescored with 0.4.0. Four university domains
  change score: `unileon.es` 60 -> 93, `unav.edu` 78 -> 87, `urv.cat` 76 -> 87,
  and `upc.edu` 48 -> 70. The population mean moves from 73.7 to 74.7, grade A
  from 16 to 17, and grade D from 7 to 6. The 2026-12-08 diff still reports 78
  unchanged domains, because both snapshots use the same rubric.
- The brief was revised by the author; no external review has taken place. The
  claim about `rua` was narrowed to what DNS can show (an address is published;
  receipt and review were not verified), the `pct` staging advice was replaced
  with the RFC 9989 sender-inventory recommendation, and the headline now says
  `p=reject` is published rather than enforced. The footer records the revision.

## [0.3.0] - 2026-12-08

### Added

- `observatory diff PREVIOUS CURRENT`: compares two snapshot directories and
  writes `diff.md` and `diff.json`. The diff reports share changes, mean-score
  movement, per-domain field changes, DMARC and SPF policy transitions, and
  added/removed domains.
- `observatory snapshot --diff-against PREVIOUS`: takes a snapshot and writes
  its diff against an earlier edition in the same run, so an edition cannot be
  published without its comparison.
- `src/observatory/diff.py` and `tests/test_diff.py`.

### Changed

- Share and score changes in a diff use only domains present in both snapshots.
  Added and removed domains are listed separately, because a population change
  must not look like a posture change.
- The diff compares scored rows rather than re-parsing raw DNS answers. It says
  so, and points the reader to the snapshots for raw evidence.
- Per-domain direction (`improved`, `regressed`, `neutral`) is derived from the
  score delta and the appearance or clearance of collection errors, not from a
  guess about intent.

## [0.2.0] - 2026-12-07

### Added

- Wilson 95% intervals for every share in the report and for the grade
  distribution. With 78 domains, the `p=reject` share is 27/78 (35%; 95% CI
  25–46%), which is a more honest headline than a bare percentage.
- A validated population grouping in `data/groups.json`, with 46 universities,
  8 public administrations, and 24 critical services. The group breakdown shows
  that the aggregate hides a large split: critical services are at 71%
  `p=reject`, universities at 20%, and public administrations at 12%.
- `GroupError` and strict validation: every population domain must appear in
  exactly one group, with no duplicates or unknown domains.
- A `group` column in `results.csv` and a group breakdown in `report.md`.
- `tests/test_stats.py` and group-file tests.

### Changed

- The README title and claim are scoped to the 78 named domains. The previous
  title asked a question about "Spanish institutions" that a convenience sample
  cannot answer.
- The report leads with proportions and intervals instead of the mean rubric
  score. The score is explicitly demoted to a communication device, not a
  ranking.
- The domain table is sorted by group and domain, not by score, so it no longer
  reads as a league table.
- The "Public universities" group is now "Universities": the list contains three
  private universities, so the old label was wrong. The "Critical private
  services" group is now "Critical services", because it includes state-owned
  operators.
- The report header distinguishes the collection tool version from the renderer
  version, and the footer records the renderer.
- The roadmap now puts uncertainty and scope in v0.2 and the second snapshot in
  v0.3.

### Fixed

- The report no longer presents percentages without denominators, intervals, or
  a statement of what population they describe.
- The committed snapshot is re-rendered from the same raw DNS answers; only
  derived fields and report formatting changed.

## [0.1.0] - 2026-12-06

### Added

- First email-authentication snapshot of 78 domains: SPF, DMARC, DKIM, and MX
  over DNS-over-HTTPS, with raw answers archived in `records.json`.
- The published 0–100 rubric, deterministic artifacts, and an offline test suite.
