"""Render a snapshot as a Markdown report."""

from __future__ import annotations

from collections import Counter
from typing import Any

GRADES = ["A", "B", "C", "D", "F"]
LIST_LIMIT = 12


def _table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def _listing(domains: list[str]) -> str:
    if not domains:
        return "none"
    shown = domains[:LIST_LIMIT]
    text = ", ".join(f"`{domain}`" for domain in shown)
    extra = len(domains) - len(shown)
    if extra:
        text += f" and {extra} more"
    return text


def _share(count: int, total: int) -> str:
    return f"{count} ({100 * count / total:.0f}%)" if total else "0"


def render(snapshot: dict[str, Any]) -> str:
    """Return the full Markdown report for one snapshot."""
    meta = snapshot["meta"]
    results = snapshot["results"]
    total = len(results)

    grades = Counter(row["grade"] for row in results)
    dmarc = Counter(row["dmarc_policy"] for row in results)
    spf = Counter(row["spf_policy"] for row in results)
    mean = sum(row["score"] for row in results) / total if total else 0.0
    with_dkim = sum(1 for row in results if row["dkim_selectors"])
    with_mx = sum(1 for row in results if row["mx_count"] and not row["null_mx"])

    lines: list[str] = []
    lines.append("# Email authentication posture")
    lines.append("")
    lines.append(f"**Population:** {total} domains · **Snapshot:** {meta['generated_at']}  ")
    lines.append(
        f"**Resolver:** {meta['endpoint']} · **Tool:** internet-observatory {meta['tool_version']}"
    )
    lines.append("")

    lines.append("## Headline")
    lines.append("")
    lines.append(
        _table(
            ["Measure", "Value"],
            [
                ["Mean score", f"{mean:.1f} / 100"],
                ["Graded A", _share(grades["A"], total)],
                ["DMARC at `p=reject`", _share(dmarc["reject"], total)],
                ["SPF with `-all`", _share(spf["fail"], total)],
                ["DKIM key found", _share(with_dkim, total)],
                ["Usable MX", _share(with_mx, total)],
            ],
        )
    )
    lines.append("")

    lines.append("## Grade distribution")
    lines.append("")
    lines.append(
        _table(
            ["Grade", "Domains", "Share"],
            [
                [grade, grades[grade], f"{100 * grades[grade] / total:.0f}%" if total else "0%"]
                for grade in GRADES
            ],
        )
    )
    lines.append("")

    lines.append("## Findings")
    lines.append("")
    no_dmarc = sorted(row["domain"] for row in results if not row["dmarc_present"])
    monitor_only = sorted(row["domain"] for row in results if row["dmarc_policy"] == "none")
    weak_spf = sorted(
        row["domain"] for row in results if row["spf_policy"] in {"missing", "pass", "invalid"}
    )
    no_dkim = sorted(row["domain"] for row in results if not row["dkim_selectors"])
    broken = sorted(row["domain"] for row in results if row["errors"])

    findings = [
        ("No DMARC record", no_dmarc),
        ("DMARC in monitor-only mode (`p=none`)", monitor_only),
        ("SPF missing, invalid, or permissive (`+all`)", weak_spf),
        (f"No DKIM key among the {meta['dkim_selectors_tested']} selectors tested", no_dkim),
        ("Collection errors", broken),
    ]
    for label, domains in findings:
        count = f" ({len(domains)})" if domains else ""
        lines.append(f"- **{label}{count}:** {_listing(domains)}")
    lines.append("")

    lines.append("## All domains")
    lines.append("")
    rows: list[list[Any]] = []
    for row in sorted(results, key=lambda item: (item["score"], item["domain"])):
        dmarc_cell = (
            f"{row['dmarc_policy']} {row['dmarc_pct']}%" if row["dmarc_present"] else "missing"
        )
        dkim_cell = row["dkim_selectors"].count(",") + 1 if row["dkim_selectors"] else 0
        rows.append(
            [
                row["domain"],
                row["grade"],
                row["score"],
                f"{row['spf_policy']} ({row['spf_lookups']})",
                dmarc_cell,
                dkim_cell,
                row["mx_count"],
            ]
        )
    lines.append(
        _table(
            ["Domain", "Grade", "Score", "SPF (lookups)", "DMARC", "DKIM", "MX"],
            rows,
        )
    )
    lines.append("")

    lines.append("## Method and limits")
    lines.append("")
    lines.append(
        "Every value comes from public DNS queries against the resolver above at "
        "the snapshot time. The scoring rubric is fixed and additive: SPF 25, DMARC "
        "35, DKIM 25, MX 15, with partial credit for weaker policies. DKIM "
        "selectors cannot be enumerated from DNS, so only a fixed list of common "
        "selectors is tested: a missing key here is not proof that no key exists. "
        "See `docs/methodology.md` for the exact queries, the scoring table, and "
        "the known limitations."
    )
    lines.append("")
    lines.append(
        "Raw answers are stored in `records.json`; `results.csv` holds the scored "
        "table; this file is generated from both, never edited by hand."
    )
    lines.append("")
    return "\n".join(lines)
