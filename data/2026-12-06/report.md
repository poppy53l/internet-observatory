# Email authentication posture

**Population:** 78 named domains · **Snapshot:** 2026-12-06T10:48:56Z  
**Collected by:** internet-observatory 0.1.0 · **Resolver:** https://cloudflare-dns.com/dns-query

**Scope:** a fixed convenience sample, not a random or national sample. The numbers describe these domains only.

## Headline

| Measure | Domains | Share | 95% CI |
| --- | --- | --- | --- |
| DMARC at `p=reject` | 27/78 | 35% | 25–46% |
| SPF ending in `-all` | 54/78 | 69% | 58–78% |
| DKIM key found | 55/78 | 71% | 60–79% |
| Usable MX | 73/78 | 94% | 86–97% |
| Rubric grade A | 16/78 | 21% | 13–31% |

Across all 78 domains, the mean rubric score is 73.7/100. The score is a communication device, not a ranking; the headline above does not depend on it.

The intervals are Wilson score intervals for a count out of a fixed denominator. They show how much a share of this size would move under binomial resampling of these domains; they are not a margin of error for Spanish institutions as a whole.

## Grade distribution

| Grade | Domains | Share | 95% CI |
| --- | --- | --- | --- |
| A | 16 | 21% | 13–31% |
| B | 21 | 27% | 18–38% |
| C | 31 | 40% | 30–51% |
| D | 7 | 9% | 4–17% |
| F | 3 | 4% | 1–11% |

## Findings

- **No DMARC record — 4/78 (5%; 95% CI 2–12%):** `administracion.gob.es`, `aeat.es`, `sede.gob.es`, `ubu.es`
- **DMARC in monitor-only mode (`p=none`) — 26/78 (33%; 95% CI 24–44%):** `ehu.eus`, `guardiacivil.es`, `orange.es`, `sepe.es`, `telefonica.com`, `uah.es`, `uam.es`, `ub.edu`, `uc3m.es`, `uco.es`, `udg.edu`, `udl.cat` and 14 more
- **SPF missing, invalid, or permissive (`+all`) — 0/78 (0%; 95% CI 0–5%):** none
- **No DKIM key among the 10 selectors tested — 23/78 (29%; 95% CI 21–40%):** `administracion.gob.es`, `aeat.es`, `amazon.es`, `bankinter.com`, `bbva.es`, `caixabank.es`, `correos.es`, `endesa.com`, `guardiacivil.es`, `iberdrola.com`, `movistar.es`, `policia.es` and 11 more
- **Collection errors — 0/78 (0%; 95% CI 0–5%):** none

## By population group

Group shares are percentages of each group's own domains, with the Wilson 95% interval in parentheses. The groups are small, so the intervals are wide; they describe this list, not the sector.

| Group | Domains | DMARC `p=reject` | SPF `-all` | DKIM key |
| --- | --- | --- | --- | --- |
| Universities | 46 | 20% (11–33%) | 70% (55–81%) | 85% (72–92%) |
| Public administrations | 8 | 12% (2–47%) | 25% (7–59%) | 25% (7–59%) |
| Critical services | 24 | 71% (51–85%) | 83% (64–93%) | 58% (39–76%) |

Among the two largest groups, Critical services sits at 71% `p=reject`, while Universities sits at 20%. The groups have 24 and 46 domains, so read the intervals before treating the difference as settled.

## All domains

Sorted by group and domain, not by score; the rubric is not a ranking.

| Domain | Group | Grade | Score | SPF (lookups) | DMARC | DKIM | MX |
| --- | --- | --- | --- | --- | --- | --- | --- |
| deusto.es | Universities | A | 100 | fail (6) | reject 100% | 2 | 2 |
| ehu.eus | Universities | C | 73 | fail (8) | none 100% | 1 | 1 |
| uab.cat | Universities | B | 80 | softfail (3) | quarantine 100% | 3 | 1 |
| uah.es | Universities | C | 73 | fail (3) | none 100% | 3 | 1 |
| uam.es | Universities | C | 73 | fail (2) | none 100% | 2 | 2 |
| ub.edu | Universities | C | 73 | fail (2) | none 100% | 2 | 2 |
| ubu.es | Universities | D | 40 | fail (5) | missing | 0 | 1 |
| uc3m.es | Universities | C | 56 | neutral (1) | none 100% | 3 | 5 |
| uclm.es | Universities | A | 100 | fail (1) | reject 100% | 2 | 1 |
| ucm.es | Universities | B | 80 | softfail (2) | quarantine 100% | 2 | 5 |
| uco.es | Universities | C | 66 | softfail (4) | none 100% | 1 | 2 |
| udc.es | Universities | B | 87 | fail (1) | quarantine 100% | 3 | 1 |
| udg.edu | Universities | C | 66 | softfail (9) | none 100% | 3 | 2 |
| udl.cat | Universities | C | 73 | fail (10) | none 100% | 2 | 1 |
| ugr.es | Universities | D | 48 | fail (0) | none 100% | 0 | 2 |
| uhu.es | Universities | C | 62 | fail (2) | quarantine 100% | 0 | 2 |
| uib.es | Universities | A | 100 | fail (2) | reject 100% | 1 | 2 |
| uji.es | Universities | A | 100 | fail (1) | reject 100% | 1 | 5 |
| ull.es | Universities | C | 66 | softfail (1) | none 100% | 1 | 2 |
| ulpgc.es | Universities | A | 93 | softfail (5) | reject 100% | 1 | 1 |
| um.es | Universities | C | 73 | fail (3) | none 100% | 3 | 2 |
| uma.es | Universities | B | 87 | fail (0) | quarantine 100% | 1 | 4 |
| unav.edu | Universities | B | 78 | fail (5) | quarantine 60% | 3 | 5 |
| unavarra.es | Universities | D | 48 | fail (8) | none 100% | 0 | 2 |
| uned.es | Universities | B | 87 | fail (1) | quarantine 100% | 1 | 1 |
| unex.es | Universities | C | 73 | fail (1) | none 100% | 2 | 1 |
| unican.es | Universities | B | 87 | fail (2) | quarantine 100% | 2 | 2 |
| unileon.es | Universities | C | 60 | softfail (6) | reject 5% | 2 | 5 |
| uniovi.es | Universities | D | 48 | fail (3) | none 100% | 0 | 2 |
| unirioja.es | Universities | A | 100 | fail (6) | reject 100% | 1 | 1 |
| unizar.es | Universities | B | 80 | softfail (3) | quarantine 100% | 3 | 2 |
| uoc.edu | Universities | C | 66 | softfail (2) | none 100% | 3 | 7 |
| upc.edu | Universities | D | 48 | neutral (4) | quarantine 0% | 1 | 5 |
| upct.es | Universities | C | 73 | fail (3) | none 100% | 1 | 2 |
| upf.edu | Universities | A | 93 | softfail (5) | reject 100% | 4 | 1 |
| upm.es | Universities | C | 73 | fail (3) | none 100% | 3 | 2 |
| upo.es | Universities | C | 62 | fail (0) | quarantine 100% | 0 | 2 |
| upv.es | Universities | B | 80 | softfail (2) | quarantine 100% | 1 | 1 |
| urjc.es | Universities | C | 73 | fail (1) | none 100% | 1 | 1 |
| urv.cat | Universities | B | 76 | fail (2) | quarantine 50% | 1 | 1 |
| us.es | Universities | C | 73 | fail (8) | none 100% | 2 | 1 |
| usal.es | Universities | A | 93 | softfail (4) | reject 100% | 1 | 5 |
| usc.es | Universities | C | 73 | fail (2) | none 100% | 1 | 1 |
| uv.es | Universities | C | 62 | fail (7) | quarantine 100% | 0 | 2 |
| uva.es | Universities | C | 73 | fail (2) | none 100% | 2 | 1 |
| uvigo.gal | Universities | C | 73 | fail (4) | none 100% | 3 | 2 |
| administracion.gob.es | Public administrations | F | 18 | softfail (1) | missing | 0 | 0 |
| aeat.es | Public administrations | F | 23 | neutral (1) | missing | 0 | 1 |
| dgt.es | Public administrations | B | 87 | fail (3) | quarantine 100% | 2 | 2 |
| guardiacivil.es | Public administrations | D | 41 | softfail (2) | none 100% | 0 | 4 |
| policia.es | Public administrations | B | 75 | fail (0) | reject 100% | 0 | 2 |
| sede.gob.es | Public administrations | F | 18 | softfail (1) | missing | 0 | 0 |
| seg-social.es | Public administrations | C | 55 | softfail (2) | quarantine 100% | 0 | 2 |
| sepe.es | Public administrations | C | 66 | softfail (1) | none 100% | 2 | 4 |
| adif.es | Critical services | A | 93 | softfail (5) | reject 100% | 2 | 2 |
| aena.es | Critical services | A | 100 | fail (4) | reject 100% | 2 | 1 |
| amazon.es | Critical services | C | 62 | fail (1) | quarantine 100% | 0 | 1 |
| bankinter.com | Critical services | B | 75 | fail (1) | reject 100% | 0 | 2 |
| bbva.es | Critical services | B | 75 | fail (2) | reject 100% | 0 | 5 |
| cabify.com | Critical services | A | 93 | softfail (1) | reject 100% | 2 | 5 |
| caixabank.es | Critical services | B | 75 | fail (3) | reject 100% | 0 | 2 |
| correos.es | Critical services | D | 53 | softfail (2) | reject 100% | 0 | 0 |
| elcorteingles.es | Critical services | A | 100 | fail (7) | reject 100% | 4 | 1 |
| endesa.com | Critical services | C | 60 | fail (2) | reject 100% | 0 | 0 |
| glovoapp.com | Critical services | B | 87 | fail (6) | quarantine 100% | 3 | 5 |
| iberdrola.com | Critical services | C | 58 | neutral (1) | reject 100% | 0 | 1 |
| idealista.com | Critical services | B | 87 | fail (3) | quarantine 100% | 1 | 1 |
| inditex.com | Critical services | A | 100 | fail (1) | reject 100% | 4 | 2 |
| mercadona.es | Critical services | B | 87 | fail (2) | quarantine 100% | 2 | 2 |
| movistar.es | Critical services | B | 75 | fail (6) | reject 100% | 0 | 1 |
| naturgy.com | Critical services | A | 100 | fail (7) | reject 100% | 5 | 1 |
| orange.es | Critical services | C | 73 | fail (10) | none 100% | 1 | 1 |
| renfe.com | Critical services | C | 60 | fail (0) | reject 100% | 0 | 0 |
| repsol.com | Critical services | A | 100 | fail (3) | reject 100% | 3 | 2 |
| santander.com | Critical services | B | 75 | fail (4) | reject 100% | 0 | 9 |
| telefonica.com | Critical services | C | 73 | fail (3) | none 100% | 3 | 1 |
| vodafone.es | Critical services | A | 100 | fail (6) | reject 100% | 1 | 3 |
| wallapop.com | Critical services | B | 87 | fail (5) | quarantine 100% | 4 | 5 |

## Method and limits

Every value comes from public DNS queries against the resolver above at the snapshot time. The scoring rubric is fixed and additive: SPF 25, DMARC 35, DKIM 25, MX 15, with partial credit for weaker policies and a penalty above 10 SPF lookups. The score is a communication device, not a ranking: the headline shares do not use it, and a few points of difference is not a claim that one institution is better than another.

Each share carries a Wilson 95% binomial interval. Because the population is a fixed convenience sample, the interval shows how much a percentage of this size would move under binomial resampling of the same domains; it is not a margin of error for Spanish institutions as a whole. The smallest group has 8 domains, so its interval spans tens of points.

DKIM selectors cannot be enumerated from DNS, so only a fixed list of common selectors is tested (10): a missing key here is not proof that no key exists. See `docs/methodology.md` for the exact queries, the scoring table, and the known limitations.

Raw answers are stored in `records.json`; `results.csv` holds the scored table, including the group column; this file is generated from both, never edited by hand.

_Rendered by internet-observatory 0.3.0 from records.json._
