"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from . import __version__
from .checks import COMMON_DKIM_SELECTORS, collect_domain
from .diff import DiffError, compare_snapshots, load_snapshot, write_diff
from .doh import DEFAULT_ENDPOINT, DohClient
from .report import render
from .score import score_domain
from .snapshot import (
    GroupError,
    build_snapshot,
    read_groups,
    read_population,
    rescore_snapshot,
    total_failure,
    write_snapshot,
)


def _add_network_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT, help="DoH JSON endpoint")
    parser.add_argument(
        "--cache",
        type=Path,
        default=Path(".cache/doh"),
        help="response cache directory",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="use the cache only; fail if a response is missing",
    )
    parser.add_argument(
        "--ca-bundle",
        type=Path,
        default=None,
        help="PEM certificate bundle for TLS verification",
    )


def _snapshot(args: argparse.Namespace) -> int:
    population = read_population(args.domains)
    if not population:
        print(f"no domains in {args.domains}", file=sys.stderr)
        return 2

    previous = None
    if args.diff_against is not None:
        try:
            previous = load_snapshot(args.diff_against)
        except DiffError as exc:
            print(exc, file=sys.stderr)
            return 2

    groups = None
    if args.groups is not None:
        try:
            groups = read_groups(args.groups, population)
        except GroupError as exc:
            print(exc, file=sys.stderr)
            return 2

    if args.limit:
        population = population[: args.limit]

    today = args.date or datetime.now(UTC).strftime("%Y-%m-%d")
    out_dir = args.out or Path("data") / today
    meta = {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "endpoint": args.endpoint,
        "tool_version": __version__,
        "population_size": len(population),
        "dkim_selectors_tested": len(COMMON_DKIM_SELECTORS),
        "offline": bool(args.offline),
        "grouped": groups is not None,
        "group_order": list(dict.fromkeys(groups.values())) if groups else [],
    }

    client = DohClient(
        endpoint=args.endpoint,
        cache_dir=args.cache,
        offline=args.offline,
        timeout=args.timeout,
        ca_bundle=args.ca_bundle,
    )
    print(f"querying {len(population)} domains via {args.endpoint} ({args.workers} workers)")
    snapshot = build_snapshot(population, client.query, meta, groups=groups, workers=args.workers)

    if total_failure(snapshot["results"]):
        first_error = snapshot["results"][0]["errors"]
        print(
            "collection failed for every domain; no snapshot written.\n"
            f"first error: {first_error}\n"
            "check connectivity, or retry with --ca-bundle pointing at a PEM bundle.",
            file=sys.stderr,
        )
        return 3

    write_snapshot(snapshot, out_dir)

    if previous is not None:
        diff = compare_snapshots(previous, snapshot)
        write_diff(diff, out_dir)
        print(f"wrote {out_dir}/diff.md, {out_dir}/diff.json")

    results = snapshot["results"]
    mean = sum(row["score"] for row in results) / len(results)
    grades = Counter(row["grade"] for row in results)
    distribution = "  ".join(f"{grade}:{grades[grade]}" for grade in "ABCDF")
    print(f"mean score {mean:.1f}/100   grades {distribution}")
    print(f"wrote {out_dir}/records.json, {out_dir}/results.csv, {out_dir}/report.md")
    return 0


def _check(args: argparse.Namespace) -> int:
    domain = args.domain.lower().rstrip(".")
    client = DohClient(
        endpoint=args.endpoint,
        cache_dir=args.cache,
        offline=args.offline,
        ca_bundle=args.ca_bundle,
    )
    record = collect_domain(domain, client.query)
    score, grade = score_domain(record)
    width = max(len(key) for key in record)
    for key, value in record.items():
        print(f"{key:<{width}}  {value}")
    print(f"{'score':<{width}}  {score}/100 ({grade})")
    return 0


def _report(args: argparse.Namespace) -> int:
    records_path = args.snapshot / "records.json"
    if not records_path.exists():
        print(f"no records.json in {args.snapshot}", file=sys.stderr)
        return 2
    data = json.loads(records_path.read_text(encoding="utf-8"))
    out = args.out or (args.snapshot / "report.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    text = render({"meta": data["meta"], "results": data["results"]})
    with out.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    print(f"wrote {out}")
    return 0


def _rescore(args: argparse.Namespace) -> int:
    records_path = args.snapshot / "records.json"
    if not records_path.exists():
        print(f"no records.json in {args.snapshot}", file=sys.stderr)
        return 2
    snapshot = json.loads(records_path.read_text(encoding="utf-8"))
    rescore_snapshot(snapshot)
    snapshot["meta"]["rescored_with"] = __version__
    write_snapshot(snapshot, args.snapshot)

    if args.diff_against is not None:
        try:
            previous = load_snapshot(args.diff_against)
        except DiffError as exc:
            print(exc, file=sys.stderr)
            return 2
        diff = compare_snapshots(previous, snapshot)
        write_diff(diff, args.snapshot)
        summary = diff["summary"]
        print(
            f"common {summary['common']}, improved {summary['improved']}, "
            f"regressed {summary['regressed']}, neutral {summary['neutral']}, "
            f"unchanged {summary['unchanged']}"
        )
        print(f"wrote {args.snapshot}/diff.md, {args.snapshot}/diff.json")

    results = snapshot["results"]
    mean = sum(row["score"] for row in results) / len(results)
    grades = Counter(row["grade"] for row in results)
    distribution = "  ".join(f"{grade}:{grades[grade]}" for grade in "ABCDF")
    print(f"mean score {mean:.1f}/100   grades {distribution}")
    print(f"rescored {args.snapshot}/records.json, results.csv, report.md")
    return 0


def _diff(args: argparse.Namespace) -> int:
    try:
        previous = load_snapshot(args.previous)
        current = load_snapshot(args.current)
    except DiffError as exc:
        print(exc, file=sys.stderr)
        return 2
    diff = compare_snapshots(previous, current)
    out = args.out or args.current
    write_diff(diff, out)
    summary = diff["summary"]
    print(
        f"common {summary['common']}, improved {summary['improved']}, "
        f"regressed {summary['regressed']}, neutral {summary['neutral']}, "
        f"unchanged {summary['unchanged']}"
    )
    print(f"wrote {out}/diff.md, {out}/diff.json")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="observatory",
        description="Reproducible email-authentication posture snapshots.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    snapshot = subparsers.add_parser("snapshot", help="collect a snapshot of the population")
    snapshot.add_argument("--domains", type=Path, default=Path("data/domains.txt"))
    snapshot.add_argument(
        "--groups",
        type=Path,
        default=Path("data/groups.json"),
        help="domain-to-group mapping, validated against the population",
    )
    snapshot.add_argument("--out", type=Path, default=None, help="output directory")
    snapshot.add_argument("--date", default=None, help="snapshot date (YYYY-MM-DD)")
    snapshot.add_argument("--limit", type=int, default=None, help="first N domains only")
    snapshot.add_argument("--workers", type=int, default=6, help="concurrent lookups")
    snapshot.add_argument("--timeout", type=float, default=15.0)
    snapshot.add_argument(
        "--diff-against",
        type=Path,
        default=None,
        help="previous snapshot directory; writes diff.md and diff.json",
    )
    _add_network_options(snapshot)
    snapshot.set_defaults(func=_snapshot)

    check = subparsers.add_parser("check", help="inspect a single domain")
    check.add_argument("domain")
    _add_network_options(check)
    check.set_defaults(func=_check)

    report = subparsers.add_parser("report", help="re-render report.md from records.json")
    report.add_argument("--snapshot", type=Path, required=True, help="snapshot directory")
    report.add_argument("--out", type=Path, default=None, help="output file")
    report.set_defaults(func=_report)

    rescore = subparsers.add_parser(
        "rescore",
        help="re-score a snapshot after a rubric change, without querying DNS",
    )
    rescore.add_argument("--snapshot", type=Path, required=True, help="snapshot directory")
    rescore.add_argument(
        "--diff-against",
        type=Path,
        default=None,
        help="previous snapshot directory; rewrites diff.md and diff.json",
    )
    rescore.set_defaults(func=_rescore)

    diff = subparsers.add_parser("diff", help="compare two snapshots")
    diff.add_argument("previous", type=Path, help="earlier snapshot directory")
    diff.add_argument("current", type=Path, help="later snapshot directory")
    diff.add_argument(
        "--out",
        type=Path,
        default=None,
        help="output directory for diff.md and diff.json (default: current)",
    )
    diff.set_defaults(func=_diff)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
