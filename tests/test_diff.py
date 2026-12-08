from __future__ import annotations

import json
from pathlib import Path

import pytest

from observatory.cli import main
from observatory.diff import (
    DiffError,
    compare_snapshots,
    load_snapshot,
    render_diff,
    write_diff,
)
from observatory.doh import Answer
from observatory.snapshot import build_snapshot, write_snapshot

META_BEFORE = {
    "generated_at": "2026-12-06T10:00:00Z",
    "endpoint": "https://cloudflare-dns.com/dns-query",
    "tool_version": "0.2.0",
    "population_size": 1,
    "dkim_selectors_tested": 10,
    "offline": False,
}

META_AFTER = {
    **META_BEFORE,
    "generated_at": "2026-12-07T10:00:00Z",
    "tool_version": "0.3.0",
}

FULL = {
    ("good.example", "TXT"): ('"v=spf1 -all"',),
    ("_dmarc.good.example", "TXT"): ('"v=DMARC1; p=reject"',),
    ("default._domainkey.good.example", "TXT"): ('"v=DKIM1; p=MIIB"',),
    ("good.example", "MX"): ("10 mail.good.example.",),
}

FULL_WITH_RUA = {
    **FULL,
    ("_dmarc.good.example", "TXT"): ('"v=DMARC1; p=reject; rua=mailto:dmarc@good.example"',),
}


def answer(name: str, rtype: str, *data: str) -> Answer:
    return Answer(name=name, rtype=rtype, status=0, data=tuple(data))


def fetcher(records: dict[tuple[str, str], tuple[str, ...]]):
    def fetch(name: str, rtype: str) -> Answer:
        return answer(name, rtype, *records.get((name, rtype), ()))

    return fetch


def snapshot(records, meta=META_BEFORE):
    return build_snapshot(["good.example"], fetcher(records), meta)


def test_compare_detects_an_improvement():
    before = snapshot({})
    after = snapshot(FULL, META_AFTER)
    diff = compare_snapshots(before, after)

    assert diff["summary"]["common"] == 1
    assert diff["summary"]["improved"] == 1
    assert diff["summary"]["regressed"] == 0
    assert diff["added"] == []
    assert diff["removed"] == []

    change = diff["changed"][0]
    assert change["domain"] == "good.example"
    assert change["direction"] == "improved"
    assert change["score_before"] == 0
    assert change["score_after"] == 100
    assert change["score_delta"] == 100
    assert change["fields"]["dmarc_policy"] == ["missing", "reject"]
    assert change["fields"]["spf_policy"] == ["missing", "fail"]
    assert change["fields"]["dkim_selectors"] == [[], ["default"]]

    assert diff["transitions"]["dmarc_policy"] == [
        {
            "from": "missing",
            "to": "reject",
            "domains": 1,
            "names": ["good.example"],
        }
    ]


def test_compare_detects_a_regression():
    before = snapshot(FULL)
    after = snapshot({}, META_AFTER)
    diff = compare_snapshots(before, after)

    assert diff["summary"]["regressed"] == 1
    change = diff["changed"][0]
    assert change["direction"] == "regressed"
    assert change["score_before"] == 100
    assert change["score_after"] == 0
    assert diff["transitions"]["spf_policy"][0]["from"] == "fail"
    assert diff["transitions"]["spf_policy"][0]["to"] == "missing"


def test_compare_treats_a_score_neutral_edit_as_neutral():
    before = snapshot(FULL)
    after = snapshot(FULL_WITH_RUA, META_AFTER)
    diff = compare_snapshots(before, after)

    assert diff["summary"]["neutral"] == 1
    assert diff["summary"]["improved"] == 0
    change = diff["changed"][0]
    assert change["direction"] == "neutral"
    assert change["score_delta"] == 0
    assert change["fields"]["dmarc_rua"] == [False, True]


def test_compare_handles_added_and_removed_domains():
    before = build_snapshot(["old.example"], fetcher(FULL), META_BEFORE)
    after = build_snapshot(["new.example"], fetcher(FULL), META_AFTER)
    diff = compare_snapshots(before, after)

    assert diff["added"] == ["new.example"]
    assert diff["removed"] == ["old.example"]
    assert diff["summary"]["common"] == 0
    assert diff["changed"] == []
    assert diff["summary"]["mean_score_before"] == 0.0
    assert diff["summary"]["mean_score_after"] == 0.0


def test_compare_reports_a_group_reassignment_separately():
    before = build_snapshot(
        ["good.example"], fetcher(FULL), META_BEFORE, groups={"good.example": "Universities"}
    )
    after = build_snapshot(
        ["good.example"],
        fetcher(FULL),
        META_AFTER,
        groups={"good.example": "Critical services"},
    )
    diff = compare_snapshots(before, after)

    assert diff["group_changes"] == [
        {
            "domain": "good.example",
            "from": "Universities",
            "to": "Critical services",
        }
    ]
    assert diff["changed"] == []
    assert diff["summary"]["unchanged"] == 1
    assert "Regrouped (1)" in render_diff(diff)


def test_render_diff_reports_shares_changes_and_limits():
    diff = compare_snapshots(snapshot({}), snapshot(FULL, META_AFTER))
    text = render_diff(diff)

    assert "# Snapshot diff" in text
    assert "DMARC at `p=reject`" in text
    assert "95% CI" in text
    assert "good.example" in text
    assert "DMARC missing -> reject" in text
    assert "domains present in both snapshots" in text
    assert "not a significance test" in text


def test_write_diff_writes_markdown_and_json(tmp_path: Path):
    diff = compare_snapshots(snapshot({}), snapshot(FULL, META_AFTER))
    write_diff(diff, tmp_path)

    assert (tmp_path / "diff.md").read_text(encoding="utf-8").startswith("# Snapshot diff")
    payload = json.loads((tmp_path / "diff.json").read_text(encoding="utf-8"))
    assert payload["summary"]["improved"] == 1
    assert payload["changed"][0]["domain"] == "good.example"


def test_load_snapshot_reads_records(tmp_path: Path):
    write_snapshot(snapshot(FULL), tmp_path)
    loaded = load_snapshot(tmp_path)
    assert loaded["results"][0]["domain"] == "good.example"


def test_load_snapshot_rejects_a_missing_file(tmp_path: Path):
    with pytest.raises(DiffError, match="no records.json"):
        load_snapshot(tmp_path)


def test_load_snapshot_rejects_invalid_json(tmp_path: Path):
    (tmp_path / "records.json").write_text("{not json}", encoding="utf-8")
    with pytest.raises(DiffError, match="invalid JSON"):
        load_snapshot(tmp_path)


def test_load_snapshot_rejects_an_object_without_results(tmp_path: Path):
    (tmp_path / "records.json").write_text("{}", encoding="utf-8")
    with pytest.raises(DiffError, match="results array"):
        load_snapshot(tmp_path)


def test_cli_diff_writes_artifacts(tmp_path: Path):
    write_snapshot(snapshot({}), tmp_path / "before")
    write_snapshot(snapshot(FULL, META_AFTER), tmp_path / "after")
    out = tmp_path / "out"

    code = main(
        [
            "diff",
            str(tmp_path / "before"),
            str(tmp_path / "after"),
            "--out",
            str(out),
        ]
    )
    assert code == 0
    assert (out / "diff.md").exists()
    assert (out / "diff.json").exists()


def test_snapshot_diff_against_fails_before_collecting(tmp_path: Path):
    domains = tmp_path / "domains.txt"
    domains.write_text("good.example\n", encoding="utf-8")

    code = main(
        [
            "snapshot",
            "--domains",
            str(domains),
            "--diff-against",
            str(tmp_path / "missing"),
        ]
    )
    assert code == 2
