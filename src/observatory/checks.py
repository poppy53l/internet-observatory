"""Record-level checks for SPF, DMARC, DKIM, and MX.

Every function consumes plain record strings and returns plain dictionaries, so
the whole module is testable offline with captured fixtures.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable

from .doh import Answer

#: DKIM selectors are not enumerable from DNS. This list covers the defaults
#: used by the common hosted providers and control panels, and nothing more.
COMMON_DKIM_SELECTORS: tuple[str, ...] = (
    "default",
    "google",
    "selector1",
    "selector2",
    "k1",
    "s1",
    "s2",
    "mail",
    "dkim",
    "smtp",
)

_LOOKUP_MECHANISMS = frozenset({"include", "a", "mx", "ptr", "exists"})
_SPF_QUALIFIERS = {"+": "pass", "-": "fail", "~": "softfail", "?": "neutral"}

Fetcher = Callable[[str, str], Answer]


def parse_txt(data: str) -> str:
    """Join a DNS TXT record into its logical string.

    A TXT record may be split into several quoted chunks (and may contain
    ``\\DDD`` decimal escapes); all chunks belong to the same value.
    """
    chunks: list[str] = []
    index = 0
    length = len(data)
    while index < length:
        if data[index] != '"':
            index += 1
            continue
        index += 1
        chunk: list[str] = []
        while index < length and data[index] != '"':
            char = data[index]
            if char == "\\" and index + 1 < length:
                following = data[index + 1]
                if following.isdigit():
                    digits = ""
                    cursor = index + 1
                    while cursor < length and len(digits) < 3 and data[cursor].isdigit():
                        digits += data[cursor]
                        cursor += 1
                    chunk.append(chr(int(digits)))
                    index = cursor
                    continue
                chunk.append(following)
                index += 2
                continue
            chunk.append(char)
            index += 1
        chunks.append("".join(chunk))
        index += 1
    return "".join(chunks)


def txt_records(answer: Answer) -> list[str]:
    """Parsed TXT strings for an answer, or an empty list if it is absent."""
    if not answer.ok:
        return []
    return [parse_txt(item) for item in answer.data]


def parse_spf(records: list[str]) -> dict[str, object]:
    """Extract the SPF policy, the lookup budget, and structural errors."""
    candidates = [record for record in records if record.strip().lower().startswith("v=spf1")]
    if not candidates:
        return {"present": False, "policy": "missing", "lookups": 0, "error": None}
    if len(candidates) > 1:
        return {
            "present": True,
            "policy": "invalid",
            "lookups": 0,
            "error": "multiple SPF records",
        }

    terms = candidates[0].split()[1:]
    policy = "neutral"
    for term in terms:
        if term.lstrip("+-~?").lower() == "all":
            qualifier = term[0] if term[:1] in _SPF_QUALIFIERS else "+"
            policy = _SPF_QUALIFIERS[qualifier]

    lookups = 0
    for term in terms:
        bare = term.lstrip("+-~?").lower()
        if bare.startswith("redirect="):
            lookups += 1
            continue
        mechanism = re.split(r"[:/]", bare, maxsplit=1)[0]
        if mechanism in _LOOKUP_MECHANISMS:
            lookups += 1

    return {"present": True, "policy": policy, "lookups": lookups, "error": None}


def parse_dmarc(records: list[str]) -> dict[str, object]:
    """Extract the DMARC policy, the percentage, and whether reports are set."""
    candidates = [record for record in records if record.strip().lower().startswith("v=dmarc1")]
    if not candidates:
        return {"present": False, "policy": "missing", "pct": 0, "rua": False, "error": None}
    if len(candidates) > 1:
        return {
            "present": True,
            "policy": "invalid",
            "pct": 0,
            "rua": False,
            "error": "multiple DMARC records",
        }

    tags: dict[str, str] = {}
    for part in candidates[0].split(";"):
        key, separator, value = part.partition("=")
        if separator:
            tags[key.strip().lower()] = value.strip()

    policy = tags.get("p", "").lower()
    if policy not in {"none", "quarantine", "reject"}:
        return {
            "present": True,
            "policy": "invalid",
            "pct": 0,
            "rua": "rua" in tags,
            "error": "missing or invalid p= tag",
        }

    pct_text = tags.get("pct", "100")
    pct = int(pct_text) if pct_text.isdigit() else 100
    return {
        "present": True,
        "policy": policy,
        "pct": max(0, min(100, pct)),
        "rua": "rua" in tags,
        "error": None,
    }


def parse_dkim(records_by_selector: dict[str, list[str]]) -> dict[str, object]:
    """Find published DKIM keys among the tested selectors."""
    found: list[str] = []
    revoked: list[str] = []
    for selector, records in sorted(records_by_selector.items()):
        for record in records:
            compact = record.replace(" ", "")
            if not (compact.lower().startswith("v=dkim1") or "p=" in compact.lower()):
                continue
            found.append(selector)
            key = re.search(r"(?:^|;)p=([^;]*)", compact)
            if key is not None and key.group(1) == "":
                revoked.append(selector)
            break
    return {"selectors": found, "revoked": revoked}


def parse_mx(records: tuple[str, ...] | list[str]) -> dict[str, object]:
    """Count MX records and detect a null MX (``0 .``)."""
    entries: list[tuple[int, str]] = []
    for record in records:
        parts = record.split()
        if len(parts) == 2 and parts[0].isdigit():
            entries.append((int(parts[0]), parts[1].rstrip(".")))
    null = any(preference == 0 and host == "" for preference, host in entries)
    return {"count": len(entries), "null": null}


def collect_domain(
    domain: str,
    fetch: Fetcher,
    answers: list[Answer] | None = None,
) -> dict[str, object]:
    """Run every check for one domain and return a flat record.

    ``fetch`` is called once per DNS query. When ``answers`` is provided, every
    answer is appended to it so the caller can archive the raw responses.
    """

    captured: list[Answer] = []

    def lookup(name: str, rtype: str) -> Answer:
        answer = fetch(name, rtype)
        captured.append(answer)
        if answers is not None:
            answers.append(answer)
        return answer

    spf = parse_spf(txt_records(lookup(domain, "TXT")))
    dmarc = parse_dmarc(txt_records(lookup(f"_dmarc.{domain}", "TXT")))
    dkim = parse_dkim(
        {
            selector: txt_records(lookup(f"{selector}._domainkey.{domain}", "TXT"))
            for selector in COMMON_DKIM_SELECTORS
        }
    )
    mx = parse_mx(lookup(domain, "MX").data)

    errors: list[str] = []
    failed = [answer for answer in captured if answer.status not in (0, 3)]
    messages = Counter(answer.error or f"status {answer.status}" for answer in failed)
    if len(messages) == 1 and len(failed) > 2:
        errors.append(f"{len(failed)} queries failed: {next(iter(messages))}")
    else:
        for answer in failed:
            detail = answer.error or f"status {answer.status}"
            errors.append(f"{answer.rtype} {answer.name}: {detail}")
    for check in (spf, dmarc):
        if check["error"]:
            errors.append(str(check["error"]))
    if int(spf["lookups"]) > 10:  # type: ignore[arg-type]
        errors.append(f"SPF lookup count {spf['lookups']} exceeds 10")

    return {
        "domain": domain,
        "spf_present": spf["present"],
        "spf_policy": spf["policy"],
        "spf_lookups": spf["lookups"],
        "dmarc_present": dmarc["present"],
        "dmarc_policy": dmarc["policy"],
        "dmarc_pct": dmarc["pct"],
        "dmarc_rua": dmarc["rua"],
        "dkim_selectors": ",".join(dkim["selectors"]),  # type: ignore[arg-type]
        "dkim_revoked": bool(dkim["revoked"]),
        "mx_count": mx["count"],
        "null_mx": mx["null"],
        "errors": "; ".join(errors),
    }
