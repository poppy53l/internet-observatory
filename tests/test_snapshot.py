from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import pytest

from observatory.doh import Answer
from observatory.report import render
from observatory.snapshot import (
    GroupError,
    build_snapshot,
    read_groups,
    read_population,
    rescore_snapshot,
    total_failure,
    write_snapshot,
)

META = {
    "generated_at": "2026-12-06T10:00:00Z",
    "endpoint": "https://cloudflare-dns.com/dns-query",
    "tool_version": "0.1.0",
    "population_size": 2,
    "dkim_selectors_tested": 10,
    "offline": False,
}


def answer(name: str, rtype: str, *data: str) -> Answer:
    return Answer(name=name, rtype=rtype, status=0, data=tuple(data))


def fetch(name: str, rtype: str) -> Answer:
    records = {
        ("good.example", "TXT"): ('"v=spf1 -all"',),
        ("_dmarc.good.example", "TXT"): ('"v=DMARC1; p=reject"',),
        ("default._domainkey.good.example", "TXT"): ('"v=DKIM1; p=MIIB"',),
        ("good.example", "MX"): ("10 mail.good.example.",),
        ("bad.example", "MX"): ("0 .",),
    }
    return answer(name, rtype, *records.get((name, rtype), ()))


def test_build_snapshot_is_sorted_and_scores():
    snapshot = build_snapshot(["bad.example", "good.example"], fetch, META)
    assert [row["domain"] for row in snapshot["results"]] == ["bad.example", "good.example"]
    assert snapshot["results"][0]["score"] == 0
    assert snapshot["results"][1]["score"] == 100
    assert "TXT good.example" in snapshot["raw"]


def test_write_snapshot_produces_three_artifacts(tmp_path):
    snapshot = build_snapshot(["good.example", "bad.example"], fetch, META)
    write_snapshot(snapshot, tmp_path)

    with (tmp_path / "results.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 2
    assert rows[0]["domain"] == "bad.example"
    assert rows[0]["group"] == ""
    assert rows[0]["null_mx"] == "yes"
    assert rows[1]["dkim_revoked"] == "no"

    records = json.loads((tmp_path / "records.json").read_text(encoding="utf-8"))
    assert records["meta"]["population_size"] == 2
    assert len(records["results"]) == 2

    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "Email authentication posture" in report
    assert "bad.example" in report


def test_rescore_recomputes_scores_and_keeps_collection_data(tmp_path):
    snapshot = build_snapshot(["good.example", "bad.example"], fetch, META)
    snapshot["results"][1]["score"] = 1
    snapshot["results"][1]["grade"] = "F"
    raw_before = json.dumps(snapshot["raw"], sort_keys=True)

    rescore_snapshot(snapshot)

    assert snapshot["results"][1]["score"] == 100
    assert snapshot["results"][1]["grade"] == "A"
    assert json.dumps(snapshot["raw"], sort_keys=True) == raw_before

    write_snapshot(snapshot, tmp_path)
    records = json.loads((tmp_path / "records.json").read_text(encoding="utf-8"))
    assert records["results"][1]["score"] == 100
    assert "TXT good.example" in records["raw"]


def test_report_does_not_treat_pct_as_partial_enforcement():
    def fetch_pct(name: str, rtype: str) -> Answer:
        records = {
            ("pct.example", "TXT"): ('"v=spf1 -all"',),
            ("_dmarc.pct.example", "TXT"): ('"v=DMARC1; p=reject; pct=5"',),
            ("pct.example", "MX"): ("10 mail.pct.example.",),
        }
        return answer(name, rtype, *records.get((name, rtype), ()))

    snapshot = build_snapshot(["pct.example"], fetch_pct, META)
    assert snapshot["results"][0]["score"] == 75
    report = render(snapshot)
    assert "reject 5%" not in report
    assert "RFC 9989 removed the" in report


def test_report_reports_findings_with_uncertainty():
    snapshot = build_snapshot(["good.example", "bad.example"], fetch, META)
    report = render(snapshot)
    assert "No DMARC record \u2014 1/2" in report
    assert "95% CI" in report
    assert "`bad.example`" in report
    assert "50.0/100" in report


def test_build_snapshot_attaches_groups_and_reports_them():
    meta = {**META, "grouped": True, "group_order": ["Good", "Bad"]}
    groups = {"bad.example": "Bad", "good.example": "Good"}
    snapshot = build_snapshot(["bad.example", "good.example"], fetch, meta, groups=groups)
    assert [row["group"] for row in snapshot["results"]] == ["Bad", "Good"]

    report = render(snapshot)
    assert "## By population group" in report
    assert "Sorted by group and domain, not by score" in report
    assert "| Bad | 1 |" in report
    assert "| Good | 1 |" in report


def test_grouped_csv_contains_the_group_column(tmp_path):
    groups = {"bad.example": "Bad", "good.example": "Good"}
    snapshot = build_snapshot(["bad.example", "good.example"], fetch, META, groups=groups)
    write_snapshot(snapshot, tmp_path)
    with (tmp_path / "results.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert [row["group"] for row in rows] == ["Bad", "Good"]


def test_read_groups_maps_every_population_domain(tmp_path):
    path = tmp_path / "groups.json"
    path.write_text(
        json.dumps(
            {
                "description": "test",
                "groups": [
                    {"name": "One", "domains": ["b.example", "a.example"]},
                    {"name": "Two", "domains": ["c.example"]},
                ],
            }
        ),
        encoding="utf-8",
    )
    mapping = read_groups(path, ["a.example", "b.example", "c.example"])
    assert mapping == {"a.example": "One", "b.example": "One", "c.example": "Two"}


def test_read_groups_rejects_a_missing_domain(tmp_path):
    path = tmp_path / "groups.json"
    path.write_text(
        json.dumps({"groups": [{"name": "One", "domains": ["a.example"]}]}),
        encoding="utf-8",
    )
    with pytest.raises(GroupError, match="have no group"):
        read_groups(path, ["a.example", "b.example"])


def test_read_groups_rejects_an_unknown_domain(tmp_path):
    path = tmp_path / "groups.json"
    path.write_text(
        json.dumps({"groups": [{"name": "One", "domains": ["a.example", "x.example"]}]}),
        encoding="utf-8",
    )
    with pytest.raises(GroupError, match="not in the population"):
        read_groups(path, ["a.example"])


def test_read_groups_rejects_a_duplicate_domain(tmp_path):
    path = tmp_path / "groups.json"
    path.write_text(
        json.dumps(
            {
                "groups": [
                    {"name": "One", "domains": ["a.example"]},
                    {"name": "Two", "domains": ["a.example"]},
                ]
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(GroupError, match="already belongs to"):
        read_groups(path, ["a.example"])


def test_read_groups_rejects_unknown_keys(tmp_path):
    path = tmp_path / "groups.json"
    path.write_text(
        json.dumps(
            {
                "groups": [{"name": "One", "domains": ["a.example"], "weight": 1}],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(GroupError, match="unknown key"):
        read_groups(path, ["a.example"])


def test_committed_groups_cover_the_committed_population():
    root = Path(__file__).resolve().parents[1]
    population = read_population(root / "data" / "domains.txt")
    groups = read_groups(root / "data" / "groups.json", population)
    assert len(population) == 78
    assert Counter(groups.values()) == {
        "Universities": 46,
        "Public administrations": 8,
        "Critical services": 24,
    }


def test_read_population_deduplicates(tmp_path):
    path = tmp_path / "domains.txt"
    path.write_text(
        "# comment\nExample.com\nexample.com.\n\n  otherexample.org  \n",
        encoding="utf-8",
    )
    assert read_population(path) == ["example.com", "otherexample.org"]


def test_total_failure_detects_a_dead_resolver():
    def dead(name: str, rtype: str) -> Answer:
        return Answer(name, rtype, -1, (), "connection refused")

    snapshot = build_snapshot(["one.example", "two.example"], dead, META)
    assert total_failure(snapshot["results"]) is True


def test_total_failure_is_false_when_domains_resolve():
    snapshot = build_snapshot(["good.example", "bad.example"], fetch, META)
    assert total_failure(snapshot["results"]) is False
