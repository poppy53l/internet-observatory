"""A small, explicit scoring rubric for one domain.

The rubric is deliberately simple and published in the report, so a reader can
disagree with the weights and recompute the result from ``results.csv``.
"""

from __future__ import annotations

from typing import Any

SPF_POINTS = {
    "fail": 25,
    "softfail": 18,
    "neutral": 8,
    "pass": 0,
    "invalid": 0,
    "missing": 0,
}

DMARC_POINTS = {
    "reject": 35,
    "quarantine": 22,
    "none": 8,
    "invalid": 0,
    "missing": 0,
}

DKIM_POINTS = 25
DKIM_REVOKED_POINTS = 5
MX_POINTS = 15
LOOKUP_PENALTY = 5


def grade_for(score: int) -> str:
    """Map a 0-100 score to a letter grade."""
    if score >= 90:
        return "A"
    if score >= 75:
        return "B"
    if score >= 55:
        return "C"
    if score >= 30:
        return "D"
    return "F"


def score_domain(record: dict[str, Any]) -> tuple[int, str]:
    """Return ``(score, grade)`` for a collected domain record.

    ``dmarc_pct`` stays in the record as an observed value but does not change
    the score. RFC 9989 (May 2026) removed the tag, and a conforming receiver
    ignores it, so a published ``pct`` no longer describes partial enforcement.
    """
    spf_policy = str(record["spf_policy"])
    dmarc_policy = str(record["dmarc_policy"])

    score = SPF_POINTS.get(spf_policy, 0)
    dmarc_points = DMARC_POINTS.get(dmarc_policy, 0)
    if dmarc_points and record["dmarc_present"]:
        score += dmarc_points

    if record["dkim_selectors"]:
        score += DKIM_REVOKED_POINTS if record["dkim_revoked"] else DKIM_POINTS

    if int(record["mx_count"]) > 0 and not record["null_mx"]:
        score += MX_POINTS

    if int(record["spf_lookups"]) > 10:
        score -= LOOKUP_PENALTY

    score = max(0, min(100, score))
    return score, grade_for(score)
