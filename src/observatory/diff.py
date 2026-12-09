"""Compare two snapshots and render a domain-by-domain diff.

The diff is deliberately a comparison of scored rows, not a re-parse of raw DNS
answers. It answers a narrow question: for the domains present in both
snapshots, what changed in the published record set and the rubric score?
Added and removed domains are reported separately and excluded from share
changes, because the population is supposed to be frozen between editions.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from . import __version__
from .stats import wilson_interval

COMPARED_FIELDS = (
    "grade",
    "score",
    "spf_policy",
    "spf_lookups",
    "dmarc_policy",
    "dmarc_pct",
    "dmarc_rua",
    "dkim_selectors",
    "dkim_revoked",
    "mx_count",
    "null_mx",
    "errors",
)

FIELD_LABELS = {
    "group": "Group",
    "grade": "Grade",
    "spf_policy": "SPF",
    "spf_lookups": "SPF lookups",
    "dmarc_policy": "DMARC",
    "dmarc_pct": "DMARC pct",
    "dmarc_rua": "DMARC rua",
    "dkim_selectors": "DKIM",
    "dkim_revoked": "DKIM revoked",
    "mx_count": "MX",
    "null_mx": "Null MX",
    "errors": "Errors",
}

LIST_LIMIT = 12


class DiffError(ValueError):
    """Raised when a snapshot cannot be read for comparison."""


def load_snapshot(directory: str | Path) -> dict[str, Any]:
    """Read ``records.json`` from a snapshot directory."""
    path = Path(directory) / "records.json"
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise DiffError(f"no records.json in {directory}") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise DiffError(f"{path}: invalid JSON: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise DiffError(f"{path}: expected an object with a results array")
    return data


def _meta(snapshot: dict[str, Any]) -> dict[str, Any]:
    meta = snapshot.get("meta") or {}
    return {
        "generated_at": meta.get("generated_at", ""),
        "tool_version": meta.get("tool_version", ""),
        "scored_with": meta.get("rescored_with", ""),
        "endpoint": meta.get("endpoint", ""),
        "population_size": meta.get("population_size", len(snapshot.get("results", []))),
    }


def _int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _normalise(field: str, value: Any) -> Any:
    if field == "dkim_selectors":
        parts = [part.strip() for part in str(value or "").split(",") if part.strip()]
        return tuple(sorted(parts))
    if field == "errors":
        parts = [part.strip() for part in str(value or "").split(";") if part.strip()]
        return tuple(sorted(parts))
    return value


def _field_value(row: dict[str, Any], field: str) -> Any:
    return _normalise(field, row.get(field, ""))


def _json_value(value: Any) -> Any:
    return list(value) if isinstance(value, tuple) else value


def _direction(before: dict[str, Any], after: dict[str, Any], fields: dict[str, Any]) -> str:
    if not fields:
        return "unchanged"
    delta = _int(after.get("score")) - _int(before.get("score"))
    old_errors = bool(_normalise("errors", before.get("errors", "")))
    new_errors = bool(_normalise("errors", after.get("errors", "")))
    if delta > 0 or (old_errors and not new_errors):
        return "improved"
    if delta < 0 or (new_errors and not old_errors):
        return "regressed"
    return "neutral"


def _shares(rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(rows)
    if not total:
        return {
            "total": 0,
            "dmarc_reject": 0,
            "spf_fail": 0,
            "dkim": 0,
            "mx": 0,
            "mean_score": 0.0,
        }
    return {
        "total": total,
        "dmarc_reject": sum(1 for row in rows if row.get("dmarc_policy") == "reject"),
        "spf_fail": sum(1 for row in rows if row.get("spf_policy") == "fail"),
        "dkim": sum(1 for row in rows if _normalise("dkim_selectors", row.get("dkim_selectors"))),
        "mx": sum(
            1 for row in rows if _int(row.get("mx_count")) > 0 and not bool(row.get("null_mx"))
        ),
        "mean_score": sum(_int(row.get("score")) for row in rows) / total,
    }


def _transitions(
    before: dict[str, dict[str, Any]],
    after: dict[str, dict[str, Any]],
    common: list[str],
    field: str,
) -> list[dict[str, Any]]:
    counts: Counter[tuple[str, str]] = Counter()
    names: dict[tuple[str, str], list[str]] = {}
    for domain in common:
        old = str(before[domain].get(field, ""))
        new = str(after[domain].get(field, ""))
        if old != new:
            counts[(old, new)] += 1
            names.setdefault((old, new), []).append(domain)

    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [
        {
            "from": old,
            "to": new,
            "domains": count,
            "names": sorted(names[(old, new)]),
        }
        for (old, new), count in ordered
    ]


def compare_snapshots(previous: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    """Return a structured diff between two snapshots.

    Share comparisons use only the domains present in both snapshots. Added and
    removed domains appear in their own lists and do not affect the summary.
    """
    before = {row["domain"]: row for row in previous.get("results", [])}
    after = {row["domain"]: row for row in current.get("results", [])}
    common = sorted(set(before) & set(after))
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))

    changed: list[dict[str, Any]] = []
    unchanged: list[str] = []
    group_changes: list[dict[str, str]] = []
    for domain in common:
        old_row = before[domain]
        new_row = after[domain]
        if str(old_row.get("group", "")) != str(new_row.get("group", "")):
            group_changes.append(
                {
                    "domain": domain,
                    "from": str(old_row.get("group", "")),
                    "to": str(new_row.get("group", "")),
                }
            )
        fields: dict[str, list[Any]] = {}
        for field in COMPARED_FIELDS:
            old_value = _field_value(old_row, field)
            new_value = _field_value(new_row, field)
            if old_value != new_value:
                fields[field] = [_json_value(old_value), _json_value(new_value)]

        if not fields:
            unchanged.append(domain)
            continue

        changed.append(
            {
                "domain": domain,
                "group": new_row.get("group", ""),
                "score_before": _int(old_row.get("score")),
                "score_after": _int(new_row.get("score")),
                "score_delta": _int(new_row.get("score")) - _int(old_row.get("score")),
                "direction": _direction(old_row, new_row, fields),
                "fields": fields,
            }
        )

    before_shares = _shares([before[domain] for domain in common])
    after_shares = _shares([after[domain] for domain in common])
    directions = Counter(item["direction"] for item in changed)

    summary = {
        "common": len(common),
        "added": len(added),
        "removed": len(removed),
        "improved": directions["improved"],
        "regressed": directions["regressed"],
        "neutral": directions["neutral"],
        "unchanged": len(unchanged),
        "mean_score_before": round(before_shares["mean_score"], 1),
        "mean_score_after": round(after_shares["mean_score"], 1),
        "mean_score_delta": round(after_shares["mean_score"] - before_shares["mean_score"], 1),
        "shares": {
            key: {
                "before": before_shares[key],
                "after": after_shares[key],
                "delta": after_shares[key] - before_shares[key],
            }
            for key in ("dmarc_reject", "spf_fail", "dkim", "mx")
        },
    }

    return {
        "previous": _meta(previous),
        "current": _meta(current),
        "added": added,
        "removed": removed,
        "group_changes": group_changes,
        "changed": changed,
        "unchanged": unchanged,
        "summary": summary,
        "transitions": {
            "dmarc_policy": _transitions(before, after, common, "dmarc_policy"),
            "spf_policy": _transitions(before, after, common, "spf_policy"),
        },
    }


def _pct(count: int, total: int) -> str:
    return f"{100 * count / total:.0f}%" if total else "0%"


def _ci(count: int, total: int) -> str:
    if not total:
        return "\u2014"
    low, high = wilson_interval(count, total)
    return f"95% CI {100 * low:.0f}\u2013{100 * high:.0f}%"


def _share_text(count: int, total: int) -> str:
    if not total:
        return "0/0"
    return f"{count}/{total} ({_pct(count, total)}; {_ci(count, total)})"


def _delta(count_before: int, count_after: int, total: int) -> str:
    delta = count_after - count_before
    if not total:
        return "\u2014"
    points = 100 * delta / total
    sign = "+" if points > 0 else ""
    return f"{sign}{points:.0f} pp"


def _display(field: str, value: Any) -> str:
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, list):
        if not value:
            return "none"
        return ", ".join(str(item) for item in value)
    if value in (None, ""):
        return "none"
    return str(value)


def _describe(field: str, old: Any, new: Any) -> str:
    return f"{FIELD_LABELS.get(field, field)} {_display(field, old)} -> {_display(field, new)}"


def _listing(items: list[str]) -> str:
    if not items:
        return "none"
    shown = items[:LIST_LIMIT]
    text = ", ".join(f"`{item}`" for item in shown)
    extra = len(items) - len(shown)
    return text + (f" and {extra} more" if extra else "")


def _table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def _summary_table(summary: dict[str, Any]) -> str:
    total = summary["common"]
    labels = (
        ("DMARC at `p=reject`", "dmarc_reject"),
        ("SPF ending in `-all`", "spf_fail"),
        ("DKIM key found", "dkim"),
        ("Usable MX", "mx"),
    )
    rows: list[list[Any]] = []
    for label, key in labels:
        share = summary["shares"][key]
        rows.append(
            [
                label,
                _share_text(share["before"], total),
                _share_text(share["after"], total),
                _delta(share["before"], share["after"], total),
            ]
        )
    return _table(["Measure", "Previous", "Current", "Change"], rows)


def render_diff(diff: dict[str, Any]) -> str:
    """Render a diff as Markdown."""
    previous = diff["previous"]
    current = diff["current"]
    summary = diff["summary"]
    lines: list[str] = []

    lines.append("# Snapshot diff")
    lines.append("")

    def provenance(item: dict[str, Any]) -> str:
        text = f"tool {item['tool_version']}"
        if item.get("scored_with"):
            text += f", rescored with {item['scored_with']}"
        return text

    lines.append(f"**Previous:** {previous['generated_at']} ({provenance(previous)})  ")
    lines.append(f"**Current:** {current['generated_at']} ({provenance(current)})  ")
    lines.append(
        f"**Common domains:** {summary['common']} \u00b7 "
        f"**Added:** {summary['added']} \u00b7 **Removed:** {summary['removed']}"
    )
    lines.append("")
    lines.append(
        "**Scope:** changes only. This compares the scored rows of two snapshots; "
        "it does not re-parse raw DNS answers. Share changes use only domains "
        "present in both snapshots, so a population change cannot masquerade as "
        "a posture change."
    )
    lines.append("")

    lines.append("## Summary")
    lines.append("")
    lines.append(_summary_table(summary))
    lines.append("")
    lines.append(
        f"The mean rubric score moved from {summary['mean_score_before']:.1f} to "
        f"{summary['mean_score_after']:.1f} ({summary['mean_score_delta']:+.1f}). "
        "The change column is arithmetic, not a significance test."
    )
    lines.append("")
    lines.append(
        f"Across the common domains: **{summary['improved']} improved**, "
        f"**{summary['regressed']} regressed**, **{summary['neutral']} changed "
        f"without a score move**, and **{summary['unchanged']} unchanged**."
    )
    lines.append("")

    lines.append("## Domains that changed")
    lines.append("")
    if diff["changed"]:
        rows: list[list[Any]] = []
        for item in diff["changed"]:
            details = [
                _describe(field, old, new)
                for field, (old, new) in item["fields"].items()
                if field != "score"
            ]
            rows.append(
                [
                    item["domain"],
                    item["group"] or "Ungrouped",
                    f"{item['score_before']} -> {item['score_after']} ({item['score_delta']:+d})",
                    item["direction"],
                    "; ".join(details) if details else "score only",
                ]
            )
        lines.append(_table(["Domain", "Group", "Score", "Direction", "Changes"], rows))
    else:
        lines.append("No scored fields changed among the common domains.")
    lines.append("")

    lines.append("## Policy transitions")
    lines.append("")
    lines.append(
        "Only domains present in both snapshots are counted. A transition is the "
        "domain-level evidence behind the shares above."
    )
    lines.append("")
    transition_rows: list[list[Any]] = []
    for field, label in (("dmarc_policy", "DMARC"), ("spf_policy", "SPF")):
        for item in diff["transitions"][field]:
            transition_rows.append([label, item["from"], item["to"], item["domains"]])
    if transition_rows:
        lines.append(_table(["Check", "From", "To", "Domains"], transition_rows))
    else:
        lines.append("No DMARC or SPF policy transitions among the common domains.")
    lines.append("")

    if diff["added"] or diff["removed"] or diff["group_changes"]:
        lines.append("## Population changes")
        lines.append("")
        lines.append(
            "Added and removed domains are excluded from the share and score "
            "comparison. A group reassignment is metadata: it changes the group "
            "breakdown, not the domain's records, so it is reported here rather "
            "than as a posture change."
        )
        lines.append("")
        if diff["added"]:
            lines.append(f"- **Added ({len(diff['added'])}):** {_listing(diff['added'])}")
        if diff["removed"]:
            lines.append(f"- **Removed ({len(diff['removed'])}):** {_listing(diff['removed'])}")
        if diff["group_changes"]:
            shown = diff["group_changes"][:LIST_LIMIT]
            regrouped = "; ".join(
                f"`{item['domain']}` ({item['from'] or 'Ungrouped'} -> {item['to'] or 'Ungrouped'})"
                for item in shown
            )
            extra = len(diff["group_changes"]) - len(shown)
            if extra:
                regrouped += f" and {extra} more"
            lines.append(f"- **Regrouped ({len(diff['group_changes'])}):** {regrouped}")
        lines.append("")

    lines.append("## Method and limits")
    lines.append("")
    lines.append(
        "- The diff compares scored rows from two `records.json` files. Raw DNS "
        "answers are not re-parsed; use the snapshots for that."
    )
    lines.append(
        "- The common-domain restriction keeps a population change from looking "
        "like a posture change. Added and removed domains are listed separately."
    )
    lines.append(
        "- A score move is rubric points, not proof that a domain's mail is safer. "
        "The policy transitions are the domain-level evidence."
    )
    lines.append(
        "- DNS is point-in-time and resolver-dependent. A change can reflect a "
        "policy edit, a provider change, or resolver behaviour."
    )
    lines.append(
        "- The intervals describe each share separately. The paired change is not "
        "given a significance test; read the transitions before treating a small "
        "move as settled."
    )
    lines.append("")
    lines.append(f"_Rendered by internet-observatory {__version__} from two records.json files._")
    lines.append("")
    return "\n".join(lines)


def write_diff(diff: dict[str, Any], out_dir: str | Path) -> None:
    """Write ``diff.md`` and ``diff.json`` into ``out_dir``."""
    directory = Path(out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "diff.md").open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(render_diff(diff))
    with (directory / "diff.json").open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(diff, indent=2, ensure_ascii=False) + "\n")
