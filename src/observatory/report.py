"""Render a snapshot as a Markdown report."""

from __future__ import annotations

from collections import Counter
from typing import Any

from . import __version__
from .stats import format_share, wilson_interval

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


def _pct(count: int, total: int) -> str:
    return f"{100 * count / total:.0f}%" if total else "0%"


def _ci(count: int, total: int) -> str:
    if not total:
        return "\u2014"
    low, high = wilson_interval(count, total)
    return f"{100 * low:.0f}\u2013{100 * high:.0f}%"


def _share_cell(count: int, total: int) -> str:
    if not total:
        return "0"
    return f"{_pct(count, total)} ({_ci(count, total)})"


def _proportion_row(label: str, count: int, total: int) -> list[str]:
    return [label, f"{count}/{total}", _pct(count, total), _ci(count, total)]


def _group_rows(results: list[dict[str, Any]], order: list[str]) -> list[list[Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in results:
        grouped.setdefault(row.get("group") or "Ungrouped", []).append(row)

    names = [name for name in order if name in grouped]
    names += [name for name in sorted(grouped) if name not in names]

    rows: list[list[Any]] = []
    for name in names:
        members = grouped[name]
        total = len(members)
        reject = sum(1 for row in members if row["dmarc_policy"] == "reject")
        spf_fail = sum(1 for row in members if row["spf_policy"] == "fail")
        with_dkim = sum(1 for row in members if row["dkim_selectors"])
        rows.append(
            [
                name,
                total,
                _share_cell(reject, total),
                _share_cell(spf_fail, total),
                _share_cell(with_dkim, total),
            ]
        )
    return rows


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
    lines.append(
        f"**Population:** {total} named domains \u00b7 **Snapshot:** {meta['generated_at']}  "
    )
    scored_with = meta.get("rescored_with")
    collected = f"**Collected by:** internet-observatory {meta['tool_version']}"
    if scored_with:
        collected += f", scored with {scored_with}"
    lines.append(f"{collected} \u00b7 **Resolver:** {meta['endpoint']}")
    lines.append("")
    lines.append(
        "**Scope:** a fixed convenience sample, not a random or national sample. "
        "The numbers describe these domains only."
    )
    lines.append("")

    lines.append("## Headline")
    lines.append("")
    lines.append(
        _table(
            ["Measure", "Domains", "Share", "95% CI"],
            [
                _proportion_row("DMARC at `p=reject`", dmarc["reject"], total),
                _proportion_row("SPF ending in `-all`", spf["fail"], total),
                _proportion_row("DKIM key found", with_dkim, total),
                _proportion_row("Usable MX", with_mx, total),
                _proportion_row("Rubric grade A", grades["A"], total),
            ],
        )
    )
    lines.append("")
    lines.append(
        f"Across all {total} domains, the mean rubric score is {mean:.1f}/100. "
        "The score is a communication device, not a ranking; the headline above does "
        "not depend on it."
    )
    lines.append("")
    lines.append(
        "The intervals are Wilson score intervals for a count out of a fixed "
        "denominator. They show how much a share of this size would move under "
        "binomial resampling of these domains; they are not a margin of error for "
        "Spanish institutions as a whole."
    )
    lines.append("")

    lines.append("## Grade distribution")
    lines.append("")
    lines.append(
        _table(
            ["Grade", "Domains", "Share", "95% CI"],
            [
                [
                    grade,
                    grades[grade],
                    _pct(grades[grade], total),
                    _ci(grades[grade], total),
                ]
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
        count = len(domains)
        lines.append(f"- **{label} \u2014 {format_share(count, total)}:** {_listing(domains)}")
    lines.append("")

    group_order = meta.get("group_order") or []
    if any(row.get("group") for row in results):
        lines.append("## By population group")
        lines.append("")
        lines.append(
            "Group shares are percentages of each group's own domains, with the "
            "Wilson 95% interval in parentheses. The groups are small, so the "
            "intervals are wide; they describe this list, not the sector."
        )
        lines.append("")
        lines.append(
            _table(
                [
                    "Group",
                    "Domains",
                    "DMARC `p=reject`",
                    "SPF `-all`",
                    "DKIM key",
                ],
                _group_rows(results, group_order),
            )
        )
        lines.append("")

        grouped: dict[str, list[dict[str, Any]]] = {}
        for row in results:
            grouped.setdefault(row.get("group") or "Ungrouped", []).append(row)
        largest = sorted(grouped.items(), key=lambda item: len(item[1]), reverse=True)[:2]
        shares = [
            (
                sum(1 for row in members if row["dmarc_policy"] == "reject") / len(members),
                name,
                len(members),
            )
            for name, members in largest
        ]
        shares.sort(reverse=True)
        if len(shares) == 2:
            high, low = shares
            lines.append(
                f"Among the two largest groups, {high[1]} sits at {high[0]:.0%} "
                f"`p=reject`, while {low[1]} sits at {low[0]:.0%}. The groups have "
                f"{high[2]} and {low[2]} domains, so read the intervals before "
                "treating the difference as settled."
            )
            lines.append("")

    lines.append("## All domains")
    lines.append("")
    if any(row.get("group") for row in results):
        lines.append("Sorted by group and domain, not by score; the rubric is not a ranking.")
        lines.append("")
        position = {name: index for index, name in enumerate(group_order)}
        ordered = sorted(
            results,
            key=lambda item: (
                position.get(item.get("group") or "", len(position)),
                item["domain"],
            ),
        )
    else:
        ordered = sorted(results, key=lambda item: item["domain"])

    headers = ["Domain", "Grade", "Score", "SPF (lookups)", "DMARC", "DKIM", "MX"]
    grouped_results = any(row.get("group") for row in results)
    if grouped_results:
        headers.insert(1, "Group")

    rows: list[list[Any]] = []
    for row in ordered:
        dmarc_cell = row["dmarc_policy"] if row["dmarc_present"] else "missing"
        dkim_cell = row["dkim_selectors"].count(",") + 1 if row["dkim_selectors"] else 0
        table_row: list[Any] = [
            row["domain"],
            row["grade"],
            row["score"],
            f"{row['spf_policy']} ({row['spf_lookups']})",
            dmarc_cell,
            dkim_cell,
            row["mx_count"],
        ]
        if grouped_results:
            table_row.insert(1, row.get("group") or "Ungrouped")
        rows.append(table_row)
    lines.append(_table(headers, rows))
    lines.append("")
    if any(row["dmarc_present"] and int(row.get("dmarc_pct", 100)) != 100 for row in results):
        lines.append(
            "Some domains publish a `pct` value below 100. RFC 9989 removed the "
            "tag, so it is retained in `results.csv` but is not read as partial "
            "enforcement."
        )
        lines.append("")

    lines.append("## Method and limits")
    lines.append("")
    lines.append(
        "Every value comes from public DNS queries against the resolver above at "
        "the snapshot time. The scoring rubric is fixed and additive: SPF 25, DMARC "
        "35, DKIM 25, MX 15, with partial credit for weaker policies and a penalty "
        "above 10 SPF lookups. The score is a communication device, not a ranking: "
        "the headline shares do not use it, and a few points of difference is not a "
        "claim that one institution is better than another."
    )
    lines.append("")
    group_sizes = Counter(row.get("group") or "Ungrouped" for row in results)
    smallest = min(group_sizes.values()) if group_sizes else 0
    lines.append(
        "Each share carries a Wilson 95% binomial interval. Because the population "
        "is a fixed convenience sample, the interval shows how much a percentage of "
        "this size would move under binomial resampling of the same domains; it is "
        "not a margin of error for Spanish institutions as a whole."
        + (
            f" The smallest group has {smallest} domains, so its interval spans tens of points."
            if smallest
            else ""
        )
    )
    lines.append("")
    lines.append(
        "DKIM selectors cannot be enumerated from DNS, so only a fixed list of "
        f"common selectors is tested ({meta['dkim_selectors_tested']}): a missing "
        "key here is not proof that no key exists. See `docs/methodology.md` for the "
        "exact queries, the scoring table, and the known limitations."
    )
    lines.append("")
    lines.append(
        "Raw answers are stored in `records.json`; `results.csv` holds the scored "
        "table, including the group column; this file is generated from both, never "
        "edited by hand."
    )
    lines.append("")
    lines.append(f"_Rendered by internet-observatory {__version__} from records.json._")
    lines.append("")
    return "\n".join(lines)
