from __future__ import annotations

import csv
import json

from observatory.doh import Answer
from observatory.report import render
from observatory.snapshot import (
    build_snapshot,
    read_population,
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
    assert rows[0]["null_mx"] == "yes"
    assert rows[1]["dkim_revoked"] == "no"

    records = json.loads((tmp_path / "records.json").read_text(encoding="utf-8"))
    assert records["meta"]["population_size"] == 2
    assert len(records["results"]) == 2

    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "Email authentication posture" in report
    assert "bad.example" in report


def test_report_reports_findings():
    snapshot = build_snapshot(["good.example", "bad.example"], fetch, META)
    report = render(snapshot)
    assert "No DMARC record (1)" in report
    assert "`bad.example`" in report
    assert "Mean score" in report
    assert "50.0 / 100" in report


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
