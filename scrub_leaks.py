#!/usr/bin/env python3
"""Redact strategy logic from pages already committed to this public repo.

equity-service stopped printing gate names, the rupee risk budget and two rule
thresholds on 2026-12-08, and its own ``scrub_public_leaks`` command cleaned
the sixty-odd reports it had stored. That is not enough on its own, for two
reasons that both live here:

* ``mirror.py`` fetches a report only when the file is missing, so every
  ``stocks/reports/*.html`` already committed keeps the bytes it was first
  published with, clean database or not.
* ``mirror.py`` then copies every ``overrides/*.html`` over the published copy
  **unconditionally**. An override is a published page with a hand-written
  section spliced in, so a stale override puts the leak straight back on a
  report that was just re-fetched clean.

So this walks the files and removes only the leaking spans. The rules are the
same ones as the service's command, deliberately duplicated rather than
imported — the two repos share nothing, and a mirror run must not depend on
the service being reachable.

Dry by default; idempotent; ``--commit`` writes.

    python3 scrub_leaks.py overrides stocks/reports
    python3 scrub_leaks.py overrides stocks/reports --commit
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def _gate_count(match: re.Match[str]) -> str:
    """The per-row cell: gate names in, how many short out.

    The older template wrapped the names in a ``<span>`` and the newer one
    does not, so the shape that came in is the shape that goes back out.
    """
    short = f'{len(match.group("gates").split())} short'
    body = f"<span>{short}</span>" if match.group("span") else short
    return f'<td class="fail l">{body}</td>'


DOT_TITLE: dict[str, str] = {
    "pass": "passed",
    "fail": "short here",
    "warn": "noted, refuses nothing",
}
"""What a gate dot says when hovered, now that it no longer says which gate it
is or what that gate measured. Kept in step with the service's generator."""


def _gate_dot(match: re.Match[str]) -> str:
    """One indicator in the strip beside a card: a colour, and nothing else."""
    tone = match.group("tone")
    return f'<span class="dot {tone}" title="{DOT_TITLE[tone]}">•</span>'


RULES: list[tuple[str, re.Pattern[str], str]] = [
    (
        "header",
        re.compile(r'<th(?P<cls> class="l")?>blocked by</th>'),
        r"<th\g<cls>>gates short</th>",
    ),
    (
        "note-header",
        re.compile(r"&#x27;blocked by&#x27; lists every failing gate, not the first\."),
        "&#x27;gates short&#x27; counts every gate a row failed, not just the first.",
    ),
    (
        "caption-tally",
        re.compile(r" — blocked by (?:G\d+ x\d+, )*G\d+ x\d+\.  sizing: [^<]*"),
        ".",
    ),
    (
        "caption-sizing",
        re.compile(r"\.  sizing: Rs [^<]*"),
        ".",
    ),
    (
        "rs-floor",
        re.compile(r", showing RS ≥ \d+ plus any name with broker coverage"),
        ", showing the stronger names plus any with broker coverage",
    ),
    (
        "trigger-offset",
        re.compile(
            r"For the daily scanners the trigger is [\d.]+% over the last close, "
            r"so a larger figure"
        ),
        "The daily scanners set the trigger just over the last close, so a larger figure",
    ),
    (
        "empty-note",
        re.compile(
            r"blocked by (?:G\d+ x\d+, )*G\d+ x\d+\. "
            r"Names on request: daily_report --include-blocked\."
        ),
        "each short on at least one.",
    ),
    (
        "caveat-strong",
        re.compile(
            r"&lt;strong&gt;The rank column is ours, not MarketSmith&#x27;s\.&lt;/strong&gt;"
        ),
        "The rank column is ours, not MarketSmith&#x27;s.",
    ),
    (
        "caveat-code-ranks",
        re.compile(r"&lt;code&gt;record_industry_ranks&lt;/code&gt; exists only because"),
        "it exists only because",
    ),
    (
        "caveat-code-audit",
        re.compile(r"&lt;code&gt;audit_stock SYMBOL&lt;/code&gt;"),
        "audit_stock SYMBOL",
    ),
    (
        "other-scanners-lead",
        re.compile(
            r"STRIKE is SWING with a 2R target; REVERSAL buys a washout and enters "
            r"at the market, so its rows are judged on R1-R3 rather than on the eight gates\."
        ),
        "STRIKE is SWING with a fixed target instead of a trail; REVERSAL buys a "
        "washout and enters at the market, so its rows are judged on their own "
        "criteria rather than on the TIS checks.",
    ),
]
"""Ordered: ``caption-tally`` must run before ``caption-sizing``, which is the
same caption on a day when no gate blocked anything."""

ROW_CELL = re.compile(
    r'<td class="fail l">(?P<span><span>)?'
    r"(?P<gates>[A-Z]\d+(?: [A-Z]\d+)*)(?(span)</span>)</td>"
)
"""The per-row gate column, in both the templates that ever rendered it — with
and without the ``<span>``. Three scanners name their gates differently and all
three reached this column: ``G4`` for the daily ones, ``E2`` for ETF-TIS,
``R2`` for reversal, mixed freely (``G3 G4 E2``, ``R2 G5``). Deliberately strict
in two ways: it demands the ``fail l`` class, so a bare ``<td>G1</td>`` in a
hand-written gate table is not touched, and the whole cell must be nothing but
whitespace-joined identifiers, so the ``gates`` column (``G50 brkout buypt ipo
min-1m watch``) and every prose cell beside it are left alone."""

GATE_DOT = re.compile(
    r'<span class="dot (?P<tone>pass|fail|warn)" title="[^"]*">(?P<gate>[A-Z]\d+)</span>'
)
"""The per-gate indicator strip beside every card — the leak the generator fix
of 2026-12-08 did not close, and the largest one left: it published the gate's
name as the label *and* what it measured, with the measured figure, in the
tooltip (``title="relative strength: RS 92"``). Only a label that is a gate
identifier matches, which is what keeps the two benign dots — the
follow-through verdict and the staleness warning — out of it."""


def scrub(html: str) -> tuple[str, dict[str, int]]:
    """The scrubbed HTML and how many spans each rule removed."""
    counts: dict[str, int] = {}
    for name, pattern, replacement in RULES:
        html, n = pattern.subn(replacement, html)
        if n:
            counts[name] = n
    html, n = ROW_CELL.subn(_gate_count, html)
    if n:
        counts["row-cell"] = n
    html, n = GATE_DOT.subn(_gate_dot, html)
    if n:
        counts["gate-dot"] = n
    return html, counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", help="Files or directories of .html to scrub.")
    parser.add_argument("--commit", action="store_true", help="Write. Dry without it.")
    args = parser.parse_args()

    files: list[Path] = []
    for raw in args.paths:
        path = Path(raw)
        files.extend(sorted(path.rglob("*.html")) if path.is_dir() else [path])

    total: dict[str, int] = {}
    touched = 0
    for path in files:
        html = path.read_text(encoding="utf-8")
        scrubbed, counts = scrub(html)
        if not counts:
            continue
        touched += 1
        for name, n in counts.items():
            total[name] = total.get(name, 0) + n
        print(f"{path}  " + ", ".join(f"{k} x{n}" for k, n in sorted(counts.items())))
        if args.commit:
            path.write_text(scrubbed, encoding="utf-8")

    if not touched:
        print("nothing to scrub — every page is clean.")
        return 0
    print()
    print(f"{touched} file(s): " + ", ".join(f"{k} x{n}" for k, n in sorted(total.items())))
    print("written." if args.commit else "dry run — re-run with --commit to write.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
