#!/usr/bin/env python3
"""Re-fetch one day's report from the service, so an override cannot serve stale.

**The loop this breaks.** ``mirror.py`` fetches a report only when the file is
missing, then copies every ``overrides/*.html`` over the published copy --
unconditionally, because an override is meant to win. The IPO splice step then
rebuilds the day's override *from the published file*. So once an override
exists for a day, it is the source of its own replacement: the service can
rebuild that report as often as it likes and the site will keep serving the
version the override was first cut from.

It survives ``--refresh`` too, which is the part that wastes an afternoon. The
refresh does re-fetch, and the override pass then overwrites the fresh copy a
few lines later.

Observed three times on 2026-10-16: the sector-breadth charts, then the chart
sizing fix, then the sizing fix again, each rebuilt on the dyno and each
invisible on the site until both files were deleted by hand.

**What this does.** After the mirror has run and applied the old override, it
re-fetches the day's report from the service and writes it back over the
published copy. The splice step that follows then cuts the override from
current content instead of from itself.

Ordering is the whole of it: this must run *after* ``mirror.py`` and *before*
the splice. Run before the mirror, the override pass would simply overwrite the
fresh copy again.

**It refuses rather than risks.** A failed fetch, a non-HTML body or anything
under the stub threshold leaves every file untouched and exits 0 -- a mirror
that already succeeded must not be turned into a failure by this, and a
300-byte redirect stub has been published as a report once already.

**It also refuses any day it cannot put back together.** The service's copy is
the report alone; the published page is that report *plus* whatever hand-written
sections are spliced into it -- the IPO review, the pre-session read -- which is
why the stale file is the larger of the two. Replacing it is only safe because
those splices run immediately afterwards and rebuild their sections from
``ipo_review.py`` and ``premarket.py``. For a day no splicer carries, nothing
would rebuild it, and a refresh would quietly delete hand-written work -- so
those days are left alone whatever state they are in.

    python3 refresh_today.py [YYYY-MM-DD]
"""

from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

import mirror

ROOT = Path(__file__).resolve().parent
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

STUB_BYTES = 50_000
"""Below this a "report" is a redirect stub or a failed render.

The same threshold the splice step uses, and for the same reason: on 1 October
a 300-byte stub went out as a report with every section missing.
"""


SPLICERS = ("ipo_review", "premarket")
"""Every module that splices hand-written work into a published report.

Each exposes ``BY_DAY``, and each has a step in the mirror workflow that runs
after this one. A splicer that is listed here but not run afterwards would turn
this from a rescue into a deletion, so the two lists move together.
"""


def regenerable(day: str) -> bool:
    """Can the hand-written part of this day's page be rebuilt from the repo?

    True when any splicer carries the day. Those are the only things in a
    published report that do not come from the service, so a day no splicer
    knows about has nothing here that a re-fetch could destroy — and a day one
    of them does know about is safe to overwrite precisely because its step
    rebuilds the section immediately afterwards.

    Read from the modules rather than grepped so a renamed table cannot make
    this quietly answer "yes" for every day.
    """
    import importlib

    for name in SPLICERS:
        try:
            module = importlib.import_module(name)
        except Exception as exc:  # noqa: BLE001 — unreadable means "do not touch"
            print(f"{name} unreadable ({type(exc).__name__}); refusing to refresh")
            return False
        if day in module.BY_DAY:
            return True
    return False


STAMP = re.compile(r"(?:Generated|Re-rendered) (\d{4}-\d\d-\d\d \d\d:\d\d) IST")
MORNING_BOOK = "This is the book for "


def keep_published(day: str, fetched: str, target: Path) -> str:
    """Why the published page must stay, or "" when the fetched one may replace it.

    Two ways a refresh did harm rather than good. On 2026-12-28 the evening
    build re-made that day's report from the day's own close, and this script
    put it over the page written before the open: Thursday's read sat on top of
    Monday's tables. And a re-fetch of the very same build drops any correction
    made by hand in the override.
    """
    if not target.exists():
        return ""
    published = target.read_text(encoding="utf-8")
    if MORNING_BOOK in published and MORNING_BOOK not in fetched:
        return "the service now holds an after-close build; the page is the morning book"
    old, new = STAMP.search(published), STAMP.search(fetched)
    if old and new and new.group(1) <= old.group(1):
        return f"nothing newer than the published build of {old.group(1)}"
    return ""


def refresh(day: str) -> int:
    """Re-fetch ``day`` over the published copy. Returns 0 always."""
    if not regenerable(day):
        print(f"refresh {day}: no hand-written review to rebuild; left as is")
        return 0

    target = mirror.REPORTS / f"{day}.html"
    try:
        page = mirror.fetch(mirror.BASE + f"{day}.html")
    except Exception as exc:  # noqa: BLE001 — any failure means "leave it alone"
        print(f"refresh {day}: service unreachable ({type(exc).__name__}); left as is")
        return 0

    if not re.match(r"<!doctype html>", page, re.I):
        print(f"refresh {day}: not html; left as is")
        return 0
    if len(page.encode("utf-8")) < STUB_BYTES:
        print(f"refresh {day}: {len(page)} bytes is a stub; left as is")
        return 0

    reason = keep_published(day, page, target)
    if reason:
        print(f"refresh {day}: {reason}; left as is")
        return 0

    # **No staleness check, deliberately.** The obvious one -- compare the
    # fetched report with the published file and skip when equal -- cannot
    # work here: the published page is the report *plus* the spliced review, so
    # the two are never equal on exactly the days this runs for, and the check
    # would announce a rescue on every run. A line that cries wolf every time
    # is worse than no line, because the one run that mattered looks identical.
    #
    # So it simply re-fetches, every time, and says what it did. The work is
    # idempotent: the splice puts the review back, mirror.py rewrites the same
    # bytes, and the commit step skips when nothing actually changed.
    # **The service's copy is not a publishable page.** It carries the
    # renderer's own stylesheet and nothing else: no shared token layer, no
    # book nav, no theme toggle. `mirror.restyle` adds all three to every
    # archived page -- but it runs inside mirror.py, which has already
    # finished by the time this does, so writing the raw fetch straight to
    # disk published a report in the renderer's blue against a site that has
    # been warm-toned since. On 2026-11-03 that was the only page on the book
    # wearing a different palette, and it looked like somebody had changed the
    # theme.
    #
    # Applied here rather than by re-running the mirror, because the mirror is
    # what cannot run again at this point in the job without undoing the
    # refresh it just performed.
    page = publishable(page, target)

    before = len(target.read_text(encoding="utf-8")) if target.exists() else 0
    target.write_text(page, encoding="utf-8")

    # **The override is the page that gets served, so it is the page that has
    # to be refreshed.** `mirror.py` copies `overrides/<day>.html` over
    # `reports/<day>.html` on every run, which means a fresh report written
    # here is overwritten by yesterday's override a moment later and this
    # whole module is a no-op on exactly the days it exists for. On
    # 2026-12-03 that is what happened: the flow chart's index line was
    # rebuilt with all thirty sessions, the refresh fetched it, and the
    # published page went on showing the nine-point line for hours because
    # the override still held the pre-rebuild bytes.
    #
    # Seeding the override with the fresh report rather than patching it is
    # the same reasoning as the no-staleness-check above: the splicers that
    # run after this rebuild their own sections from scratch, so the override
    # is fully reconstructible from the report plus those splices. Anything
    # hand-written straight into an override would be lost here — there is no
    # such thing today, and the day there is, it belongs in a splicer.
    override = mirror.OVERRIDES / f"{day}.html"
    reseeded = ""
    if override.exists():
        override.write_text(page, encoding="utf-8")
        reseeded = "; reseeded the override, which the splice rebuilds"

    print(
        f"refresh {day}: re-fetched {len(page):,} bytes from the service "
        f"over a published copy of {before:,}; the splice rebuilds the review"
        f"{reseeded}"
    )
    return 0


def publishable(page: str, target: Path) -> str:
    """The service's report, dressed as the rest of the book.

    Exactly what ``mirror.restyle`` does to an archived page, applied to a page
    that arrives after it has run. The transforms live in ``mirror`` and are
    called rather than copied: a shared theme maintained in two files is one
    that will differ by a release, and the whole point of this layer is that
    every page looks like every other.

    The page's own ``<style>`` is the newest by construction -- it came from
    the service a moment ago -- so there is nothing to fetch to find it.
    """
    match = mirror.STYLE.search(page)
    if match is not None:
        styled = mirror.themed_style(match.group(0))
        page = mirror.STYLE.sub(lambda _m: styled, page, count=1)
    return mirror.add_book_nav(page, target)


def main() -> int:
    day = sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now(IST).date().isoformat()
    try:
        dt.date.fromisoformat(day)
    except ValueError:
        print(f"not a date: {day!r}", file=sys.stderr)
        return 2
    return refresh(day)


if __name__ == "__main__":
    sys.exit(main())
