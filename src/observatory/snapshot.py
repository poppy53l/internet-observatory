"""Build a snapshot: collect every domain, score it, and write the artifacts."""

from __future__ import annotations

import csv
import json
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from .checks import Fetcher, collect_domain
from .doh import Answer
from .report import render
from .score import score_domain

CSV_COLUMNS = (
    "domain",
    "group",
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

_BOOL_COLUMNS = frozenset({"dmarc_rua", "dkim_revoked", "null_mx"})

GROUP_FILE_KEYS = frozenset({"description", "groups"})
GROUP_KEYS = frozenset({"name", "domains"})


class GroupError(ValueError):
    """Raised when the group file does not describe the population exactly."""


def read_population(path: Path) -> list[str]:
    """Read, normalise, de-duplicate, and sort a domain population file."""
    domains: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        entry = line.split("#", 1)[0].strip().lower().rstrip(".")
        if entry:
            domains.append(entry)
    return sorted(dict.fromkeys(domains))


def read_groups(path: Path, population: Sequence[str]) -> dict[str, str]:
    """Read the domain-to-group mapping and check it covers the population.

    The mapping is part of the snapshot input, not a report-time guess. A
    missing, duplicated, or unknown domain is an error, so the committed groups
    cannot drift away from the committed population without a test failing.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise GroupError(f"{path}: invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise GroupError(f"{path}: expected a JSON object")

    unknown_keys = set(data) - GROUP_FILE_KEYS
    if unknown_keys:
        raise GroupError(f"{path}: unknown key(s): {', '.join(sorted(unknown_keys))}")

    groups = data.get("groups")
    if not isinstance(groups, list) or not groups:
        raise GroupError(f"{path}: 'groups' must be a non-empty array")

    mapping: dict[str, str] = {}
    names: set[str] = set()
    for index, group in enumerate(groups):
        where = f"{path}: groups[{index}]"
        if not isinstance(group, dict):
            raise GroupError(f"{where}: expected an object")
        extra = set(group) - GROUP_KEYS
        if extra:
            raise GroupError(f"{where}: unknown key(s): {', '.join(sorted(extra))}")

        name = group.get("name")
        domains = group.get("domains")
        if not isinstance(name, str) or not name.strip():
            raise GroupError(f"{where}: 'name' must be a non-empty string")
        if name in names:
            raise GroupError(f"{where}: duplicate group name {name!r}")
        names.add(name)

        if not isinstance(domains, list) or not domains:
            raise GroupError(f"{where}: 'domains' must be a non-empty array")
        for raw in domains:
            if not isinstance(raw, str):
                raise GroupError(f"{where}: every domain must be a string")
            domain = raw.strip().lower().rstrip(".")
            if not domain:
                raise GroupError(f"{where}: empty domain")
            if domain in mapping:
                raise GroupError(f"{where}: {domain} already belongs to {mapping[domain]!r}")
            mapping[domain] = name

    expected = set(population)
    missing = sorted(expected - set(mapping))
    unknown_domains = sorted(set(mapping) - expected)
    if missing:
        preview = ", ".join(missing[:5]) + (" ..." if len(missing) > 5 else "")
        raise GroupError(f"{path}: {len(missing)} population domain(s) have no group: {preview}")
    if unknown_domains:
        preview = ", ".join(unknown_domains[:5]) + (" ..." if len(unknown_domains) > 5 else "")
        raise GroupError(
            f"{path}: {len(unknown_domains)} grouped domain(s) are not in the population: {preview}"
        )
    return mapping


def _collect(domain: str, fetch: Fetcher) -> tuple[dict[str, Any], list[Answer]]:
    answers: list[Answer] = []
    record = collect_domain(domain, fetch, answers=answers)
    score, grade = score_domain(record)
    record["score"] = score
    record["grade"] = grade
    return record, answers


def build_snapshot(
    domains: Sequence[str],
    fetch: Fetcher,
    meta: dict[str, Any],
    *,
    groups: dict[str, str] | None = None,
    workers: int = 1,
) -> dict[str, Any]:
    """Collect and score every domain, sorted so the output is deterministic."""

    def run(domain: str) -> tuple[dict[str, Any], list[Answer]]:
        record, answers = _collect(domain, fetch)
        record["group"] = groups[domain] if groups is not None else ""
        return record, answers

    if workers > 1:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            collected = list(pool.map(run, domains))
    else:
        collected = [run(domain) for domain in domains]

    results = [record for record, _ in collected]
    results.sort(key=lambda record: record["domain"])

    raw: dict[str, dict[str, Any]] = {}
    for _, answers in collected:
        for answer in answers:
            raw[f"{answer.rtype} {answer.name}"] = answer.to_dict()

    return {"meta": meta, "raw": dict(sorted(raw.items())), "results": results}


def _csv_value(value: Any) -> Any:
    if isinstance(value, bool):
        return "yes" if value else "no"
    return value


def _write_text(path: Path, text: str) -> None:
    """Write UTF-8 with LF endings so artifacts are identical on every OS."""
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def rescore_snapshot(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Recompute ``score`` and ``grade`` for every result, in place.

    Collection data is untouched, so the raw answers stay the evidence. This is
    how a rubric change reaches an already-collected snapshot without querying
    DNS again.
    """
    for row in snapshot["results"]:
        row["score"], row["grade"] = score_domain(row)
    return snapshot


def write_snapshot(snapshot: dict[str, Any], out_dir: Path) -> None:
    """Write ``records.json``, ``results.csv`` and ``report.md``."""
    out_dir.mkdir(parents=True, exist_ok=True)

    records = json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n"
    _write_text(out_dir / "records.json", records)

    with (out_dir / "results.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS, lineterminator="\n")
        writer.writeheader()
        for row in snapshot["results"]:
            writer.writerow({column: _csv_value(row[column]) for column in CSV_COLUMNS})

    _write_text(out_dir / "report.md", render(snapshot))


def summarise(results: Sequence[dict[str, Any]]) -> dict[str, float]:
    """Headline numbers shared by the CLI and the report."""
    total = len(results)
    if total == 0:
        return {"total": 0, "mean": 0.0, "a_share": 0.0}
    return {
        "total": float(total),
        "mean": sum(row["score"] for row in results) / total,
        "a_share": 100.0 * sum(1 for row in results if row["grade"] == "A") / total,
    }


def total_failure(results: Sequence[dict[str, Any]]) -> bool:
    """True when every domain errored and nothing at all was collected.

    Guards against writing a snapshot that looks like "everyone scores zero"
    when the real problem is that the resolver was unreachable.
    """
    if not results:
        return False
    if not all(row["errors"] for row in results):
        return False
    return all(
        row["spf_policy"] == "missing"
        and row["dmarc_policy"] == "missing"
        and not row["dkim_selectors"]
        and int(row["mx_count"]) == 0
        for row in results
    )


CollectorFactory = Callable[[], Fetcher]
