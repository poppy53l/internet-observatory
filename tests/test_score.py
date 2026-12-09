from __future__ import annotations

from observatory.score import grade_for, score_domain


def record(**overrides):
    base = {
        "domain": "example.com",
        "spf_present": True,
        "spf_policy": "fail",
        "spf_lookups": 3,
        "dmarc_present": True,
        "dmarc_policy": "reject",
        "dmarc_pct": 100,
        "dmarc_rua": True,
        "dkim_selectors": "default",
        "dkim_revoked": False,
        "mx_count": 2,
        "null_mx": False,
        "errors": "",
    }
    base.update(overrides)
    return base


def test_perfect_domain_scores_100():
    assert score_domain(record()) == (100, "A")


def test_empty_domain_scores_zero():
    bare = record(
        spf_present=False,
        spf_policy="missing",
        spf_lookups=0,
        dmarc_present=False,
        dmarc_policy="missing",
        dmarc_pct=0,
        dmarc_rua=False,
        dkim_selectors="",
        mx_count=0,
    )
    assert score_domain(bare) == (0, "F")


def test_monitor_only_dmarc_keeps_partial_credit():
    score, grade = score_domain(record(dmarc_policy="none"))
    assert score == 73
    assert grade == "C"


def test_dmarc_pct_does_not_scale_points():
    # RFC 9989 removed the tag; a conforming receiver ignores it.
    assert score_domain(record(dmarc_pct=5)) == score_domain(record(dmarc_pct=100))
    assert score_domain(record(dmarc_pct=0)) == (100, "A")


def test_revoked_dkim_key_is_penalised():
    score, _ = score_domain(record(dkim_revoked=True))
    assert score == 80


def test_null_mx_loses_points():
    score, _ = score_domain(record(null_mx=True))
    assert score == 85


def test_lookup_budget_penalty():
    score, _ = score_domain(record(spf_lookups=12))
    assert score == 95


def test_score_is_clamped():
    score, grade = score_domain(record(spf_policy="invalid", dmarc_policy="invalid", dmarc_pct=0))
    assert score == 40
    assert grade == "D"


def test_grade_thresholds():
    assert grade_for(100) == "A"
    assert grade_for(90) == "A"
    assert grade_for(89) == "B"
    assert grade_for(75) == "B"
    assert grade_for(74) == "C"
    assert grade_for(55) == "C"
    assert grade_for(54) == "D"
    assert grade_for(30) == "D"
    assert grade_for(29) == "F"
    assert grade_for(0) == "F"
