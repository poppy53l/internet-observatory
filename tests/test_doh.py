from __future__ import annotations

import json

from observatory.doh import Answer, DohClient


def test_client_parses_doh_payload_and_filters_types():
    payload = {
        "Status": 0,
        "Answer": [
            {"name": "example.com", "type": 5, "data": "example.com."},
            {"name": "example.com", "type": 16, "data": '"v=spf1 -all"'},
        ],
    }
    parsed = DohClient._parse("example.com", "TXT", payload)
    assert parsed.status == 0
    assert parsed.data == ('"v=spf1 -all"',)


def test_client_reports_nxdomain():
    parsed = DohClient._parse("missing.example", "TXT", {"Status": 3})
    assert parsed.missing is True
    assert parsed.ok is False


def test_cache_roundtrip(tmp_path):
    client = DohClient(cache_dir=tmp_path)
    original = Answer("example.com", "MX", 0, ("10 mail.example.com.",))
    client._write_cache(client._key("example.com", "MX"), original)
    cached = client._read_cache(client._key("example.com", "MX"))
    assert cached == original


def test_offline_without_cache_returns_error(tmp_path):
    client = DohClient(cache_dir=tmp_path, offline=True)
    result = client.query("example.com", "TXT")
    assert result.status == -1
    assert "offline" in str(result.error)


def test_offline_with_cache_does_not_use_network(tmp_path):
    client = DohClient(cache_dir=tmp_path)
    original = Answer("example.com", "TXT", 0, ('"v=spf1 -all"',))
    path = tmp_path / f"{client._key('example.com', 'TXT')}.json"
    path.write_text(json.dumps(original.to_dict()), encoding="utf-8")

    offline = DohClient(cache_dir=tmp_path, offline=True)
    result = offline.query("example.com", "TXT")
    assert result.status == 0
    assert result.data == ('"v=spf1 -all"',)
