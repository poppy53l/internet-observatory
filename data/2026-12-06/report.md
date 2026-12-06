# Email authentication posture

**Population:** 78 domains · **Snapshot:** 2026-12-06T10:48:56Z  
**Resolver:** https://cloudflare-dns.com/dns-query · **Tool:** internet-observatory 0.1.0

## Headline

| Measure | Value |
| --- | --- |
| Mean score | 73.7 / 100 |
| Graded A | 16 (21%) |
| DMARC at `p=reject` | 27 (35%) |
| SPF with `-all` | 54 (69%) |
| DKIM key found | 55 (71%) |
| Usable MX | 73 (94%) |

## Grade distribution

| Grade | Domains | Share |
| --- | --- | --- |
| A | 16 | 21% |
| B | 21 | 27% |
| C | 31 | 40% |
| D | 7 | 9% |
| F | 3 | 4% |

## Findings

- **No DMARC record (4):** `administracion.gob.es`, `aeat.es`, `sede.gob.es`, `ubu.es`
- **DMARC in monitor-only mode (`p=none`) (26):** `ehu.eus`, `guardiacivil.es`, `orange.es`, `sepe.es`, `telefonica.com`, `uah.es`, `uam.es`, `ub.edu`, `uc3m.es`, `uco.es`, `udg.edu`, `udl.cat` and 14 more
- **SPF missing, invalid, or permissive (`+all`):** none
- **No DKIM key among the 10 selectors tested (23):** `administracion.gob.es`, `aeat.es`, `amazon.es`, `bankinter.com`, `bbva.es`, `caixabank.es`, `correos.es`, `endesa.com`, `guardiacivil.es`, `iberdrola.com`, `movistar.es`, `policia.es` and 11 more
- **Collection errors:** none

## All domains

| Domain | Grade | Score | SPF (lookups) | DMARC | DKIM | MX |
| --- | --- | --- | --- | --- | --- | --- |
| administracion.gob.es | F | 18 | softfail (1) | missing | 0 | 0 |
| sede.gob.es | F | 18 | softfail (1) | missing | 0 | 0 |
| aeat.es | F | 23 | neutral (1) | missing | 0 | 1 |
| ubu.es | D | 40 | fail (5) | missing | 0 | 1 |
| guardiacivil.es | D | 41 | softfail (2) | none 100% | 0 | 4 |
| ugr.es | D | 48 | fail (0) | none 100% | 0 | 2 |
| unavarra.es | D | 48 | fail (8) | none 100% | 0 | 2 |
| uniovi.es | D | 48 | fail (3) | none 100% | 0 | 2 |
| upc.edu | D | 48 | neutral (4) | quarantine 0% | 1 | 5 |
| correos.es | D | 53 | softfail (2) | reject 100% | 0 | 0 |
| seg-social.es | C | 55 | softfail (2) | quarantine 100% | 0 | 2 |
| uc3m.es | C | 56 | neutral (1) | none 100% | 3 | 5 |
| iberdrola.com | C | 58 | neutral (1) | reject 100% | 0 | 1 |
| endesa.com | C | 60 | fail (2) | reject 100% | 0 | 0 |
| renfe.com | C | 60 | fail (0) | reject 100% | 0 | 0 |
| unileon.es | C | 60 | softfail (6) | reject 5% | 2 | 5 |
| amazon.es | C | 62 | fail (1) | quarantine 100% | 0 | 1 |
| uhu.es | C | 62 | fail (2) | quarantine 100% | 0 | 2 |
| upo.es | C | 62 | fail (0) | quarantine 100% | 0 | 2 |
| uv.es | C | 62 | fail (7) | quarantine 100% | 0 | 2 |
| sepe.es | C | 66 | softfail (1) | none 100% | 2 | 4 |
| uco.es | C | 66 | softfail (4) | none 100% | 1 | 2 |
| udg.edu | C | 66 | softfail (9) | none 100% | 3 | 2 |
| ull.es | C | 66 | softfail (1) | none 100% | 1 | 2 |
| uoc.edu | C | 66 | softfail (2) | none 100% | 3 | 7 |
| ehu.eus | C | 73 | fail (8) | none 100% | 1 | 1 |
| orange.es | C | 73 | fail (10) | none 100% | 1 | 1 |
| telefonica.com | C | 73 | fail (3) | none 100% | 3 | 1 |
| uah.es | C | 73 | fail (3) | none 100% | 3 | 1 |
| uam.es | C | 73 | fail (2) | none 100% | 2 | 2 |
| ub.edu | C | 73 | fail (2) | none 100% | 2 | 2 |
| udl.cat | C | 73 | fail (10) | none 100% | 2 | 1 |
| um.es | C | 73 | fail (3) | none 100% | 3 | 2 |
| unex.es | C | 73 | fail (1) | none 100% | 2 | 1 |
| upct.es | C | 73 | fail (3) | none 100% | 1 | 2 |
| upm.es | C | 73 | fail (3) | none 100% | 3 | 2 |
| urjc.es | C | 73 | fail (1) | none 100% | 1 | 1 |
| us.es | C | 73 | fail (8) | none 100% | 2 | 1 |
| usc.es | C | 73 | fail (2) | none 100% | 1 | 1 |
| uva.es | C | 73 | fail (2) | none 100% | 2 | 1 |
| uvigo.gal | C | 73 | fail (4) | none 100% | 3 | 2 |
| bankinter.com | B | 75 | fail (1) | reject 100% | 0 | 2 |
| bbva.es | B | 75 | fail (2) | reject 100% | 0 | 5 |
| caixabank.es | B | 75 | fail (3) | reject 100% | 0 | 2 |
| movistar.es | B | 75 | fail (6) | reject 100% | 0 | 1 |
| policia.es | B | 75 | fail (0) | reject 100% | 0 | 2 |
| santander.com | B | 75 | fail (4) | reject 100% | 0 | 9 |
| urv.cat | B | 76 | fail (2) | quarantine 50% | 1 | 1 |
| unav.edu | B | 78 | fail (5) | quarantine 60% | 3 | 5 |
| uab.cat | B | 80 | softfail (3) | quarantine 100% | 3 | 1 |
| ucm.es | B | 80 | softfail (2) | quarantine 100% | 2 | 5 |
| unizar.es | B | 80 | softfail (3) | quarantine 100% | 3 | 2 |
| upv.es | B | 80 | softfail (2) | quarantine 100% | 1 | 1 |
| dgt.es | B | 87 | fail (3) | quarantine 100% | 2 | 2 |
| glovoapp.com | B | 87 | fail (6) | quarantine 100% | 3 | 5 |
| idealista.com | B | 87 | fail (3) | quarantine 100% | 1 | 1 |
| mercadona.es | B | 87 | fail (2) | quarantine 100% | 2 | 2 |
| udc.es | B | 87 | fail (1) | quarantine 100% | 3 | 1 |
| uma.es | B | 87 | fail (0) | quarantine 100% | 1 | 4 |
| uned.es | B | 87 | fail (1) | quarantine 100% | 1 | 1 |
| unican.es | B | 87 | fail (2) | quarantine 100% | 2 | 2 |
| wallapop.com | B | 87 | fail (5) | quarantine 100% | 4 | 5 |
| adif.es | A | 93 | softfail (5) | reject 100% | 2 | 2 |
| cabify.com | A | 93 | softfail (1) | reject 100% | 2 | 5 |
| ulpgc.es | A | 93 | softfail (5) | reject 100% | 1 | 1 |
| upf.edu | A | 93 | softfail (5) | reject 100% | 4 | 1 |
| usal.es | A | 93 | softfail (4) | reject 100% | 1 | 5 |
| aena.es | A | 100 | fail (4) | reject 100% | 2 | 1 |
| deusto.es | A | 100 | fail (6) | reject 100% | 2 | 2 |
| elcorteingles.es | A | 100 | fail (7) | reject 100% | 4 | 1 |
| inditex.com | A | 100 | fail (1) | reject 100% | 4 | 2 |
| naturgy.com | A | 100 | fail (7) | reject 100% | 5 | 1 |
| repsol.com | A | 100 | fail (3) | reject 100% | 3 | 2 |
| uclm.es | A | 100 | fail (1) | reject 100% | 2 | 1 |
| uib.es | A | 100 | fail (2) | reject 100% | 1 | 2 |
| uji.es | A | 100 | fail (1) | reject 100% | 1 | 5 |
| unirioja.es | A | 100 | fail (6) | reject 100% | 1 | 1 |
| vodafone.es | A | 100 | fail (6) | reject 100% | 1 | 3 |

## Method and limits

Every value comes from public DNS queries against the resolver above at the snapshot time. The scoring rubric is fixed and additive: SPF 25, DMARC 35, DKIM 25, MX 15, with partial credit for weaker policies. DKIM selectors cannot be enumerated from DNS, so only a fixed list of common selectors is tested: a missing key here is not proof that no key exists. See `docs/methodology.md` for the exact queries, the scoring table, and the known limitations.

Raw answers are stored in `records.json`; `results.csv` holds the scored table; this file is generated from both, never edited by hand.
