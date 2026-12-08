# Methodology

This note defines exactly what a snapshot measures, how the score is computed,
and where the conclusions stop. It is written so that a reader can reproduce a
snapshot and disagree with it in specific terms.

## 1. Population

The population lives in `data/domains.txt`, one domain per line. It is split
into three groups in `data/groups.json`:

- **Universities** — 43 public universities and three private universities
  (`deusto.es`, `unav.edu`, `uoc.edu`). The group is labelled "Universities"
  rather than "public universities" because the list is not purely public.
- **Public administrations** — eight central government portals and agencies.
- **Critical services** — 24 banks, utilities, telecoms, transport, retail, and
  delivery services, including state-owned operators (`adif.es`, `aena.es`,
  `correos.es`, `renfe.com`). The group is not labelled "private" because part of
  it is publicly owned.

The group file is validated against the population on every run: every domain
must appear once and only once. The population and the grouping are both
**frozen between snapshots**. Adding or removing domains breaks comparability, so
any change must be stated in the report of the edition in which it happens.
Domains are lower-cased, stripped of a trailing dot, and de-duplicated before
collection.

This is a **convenience sample, not a random sample**. It is chosen to be
recognisable and stable, not to estimate a national average. Statements about
the population are statements about these 78 domains only.

## 2. Collection

All queries go to a DNS-over-HTTPS JSON endpoint, by default
`https://cloudflare-dns.com/dns-query`, at the timestamp recorded in the
snapshot metadata. DoH is used because it is a single, cacheable HTTP request
per record and because it avoids depending on the local resolver configuration.

Queries per domain:

| Purpose | Name | Type |
|---|---|---|
| SPF | `<domain>` | `TXT` |
| DMARC | `_dmarc.<domain>` | `TXT` |
| DKIM | `<selector>._domainkey.<domain>` | `TXT` (10 selectors) |
| MX | `<domain>` | `MX` |

Tested DKIM selectors: `default`, `google`, `selector1`, `selector2`, `k1`,
`s1`, `s2`, `mail`, `dkim`, `smtp`.

Every response is cached under a hash of `endpoint | type | name`. The cache is
also archived in `records.json`, so a snapshot can be re-rendered without the
network. Transport failures are recorded as an explicit error on the domain
rather than being silently treated as "record missing".

CNAME chains are followed by the resolver; only answers of the requested type
are kept. Both `NOERROR` with no answer (NODATA) and `NXDOMAIN` are treated as
"no record of this type", with `NXDOMAIN` visible in `records.json`.

## 3. Parsing rules

### SPF

- Records are selected by the case-insensitive prefix `v=spf1`.
- More than one such record is a permanent error (`permerror`) and scores as
  `invalid`.
- The policy is taken from the **last** `all` term, honouring its qualifier:
  `-` → `fail`, `~` → `softfail`, `?` → `neutral`, `+` or none → `pass`.
  If there is no `all` term, the policy is `neutral` (the RFC default).
- The lookup count counts `include`, `a`, `mx`, `ptr`, `exists`, and
  `redirect=`. It does not resolve the included records: RFC 7208 limits the
  total, but counting nested lookups would require a full evaluator.

### DMARC

- Records are selected by the case-insensitive prefix `v=DMARC1`.
- Tags are parsed as `key=value` pairs separated by `;`. `p=` is required; a
  record without a valid `p=` is `invalid`.
- `pct=` defaults to 100 and is clamped to 0–100.
- `rua` is recorded as a boolean: whether aggregate reporting is configured.

### DKIM

- A selector is "found" if any TXT record at `<selector>._domainkey.<domain>`
  starts with `v=DKIM1` or contains a `p=` tag.
- A selector is "revoked" if its `p=` value is empty.
- Selectors are **not enumerable**. The fixed list is a heuristic, and the
  report says so.

### MX

- Preference/host pairs are counted. A null MX (`0 .`) marks the domain as
  explicitly not accepting mail and loses the MX component.

## 4. Scoring

The score is a fixed, additive rubric. It is a communication device: the
components in `results.csv` are the actual measurements.

| Component | Condition | Points |
|---|---|---|
| SPF | `fail` | 25 |
| SPF | `softfail` | 18 |
| SPF | `neutral` | 8 |
| SPF | `pass`, `invalid`, `missing` | 0 |
| DMARC | `reject` | 35 |
| DMARC | `quarantine` | 22 |
| DMARC | `none` | 8 |
| DMARC | `invalid`, `missing` | 0 |
| DMARC | partial enforcement | scaled by `pct/100` |
| DKIM | at least one key published | 25 |
| DKIM | only revoked keys | 5 |
| MX | usable MX present | 15 |
| SPF | more than 10 DNS lookups | −5 |

Grades: A ≥ 90, B ≥ 75, C ≥ 55, D ≥ 30, F < 30.

Why these weights: DMARC carries the most because it is the only signal that
tells a receiver what to do with unauthenticated mail. SPF and DKIM are the
mechanisms DMARC aligns against. MX is operational rather than security and is
weighted accordingly.

The score is a communication device, not a ranking. The report's headline claims
are proportions, not scores; the score is shown for continuity and its components
stay in `results.csv`. A difference of a few points is not evidence that one
institution is better than another.

## 5. Uncertainty

Every share in the report is shown as a count, a percentage, and a Wilson 95%
interval. The interval is the standard binomial score interval; it stays within
0–100% and behaves sensibly when the count is small.

The interval answers a narrow question: if these domains were a random draw from
a larger population, how much would a percentage of this size vary? They are not
a random draw, so the interval is a descriptive measure of binomial variability,
not a margin of error for Spain. With 78 domains, even a random sample would give
roughly ±10 points on a share near 35%; the convenience sample adds unknown
selection bias on top.

Group intervals are wider because the groups are small. The eight public
administrations, for example, produce an interval that spans tens of points. The
report shows the interval next to every group share so that a difference between
groups is not read as settled.

## 6. Comparing snapshots

`observatory diff PREVIOUS CURRENT` reads the `records.json` of two snapshots and
compares their **scored rows**. It does not re-parse raw DNS answers; the
snapshots remain the evidence.

- The comparison set is the intersection of the two populations. Added and
  removed domains are listed in their own section and excluded from every share
  and score delta. A population change must never be legible as a posture
  change.
- For each common domain the diff records changed fields, the score before and
  after, and a direction. `improved` and `regressed` come from the rubric score
  delta; the appearance or clearance of collection errors is called out
  separately. `neutral` means a scored field changed but the score did not
  (adding `rua=`, for example).
- DMARC and SPF **policy transitions** are counted per domain. They are the
  domain-level evidence behind a share move and are more informative than the
  move alone.
- Share deltas are arithmetic percentage-point changes with the two Wilson
  intervals shown. The paired change is **not** given a significance test.
  Reading a small move as settled before checking the transitions would be a
  mistake.
- Mean rubric score movement is reported for continuity, with the same caveat
  as the rubric itself: points are a summary, not a verdict.

The diff is generated by the tool and committed with the snapshot. It is not
edited by hand.

## 7. Limitations

1. **Published policy is not enforcement.** A `p=reject` record is a published
   instruction. Whether the domain's mail actually authenticates is not tested.
2. **DKIM coverage is partial by construction.** See above.
3. **No second vantage point.** Resolver-specific answers are not compared.
4. **No sending tests.** No mail is sent; no reputation or deliverability data
   is collected.
5. **No temporal claim from one snapshot.** A single snapshot is a baseline.
   Trends require at least two editions taken with the same population and
   method.
6. **Scores compress.** Two domains can share a score with different problems;
   read the columns.
7. **No national estimate.** The intervals quantify binomial variability but do
   not remove selection bias. Nothing here estimates Spain as a whole.
8. **Group sizes are small.** The public-administration group has eight domains,
   so its interval is wide. Group comparisons are descriptive.
9. **`pct` is legacy.** RFC 9989 (May 2026) removed the `pct` tag; receivers that
   implement it ignore the tag. The rubric still scales a domain's DMARC points
   by a published `pct` (v0.3.0 behaviour), which understates enforcement for
   four domains in this population, including `unileon.es` (`p=reject; pct=5`).
   Policy labels and the `p=reject` share are unaffected, because they read the
   `p=` value only. Correcting the rubric is a separate, versioned change, so
   that these two snapshots stay comparable.

## 8. Citing a snapshot

Cite the repository, the snapshot date, the population size, the group split, and
the resolver:

> Internet Observatory, email authentication snapshot of 2026-12-06, 78 named
> domains (46 universities, 8 public administrations, 24 private services),
> collected over DNS-over-HTTPS from Cloudflare.

The citation describes the fixed list, not a national estimate.
