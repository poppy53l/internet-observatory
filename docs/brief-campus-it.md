# 9 of 46 sampled university domains enforce DMARC

**A one-page brief for campus IT teams.** Prepared 2026-12-08 from the
[2026-12-06 snapshot](../data/2026-12-06/report.md) and the
[2026-12-08 re-measurement](../data/2026-12-08/report.md).

## The finding

Of the 46 university domains in this sample, **9 (20%; 95% CI 11–33%) publish
DMARC `p=reject`**, the policy that asks receiving mail systems to reject
unauthenticated mail claiming to be from the domain.

The other 37 split three ways:

| DMARC policy | Universities | Share |
|---|---:|---:|
| `p=reject` | 9 | 20% |
| `p=quarantine` | 14 | 30% |
| `p=none` | 22 | 48% |
| no DMARC record | 1 | 2% |

All 22 domains at `p=none` already publish an aggregate-report address
(`rua=`). The reports exist. Enforcement does not.

A same-method re-measurement on 2026-12-08 found no scored change across all 78
domains and no collection errors: see the
[comparison](../data/2026-12-08/diff.md). That is a reproducibility check, not a
trend.

## Why students should care

A forged sender is how a phishing email looks like it comes from the university.
With `p=none`, the domain publishes a policy but asks receivers to take no action
when authentication fails. A message that appears to come from the registrar, a
dean, the library, or the IT helpdesk can ask for a password, a payment, a copy
of an ID document, or a reply to a fake job offer.

DMARC enforcement is the public instruction that makes those messages
rejectable. It does not stop every phishing email, and it does not fix a
compromised mailbox. It removes one of the easiest impersonation paths.

## Why tightening is harder than it looks

Universities send mail from many systems: student information systems, the LMS,
the library, ticketing, faculty tools, mailing lists, CRMs, payment and housing
providers, and cloud tenants. If any of those send without SPF or DKIM
alignment, moving to quarantine or reject can block legitimate mail. That is why
a domain can sit at `p=none` for years while collecting reports.

## One recommendation

**Before changing the DMARC policy, inventory the systems that legitimately send
mail for the university, using the aggregate reports you already receive.**

Review `rua` reports by source and volume, confirm which senders pass SPF and
DKIM alignment, fix or retire the ones that do not, and only then move in stages:
`p=none` → `p=quarantine` with a rising `pct` → `p=reject`. The 22 universities
at `p=none` with `rua` already have the raw material. The missing step is the
sender inventory.

## What this measurement can and cannot prove

- It measured **public DNS records** at one point in time, from one
  DNS-over-HTTPS resolver.
- It did **not** send mail, test spoofing, or assess any university's overall
  security.
- It cannot show that a `p=reject` domain is safe, or that a `p=none` domain has
  been spoofed.
- The 46 universities (43 public, 3 private) are a **convenience sample**, not a
  random or complete list of Spanish universities. The interval describes
  binomial variability, not a national estimate.

## Verify it

- [Full 2026-12-06 report](../data/2026-12-06/report.md)
- [2026-12-08 report](../data/2026-12-08/report.md)
- [Comparison of the two editions](../data/2026-12-08/diff.md)
- [Scored dataset](../data/2026-12-06/results.csv)
- [Raw DNS answers](../data/2026-12-06/records.json)
- [Method and limits](methodology.md)
- [Population](../data/domains.txt) and [group mapping](../data/groups.json)
- Re-render the report: `observatory report --snapshot data/2026-12-06`

---

*Draft v1, 2026-12-08. No external review yet; feedback is welcome via a GitHub
issue.*
