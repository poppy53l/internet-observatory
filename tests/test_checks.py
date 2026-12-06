from __future__ import annotations

from observatory.checks import (
    collect_domain,
    parse_dkim,
    parse_dmarc,
    parse_mx,
    parse_spf,
    parse_txt,
)
from observatory.doh import Answer


def answer(name: str, rtype: str, *data: str, status: int = 0) -> Answer:
    return Answer(name=name, rtype=rtype, status=status, data=tuple(data))


def fetcher(mapping: dict[tuple[str, str], Answer]):
    def fetch(name: str, rtype: str) -> Answer:
        return mapping.get((name, rtype), answer(name, rtype))

    return fetch


# --- TXT parsing ----------------------------------------------------------


def test_parse_txt_single_chunk():
    assert parse_txt('"v=spf1 -all"') == "v=spf1 -all"


def test_parse_txt_joins_chunks():
    assert parse_txt('"v=spf1 " "include:_spf.example.com -all"') == (
        "v=spf1 include:_spf.example.com -all"
    )


def test_parse_txt_handles_escapes():
    assert parse_txt('"v=DKIM1; p=abc\\"def"') == 'v=DKIM1; p=abc"def'
    assert parse_txt('"caf\\233"') == "café"


def test_parse_txt_empty():
    assert parse_txt("") == ""


# --- SPF ------------------------------------------------------------------


def test_spf_missing():
    result = parse_spf(['"v=google-site-verification=abc"'])
    assert result["present"] is False
    assert result["policy"] == "missing"


def test_spf_hard_fail():
    result = parse_spf(["v=spf1 include:_spf.example.com -all"])
    assert result["policy"] == "fail"
    assert result["lookups"] == 1


def test_spf_soft_fail_and_neutral():
    assert parse_spf(["v=spf1 ~all"])["policy"] == "softfail"
    assert parse_spf(["v=spf1 ?all"])["policy"] == "neutral"


def test_spf_permissive():
    assert parse_spf(["v=spf1 +all"])["policy"] == "pass"
    assert parse_spf(["v=spf1 all"])["policy"] == "pass"


def test_spf_multiple_records_are_invalid():
    result = parse_spf(["v=spf1 -all", "v=spf1 ~all"])
    assert result["policy"] == "invalid"
    assert "multiple" in str(result["error"])


def test_spf_lookup_budget():
    result = parse_spf(["v=spf1 include:a.example mx a:mail.example -all"])
    assert result["lookups"] == 3


def test_spf_redirect_counts_as_lookup():
    result = parse_spf(["v=spf1 redirect=_spf.example.com"])
    assert result["lookups"] == 1


# --- DMARC ----------------------------------------------------------------


def test_dmarc_missing():
    assert parse_dmarc([])["policy"] == "missing"


def test_dmarc_reject_with_pct_and_reports():
    result = parse_dmarc(["v=DMARC1; p=reject; pct=50; rua=mailto:d@example.com"])
    assert result["policy"] == "reject"
    assert result["pct"] == 50
    assert result["rua"] is True


def test_dmarc_defaults_to_full_percentage():
    result = parse_dmarc(["v=DMARC1; p=quarantine"])
    assert result["policy"] == "quarantine"
    assert result["pct"] == 100


def test_dmarc_without_policy_tag_is_invalid():
    result = parse_dmarc(["v=DMARC1; rua=mailto:d@example.com"])
    assert result["policy"] == "invalid"


def test_dmarc_multiple_records_are_invalid():
    result = parse_dmarc(["v=DMARC1; p=reject", "v=DMARC1; p=none"])
    assert result["policy"] == "invalid"


# --- DKIM -----------------------------------------------------------------


def test_dkim_finds_published_key():
    result = parse_dkim({"default": ["v=DKIM1; k=rsa; p=MIIB"]})
    assert result["selectors"] == ["default"]
    assert result["revoked"] == []


def test_dkim_detects_revoked_key():
    result = parse_dkim({"google": ["v=DKIM1; k=rsa; p="]})
    assert result["selectors"] == ["google"]
    assert result["revoked"] == ["google"]


def test_dkim_ignores_unrelated_txt():
    result = parse_dkim({"s1": ['"some-verification-token"']})
    assert result["selectors"] == []


# --- MX -------------------------------------------------------------------


def test_mx_counts_records():
    result = parse_mx(["10 mail.example.com.", "20 backup.example.com."])
    assert result["count"] == 2
    assert result["null"] is False


def test_mx_detects_null_mx():
    result = parse_mx(["0 ."])
    assert result["null"] is True


# --- full record ----------------------------------------------------------


def test_collect_domain_full_record():
    mapping = {
        ("example.com", "TXT"): answer("example.com", "TXT", '"v=spf1 -all"'),
        ("_dmarc.example.com", "TXT"): answer("_dmarc.example.com", "TXT", '"v=DMARC1; p=reject"'),
        ("default._domainkey.example.com", "TXT"): answer(
            "default._domainkey.example.com", "TXT", '"v=DKIM1; p=MIIB"'
        ),
        ("example.com", "MX"): answer("example.com", "MX", "10 mail.example.com."),
    }
    record = collect_domain("example.com", fetcher(mapping))
    assert record["spf_policy"] == "fail"
    assert record["dmarc_policy"] == "reject"
    assert record["dkim_selectors"] == "default"
    assert record["mx_count"] == 1
    assert record["errors"] == ""


def test_collect_domain_records_transport_errors():
    def fetch(name: str, rtype: str) -> Answer:
        if rtype == "MX":
            return Answer(name, rtype, -1, (), "connection refused")
        return answer(name, rtype)

    record = collect_domain("example.com", fetch)
    assert "connection refused" in str(record["errors"])
