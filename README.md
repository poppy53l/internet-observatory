# Do Spanish institutions actually enforce email authentication?

A small, reproducible measurement of how a fixed population of domains configures
SPF, DMARC, DKIM, and MX — the records that decide whether anyone can forge mail
from those domains, and whether legitimate mail gets delivered.

This repository is the first module of a longer-running public measurement
programme. The value is not the tool: it is the **snapshot**, taken at a known
time against a known population with a published method, so that the next
snapshot can be compared with it.

**What this is not:** an audit, a security assessment of any organisation, or a
claim about mail that was actually sent. It reads public DNS records and nothing
else.

The first snapshot is committed in [`data/2026-12-06/`](data/2026-12-06/):
78 domains, mean score 73.7/100, 35% at `p=reject`, 26 domains still in
monitor-only mode (`p=none`), and four with no DMARC record at all.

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
| DMARC `p=reject` / `quarantine` / `none` | 35 / 22 / 8 (scaled by `pct=`) |
| DKIM key published (revoked key) | 25 (5) |
| Usable MX | 15 |
| More than 10 SPF DNS lookups | −5 |

Grades: A ≥ 90, B ≥ 75, C ≥ 55, D ≥ 30, F < 30.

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
```

A full run is 78 domains × 13 queries = 1,014 DNS lookups. With the default six
workers it takes well under a minute on a normal connection.

## Output

`observatory snapshot` writes three files into `data/<YYYY-MM-DD>/`:

| File | Contents |
|---|---|
| `records.json` | Snapshot metadata, every raw DNS answer, and the scored records |
| `results.csv` | One row per domain, the scored table used for analysis |
| `report.md` | Generated report: headline numbers, findings, and the full table |

The report is generated from the data, never edited by hand. To re-render a
snapshot offline, run the same command with `--offline` and the cache intact.

```bash
observatory snapshot --out data/2026-12-06 --workers 6
observatory snapshot --out data/2026-12-06 --offline   # reuse cached answers
observatory report --snapshot data/2026-12-06          # re-render from records.json
```

## Reproducibility

- Every DNS response is cached in `.cache/doh/` and archived in `records.json`.
- The population file is frozen between snapshots; changes are documented.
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
  snapshot.py   Collection, scoring, and artifact writing
  report.py     Markdown report generation
  cli.py        `observatory snapshot` and `observatory check`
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
- **No DNSSEC, no BGP, no TLS.** Those are later modules of the programme.
- **Scores are a summary, not a verdict.** They compress four independent
  signals into one number on purpose; `results.csv` keeps the components.

## Roadmap

1. **v0.1** — email authentication snapshot (this release).
2. **v0.2** — second snapshot and a diff report: what changed between editions.
3. **v0.3** — DNSSEC validation coverage for the same population.
4. **v0.4** — RPKI ROA coverage for the ASNs that host the population.
5. **v1.0** — a quarterly edition with a stable schema, a public dataset release,
   and a methodology note detailed enough to be cited.

## License

MIT. See [LICENSE](LICENSE).
