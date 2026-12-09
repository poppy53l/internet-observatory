# Snapshot diff

**Previous:** 2026-12-06T10:48:56Z (tool 0.1.0, rescored with 0.4.0)  
**Current:** 2026-12-08T12:05:09Z (tool 0.3.0, rescored with 0.4.0)  
**Common domains:** 78 · **Added:** 0 · **Removed:** 0

**Scope:** changes only. This compares the scored rows of two snapshots; it does not re-parse raw DNS answers. Share changes use only domains present in both snapshots, so a population change cannot masquerade as a posture change.

## Summary

| Measure | Previous | Current | Change |
| --- | --- | --- | --- |
| DMARC at `p=reject` | 27/78 (35%; 95% CI 25–46%) | 27/78 (35%; 95% CI 25–46%) | 0 pp |
| SPF ending in `-all` | 54/78 (69%; 95% CI 58–78%) | 54/78 (69%; 95% CI 58–78%) | 0 pp |
| DKIM key found | 55/78 (71%; 95% CI 60–79%) | 55/78 (71%; 95% CI 60–79%) | 0 pp |
| Usable MX | 73/78 (94%; 95% CI 86–97%) | 73/78 (94%; 95% CI 86–97%) | 0 pp |

The mean rubric score moved from 74.7 to 74.7 (+0.0). The change column is arithmetic, not a significance test.

Across the common domains: **0 improved**, **0 regressed**, **0 changed without a score move**, and **78 unchanged**.

## Domains that changed

No scored fields changed among the common domains.

## Policy transitions

Only domains present in both snapshots are counted. A transition is the domain-level evidence behind the shares above.

No DMARC or SPF policy transitions among the common domains.

## Method and limits

- The diff compares scored rows from two `records.json` files. Raw DNS answers are not re-parsed; use the snapshots for that.
- The common-domain restriction keeps a population change from looking like a posture change. Added and removed domains are listed separately.
- A score move is rubric points, not proof that a domain's mail is safer. The policy transitions are the domain-level evidence.
- DNS is point-in-time and resolver-dependent. A change can reflect a policy edit, a provider change, or resolver behaviour.
- The intervals describe each share separately. The paired change is not given a significance test; read the transitions before treating a small move as settled.

_Rendered by internet-observatory 0.4.0 from two records.json files._
