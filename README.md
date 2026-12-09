# How do 78 Spanish domains configure email authentication?

A reproducible study of public DNS records related to email authentication
across **78 named domains**. It documents what those domains publish, not how
receiving mail systems handle messages.

The list is a convenience sample: 46 universities, 8 public administrations, and
24 critical services (banks, utilities, telecoms, transport, retail, and delivery,
including state-owned operators). Every number below describes those domains. It
is not a random sample and not an estimate for Spain.

> **Campus IT brief:** [9 of 46 sampled university domains publish p=reject](docs/brief-campus-it.md)
> — a one-page explanation and one practical recommendation, with the
> [dated report](data/2026-12-06/report.md), [dataset](data/2026-12-06/results.csv),
> and [method](docs/methodology.md).

This repository is the first module of a longer-running public measurement
programme. The value is not the tool: it is the **snapshot**, taken at a known
time against a known population with a published method, so that later snapshots
can be compared with it.

**What this is not:** an audit, a security assessment of any organisation, a
national estimate, or a claim about mail that was actually sent. It reads public
DNS records and nothing else.

The first snapshot is committed in [`data/2026-12-06/`](data/2026-12-06/):

- **27 of 78** domains (35%; 95% CI 25–46%) publish `p=reject`.
- **26** are still in monitor-only mode (`p=none`) and **4** have no DMARC record.
- **54 of 78** (69%; 95% CI 58–78%) end their SPF record in `-all`.
- **55 of 78** (71%; 95% CI 60–79%) publish a DKIM key among the 10 selectors tested.
- **73 of 78** (94%; 95% CI 86–97%) have a usable MX.

The aggregate hides a split: critical services are at 71% `p=reject` (17/24),
universities at 20% (9/46), and public administrations at 12% (1/8). The
intervals are wide, especially for the 8 administrations.

**Second snapshot (2026-12-08).** The same 78 domains were measured again with
the same method. No scored field, DMARC/SPF policy, or share changed: all 78
common domains are unchanged and there were no collection errors. The
[comparison](data/2026-12-08/diff.md) is a reproducibility check two days after
the first edition, not a trend. The [report](data/2026-12-08/report.md) is
committed with its raw answers.

The mean rubric score is 74.7/100. The score is a communication device, not a
ranking; the headline shares above do not depend on it.

## What it measures

For every domain in [`data/domains.txt`](data/domains.txt):

| Check | Queries | What is recorded |
|---|---|---|
| SPF | `TXT <domain>` | policy from the `all` term (`fail`, `softfail`, `neutral`, `pass`), DNS-lookup count, multiple-record errors |
| DMARC | `TXT _dmarc.<domain>` | `p=`, `pct=`, whether `rua=` is configured |
| DKIM | `TXT <selector>._domainkey.<domain>` for 10 common selectors | which selectors publish a key, whether any key is revoked |
| MX | `MX <domain>` | record count, null MX |

Each domain gets a 0–100 score and a letter grade. The rubric is fixed, additive,
and published, so anyone can recompute it from `results.csv`:

| Component | Points |
|---|---|
| SPF `-all` / `~all` / `?all` / `+all` | 25 / 18 / 8 / 0 |
| DMARC `p=reject` / `quarantine` / `none` | 35 / 22 / 8 |
| DKIM key published (revoked key) | 25 (5) |
| Usable MX | 15 |
| More than 10 SPF DNS lookups | −5 |

Grades: A ≥ 90, B ≥ 75, C ≥ 55, D ≥ 30, F < 30.

The score is not the headline. It compresses four independent signals into one
number, and the weights are a choice. The report leads with the individual
proportions and their intervals; `results.csv` keeps the components, and the
domain table is sorted by group and domain rather than by score.

## Quickstart

Python 3.11+ and nothing else. The tool has **no runtime dependencies**: HTTP is
`urllib`, DNS is DNS-over-HTTPS.

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux / macOS

pip install -e ".[dev]"

# Inspect a single domain
observatory check upct.es

# Take a snapshot of the whole population
observatory snapshot

# Compare two snapshots
observatory diff data/2026-12-06 data/2027-03-01

# Reapply the current rubric to an existing snapshot (no DNS queries)
observatory rescore --snapshot data/2026-12-06
```

A full run is 78 domains × 13 queries = 1,014 DNS lookups. With the default six
workers it takes well under a minute on a normal connection.

`observatory snapshot` validates [`data/groups.json`](data/groups.json) against
[`data/domains.txt`](data/domains.txt) before collecting. Every domain must
belong to exactly one group, so the group breakdown in the report cannot drift
away from the population.

## Output

`observatory snapshot` writes three files into `data/<YYYY-MM-DD>/`:

| File | Contents |
|---|---|
| `records.json` | Snapshot metadata, every raw DNS answer, and the scored records |
| `results.csv` | One row per domain, including its group and scored components |
| `report.md` | Generated report: headline shares with 95% intervals, findings, group breakdown, and the full table |

`observatory diff` compares two snapshot directories and writes `diff.md` and
`diff.json` (into the current snapshot unless `--out` is given):

| File | Contents |
|---|---|
| `diff.md` | Domain-by-domain Markdown diff: shares, score moves, policy transitions, and population changes |
| `diff.json` | The same diff as structured data, for downstream tools or a later edition |

The diff compares the **scored rows** of the two snapshots, not the raw DNS
answers. Share and score changes use only domains present in both snapshots;
added and removed domains are listed separately and cannot masquerade as a
posture change. A policy transition (`dmarc missing -> reject`, for example) is
the domain-level evidence behind a share move. The diff reports arithmetic
deltas, not a significance test.

The report is generated from the data, never edited by hand. To re-render a
snapshot offline, run the same command with `--offline` and the cache intact.

```bash
observatory snapshot --out data/2026-12-06 --workers 6
observatory snapshot --out data/2026-12-06 --offline   # reuse cached answers
observatory report --snapshot data/2026-12-06          # re-render from records.json
observatory snapshot --out data/2027-03-01 --diff-against data/2026-12-06
```

## Reproducibility

- Every DNS response is cached in `.cache/doh/` and archived in `records.json`.
- The population file is frozen between snapshots; changes are documented.
- The group mapping is frozen with the population and validated against it, so a
  domain cannot silently lose its group.
- Output ordering is deterministic: domains and raw answers are sorted.
- The resolver endpoint and the exact timestamp are stored in the snapshot
  metadata.
- The test suite runs entirely offline against captured fixtures.

## How it is built

```
src/observatory/
  doh.py        DNS-over-HTTPS client and on-disk cache
  checks.py     SPF, DMARC, DKIM, and MX parsing (pure functions)
  score.py      The published 0-100 rubric
  stats.py      Wilson intervals for the reported shares
  snapshot.py   Collection, scoring, grouping, and artifact writing
  report.py     Markdown report generation
  diff.py       Snapshot comparison and diff rendering
  cli.py        `observatory snapshot`, `check`, `report`, and `diff`
```

The parsing layer has no network code and the report layer has no I/O, so both
are tested directly. CI runs lint, format checks, and the full suite on Python
3.11 and 3.12.

## Limitations

- **DKIM selectors cannot be enumerated from DNS.** Ten common selectors are
  tested. A missing key is not proof that no key exists.
- **DNS is not the whole story.** A correct record set does not prove that a
  domain signs its mail; it proves the domain has published a policy.
- **One vantage point.** Answers come from one public resolver at one moment.
  Split-horizon DNS and resolver-dependent behaviour are out of scope.
- **The intervals are not a national margin of error.** The population is a
  convenience sample. Wilson intervals describe binomial variability for a list
  of this size; they do not make the list random.
- **Groups are small.** Public administrations are 8 domains, so their interval
  spans tens of points. Group differences are descriptive, not settled.
- **No DNSSEC, no BGP, no TLS.** Those are later modules of the programme.
- **Scores are a summary, not a verdict.** They compress four independent
  signals into one number on purpose; the headline does not use the score, and
  `results.csv` keeps the components.

## Roadmap

1. **v0.1** — first email authentication snapshot.
2. **v0.2** — uncertainty intervals, a validated group breakdown, and a scope
   reframed from "Spanish institutions" to the 78 named domains.
3. **v0.3** — snapshot diff engine: a domain-level comparison of two editions,
   with explicit handling of population changes and policy transitions.
4. **Done (2026-12-08)** — the second snapshot, taken with the v0.3 diff engine.
   It found no scored changes; it is a reproducibility check, not a trend.
5. **v0.4** — rubric aligned with RFC 9989 (`pct` no longer scored), plus
   `observatory rescore` and both snapshots rescored under the new rubric (this
   release).
6. **v0.5** — DNSSEC validation coverage for the same population.
7. **v0.6** — RPKI ROA coverage for the ASNs that host the population.
8. **v1.0** — a quarterly edition with a stable schema, a public dataset release,
   and a methodology note detailed enough to be cited.

## License

MIT. See [LICENSE](LICENSE).
