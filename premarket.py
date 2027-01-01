#!/usr/bin/env python3
"""The hand-written pre-session read, as a section of the day's report.

The checklist is walked the evening before where it can be: the model
portfolio, the setups with their sector pass, the news on every live name, the
earnings dates, the IPO board. That work used to end up in a chat window and
nowhere else, or — once — in ``analysis/``, which is for standing pieces rather
than for one session. **A day's reading belongs in the day's report.**

    python3 premarket.py 2026-11-12

writes ``extras/<date>_premarket.html`` (standalone) and splices the section
into ``overrides/<date>.html`` ahead of Market breadth — the override the
mirror publishes over the dyno's copy.

Deliberately the same shape as ``ipo_review.py``: same ``BY_DAY`` table, same
``write``/``splice`` split, same refusal to invent a section for a day nobody
wrote one for. Two scripts that splice hand-written work into the same page
and disagree about how is how the 16 October override loop happened.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

ANCHOR = "market-breadth"
"""Where the section goes: immediately before the report's first section.

The pre-session read is what the rest of the page is read *through*, so it
sits above the data rather than below it. Matched on the id, not the element,
for the reason ``ipo_review._anchor`` gives: a section becomes a ``<details>``
the day somebody folds it, and a splice keyed to ``<h2>`` then fails silently
behind a green mirror.
"""

SLUG = "pre-session-read"


def _anchor(page: str, slug: str) -> int:
    """Where the section carrying this id begins, whatever element opens it."""
    match = re.search(rf'<(?:h2|details)[^>]*\bid="{re.escape(slug)}"', page)
    return match.start() if match else -1


def _style(day: str) -> str:
    """The report's own stylesheet, so the standalone page is not a different site."""
    override = ROOT / "overrides" / f"{day}.html"
    candidates = [override] if override.exists() else []
    candidates += sorted(ROOT.glob("overrides/20*.html"), reverse=True)
    for path in candidates:
        found = re.search(r"<style>.*?</style>", path.read_text(encoding="utf-8"), re.S)
        if found:
            return found.group(0)
    raise SystemExit(
        "no stylesheet found in any override. The standalone page would be "
        "unreadable, so nothing is written."
    )


def write(day: str, markup: str) -> None:
    """The standalone page always; the report section only once there is a report.

    Both halves say what they did. A run before the day's report exists is the
    ordinary case — the read is written the night before — and it must not
    report a splice it did not perform.
    """
    standalone = ROOT / "extras" / f"{day}_premarket.html"
    standalone.write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>Pre-session read — {day}</title>{_style(day)}</head><body>"
        f'<div class="wrap"><p class="eyebrow">equity-service · cortex · {day}</p>'
        f"{markup.strip()}"
        "<footer>Written by hand the evening before, against that evening's build "
        "and a live read of the brokers. Also a section of "
        f'<a href="{day}.html#{SLUG}">the day\'s report</a>.'
        "</footer></div></body></html>",
        encoding="utf-8",
    )
    print(f"  wrote extras/{standalone.name}")

    override = ROOT / "overrides" / f"{day}.html"
    if not override.exists():
        print(
            f"  overrides/{day}.html does not exist yet — the report builds at "
            f"09:25 and 18:00 IST.\n"
            f"  Re-run this after mirroring to splice the section into it."
        )
        return

    page = override.read_text(encoding="utf-8")
    start = _anchor(page, SLUG)
    end = _anchor(page, ANCHOR)
    if end < 0:
        raise SystemExit(
            f"no {ANCHOR} anchor in the override; the renderer's section markup "
            "has changed and the pre-session read has nowhere to go"
        )
    # Replace an existing section rather than stacking a second copy: this runs
    # again on every mirror of the day, and `refresh_today.py` hands it a clean
    # report each time, so both paths have to be idempotent.
    #
    # **The whitespace is why it was not.** An anchor points at `<h2`, not at
    # the newline in front of it, so a markup string with a leading blank line
    # left that line behind in `page[:start]` and then added its own -- one
    # extra newline per run, for as long as the day keeps being mirrored. The
    # section count stayed right and the bytes drifted, which is the kind of
    # defect that is only ever found by hashing the output twice.
    head = (page[:start] if start >= 0 else page[:end]).rstrip()
    page = head + "\n" + markup.strip() + "\n" + page[end:]
    if f'href="#{SLUG}"' not in page:
        page = page.replace(
            f'<a href="#{ANCHOR}">',
            f'<a href="#{SLUG}">Pre-session read</a><a href="#{ANCHOR}">',
            1,
        )
    override.write_text(page, encoding="utf-8")
    print(f"  spliced the section into overrides/{override.name}")


# ── 12 November 2026 ────────────────────────────────────────────────────────
# Walked 11 Nov 19:45 IST against the 18:05 build and a 19:30 read of the
# brokers. Nine of fourteen checklist steps settled before the session.

PREMARKET_2026_11_12 = """
<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">The checklist, walked the evening before. <strong>Nine of its fourteen steps were
settled on Wednesday night</strong> — the model portfolio, the setups with their sector pass, the
news on every live name, the earnings dates, the IPO board, and the four the database answers on
its own. The five left are the ones only the morning can answer. Scan times:
<strong>SWING 11 Nov 17:30 IST</strong>; WEEKLY, ETF, ETF_WEEKLY, STRIKE and REVERSAL all 9 Nov,
because <code>evening-scan</code> has not succeeded since 30 October.</p>
<p class="sub"><strong>Nothing here is an instruction and nothing here was placed.</strong> The
<em>to entry</em> distances are how far each trigger sat above the last price the scan saw on 11
November.</p>

<h3 class="sub">The market the board sits in</h3>
<p>Both entry gates are open and the broad index earns it: the Nifty is in a confirmed uptrend
carrying <strong>zero distribution days</strong>, follow-through dated 15 October. Next 50 is
confirmed too. That is the whole of the good news.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th class="l">status</th><th>dist days</th><th class="l">follow-through</th></tr></thead><tbody>
<tr><td class="l">Nifty 50</td><td class="l pass"><span>Confirmed Uptrend</span></td><td>0</td><td class="l">2026-10-15</td></tr>
<tr><td class="l">Nifty Next 50</td><td class="l pass"><span>Confirmed Uptrend</span></td><td>1</td><td class="l">2026-11-02</td></tr>
<tr><td class="l">Nifty Midcap 150</td><td class="l fail"><span>Under Pressure</span></td><td>3</td><td class="l">&mdash;</td></tr>
<tr><td class="l">NIFTY Smallcap 100</td><td class="l warn"><span>Rally Attempt</span></td><td>9</td><td class="l">&mdash;</td></tr>
</tbody></table></div>
<p class="note"><strong>This is the finding that matters on Thursday.</strong> Every name past the
gates below is a small or a mid cap. The gates read the broad indices, and the broad indices are
not where these names live: smallcap is only at a rally attempt and carrying nine distribution
days, midcap is under pressure. <strong>The pool the board draws from is in a materially worse
shape than the index that opened the gate for it.</strong> That refuses nothing — it is the reason
to be slower than an open gate suggests.</p>

<h3 class="sub">Breadth and flows</h3>
<p>Breadth for 11 November is <strong>70.31% of the universe above its own 20-day average against a
prior-five mean of 59.22%</strong>, and rising. Flows for the session: <strong>FII +₹12,563 crore
against DII −₹8,435 crore</strong> — foreign money buying into domestic selling, the fifth such
session in six.</p>
<p class="note"><strong>This page's own masthead disagrees with those breadth numbers, and the
masthead is the one that is wrong.</strong> It reads 62.60% against 54.22%.
<code>build-daily-report</code> runs at 18:05 and <code>record-market-regime</code> at 18:47, so the
evening page is rendered <em>before</em> that evening's breadth is recorded and carries the previous
session's reading. The gate is open on both numbers, so nothing was mis-gated — but the report
under-states breadth by one session every night, and that is a defect rather than a rounding
difference.</p>

<h3 class="sub">Four past every binding gate</h3>
<p>SWING, 11 November 17:30 IST: 1,061 scanned, 609 with a stop derived, 32 at seven or more of
eight, 24 actionable. Four carry a clean <em>blocked by</em> column.</p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th class="l">sector</th><th>mkt cap</th><th>gates</th><th>RS</th><th class="l">A/D</th><th>ADR</th><th>entry</th><th>stop</th><th>stop %</th><th>to entry</th><th class="l">RRG</th><th>MS rank</th></tr></thead><tbody>
<tr><td class="l">TFCILTD</td><td class="l">Financial Svcs-Specialty</td><td>7,495 Cr</td><td class="pass">8/8</td><td>97</td><td class="l">A+</td><td>3.8%</td><td>172.34</td><td>162.01</td><td>6.0%</td><td>+3.6%</td><td class="l">LEADING</td><td class="fail">78</td></tr>
<tr><td class="l">SONACOMS</td><td class="l">Auto/Truck-Original Eqp</td><td>56,175 Cr</td><td class="pass">8/8</td><td>92</td><td class="l">A</td><td>3.2%</td><td>935.12</td><td>903.90</td><td>3.3%</td><td>+1.1%</td><td class="l">IMPROVING</td><td class="fail">52</td></tr>
<tr><td class="l">LOTUSDEV</td><td class="l">Bldg-Heavy Construction</td><td>11,819 Cr</td><td class="pass">8/8</td><td>91</td><td class="l">A-</td><td>4.9%</td><td>233.87</td><td>221.75</td><td>5.2%</td><td>+4.1%</td><td class="l">IMPROVING</td><td class="fail">122</td></tr>
<tr><td class="l">MLKFOOD</td><td class="l">Food-Dairy Products</td><td>235 Cr</td><td class="warn">7/8</td><td>92</td><td class="l">A-</td><td>4.9%</td><td>100.20</td><td>96.66</td><td>3.5%</td><td>+1.1%</td><td class="l">LEADING</td><td class="pass">15</td></tr>
</tbody></table></div>
<p class="note"><strong>Read the last column before the first.</strong> O'Neil's ceiling on an
industry group rank is 40. Three of these four fail it on MarketSmith's number — TFCILTD 78,
SONACOMS 52, LOTUSDEV 122 — where our own rank says 3, 40 and 33 for the same three. Measured on
4 November across three names, ours was optimistic every time. <strong>Only MLKFOOD passes the
ceiling on their number, and it is a ₹235 crore company</strong>, which is its own objection. Run
the full audit before an order, not the rank shown here.</p>

<h3 class="sub">The sector pass, name by name</h3>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th class="l">quadrant</th><th>sector breadth</th><th class="l">sector regime</th><th>dist</th><th class="l">read</th></tr></thead><tbody>
<tr><td class="l">TFCILTD</td><td class="l">LEADING</td><td class="pass">92%</td><td class="l">Nifty Financial Services — Confirmed Uptrend</td><td>0</td><td class="l">Sector breadth went 17% → 92% in thirty sessions. <strong>An earlier version of this page called it the strongest of the four on every column; the audit below withdraws that.</strong></td></tr>
<tr><td class="l">SONACOMS</td><td class="l">IMPROVING</td><td class="pass">76%</td><td class="l">Nifty Auto — Confirmed Uptrend</td><td>0</td><td class="l">Clean sector. Already held, so this is an add rather than a new name.</td></tr>
<tr><td class="l">LOTUSDEV</td><td class="l">IMPROVING</td><td>67%</td><td class="l">Nifty Realty — Confirmed Uptrend</td><td>0</td><td class="l">Sector confirmed 3 November; breadth up from 44%.</td></tr>
<tr><td class="l">MLKFOOD</td><td class="l">LEADING</td><td class="warn">&mdash;</td><td class="l">Nifty FMCG — Confirmed Uptrend</td><td>3</td><td class="l">Food-Dairy carries too few priced names to draw a sector breadth at all, so one column of the pass cannot be answered.</td></tr>
</tbody></table></div>

<h3 class="sub">The audit, and what it did to this list</h3>
<p>Ten names were put through the full MarketSmith page before any order — ratings, surveillance,
cash flow against reported profit, ownership, board, bulk deals and the NSE earnings date. <strong>The
scanner's gate count and the audit disagree almost everywhere</strong>, and where they do, the audit
is the source with a history behind it.</p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>blockers</th><th>MS group rank</th><th class="l">what the page says</th></tr></thead><tbody>
<tr><td class="l">LENSKART</td><td class="pass">0</td><td class="pass">2</td><td class="l">The only clean page. Operating cash above pre-tax profit four years running. But nine block SELLs — a pre-IPO trust sold 35,000,000 shares at 683.02 on 21 Sep, below where it is bought.</td></tr>
<tr><td class="l">AARTIPHARM</td><td class="warn">1</td><td class="pass">5</td><td class="l">Mar-22: −₹43.7 Cr operating cash on +₹155.4 Cr pre-tax. Promoters −3.44pp. Six block sells.</td></tr>
<tr><td class="l">CPPLUS</td><td class="warn">1</td><td class="pass">33</td><td class="l">Best fundamentals here — EPS rank 99, and the only name with real institutions. Five straight years of profit not becoming cash.</td></tr>
<tr><td class="l">ISFT</td><td class="warn">1</td><td class="pass">20</td><td class="l">Four surveillance flags, including the <strong>trade-to-trade segment</strong>.</td></tr>
<tr><td class="l">SSWL</td><td class="fail">2</td><td class="fail">45</td><td class="l">ASM list, no institutions.</td></tr>
<tr><td class="l">ROSSTECH</td><td class="fail">2</td><td class="fail">69</td><td class="l">Cash negative in 2 of 3 years; promoters −4.90pp.</td></tr>
<tr><td class="l">PAYTM</td><td class="fail">2</td><td class="fail">73</td><td class="l">The year profit arrived is the year cash left: −₹743 Cr on +₹582 Cr pre-tax.</td></tr>
<tr><td class="l">RATNAVEER</td><td class="fail">2</td><td class="fail">79</td><td class="l">500,000 shares through at 364.15 on <strong>9 November</strong>, just under the trigger.</td></tr>
<tr><td class="l">BMWVENTLTD</td><td class="fail">2</td><td class="fail">131</td><td class="l">Worst rank in the batch; low liquidity.</td></tr>
<tr><td class="l">TFCILTD</td><td class="fail">3</td><td class="fail">71</td><td class="l"><strong>ASM list, no institutional holding, promoters hold 3.85%.</strong> Bulk tape is prop desks churning both sides. Mar-21: −₹171 Cr operating cash.</td></tr>
</tbody></table></div>
<p class="note"><strong>TFCILTD is the correction this page owes.</strong> It scored 8 of 8 with
nothing blocking, and the first version of this read called it the strongest name on the board.
Its page carries three blockers. A clean gate count said nothing whatever about an ASM listing,
an absent institutional base or a 3.85% promoter holding — which is the whole argument for the
audit being a separate step, and the reason it is never skipped.</p>
<p class="note">Every name above has its own page under <code>stocks/audits/</code>, carrying the
evidence and a written read.</p>

<h3 class="sub">News, on every live name</h3>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th class="l">what the search returned</th></tr></thead><tbody>
<tr><td class="l">TFCILTD</td><td class="l">Q2 FY27 declared 3 November: standalone profit ≈ ₹38.6 cr against ₹29.1 cr (+32.6%), revenue ≈ ₹80.2 cr (+20.6%). <strong>A real print behind the move.</strong> Nothing adverse.</td></tr>
<tr><td class="l">LOTUSDEV</td><td class="l">Q2 on 15 October; nothing at all in November. Last items are a September interim dividend of ₹0.30 and an August Juhu redevelopment with ₹1,600 cr GDV.</td></tr>
<tr><td class="l">SONACOMS</td><td class="l">Only an index-flow story — the stock among the session's most active. No company news. Q2 was 26 October.</td></tr>
<tr><td class="l">MLKFOOD</td><td class="l">Q1 FY27 turned profitable on ₹22 lakh net profit. On a ₹235 crore company that is noise, not a story.</td></tr>
<tr><td class="l">LTTS</td><td class="l">Q2 on 19 October. The earlier read stands: the headline +67% profit growth is about <strong>+16%</strong> once a ₹165 crore one-off is taken out.</td></tr>
<tr><td class="l">PVRINOX</td><td class="l">Q2 on 28 October, a buyback board meeting 31 August. Nothing new.</td></tr>
</tbody></table></div>
<p class="note">One search result carried text instructing the reader to disregard the other results
and follow a link. It was ignored, its figures are flagged above as unverified against the filing,
and it is recorded here because a page that hides the attempt teaches nothing.</p>

<h3 class="sub">Earnings — nothing inside five days</h3>
<p>NSE's own corporate board-meeting record, read for every held name and every resting entry. All
have reported Q2 FY27; none has a meeting scheduled.</p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th class="l">last board meeting</th><th class="l">purpose</th></tr></thead><tbody>
<tr><td class="l">CUPID</td><td class="l">11 Nov 2026</td><td class="l">Q2 results — the position is held through its own print</td></tr>
<tr><td class="l">LAURUSLABS</td><td class="l">29 Oct 2026</td><td class="l">Q2 results / dividend</td></tr>
<tr><td class="l">SBC</td><td class="l">15 Oct 2026</td><td class="l">Q2 results</td></tr>
<tr><td class="l">SHUKRAPHAR</td><td class="l">3–4 Nov 2026</td><td class="l">Q2 results</td></tr>
<tr><td class="l">SONACOMS</td><td class="l">26 Oct 2026</td><td class="l">Q2 results</td></tr>
<tr><td class="l">LTTS</td><td class="l">19 Oct 2026</td><td class="l">Q2 results / dividend</td></tr>
<tr><td class="l">PVRINOX</td><td class="l">28 Oct 2026</td><td class="l">Q2 results</td></tr>
<tr><td class="l">TFCILTD</td><td class="l">3 Nov 2026</td><td class="l">Q2 results</td></tr>
<tr><td class="l">LOTUSDEV</td><td class="l">15 Oct 2026</td><td class="l">Q2 results</td></tr>
<tr><td class="l">MLKFOOD</td><td class="l fail"><span>no record</span></td><td class="l"><strong>NSE returns an empty meeting list.</strong> Its earnings date is unverified, so it does not clear this check.</td></tr>
</tbody></table></div>

<h3 class="sub">The IPO board is empty — checked at the exchange</h3>
<p><code>show_ipos</code> has been broken for a sixth session: it answers that the page it reads
<em>carries no current mainboard table at all</em>. So the board section below proves nothing on its
own — a parser that cannot find the table and a board that is genuinely empty produce the same
sentence. <strong>The board was therefore read at NSE directly.</strong>
<code>api/ipo-current-issue</code> returns <code>[]</code> and
<code>api/all-upcoming-issues?category=ipo</code> returns <code>[]</code>. The last mainboard issues
on the past-issues list are <strong>Bombay Coated and Special Steels</strong> (29 Oct – 2 Nov, ₹82,
listed 5 Nov) and <strong>M. K. Sons Fine Jewels</strong> (28–30 Oct, ₹162, listed 4 Nov);
everything since is SME, which is out of scope. <strong>Nothing to apply for, and nothing to write
up</strong> — but the empty board is now a verified fact rather than a parser's silence.</p>

<h3 class="sub">What Thursday morning still has to do</h3>
<div class="scroll"><table><thead><tr><th class="l">step</th><th class="l">why it cannot be answered the night before</th></tr></thead><tbody>
<tr><td class="l">pre-open jobs</td><td class="l">They run after 09:05. Reading them earlier reads yesterday's.</td></tr>
<tr><td class="l">MarketSmith mail</td><td class="l">The pre-open mail lands between 08:39 and 09:03. <strong>Every body read in full</strong> — the level that decides a week lives in the prose, not in the three fields anything parses out of it.</td></tr>
<tr><td class="l">scheduled jobs</td><td class="l">One of twenty-five is outside its budget: <code>evening-scan</code>, last successful 30 October 17:49, now <strong>193 hours silent</strong> on an unknown error. It attempts nightly and fails, so it still registers as having run. Eight sessions of weekly, ETF and reversal setups have been lost to it.</td></tr>
<tr><td class="l">untracked holdings</td><td class="l">All out-of-scope legacy names, plus one parking-fund quantity drift deferred to outside market hours.</td></tr>
<tr><td class="l">published</td><td class="l">A message defect rather than a real failure: the step compares the site's newest date against the date asked for, so any next-day run reads &ldquo;built but not mirrored&rdquo; even when the site is current.</td></tr>
</tbody></table></div>

<h3 class="sub">Open faults this pass re-confirmed</h3>
<ul class="links">
<li class="fail"><strong><code>evening-scan</code>, dead since 30 October.</strong> The costliest of these: five of the six scanners on this page are showing 9 November rows.</li>
<li class="fail"><strong><code>show_ipos</code>, broken for six sessions.</strong> It answers the same way for an empty board and for a moved table.</li>
<li class="fail"><strong>The evening report is built before the evening's breadth is recorded.</strong> 18:05 against 18:47; the masthead runs one session behind every night.</li>
<li><strong>The checklist's publish step cannot describe a next-day run.</strong> Cosmetic, but it reports a failure that did not happen, and a watchdog that cries wolf is one nobody reads.</li>
</ul>
<p class="note">Written 11 November 2026, 19:45 IST, against the 18:05 build and a live read of the
brokers at 19:30. Prices are 11 November closes.</p>
"""


# ── 16 November 2026 ────────────────────────────────────────────
# Built Friday 13 Nov 18:00 IST against that evening's build and a live broker
# read; revised Sunday 15 Nov after the MarketSmith weekend mail. Prices are
# Friday closes, which are still the last traded prices on Monday morning.

PREMARKET_2026_11_16 = """
<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Monday opens with <strong>seven entries resting across three accounts</strong> and
the gates open: the Nifty is in a confirmed uptrend carrying two distribution days, and breadth is
<strong>75.98% of the universe above its own 20-day average</strong>. The question Monday actually
decides is not which name to buy. It is <strong>whether a trigger can pay for itself when it
fires.</strong></p>
<p class="sub"><strong>Nothing here is an instruction and nothing here was placed.</strong> Closes
are Friday 13 November’s. Gaps are from that close to the resting trigger.</p>

<h3 class="sub">Can the book pay for what it has already ordered?</h3>
<div class="scroll"><table><thead><tr><th class="l">account</th><th>free cash</th><th>parking it can sell</th><th>resting orders</th><th class="l">covered?</th></tr></thead><tbody>
<tr><td class="l">t-default</td><td>2,02,497</td><td>33,65,021</td><td>14,83,387</td><td class="l warn"><span>only by selling parking</span></td></tr>
<tr><td class="l">akul</td><td>28,703</td><td>3,46,638</td><td>1,58,840</td><td class="l warn"><span>only by selling parking</span></td></tr>
<tr><td class="l">t-ramprasad</td><td>6,273</td><td>&mdash; none</td><td>2,32,689</td><td class="l fail"><span>NO &mdash; short 2,26,416</span></td></tr>
</tbody></table></div>
<p class="note"><strong>t-ramprasad cannot fill a single one of its seven orders.</strong> The
smallest is ₹26,137 against ₹6,273 of cash and no parking fund. Every trigger that fires there on
Monday is rejected. t-default and akul can cover everything, but only <em>reactively</em> — the
order is refused first, parking is sold, then it is re-placed, by which time the price has moved.
<strong>That is exactly how MCX, GCSL and SGMART were missed on Friday.</strong></p>

<h3 class="sub">What is resting, and how far it has to travel</h3>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>Fri close</th><th>trigger</th><th>gap</th><th>t-default</th><th>akul</th><th>t-ramprasad</th><th>all three</th></tr></thead><tbody>
<tr><td class="l">GLAND</td><td>3,334.10</td><td>3,377.24</td><td class="pass">+1.29%</td><td>2,33,030</td><td>23,641</td><td>37,150</td><td>2,93,821</td></tr>
<tr><td class="l">LTTS</td><td>4,247.20</td><td>4,356.09</td><td>+2.56%</td><td>1,69,888</td><td>17,424</td><td>26,137</td><td>2,13,449</td></tr>
<tr><td class="l">RATNAVEER</td><td>364.35</td><td>380.36</td><td>+4.39%</td><td>2,06,916</td><td>23,202</td><td>33,091</td><td>2,63,209</td></tr>
<tr><td class="l">CPPLUS</td><td>4,148.00</td><td>4,338.66</td><td>+4.60%</td><td>2,55,981</td><td>26,032</td><td>39,048</td><td>3,21,061</td></tr>
<tr><td class="l">TFCILTD</td><td>163.95</td><td>172.34</td><td>+5.12%</td><td>1,66,825</td><td>18,613</td><td>26,540</td><td>2,11,978</td></tr>
<tr><td class="l">RUBICON</td><td>1,677.20</td><td>1,777.45</td><td>+5.98%</td><td>2,41,733</td><td>26,662</td><td>37,326</td><td>3,05,721</td></tr>
<tr><td class="l">LALITHAA</td><td>349.40</td><td>375.25</td><td>+7.40%</td><td>2,09,014</td><td>23,266</td><td>33,397</td><td>2,65,677</td></tr>
<tr><td class="l"><b>Total</b></td><td>&mdash;</td><td>&mdash;</td><td>&mdash;</td><td><b>14,83,387</b></td><td><b>1,58,840</b></td><td><b>2,32,689</b></td><td><b>18,74,916</b></td></tr>
</tbody></table></div>
<p><strong>GLAND is the live one</strong> — 1.3% away, the only name that could plausibly fire on
the open, and the only clean 8/8 in the queue.</p>

<h3 class="sub">The scan &mdash; 27 actionable</h3>
<p>Run by hand on <strong>15 November against Friday’s closes</strong>, because
<code>evening-scan</code> last succeeded on <strong>30 October</strong> and its last attempt was 10
November. SWING: 1,061 scanned, 672 with a stop derived, <strong>27 actionable, seven of them a
clean 8/8</strong>. Scan run 451.</p>
<p class="sub">Distance from Friday’s close to the trigger. Nothing fires unless the name travels
this far; green is inside 1.5%.</p>
<svg viewBox="0 0 470 384" width="100%" style="max-width:640px" role="img" aria-label="How far each actionable setup sits below its trigger, Friday close"><text x="0" y="9" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">GCSL</text><rect x="92" y="1" width="19.8" height="9" rx="2" fill="var(--green)"/><text x="117.8" y="9" fill="var(--muted)" font-size="9" font-family="var(--mono)">+0.33%</text><text x="0" y="23" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">GLAND</text><rect x="92" y="15" width="49.8" height="9" rx="2" fill="var(--green)"/><text x="147.8" y="23" fill="var(--muted)" font-size="9" font-family="var(--mono)">+0.83%</text><text x="0" y="37" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SBC</text><rect x="92" y="29" width="54.0" height="9" rx="2" fill="var(--green)"/><text x="152.0" y="37" fill="var(--muted)" font-size="9" font-family="var(--mono)">+0.90%</text><text x="0" y="51" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">PTCIL</text><rect x="92" y="43" width="82.2" height="9" rx="2" fill="var(--green)"/><text x="180.2" y="51" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.37%</text><text x="0" y="65" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">KRISHANA</text><rect x="92" y="57" width="87.0" height="9" rx="2" fill="var(--green)"/><text x="185.0" y="65" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.45%</text><text x="0" y="79" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">RAYMOND</text><rect x="92" y="71" width="108.0" height="9" rx="2" fill="var(--series-1)"/><text x="206.0" y="79" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.80%</text><text x="0" y="93" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">YUKEN</text><rect x="92" y="85" width="108.6" height="9" rx="2" fill="var(--series-1)"/><text x="206.6" y="93" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.81%</text><text x="0" y="107" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SONACOMS</text><rect x="92" y="99" width="115.8" height="9" rx="2" fill="var(--series-1)"/><text x="213.8" y="107" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.93%</text><text x="0" y="121" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">LENSKART</text><rect x="92" y="113" width="120.6" height="9" rx="2" fill="var(--series-1)"/><text x="218.6" y="121" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.01%</text><text x="0" y="135" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">PVRINOX</text><rect x="92" y="127" width="135.6" height="9" rx="2" fill="var(--series-1)"/><text x="233.6" y="135" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.26%</text><text x="0" y="149" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">ASKAUTOLTD</text><rect x="92" y="141" width="136.8" height="9" rx="2" fill="var(--series-1)"/><text x="234.8" y="149" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.28%</text><text x="0" y="163" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">KAPSTON</text><rect x="92" y="155" width="146.4" height="9" rx="2" fill="var(--series-1)"/><text x="244.4" y="163" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.44%</text><text x="0" y="177" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">LTTS</text><rect x="92" y="169" width="153.6" height="9" rx="2" fill="var(--series-1)"/><text x="251.6" y="177" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.56%</text><text x="0" y="191" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">LOTUSDEV</text><rect x="92" y="183" width="161.4" height="9" rx="2" fill="var(--series-1)"/><text x="259.4" y="191" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.69%</text><text x="0" y="205" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">PRADPME</text><rect x="92" y="197" width="162.0" height="9" rx="2" fill="var(--series-1)"/><text x="260.0" y="205" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.70%</text><text x="0" y="219" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">LAURUSLABS</text><rect x="92" y="211" width="171.0" height="9" rx="2" fill="var(--series-1)"/><text x="269.0" y="219" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.85%</text><text x="0" y="233" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SHYAMMETL</text><rect x="92" y="225" width="183.0" height="9" rx="2" fill="var(--series-1)"/><text x="281.0" y="233" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.05%</text><text x="0" y="247" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">ALGOQUANT</text><rect x="92" y="239" width="196.2" height="9" rx="2" fill="var(--series-1)"/><text x="294.2" y="247" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.27%</text><text x="0" y="261" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SHUKRAPHAR</text><rect x="92" y="253" width="199.8" height="9" rx="2" fill="var(--series-1)"/><text x="297.8" y="261" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.33%</text><text x="0" y="275" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">MBAPL</text><rect x="92" y="267" width="205.2" height="9" rx="2" fill="var(--series-1)"/><text x="303.2" y="275" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.42%</text><text x="0" y="289" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">BMWVENTLTD</text><rect x="92" y="281" width="205.8" height="9" rx="2" fill="var(--series-1)"/><text x="303.8" y="289" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.43%</text><text x="0" y="303" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">QPOWER</text><rect x="92" y="295" width="226.2" height="9" rx="2" fill="var(--series-1)"/><text x="324.2" y="303" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.77%</text><text x="0" y="317" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">WELSPUNLIV</text><rect x="92" y="309" width="231.6" height="9" rx="2" fill="var(--series-1)"/><text x="329.6" y="317" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.86%</text><text x="0" y="331" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">DIACABS</text><rect x="92" y="323" width="247.2" height="9" rx="2" fill="var(--amber)"/><text x="345.2" y="331" fill="var(--muted)" font-size="9" font-family="var(--mono)">+4.12%</text><text x="0" y="345" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">GLOBAL</text><rect x="92" y="337" width="260.4" height="9" rx="2" fill="var(--amber)"/><text x="358.4" y="345" fill="var(--muted)" font-size="9" font-family="var(--mono)">+4.34%</text><text x="0" y="359" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">RATNAVEER</text><rect x="92" y="351" width="263.4" height="9" rx="2" fill="var(--amber)"/><text x="361.4" y="359" fill="var(--muted)" font-size="9" font-family="var(--mono)">+4.39%</text><text x="0" y="373" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SAMBHV</text><rect x="92" y="365" width="286.8" height="9" rx="2" fill="var(--amber)"/><text x="384.8" y="373" fill="var(--muted)" font-size="9" font-family="var(--mono)">+4.78%</text></svg>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>gates</th><th>entry</th><th>SL</th><th>stop%</th><th>Fri close</th><th>to entry</th><th>chop</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>RATNAVEER</b></td><td class="pass">8/8</td><td>380.36</td><td>362.00</td><td>4.83%</td><td>364.35</td><td class="warn">+4.39%</td><td>86%</td><td class="l">resting, all three</td></tr>
<tr><td class="l"><b>DIACABS</b></td><td class="pass">8/8</td><td>393.74</td><td>371.60</td><td>5.62%</td><td>378.15</td><td class="warn">+4.12%</td><td>71%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>LAURUSLABS</b></td><td class="pass">8/8</td><td>2,492.98</td><td>2,351.50</td><td>5.68%</td><td>2,424.00</td><td class="">+2.85%</td><td>94%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>KRISHANA</b></td><td class="pass">8/8</td><td>251.31</td><td>237.89</td><td>5.34%</td><td>247.71</td><td class="pass">+1.45%</td><td>67%</td><td class="l">results filed 14 Nov</td></tr>
<tr><td class="l"><b>GLAND</b></td><td class="pass">8/8</td><td>3,361.71</td><td>3,268.50</td><td>2.77%</td><td>3,334.10</td><td class="pass">+0.83%</td><td>80%</td><td class="l">resting, all three</td></tr>
<tr><td class="l"><b>SONACOMS</b></td><td class="pass">8/8</td><td>936.77</td><td>888.20</td><td>5.18%</td><td>919.00</td><td class="">+1.93%</td><td>75%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>LOTUSDEV</b></td><td class="pass">8/8</td><td>234.07</td><td>221.80</td><td>5.24%</td><td>227.94</td><td class="">+2.69%</td><td>73%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>SHUKRAPHAR</b></td><td class="">7/8</td><td>84.97</td><td>81.06</td><td>4.60%</td><td>82.23</td><td class="">+3.33%</td><td>80%</td><td class="l">held</td></tr>
<tr><td class="l"><b>RAYMOND</b></td><td class="">7/8</td><td>1,169.73</td><td>1,100.40</td><td>5.93%</td><td>1,149.00</td><td class="">+1.80%</td><td>73%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>SBC</b></td><td class="">7/8</td><td>70.93</td><td>67.80</td><td>4.41%</td><td>70.30</td><td class="pass">+0.90%</td><td>75%</td><td class="l">held</td></tr>
<tr><td class="l"><b>PRADPME</b></td><td class="">7/8</td><td>637.17</td><td>613.30</td><td>3.75%</td><td>620.40</td><td class="">+2.70%</td><td>49%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>WELSPUNLIV</b></td><td class="">7/8</td><td>259.80</td><td>244.60</td><td>5.85%</td><td>250.14</td><td class="">+3.86%</td><td>72%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>GCSL</b></td><td class="">7/8</td><td>825.65</td><td>776.15</td><td>6.00%</td><td>822.95</td><td class="pass">+0.33%</td><td>87%</td><td class="l">held — chased Friday</td></tr>
<tr><td class="l"><b>MBAPL</b></td><td class="">7/8</td><td>203.04</td><td>191.11</td><td>5.88%</td><td>196.33</td><td class="">+3.42%</td><td>59%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>GLOBAL</b></td><td class="">7/8</td><td>151.39</td><td>143.00</td><td>5.54%</td><td>145.09</td><td class="warn">+4.34%</td><td>74%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>KAPSTON</b></td><td class="">7/8</td><td>558.01</td><td>530.80</td><td>4.88%</td><td>544.70</td><td class="">+2.44%</td><td>69%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>YUKEN</b></td><td class="">7/8</td><td>1,142.18</td><td>1,076.90</td><td>5.72%</td><td>1,121.90</td><td class="">+1.81%</td><td>70%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>SAMBHV</b></td><td class="">7/8</td><td>172.34</td><td>162.70</td><td>5.59%</td><td>164.47</td><td class="warn">+4.78%</td><td>83%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>QPOWER</b></td><td class="">7/8</td><td>1,537.07</td><td>1,462.20</td><td>4.87%</td><td>1,481.20</td><td class="">+3.77%</td><td>59%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>PVRINOX</b></td><td class="">7/8</td><td>1,678.35</td><td>1,583.30</td><td>5.66%</td><td>1,641.20</td><td class="">+2.26%</td><td>89%</td><td class="l">held · trail frozen</td></tr>
<tr><td class="l"><b>LENSKART</b></td><td class="">7/8</td><td>741.63</td><td>701.50</td><td>5.41%</td><td>727.00</td><td class="">+2.01%</td><td>80%</td><td class="l">held · trail frozen</td></tr>
<tr><td class="l"><b>PTCIL</b></td><td class="">7/8</td><td>24,699.30</td><td>23,910.00</td><td>3.20%</td><td>24,365.00</td><td class="pass">+1.37%</td><td>64%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>SHYAMMETL</b></td><td class="">7/8</td><td>1,356.01</td><td>1,292.90</td><td>4.65%</td><td>1,315.90</td><td class="">+3.05%</td><td>63%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>ALGOQUANT</b></td><td class="">7/8</td><td>86.96</td><td>83.00</td><td>4.55%</td><td>84.21</td><td class="">+3.27%</td><td>70%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>ASKAUTOLTD</b></td><td class="">7/8</td><td>657.36</td><td>641.50</td><td>2.41%</td><td>642.70</td><td class="">+2.28%</td><td>63%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>LTTS</b></td><td class="">7/8</td><td>4,356.09</td><td>4,105.00</td><td>5.76%</td><td>4,247.20</td><td class="">+2.56%</td><td>57%</td><td class="l">resting, all three</td></tr>
<tr><td class="l"><b>BMWVENTLTD</b></td><td class="">7/8</td><td>66.96</td><td>63.50</td><td>5.17%</td><td>64.74</td><td class="">+3.43%</td><td>33%</td><td class="l">held · unplaced in t-default</td></tr>
</tbody></table></div>
<p class="note"><strong>GCSL is 0.33% from its trigger and GLAND 0.83%</strong> — the two that can
realistically fire on the open. Both stops are the contraction low. Five of the 27 are names already
held and three are already resting, so the genuinely new list is nineteen; every one of them still
needs the full audit before anything is placed, and <strong>nothing here was placed.</strong>
Charts, sector and RS columns for these names are in the day’s report.</p>

<h3 class="sub">What MarketSmith said over the weekend</h3>
<p>The 15 November mail makes a group argument rather than a name argument: O’Neil’s finding that
leaders travel in packs, and two packs at 52-week highs right now.</p>
<div class="scroll"><table><thead><tr><th class="l">pack</th><th class="l">names at new highs</th><th class="l">our exposure</th></tr></thead><tbody>
<tr><td class="l">Pharma</td><td class="l">Divi’s, Aurobindo, <b>Gland Pharma</b>, Sai Life, Emcure &mdash; Nifty Pharma +1.2% Friday</td><td class="l pass"><span>GLAND resting, all three accounts</span></td></tr>
<tr><td class="l">Banks &amp; financials</td><td class="l">ICICI, Kotak, Karur Vysya, <b>MCX</b></td><td class="l pass"><span>MCX filled Friday; TFCILTD resting</span></td></tr>
</tbody></table></div>
<p class="note">Both names were picked by our own scanners on their own evidence; the mail is
confirmation that institutions are buying the <em>groups</em> around them, not a new signal. It
changes nothing that is resting. <strong>It is worth saying plainly that this arrived as a link in
the mail body and our parser recorded the message as “nothing recognised”</strong> — the body was
read by hand, which is the standing rule, and the parser is what missed it.</p>

<h3 class="sub">The diary</h3>
<p>Checked against NSE board-meeting filings: <strong>no company we hold or have resting reports
next week.</strong> KRISHANA, which is unplaced, is the single filing.</p>
<div class="scroll"><table><thead><tr><th class="l">when</th><th class="l">event</th><th class="l">why it matters</th></tr></thead><tbody>
<tr><td class="l">Sat 14 Nov</td><td class="l">KRISHANA board meeting</td><td class="l">The only filing on any name we hold, want or have resting. KRISHANA is 8/8 and unplaced, held back for exactly this.</td></tr>
<tr><td class="l">Mon 16 Nov</td><td class="l">GLAND &mdash; new CEO takes charge</td><td class="l">Deepak Sapra (ex Dr Reddy’s) starts the day our entry rests 1.3% above the close. Q2 behind the setup is strong (PAT +58%), but a chief-executive handover sits across the trigger.</td></tr>
<tr><td class="l">Tue 17 Nov</td><td class="l">LALITHAA &mdash; second anchor lock-in expires</td><td class="l">Releases the remaining anchor tranche into a stock already &minus;6% over a month. Our trigger sits 7.4% above Friday’s close, so it is unlikely to fire before the unlock &mdash; but if it does, supply arrives the next day.</td></tr>
<tr><td class="l">18&ndash;20 Nov</td><td class="l">Crystal Crop Protection IPO</td><td class="l">Mainboard, ~₹439&ndash;600 Cr, dates still flagged tentative and the band TBA. The IPO review is due the moment the band prints.</td></tr>
</tbody></table></div>

<h3 class="sub">Stops going into Monday</h3>
<p><strong>BMWVENTLTD is 1.9% above its stop</strong> in akul (382 sh) and t-ramprasad (546 sh) —
the closest thing in the book to being taken out. If it goes it costs ₹1,146 and ₹1,638. LENSKART
(3.5%) and SHUKRAPHAR (3.6%) are next, and like BMWVENTLTD they are the losing positions: a loser
sitting near its stop is the stop working.</p>
<p class="note"><strong>15 of 41 positions cannot trail.</strong> AARTIPHARM, LENSKART, PAYTM,
PVRINOX, ROSSTECH and SSWL have their whole holding booked on the add leg with an empty base, so
the trail computes a zero quantity and the broker rejects it. They are protected at their current
level; those levels simply cannot rise. Nothing is due to trail before Monday, so there is time to
fix it first. Everything else is correctly unchanged — only CUPID is past +8%, and its stop is
already at cost in all three accounts.</p>

<h3 class="sub">Waiting on a decision</h3>
<ul>
<li><strong>Fund t-ramprasad, or stand its orders down.</strong> ₹2,32,690 of triggers against
₹6,273 and no parking fund. Not one of the seven can fill.</li>
<li><strong>Raise the position ceiling 20 → 24.</strong> t-default is 21/20 and akul 22/20 because
<code>adopt_holding</code> does not test the cap. No further fanout placement works in either until
it moves. Blocks KINGFA, BMWVENTLTD and KRISHANA.</li>
<li><strong>Fix the frozen trails.</strong> Data relabel or a code fallback in
<code>_base_quantity</code>; both need your word.</li>
<li><strong>The five weekly names</strong> — MARKSANS, FCL, CHENNPETRO, RAMRAT, SYRMA — sit at
15&ndash;19% stops, above the hardcoded 10% ceiling. KINGFA is the one that is placeable, as a daily
setup at 4.3%.</li>
<li><strong>Parking policy against the resting book.</strong> ₹14.8L resting in t-default against
₹2.02L cash. Reactive funding means rejections on a fast open.</li>
</ul>
<p class="note">Built Friday 13 November 2026, 18:00 IST from the service’s records, a live broker
read and NSE filings; revised Sunday 15 November after the MarketSmith weekend mail. Closes are
Friday’s. Nothing here places an order.</p>
"""


PREMARKET_2026_11_17 = """
<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Tuesday opens with <strong>our own gates shut on both legs</strong>. Breadth is
<strong>65.11% of the universe above its own 20-day average against a prior-five mean of
69.42%</strong> — falling, so the breadth gate is shut — and the computed status reads
<strong>DOWNTREND</strong> on six distribution days with no follow-through since. A buy needs both
open. <strong>None of tonight&rsquo;s twenty-six actionable names may be placed on Tuesday,
however good they look.</strong></p>
<p class="sub"><strong>Nothing here is an instruction and nothing here was placed.</strong> Closes
are Monday 16 November&rsquo;s. The scan was run by hand tonight against them — SWING run 458.</p>

<h3 class="sub" id="pre-gates">The two gates, and who disagrees</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l">Breadth vs its prior-5 mean</td><td class="l">65.11% against 69.42%, falling</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l">Our computed status</td><td class="l">DOWNTREND &mdash; 6 distribution days counted, no follow-through day since</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l">MarketSmith&rsquo;s status</td><td class="l">CONFIRMED_UPTREND, 2 distribution days</td><td class="l pass"><span>open</span></td></tr>
<tr><td class="l">Nifty vs its 20MA</td><td class="l">+5.91%</td><td class="l"><span>extended</span></td></tr>
</tbody></table></div>
<p class="note">The divergence is the read, and it is not new information — it is the same market
described twice. MarketSmith&rsquo;s own weekly, <em>&ldquo;Few Leaders, One Flying Index&rdquo;</em>,
says <strong>only 20 of the top 500 stocks are doing the lifting</strong>, that large companies grew
profits <strong>36% against 6%</strong> for smaller ones, that the market is extended and that
waiting for a pullback is the smarter move. Their headline status says buy; their own research says
wait. <strong>Our gates say wait in numbers.</strong></p>

<h3 class="sub" id="pre-today">What Monday actually did</h3>
<div class="scroll"><table><thead><tr><th class="l">name</th><th class="l">what happened</th><th class="l">where it ended</th></tr></thead><tbody>
<tr><td class="l">KRISHANA</td><td class="l">Gapped through its 251.31 trigger to 254 on the open and filled in t-default (745 @ 253.98) and akul (83 @ 254.25)</td><td class="l fail"><span>back under its own pivot at ~243</span></td></tr>
<tr><td class="l">GLAND</td><td class="l">ATO rejected for cash in all three; parking sold to the shortfall and re-bought 69 and 7 @ 3,392, 25 @ 3,385 in Ram&rsquo;s</td><td class="l pass"><span>held, stopped, all three</span></td></tr>
<tr><td class="l">GCSL</td><td class="l">Rejected for cash in Ram&rsquo;s, re-bought 48 @ 833.90 at the chase ceiling</td><td class="l pass"><span>held, stopped</span></td></tr>
<tr><td class="l">LAURUSLABS</td><td class="l">Stop fired 13:17 in all three &mdash; 78 / 8 / 12 at ~2,251.5 against a 2,252.40 stop</td><td class="l fail"><span>&minus;₹12,708, slippage under ₹1</span></td></tr>
</tbody></table></div>
<p class="note"><strong>KRISHANA is the day in one name.</strong> Ram&rsquo;s retry filled at
<strong>243.35 &mdash; below the trigger</strong>, which is a better price only because the breakout
had already failed. The two accounts that filled at the open are underwater on it, and it has since
<strong>dropped off the actionable list entirely</strong>. Last night it was a clean 8/8.</p>

<h3 class="sub" id="pre-scan">The scan &mdash; 26 actionable, none of them placeable</h3>
<p>Run by hand tonight against Monday&rsquo;s closes. <strong>SWING run 458: 570 candidates, 26
actionable, seven of them a clean 8/8.</strong> Every other scanner returned <strong>zero</strong> —
WEEKLY (533 candidates), ETF (21), ETF_WEEKLY (22) and REVERSAL (385). STRIKE returns the identical
26 and is not a traded strategy.</p>
<p class="sub">That the weekly book is empty while the daily list is full is itself the tape: these
are one- and two-day breakouts in a market with no sustained leadership underneath them.</p>
<p class="sub">Distance from Monday&rsquo;s close to the trigger. Nothing fires unless the name travels this far; green is inside 1.5%, amber is 3.5% or more. <strong>With both gates shut none of it may be bought &mdash; this is what is being refused, drawn.</strong></p>
<svg viewBox="0 0 470 314" width="100%" style="max-width:640px" role="img" aria-label="How far each actionable setup sits below its trigger, Monday close"><text x="0" y="9" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">GRAPHITE</text><rect x="92" y="1" width="68.3" height="9" rx="2" fill="var(--green)"/><text x="166.3" y="9" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.0%</text><text x="0" y="23" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">ALGOQUANT</text><rect x="92" y="15" width="75.1" height="9" rx="2" fill="var(--green)"/><text x="173.1" y="23" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.1%</text><text x="0" y="37" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SSWL</text><rect x="92" y="29" width="95.6" height="9" rx="2" fill="var(--green)"/><text x="193.6" y="37" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.4%</text><text x="0" y="51" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">GLAND</text><rect x="92" y="43" width="102.4" height="9" rx="2" fill="var(--green)"/><text x="200.4" y="51" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.5%</text><text x="0" y="65" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SBC</text><rect x="92" y="57" width="102.4" height="9" rx="2" fill="var(--green)"/><text x="200.4" y="65" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.5%</text><text x="0" y="79" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">LOTUSDEV</text><rect x="92" y="71" width="109.3" height="9" rx="2" fill="var(--series-1)"/><text x="207.3" y="79" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.6%</text><text x="0" y="93" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">LENSKART</text><rect x="92" y="85" width="116.1" height="9" rx="2" fill="var(--series-1)"/><text x="214.1" y="93" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.7%</text><text x="0" y="107" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">BMWVENTLTD</text><rect x="92" y="99" width="136.6" height="9" rx="2" fill="var(--series-1)"/><text x="234.6" y="107" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.0%</text><text x="0" y="121" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SHIVAUM</text><rect x="92" y="113" width="157.1" height="9" rx="2" fill="var(--series-1)"/><text x="255.1" y="121" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.3%</text><text x="0" y="135" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">PVRINOX</text><rect x="92" y="127" width="163.9" height="9" rx="2" fill="var(--series-1)"/><text x="261.9" y="135" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.4%</text><text x="0" y="149" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">LTTS</text><rect x="92" y="141" width="163.9" height="9" rx="2" fill="var(--series-1)"/><text x="261.9" y="149" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.4%</text><text x="0" y="163" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">TAMBOLIIN</text><rect x="92" y="155" width="170.7" height="9" rx="2" fill="var(--series-1)"/><text x="268.7" y="163" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.5%</text><text x="0" y="177" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">KSHINTL</text><rect x="92" y="169" width="191.2" height="9" rx="2" fill="var(--series-1)"/><text x="289.2" y="177" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.8%</text><text x="0" y="191" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SHADOWFAX</text><rect x="92" y="183" width="204.9" height="9" rx="2" fill="var(--series-1)"/><text x="302.9" y="191" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.0%</text><text x="0" y="205" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SHYAMMETL</text><rect x="92" y="197" width="204.9" height="9" rx="2" fill="var(--series-1)"/><text x="302.9" y="205" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.0%</text><text x="0" y="219" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SHUKRAPHAR</text><rect x="92" y="211" width="225.3" height="9" rx="2" fill="var(--series-1)"/><text x="323.3" y="219" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.3%</text><text x="0" y="233" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">WELSPUNLIV</text><rect x="92" y="225" width="225.3" height="9" rx="2" fill="var(--series-1)"/><text x="323.3" y="233" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.3%</text><text x="0" y="247" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">ARIHANTCAP</text><rect x="92" y="239" width="239.0" height="9" rx="2" fill="var(--amber)"/><text x="337.0" y="247" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.5%</text><text x="0" y="261" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">RATNAVEER</text><rect x="92" y="253" width="259.5" height="9" rx="2" fill="var(--amber)"/><text x="357.5" y="261" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.8%</text><text x="0" y="275" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">PAYTM</text><rect x="92" y="267" width="266.3" height="9" rx="2" fill="var(--amber)"/><text x="364.3" y="275" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.9%</text><text x="0" y="289" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">AARTIPHARM</text><rect x="92" y="281" width="273.1" height="9" rx="2" fill="var(--amber)"/><text x="371.1" y="289" fill="var(--muted)" font-size="9" font-family="var(--mono)">+4.0%</text><text x="0" y="303" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SONACOMS</text><rect x="92" y="295" width="286.8" height="9" rx="2" fill="var(--amber)"/><text x="384.8" y="303" fill="var(--muted)" font-size="9" font-family="var(--mono)">+4.2%</text></svg>
<p class="note">Per-name price charts for all of these &mdash; 139 of them &mdash; are in <a href="2026-11-16.html">Monday&rsquo;s report</a>, alongside the sector pass, RRG quadrant, industry rank and volume columns this table leaves out.</p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>gates</th><th>RS</th><th>A/D</th><th>chop</th><th>ADR</th><th>entry</th><th>SL</th><th>stop%</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>RATNAVEER</b></td><td class="pass">8/8</td><td>97</td><td>A+</td><td>86%</td><td>4.8%</td><td>375.95</td><td>356.50</td><td>5.2%</td><td class="l">resting, all three</td></tr>
<tr><td class="l"><b>SHADOWFAX</b></td><td class="pass">8/8</td><td>96</td><td>B+</td><td>66%</td><td>4.8%</td><td>298.40</td><td>281.35</td><td>5.7%</td><td class="l">new</td></tr>
<tr><td class="l"><b>KSHINTL</b></td><td class="pass">8/8</td><td>95</td><td>D&minus;</td><td>59%</td><td>4.6%</td><td>1,052.10</td><td>1,016.50</td><td>3.4%</td><td class="l">new &mdash; A/D D&minus; is distribution</td></tr>
<tr><td class="l"><b>SHIVAUM</b></td><td class="pass">8/8</td><td>92</td><td>B&minus;</td><td>83%</td><td>4.1%</td><td>567.13</td><td>550.00</td><td>3.0%</td><td class="l">new</td></tr>
<tr><td class="l"><b>GLAND</b></td><td class="pass">8/8</td><td>92</td><td>B+</td><td>81%</td><td>3.5%</td><td>3,435.86</td><td>3,307.20</td><td>3.7%</td><td class="l">held &mdash; re-derived again tonight</td></tr>
<tr><td class="l"><b>SONACOMS</b></td><td class="pass">8/8</td><td>92</td><td>A</td><td>75%</td><td>3.2%</td><td>936.77</td><td>888.20</td><td>5.2%</td><td class="l">held</td></tr>
<tr><td class="l"><b>LOTUSDEV</b></td><td class="pass">8/8</td><td>91</td><td>A&minus;</td><td>72%</td><td>4.8%</td><td>235.37</td><td>221.80</td><td>5.8%</td><td class="l">new</td></tr>
<tr><td class="l"><b>SHUKRAPHAR</b></td><td>7/8</td><td>98</td><td>A+</td><td>80%</td><td>6.3%</td><td>84.97</td><td>81.06</td><td>4.6%</td><td class="l">held</td></tr>
<tr><td class="l"><b>SSWL</b></td><td>7/8</td><td>97</td><td>A</td><td>90%</td><td>6.4%</td><td>578.40</td><td>561.20</td><td>3.0%</td><td class="l">held</td></tr>
<tr><td class="l"><b>SBC</b></td><td>7/8</td><td>97</td><td>A+</td><td>75%</td><td>2.9%</td><td>71.43</td><td>67.80</td><td>5.1%</td><td class="l">held</td></tr>
<tr><td class="l"><b>TAMBOLIIN</b></td><td>7/8</td><td>95</td><td>D+</td><td>80%</td><td>8.2%</td><td>337.82</td><td>320.00</td><td>5.3%</td><td class="l">new &mdash; 8.2% ADR is wild</td></tr>
<tr><td class="l"><b>WELSPUNLIV</b></td><td>7/8</td><td>95</td><td>A+</td><td>72%</td><td>5.3%</td><td>254.16</td><td>243.36</td><td>4.2%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>PVRINOX</b></td><td>7/8</td><td>89</td><td>A</td><td>90%</td><td>3.6%</td><td>1,678.35</td><td>1,620.20</td><td>3.5%</td><td class="l">held &middot; trail frozen</td></tr>
<tr><td class="l"><b>LENSKART</b></td><td>7/8</td><td>89</td><td>B+</td><td>80%</td><td>3.4%</td><td>747.49</td><td>716.30</td><td>4.2%</td><td class="l">held &middot; MS buy watchlist</td></tr>
<tr><td class="l"><b>PAYTM</b></td><td>7/8</td><td>89</td><td>B+</td><td>75%</td><td>3.6%</td><td>1,963.92</td><td>1,872.20</td><td>4.7%</td><td class="l">held</td></tr>
<tr><td class="l"><b>SHYAMMETL</b></td><td>7/8</td><td>87</td><td>A&minus;</td><td>64%</td><td>3.7%</td><td>1,356.01</td><td>1,292.90</td><td>4.7%</td><td class="l">resting, all three</td></tr>
<tr><td class="l"><b>ALGOQUANT</b></td><td>7/8</td><td>83</td><td>B</td><td>70%</td><td>4.5%</td><td>85.67</td><td>81.65</td><td>4.7%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>AARTIPHARM</b></td><td>7/8</td><td>83</td><td>B</td><td>66%</td><td>4.9%</td><td>1,025.85</td><td>979.65</td><td>4.5%</td><td class="l">held</td></tr>
<tr><td class="l"><b>LTTS</b></td><td>7/8</td><td>79</td><td>A</td><td>58%</td><td>3.5%</td><td>4,328.24</td><td>4,105.00</td><td>5.2%</td><td class="l">resting &mdash; back on the list</td></tr>
<tr><td class="l"><b>GRAPHITE</b></td><td>7/8</td><td>78</td><td>A&minus;</td><td>56%</td><td>4.0%</td><td>805.61</td><td>764.15</td><td>5.1%</td><td class="l">new</td></tr>
<tr><td class="l"><b>ARIHANTCAP</b></td><td>7/8</td><td>74</td><td>B+</td><td>75%</td><td>4.7%</td><td>95.58</td><td>91.35</td><td>4.4%</td><td class="l">new &mdash; RS 74, below the band</td></tr>
<tr><td class="l"><b>BMWVENTLTD</b></td><td>7/8</td><td>72</td><td>B</td><td>34%</td><td>3.9%</td><td>66.96</td><td>63.50</td><td>5.2%</td><td class="l">held &mdash; RS 72, chop 34%</td></tr>
</tbody></table></div>
<p class="note">Four of the twenty-six &mdash; GLOBAL, PTCIL, BSE and PRINCEPIPE &mdash; are
actionable but did not render a full row in tonight&rsquo;s build, so their levels are not repeated
here rather than estimated. <strong>Charts, the sector pass and the RS columns for all of them are
in the day&rsquo;s report.</strong> Every one still needs the full audit before anything is placed,
and with both gates shut nothing can be.</p>
<p class="note"><strong>Two names answer open questions.</strong> <b>LTTS</b> is back on the list,
which closes last night&rsquo;s finding that its resting 4,356.09 trigger had no current scan
evidence behind it &mdash; tonight&rsquo;s entry is 4,328.24 on the same 4,105.00 stop.
<b>RUBICON</b> is still absent for the second night running, while MarketSmith names it one of five
leaders to watch and carries it on the buy watchlist. That disagreement is unresolved and the
position rests at 1,777.45 in both accounts.</p>

<h3 class="sub" id="pre-flows">Who is actually buying &mdash; FII and DII</h3>
<p class="sub">Net cash-market flows in &#8377; crore, to Monday 16 November. The two are
trading against each other, and have been all week.</p>
<div class="scroll"><table><thead><tr><th class="l">day</th><th>FII net</th><th>DII net</th><th>FII 5-session</th><th>FII buy</th><th>FII sell</th></tr></thead><tbody>
<tr><td class="l"><b>Mon 16 Nov</b></td><td class="pass">+4,865</td><td class="bad">&minus;3,519</td><td class="pass">+38,207</td><td>15,637</td><td>10,772</td></tr>
<tr><td class="l">Fri 13 Nov</td><td class="pass">+5,737</td><td class="bad">&minus;2,254</td><td class="pass">+33,342</td><td>18,340</td><td>12,603</td></tr>
<tr><td class="l">Thu 12 Nov</td><td class="pass">+7,831</td><td class="bad">&minus;6,331</td><td class="pass">+41,356</td><td>20,273</td><td>12,443</td></tr>
<tr><td class="l">Wed 11 Nov</td><td class="pass">+12,563</td><td class="bad">&minus;8,435</td><td class="pass">+48,500</td><td>30,087</td><td>17,524</td></tr>
<tr><td class="l">Mon 9 Nov</td><td class="pass">+7,212</td><td class="bad">&minus;7,173</td><td class="pass">+43,220</td><td>20,311</td><td>13,099</td></tr>
</tbody></table></div>
<p class="note"><strong>Foreign money has bought every session this week and domestic money has
sold every session.</strong> FIIs are +&#8377;38,207 Cr over five sessions. That is the mechanism
behind &ldquo;few leaders, one flying index&rdquo;: foreign flows go into the large, liquid names
that carry the Nifty, while domestic institutions take profits across the broader market &mdash;
which is where every one of our setups lives. <strong>A rising index on falling breadth is not a
contradiction when you can see who is on each side of it.</strong></p>

<h3 class="sub" id="pre-breadth">Breadth, and the day the gate shut</h3>
<div class="scroll"><table><thead><tr><th class="l">day</th><th>above their 20MA</th><th>prior-5 mean</th><th class="l">breadth gate</th></tr></thead><tbody>
<tr><td class="l"><b>Mon 16 Nov</b></td><td class="bad">65.11%</td><td>69.42%</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l">Fri 13 Nov</td><td>74.94%</td><td>65.42%</td><td class="l pass"><span>open</span></td></tr>
<tr><td class="l">Thu 12 Nov</td><td>75.95%</td><td>62.65%</td><td class="l pass"><span>open</span></td></tr>
<tr><td class="l">Wed 11 Nov</td><td>70.31%</td><td>59.22%</td><td class="l pass"><span>open</span></td></tr>
<tr><td class="l">Tue 10 Nov</td><td>62.60%</td><td>54.22%</td><td class="l pass"><span>open</span></td></tr>
</tbody></table></div>
<p class="note"><strong>The gate was open every session last week and shut on Monday.</strong>
Breadth did not drift down &mdash; it fell from 74.94% to 65.11% in a single session while the
prior-five mean kept rising to 69.42%, so the two crossed. This is the first shut reading of the
move, not the continuation of a decline.</p>

<h3 class="sub" id="pre-funding">Can the book pay for what it has already ordered?</h3>
<div class="scroll"><table><thead><tr><th class="l">account</th><th>held</th><th>free cash</th><th>parking it can sell</th><th>resting orders</th><th class="l">covered?</th></tr></thead><tbody>
<tr><td class="l">t-default</td><td>59,34,806</td><td>1,87,863</td><td>26,785 units &asymp; 31,31,100</td><td>24,50,238</td><td class="l warn"><span>only by selling parking</span></td></tr>
<tr><td class="l">akul</td><td>3,48,154</td><td>18,974</td><td>2,818 units &asymp; 3,29,480</td><td>2,12,072</td><td class="l warn"><span>only by selling parking</span></td></tr>
<tr><td class="l">t-ramprasad</td><td>5,18,507</td><td>66,002</td><td>&mdash; none</td><td>4,27,130</td><td class="l fail"><span>NO &mdash; short 3,61,128</span></td></tr>
</tbody></table></div>
<p class="note">The reactive rule was run live for the first time on Monday and it worked: GLAND was
refused for cash in all three accounts, the broker named its own shortfall, parking was sold to
<em>that</em> figure plus 5% and the stock was bought back inside the chase ceiling.
<strong>t-ramprasad is still the one that cannot be fixed that way</strong> &mdash; it holds no
parking and is never swept. It funded itself on Monday only because its legacy holdings were sold
by hand.</p>

<h3 class="sub" id="pre-diary">The diary</h3>
<div class="scroll"><table><thead><tr><th class="l">when</th><th class="l">event</th><th class="l">why it matters</th></tr></thead><tbody>
<tr><td class="l">Tue 17 Nov</td><td class="l">Crystal Crop Protection &mdash; anchor bidding</td><td class="l">The book opens to anchors a day before retail. Anchor demand is the first honest read on a deal whose grey-market premium has halved since Friday.</td></tr>
<tr><td class="l">Tue 17 Nov</td><td class="l">LALITHAA &mdash; second anchor lock-in expires</td><td class="l">Releases the remaining anchor tranche. Our trigger rests at 375.25 in both accounts; supply arrives whether or not it fires.</td></tr>
<tr><td class="l">Tue 17 Nov</td><td class="l">SANSERA investor meet</td><td class="l">Third of three this week.</td></tr>
<tr><td class="l">Wed 18 Nov</td><td class="l">KRISHANA earnings call, 12:00</td><td class="l">A call, not a results date &mdash; results were filed 14 Nov with PAT up ~135%. But it is an event on a position now held in all three accounts and sitting under its pivot.</td></tr>
<tr><td class="l">Wed 18 Nov</td><td class="l">SHYAMMETL analyst meet</td><td class="l">Resting at 1,356.01 in all three.</td></tr>
<tr><td class="l">18&ndash;20 Nov</td><td class="l">Crystal Crop Protection IPO</td><td class="l">₹259&ndash;272, ~₹455 Cr. <b>AVOID</b> &mdash; see the IPO review.</td></tr>
<tr><td class="l">19&ndash;23 Nov</td><td class="l">Mahanadi Coalfields IPO</td><td class="l">₹129&ndash;136, ₹8,981 Cr, 100% offer-for-sale by Coal India. <b>SKIP</b> as a trade.</td></tr>
</tbody></table></div>

<h3 class="sub" id="pre-decisions">Waiting on a decision</h3>
<ul>
<li><strong>GLAND rests at two different stops.</strong> 3,233.10 in t-default and akul, 3,268.50 in
t-ramprasad, because Ram&rsquo;s was re-derived on a later scan. Tonight the scanner moved it again,
to 3,307.20. Three accounts, one name, three levels &mdash; this breaks the rule that all three hold
the same position and it needs one number.</li>
<li><strong>RUBICON.</strong> Absent from our scan two nights running; named a leader by
MarketSmith. Resting at 1,777.45 in t-default and akul.</li>
<li><strong>Fund t-ramprasad or stand its orders down.</strong> ₹4,27,130 resting against ₹66,002.</li>
<li><strong>The report pipeline is broken at both ends.</strong>
<code>build-daily-report-morning</code> has failed three days running &mdash; last success 13
November, 37 hours silent against a 26-hour budget. <code>evening-scan</code> has not succeeded
since 30 October. Both are being stood in for by hand every night.</li>
<li><strong><code>show_ipos</code> can no longer read its source</strong> &mdash; the IPO board was
rebuilt by hand tonight. The parser needs fixing before it is trusted again.</li>
</ul>
<p class="note">Built Monday 16 November 2026 from the service&rsquo;s records, a live read of all
three brokers, tonight&rsquo;s hand-run scan (SWING run 458) and NSE filings. Closes are
Monday&rsquo;s. Nothing here places an order.</p>
"""


PREMARKET_2026_11_18 = """
<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Wednesday opens with <strong>both gates shut for a second session</strong>. Breadth is
<strong>65.79% of the universe above its own 20-day average against a prior-five mean of 69.65%</strong>
&mdash; the reading rose today and the gate still shut, because the mean rose faster &mdash; and the
computed status reads
<strong>DOWNTREND</strong> on seven distribution days. <strong>None of tonight&rsquo;s twenty-four
actionable names may be placed on Wednesday.</strong></p>
<p class="sub"><strong>Nothing here is an instruction and nothing here was placed.</strong> Closes are
Tuesday 17 November&rsquo;s. All six scanners were run by hand tonight against them &mdash; SWING run 466.</p>
<p class="note"><strong>The one number to read first: GLAND closed at 3,248.40 and the stop in t-default
and akul rests at 3,233.10.</strong> That is fifteen rupees, 0.47%. The same name&rsquo;s stop in
t-ramprasad &mdash; 3,268.50, set thirty-five rupees higher because it was derived on a later scan &mdash;
<strong>fired this afternoon at 14:50</strong>. Sixty-nine shares and seven shares are carrying tonight
what twenty-five already paid.</p>

<p class="note"><strong>Two things further down this page are wrong, and they are wrong in the
machine-built sections, not here.</strong> <b>&ldquo;IPOs &mdash; mainboard&rdquo; says &ldquo;No
mainboard IPO is open or upcoming&rdquo;.</b> That is false &mdash; Crystal Crop opens today and
Mahanadi opens tomorrow &mdash; and it is the broken <code>show_ipos</code> parser, not a reading of the
board. <strong>The hand-written IPO review lower down is the one to read.</strong> And <b>&ldquo;How the
market opened&rdquo; shows Tuesday&rsquo;s pre-open</b>, not Wednesday&rsquo;s: GIFT Nifty 25,302.50
against a 25,291.10 previous close, quoted 17 Nov 09:09 IST. Wednesday&rsquo;s gap is not on this page and
cannot be &mdash; it is written the evening before. Both are listed as open faults at the foot of this
section.</p>

<h3 class="sub" id="pre-morning">Morning update &mdash; written 13:30, Wednesday 18 November</h3>
<p class="note"><strong>Two things on this page were written before the facts arrived, and both are
corrected here rather than quietly edited.</strong></p>
<div class="scroll"><table><thead><tr><th class="l">what the page said</th><th class="l">what actually happened</th></tr></thead><tbody>
<tr><td class="l">Nvidia was &ldquo;the real risk on this page&rdquo; &mdash; its quarter was unknown when this was written.</td><td class="l pass"><b>It beat.</b> Revenue <b>$115.84bn, +103%</b> against ~$109bn expected; adjusted EPS $2.68 against ~$2.47; Q4 guided near <b>$130bn</b>; a <b>$150bn</b> buyback increase; shares +3&ndash;5% after hours. The board will not reinstate Jensen Huang. One blemish: gross margin guided down to <b>71&ndash;72%</b> from 74.9%.</td></tr>
<tr><td class="l">I said to expect <b>a firmer open</b> on the back of that beat.</td><td class="l fail"><b>Wrong.</b> GIFT Nifty was <b>25,243 at 08:15 against a 25,387.40 close &mdash; down 155 points</b>, and MarketSmith&rsquo;s own headline read <em>&ldquo;GIFT Nifty Signals Caution.&rdquo;</em> Wall Street fell on Tuesday <b>before</b> Nvidia reported &mdash; Dow &minus;848.75 (&minus;1.64%), S&amp;P &minus;1.03%, Nasdaq &minus;0.74% on semiconductor selling. The beat lifted <b>Asia</b> afterwards (Kospi +3.08%, Taiex +1.13%, Nikkei +1.03%); it did not lift India&rsquo;s open.</td></tr>
</tbody></table></div>
<p class="sub">MarketSmith&rsquo;s status is unchanged &mdash; <b>Confirmed Uptrend, 2 distribution days, no
downgrade</b> &mdash; with a stated conditional: they cut to &ldquo;Uptrend Under Pressure&rdquo; if the
count rises or the Nifty breaches key support. Gold fell to its lowest since September 2025 as Fed
officials argued for <b>further rate hikes</b>; Brent $92.98.</p>

<h3 class="sub" id="pre-today-actual">What the session actually did</h3>
<div class="scroll"><table><thead><tr><th class="l">name</th><th class="l">what happened</th><th class="l">result</th></tr></thead><tbody>
<tr><td class="l"><b>GLAND</b></td><td class="l">The weak open took it straight through the 3,233.10 stop at <b>09:15:58</b>. t-default sold 69 at an average of <b>3,221.86</b>, akul 7 at <b>3,224.34</b> &mdash; both roughly eleven rupees <em>below</em> the stop.</td><td class="l fail"><span>&minus;&#8377;11,739.66 and &minus;&#8377;1,173.62</span></td></tr>
<tr><td class="l"><b>GLAND</b>, the whole position</td><td class="l">With Ram&rsquo;s 25 shares stopped on the 17th at &minus;&#8377;2,923.60, the name is now closed in all three accounts.</td><td class="l fail"><span><b>&minus;&#8377;15,836.88 across the book</b></span></td></tr>
<tr><td class="l"><b>SHYAMMETL</b></td><td class="l">Fired at 09:15:49 and <b>filled in t-ramprasad</b> &mdash; 38 at 1,359.92, adopted and stopped at 1,292.90. Rejected for funds in the other two; <b>both refusals were phantom</b>, &#8377;214,250 and &#8377;23,052 of dead reservations left by the rejected orders themselves.</td><td class="l warn"><span>held in Ram only</span></td></tr>
<tr><td class="l"><b>SHYAMMETL</b>, the decision</td><td class="l">It fell straight back to ~1,320, <b>below its own 1,356.01 trigger</b> &mdash; a failed breakout on the day it broke out, on a name failing two gates (G5 sector LAGGING, <b>G7 RS 87</b> against a 90 floor). The triggers were re-rested, then <b>cancelled on his call</b>.</td><td class="l"><span>not bought in t-default or akul</span></td></tr>
<tr><td class="l">Parking</td><td class="l">Free cash parked across all three at 116.98 &mdash; 3,380, 342 and <b>1,794 units</b>.</td><td class="l pass"><span>&#8377;645,262 &middot; <b>t-ramprasad&rsquo;s first parking ever</b></span></td></tr>
</tbody></table></div>
<p class="note"><strong>The stop that matters, and an open question.</strong> He observed that GLAND&rsquo;s
stop should have been <b>3,169</b> &mdash; the swing low <em>less</em> the 2% buffer (3,233.10 &times;
0.98 = 3,168.44). Our stop rested <b>at</b> 3,233.10, the structural level with no buffer, which is the
rule as written since close-based stops were disarmed on 6 November. <strong>On today&rsquo;s evidence he
is right and this was a shakeout:</strong> our own fills bottomed at <b>3,221.1</b> and the stock was back
at <b>&#8377;3,249</b> by 11:32, above its previous close. A 3,169 stop would have needed another 1.6%
below our fills to trigger. <em>The exact intraday low could not be verified &mdash; every quote source
refused or timed out &mdash; so this is an inference from our own fills, not a confirmed low.</em>
<strong>The rule has NOT been changed on the strength of one name over two days.</strong> The proposal is
to measure <code>structural &times; 0.98</code> against <code>structural</code> across the whole closed
book, count how many exits flip and what it does to total R, and ship the buffer only if it wins.</p>

<h3 class="sub" id="pre-gates">The two gates</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l">Breadth vs its prior-5 mean</td><td class="l">65.79% against 69.65%, on 877 names</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l">Our computed status</td><td class="l">DOWNTREND &mdash; 7 distribution days on smallcap, day 25 of a rally attempt on the Nifty</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l">MarketSmith&rsquo;s status</td><td class="l">CONFIRMED_UPTREND, 2 distribution days</td><td class="l pass"><span>open</span></td></tr>
<tr><td class="l">Nifty vs its 20MA</td><td class="l">+6.08%, against +5.91% on Monday</td><td class="l"><span>more extended</span></td></tr>
</tbody></table></div>
<p class="note">The service and MarketSmith have now disagreed <strong>five sessions running</strong>, and
agree on only <strong>18 of 42 recorded days (43%)</strong>. That is not a tie-break to be settled by
preference. The section below is what the disagreement is actually made of.</p>

<h3 class="sub" id="pre-indices">Why the index and the market disagree &mdash; all 17 indices, counted</h3>
<p class="sub">Distribution days and status per index, computed tonight. This is the same fact MarketSmith
writes as &ldquo;few leaders, one flying index&rdquo;, measured instead of asserted.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>dist. days</th><th class="l">status</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>NIFTY</b></td><td class="pass">0</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l">day 25 of a rally attempt</td></tr>
<tr><td class="l"><b>SMALLCAP</b></td><td class="bad">7</td><td class="l fail"><span>RALLY ATTEMPT</span></td><td class="l"><b>the only broad index not confirmed &mdash; and where every one of our setups lives</b></td></tr>
<tr><td class="l">MIDCAP</td><td>2</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l">day 17</td></tr>
<tr><td class="l">NEXT 50</td><td>1</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l">follow-through 2 Nov</td></tr>
<tr><td class="l">IT</td><td class="bad">8</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l">eight distribution days inside a confirmed uptrend &mdash; follow-through 16 Oct</td></tr>
<tr><td class="l">METAL</td><td>3</td><td class="l warn"><span>UNDER PRESSURE</span></td><td class="l">the only sector downgraded</td></tr>
<tr><td class="l">ENERGY</td><td>2</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l">&mdash;</td></tr>
<tr><td class="l">AUTO &middot; FMCG &middot; MEDIA &middot; PHARMA &middot; REALTY &middot; HEALTHCARE</td><td>1</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l">six sectors, one distribution day each</td></tr>
<tr><td class="l">BANK &middot; FIN SERVICES &middot; PSU BANK &middot; CONSUMER DURABLES</td><td class="pass">0</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l">clean; follow-throughs 5 Nov, 3 Nov, 29 Oct</td></tr>
</tbody></table></div>
<p class="note"><strong>The Nifty has zero distribution days. Smallcap has seven.</strong> Both readings are
correct and they describe different markets. MarketSmith grades the index, so it sees a confirmed uptrend;
our status grades the breadth of the thing we actually buy, so it sees a downtrend. <strong>Banks and
financials are clean and carrying the index; smallcap is being distributed underneath it.</strong> Every
name in the table further down is a smallcap. That is the whole disagreement, and on this evidence the
gate is reading the right market.</p>

<h3 class="sub" id="pre-today">What Tuesday did</h3>
<div class="scroll"><table><thead><tr><th class="l">name</th><th class="l">what happened</th><th class="l">where it ended</th></tr></thead><tbody>
<tr><td class="l"><b>GLAND</b></td><td class="l">The 3,268.50 stop in t-ramprasad fired at 14:50 &mdash; 25 shares at an average of <b>3,268.06</b> against a 3,385.00 entry. t-default and akul, stopped thirty-five rupees lower at 3,233.10, did not fire.</td><td class="l fail"><span>&minus;&#8377;2,923.60 realised, &#8377;11.60 of slippage</span></td></tr>
<tr><td class="l"><b>GLAND</b> &amp; <b>KRISHANA</b></td><td class="l">Both <b>skipped by tonight&rsquo;s scan entirely</b> &mdash; &ldquo;no base to hang a stop from&rdquo;. The two names carrying the damage are the two with no base left.</td><td class="l fail"><span>&minus;4.23% and &minus;4.36% held</span></td></tr>
<tr><td class="l">t-ramprasad</td><td class="l">Two hand-sells by the account holder &mdash; ITC 100 @ 294.55 and TATAPOWER 270 @ 343.35. Not ours; recorded, not acted on.</td><td class="l"><span>cash &#8377;1,87,619</span></td></tr>
<tr><td class="l">t-default</td><td class="l">Nothing of ours fired. Book closed at &#8377;59,99,612.68 against &#8377;59,34,970.28 invested.</td><td class="l pass"><span>+&#8377;64,642 total, &minus;&#8377;5,207 on the day</span></td></tr>
<tr><td class="l">LIQUIDCASE</td><td class="l">&#8377;1,87,765 of idle cash queued into parking as an AMO at his instruction &mdash; 1,598 units at a 117.50 limit.</td><td class="l warn"><span>competes with the resting ATOs at the open</span></td></tr>
</tbody></table></div>
<p class="note"><strong>GLAND is the three-stops problem turning into money.</strong> One name, three
accounts, three levels &mdash; 3,233.10, 3,268.50, and a scan that said 3,307.20 on Monday night. The
middle one fired and the other two are fifteen rupees away. <strong>It needs one number.</strong></p>

<h3 class="sub" id="pre-scan">The scan &mdash; 24 actionable, none of them placeable</h3>
<p>Run by hand tonight against Tuesday&rsquo;s closes. <strong>SWING run 466: 614 candidates, 24
actionable, six of them a clean 8/8.</strong> Every other scanner returned <strong>zero</strong> &mdash;
WEEKLY 467 (574 candidates), ETF 468 (20), ETF_WEEKLY 469 (21) and REVERSAL 471 (397). STRIKE 470 returns
the identical 24 and is not a traded strategy.</p>
<p class="sub">That the weekly book is empty for a second night while the daily list stays full is the same
tell as Monday: one- and two-day breakouts with no sustained leadership underneath them.</p>
<p class="sub">Distance from Tuesday&rsquo;s close to the trigger. Nothing fires unless the name travels this far; green is inside 1.5%, amber is 3.5% or more. <strong>With both gates shut none of it may be bought &mdash; this is what is being refused, drawn.</strong></p>
<svg viewBox="0 0 470 342" width="100%" style="max-width:640px" role="img" aria-label="How far each actionable setup sits below its trigger, Tuesday 17 November close"><text x="0" y="9" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">PVRINOX</text><rect x="92" y="1" width="68.3" height="9" rx="2" fill="var(--green)"/><text x="166.3" y="9" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.0%</text><text x="0" y="23" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">ISFT</text><rect x="92" y="15" width="68.3" height="9" rx="2" fill="var(--green)"/><text x="166.3" y="23" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.0%</text><text x="0" y="37" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">TFCILTD</text><rect x="92" y="29" width="75.1" height="9" rx="2" fill="var(--green)"/><text x="173.1" y="37" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.1%</text><text x="0" y="51" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">KARURVYSYA</text><rect x="92" y="43" width="88.8" height="9" rx="2" fill="var(--green)"/><text x="186.8" y="51" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.3%</text><text x="0" y="65" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">GCSL</text><rect x="92" y="57" width="102.4" height="9" rx="2" fill="var(--green)"/><text x="200.4" y="65" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.5%</text><text x="0" y="79" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">MCX</text><rect x="92" y="71" width="136.6" height="9" rx="2" fill="var(--series-1)"/><text x="234.6" y="79" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.0%</text><text x="0" y="93" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">LENSKART</text><rect x="92" y="85" width="143.4" height="9" rx="2" fill="var(--series-1)"/><text x="241.4" y="93" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.1%</text><text x="0" y="107" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">GRAPHITE</text><rect x="92" y="99" width="143.4" height="9" rx="2" fill="var(--series-1)"/><text x="241.4" y="107" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.1%</text><text x="0" y="121" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">TIMEX</text><rect x="92" y="113" width="163.9" height="9" rx="2" fill="var(--series-1)"/><text x="261.9" y="121" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.4%</text><text x="0" y="135" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">LOTUSDEV</text><rect x="92" y="127" width="170.8" height="9" rx="2" fill="var(--series-1)"/><text x="268.8" y="135" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.5%</text><text x="0" y="149" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SHYAMMETL</text><rect x="92" y="141" width="184.4" height="9" rx="2" fill="var(--series-1)"/><text x="282.4" y="149" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.7%</text><text x="0" y="163" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SAMBHV</text><rect x="92" y="155" width="184.4" height="9" rx="2" fill="var(--series-1)"/><text x="282.4" y="163" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.7%</text><text x="0" y="177" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">LTTS</text><rect x="92" y="169" width="198.1" height="9" rx="2" fill="var(--series-1)"/><text x="296.1" y="177" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.9%</text><text x="0" y="191" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">PTCIL</text><rect x="92" y="183" width="211.7" height="9" rx="2" fill="var(--series-1)"/><text x="309.7" y="191" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.1%</text><text x="0" y="205" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">PAYTM</text><rect x="92" y="197" width="218.6" height="9" rx="2" fill="var(--series-1)"/><text x="316.6" y="205" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.2%</text><text x="0" y="219" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SHUKRAPHAR</text><rect x="92" y="211" width="225.4" height="9" rx="2" fill="var(--series-1)"/><text x="323.4" y="219" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.3%</text><text x="0" y="233" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">UTTAMSUGAR</text><rect x="92" y="225" width="225.4" height="9" rx="2" fill="var(--series-1)"/><text x="323.4" y="233" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.3%</text><text x="0" y="247" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">BMWVENTLTD</text><rect x="92" y="239" width="239.0" height="9" rx="2" fill="var(--amber)"/><text x="337.0" y="247" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.5%</text><text x="0" y="261" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SBC</text><rect x="92" y="253" width="239.0" height="9" rx="2" fill="var(--amber)"/><text x="337.0" y="261" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.5%</text><text x="0" y="275" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">DIVISLAB</text><rect x="92" y="267" width="252.7" height="9" rx="2" fill="var(--amber)"/><text x="350.7" y="275" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.7%</text><text x="0" y="289" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">TAMBOLIIN</text><rect x="92" y="281" width="266.4" height="9" rx="2" fill="var(--amber)"/><text x="364.4" y="289" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.9%</text><text x="0" y="303" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SONACOMS</text><rect x="92" y="295" width="280.0" height="9" rx="2" fill="var(--amber)"/><text x="378.0" y="303" fill="var(--muted)" font-size="9" font-family="var(--mono)">+4.1%</text><text x="0" y="317" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">GLOBAL</text><rect x="92" y="309" width="293.7" height="9" rx="2" fill="var(--amber)"/><text x="391.7" y="317" fill="var(--muted)" font-size="9" font-family="var(--mono)">+4.3%</text><text x="0" y="331" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">RATNAVEER</text><rect x="92" y="323" width="314.2" height="9" rx="2" fill="var(--amber)"/><text x="412.2" y="331" fill="var(--muted)" font-size="9" font-family="var(--mono)">+4.6%</text></svg>

<p class="note"><strong>This table and the report&rsquo;s own TIS table below it are not the same
list, and neither is wrong.</strong> This one is the scanner&rsquo;s twenty-four <em>actionable</em> names.
The report&rsquo;s table ranks by what it would deploy and prints twenty-five, which includes four the scan
refused &mdash; SHIVAUM, NITINSPIN, CENTUM and CPPLUS &mdash; and leaves out three it passed: GLOBAL,
GRAPHITE and PTCIL. <strong>Read the gates column, not the row count.</strong> Note also that six names
score 8/8 here while the report marks four of them &ldquo;blocked by G5&rdquo;: <b>G5 is the sector
rotation note, which records where money is going and refuses nothing.</b> On the scanner&rsquo;s own
verdict the six clean 8/8s are TFCILTD, MCX, RATNAVEER, SONACOMS, DIVISLAB and LOTUSDEV.</p>
<p class="note">Per-name price charts for all of these are in <a href="2026-11-17.html">Tuesday&rsquo;s
report</a>, alongside the sector pass, RRG quadrant, industry rank and volume columns this table leaves out.</p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>gates</th><th>RS</th><th>chop</th><th>entry</th><th>SL</th><th>stop%</th><th>to entry</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>SHUKRAPHAR</b></td><td>7/8</td><td>98</td><td>81%</td><td>84.97</td><td>81.06</td><td>4.6%</td><td>+3.3%</td><td class="l">held &middot; sector LEADING</td></tr>
<tr><td class="l"><b>RATNAVEER</b></td><td class="pass">8/8</td><td>97</td><td>86%</td><td>375.95</td><td>356.50</td><td>5.2%</td><td>+4.6%</td><td class="l">resting, all three</td></tr>
<tr><td class="l"><b>TFCILTD</b></td><td class="pass">8/8</td><td>97</td><td>85%</td><td>168.01</td><td>160.76</td><td>4.3%</td><td>+1.1%</td><td class="l">resting at 172.34 &mdash; <b>above tonight&rsquo;s entry</b></td></tr>
<tr><td class="l"><b>SBC</b></td><td>7/8</td><td>97</td><td>75%</td><td>71.43</td><td>67.80</td><td>5.1%</td><td>+3.5%</td><td class="l">held, all three</td></tr>
<tr><td class="l"><b>TAMBOLIIN</b></td><td>7/8</td><td>95</td><td>81%</td><td>338.48</td><td>320.00</td><td>5.5%</td><td>+3.9%</td><td class="l">7.8% ADR &mdash; wild</td></tr>
<tr><td class="l"><b>GCSL</b></td><td>7/8</td><td>94</td><td>87%</td><td>841.63</td><td>816.60</td><td>3.0%</td><td>+1.5%</td><td class="l">held &middot; sector LEADING</td></tr>
<tr><td class="l"><b>TIMEX</b></td><td>7/8</td><td>94</td><td>75%</td><td>756.46</td><td>715.55</td><td>5.4%</td><td>+2.4%</td><td class="l">new &middot; sector LEADING</td></tr>
<tr><td class="l"><b>GLOBAL</b></td><td>7/8</td><td>93</td><td>74%</td><td>151.39</td><td>143.00</td><td>5.5%</td><td>+4.3%</td><td class="l">actionable in the scan; no row in the report&rsquo;s table below</td></tr>
<tr><td class="l"><b>SONACOMS</b></td><td class="pass">8/8</td><td>92</td><td>75%</td><td>936.77</td><td>888.20</td><td>5.2%</td><td>+4.1%</td><td class="l">held</td></tr>
<tr><td class="l"><b>LOTUSDEV</b></td><td class="pass">8/8</td><td>91</td><td>71%</td><td>238.48</td><td>225.65</td><td>5.4%</td><td>+2.6%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>DIVISLAB</b></td><td class="pass">8/8</td><td>90</td><td>83%</td><td>11,567.59</td><td>10,954.00</td><td>5.3%</td><td>+3.7%</td><td class="l">new &mdash; a large-cap on this list is unusual</td></tr>
<tr><td class="l"><b>MCX</b></td><td class="pass">8/8</td><td>90</td><td>51%</td><td>3,780.15</td><td>3,586.00</td><td>5.1%</td><td>+2.0%</td><td class="l">held &mdash; chop 51%, low for an 8/8</td></tr>
<tr><td class="l"><b>SAMBHV</b></td><td>7/8</td><td>90</td><td>82%</td><td>168.44</td><td>159.62</td><td>5.2%</td><td>+2.7%</td><td class="l">new</td></tr>
<tr><td class="l"><b>UTTAMSUGAR</b></td><td>7/8</td><td>90</td><td>63%</td><td>377.15</td><td>361.30</td><td>4.2%</td><td>+3.3%</td><td class="l">new</td></tr>
<tr><td class="l"><b>PVRINOX</b></td><td>7/8</td><td>89</td><td>90%</td><td>1,693.38</td><td>1,620.20</td><td>4.3%</td><td>+1.0%</td><td class="l">held &middot; closest to its trigger</td></tr>
<tr><td class="l"><b>ISFT</b></td><td>7/8</td><td>82</td><td>69%</td><td>120.14</td><td>117.00</td><td>2.6%</td><td>+1.0%</td><td class="l">new &mdash; tightest stop on the list</td></tr>
<tr><td class="l"><b>KARURVYSYA</b></td><td>7/8</td><td>77</td><td>71%</td><td>398.65</td><td>378.20</td><td>5.1%</td><td>+1.3%</td><td class="l">new &mdash; a bank, and banks are the clean sector</td></tr>
<tr><td class="l"><b>LENSKART</b></td><td>7/8</td><td>89</td><td>80%</td><td>754.26</td><td>716.30</td><td>5.0%</td><td>+2.1%</td><td class="l">held &middot; MS buy watchlist</td></tr>
<tr><td class="l"><b>GRAPHITE</b></td><td>7/8</td><td>78</td><td>57%</td><td>809.32</td><td>764.15</td><td>5.6%</td><td>+2.1%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>SHYAMMETL</b></td><td>7/8</td><td>87</td><td>65%</td><td>1,356.71</td><td>1,292.90</td><td>4.7%</td><td>+2.7%</td><td class="l">resting at 1,356.01, all three &mdash; analyst meet Wednesday</td></tr>
<tr><td class="l"><b>LTTS</b></td><td>7/8</td><td>79</td><td>59%</td><td>4,328.24</td><td>4,105.00</td><td>5.2%</td><td>+2.9%</td><td class="l">resting at 4,356.09 &mdash; <b>above tonight&rsquo;s entry</b></td></tr>
<tr><td class="l"><b>PTCIL</b></td><td>7/8</td><td>89</td><td>63%</td><td>24,699.30</td><td>23,220.00</td><td>6.0%</td><td>+3.1%</td><td class="l">resting, all three &middot; stop 6.0% breaks the 5% cap</td></tr>
<tr><td class="l"><b>PAYTM</b></td><td>7/8</td><td>89</td><td>75%</td><td>1,963.92</td><td>1,872.20</td><td>4.7%</td><td>+3.2%</td><td class="l">held &middot; <b>MS added it to the model portfolio today at 1,900</b></td></tr>
<tr><td class="l"><b>BMWVENTLTD</b></td><td>7/8</td><td>72</td><td>35%</td><td>66.96</td><td>63.50</td><td>5.2%</td><td>+3.5%</td><td class="l">held &mdash; chop 35%, the least reliable on the list</td></tr>
</tbody></table></div>
<p class="note"><strong>Four resting triggers now sit above the price the scan derives tonight.</strong>
TFCILTD rests at 172.34 against a fresh 168.01, LTTS at 4,356.09 against 4,328.24, RUBICON at 1,777.45
against 1,750.39 and CPPLUS at 4,338.66 against 4,123.23. None is wrong &mdash; each was derived on an
earlier scan &mdash; but all four will buy later and higher than tonight&rsquo;s read says they should. The same drift is what left GLAND on three different stops.</p>
<p class="note"><strong>RUBICON answers a question that has been open three nights.</strong> It is no longer
absent from the scan: <b>7/8, RS 96, EPS +83% QoQ, entry 1,750.39, stop 1,650.50, +3.95% away</b> &mdash; figures from the SWING refusal list, which the report does not print, so there is no RUBICON row in the table below to check them against. It fails
exactly one gate &mdash; <b>G3, the momentum gate</b>, on +5% in 30 days and +20% in 90. That is the gate this
book measured and found admits 4.4% of the population for +0.34 points of return at <b>p = 0.43</b>, with the
sign flipping between periods. <strong>The only thing standing between RUBICON and the actionable list is the
one gate we know buys nothing</strong> &mdash; while MarketSmith names it a leader and carries it on the buy
watchlist, and our own order rests at 1,777.45, above tonight&rsquo;s entry. <b>CPPLUS</b> is refused by the
same gate on the same evidence: RS 96, EPS +304% QoQ, entry 4,123.23 against a resting 4,338.66.</p>

<h3 class="sub" id="pre-news">News on every live name</h3>
<p class="sub">Searched by hand tonight across all held positions and every name within reach of a
trigger. Where nothing was found it says nothing was found.</p>
<div class="scroll"><table><thead><tr><th class="l">name</th><th class="l">what was found</th><th class="l">what it changes</th></tr></thead><tbody>
<tr><td class="l"><b>SHUKRAPHAR</b></td><td class="l">NSE approved a name and symbol change to <b>Shukra Medtech, symbol SHUKRAMED, effective Friday 20 November</b> (approval 16 Nov).</td><td class="l fail"><span>ACTION &mdash; held in all three; the ticker breaks in three sessions</span></td></tr>
<tr><td class="l"><b>GLAND</b></td><td class="l"><b>No disclosed catalyst for the 4.06% fall.</b> No block deal, no MSCI or Nifty change, no USFDA item, no downgrade dated 17 Nov; results were 6 Nov. It fell on ~4.1 lakh shares while the Sensex rose 427 points <em>and Nifty Pharma was up</em>. The likeliest cause is the <b>16 November CDMO de-rating</b> &mdash; Laurus &minus;10% intraday, Sai Life &minus;7.4%, Divi&rsquo;s &minus;4% on a Jefferies CRDMO note &mdash; reaching Gland a day late.</td><td class="l fail"><span>an unexplained distribution day, one session off its high</span></td></tr>
<tr><td class="l"><b>KRISHANA</b></td><td class="l">Closed <b>flat on Tuesday, &minus;0.05% at 243</b>. The earnings call is <b>confirmed for Wednesday 18 Nov at 12:00</b>, intimated 11 Nov. Q2 PAT 77.86 Cr, +134.73%.</td><td class="l warn"><span>the loss is against our cost, not a Tuesday move &mdash; it is sell-the-news after a run off 101.80</span></td></tr>
<tr><td class="l"><b>AARTIPHARM</b></td><td class="l">Promoter and Chairman Emeritus <b>died 15 November</b> and ceases to be a promoter; a holding reclassification should follow. Also sits in the CDMO cohort marked down on the 16th.</td><td class="l warn"><span>held &mdash; expect a SAST filing</span></td></tr>
<tr><td class="l"><b>PAYTM</b></td><td class="l"><b>RBI granted in-principle authorisation</b> to issue prepaid instruments and wallets, 13 Nov. Conditional, not full clearance.</td><td class="l pass"><span>held &middot; and MarketSmith added it at 1,900 today</span></td></tr>
<tr><td class="l"><b>PVRINOX</b></td><td class="l">Two outlook upgrades to Positive &mdash; India Ratings 13 Nov, <b>CRISIL 17 Nov</b>. 52-week high intraday Tuesday.</td><td class="l pass"><span>held &middot; closest name to its trigger</span></td></tr>
<tr><td class="l"><b>ROSSTECH</b></td><td class="l">SAST disclosure 17 Nov: <b>SBI Mutual Fund crossed 5%</b> (5.7503%) through the 299.99 Cr preferential allotment at 1,166.</td><td class="l pass"><span>held</span></td></tr>
<tr><td class="l"><b>ISFT</b></td><td class="l">SAST 17 Nov &mdash; an acquirer group went <b>13.69% to 15.71%</b>. The stock is <b>circuit-prone</b>: upper circuit 9 Nov, 52-week high 13 Nov then a lower-circuit close the same day, and NSE sought a price-movement clarification in September.</td><td class="l warn"><span>second-closest to a trigger, on a 2.6% stop &mdash; a circuit either side makes that stop theoretical</span></td></tr>
<tr><td class="l"><b>TFCILTD</b></td><td class="l"><b>Exchange sought a clarification on volume and price movement, 12 Nov</b>; the company replied it holds no undisclosed information.</td><td class="l warn"><span>resting in all three &mdash; surveillance-adjacent at an all-time high</span></td></tr>
<tr><td class="l"><b>SBC</b></td><td class="l">Nothing in the window. Standing, not new: <b>41.55% of the promoter holding is pledged</b>, up 1.57 points in the September quarter.</td><td class="l warn"><span>held in all three</span></td></tr>
<tr><td class="l"><b>CUPID</b></td><td class="l">All-time high 13 Nov then &minus;4.5% on the 16th; brokers call it profit-booking with no company trigger. Q2 PAT +133%, FY27 guidance raised.</td><td class="l"><span>held</span></td></tr>
<tr><td class="l"><b>SGMART</b></td><td class="l">Six-session run to all-time highs with <b>no announcement behind it</b>.</td><td class="l warn"><span>held &mdash; an unexplained vertical move</span></td></tr>
<tr><td class="l"><b>ISFT</b> &amp; <b>GLOBAL</b></td><td class="l"><b>Both are on ESM Stage 1 and both trade in series BE &mdash; trade-for-trade.</b> Every trade settles by delivery: <b>no intraday, no BTST</b>, and tight price bands. Neither was on any watch list; this was found by pulling NSE&rsquo;s own surveillance file.</td><td class="l fail"><span>ISFT is the second-closest name to a trigger, on a 2.6% stop &mdash; T2T plus circuits makes that stop theoretical</span></td></tr>
<tr><td class="l"><b>TFCILTD</b></td><td class="l">On <b>long-term ASM Stage I since 3 November</b>, series EQ &mdash; nine days <em>before</em> the volume clarification, so the two are separate events and the ASM came first. The exchange query was on <b>volume</b>, not price; the company replied the move is market-driven with nothing undisclosed.</td><td class="l warn"><span>resting in all three &mdash; ASM I is the mild tier, so still placeable, but it is a flag on a name the whole book is sized into</span></td></tr>
<tr><td class="l"><b>CUPID</b>, <b>GCSL</b>, <b>SSWL</b></td><td class="l">All three on <b>long-term ASM Stage I</b>, series EQ.</td><td class="l warn"><span>held in all three accounts</span></td></tr>
<tr><td class="l">TAMBOLIIN</td><td class="l"><b>Clear</b>, against expectation &mdash; its last measure expired in May. A 7.8% daily range on a 299 Cr company is not, by itself, a surveillance flag.</td><td class="l pass"><span>&mdash;</span></td></tr>
<tr><td class="l">SONACOMS &middot; MCX &middot; LENSKART &middot; GCSL &middot; SSWL &middot; BMWVENTLTD &middot; GRAPHITE &middot; DIVISLAB &middot; KARURVYSYA &middot; TIMEX</td><td class="l">Nothing material in the last five sessions. LENSKART&rsquo;s FII holding rose to 18.26% from 12.76% in the September quarter; BMWVENTLTD went ex-dividend 13 Nov.</td><td class="l pass"><span>&mdash;</span></td></tr>
</tbody></table></div>
<p class="note"><strong>Surveillance was pulled in the end, from NSE&rsquo;s own daily indicator file
&mdash; 570 flagged symbols, dated 16 November.</strong> All twenty-four names were checked, and the
seventeen not named above are clear as of that file: GLAND, KRISHANA, SONACOMS, SBC, SHUKRAPHAR,
AARTIPHARM, LENSKART, MCX, PAYTM, PVRINOX, ROSSTECH, SGMART, BMWVENTLTD, RATNAVEER, SHYAMMETL, LTTS and
PTCIL. <strong>Two caveats that matter.</strong> The file is <b>Monday&rsquo;s</b>, so a measure imposed
effective Tuesday would not appear in it. And while the ASM rows are double-sourced, <b>the ESM and
trade-for-trade columns come from that one file</b> &mdash; Trendlyne does not track ESM at all and
reported ISFT as clear, which is true of ASM and would have read as a clean bill. <strong>Confirm ISFT
and GLOBAL on a second source before acting on them.</strong> The 17 November bulk and block tape was
still not published anywhere.</p>
<p class="note"><strong>What Tuesday&rsquo;s index closes say, and it is the same thing this page&rsquo;s
index table says.</strong> Nifty closed <b>25,387.40, +0.38%</b>, the Sensex +427 points, <b>Nifty Bank
at a record high</b> &mdash; while <b>Smallcap 100 fell 0.22%</b> and IT fell 0.90%. Monday was the same
shape: Sensex +512 while smallcaps fell over a point. <strong>Two consecutive sessions of large-caps up
and smallcaps down</strong>, with foreign money going into the benchmarks and our gate reading the
market underneath them.</p>
<p class="note"><strong>Overnight, and it is the real risk on this page.</strong> <b>Nvidia had not
reported at the time of writing</b> &mdash; its quarter lands around 02:50 IST, before our open, with
options implying a move near 8%. <b>It is the first Nvidia report in the company&rsquo;s history without
Jensen Huang</b>, who resigned on 12 November; the CFO hosts the call as interim chief executive. Nvidia
closed Monday at its lowest since July 2025 after a third straight fall. Separately, <strong>the Fed is
hiking, not cutting</strong> &mdash; the December move was priced near certainty &mdash; Brent is about
$92.76 and the dollar index sits at a nineteen-month high. <strong>Any GIFT Nifty level quoted on this
page was read before all of that and carries almost no information about Wednesday.</strong></p>

<h3 class="sub" id="pre-flows">Who is actually buying &mdash; FII and DII</h3>
<p class="sub">Net cash-market flows in &#8377; crore, to Tuesday 17 November.</p>
<div class="scroll"><table><thead><tr><th class="l">day</th><th>FII net</th><th>DII net</th><th>FII buy</th><th>FII sell</th></tr></thead><tbody>
<tr><td class="l"><b>Tue 17 Nov</b></td><td class="pass">+4,195</td><td class="pass"><b>+197</b></td><td>19,931</td><td>15,736</td></tr>
<tr><td class="l">Mon 16 Nov</td><td class="pass">+4,865</td><td class="bad">&minus;3,519</td><td>15,637</td><td>10,772</td></tr>
<tr><td class="l">Fri 13 Nov</td><td class="pass">+5,737</td><td class="bad">&minus;2,254</td><td>18,340</td><td>12,603</td></tr>
<tr><td class="l">Thu 12 Nov</td><td class="pass">+7,831</td><td class="bad">&minus;6,331</td><td>20,273</td><td>12,443</td></tr>
<tr><td class="l">Wed 11 Nov</td><td class="pass">+12,563</td><td class="bad">&minus;8,435</td><td>30,087</td><td>17,524</td></tr>
</tbody></table></div>
<p class="note"><strong>The mechanic broke today.</strong> Yesterday&rsquo;s page said foreign money had
bought every session this week while domestic money sold every session, and that this was what produced a
rising index on falling breadth. <strong>On Tuesday the DIIs turned net buyers &mdash; +&#8377;197 Cr, the
first positive domestic print of the week.</strong> It is a small number and one session, so it is a crack
rather than a turn. But the explanation the last page leaned on no longer describes the tape, and it is
worth saying that plainly rather than repeating it. Breadth did not improve on the same day, which is the
part that does not fit yet.</p>

<h3 class="sub" id="pre-breadth">Breadth, two sessions into the shut gate</h3>
<div class="scroll"><table><thead><tr><th class="l">day</th><th>above their 20MA</th><th>prior-5 mean</th><th class="l">breadth gate</th></tr></thead><tbody>
<tr><td class="l"><b>Tue 17 Nov</b></td><td class="bad">65.79%</td><td>69.65%</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l">Mon 16 Nov</td><td class="bad">65.11%</td><td>69.42%</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l">Fri 13 Nov</td><td>74.94%</td><td>65.42%</td><td class="l pass"><span>open</span></td></tr>
<tr><td class="l">Thu 12 Nov</td><td>75.95%</td><td>62.65%</td><td class="l pass"><span>open</span></td></tr>
<tr><td class="l">Wed 11 Nov</td><td>70.31%</td><td>59.22%</td><td class="l pass"><span>open</span></td></tr>
</tbody></table></div>
<p class="note"><strong>Breadth stopped falling &mdash; it went up, from 65.11% to 65.79% &mdash; and the
gate is still shut.</strong> That is the mean catching up rather than the market deteriorating: the
prior-five average is still climbing, from 69.42% to 69.65%, because it is still dropping last week&rsquo;s
seventies out of the window. The gate opens when breadth crosses back over the mean, and on these two
numbers that needs roughly four more points. It is worth knowing that the gate can now shut on a day the
market improved.</p>

<h3 class="sub" id="pre-funding">Can the book pay for what it has already ordered?</h3>
<div class="scroll"><table><thead><tr><th class="l">account</th><th>free cash</th><th>parking it can sell</th><th>resting orders</th><th class="l">covered?</th></tr></thead><tbody>
<tr><td class="l">t-default</td><td>1,87,863 <span class="muted">&mdash; queued into parking</span></td><td>26,785 units &asymp; 31,32,238</td><td>24,50,238</td><td class="l warn"><span>only by selling parking</span></td></tr>
<tr><td class="l">akul</td><td>18,974</td><td>2,818 units &asymp; 3,29,497</td><td>2,12,072</td><td class="l warn"><span>only by selling parking</span></td></tr>
<tr><td class="l">t-ramprasad</td><td>1,87,619</td><td>&mdash; none</td><td>4,27,130</td><td class="l fail"><span>NO &mdash; short 2,39,511</span></td></tr>
</tbody></table></div>
<p class="note"><strong>t-default&rsquo;s free cash was queued into the parking fund tonight at his
instruction</strong> &mdash; 1,598 LIQUIDCASE at a 117.50 limit, as an after-market order. The tool itself
declined to do it: <code>park_cash</code> reports zero idle cash in all three accounts, because it subtracts
what is already committed to live entry orders, and every account is committed well past its cash. The
expected consequence at the open is that the parking buy takes the cash first, the entry triggers are
refused for funds, and the reactive rule sells parking back to fund them. <strong>t-ramprasad is still the
one that cannot be fixed that way</strong> &mdash; it holds no parking. Its position improved today only
because its owner sold two legacy holdings by hand.</p>

<h3 class="sub" id="pre-diary">The diary</h3>
<div class="scroll"><table><thead><tr><th class="l">when</th><th class="l">event</th><th class="l">why it matters</th></tr></thead><tbody>
<tr><td class="l"><b>Wed 18 Nov, pre-open</b></td><td class="l"><b>Nvidia&rsquo;s quarter</b>, due after Tuesday&rsquo;s US close &mdash; not yet reported when this was written</td><td class="l">It lands near 02:50 IST, before our open, with options implying a move near 8% &mdash; and it is the first Nvidia report without Jensen Huang, who resigned on 12 November. The stock fell 4.1% on Monday to its lowest close since July 2025, and Monday&rsquo;s Nasdaq was &minus;2.49%. IT already carries eight distribution days, the most of any index we track.</td></tr>
<tr><td class="l">Wed 18 Nov, 12:00</td><td class="l">KRISHANA earnings call</td><td class="l">A call, not a results date &mdash; results were filed 14 Nov with PAT up ~135%. But it is held in all three accounts, sitting under its pivot at &minus;4.36%, and the scanner can no longer find a base in it.</td></tr>
<tr><td class="l">Wed 18 Nov</td><td class="l">SHYAMMETL analyst meet</td><td class="l">Resting at 1,356.01 in all three; tonight&rsquo;s entry is 1,356.71.</td></tr>
<tr><td class="l">18&ndash;20 Nov</td><td class="l"><b>Crystal Crop Protection IPO opens</b></td><td class="l">&#8377;259&ndash;272, ~&#8377;455 Cr. <b>AVOID on the case</b> &mdash; but the anchor book filed at 18:55 is better than the premium implied: &#8377;135.96 Cr, 17 investors at the top of the band, 44.28% domestic mutual funds. See the IPO review.</td></tr>
<tr><td class="l">19&ndash;23 Nov</td><td class="l">Mahanadi Coalfields IPO</td><td class="l">&#8377;129&ndash;136, &#8377;8,981 Cr, 100% offer-for-sale by Coal India. <b>SKIP</b> as a trade.</td></tr>
</tbody></table></div>

<h3 class="sub" id="pre-decisions">Waiting on a decision</h3>
<ul>
<li><strong>GLAND needs one stop number, and it is now urgent.</strong> 3,233.10 in t-default and akul,
3,268.50 in t-ramprasad &mdash; which <em>fired today</em> &mdash; and Monday&rsquo;s scan said 3,307.20.
The two surviving positions close 0.47% above their stop. <b>69 and 7 shares are exposed to any gap
down.</b></li>
<li><strong>RUBICON, and the G3 gate behind it.</strong> No longer absent: 7/8, RS 96, EPS +83% QoQ,
refused only by a gate measured at p = 0.43. The same gate refuses CPPLUS at RS 96 and EPS +304%. This is
no longer a question about one stock.</li>
<li><strong>Two resting triggers are above tonight&rsquo;s derived entries</strong> &mdash; TFCILTD 172.34
against 168.01, LTTS 4,356.09 against 4,328.24. Re-rest or leave them to buy higher.</li>
<li><strong>Fund t-ramprasad or stand its orders down.</strong> &#8377;4,27,130 resting against
&#8377;1,87,619 and no parking to sell.</li>
<li><strong><code>evening-scan</code> has still not succeeded since 30 October</strong> &mdash; eighteen
days against a 30-hour budget, last error UNKNOWN. Every scan on this page was run by hand.
<code>build-daily-report-morning</code>, broken three days running, <b>recovered this morning</b> and ran
green at 09:30.</li>
<li><strong><code>show_ipos</code> still cannot read its source</strong> &mdash; the IPO board is rebuilt by
hand again tonight.</li>
</ul>
<p class="note">Built Tuesday 17 November 2026 from the service&rsquo;s records, a live read of all three
brokers, tonight&rsquo;s hand-run scans (SWING 466, WEEKLY 467, ETF 468, ETF_WEEKLY 469, STRIKE 470,
REVERSAL 471), the 17-index distribution-day count, recorded FII/DII flows and NSE filings. Closes are
Tuesday&rsquo;s. Nothing here places an order.</p>
"""


PREMARKET_2026_11_19 = """
<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Thursday opens with <strong>one gate open and the other at its worst reading of the
move</strong>. Our follow-through gate flipped to <strong>CONFIRMED_UPTREND</strong> and now agrees with
MarketSmith for the first time in six sessions &mdash; but it did so on a <strong>follow-through dated 2
November, sixteen days old</strong>. Meanwhile breadth fell to <strong>59.52% against a prior-five mean of
70.35%</strong>, a gap of 10.83 points against Tuesday&rsquo;s 3.86. <strong>Entries remain blocked, on
breadth, and none of tonight&rsquo;s thirty-three actionable names may be placed.</strong></p>
<p class="sub"><strong>Nothing here is an instruction and nothing here was placed.</strong> Closes are
Wednesday 18 November&rsquo;s. All six scanners were run by hand tonight against them &mdash; SWING run 479.</p>
<p class="note"><strong>Read the open gate carefully.</strong> A gate that turns green on a sixteen-day-old
event while the breadth it is meant to confirm collapses is not a buy signal, it is a lag. The two readings
are measuring different things: the follow-through looks backwards at one day in early November, breadth
looks at what 877 names did on Wednesday. <strong>On this evidence the breadth gate is the one carrying
information.</strong></p>

<h3 class="sub" id="pre-corrections">Two things this book got wrong, corrected</h3>
<div class="scroll"><table><thead><tr><th class="l">what was said</th><th class="l">what is true</th></tr></thead><tbody>
<tr><td class="l">The 18th&rsquo;s page said the <b>&ldquo;foreign buying against domestic selling&rdquo; mechanic had BROKEN</b>, because the DIIs printed +&#8377;197 Cr on the 17th &mdash; their first positive session of the week.</td><td class="l fail"><b>It had not broken. I over-read a single session.</b> On the 18th domestic selling resumed harder: <b>DII &minus;&#8377;3,159.90 Cr</b> against <b>FII +&#8377;5,866.78 Cr</b>, with foreign buying unbroken across every session in the table below. One print is not a turn, and it was called one.</td></tr>
<tr><td class="l">Wednesday evening&rsquo;s first scan ran at 16:16 and reported <b>24 actionable</b>.</td><td class="l fail"><b>It was priced off the 17th.</b> The bhavcopy had not been ingested, so a run stamped 18 November carried 17 November prices &mdash; TFCILTD&rsquo;s &ldquo;last&rdquo; read 166.16 when the close was <b>169.69</b>. Caught before publishing, all six re-run, and the real count is <b>33</b>. The tell was twenty-four <em>identical</em> distance-to-trigger figures against the previous page.</td></tr>
</tbody></table></div>
<p class="note"><strong>Three things further down this page are wrong, and all three are machine-built,
not written here.</strong> <b>&ldquo;IPOs &mdash; mainboard&rdquo; says no mainboard issue is open or
upcoming</b> &mdash; false, Mahanadi opens today and Crystal is mid-subscription; that is the broken
<code>show_ipos</code> parser, and the hand-written IPO review lower down is the one to read. <b>&ldquo;How
the market opened&rdquo; carries Wednesday&rsquo;s pre-open</b>, quoted 18 Nov 08:57 with GIFT Nifty at
25,243 &mdash; it cannot carry Thursday&rsquo;s, because this page is written the evening before. And the
<b>breadth history repeats 9 and 10 November identically</b> at 62.60% / 54.22%, which looks like a carried
row rather than two sessions; since that history feeds the prior-five mean the gate is judged against,
<strong>it is on the decisions list below</strong>.</p>
<p class="note">The second one is worth keeping. <strong>A scan stamped with today&rsquo;s date can still be
priced off yesterday</strong>, and the only reliable check is to compare one known name&rsquo;s last price
against that day&rsquo;s close. Had it shipped, TFCILTD would have carried a stop of 160.76 instead of
<b>165.24</b> &mdash; four and a half rupees too low, roughly &#8377;12,000 of extra risk on one name
&mdash; and nine setups would have been missing.</p>

<h3 class="sub" id="pre-gates">The two gates</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l">Breadth vs its prior-5 mean</td><td class="l"><b>59.52% against 70.35%</b> on 877 names &mdash; a 10.83-point gap, against 3.86 on Tuesday</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l">Our computed status</td><td class="l">CONFIRMED_UPTREND &mdash; follow-through on the Nifty at <b>2 November</b>, despite 8 distribution days on smallcap</td><td class="l pass"><span>OPEN</span></td></tr>
<tr><td class="l">MarketSmith&rsquo;s status</td><td class="l">CONFIRMED_UPTREND, 2 distribution days &mdash; <b>agreeing with ours for the first time in six sessions</b></td><td class="l pass"><span>open</span></td></tr>
<tr><td class="l">Nifty vs its 20MA</td><td class="l">+4.92%, down from +6.08% &mdash; the index gave ground on Wednesday</td><td class="l"><span>less extended</span></td></tr>
</tbody></table></div>

<h3 class="sub" id="pre-indices">What deteriorated on Wednesday &mdash; three sectors downgraded</h3>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>dist. days</th><th class="l">status</th><th class="l">change today</th></tr></thead><tbody>
<tr><td class="l"><b>METAL</b></td><td class="bad">6</td><td class="l fail"><span>RALLY ATTEMPT</span></td><td class="l fail">was UNDER PRESSURE on 3 &mdash; <b>downgraded twice in two sessions</b></td></tr>
<tr><td class="l"><b>ENERGY</b></td><td class="bad">4</td><td class="l warn"><span>UNDER PRESSURE</span></td><td class="l warn">was CONFIRMED UPTREND on 2</td></tr>
<tr><td class="l"><b>CONSUMER DURABLES</b></td><td>3</td><td class="l warn"><span>UNDER PRESSURE</span></td><td class="l warn">was CONFIRMED UPTREND on <b>zero</b></td></tr>
<tr><td class="l">NEXT 50</td><td class="bad">4</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l warn">was 1 &mdash; picked up three in a session</td></tr>
<tr><td class="l"><b>SMALLCAP</b></td><td class="bad">8</td><td class="l fail"><span>RALLY ATTEMPT</span></td><td class="l fail">was 7 &mdash; still the only broad index not confirmed</td></tr>
<tr><td class="l">IT</td><td class="bad">8</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l">unchanged &mdash; joint-most distributed with smallcap, both on 8</td></tr>
<tr><td class="l">NIFTY &middot; BANK &middot; PSU BANK</td><td class="pass">0</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l pass">unchanged &mdash; clean</td></tr>
</tbody></table></div>
<p class="note"><strong>This is the part the open follow-through gate does not see.</strong> Three sectors
were downgraded in a single session and the Next 50 took three distribution days. The Nifty, the banks and
the PSU banks remain spotless. <strong>The index is not the market, and the gap between them widened
again on Wednesday.</strong></p>

<h3 class="sub" id="pre-today">What Wednesday did</h3>
<div class="scroll"><table><thead><tr><th class="l">name</th><th class="l">what happened</th><th class="l">result</th></tr></thead><tbody>
<tr><td class="l"><b>GLAND</b></td><td class="l">The 3,233.10 stop fired at 09:15:58 on a weak open. t-default sold 69 at an average of <b>3,221.86</b>, akul 7 at <b>3,224.34</b> &mdash; both about eleven rupees <em>below</em> the stop. It then recovered to &#8377;3,249 by 11:32.</td><td class="l fail"><span>&minus;&#8377;11,739.66 and &minus;&#8377;1,173.62</span></td></tr>
<tr><td class="l"><b>GLAND</b>, all three</td><td class="l">With Ram&rsquo;s 25 stopped on the 17th at &minus;&#8377;2,923.60, the name is closed everywhere. <b>And it is back on tonight&rsquo;s list at 8/8</b>, entry 3,402.69, stop 3,208.70.</td><td class="l fail"><span><b>&minus;&#8377;15,836.88 across the book</b></span></td></tr>
<tr><td class="l"><b>SHYAMMETL</b></td><td class="l">Fired at 09:15:49 and filled in <b>t-ramprasad only</b> &mdash; 38 at 1,359.92, adopted and stopped at 1,292.90. It ran to a high of <b>1,381.9</b>, well through its 1,356.01 trigger, then closed <b>1,317.1</b>. Rejected for funds in the other two.</td><td class="l warn"><span>&minus;&#8377;1,627 unrealised on the close; the 1,305.2 low came within <b>0.9%</b> of the stop</span></td></tr>
<tr><td class="l"><b>SHYAMMETL</b>, the decision</td><td class="l">A genuine breakout that failed inside the hour, on a name failing two gates. The other two legs were re-rested, then <b>cancelled on his call</b>.</td><td class="l"><span>held in Ram only &mdash; the accounts diverge by decision</span></td></tr>
<tr><td class="l">Both rejections</td><td class="l"><b>Phantom.</b> Dead reservations left by the very orders the broker had refused. <code>retire_intents</code> released <b>&#8377;214,250</b> in t-default and <b>&#8377;23,052</b> in akul, and the re-placement went through with <b>no parking sold at all</b>.</td><td class="l pass"><span>a cash problem that was not a cash problem</span></td></tr>
<tr><td class="l">Parking</td><td class="l">Free cash parked across all three at 116.98 &mdash; 3,380, 342 and <b>1,794</b> units.</td><td class="l pass"><span>&#8377;645,262 &middot; <b>t-ramprasad&rsquo;s first parking ever</b></span></td></tr>
</tbody></table></div>
<p class="note"><strong>t-ramprasad holding parking is a structural change, not a trade.</strong> Every page
until now has said that account &ldquo;holds no parking and is never swept&rdquo;, which meant a rejected
entry there could only be funded by selling a legacy holding by hand. It now has &#8377;2.1L of sellable
parking, so the reactive rule works in <strong>all three accounts</strong> for the first time.</p>
<p class="note"><strong>The stop that fired, and the question it raises.</strong> He observed that
GLAND&rsquo;s stop should have been <b>3,169</b> &mdash; the structural level less a 2% buffer
(3,233.10 &times; 0.98 = 3,168.44, which is where his figure comes from). Wednesday argues he is right: our fills bottomed at <b>3,221.1</b> and the stock was
back above its previous close within two hours, so a 3,169 stop would not have been touched. <em>The exact
intraday low could not be verified &mdash; every quote source refused &mdash; so that is an inference from
our own fills.</em> <strong>But LAURUSLABS argues the other way.</strong> Its stop was 2,252.40, a 2%
buffer puts it at 2,207.35, and the 16 November low was <b>2,190.0</b> &mdash; the buffered stop is hit
anyway, at a worse price &mdash; yet it closed 2,338.00 on the 17th, 3.8% above where we sold.
<strong>One for, one against, from the only two stop-outs available to look at.</strong> The rule has not
been changed. The proposal is to measure <code>structural &times; 0.98</code> against
<code>structural</code> across the whole closed book and ship the buffer only if it wins.</p>

<h3 class="sub" id="pre-scan">The scan &mdash; 33 actionable, none of them placeable</h3>
<p>Run by hand tonight against Wednesday&rsquo;s closes. <strong>SWING run 479: 634 candidates, 33
actionable, eleven of them a clean 8/8.</strong> Every other scanner returned <strong>zero</strong> &mdash;
WEEKLY 480 (587 candidates), ETF 481 (22), ETF_WEEKLY 482 (21) and REVERSAL 484 (325). STRIKE 483 returns
the identical 33 and is not a traded strategy.</p>
<p class="sub">Distance from Wednesday&rsquo;s close to the trigger, for the twenty-five whose stops sit inside the 6% band. Green is 1.5% or less, amber is 3.5% or more. <strong>With breadth shut none of it may be bought.</strong></p>
<svg viewBox="0 0 470 356" width="100%" style="max-width:640px" role="img" aria-label="How far each actionable setup sits below its trigger, Wednesday 18 November close"><text x="0" y="9" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">TFCILTD</text><rect x="96" y="1" width="23.6" height="9" rx="2" fill="var(--green)"/><text x="125.6" y="9" fill="var(--muted)" font-size="9" font-family="var(--mono)">+0.4%</text><text x="0" y="23" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">GCSL</text><rect x="96" y="15" width="41.3" height="9" rx="2" fill="var(--green)"/><text x="143.3" y="23" fill="var(--muted)" font-size="9" font-family="var(--mono)">+0.7%</text><text x="0" y="37" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">ACUTAAS</text><rect x="96" y="29" width="53.1" height="9" rx="2" fill="var(--green)"/><text x="155.1" y="37" fill="var(--muted)" font-size="9" font-family="var(--mono)">+0.9%</text><text x="0" y="51" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">ISFT</text><rect x="96" y="43" width="76.7" height="9" rx="2" fill="var(--green)"/><text x="178.7" y="51" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.3%</text><text x="0" y="65" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">NINSYS</text><rect x="96" y="57" width="88.5" height="9" rx="2" fill="var(--green)"/><text x="190.5" y="65" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.5%</text><text x="0" y="79" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">RATNAVEER</text><rect x="96" y="71" width="100.3" height="9" rx="2" fill="var(--series-1)"/><text x="202.3" y="79" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.7%</text><text x="0" y="93" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SAILIFE</text><rect x="96" y="85" width="112.1" height="9" rx="2" fill="var(--series-1)"/><text x="214.1" y="93" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.9%</text><text x="0" y="107" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SHADOWFAX</text><rect x="96" y="99" width="118.0" height="9" rx="2" fill="var(--series-1)"/><text x="220.0" y="107" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.0%</text><text x="0" y="121" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SHIVAUM</text><rect x="96" y="113" width="123.9" height="9" rx="2" fill="var(--series-1)"/><text x="225.9" y="121" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.1%</text><text x="0" y="135" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">KABRAEXTRU</text><rect x="96" y="127" width="135.7" height="9" rx="2" fill="var(--series-1)"/><text x="237.7" y="135" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.3%</text><text x="0" y="149" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">UNITEDPOLY</text><rect x="96" y="141" width="147.5" height="9" rx="2" fill="var(--series-1)"/><text x="249.5" y="149" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.5%</text><text x="0" y="163" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">CUPID</text><rect x="96" y="155" width="153.4" height="9" rx="2" fill="var(--series-1)"/><text x="255.4" y="163" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.6%</text><text x="0" y="177" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">RUBICON</text><rect x="96" y="169" width="188.8" height="9" rx="2" fill="var(--series-1)"/><text x="290.8" y="177" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.2%</text><text x="0" y="191" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">ROSSTECH</text><rect x="96" y="183" width="194.7" height="9" rx="2" fill="var(--series-1)"/><text x="296.7" y="191" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.3%</text><text x="0" y="205" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">MBAPL</text><rect x="96" y="197" width="200.6" height="9" rx="2" fill="var(--series-1)"/><text x="302.6" y="205" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.4%</text><text x="0" y="219" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SHUKRAPHAR</text><rect x="96" y="211" width="200.6" height="9" rx="2" fill="var(--series-1)"/><text x="302.6" y="219" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.4%</text><text x="0" y="233" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">DIACABS</text><rect x="96" y="225" width="206.5" height="9" rx="2" fill="var(--amber)"/><text x="308.5" y="233" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.5%</text><text x="0" y="247" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">KRISHANA</text><rect x="96" y="239" width="206.5" height="9" rx="2" fill="var(--amber)"/><text x="308.5" y="247" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.5%</text><text x="0" y="261" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">WHEELS</text><rect x="96" y="253" width="212.4" height="9" rx="2" fill="var(--amber)"/><text x="314.4" y="261" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.6%</text><text x="0" y="275" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">PAYTM</text><rect x="96" y="267" width="230.1" height="9" rx="2" fill="var(--amber)"/><text x="332.1" y="275" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.9%</text><text x="0" y="289" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">ALGOQUANT</text><rect x="96" y="281" width="241.9" height="9" rx="2" fill="var(--amber)"/><text x="343.9" y="289" fill="var(--muted)" font-size="9" font-family="var(--mono)">+4.1%</text><text x="0" y="303" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">MCX</text><rect x="96" y="295" width="265.5" height="9" rx="2" fill="var(--amber)"/><text x="367.5" y="303" fill="var(--muted)" font-size="9" font-family="var(--mono)">+4.5%</text><text x="0" y="317" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">DIVISLAB</text><rect x="96" y="309" width="277.3" height="9" rx="2" fill="var(--amber)"/><text x="379.3" y="317" fill="var(--muted)" font-size="9" font-family="var(--mono)">+4.7%</text><text x="0" y="331" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">GLAND</text><rect x="96" y="323" width="312.7" height="9" rx="2" fill="var(--amber)"/><text x="414.7" y="331" fill="var(--muted)" font-size="9" font-family="var(--mono)">+5.3%</text><text x="0" y="345" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">SONACOMS</text><rect x="96" y="337" width="318.6" height="9" rx="2" fill="var(--amber)"/><text x="420.6" y="345" fill="var(--muted)" font-size="9" font-family="var(--mono)">+5.4%</text></svg>


<p class="note">Per-name price charts for all of these are in <a href="2026-11-18.html">Wednesday&rsquo;s
report</a>, with the sector pass, RRG quadrant and volume columns this table leaves out.</p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>gates</th><th>RS</th><th>A/D</th><th>chop</th><th>entry</th><th>SL</th><th>stop%</th><th>to entry</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>TFCILTD</b></td><td class="pass">8/8</td><td>97</td><td>A+</td><td>85%</td><td>170.39</td><td>165.24</td><td>3.0%</td><td class="pass"><b>+0.4%</b></td><td class="l">resting at 172.34 &mdash; <b>above</b> tonight&rsquo;s entry &middot; on long-term ASM I since 3 Nov</td></tr>
<tr><td class="l"><b>GCSL</b></td><td>7/8</td><td>94</td><td>A</td><td>87%</td><td>844.49</td><td>825.00</td><td>2.3%</td><td class="pass"><b>+0.7%</b></td><td class="l">held, all three &middot; on long-term ASM I</td></tr>
<tr><td class="l"><b>ACUTAAS</b></td><td>7/8</td><td>94</td><td>A&minus;</td><td>56%</td><td>4,025.64</td><td>3,882.10</td><td>3.6%</td><td class="pass">+0.9%</td><td class="l">new &middot; <b>on MarketSmith&rsquo;s buy watchlist</b></td></tr>
<tr><td class="l"><b>ISFT</b></td><td>7/8</td><td>82</td><td>B</td><td>69%</td><td>120.44</td><td>117.00</td><td>2.9%</td><td class="pass">+1.3%</td><td class="l"><b>ESM Stage 1, series BE &mdash; trade-for-trade</b>, so a 2.9% stop is theoretical</td></tr>
<tr><td class="l"><b>NINSYS</b></td><td>7/8</td><td>96</td><td>A+</td><td>51%</td><td>941.88</td><td>901.75</td><td>4.3%</td><td class="pass">+1.5%</td><td class="l">new</td></tr>
<tr><td class="l"><b>RATNAVEER</b></td><td class="pass">8/8</td><td>97</td><td>A+</td><td>86%</td><td>376.70</td><td>356.50</td><td>5.4%</td><td>+1.7%</td><td class="l">resting, all three</td></tr>
<tr><td class="l"><b>SAILIFE</b></td><td>7/8</td><td>91</td><td>B&minus;</td><td>79%</td><td>1,822.84</td><td>1,738.00</td><td>4.7%</td><td>+1.9%</td><td class="l">new &mdash; a CDMO name, the group marked down on the 16th</td></tr>
<tr><td class="l"><b>SHADOWFAX</b></td><td class="pass">8/8</td><td>96</td><td>B+</td><td>66%</td><td>304.61</td><td>288.15</td><td>5.4%</td><td>+2.0%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>SHIVAUM</b></td><td class="pass">8/8</td><td>92</td><td>B&minus;</td><td>83%</td><td>567.13</td><td>550.00</td><td>3.0%</td><td>+2.1%</td><td class="l">was refused on G3 last night; now a clean 8/8</td></tr>
<tr><td class="l"><b>KABRAEXTRU</b></td><td>7/8</td><td>98</td><td>A+</td><td>83%</td><td>746.49</td><td>715.75</td><td>4.1%</td><td>+2.3%</td><td class="l">new &mdash; RS 98, the second highest on the board</td></tr>
<tr><td class="l"><b>UNITEDPOLY</b></td><td>7/8</td><td>93</td><td>A</td><td>67%</td><td>54.11</td><td>51.63</td><td>4.6%</td><td>+2.5%</td><td class="l">new &mdash; 8.4% ADR, the widest here</td></tr>
<tr><td class="l"><b>CUPID</b></td><td class="pass">8/8</td><td><b>99</b></td><td>A+</td><td>77%</td><td>372.54</td><td>351.85</td><td>5.6%</td><td>+2.6%</td><td class="l">held, all three &middot; <b>highest RS on the board</b> &middot; on long-term ASM I</td></tr>
<tr><td class="l"><b>RUBICON</b></td><td>7/8</td><td>96</td><td>B</td><td>71%</td><td>1,710.81</td><td>1,640.00</td><td>4.1%</td><td>+3.2%</td><td class="l">resting at 1,777.45 &mdash; <b>above</b> tonight&rsquo;s entry &middot; on MS&rsquo;s watchlist a fourth night</td></tr>
<tr><td class="l"><b>ROSSTECH</b></td><td>7/8</td><td>95</td><td>A+</td><td>65%</td><td>1,582.26</td><td>1,514.90</td><td>4.3%</td><td>+3.3%</td><td class="l">held, all three</td></tr>
<tr><td class="l"><b>MBAPL</b></td><td>7/8</td><td>94</td><td>A&minus;</td><td>59%</td><td>199.40</td><td>192.40</td><td>3.5%</td><td>+3.4%</td><td class="l">new</td></tr>
<tr><td class="l"><b>SHUKRAPHAR</b></td><td>7/8</td><td>98</td><td>A+</td><td>82%</td><td>84.97</td><td>81.06</td><td>4.6%</td><td>+3.4%</td><td class="l">held &mdash; <b>becomes SHUKRAMED on Friday 20 Nov</b></td></tr>
<tr><td class="l"><b>DIACABS</b></td><td class="pass">8/8</td><td>97</td><td>A</td><td>71%</td><td>375.80</td><td>355.85</td><td>5.3%</td><td>+3.5%</td><td class="l">new</td></tr>
<tr><td class="l"><b>KRISHANA</b></td><td class="pass">8/8</td><td>96</td><td>A+</td><td>67%</td><td>250.25</td><td>240.27</td><td>4.0%</td><td>+3.5%</td><td class="l">held, all three &mdash; <b>it has re-formed a base</b>, having been skipped entirely last night</td></tr>
<tr><td class="l"><b>WHEELS</b></td><td>7/8</td><td>96</td><td>B+</td><td>58%</td><td>2,377.75</td><td>2,272.00</td><td>4.4%</td><td>+3.6%</td><td class="l">new</td></tr>
<tr><td class="l"><b>PAYTM</b></td><td>7/8</td><td>89</td><td>B+</td><td>76%</td><td>1,963.92</td><td>1,872.20</td><td>4.7%</td><td>+3.9%</td><td class="l">held &middot; MarketSmith added it to the model portfolio at 1,900</td></tr>
<tr><td class="l"><b>ALGOQUANT</b></td><td>7/8</td><td>83</td><td>B</td><td>70%</td><td>87.56</td><td>83.64</td><td>4.5%</td><td>+4.1%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>MCX</b></td><td class="pass">8/8</td><td>90</td><td>B+</td><td>51%</td><td>3,781.55</td><td>3,586.00</td><td>5.2%</td><td>+4.5%</td><td class="l">held in two, resting 7 in Ram &middot; chop 51% is the weakest 8/8 here</td></tr>
<tr><td class="l"><b>DIVISLAB</b></td><td class="pass">8/8</td><td>90</td><td>A</td><td>83%</td><td>11,567.59</td><td>10,954.00</td><td>5.3%</td><td>+4.7%</td><td class="l">resting, all three</td></tr>
<tr><td class="l"><b>GLAND</b></td><td class="pass">8/8</td><td>92</td><td>B+</td><td>83%</td><td>3,402.69</td><td>3,208.70</td><td>5.7%</td><td>+5.3%</td><td class="l"><b>stopped out on Wednesday morning at 3,221.86 &mdash; and back on the list that same evening</b></td></tr>
<tr><td class="l"><b>SONACOMS</b></td><td class="pass">8/8</td><td>92</td><td>A</td><td>75%</td><td>936.77</td><td>882.55</td><td>5.8%</td><td>+5.4%</td><td class="l">held, all three</td></tr>
</tbody></table></div>
<p class="note"><strong>Where the rest went, corrected.</strong> This table lists the twenty-five SWING
names whose stops sit inside the 6% band. The rows further down the report carrying stops of <b>13.6% to
18.6%</b> &mdash; KINGFA, CHENNPETRO, MARKSANS, IRISDOREME, SYRMA and a second RUBICON &mdash; are
<b>WEEKLY rows, not SWING ones</b>, and the WEEKLY scan returned <b>zero</b> actionable: every one of them
is blocked on G4, the stop-width gate. <strong>So the second RUBICON at 1,777.90 is a different scanner
reading the same name on a weekly base, not the data fault an earlier draft of this page called it.</strong>
And note that eight of the twenty-five below carry stops of <b>5.2% to 5.8%</b> &mdash; MCX, DIVISLAB,
DIACABS, RATNAVEER, SHADOWFAX, CUPID, GLAND and SONACOMS. Those are over the 5% cap this book applies to
stocks: actionable to the scanner, but the cap still has to be applied before anything is sized.</p>
<p class="note"><strong>On the gate counts, because the tables disagree.</strong> Eleven names score 8/8
here while the report&rsquo;s own TIS table marks nine of them &ldquo;blocked by G5&rdquo;. <b>G5 is the
sector-rotation note. It records where money is going and refuses nothing</b>, which is why a name can be
8/8 and carry a G5 mark at once. The header figure of &ldquo;66 actionable&rdquo; is SWING&rsquo;s 33 plus
STRIKE&rsquo;s identical 33 counted twice; STRIKE is not a traded strategy, so the number to read is
<b>33</b>.</p>
<p class="note"><strong>GLAND is the uncomfortable one.</strong> It stopped us out on Wednesday morning for
&minus;&#8377;12,913 across two accounts, recovered by lunchtime, and closed the day as a clean 8/8 setup
with a <em>higher</em> entry and a <em>higher</em> stop than the one that just failed. Nothing about that
is a reason to buy it back &mdash; breadth is shut and it would be a fresh position at a worse price
&mdash; but it is the clearest statement the tape has made about how tight the stop was.</p>

<h3 class="sub" id="pre-flows">Who is actually buying &mdash; FII and DII</h3>
<p class="sub">Net cash-market flows in &#8377; crore, to Wednesday 18 November.</p>
<div class="scroll"><table><thead><tr><th class="l">day</th><th>FII net</th><th>DII net</th><th>FII buy</th><th>FII sell</th></tr></thead><tbody>
<tr><td class="l"><b>Wed 18 Nov</b></td><td class="pass">+5,867</td><td class="bad"><b>&minus;3,160</b></td><td>17,913</td><td>12,046</td></tr>
<tr><td class="l">Tue 17 Nov</td><td class="pass">+4,195</td><td class="pass">+197</td><td>19,931</td><td>15,736</td></tr>
<tr><td class="l">Mon 16 Nov</td><td class="pass">+4,865</td><td class="bad">&minus;3,519</td><td>15,637</td><td>10,772</td></tr>
<tr><td class="l">Fri 13 Nov</td><td class="pass">+5,737</td><td class="bad">&minus;2,254</td><td>18,340</td><td>12,603</td></tr>
<tr><td class="l">Thu 12 Nov</td><td class="pass">+7,831</td><td class="bad">&minus;6,331</td><td>20,273</td><td>12,443</td></tr>
</tbody></table></div>
<p class="note"><strong>The 18th&rsquo;s page called the single positive DII print a break in the pattern.
That was wrong and is corrected here.</strong> The 17th&rsquo;s +&#8377;197 Cr was a blip inside an
otherwise unbroken run of domestic selling, and on the 18th it resumed at &minus;&#8377;3,160 Cr while foreign
buying continued, as it has every session shown here. <strong>Foreign money goes into the large, liquid names that
carry the index; domestic institutions sell into it across the broader market &mdash; which is where every
one of tonight&rsquo;s thirty-three setups lives.</strong> That is the mechanism behind an index that
printed nine-month highs on Tuesday, gave ground on Wednesday, and still sits above its 20MA while
breadth reads 59.52%.</p>

<h3 class="sub" id="pre-breadth">Breadth, three sessions into the shut gate</h3>
<div class="scroll"><table><thead><tr><th class="l">day</th><th>above their 20MA</th><th>prior-5 mean</th><th>gap</th><th class="l">breadth gate</th></tr></thead><tbody>
<tr><td class="l"><b>Wed 18 Nov</b></td><td class="bad"><b>59.52%</b></td><td>70.35%</td><td class="bad">&minus;10.83</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l">Tue 17 Nov</td><td class="bad">65.79%</td><td>69.65%</td><td class="bad">&minus;3.86</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l">Mon 16 Nov</td><td class="bad">65.11%</td><td>69.42%</td><td class="bad">&minus;4.31</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l">Fri 13 Nov</td><td>74.94%</td><td>65.42%</td><td class="pass">+9.52</td><td class="l pass"><span>open</span></td></tr>
<tr><td class="l">Thu 12 Nov</td><td>75.95%</td><td>62.65%</td><td class="pass">+13.30</td><td class="l pass"><span>open</span></td></tr>
</tbody></table></div>
<p class="note"><strong>On Tuesday the reading rose and the gate still shut, because the mean rose faster.
On Wednesday both moved the wrong way.</strong> Breadth fell 6.27 points to 59.52% while the mean kept climbing to
70.35%, so the gap widened from 3.86 to 10.83 &mdash; the worst of the move. <strong>Roughly eleven points
now separate the gate from opening</strong>, against four a day ago. On the 13th three-quarters of the
universe was above its own 20-day line; tonight it is three-fifths.</p>

<h3 class="sub" id="pre-funding">Can the book pay for what it has already ordered?</h3>
<div class="scroll"><table><thead><tr><th class="l">account</th><th>held</th><th>free cash</th><th>parking it can sell</th><th>resting orders</th><th class="l">covered?</th></tr></thead><tbody>
<tr><td class="l">t-default</td><td>60,93,041</td><td>14,055</td><td>30,165 units &asymp; 35,28,702</td><td>23,73,533</td><td class="l warn"><span>only by selling parking</span></td></tr>
<tr><td class="l">akul</td><td>3,24,410</td><td>1,434</td><td>3,160 units &asymp; 3,69,657</td><td>2,13,447</td><td class="l warn"><span>only by selling parking</span></td></tr>
<tr><td class="l">t-ramprasad</td><td>4,85,559</td><td>7,523</td><td><b>1,794 units &asymp; 2,09,862</b></td><td>4,52,431</td><td class="l warn"><span>only by selling parking &mdash; <b>possible for the first time</b></span></td></tr>
</tbody></table></div>
<p class="note"><strong>Cash is deliberately thin in all three</strong>, because his instruction on Wednesday was
to park the free cash rather than hold it. The consequence is that anything firing tomorrow will likely be
refused for funds. <strong>That is now a manageable refusal rather than a dead end</strong>: every account
holds parking, Ram included, and Wednesday proved the refusals are usually phantom anyway &mdash; retiring dead
intents freed &#8377;237,302 across two accounts without selling a single unit. <strong>Ram&rsquo;s
&#8377;5L has still not landed.</strong></p>

<h3 class="sub" id="pre-diary">The diary</h3>
<div class="scroll"><table><thead><tr><th class="l">when</th><th class="l">event</th><th class="l">why it matters</th></tr></thead><tbody>

<tr><td class="l">Thu 19 Nov</td><td class="l">Mahanadi Coalfields IPO opens</td><td class="l">&#8377;129&ndash;136, &#8377;8,981 Cr, 100% offer-for-sale by Coal India. <b>SKIP</b> as a trade &mdash; see the IPO review.</td></tr>
<tr><td class="l">Thu 19 Nov</td><td class="l">Crystal Crop Protection, day 2 of 3</td><td class="l">Closes Friday. <b>AVOID on the case</b>, though the anchor book was better than the premium implied.</td></tr>
<tr><td class="l">Thu 19 Nov, 00:30 IST</td><td class="l">US FOMC minutes</td><td class="l">Released 14:00 ET Wednesday, so they land overnight. The December hike is priced near certain and gold is at its lowest since September 2025 on it.</td></tr>
<tr><td class="l"><b>Fri 20 Nov</b></td><td class="l"><b>SHUKRAPHAR becomes SHUKRAMED</b></td><td class="l">NSE approved the name and symbol change on 16 Nov. It is <b>held in all three accounts</b> with a stop resting at 79.25 under the old symbol, and whether that GTT migrates is <b>unverified</b>. This needs checking before Friday, not on it.</td></tr>
</tbody></table></div>

<h3 class="sub" id="pre-decisions">Waiting on a decision</h3>
<ul>
<li>🔴 <strong>The breadth history repeats a row.</strong> 9 and 10 November both read 62.60% against
a 54.22% mean. That series feeds the prior-five mean the gate is measured against, so a duplicated row
moves the number that decides whether anything may be bought. <b>Worth verifying the gate input before
the next session that comes close to opening it.</b></li>
<li>🔴 <strong>The stop buffer.</strong> GLAND says a 2% buffer would have saved today&rsquo;s
&minus;&#8377;12,913; LAURUSLABS says it would have been hit anyway at a worse price. <strong>One for, one
against.</strong> The measurement &mdash; <code>structural &times; 0.98</code> against
<code>structural</code> across the whole closed book, counting how many exits flip and what it does to
total R &mdash; is proposed and not yet run. <b>It needs his yes.</b></li>
<li><strong>SHUKRAPHAR&rsquo;s symbol change on Friday</strong>, with a stop resting under the old ticker
in three accounts.</li>
<li><strong>Two resting triggers sit above tonight&rsquo;s entries</strong> &mdash; TFCILTD at 172.34
against 170.39, RUBICON at 1,777.45 against 1,710.81. Both will buy higher than the scan now says.</li>
<li><strong>Orphan stop records</strong> with no position behind them: ACMESOLAR, LAURUSLABS, and now
GLAND in akul and t-ramprasad. They would be refused at the exchange rather than short anything, so this is
noise &mdash; but clearing it is his call, never a silent cancel.</li>
<li><strong>Fund t-ramprasad or stand its orders down.</strong> &#8377;4,52,431 resting against
&#8377;7,523 and &#8377;2.1L of parking.</li>
<li><strong><code>evening-scan</code> has not succeeded since 30 October</strong> &mdash; 310 hours silent
against a 30-hour budget. Every scan on this page was run by hand.</li>
</ul>
<p class="note">Built Wednesday 18 November 2026 from the service&rsquo;s records, a live read of all three
brokers, tonight&rsquo;s hand-run scans (SWING 479, WEEKLY 480, ETF 481, ETF_WEEKLY 482, STRIKE 483,
REVERSAL 484), the 17-index distribution-day count and recorded FII/DII flows. Closes are
Wednesday&rsquo;s. <strong>The first scan of the evening was priced off the previous session and was
discarded; these are the re-run.</strong> Nothing here places an order.</p>
"""


PREMARKET_2026_11_20 = """
<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Thursday was a strong index day and <strong>it did almost nothing for the gate</strong>.
The Nifty gapped down to 25,104.80, turned, and closed at the day&rsquo;s high &mdash; <strong>+1.14% to
25,514.30</strong>, with Bank Nifty at a record and <strong>Auto +4.40%</strong>. Breadth moved from
59.52% to <strong>60.25%</strong> while its prior-five mean fell from 70.35% to <strong>68.29%</strong>.
<strong>Seven tenths of a point on a one-and-a-fifth percent index day</strong>, which narrows the gap from
10.83 points to <strong>8.04</strong> &mdash; a real repair, and nowhere near enough. Entries remain
blocked, on breadth, and <strong>none of tonight&rsquo;s thirty actionable names may be placed.</strong></p>
<p class="sub"><strong>Nothing here is an instruction and nothing here was placed.</strong> Closes are
Thursday 19 November&rsquo;s. All six scanners were re-run by hand against them once the bhavcopy landed
&mdash; SWING run 491, STRIKE 492, WEEKLY 493, ETF 494, ETF_WEEKLY 495, REVERSAL 498.</p>
<p class="note"><strong>This is the clearest reading of the divergence the book has had.</strong> The
five-session mean is still falling &mdash; 70.35% to 68.29% &mdash; so part of tonight&rsquo;s narrower gap
is the mean coming down to meet a breadth reading that has not recovered. What is news is the
<em>shape</em> of the day: the money went into PSU banks, FMCG, banks and autos &mdash; the heavyweights
&mdash; and the broad market did not come with it. The five-session table below is the whole argument.</p>

<h3 class="sub" id="pre-gates">The two gates</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l">Breadth vs its prior-5 mean</td><td class="l"><b>60.25% against 68.29%</b> on 878 names &mdash; an 8.04-point gap, against 10.83 on Wednesday</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l">Our computed status</td><td class="l">CONFIRMED_UPTREND &mdash; follow-through on the Nifty still dated <b>2 November</b>, now seventeen days old</td><td class="l pass"><span>OPEN</span></td></tr>
<tr><td class="l">MarketSmith&rsquo;s status</td><td class="l">CONFIRMED_UPTREND, <b>2 distribution days</b> &mdash; mail of 19 Nov 17:04, agreeing with ours a second session</td><td class="l pass"><span>open</span></td></tr>
<tr><td class="l">The follow-through date, theirs against ours</td><td class="l">MarketSmith dates the follow-through <b>15 October</b>. Our record says <b>2 November</b>. Same verdict, a different event behind it.</td><td class="l warn"><span>unresolved</span></td></tr>
</tbody></table></div>
<p class="note"><strong>The date disagreement is not cosmetic.</strong> A follow-through is the thing the
gate is counting age from, and theirs is two and a half weeks older than ours. If they are right, the
confirmation this book is trading on is thirty-five days old rather than seventeen. It has now been carried
on this page for several sessions without being settled; it is on the decisions list below.</p>

<h3 class="sub" id="pre-indices">Why a +1.14% day bought back less than a point of breadth</h3>
<p class="sub">Each index&rsquo;s move over the last <strong>five sessions</strong>, to Thursday&rsquo;s
close. The Nifty is up; most of what we actually buy is down.</p>
<svg viewBox="0 0 470 252" width="100%" style="max-width:640px" role="img" aria-label="Five-session move by index to Thursday 19 November"><line x1="281.0" y1="0" x2="281.0" y2="246" stroke="var(--rule,#d8d4cc)" stroke-width="1"/><text x="0" y="17" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">PSU Bank</text><rect x="283.0" y="9" width="182.8" height="9" rx="2" fill="var(--green)"/><text x="469.8" y="17" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+4.89%</text><text x="0" y="31" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">FMCG</text><rect x="283.0" y="23" width="137.5" height="9" rx="2" fill="var(--green)"/><text x="424.5" y="31" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.68%</text><text x="0" y="45" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Bank</text><rect x="283.0" y="37" width="93.8" height="9" rx="2" fill="var(--green)"/><text x="380.8" y="45" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.51%</text><text x="0" y="59" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Media</text><rect x="283.0" y="51" width="51.9" height="9" rx="2" fill="var(--green)"/><text x="338.9" y="59" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.39%</text><text x="0" y="73" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Auto</text><rect x="283.0" y="65" width="49.0" height="9" rx="2" fill="var(--green)"/><text x="336.0" y="73" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.31%</text><text x="0" y="87" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Fin Services</text><rect x="283.0" y="79" width="32.1" height="9" rx="2" fill="var(--series-1)"/><text x="319.1" y="87" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+0.86%</text><text x="0" y="101" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Nifty 50</text><rect x="283.0" y="93" width="31.8" height="9" rx="2" fill="var(--series-1)"/><text x="318.8" y="101" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+0.85%</text><text x="0" y="115" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Healthcare</text><rect x="283.0" y="107" width="8.6" height="9" rx="2" fill="var(--series-1)"/><text x="295.6" y="115" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+0.23%</text><text x="0" y="129" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Energy</text><rect x="283.0" y="121" width="1.5" height="9" rx="2" fill="var(--series-1)"/><text x="288.5" y="129" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+0.04%</text><text x="0" y="143" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Cons Durables</text><rect x="276.4" y="135" width="2.6" height="9" rx="2" fill="var(--amber)"/><text x="272.4" y="143" text-anchor="end" fill="var(--muted)" font-size="9" font-family="var(--mono)">-0.07%</text><text x="0" y="157" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Midcap 150</text><rect x="254.7" y="149" width="24.3" height="9" rx="2" fill="var(--amber)"/><text x="250.7" y="157" text-anchor="end" fill="var(--muted)" font-size="9" font-family="var(--mono)">-0.65%</text><text x="0" y="171" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Next 50</text><rect x="249.1" y="163" width="29.9" height="9" rx="2" fill="var(--amber)"/><text x="245.1" y="171" text-anchor="end" fill="var(--muted)" font-size="9" font-family="var(--mono)">-0.80%</text><text x="0" y="185" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Pharma</text><rect x="239.4" y="177" width="39.6" height="9" rx="2" fill="var(--red,#dc2626)"/><text x="235.4" y="185" text-anchor="end" fill="var(--muted)" font-size="9" font-family="var(--mono)">-1.06%</text><text x="0" y="199" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Realty</text><rect x="234.5" y="191" width="44.5" height="9" rx="2" fill="var(--red,#dc2626)"/><text x="230.5" y="199" text-anchor="end" fill="var(--muted)" font-size="9" font-family="var(--mono)">-1.19%</text><text x="0" y="213" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Smallcap 100</text><rect x="233.8" y="205" width="45.2" height="9" rx="2" fill="var(--red,#dc2626)"/><text x="229.8" y="213" text-anchor="end" fill="var(--muted)" font-size="9" font-family="var(--mono)">-1.21%</text><text x="0" y="227" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Metal</text><rect x="140.7" y="219" width="138.3" height="9" rx="2" fill="var(--red,#dc2626)"/><text x="136.7" y="227" text-anchor="end" fill="var(--muted)" font-size="9" font-family="var(--mono)">-3.70%</text><text x="0" y="241" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">IT</text><rect x="134.4" y="233" width="144.6" height="9" rx="2" fill="var(--red,#dc2626)"/><text x="130.4" y="241" text-anchor="end" fill="var(--muted)" font-size="9" font-family="var(--mono)">-3.87%</text></svg>
<p class="note"><strong>Read the sign changes, not the sizes.</strong> Over the week the Nifty 50 is
<b>+0.85%</b> while <b>Smallcap 100 is &minus;1.21%</b>, <b>Midcap 150 &minus;0.65%</b> and the
<b>Next 50 &minus;0.80%</b>. Metal is <b>&minus;3.70%</b> and IT <b>&minus;3.87%</b>. The index is being
carried by PSU Bank (+4.89%), FMCG (+3.68%) and Bank (+2.51%). <strong>Every one of tonight&rsquo;s thirty
setups lives in the half of the market that is falling.</strong> That is what a 60.25% breadth reading
under a 68.29% mean actually describes, and it is why a single good index session repaired so little of
it: the names that rose were not, in the main, the names below their own 20-day average.</p>

<h3 class="sub" id="pre-regime">Regime, after a day that looked like a repair</h3>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>dist. days</th><th class="l">status</th><th class="l">change on Thursday</th></tr></thead><tbody>
<tr><td class="l"><b>METAL</b></td><td class="bad">6</td><td class="l fail"><span>RALLY ATTEMPT</span></td><td class="l fail">unchanged &mdash; <b>still the worst-rated sector</b>, and &minus;3.70% on the week despite +0.63% today</td></tr>
<tr><td class="l"><b>ENERGY</b></td><td class="bad">4</td><td class="l warn"><span>UNDER PRESSURE</span></td><td class="l warn">unchanged, on a +1.15% day</td></tr>
<tr><td class="l"><b>CONSUMER DURABLES</b></td><td>3</td><td class="l warn"><span>UNDER PRESSURE</span></td><td class="l warn">unchanged &mdash; <b>and it was the second-best index of the day at +3.64%</b></td></tr>
<tr><td class="l"><b>SMALLCAP</b></td><td class="bad">8</td><td class="l fail"><span>RALLY ATTEMPT</span></td><td class="l fail">unchanged &mdash; still the only broad index not confirmed, now on day 18 of its attempt</td></tr>
<tr><td class="l">IT</td><td class="bad">8</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l fail"><b>the only index that fell</b>, &minus;1.10%, and &minus;3.87% on the week</td></tr>
<tr><td class="l">NEXT 50</td><td class="bad">4</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l">unchanged at 4</td></tr>
<tr><td class="l">NIFTY &middot; BANK &middot; PSU BANK</td><td class="pass">0</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l pass">clean &mdash; and they are the three carrying the week</td></tr>
</tbody></table></div>
<p class="note"><strong>Not one sector was upgraded.</strong> Consumer Durables rose 3.64% and stayed
UNDER PRESSURE; Energy rose 1.15% and stayed UNDER PRESSURE; Metal rose 0.63% and stayed a RALLY ATTEMPT.
<strong>Distribution days do not come off on a good day &mdash; they expire with time or get washed out by
a new follow-through</strong>, and neither happened. A single session, however green, is not a repair.</p>

<h3 class="sub" id="pre-today">What Thursday did to the book</h3>
<div class="scroll"><table><thead><tr><th class="l">name</th><th class="l">what happened</th><th class="l">result</th></tr></thead><tbody>
<tr><td class="l"><b>SSWL</b>, all three</td><td class="l">Stopped at <b>09:22:58</b>, seven minutes into the session, in every account.</td><td class="l fail"><span>&minus;&#8377;11,428.35</span></td></tr>
<tr><td class="l"><b>PAYTM</b></td><td class="l">Stopped at <b>10:50:23</b> in t-default and akul. It was on MarketSmith&rsquo;s model portfolio at 1,900.</td><td class="l fail"><span>&minus;&#8377;9,342.20</span></td></tr>
<tr><td class="l"><b>SHYAMMETL</b></td><td class="l">Stopped at <b>15:25:28</b>, thirty-five minutes before the close, <b>in Ram only</b> &mdash; 38 at 1,292.10 against a 1,292.90 stop. The leg the other two accounts never got funded.</td><td class="l fail"><span>&minus;&#8377;2,577.16</span></td></tr>
<tr><td class="l">The day, totalled</td><td class="l">Three stop-outs against <b>&#8377;21,942.31</b> of risk at entry.</td><td class="l fail"><span><b>&minus;&#8377;23,347.71 &middot; &minus;1.06R blended</b></span></td></tr>
<tr><td class="l">Settlement</td><td class="l">All three were booked by the scheduled settlement unaided. <code>reconcile_positions</code> leaves <b>no orphan sell trigger in any account</b>; Ram&rsquo;s eleven orphans are all resting buy entries.</td><td class="l pass"><span>nothing forced, nothing left naked</span></td></tr>
<tr><td class="l">Eleven resting entries</td><td class="l">TIMEX, DIVISLAB, SANSERA, BMWVENTLTD, PTCIL, LALITHAA, RUBICON, CPPLUS, RATNAVEER, TFCILTD, LTTS &mdash; <b>none fired all day</b>, on a day the Nifty rose 1.14%.</td><td class="l warn"><span>the tape went up and our names did not</span></td></tr>
</tbody></table></div>
<p class="note"><strong>A one-rupee miss is worth noticing.</strong> SHYAMMETL&rsquo;s stop was 1,292.90
and it filled at <b>1,292.10</b> &mdash; eighty paise of slippage, which is about as clean as a stop fill
gets. The &minus;1.06R blended loss means the stops overshot the number they were
sized for by 6.4%. <strong>The loss is the cost of being wrong three times, not the cost of bad execution.</strong></p>

<h3 class="sub" id="pre-risk">What is closest to being stopped out next</h3>
<p class="sub">Distance from Thursday&rsquo;s close to the resting stop, for the tightest of
<strong>37 open positions</strong>. LIQUIDCASE is parking and is excluded.</p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>move</th><th>to stop</th><th>open R</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>KRISHANA</b></td><td class="bad">&minus;4.7%</td><td class="bad"><b>1.7%</b></td><td class="bad">&minus;0.74R</td><td class="l">held in all three, opened 16 Nov &mdash; <b>the tightest thing in the book</b></td></tr>
<tr><td class="l"><b>BMWVENTLTD</b></td><td class="bad">&minus;2.7%</td><td class="bad"><b>1.8%</b></td><td class="bad">&minus;0.60R</td><td class="l">held in akul and Ram only; in t-default it is still a <b>resting entry at 66.96</b></td></tr>
<tr><td class="l">SHUKRAPHAR</td><td>&minus;1.5%</td><td>3.6%</td><td>&minus;0.29R</td><td class="l">held in all three &mdash; <b>becomes SHUKRAMED tomorrow</b>, stop resting at 79.25 under the old symbol</td></tr>
<tr><td class="l">SONACOMS</td><td>&minus;2.2%</td><td>3.9%</td><td>&minus;0.37R</td><td class="l">held in all three</td></tr>
<tr><td class="l">MCX</td><td>&minus;2.0%</td><td>4.5%</td><td>&minus;0.32R</td><td class="l">on MarketSmith&rsquo;s buy watchlist tonight</td></tr>
<tr><td class="l">SGMART</td><td class="pass">+8.0%</td><td>7.4%</td><td class="pass"><b>+1.97R</b></td><td class="l">the best open position in the book</td></tr>
<tr><td class="l">CUPID</td><td class="pass">+5.9%</td><td>5.6%</td><td class="pass">+1.29R</td><td class="l">highest RS on the board</td></tr>
</tbody></table></div>
<p class="note"><strong>Two names are inside two percent of their stops.</strong> KRISHANA and
BMWVENTLTD together are carrying about 1.3R of open loss and would both be gone on a 2% down day in the
small caps &mdash; which is precisely the half of the market that has fallen every session this week.
<strong>Neither stop is to be moved.</strong> They are recorded here so that if they fire tomorrow it is
not a surprise.</p>

<h3 class="sub" id="pre-scan">The scan &mdash; 30 actionable, none of them placeable</h3>
<p>Run by hand once the 19 November bhavcopy landed. <strong>SWING run 491: 696 candidates, 30
actionable.</strong> Every other scanner returned <strong>zero</strong> &mdash; WEEKLY 493, ETF 494,
ETF_WEEKLY 495 and REVERSAL 498. STRIKE 492 returns the identical list and is not a traded strategy.
The full table, with charts, sector pass and volume columns, is further down this page.</p>
<p class="note"><strong>Seven of the thirty are missing from the table below, and that is this
page&rsquo;s own fault, not the scanner&rsquo;s.</strong> The report prints the top <b>25</b> rows per
scanner by design &mdash; <code>--top</code> defaults to 25 &mdash; so with thirty actionable names, five
are cut by the limit and two more by the near-pass filter. Nothing on the machine-built page says so.
They are listed here in full.</p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>RS</th><th>entry</th><th>SL</th><th>stop%</th><th>to entry</th><th class="l">the one gate it fails</th></tr></thead><tbody>
<tr><td class="l"><b>ROSSTECH</b></td><td>95</td><td>1,606.71</td><td>1,514.90</td><td>5.7%</td><td>+3.1%</td><td class="l">G8 at 5.283 &mdash; <b>already held in all three</b>, so this is an add, not a new name</td></tr>
<tr><td class="l"><b>SBC</b></td><td><b>97</b></td><td>70.77</td><td>67.10</td><td>5.2%</td><td>+3.3%</td><td class="l">G6 at 0.000 &mdash; <b>already held in all three</b> at +0.80R; also an add</td></tr>
<tr><td class="l"><b>TAMBOLIIN</b></td><td>95</td><td>329.66</td><td>311.40</td><td>5.5%</td><td>+3.5%</td><td class="l">G8 at 7.377 &mdash; new name, sector IMPROVING</td></tr>
<tr><td class="l"><b>PTCIL</b></td><td>&mdash;</td><td>24,699.30</td><td>23,220.00</td><td>6.0%</td><td>+3.6%</td><td class="l">G7 at 89 against a 90 bar &mdash; <b>already resting in t-default</b> at this exact trigger</td></tr>
<tr><td class="l"><b>SAMBHV</b></td><td>&mdash;</td><td>168.44</td><td>159.10</td><td>5.5%</td><td>+4.3%</td><td class="l">G8 at 5.024 &mdash; new name</td></tr>
<tr><td class="l"><b>GLOBAL</b></td><td>93</td><td>151.39</td><td>143.00</td><td>5.5%</td><td>+4.3%</td><td class="l">G6 at &minus;11.000 &mdash; new name, no sector rating at all</td></tr>
<tr><td class="l"><b>CONSOFINVT</b></td><td>&mdash;</td><td>339.63</td><td>320.00</td><td>5.8%</td><td>+6.0%</td><td class="l">G6 at 3.000 &mdash; furthest from its trigger of the thirty</td></tr>
</tbody></table></div>
<p class="note"><strong>Every one of the seven carries a stop wider than 5%</strong>, which is the cap this
book applies to stocks &mdash; 5.2% to 6.0%. That is not a coincidence: the report orders candidates by
gates passed and then by stop width, so the widest stops are exactly what the 25-row cut takes off the
bottom. <strong>So the rows being hidden are, as a group, the ones that would need the cap applied anyway.</strong>
It is still wrong for the page to be silent about it, and the fix &mdash; print the count that was cut
&mdash; is on the decisions list.</p>
<p class="note"><strong>Two of the seven are adds to winners, not new risk.</strong> ROSSTECH is held in
all three at +0.79R and SBC at +0.80R, and both printed a fresh entry tonight. Pyramiding is not something
this book does today and no rule covers it. <strong>Noted, not proposed.</strong></p>

<h3 class="sub" id="pre-flows">Who is actually buying &mdash; FII and DII</h3>
<p class="sub">Net cash-market flows in &#8377; crore. <strong>Thursday&rsquo;s figures had not published
when this page was built</strong>, so the newest row is Wednesday&rsquo;s.</p>
<div class="scroll"><table><thead><tr><th class="l">day</th><th>FII net</th><th>DII net</th><th>FII 5-session</th></tr></thead><tbody>
<tr><td class="l"><b>Wed 18 Nov</b></td><td class="pass">+5,867</td><td class="bad"><b>&minus;3,160</b></td><td class="pass">+28,494</td></tr>
<tr><td class="l">Tue 17 Nov</td><td class="pass">+4,195</td><td class="pass">+197</td><td class="pass">+35,191</td></tr>
<tr><td class="l">Mon 16 Nov</td><td class="pass">+4,865</td><td class="bad">&minus;3,519</td><td class="pass">+38,207</td></tr>
<tr><td class="l">Fri 13 Nov</td><td class="pass">+5,737</td><td class="bad">&minus;2,254</td><td class="pass">+33,342</td></tr>
<tr><td class="l">Thu 12 Nov</td><td class="pass">+7,831</td><td class="bad">&minus;6,331</td><td class="pass">+41,356</td></tr>
</tbody></table></div>
<p class="note"><strong>The mechanic is unchanged and Thursday is exactly what it looks like.</strong>
Foreign money buys the large, liquid names that carry the index; domestic institutions sell into it across
the broader market. A session where PSU Bank, FMCG, Bank and Auto do the lifting and the smallcaps add
0.71% is that trade, printed. <strong>The FII five-session sum has nonetheless fallen from +41,356 to
+28,494 &mdash; foreign buying is still positive but it is decelerating.</strong></p>

<h3 class="sub" id="pre-marketsmith">MarketSmith, read in full tonight</h3>
<div class="scroll"><table><thead><tr><th class="l">what they publish</th><th class="l">what it says</th></tr></thead><tbody>
<tr><td class="l">Market status</td><td class="l"><b>CONFIRMED UPTREND</b>, <b>2 distribution days</b>, follow-through dated <b>15 October</b></td></tr>
<tr><td class="l">Sectors confirmed</td><td class="l">Bank, Pharma, Financial Services, FMCG, Realty, Energy, Auto, Media, Consumer Durables</td></tr>
<tr><td class="l">Sectors under pressure</td><td class="l fail"><b>Metal and IT</b> &mdash; the same two our own count rates worst</td></tr>
<tr><td class="l">Buy watchlist</td><td class="l">Raghav Productivity Enhancers, Rubicon Research, <b>Acutaas Chemicals</b>, Sudeep Pharma, <b>Lenskart Solutions</b>, <b>MCX</b>, Nykaa, Union Bank</td></tr>
</tbody></table></div>
<p class="note"><strong>Three of their watchlist are already in this book.</strong> MCX and Lenskart are
held in all three accounts; Rubicon has a resting entry at 1,777.45 and has been on their list four nights
running. <strong>Where they and we disagree is Energy and Consumer Durables</strong> &mdash; they call both
confirmed, our own distribution count has both UNDER PRESSURE. Their sector read is a judgement; ours is a
count of days. Neither gates anything.</p>

<h3 class="sub" id="pre-funding">Can the book pay for what it has already ordered?</h3>
<div class="scroll"><table><thead><tr><th class="l">account</th><th>free cash</th><th>committed to resting orders</th><th class="l">covered?</th></tr></thead><tbody>
<tr><td class="l">t-default</td><td>14,395</td><td>51,69,367</td><td class="l warn"><span>only by selling parking</span></td></tr>
<tr><td class="l">akul</td><td>5,916</td><td>5,26,534</td><td class="l warn"><span>only by selling parking</span></td></tr>
<tr><td class="l">t-ramprasad</td><td><b>5,930</b></td><td>10,89,580</td><td class="l warn"><span>only by selling parking &mdash; <b>and the &#8377;5L has still not landed</b></span></td></tr>
</tbody></table></div>
<p class="note"><strong>Cash is deliberately at the buffer in all three</strong>, on his instruction to
park rather than hold. Anything firing tomorrow will likely be refused for funds, and the standing sequence
is unchanged: <b>retire dead intents first</b> &mdash; most refusals this month have been phantom
reservations rather than real shortfalls &mdash; then sell exactly the shortfall from parking, and only
parking. <strong>Ram&rsquo;s capital was set to &#8377;10,00,000 on his instruction on Thursday at 15:52</strong>,
which puts risk at &#8377;1,000 and deploy at &#8377;1,00,000 per trade, with risk_pct sitting on its 0.10%
floor. That figure covers his whole account including &#8377;3.46L of legacy holdings this book never
trades; our side of it is about &#8377;6.55L. <b>Raised with him, not acted on.</b></p>

<h3 class="sub" id="pre-diary">The diary</h3>
<div class="scroll"><table><thead><tr><th class="l">when</th><th class="l">event</th><th class="l">why it matters</th></tr></thead><tbody>
<tr><td class="l"><b>Fri 20 Nov</b></td><td class="l"><b>SHUKRAPHAR becomes SHUKRAMED</b></td><td class="l">Held in all three with a stop resting at <b>79.25</b> under the old symbol. Whether the GTT migrates is <b>unverified</b>. It is 3.6% from that stop. <b>Check it at the open, not after.</b></td></tr>
<tr><td class="l">Fri 20 Nov</td><td class="l">Crystal Crop Protection closes</td><td class="l"><b>AVOID</b> on the case &mdash; see the IPO review below.</td></tr>
<tr><td class="l">Mon 23 Nov</td><td class="l">Mahanadi Coalfields closes</td><td class="l">&#8377;129&ndash;136, &#8377;8,981 Cr, <b>100% offer-for-sale</b> by Coal India, premium inert near &#8377;4. <b>SKIP</b> as a trade.</td></tr>
</tbody></table></div>

<h3 class="sub" id="pre-decisions">Waiting on a decision</h3>
<ul>
<li>🔴 <strong>SHUKRAPHAR&rsquo;s stop, tomorrow morning.</strong> Three accounts, one symbol change, a
stop at 79.25 that is 3.6% away and may or may not survive the rename. <b>This is the only item on this
list with a deadline.</b></li>
<li>🔴 <strong>The follow-through date.</strong> MarketSmith says 15 October, our record says 2 November.
Both produce CONFIRMED_UPTREND today, so nothing is currently mis-gated &mdash; but the gate counts age
from that date, and the two answers differ by eighteen days. <b>It has been carried unresolved for a week.</b></li>
<li>🔴 <strong>The report hides rows without saying so.</strong> <code>--top</code> is 25 and tonight there
were 30 actionable. The fix is to print the number cut, not to raise the limit. <b>His call.</b></li>
<li><strong>The stop buffer, still unmeasured.</strong> <code>structural &times; 0.98</code> against
<code>structural</code> across the whole closed book. Proposed on the 19th, not yet run, needs his yes.</li>
<li><strong>Parking in akul and t-ramprasad</strong> contradicts the older &ldquo;keep their cash
free&rdquo; policy. It is there on his explicit override; the contradiction is noted, not resolved.</li>
<li><strong>t-default carries one stop more than it has stoppable positions</strong> &mdash; 24 triggers
against 11 resting entries and 13 stops, consistent with the carried orphan stop records ACMESOLAR,
GLAND and LAURUSLABS. <b>Never cancelled silently.</b></li>
<li><strong>BMWVENTLTD is held in akul and Ram but rests as an unfilled entry in t-default</strong>, which
breaks the rule that all three accounts hold the same names. Saying it out loud is the rule.</li>
<li><strong><code>show_ipos</code> has been unable to read its source for five nights.</strong> The
machine-built &ldquo;IPOs &mdash; mainboard&rdquo; section further down <b>falsely says no mainboard issue
is open</b>. Two are. The hand-written IPO review is the one to read.</li>
</ul>
<p class="note">Built Thursday 19 November 2026 after the close, from the service&rsquo;s records, a live
read of all three brokers, tonight&rsquo;s hand-run scans (SWING 491, STRIKE 492, WEEKLY 493, ETF 494,
ETF_WEEKLY 495, REVERSAL 498), the 17-index distribution-day count, the MarketSmith mail of 19 Nov 17:04
read in full, and recorded FII/DII flows to the 18th. Closes are Thursday&rsquo;s. Nothing here places an
order.</p>
"""


PREMARKET_2026_11_23 = """
<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Friday was the best index day of the week and <strong>it made the divergence
worse, not better</strong>. The Nifty closed <strong>+1.12% at 25,800.60</strong> &mdash; a fourth
straight weekly gain, with <strong>Bank Nifty at a record</strong> and eleven of seventeen indices
higher. Breadth fell from 60.25% to <strong>53.59%</strong> while its prior-five mean fell from
68.29% to <strong>65.13%</strong>. <strong>The gap widened from 8.04 points to 11.54</strong>, which
is wider than it was on Wednesday, before Thursday&rsquo;s repair. Entries stay blocked, on breadth,
for a <strong>sixth consecutive session</strong>, and <strong>none of the thirty-seven actionable
SWING names may be placed.</strong> (The glance bar above counts 74 across all six scanners; 37 is
the SWING list alone.)</p>
<p class="sub"><strong>Nothing here is an instruction and nothing here was placed.</strong> Closes are
Friday 20 November&rsquo;s. All six scanners were re-run by hand against them in the small hours of
Saturday &mdash; SWING 01:38, WEEKLY 01:49, ETF 02:14, ETF_WEEKLY 02:15, STRIKE 02:16, REVERSAL 02:27
IST &mdash; so the page carries Friday&rsquo;s prices, not Saturday&rsquo;s date.</p>
<p class="note"><strong>Read the sign, not the size.</strong> A 1.12% index day that takes breadth
down six and a half points is not a rally the market joined; it is money moving into fewer names.
Bank led at <b>+2.49%</b>, Financial Services <b>+2.02%</b>, Realty <b>+1.71%</b> &mdash; and
<b>Media fell 1.68%</b> while the India VIX rose <b>7.51% to 17.32</b> on a day the index closed at
its highest of the month. <strong>Fear and the index rose together</strong>, which is the shape of a
narrow tape, and it is the same shape MarketSmith described in Friday&rsquo;s evening mail.</p>

<h3 class="sub" id="pre-gates">The two gates</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l">Breadth vs its prior-5 mean</td><td class="l"><b>53.59% against 65.13%</b> &mdash; an <b>11.54-point gap, against 8.04 on Thursday</b>. The lowest breadth reading in the thirty sessions on record here</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l">Our computed status</td><td class="l">CONFIRMED_UPTREND on the Nifty, <b>0 distribution days</b>, day 21, follow-through still dated <b>2 November</b></td><td class="l pass"><span>OPEN</span></td></tr>
<tr><td class="l">MarketSmith&rsquo;s status</td><td class="l">CONFIRMED_UPTREND, <b>2 distribution days</b> &mdash; agreeing on the verdict a third session, disagreeing on the count</td><td class="l pass"><span>open</span></td></tr>
<tr><td class="l">The follow-through date, theirs against ours</td><td class="l">MarketSmith dates it <b>15 October</b>; our record says <b>2 November</b>. Unchanged, unsettled, and carried for a fourth session</td><td class="l warn"><span>unresolved</span></td></tr>
<tr><td class="l"><b>IT</b> &mdash; our own status</td><td class="l"><b>DOWNTREND</b>, 9 distribution days, rally attempt on day 2. MarketSmith still reads it UPTREND UNDER PRESSURE</td><td class="l fail"><span>no buys there</span></td></tr>
</tbody></table></div>
<p class="note"><strong>One status actually changed, and it changed downward.</strong> IT was a
CONFIRMED UPTREND on Thursday with eight distribution days; it took a ninth on Friday &mdash; on a
<b>+1.30%</b> day for the sector &mdash; and fell to DOWNTREND, which bars buying there outright
regardless of breadth. <strong>MarketSmith has not made the same call</strong>, and that disagreement
is now the second standing one on this page.</p>

<h3 class="sub" id="pre-indices">Why a +1.12% day cost six points of breadth</h3>
<p class="sub">Each index&rsquo;s move over the last <strong>five sessions</strong>, to Friday&rsquo;s
close. The large-cap benchmarks are up; everything we actually buy from is flat or down.</p>
<svg viewBox="0 0 470 248" width="100%" style="max-width:640px" role="img" aria-label="Five-session move by index to Friday 20 November"><line x1="230.0" y1="0" x2="230.0" y2="242" stroke="var(--rule,#d8d4cc)" stroke-width="1"/><text x="0" y="8" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">PSU Bank</text><rect x="232.0" y="0" width="194.9" height="9" rx="2" fill="var(--green)"/><text x="430.9" y="8" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+6.72%</text><text x="0" y="22" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Bank</text><rect x="232.0" y="14" width="171.1" height="9" rx="2" fill="var(--green)"/><text x="407.1" y="22" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+5.90%</text><text x="0" y="36" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Fin Services</text><rect x="232.0" y="28" width="105.8" height="9" rx="2" fill="var(--green)"/><text x="341.9" y="36" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.65%</text><text x="0" y="50" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">FMCG</text><rect x="232.0" y="42" width="105.3" height="9" rx="2" fill="var(--green)"/><text x="341.3" y="50" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.63%</text><text x="0" y="64" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Auto</text><rect x="232.0" y="56" width="89.0" height="9" rx="2" fill="var(--green)"/><text x="325.0" y="64" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+3.07%</text><text x="0" y="78" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Nifty 50</text><rect x="232.0" y="70" width="75.7" height="9" rx="2" fill="var(--green)"/><text x="311.7" y="78" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+2.61%</text><text x="0" y="92" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Realty</text><rect x="232.0" y="84" width="55.7" height="9" rx="2" fill="var(--green)"/><text x="291.7" y="92" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.92%</text><text x="0" y="106" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Healthcare</text><rect x="232.0" y="98" width="40.6" height="9" rx="2" fill="var(--green)"/><text x="276.6" y="106" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+1.40%</text><text x="0" y="120" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Next 50</text><rect x="232.0" y="112" width="13.3" height="9" rx="2" fill="var(--series-1)"/><text x="249.3" y="120" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+0.46%</text><text x="0" y="134" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Midcap 150</text><rect x="232.0" y="126" width="9.0" height="9" rx="2" fill="var(--series-1)"/><text x="245.0" y="134" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+0.31%</text><text x="0" y="148" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Cons Durables</text><rect x="232.0" y="140" width="3.8" height="9" rx="2" fill="var(--series-1)"/><text x="239.8" y="148" text-anchor="start" fill="var(--muted)" font-size="9" font-family="var(--mono)">+0.13%</text><text x="0" y="162" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Media</text><rect x="224.8" y="154" width="3.2" height="9" rx="2" fill="var(--amber)"/><text x="220.8" y="162" text-anchor="end" fill="var(--muted)" font-size="9" font-family="var(--mono)">-0.11%</text><text x="0" y="176" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Energy</text><rect x="221.9" y="168" width="6.1" height="9" rx="2" fill="var(--amber)"/><text x="217.9" y="176" text-anchor="end" fill="var(--muted)" font-size="9" font-family="var(--mono)">-0.21%</text><text x="0" y="190" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Pharma</text><rect x="212.9" y="182" width="15.1" height="9" rx="2" fill="var(--amber)"/><text x="208.9" y="190" text-anchor="end" fill="var(--muted)" font-size="9" font-family="var(--mono)">-0.52%</text><text x="0" y="204" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Smallcap 100</text><rect x="196.7" y="196" width="31.3" height="9" rx="2" fill="var(--red,#dc2626)"/><text x="192.7" y="204" text-anchor="end" fill="var(--muted)" font-size="9" font-family="var(--mono)">-1.08%</text><text x="0" y="218" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">IT</text><rect x="172.6" y="210" width="55.4" height="9" rx="2" fill="var(--red,#dc2626)"/><text x="168.6" y="218" text-anchor="end" fill="var(--muted)" font-size="9" font-family="var(--mono)">-1.91%</text><text x="0" y="232" fill="var(--ink-2)" font-size="10" font-family="var(--mono)">Metal</text><rect x="141.6" y="224" width="86.4" height="9" rx="2" fill="var(--red,#dc2626)"/><text x="137.6" y="232" text-anchor="end" fill="var(--muted)" font-size="9" font-family="var(--mono)">-2.98%</text></svg>
<p class="note"><strong>The spread is the whole story and it has widened again.</strong> Over the week
the <b>Nifty 50 is +2.61%</b> while <b>Smallcap 100 is &minus;1.08%</b>, <b>Midcap 150 +0.31%</b> and
<b>Next 50 +0.46%</b>. <b>PSU Bank +6.72%</b> and <b>Bank +5.90%</b> carried it; <b>Metal &minus;2.98%</b>
and <b>IT &minus;1.91%</b> paid for it. Over twenty sessions the same split holds &mdash; Nifty
<b>+14.16%</b>, Smallcap <b>+9.61%</b>, IT <b>&minus;2.10%</b>. <strong>A gate that reads
participation rather than price is doing exactly what it was built to do here:</strong> the index is
making highs out of five sectors, and the half of the market our setups live in has gone sideways for
a fortnight.</p>

<h3 class="sub" id="pre-regime">Regime, after the best day of the week</h3>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>dist. days</th><th class="l">our status</th><th class="l">what changed on Friday</th></tr></thead><tbody>
<tr><td class="l"><b>IT</b></td><td class="bad">9</td><td class="l fail"><span>DOWNTREND</span></td><td class="l fail"><b>downgraded from CONFIRMED UPTREND</b> on a +1.30% session &mdash; a ninth distribution day, and a rally attempt now on day 2</td></tr>
<tr><td class="l"><b>CONSUMER DURABLES</b></td><td class="pass">0</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l pass"><b>upgraded from UNDER PRESSURE</b> &mdash; three distribution days expired and none replaced them</td></tr>
<tr><td class="l"><b>METAL</b></td><td class="bad">7</td><td class="l fail"><span>RALLY ATTEMPT</span></td><td class="l fail">a seventh distribution day &mdash; <b>still the worst-rated sector</b>, and &minus;2.98% on the week</td></tr>
<tr><td class="l"><b>SMALLCAP</b></td><td class="bad">5</td><td class="l fail"><span>RALLY ATTEMPT</span></td><td class="l warn">8 distribution days to 5, but <b>still the only broad index unconfirmed</b>, on day 20 of its attempt</td></tr>
<tr><td class="l"><b>ENERGY</b></td><td>3</td><td class="l warn"><span>UNDER PRESSURE</span></td><td class="l warn">4 to 3 and no upgrade. <b>MarketSmith reads this one CONFIRMED UPTREND</b></td></tr>
<tr><td class="l">NEXT 50 &middot; MIDCAP 150</td><td>2 &middot; 1</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l pass">both improved &mdash; Next 50 from 4, Midcap from 2</td></tr>
<tr><td class="l">NIFTY &middot; BANK &middot; PSU BANK &middot; REALTY</td><td class="pass">0</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l pass">clean, and they are the four carrying the month</td></tr>
</tbody></table></div>
<p class="note"><strong>Distribution days came off across the board and the gate did not move.</strong>
Next 50, Midcap, Smallcap, Energy and Consumer Durables all improved their counts &mdash; because
distribution days <em>expire with time</em>, not because Friday was good. <strong>Breadth cannot
expire.</strong> It is recomputed from the close every session, and on Friday it fell.</p>

<h3 class="sub" id="pre-today">What Friday did to the book: nothing at all</h3>
<div class="scroll"><table><thead><tr><th class="l">name</th><th class="l">what happened</th><th class="l">result</th></tr></thead><tbody>
<tr><td class="l">Every open position</td><td class="l"><b>Not one stop was hit</b> in any of the three accounts &mdash; the first session this week without a stop-out.</td><td class="l pass"><span>34 open, unchanged</span></td></tr>
<tr><td class="l">Ten resting entries</td><td class="l">TIMEX, DIVISLAB, SANSERA, PTCIL, LALITHAA, RUBICON, CPPLUS, RATNAVEER, TFCILTD, LTTS &mdash; <b>none fired, for a second session running</b>, on a day the Nifty rose 1.12%. Ram carries an eleventh, an MCX add at 3,780.15.</td><td class="l warn"><span>the tape went up and our names did not</span></td></tr>
<tr><td class="l">Cash against those entries</td><td class="l">&#8377;65,56,494 held; <b>&#8377;28,45,896 would be spent if every resting order fired</b> against <b>&#8377;74,769 of free cash</b> across all three. t-default holds &#8377;38.2L of LIQUIDCASE parking behind that; akul and Ram do not.</td><td class="l warn"><span>short in all three if they all fire</span></td></tr>
<tr><td class="l"><b>SHUKRAMED</b> &mdash; fault cleared</td><td class="l">Friday&rsquo;s open fault is <b>closed</b>. The SHUKRAPHAR renaming had cut the position loose; on <b>21 November</b> the holding was adopted in all three accounts and reconciled, and a live <b>SELL stop now rests at 79.25</b> against all of it &mdash; 2,000 / 379 / 265, <b>2,644 shares</b>. Risk across the three is <b>&#8377;9,241</b>. That 79.25 is the original structural level and was never breached, so no new stop had to be invented. One gap remains: the rename leaves too few unbroken daily bars under the new symbol, so <b>this page carries no chart for SHUKRAMED</b>.</td><td class="l pass"><span>protected in all three</span></td></tr>
<tr><td class="l">Stale stop records</td><td class="l"><b>Swept.</b> ACMESOLAR, GLAND, LAURUSLABS, PAYTM, SSWL and SHYAMMETL carried stop rows against trades already closed &mdash; <b>18 rows across the three accounts</b>, not the six names this page counted on Friday, and every one of them already gone at the broker. All were retired on <b>21 November</b> by <code>prune_stale_stops</code>; a re-run reports nothing stale in any account, and <code>reconcile_positions</code> finds <b>no SEVERE findings</b> anywhere. They were records rather than risk &mdash; but they were the records the daily stop check reads, which is why nothing ever reported them.</td><td class="l pass"><span>record cleared</span></td></tr>
<tr><td class="l">MarketSmith, Friday 11:49</td><td class="l">Removed <b>PAYTM</b> from the model portfolio at <b>&minus;9%</b>, four days after adding it on the 17th. <b>Our stop took us out on Thursday</b>, a day ahead of them, at &minus;&#8377;9,342.20.</td><td class="l"><span>out first, for once</span></td></tr>
</tbody></table></div>
<p class="note"><strong>SHUKRAMED is the one thing on this page that is not a matter of opinion.</strong>
A corporate renaming moved the holding to a ticker the service does not recognise, so it is counted as
somebody else&rsquo;s stock, excluded from the book, and left without a resting stop in any account.
<b>It is the only unprotected position across the three.</b> It needs an <code>adopt_holding</code>
under the new symbol and a stop rested against it before the open, and that is a decision for Divyansh,
not something to be done quietly overnight.</p>

<h3 class="sub" id="pre-risk">What is closest to being stopped out next</h3>
<p class="sub">Distance from Friday&rsquo;s close to the resting stop, for the tightest of
<strong>34 open rows</strong>. LIQUIDCASE is parking and is excluded.</p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>move</th><th>to stop</th><th>open R</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>BMWVENTLTD</b></td><td class="bad">&minus;3.4%</td><td class="bad"><b>1.1%</b></td><td class="bad">&minus;0.76R</td><td class="l">382 in akul, 546 in Ram, none in t-default &mdash; <b>the tightest thing in the book</b>, and the name is closed to new buying</td></tr>
<tr><td class="l"><b>MCX</b></td><td class="bad">&minus;5.0%</td><td class="bad"><b>1.5%</b></td><td class="bad">&minus;0.78R</td><td class="l">held in t-default and akul &mdash; and <b>on MarketSmith&rsquo;s buy watchlist at the same time</b>, with an add resting at 3,780.15 in Ram</td></tr>
<tr><td class="l">SONACOMS</td><td class="bad">&minus;3.0%</td><td>2.8%</td><td class="bad">&minus;0.52R</td><td class="l">held in all three, stop at the structural level since entry</td></tr>
<tr><td class="l">KRISHANA</td><td>&minus;3.1%</td><td>3.4%</td><td>&minus;0.49R</td><td class="l">held in all three; Ram&rsquo;s leg is the only one green, at +1.2%</td></tr>
<tr><td class="l">SBC</td><td class="pass">+2.8%</td><td>4.3%</td><td class="pass">+0.85R</td><td class="l">the stop has been moved up to 65.66, locking &minus;0.50R rather than a full one</td></tr>
<tr><td class="l">CUPID</td><td class="pass">+5.7%</td><td>5.4%</td><td class="pass">+1.21R</td><td class="l">stop sits <b>at the entry price</b> &mdash; it can no longer lose</td></tr>
<tr><td class="l"><b>SGMART</b></td><td class="pass">+17.0%</td><td>14.5%</td><td class="pass"><b>+4.01R</b></td><td class="l">the best position in the book by a distance, and also stopped at entry</td></tr>
</tbody></table></div>
<p class="note"><strong>Two names are inside two percent of their stops and both are losers.</strong>
BMWVENTLTD and MCX carry about 1.5R of open loss between them and would be gone on a bad Monday in the
small caps &mdash; which is the half of the market that has now been flat or falling for three straight
weeks. <strong>Against that, two names can no longer lose:</strong> CUPID in all three accounts and
SGMART in the two that hold it have their stops at the entry price &mdash; five legs in all, with
SGMART alone carrying <b>+4R</b>. SBC is not one of them: its stop has been raised but still sits
below entry, locking &minus;0.50R rather than nothing. The book is not
in trouble; it is simply not being added to, and has not been for six sessions.</p>

<h3>The weekend mail, read in full</h3>
<p><strong>One MarketSmith email arrived over the weekend</strong> &mdash; the Weekly Report, at
<b>09:31 on Saturday 21 November</b>. Nothing came on Sunday. It carries <strong>no new Big Picture
status and no new distribution-day count</strong>, so the status this page is built on is still
Friday&rsquo;s, unchanged.</p>
<p>What it does is <strong>repeat Friday&rsquo;s reading in its own words</strong>. Its headline is
<em>Nifty&rsquo;s Bank-Powered Climb Continues</em>: Bank Nifty through <b>64,000 for the first time</b>,
pulling the Nifty to a ten-month high and a fourth straight weekly gain, <em>&ldquo;even as a global AI
selloff tested nerves&rdquo;</em> &mdash; the same narrow tape this page describes above, from the same
close. Its sector line is that <strong>IT and Metal have slipped to Under Pressure</strong>, which is
<strong>exactly what the regime table below already carries</strong> for both: it confirms Friday, it
does not move it. On IT our own status is a step worse than theirs and stays so.</p>
<p>Its idea list names five &mdash; <b>Rubicon Research</b>, <b>Raghav Productivity Enhancers</b>,
Engineers India, Apollo Micro Systems and <b>Acutaas Chemicals</b>. <strong>Three of those five are
Friday&rsquo;s buy watchlist again</strong> (Raghav, Rubicon and Acutaas, at ranks 1, 2 and 3), and
<strong>Rubicon is already one of our ten resting entries</strong>. Engineers India and Apollo Micro
Systems are the only two names in the weekend mail that were not in front of us on Friday, and
neither is in the book or on a trigger.</p>
<p class="note">The rest of the mail is a table of contents pointing at the web report &mdash; a market
outlook, a featured article on a subsidiary trading above its parent, and a learning piece on selling
discipline. <strong>There is nothing in it that changes a stop, a trigger or the gate.</strong>
It is on this page because it was read, and because a weekend that adds nothing is itself worth
recording: the page you are reading was built on Friday&rsquo;s close and the weekend did not
overtake it.</p>
"""


PREMARKET_2026_11_25 = """
<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead"><strong>There has been no session since Monday.</strong> Tuesday 24 November was an
NSE holiday (Prakash Gurpurb Sri Guru Nanak Dev), so every price on this page is
<strong>Monday 23 November&rsquo;s close</strong> and nothing about the tape has changed in
forty-eight hours. What Monday did was make the gate worse. Breadth fell to
<strong>46.15%</strong> against a prior-five mean of <strong>60.66%</strong> &mdash; a
<strong>14.51-point gap</strong>, against 11.54 on Friday and 8.04 on Thursday. It is
<strong>the lowest breadth reading in the thirty sessions on record here</strong>, and the widest
gap. Entries stay blocked, on breadth, for a <strong>seventh consecutive session</strong>, and
<strong>none of the thirty actionable SWING names may be placed.</strong></p>
<p class="sub"><strong>Nothing here is an instruction and nothing here was placed.</strong> Closes
are Monday 23 November&rsquo;s. The six scanners were run against those closes on Monday evening
&mdash; SWING 20:31, WEEKLY 20:43, ETF 21:11, ETF_WEEKLY 21:11, STRIKE 21:12, REVERSAL 21:24 IST
&mdash; and <strong>they were deliberately not re-run for this page</strong>: with no new close there
is no new input, and a second run would reproduce Monday&rsquo;s list exactly while costing an hour
of compute. <strong>MarketSmith&rsquo;s pre-market mail for Wednesday arrived at 09:00 and this page has
been refreshed with it</strong> &mdash; both mails are read in full below. Nothing in it changes the
breadth reading, which is computed from closes and there has been no close since Monday.</p>
<p class="note"><strong>The index fell 1.75% and the banks did it.</strong> Nifty
<b>25,349.65</b>, down 1.75%, opening at 25,929.15 and closing a whisker above its own low of
25,343.85 &mdash; <b>eleven advances against thirty-nine declines</b> on volume
<b>21.17% higher at 518.92m</b>, which is the definition of a distribution day and took
MarketSmith&rsquo;s count from two to <b>three</b>. <b>Bank Nifty fell 3.17% from a record high</b>
set days earlier; Metal <b>&minus;3.68%</b>, PSU Bank <b>&minus;3.25%</b>, Private Bank
<b>&minus;3.19%</b>. <b>IT was the only real gainer, +1.69%</b> &mdash; the sector this service&rsquo;s
own regime map has been refusing to buy for a week.</p>

<h3 class="sub" id="pre-gates">The two gates</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l">Breadth vs its prior-5 mean</td><td class="l"><b>46.15% against 60.66%</b> &mdash; a <b>14.51-point gap</b>, against 11.54 on Friday. <b>The lowest breadth and the widest gap in the thirty sessions recorded here</b></td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l">Our computed status</td><td class="l">CONFIRMED_UPTREND on the Nifty, <b>1 distribution day</b> (from 0), attempt day 22, follow-through still dated <b>2 November</b></td><td class="l pass"><span>OPEN</span></td></tr>
<tr><td class="l">MarketSmith&rsquo;s status</td><td class="l">CONFIRMED UPTREND. Their Monday evening mail counted <b>3 distribution days</b>; <b>Wednesday&rsquo;s pre-market mail counts 2</b> &mdash; one aged out across the holiday, so the session that took them to three has already been partly undone. Fifth session agreeing on the verdict, disagreeing on the count</td><td class="l pass"><span>open</span></td></tr>
<tr><td class="l">The follow-through date, theirs against ours</td><td class="l">MarketSmith dates it <b>15 October</b>; our record says <b>2 November</b>. Unchanged, unsettled, carried for a sixth session</td><td class="l warn"><span>unresolved</span></td></tr>
<tr><td class="l">Their own warning</td><td class="l">The 23 Nov mail says in terms that <b>a higher distribution count or a breach of key support would take them to UPTREND UNDER PRESSURE</b>. They are one bad session from downgrading</td><td class="l warn"><span>on notice</span></td></tr>
</tbody></table></div>
<p class="note"><strong>The two gates have now disagreed for seven sessions, and the disagreement is
getting wider rather than resolving.</strong> The market-status gate reads OPEN because the Nifty is
in a confirmed uptrend near its highs; the breadth gate reads SHUT because the number of stocks
participating has collapsed to 46%. <strong>Monday is the cleanest example yet of why the second
gate exists:</strong> the index fell 1.75% on 11 advances against 39 declines, which is a narrow tape
going down for the same reason it had been going narrowly up &mdash; the money is in five or six
names and it moved. <b>A gate built on the index alone would not have seen a thing until Monday.</b></p>

<h3 class="sub" id="pre-indices">Where Monday&rsquo;s damage landed</h3>
<p class="sub">MarketSmith&rsquo;s sector moves for the <strong>23 November</strong> session, as their
evening Big Picture prints them. The banks and metals paid for the whole fall; only three indices
closed green.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>23 Nov move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Nifty IT</b></td><td class="pass">+1.69%</td><td class="l">the best sector of the day &mdash; and the one <b>our own regime map rates RALLY ATTEMPT on 9 distribution days</b>, which bars buying there</td></tr>
<tr><td class="l">Consumer Durables</td><td class="pass">+0.59%</td><td class="l">one of only three green closes</td></tr>
<tr><td class="l">Realty</td><td class="pass">+0.31%</td><td class="l">the third</td></tr>
<tr><td class="l">Auto</td><td class="bad">&minus;1.03%</td><td class="l">the mildest of the fallers</td></tr>
<tr><td class="l">Energy</td><td class="bad">&minus;1.78%</td><td class="l">our status on Energy is a step worse than theirs and has been for a week</td></tr>
<tr><td class="l">PSE &middot; Oil &amp; Gas</td><td class="bad">&minus;1.98% &middot; &minus;2.01%</td><td class="l">&mdash;</td></tr>
<tr><td class="l">Financial Services</td><td class="bad">&minus;2.49%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>Private Bank &middot; PSU Bank &middot; Bank</b></td><td class="bad">&minus;3.19% &middot; &minus;3.25% &middot; &minus;3.17%</td><td class="l"><b>Bank Nifty fell 3.17% from a record high.</b> The index that carried the whole of November gave back a chunk of it in one session</td></tr>
<tr><td class="l"><b>Nifty Metal</b></td><td class="bad">&minus;3.68%</td><td class="l">the worst sector of the day, with <b>Tata Steel &minus;8.43%</b> inside it</td></tr>
<tr><td class="l">Midcaps &middot; Smallcaps</td><td class="bad">&minus;1.01% &middot; &minus;0.66%</td><td class="l"><b>both fell less than the Nifty</b> &mdash; for the first time in weeks the broad market was not the thing being sold</td></tr>
</tbody></table></div>
<p class="note"><strong>The last row is the one worth keeping.</strong> For three weeks this page has
recorded a large-cap index making highs while midcaps and smallcaps went nowhere. On Monday that
reversed: the Nifty fell <b>1.75%</b> while midcaps fell <b>1.01%</b> and smallcaps <b>0.66%</b>.
<strong>That is not yet good news</strong> &mdash; everything fell &mdash; but it is the first session in
which the half of the market our setups live in outperformed, and if it repeats it is what the
breadth gate re-opening would look like from the inside. <b>One session is not a signal.</b>
Biggest fallers: Tata Steel &minus;8.43%, Axis &minus;3.97%, HDFC Bank &minus;3.33%, ICICI
&minus;3.32%, Hindalco &minus;3.13%, SBI &minus;2.79%, L&amp;T &minus;2.59%, Kotak &minus;2.51%.
Biggest gainers: TCS +3.53%, Shriram Finance +2.46%, Tech Mahindra +1.79%, HCL Tech +1.48%,
Titan +1.30%.</p>

<h3 class="sub" id="pre-regime">Regime, on Monday&rsquo;s close</h3>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>dist. days</th><th class="l">our status</th><th class="l">what changed since Friday</th></tr></thead><tbody>
<tr><td class="l"><b>NIFTY</b></td><td>1</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l warn"><b>took its first distribution day</b> &mdash; 0 to 1, on day 22 of the attempt. MarketSmith counts 3</td></tr>
<tr><td class="l"><b>METAL</b></td><td class="bad">9</td><td class="l fail"><span>RALLY ATTEMPT</span></td><td class="l fail"><b>7 to 9 in one session</b> &mdash; the worst-rated sector, and &minus;3.68% on Monday</td></tr>
<tr><td class="l"><b>IT</b></td><td class="bad">9</td><td class="l fail"><span>RALLY ATTEMPT</span></td><td class="l warn"><b>back up from DOWNTREND</b> &mdash; the attempt is on day 3 after Monday&rsquo;s +1.69%. Still 9 distribution days, still no buys</td></tr>
<tr><td class="l"><b>ENERGY</b></td><td class="bad">6</td><td class="l fail"><span>RALLY ATTEMPT</span></td><td class="l fail"><b>downgraded from UNDER PRESSURE</b>, 3 distribution days to 6. <b>MarketSmith still reads it CONFIRMED UPTREND</b></td></tr>
<tr><td class="l"><b>SMALLCAP</b></td><td class="bad">7</td><td class="l fail"><span>RALLY ATTEMPT</span></td><td class="l warn">5 to 7, on day 21 &mdash; <b>still the only broad index never confirmed</b></td></tr>
<tr><td class="l">NEXT 50 &middot; MIDCAP 150</td><td>2 &middot; 2</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l pass">both unchanged</td></tr>
<tr><td class="l">BANK &middot; PSU BANK &middot; REALTY &middot; CONS DURABLES</td><td class="pass">0</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l pass">clean counts &mdash; <b>including Bank, on the day it fell 3.17%</b>: one heavy down day is not a distribution day unless the volume test is met too</td></tr>
<tr><td class="l">AUTO &middot; FIN SERVICES &middot; FMCG &middot; PHARMA &middot; HEALTHCARE</td><td>1</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l pass">unchanged</td></tr>
<tr><td class="l">MEDIA</td><td>2</td><td class="l pass"><span>CONFIRMED UPTREND</span></td><td class="l pass">unchanged</td></tr>
</tbody></table></div>
<p class="note"><strong>Four sectors took distribution days on Monday and two of them took two.</strong>
Metal went 7 to 9, Smallcap 5 to 7, Energy 3 to 6, and the Nifty itself took its first. <strong>This
is the opposite of last Friday</strong>, when five counts fell because distribution days expire with
time rather than because anything improved. <b>MarketSmith&rsquo;s own sector block disagrees with
ours in two places</b> and has done for a week: they read Energy as a Confirmed Uptrend where we read
a rally attempt on six distribution days, and they have IT and Metal at Uptrend Under Pressure where
we rate both rally attempts on nine. <strong>Where they and we disagree, the stricter reading is the
one the gate uses</strong>, and on both names that is ours.</p>

<h3 class="sub" id="pre-today">What changed in two days: nothing on the tape, a great deal in the book</h3>
<div class="scroll"><table><thead><tr><th class="l">what</th><th class="l">what happened</th><th class="l">result</th></tr></thead><tbody>
<tr><td class="l"><b>Close-based stops &mdash; RE-ARMED</b></td><td class="l">On his instruction on <b>23 November</b> the close-based stop rule was switched back on, reversing the 6 November disarming. A stop is now judged on <b>the close</b>; the trigger that rests at the broker is a disaster floor <b>5% beneath the structural level</b>, not the decision itself. <b>All 34 legs across the three accounts were re-rested the same evening</b> &mdash; each new trigger placed before the old one was cancelled, so nothing was ever uncovered.</td><td class="l pass"><span>34 legs moved</span></td></tr>
<tr><td class="l">Sizing, deliberately unchanged</td><td class="l">Position sizes were <b>not</b> re-cut to the new, wider floor. He was told plainly that this widens the worst case from roughly 8% to roughly 12% on a gap-through, and chose to leave sizing alone.</td><td class="l warn"><span>his call, on the record</span></td></tr>
<tr><td class="l">The exit review, published</td><td class="l">Every position closed in the last month was measured after the fact: <b>30 closes, 13 names, &minus;&#8377;1,35,508 realised</b>, and of the nine names with sessions since the sale <b>all nine printed back above the exit price</b>, six still trade above it, median drift <b>+4.3%</b>. That measurement is what the re-arming above answers.</td><td class="l pass"><span>on the site</span></td></tr>
<tr><td class="l">Monday&rsquo;s three stop-outs, as evidence</td><td class="l"><b>MCX</b> level 3,481.30, low 3,455.00, <b>close 3,581.60</b> &mdash; it would have held. <b>KRISHANA</b> level 237.89, low 237.50 &mdash; <b>sold by thirty-nine paise</b> &mdash; <b>close 241.26</b>. <b>BMWVENTLTD</b> level 63.50, low 61.62, <b>close 63.31</b> &mdash; a genuine break. Two of the three were wicks.</td><td class="l warn"><span>two of three</span></td></tr>
<tr><td class="l">The book</td><td class="l"><b>32 open rows, 12 names</b>, across the three accounts, read at the broker at 00:37 this morning. Nothing has moved since Monday because nothing could.</td><td class="l"><span>unchanged</span></td></tr>
<tr><td class="l"><b>Open item &mdash; the resting entries</b></td><td class="l">The broker order book <b>showed no pending orders in any of the three accounts</b> when it was read at 00:37 IST. Monday&rsquo;s eight resting entries were at-the-open orders, which lapse with the session, and overnight reads do not list standing triggers alongside day orders &mdash; so this is <b>not</b> evidence that the stops are gone. <b>It is also not proof they are there.</b> Both have to be verified against the broker at the open, before anything else is done.</td><td class="l warn"><span>verify at 09:00</span></td></tr>
<tr><td class="l"><b>Open item &mdash; MCX in Ram</b></td><td class="l">A live BUY add still rests at <b>3,780.15</b> in t-ramprasad &mdash; roughly 8.8% above the level the same name was stopped out at on Monday. It was <b>not</b> cancelled, because cancelling an entry silently is not something this service does. <b>MarketSmith has MCX on its buy watchlist</b> in the same mail.</td><td class="l warn"><span>his call</span></td></tr>
</tbody></table></div>
<p class="note"><strong>The re-arming is the most consequential change this book has made in a month,
and it is worth stating what it does and does not fix.</strong> It stops the service being sold by a
wick: a position now has to <em>close</em> below its level to be exited, and Monday&rsquo;s MCX and
KRISHANA are two examples from a single session of trades that would have survived. <strong>It also
roughly doubles the bad tail.</strong> A name that gaps straight through and keeps falling is now
held to a floor 5% lower, on unchanged size, so the loss on that trade is about half as large again
as it would have been. <b>That trade-off was put to him explicitly and he took it.</b> Post-exit
drift is not a backtest of holding on, and this page will not pretend otherwise &mdash; the honest
claim is narrow: the old rule was firing on the wrong event.</p>

<h3 class="sub" id="pre-risk">What is closest to being stopped out next</h3>
<p class="sub">Distance from Monday&rsquo;s close to <strong>two</strong> levels now, which is the
point of the re-arming: the <strong>structural stop</strong>, judged on a close, and the
<strong>resting trigger</strong> 5% beneath it, which only a disaster reaches intraday.</p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>move</th><th>to stop (close)</th><th>to trigger</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>SONACOMS</b></td><td class="bad">&minus;3.6%</td><td class="bad"><b>1.6%</b></td><td>6.5%</td><td class="l">held in all three &mdash; <b>the tightest thing in the book</b>, and on MarketSmith&rsquo;s model portfolio, where it fell 0.73% on Monday</td></tr>
<tr><td class="l"><b>LENSKART</b></td><td class="bad">&minus;2.8%</td><td class="bad"><b>1.8%</b></td><td>6.7%</td><td class="l">held in all three, as an add. <b>Also on MarketSmith&rsquo;s buy watchlist</b> in the same mail that has it two percent above our stop</td></tr>
<tr><td class="l">SBC</td><td class="pass">+1.6%</td><td>3.2%</td><td>8.1%</td><td class="l">two legs in every account, base and add, with separate levels at 65.87 and 64.56</td></tr>
<tr><td class="l">CUPID</td><td class="pass">+4.7%</td><td>4.5%</td><td>9.3%</td><td class="l">stop sits <b>at the entry price</b> &mdash; it can no longer lose</td></tr>
<tr><td class="l">SHUKRAMED</td><td class="pass">+6.4%</td><td>6.0%</td><td>10.7%</td><td class="l">the renamed position, protected in all three since 21 November</td></tr>
<tr><td class="l">TFCILTD</td><td>+0.2%</td><td>6.6%</td><td>11.3%</td><td class="l">Ram only &mdash; he bought it himself on Monday and it was adopted and protected the same hour</td></tr>
<tr><td class="l"><b>SGMART</b></td><td class="pass">+10.6%</td><td>9.6%</td><td>14.1%</td><td class="l">stopped at entry, and the best position in the book</td></tr>
<tr><td class="l">AARTIPHARM &middot; RATNAVEER &middot; ROSSTECH</td><td class="pass">+3.8% &middot; +5.4% &middot; +3.1%</td><td>10.3% &middot; 10.2% &middot; 10.0%</td><td>14.8% &middot; 14.7% &middot; 14.5%</td><td class="l">the three furthest from trouble</td></tr>
</tbody></table></div>
<p class="note"><strong>Two names sit inside two percent of their stops and both are losers</strong>
&mdash; SONACOMS at &minus;3.6% and LENSKART at &minus;2.8%, each held in all three accounts.
<strong>Under the old rule either could have been taken out by a single bad morning;</strong> under
the re-armed one they have to close below 872.10 and 701.50 respectively, and the broker&rsquo;s own
triggers sit a further five percent down at 828.50 and 666.43. <b>That is the change doing its work,
and it is also the change costing money if either keeps falling.</b> Against them, <b>CUPID and
SGMART cannot lose</b> &mdash; both stopped at entry, SGMART at +10.6%.</p>

<h3>MarketSmith, 25 November 09:00 &mdash; the Wednesday pre-market mail, read in full</h3>
<p><strong>It arrived at 09:00 and it is a gap-up note against a falling world.</strong> At 08:15 IST
GIFT Nifty futures were <b>25,754</b> against Monday&rsquo;s close of <b>25,349.65</b> &mdash; about
<b>404 points, 1.6%</b> &mdash; which would open the index back above where it broke on Monday. <b>Their
own body quotes two different figures for the same thing</b>, 25,754 in the header and &ldquo;25,728,
up 204 points&rdquo; in the text; neither is a price anything can be placed against, and both are
pre-open futures rather than the index.</p>
<p><strong>Market Pulse CONFIRMED UPTREND, and the distribution count has come down from three to
<b>two</b></strong> &mdash; one of the three aged out across the holiday. That is the first easing in
their count in a week, and it moves them a step further from the Uptrend Under Pressure downgrade
their Monday mail warned about.</p>
<p class="note"><strong>The global block is the part of this mail that actually changed, and it
changed violently.</strong> On Monday morning they had <b>14</b> markets in Confirmed Uptrend,
13 under pressure, 11 in downtrend and 11 in rally attempt. This morning it reads <b>6 &middot; 12
&middot; 26 &middot; 5</b>. <strong>Twenty-six of the forty-nine markets they track are now in
Downtrend</strong> &mdash; the United States, the United Kingdom, Japan, Germany, Canada, Australia,
Hong Kong, Singapore, South Korea, Taiwan. <strong>India is one of six left in Confirmed
Uptrend</strong>, alongside Mexico, Pakistan, Peru, Qatar and the UAE. A tape that is the last one
standing is not the same thing as a strong one.</p>
<p>What they report from overnight: <b>Dow +423.39 to 50,018.70</b>, but <b>S&amp;P 500 &minus;0.5%
to 7,201.09</b> and <b>Nasdaq &minus;1.5% to 23,733.54</b> as AI names retreated again.
<b>Asia-Pacific ex-Japan fell 2.3%</b> on Wednesday with <b>South Korea down as much as 5.3%</b>, as
Washington prepared findings from an excess-capacity trade probe covering sixteen partners.
<b>US consumer confidence jumped to 103.3 from 91.9</b>, the highest since January 2025 against a
92.5 forecast, which is feeding December rate-hike bets. <b>Brent $90.97</b> (&minus;43 cents),
<b>spot gold $3,544.54</b> (&minus;0.3%).</p>
<p><strong>Their stated driver for India is flow, not earnings:</strong> foreign investors have bought
<b>a record $14.28bn of Indian shares in November</b>, rotating out of global AI names, with US tariff
risk the standing caveat. <b>That is the same flow this service measured over 166 months and found no
predictive edge in</b>, which is why it is recorded here and not acted on.</p>
<p><strong>The Buy Watchlist is ten names this morning</strong>, read off the mail body rather than any
parser &mdash; Monday&rsquo;s eight, plus <b>ITD Cementation India</b> and <b>PNB Housing Finance</b>:
Raghav Productivity Enhancers, Rubicon Research, Acutaas Chemicals, Sudeep Pharma,
<b>Lenskart Solutions</b>, <b>MCX</b>, Nykaa, Union Bank of India, ITD Cementation, PNB Housing.
<strong>Lenskart and MCX are still ours rather than theirs</strong> &mdash; one held in all three
accounts near its stop, one stopped out on Monday.</p>
<p class="note"><strong>Their advice is unchanged and we are still not taking it.</strong> The mail
repeats Monday&rsquo;s line in the same words &mdash; focus on leadership, <b>add exposure
progressively</b>, stay disciplined. <strong>The disagreement is now in its seventh session and it is
worth stating plainly:</strong> MarketSmith reads the index and tells you to add; this page reads how
many stocks are participating and refuses. On Monday the index fell 1.75% on eleven advances against
thirty-nine declines, which is what the second reading had been warning about for a week.
<b>A gap-up open changes neither reading</b> &mdash; breadth is computed from closes, and there has not
been one since Monday. <strong>Entries stay blocked and nothing on this page may be placed.</strong></p>

<h3>MarketSmith, 23 November 17:17 &mdash; read in full</h3>
<p><strong>Monday evening&rsquo;s Big Picture &mdash; the last one written against a real
session.</strong> Nothing came on Tuesday because the market was shut, and Wednesday&rsquo;s
pre-market mail is the section above.</p>
<p><strong>Their Market Pulse is CONFIRMED UPTREND with the distribution count up from two to
three</strong>, because Monday itself qualified: the Nifty fell <b>1.75% to 25,349.65</b> on volume
<b>21.17% higher at 518.92m</b>, with <b>11 advances against 39 declines</b>. It opened at 25,929.15
and closed barely above its own low. It remains <b>4.27% above its 21-day average</b>, <b>7.85% above
the 50-day</b> and <b>3.82% below the 52-week high</b> &mdash; which is the shape of a pullback inside
an uptrend rather than a break of one. <strong>They say in terms that a higher count, or a breach of
key support, takes them to Uptrend Under Pressure.</strong></p>
<p>Their sector block reads <strong>Confirmed Uptrend</strong> for Bank, Pharma, Financial Services,
FMCG, Realty, Energy, Auto, Media and Consumer Durables, and <strong>Uptrend Under Pressure</strong>
for <b>Metal and IT</b>. <b>We are stricter on three of those</b> &mdash; Energy, Metal and IT &mdash;
and the gate uses ours.</p>
<p><strong>The Buy Watchlist is eight names</strong>, read off the mail body rather than any parser:
<b>Raghav Productivity Enhancers</b>, <b>Rubicon Research</b>, <b>Acutaas Chemicals</b>,
<b>Sudeep Pharma</b>, <b>Lenskart Solutions</b>, <b>MCX</b>, <b>Nykaa</b> and
<b>Union Bank of India</b>. <strong>Two of those eight are already our problem rather than our
opportunity:</strong> we hold LENSKART in all three accounts, 1.8% above its stop, and MCX is the
name we were stopped out of on Monday with an add still resting 8.8% higher in Ram.</p>
<p><strong>No change to the model portfolio</strong>, which closed <b>+0.24%</b>: COFORGE +2.66,
CORONA +2.36, ATHERENERG +2.26, KARURVYSYA +1.88, TITAN +1.30, SHRIPISTON +0.96, NAVINFLUOR +0.76,
TIPSMUSIC &minus;0.35, RADICO &minus;0.61, INDHOTEL &minus;0.66, <b>SONACOMS &minus;0.73</b>,
TVSMOTOR &minus;1.35, WELCORP &minus;1.47, GROWW &minus;3.61.</p>
<p class="note">Their improving industry groups, ranks under 40, with the names they attach:
Security/Safety <b>rank 3</b> (CPPLUS &mdash; which is one of our resting entries), Retail-Specialty
<b>6</b> (LENSKART), Medical-Ethical Drugs 7, Food-Dairy 10, Computer-Hardware 11 (REDINGTON),
Medical-Supplies 12 (EMCURE), Machinery-Materials Handling 13 (CRAFTSMAN), Retail-Internet 15,
Airline 17 (INDIGO), Media-Radio/TV 19, Leisure-Lodging 20, Leisure-Movies 21 (PVRINOX &mdash; which
we hold &mdash; SAREGAMA, TIPSMUSIC), Banks-Money Center 24, Consumer Products-Electronic 25,
Jewelry 26. <strong>Two of our twelve open names and one of our resting entries sit in groups
MarketSmith calls improving</strong>, which is worth exactly as much as the gate allows: nothing can
be bought while breadth is shut.</p>
"""



PREMARKET_2026_11_26 = """
<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Thursday 26 November, written before the open on Wednesday&rsquo;s close. <strong>The Nifty rose 1.85% to 25,819.25 &mdash; its best session in weeks &mdash; and the market got narrower, not broader.</strong> The share of the scanned universe holding above its own 20-day average fell again, to <b>42.52%</b> against a five-session mean of <b>56.90%</b>. That is the <strong>lowest breadth reading this page has ever recorded</strong>, lower than Monday&rsquo;s 46.15%, and it is the <strong>eighth consecutive session</strong> on which the market half our setups live in has failed its own breadth test.</p>
<p class="sub">Against that: <strong>78.0% of the Nifty 50 closed above its own 20-day average</strong>, and <strong>43 of the 50 are above their 50-day average</strong>. Forty-two of the fifty rose on Wednesday against eight that fell. On the same day, <b>the Smallcap 100 fell 0.44%</b>.</p>
<p class="note"><strong>Both of those numbers are now on this page, side by side, for the first time.</strong> Until today the report carried one breadth line, computed across everything scanned, and it has been saying &ldquo;no&rdquo; for eight sessions while the index printed green days. The second line, computed over the Nifty 50 alone, is what the index has actually been doing. <b>A 35-point gap between the two is not a market with one story in it.</b> Nothing was bought on this reading and nothing is wired to it &mdash; it is being recorded first and judged later, which is the rule here for any new measurement.</p>

<h3 class="sub" id="pre-gates">The two gates</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>42.52%</b> above their 20-day average, against a five-session mean of <b>56.90%</b> &mdash; a <b>14.4-point</b> shortfall, the widest yet</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l">Nifty 50 in a <b>Confirmed Uptrend</b>, one distribution day, day 23 of the advance from the 2 November follow-through. MarketSmith agrees &mdash; their count is three</td><td class="l pass"><span>OPEN</span></td></tr>
</tbody></table></div>
<p class="note"><strong>One gate open, one shut, so nothing is bought.</strong> This is the eighth session in a row in that state. It is worth being precise about what is being refused: not a bad index, not a downtrend &mdash; the index gate has been open throughout &mdash; but a market in which <b>fewer than half the names we would choose from are holding their own short-term average</b>. Entries also remain <strong>halted by hand</strong>, separately from either gate, from Monday&rsquo;s review. Trailing stops, exits and reconciliation continue to run; stopping entries is not stopping protection.</p>
<p class="note">The ten readings behind that first row, newest first: <b>42.52%</b> (vs 56.90) &middot; 46.15 (60.66) &middot; 46.15 (60.66) &middot; 53.59 (65.13) &middot; 60.25 (68.29) &middot; 59.52 (70.35) &middot; 65.79 (69.65) &middot; 65.11 (69.42) &middot; <span class="pass">74.94 (65.42)</span> &middot; <span class="pass">75.95 (62.65)</span>. <b>The last two green readings are 12 and 13 November.</b> The deterioration has been continuous since, and Wednesday&rsquo;s 1.85% index day did not interrupt it.</p>
<h3 class="sub" id="pre-indices">What Wednesday actually did</h3>
<p class="sub">MarketSmith&rsquo;s sector moves for the <strong>25 November</strong> session, as their
evening Big Picture prints them. <strong>Twelve of fifteen sectors closed green</strong> &mdash; the
mirror image of Monday, when only three did.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>25 Nov move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Nifty FMCG</b></td><td class="pass">+3.79%</td><td class="l">the best sector of the day, with <b>HINDUNILVR +6.08%</b> and <b>NESTLEIND +4.03%</b> inside it</td></tr>
<tr><td class="l">Pharma &middot; Healthcare</td><td class="pass">+2.38% &middot; +2.13%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>Private Bank &middot; Financial Services &middot; Bank</b></td><td class="pass">+2.21% &middot; +2.17% &middot; +1.79%</td><td class="l"><b>the banks took back most of Monday&rsquo;s 3.17% fall in one session</b></td></tr>
<tr><td class="l">Auto &middot; IT &middot; PSE</td><td class="pass">+1.16% &middot; +1.12% &middot; +1.03%</td><td class="l">&mdash;</td></tr>
<tr><td class="l">PSU Bank &middot; Energy &middot; Realty</td><td class="pass">+0.37% &middot; +0.04% &middot; +0.02%</td><td class="l">green, but barely</td></tr>
<tr><td class="l">Consumer Durables</td><td class="bad">&minus;0.13%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>Nifty Metal</b></td><td class="bad">&minus;2.04%</td><td class="l">down again &mdash; <b>TATASTEEL &minus;2.27%</b>, <b>HINDALCO &minus;1.17%</b>, <b>JSWSTEEL &minus;0.72%</b>. Two heavy down sessions in a row for the worst-rated sector on our own map</td></tr>
<tr><td class="l"><b>Nifty Media</b></td><td class="bad">&minus;4.44%</td><td class="l">the worst sector of the day by a distance</td></tr>
<tr><td class="l"><b>Midcaps &middot; Smallcaps</b></td><td class="l"><span class="pass">+0.30%</span> &middot; <span class="bad">&minus;0.44%</span></td><td class="l"><b>This is the row that matters.</b> The Nifty rose 1.85%; midcaps managed +0.30% and <b>smallcaps fell</b>. Monday&rsquo;s one session of broad-market outperformance did not repeat</td></tr>
</tbody></table></div>
<p class="note"><strong>Read the last row against the first line of this page.</strong> Wednesday was
a <b>42-advance, 8-decline session inside the Nifty 50</b> &mdash; about as broad as a large-cap day
gets &mdash; and on the same day the <b>smallcap index fell</b>. That is not a contradiction, it is
the whole story of this market in one line: <strong>the breadth that exists is large-cap breadth,
and the half of the market this service&rsquo;s setups live in did not take part.</strong>
<b>That is exactly why there are two breadth readings on this page from today</b> &mdash; see below.
Biggest Nifty gainers: HINDUNILVR +6.08%, TATACONSUM +4.66%, HDFCLIFE +4.58%, NESTLEIND +4.03%,
INDIGO +3.57%, TRENT +3.48%, HDFC Bank +3.47%, ICICI +3.44%, Bajaj Finance +3.27%. Biggest fallers:
Tata Steel &minus;2.27%, Max Health &minus;1.22%, Hindalco &minus;1.17%, JSW Steel &minus;0.72%,
Shriram Finance &minus;0.60%.</p>

<h3 class="sub" id="pre-largecap">New on this page: a second breadth reading, and a large-cap board</h3>
<p class="note"><strong>Three things were added to this report overnight, and this is the first
morning they appear.</strong> The first is a <b>second market-breadth line computed over the Nifty 50
alone</b>, drawn beside the existing one, which is computed over the whole scanned universe. The two
have been telling different stories for three weeks and until today the page only carried one of
them. The second is a <b>large-cap board</b>: every Nifty-50 name trading above its own 50-day
average, with how far it sits from its 20-day and 10-day averages, how far it is below its own
52-week high, its sector and its latest headline, <b>ranked nearest its own high first</b>. The
third is a <b>candle chart for each of those names</b>, drawn the same way the TIS setups are drawn.
<strong>None of it is a buy list and none of it is wired to the gate.</strong> It is there to be
measured first: the rule here is that a reading earns a gate only after it has been recorded long
enough to be tested, and this one has one day of history. The index membership is NSE&rsquo;s own
<b>ind_nifty50list.csv</b>, read on 26 November, and the page says so rather than guessing at
&ldquo;the fifty largest&rdquo;.</p>
<h3 class="sub" id="pre-regime">Where each index and sector stands, on our own count</h3>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>dist. days</th><th class="l">our status</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Nifty 50</b></td><td>1</td><td class="l pass"><span>Confirmed Uptrend</span></td><td class="l">day 23, from the 2 November follow-through. MarketSmith also Confirmed Uptrend, their count 3</td></tr>
<tr><td class="l">Nifty Next 50</td><td>2</td><td class="l pass"><span>Confirmed Uptrend</span></td><td class="l">day 22, same follow-through date</td></tr>
<tr><td class="l">Midcap 150</td><td>2</td><td class="l pass"><span>Confirmed Uptrend</span></td><td class="l">day 22</td></tr>
<tr><td class="l"><b>Smallcap 100</b></td><td><b>8</b></td><td class="l warn"><span>Rally Attempt</span></td><td class="l"><b>Eight distribution days, up from seven, and it has never confirmed.</b> Day 22 of an attempt that has not produced a follow-through. This is the index our setups actually come from</td></tr>
</tbody></table></div>
<p class="note"><strong>The four rows disagree, and the disagreement is the point.</strong> Three large-cap indices are in confirmed uptrends; the small-cap index has been attempting a rally for twenty-two sessions without confirming it, and is accumulating distribution while it does. Sector-by-sector on our own count: <b>banks, PSU banks, consumer durables and FMCG are clean</b> at zero distribution days; auto, healthcare, pharma and realty carry one each. <b>IT and metal carry nine each</b> and <b>energy and media six each</b> &mdash; all four on Rally Attempt rather than confirmed.</p>
<p class="note"><strong>Four open disagreements with MarketSmith, unchanged from Monday and still unresolved.</strong> They read <b>energy</b> and <b>media</b> as Confirmed Uptrends where we read Rally Attempts; they read <b>IT</b> and <b>metal</b> as Uptrend Under Pressure where we read Rally Attempt on nine distribution days each. Our reading is the stricter one in all four and ours is what the service obeys. <b>Which reading should bind when the two disagree is a decision that has been put to Divyansh and not yet taken</b>, and it is recorded here each morning until it is.</p>

<h3 class="sub" id="pre-today">What the overnight scans found</h3>
<div class="scroll"><table><thead><tr><th class="l">scan</th><th class="l">what came back</th><th class="l">result</th></tr></thead><tbody>
<tr><td class="l"><b>Daily</b></td><td class="l"><b>1,063 names scanned</b>, 604 with a stop that could be derived, 34 clearing seven of the eight checks, <b>28 cleared all of them</b></td><td class="l warn"><span>28, none placeable</span></td></tr>
<tr><td class="l">Weekly</td><td class="l">578 candidates</td><td class="l"><span>0</span></td></tr>
<tr><td class="l">ETF &middot; ETF weekly</td><td class="l">18 and 19 funds</td><td class="l"><span>0 &middot; 0</span></td></tr>
<tr><td class="l">The other two</td><td class="l">Both ran overnight; neither is on the list of strategies this service places from</td><td class="l faint"><span>reporting only</span></td></tr>
</tbody></table></div>
<p class="note">The 28 that cleared every check, which is the longest such list in a fortnight: CUPID, TFCILTD, FREDUN, RPEL, KRISHANA, SHADOWFAX, TIMEX, SHIVAUM, GLAND, DIVISLAB, SHUKRAPHAR, KPL, RAYMOND, SBC, GCSL, MBAPL, GLOBAL, UNITEDPOLY, SAILIFE, PVRINOX, LENSKART, PTCIL, LUMAXTECH, NAVINFLUOR, ISFT, ASKAUTOLTD, LTTS, PDSL. <strong>None of them will be bought today.</strong> Six are names already held. The market-wide reading above refuses the lot of them, and entries are halted by hand on top of that. <b>Twenty-eight clean setups on the day breadth printed its lowest reading on record is itself the thing to notice</b> &mdash; individual charts keep setting up while the market underneath them keeps thinning, which is the configuration that produced the losses this halt followed.</p>
<p class="note">Separately, the running record of what the refusals cost now holds <b>325 setups</b> that were refused and then tracked: <b>169 never traded through their trigger at all</b>, 30 would have been stopped out, 126 would still be open, 22 have no bars yet. That record is kept so the refusal rule can eventually be judged on measurement rather than on how it feels during a week like this one.</p>

<h3 class="sub" id="pre-risk">The open book, and what is closest to being stopped out</h3>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>position</th><th>to its stop</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>SONACOMS</b></td><td class="bad">&minus;3.9%</td><td class="bad"><b>1.3%</b></td><td class="l"><b>The tightest in the book.</b> One ordinary down session takes it out. MarketSmith holds it too, and marked it &minus;0.32% on Wednesday</td></tr>
<tr><td class="l">ROSSTECH</td><td class="bad">&minus;5.1%</td><td class="warn">2.3%</td><td class="l">&mdash;</td></tr>
<tr><td class="l">LENSKART</td><td class="bad">&minus;1.9%</td><td class="warn">2.6%</td><td class="l">On MarketSmith&rsquo;s buy watchlist this morning, and in their rank-8 industry group, while sitting 2.6% above our stop</td></tr>
<tr><td class="l">CUPID</td><td class="pass">+5.9%</td><td class="l">stop at cost</td><td class="l">The stop has been trailed to the entry price &mdash; the position can no longer lose money</td></tr>
<tr><td class="l">AARTIPHARM &middot; PVRINOX</td><td class="pass">+4.9% &middot; +4.9%</td><td class="l">&mdash;</td><td class="l">The two best open positions</td></tr>
<tr><td class="l">RATNAVEER &middot; SBC</td><td class="pass">+5.8% &middot; +2.3%</td><td class="l">&mdash;</td><td class="l">&mdash;</td></tr>
</tbody></table></div>
<p class="note"><strong>33 positions are open across the three accounts, 14 of them on stops that have already been trailed up.</strong> Two rows carry no stop at all and <b>both are LIQUIDCASE</b> &mdash; the parking fund, which never carries one and is not a trade. That is worth stating plainly rather than leaving a &ldquo;no stop&rdquo; count on the page to read as an alarm: <b>there is no unprotected equity position in the book.</b></p>
<p class="note"><strong>Two things on the book are open and waiting on Divyansh, not on the market.</strong> First, <b>PTCIL filled on 25 November in the akul account alone</b> &mdash; a single share at 24,675, against 24,453 when the book was read this morning. Every other name in the book is held in all three accounts at each account&rsquo;s own size, so a one-account fill is a break in that rule and is being flagged rather than quietly corrected. It is not unprotected: a stop is resting against it, structurally placed at 23,461. Second, <b>SHUKRAMED has no usable price series</b> this morning, so its rows show no last price, no move and no chart anywhere on this page; the position itself is unaffected, the display is not.</p>
<h3>MarketSmith, 25 November &mdash; both mails read in full</h3>
<p><strong>The evening Big Picture, 16:52.</strong> Their Market Pulse is
<strong>CONFIRMED UPTREND</strong> with the distribution count at <b>three</b>, unchanged from
Monday evening &mdash; Wednesday was an up day on higher volume, which adds nothing to a
distribution count. The Nifty rose <b>1.85% to 25,819.25</b>, opening at 25,658.35 against Monday&rsquo;s
25,349.65 close, high 25,951.65, low 25,619.00, on volume <b>2.74% higher at 533.14m</b>, with
<b>42 advances against 8 declines</b>. The Sensex rose 1.82% to 83,938.28. It closed
<b>5.47% above its 21-day average</b>, <b>9.55% above the 50-day</b> and
<b>2.10% below its 52-week high</b> &mdash; against 4.27%, 7.85% and 3.82% on Monday, so one session
undid most of the pullback and then some. <b>Midcap 100 +0.30%, Smallcap 100 &minus;0.44%.</b></p>
<p>Their sector block for the session: FMCG <b>+3.79%</b>, Pharma +2.38%, Private Bank +2.21%,
Financial Services +2.17%, Healthcare +2.13%, Bank +1.79%, Auto +1.16%, IT +1.12%, PSE +1.03%,
PSU Bank +0.37%, Energy +0.04%, Realty +0.02%; against Media <b>&minus;4.44%</b>, Metal
<b>&minus;2.04%</b> and Consumer Durables &minus;0.13%.</p>
<p><strong>No change to the model portfolio, which closed &minus;0.93%</strong> on a day the index
rose 1.85% &mdash; worth noticing on its own: CORONA +3.37, TVSMOTOR +1.81, RADICO +1.35,
GROWW +0.47, TITAN +0.14, INDHOTEL &minus;0.24, SHRIPISTON &minus;0.31, SONACOMS &minus;0.32,
KARURVYSYA &minus;1.39, WELCORP &minus;1.64, NAVINFLUOR &minus;1.95, COFORGE &minus;3.84,
TIPSMUSIC &minus;5.00, ATHERENERG &minus;5.42. <b>Eleven of fourteen names fell on a day the Nifty
gained 1.85%.</b> Their own book is positioned where the money was not.</p>
<p class="note">Their improving industry groups, ranks under 40, with the names they attach:
Medical-Ethical Drugs <b>rank 5</b> (CORONA, ALIVUS), Retail-Specialty <b>8</b> (LENSKART &mdash;
which we hold), Food-Dairy 9, Medical-Supplies 11 (EMCURE), Computer-Hardware 12 (REDINGTON),
Leisure-Lodging 15 (INDHOTEL, THELEELA, LEMONTREE), Airline 16 (INDIGO), Retail-Internet 20
(ETERNAL, ZETWERK, CARTRADE), Leisure-Movies 21 (PVRINOX &mdash; which we hold &mdash; SAREGAMA,
TIPSMUSIC), Consumer Products-Electronic 22 (LGEINDIA), Media-Radio/TV 23, Jewelry 24,
Medical-Products 26, Banks-Money Center 27, Consumer Services-Education 28. <b>Security/Safety has
dropped out of the under-40 list</b>, which it led at rank 3 on Monday &mdash; that is the group
CPPLUS sits in.</p>
<p><strong>The 09:00 pre-market mail, same day.</strong> GIFT Nifty was <b>25,754 at 08:15</b> before
the open. The line worth keeping from it: <strong>FIIs bought a record $14.28 bn of Indian shares in
November</strong>. Their <strong>Buy Watchlist ran to ten names</strong>, read off the mail body
rather than any parser &mdash; Raghav Productivity Enhancers, Rubicon Research, Acutaas Chemicals,
Sudeep Pharma, Lenskart Solutions, Multi Commodity Exchange of India, FSN E-Commerce (Nykaa),
Union Bank of India, ITD Cementation India and PNB Housing Finance. <b>Two of those are already our
problem rather than our opportunity</b>: we hold LENSKART, and MCX is the name we were stopped out
of on Monday. Their global board has <strong>India in a Confirmed Uptrend with only five other
countries</strong>, against <b>26 in a Downtrend, the United States among them</b>.</p>
<p class="note"><strong>A note on the evening mail&rsquo;s own digest.</strong> The parser-written
summary line at the top of that message reads &ldquo;BUY WATCHLIST (23)&rdquo;, which is wrong &mdash;
the body lists ten. <b>This is the reason every one of these mails is read as prose and never from a
parser</b>, including parsers written here. A quiet field or a wrong count in a digest is not
evidence of anything; the body is.</p>
<h3 class="sub" id="pre-morning-26">09:10, before the open &mdash; the pre-market mail, read in full</h3>
<p class="sub">MarketSmith&rsquo;s pre-market note is stamped <b>08:30</b> and arrived at <b>08:59</b>. <strong>Market Pulse unchanged: Confirmed Uptrend, three distribution days.</strong></p>
<p><strong>GIFT Nifty was 26,043 at 08:15</strong>, a 118-point premium to the previous futures close and about <b>224 points above Wednesday&rsquo;s cash close of 25,819.25</b>. On their reading that points to a <b>positive Thursday open</b>. Overnight, the <b>Dow rose 164.25 points to 50,182.95</b> while the <b>S&amp;P 500 fell 0.3% to 7,182.78</b> and the <b>Nasdaq fell 0.6% to 23,585.80</b> on continued AI selling &mdash; an American session that went two ways at once. Asia ex-Japan rose 0.6%, <b>Japan&rsquo;s Nikkei +1.6%</b> and <b>South Korea +1.9%</b>.</p>
<p><strong>The macro line worth keeping.</strong> US October core PCE inflation <b>accelerated to 3.3%</b>, above expectations, and third-quarter GDP growth was <b>revised up to 4.3%</b>. Their read is that the pair strengthens expectations of a <b>December rate increase</b>; gold fell toward <b>$3,550</b> on the same news. Renewed Middle East tension is pushing oil-supply worry back into the frame.</p>
<p class="note"><strong>And the one that matters to this market today: the United States has proposed tariffs of up to 25% on Indian goods, reducible to 17% if the two countries conclude a trade agreement.</strong> That is a live headline sitting underneath a gap-up open, and it is the kind of thing that decides whether a strong opening print survives the session.</p>
<p>Stock-specific, as they list it: <b>Wipro</b>&rsquo;s bp finance-operations partnership is reported at over <b>$500m</b>, moving roughly 3,000 employees across India, Hungary and Malaysia. <b>Siemens Energy India</b> Q4 net profit <b>+81.4% to &#8377;653 crore</b>, revenue +30.5% to &#8377;3,453 crore, margin 23.8% against 18.1%. <b>Schaeffler AG</b> is reported to be planning a block sale of up to <b>6% of Schaeffler India, about &#8377;3,188 crore</b>. <b>Lupin</b> has USFDA clearance for single-dose Dalbavancin. In <b>Global Health</b>, Temasek sold 2.4% at &#8377;1,460 a share with HDFC MF, Norges and SBI MF on the other side. Orders: Diamond Power Infra &#8377;488 crore, Atlanta Electricals &#8377;523 crore from APTRANSCO, KSB a boiler feed-pump package for JSW&rsquo;s Salboni plant, Juniper Green a 150 MW wind-solar hybrid PPA with NTPC.</p>
<p class="note"><strong>Their buy watchlist is the same ten as yesterday</strong> &mdash; Raghav Productivity Enhancers, Rubicon Research, Acutaas Chemicals, Sudeep Pharma, <b>Lenskart Solutions</b>, MCX, FSN E-Commerce (Nykaa), Union Bank of India, ITD Cementation India, PNB Housing Finance. Two of those remain our own problem rather than our opportunity: <b>we hold LENSKART</b>, which sits 2.6% above its stop this morning, and <b>MCX</b> is the name we were stopped out of on Monday. Their global board still has <b>India in a Confirmed Uptrend with only five other countries</b>, against <b>twenty in Downtrend</b> &mdash; Japan, Germany, China and South Korea among them &mdash; and <b>thirteen in Rally Attempt, the United States among those</b>.</p>
<p class="note"><strong>What this does not change.</strong> A gap-up open is not breadth. Yesterday&rsquo;s 1.85% index day was built on fifty stocks while the smallcap index fell, and the reading at the top of this page &mdash; <b>42.52% against a five-session mean of 56.90%</b> &mdash; is computed from Wednesday&rsquo;s close and stands whatever the first print does. <b>Nothing is bought today.</b> Entries remain halted by hand as well as refused by the reading.</p>

<h3 class="sub" id="pre-defect-26">A defect found in the book this morning, not yet fixed</h3>
<p class="note"><strong>SBC&rsquo;s protective stops rest for more shares than the accounts hold, in all three accounts.</strong> t-default holds <b>6,742</b> with stop orders covering <b>10,113</b>; akul holds <b>865</b> against <b>1,241</b>; t-ramprasad holds <b>1,396</b> against <b>2,094</b>. That is roughly <b>1.44&times; the holding in each</b>, and the shape is the same everywhere: a second stop leg is resting against shares that are not there. The position is over-protected rather than naked, which is the better of the two failures &mdash; but if both legs were to fire in one move, each account would sell more than it owns.</p>
<p class="note"><b>Nothing has been cancelled.</b> Live orders are not touched without Divyansh saying so, and a stop that is too large is not an emergency in the way a missing one would be. It is written here, and on his list, to be decided rather than quietly corrected. Separately, all three accounts show a gap between the LIQUIDCASE the broker reports and the quantity this service records &mdash; 36,920 against 31,902, 3,869 against 145, and 2,522 against 493. The parking fund is not a trade and carries no stop by design; the mismatch is a bookkeeping fault and is listed with the rest.</p>
"""

PREMARKET_2026_11_27 = """
<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Friday 27 November, written before the open on Thursday&rsquo;s close. <strong>The Nifty added 0.25% to 25,884.50 &mdash; a ten-month high &mdash; on volume 28.90% lower than the day before, and with 28 of its own fifty members falling.</strong> Breadth across the scanned universe came back to <b>43.76%</b> above their own 20-day average, against a five-session mean of <b>52.27%</b>. That is better than Wednesday&rsquo;s record low of 42.52%, and it is still an <b>8.5-point shortfall</b>. It is the <strong>ninth consecutive session</strong> the market half our setups live in has failed its own breadth test.</p>
<p class="sub">An index at a ten-month high, made on falling volume, with more of its members down than up, is a narrow print rather than a strong one. <b>Midcaps rose 0.32% and smallcaps 0.74%</b> on the same day, which is the first session in a while the broad market has outpaced the index &mdash; one session, and not yet a turn.</p>

<h3 class="sub" id="pre-gates">The two gates</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>43.76%</b> of <b>882</b> names above their 20-day average, against a five-session mean of <b>52.27%</b> &mdash; an <b>8.5-point</b> shortfall</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l">Nifty 50 <b>4.41% above its own 20-day average</b> and 7.14% above the 50-day, in a <b>Confirmed Uptrend</b>, day 24 from the 2 November follow-through. MarketSmith agrees &mdash; their distribution count fell from three to <b>two</b></td><td class="l pass"><span>OPEN</span></td></tr>
</tbody></table></div>
<p class="note"><strong>One gate open, one shut, so nothing is bought &mdash; the ninth session in a row in that state.</strong> Entries are also <strong>halted by hand</strong>, separately from either gate, since Monday&rsquo;s review. Trailing stops, exits and reconciliation are meant to keep running regardless; <b>this morning several of them are not, and that is the first thing on this page that needs a decision</b> &mdash; see the last section.</p>
<p class="note">The ten readings behind the first row, newest first: <b>43.76%</b> (vs 52.27) &middot; 42.52 (56.90) &middot; 46.15 (60.66) &middot; 46.15 (60.66) &middot; 53.59 (65.13) &middot; 60.25 (68.29) &middot; 59.52 (70.35) &middot; 65.79 (69.65) &middot; 65.11 (69.42) &middot; <span class="pass">74.94 (65.42)</span>. <b>The last green reading is 12 November.</b> Thursday stopped the slide without reversing it: the level rose a point and the five-session mean it is measured against fell four, which is what narrows the gap &mdash; <b>the test got easier faster than the market got better.</b></p>

<h3 class="sub" id="pre-indices">What Thursday actually did</h3>
<p class="sub">MarketSmith&rsquo;s sector moves for the <strong>26 November</strong> session, as their evening Big Picture prints them.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>26 Nov move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Nifty IT</b></td><td class="pass">+3.66%</td><td class="l">the day&rsquo;s whole story &mdash; <b>HCLTECH +6.42%</b>, <b>TCS +4.89%</b>, <b>INFY +4.69%</b>, <b>TECHM +2.97%</b>. Four of the five biggest Nifty gainers were IT</td></tr>
<tr><td class="l"><b>Nifty Realty</b></td><td class="pass">+3.27%</td><td class="l">second best, after two flat sessions</td></tr>
<tr><td class="l">Metal &middot; Energy &middot; Pharma</td><td class="pass">+1.17% &middot; +0.58% &middot; +0.45%</td><td class="l">metal green for the first time in three sessions</td></tr>
<tr><td class="l">Financial Services &middot; Bank</td><td class="bad">&minus;0.16% &middot; &minus;0.26%</td><td class="l">gave back a little of Wednesday&rsquo;s +2.17% and +1.79%</td></tr>
<tr><td class="l">Media &middot; Auto &middot; FMCG</td><td class="bad">&minus;0.34% &middot; &minus;0.69% &middot; &minus;0.94%</td><td class="l">FMCG down after Wednesday&rsquo;s +3.79% &mdash; the one-day leader became the three-day laggard</td></tr>
<tr><td class="l"><b>Nifty Consumer Durables</b></td><td class="bad">&minus;1.33%</td><td class="l">the worst sector of the day</td></tr>
<tr><td class="l"><b>Midcaps &middot; Smallcaps</b></td><td class="l"><span class="pass">+0.32%</span> &middot; <span class="pass">+0.74%</span></td><td class="l"><b>Both beat the index for the first time in a week.</b> One session is not a rotation, and the breadth reading at the top of this page is computed from the same close</td></tr>
</tbody></table></div>
<p class="note"><strong>The internals contradict the headline, and that is worth saying plainly.</strong> The Nifty closed at a ten-month high, <b>1.85% below its 52-week high</b>, <b>4.64% above its 21-day average</b> and <b>9.46% above its 50-day</b> &mdash; and it did it with <b>22 advancing against 28 declining</b> and <b>volume 28.90% lower</b>. A handful of IT heavyweights carried the index while most of it drifted. Biggest Nifty fallers: Asian Paints &minus;2.98%, Bajaj Finance &minus;2.96%, Shriram Finance &minus;2.84%, Nestl&eacute; &minus;2.81%, Bajaj Finserv &minus;2.03%.</p>

<h3 class="sub" id="pre-regime">Where the two readings stand against each other</h3>
<p class="note">On our own count the Nifty 50 remains in a <b>Confirmed Uptrend</b>, and so does MarketSmith&rsquo;s &mdash; the follow-through both are counting from is <b>2 November</b>, and their distribution count fell to two on Thursday. Over the last 48 sessions the two readings have agreed on <b>24 of them, exactly half</b>. The most recent disagreements were <b>17, 16 and 13 November</b>, when we read Downtrend or Uptrend Under Pressure and MarketSmith read Confirmed Uptrend &mdash; ours the stricter reading each time, and ours is what the service obeys. <b>Which should bind when the two disagree is still an open decision for Divyansh.</b></p>
<p class="note">MarketSmith&rsquo;s own sector board for Thursday has <b>Bank, Pharma, Financial Services, FMCG, Realty, Energy, Auto, Media and Consumer Durables in Confirmed Uptrends</b>, and <b>Metal and IT in Uptrend Under Pressure</b> &mdash; IT marked under pressure on the day it rose 3.66%, which is what a distribution count does to a one-day move.</p>

<h3 class="sub" id="pre-risk">The open book, and what is closest to being stopped out</h3>
<p class="sub">Read live from all three brokers at <b>07:52</b>. <b>&#8377;74.47 lakh held, nothing resting to be spent, &#8377;17,039 free cash across the three.</b> Thirty-three rows: thirty equity positions and the three parking funds.</p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>position</th><th>to its stop</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>SONACOMS</b></td><td class="bad">&minus;4.1%</td><td class="bad"><b>5.9%</b></td><td class="l"><b>The tightest in the book, and the worst position in it.</b> It was 1.3% from its stop yesterday morning &mdash; Thursday&rsquo;s session bought it room, it did not fix it</td></tr>
<tr><td class="l">LENSKART</td><td class="bad">&minus;2.4%</td><td class="warn">7.1%</td><td class="l">Still on MarketSmith&rsquo;s buy watchlist while sitting under water for us</td></tr>
<tr><td class="l">SBC</td><td class="pass">+2.0%</td><td class="warn">8.3%</td><td class="l">The name with the stop defect below</td></tr>
<tr><td class="l">PVRINOX &middot; ROSSTECH</td><td class="l"><span class="pass">+0.6%</span> &middot; <span class="bad">&minus;1.9%</span></td><td class="l">10.1% &middot; 10.2%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>CUPID</b></td><td class="pass">+7.3%</td><td class="l">11.4%</td><td class="l">The best large position in the book</td></tr>
<tr><td class="l">SHUKRAMED &middot; TFCILTD</td><td class="l"><span class="pass">+8.9%</span> &middot; <span class="pass">+1.1%</span></td><td class="l">12.8% &middot; 12.0%</td><td class="l"><b>SHUKRAMED has a priceable series again this morning</b> &mdash; it had none yesterday, so its rows were blank across the whole page. That display fault is gone</td></tr>
<tr><td class="l">GCSL &middot; AARTIPHARM &middot; RATNAVEER</td><td class="l"><span class="pass">+3.4%</span> &middot; <span class="pass">+3.9%</span> &middot; <span class="pass">+5.9%</span></td><td class="l">13.2% &middot; 14.9% &middot; 15.1%</td><td class="l">The three furthest from trouble</td></tr>
</tbody></table></div>
<p class="note"><strong>Combined, the equity book is up about &#8377;51,400 unrealised</strong> &mdash; &#8377;36,900 in t-default, &#8377;9,900 in t-ramprasad, &#8377;4,600 in akul &mdash; with a further <b>&#8377;32,400 on the parked LIQUIDCASE</b>. <b>Nine of the twelve names are green.</b> The three that are not are SONACOMS, LENSKART and ROSSTECH, and they are also the three closest to their stops, which is how it should look.</p>
<p class="note"><strong>Three breaks in the rule that every account holds the same names, all of them old and all of them flagged rather than corrected.</strong> <b>PTCIL</b> is held in <b>akul alone</b> (one share, filled 25 November). <b>RATNAVEER</b> and <b>TFCILTD</b> are held in <b>t-ramprasad alone</b> &mdash; both bought there on Divyansh&rsquo;s own instruction. All three carry resting stops. Nothing is being evened up without him saying so.</p>

<h3 class="sub" id="pre-stops-27">The SBC stop defect, re-read &mdash; and yesterday&rsquo;s version of it was wrong</h3>
<p class="note"><strong>Yesterday this page said SBC&rsquo;s protective stops rested at the broker for roughly 1.44&times; the shares held in each account. Read again this morning against the brokers themselves, that is not what is there.</strong> The <b>orders actually resting at each broker sum exactly to the holding</b>: t-default 3,371 + 3,371 against 6,742 held; akul 489 + 376 against 865; t-ramprasad 698 + 698 against 1,396. <b>What is 1.44&times; too large is this service&rsquo;s own record of those stops</b>, which carries a base leg equal to the full holding <em>plus</em> an add leg on top of it.</p>
<p class="note"><strong>So the fault is a bookkeeping fault, not a live-order fault</strong> &mdash; the better of the two, and the opposite way round from how it was reported yesterday. It is corrected here in the same place it was got wrong. The reason it was got wrong is the standing one: <b>a stop check that reads our own records is not a check of the broker</b>, and the two tables disagreed. Nothing has been cancelled or amended at any broker.</p>
<p class="note">Two smaller things from the same read. <b>SHUKRAMED&rsquo;s stop rests 4.3% lower in akul than in the other two accounts</b> &mdash; 75.29 against 78.51 and 78.66 &mdash; because akul&rsquo;s recorded structural level (79.25) is stale against its own average cost (83.46). The position is protected, just later than its siblings. And the <b>LIQUIDCASE record-versus-broker gap persists in all three accounts</b>: 36,920 held against 31,902 recorded, 3,869 against 145, 2,522 against 493. The parking fund is not a trade and carries no stop by design; the mismatch is bookkeeping and stays on the list.</p>

<h3 class="sub" id="pre-crons-27">&#9888; The protection jobs are still not running, and the failure counts grew overnight</h3>
<p class="note"><strong>This is the most important thing on the page and it is not about the market.</strong> The scheduled jobs that trail stops, book fills, reconcile positions against the brokers and process exits have been failing continuously since <b>25 November 10:31</b>. As of this morning: <b>book-policy-fills has failed 855 consecutive times</b> (585 yesterday), <b>trail-stop-losses 49</b> (35 yesterday), reconcile-positions 28, book-confirmed-fills 28, pyramid-adds 18, with advance-book-policy, exit-book-policy, exit-broken-stops and settle-exits all overdue as well. The overnight scan job has been silent for <b>134 hours</b>.</p>
<p class="note"><strong>The cause is known and it is ours.</strong> Halting entries was done with a blanket pause across all three accounts, and the jobs that protect the open book read that same pause as &ldquo;no account to work on&rdquo; and refuse to run. <b>Halting entries was never meant to halt protection.</b> The open positions are not unprotected &mdash; every one of them has a stop resting at its broker right now, which is what the section above confirms &mdash; but <b>nothing is moving those stops up as prices rise, and nothing is reconciling the book against the brokers automatically.</b> Both have been done by hand this week instead.</p>
<p class="note"><strong>The fix is one command and it is Divyansh&rsquo;s to give</strong>, not something to take unilaterally: lift the blanket pause so the protection jobs run again, and leave the separate entry halt in place so nothing is bought. The two are different switches and only one of them was meant to be thrown. This has now been on the page two mornings running.</p>
<p class="note"><strong>The trail was run by hand this morning, on all three accounts, at 08:42&ndash;08:46.</strong> Nine stops moved up: <b>GCSL 777.48&nbsp;&rarr;&nbsp;782.30</b> and <b>SBC 65.97&nbsp;&rarr;&nbsp;66.11</b> in every account, plus <b>PTCIL</b> and <b>SHUKRAMED</b> in akul and <b>RATNAVEER</b> in t-ramprasad. <b>SHUKRAMED&rsquo;s move closes the akul gap described two sections above</b> &mdash; its structural level is no longer stale against its own cost. Five names had nothing to give: the level already resting sits above what the trail would compute, which for <b>CUPID</b> and <b>SHUKRAMED</b> means they are still pinned at their entry price while 7.3% and 8.9% ahead.</p>
<p class="note"><strong>&#9888; Three names refused the move, in all three accounts, for the same reason.</strong> <b>AARTIPHARM, PVRINOX and ROSSTECH</b> each came back <em>placement rejected &mdash; quantity must be positive, got 0</em>. These are the positions carrying a second, added leg, and the code that works out how many shares a replacement stop should cover computes zero for them. <b>None of the three is unprotected</b> &mdash; each kept the stop it already had, at 915.60, 1,551.00 and 1,375.00. But they cannot be trailed at all until the writer is fixed, and theirs were the two largest pending moves on the book: ROSSTECH would have gone to 1,417.74 and AARTIPHARM to 934.87, each about three percent of protection left on the table. This is a defect that was predicted on paper and has now been seen nine times live, and it is the second thing on this page needing a decision.</p>

<h3>MarketSmith, 26 November &mdash; the evening Big Picture, read in full</h3>
<p><strong>Market Pulse: CONFIRMED UPTREND, distribution days down from three to two.</strong> The Nifty rose <b>0.25% to 25,884.50</b>, a <b>ten-month high</b> &mdash; open 25,841.25, high 25,973.80, low 25,734.60 &mdash; on volume <b>28.90% lower</b>, with <b>22 advances against 28 declines</b>. It closed <b>4.64% above its 21-day average</b>, <b>9.46% above the 50-day</b> and <b>1.85% below its 52-week high</b>. Midcap 100 +0.32%, Smallcap 100 +0.74%.</p>
<p>Leaders: <b>HCLTECH +6.42</b>, BSE +5.70, <b>TCS +4.89</b>, <b>INFY +4.69</b>, TECHM +2.97. Laggards: Asian Paints &minus;2.98, Bajaj Finance &minus;2.96, Shriram Finance &minus;2.84, Nestl&eacute; &minus;2.81, Bajaj Finserv &minus;2.03. Sectors: IT +3.66, Realty +3.27, Metal +1.17, Energy +0.58, Pharma +0.45; against Consumer Durables &minus;1.33, FMCG &minus;0.94, Auto &minus;0.69, Media &minus;0.34, Bank &minus;0.26, Financial Services &minus;0.16.</p>
<p class="note"><strong>One change to the model portfolio, and it is an addition.</strong> They added <b>Action Construction Equipment (ACE)</b> at <b>&#8377;1,287</b>, with a buy range of <b>&#8377;1,258&ndash;1,320</b> &mdash; EPS Rank 92, RS 82, Buyer Demand B+, Group Rank 52, breaking out of a stage-one cup-with-handle after nine weeks. <b>It is not on our own list and nothing is being bought from theirs</b>; it is recorded because their adds are worth watching against what our own scans find.</p>
<p class="note">Their <strong>buy watchlist runs to ten names</strong>, read off the mail body rather than any parser: Raghav Productivity Enhancers, Rubicon Research, Acutaas Chemicals, Sudeep Pharma, <b>Lenskart Solutions</b>, Multi Commodity Exchange of India, FSN E-Commerce (Nykaa), Union Bank of India, Cemindia Projects and PNB Housing Finance. Two remain our problem rather than our opportunity &mdash; <b>we hold LENSKART</b>, which is 7.1% above its stop and under water, and <b>MCX</b> is the name we were stopped out of on Monday. ITD Cementation has dropped off and Cemindia Projects has come on.</p>
<p class="note"><strong>One news item needs disambiguating before anyone reads it the wrong way.</strong> Their news block carries a US FDA outcome &mdash; a Voluntary Action Indicated classification and an Establishment Inspection Report &mdash; for <b>SHILPAMED</b>. <b>We hold SHUKRAMED, which is a different company.</b> The two tickers are easy to confuse and this page has confused readers with them before, so it is being spelled out rather than left to be inferred.</p>

<h3 class="sub" id="pre-morning-27">09:08, before the open &mdash; the pre-market mail, read in full</h3>
<p class="sub">Stamped <b>08:30</b>, arrived <b>09:08</b> &mdash; the latest of any session measured, and read here in full. <strong>Market Pulse unchanged: Confirmed Uptrend, two distribution days.</strong></p>
<p><strong>Their own headline calls for a cautious start, and their two readings of GIFT Nifty do not agree with each other.</strong> The top of the mail gives <b>GIFT Nifty at 25,957.50 at 08:15</b> against Thursday&rsquo;s cash close of <b>25,884.50</b> &mdash; a <b>73-point premium</b>. The bullet underneath gives <b>25,985.50</b>, and calls it <b>72 points or 0.28% lower</b> against a previous futures settle of <b>26,032</b>. Both can be true at once &mdash; futures below their own settle but still above cash &mdash; but the two prices quoted for the same 08:15 reading differ by 28 points, so <b>neither is treated here as a number to act on.</b> The direction they agree on is a mildly positive open against cash, a softer one against futures.</p>
<p><strong>Overnight, as they list it.</strong> <b>Wall Street was shut on Thursday for Thanksgiving</b>; S&amp;P 500 and Nasdaq 100 futures were <b>+0.7%</b> on Friday ahead of a shortened session, AI names recovering. <b>Nikkei +0.7%</b>, <b>South Korea +2.0%</b>, MSCI Asia-Pacific ex-Japan +0.5% &mdash; but still <b>8.2% lower for November</b>. The rate line is the one that matters: interest-rate futures imply a <strong>99% chance of a 25-basis-point Fed hike in December</strong>, Tokyo core inflation is at a sixteen-month high, the dollar index is at <b>103.8</b> heading for a third straight monthly gain, and the <b>US 10-year yield has risen to 4.89%</b>. Brent eased 38 cents to <b>$96.19</b> after Thursday&rsquo;s near-$2 jump on Hormuz tanker and Saudi refinery attacks.</p>
<p class="note"><strong>The domestic line carries one number that cuts against the gloom and one that does not.</strong> <b>FIIs net bought &#8377;5,843.33 crore on Thursday</b> &mdash; a large single-session buy. Against that, the <b>rupee settled 18 paise weaker at 92.38</b> on costlier crude and the <strong>proposed US tariffs of up to 25% on Indian goods</strong>, which is the same live headline that sat under Wednesday&rsquo;s gap-up and has not gone away. Their cash-market breadth for Thursday reads <b>2,149 advances against 1,906 declines</b> &mdash; positive across the whole exchange, on the same day the Nifty&rsquo;s own fifty went 22 up and 28 down. <b>Those two facts are both true and they describe different markets</b>; the breadth test at the top of this page measures the one our setups actually live in.</p>
<p class="note"><strong>Their buy watchlist is back to ten and has rotated once:</strong> Raghav Productivity Enhancers, Rubicon Research, Acutaas Chemicals, Sudeep Pharma, <b>Lenskart Solutions</b>, MCX, FSN E-Commerce (Nykaa), Union Bank of India, <b>ITD Cementation India</b> and PNB Housing Finance. <b>ITD Cementation has returned and Cemindia Projects has dropped off</b> &mdash; the exact reverse of Thursday evening&rsquo;s list. <b>We hold LENSKART</b>, which remains their idea and our underwater position at the same time.</p>
<p class="note"><strong>Their global board has India in a Confirmed Uptrend with only six other countries</strong> &mdash; United Kingdom, Mexico, Pakistan, Peru, Qatar and the UAE &mdash; against <b>seventeen in Downtrend</b> (Germany, China, Hong Kong, Brazil and Italy among them), <b>ten under pressure</b>, and <b>fifteen in Rally Attempt, the United States among those</b>. India is in a distinct minority of strong markets, which is the context the tariff headline sits in.</p>
<p>Stock-specific, from their list: <b>Mahanadi Coalfields lists on the BSE today</b> in the &lsquo;B&rsquo; group under scrip code 545032 at an issue price of <b>&#8377;136</b>, joining a special pre-open session &mdash; it is covered in the IPO review on this page. <b>Zydus Lifesciences</b>&rsquo; US arm received a <b>Complete Response Letter</b> from the FDA for Saroglitazar, tied to an October inspection of its Moraiya plant. <b>NSE</b> has SEBI&rsquo;s nod for corporate bond index futures and <b>BSE</b> an Index Service Provider registration. Orders and corporate actions: Waaree Renewable a 120 MWp module-and-EPC order, Texmaco Rail &#8377;55.63 crore from Utkal Alumina, Supriya Lifescience a buyback to be considered on 2 December, Poonawalla Fincorp a preferential issue on 1 December, Ashiana Housing a Chennai senior-living land buy with &#8377;1,100 crore sales potential, Exide a further &#8377;250 crore into its battery arm, KPI Green 65.1 MWp more at Bharuch, Acme Solar 50 MW at Bikaner, Omnitech a BrahMos airframe order, and block deals in Amagi (Norwest selling &#8377;262 crore) and IIFL Finance (Smallcap World selling &#8377;337 crore, UBS buying &#8377;259 crore). <b>Nothing in that list touches a name we hold.</b></p>
<p class="note"><strong>And the part where they and the rulebook part company, which is worth writing down rather than glossing.</strong> Their advice this morning is explicit: &ldquo;<em>investors currently have a favorable window to build positions</em>&rdquo;, and &ldquo;<em>add exposure: increase allocation progressively</em>&rdquo;. <b>We are doing the opposite, and deliberately.</b> Their reading is of the index; ours is of the 882 names our scans actually buy from, and that reading has failed for nine consecutive sessions. <b>Nothing is bought today.</b> Entries are halted by hand as well as refused by the gate, and nothing in this mail changes either &mdash; the breadth figure at the top of this page was computed from Thursday&rsquo;s close and stands whatever the first print does.</p>
"""


PREMARKET_2026_11_30 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Monday 30 November, written on Friday&rsquo;s close. <strong>The Nifty lost 1.07% to 25,607.20 &mdash; 277.30 points, and its first losing week after four winning ones &mdash; while the Midcap 100 rose 0.10% and the Smallcap 100 rose 0.56%.</strong> Breadth across the scanned universe came back at <b>48.30%</b> above their own 20-day average, against a five-session mean of <b>49.16%</b>. <b>The shortfall is 0.86 of a point</b> &mdash; the narrowest it has been in this whole stretch, and still a shortfall. It is the <strong>tenth consecutive session</strong> the market our setups live in has failed its own breadth test.</p>
<p class="sub">Divyansh read Friday as a small-cap day and asked whether the book should move that way. <strong>He is right about Friday and the measurement says Friday does not carry.</strong> That is the second section on this page, and it is the first time the question has been measured rather than argued.</p>

<h3 class="sub" id="pre-gates">The two gates</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>48.30%</b> of <b>882</b> names above their 20-day average, against a five-session mean of <b>49.16%</b> &mdash; a <b>0.86-point</b> shortfall</td><td class="l fail"><span>SHUT</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l">Nifty 50 <b>2.69% above its own 20-day average</b> and 5.69% above the 50-day EMA, in a <b>Confirmed Uptrend</b> counted from the <b>2 November</b> follow-through. MarketSmith agrees, and their distribution count <b>fell from two to one</b> on Friday</td><td class="l pass"><span>OPEN</span></td></tr>
</tbody></table></div>
<p class="note"><strong>One gate open, one shut, so nothing is bought &mdash; the tenth session in a row in that state.</strong> Entries are also <strong>halted by hand</strong>, separately from either gate, and remain so. The breadth gap has closed from 8.5 points on Friday morning to <b>0.86</b> at Friday&rsquo;s close, which is the first genuine improvement in the series rather than the test getting easier: <b>the level rose 4.5 points and the mean it is measured against fell 3.1</b>, so most of the closing is real and some of it is the mean decaying.</p>
<p class="note"><strong>&#9888; A reporting fault in the same readout, found on Friday evening and not yet fixed.</strong> The regime printer says &ldquo;<em>MarketSmith CONFIRMED_UPTREND 42d stale &mdash; ignored</em>&rdquo;. It is not stale. The interval it is reading runs <b>2026-10-16 &rarr; current</b> and the printer is treating the interval&rsquo;s <em>start</em> as its as-of date. Friday&rsquo;s own board has MarketSmith at <b>Confirmed Uptrend</b> and so does ours &mdash; the two agree. <b>This matters because the follow-through gate refuses to buy on &ldquo;unknown or stale&rdquo;</b>, so a cosmetic misread sits one step away from being a real refusal. It is on the fix list, not fixed.</p>

<h3 class="sub" id="pre-caps">&ldquo;Small caps were up and the Nifty was down&rdquo; &mdash; measured</h3>
<p class="sub">Divyansh asked on Friday evening whether the book should turn toward small caps. <strong>The premise is correct and the conclusion does not follow</strong>, and the way to tell them apart is to measure the condition rather than the day.</p>
<p class="note"><strong>Friday, as described.</strong> Nifty 50 <b>&minus;1.07%</b>, Midcap 100 <b>+0.10%</b>, Smallcap 100 <b>+0.56%</b>. That is exactly the divergence he saw.</p>
<p class="note"><strong>What that condition has been worth.</strong> A new backtest replays the exact rule &mdash; <em>the Nifty fell and the smallcaps rose</em> &mdash; across <b>345 sessions</b> of the real NSE index archive, <b>7 July 2025 to 27 November 2026</b>, and asks what the smallcap-minus-Nifty spread did <em>afterwards</em>. The condition fired on <b>49 of 344 sessions, 14.2% of them</b>.</p>
<div class="scroll"><table><thead><tr><th class="l">sessions ahead</th><th>after it fired</th><th>after it did not</th><th>gap</th><th>permutation p</th></tr></thead><tbody>
<tr><td class="l">1</td><td class="pass">+0.09</td><td>&minus;0.00</td><td class="pass">+0.09</td><td>0.47</td></tr>
<tr><td class="l">5</td><td class="bad">&minus;0.17</td><td class="pass">+0.06</td><td class="bad"><b>&minus;0.23</b></td><td>0.39</td></tr>
<tr><td class="l">10</td><td class="bad">&minus;0.30</td><td class="pass">+0.11</td><td class="bad"><b>&minus;0.41</b></td><td>0.29</td></tr>
<tr><td class="l">20</td><td class="bad">&minus;0.24</td><td class="pass">+0.34</td><td class="bad"><b>&minus;0.57</b></td><td>0.38</td></tr>
</tbody></table></div>
<p class="note"><strong>Past the first day it is negative at every horizon, negative in both halves of the sample, and nothing is close to significant.</strong> Ten thousand permutations that shuffle which days the signal picked out &mdash; keeping the return series exactly as it fell &mdash; beat the real signal between 29% and 47% of the time. <b>A day on which the broad market outruns the index is a description of that day.</b> The honest reading is not &ldquo;rotate&rdquo; and not &ldquo;do the opposite&rdquo; either; it is that this particular day carries no information about the next month.</p>
<p class="note"><strong>One related signal did look real, and it fails the split that every finding on this site has to survive.</strong> &ldquo;Smallcaps ahead over the trailing five sessions&rdquo; showed a <b>+0.83</b> gap at ten sessions (p&nbsp;=&nbsp;0.0022) and <b>+1.35</b> at twenty (p&nbsp;=&nbsp;0.0038) &mdash; which, taken whole, reads like an edge. Split within periods it collapses: <b>first half +0.09 (p&nbsp;=&nbsp;0.74) and +0.14 (p&nbsp;=&nbsp;0.74); second half +1.13 (p&nbsp;=&nbsp;0.02) and +1.67 (p&nbsp;=&nbsp;0.07)</b>. All of it is one regime. <b>And it is not firing anyway</b> &mdash; the trailing-five spread is currently negative. A cross-section is not evidence until it survives a within-period split, which is the rule that saved us here.</p>
<p class="note"><strong>The window decides the answer, and that is itself the finding.</strong> Over the last <b>60 sessions</b> the large caps led decisively &mdash; Nifty <b>+6.34%</b> against Midcap 150 <b>&minus;3.76%</b> and Smallcap 100 <b>&minus;2.26%</b>. Over <b>calendar 2026, on our own closes</b>, it is the exact reverse: non-index names returned <b>+15.4%</b> against index members&rsquo; <b>+7.1%</b>, measured in Thursday&rsquo;s large-cap study. Both are true. <b>Any rotation call that flips depending on which of those two windows you happen to pick is not a call, it is a window.</b></p>
<p class="note"><strong>And the change is not one that is available to us.</strong> The scanned universe is <b>1,065 names</b> &mdash; the breadth figure at the top of this page is computed over the <b>882</b> of them with enough history for a 20-day average, which is why the two counts on this page differ &mdash; almost none of them Nifty 50 &mdash; <b>the book is already entirely small and mid cap.</b> The other direction was measured on Thursday and earns nothing: all <b>980</b> large-cap rule combinations tested lost money, against <b>+0.4%</b> for simply holding the index members. <strong>So: no change on capitalisation, and none is proposed.</strong> The things actually binding are further down this page.</p>

<h3 class="sub" id="pre-indices">What Friday actually did</h3>
<p class="sub">MarketSmith&rsquo;s sector moves for the <strong>27 November</strong> session, as their weekly Big Picture prints them.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>27 Nov move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Nifty IT</b></td><td class="bad">&minus;1.88%</td><td class="l">the day&rsquo;s whole story, and the exact reverse of Thursday&rsquo;s +3.66% &mdash; <b>TCS, Infosys and HCLTECH each &minus;2.5% to &minus;2.8%</b></td></tr>
<tr><td class="l">Auto &middot; Realty &middot; Financial Services</td><td class="bad">&minus;1.48% &middot; &minus;1.43% &middot; &minus;1.33%</td><td class="l">Realty gave back nearly half of Thursday&rsquo;s +3.27%</td></tr>
<tr><td class="l">FMCG &middot; Bank &middot; Pharma</td><td class="bad">&minus;0.93% &middot; &minus;0.78% &middot; &minus;0.40%</td><td class="l">FMCG down a second session</td></tr>
<tr><td class="l"><b>Nifty Metal</b></td><td class="pass">+1.40%</td><td class="l">the best sector of the day, green a second session</td></tr>
<tr><td class="l">Media &middot; Consumer Durables &middot; Energy</td><td class="pass">+0.53% &middot; +0.26% &middot; +0.15%</td><td class="l">Consumer Durables recovered from Thursday&rsquo;s &minus;1.33%</td></tr>
<tr><td class="l"><b>Midcaps &middot; Smallcaps</b></td><td class="l"><span class="pass">+0.10%</span> &middot; <span class="pass">+0.56%</span></td><td class="l"><b>Both beat the index for a second consecutive session.</b> Two sessions is still not a rotation &mdash; see the measured section above</td></tr>
</tbody></table></div>
<p class="note"><strong>The one internal that argues against reading Friday as distribution.</strong> The Nifty fell 1.07% on volume <b>16.52% lower</b> than Thursday&rsquo;s. A fall on lighter volume is not a distribution day, and MarketSmith&rsquo;s count duly came <b>down from two to one</b> on a day the index dropped nearly 300 points. Only <b>10 of the Nifty&rsquo;s own fifty</b> advanced. The index closed <b>2.94% above its 21-day average</b>, <b>8.06% above the 50-day</b> and <b>2.90% below its 52-week high</b>.</p>
<p class="note"><strong>The drivers, as the desks give them.</strong> <b>Brent above $97</b>, the <b>rupee near 92.92</b>, rising bond yields, and profit-taking into the first down week in five. The US tariff reassessment is still the live overhang. Sources: <a href="https://www.businesstoday.in/markets/stocks/story/bt-closing-bell-sensex-plunges-989-pts-nifty-ends-at-25607-what-fridays-market-fall-reflects-569980-2026-11-27">Business Today</a> and <a href="https://insights.dsij.in/dsijarticledetail/closing-bell-sensex-falls-nearly-1000-points-nifty-50-drops-over-1-nifty-small-cap-jumps-nearly-05-60677">DSIJ</a>. The Sensex closed <b>83,339.26</b>, down 989.34 points or 1.17%.</p>
<p class="note"><strong>And the flow number cuts against the headline.</strong> On the day the index fell 277 points, <b>FIIs net bought &#8377;1,634.33 crore</b> (bought &#8377;14,259.45 Cr, sold &#8377;12,625.12 Cr) while <b>DIIs net sold &#8377;556.42 crore</b>. Foreign money was the buyer into the fall. That is recorded, not acted on &mdash; <b>166 months of FII flow were measured on this site and carry no predictive edge</b>, so it does not gate anything.</p>

<h3 class="sub" id="pre-risk">The open book, and what is closest to being stopped out</h3>
<p class="sub">Read live from all three brokers at <b>16:30 Friday</b>, after the trail was run by hand. <b>Twelve equity names plus the three parking funds.</b></p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>position</th><th>to its stop</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>SONACOMS</b></td><td class="bad">&minus;4.5%</td><td class="bad"><b>0.61%</b></td><td class="l"><b>The name that decides itself on Monday.</b> Stop 873.60 in all three accounts against a 879.00 close &mdash; it was 5.9% away on Friday morning and Friday&rsquo;s session spent nearly all of it. <b>MarketSmith still holds it</b> in their model portfolio, at RS 90 and +28.90% over its 200-day, down 1.51% on the week</td></tr>
<tr><td class="l">LENSKART</td><td class="bad">&minus;1.8%</td><td class="warn">2.6%</td><td class="l">Under water for us and <b>on MarketSmith&rsquo;s buy watchlist at the same time</b>, as it has been all week</td></tr>
<tr><td class="l">SBC</td><td class="pass">+1.5%</td><td class="warn">2.8%</td><td class="l">Stop trailed to 66.18 on Friday</td></tr>
<tr><td class="l">ROSSTECH</td><td class="bad">&minus;0.6%</td><td class="l">6.4%</td><td class="l">One of the three that cannot be trailed &mdash; see below</td></tr>
<tr><td class="l">TFCILTD &middot; PTCIL</td><td class="l"><span class="pass">+0.5%</span> &middot; <span class="pass">+3.2%</span></td><td class="l">6.9% &middot; 7.5%</td><td class="l">Both are single-account holdings, flagged below</td></tr>
<tr><td class="l">GCSL &middot; PVRINOX</td><td class="l"><span class="pass">+3.6%</span> &middot; <span class="pass">+3.0%</span></td><td class="l">7.6% &middot; 7.6%</td><td class="l">GCSL trailed to 786.65; PVRINOX could not be</td></tr>
<tr><td class="l">SHUKRAMED &middot; RATNAVEER</td><td class="l"><span class="pass">+7.8%</span> &middot; <span class="pass">+4.1%</span></td><td class="l">8.2% &middot; 8.4%</td><td class="l">&mdash;</td></tr>
<tr><td class="l">AARTIPHARM</td><td class="pass">+3.9%</td><td class="l">9.8%</td><td class="l">The third that cannot be trailed</td></tr>
<tr><td class="l"><b>CUPID</b></td><td class="pass">+12.7%</td><td class="l">11.2%</td><td class="l"><b>The best position in the book</b>, and still stopped at 346.00 &mdash; barely above its own cost, because the trail will not lift a stop past what the 20-day average supports</td></tr>
</tbody></table></div>
<p class="note"><strong>Nine of the twelve names are green.</strong> The equity book is up about <strong>&#8377;69,800 unrealised</strong> &mdash; &#8377;51,812 in t-default, &#8377;11,133 in t-ramprasad, &#8377;6,842 in akul &mdash; with a further <b>&#8377;34,950 on the parked LIQUIDCASE</b> across the three. The three red names are <b>SONACOMS</b> (&minus;4.5%), <b>LENSKART</b> (&minus;1.8%) and <b>ROSSTECH</b> (&minus;0.6%), and the first two are also the two closest to their stops, which is how a book should look. <b>ROSSTECH is red and is also one of the three whose stop cannot be moved at all</b> &mdash; see the section below.</p>
<p class="note"><strong>Two figures on this page disagree with the table the service renders below, and the difference is the clock, not an error.</strong> Everything in this section was computed from a <b>16:30 Friday</b> read of the three brokers. The <em>Open trades</em> section further down recomputes from the service&rsquo;s own last price, so <b>LENSKART</b> reads &minus;1.8% and 2.6% to stop here and about &minus;2.1% and 2.3% there. <b>Prefer the service&rsquo;s figures for anything acted on</b>; these are the evening&rsquo;s reading and are kept because the rest of this section is built on them. <b>SHUKRAMED has no last price in that table at all</b> &mdash; its cells are blank and it has no chart &mdash; while this section quotes it at +7.8% and 8.2% above its stop from the broker read. The position is unaffected; the display is.</p>
<p class="note"><strong>Twelve stops were trailed up on Friday afternoon</strong> &mdash; CUPID to 346.00, GCSL to 786.65 and SBC to 66.18 in every account, plus PTCIL in akul, RATNAVEER in t-ramprasad and SHUKRAMED in akul. <b>Nine refused</b>, which is the next section.</p>
<p class="note"><strong>Three breaks in the rule that every account holds the same names</strong>, all old and all flagged rather than corrected. <b>PTCIL</b> is held in <b>akul alone</b>. <b>RATNAVEER</b> and <b>TFCILTD</b> are held in <b>t-ramprasad alone</b> &mdash; both bought there on Divyansh&rsquo;s own instruction. All three carry resting stops. Nothing is evened up without him saying so.</p>

<h3 class="sub" id="pre-stops-30">&#9888; Three names cannot be trailed at all, and two parking funds have no stop recorded</h3>
<p class="note"><strong>AARTIPHARM, PVRINOX and ROSSTECH each refused their trail in all three accounts, for the same reason</strong> &mdash; <em>placement rejected: quantity must be positive, got 0</em>. These are the positions carrying a second, added leg, and the code that works out how many shares a replacement stop should cover computes <b>zero</b> for them. <b>None of the three is unprotected</b>: each kept the stop it already had, at <b>915.60</b>, <b>1,551.00</b> and <b>1,375.00</b>. But they cannot be moved up at all until the writer is fixed, and they have now failed <b>eighteen times live</b> across Friday&rsquo;s two passes. <b>The fix belongs in the writer, not in the rows</b> &mdash; editing the stored quantities would hide the defect rather than end it.</p>
<p class="note"><strong>LIQUIDCASE has no stop of any kind recorded in akul or t-ramprasad.</strong> The parking fund is not a trade and is not meant to carry one, so this is a bookkeeping gap rather than an exposed position &mdash; but it is the kind of gap a stop check that reads our own records would tick green over, and it is written down here for that reason. <b>t-default&rsquo;s parking does carry one, at 115.92.</b></p>
<p class="note"><strong>And the standing one: a stop check that reads our own database is not a check.</strong> Everything above was read against the brokers themselves. Where our record and the broker disagree, the broker is what is quoted.</p>

<h3 class="sub" id="pre-page-faults">&#9888; Seven faults in the rest of this page, found by reading it after it was built</h3>
<p class="note"><strong>The page below was reviewed line by line once it was published, and it carries faults that are worth knowing before any of it is read as fact.</strong> None of them is fixed here &mdash; they live in the renderer and in the data behind it &mdash; so they are listed instead.</p>
<ol class="note">
<li><strong>The one PASS row in the setups table contradicts its own linked audit.</strong> <b>SHIVAUM</b> shows 8 of 8 with a size of 884 shares and a deploy of &#8377;4,99,752. <b>Its audit page, linked from that same row, says NOT A BUY</b> &mdash; an ASM low-liquidity flag, a &#8377;736 Cr market cap, no institutional holders, and the scanner itself refusing it on a sub-gate on 4 November. The row also shows volume <b>98% below</b> its fifty-day average. <b>Nothing in that table is an instruction and nothing will be bought from it</b>: the gate is shut and entries are halted by hand on top of that. <b>TFCILTD</b> has the same shape and is already held.</li>
<li><strong>The auto-generated IPO board says &ldquo;no mainboard IPO is open or upcoming&rdquo;.</strong> It sits directly above the hand-written review, which has <b>Foodlink closing today</b> and three more opening this week. <b>The hand-written review is the one that was checked</b>; the board above it is reading an empty table in the service.</li>
<li><strong>The institutional-flows table and chart are missing Thursday 26 November</strong>, a trading day. The five-session FII figure of <b>+29,506</b> is the sum of the five rows shown, so it skips that day, and the November bar is understated by the same amount.</li>
<li><strong>The breadth history carries 24 November as a row</strong> with figures identical to 23 November. <b>24 November was an exchange holiday</b>; that row is a carry-forward, not a reading.</li>
<li><strong>The MarketSmith buy-watchlist table has seven junk rows</strong> &mdash; newsletter prose swallowed by the parser, two of them duplicates, one rendering a literal escaped ampersand. <b>The watchlist read in full further down this page is the one to use</b>; it was read off the mail body, not off that parser.</li>
<li><strong>The news section&rsquo;s ages are relative to Friday evening</strong>, not to Monday morning, and it is not ordered newest first. An item marked &ldquo;2h ago&rsquo; is two hours before this page was built.</li>
<li><strong>&ldquo;How the market opened&rdquo; is Friday&rsquo;s open</strong>, carrying Friday&rsquo;s 09:08 GIFT Nifty quote, and says nothing about being stale. There is no Monday open yet.</li>
</ol>

<h3>MarketSmith, 27 November &mdash; the weekly Big Picture, read in full</h3>
<p><strong>Their headline:</strong> &ldquo;<em>Crude Shock on D-Street: Brent Above $97 and IT Selloff Drag Nifty 1% Lower to 25,607, Ending its Four-Week Winning Run.</em>&rdquo; <strong>Market Pulse: CONFIRMED UPTREND, distribution days down from two to one.</strong> The Nifty fell <b>1.07% to 25,607.20</b> on volume <b>16.52% lower</b>, with only <b>10 of the fifty</b> advancing &mdash; closing <b>2.94% above its 21-day average</b>, <b>8.06% above the 50-day</b> and <b>2.90% below its 52-week high</b>. Midcap 100 +0.10%, Smallcap 100 +0.56%.</p>
<p>Sectors: <b>Metal +1.40</b>, Media +0.53, Consumer Durables +0.26, Energy +0.15; against <b>IT &minus;1.88</b>, Auto &minus;1.48, Realty &minus;1.43, Financial Services &minus;1.33, FMCG &minus;0.93, Bank &minus;0.78, Pharma &minus;0.40. <b>Seven of the eleven sectoral indices closed lower and four closed higher.</b> On their own sector board, <b>Metal and IT are in Uptrend Under Pressure</b> and the rest in Confirmed Uptrends &mdash; Metal marked under pressure on the day it rose 1.40%, which is what a distribution count does to a one-day move.</p>
<p class="note"><strong>Two additions to their model portfolio this week, and one of them arrived with a full alert.</strong> They added <b>Action Construction Equipment (ACE)</b> and <b>Indo-MIM (INDOMIM)</b>. The Indo-MIM alert, timed <b>10:52 on Friday</b>, gives an add price of <b>&#8377;1,342</b> and a buy range of <b>&#8377;1,322&ndash;1,388</b> &mdash; Metal Processing &amp; Fabrication, market cap <b>&#8377;64,144.08 Cr</b>, 50-day average traded value <b>&#8377;201.49 Cr</b>, <b>EPS Rank 96</b>, <b>RS Rating 95</b>, Buyer Demand <b>B+</b>, breaking out of a stage-one cup-with-handle after six weeks of consolidation. <b>Neither name is on our own list and nothing is bought from theirs</b>; they are recorded because their adds are worth watching against what our scans find. Their model portfolio was <b>&minus;0.40% on the week</b>.</p>
<p class="note"><strong>Two industry-group moves worth noting, because we hold into one of them.</strong> <b>Retail&ndash;Specialty improved from rank 43 to 8</b> &mdash; that is the group <b>LENSKART</b> sits in, which remains on their buy watchlist while sitting under water for us. <b>Leisure&ndash;Movies improved from 38 to 21</b>, which is <b>PVRINOX</b>, one of the three names whose stop cannot be moved.</p>
<p class="note"><strong>And their own position in SONACOMS, which is our tightest.</strong> They hold it, down <b>1.51% on the week</b>, at <b>RS 90</b>, <b>+4.47% over its 50-day</b> and <b>+28.90% over its 200-day</b>, with the position <b>+1.97%</b> for them. <b>Our stop is 0.61% below Friday&rsquo;s close</b> and it is ours that binds. If Monday opens lower it goes, and that is the rule working rather than failing.</p>
<p class="note"><strong>Where they and the rulebook part company, again.</strong> Their reading is of the index, which is in a Confirmed Uptrend with one distribution day. Ours is of the <b>882 names our scans actually buy from</b>, and that reading has now failed for ten consecutive sessions. <b>Nothing is bought on Monday.</b> Entries are halted by hand as well as refused by the gate.</p>
"""


PREMARKET_2026_12_01 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Tuesday 1 December, written on Monday&rsquo;s close. <strong>The Nifty rose 2.12% to 26,150.55 &mdash; its first close above 26,000 since January &mdash; and closed at the session high.</strong> The Sensex added 2.02% to 85,021.02. Breadth across the scanned universe came back at <b>50.96%</b> above their own 20-day average, against a five-session mean of <b>46.86%</b>. <strong>That is the first time in eleven sessions the breadth test has passed, and both gates are now open.</strong></p>
<p class="sub"><strong>Entries are still halted by hand, which is now the only thing stopping a buy.</strong> For ten sessions the hand-halt and the gate agreed and the distinction did not matter. Today it does: the machinery would trade if it were let to. <b>That is a decision for Divyansh and nothing has been placed.</b> It is set out in full two sections down.</p>

<h3 class="sub" id="pre-open-live">How Tuesday actually opened &mdash; written live, 09:31 IST</h3>
<p class="sub">Everything above this line was written on Monday&rsquo;s close. This section was written during Tuesday&rsquo;s session, off the exchange&rsquo;s own live index board and MarketSmith&rsquo;s 08:54 pre-open mail, and it is the only part of this page that knows what Tuesday did.</p>
<p class="note"><strong>The pre-open call was for a breather, and it was right about the index.</strong> GIFT Nifty quoted <b>26,095 at 08:15</b>, some fifty-odd points under Monday&rsquo;s 26,150.55 close, and MarketSmith called it <em>a mildly weak start after Monday&rsquo;s sharp rally</em>. <b>It opened weak and has stayed weak at the headline.</b></p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>09:18</th><th>09:31</th><th class="l">advancing at 09:31</th></tr></thead><tbody>
<tr><td class="l"><b>Nifty 50</b></td><td class="bad">&minus;0.69%</td><td class="bad"><b>&minus;0.36%</b></td><td class="l">25 up, 25 down &mdash; <b>50.00%</b>, recovered from 32% at the open</td></tr>
<tr><td class="l"><b>Nifty Bank</b></td><td class="bad">&minus;0.79%</td><td class="bad">&minus;0.40%</td><td class="l">7 up, 7 down. <b>Monday&rsquo;s leader is Tuesday&rsquo;s drag</b></td></tr>
<tr><td class="l">Nifty Total Market</td><td class="bad">&minus;0.38%</td><td class="bad">&minus;0.10%</td><td class="l"><b>541 up, 207 down &mdash; 72.33%</b></td></tr>
<tr><td class="l">Nifty Midcap 150</td><td class="bad">&minus;0.17%</td><td class="bad">&minus;0.02%</td><td class="l">90 up, 59 down &mdash; 60.40%</td></tr>
<tr><td class="l"><b>Nifty Smallcap 100</b></td><td class="pass">+0.55%</td><td class="pass"><b>+0.91%</b></td><td class="l"><b>76 up, 24 down &mdash; 76.00%</b></td></tr>
<tr><td class="l">Nifty Smallcap 250 &middot; Microcap 250</td><td class="pass">+0.48% &middot; +0.40%</td><td class="pass">+0.90% &middot; +0.85%</td><td class="l">79.20% &middot; 80.72%</td></tr>
</tbody></table></div>
<p class="note"><strong>The headline and the breadth are saying opposite things, and the breadth is saying it louder.</strong> The Nifty 50 is down and the bank index is down, but <b>more than seven in ten listed names are up</b>, and the smaller the index the greener it is &mdash; smallcaps +0.91%, microcaps +0.85%, against a large-cap index in the red. <b>This is Monday in reverse.</b> Monday was the index out-running the broader market on a bank-led rally; Tuesday so far is the broader market carrying on without the index. <b>Both readings firmed between 09:18 and 09:31</b>, which is worth more than either single snapshot: the Nifty halved its loss and the smallcaps added two-thirds again to their gain in thirteen minutes.</p>
<p class="note"><strong>The macro that landed underneath it is strong, and stronger than Monday&rsquo;s GDP print alone suggested.</strong> <b>Industrial production rose 13.2% in October against 6.7% in September</b>, with manufacturing up 14.3% &mdash; a near-doubling of the growth rate in a month. Q2 FY27 real GDP came in at <b>7.9%</b>, GVA at 7.8%, manufacturing GVA at <b>9.3%</b>. The fiscal deficit stands at &#8377;9.54 lakh crore, <b>56.3% of the full-year target</b>. The rupee gained 68 paise to <b>92.31</b> on MSCI rebalancing inflows &mdash; <b>its best month in eight years</b>.</p>
<p class="note"><strong>&#9888; The flow number cuts directly against something this service has written elsewhere, and both belong on the page.</strong> <b>Foreign investors bought a net &#8377;6,305 crore of cash equity on Monday while domestic institutions sold &#8377;2,306 crore</b> &mdash; and MarketSmith attributes the bank-led rally to exactly those inflows. <b>That sits awkwardly beside <a href="../audits/ICICIBANK.html">the stored audit for ICICIBANK</a></b>, which records foreign ownership falling <b>43.87% to 34.68%, down 9.19 points over four quarters</b>, with mutual funds and insurers reducing alongside. <b>Both are true and neither cancels the other.</b> One day of buying does not undo four quarters of distribution, and four quarters of distribution does not make a &#8377;6,305 crore day irrelevant. It is written here rather than resolved because resolving it would mean picking the number that suited the conclusion.</p>
<p class="note"><strong>Overnight and abroad.</strong> The US closed Monday higher &mdash; <b>Nasdaq +1.4%</b>, S&amp;P 500 +0.6%, Dow +0.1%. Asia was mixed on Tuesday: <b>Nikkei &minus;0.7%</b>, ending a three-session run, <b>Kospi +0.85%</b> after South Korea posted record November exports of USD 121.64bn on AI chip demand. Brent February crude slipped 0.4% to <b>$90.44</b> as OPEC+ deferred its output decisions; the Dollar Index rose 0.26% to <b>104.29</b>, near its highest since early 2025 and a fourth straight monthly gain; the US 10-year sits near <b>4.93%</b>; gold fell 1.78% to <b>$3,627.91</b>.</p>
<p class="note"><strong>And the one that puts the rest in proportion.</strong> MarketSmith tracks the world&rsquo;s markets by the same status it gives India, and <b>India is one of only ten in a Confirmed Uptrend</b>. Ten more are under pressure, five are in a downtrend &mdash; China and Hong Kong among them &mdash; and <b>twenty-four are merely in a rally attempt, the United States included</b>. A weak Indian open on a day like this is a weak open in one of the ten strongest markets there are.</p>

<h3 class="sub" id="pre-gates">The two gates &mdash; both open for the first time since 13 November</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>50.96%</b> above their 20-day average, against a five-session mean of <b>46.86%</b> &mdash; a <b>4.10-point</b> margin</td><td class="l pass"><span>OPEN</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l">Nifty 50 in a <b>Confirmed Uptrend</b> counted from the <b>2 November</b> follow-through, with <b>one</b> distribution day. MarketSmith reads it the same way</td><td class="l pass"><span>OPEN</span></td></tr>
</tbody></table></div>
<p class="note"><strong>&#9888; We and MarketSmith disagree about which day the follow-through was, and only one of us can be right.</strong> The row above dates the Confirmed Uptrend from <b>2 November</b>. <b>MarketSmith&rsquo;s 1 December mail dates it from 15 October</b> &mdash; a session on which the Nifty rose 1.7% on higher volume and the Sensex 2.11%. <b>The status is the same either way and so is the distribution count, so nothing hanging on this page changes</b>; what changes is the age of the trend, by a little over two weeks. It is recorded rather than quietly reconciled because the follow-through date is the thing the buy gate reads, and a date nobody checked is how a gate comes to be measured against the wrong day.</p>
<p class="note"><strong>How the gap closed, and how much of it is real.</strong> On Friday the shortfall was 0.86 of a point; today there is a 4.10-point margin the other way. <b>The level rose 2.66 points, from 48.30% to 50.96%, and the mean it is measured against fell 2.30, from 49.16% to 46.86%.</b> So roughly half the swing is the market genuinely broadening and half is the five bad sessions behind it rolling out of the mean. <b>Both halves are how the test is defined</b> &mdash; it asks whether today is better than the recent run, and a weak recent run is part of the answer &mdash; but a margin built that way is thinner than it looks, and one poor session puts it back under.</p>
<p class="note"><strong>&#9888; The regime printer&rsquo;s staleness misread is still there.</strong> It reports MarketSmith&rsquo;s status as &ldquo;<em>42d stale &mdash; ignored</em>&rdquo; by treating the interval&rsquo;s <b>start</b> date, 2026-10-16, as its as-of date. Monday&rsquo;s own MarketSmith mail reads <b>CONFIRMED UPTREND</b> and so does ours. <b>It matters because the follow-through gate refuses to buy on &ldquo;unknown or stale&rdquo;</b>, so a cosmetic misread sits one step from a real refusal &mdash; and today is the first day in eleven where that refusal would actually bind on something. On the fix list, not fixed.</p>

<h3 class="sub" id="pre-halt">&#9888; The hand-halt is now the only thing standing between the scanners and the book</h3>
<p class="note"><strong>Stated plainly, because it is a live decision and not a report.</strong> Entries were halted by hand on 9 October and again confirmed on 27 November, in a stretch where the gate was shut anyway. <b>Today the gate is open, 24 SWING setups are actionable, and the halt is doing all the refusing.</b> Nothing has been placed and nothing will be without him saying so.</p>
<p class="note"><strong>The second half of that halt is separate and should not move with it.</strong> Protection &mdash; trailing, exits, reconciliation &mdash; is suspended by the same pause on all three accounts, which is why the stops on this book have been trailed by hand every evening rather than by the scheduler. <b>Those two things are not the same decision.</b> Resuming the schedulers would restore the trail and the exits without arming a single entry, because entries are held shut a second time in the code itself. <b>That is the specific ask: resume the schedulers, leave entries armed off.</b></p>

<h3 class="sub" id="pre-indices">What Monday actually did</h3>
<p class="sub">MarketSmith&rsquo;s sector moves for the <strong>30 November</strong> session, as their daily Big Picture prints them.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>30 Nov move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Nifty Bank</b></td><td class="pass">+2.77%</td><td class="l">the day&rsquo;s leader, with <b>PSU Bank +2.70%</b> and <b>Financial Services +2.49%</b> behind it</td></tr>
<tr><td class="l"><b>Nifty Realty</b></td><td class="pass">+2.73%</td><td class="l">a second strong session &mdash; and the subject of their weekly feature, below</td></tr>
<tr><td class="l">Pharma &middot; Healthcare</td><td class="pass">+2.56% &middot; +2.02%</td><td class="l">&mdash;</td></tr>
<tr><td class="l"><b>Nifty 50</b> &middot; IT</td><td class="pass">+2.12% &middot; +2.09%</td><td class="l">IT recovered the whole of Friday&rsquo;s &minus;1.88%</td></tr>
<tr><td class="l">Auto &middot; Next 50 &middot; Midcap 150</td><td class="pass">+1.92% &middot; +1.82% &middot; +1.70%</td><td class="l"><b>The index out-ran the broader indices on the day</b> &mdash; the reverse of Friday, and the reason Friday&rsquo;s rotation question was measured rather than acted on</td></tr>
<tr><td class="l">Media &middot; Consumer Durables</td><td class="bad">&minus;0.47% &middot; &minus;0.16%</td><td class="l"><b>The only two sectoral indices that fell all day</b></td></tr>
</tbody></table></div>
<p class="note"><strong>Breadth inside the index was 41 up against 9 down</strong>, and the Nifty closed at the session high. <b>Volume, though, fell 7.91% to 291.37 million.</b> A 2.12% advance on lighter volume is a rally the institutions did not step into, and it is the one internal that argues against reading Monday as the all-clear. <b>MarketSmith&rsquo;s distribution count stayed at one.</b></p>
<p class="note"><strong>The macro behind it.</strong> Q2 FY27 <b>real GDP growth of 7.9%</b> (against 8.1% a year before), <b>GVA +7.8%</b> and <b>nominal +12.5%</b>, printed after Friday&rsquo;s close. The <b>RBI decision is on 4 December</b>, which is the next scheduled event large enough to move the whole board, and it falls in the middle of this week&rsquo;s IPO window.</p>

<h3 class="sub" id="pre-risk">The open book, and what is closest to being stopped out</h3>
<p class="sub">As the service records it at Monday&rsquo;s close, after the trail was run. <b>Eleven equity names with a price, plus SHUKRAMED &mdash; which the service shows no price for at all, so it cannot be ranked here &mdash; and the parking funds, across three accounts. Twelve equity names in all.</b></p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>position</th><th>to its stop</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>PVRINOX</b></td><td class="pass">+1.0%</td><td class="warn"><b>4.0%</b></td><td class="l">The tightest in the book. <b>Its stop moved for the first time since it was opened</b> &mdash; 1,551.00 to 1,580.04 &mdash; because the defect below was fixed on Monday</td></tr>
<tr><td class="l"><b>LENSKART</b></td><td class="bad">&minus;0.1%</td><td class="warn">4.4%</td><td class="l"><b>The only position still at its original stop</b>, 701.50, at a full &minus;1.00R. It is under water for us and on MarketSmith&rsquo;s buy watchlist at the same time, as it has been for three weeks</td></tr>
<tr><td class="l">SONACOMS</td><td class="l">&plusmn;0.0%</td><td class="warn">4.7%</td><td class="l">It survived Friday with 0.61% to spare and Monday took it back to flat. Stop trailed 867.30 &rarr; 875.34</td></tr>
<tr><td class="l">SBC</td><td class="pass">+5.0%</td><td class="l">5.3%</td><td class="l">Stop 66.38. The one name the relabel below deliberately refused to touch</td></tr>
<tr><td class="l">RATNAVEER &middot; ROSSTECH</td><td class="l"><span class="pass">+1.5%</span> &middot; <span class="pass">+2.4%</span></td><td class="l">5.6% &middot; 6.0%</td><td class="l">ROSSTECH trailed 1,375.00 &rarr; 1,427.81, also for the first time</td></tr>
<tr><td class="l">TFCILTD &middot; PTCIL</td><td class="l"><span class="pass">+0.8%</span> &middot; <span class="pass">+3.0%</span></td><td class="l">6.9% &middot; 7.0%</td><td class="l">Both single-account holdings, flagged below</td></tr>
<tr><td class="l">GCSL &middot; AARTIPHARM</td><td class="l"><span class="pass">+3.8%</span> &middot; <span class="pass">+4.3%</span></td><td class="l">7.4% &middot; 7.8%</td><td class="l">AARTIPHARM trailed 915.60 &rarr; 946.57, the third of the three that could not move before</td></tr>
<tr><td class="l"><b>CUPID</b></td><td class="pass"><b>+21.4%</b></td><td class="l">16.5%</td><td class="l"><b>Far the best position in the book</b>, now at <b>+4.53R</b> against its original risk, and stopped at 350.63 &mdash; barely above cost, because the trail will not lift a stop past what the 20-day average supports</td></tr>
</tbody></table></div>
<p class="note"><strong>Nine of the eleven priced names are green, SONACOMS is flat, and LENSKART is a tenth of a point under water.</strong> The three tightest &mdash; PVRINOX, LENSKART, SONACOMS &mdash; are also the three weakest, which is how a book is supposed to look. <b>LENSKART is the one to watch</b>: it is the only name whose stop has never moved, so it is the only one still carrying its whole original risk, at a full &minus;1.00R.</p>
<p class="note"><strong>SHUKRAMED rose about 25% intraday on Monday and this service shows no last price for it at all</strong> &mdash; its row has blank cells and no chart, as it has since the position was opened on 21 November. <b>The position is unaffected; the display is.</b> The move itself has not been explained and is worth a look before anything is done with the name.</p>
<p class="note"><strong>Three breaks in the rule that every account holds the same names</strong>, all old and all flagged rather than corrected. <b>PTCIL</b> is held in <b>akul alone</b>; <b>RATNAVEER</b> and <b>TFCILTD</b> in <b>t-ramprasad alone</b>, both on Divyansh&rsquo;s own instruction. All three carry resting stops. Nothing is evened up without him saying so.</p>

<h3 class="sub" id="pre-stops-01">The three names that could not be trailed can be trailed again &mdash; fixed Monday</h3>
<p class="note"><strong>AARTIPHARM, PVRINOX and ROSSTECH had each refused their trail in all three accounts for a fortnight</strong>, with <em>quantity must be positive, got 0</em>, and had failed that way eighteen times live. <b>The cause was found and fixed on Monday.</b> The command that rests a stop after a fill defaulted to filing it against the <em>added</em> tranche, and that command is what the naked-fill recovery path calls &mdash; so a stop covering a <em>whole</em> position, the only stop that position had, was written down as an add leg&rsquo;s. The trailer then computed the base tranche as everything-minus-the-add, arrived at zero, and the broker rejected the replacement.</p>
<p class="note"><strong>Nothing was ever unprotected by it.</strong> The trigger rested at the broker at the right price for the right quantity the whole time; what broke was only the ability to move it up. The fix changes the default, and a separate command moved the twelve mislabelled rows &mdash; four names across three accounts &mdash; <b>by relabelling and nothing else</b>: no order placed, cancelled or repriced, so there was no window in which the shares were uncovered. <b>It refuses anything that might be a genuine pyramid</b>, and duly refused <b>SBC</b> in all three accounts, which really does hold two tranches. <b>Monday&rsquo;s trail then moved 25 stops across the three accounts with no failures</b>, including all four formerly-stuck names.</p>
<p class="note"><strong>&#9888; What is still open, and is bookkeeping rather than exposure.</strong> <b>LIQUIDCASE has no stop of any kind recorded in two of the three accounts</b>, and the parking row in the third carries a quantity that disagrees with the broker&rsquo;s. The parking fund is not a trade and is not meant to carry a stop &mdash; but it is exactly the kind of gap a stop check that reads our own records would tick green over, which is why it is written here instead of being quietly corrected.</p>
<p class="note"><strong>And the standing one: a stop check that reads our own database is not a check.</strong> Where our record and the broker disagree, the broker is what is quoted.</p>

<h3 class="sub" id="pre-setups">What the scans found</h3>
<p class="sub">All six were run on Monday evening against Monday&rsquo;s close. <b>Nothing here is an instruction and nothing has been placed.</b></p>
<div class="scroll"><table><thead><tr><th class="l">scan</th><th>actionable</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>SWING</b> (daily TIS, stocks)</td><td class="pass"><b>24</b></td><td class="l">1,065 scanned, 645 with a stop derived, 39 at seven of eight gates or better</td></tr>
<tr><td class="l"><b>STRIKE</b></td><td class="pass"><b>24</b></td><td class="l"><b>Reporting only.</b> STRIKE is not on the list of scans anything may be placed from</td></tr>
<tr><td class="l">WEEKLY &middot; ETF &middot; ETF&ndash;WEEKLY &middot; REVERSAL</td><td class="l">0 &middot; 0 &middot; 0 &middot; 0</td><td class="l">Four empty scans on a day the index gained 2.12% &mdash; the weekly and ETF books want a different shape of move than one strong session</td></tr>
</tbody></table></div>
<p class="note"><strong>Three of the SWING rows below are names already held</strong> &mdash; <b>TFCILTD</b>, <b>SONACOMS</b> and <b>PTCIL</b> &mdash; and a fourth, <b>RATNAVEER</b>, sits in the watch table beneath them. That is the scan re-finding its own book rather than two dozen new ideas. <b>ACUTAAS is on MarketSmith&rsquo;s own buy watchlist as well as ours</b>, at 8 of 8 gates, RS 94 and a fresh all-time high, which is the only name on the list with independent confirmation. <b>Every one of them would still need the full audit before any order</b> &mdash; earnings date, surveillance flags, cash flow, ownership &mdash; and none of the new ones has had it.</p>
<p class="note"><strong>&#9888; And one of the three that has had an audit fails it.</strong> <b>TFCILTD shows 8 of 8 gates and RS 97 in the table below, while its own stored audit page &mdash; linked from that very row &mdash; lists three blockers</b>: an industry-group rank of 71 against a ceiling of 40, an ASM surveillance listing, and no meaningful institutional holding. <b>The two pages also disagree on the MarketSmith rank, 78 in the row against 71 in the audit</b>, so one of them is stale. It is held, not a new buy, and nothing is being added to it &mdash; but a row reading 8 of 8 over an audit reading NOT A BUY is exactly the shape of thing that should never be acted on from the table alone. <b>GCSL&rsquo;s audit lists three blockers too.</b></p>

<h3 class="sub" id="pre-page-faults">&#9888; Seven faults in the rest of this page</h3>
<p class="note"><strong>The page below is built by the service and carries faults worth knowing before any of it is read as fact.</strong> None is fixed here &mdash; they live in the renderer and in the data behind it &mdash; so they are listed instead. Five of the seven were listed yesterday and are unchanged.</p>
<ol class="note">
<li><strong>The auto-generated IPO board says &ldquo;no mainboard IPO is open or upcoming&rdquo;.</strong> It sits directly above the hand-written review, which has <b>Matangi opening today</b>, four more issues live or opening in the days behind it, and a sixth &mdash; TMC Transformers &mdash; with dates but no band. <b>The hand-written review is the one that was checked</b>; the board above it is reading an empty table in the service.</li>
<li><strong>&ldquo;How the market opened&rdquo;, further down, is still <em>Monday&rsquo;s</em> open</strong> &mdash; it carries Monday&rsquo;s 09:03 GIFT Nifty quote against a 25,607 previous close, and says nothing about being stale. <b>That section is generated and has not been regenerated.</b> Tuesday&rsquo;s actual open is written by hand at the top of this page, under <a href="#pre-open-live">How Tuesday actually opened</a>, off the exchange&rsquo;s live index board at 09:18 and 09:31. <b>Where the two disagree, the one at the top is the one that was checked.</b></li>
<li><strong>The institutional-flows table and chart are missing Thursday 26 November</strong>, a trading day, so the five-session FII figure skips it and the November bar is understated by the same amount.</li>
<li><strong>The breadth history carries 24 November as a row</strong> with figures identical to 23 November. <b>24 November was an exchange holiday</b>; that row is a carry-forward, not a reading.</li>
<li><strong>The MarketSmith buy-watchlist table carries junk rows</strong> &mdash; newsletter prose swallowed by the parser. <b>The watchlist read in full below is the one to use</b>; it was read off the mail body, not off that parser.</li>
<li><strong>SHUKRAMED has no last price in <em>Open trades</em></strong> and no chart, as noted above.</li>
<li><strong>The news column prints a literal <code>&amp;amp;amp;</code> in two places</strong> &mdash; for instance &ldquo;Key News &amp;amp;amp; Earnings Updates&rdquo;. An ampersand has been escaped twice on the way in. It is cosmetic, and it is the seventh fault, new today.</li>
</ol>

<h3>MarketSmith, 30 November &mdash; read in full</h3>
<p><strong>Market Pulse: CONFIRMED UPTREND, one distribution day.</strong> The Nifty rose <b>2.12% to 26,150.55</b> &mdash; <b>its first close above 26,000 since January</b> &mdash; finishing at the session high, with <b>41 of the fifty advancing</b>. The Sensex added <b>2.02% to 85,021.02</b>. <b>Volume fell 7.91% to 291.37 million</b>, which is the one internal that does not corroborate the move.</p>
<p>Sectors: <b>Bank +2.77</b>, Realty +2.73, PSU Bank +2.70, Pharma +2.56, Financial Services +2.49, IT +2.09, Healthcare +2.02, Auto +1.92; against only <b>Media &minus;0.47</b> and <b>Consumer Durables &minus;0.16</b>. <b>On their own sector board, Nifty Metal and Nifty IT are in Uptrend Under Pressure</b> and the rest in Confirmed Uptrends &mdash; IT marked under pressure on the day it rose 2.09%, which is what a distribution count does to a one-day move.</p>
<p class="note"><strong>Their weekly feature is about a sector we do not hold and may be asked about.</strong> &ldquo;<em>Realty Just Broke a Two-Year Downtrend. Now Comes the Rate Hike</em>&rdquo; &mdash; the sector is up roughly <b>22% in a month</b> and the <b>RBI decides on 4 December</b>. <b>It is recorded, not acted on.</b> No scan of ours produced a realty name, and a sector feature is not a signal.</p>
<p class="note"><strong>Their buy watchlist, ten names, read off the mail body.</strong> Raghav Productivity Enhancers, Rubicon Research, <b>Acutaas Chemicals</b>, Sudeep Pharma, <b>Lenskart Solutions</b>, Multi Commodity Exchange of India, FSN E-Commerce, Union Bank, Cemindia Projects and PNB Housing. <b>Two of those ten are also on our own board</b> &mdash; ACUTAAS as a fresh 8-of-8 setup, LENSKART as an open position that is under water. That overlap is worth more than either list alone.</p>
<p class="note"><strong>Five industry groups improved sharply, and we hold into two of them.</strong> <b>Retail&ndash;Specialty to rank 7 from 43</b> &mdash; that is <b>LENSKART</b>. <b>Leisure&ndash;Movies to 22 from 38</b> &mdash; that is <b>PVRINOX</b>, now trailing again. Also Medical&ndash;Ethical Drugs to 5 from 18, Banks&ndash;Money Center to 24 from 145, and Real Estate to 28 from 75.</p>
<p class="note"><strong>Their model portfolio rose 1.74% on the day, led by SONACOMS at +4.54%</strong> &mdash; which is our own tightest name, and the one that was 0.61% from its stop on Friday evening. <b>They added IGIL</b> at <b>&#8377;444</b>, buy range <b>&#8377;442&ndash;464</b>, out of a 35-week base, with <b>EPS Rank 86</b>, <b>RS Rating 85</b> and Buyer Demand <b>A</b>. <b>INDOMIM</b> was added on 27 November at <b>&#8377;1,342</b>, range <b>&#8377;1,322&ndash;1,388</b>, EPS 96 / RS 95 / B+. <b>Neither is on our list and nothing is bought from theirs</b>; their adds are recorded because they are worth watching against what our own scans find.</p>
<p class="note"><strong>Where they and the rulebook agree, for the first time in eleven sessions.</strong> Their reading is of the index, which is in a Confirmed Uptrend with one distribution day. Ours is of the names our scans actually buy from, and <b>that reading passed on Monday</b>. <b>The gate is open and the hand-halt is shut.</b> Nothing is bought on Tuesday unless Divyansh lifts it.</p>
"""


PREMARKET_2026_12_02 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Wednesday 2 December, written in the small hours off Tuesday&rsquo;s close. <strong>The Nifty 50 fell 0.98% to 25,893.25, giving back rather less than half of Monday&rsquo;s 2.12% gain</strong> &mdash; and it did so on <b>402.18 million shares against 527.81 million on Monday, volume down 23.8%</b>. <strong>A fall on lower volume is not a distribution day, and it has not been counted as one.</strong> The count stays at <b>one</b>.</p>
<p class="sub"><strong>Entries are armed, three buys rest at the broker, and nothing further will be placed without a full audit first.</strong> LAURUSLABS, ICICIBANK and ETERNAL were worked up and placed on Tuesday evening and sit as resting triggers into this morning. They are set out two sections down. <b>Everything on this page is stamped Tuesday 1 December</b>; it will be refreshed once the exchange opens and MarketSmith&rsquo;s pre-open mail lands.</p>

<h3 class="sub" id="pre-distribution">Why Tuesday&rsquo;s fall was not a distribution day &mdash; two volume series, same answer</h3>
<p class="note"><strong>This is the one reading on the page worth doing twice, so it was.</strong> A distribution day is a fall of consequence on <em>heavier</em> trade &mdash; institutions leaving. Tuesday was a fall on much lighter trade. <b>Measured directly from the exchange&rsquo;s own index archive, Nifty 50 turnover was 402.18 million against Monday&rsquo;s 527.81 million, a fall of 23.8%.</b> MarketSmith, reading a different volume series entirely, puts the same decline at <b>23.63%</b> and also leaves its count at one. <b>Two independent sources, two numbers a fifth of a point apart, one conclusion.</b> It is set out at this length because the distribution count is the thing the index gate reads, and a miscounted day there is a gate that shuts for a reason that was never real.</p>
<p class="note"><strong>Inside the index, 16 rose and 33 fell</strong>, and the Nifty finished <b>2.90% above its 21-day average</b> &mdash; still well clear of it after a one-percent down day. <b>India VIX fell 2.37% to 15.77</b>, which is not what fear looks like.</p>

<h3 class="sub" id="pre-rotation">What actually happened on Tuesday: the large caps fell and the small caps did not</h3>
<p class="sub">Measured from the exchange&rsquo;s index archive rather than from any renderer.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>1 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Nifty Auto</b></td><td class="bad">&minus;1.96%</td><td class="l">the day&rsquo;s worst, after +1.92% on Monday</td></tr>
<tr><td class="l">Nifty Realty &middot; PSU Bank</td><td class="bad">&minus;1.67% &middot; &minus;1.26%</td><td class="l">both gave back the whole of Monday&rsquo;s advance</td></tr>
<tr><td class="l"><b>Nifty 50</b> &middot; Nifty Bank</td><td class="bad"><b>&minus;0.98%</b> &middot; &minus;0.96%</td><td class="l">Monday&rsquo;s leader was Tuesday&rsquo;s drag, exactly as the 09:31 live read called it</td></tr>
<tr><td class="l">Nifty Midcap 150</td><td class="bad">&minus;0.40%</td><td class="l">the hinge &mdash; down, but by less than half the large-cap fall</td></tr>
<tr><td class="l"><b>Nifty Consumer Durables</b></td><td class="pass"><b>+1.10%</b></td><td class="l"><b>the best index of the day, and one of only two that fell on Monday</b></td></tr>
<tr><td class="l"><b>Nifty Smallcap 250</b> &middot; Microcap 250</td><td class="pass"><b>+0.87%</b> &middot; +0.55%</td><td class="l">green against a red large-cap board</td></tr>
<tr><td class="l">Nifty Media</td><td class="pass">+0.70%</td><td class="l">the other index that fell on Monday, also up</td></tr>
</tbody></table></div>
<p class="note"><strong>The call written live on yesterday&rsquo;s page at 09:31 held for the whole session, which is worth recording because most intraday calls do not.</strong> It read <em>&ldquo;this is Monday in reverse &mdash; the broader market carrying on without the index&rdquo;</em>, with the smallcaps already green while the Nifty was red. <b>Six hours later the board closed in precisely that shape</b>, and the two sectors that had been Monday&rsquo;s only losers were Tuesday&rsquo;s two best. <b>That is rotation rather than retreat</b>, and it is the reason a one-percent fall in the headline index is not being read here as a turn.</p>

<h3 class="sub" id="pre-gates">The two gates &mdash; both open, and wider than on Tuesday</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>54.22%</b> above their own 20-day average, against a five-session mean of <b>46.39%</b>, on <b>889</b> names &mdash; a <b>7.83-point</b> margin</td><td class="l pass"><span>OPEN</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l">Nifty 50 <b>+3.12% over its 20-day average</b> and <b>+6.73% over its 50-day exponential</b>, in a <b>Confirmed Uptrend</b> with <b>one</b> distribution day</td><td class="l pass"><span>OPEN</span></td></tr>
</tbody></table></div>
<p class="note"><strong>The margin nearly doubled on a day the index fell, and that is the whole story of Tuesday in one line.</strong> On Tuesday morning the breadth margin was <b>4.10 points</b>; it is now <b>7.83</b>. The level rose from 50.96% to <b>54.22%</b> while the index lost a percent. <b>More of the market was above its own average at Tuesday&rsquo;s close than at Monday&rsquo;s, on a day the Nifty fell.</b> Smallcaps sit <b>+1.69%</b> over their own 20-day average. The derived regime reads <b>bull</b> on prices.</p>
<p class="note"><strong>&#9888; The regime printer&rsquo;s staleness misread is unchanged, and is now a day older.</strong> It reports MarketSmith&rsquo;s status as &ldquo;<em>CONFIRMED_UPTREND, 47d stale &mdash; ignored</em>&rdquo; by reading the interval&rsquo;s <b>start</b> date as its as-of date. <b>MarketSmith&rsquo;s own 1 December mail reads CONFIRMED UPTREND and so do we.</b> It is cosmetic today only because the price regime carries the decision on its own; the follow-through gate refuses to buy on &ldquo;unknown or stale&rdquo;, so a display fault sits one step from a real refusal. On the fix list, not fixed.</p>
<p class="note"><strong>&#9888; And the follow-through date is still disputed.</strong> We count the Confirmed Uptrend from <b>2 November</b>; MarketSmith&rsquo;s 1 December mail counts it from <b>15 October</b>. <b>Status and distribution count are the same either way</b>, so nothing on this page turns on it &mdash; but it is the date the gate reads, and it has now been carried unresolved for three sessions.</p>

<h3 class="sub" id="pre-entries">Three buys resting into the open</h3>
<p class="sub">Placed on Tuesday evening after a full audit of each, and verified at the broker. <b>They are triggers, not positions</b> &mdash; nothing is owned until one fires, and a trigger that never fires is the correct outcome, not a miss.</p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>trigger</th><th>stop</th><th>stop width</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>LAURUSLABS</b></td><td>&#8377;2,578.85</td><td>&#8377;2,445.00</td><td class="l">5.19%</td><td class="l">All three accounts. <b>MarketSmith has its industry group, Medical&ndash;Diversified, at rank 27 of 56</b> &mdash; inside O&rsquo;Neil&rsquo;s ceiling of 40, and improving</td></tr>
<tr><td class="l"><b>ICICIBANK</b></td><td>&#8377;1,688.47</td><td>&#8377;1,553.40</td><td class="l">8.00%</td><td class="l">All three accounts. A large cap, and the wider stop is what that costs</td></tr>
<tr><td class="l"><b>ETERNAL</b></td><td>&#8377;382.56</td><td>&#8377;351.96</td><td class="l">8.00%</td><td class="l"><b>akul and t-ramprasad only</b> &mdash; t-default already had a resting entry on the name and a second was refused, correctly. <b>Its group, Retail&ndash;Internet, is rank 16 of 32</b></td></tr>
</tbody></table></div>
<p class="note"><strong>Two of the three sit in industry groups MarketSmith marks as improving and inside the rank-40 ceiling, which is independent confirmation and not our own scan agreeing with itself.</strong> The third, ICICIBANK, carries the opposite flag and it is on its own stored audit: <b>foreign ownership fell from 43.87% to 34.68% over four quarters</b>, with domestic institutions reducing alongside. <b>That was known before it was placed and it was placed anyway</b>, on a deliberate decision rather than an oversight, because the setup and the gates passed. It is repeated here so that nobody reads a fill as an endorsement of the ownership trend.</p>
<p class="note"><strong>A fill arrives unprotected and the recovery is manual.</strong> If any of the three fires this morning, the position must be adopted and reconciled against the broker before the stop can be relied on. <b>A stop check that reads our own records is not a check</b>, and it has ticked green over naked positions before.</p>

<h3 class="sub" id="pre-book">The open book at Tuesday&rsquo;s close</h3>
<p class="note"><strong>t-default reconciles clean.</strong> A dry run late on Tuesday reads <b>13 open trades against 13 holdings and 16 live triggers at the broker, with no naked position</b> &mdash; the three extra triggers being the entries above. That is the broker&rsquo;s own answer, not ours.</p>
<p class="note"><strong>The two other accounts hold shares that are not ours and are left alone.</strong> <b>akul</b> shows one untracked holding, <b>SILVERBEES</b>; <b>t-ramprasad</b> shows five &mdash; ADANIPORTS, ETERNAL, PAYTM, TMCV and VAML. <b>These are pre-existing and belong to the account holders.</b> Nothing is reconciled, adjusted or acted on there, and they are listed only so that a reconciliation report showing six untracked rows is not mistaken for six faults.</p>
<p class="note"><strong>&#9888; t-ramprasad already holds ETERNAL, and a buy trigger for ETERNAL now rests in that same account.</strong> The two are unrelated &mdash; theirs is a pre-existing holding we do not touch, ours would be a new tracked position with its own stop &mdash; but they will sit side by side in the same holdings list, and the distinction is only obvious to someone who already knows it.</p>

<h3 class="sub" id="pre-faults">&#9888; What is broken in the machinery behind this page</h3>
<p class="note"><strong>Six scheduled jobs are failing or have never run, and two of them matter today.</strong> Read at 01:00 IST.</p>
<ol class="note">
<li><strong>The morning report build has been dead since 27 November</strong> &mdash; <b>63 hours silent, two consecutive failures, last error <code>SystemExit</code></b>. The identical 18:00 build succeeds every evening. <b>This is why there was no page for this morning until it was built by hand</b>, and the cause is still not found.</li>
<li><strong><code>settle-exits</code> &mdash; 128 hours silent, four consecutive failures.</strong> Trades that were stopped out stay marked open. This is the one with a real consequence for the numbers on this site.</li>
<li><strong><code>evening-scan</code> &mdash; 199 hours silent.</strong> The scans have been run by hand instead, which is why setups keep appearing on these pages; a dead scheduler is not missing data.</li>
<li><strong><code>sync-universe</code> &mdash; failed again at 17:00 on Monday</strong>, two consecutive failures, last success 27 November. It had been reported fixed; it is not.</li>
<li><strong><code>refresh-ratings</code> and <code>sync-parking</code> have never run at all</strong>, on any day since they were defined.</li>
<li><strong>&#9888; The setups table below is a session out of date, and two of its rows are names already bought.</strong> Its own run stamps read <b>SWING 30 November 20:00, WEEKLY 20:11, ETF 21:00, ETF&ndash;WEEKLY 21:01</b> &mdash; so the tables were built from the <b>30 November</b> close, not Tuesday&rsquo;s, and that is a direct consequence of <code>evening-scan</code> being dead. <b>GLAND and TIMEX still show in it as actionable at 8 of 8 gates, with entries around &#8377;3,503 and &#8377;766</b>; both were bought on <b>1 December</b> and appear in the open trades below. <b>Nothing may be placed from that table.</b> Placing from it would buy two names this book already holds.</li>
<li><strong>The open-trade count below and the reconciliation above do not agree, and both are right about different things.</strong> The table reads <b>38 open</b>, including two parking lots with no stop recorded; the reconciliation reads <b>13 open trades against 13 holdings</b> in t-default. <b>The 13 is t-default checked against the broker; the 38 is every row the book still calls open across all three accounts</b> &mdash; and with <code>settle-exits</code> dead for 128 hours, stopped-out trades have not been closed off. <b>The broker&rsquo;s count is the one that is true.</b></li>
<li><strong>The hand-written sections of this page are the ones that were checked.</strong> Where the generated sections below disagree with anything above &mdash; the IPO board in particular, the setups table, and &ldquo;how the market opened&rdquo; &mdash; the hand-written reading is the one to use.</li>
</ol>

<h3>MarketSmith, 1 December &mdash; read in full</h3>
<p><strong>Market Pulse: CONFIRMED UPTREND, one distribution day &mdash; both unchanged.</strong> The Nifty fell <b>0.98% to 25,893.25</b> with <b>16 of the fifty advancing</b>, on volume <b>23.63% lower</b> than Monday&rsquo;s. <b>They do not count it as a distribution day, and for the same reason we do not.</b> The index sits <b>2.90% above its 21-day average</b>.</p>
<p>Sectors on their board: <b>Auto &minus;1.96</b>, Realty &minus;1.67, PSU Bank &minus;1.26, Nifty 50 &minus;0.98, Bank &minus;0.96, Midcap 150 &minus;0.40; against <b>Consumer Durables +1.10</b>, <b>Smallcap 250 +0.87</b>, Media +0.70 and Microcap 250 +0.55. <b>India VIX &minus;2.37% to 15.77.</b></p>
<p class="note"><strong>Two industry-group ranks that bear directly on what rests at the broker this morning.</strong> <b>Retail&ndash;Internet is rank 16 of 32</b>, which is <b>ETERNAL</b>; <b>Medical&ndash;Diversified is rank 27 of 56</b>, which is <b>LAURUSLABS</b>. <b>Both are inside O&rsquo;Neil&rsquo;s rank-40 ceiling</b> and both are names we have a resting entry on &mdash; the overlap was checked before the orders went in, not found afterwards.</p>
<p class="note"><strong>Their model portfolio fell 0.18% with no changes made</strong>, and two of the names it holds are also ours: <b>SONACOMS +2.57%</b> and <b>NAVINFLUOR +2.10%</b> on the day. <b>Nothing is bought from their list</b>; the overlap is recorded because a position two independent processes arrived at is worth more than one either found alone.</p>
<p class="note"><strong>Their buy watchlist is unchanged at the same ten names.</strong> An unchanged watchlist after a one-percent down day is itself a reading &mdash; they did not take anything off it.</p>
<p class="note"><strong>One corporate action worth knowing.</strong> <b>Emcure&rsquo;s promoter group is selling up to 2.87%</b> to meet minimum public shareholding norms. <b>EMCURE was looked at and skipped on 1 December on its RS rating</b>, so this changes nothing for us; it is recorded because promoter selling and a compliance sale are different things and the headline will not distinguish them.</p>
<p class="note"><strong>And the standing disagreement.</strong> They date the Confirmed Uptrend from 15 October; we date it from 2 November. <b>Same status, same distribution count, different age.</b> It is written down rather than reconciled, for the third session running.</p>
"""


PREMARKET_2026_12_03 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Thursday 3 December, written off Wednesday&rsquo;s close. <strong>The Nifty 50 fell 0.86% to 25,670.00, a second down day in a row</strong> &mdash; and for the second day in a row it fell on <em>lighter</em> trade: <b>312.06 million shares against 402.18 million on Tuesday, volume down 22.4%</b>. <strong>That is not a distribution day and it has not been counted as one.</strong> The count stays at <b>one</b>, and MarketSmith&rsquo;s own closing mail reaches the same conclusion in its own words.</p>
<p class="sub"><strong>KMCSHIL was bought in all three accounts on Wednesday and entries remain armed.</strong> What rests at the broker into this morning is set out two sections down. <b>Everything above the generated sections on this page is stamped Wednesday 2 December</b> and was read between 17:00 and 20:00 IST; it will be refreshed once the exchange opens and MarketSmith&rsquo;s pre-open mail lands.</p>

<h3 class="sub" id="pre-distribution">Two falls, two volume contractions, still one distribution day</h3>
<p class="note"><strong>The same test as yesterday, run again from the exchange&rsquo;s own index archive, because the distribution count is what the index gate reads.</strong> A distribution day is a fall of consequence on <em>heavier</em> trade. Wednesday was a <b>0.86%</b> fall on <b>312,059,069 shares</b> against Tuesday&rsquo;s <b>402,181,052</b> &mdash; <b>down 22.4%</b>. Tuesday had been a 0.98% fall on volume down 23.8%. <b>Two consecutive down days, both on volume contracting by more than a fifth.</b> MarketSmith, reading a different volume series, puts it plainly: <i>&ldquo;although the index declined by more than 0.2%, the fall came on lower volume than the previous session and therefore does not qualify as a fresh distribution day.&rdquo;</i> <b>Two independent sources, one conclusion, for the second session running.</b></p>
<p class="note"><strong>What did deteriorate is breadth inside the index, and it deteriorated sharply.</strong> On Tuesday <b>16 of the fifty advanced</b>; on Wednesday <b>11 did, against 39 declines</b>. The Nifty&rsquo;s cushion over its 21-day average fell from <b>2.90% to 1.88%</b>, though it is still <b>7.76% above its 50-day</b> and only <b>2.67% below its 52-week high</b>. <b>India VIX rose 2.04% to 16.10</b> &mdash; the first rise of consequence in a week, and small. The index traded a <b>277.05-point range and closed 133.20 above its low</b>, which is to say it closed in the upper half of its own day rather than on the floor.</p>

<h3 class="sub" id="pre-rotation">Wednesday was not Tuesday in a different hat &mdash; this time the broad market fell too</h3>
<p class="sub">Measured from the exchange&rsquo;s index archive rather than from any renderer.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>2 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Nifty IT</b></td><td class="bad"><b>&minus;2.24%</b></td><td class="l">the day&rsquo;s worst by a street, and the sector MarketSmith already has under pressure</td></tr>
<tr><td class="l">Nifty FMCG &middot; Oil &amp; Gas</td><td class="bad">&minus;1.45% &middot; &minus;1.35%</td><td class="l">defensives and energy together, which is not a rotation shape</td></tr>
<tr><td class="l">Nifty PSE &middot; Consumer Durables &middot; Realty</td><td class="bad">&minus;1.08% &middot; &minus;1.04% &middot; &minus;1.02%</td><td class="l">Consumer Durables was Tuesday&rsquo;s <em>best</em> index at +1.10%</td></tr>
<tr><td class="l"><b>Nifty Midcap 150</b></td><td class="bad"><b>&minus;1.04%</b></td><td class="l">this time the mid caps fell by <em>more</em> than the Nifty, not less</td></tr>
<tr><td class="l"><b>Nifty 50</b> &middot; Nifty Bank</td><td class="bad"><b>&minus;0.86%</b> &middot; &minus;0.60%</td><td class="l">the banks held up better than the index for once</td></tr>
<tr><td class="l"><b>Nifty Smallcap 250</b></td><td class="bad"><b>&minus;0.42%</b></td><td class="l"><b>red, and it snapped a four-session winning streak</b> &mdash; it was +0.87% on Tuesday</td></tr>
<tr><td class="l">Nifty Auto &middot; Healthcare &middot; Pharma</td><td class="pass">+0.08% &middot; +0.03% &middot; +0.03%</td><td class="l"><b>the only three green indices on the whole board</b>, and all three by rounding</td></tr>
</tbody></table></div>
<p class="note"><strong>Yesterday this page said Tuesday was rotation rather than retreat, and gave the reason: the smallcaps were green while the index was red. That reading does not survive Wednesday, and it is being withdrawn rather than restated.</strong> On Wednesday the Smallcap 250 fell <b>0.42%</b> and the Midcap 150 fell <b>1.04%</b>, more than the Nifty itself. <b>Only three of seventeen indices closed green and the best of them managed +0.08%.</b> That is not money moving from large caps into small ones; <b>that is a market that fell more or less everywhere</b>, with the damage simply concentrated in IT. <b>The honest description of Wednesday is a narrow, orderly, low-volume decline</b> &mdash; orderly because the volume contracted and the index closed in the upper half of its range, narrow because 39 of the fifty fell.</p>
<p class="note"><strong>MarketSmith&rsquo;s own sector board now carries two sectors under pressure and nine in confirmed uptrends.</strong> <b>Metal and IT are Uptrend Under Pressure</b>; Bank, Pharma, Financial Services, FMCG, Realty, Energy, Auto, Media and Consumer Durables are all Confirmed Uptrend. <b>IT has been the marked sector for three sessions and it was the one that broke on Wednesday</b>, led by <b>TCS &minus;3.92%</b>, <b>HCLTECH &minus;2.69%</b>, Tech Mahindra &minus;1.94% and Infosys &minus;1.76%. A sector flag that precedes the fall by three days is worth more than one that follows it.</p>

<h3 class="sub" id="pre-gates">The two gates &mdash; both open a third session, on a margin a third of Tuesday&rsquo;s</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>50.17%</b> above their 20-day average, against a five-session mean of <b>48.01%</b> &mdash; a <b>2.16-point</b> margin</td><td class="l pass"><span>OPEN</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l">Nifty 50 in a <b>Confirmed Uptrend</b> with <b>one</b> distribution day, and the index <b>1.38%</b> above its 20-day average. <b>MarketSmith reads it the same way</b></td><td class="l pass"><span>OPEN</span></td></tr>
</tbody></table></div>
<p class="note"><strong>Open, but narrowing, and that is the whole of what this table says.</strong> Wednesday is the third session in a row with both gates open &mdash; 30 November, 1 December, 2 December &mdash; after seven straight shut sessions, 19 to 27 November. <b>The margin, though, has gone 4.10 points &rarr; 7.83 &rarr; 2.16.</b> The level itself fell from <b>54.22% to 50.17%</b> while the mean it is measured against rose from <b>46.39% to 48.01%</b>, so both halves moved the wrong way at once. <b>Half the universe is above its own 20-day line and half is below</b>; on Tuesday it was a little over 54%. A single poor session from here closes it.</p>
<p class="note"><strong>&#9888; We and MarketSmith still disagree about the follow-through date, and only one of us can be right.</strong> We date the Confirmed Uptrend from <b>2 November</b>; <b>MarketSmith&rsquo;s 2 December mail dates it from 15 October</b>. <b>The status is the same either way and so is the distribution count, so nothing on this page turns on it</b> &mdash; what differs is the age of the trend, by about two and a half weeks. It is written down rather than quietly reconciled, because the follow-through date is the thing the entry gate reads, and a date nobody checked is how a gate comes to be measured against the wrong day.</p>
<p class="note"><strong>The four broad indices do not agree with each other, and the smallest is the one dissenting.</strong> Nifty 50, Nifty Next 50 and Nifty Midcap 150 all read <b>Confirmed Uptrend</b>, carrying <b>one</b>, <b>two</b> and <b>three</b> distribution days respectively. <b>NIFTY Smallcap 100 is still only a Rally Attempt, and it carries six.</b> The gate reads the broad indices, so this does not shut anything; it is worth holding in mind that the part of the market most of these setups live in has not yet confirmed, and is the part accumulating distribution fastest.</p>

<h3 class="sub" id="pre-entries">Eight buys resting into the open</h3>
<p class="sub">Read from the brokers on Wednesday evening, not from our own records. <b>They are triggers, not positions</b> &mdash; nothing is owned until one fires, and a trigger that never fires is the correct outcome rather than a miss. <b>Each carries its stop, which arms on the fill and not before.</b></p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>trigger</th><th class="l">resting in</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>ACUTAAS</b></td><td>&#8377;4,173.83</td><td class="l">all three</td><td class="l"><b>On MarketSmith&rsquo;s own buy watchlist</b>, and <b>MarketSmith files it under Medical&ndash;Generic Drugs</b>, a group whose rank has improved from 60 to 19 over three months. <b>Our own table files the same name under Chemicals&ndash;Specialty instead</b>, so the two processes disagree on where it belongs and that is left standing rather than resolved by picking the flattering one</td></tr>
<tr><td class="l"><b>EMCURE</b></td><td>&#8377;2,406.80</td><td class="l">all three</td><td class="l"><b>&#9888; Promoters disclosed a sale of up to 2.87% by 18 December.</b> Group Medical&ndash;Supplies, rank improved from 25 to 15 over three months</td></tr>
<tr><td class="l"><b>ETERNAL</b></td><td>&#8377;382.56</td><td class="l">all three</td><td class="l">Group Retail&ndash;Internet, rank improved from 32 to 16 over three months. <b>t-ramprasad separately holds 192 shares that are not ours</b> &mdash; see below</td></tr>
<tr><td class="l"><b>FREDUN</b></td><td>&#8377;1,757.01</td><td class="l">all three</td><td class="l">Came out of Wednesday&rsquo;s hand-run scan as well</td></tr>
<tr><td class="l"><b>ICICIBANK</b></td><td>&#8377;1,688.47</td><td class="l">all three</td><td class="l">A large cap. <b>Foreign ownership fell from 43.87% to 34.68% over four quarters</b> &mdash; known before it was placed, placed anyway, repeated so a fill is not read as an endorsement</td></tr>
<tr><td class="l"><b>KPL</b></td><td>&#8377;4,258.20</td><td class="l">all three</td><td class="l">Also on Wednesday&rsquo;s scan</td></tr>
<tr><td class="l"><b>LAURUSLABS</b></td><td>&#8377;2,578.85</td><td class="l">all three</td><td class="l">Group Medical&ndash;Diversified, rank improved from 56 to 27 over three months, and inside the ceiling</td></tr>
<tr><td class="l"><b>TFCILTD</b></td><td>&#8377;175.84</td><td class="l"><b>t-default and akul only</b></td><td class="l"><b>t-ramprasad already holds 232 shares of it</b> at &#8377;173.12, so a second entry there was refused &mdash; correctly</td></tr>
</tbody></table></div>
<p class="note"><strong>Four of the eight sit in industry groups MarketSmith marks as improving and inside O&rsquo;Neil&rsquo;s rank-40 ceiling, and one of those four is on their buy watchlist outright.</strong> <b>The other four carry no group reading on this page at all</b>, which is not a pass mark and is not written as one. <b>That is independent confirmation rather than our own scan agreeing with itself</b> &mdash; the two lists were built separately and compared afterwards.</p>
<p class="note"><strong>&#9888; KMCSHIL appears further down this page as a fresh buy candidate, and it must not be read as one.</strong> The scanner tables below are produced from the close and do not know what the book holds, so <b>KMCSHIL shows there with an entry, a stop and a size</b> even though <b>it was bought on Wednesday in all three accounts</b> and is a position, not a setup. <b>It is not to be bought again.</b> The same applies to anything else in those tables that already appears in the open book above &mdash; the book is the authority, and the scanner is a list of names, not a list of instructions.</p>
<p class="note"><strong>&#9888; A fill arrives unprotected, and the recovery is manual.</strong> If any of the eight fires this morning the position has to be adopted and reconciled against the broker before its stop can be relied on. <b>A stop check that reads our own records is not a check</b> &mdash; it has ticked green over naked positions before, which is why the reconciliation below is run against the broker every time.</p>

<h3 class="sub" id="pre-book">The open book at Wednesday&rsquo;s close</h3>
<p class="note"><strong>KMCSHIL was bought in all three accounts on Wednesday, and it is the one new position.</strong> <b>t-default filled 1,381 shares at &#8377;187.8094</b>, <b>akul 152 at &#8377;187.8554</b> and <b>t-ramprasad 95 at &#8377;192.5774</b> &mdash; the third account filled higher because it was placed later, and that difference is carried, not averaged away. <b>Stops rest at &#8377;180.00 in t-default and akul</b>; <b>t-ramprasad&rsquo;s rests at &#8377;183.87</b>, and that is deliberate. The instruction was 180 for the name, but t-ramprasad&rsquo;s entry is &#8377;4.77 higher, so moving its stop down to 180 would <em>widen</em> the loss that account carries rather than match the others. <b>It has been left at 183.87 and raised rather than changed quietly.</b></p>
<p class="note"><strong>&#9888; The realised risk on t-default&rsquo;s KMCSHIL came out above the figure it was sized to.</strong> It was sized off a trigger of <b>&#8377;187.24</b> and filled at <b>&#8377;187.8094</b>, which puts the realised risk <b>7.9% above the figure it was sized to</b>. <b>A risk figure is a target and the fill is what spends it</b> &mdash; the gap is the slippage between the trigger and the price that actually traded, it is recorded, and nothing was re-sized afterwards to make the arithmetic look right.</p>
<p class="note"><strong>Every held position in all three accounts has a live stop at the broker.</strong> A dry reconciliation run against the broker late on Wednesday reads <b>t-default 14 open trades, 14 holdings, 22 live triggers</b>; <b>akul 12 open trades, 13 holdings, 20 triggers</b>; <b>t-ramprasad 15 open trades, 19 holdings, 22 triggers</b>. <b>t-default reconciles entirely clean.</b> That is the broker&rsquo;s own answer and not our record of it, which is the only version of this check worth running.</p>
<p class="note"><strong>The other two accounts hold shares that are not ours, and they are left alone.</strong> <b>akul</b> shows one, <b>SILVERBEES</b>; <b>t-ramprasad</b> shows four &mdash; ADANIPORTS, ETERNAL, PAYTM and TMCV. <b>These are pre-existing and belong to the account holders.</b> Nothing is reconciled, adjusted or acted on there, and they are listed only so that five untracked rows in a reconciliation report are not read as five faults.</p>
<p class="note"><strong>&#9888; One of those rows disappeared on Wednesday and we did not sell it.</strong> t-ramprasad&rsquo;s untracked list was five on Tuesday and is four now: <b>VAML is gone entirely &mdash; 60 units sold at &#8377;395.05</b>, which was the whole position. The order carries a tag this service has never written. <b>It was not ours, and it reads as the account holder&rsquo;s own sale</b>, but it is written down here rather than assumed, because the alternative reading is that something sold a holding on its own.</p>
<p class="note"><strong>&#9888; NAVINFLUOR is held in t-default only.</strong> <b>22 shares in t-default, none in akul, none in t-ramprasad.</b> The three accounts are supposed to hold the same names, so this is a break and it is said out loud rather than smoothed over. It is also the one name where our book and MarketSmith&rsquo;s model portfolio touch, and it rose <b>2.84%</b> on a day the index fell.</p>
<p class="note"><strong>&#9888; EMCURE&rsquo;s promoters are selling, and EMCURE entries rest in two accounts.</strong> The disclosed intent is a sale of <b>up to 2.87% by 18 December</b>. <b>Resting entries are live in t-default and akul.</b> Nothing has been cancelled on the strength of it &mdash; cancelling an entry silently is its own prohibition &mdash; but a promoter selling into a breakout is the kind of fact that should be read before a trigger fires, not after.</p>

<h3 class="sub" id="pre-faults">&#9888; What is broken in the machinery behind this page</h3>
<p class="note"><strong>Six scheduled jobs are failing or have never run, and the first three are the ones with consequences today.</strong> Read from the heartbeat table on Wednesday afternoon.</p>
<ol class="note">
<li><strong>The morning report build has been dead since 27 November</strong> &mdash; <b>78 hours silent, three consecutive failures, last error <code>SystemExit</code></b>, last success 27 November 09:32. The identical evening build succeeds. <b>This page exists because it was built by hand; nothing would have built it otherwise</b>, and the cause is still not found. It was two consecutive failures yesterday and it is three today, so it is getting worse rather than recovering.</li>
<li><strong><code>settle-exits</code> &mdash; 143 hours silent, four consecutive failures</strong>, last success 24 November. Trades that were stopped out stay marked open, which is why the open-trade count in the generated sections below runs ahead of what the brokers actually hold. <b>The broker&rsquo;s count is the true one.</b></li>
<li><strong><code>evening-scan</code> &mdash; 214 hours silent</strong>, last success 19 November. <b>The scans on this page were run by hand on Wednesday evening against Wednesday&rsquo;s close.</b> A dead scheduler is not missing data, and it is not a reason to publish a stale table &mdash; but it does mean every setup shown here was produced by a manual run that somebody has to remember to do.</li>
<li><strong><code>sync-universe</code> &mdash; 70 hours silent</strong>, two consecutive failures, last success 27 November. It was reported fixed once already; it is not fixed.</li>
<li><strong><code>refresh-ratings</code> and <code>sync-parking</code> have never run at all</strong>, on any day since they were defined.</li>
<li><strong>&#9888; A new fault, found on Wednesday evening: a long job can die and leave the thing waiting on it waiting forever.</strong> The weekly scan was launched at 17:57 and the client sat attached to it until <b>21:04</b> &mdash; <b>three hours and seven minutes</b> &mdash; with <b>no job behind it anywhere in that window</b>. It had died silently and the wait reported nothing. <b>A client attached to a dead job cannot tell the difference between working and gone.</b> Every long run has since been launched detached and polled instead, which is the only arrangement that can see the difference.</li>
<li><strong>SHUKRAMED still has no chart on this site</strong>, for the fourth day. <b>Neither price source holds an unbroken run long enough to draw one</b> &mdash; one carries only a handful of bars, the other a longer but broken series, and the chart needs a continuous month. <b>The exact counts are not repeated here because they come from a diagnostic this page cannot show.</b> <b>It is held in all three accounts.</b></li>
<li><strong>The hand-written sections of this page are the ones that were checked.</strong> Where the generated sections below disagree with anything above &mdash; the IPO board in particular, the setups table, and &ldquo;how the market opened&rdquo; &mdash; <b>the hand-written reading is the one to use.</b></li>
</ol>

<h3>MarketSmith, 2 December &mdash; read in full</h3>
<p><strong>Market Pulse: CONFIRMED UPTREND, one distribution day &mdash; both unchanged for the fourth session.</strong> The Nifty fell <b>0.86% to 25,670.00</b> with <b>11 of the fifty advancing and 39 declining</b>, on volume lower than Tuesday&rsquo;s. <b>They do not count it as a distribution day, and they say why</b>: the fall came on lighter trade. The Sensex fell <b>1.01% to 83,630.69</b>. The index sits <b>1.88% above its 21-day average</b>, <b>7.76% above its 50-day</b> and <b>2.67% below its 52-week high</b>.</p>
<p class="note"><strong>&#9888; They attach an explicit warning to the status, which they did not do on Tuesday.</strong> In their words: <i>&ldquo;should the distribution day count increase or Nifty breach key support levels, we may downgrade the market status to Uptrend Under Pressure.&rdquo;</i> <b>That is a conditional, not a downgrade</b>, and the conditions have not been met &mdash; but it is the first time in this run that they have written one down, and it is recorded here for that reason.</p>
<p>Leaders on their board: <b>Trent +3.76</b>, Adani Ports +1.95, Max Health +1.28, Hindalco +1.22, Bajaj Auto +0.58. Laggards: <b>TCS &minus;3.92</b>, Interglobe &minus;3.08, BSE &minus;2.70, HCLTECH &minus;2.69, Tata Motors PV &minus;2.59.</p>
<p class="note"><strong>They added Trent to their model portfolio, and our own rulebook would refuse it.</strong> The 14:15 alert gives a buy range of <b>&#8377;4,000&ndash;4,200</b> on a pivot of &#8377;4,000 out of a <b>22-week consolidation</b>, with <b>EPS Rank 88</b> and <b>Buyer Demand A+</b> &mdash; but a <b>Relative Strength of 81</b>, which is the weakest reading of the three and the one our own pass would stop on. <b>Nothing is bought from their list</b>, so this changes nothing operationally; it is written down because a disagreement between two processes is more informative than an agreement, and this is a clean one. <b>Their 14:12 version of the same mail printed a garbled buy range of &ldquo;&#8377;4,000&ndash;3,569&rdquo; and was corrected three minutes later</b>, which is a reminder that a single read of a single mail is one source.</p>
<p class="note"><strong>Their model portfolio and our book touched at one name.</strong> <b>NAVINFLUOR rose 2.84%</b> on a day the index fell, and we hold it &mdash; though <b>in t-default only</b>, which is a break across the three accounts and is noted in the book section above. Their other movers were IGIL +4.84% and TVSMOTOR +1.37%, against TITAN and INDOMIM both &minus;2.32%.</p>
<p class="note"><strong>Fifteen industry groups are inside O&rsquo;Neil&rsquo;s rank-40 ceiling and improving over three months, and six of them contain names our own scans surfaced on Wednesday.</strong> <b>Medical&ndash;Supplies, 25 &rarr; 15, is EMCURE</b>; <b>Retail&ndash;Internet, 32 &rarr; 16, is ETERNAL</b>; <b>Medical&ndash;Generic Drugs, 60 &rarr; 19, is ACUTAAS</b>; <b>Retail&ndash;Specialty, 26 &rarr; 5, is LENSKART</b>; <b>Leisure&ndash;Movies, 51 &rarr; 26, is PVRINOX</b>; <b>Banks&ndash;Money Center, 142 &rarr; 20, is where UNIONBANK sits</b>. <b>Each pair is the group&rsquo;s rank three months ago and its rank now</b>, out of the couple of hundred groups they track. <b>All six of those names came out of our own scan independently</b>, and the overlap was found by comparing two finished lists rather than by looking for it. Also improving, on the same reading: Food&ndash;Dairy 33 &rarr; 8, Leisure&ndash;Lodging 101 &rarr; 10, Transportation&ndash;Airline 80 &rarr; 14, Real Estate 67 &rarr; 22 and Retail&ndash;Department Stores 88 &rarr; 25.</p>
<p class="note"><strong>Their five-day industry leaders are construction and defence, and we hold nothing in either.</strong> Machinery&ndash;Construction/Mining <b>+8.86%</b>, Aerospace/Defense <b>+7.51%</b>, Retail&ndash;Supermarkets +6.80%, Oil &amp; Gas Transport/Pipeline +6.68%, Computer&ndash;Networking +6.45%. <b>Recorded, not acted on</b> &mdash; a five-day group move is not a setup.</p>
<p class="note"><strong>Their buy watchlist is unchanged at ten names</strong>: Raghav Productivity, Rubicon Research, <b>Acutaas Chemicals</b>, Sudeep Pharma, <b>Lenskart</b>, MCX, Nykaa, <b>Union Bank</b>, Cemindia and PNB Housing. <b>Three of the ten are also on our own board.</b></p>
<p class="note"><strong>Company news they carried, none of which we act on.</strong> L&amp;T won the Bangalore airport T2 Phase-II order, reported at <b>&#8377;5,000&ndash;10,000 crore</b>; Jio and Accenture announced a joint venture at <b>$240 million each</b>; Diamond Power signed a <b>&#8377;2,314 crore</b> MoU with Adani Energy; Shilpa Biologicals licensed its first ADC biosimilar to Brazil&rsquo;s Cristalia; and Senores&rsquo; Apnar Pharma received a USFDA EIR for Vadodara.</p>
<p class="note"><strong>And the standing disagreement, now in its fourth session.</strong> They date the Confirmed Uptrend from <b>15 October</b>; we date it from <b>2 November</b>. <b>Same status, same distribution count, different age.</b> It is written down rather than reconciled, because it is the date the follow-through gate reads and it has never been settled.</p>
"""

PREMARKET_2026_12_04 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Friday 4 December, written off Thursday&rsquo;s close. <strong>The Nifty 50 fell 0.08% to 25,648.50 &mdash; a third down day in a row, and by some distance the smallest of the three.</strong> For the third session running it fell on <em>lighter</em> trade: <b>302.59 million shares, volume down 3.01%</b>. <strong>That is not a distribution day and it has not been counted as one. The count stays at one.</strong> And this time the broad market was <em>green</em> underneath the index: <b>the Smallcap 250 rose 0.20% and the Midcap 150 rose 0.04%</b> while the Nifty was red.</p>
<p class="sub"><strong>&#9888; The RBI&rsquo;s rate decision lands at 10:00 IST this morning &mdash; forty-five minutes after the open, and after every at-the-open order has already fired.</strong> That is the single most important fact on this page and it is dealt with first, below. <b>Everything above the generated sections is stamped Thursday 3 December</b> and was read between 17:00 and 19:30 IST; it will be refreshed once the exchange opens and MarketSmith&rsquo;s pre-open mail lands.</p>

<h3 class="sub" id="pre-rbi">&#9888; The policy decision lands 45 minutes after our orders do</h3>
<p class="note"><strong>The Monetary Policy Committee met 2&ndash;4 December and announces at 10:00 IST today.</strong> The repo rate is <b>5.50%</b>. <b>More than nine in ten economists in the Reuters poll expect 5.75%</b> &mdash; a <b>25 basis point rise</b> &mdash; and a minority argue for fifty. The RBI raised by 25bp in <b>October, its first increase since February 2023</b>, and that vote was unanimous. The next meeting is 3&ndash;5 February.</p>
<p class="note"><strong>The arithmetic that matters here is not the rate, it is the clock.</strong> <b>At-the-open orders fire in the pre-open auction at 09:15.</b> The decision is read out at <b>10:00</b>. <b>Any entry that fills this morning is therefore filled into a market that has not yet heard the policy</b>, and will be held through the one scheduled event most likely to move the banks and the rate-sensitives in the session it was bought. <b>Nothing has been cancelled on the strength of it</b> &mdash; cancelling entries quietly is its own prohibition, and a hike that is 90% expected is in the price already. It is written down so that a bad fifteen minutes at 10:00 is read as a known risk that was taken deliberately, and not as a surprise.</p>
<p class="note"><strong>Thursday&rsquo;s tape already shows the market positioning for it.</strong> <b>Nifty PSU Bank fell 1.76%, the worst index on the board; Nifty Bank fell 0.80% and Private Bank 0.39%.</b> Against that, <b>Healthcare rose 1.70% and Pharma 0.94%</b> &mdash; the two groups with the least to do with the policy rate. <b>That is a market selling rate risk and buying the absence of it</b>, on the day before the decision. It is a reading of one session, not a forecast.</p>

<h3 class="sub" id="pre-distribution">Three falls, three volume contractions, still one distribution day</h3>
<p class="note"><strong>The same test, run a third time, because the distribution count is what the index gate reads.</strong> A distribution day is a fall of consequence on <em>heavier</em> trade. Thursday was a <b>0.08%</b> fall on volume <b>down 3.01% to 302.59 million</b>. Tuesday fell 0.98% on volume down 23.8%; Wednesday fell 0.86% on volume down 22.4%. <b>Three consecutive down days, every one of them on contracting volume.</b> MarketSmith&rsquo;s own closing mail reaches the same conclusion and says so: the decline did not qualify as a fresh distribution day. <b>Two independent sources, one answer, for the third session running.</b></p>
<p class="note"><strong>And the fall itself barely happened.</strong> <b>Eight hundredths of one percent</b> &mdash; 20.65 points. The index <b>opened higher at 25,779.85</b>, ran to <b>25,820.00</b>, fell to <b>25,480.75</b> and <b>closed 167.75 above its low</b> inside a <b>339.25-point range</b>. <b>Advances 23, declines 27</b>, which is nearly even and a long way from Wednesday&rsquo;s 11-against-39. The Nifty sits <b>1.24% above its 21-day average</b>, <b>7.32% above its 50-day</b> and <b>2.88% below its 52-week high</b>. <b>The cushion over the 21-day has now fallen three sessions running: 2.90% &rarr; 1.88% &rarr; 1.24%.</b></p>

<h3 class="sub" id="pre-rotation">This time the broad market was green under a red index</h3>
<p class="sub">Measured from the exchange&rsquo;s own index archive rather than from any renderer. <b>Seven of twenty indices closed green, one flat, twelve red.</b></p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>3 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Nifty Healthcare</b></td><td class="pass"><b>+1.70%</b></td><td class="l"><b>the day&rsquo;s best by a street</b>, and the sector our own scan&rsquo;s pass list is built out of</td></tr>
<tr><td class="l">Nifty Pharma &middot; Media</td><td class="pass">+0.94% &middot; +0.78%</td><td class="l">Pharma carries <b>zero distribution days</b> on our own board</td></tr>
<tr><td class="l">Nifty Energy &middot; PSE</td><td class="pass">+0.33% &middot; +0.27%</td><td class="l">Energy is a sector where we and MarketSmith disagree &mdash; see below</td></tr>
<tr><td class="l"><b>Nifty Smallcap 250</b> &middot; <b>Midcap 150</b></td><td class="pass"><b>+0.20%</b> &middot; <b>+0.04%</b></td><td class="l"><b>both green while the Nifty was red</b> &mdash; the exact opposite of Wednesday</td></tr>
<tr><td class="l">Nifty Oil &amp; Gas</td><td>0.00%</td><td class="l">unchanged to two decimals</td></tr>
<tr><td class="l"><b>Nifty 50</b> &middot; Next 50 &middot; Consumer Durables</td><td class="bad"><b>&minus;0.08%</b> &middot; &minus;0.03% &middot; &minus;0.06%</td><td class="l">the index and its neighbours all red by rounding</td></tr>
<tr><td class="l">Nifty FMCG &middot; Auto &middot; Realty</td><td class="bad">&minus;0.22% &middot; &minus;0.25% &middot; &minus;0.51%</td><td class="l">Realty is rate-sensitive and sold before the decision</td></tr>
<tr><td class="l">Nifty Metal &middot; <b>Nifty IT</b></td><td class="bad">&minus;0.61% &middot; <b>&minus;0.77%</b></td><td class="l"><b>both are the sectors MarketSmith has under pressure</b>, and both fell again</td></tr>
<tr><td class="l"><b>Nifty Bank</b> &middot; Private Bank</td><td class="bad"><b>&minus;0.80%</b> &middot; &minus;0.39%</td><td class="l">the public ones were hit far harder than the private ones</td></tr>
<tr><td class="l"><b>Nifty PSU Bank</b></td><td class="bad"><b>&minus;1.76%</b></td><td class="l"><b>the worst index on the board, by more than double</b></td></tr>
</tbody></table></div>
<p class="note"><strong>Wednesday&rsquo;s reading on this page was that the market fell more or less everywhere and the rotation story did not survive. Thursday reverses that, and the reversal is written down rather than the earlier sentence quietly deleted.</strong> On Wednesday the Smallcap 250 fell 0.42% and the Midcap 150 fell 1.04%, both worse than the Nifty. <b>On Thursday both closed green while the Nifty closed red.</b> Advances inside the fifty went from 11 to 23. <b>The damage on Thursday was concentrated almost entirely in the banks</b>, and the banks have a scheduled reason to be sold the day before a rate decision. <b>The honest description of Thursday is a flat index with a firm broad market and one frightened sector.</b></p>
<p class="note"><strong>&#9888; Our sector board and MarketSmith&rsquo;s disagree in three places, and all three are written down rather than reconciled to whichever reads better.</strong> <b>Energy: we read Under Pressure with three distribution days, they read Confirmed Uptrend</b> &mdash; and Energy rose 0.33% on Thursday. <b>IT: we read Confirmed Uptrend with five distribution days, they read Uptrend Under Pressure</b> &mdash; and IT fell 0.77%. <b>Metal: we read Rally Attempt with six, they read Uptrend Under Pressure.</b> <b>On the two that moved, their reading was the better one on the day.</b> That is one session and proves nothing, but it is the direction of the disagreement and it is recorded as it fell.</p>

<h3 class="sub" id="pre-gates">&#9888; The breadth gate shut on Thursday &mdash; no new entries on Friday</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>52.55%</b> above their 20-day average on <b>980</b> names, against a five-session mean of <b>52.94%</b> &mdash; <b>0.39 points below it</b></td><td class="l bad"><span>SHUT</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l">Nifty 50 in a <b>Confirmed Uptrend</b> with <b>one</b> distribution day. <b>MarketSmith reads it the same way</b>, and attaches no new warning to it. Nifty <b>1.04% over its 20-day</b> and <b>4.92% over its 50-day EMA</b></td><td class="l pass"><span>OPEN</span></td></tr>
</tbody></table></div>
<p class="note"><strong>&#9888; An earlier draft of this section said both gates were open on a 53.16% reading against a 51.17% mean. That was wrong and it is corrected here rather than quietly replaced.</strong> Those figures were taken in the afternoon, before the evening scan had finished and while the universe was still partly yesterday&rsquo;s. <b>The completed scan reads 52.55% against a five-session mean of 52.94% on 980 names &mdash; below the mean, so the breadth gate is SHUT.</b> The masthead and the tables further down this page carry the correct figure and always did; <b>where this page disagreed with itself, the generated number was the right one.</b></p>
<p class="note"><strong>So the run of open sessions is three, not four: 30 November, 1 and 2 December, and it ended on the 3rd.</strong> The level barely moved &mdash; <b>53.16% &rarr; 52.55%</b> on the complete universe &mdash; but the five-session mean it is measured against kept rising, and caught it. <b>The gate measures improvement against the recent past, and the recent past has now overtaken the present.</b> That is exactly what it is built to catch after a three-day decline.</p>
<p class="note"><strong>What that means on Friday morning, in plain terms. No new entry is to be placed while breadth reads below its mean.</strong> <b>The eight triggers already resting are not affected</b> &mdash; they were armed while the gate was open, they are live orders at the broker, and cancelling resting entries quietly is its own prohibition. <b>They may fill, and a fill still gets its stop, its adoption and its reconciliation in the usual way.</b> What is barred is arming anything new off Thursday&rsquo;s scan, including the seven tight-stop names listed below. <b>Protection does not pause with entries</b>: trailing, exits and reconciliation run as normal.</p>
<p class="note"><strong>The four broad indices still do not agree, and the smallest is still the dissenter.</strong> Nifty 50, Next 50 and Midcap 150 all read <b>Confirmed Uptrend</b> with <b>one</b>, <b>two</b> and <b>three</b> distribution days. <b>NIFTY Smallcap 100 is a Rally Attempt on day 22, with six distribution days and no follow-through date at all.</b> That is unchanged from Wednesday and from Tuesday. <b>The part of the market almost every setup on this page lives in has not confirmed, and is accumulating distribution faster than anything else on the board</b> &mdash; even on a day its 250-name cousin closed green.</p>
<p class="note"><strong>&#9888; The follow-through disagreement is now in its fifth session.</strong> We date the Confirmed Uptrend from <b>2 November</b>; <b>MarketSmith dates it from 15 October</b>. Same status, same distribution count, different age by about two and a half weeks. <b>Nothing on this page turns on it</b> &mdash; it is written down because the follow-through date is what the entry gate reads, and a date nobody has checked is how a gate comes to be measured against the wrong day.</p>

<h3 class="sub" id="pre-entries">Eight buys resting into the open, and the cash to fund none of them</h3>
<p class="sub">Read from the broker on Thursday evening, not from our own records. <b>These are triggers, not positions</b> &mdash; nothing is owned until one fires, and a trigger that never fires is the correct outcome rather than a miss. Quantities are the main account&rsquo;s; the other two carry the same names at their own sizes.</p>
<div class="scroll"><table><thead><tr><th class="l">symbol</th><th>trigger</th><th>qty</th><th>deploys</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>ANGELONE</b></td><td>&#8377;394.79</td><td>563</td><td>&#8377;2,22,267</td><td class="l">Placed Thursday</td></tr>
<tr><td class="l"><b>EMCURE</b></td><td>&#8377;2,406.80</td><td>77</td><td>&#8377;1,85,324</td><td class="l"><b>&#9888; Promoters are selling into 18 December</b> &mdash; raised, not yet ruled on</td></tr>
<tr><td class="l"><b>ETERNAL</b></td><td>&#8377;382.56</td><td>450</td><td>&#8377;1,72,152</td><td class="l">Placed Thursday</td></tr>
<tr><td class="l"><b>ICICIBANK</b></td><td>&#8377;1,688.47</td><td>74</td><td>&#8377;1,24,947</td><td class="l">The large cap in the batch</td></tr>
<tr><td class="l"><b>LAURUSLABS</b></td><td>&#8377;2,578.85</td><td>75</td><td>&#8377;1,93,414</td><td class="l"><b>&#9888; It also appears in the scanner tables below.</b> It is already armed &mdash; not a fresh name</td></tr>
<tr><td class="l"><b>MCX</b></td><td>&#8377;4,105.70</td><td>41</td><td>&#8377;1,68,334</td><td class="l"><b>On MarketSmith&rsquo;s own buy watchlist</b>, unchanged for two sessions. <b>&#9888; The stop is the open question</b> &mdash; see the note below this table</td></tr>
<tr><td class="l"><b>RPEL</b></td><td>&#8377;2,038.07</td><td>170</td><td>&#8377;3,46,472</td><td class="l">The largest single commitment resting</td></tr>
<tr><td class="l"><b>TFCILTD</b></td><td>&#8377;175.84</td><td>1,037</td><td>&#8377;1,82,346</td><td class="l">Placed Thursday</td></tr>
</tbody></table></div>
<p class="note"><strong>&#9888; If every one of these fires at the open, they commit about &#8377;15,95,255. The main account went into Thursday night with &#8377;33,011 of free cash.</strong> <b>That is the single thing most likely to matter on Friday morning</b> &mdash; roughly &#8377;15.6 lakh short if the whole batch triggers at once. The gap is covered from the parking fund, and the standing rule is that it is covered <b>reactively</b>: nothing is sold until a buy has actually been refused for want of money. <b>So some of these are expected to be rejected first and funded second</b>, and a rejection in the morning order book is the process working rather than a failure. <b>What is not acceptable is a rejection nobody notices</b> &mdash; and the two secondary accounts hold no parking fund at all, so a refusal there simply stands.</p>
<p class="note"><strong>&#9888; MCX rests with a tighter stop than the one asked for, and that gap has not been closed.</strong> The instruction for this name was a stop at <b>&#8377;3,770</b>. <b>Placed at that level the stop sat 8.18% below the entry, over the width cap, and the placement was refused</b> &mdash; correctly, and the refusal said so in terms: a stop that wide means either no nearby swing low or an extended entry. <b>The trigger that actually rests therefore carries a tighter stop</b>, sized so the risk lands near the budget. <b>Widening it back to 3,770 once it fills is a decision, not a correction, and it is his.</b> It is raised here rather than quietly done either way.</p>
<p class="note"><strong>Not everything placed on Thursday resolved during the session.</strong> Five names filled, one was rejected outright in two accounts, and one was refused because the price had already run through its own trigger before the order could rest &mdash; but the eight above did <b>not</b> resolve and carry into Friday. The fills are set out in the book section below.</p>
<p class="note"><strong>&#9888; Ten names in Thursday&rsquo;s scanner output are not available to buy. Seven are held and three are already armed.</strong> Those setup tables &mdash; on the daily report this page sits beside &mdash; are produced from the close and do not know what the book holds or what is resting. <b>Held in the main account: AARTIPHARM, ACUTAAS, FREDUN, KPL, GLAND, NAVINFLUOR and PVRINOX</b>, each appearing there with an entry, a stop and a size as though it were new. <b>Already resting as triggers: LAURUSLABS and RPEL</b> &mdash; both of them in the seven-name tight-stop list below, which is the list most likely to be acted on &mdash; <b>and EMCURE</b>, which the MarketSmith section names. <b>None of those ten is to be bought.</b> <b>Of the seven tight-stop names, only four are not already held or armed: SHYAMMETL, KRISHANA, SCPL and RAYMOND &mdash; and with the breadth gate shut, none of the four is to be placed on Friday either.</b> The same applies to anything else in those tables that appears in the open book &mdash; the book is the authority; the scanner is a list of names, not a list of instructions.</p>
<p class="note"><strong>&#9888; A fill arrives unprotected, and the recovery is manual.</strong> Every one of the eight that fires this morning has to be adopted and reconciled against the broker before its stop can be relied on. <b>A stop check that reads our own records is not a check</b> &mdash; it has ticked green over naked positions before, which is why the reconciliation below is run against the broker every time.</p>

<h3 class="sub" id="pre-book">The book at Thursday&rsquo;s close</h3>
<p class="note"><strong>Thursday was the busiest session this book has had: one stop-out at the open and five names bought.</strong> <b>SHUKRAMED was stopped out in the pre-open auction in all three accounts</b> &mdash; <b>t-default 2,000 shares at an average of &#8377;78.58</b>, <b>t-ramprasad 379 at &#8377;78.61</b>, <b>akul 265 at &#8377;78.41</b>. That was the gap-down that followed the board&rsquo;s approval of a <b>&#8377;526.5 crore preferential warrant issue to a promoter entity at &#8377;117</b>, which took the stock to a 20% lower circuit on 2 December; the EGM is 31 December. <b>The stop did what a stop is for and the position is closed.</b></p>
<p class="note"><strong>Five names were bought, and the fills are carried as they happened rather than averaged into one tidy number.</strong> <b>SANSERA</b> &mdash; t-default 45 at &#8377;5,035.35, akul 5 at &#8377;5,036.20, t-ramprasad 7 at &#8377;5,042.51. <b>ACUTAAS</b> &mdash; 51 at &#8377;4,215.00, 3 at &#8377;4,173.90, 2 at &#8377;4,215.00. <b>FREDUN</b> &mdash; 116 at &#8377;1,769.48, 13 at &#8377;1,763.88, 19 at &#8377;1,763.29. <b>KPL</b> &mdash; 43 at &#8377;4,259.00, 3 at &#8377;4,271.70, 2 at &#8377;4,271.10. <b>The three accounts filled at different prices because they were placed at different moments</b>, and that difference is carried, not smoothed.</p>
<p class="note"><strong>&#9888; KDDL is the break, and it is a funding break rather than a decision.</strong> <b>t-default holds 47 shares at &#8377;4,865. akul and t-ramprasad hold none.</b> Both rejected for insufficient funds &mdash; t-ramprasad twice. <b>The three accounts are supposed to hold the same names, so this is a break and it is said out loud.</b> A second KDDL entry in t-default was separately refused later with <i>&ldquo;trigger condition already satisfied&rdquo;</i>, which is the broker declining to rest a trigger the price had already passed. That refusal was correct.</p>
<p class="note"><strong>Cash was freed reactively, after orders failed, and never before.</strong> <b>LIQUIDCASE was sold seven times across the three accounts during the session</b>, each time only after a buy had actually been rejected for want of funds: <b>t-default 7,943 units for about &#8377;9.31 lakh</b>, <b>akul 480 units for about &#8377;0.56 lakh</b>, <b>t-ramprasad 417 units for about &#8377;0.49 lakh</b>, all around &#8377;117.21. <b>What remains parked: t-default 22,035 units, akul 3,186, t-ramprasad 2,105.</b> Nothing was pre-funded and nothing but the parking fund was sold.</p>
<p class="note"><strong>A dry reconciliation run against the brokers on Thursday evening.</strong> <b>t-default 18 open trades, 18 holdings, 27 live triggers</b>; <b>akul 15 / 16 / 23</b>; <b>t-ramprasad 18 / 22 / 25</b>. <b>That is the broker&rsquo;s own answer, not our record of it</b>, which is the only version of this check worth running.</p>
<p class="note"><strong>&#9888; One real fault came out of it: GCSL&rsquo;s quantity does not match in t-default.</strong> <b>We record 438 shares across the tracked lots; the broker holds 163.</b> <b>Every exit is sized from our number</b>, so a stop firing on this name would try to sell shares that are not there. <b>It is open, it is raised, and it is not being fixed quietly</b> &mdash; a quantity correction decides which lot is real. Separately, the <b>GCSL add leg remains unfunded</b>: it was rejected again overnight, &#8377;234,471.65 short, and nothing was sold to cover it because an add leg is not a protection failure.</p>
<p class="note"><strong>The other two accounts hold shares that are not ours, and they are left alone.</strong> <b>akul: SILVERBEES.</b> <b>t-ramprasad: ADANIPORTS, ETERNAL, PAYTM and TMCV.</b> <b>These are pre-existing and belong to the account holders.</b> Nothing is reconciled, adjusted or acted on there; they are listed only so that five untracked rows in a reconciliation report are not read as five faults.</p>
<p class="note"><strong>&#9888; A single PTCIL share in akul does not match what was written about it before.</strong> It had been recorded as pre-existing and not ours. <b>Thursday&rsquo;s reconciliation counts it as tracked</b> &mdash; which would make it a position of ours. <b>MarketSmith added PTC Industries to their own model portfolio on Thursday morning</b>, which is a coincidence worth knowing and not a reason to decide either way. <b>One share is immaterial in rupees and the contradiction is not</b>, so it is written down unresolved rather than settled by picking the convenient reading.</p>
<p class="note"><strong>The other account breaks, listed rather than smoothed.</strong> <b>NAVINFLUOR</b> is t-default only, 22 shares. <b>GLAND</b> is t-default 49 and t-ramprasad 2, with none in akul. <b>TIMEX</b> is t-default 195 and t-ramprasad 12, none in akul. <b>RATNAVEER</b> (130) and <b>TFCILTD</b> (232) are t-ramprasad only. <b>Every one of these is a break from the rule that the three accounts hold the same names</b>, and none of them is new.</p>

<h3 class="sub" id="pre-scan">What Thursday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>The evening scan ran clean and complete for the first time in a fortnight &mdash; all seven scanners, 41 minutes, finishing at 18:11.</strong> It produced <b>19 names passing every one of the eight conditions</b>. <b>Seven of those nineteen have a stop inside the width cap</b>, which is the list that matters: <b>LAURUSLABS</b> (2.9% stop), <b>RPEL</b> (3.0%), <b>SHYAMMETL</b> (3.6%), <b>KRISHANA</b> (3.8%), <b>ACUTAAS</b> (4.6%, already held), <b>SCPL</b> (4.8%) and <b>RAYMOND</b> (4.9%). <b>The other twelve pass on quality and fail on stop width</b>, and a stop too wide is the setup telling you the entry is extended.</p>
<p class="note"><strong>The scan and MarketSmith agree, and they were built separately.</strong> <b>RPEL and ACUTAAS are on MarketSmith&rsquo;s ten-name buy watchlist and on our own eight-of-eight pass list</b>, arrived at by two processes that do not read each other. <b>And the agreement extends past the names to the theme</b>: MarketSmith&rsquo;s improving industry groups include <b>Medical&ndash;Ethical Drugs at rank 6</b>, <b>Medical&ndash;Generic Drugs at 21</b>, <b>Medical&ndash;Diversified at 26</b> and <b>Medical&ndash;Supplies at 16</b> &mdash; while our own pass list is thick with healthcare, and <b>Healthcare was the best index on the board at +1.70%</b>. <b>Three independent readings pointing at the same sector on the same day is the strongest signal on this page.</b> It is also the cue to be careful: a crowded theme is still a crowded theme.</p>
<p class="note"><strong>What moved, by group.</strong> <b>101 names rose 3% or more.</b> The densest clusters: <b>Steel&ndash;Producers, 4 names averaging +6.5%</b>; <b>Machinery&ndash;General Industrial, 6 averaging +5.8%</b>; <b>Electrical&ndash;Power Equipment, 6 averaging +5.7%</b>; <b>Medical&ndash;Diversified, 7 averaging +5.2%</b>; <b>Chemicals&ndash;Specialty, 7 averaging +5.1%</b>. <b>Recorded, not acted on</b> &mdash; a one-day group move is not a setup.</p>
<p class="note"><strong>&#9888; No held name and no candidate on this page has results due in the next five sessions.</strong> The diary that does matter: <b>SAMBHV has an analyst plant visit today</b>, <b>MLKFOOD&rsquo;s board meets today on an interim dividend</b>, and <b>Fortis&rsquo;s board meets on 7 December</b>. None of those is a results date and none of them touches the book.</p>

<h3 class="sub" id="pre-faults">&#9888; What is broken in the machinery behind this page</h3>
<p class="note"><strong>The good news first, because it is real and it is new.</strong> <b>The evening chain ran end to end on Thursday for the first time in two weeks</b>: the scan succeeded at 18:11 after 41 minutes with all seven scanners recorded, and the report build succeeded at 18:17 off a <em>complete</em> scan rather than a stale one. <b>The tables below were not hand-run.</b></p>
<ol class="note">
<li><strong>&#9888; The dyno is out of memory, and this is the most likely single cause of everything under it.</strong> It is running at <b>about 170% of its 512&nbsp;MB allowance</b>, logging a memory-quota error roughly <b>every twenty-two seconds</b>, with worker processes being killed and replaced through the day. <b>Raising the allowance costs money and is therefore not a decision this page makes.</b> It is put here, at the top of the list, because the faults below are what an out-of-memory box looks like from the outside.</li>
<li><strong><code>sync-universe</code> has now failed four times in a row.</strong> A timing budget was deployed against it and was <em>not</em> the cause. The traceback is gone with the rolled logs. <b>It is the one job still failing with no explanation at all</b>, and finding out why is the next piece of work.</li>
<li><strong>The morning report build is still overdue.</strong> The identical evening build now succeeds, which narrows it considerably but does not close it. <b>Two of twenty-eight scheduled jobs are overdue; these are the two.</b></li>
<li><strong>One of our own log lines is now the loudest thing in the logs and it obstructed Thursday&rsquo;s diagnosis directly.</strong> The reactive funding check writes roughly <b>seventeen thousand lines a day</b>. <b>Searching for the scan&rsquo;s own completion returned nothing but that noise until it was filtered out by hand</b>, which is how the scan came to be reported as possibly dead at 18:23 when in fact it had finished cleanly at 18:11. <b>That alarm was wrong and the correction belongs here rather than buried.</b> The fix is a one-line change and it is deliberately <em>not</em> being deployed while orders are in flight.</li>
<li><strong>The &ldquo;no holding without a trade row&rdquo; check fails on five names</strong> &mdash; ADANIPORTS, ETERNAL, PAYTM, SILVERBEES and TMCV. <b>All five are the pre-existing holdings listed above and none of them is a fault.</b> It is repeated every day because a red check nobody explains eventually gets ignored, and then a real one gets ignored with it.</li>
<li><strong>The hand-written sections of this page are the ones that were read by eye, and that is not the same as the ones that are right.</strong> Where the generated sections below disagree on something a hand-written section was <em>composed</em> from &mdash; the IPO board in particular, the setups table, and &ldquo;how the market opened&rdquo;, all three of which can be a session stale &mdash; <b>the hand-written reading is the one to use.</b> <b>&#9888; Never for a measured figure.</b> Breadth, the gate verdict, distribution days, prices, quantities and stops come from the scan and from the broker, and <b>on any of those the generated number wins outright</b>. That is written here because the first draft of the gate section above broke it: it carried an afternoon breadth reading that called the gate open, on a page whose own masthead said shut, above eight resting buys. <b>A hand-written sentence is never an override of a measurement.</b></li>
</ol>

<h3>MarketSmith, 3 December &mdash; read in full</h3>
<p><strong>Market Pulse: CONFIRMED UPTREND, one distribution day &mdash; both unchanged for a fifth session.</strong> The Nifty fell <b>0.08% to 25,648.50</b> with <b>23 of the fifty advancing and 27 declining</b>, on volume of <b>302.59 million, down 3.01%</b>. <b>They do not count it as a distribution day and they say why</b>: the fall came on lighter trade. The Sensex fell <b>0.31% to 83,367.37</b>. The index sits <b>1.24% above its 21-day average</b>, <b>7.32% above its 50-day</b> and <b>2.88% below its 52-week high</b>. <b>They attach no new warning to the status</b> &mdash; the conditional downgrade language they added on 2 December is not repeated.</p>
<p class="note"><strong>Their sector board: two under pressure, nine confirmed, and eleven of sixteen sectors lower on the day.</strong> <b>Metal and IT remain Uptrend Under Pressure</b>; Bank, Pharma, Financial Services, FMCG, Realty, Energy, Auto, Media and Consumer Durables are Confirmed Uptrend. <b>Best: Healthcare +1.70%, Pharma +0.94%, Media +0.78%, Energy +0.33%, PSE +0.27%. Worst: PSU Bank &minus;1.76%, Bank &minus;0.80%, IT &minus;0.77%, Metal &minus;0.61%, Realty &minus;0.51%.</b> Midcaps fell about 0.2% on their reading and smallcaps rose 0.13%.</p>
<p class="note"><strong>Fifteen industry groups sit inside O&rsquo;Neil&rsquo;s rank-40 ceiling and improved over three months, and the healthcare cluster among them is the striking part.</strong> <b>Medical&ndash;Ethical Drugs is rank 6</b>, <b>Medical&ndash;Supplies 16</b>, <b>Medical&ndash;Products 17</b>, <b>Medical&ndash;Generic Drugs 21</b> and <b>Medical&ndash;Diversified 26</b> &mdash; <b>five medical groups inside the top thirty at once.</b> Also inside the ceiling: Retail&ndash;Specialty 7, Food&ndash;Dairy 8, Leisure&ndash;Lodging 10, Machinery&ndash;Materials Handling 11, Transportation&ndash;Airline 13, Retail&ndash;Internet 14, Retail&ndash;Department Stores 15, Banks&ndash;Money Center 22, Real Estate 24 and Leisure&ndash;Movies 27. <b>Names they file in those groups that our own scan surfaced independently</b>: ALIVUS and CORONA in the rank-6 group, MILKYMIST in Food&ndash;Dairy, TRENT in Department Stores, EMCURE in Supplies, DIVISLAB, GLENMARK and ACUTAAS in Generic Drugs, LAURUSLABS and PPLPHARMA in Diversified, PVRINOX in Movies.</p>
<p class="note"><strong>Their buy watchlist is unchanged at ten names for a second session</strong>: Raghav Productivity, Rubicon Research, <b>Acutaas Chemicals</b>, Sudeep Pharma, <b>Lenskart</b>, <b>MCX</b>, Nykaa, Union Bank, Cemindia and PNB Housing. <b>An unchanged watchlist after three consecutive down days is itself a reading</b> &mdash; they took nothing off it. <b>Three of the ten touch our board: ACUTAAS and MCX are live to us, and LENSKART is held in all three accounts.</b></p>
<p class="note"><strong>They added PTC Industries to their model portfolio at 10:17.</strong> <b>We do not buy from their model portfolio</b> &mdash; their lists are read as corroboration, never as an instruction &mdash; so this changes nothing operationally; it is recorded because a single PTCIL share sits in akul and its provenance is unresolved, as set out in the book section above. Their portfolio returned <b>+0.44%</b> on the day. <b>Where their book and ours touch: SONACOMS +3.18% and NAVINFLUOR &minus;1.15%</b>, and we hold both &mdash; though NAVINFLUOR in t-default only, which is a break.</p>
<p class="note"><strong>And the standing disagreement, now in its fifth session.</strong> They date the Confirmed Uptrend from <b>15 October</b>; we date it from <b>2 November</b>. <b>Same status, same distribution count, different age.</b> Written down rather than reconciled, because it is the date the follow-through gate reads and it has never been settled.</p>
"""


PREMARKET_2026_12_07 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Monday 7 December, written off Friday&rsquo;s close. <strong>The Nifty 50 rose 0.20% to 25,698.90, snapping a three-day losing streak on the day the RBI raised by fifty basis points.</strong> It did so on <em>lighter</em> trade &mdash; <b>296.63 million shares, volume down 1.97%</b> &mdash; which makes it a rise of no great conviction rather than an accumulation day. <strong>The count of distribution days stays at one.</strong> And underneath the index the session was <em>worse</em> than the headline: <b>19 of the fifty advanced and 31 declined</b>, so the gain was carried by a handful of large banks and IT names.</p>
<p class="sub"><strong>&#9888; The breadth gate is SHUT. No new entry is to be armed off Friday&rsquo;s scan.</strong> That is the single operative fact on this page and it is set out in full below. <b>Everything above the generated sections is stamped Friday 4 December</b> and was read on Sunday evening; <b>MarketSmith&rsquo;s own pre-open mail for Monday arrived at 08:57 and has been read in full &mdash; it is set out in the next section.</b> <b>Nothing on this page may be read as an instruction to buy.</b></p>

<h3 class="sub" id="pre-ms">What MarketSmith sent at 08:57 this morning</h3>
<p class="note"><strong>Their market pulse is unchanged: Confirmed Uptrend, one distribution day.</strong> <b>Two independent sources, one answer, for the fifth session running.</b> They continue to date the follow-through from <b>15 October</b> &mdash; Nifty +1.7% on higher volume, Sensex +2.11% &mdash; against our own board&rsquo;s <b>5 November</b>. <b>Same status, same count, different age by about three weeks</b>, and it stays written down rather than reconciled.</p>
<p class="note"><strong>The overnight tape is the reason to read this page slowly.</strong> <b>US non-farm payrolls fell by 6,000 against a forecast of +86,000</b>, with unemployment at <b>4%</b> &mdash; a negative print where growth was expected. <b>The Nasdaq fell 2.6% and the S&amp;P 500 1.5%</b>; the US 10-year yield dropped <b>7 basis points to 5.01%</b>. Europe was flat: <b>STOXX 600 656.60, DAX +0.4%</b>. <b>Brent fell 1.4% to $91.63</b>, the Dollar Index eased 0.13%, the rupee sat at <b>93.03</b> and Comex gold at <b>$3,756.40</b>. <b>Against that, GIFT Nifty was quoted 25,831 at 8:15 a.m.</b> versus Friday&rsquo;s close of <b>25,698.90</b> &mdash; India indicated higher on a night Wall Street was sold.</p>
<p class="note"><strong>Flows, which have been the one consistently supportive reading.</strong> <b>FPIs have bought &#8377;12,733 crore across December&rsquo;s first four sessions</b>, following a record <b>&#8377;1.56 lakh crore in November</b>. <b>Friday itself was mixed: FIIs &minus;&#8377;456 crore, DIIs +&#8377;743 crore.</b> Forex reserves fell <b>$1.51 billion to $699.39 billion</b>. <b>A month of record foreign buying and a day of small foreign selling are both true</b>, and neither is a signal on its own.</p>
<p class="note"><strong>Their buy watchlist, recorded because it touches the book in one place.</strong> <b>Rossell Techsys, Marine Electricals (India), Quality Power Electrical Equipments, Inox India, Jyoti CNC Automation, Ramkrishna Forgings, BHEL, BSE and Fine Organic Industries.</b> <b>&#9888; Rossell Techsys is already held in all three accounts.</b> That is a coincidence of view, not a reason to add &mdash; and in any case <b>nothing new is armed this morning</b>, their list included. <b>Their weekend idea list named Sky Gold &amp; Diamonds, Rubicon Research, Marine Electricals, Sedemac Mechatronics and Raghav Productivity Enhancers</b>; Rubicon Research is a name this book has traded before and is not held now.</p>
<p class="note"><strong>One stock note lands directly on a position opened on Friday.</strong> <b>Angel One&rsquo;s F&amp;O average daily turnover reached a 29-month high, up 13.7% month on month, with commodity turnover at a record.</b> <b>ANGELONE was bought on Friday in the main and second accounts and is held in the third from an earlier fill</b> &mdash; the operating news is favourable and it changes nothing about the stop, which is where the risk actually lives.</p>

<h3 class="sub" id="pre-rbi">&#9888; The policy correction: fifty basis points, not twenty-five</h3>
<p class="note"><strong>Friday&rsquo;s page on this site said more than nine in ten economists expected a 25 basis point rise to 5.75%, with a minority arguing for fifty. The minority was right, and the correction is made here rather than quietly replaced.</strong> <b>The Monetary Policy Committee raised the repo rate by 50 basis points to 6.00%</b> &mdash; double the consensus, and the largest single increase of this cycle. <b>The forecast on that page was wrong in size, though not in direction</b>, and anything written on it that leaned on a 25bp outcome should be read with that in mind.</p>
<p class="note"><strong>What is remarkable is that the market took it well.</strong> The decision landed at 10:00, forty-five minutes after every at-the-open order had already fired &mdash; the exact exposure Friday&rsquo;s page flagged in advance. <b>The banks, which Thursday&rsquo;s tape had sold hard in anticipation, closed as the day&rsquo;s leadership instead</b>: <b>Nifty PSU Bank +1.94%, Private Bank +1.44%, Bank +1.33%</b>, with AXISBANK +2.52% and KOTAKBANK +2.44% among the fifty&rsquo;s best. <b>A hawkish surprise that the rate-sensitives rallied into is a market that had already priced worse</b>, and it is the single most useful thing Friday tells us about positioning. It is one session and it is not a forecast.</p>
<p class="note"><strong>The risk that was taken deliberately on Friday did not cost anything.</strong> Nothing was cancelled ahead of the decision, which was the right call for the reason given at the time: cancelling resting entries quietly is its own prohibition, and the fills that went in before 10:00 were not harmed by what came after. <b>That it worked does not make it a rule.</b> The next scheduled policy date is <b>3&ndash;5 February</b>.</p>

<h3 class="sub" id="pre-distribution">A rise on lighter volume is not an accumulation day either</h3>
<p class="note"><strong>The same test the falls get, applied to a rise, because a one-sided test is not a test.</strong> Friday rose <b>0.20%</b> on volume <b>down 1.97% to 296.63 million</b>. That makes four consecutive sessions &mdash; three down, one up &mdash; on contracting volume. <b>A distribution day is a fall of consequence on heavier trade; Friday was not a fall at all, so the count holds at one</b>, and MarketSmith reads it the same way. <b>Two independent sources, one answer, for the fourth session running.</b></p>
<p class="note"><strong>The shape of the day matters more than the close.</strong> The index <b>opened at 25,677.65</b> against a prior close of 25,648.50, ran to <b>25,802.65</b>, fell to <b>25,457.15</b> and finished at <b>25,698.90</b> &mdash; in the <b>upper third of a 345.50-point range</b>, having been <b>191 points lower intraday</b>. <b>That is a day that was sold on the news and bought back</b>. The Nifty now sits <b>1.21% above its 21-day average</b>, <b>7.46% above its 50-day</b> and <b>2.56% below its 52-week high</b>. <b>The cushion over the 21-day stopped shrinking: 2.90% &rarr; 1.88% &rarr; 1.24% &rarr; 1.21%.</b></p>

<h3 class="sub" id="pre-rotation">Nine of seventeen green, and the leadership changed hands</h3>
<p class="sub">Measured from the exchange&rsquo;s own index archive rather than from any renderer. <b>Nine of seventeen indices closed higher.</b> India VIX fell 1.65% to <b>15.06</b> &mdash; deliberately kept off the ranked chart, because that chart ranks by size of move and a fall in fear is not a sector leading.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>4 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Nifty IT</b> &middot; <b>PSU Bank</b></td><td class="pass"><b>+1.94%</b> &middot; <b>+1.94%</b></td><td class="l"><b>joint best on the board</b> &mdash; and IT is a sector MarketSmith has <em>under pressure</em></td></tr>
<tr><td class="l">Nifty Private Bank &middot; Bank</td><td class="pass">+1.44% &middot; +1.33%</td><td class="l"><b>the exact groups Thursday sold ahead of the decision</b></td></tr>
<tr><td class="l">Nifty FMCG &middot; Oil &amp; Gas</td><td class="pass">+0.84% &middot; +0.50%</td><td class="l">the defensives came along rather than leading</td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="pass"><b>+0.20%</b></td><td class="l">about a tenth of the day&rsquo;s best sector move, and <b>31 of the fifty fell</b></td></tr>
<tr><td class="l">Nifty Pharma &middot; Metal</td><td class="bad">&minus;0.17% &middot; &minus;0.19%</td><td class="l">Pharma gave back a little of Thursday&rsquo;s +0.94%</td></tr>
<tr><td class="l">Nifty Healthcare &middot; PSE</td><td class="bad">&minus;0.42% &middot; &minus;0.53%</td><td class="l"><b>Healthcare led on Thursday and lagged on Friday</b> &mdash; one session, no trend</td></tr>
<tr><td class="l">Nifty Energy &middot; Auto</td><td class="bad">&minus;0.61% &middot; &minus;0.62%</td><td class="l">autos were weak across the board; Energy is a disputed sector &mdash; see below</td></tr>
<tr><td class="l"><b>Nifty Consumer Durables</b></td><td class="bad"><b>&minus;1.20%</b></td><td class="l"><b>the worst index on the board</b></td></tr>
</tbody></table></div>
<p class="note"><strong>The leadership on Friday was almost exactly the inverse of Thursday&rsquo;s, and that is worth saying plainly rather than threading into a story.</strong> <b>Thursday: PSU Bank &minus;1.76% worst, Healthcare +1.70% best. Friday: PSU Bank +1.94% joint best, Healthcare &minus;0.42%.</b> <b>Two sessions, two opposite readings, one scheduled event in between.</b> The honest description is a market that de-risked the rate-sensitives into the decision and bought them straight back out of it &mdash; not a rotation into banks, and certainly not a rotation out of healthcare.</p>
<p class="note"><strong>&#9888; Our sector board and MarketSmith&rsquo;s now disagree in four places, up from three, and all four are written down rather than reconciled to whichever reads better.</strong> <b>Energy: we read Under Pressure with three distribution days, they read Confirmed Uptrend</b> &mdash; and Energy fell 0.61%. <b>IT: we read Confirmed Uptrend with six, they read Uptrend Under Pressure</b> &mdash; and IT was the joint best index at +1.94%. <b>Metal: we read Rally Attempt with six, they read Uptrend Under Pressure.</b> <b>Media is new to the list: we read Rally Attempt with six, they read Confirmed Uptrend.</b> <b>On IT, the disagreement went the other way this week</b> &mdash; their under-pressure reading was the worse one on Friday, having been the better one on Thursday. <b>Two sessions that contradict each other is the correct reason not to settle this by picking whoever was right last.</b></p>

<h3 class="sub" id="pre-gates">&#9888; The breadth gate is shut &mdash; no new entries on Monday</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>50.55%</b> above their 20-day average, against a five-session mean of <b>54.21%</b> &mdash; <b>3.66 points below it</b></td><td class="l bad"><span>SHUT</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l">Nifty 50 in a <b>Confirmed Uptrend</b> with <b>one</b> distribution day. <b>MarketSmith reads it the same way.</b> Nifty <b>1.22% over its 20-day</b>. Follow-through gate <b>open</b></td><td class="l pass"><span>OPEN</span></td></tr>
</tbody></table></div>
<p class="note"><strong>The index gate is open and the breadth gate is shut, and both have to be open before anything new is armed.</strong> <b>That is the whole decision for Monday morning.</b> The shortfall is not marginal this time: <b>50.55% against a 54.21% mean is 3.66 points under</b>, where Thursday&rsquo;s shut reading was 0.39 points under. <b>A rising index and falling breadth is precisely the divergence this gate exists to catch</b>, and Friday&rsquo;s 19-against-31 advance-decline line says the same thing in a different way.</p>
<p class="note"><strong>The last ten readings, so the run is visible rather than asserted.</strong> <b>4 Dec 50.55 / 54.21 shut</b> &middot; 3 Dec 52.55 / 52.94 shut &middot; <b>2 Dec 50.17 / 48.01 OPEN</b> &middot; <b>1 Dec 54.22 / 46.39 OPEN</b> &middot; <b>30 Nov 50.96 / 46.86 OPEN</b> &middot; 27 Nov 48.30 / 49.16 shut &middot; 26 Nov 43.76 / 52.27 shut &middot; 25 Nov 42.52 / 56.90 shut &middot; 24 Nov 46.15 / 60.66 shut &middot; 23 Nov 46.15 / 60.66 shut. <b>Three open sessions in ten, and the gate has been shut for two running.</b></p>
<p class="note"><strong>What that means on Monday morning, in plain terms. The entry gate is shut and nothing new is armed.</strong> <b>The triggers already resting at the broker are not affected</b> &mdash; they were armed while the gate was open, they are live orders, and cancelling resting entries quietly is its own prohibition. <b>They may fill, and a fill still gets its stop, its adoption and its reconciliation in the usual way.</b> What is barred is arming anything new off Friday&rsquo;s scan, <b>including every one of the 55 names in the setup tables below</b>. <b>Protection does not pause with entries</b>: trailing, exits and reconciliation run as normal.</p>
<p class="note"><strong>The four broad indices still do not agree, and the smallest is still the dissenter.</strong> <b>Nifty 50 Confirmed Uptrend, one distribution day, day 25, follow-through 5 November. Midcap 150 Confirmed Uptrend, three. Next 50 Confirmed Uptrend, two.</b> <b>NIFTY Smallcap 100 is a Rally Attempt on day 24, with six distribution days and no follow-through date at all.</b> That is unchanged from every session of the past fortnight. <b>The part of the market nearly every name on this page lives in has not confirmed, and carries six times the index&rsquo;s distribution.</b></p>
<p class="note"><strong>One name on the book is at a decision point Monday morning, and it is not an entry.</strong> <b>KDDL closed Friday at &#8377;4,606.90, below its structural level of &#8377;4,652.50.</b> <b>The exit policy evaluates it at the open</b>, as it does every held name, and that is an automatic process rather than a judgement being made here. It is named so that an exit on Monday is read as the policy working.</p>

<h3 class="sub" id="pre-entries">What rests into the open, and why nothing joins it</h3>
<p class="sub">Read from the brokers on Sunday evening, not from our own records. <b>These are counts of live triggers, not positions</b> &mdash; nothing is owned until one fires, and a trigger that never fires is the correct outcome rather than a miss.</p>
<div class="scroll"><table><thead><tr><th class="l">account</th><th>open trades</th><th>holdings</th><th>live triggers</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>main</b></td><td>22</td><td>22</td><td><b>27</b></td><td class="l">one quantity mismatch, set out below</td></tr>
<tr><td class="l">second</td><td>19</td><td>20</td><td>23</td><td class="l">clean on everything that is ours</td></tr>
<tr><td class="l">third</td><td>22</td><td>26</td><td>25</td><td class="l">clean on everything that is ours</td></tr>
</tbody></table></div>
<p class="note"><strong>No order was placed and nothing filled on Sunday, because the exchange was shut.</strong> The last placements were Friday&rsquo;s: <b>ANGELONE filled in the main and second accounts</b> and the placement was <b>skipped in the third because a resting entry for it already existed</b> &mdash; the preflight check doing its job. <b>The third account holds ANGELONE regardless</b>, filled from that earlier resting entry rather than from Friday&rsquo;s placement. <b>RPEL&rsquo;s trigger placement was rejected in all three accounts</b> with <i>&ldquo;trigger condition already satisfied&rdquo;</i> &mdash; the broker declining to rest a trigger the price had already run past. <b>&#9888; The book nevertheless shows RPEL open in all three accounts from Friday</b>, so the fill came from somewhere other than that rejected placement, and this page cannot say from where. <b>The position is real and the rejection is real; how they go together is an open question rather than a sentence smoothed over here.</b></p>
<p class="note"><strong>&#9888; Eleven of the 55 names in Friday&rsquo;s setup tables are already held, and they appear there with an entry, a stop and a size as though they were new.</strong> <b>Held: KPL, FREDUN, GLAND, ACUTAAS, SONACOMS, PVRINOX, NAVINFLUOR, TIMEX, TFCILTD, KMCSHIL and SANSERA.</b> Those tables are produced from the close and do not know what the book holds. <b>None of the eleven is to be bought.</b> And since the breadth gate is shut, <b>none of the other forty-four is to be bought either</b> &mdash; the distinction is drawn anyway, because the gate will reopen and the overlap will still be there when it does. <b>The book is the authority; the scanner is a list of names, not a list of instructions.</b></p>
<p class="note"><strong>&#9888; A fill arrives unprotected, and the recovery is manual.</strong> Anything that fires on Monday has to be adopted and reconciled against the broker before its stop can be relied on. <b>A stop check that reads our own records is not a check</b> &mdash; it has ticked green over naked positions before, which is why the reconciliation above is run against the broker every time.</p>

<h3 class="sub" id="pre-book">The book at Friday&rsquo;s close</h3>
<p class="note"><strong>Sixty-three open positions, twenty-seven with a stop that has already been moved, and two with no stop recorded at all.</strong> <b>The two are both parking-fund lots</b>, one in each of the other two accounts, and a parking fund is not a position a stop belongs on. <b>It is still listed as a fault rather than explained away</b>, because the check that counts them cannot tell the difference and a red line nobody explains eventually gets ignored.</p>
<p class="note"><strong>The winners, carried as they stand rather than rounded into a story.</strong> <b>CUPID</b> bought around &#8377;345.5, last &#8377;439.90 &mdash; <b>up about 27%</b>, with the stop moved to &#8377;368.81. <b>RATNAVEER</b> 130 shares at &#8377;382.50, last &#8377;480.05 &mdash; <b>up 25.5%</b>, stop at breakeven. <b>PTCIL</b> one share at &#8377;24,675, last &#8377;27,625 &mdash; <b>up 12.0%</b>, stop at breakeven, and <b>MarketSmith added PTC Industries to their own model portfolio this week</b>, which is a coincidence worth knowing and not a reason to act. <b>AARTIPHARM</b> is up about 14% with its stop at breakeven. <b>SBC</b> carries about <b>+6%</b> with the stop moved above entry. <b>Every one of those stops sits above its entry, so the worst case on each is now a scratch.</b></p>
<p class="note"><strong>The losers, listed for the same reason.</strong> <b>KDDL</b> is the largest open loss in the main account and is at its exit decision on Monday, as set out above. <b>LENSKART</b> is about 2.0% under water against a stop at &#8377;704.75. <b>SONACOMS is not among them</b> &mdash; it is about 4% above entry, with its stop at &#8377;884.74, and is named here only because it is easy to mistake for a loser alongside the others. <b>GLAND</b>, <b>TIMEX</b>, <b>KPL</b>, <b>FREDUN</b> and <b>ACUTAAS</b> are each modestly under. <b>None of them is near a stop except KDDL</b>, and none of them is being averaged into.</p>
<p class="note"><strong>&#9888; GCSL&rsquo;s quantity still does not match in the main account, unchanged from Thursday.</strong> <b>Our tracked lots add up to nearly three times what the broker actually holds.</b> <b>Every exit is sized from our number</b>, so a stop firing on this name would try to sell shares that are not there. <b>It is open, it is raised, and it is not being fixed quietly</b> &mdash; a quantity correction decides which lot is real, and that is a decision rather than a repair.</p>
<p class="note"><strong>The other two accounts hold shares that are not ours, and they are left alone.</strong> <b>They are the account holders&rsquo; own, they are not named here, and nothing about them is reconciled, adjusted or acted on.</b> They are mentioned only so that the untracked rows a reconciliation report prints are not read as faults.</p>
<p class="note"><strong>The account breaks, listed rather than smoothed.</strong> <b>NAVINFLUOR</b> is main-account only. <b>GLAND</b> is main and third, none in the second. <b>TIMEX</b> is main and third, none in the second. <b>RATNAVEER</b> and <b>TFCILTD</b> are third-account only. <b>LAURUSLABS</b> is held in all three but at sizes that do not scale together. <b>Every one of these is a break from the rule that the three accounts hold the same names</b>, and none of them is new.</p>

<h3 class="sub" id="pre-scan">What Friday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>All six scanners were run, by hand, from Friday&rsquo;s close.</strong> <b>The daily scan produced 55 actionable names out of 702 candidates. The weekly scan produced none out of 620. Both fund scans produced none. The reversal scan produced none out of 531.</b> <b>Five of the six found nothing at all</b>, which is itself a reading of the tape: the only thing passing is the daily setup, and the gate above is refusing it.</p>
<p class="note"><strong>Where the scan and MarketSmith agree, arrived at separately.</strong> <b>SONACOMS, NAVINFLUOR and ACE appear both in our pass list and in MarketSmith&rsquo;s model portfolio</b> &mdash; we hold the first two. <b>BSE is on our pass list and on their buy watchlist.</b> And three names sit in the industry groups they flag as improving inside the rank-40 ceiling: <b>INDOMIM, ACUTAAS and LAURUSLABS</b>. <b>Two processes that do not read each other, pointing at the same handful of names</b>, is the strongest corroboration available here &mdash; and it is still not an instruction, because the gate is shut.</p>
<p class="note"><strong>What moved on Thursday, and what held on Friday, because follow-through is the part that matters.</strong> <b>124 names moved 3% or more.</b> <b>Electrical&ndash;Power Equipment: 9 movers averaging +6.8%, and all nine held their gain the next session</b> &mdash; the cleanest group on the board, though its O&rsquo;Neil rank is 131. <b>Medical&ndash;Hospitals: 9 movers averaging +4.6%, 8 of 9 held</b>, rank 38. Against those: <b>Medical&ndash;Diversified had 7 movers averaging +4.6% and only 1 of 7 held</b> &mdash; a one-day spike that unwound, and the group is rated weakening. <b>A move that does not survive the next session is noise wearing the costume of a breakout.</b> Recorded, not acted on.</p>
<p class="note"><strong>Sector breadth, which is where the shut gate shows its working.</strong> The extremes are wide: <b>Real Estate at 100% of its names above their own 20-day average, up from 8.3% thirty sessions ago; Aerospace/Defense and Medical&ndash;Hospitals at 91.7%, both from zero.</b> At the other end, <b>Retail/Wholesale&ndash;Jewellery at 0.0%, down from 50.0%</b>, and Building Construction Products at 9.1%. <b>Inside the Nifty 50 only 44.0% of members are above their own 20-day average</b> &mdash; against 20.0% thirty sessions ago, so improving, but under half on the day the index rose.</p>
<p class="note"><strong>&#9888; The earnings diary has not been re-read for Monday.</strong> No held name and no candidate on this page has been confirmed clear of results in the coming week. <b>That check is run per name at the point of entry and not from this page</b>, and with the gate shut there is no entry to run it for. It is flagged so that its absence is not mistaken for an all-clear.</p>

<h3 class="sub" id="pre-faults">&#9888; What is broken in the machinery behind this page</h3>
<p class="note"><strong>This page and the tables below it were built by hand on Sunday evening because nothing else was going to build them.</strong> The publish job runs weekdays only, so a Monday page assembled over the weekend has no scheduled producer at all. <b>That is not a fault; it is a gap, and it is covered by hand.</b> The faults below are the real ones.</p>
<ol class="note">
<li><strong>&#9888; Two scans were killed silently by the box they run on, in a single evening.</strong> The weekly scan and the reversal scan were each <b>terminated mid-run with no error, no exit code and no notification</b> &mdash; the log simply stopped and the process that was waiting on them went on waiting. <b>Both were detected by hand and rerun, and both completed on the second attempt.</b> The cause is the standing one: <b>the box runs at about 170% of its 512&nbsp;MB allowance</b>, and long tasks are killed rather than failed. <b>Raising the allowance costs money and is therefore not a decision this page makes</b>, but two kills in one evening is the hardest evidence yet that the current size does not fit the work. <b>The part that should alarm anybody is that a killed scan is indistinguishable from a slow one unless somebody goes and looks.</b></li>
<li><strong>&#9888; One scanner is a duplicate of another, and the masthead count above is therefore double.</strong> <b>Two of the six scanners returned the identical 702 candidates and the identical 55 actionable names, in the identical order, evaluated against the identical conditions.</b> One of them is falling through to the other&rsquo;s ruleset. <b>So the &ldquo;110 actionable&rdquo; on the masthead is exactly 55 + 55, and it is one list counted twice.</b> <b>Nothing has been changed in the scanner to fix it</b> &mdash; which list is correct is a rule decision, and merging them silently would hide the defect rather than close it. <b>Read the actionable count on this page as 55.</b></li>
<li><strong>&#9888; The generated IPO board below says no mainboard issue is open or upcoming. That is wrong.</strong> Its upstream source refused the request during the build, and the board defaults to empty rather than to an error. <b>Several mainboard issues are open or imminent</b>, and they are set out in the hand-written IPO review on this page. <b>This is the second consecutive session the same board has been wrong in the same way for the same reason</b>, and it is now a known defect rather than a surprise.</li>
<li><strong>The scheduled evening publish did not fire on Friday, and nothing raised an alarm.</strong> It was dispatched by hand instead. <b>A schedule that is skipped looks exactly like a schedule that had nothing to do</b>, and there is no heartbeat on it to tell the two apart. <b>That is the fix worth making</b> &mdash; a check that the publish ran, not a check that it succeeded when it ran.</li>
<li><strong>The &ldquo;no holding without a trade row&rdquo; check fails on five names</strong> &mdash; the four pre-existing holdings in the third account and the one in the second. <b>None of them is a fault.</b> It is repeated every day because a red check nobody explains eventually gets ignored, and then a real one gets ignored with it.</li>
<li><strong>The hand-written sections of this page are the ones that were read by eye, and that is not the same as the ones that are right.</strong> Where the generated sections below disagree on something a hand-written section was <em>composed</em> from &mdash; the IPO board in particular &mdash; <b>the hand-written reading is the one to use.</b> <b>&#9888; Never for a measured figure.</b> Breadth, the gate verdict, distribution days, prices, quantities and stops come from the scan and from the broker, and <b>on any of those the generated number wins outright</b>. <b>A hand-written sentence is never an override of a measurement.</b></li>
</ol>

<h3>MarketSmith, 4 December &mdash; read in full</h3>
<p><strong>Market Pulse: CONFIRMED UPTREND, one distribution day &mdash; both unchanged for a sixth session.</strong> Their headline reads <i>&ldquo;Nifty Defies Hawkish RBI Shock as Banks and IT Stocks Power Higher Close&rdquo;</i>. The Nifty rose <b>0.20% to 25,698.90</b> with <b>19 of the fifty advancing and 31 declining</b>, on volume of <b>296.63 million, down 1.97%</b>. The Sensex rose <b>0.52% to 83,796.94</b>. The index sits <b>1.21% above its 21-day average</b>, <b>7.46% above its 50-day</b> and <b>2.56% below its 52-week high</b>. <b>&#9888; They attach an explicit conditional warning: they may downgrade to Uptrend Under Pressure if the distribution count rises or the Nifty breaches key support.</b> That is a warning, not a change, and the status is unchanged.</p>
<p class="note"><strong>Their sector board: two under pressure, nine confirmed, and nine of sixteen sectors higher on the day.</strong> <b>Metal and IT remain Uptrend Under Pressure</b> &mdash; IT on the day it was the joint best index &mdash; while Bank, Pharma, Financial Services, FMCG, Realty, Energy, Auto, Media and Consumer Durables are Confirmed Uptrend. <b>Best: IT +1.94%, PSU Bank +1.94%, Private Bank +1.44%, Bank +1.33%, FMCG +0.84%, Oil &amp; Gas +0.50%. Worst: Consumer Durables &minus;1.20%, Auto &minus;0.62%, Energy &minus;0.61%, PSE &minus;0.53%, Healthcare &minus;0.42%, Metal &minus;0.19%, Pharma &minus;0.17%.</b></p>
<p class="note"><strong>Who carried the index and who fought it.</strong> <b>HCLTECH +4.37%, AXISBANK +2.52%, KOTAKBANK +2.44%, TECHM +2.00%, TCS +1.84%, INFY +1.69%.</b> Against them: <b>ULTRACEMCO &minus;2.90%, BAJFINANCE &minus;2.80%, TRENT &minus;2.63%, BAJAJFINSV &minus;2.28%, MAXHEALTH &minus;2.00%</b>, with autos weak across the board. <b>Six names did most of the work and thirty-one of the fifty fell</b>, which is the arithmetic behind a 0.20% rise on negative breadth.</p>
<p class="note"><strong>Their five-day industry-group leaders, and the improving groups inside the rank-40 ceiling.</strong> Leaders: <b>Computer&ndash;Networking +9.29%, Oil &amp; Gas Transport/Pipeline +9.20%, Machinery&ndash;Farm +7.99%, Metal Processing &amp; Fabrication +6.97%, Aerospace/Defense +6.95%.</b> Improving and inside the ceiling: <b>Medical&ndash;Ethical Drugs</b> (CORONA, ALIVUS), <b>Retail&ndash;Specialty</b> (LENSKART, which we hold in all three accounts), Food&ndash;Dairy, Leisure&ndash;Lodging, Airline, Retail&ndash;Internet, Medical&ndash;Products, <b>Medical&ndash;Generic Drugs</b> (DIVISLAB, GLENMARK, <b>ACUTAAS</b>), <b>Medical&ndash;Diversified</b> (<b>LAURUSLABS</b>, PPLPHARMA, DRREDDY), Real Estate and Banks&ndash;Money Center.</p>
<p class="note"><strong>Their buy watchlist expanded to eleven names and turned over heavily.</strong> <b>Rossell Techsys, Marine Electricals, Quality Power Electrical Equipments, Inox India, Jyoti CNC Automation, Ramkrishna Forgings, BHEL, BSE, Aegis Vopak Terminals, Bharat Forge and Fine Organic Industries.</b> <b>The healthcare names that dominated last week&rsquo;s list are gone from it</b>, replaced almost wholesale by industrials and capital goods. <b>Two touch our board: BSE is on our own pass list, and ROSSTECH is held in all three accounts.</b> <b>We do not buy from their lists</b> &mdash; they are read as corroboration, never as an instruction.</p>
<p class="note"><strong>Their model portfolio returned +2.17% on the week, and they added three names: International Gemological Institute, Trent and PTC Industries.</strong> The week&rsquo;s best inside it: <b>IGIL +12.65%, SONACOMS +9.04%, GROWW +8.40%, TIPSMUSIC +4.55%, SHRIPISTON +3.75%, CORONA +3.54%, INDOMIM +3.49%, PTCIL +3.27%</b>. <b>Where their book and ours touch: SONACOMS +9.04%, NAVINFLUOR +2.32%, PTCIL +3.27% and ACE &minus;0.38%</b>, and we hold the first three &mdash; <b>ACE is on the scan list and not in the book</b> &mdash; NAVINFLUOR in the main account only, which is a break.</p>
<p class="note"><strong>&#9888; One name in their portfolio is deteriorating and they say so explicitly: Karur Vysya Bank.</strong> <b>Its relative strength has fallen to 72, it carries a D accumulation/distribution rating, it sits 6.77% below its 50-day average, and its return in their portfolio is &minus;9.53%</b> &mdash; all of that <em>despite</em> Q2 advances up 20.35% and net profit up 40.91% year on year. <b>We do not hold it and nothing here turns on it.</b> It is recorded because a name whose fundamentals improve while its price and its accumulation rating fall is the exact pattern worth being able to recognise, and this is a clean example of it.</p>
<p class="note"><strong>And the standing disagreement, now in its sixth session.</strong> They date the Confirmed Uptrend from <b>15 October</b>; our own board dates the follow-through from <b>5 November</b>. <b>Same status, same distribution count, different age by about three weeks.</b> Written down rather than reconciled, because it is the date the follow-through gate reads and it has never been settled.</p>
"""


PREMARKET_2026_12_08 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Tuesday 8 December, written off Monday&rsquo;s close. <strong>The Nifty 50 rose 0.87% to 25,921.20 &mdash; its best session in a fortnight &mdash; and almost all of it was one sector.</strong> <b>Nifty IT rose 4.62% to 34,443.95</b>, more than five times the index&rsquo;s own move and its second straight session in the lead. <b>And it was done on lighter trade again: 247.1 million shares against Friday&rsquo;s 296.6 million</b>, so for the second session running a rise arrives without volume behind it. <strong>The distribution-day count stays at one.</strong></p>
<p class="sub"><strong>&#9888; The breadth gate is SHUT for a third consecutive session, and the shortfall is widening.</strong> <b>50.00% of the scanned universe sits above its own 20-day average against a five-session mean of 54.58% &mdash; 4.58 points under, against 3.66 on Friday.</b> That is the single operative fact on this page. <b>Nothing new is to be armed off Monday&rsquo;s scan</b>, including every one of the 62 names in the setup tables below. <b>MarketSmith&rsquo;s own pre-open mail for Tuesday arrives between 08:39 and 09:03 and is not in this page</b>; the 7 December mail is read in full at the foot. <b>Nothing on this page may be read as an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; The large caps are carrying this and the broad market is not</h3>
<p class="note"><strong>This is the reading that matters most on Monday&rsquo;s close, and the two numbers sit side by side in the generated sections below.</strong> <b>64.0% of the Nifty 50 are above their own 20-day average &mdash; against 32.0% thirty sessions ago, so it has doubled.</b> <b>The whole scanned universe is at 50.00%.</b> <b>Forty-one of the fifty are above their 50-day average</b>, and the leaders of that table are the ones the tape has been rewarding: <b>AXISBANK at &#8377;1,454.00, 12.3% above its 50-day and at its 52-week high</b>; <b>DRREDDY &#8377;1,437.00, also at its high</b>; APOLLOHOSP, ETERNAL, JSWSTEEL, ADANIPORTS and ICICIBANK all 4.7% to 10.5% over theirs.</p>
<p class="note"><strong>A fourteen-point gap between the index&rsquo;s own members and everything else is what the entry gate exists to catch.</strong> <b>Nearly every name this book trades lives in the half that is not participating</b> &mdash; and the smallcap index is still the only broad board that has never confirmed. <b>The honest description of Monday is a strong day in large-cap IT and banks that the rest of the market did not join</b>, and it is the second such day in a row.</p>
<p class="note"><strong>Where the money has gone over twenty sessions, measured rather than asserted.</strong> <b>PSU Bank +12.09%, Bank +10.98%, Healthcare +8.44%, Pharma +8.09%, Financial Services +8.02%, Realty +6.58%, FMCG +5.89%, against Nifty 50 +4.74%.</b> Over five sessions: <b>Pharma +2.99%, Healthcare +2.67%, Bank +1.71%</b>, with Realty <b>&minus;0.43%</b> the only negative. <b>Banks and healthcare on both horizons is the clearest sustained leadership on the board</b>, and it is not where the scan&rsquo;s pass list is concentrated.</p>

<h3 class="sub" id="pre-rotation">What Monday actually did, and what could not be measured</h3>
<p class="sub">&#9888; <b>Read this table with its limit stated: the exchange&rsquo;s index archive for 7 December had not published when this page was written</b>, so only the eight indices below could be read from the live tape. <b>The seventeen-index table in the generated sections further down is stamped 4 December and is a day stale.</b> That is a fault, it is listed again at the foot, and no sentence here pretends to a sector reading it does not have.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>7 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Nifty IT</b></td><td class="pass"><b>+4.62%</b></td><td class="l"><b>the day, more or less entirely</b> &mdash; 34,443.95, and the second consecutive session it led</td></tr>
<tr><td class="l"><b>NIFTY Smallcap 100</b></td><td class="pass"><b>+1.01%</b></td><td class="l">19,917.65 &mdash; better than the index, and still the one broad board with <b>no follow-through date at all</b></td></tr>
<tr><td class="l"><b>Nifty 50</b> &middot; Sensex</td><td class="pass"><b>+0.87%</b> &middot; +0.81%</td><td class="l">25,921.20 on <b>247.1 m shares</b> against Friday&rsquo;s 296.6 m &mdash; <b>lighter again</b></td></tr>
<tr><td class="l">Nifty Next 50</td><td class="pass">+0.39%</td><td class="l">73,719.55 &mdash; under half the index&rsquo;s move</td></tr>
<tr><td class="l">Nifty Energy &middot; Financial Services</td><td class="pass">+0.27% &middot; +0.25%</td><td class="l">Energy is one of the three sectors our board and MarketSmith still read differently</td></tr>
<tr><td class="l">Nifty Bank</td><td class="pass">+0.23%</td><td class="l"><b>64,265.60 &mdash; the banks did not repeat Friday</b>, and IT did the work instead</td></tr>
<tr><td class="l">India VIX</td><td class="l">15.06, <b>unchanged</b></td><td class="l"><b>quoted identical to Friday&rsquo;s close</b>, so it is read as a stale print rather than as a reading</td></tr>
</tbody></table></div>
<p class="note"><strong>Pharma, Metal, Auto, FMCG, Realty, Media, PSU Bank, Healthcare, Private Bank, Consumer Durables, PSE and Midcap 150 are missing from that table, and the reason is a plumbing failure rather than a quiet session.</strong> <b>The archive the full sector board is built from returned a web page instead of a data file</b> when it was asked from this machine. <b>It answers correctly from the machine the scans run on</b>, so the gap closes by itself at the next scheduled build. <b>A missing row is being shown as missing instead of being filled with Friday&rsquo;s number wearing Monday&rsquo;s date.</b></p>
<p class="note"><strong>&#9888; Our sector board and MarketSmith&rsquo;s now disagree in three places, down from four, and all three stay written down rather than reconciled.</strong> <b>Energy: we read Under Pressure with three distribution days, they read Confirmed Uptrend. Media: we read Rally Attempt with six, they read Confirmed Uptrend. Metal: we read Rally Attempt with six and only seven sessions of age, they read Uptrend Under Pressure.</b> <b>IT came back into agreement this week &mdash; both boards now read it Confirmed Uptrend</b>, on the session it rose 4.62%. <b>Pharma and Healthcare carry zero distribution days between them</b>, which is the cleanest internal reading on either board.</p>

<h3 class="sub" id="pre-distribution">A second rise on lighter volume is still not an accumulation day</h3>
<p class="note"><strong>The same test the falls get.</strong> Monday rose <b>0.87%</b> on <b>247.1 million shares</b>, against Friday&rsquo;s <b>296.6 million</b> &mdash; <b>roughly a sixth less trade on a move four times the size</b>. <b>A distribution day is a fall of consequence on heavier trade; Monday was not a fall, so the count holds at one</b>, and MarketSmith read it the same way on Monday morning. <b>But a 0.87% advance that the market would not fund is a weaker thing than its percentage suggests</b>, and it is the second consecutive session of that shape.</p>
<p class="note"><strong>Where the broad tape is relative to its own recent peak.</strong> <b>The peak close across the scanned universe was 1 December &mdash; four sessions ago.</b> Measured from there, <b>NIFTYBEES is &minus;0.48% and the smallcap benchmark +0.33%</b>, and <b>only 24 of 87 sectors are beating that smallcap peer</b>. The medians at the top: <b>Medical&ndash;Biomed/Biotech +3.97% over 8 names</b> (six of eight above water, improving, SAILIFE +7.1%), <b>Oil &amp; Gas Transport/Pipeline +3.91%</b> (AEGISLOG +10.0%), <b>Computer Software&ndash;Enterprise +3.35%</b> (EMUDHRA +30.5%), <b>Medical&ndash;Services +2.64% with four of four above water</b> and <b>Medical&ndash;Hospitals +2.61% across 17 names</b>. At the other end, <b>Finance&ndash;Commercial Loans is &minus;4.76% across six names</b>, more than five points behind the peer. <b>Healthcare is doing the quiet compounding and the lenders are doing the bleeding</b>, and neither shows up in a one-day index print.</p>
<p class="note"><strong>Sector breadth, which is where the shut gate shows its working.</strong> <b>Aerospace/Defense is at 100.0% of its names above their own 20-day average, up from 0.0% thirty sessions ago. Medical&ndash;Hospitals is also at 100.0%, from 11.1%.</b> Behind them: <b>Apparel&ndash;Clothing Manufacture 87.5% from 0.0%, Finance&ndash;ETF/ETN 81.8% from 22.7%, Computer&ndash;Tech Services 81.8%, Chemicals&ndash;Specialty 80.0% from 6.7%, Banks&ndash;Money Center 75.0% from 0.0%.</b> <b>Several groups have gone from nothing above the line to everything above it inside thirty sessions</b> &mdash; and the whole-universe number is still 50.00%, which means the moves are concentrated in a handful of groups rather than spread.</p>

<h3 class="sub" id="pre-gates">&#9888; The breadth gate is shut &mdash; no new entries on Tuesday</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>50.00%</b> above their 20-day average, against a five-session mean of <b>54.58%</b> &mdash; <b>4.58 points below it</b>, and wider than Friday&rsquo;s 3.66</td><td class="l bad"><span>SHUT</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l">Nifty 50 in a <b>Confirmed Uptrend</b> with <b>one</b> distribution day, day 25, follow-through 5 November. <b>MarketSmith reads it the same way.</b> Follow-through gate <b>open</b></td><td class="l pass"><span>OPEN</span></td></tr>
</tbody></table></div>
<p class="note"><strong>Both gates have to be open before anything new is armed, and one of them is not. That is the whole decision for Tuesday morning.</strong> <b>Three consecutive shut sessions, with the shortfall widening from 0.39 points to 3.66 to 4.58</b>, is not a marginal refusal that an extra tenth of a percent would clear. <b>A rising index and falling breadth is exactly the divergence this gate exists to catch</b>, and the 64%-versus-50% split set out above says the same thing in a second way.</p>
<p class="note"><strong>The last ten readings, so the run is visible rather than asserted.</strong> <b>7 Dec 50.00 / 54.58 shut</b> &middot; <b>4 Dec 50.55 / 54.21 shut</b> &middot; 3 Dec 52.55 / 52.94 shut &middot; <b>2 Dec 50.17 / 48.01 OPEN</b> &middot; <b>1 Dec 54.22 / 46.39 OPEN</b> &middot; <b>30 Nov 50.96 / 46.86 OPEN</b> &middot; 27 Nov 48.30 / 49.16 shut &middot; 26 Nov 43.76 / 52.27 shut &middot; 25 Nov 42.52 / 56.90 shut &middot; 24 Nov 46.15 / 60.66 shut. <b>Three open sessions in ten, and the gate has now been shut for three running.</b></p>
<p class="note"><strong>What that means on Tuesday morning, in plain terms. The entry gate is shut and nothing new is armed.</strong> <b>The triggers already resting at the broker are not affected</b> &mdash; they were armed while the gate was open, they are live orders, and cancelling resting entries quietly is its own prohibition. <b>They may fill, and a fill still gets its stop, its adoption and its reconciliation in the usual way.</b> What is barred is arming anything new off Monday&rsquo;s scan. <b>Protection does not pause with entries</b>: trailing, exits and reconciliation run as normal.</p>
<p class="note"><strong>The four broad indices still do not agree, and the smallest is still the dissenter.</strong> <b>Nifty 50 Confirmed Uptrend, one distribution day, day 25. Midcap 150 Confirmed Uptrend, three, day 24. Next 50 Confirmed Uptrend, two, day 24 &mdash; with no follow-through date recorded at all.</b> <b>NIFTY Smallcap 100 is a Rally Attempt on day 24, with six distribution days and no follow-through date either.</b> <b>The part of the market nearly every name on this page lives in has still not confirmed, and carries six times the index&rsquo;s distribution.</b> Unchanged from every session of the past fortnight.</p>

<h3 class="sub" id="pre-entries">What Monday did at the broker, and what rests into Tuesday</h3>
<p class="sub">Read from the brokers after the close, not from our own records. <b>These are counts of live intents, not positions</b> &mdash; nothing is owned until one fires, and a trigger that never fires is the correct outcome rather than a miss.</p>
<div class="scroll"><table><thead><tr><th class="l">account</th><th>open trades</th><th>holdings</th><th>resting entries</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>main</b></td><td>22</td><td>22</td><td class="bad"><b>not read</b></td><td class="l">KDDL sold at the open; TFCILTD bought; one quantity mismatch, set out below</td></tr>
<tr><td class="l">second</td><td>21</td><td>21</td><td class="bad">not read</td><td class="l"><b>two funding refusals, two parking sales, one stale limit cancelled</b> &mdash; set out below</td></tr>
<tr><td class="l">third</td><td>22</td><td>26</td><td class="bad">not read</td><td class="l">one parking refusal, then parked; clean on everything that is ours</td></tr>
</tbody></table></div>
<p class="note"><strong>&#9888; The resting-entry count could not be read on Monday evening, and the column says so rather than carrying Sunday&rsquo;s figures forward under Tuesday&rsquo;s date.</strong> <b>The command the operating notes name for it does not exist on the machine that runs the book</b> &mdash; it answers <i>&ldquo;unknown command&rdquo;</i>, three times for three accounts. <b>The nearest working command returns the history of placement attempts, which stops on 4 December, not the orders resting at the broker now.</b> <b>That gap matters: resting entries are the one thing on this page that can turn into a position overnight without anybody deciding anything.</b> The trade and holding counts beside them were read from the broker and are current.</p>
<p class="note"><strong>&#9888; The exit policy fired at Monday&rsquo;s open on the name Friday&rsquo;s page named in advance, and that is the policy working rather than a decision made here.</strong> <b>KDDL was sold in the main account at 09:16:15 &mdash; 47 shares at an average of about &#8377;4,597.50, roughly &#8377;2.16 lakh</b>, filling in four prints between &#8377;4,597.50 and &#8377;4,600. It closed Friday at &#8377;4,606.90, below its structural level of &#8377;4,652.50; the page said the policy would evaluate it at the open; it did, and it exited. <b>KDDL is now out of all three accounts</b> &mdash; it had only ever been held in the main one, which was itself a break.</p>
<p class="note"><strong>TFCILTD is the day&rsquo;s other operational story, and it is three different stories in three accounts.</strong> <b>Main: an at-the-open trigger filled 1,037 shares at 09:24:32</b> across four prints from &#8377;175.96 to &#8377;176.00, about &#8377;1.82 lakh. <b>Second account: the same order was rejected twice for want of cash</b> &mdash; <i>&ldquo;Margin required: 12797.28. Margin available: 4871.30&rdquo;</i>, and again at a lower limit. <b>Cash was then freed reactively, exactly as the rule requires &mdash; never before a refusal</b>: <b>116 units of the parking fund sold at &#8377;117.29 at 09:24:41 and a further 107 at 11:52:20</b>, after which <b>72 shares filled at &#8377;176.12 at 11:52:26</b>. <b>Third account holds 232 from earlier.</b> <b>1,037 against 72 against 232 is a break</b>, and it is a funding break rather than a decision.</p>
<p class="note"><strong>&#9888; And the stale limit from Sunday&rsquo;s fault list was confirmed cancelled on Monday.</strong> <b>A funded buy had been resting in the second account at &#8377;175.37 against a tape above &#8377;176 &mdash; funded, open, unable to fill, and holding cash hostage with nothing raising an alarm, because an open order is not a rejection.</b> <b>It shows CANCELLED in Monday&rsquo;s order book</b>, and the replacement filled at a price the market would actually meet. <b>The defect that produced it has not been fixed in code</b>: the funding path still re-places at the limit the original signal carried. <b>After any funding run, the re-placed limit has to be read against the tape by hand.</b></p>
<p class="note"><strong>The third account&rsquo;s own Monday was quieter and shows the same shape in miniature.</strong> <b>A parking purchase was refused for &#8377;79.20 &mdash; &ldquo;Margin required: 4926.60. Margin available: 4847.40&rdquo; &mdash; and then 41 units went in at &#8377;117.30 at 12:59</b>, in two fills. <b>That is the parking routine sizing to what is actually there rather than to what was asked for</b>, which is the correct behaviour and is recorded because the refusal line looks alarming on its own.</p>
<p class="note"><strong>&#9888; Twelve of the 62 names in Monday&rsquo;s setup tables are already held, and they appear there with an entry, a stop and a size as though they were new.</strong> <b>Held: KPL, FREDUN, SANSERA, ROSSTECH, GLAND, PVRINOX, NAVINFLUOR, MCX, ANGELONE, TFCILTD, KMCSHIL and PTCIL.</b> Those tables are produced from the close and do not know what the book holds. <b>None of the twelve is to be bought.</b> And since the breadth gate is shut, <b>none of the other fifty is to be bought either</b> &mdash; the distinction is drawn anyway, because the gate will reopen and the overlap will still be there when it does. <b>The book is the authority; the scanner is a list of names, not a list of instructions.</b></p>
<p class="note"><strong>&#9888; A fill arrives unprotected, and the recovery is manual.</strong> Anything that fires on Tuesday has to be adopted and reconciled against the broker before its stop can be relied on. <b>A stop check that reads our own records is not a check</b> &mdash; it has ticked green over naked positions before, which is why reconciliation is run against the broker every time.</p>

<h3 class="sub" id="pre-book">The book at Monday&rsquo;s close</h3>
<p class="note"><strong>Sixty-four open positions, twenty-nine with a stop that has already been moved, and two with no stop recorded at all.</strong> <b>The two are both parking-fund lots</b>, and a parking fund is not a position a stop belongs on. <b>It is still listed as a fault rather than explained away</b>, because the check that counts them cannot tell the difference and a red line nobody explains eventually gets ignored.</p>
<p class="note"><strong>The winners, carried as they stand rather than rounded into a story.</strong> <b>CUPID</b> is the largest: bought around &#8377;345.50, last <b>&#8377;453.75 &mdash; up 31.2%</b>, with the stop moved to &#8377;374.39 and <b>more than six times the original risk now locked above entry</b>. <b>SBC</b> at &#8377;73.70 against entries near &#8377;66.90 carries about <b>+10%</b> with its stop at &#8377;67.63, above entry. <b>RATNAVEER</b>, third account only, is <b>130 shares at &#8377;382.50 against &#8377;475.10 &mdash; about &#8377;12,038 of open profit</b>. <b>AARTIPHARM</b> is up about 15%, <b>SONACOMS</b> about 6.5% at &#8377;979.00, <b>NAVINFLUOR</b> about 3.9%, <b>ROSSTECH</b> 5.9% and <b>PTCIL</b> about 7.8%.</p>
<p class="note"><strong>&#9888; RATNAVEER&rsquo;s stop is still pinned at breakeven while the position carries &#8377;12,038 of open profit, and that is being named rather than moved.</strong> <b>Trailing it is a change to a live risk setting on a real position and it is not being made from this page.</b> It is the clearest example on the book of profit sitting unprotected above a stop that stopped moving.</p>
<p class="note"><strong>The losers, listed for the same reason.</strong> <b>LENSKART</b> is about 2.1% under at &#8377;719.60 against &#8377;734.79. <b>KMCSHIL</b>, <b>KPL</b>, <b>FREDUN</b>, <b>GLAND</b>, <b>MCX</b> and <b>ANGELONE</b> are each modestly under, and <b>TFCILTD in the main account is fractionally under its same-day fill</b>. <b>None of them is near a stop</b>, and none of them is being averaged into.</p>
<p class="note"><strong>&#9888; GCSL&rsquo;s quantity still does not match in the main account, and Monday&rsquo;s broker read confirms it again.</strong> <b>Our records carry 438; the broker holds 163.</b> <b>Every exit is sized from our number</b>, so a stop firing on this name would try to sell shares that are not there. <b>It is open, it is raised, and it is not being fixed quietly</b> &mdash; a quantity correction decides which lot is real, and that is a decision rather than a repair.</p>
<p class="note"><strong>The account breaks, listed rather than smoothed.</strong> <b>TFCILTD 1,037 / 72 / 232. GCSL 163 / 18 / 48. KMCSHIL 1,381 / 152 / 95. LAURUSLABS 75 / 5 / 7. CUPID 621 / 69 / 99. SBC 6,742 / 865 / 1,396.</b> <b>NAVINFLUOR is main-account only. GLAND is main and third. TIMEX is main and third. RATNAVEER is third only; PTCIL is second only.</b> <b>Every one of these is a break from the rule that the three accounts hold the same names at scaling sizes</b>, and none of them is new. <b>RPEL remains the unexplained one</b> &mdash; its trigger was rejected in all three accounts on Friday with <i>&ldquo;trigger condition already satisfied&rdquo;</i>, and it is held in all three anyway. <b>The position is real and the rejection is real; how they go together is still an open question rather than a sentence smoothed over here.</b></p>
<p class="note"><strong>The other two accounts hold shares that are not ours, and they are left alone.</strong> <b>They are the account holders&rsquo; own, they are not named here, and nothing about them is reconciled, adjusted or acted on.</b> They are mentioned only so that the untracked rows a reconciliation report prints are not read as faults.</p>

<h3 class="sub" id="pre-scan">What Monday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>All six scanners were run, by hand, from Monday&rsquo;s close.</strong> <b>The daily scan produced 62 actionable names out of 675 candidates, from 1,047 symbols scanned.</b> <b>The weekly scan produced none out of 614. Both fund scans produced none &mdash; none of 21 and none of 20. The reversal scan produced none out of 509.</b> <b>Four of the six found nothing at all</b>, against five of six on Friday. <b>Sixty-two from 675 against Friday&rsquo;s 55 from 702 is the pass list widening slightly while the gate refusing it widens faster</b>, and both are true at once.</p>
<p class="note"><strong>Where the scan and MarketSmith agree, arrived at separately.</strong> <b>ROSSTECH, MARINE and BSE sit on both Monday&rsquo;s pass list and MarketSmith&rsquo;s buy watchlist</b>, reached by two processes that do not read each other. <b>We hold ROSSTECH in all three accounts.</b> <b>That is the strongest corroboration available here and it is still not an instruction</b>, because the gate is shut. <b>We do not buy from their lists in any case</b> &mdash; they are read as agreement, never as a signal.</p>
<p class="note"><strong>The top of the pass list, for the record rather than for action.</strong> <b>GLAND leads it at 8 of 8 conditions</b> &mdash; Medical&ndash;Generic Drugs, &#8377;56,739 crore, relative strength 93, accumulation A&minus;, entry &#8377;3,540.97 against a stop at &#8377;3,346.10, a stop width of 5.5% and 2.6% of room to the entry. <b>It is also already held, in the main and third accounts, and at a loss.</b> <b>A name can be the best setup on the board and a position that is under water at the same time</b>, and the scanner has no way of knowing the second thing.</p>
<p class="note"><strong>What moved on Friday and what held on Monday, because follow-through is the part that matters.</strong> <b>101 names moved 3% or more.</b> <b>CARRARO rose 10.3% and then added 13.0% the next session</b>; EMUDHRA +10.0% then +5.0%; MAXENGS +12.8% then +9.4%. Against those: <b>OLAELEC rose 18.3% and gave back 5.4%</b>, and <b>HALEOSLABS rose 8.6% and lost 9.2%</b> &mdash; more than the whole move. <b>A move that does not survive the next session is noise wearing the costume of a breakout.</b> Recorded, not acted on.</p>
<p class="note"><strong>&#9888; 355 names of 1,253 are within 10% of their highest close in 246 sessions, and 80 of them made a new one on Monday &mdash; but 37 of the 355 produced no scan row at all.</strong> <b>A name at its 52-week high that the scanner has no row for is a name the gates were never applied to</b>, and that gap is in the machinery rather than in the market. Among those at their highs: <b>ACUTAAS at &#8377;4,337.00, AARTIPHARM at &#8377;1,134.60 and AXISBANK at &#8377;1,454.00</b> &mdash; the first two held in all three accounts.</p>
<p class="note"><strong>&#9888; The earnings diary has not been re-read for Tuesday.</strong> No held name and no candidate on this page has been confirmed clear of results in the coming week. <b>That check is run per name at the point of entry and not from this page</b>, and with the gate shut there is no entry to run it for. It is flagged so that its absence is not mistaken for an all-clear.</p>
<p class="note"><strong>And the flows are one session short.</strong> <b>The last published row is 4 December &mdash; FIIs &minus;&#8377;456 crore, DIIs +&#8377;743 crore, with the FII five-session total at +&#8377;6,645 crore.</b> <b>Monday&rsquo;s figures are relayed in the evening and had not landed when this page was built</b>, so the flows chart below ends on Friday. <b>It is a timing gap, not a missing day.</b></p>

<h3 class="sub" id="pre-faults">&#9888; What is broken in the machinery behind this page</h3>
<p class="note"><strong>Every scan, every recorder and this page itself were run by hand on Monday evening, because the scheduled producers had not run since Thursday.</strong> <b>A dead schedule is not missing data &mdash; the close was available and the work was done from it.</b> The faults below are the real ones, and they are listed in the order they would hurt.</p>
<ol class="note">
<li><strong>&#9888; The generated IPO board below says no mainboard issue is open or upcoming. That is wrong, for the third consecutive session.</strong> <b>Its upstream source refused the request outright during the build</b> &mdash; a hard refusal, not a timeout &mdash; <b>and the board defaults to empty rather than to an error.</b> <b>Seven mainboard issues are open, closing or opening within the week</b>, and they are set out in full in the hand-written IPO review on this page, researched from the issue documents and the live books. <b>An empty board that means &ldquo;the source said no&rdquo; and an empty board that means &ldquo;nothing is listing&rdquo; are indistinguishable to a reader</b>, and that is the defect worth fixing, over and above the fetch itself.</li>
<li><strong>&#9888; One scanner is a duplicate of another, so the masthead count above is exactly double.</strong> <b>Two of the six scanners returned the identical 1,047 symbols, the identical 675 candidates, the identical 62 actionable names in the identical order, and the identical blocked counts &mdash; down to the same leading name at 8 of 8.</b> One is falling through to the other&rsquo;s ruleset. <b>Read the actionable count on this page as 62, not 124.</b> <b>Nothing has been changed in the scanner to fix it</b> &mdash; which ruleset is correct is a rule decision, and merging them silently would hide the defect rather than close it.</li>
<li><strong>&#9888; The exchange&rsquo;s index archive returned a web page instead of a data file, so the seventeen-index sector table below is stamped 4 December.</strong> It is <b>a day stale on a page dated the 8th</b>. <b>The same archive answers correctly from the machine the scans run on</b>, which is why the regime tables and the breadth history are current while the index table is not. <b>Monday&rsquo;s own moves, for the eight indices that could be read from the live tape, are in the rotation section above and are labelled as covering eight rather than seventeen.</b></li>
<li><strong>&#9888; The evening recorder schedule is dead, and the regime tables had no row past 4 December until one was written by hand.</strong> <b>Four recorders were run manually on Monday evening and all four completed</b> &mdash; the regime row, the big-picture comparison, the market-trend history and the industry ranks, the last of which wrote 99 ranks and now gives 106 groups a quadrant. <b>Had nobody looked, this page would have carried Friday&rsquo;s regime under Tuesday&rsquo;s date and said nothing about it.</b></li>
<li><strong>The box these jobs run on is too small for the work, and Monday is the clearest evidence yet.</strong> <b>The weekly scan took twenty-five minutes and twenty seconds. The report build peaked at 524 MB against a 512 MB allowance.</b> Nothing was killed this time &mdash; two scans were killed silently on Friday &mdash; but <b>a build that peaks above its own ceiling finishes by luck rather than by design</b>. <b>Raising the allowance costs money and is therefore not a decision this page makes.</b></li>
<li><strong>Two generated sections are printing their own markup as visible text.</strong> <b>The leads above the setup tables show escaped tags where emphasis and code formatting were intended.</b> It is cosmetic, it is in the generator rather than in the data, and <b>the numbers in those sections are unaffected</b>.</li>
<li><strong>The hand-written sections of this page are the ones that were read by eye, and that is not the same as the ones that are right.</strong> Where the generated sections below disagree on something a hand-written section was <em>composed</em> from &mdash; the IPO board in particular &mdash; <b>the hand-written reading is the one to use.</b> <b>&#9888; Never for a measured figure.</b> Breadth, the gate verdict, distribution days, prices, quantities and stops come from the scan and from the broker, and <b>on any of those the generated number wins outright</b>. <b>A hand-written sentence is never an override of a measurement.</b></li>
</ol>

<h3>MarketSmith, 7 December &mdash; read in full</h3>
<p><strong>Market Pulse: CONFIRMED UPTREND, one distribution day &mdash; both unchanged for a seventh session.</strong> This is their pre-open mail, timed <b>08:57 on Monday</b> and written off Friday&rsquo;s close, so its market numbers are Friday&rsquo;s: <b>Nifty +0.20% to 25,698.90, Sensex +0.52% to 83,796.94</b>, snapping a three-day losing streak. <b>&#9888; They attach an explicit conditional warning: they may downgrade to Uptrend Under Pressure if the distribution count rises or the Nifty breaches key support.</b> That is a warning, not a change. <b>They quoted GIFT Nifty at 25,831 at 08:15</b>, indicating a <b>+0.51%</b> gap &mdash; and the index closed Monday <b>+0.87%</b>, so the gap held and then some.</p>
<p class="note"><strong>Their sector reading of Friday.</strong> <b>Nifty IT +2%, PSU Bank +1.5%, Bank +1.33%</b>; <b>Realty, Energy and Consumer Durables each about &minus;1%</b>; <b>midcaps flat and smallcaps &minus;0.2%</b>. <b>IT leading on Friday and then rising 4.62% on Monday is a two-session run in a single sector</b>, and it is the one piece of continuity between their Friday reading and Monday&rsquo;s tape.</p>
<p class="note"><strong>The policy decision, in their words.</strong> <b>The RBI raised by 50 basis points to 6.00% on Friday, on a 5&ndash;1 vote, which they describe as calibrated tightening.</b> <b>Friday&rsquo;s page on this site had forecast 25 basis points on a consensus of more than nine in ten economists, and the correction was made openly on Sunday&rsquo;s page rather than quietly replaced.</b> The next scheduled policy date is <b>3&ndash;5 February</b>.</p>
<p class="note"><strong>Flows, which remain the one consistently supportive reading.</strong> <b>FPIs have bought &#8377;12,733 crore across December&rsquo;s first four sessions, after a record &#8377;1.56 lakh crore in November.</b> <b>Friday itself was mixed: FIIs &minus;&#8377;456 crore, DIIs +&#8377;743 crore.</b> Forex reserves fell <b>$1.51 billion to $699.39 billion</b>. <b>A month of record foreign buying and a day of small foreign selling are both true</b>, and neither is a signal on its own.</p>
<p class="note"><strong>The overnight tape they were reading, which makes Monday&rsquo;s rise the more notable.</strong> <b>US non-farm payrolls fell by 6,000 against a forecast of +86,000</b>, unemployment <b>4%</b>. <b>The Nasdaq fell 2.6% and the S&amp;P 500 1.5%</b>; the US 10-year dropped <b>7 basis points to 5.01%</b>. <b>Brent &minus;1.4% to $91.63</b>, the Dollar Index &minus;0.13%, the rupee at <b>93.03</b>, Comex gold <b>$3,756.40</b> and up 3.21% on the week. Europe flat: <b>STOXX 600 656.60, DAX +0.4%</b>; <b>South Korea &minus;1.4%, Nikkei &minus;0.3%</b>. <b>&#9888; In their own country list, India is in the Confirmed Uptrend group and the United States is only in Rally Attempt.</b></p>
<p class="note"><strong>Their buy watchlist, recorded because it touches our board in three places.</strong> <b>Rossell Techsys, Marine Electricals (India), Quality Power Electrical Equipments, Inox India, Jyoti CNC Automation, Ramkrishna Forgings, BHEL, BSE and Fine Organic Industries.</b> <b>ROSSTECH, MARINE and BSE all appear on Monday&rsquo;s own pass list</b>, reached independently; <b>ROSSTECH is held in all three accounts.</b> <b>That is a coincidence of view, not a reason to add</b> &mdash; and nothing new is armed on Tuesday in any case.</p>
<p class="note"><strong>Their stock news, with the items that land on names we hold or follow first.</strong> <b>Angel One&rsquo;s F&amp;O average daily turnover reached a 29-month high, up 13.7% month on month, with commodity turnover at a record</b> &mdash; ANGELONE is held in all three accounts and is modestly under water; <b>the operating news is favourable and it changes nothing about the stop, which is where the risk actually lives.</b> <b>Aether announced a joint venture with BASF</b> &mdash; AETHER is on the pass list. <b>Dr Reddy&rsquo;s had two Denosumab biosimilars approved</b>, and DRREDDY closed Monday at its 52-week high. <b>Galaxy Surfactants considers a stock split on 10 December.</b> Elsewhere: Indian Oil &#8377;16,649 crore; Poonawalla Fincorp a &#8377;3,000 crore QIP at &#8377;480; KPI Green &#8377;362 crore of warrants at &#8377;331.85; Adani Ports&ndash;Karanja &#8377;682.01 crore; Zydus transdermal clearance with nil observations; Vodafone Idea&rsquo;s spectrum payment extended three months; Neuland &#8377;149 crore of state subsidy; JK Cement&rsquo;s Vizianagaram line live; Oswal Pumps &#8377;234 crore from MSEDCL; GE Vernova&rsquo;s HVDC valve plant, output by April 2027; Saatvik Green 200 MW; Venus Remedies into the PRIP scheme; <b>Corona Remedies a &#8377;256 crore block to HDFC Mutual Fund</b>; H.G. Infra lowest bidder on a Madhya Pradesh REC package; Lemon Tree&rsquo;s Aurika Naldehra; Glenmark a $6.6 million US antitrust settlement.</p>
<p class="note"><strong>And the standing disagreement, now in its seventh session.</strong> They date the Confirmed Uptrend from <b>15 October</b>; our own board dates the follow-through from <b>5 November</b>. <b>Same status, same distribution count, different age by about three weeks.</b> Written down rather than reconciled, because it is the date the follow-through gate reads and it has never been settled.</p>
"""


PREMARKET_2026_12_10 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Thursday 10 December, written off Wednesday&rsquo;s close. <strong>The Nifty 50 rose 0.11% to 25,963.35 &mdash; a sixth of a percent, on twenty of the fifty advancing and thirty declining, with volume up 8.38%.</strong> <b>A flat index on negative internals and heavier trade is the shape of a market distributing quietly</b>, and it is the third consecutive session in which the rise has been narrower than the tape underneath it. <b>Nifty IT rose 1.41% and PSU Bank 1.36%; Consumer Durables fell 1.68% and Realty 1.25%.</b> <b>India VIX rose 0.12% to 14.45.</b></p>
<p class="sub"><strong>&#9888; The second gate has shut. That is the change &mdash; the first one was already shut, and has now been shut for five sessions running.</strong> <b>Breadth reads 53.54% of the scanned universe above its own 20-day average against a five-session mean of 53.60% &mdash; six hundredths of a point under, equalling Tuesday&rsquo;s refusal rather than setting a new one.</b> <b>&#9888; That row repeats Tuesday&rsquo;s to the hundredth on both figures, and it is carried below as a suspected stale row rather than read as a fresh measurement.</b> <b>And the second gate has flipped with it: our own computed board now reads DOWNTREND, on six distribution days counted and no follow-through day since</b>, where on Tuesday it read through. <b>MarketSmith, reading the same tape, still publishes Confirmed Uptrend with one distribution day.</b> <b>Nothing new is to be armed off Wednesday&rsquo;s scan</b>, including every one of the 55 names in the setup tables below. <b>MarketSmith&rsquo;s own pre-open mail for Thursday arrives between 08:39 and 09:03 and is not in this page</b>; the 9 December mail is read in full at the foot. <b>Nothing on this page may be read as an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; Six hundredths of a point, and why that is not a rounding error</h3>
<p class="note"><strong>The breadth refusal is the narrowest this book has recorded, and this is the second session at exactly that width.</strong> <b>53.54% against 53.60% &mdash; the same two figures Tuesday printed.</b> A single additional name closing above its own 20-day average would have cleared it. <b>It is recorded exactly as it measured rather than waved through</b>, because a gate that is relaxed when it is close is not a gate, and the whole value of a measured rule is that it reads the same on the day it is inconvenient.</p>
<p class="note"><strong>But the breadth gate is not the one that changed on Wednesday, and the other one is not close at all.</strong> <b>Our computed trend board has gone to DOWNTREND: six distribution days counted and no follow-through day recorded since.</b> <b>On Tuesday that gate was open.</b> <b>A gate that was open yesterday and is shut today, on a session the index closed higher, is the more serious of the two readings</b> &mdash; it is a change of state rather than a near miss, and it does not reverse on one good close.</p>
<p class="note"><strong>&#9888; And the two boards inside this page do not agree with each other either, which is said out loud rather than smoothed.</strong> <b>The broad-index table below reads Nifty 50 as Confirmed Uptrend with two distribution days on day 25. The computed gate reads DOWNTREND with six.</b> They count over different universes and they are not the same measurement, <b>but a reader is owed the fact that this page carries both</b>. <b>The gate is the one that decides whether anything is armed, and it is shut.</b> <b>Where the two disagree, nothing is bought.</b></p>
<p class="note"><strong>Where the money has gone, measured over two horizons rather than asserted.</strong> Twenty sessions: <b>PSU Bank +10.03%, IT +8.24%, Bank +7.62%, Healthcare +6.31%, FMCG +5.57%, Pharma +5.18%, Financial Services +5.08%, Realty +4.94%, Smallcap 100 +4.77%, against Nifty 50 +3.67% and Midcap 150 +2.48%.</b> Five sessions: <b>IT +7.98%, Healthcare +2.78%, Pharma +2.63%, PSU Bank +2.26%, Smallcap 100 +1.87%</b>, with <b>Realty &minus;1.74%</b> the only negative. <b>IT is the one sector leading on both horizons and accelerating on the short one</b> &mdash; nearly its whole twenty-session gain arrived in the last five.</p>

<h3 class="sub" id="pre-rotation">What Wednesday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 9 December &mdash; <b>the staleness fault that forced Tuesday&rsquo;s page to publish eight indices instead of seventeen did not recur.</b></p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>9 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Nifty IT</b></td><td class="pass"><b>+1.41%</b></td><td class="l"><b>the leader again</b> &mdash; a third consecutive session in front, and +7.98% over five</td></tr>
<tr><td class="l"><b>Nifty PSU Bank</b></td><td class="pass"><b>+1.36%</b></td><td class="l">the twenty-session leader at <b>+10.03%</b>, and still advancing</td></tr>
<tr><td class="l">NIFTY Smallcap 100</td><td class="pass">+0.75%</td><td class="l">better than the index again &mdash; and still the one broad board that has <b>never confirmed</b></td></tr>
<tr><td class="l">Nifty Pharma &middot; Bank &middot; Healthcare</td><td class="pass">+0.29% &middot; +0.22% &middot; +0.22%</td><td class="l">the quiet compounders; <b>Pharma and Healthcare still carry no distribution between them</b></td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="pass"><b>+0.11%</b></td><td class="l"><b>25,963.35 on 20 advancing and 30 declining, volume +8.38%</b></td></tr>
<tr><td class="l">Financial Services &middot; Media</td><td class="l">+0.01% &middot; &minus;0.01%</td><td class="l">flat to a hundredth of a point &mdash; Media is one of the three standing disagreements</td></tr>
<tr><td class="l">Midcap 150 &middot; Next 50</td><td class="bad">&minus;0.07% &middot; &minus;0.13%</td><td class="l"><b>both now read Under Pressure on our board</b>, three distribution days each, no follow-through date</td></tr>
<tr><td class="l">Auto &middot; Metal &middot; Energy</td><td class="bad">&minus;0.51% &middot; &minus;0.51% &middot; &minus;0.60%</td><td class="l">Metal and Energy are the other two standing disagreements</td></tr>
<tr><td class="l">FMCG &middot; Realty &middot; <b>Consumer Durables</b></td><td class="bad">&minus;0.83% &middot; &minus;1.25% &middot; <b>&minus;1.68%</b></td><td class="l"><b>Consumer Durables the worst on the board</b>, on a day the index closed green</td></tr>
<tr><td class="l">India VIX</td><td class="l">14.45, <b>+0.12%</b></td><td class="l">a live print this time, not a stale one &mdash; <b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>&#9888; Our sector board and MarketSmith&rsquo;s still disagree in three places, unchanged from Tuesday, and all three stay written down rather than reconciled.</strong> <b>Energy: we read Under Pressure with four distribution days, they read Confirmed Uptrend. Media: we read Rally Attempt with five, they read Confirmed Uptrend. Metal: we read Rally Attempt with seven and only nine sessions of age, they read Uptrend Under Pressure.</b> <b>Metal is the only sector MarketSmith themselves flag as under pressure</b>, and it is also the one our board reads most harshly &mdash; the two boards agree on the direction there and only on the degree.</p>
<p class="note"><strong>Eleven of our seventeen sector boards still read Confirmed Uptrend.</strong> <b>IT is the cleanest of them: zero distribution days and only thirteen sessions of age, with a follow-through dated 26 November</b> &mdash; the youngest and least damaged sector trend on the board, on the sector that has led three sessions running. <b>Pharma and Healthcare also carry zero.</b> <b>A market whose strongest internals sit in IT, pharma and banks while its breadth refuses and its trend board flips is not a market to be forcing new entries into</b>, and nothing on this page does.</p>

<h3 class="sub" id="pre-distribution">A flat close on heavier volume and negative breadth</h3>
<p class="note"><strong>The arithmetic underneath Wednesday&rsquo;s +0.11%.</strong> <b>Twenty of the fifty advanced and thirty declined, on volume up 8.38%.</b> <b>More shares changed hands to move the index a sixth of a percent, with three-fifths of its members lower.</b> That is not a distribution day by the strict definition &mdash; the index did not fall &mdash; <b>and it is exactly the texture that precedes one</b>. <b>MarketSmith&rsquo;s count stayed at one on Wednesday morning; our own computed count now reads six.</b> <b>That divergence, five distribution days wide, is the largest it has been</b>, and it is the mechanical reason the two gates now read differently from each other.</p>
<p class="note"><strong>The index against its own trend line, which is the one measure still clearly positive.</strong> <b>The Nifty closed 1.64% above its 20-day average on our board, 1.44% above its 21-day and 7.68% above its 50-day on MarketSmith&rsquo;s, and 1.55% below its 52-week high.</b> <b>Price is fine. Participation is not.</b> That gap &mdash; an index comfortably above its averages while barely half the market clears its own &mdash; is the entire case the gates are making.</p>
<p class="note"><strong>Sector breadth, where the refusal shows its working.</strong> <b>Aerospace/Defense stands at 100.0% of its names above their own 20-day average, against roughly 27% thirty sessions ago. Apparel&ndash;Clothing Manufacture is at 94.4%, from 33.3%.</b> <b>Entire groups have gone from nothing above the line to everything above it inside thirty sessions, and the whole-universe figure is still 53.54%</b> &mdash; which is the definition of a move that is concentrated rather than broad, and is why the breadth number refuses on a day the index rose.</p>

<h3 class="sub" id="pre-gates">&#9888; Both gates shut &mdash; no new entries on Thursday</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>53.54%</b> above their 20-day average, against a five-session mean of <b>53.60%</b> &mdash; <b>0.06 points below it</b>, the narrowest refusal on record here</td><td class="l bad"><span>SHUT</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>Our computed board reads DOWNTREND: six distribution days counted, no follow-through day since.</b> <b>MarketSmith reads CONFIRMED UPTREND with one.</b> It was open on Tuesday</td><td class="l bad"><span>SHUT</span></td></tr>
</tbody></table></div>
<p class="note"><strong>Both gates have to be open before anything new is armed, and on Thursday morning neither is. That is the whole decision.</strong> <b>Five consecutive shut sessions on breadth &mdash; 0.39 points under on 3 December, then 3.66, then 4.58, then 0.06 and 0.06 again &mdash; and now the trend gate shut alongside it.</b> <b>The breadth shortfall closing to nothing while the second gate opens up underneath is the worst version of this to read quickly</b>: the number that is nearly clear is not the number that matters.</p>
<p class="note"><strong>What that means at the open, in plain terms. The entry gate is shut and nothing new is armed.</strong> <b>The triggers already resting at the broker are not affected</b> &mdash; they were armed while the gates were open, they are live orders, and cancelling resting entries quietly is its own standing prohibition. <b>They may fill, and a fill still gets its stop, its adoption and its reconciliation in the usual way.</b> What is barred is arming anything new off Wednesday&rsquo;s scan. <b>Protection does not pause with entries</b>: trailing, exits and reconciliation run as normal, and a halt on buying has never been a halt on protection.</p>
<p class="note"><strong>The four broad indices have got worse, not better, and the deterioration is in the middle of the market.</strong> <b>Nifty 50 Confirmed Uptrend, two distribution days, day 25. Midcap 150 now Under Pressure, three, day 25, with no follow-through date. Next 50 now Under Pressure, three, day 25, no follow-through date. NIFTY Smallcap 100 a Rally Attempt on day 24, six distribution days, no follow-through date.</b> <b>Midcap 150 and Next 50 both read Confirmed Uptrend a week ago and both have since been downgraded.</b> <b>Three of the four broad boards are now something other than a confirmed uptrend, and the one that is not is the one holding the fifty largest companies.</b></p>

<h3 class="sub" id="pre-entries">What Wednesday did at the broker, and what rests into Thursday</h3>
<p class="sub">Read from the brokers after the close, not from our own records. <b>Nothing traded in any account on Wednesday</b> &mdash; no orders placed, no fills, in all three.</p>
<div class="scroll"><table><thead><tr><th class="l">account</th><th>names held</th><th>up / down</th><th>open P&amp;L</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>main</b></td><td>23</td><td class="pass">20 / 3</td><td class="pass"><b>+&#8377;2,72,363</b></td><td class="l">no orders, no fills</td></tr>
<tr><td class="l">second</td><td>23</td><td class="pass">20 / 3</td><td class="pass">+&#8377;86,399</td><td class="l">no orders, no fills</td></tr>
<tr><td class="l">third</td><td>21</td><td class="pass">18 / 3</td><td class="pass">+&#8377;27,396</td><td class="l">no orders, no fills &mdash; <b>two names short of the other two</b></td></tr>
</tbody></table></div>
<p class="note"><strong>Twenty of twenty-three up and three down, in two accounts out of three, on a day the market&rsquo;s breadth refused.</strong> <b>The book is positioned in the part of the tape that is working</b>, which is the strongest argument available for leaving it alone rather than for adding to it.</p>
<p class="note"><strong>One trigger rested all day and never filled, and that is the correct outcome rather than a miss.</strong> <b>A resting at-the-open entry sat at roughly &#8377;1,449.69 against a tape whose last print was &#8377;1,447.10 at 15:12.</b> <b>It came within about two and a half rupees and the market never offered it.</b> <b>A trigger that does not fire has cost nothing</b> &mdash; and with both gates now shut, the same name would not be armed fresh on Thursday.</p>
<p class="note"><strong>&#9888; The account breaks, said out loud rather than smoothed.</strong> <b>One name is held in the main account only, and its board meets on 11 December to consider a stock split</b> &mdash; a corporate action landing on a position that exists in one account out of three. <b>One name is held in the third account only. One is held in the second account only.</b> <b>Two names are missing from the second account entirely.</b> <b>And one name is held on one exchange in two accounts and on the other exchange in the third</b>, which is a break that no quantity check would ever surface. <b>Every one of these is a departure from the rule that the three accounts hold the same names at scaled sizes</b>, and none of them is new.</p>
<p class="note"><strong>The other two accounts hold shares that are not ours, and they are left alone.</strong> <b>They are the account holders&rsquo; own, they are not named here, and nothing about them is reconciled, adjusted or acted on.</b> They are mentioned only so that the untracked rows a reconciliation report prints are not read as faults.</p>
<p class="note"><strong>&#9888; A fill arrives unprotected, and the recovery is manual.</strong> Anything that fires on Thursday has to be adopted and reconciled against the broker before its stop can be relied on. <b>A stop check that reads our own records is not a check</b> &mdash; it has ticked green over naked positions before, which is why reconciliation is run against the broker every time.</p>

<h3 class="sub" id="pre-scan">What Wednesday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>All six scanners were run, by hand, from Wednesday&rsquo;s close.</strong> <b>The daily scan produced 55 actionable names from 1,101 symbols scanned. The weekly scan produced none from 678 candidates out of 1,081 symbols. Both fund scans produced none &mdash; none of 23 and none of 20. The reversal scan produced none from 523 candidates out of 790.</b> <b>Four of the six found nothing at all</b>, unchanged from Tuesday. <b>Across the whole board, 75 names clear seven or more of the conditions and 2,704 rows carry a derived stop.</b></p>
<p class="note"><strong>&#9888; Read the actionable count on this page as 55, not the 110 in the masthead above.</strong> <b>Two of the six scanners returned the identical universe, the identical candidate count and the identical 55 names in the identical order</b> &mdash; one is falling through to the other&rsquo;s ruleset, the same defect Tuesday&rsquo;s page recorded. <b>The masthead adds both runs and so reports exactly double.</b> <b>Nothing has been changed in the scanner to fix it</b>: which ruleset is correct is a rule decision, and merging them quietly would hide the defect rather than close it.</p>
<p class="note"><strong>Where the scan and MarketSmith agree, arrived at separately.</strong> <b>Aegis Vopak Terminals sits on both Wednesday&rsquo;s pass list and MarketSmith&rsquo;s buy watchlist</b>, reached by two processes that do not read each other. <b>That is the only overlap on Wednesday, against three on Tuesday.</b> <b>We do not buy from their lists in any case</b> &mdash; they are read as corroboration, never as an instruction &mdash; and with both gates shut there is nothing to corroborate.</p>
<p class="note"><strong>&#9888; At least nine of the 55 names in the tables below are already held, and they appear there with an entry, a stop and a size as though they were new.</strong> <b>LAURUSLABS, KPL, TIMEX, RPEL, GLAND, PVRINOX, MCX, ANGELONE and ACUTAAS are all in the book.</b> Those tables are produced from the close and do not know what the book holds. <b>None of the nine is to be bought.</b> And with both gates shut, <b>none of the other forty-six is either</b> &mdash; the distinction is drawn anyway, because the gates will reopen and the overlap will still be there when they do. <b>The book is the authority; the scanner is a list of names, not a list of instructions.</b></p>
<p class="note"><strong>&#9888; The earnings diary has not been re-read for Thursday.</strong> No held name and no candidate on this page has been confirmed clear of results in the coming week. <b>That check is run per name at the point of entry and not from this page</b>, and with both gates shut there is no entry to run it for. It is flagged so that its absence is not mistaken for an all-clear. <b>One held name&rsquo;s board does meet on 11 December</b>, and that is recorded above.</p>
<p class="note"><strong>And the flows chart below is one session short.</strong> <b>Its last row is 8 December &mdash; FIIs &minus;&#8377;10,230 crore against DIIs +&#8377;14,879 crore, which flips the FII five-session total to &minus;&#8377;9,811 crore from +&#8377;1,024 crore the session before.</b> <b>That is the largest single-session foreign sale in the thirty rows on this page, and domestic institutions more than absorbed it.</b> <b>Wednesday&rsquo;s own figures landed at 19:27, after the chart below was drawn</b>, so that chart still ends on Tuesday while this paragraph does not. <b>Wednesday: FIIs bought &#8377;21,052 crore against &#8377;17,640 crore sold, a net <i>purchase</i> of +&#8377;3,412 crore; DIIs sold &#8377;15,624 crore against &#8377;14,970 crore bought, a net sale of &minus;&#8377;654 crore.</b> That is both sides turning over from Tuesday &mdash; the largest foreign sale in these rows followed immediately by a foreign buy, with domestic institutions stepping back after absorbing it. <b>On the rows shown here the FII five-session total reads &minus;&#8377;7,686 crore.</b> <b>Flows gate nothing here in any case</b>, and one reversal is not a trend.</p>

<h3 class="sub" id="pre-faults">&#9888; What is broken in the machinery behind this page</h3>
<p class="note"><strong>Every scan, the report build and this page itself were run by hand on Wednesday evening.</strong> <b>A dead schedule is not missing data &mdash; the close was available and the work was done from it.</b> The faults below are the real ones, in the order they would hurt.</p>
<ol class="note">
<li><strong>&#9888; The generated IPO board below says no mainboard issue is open or upcoming. That is wrong, for the sixth consecutive session.</strong> <b>Its upstream source refused the request outright twice during this build</b> &mdash; a hard refusal, not a timeout &mdash; <b>and the board defaults to empty rather than to an error.</b> <b>Six mainboard issues are live in one window</b>, and they are set out in full in the hand-written IPO review on this page, researched from the issue documents and the live boards. <b>An empty board that means &ldquo;the source said no&rdquo; and an empty board that means &ldquo;nothing is listing&rdquo; are indistinguishable to a reader</b>, and that is the defect worth fixing, over and above the fetch itself.</li>
<li><strong>&#9888; One scanner is a duplicate of another, so the masthead count above is exactly double.</strong> Set out in the scan section &mdash; <b>read it as 55, not 110.</b> <b>Unchanged from Tuesday and not fixed.</b></li>
<li><strong>&#9888; The breadth row for this session repeats the previous one exactly, and may not have been recomputed.</strong> <b>9 December reads 53.54% against 53.60%; 8 December reads 53.54% against 53.60%.</b> Both figures identical to the hundredth, on a session with a different close and a rolled averaging window, <b>is far more likely to be a carried-forward row than a coincidence.</b> <b>The verdict does not change either way &mdash; the gate is shut on both readings, and the trend gate is shut independently</b> &mdash; but the claim that today set a new narrowest refusal cannot be made from it, and is not made on this page.</li>
<li><strong>&#9888; The two trend readings on this page do not agree, and both are printed.</strong> <b>The gate reads DOWNTREND on six distribution days; the broad-index table reads the Nifty 50 as Confirmed Uptrend on two.</b> They are computed over different universes. <b>Which of them a reader should take as the state of the market is not obvious from the page, and that ambiguity is itself the fault.</b> <b>For the purpose of arming anything, the gate decides, and it is shut.</b></li>
<li><strong>One of the fund scanners could not evaluate its benchmark at all.</strong> <b>It needs 61 closes and has 54.</b> That is a data-retention symptom rather than a market reading &mdash; the daily price files are being aged out faster than the longest lookback on the board needs them. <b>It reports zero setups, and zero-because-it-could-not-look is not the same as zero-because-there-were-none.</b></li>
<li><strong>The fundamentals source rate-limited this machine during the build and the fetcher fell back to its proxy pool mid-run.</strong> <b>Five of the last ten direct calls failed before it switched.</b> The build completed and the figures on this page are whole; <b>it is recorded because the failure is getting more frequent, not less</b>, and the first symptom of it getting worse would be a report that silently carries fewer rows.</li>
<li><strong>The hand-written sections of this page are the ones that were read by eye, and that is not the same as the ones that are right.</strong> Where the generated sections below disagree on something a hand-written section was <em>composed</em> from &mdash; the IPO board in particular &mdash; <b>the hand-written reading is the one to use.</b> <b>&#9888; Never for a measured figure.</b> Breadth, the gate verdicts, distribution days, prices, quantities and stops come from the scan and from the broker, and <b>on any of those the generated number wins outright</b>. <b>A hand-written sentence is never an override of a measurement.</b></li>
</ol>

<h3>MarketSmith, 9 December &mdash; read in full</h3>
<p><strong>Market Pulse: CONFIRMED UPTREND, one distribution day &mdash; both unchanged.</strong> This is their Daily Big Picture, timed after Wednesday&rsquo;s close. <b>The Nifty rose 0.11% to 25,963.35, with 20 of the fifty advancing and 30 declining, on volume up 8.38%.</b> The index sits <b>1.44% above its 21-day average</b>, <b>7.68% above its 50-day</b> and <b>1.55% below its 52-week high</b>. <b>They date the Confirmed Uptrend from a follow-through on 15 October.</b> <b>&#9888; Their one distribution day against our six is the widest the two counts have ever been</b>, and it is the whole of the difference between their status and our gate.</p>
<p class="note"><strong>Their sector board: one sector under pressure, and it is the one ours reads worst too.</strong> <b>Nifty Metal is the only index they classify as Uptrend Under Pressure.</b> Our own board reads Metal as a Rally Attempt with seven distribution days and nine sessions of age &mdash; <b>harsher, but pointing the same way.</b> <b>That is the one of the three standing sector disagreements where the two boards are arguing about degree rather than direction.</b></p>
<p class="note"><strong>Their model portfolio advanced 0.41%, and in their own words: &ldquo;Today, we made no changes to our Model Portfolio.&rdquo;</strong> The day&rsquo;s moves inside it: <b>CORONA +5.59%, IGIL +2.68%, INDOMIM +1.63%, NAVINFLUOR +1.53%, INDHOTEL +1.49%, KARURVYSYA +0.89%, SONACOMS +0.51%, TVSMOTOR +0.17%, GROWW +0.13%, WELCORP +0.10%</b>; against them <b>TRENT &minus;0.36%, ACE &minus;0.55%, COFORGE &minus;0.56%, SHRIPISTON &minus;0.59%, TITAN &minus;1.11%, RADICO &minus;1.23%, ATHERENERG &minus;1.24%, TIPSMUSIC &minus;1.62%.</b> <b>Where their book and ours touch: NAVINFLUOR +1.53% and SONACOMS +0.51%, both held</b>, and <b>IGIL, INDOMIM, GROWW and ACE all sit on Wednesday&rsquo;s own pass list</b> &mdash; reached independently, and not acted on.</p>
<p class="note"><strong>&#9888; Their one recent removal still stands and still touches our book.</strong> <b>They dropped PTC Industries from the portfolio on 8 December at roughly &minus;7%, for breaching its 21-day average</b>, and made no further change on the 9th. <b>We hold one share of it, in the second account only</b> &mdash; a position that is both a break from the three-account rule and a name their own research has now exited. <b>It is raised here and nothing is done about it from this page</b>; selling a holding is a decision, not a repair.</p>
<p class="note"><strong>Their buy watchlist, recorded because it touches our board in one place.</strong> <b>Rossell Techsys, Marine Electricals, Quality Power Electrical Equipments, Inox India, Jyoti CNC Automation, Ramkrishna Forgings, BHEL, BSE, Aegis Vopak Terminals and Fine Organic Industries.</b> <b>Aegis Vopak Terminals is the single name that also cleared Wednesday&rsquo;s own scan.</b> <b>Rossell Techsys is held in all three accounts.</b> <b>Neither is a reason to add</b> &mdash; nothing new is armed on Thursday in any case.</p>
<p class="note"><strong>And the standing disagreement, which has now changed shape rather than closed.</strong> <b>They date the Confirmed Uptrend from 15 October. Our own board no longer carries a follow-through date at all &mdash; it reads DOWNTREND.</b> <b>For eight sessions the dispute was about the age of the same trend; as of Wednesday it is about whether the trend is there.</b> Written down rather than reconciled, because it is the reading the entry gate acts on and it has never been settled.</p>
"""


PREMARKET_2026_12_11 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Friday 11 December, written off Thursday&rsquo;s close. <strong>The Nifty 50 fell 0.93% to 25,722, and not one of the seventeen sector and broad indices on our board closed higher.</strong> <b>Thirteen of the fifty advanced and thirty-seven declined, but volume fell 19.82%</b>, so by the strict definition it was not a distribution day. <b>Media fell 1.91%, IT 1.85% and Metal 1.62%. Auto lost only 0.08% and PSU Bank 0.09%, the mildest on the board.</b> <b>India VIX rose 0.48% to 14.52.</b> The tape overnight was a <b>25 basis-point US rate rise to 4.00&ndash;4.25%</b>, with two more signalled for 2027.</p>
<p class="sub"><strong>&#9888; Both gates are shut again, the same verdict as Thursday.</strong> <b>Breadth reads 50.05% of the scanned universe above its own 20-day average, against a five-session mean of 52.22%. That is 2.17 points under.</b> <b>Our computed trend board still reads DOWNTREND: six distribution days and no follow-through day.</b> MarketSmith still reads Confirmed Uptrend with one distribution day, and now writes that a downgrade to Under Pressure is possible. <b>Nothing new is to be armed off Thursday&rsquo;s scan</b>, including every one of the 55 names in the setup tables below. <b>MarketSmith&rsquo;s own pre-open mail for Friday arrives between 08:39 and 09:03 and is not in this page</b>; the 10 December mails are read in full at the foot. <b>Nothing on this page may be read as an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; A correction to Thursday&rsquo;s page, and why it changes nothing</h3>
<p class="note"><strong>Thursday&rsquo;s page suspected that its own breadth row was stale, and it was.</strong> <b>That row repeated the previous session to the hundredth: 53.54% against 53.60%. It has since been recomputed, and 9 December actually read 53.06% against a mean of 52.62%. Breadth was OPEN that session, not shut.</b> <b>The verdict for Thursday does not change, because the trend gate was shut on its own.</b> But the claim of a fifth consecutive breadth refusal is withdrawn. <b>The sequence was 0.39 points under on 3 December, then 3.66, 4.58 and 0.06, then open on 9 December, and now 2.17 under.</b></p>
<p class="note"><strong>This refusal is not a near miss.</strong> <b>Breadth lost three points in one session, from 53.06% to 50.05%.</b> Barely half the scanned universe now closes above its own 20-day average. <b>The index itself is still 0.55% above its 20-day average on our board</b> (0.37% above its 21-day on MarketSmith&rsquo;s), so the cushion that made Thursday&rsquo;s page say &ldquo;price is fine, participation is not&rdquo; has nearly gone.</p>
<p class="note"><strong>Where the money has gone, measured over two horizons.</strong> Twenty sessions: <b>IT +6.81%, PSU Bank +6.79%, Healthcare +6.03%, Pharma +5.15%, Bank +5.06%, Realty +4.70%, FMCG +3.91%, Financial Services +3.11%</b>, against <b>Nifty 50 +1.84%</b>, with <b>Metal &minus;8.14%, Media &minus;4.20% and Energy &minus;2.17%</b> at the bottom. Five sessions: <b>IT +6.81%, PSU Bank +4.00%</b>; <b>Media &minus;2.61%, Realty &minus;1.87%, Energy &minus;1.40%</b>. <b>IT still leads on both horizons</b>, even after the worst day on the board but one. All of its twenty-session gain came in the last five sessions, so Thursday&rsquo;s fall was against a very fresh move.</p>

<h3 class="sub" id="pre-rotation">What Thursday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 10 December. <b>None of the seventeen closed higher.</b></p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>10 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l">Auto &middot; PSU Bank</td><td class="bad">&minus;0.08% &middot; &minus;0.09%</td><td class="l"><b>the mildest on the board</b>; PSU Bank still +6.79% over twenty sessions</td></tr>
<tr><td class="l">Next 50 &middot; Pharma &middot; FMCG</td><td class="bad">&minus;0.36% &middot; &minus;0.44% &middot; &minus;0.46%</td><td class="l"><b>Pharma still carries no distribution day</b> on our board</td></tr>
<tr><td class="l">Energy &middot; Healthcare &middot; Realty</td><td class="bad">&minus;0.57% &middot; &minus;0.58% &middot; &minus;0.64%</td><td class="l">Energy is one of the three standing disagreements</td></tr>
<tr><td class="l">Bank &middot; Consumer Durables &middot; Midcap 150</td><td class="bad">&minus;0.66% &middot; &minus;0.67% &middot; &minus;0.77%</td><td class="l">Midcap 150 still Under Pressure, three distribution days</td></tr>
<tr><td class="l">Smallcap 100 &middot; Financial Services</td><td class="bad">&minus;0.88% &middot; &minus;0.88%</td><td class="l">Smallcap 100 still a Rally Attempt that has <b>never confirmed</b></td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="bad"><b>&minus;0.93%</b></td><td class="l"><b>25,722 on 13 advancing and 37 declining, volume &minus;19.82%</b></td></tr>
<tr><td class="l"><b>Metal &middot; IT &middot; Media</b></td><td class="bad"><b>&minus;1.62% &middot; &minus;1.85% &middot; &minus;1.91%</b></td><td class="l"><b>IT took its first distribution day</b>; Metal and Media are both now Under Pressure on MarketSmith&rsquo;s board</td></tr>
<tr><td class="l">India VIX</td><td class="l">14.52, <b>+0.48%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>&#9888; Our sector board and MarketSmith&rsquo;s still disagree in three places, and the disagreements have moved.</strong> <b>Media: we read Downtrend with six distribution days; they read Uptrend Under Pressure, added on Thursday. Metal: we read Rally Attempt with eight, day 11; they read Under Pressure. Energy: we read Under Pressure with four; they read Confirmed Uptrend.</b> <b>On Media and Metal the two boards now point the same way and disagree only on how bad it is.</b> Energy is the one real disagreement left.</p>
<p class="note"><strong>The cleanest sector trend took its first mark.</strong> <b>IT now carries one distribution day, up from zero</b>, on the day it fell 1.85%. <b>Pharma and Healthcare still carry none.</b> MarketSmith&rsquo;s strongest industry group over five days is Computer&ndash;Tech Services, +6.76%, which is the same leadership seen from the other side.</p>

<h3 class="sub" id="pre-distribution">A broad fall on lighter volume</h3>
<p class="note"><strong>The arithmetic underneath Thursday&rsquo;s &minus;0.93%.</strong> <b>Thirty-seven of the fifty declined, on volume 19.82% lower than Wednesday.</b> A fall on lighter trade is selling without urgency, and the strict count does not mark it. <b>MarketSmith&rsquo;s count stays at one; ours stays at six.</b> <b>Their own text says the index is now 0.37% above its 21-day average, 6.42% above its 50-day and 2.47% below its 52-week high, and that a downgrade to Under Pressure is possible.</b> If they downgrade, the two boards stop arguing about whether the trend is there and start agreeing that it is in trouble.</p>
<p class="note"><strong>The heaviest single-name damage, from their list.</strong> <b>Reliance &minus;3.48%, JSW Steel &minus;3.21%, HCL Tech &minus;3.00%, Infosys &minus;1.98%, Hindalco &minus;1.92%</b>, against <b>BEL +1.85%, M&amp;M +1.19%, Maruti +1.18%, Eternal +1.07%, Grasim +1.02%</b>. <b>Index heavyweights in energy, IT and metals, which is where the index lost its ground.</b></p>

<h3 class="sub" id="pre-gates">&#9888; Both gates shut &mdash; no new entries on Friday</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>50.05%</b> above their 20-day average, against a five-session mean of <b>52.22%</b> &mdash; <b>2.17 points below it</b>. It was open on 9 December after the correction above</td><td class="l bad"><span>SHUT</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>Our computed board reads DOWNTREND: six distribution days counted, no follow-through day since.</b> <b>MarketSmith reads CONFIRMED UPTREND with one, and warns of a downgrade</b></td><td class="l bad"><span>SHUT</span></td></tr>
</tbody></table></div>
<p class="note"><strong>Both gates have to be open before anything new is armed, and on Friday morning neither is. That is the whole decision.</strong> <b>The resting triggers already at the broker are not affected.</b> They are live orders, and cancelling resting entries quietly is its own standing prohibition. <b>Protection does not pause with entries</b>: trailing, exits and reconciliation run as normal.</p>
<p class="note"><strong>The four broad indices, unchanged in status.</strong> <b>Nifty 50 Confirmed Uptrend, two distribution days, day 25. Midcap 150 and Next 50 Under Pressure, three each. NIFTY Smallcap 100 a Rally Attempt on day 24, six distribution days.</b> Three of the four broad boards are something other than a confirmed uptrend.</p>

<h3 class="sub" id="pre-entries">What Thursday did at the broker, and what rests into Friday</h3>
<p class="sub">Read from the brokers after the close, not from our own records. <b>Thursday&rsquo;s one resting entry fired at the open in every account</b>. It was armed while the gates were open, and it is the trigger Wednesday&rsquo;s page described as missing by two and a half rupees.</p>
<div class="scroll"><table><thead><tr><th class="l">account</th><th>names held</th><th>up / down</th><th>open P&amp;L</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>main</b></td><td>23</td><td class="pass">14 / 9</td><td class="pass"><b>+&#8377;2,38,918</b></td><td class="l">entry refused for funds, parked cash sold, then bought at a marketable limit at 11:04</td></tr>
<tr><td class="l">second</td><td>20</td><td class="pass">13 / 7</td><td class="pass">+&#8377;25,558</td><td class="l">entry filled at the trigger at 09:33; <b>one holding sold at the open</b></td></tr>
<tr><td class="l">third</td><td>22</td><td class="pass">12 / 10</td><td class="pass">+&#8377;48,217</td><td class="l">entry refused for funds, parked cash sold, then bought at 11:23; the leftover re-parked</td></tr>
<tr><td class="l">fourth</td><td>0</td><td class="l">&mdash;</td><td class="l">&mdash;</td><td class="l"><b>could not trade</b>: the broker refuses orders until the exchange segment is enabled on the account</td></tr>
</tbody></table></div>
<p class="note"><strong>The entry was bought below its own trigger in two accounts, because the market opened above it and then came back.</strong> <b>The second account filled at &#8377;1,449.90 at 09:33. The main and third accounts were refused for want of cash, freed it from their parking fund only after that refusal, and bought at &#8377;1,433.10 and &#8377;1,432.40.</b> <b>It closed at &#8377;1,417, below all three fills.</b> <b>&#9888; The open-trades table below shows its stop already raised from the initial &#8377;1,333.72 to &#8377;1,354.02 on the day of entry.</b> Which of the two is resting at each broker is to be confirmed against the broker, not read from this page.</p>
<p class="note"><strong>&#9888; One oddity in the main account&rsquo;s parking fund is recorded rather than explained away.</strong> <b>A block of the fund was sold at 09:55 and bought back in full at 10:36, before the sale that actually funded the buy at 11:02.</b> The round trip cost a few paise a unit and changed nothing, but an unexplained sell and rebuy is exactly the kind of thing that should be traced, not ignored.</p>
<p class="note"><strong>&#9888; The second account sold a holding at the open.</strong> <b>Its one share of the name MarketSmith dropped from their portfolio on 8 December was sold by a resting exit order at 09:15, at &#8377;23,455.</b> That name was held in the second account only, so the sale <b>closes one of the account breaks</b> Thursday&rsquo;s page listed.</p>
<p class="note"><strong>&#9888; The account breaks that remain, said out loud.</strong> <b>One name is missing from the second and third accounts. Two more are missing from the second account only. One name is held in the third account only.</b> <b>The new entry is held in all three trading accounts</b>, so it adds no break. <b>The fourth account holds nothing</b>, and it will stay a break until it can trade.</p>
<p class="note"><strong>The other accounts hold shares that are not ours, and they are left alone.</strong> <b>They are the account holders&rsquo; own, they are not named here, and nothing about them is reconciled, adjusted or acted on.</b> In one account a name we bought is also among the holder&rsquo;s own, so the broker shows one blended average for it.</p>
<p class="note"><strong>&#9888; A fill arrives unprotected, and the recovery is manual.</strong> Every fill is adopted and reconciled against the broker before its stop can be relied on. <b>A stop check that reads our own records is not a check.</b></p>

<h3 class="sub" id="pre-scan">What Thursday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>All six scanners were run, by hand, from Thursday&rsquo;s close.</strong> <b>The daily scan produced 55 actionable names from 1,116 symbols scanned. The weekly scan produced none from 705 candidates. Both fund scans produced none from 23 each. The reversal scan produced none from 478 candidates out of 810.</b> <b>Four of the six found nothing.</b> <b>Across the whole board, 82 names clear seven or more of the conditions and 2,684 rows carry a derived stop.</b></p>
<p class="note"><strong>&#9888; Read the actionable count on this page as 55, not the 110 in the masthead above.</strong> <b>Two of the six scanners again returned the identical 55 names in the identical order.</b> The masthead adds both runs. <b>Nothing has been changed in the scanner</b>; which ruleset is correct is a rule decision.</p>
<p class="note"><strong>&#9888; Fourteen of the names in the setup tables are already held</strong>, and they appear there with an entry, a stop and a size as though they were new: <b>ACUTAAS, ANGELONE, FREDUN, GCSL, GLAND, KPL, LAURUSLABS, MCX, NAVINFLUOR, PVRINOX, RPEL, SBC, TFCILTD and TIMEX.</b> <b>None of them is to be bought</b>, and with both gates shut none of the rest is either. <b>The book is the authority; the scanner is a list of names, not a list of instructions.</b></p>
<p class="note"><strong>Where the scan and MarketSmith agree, reached separately.</strong> <b>INDOMIM, in their model portfolio, is on Thursday&rsquo;s pass list.</b> <b>No name on their buy watchlist passed.</b> We do not buy from their lists in any case.</p>
<p class="note"><strong>What actually moved.</strong> <b>130 names moved 3% or more on Thursday</b>, in either direction. Of the fifteen names that ran hardest, five closed 20% or more above their own 20-day average, too extended to enter on any reading.</p>
<p class="note"><strong>&#9888; The earnings diary has not been re-read for Friday.</strong> That check is run per name at the point of entry, and with both gates shut there is no entry to run it for. It is flagged so that its absence is not mistaken for an all-clear.</p>
<p class="note"><strong>Institutional flows, Thursday.</strong> <b>FIIs net bought +&#8377;4,986 crore and DIIs +&#8377;3,944 crore</b>, both on the same side for once. <b>The FII five-session total is still &minus;&#8377;1,605 crore.</b> Over thirty sessions, <b>foreigners net bought +&#8377;1,32,759 crore against domestic institutions&rsquo; &minus;&#8377;37,216 crore</b>, buying on 25 of the 30 days. <b>Flows gate nothing here.</b></p>

<h3 class="sub" id="pre-faults">&#9888; What is broken in the machinery behind this page</h3>
<p class="note"><strong>This page was built late, by hand, in the early hours of Friday.</strong> <b>The evening build for the next session did not run on Thursday</b>, and the session watching the book did not pick it up after the close as it should have. <b>The close data was complete; the delay was ours.</b></p>
<ol class="note">
<li><strong>&#9888; The generated IPO board below says no mainboard issue is open or upcoming. That is wrong, for the seventh consecutive session.</strong> <b>The board defaults to empty when its source refuses</b>. <b>Several mainboard issues are open, closing or listing today</b>, and they are set out in the hand-written IPO review on this page.</li>
<li><strong>&#9888; One scanner is a duplicate of another, so the masthead count above is exactly double.</strong> <b>Read it as 55, not 110.</b> Not fixed.</li>
<li><strong>&#9888; The scheduled morning report build has not succeeded since 9 December.</strong> Its last success was the 9th; this page was built by hand instead.</li>
<li><strong>&#9888; The 9 December breadth row was recomputed after publication.</strong> Set out at the top of this page. <b>The verdict on the 10th stands because the trend gate was shut on its own.</b> But a gate row that can be published stale and corrected a day later is a fault in its own right.</li>
<li><strong>&#9888; The fourth account cannot trade.</strong> <b>Its orders are refused until the exchange segment is enabled at the broker</b>, which only the account holder can do. Thursday&rsquo;s entry is waiting for it at a capped price; it will not be chased beyond that.</li>
<li><strong>&#9888; The two trend readings on this page still do not agree, and both are printed.</strong> <b>The gate reads DOWNTREND on six distribution days; the broad-index table reads the Nifty 50 as Confirmed Uptrend on two.</b> <b>For the purpose of arming anything, the gate decides, and it is shut.</b></li>
<li><strong>The hand-written sections of this page are the ones that were read by eye, and that is not the same as the ones that are right.</strong> <b>&#9888; On any measured figure</b> &mdash; breadth, the gate verdicts, distribution days, prices, quantities and stops &mdash; <b>the generated number wins outright.</b></li>
</ol>

<h3>MarketSmith, 10 December &mdash; read in full</h3>
<p><strong>Market Pulse: CONFIRMED UPTREND, one distribution day, with a downgrade warning.</strong> This is their Daily Big Picture, timed after Thursday&rsquo;s close. <b>The Fed raised rates by 25 basis points to 4.00&ndash;4.25% and signalled two more rises in 2027.</b> <b>The Nifty fell 0.93% to 25,722.</b> It opened at 25,891.15, reached 26,008.25 and fell to 25,704.40, <b>with 13 of the fifty advancing and 37 declining, on volume down 19.82%</b>, so not a distribution day. <b>It sits 0.37% above its 21-day average, 6.42% above its 50-day and 2.47% below its 52-week high.</b> <b>They write that a downgrade to Uptrend Under Pressure is possible.</b> They date the Confirmed Uptrend from 15 October; our board no longer carries a follow-through date at all.</p>
<p class="note"><strong>Their sector board: two sectors under pressure now, not one.</strong> <b>Metal stays Uptrend Under Pressure, and Media is newly added to it.</b> Every other sector index reads Confirmed Uptrend on their board. <b>Their strongest industry group over five days is Computer&ndash;Tech Services, +6.76%.</b></p>
<p class="note"><strong>Their rank-improvement lists name six of our holdings.</strong> <b>AARTIPHARM, LENSKART, LAURUSLABS, DRREDDY, ACUTAAS and PVRINOX</b> all appear among the names whose rankings improved, alongside CORONA, TIPSMUSIC and others. <b>That is corroboration of names we already hold, not a reason to add to any of them.</b></p>
<p class="note"><strong>Their model portfolio fell 0.79%, and they made no changes.</strong> <b>NAVINFLUOR &minus;0.50% and SONACOMS &minus;0.99%, both held.</b> The heaviest falls inside their book were <b>IGIL &minus;4.93% and WELCORP &minus;3.09%</b>.</p>
<p class="note"><strong>Their buy watchlist, unchanged.</strong> <b>Rossell Techsys, Marine Electricals, Quality Power Electrical Equipments, Inox India, Jyoti CNC Automation, Ramkrishna Forgings, BHEL, BSE, Aegis Vopak Terminals and Fine Organic Industries.</b> <b>Rossell Techsys is held in all three trading accounts.</b> None of the others cleared Thursday&rsquo;s own scan.</p>
<p class="note"><strong>Their stock news, briefly.</strong> <b>RVNL signed an MoU with BEL. Galaxy Surfactants&rsquo; board considered its stock split. Monthly SIP inflows were &#8377;31,965 crore.</b></p>
<p class="note"><strong>Their 10 December pre-open mail, for the overnight tape it described.</strong> <b>GIFT Nifty at 25,938.5, down 0.60%</b>, on the Fed rise. <b>US 10-year 4.92%, Brent $89.70, the Dollar Index 104.66, the rupee 92.53, gold $3,776.10.</b> <b>The Nikkei rose 1.4% to 60,181.</b> In their country list, <b>India is in Confirmed Uptrend and the United States is in Rally Attempt.</b> They recorded 9 December&rsquo;s flows as <b>FIIs +&#8377;3,412 crore and DIIs &minus;&#8377;654 crore</b>, matching this book&rsquo;s own figures.</p>
"""


PREMARKET_2026_12_14 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Monday 14 December, written off Friday&rsquo;s close. <strong>The Nifty 50 rose 0.78% to 25,921.80, after a gap down to 25,590 that it recovered in full and closed near the high.</strong> <b>Thirty-four of the fifty advanced and sixteen declined, on volume 0.58% lighter.</b> <b>Ten of the seventeen indices on our board closed higher.</b> <b>Auto rose 1.64%, Financial Services 1.39%, Realty 1.13% and Bank 1.07%. IT fell 0.88%, Metal 0.87%, and Media and the Smallcap 100 0.40% each.</b> <b>India VIX rose 2.24% to 14.85.</b> The overnight tape was a <b>Nasdaq fall of more than 3%</b>; lower crude, on hopes for the Middle East, and foreign buying turned the session round.</p>
<p class="sub"><strong>&#9888; Both gates are still shut, for the third session running.</strong> <b>Breadth reads 50.05% of the scanned universe above its own 20-day average, against a five-session mean of 52.29%. That is 2.24 points under.</b> <b>Our computed trend board still reads DOWNTREND: six distribution days and no follow-through day.</b> MarketSmith still reads Confirmed Uptrend with one distribution day, and still warns of a downgrade to Under Pressure. <b>Nothing new is to be armed off Friday&rsquo;s scan</b>, including every one of the 53 names in the setup tables below. <b>MarketSmith&rsquo;s pre-open mail for Monday arrives between 08:39 and 09:03 and is not in this page</b>; their weekly review, sent after Friday&rsquo;s close, is read in full at the foot. <b>Nothing on this page may be read as an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; A breadth row that may be stale, and why it changes nothing</h3>
<p class="note"><strong>Friday&rsquo;s breadth figure is identical to Thursday&rsquo;s to the hundredth: 50.05% both days.</strong> <b>The last time two sessions matched like this, on 9 December, the row turned out to be stale and was recomputed a day later.</b> A session on which the index rose 0.78% and 34 of the fifty advanced, yet breadth across the whole universe did not move by a hundredth of a point, is possible but unlikely. <b>It is flagged, not corrected</b>: the figure is published as the generator wrote it.</p>
<p class="note"><strong>Why it does not change Monday&rsquo;s decision.</strong> <b>The trend gate is shut on its own, on six distribution days with no follow-through day.</b> Even if breadth were recomputed and came out open, nothing new could be armed. <b>The page does not lean on the breadth verdict for anything.</b></p>
<p class="note"><strong>Friday was a narrow rally, and MarketSmith says so in as many words.</strong> <b>Private banks, autos and realty carried it. Midcaps were flat, smallcaps fell about 0.4%, and decliners outnumbered advancers about 1.4 to 1 across the market</b>, against 34 of 16 inside the Nifty 50. <b>The index rose on its largest names while most stocks fell.</b> That is exactly the pattern a breadth gate exists to refuse.</p>
<p class="note"><strong>Where the money has gone, measured over two horizons.</strong> Twenty sessions: <b>Healthcare +6.45%, IT +6.31%, PSU Bank +5.83%, Pharma +5.40%, FMCG +4.94%, Bank +4.93%</b>, against <b>Nifty 50 +2.46%</b>, with <b>Metal &minus;8.85%, Media &minus;6.87% and Energy &minus;1.84%</b> at the bottom. Five sessions: <b>IT +3.85%, Auto +2.67%, PSU Bank +2.63%</b>; <b>Media &minus;3.10%, Metal &minus;1.35%, Energy &minus;0.88%, Realty &minus;0.87%</b>. <b>Healthcare has overtaken IT at the top of the twenty-session list</b>, and Auto, near the bottom of it, led the board on Friday.</p>

<h3 class="sub" id="pre-rotation">What Friday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 11 December. <b>Ten closed higher and seven lower.</b></p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>11 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Auto &middot; Financial Services</b></td><td class="pass"><b>+1.64% &middot; +1.39%</b></td><td class="l"><b>the leaders</b>; MarketSmith&rsquo;s top single names were Tata Motors PV, Axis Bank and IndiGo</td></tr>
<tr><td class="l">Realty &middot; Bank</td><td class="pass">+1.13% &middot; +1.07%</td><td class="l">Realty still &minus;0.87% over five sessions</td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="pass"><b>+0.79%</b></td><td class="l"><b>25,921.80 on 34 advancing and 16 declining, volume &minus;0.58%</b></td></tr>
<tr><td class="l">PSU Bank &middot; Next 50 &middot; FMCG</td><td class="pass">+0.60% &middot; +0.27% &middot; +0.24%</td><td class="l">Next 50 still Under Pressure</td></tr>
<tr><td class="l">Midcap 150 &middot; Healthcare</td><td class="pass">+0.13% &middot; +0.07%</td><td class="l"><b>flat</b>, which is the point: the rally did not reach the middle of the market</td></tr>
<tr><td class="l">Consumer Durables &middot; Energy &middot; Pharma</td><td class="bad">&minus;0.05% &middot; &minus;0.09% &middot; &minus;0.11%</td><td class="l">Energy is still the one real disagreement with MarketSmith</td></tr>
<tr><td class="l">Smallcap 100 &middot; Media</td><td class="bad">&minus;0.40% &middot; &minus;0.40%</td><td class="l">Smallcap 100 still a Rally Attempt that has <b>never confirmed</b></td></tr>
<tr><td class="l"><b>Metal &middot; IT</b></td><td class="bad"><b>&minus;0.87% &middot; &minus;0.88%</b></td><td class="l">IT&rsquo;s second fall in two sessions, after its first distribution day on Thursday</td></tr>
<tr><td class="l">India VIX</td><td class="l">14.85, <b>+2.24%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>&#9888; Our sector board and MarketSmith&rsquo;s still disagree in the same three places.</strong> <b>Media: we read Downtrend with six distribution days; they read Uptrend Under Pressure. Metal: we read Rally Attempt with eight, day 11; they read Under Pressure. Energy: we read Under Pressure with four; they read Confirmed Uptrend.</b> <b>On Media and Metal the two boards point the same way; Energy is the one real disagreement.</b></p>
<p class="note"><strong>The cleanest sector trends.</strong> <b>IT carries one distribution day. Pharma and Healthcare still carry none.</b> MarketSmith&rsquo;s strongest industry groups over five days were <b>Internet&ndash;Content +9.50%, Computer&ndash;Tech Services +9.30% and Medical&ndash;Ethical Drugs +5.83%</b>.</p>

<h3 class="sub" id="pre-distribution">An up day that the strict count does not reward</h3>
<p class="note"><strong>A 0.78% rise on lighter volume is not a follow-through day on any reading.</strong> <b>Our board needs a follow-through day before the DOWNTREND reading can lift; Friday&rsquo;s volume was 0.58% under Thursday&rsquo;s, and Thursday itself was a light session.</b> <b>MarketSmith&rsquo;s count stays at one; ours stays at six.</b> <b>Their own text puts the index 1.02% above its 21-day average, 6.97% above its 50-day and 1.71% below its 52-week high</b>, which is better than Thursday&rsquo;s 0.37% on every measure. <b>The index is fine. Participation is not.</b></p>
<p class="note"><strong>The heaviest single-name moves, from their list.</strong> <b>Tata Motors PV +3.35%, Axis Bank +3.05%, IndiGo +2.75%, Bajaj Auto +2.20%, M&amp;M +2.17%</b>, against <b>Dr Reddy&rsquo;s &minus;3.47%, Infosys &minus;1.95%, Adani Enterprises &minus;1.48%, HCL Tech &minus;1.31%, ONGC &minus;0.95%</b>.</p>

<h3 class="sub" id="pre-gates">&#9888; Both gates shut &mdash; no new entries on Monday</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>50.05%</b> above their 20-day average, against a five-session mean of <b>52.29%</b> &mdash; <b>2.24 points below it</b>. &#9888; identical to Thursday&rsquo;s figure; possibly stale</td><td class="l bad"><span>SHUT</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>Our computed board reads DOWNTREND: six distribution days counted, no follow-through day since.</b> <b>MarketSmith reads CONFIRMED UPTREND with one, and warns of a downgrade</b></td><td class="l bad"><span>SHUT</span></td></tr>
</tbody></table></div>
<p class="note"><strong>Both gates have to be open before anything new is armed, and on Monday morning neither is. That is the whole decision.</strong> <b>The resting triggers already at the broker are not affected.</b> They are live orders, armed while the gates were open, and cancelling resting entries quietly is its own standing prohibition. <b>Protection does not pause with entries</b>: trailing, exits and reconciliation run as normal.</p>
<p class="note"><strong>The four broad indices, unchanged in status.</strong> <b>Nifty 50 Confirmed Uptrend, two distribution days. Midcap 150 and Next 50 Under Pressure, three each. NIFTY Smallcap 100 a Rally Attempt, six distribution days.</b> Three of the four broad boards are something other than a confirmed uptrend.</p>

<h3 class="sub" id="pre-entries">What Friday did at the broker, and what rests into Monday</h3>
<p class="sub">Read from the brokers after the close, not from our own records. <b>One resting entry fired on Friday in all three trading accounts.</b> It was armed while the gates were open.</p>
<div class="scroll"><table><thead><tr><th class="l">account</th><th>names held</th><th>up / down</th><th>open P&amp;L</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>main</b></td><td>24</td><td class="pass">14 / 10</td><td class="pass"><b>+&#8377;2,20,415</b></td><td class="l">entry refused for funds, parked cash sold, bought at a marketable limit at about 14:47</td></tr>
<tr><td class="l">second</td><td>21</td><td class="pass">13 / 8</td><td class="pass">+&#8377;24,790</td><td class="l">entry refused for funds, parked cash sold, bought at about 14:47</td></tr>
<tr><td class="l">third</td><td>24</td><td class="pass">15 / 9</td><td class="pass">+&#8377;47,873</td><td class="l">entry refused for funds, parked cash sold, bought at about 14:48</td></tr>
<tr><td class="l">fourth</td><td>0</td><td class="l">&mdash;</td><td class="l">&mdash;</td><td class="l"><b>holds only parked cash, which settles on Monday</b></td></tr>
</tbody></table></div>
<p class="note"><strong>The entry filled late, because the automatic rescue priced its buy below the market.</strong> <b>In every trading account the entry order was refused for want of cash. The rescue sold parking units as designed, then placed its buy at a limit below the live price, where it sat unfilled.</b> <b>It was cancelled and replaced by a buy at a marketable limit, which filled at &#8377;1,573.68, &#8377;1,574.87 and &#8377;1,573.67.</b> <b>It closed at &#8377;1,565.40, below all three fills.</b></p>
<p class="note"><strong>&#9888; In the main account the rescue fired twice.</strong> <b>The hand-placed replacement was itself refused for funds while the rescue&rsquo;s own order still held the margin, and the rescue treated that refusal as a new one: it sold a second block of parking units and placed a second buy.</b> <b>That second buy was cancelled before it filled, and the parking units were bought back at 15:04.</b> No position was doubled. <b>In the second account, a further small block of parking units was sold by hand after the rescue had already sold enough.</b> Both are recorded as faults below.</p>
<p class="note"><strong>The fourth account&rsquo;s entry is still waiting.</strong> <b>It was refused for funds on Thursday.</b> The account&rsquo;s cash had been placed in its parking fund that same day, and units bought on a given day cannot be sold until they settle, so it could not be rescued on Friday. <b>It is retried on Monday only if the price is still within the chase limit</b>; past that, the setup is gone and it is skipped, not chased.</p>
<p class="note"><strong>What rests into Monday.</strong> <b>Five entries still rest in the main account, armed before the gates shut.</b> <b>The main account holds almost no free cash, so any of them that fires will be refused for funds and rescued from the parking fund</b>, one at a time, first fill first. <b>None of them is cancelled to make room</b>, and none is added to.</p>
<p class="note"><strong>&#9888; The account breaks that remain, said out loud.</strong> <b>One name is missing from the second and third accounts. Two more are missing from the second account only. One name is held in the third account only.</b> <b>Friday&rsquo;s entry is held in all three trading accounts</b>, so it adds no break. <b>The fourth account holds nothing of ours.</b></p>
<p class="note"><strong>The other accounts hold shares that are not ours, and they are left alone.</strong> <b>They are the account holders&rsquo; own, they are not named here, and nothing about them is reconciled, adjusted or acted on.</b> Since Friday they are declared in the book as such, so reconciliation subtracts them instead of reporting them.</p>
<p class="note"><strong>One holding closed Friday below its structural stop level</strong> but above the stop actually resting at the broker, which sits a fixed margin under that level. <b>Nothing has been moved.</b> A stop rests where it was rested; it is not widened, and a close below the structural level does not on its own trigger anything.</p>

<h3 class="sub" id="pre-scan">What Friday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>All six scanners were run from Friday&rsquo;s close.</strong> <b>The daily scan produced 53 actionable names from 1,126 symbols scanned. The weekly scan produced none from 686. Both fund scans produced none, from 21 and 22. The reversal scan produced none from 497 candidates out of 814.</b> <b>Four of the six found nothing.</b> <b>Across the whole board, 79 names clear seven or more of the conditions and 2,654 rows carry a derived stop.</b></p>
<p class="note"><strong>&#9888; Read the actionable count on this page as 53, not the 106 in the masthead above.</strong> <b>Two of the six scanners again returned the identical names in the identical order.</b> The masthead adds both runs. <b>Nothing has been changed in the scanner.</b></p>
<p class="note"><strong>&#9888; Names already held appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>None of them is to be bought</b>, and with both gates shut none of the rest is either. <b>The book is the authority; the scanner is a list of names, not a list of instructions.</b></p>
<p class="note"><strong>Where the scan and MarketSmith agree, reached separately.</strong> <b>INDOMIM, in their model portfolio, is on Friday&rsquo;s pass list again.</b> <b>No name on their buy watchlist passed.</b> We do not buy from their lists in any case.</p>
<p class="note"><strong>What actually moved.</strong> <b>84 names moved 3% or more on Friday</b>, in either direction. Of the fifteen that ran hardest, three closed 20% or more above their own 20-day average, too extended to enter on any reading.</p>
<p class="note"><strong>&#9888; The earnings diary has not been re-read for Monday.</strong> That check is run per name at the point of entry, and with both gates shut there is no new entry to run it for. It is flagged so that its absence is not mistaken for an all-clear.</p>
<p class="note"><strong>Institutional flows.</strong> <b>Thursday: FIIs net bought +&#8377;4,986 crore and DIIs +&#8377;3,944 crore.</b> <b>Friday&rsquo;s figures had not been published when this page was built</b>; MarketSmith names foreign buying as one reason for the turnaround. <b>The FII five-session total to Thursday is &minus;&#8377;1,605 crore.</b> Over thirty sessions, <b>foreigners net bought +&#8377;1,32,759 crore against domestic institutions&rsquo; &minus;&#8377;37,216 crore</b>. <b>Flows gate nothing here.</b></p>

<h3 class="sub" id="pre-faults">&#9888; What is broken in the machinery behind this page</h3>
<ol class="note">
<li><strong>&#9888; The automatic funds rescue priced its buy below the market</strong>, so in all three trading accounts the entry sat unfilled for hours after the parking units were sold. <b>A parking sale that does not end in the stock bought is a failure.</b> It was finished by hand. Not yet fixed in code.</li>
<li><strong>&#9888; The rescue reacts to any refused buy, including a hand-placed one.</strong> <b>In the main account that produced a second parking sale and a second buy order</b>, cancelled before it filled. Not yet fixed in code; until it is, every hand retry is checked for a duplicate within a minute.</li>
<li><strong>&#9888; Friday&rsquo;s breadth row equals Thursday&rsquo;s to the hundredth.</strong> Possibly stale, as the 9 December row was. Set out at the top of this page.</li>
<li><strong>&#9888; The generated IPO board below says no mainboard issue is open or upcoming. That is wrong, for the eighth consecutive session.</strong> <b>The board defaults to empty when its source refuses.</b> The hand-written IPO review on this page sets out what is actually open.</li>
<li><strong>&#9888; One scanner is a duplicate of another, so the masthead count above is exactly double.</strong> <b>Read it as 53, not 106.</b> Not fixed.</li>
<li><strong>&#9888; A stop row for a name no longer held still sits in the main account&rsquo;s stop records.</strong> It protects nothing and is a leftover from an earlier exit. Recorded, not deleted.</li>
<li><strong>&#9888; The two trend readings on this page still do not agree, and both are printed.</strong> <b>The gate reads DOWNTREND on six distribution days; the broad-index table reads the Nifty 50 as Confirmed Uptrend on two.</b> <b>For the purpose of arming anything, the gate decides, and it is shut.</b></li>
<li><strong>The hand-written sections of this page are the ones that were read by eye, and that is not the same as the ones that are right.</strong> <b>&#9888; On any measured figure</b> &mdash; breadth, the gate verdicts, distribution days, prices, quantities and stops &mdash; <b>the generated number wins outright.</b></li>
</ol>

<h3>MarketSmith, 11 December &mdash; read in full</h3>
<p><strong>Market Pulse: CONFIRMED UPTREND, one distribution day, still with a downgrade warning.</strong> This is their weekly Big Picture, sent at 16:30 on Friday. <b>The Nasdaq fell more than 3% overnight and the Nifty gapped down to open at 25,590.35</b>, made its low at 25,549.90, then turned on lower crude and foreign buying to reach 25,953.90 and <b>close up 0.78% at 25,921.80</b>, near the high. <b>34 of the fifty advanced and 16 declined, on volume down 0.58%.</b> <b>It sits 1.02% above its 21-day average, 6.97% above its 50-day and 1.71% below its 52-week high.</b> They date the uptrend from 15 October.</p>
<p class="note"><strong>Their reading of the breadth.</strong> <b>Private banks, autos and realty led; IT, metal and media lagged. Midcaps were flat, smallcaps about &minus;0.4%, and decliners led advancers about 1.4 to 1.</b> They call it a narrow rally. Their sector figures: <b>Auto +1.68%, Realty +1.37%, Financial Services +1.30%, Bank +1.01%, FMCG +0.32%, Pharma +0.01%; IT &minus;1.03%, Metal &minus;0.86%, Media &minus;0.28%, Consumer Durables &minus;0.09%, Energy &minus;0.05%.</b></p>
<p class="note"><strong>Their sector board.</strong> <b>Metal and Media are Uptrend Under Pressure; every other sector index reads Confirmed Uptrend.</b> Their strongest industry groups over five days: <b>Internet&ndash;Content +9.50%, Computer&ndash;Tech Services +9.30%, Medical&ndash;Ethical Drugs +5.83%, Education +5.72%, Retail&ndash;Internet +5.68%.</b></p>
<p class="note"><strong>Their rank-improvement lists again include several of our holdings.</strong> <b>That is corroboration of names we already hold, not a reason to add to any of them.</b></p>
<p class="note"><strong>Their model portfolio rose 1.58% on the week, and they removed two names.</strong> <b>PTC Industries and Karur Vysya Bank came out; Karur Vysya was bought at &#8377;362 and removed at &#8377;323 after it broke its 100-day average.</b> The week&rsquo;s best inside their book: <b>CORONA +13.61%, COFORGE +6.93%, NAVINFLUOR +6.61%, TITAN +5.18%</b>; the worst: <b>TIPSMUSIC &minus;5.83%, WELCORP &minus;5.67%, IGIL &minus;5.11%, TRENT &minus;3.85%</b>.</p>
<p class="note"><strong>Their buy watchlist, unchanged.</strong> <b>Rossell Techsys, Marine Electricals, Quality Power Electrical Equipments, Inox India, Jyoti CNC Automation, Ramkrishna Forgings, BHEL, BSE, Aegis Vopak Terminals and Fine Organic Industries.</b> <b>Rossell Techsys is held in all three trading accounts.</b> None of the others cleared Friday&rsquo;s own scan.</p>
<p class="note"><strong>Their stock news, briefly.</strong> <b>Reliance agreed a &#8377;16,371 crore settlement over the KG basin. RailTel won a &#8377;525 crore Navy order. Tata Motors raises commercial-vehicle prices by up to 2% from 1 January. Patel Engineering is lowest bidder on &#8377;4,534 crore of Bhutan packages and rose 11%. BHEL won an order worth &#8377;2,000&ndash;2,500 crore. Granules received a tentative US FDA approval.</b></p>
<p class="note"><strong>Their 11 December pre-open mail, for the overnight tape it described.</strong> <b>GIFT Nifty at 25,673, down 0.18%</b>, after the Nasdaq fall. The session opened lower still, and recovered.</p>
"""


PREMARKET_2026_12_15 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Tuesday 15 December, written off Monday&rsquo;s close. <strong>The Nifty 50 rose 0.04% to 25,931.50, after opening at 25,989.15, trading between 26,046.40 and 25,798.10, and giving back its early gain.</strong> <b>Twenty of the fifty advanced and thirty declined, on volume 20.12% lighter.</b> <b>Eight of the seventeen indices on our board closed higher.</b> <b>Realty rose 1.46%, Healthcare 1.37% and Pharma 1.32%. PSU Bank fell 2.59%, IT 0.74% and FMCG 0.71%.</b> <b>India VIX rose 0.83% to 14.97.</b> MarketSmith&rsquo;s pre-open mail had GIFT Nifty pointing to a higher start on softer crude; the open came, and did not hold.</p>
<p class="sub"><strong>&#9888; Both gates are still shut, for the fourth session running.</strong> <b>Breadth reads 48.78% of the scanned universe above its own 20-day average, against a five-session mean of 51.35%. That is 2.57 points under, and lower than Friday.</b> <b>Our computed trend board still reads DOWNTREND: five distribution days and no follow-through day.</b> MarketSmith still reads Confirmed Uptrend with one distribution day, and still warns of a downgrade to Under Pressure. <b>Nothing new is to be armed off Monday&rsquo;s scan</b>, including every one of the 55 names in the setup tables below. <b>MarketSmith&rsquo;s pre-open mail for Tuesday arrives between 08:39 and 09:03 and is not in this page</b>; their Monday evening mail is read in full at the foot. <b>Nothing on this page may be read as an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; A flat index over a falling market</h3>
<p class="note"><strong>The index finished level; most stocks did not.</strong> <b>Inside the Nifty 50, thirty names fell and twenty rose. Across the market, MarketSmith counts decliners ahead of advancers by about 1.5 to 1, with midcaps and smallcaps slightly lower.</b> <b>Breadth across our whole universe fell from 50.05% to 48.78%</b>, the first move in that row for two sessions, which also answers Friday&rsquo;s question about a stale figure: it is moving again. <b>The index held on its pharma and healthcare names while the broad market slipped.</b> That is the same narrow pattern as Friday, on lighter volume.</p>
<p class="note"><strong>Why it does not change Tuesday&rsquo;s decision.</strong> <b>Both gates are shut on their own readings.</b> A follow-through day needs a strong rise on heavier volume, and Monday was neither. <b>The page does not lean on either verdict being close to opening.</b></p>
<p class="note"><strong>Where the money has gone, measured over two horizons.</strong> Twenty sessions: <b>Healthcare +8.32%, Pharma +7.32%, IT +6.28%, Bank +5.50%, Realty +4.24%, FMCG +4.20%</b>, against <b>Nifty 50 +3.13%</b>, with <b>Metal &minus;7.68%, Media &minus;5.98%, Energy &minus;1.98% and Consumer Durables &minus;0.74%</b> at the bottom. Five sessions: <b>Realty +2.71%, Auto +1.98%, Healthcare +1.02%, Pharma +0.94%</b>; <b>Media &minus;2.53%, Metal &minus;2.51%, FMCG &minus;1.66%, IT &minus;1.47%, Energy &minus;1.27%, PSU Bank &minus;1.10%</b>. <b>Healthcare and Pharma now lead on both horizons.</b> IT, third over twenty sessions, is falling over five.</p>

<h3 class="sub" id="pre-rotation">What Monday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 14 December. <b>Eight closed higher and nine lower.</b></p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>14 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Realty &middot; Healthcare &middot; Pharma</b></td><td class="pass"><b>+1.46% &middot; +1.37% &middot; +1.32%</b></td><td class="l"><b>the leaders</b>; MarketSmith ties pharma&rsquo;s day to Sun Pharma completing its Organon acquisition early</td></tr>
<tr><td class="l">Media &middot; Metal &middot; Financial Services</td><td class="pass">+0.76% &middot; +0.30% &middot; +0.20%</td><td class="l">Media and Metal still the two weakest over twenty sessions</td></tr>
<tr><td class="l"><b>Nifty 50 &middot; Midcap 150</b></td><td class="pass"><b>+0.04% &middot; +0.04%</b></td><td class="l"><b>25,931.50 on 20 advancing and 30 declining, volume &minus;20.12%</b></td></tr>
<tr><td class="l">Smallcap 100 &middot; Auto &middot; Energy</td><td class="bad">&minus;0.05% &middot; &minus;0.09% &middot; &minus;0.12%</td><td class="l">Smallcap 100 still a Rally Attempt that has <b>never confirmed</b></td></tr>
<tr><td class="l">Consumer Durables &middot; Bank &middot; Next 50</td><td class="bad">&minus;0.19% &middot; &minus;0.25% &middot; &minus;0.33%</td><td class="l">Next 50 still Under Pressure</td></tr>
<tr><td class="l">FMCG &middot; IT</td><td class="bad">&minus;0.71% &middot; &minus;0.74%</td><td class="l">IT&rsquo;s third fall in three sessions</td></tr>
<tr><td class="l"><b>PSU Bank</b></td><td class="bad"><b>&minus;2.59%</b></td><td class="l"><b>the day&rsquo;s worst</b>; MarketSmith ties it to a Supreme Court ruling on bank pensions</td></tr>
<tr><td class="l">India VIX</td><td class="l">14.97, <b>+0.83%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>&#9888; Our sector board and MarketSmith&rsquo;s still disagree in the same three places.</strong> <b>Media: we read Downtrend with seven distribution days; they read Uptrend Under Pressure. Metal: we read Rally Attempt with seven, day 12; they read Under Pressure. Energy: we read Under Pressure; they read Confirmed Uptrend.</b> <b>On Media and Metal the two boards point the same way; Energy is the one real disagreement.</b></p>
<p class="note"><strong>The cleanest sector trends.</strong> <b>Pharma and Healthcare still carry no distribution days. IT carries one.</b> MarketSmith&rsquo;s strongest industry groups over five days are unchanged from Friday: <b>Internet&ndash;Content, Computer&ndash;Tech Services and Medical&ndash;Ethical Drugs</b> at the top.</p>

<h3 class="sub" id="pre-distribution">A flat day on light volume counts for nothing either way</h3>
<p class="note"><strong>A 0.04% rise on volume a fifth lighter is neither a distribution day nor a follow-through day.</strong> <b>Our count reads five, against six on Friday.</b> <b>MarketSmith&rsquo;s count stays at one.</b> <b>Their own text puts the index 0.76% above its 21-day average, 6.73% above its 50-day and 1.86% below its 52-week high</b>, a little weaker on every measure than Friday. <b>The index is holding. Participation is still not.</b></p>
<p class="note"><strong>The heaviest single-name moves, from their list.</strong> <b>Sun Pharma +3.11%, Hindalco +2.03%, HDFC Life +1.85%, Bajaj Auto +1.44%, Bajaj Finserv +1.31%</b>, against <b>Trent &minus;1.92%, ITC &minus;1.65%, Infosys &minus;1.55%, Tata Motors PV &minus;1.52%, TCS and SBI &minus;1.42% each</b>.</p>

<h3 class="sub" id="pre-gates">&#9888; Both gates shut &mdash; no new entries on Tuesday</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>48.78%</b> above their 20-day average, against a five-session mean of <b>51.35%</b> &mdash; <b>2.57 points below it</b></td><td class="l bad"><span>SHUT</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>Our computed board reads DOWNTREND: five distribution days counted, no follow-through day since.</b> <b>MarketSmith reads CONFIRMED UPTREND with one, and warns of a downgrade</b></td><td class="l bad"><span>SHUT</span></td></tr>
</tbody></table></div>
<p class="note"><strong>Both gates have to be open before anything new is armed, and on Tuesday morning neither is. That is the whole decision.</strong> <b>The resting triggers already at the broker are not affected.</b> They are live orders, and cancelling resting entries quietly is its own standing prohibition. <b>Protection does not pause with entries</b>: trailing, exits and reconciliation run as normal.</p>
<p class="note"><strong>The four broad indices, unchanged in status.</strong> <b>Nifty 50 Confirmed Uptrend, two distribution days. Midcap 150 and Next 50 Under Pressure, three each. NIFTY Smallcap 100 a Rally Attempt, five distribution days.</b> Three of the four broad boards are something other than a confirmed uptrend.</p>

<h3 class="sub" id="pre-entries">What Monday did at the broker, and what rests into Tuesday</h3>
<p class="sub">Read from the brokers after the close, not from our own records. <b>Three resting entries fired at Monday&rsquo;s open in all four accounts, and one close-based exit sold at the open in the three that held it.</b></p>
<div class="scroll"><table><thead><tr><th class="l">account</th><th>names held</th><th>up / down</th><th>open P&amp;L</th><th>parking fund P&amp;L</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>main</b></td><td>26</td><td class="pass">15 / 11</td><td class="pass"><b>+&#8377;2,74,827</b></td><td class="pass">+&#8377;1,916</td><td class="l">three entries refused for funds, parking units sold, all three bought by 09:25; one exit at the open</td></tr>
<tr><td class="l">second</td><td>23</td><td class="pass">14 / 9</td><td class="pass">+&#8377;30,187</td><td class="pass">+&#8377;1,132</td><td class="l">the same three, bought by 09:25; one exit at the open</td></tr>
<tr><td class="l">third</td><td>26</td><td class="pass">15 / 10</td><td class="pass">about +&#8377;63,000</td><td class="pass">+&#8377;80</td><td class="l">two bought by 09:25; the third refused twice and bought at 09:43; one exit at the open</td></tr>
<tr><td class="l">fourth</td><td>4</td><td class="bad">1 / 3</td><td class="bad">&minus;&#8377;1,022</td><td class="pass">+&#8377;42</td><td class="l"><b>all three entries filled at the open with no refusal</b>; Thursday&rsquo;s refused entry bought at 09:29</td></tr>
</tbody></table></div>
<p class="note"><strong>The parking fund&rsquo;s own P&amp;L is shown beside the positions, not inside them.</strong> <b>It is the broker&rsquo;s open figure on the units still parked at the close: +&#8377;1,916, +&#8377;1,132, +&#8377;80 and +&#8377;42</b>, the last two small because most of those units were bought on Monday. <b>The open P&amp;L column excludes it</b>, and also excludes the shares the account holders own themselves.</p>
<p class="note"><strong>The three entries were armed while the gates were open</strong>, and they fired at the open as resting orders do. <b>All three closed below their fills in most accounts on Monday</b>, by small amounts: between a fraction of a percent and about 1%. <b>Every fill was adopted, reconciled and given its stop at the broker the same morning.</b></p>
<p class="note"><strong>&#9888; The automatic rescue again priced two of its buys below the market.</strong> <b>In the three accounts that were short of cash, the rescue sold parking units and placed its replacement buys for two of the three names at limits under the live price.</b> <b>They were cancelled within minutes and replaced at marketable limits, which filled by 09:25.</b> <b>It also sent several separate parking sales per account rather than one sized to the whole shortfall.</b> Both are faults, listed below.</p>
<p class="note"><strong>The exit.</strong> <b>One holding closed Friday below its close-based stop and was sold at Monday&rsquo;s open in the main, second and third accounts</b>, as the rule says. The fourth account never held it.</p>
<p class="note"><strong>The fourth account&rsquo;s waiting entry was taken.</strong> <b>It was bought at 09:29 at &#8377;1,384.30, inside the chase limit, sized to the account&rsquo;s own risk from the fill, and its stop rested at the broker.</b> It closed at &#8377;1,372.60.</p>
<p class="note"><strong>Idle cash was parked at 15:21 in all four accounts</strong>, leaving about &#8377;1,000 in each for charges. <b>Five entries still rest into Tuesday: four in all four accounts and one more, newly armed in the fourth account and older in the other three.</b> <b>Any of them that fires will be refused for funds and rescued from the parking fund</b>, one at a time, first fill first. <b>None of them is cancelled to make room</b>, and none is added to.</p>
<p class="note"><strong>&#9888; The account breaks that remain, said out loud.</strong> <b>One name is missing from the second and third accounts. Two more are missing from the second account only. One name is held in the third account only.</b> <b>The fourth account holds only Monday&rsquo;s four names</b>, and none of the older book; that is by design, since it joined after those positions were opened. <b>Monday&rsquo;s three entries are held in all four accounts</b>, so they add no break.</p>
<p class="note"><strong>The other accounts hold shares that are not ours, and they are left alone.</strong> <b>They are the account holders&rsquo; own, they are not named here, and nothing about them is reconciled, adjusted or acted on.</b> <b>&#9888; One of those declared holdings was sold by its owner on Monday</b>, so the declaration in the book is now out of date. It is reported, not edited.</p>

<h3 class="sub" id="pre-scan">What Monday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>All six scanners were run from Monday&rsquo;s close.</strong> <b>The daily scan produced 55 actionable names. The weekly scan produced none from 1,133 symbols, with four at seven or more conditions. Both fund scans produced none, from 23 each. The reversal scan produced none from 826.</b> <b>Four of the six found nothing.</b> <b>Across the whole board, 82 names clear seven or more of the conditions and 2,564 rows carry a derived stop.</b></p>
<p class="note"><strong>&#9888; Read the actionable count on this page as 55, not the 110 in the masthead above.</strong> <b>Two of the six scanners again returned the identical names in the identical order.</b> The masthead adds both runs. <b>Nothing has been changed in the scanner.</b></p>
<p class="note"><strong>&#9888; Names already held, and names already resting as entries, appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>Two of the names resting into Tuesday are on Monday&rsquo;s pass list.</b> <b>None of the table is to be bought</b>, and with both gates shut none of the rest is either. <b>The book is the authority; the scanner is a list of names, not a list of instructions.</b></p>
<p class="note"><strong>Where the scan and MarketSmith agree, reached separately.</strong> <b>INDOMIM, in their model portfolio, is on Monday&rsquo;s pass list again. Two names on their buy watchlist, Marine Electricals and Fine Organic, passed as well.</b> We do not buy from their lists in any case.</p>
<p class="note"><strong>What actually moved.</strong> <b>73 names moved 3% or more</b>, in either direction. <b>371 names sit within 10% of their 52-week high, and 63 made a new one.</b></p>
<p class="note"><strong>&#9888; The earnings diary has not been re-read for Tuesday.</strong> That check is run per name at the point of entry, and with both gates shut there is no new entry to run it for. It is flagged so that its absence is not mistaken for an all-clear.</p>
<p class="note"><strong>Institutional flows.</strong> <b>Friday: FIIs net sold &minus;&#8377;444 crore and DIIs net bought +&#8377;1,272 crore.</b> <b>Monday&rsquo;s figures had not been published when this page was built.</b> <b>The FII five-session total to Friday is &minus;&#8377;1,593 crore.</b> Over thirty sessions, <b>foreigners net bought +&#8377;1,31,443 crore against domestic institutions&rsquo; &minus;&#8377;36,587 crore</b>. <b>Flows gate nothing here.</b></p>

<h3 class="sub" id="pre-faults">&#9888; What is broken in the machinery behind this page</h3>
<ol class="note">
<li><strong>&#9888; The automatic funds rescue priced its buy below the market again</strong>, for two of Monday&rsquo;s three names in the three accounts it ran in. <b>A parking sale that does not end in the stock bought is a failure.</b> <b>It also split each rescue into several parking sales.</b> It was finished by hand within minutes. Not yet fixed in code.</li>
<li><strong>&#9888; Three open trades in the book carry no stop record.</strong> <b>83 trades are open, 45 with a moved stop, and three with none recorded.</b> The broker&rsquo;s own resting stops are what protect a position; this is a gap in our record, not proof the position is naked. To be reconciled.</li>
<li><strong>&#9888; One account&rsquo;s declared list of the holder&rsquo;s own shares is out of date</strong>, because the holder sold one of them on Monday. Reported, not edited.</li>
<li><strong>&#9888; The generated IPO board below says no mainboard issue is open or upcoming. That is wrong, for the ninth consecutive session.</strong> <b>The board defaults to empty when its source refuses.</b> The hand-written IPO review on this page sets out what is actually open.</li>
<li><strong>&#9888; The generated pre-open line quotes Friday&rsquo;s close as 25,981.80.</strong> <b>Friday&rsquo;s close was 25,921.80</b>, so the gap it prints is overstated. The figure is published as generated and flagged here.</li>
<li><strong>&#9888; One scanner is a duplicate of another, so the masthead count above is exactly double.</strong> <b>Read it as 55, not 110.</b> Not fixed.</li>
<li><strong>&#9888; The two trend readings on this page still do not agree, and both are printed.</strong> <b>The gate reads DOWNTREND on five distribution days; the broad-index table reads the Nifty 50 as Confirmed Uptrend on two.</b> <b>For the purpose of arming anything, the gate decides, and it is shut.</b></li>
<li><strong>The hand-written sections of this page are the ones that were read by eye, and that is not the same as the ones that are right.</strong> <b>&#9888; On any measured figure</b> &mdash; breadth, the gate verdicts, distribution days, prices, quantities and stops &mdash; <b>the generated number wins outright.</b></li>
</ol>

<h3>MarketSmith, 14 December &mdash; read in full</h3>
<p><strong>Market Pulse: CONFIRMED UPTREND, one distribution day, still with a downgrade warning.</strong> Their evening mail, sent at 16:59 on Monday, calls it a session in which the Nifty held its ground through a rout in PSU banks. <b>The index opened higher, gave up its early gain in a volatile session and closed up 0.04% at 25,931.50.</b> <b>Advancers and decliners inside the fifty were 20 and 30, on volume down 20.12%.</b> <b>It sits 0.76% above its 21-day average, 6.73% above its 50-day and 1.86% below its 52-week high.</b></p>
<p class="note"><strong>Their reading of the breadth.</strong> <b>Pharma and healthcare led, on Sun Pharma completing its Organon acquisition ahead of schedule. PSU banks fell about 3% on a Supreme Court pension ruling. IT, FMCG and two-wheelers lagged. Decliners outnumbered advancers about 1.5 to 1, and midcaps and smallcaps closed slightly lower.</b> Their sector figures: <b>Realty +1.46%, Healthcare +1.37%, Pharma +1.32%, Media +0.76%, Private Bank +0.33%, Metal +0.30%, Financial Services +0.20%; PSU Bank &minus;2.59%, IT &minus;0.74%, FMCG &minus;0.71%, Oil &amp; Gas &minus;0.38%, Bank &minus;0.25%, Consumer Durables &minus;0.19%, Energy &minus;0.12%, Auto &minus;0.09%, PSE &minus;0.08%.</b></p>
<p class="note"><strong>Their sector board.</strong> <b>Metal and Media are Uptrend Under Pressure; every other sector index reads Confirmed Uptrend.</b> Their strongest industry groups over five days are the same as Friday&rsquo;s: <b>Internet&ndash;Content, Computer&ndash;Tech Services, Medical&ndash;Ethical Drugs, Education and Retail&ndash;Internet.</b></p>
<p class="note"><strong>Their rank-improvement lists again include several of our holdings.</strong> <b>That is corroboration of names we already hold, not a reason to add to any of them.</b></p>
<p class="note"><strong>Their model portfolio ended the day flat, and they added one name in the morning.</strong> <b>Vijaya Diagnostic Centre was added at &#8377;1,600</b>, a breakout from a nine-week cup with a pivot at &#8377;1,594 and a buy range of &#8377;1,593&ndash;1,673, in their long-term ideas. <b>It is their position, not ours, and it is not on our list.</b> The day&rsquo;s best inside their book: <b>TIPSMUSIC +3.32%, NAVINFLUOR +2.81%, VIJAYA +2.02%</b>; the worst: <b>IGIL &minus;2.56%, TVSMOTOR &minus;2.01%, TRENT and WELCORP &minus;1.89% each</b>.</p>
<p class="note"><strong>Their buy watchlist, unchanged.</strong> <b>Rossell Techsys, Marine Electricals, Quality Power Electrical Equipments, Inox India, Jyoti CNC Automation, Ramkrishna Forgings, BHEL, BSE, Aegis Vopak Terminals and Fine Organic Industries.</b> <b>BSE rests as an entry in all four accounts.</b></p>
<p class="note"><strong>Their stock news, briefly.</strong> <b>United Breweries received plant-variety rights. KPI Green plans a &#8377;5,000 crore battery plant. Pace Digitek won a &#8377;1,073.74 crore letter of award from Coal India. GMR Airports saw a block deal of 19.28 crore shares worth &#8377;1,793.6 crore.</b></p>
<p class="note"><strong>Their 14 December pre-open mail, for the tape it described.</strong> <b>GIFT Nifty at 26,160, up 0.69%</b>, on softer crude. The session opened higher, and the gain did not hold.</p>
"""


PREMARKET_2026_12_16 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Wednesday 16 December, written off Tuesday&rsquo;s close. <strong>The Nifty 50 fell 0.12% to 25,900.60, after a gap-up open at 26,017.20 on the India&ndash;US trade news, a high of 26,050.20 and a low of 25,815.25.</strong> <b>Twenty-three of the fifty advanced and twenty-seven declined, on volume 13.45% heavier.</b> <b>Five of the seventeen indices on our board closed higher.</b> <b>Pharma rose 1.22%, Healthcare 1.01% and Auto 0.81%. Media fell 1.17%, Energy 0.84% and Realty 0.63%.</b> <b>India VIX fell 4.83% to 14.25.</b> For the second day running the open was the high point and was given back.</p>
<p class="sub"><strong>&#9888; Both gates are still shut, for the fifth session running.</strong> <b>Breadth reads 47.52% of the scanned universe above its own 20-day average, against a five-session mean of 50.93%. That is 3.41 points under, and lower again than Monday.</b> <b>Our computed trend board still reads DOWNTREND: five distribution days and no follow-through day.</b> MarketSmith still reads Confirmed Uptrend with one distribution day, and still warns of a downgrade. <b>Nothing new is to be armed off Tuesday&rsquo;s scan</b>, including every one of the 54 names in the setup tables below. <b>MarketSmith&rsquo;s pre-open mail for Wednesday arrives between 08:39 and 09:03 and is not in this page</b>; their Tuesday evening mail is read in full at the foot. <b>Nothing on this page may be read as an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; A small fall on heavier volume</h3>
<p class="note"><strong>The index lost only 0.12%, but it did so on volume 13% heavier than Monday&rsquo;s.</strong> <b>That is the shape a distribution day takes, and whether a given count records it depends on the size of the fall each method requires.</b> <b>MarketSmith&rsquo;s count stays at one</b>; ours already reads five. <b>Their text puts the index 0.68% above its 21-day average, 6.28% above its 50-day and 1.79% below its 52-week high</b>, a little weaker than Monday on the first two measures.</p>
<p class="note"><strong>Participation kept slipping.</strong> <b>Inside the Nifty 50, 58% of members close above their own 20-day average, against 90% thirty sessions ago.</b> Forty of the fifty still close above their 50-day. <b>Across the market MarketSmith counts decliners slightly ahead, about 1.1 to 1</b>, with midcaps flat and smallcaps 0.05% lower. <b>Breadth across our whole universe fell from 48.78% to 47.52%.</b> The index is holding up on fewer and fewer names.</p>
<p class="note"><strong>Why it does not change Wednesday&rsquo;s decision.</strong> <b>Both gates are shut on their own readings.</b> A follow-through day needs a strong rise on heavier volume; Tuesday had the volume and fell. <b>The page does not lean on either verdict being close to opening.</b></p>

<h3 class="sub" id="pre-rotation">What Tuesday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 15 December. <b>Five closed higher and twelve lower.</b></p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>15 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Pharma &middot; Healthcare</b></td><td class="pass"><b>+1.22% &middot; +1.01%</b></td><td class="l"><b>the leaders, again</b>; Sun Pharma the best Nifty name at +2.59%</td></tr>
<tr><td class="l">Auto &middot; Consumer Durables</td><td class="pass">+0.81% &middot; +0.46%</td><td class="l">Eicher Motors +1.59% among the Nifty leaders</td></tr>
<tr><td class="l"><b>Midcap 150</b></td><td class="pass"><b>+0.01%</b></td><td class="l">flat; still Under Pressure</td></tr>
<tr><td class="l">Next 50 &middot; PSU Bank &middot; Smallcap 100</td><td class="bad">&minus;0.02% &middot; &minus;0.03% &middot; &minus;0.05%</td><td class="l">Smallcap 100 still a Rally Attempt that has <b>never confirmed</b></td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="bad"><b>&minus;0.12%</b></td><td class="l"><b>25,900.60 on 23 advancing and 27 declining, volume +13.45%</b></td></tr>
<tr><td class="l">IT &middot; Metal</td><td class="bad">&minus;0.21% &middot; &minus;0.31%</td><td class="l">Infosys the worst Nifty name at &minus;2.11%</td></tr>
<tr><td class="l">Financial Services &middot; FMCG &middot; Bank</td><td class="bad">&minus;0.41% &middot; &minus;0.46% &middot; &minus;0.48%</td><td class="l">Kotak Bank &minus;1.19% among the laggards</td></tr>
<tr><td class="l">Realty &middot; Energy</td><td class="bad">&minus;0.63% &middot; &minus;0.84%</td><td class="l">Realty gave back part of Monday&rsquo;s lead; <b>MarketSmith moved Energy to Under Pressure</b></td></tr>
<tr><td class="l"><b>Media</b></td><td class="bad"><b>&minus;1.17%</b></td><td class="l"><b>the day&rsquo;s worst</b></td></tr>
<tr><td class="l">India VIX</td><td class="l">14.25, <b>&minus;4.83%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>Our sector board and MarketSmith&rsquo;s now agree on Energy.</strong> <b>MarketSmith moved Energy from Confirmed Uptrend to Uptrend Under Pressure on Tuesday</b>, closing the one real disagreement of the last few sessions. <b>They now list Metal, Media and Energy as under pressure, and the other eight sectors they track as confirmed uptrends.</b></p>
<p class="note"><strong>The cleanest sector trends.</strong> <b>Pharma and Healthcare led again and still carry the fewest distribution days on our board.</b> MarketSmith&rsquo;s strongest industry groups over five days: <b>Security &amp; Safety +6.03%, Education +5.51%, Internet&ndash;Content +5.33% and Retail&ndash;Internet +5.32%</b>. Among the groups climbing their rankings are <b>ethical drugs, internet retail, specialty financial services and real estate</b>.</p>

<h3 class="sub" id="pre-gates">&#9888; Both gates shut &mdash; no new entries on Wednesday</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>47.52%</b> above their 20-day average, against a five-session mean of <b>50.93%</b> &mdash; <b>3.41 points below it</b></td><td class="l bad"><span>SHUT</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>Our computed board reads DOWNTREND: five distribution days counted, no follow-through day since.</b> <b>MarketSmith reads CONFIRMED UPTREND with one, and warns of a downgrade</b></td><td class="l bad"><span>SHUT</span></td></tr>
</tbody></table></div>
<p class="note"><strong>Both gates have to be open before anything new is armed, and on Wednesday morning neither is. That is the whole decision.</strong> <b>The resting triggers already at the broker are not affected.</b> They are live orders, and cancelling resting entries quietly is its own standing prohibition. <b>Protection does not pause with entries</b>: trailing, exits and reconciliation run as normal.</p>
<p class="note"><strong>The four broad indices.</strong> <b>Nifty 50 Confirmed Uptrend, two distribution days. Next 50 Confirmed Uptrend, four. Midcap 150 Under Pressure. NIFTY Smallcap 100 a Rally Attempt.</b> Two of the four broad boards are something other than a confirmed uptrend.</p>

<h3 class="sub" id="pre-entries">What Tuesday did at the broker, and what rests into Wednesday</h3>
<p class="sub">Read from the brokers during and after the session, not from our own records. <b>Four resting entries fired on Tuesday: two at the open, one before midday and one in the afternoon.</b> <b>By the close all four were held in all four accounts, each with its stop resting at the broker.</b></p>
<p class="note"><strong>The two entries at the open.</strong> <b>Both were refused for funds in three accounts.</b> The automatic rescue sold parking units and <b>again placed its replacement buys below the live price</b>; they were cancelled and replaced at marketable limits, and filled by about 09:25 in the main and second accounts. <b>The third account could fund only one of the two at the open</b>; the owner approved selling its unsettled parking units, and <b>the second name was bought there at 09:50 in a smaller size</b>, all the cash allowed. <b>The fourth account could not sell its parking units at all until the account holder completed a depository authorisation</b>; once that cleared after 13:00, <b>both names were bought there at about 13:25.</b></p>
<p class="note"><strong>The entry before midday</strong> filled at its trigger in the main account. <b>It was refused for funds in the other three.</b> The second account was rescued and bought at a marketable limit. <b>The third account had no parking units left; its owner added fresh capital at 11:44</b>, and the name was bought there just before 12:00. The fourth account bought it at about 13:25 with the other two.</p>
<p class="note"><strong>The afternoon entry</strong> fired at 14:36. <b>It filled at the trigger in the second and third accounts, and was refused for funds in the main and fourth.</b> <b>The rescue once more priced its replacement buys below the market</b>; both were cancelled and bought at marketable limits within minutes.</p>
<p class="note"><strong>&#9888; Every fill arrived without a stop at the broker</strong>, as fills always do here. <b>Every one was adopted, reconciled and given its stop the same tick.</b> <b>&#9888; The rescue&rsquo;s below-the-market pricing showed up at every refusal on Tuesday, three times in all.</b> It is the same fault listed on Monday, and it is still open.</p>
<p class="note"><strong>One exit and one partial sale.</strong> <b>A holding that closed Monday below its close-based stop was sold at Tuesday&rsquo;s open in the three accounts that held it</b>, as the rule says; in the main account the exit order sat at a limit above the market and was replaced. <b>The owner also sold half of one strong holding at about 10:08 in the three accounts that held it</b>, a discretionary decision, with the stop re-rested for the remaining half.</p>
<p class="note"><strong>Capital.</strong> <b>The third account&rsquo;s owner added capital on Tuesday, and its base and the fourth account&rsquo;s base were raised to match what the brokers hold.</b> Risk per trade in both follows from the same percentage as the main account; nothing else about sizing changed.</p>
<p class="note"><strong>Idle cash was parked at about 15:15 in all four accounts</strong>, leaving a small amount in each for charges. <b>The remaining resting entries carry into Wednesday.</b> <b>Any of them that fires will be refused for funds and rescued from the parking fund</b>, one at a time, first fill first. <b>None of them is cancelled to make room</b>, and none is added to.</p>
<p class="note"><strong>&#9888; The account breaks that remain, said out loud.</strong> <b>The fourth account now holds every name bought since it joined, but none of the older book</b>; that is by design. <b>It also lacks a few entries that were resting before it joined</b>, which are not added to it without the owner. <b>In the third account one of Tuesday&rsquo;s names is held in a smaller size</b>, for want of cash at the open.</p>
<p class="note"><strong>The other accounts hold shares that are not ours, and they are left alone</strong>, with one change. <b>On Tuesday the owner moved two of the third account&rsquo;s own holdings under management.</b> <b>&#9888; One of them already trades below its derived stop, so the broker refused a stop at that level; a far wider placeholder rests while the owner decides whether to sell it or hold it.</b> That decision is his and is not taken on this page.</p>
<p class="note"><strong>&#9888; Our record of the parking fund disagrees with the brokers in all four accounts.</strong> <b>Each difference is exactly Tuesday&rsquo;s rescue sales and parks, which were placed but not written to the book.</b> No position is naked and no stop is missing. <b>The book will be corrected before any parking sale is sized from it</b>; until then, sales are sized from the broker&rsquo;s figure.</p>

<h3 class="sub" id="pre-scan">What Tuesday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>All six scanners were run from Tuesday&rsquo;s close.</strong> <b>The daily scan produced 54 actionable names from 697. The weekly scan produced none from 670. Both fund scans produced none, from 22 each. The reversal scan produced none from 450.</b> <b>Four of the six found nothing.</b></p>
<p class="note"><strong>&#9888; Read the actionable count on this page as 54, not the 108 in the masthead above.</strong> <b>Two of the six scanners again returned the same count from the same symbols.</b> The masthead adds both runs. <b>Nothing has been changed in the scanner.</b></p>
<p class="note"><strong>&#9888; Names already held, and names already resting as entries, appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>None of the table is to be bought</b>, and with both gates shut none of the rest is either. <b>The book is the authority; the scanner is a list of names, not a list of instructions.</b></p>
<p class="note"><strong>&#9888; The earnings diary has not been re-read for Wednesday.</strong> That check is run per name at the point of entry, and with both gates shut there is no new entry to run it for. It is flagged so that its absence is not mistaken for an all-clear.</p>

<h3 class="sub" id="pre-ms">MarketSmith, Tuesday 15 December &mdash; read in full</h3>
<p class="note"><strong>&ldquo;D-Street gives up early gains; Nifty slips below 26,000 as trade-deal optimism meets global AI jitters.&rdquo;</strong> <b>Status unchanged: Confirmed Uptrend, one distribution day, with the downgrade warning kept.</b> The market opened higher on the India&ndash;US interim trade deal, then <b>retail inflation, weak global cues and profit-taking</b> pulled it into the red.</p>
<p class="note"><strong>Leaders and laggards in the Nifty 50.</strong> <b>Sun Pharma +2.59%, SBI Life +2.20%, Larsen &amp; Toubro +2.05%, Eicher Motors +1.59%, Apollo Hospitals +1.45%</b>, against <b>Infosys &minus;2.11%, Power Grid &minus;1.77%, BSE &minus;1.43%, Adani Ports &minus;1.32%, Kotak Bank &minus;1.19%</b>.</p>
<p class="note"><strong>Their sector read.</strong> <b>Metal, Media and Energy are in an uptrend under pressure, Energy newly so.</b> Bank, Pharma, Financial Services, FMCG, Realty, Auto, Consumer Durables and IT are in confirmed uptrends.</p>
<p class="note"><strong>Their buy watchlist is unchanged:</strong> Rossell Techsys, Marine Electricals, Quality Power, Inox India, Jyoti CNC, Ramkrishna Forgings, BHEL, BSE, Aegis Vopak and Fine Organic. <b>Their model portfolio rose 0.54% with no changes</b>; Shriram Pistons +8.14% the best of it, Radico Khaitan &minus;4.45% the worst. We do not buy from their lists in any case.</p>
<p class="note"><strong>Company news they carried.</strong> Hexaware&rsquo;s deal with du Tech; Embassy REIT&rsquo;s Waldorf Astoria in Bengaluru for 2027; a &#8377;121 crore railway order for GPT Infra; a $50 million cybersecurity deal for L&amp;T Technology Services; TVS Motor&rsquo;s investment in RCB; a &#8377;244 crore ash-handling order for Refex; 170 MW commissioned by Waaree at Neemuch; and Firstsource&rsquo;s tie-up with MoEngage. <b>Their insight piece, &ldquo;Don&rsquo;t marry the listing, date the base&rdquo;, uses this week&rsquo;s two large listings as its examples.</b></p>
"""


PREMARKET_2026_12_17 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Thursday 17 December, written off Wednesday&rsquo;s close. <strong>The Nifty 50 fell 0.90% to 25,666.70, after opening at 25,791.15, reaching 25,880.40 and closing 29.70 points off its low of 25,637.00.</strong> <b>Thirteen of the fifty advanced and thirty-seven declined, on volume 1.92% lighter.</b> <b>Two of the seventeen indices on our board closed higher: FMCG +0.28% and Metal +0.06%.</b> <b>PSU Bank fell 3.75%, IT 2.71% and Bank 1.30%.</b> <b>India VIX rose 2.33% to 14.58.</b> For the third day running the index failed near 26,000, and this time it closed below its 21-day average.</p>
<p class="sub"><strong>&#9888; Both gates are still shut, for the sixth session running.</strong> <b>Breadth reads 46.33% of the scanned universe above its own 20-day average, against a five-session mean of 50.60%: 4.27 points under.</b> <b>&#9888; That reading is identical to the previous session&rsquo;s to two decimals, which is suspect and is being checked;</b> the gate is shut on either session&rsquo;s figure. <b>Our computed trend board still reads DOWNTREND: five distribution days and no follow-through day.</b> MarketSmith still reads Confirmed Uptrend with one distribution day, and now says plainly that a downgrade is possible if support breaks. <b>Nothing new is to be armed off Wednesday&rsquo;s scan.</b> <b>MarketSmith&rsquo;s pre-open mail for Thursday arrives between 08:39 and 09:03 and is not in this page</b>; their Wednesday evening mail is read in full at the foot. <b>Nothing on this page may be read as an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; Below the 21-day average for the first time in this run</h3>
<p class="note"><strong>MarketSmith puts the Nifty 0.35% below its 21-day average</strong>, against 0.68% above it on Tuesday. <b>It is still 5.21% above its 50-day and 2.73% below its 52-week high.</b> <b>They name support at Wednesday&rsquo;s low, 25,637, and resistance at 25,880&ndash;26,000</b>, the level the index has now been turned back from three sessions in a row.</p>
<p class="note"><strong>&#9888; The masthead line still shows the index above its 20-day average.</strong> <b>That figure was taken before Wednesday&rsquo;s session and has not been refreshed</b>; the closing read above is the one to use.</p>
<p class="note"><strong>Participation fell again.</strong> <b>Inside the Nifty 50, exactly half the members close above their own 20-day average, against 94% thirty sessions ago.</b> Thirty-nine of the fifty still close above their 50-day. <b>Volume was slightly lighter than Tuesday&rsquo;s</b>, so by the usual test Wednesday was a heavy fall but not a fresh distribution day; MarketSmith&rsquo;s count stays at one.</p>
<p class="note"><strong>Why it does not change Thursday&rsquo;s decision.</strong> <b>Both gates were already shut and the session made neither closer to opening.</b></p>

<h3 class="sub" id="pre-rotation">What Wednesday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 16 December. <b>Two closed higher and fifteen lower.</b></p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>16 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>FMCG &middot; Metal</b></td><td class="pass"><b>+0.28% &middot; +0.06%</b></td><td class="l"><b>the only two up</b>; Nestle +2.03%, Tata Steel +1.41%, JSW Steel +0.77% among the Nifty leaders</td></tr>
<tr><td class="l">Media &middot; Healthcare &middot; Realty</td><td class="bad">&minus;0.17% &middot; &minus;0.37% &middot; &minus;0.48%</td><td class="l"><b>Sun Pharma +2.04% and at a 52-week high</b>, Max Healthcare +0.92%</td></tr>
<tr><td class="l">Energy &middot; Pharma</td><td class="bad">&minus;0.49% &middot; &minus;0.61%</td><td class="l">Pharma still +9.41% over twenty sessions, the strongest on the board</td></tr>
<tr><td class="l"><b>Midcap 150</b> &middot; Consumer Durables</td><td class="bad"><b>&minus;0.73%</b> &middot; &minus;0.79%</td><td class="l">Midcap 150 still Under Pressure</td></tr>
<tr><td class="l">Next 50 &middot; Smallcap 100</td><td class="bad">&minus;0.84% &middot; &minus;0.84%</td><td class="l">Smallcap 100 still a Rally Attempt that has <b>never confirmed</b></td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="bad"><b>&minus;0.90%</b></td><td class="l"><b>25,666.70 on 13 advancing and 37 declining, volume &minus;1.92%</b></td></tr>
<tr><td class="l">Financial Services &middot; Auto &middot; Bank</td><td class="bad">&minus;1.01% &middot; &minus;1.27% &middot; &minus;1.30%</td><td class="l">ICICI Bank &minus;2.05%, Bajaj Auto &minus;2.63%</td></tr>
<tr><td class="l"><b>IT</b></td><td class="bad"><b>&minus;2.71%</b></td><td class="l">HCL Tech &minus;4.37%, Infosys &minus;3.12%, TCS &minus;2.58%; <b>&minus;6.24% over five sessions</b></td></tr>
<tr><td class="l"><b>PSU Bank</b></td><td class="bad"><b>&minus;3.75%</b></td><td class="l"><b>the day&rsquo;s worst</b>; SBI &minus;4.06%</td></tr>
<tr><td class="l">India VIX</td><td class="l">14.58, <b>+2.33%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>Our sector board and MarketSmith&rsquo;s still differ on Bank</strong>: <b>ours reads Under Pressure, theirs Confirmed Uptrend.</b> They list Metal, Media and Energy as under pressure and the other eight sectors as confirmed uptrends.</p>
<p class="note"><strong>The cleanest sector trends.</strong> <b>Pharma and Healthcare remain the leaders over twenty sessions</b>, even on a red day. MarketSmith&rsquo;s strongest industry groups over five days: <b>Internet&ndash;Content +6.47%, Education +5.75%, Retail&ndash;Internet +5.38%</b>. <b>Ethical drugs climbed to fourth from twenty-third in their group ranking</b>; generic and diversified medical groups, specialty retail and specialty financial services are also climbing.</p>

<h3 class="sub" id="pre-gates">&#9888; Both gates shut &mdash; no new entries on Thursday</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>46.33%</b> above their 20-day average, against a five-session mean of <b>50.60%</b> &mdash; <b>4.27 points below it</b>. &#9888; Identical to the previous session&rsquo;s row; under check</td><td class="l bad"><span>SHUT</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>Our computed board reads DOWNTREND: five distribution days counted, no follow-through day since.</b> <b>MarketSmith reads CONFIRMED UPTREND with one, and warns of a downgrade if support breaks</b></td><td class="l bad"><span>SHUT</span></td></tr>
</tbody></table></div>
<p class="note"><strong>Both gates have to be open before anything new is armed, and on Thursday morning neither is.</strong> <b>The resting triggers already at the broker are not affected</b>; cancelling resting entries quietly is its own standing prohibition. <b>Protection does not pause with entries</b>: trailing, exits and reconciliation run as normal.</p>
<p class="note"><strong>The four broad indices.</strong> <b>Nifty 50 Confirmed Uptrend, two distribution days. Next 50 Confirmed Uptrend, four. Midcap 150 Under Pressure. NIFTY Smallcap 100 a Rally Attempt.</b></p>

<h3 class="sub" id="pre-entries">What Wednesday did at the broker, and what rests into Thursday</h3>
<p class="sub">Read from the brokers during and after the session, not from our own records.</p>
<p class="note"><strong>One resting entry fired at the open.</strong> <b>It filled at the trigger in the third account and was refused for funds in the other three.</b> <b>The automatic rescue funded and bought it at once in the main and second accounts</b>; this time the replacement buys filled rather than resting below the market. <b>The fourth account could not sell its parking units until the account holder completed a depository authorisation</b>, the same block as Tuesday; once that cleared at about 10:50, the rescue bought it there too. <b>By mid-morning the name was held in all four accounts, each with its stop resting at the broker.</b></p>
<p class="note"><strong>One owner-directed exit.</strong> <b>One of the third account&rsquo;s own holdings, moved under management on Tuesday, was sold in full at the open at its owner&rsquo;s request</b>, at a gain. Its wide placeholder stop was withdrawn with it.</p>
<p class="note"><strong>&#9888; Risk per position re-checked against the budget.</strong> <b>The owner restated on Wednesday that no position may carry more open risk than the per-trade budget, measured from the actual fill to the stop.</b> <b>Earlier rescues had bought some names in a larger size than the budget allows.</b> <b>Ten small sales trimmed those positions back to the budget in the main and second accounts</b>, and the stops were re-rested for what remained. <b>Some of those lots sat on the other exchange and needed a code change before they could be sold</b>; that change went live mid-morning. The third and fourth accounts were already inside the budget.</p>
<p class="note"><strong>The parking fund&rsquo;s book was corrected.</strong> <b>Our record of parking units now matches the broker in all four accounts</b>, closing Tuesday&rsquo;s open item. <b>Idle cash was parked at about 15:15</b>; only the fourth account had any to park.</p>
<p class="note"><strong>A late reconciliation at 15:41 found every position with a live stop at the broker.</strong> <b>The remaining resting entries carry into Thursday.</b> Any of them that fires will be refused for funds and rescued from the parking fund, one at a time, first fill first. <b>None is cancelled to make room</b>, and none is added to.</p>
<p class="note"><strong>&#9888; The account breaks that remain, said out loud.</strong> <b>The fourth account holds every name bought since it joined, but none of the older book</b>, by design, and lacks a few entries that were resting before it joined. <b>In the third account one of Tuesday&rsquo;s names is still held in a smaller size.</b></p>

<h3 class="sub" id="pre-scan">What Wednesday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>All six scanners were run from Wednesday&rsquo;s close.</strong> <b>The daily scan produced 50 actionable names. The weekly scan produced none. Both fund scans produced none, from 23 each. The reversal scan produced none.</b> <b>Four of the six found nothing.</b></p>
<p class="note"><strong>&#9888; Read the actionable count on this page as 50, not the 100 in the masthead above.</strong> <b>Two of the six scanners again returned the same names.</b> The masthead adds both runs. <b>Nothing has been changed in the scanner.</b></p>
<p class="note"><strong>&#9888; Names already held, and names already resting as entries, appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>None of the table is to be bought</b>, and with both gates shut none of the rest is either.</p>
<p class="note"><strong>&#9888; The report counts three open trades with no stop recorded.</strong> <b>The 15:41 broker reconciliation found every held position with a live stop</b>, so these are expected to be parking-fund rows, which carry no stop by design; they are being checked by name.</p>
<p class="note"><strong>&#9888; The earnings diary has not been re-read for Thursday.</strong> With both gates shut there is no new entry to run it for. It is flagged so that its absence is not mistaken for an all-clear.</p>

<h3 class="sub" id="pre-ms">MarketSmith, Wednesday 16 December &mdash; read in full</h3>
<p class="note"><strong>&ldquo;Trade deal cheer fades as inflation, banks and technology drag Nifty below key support.&rdquo;</strong> <b>Status unchanged: Confirmed Uptrend, one distribution day; a downgrade to Uptrend Under Pressure is possible if distribution days rise or support breaks.</b> The follow-through day that started this uptrend was on 15 October. <b>They blame fading trade-deal hopes, retail inflation above the central bank&rsquo;s band, a technology sell-off on Wall Street, fears of a US rate rise and the repeated failures near 26,000.</b></p>
<p class="note"><strong>Leaders and laggards in the Nifty 50.</strong> <b>Sun Pharma +2.04%, Nestle +2.03%, Tata Steel +1.41%, Max Healthcare +0.92%, JSW Steel +0.77%</b>, against <b>HCL Tech &minus;4.37%, SBI &minus;4.06%, Infosys &minus;3.12%, Bajaj Auto &minus;2.63%, TCS &minus;2.58%, Reliance &minus;2.44%</b>.</p>
<p class="note"><strong>Their sector read.</strong> Fourteen of sixteen sectors fell. <b>Metal, Media and Energy are in an uptrend under pressure</b>; Bank, Pharma, Financial Services, FMCG, Realty, Auto, Consumer Durables and IT are in confirmed uptrends.</p>
<p class="note"><strong>Their buy watchlist is unchanged:</strong> Rossell Techsys, Marine Electricals, Quality Power, Inox India, Jyoti CNC, Ramkrishna Forgings, BHEL, BSE, Aegis Vopak and Fine Organic. <b>Their model portfolio fell 1.14%</b>; Corona Remedies +1.00% the best of it, IGIL &minus;4.02% the worst. <b>They added Torrent Pharma during the session.</b> We do not buy from their lists in any case.</p>
<p class="note"><strong>Company news they carried.</strong> A &#8377;111.52 crore nuclear-power order for RPP Infra; Hindalco&rsquo;s memorandum with Rio Tinto; Tata Motors&rsquo; &#8377;4,000 crore Sanand plan; an Inox Air Products contract with SAIL; Midwest Energy&rsquo;s &#8377;2,500 crore rare-earth magnet plan; a &#8377;260 crore battery-storage order for Pace Digitek; and Ajax Engineering&rsquo;s &#8377;913 crore purchase of Veerya Attachments. <b>Their insight piece, &ldquo;Don&rsquo;t marry the listing, date the base&rdquo;, compares this week&rsquo;s two large issues.</b></p>
"""


PREMARKET_2026_12_18 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Friday 18 December, written off Thursday&rsquo;s close. <strong>The Nifty 50 slipped 0.03% to 25,660.25, after opening lower at 25,596.20 and falling to 25,455.90, then closing 204.35 points off that low and 19.40 under its high of 25,679.65.</strong> <b>Nineteen of the fifty advanced, thirty declined and one was unchanged, on volume 0.37% lighter.</b> <b>Ten of the seventeen indices on our board closed higher, led by Pharma +1.37%; IT fell 2.10%.</b> <b>India VIX fell 2.85% to 14.16.</b> The index held Wednesday&rsquo;s low on an intraday basis only after breaking it, and closed still below its 21-day average.</p>
<p class="sub"><strong>&#9888; Breadth is still shut, for the seventh session running.</strong> <b>40.20% of the scanned universe closes above its own 20-day average, against a five-session mean of 48.99%: 8.79 points under, the widest gap of this run.</b> <b>Our computed trend board for the Nifty now reads Confirmed Uptrend</b>, so the trend half is open; <b>one gate shut is enough to keep every new entry off.</b> MarketSmith still reads Confirmed Uptrend with one distribution day. <b>Nothing new is to be armed off Thursday&rsquo;s scan.</b> <b>MarketSmith&rsquo;s pre-open mail for Friday arrives between 08:39 and 09:03 and is not in this page</b>; their Thursday evening mail is read in full at the foot. <b>Nothing on this page may be read as an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; The masthead and the trend board, read together</h3>
<p class="note"><strong>The masthead shows MarketSmith&rsquo;s status as UNKNOWN.</strong> <b>That is our reader failing to parse Thursday&rsquo;s pre-open mail, not MarketSmith changing its view</b>: their evening mail, read below, still says Confirmed Uptrend with one distribution day.</p>
<p class="note"><strong>Our own trend board moved from DOWNTREND on Wednesday&rsquo;s page to Confirmed Uptrend on this one.</strong> <b>The session itself did not earn that</b>: a flat close on lighter volume is neither a follow-through nor a fresh distribution day. <b>The change comes from the index series being rebuilt from the exchange archive</b>, which now counts two distribution days and dates the last follow-through to 25 November. It is being checked; with breadth shut it changes nothing on Friday.</p>
<p class="note"><strong>Participation narrowed again.</strong> <b>Inside the Nifty 50, 40% of the members close above their own 20-day average, against 98% thirty sessions ago.</b> Thirty-eight of the fifty still close above their 50-day. <b>MarketSmith puts the index 0.36% below its 21-day, 4.99% above its 50-day and 2.76% under its 52-week high.</b> They name Thursday&rsquo;s low, 25,455.90, as support and the day&rsquo;s high, then the 21-day, as resistance.</p>

<h3 class="sub" id="pre-rotation">What Thursday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 17 December. <b>Ten closed higher and seven lower.</b></p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>17 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Pharma &middot; Healthcare</b></td><td class="pass"><b>+1.37% &middot; +1.27%</b></td><td class="l"><b>the day&rsquo;s leaders</b>; Max Healthcare +1.85%, Dr Reddy&rsquo;s +1.76%</td></tr>
<tr><td class="l">Energy &middot; PSU Bank &middot; Bank</td><td class="pass">+0.78% &middot; +0.58% &middot; +0.52%</td><td class="l">ICICI Bank +1.60%; PSU Bank bounced after Wednesday&rsquo;s &minus;3.75%</td></tr>
<tr><td class="l">Media &middot; FMCG</td><td class="pass">+0.36% &middot; +0.35%</td><td class="l">ITC +1.91%, Trent +2.08%</td></tr>
<tr><td class="l">Midcap 150 &middot; Smallcap 100</td><td class="pass">+0.39% &middot; +0.92% <span class="l">(per MarketSmith)</span></td><td class="l"><b>the broader market outperformed the index</b></td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="bad"><b>&minus;0.03%</b></td><td class="l"><b>25,660.25 on 19 advancing and 30 declining, volume &minus;0.37%</b></td></tr>
<tr><td class="l">Consumer Durables &middot; Financial Services</td><td class="bad">&minus;0.05% &middot; &minus;0.06%</td><td class="l">Shriram Finance &minus;1.84%</td></tr>
<tr><td class="l">Realty &middot; Auto &middot; Metal</td><td class="bad">&minus;0.28% &middot; &minus;0.36% &middot; &minus;0.48%</td><td class="l">Bajaj Auto &minus;1.61%</td></tr>
<tr><td class="l"><b>IT</b></td><td class="bad"><b>&minus;2.10%</b></td><td class="l"><b>the day&rsquo;s worst for a second session</b>; Infosys &minus;2.89%, TCS &minus;2.62%, HCL Tech &minus;1.95%</td></tr>
<tr><td class="l">India VIX</td><td class="l">14.16, <b>&minus;2.85%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>The cleanest sector trends.</strong> <b>Pharma and Healthcare lead again, on the day and over twenty sessions.</b> MarketSmith&rsquo;s ethical-drugs group now ranks fifth, from twenty-third a quarter ago; generic drugs, medical products and the airline group are also climbing. <b>Their strongest groups over five days are unchanged: Internet&ndash;Content +6.47%, Education +5.75%, Retail&ndash;Internet +5.38%.</b></p>
<p class="note"><strong>Foreign money kept coming in.</strong> <b>The latest exchange figure, for Wednesday, shows foreign institutions net buyers of &#8377;1,984 crore and domestic institutions net sellers of &#8377;426 crore</b>; the five-session foreign sum is back to +&#8377;11,006 crore. Nothing here gates an entry.</p>

<h3 class="sub" id="pre-gates">&#9888; Breadth shut &mdash; no new entries on Friday</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>40.20%</b> above their 20-day average, against a five-session mean of <b>48.99%</b> &mdash; <b>8.79 points below it</b>. &#9888; The same figure as Wednesday&rsquo;s row, to two decimals; under check</td><td class="l bad"><span>SHUT</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>Our computed board reads Confirmed Uptrend</b>, two distribution days, last follow-through 25 November (see the note above). <b>MarketSmith reads Confirmed Uptrend with one</b></td><td class="l pass"><span>OPEN</span></td></tr>
</tbody></table></div>
<p class="note"><strong>Both gates have to be open before anything new is armed, and on Friday morning one is not.</strong> <b>The resting triggers already at the broker are not affected</b>; cancelling resting entries quietly is its own standing prohibition. <b>Protection does not pause with entries</b>: trailing, exits and reconciliation run as normal.</p>
<p class="note"><strong>The four broad indices.</strong> <b>Nifty 50 and Next 50 Confirmed Uptrend; Midcap 150 Confirmed Uptrend; NIFTY Smallcap 100 Under Pressure</b>, on our board.</p>

<h3 class="sub" id="pre-entries">What Thursday did at the broker, and what happens at Friday&rsquo;s open</h3>
<p class="sub">Read from the brokers during and after the session, not from our own records.</p>
<p class="note"><strong>No resting entry fired on Thursday, in any account.</strong> <b>Nothing was refused, nothing needed a rescue, and every position kept a live stop at the broker.</b> <b>There was no idle cash to park at 15:15</b> in any account.</p>
<p class="note"><strong>&#9888; One position closed below its structural stop on Thursday and is sold at Friday&rsquo;s open</strong> in the three accounts that hold it. <b>The protective order resting at the broker sits lower</b>, as a catastrophe line; the close-based exit is what takes it out. <b>The loss is larger than the per-trade budget</b> because Thursday&rsquo;s close fell well through the level rather than just under it. It will be checked by hand a few minutes after the open.</p>
<p class="note"><strong>&#9888; One exit that was due on Thursday morning did not happen.</strong> <b>A different position had closed below its stop on Wednesday, but the morning exit held it</b>, apparently because its stop had been raised that morning. <b>It recovered during Thursday and now trades above its stop</b>, so nothing is owed on it. The cause is being confirmed.</p>
<p class="note"><strong>Holdings owned by the account holder.</strong> <b>Two of the third account&rsquo;s own holdings are now marked in our record as held for the holder</b>, so they are no longer counted as our positions. <b>One of them closed below its placeholder stop on Wednesday and Thursday</b>; whether it is sold at the open is the holder&rsquo;s decision and has been put to them.</p>
<p class="note"><strong>&#9888; The account breaks that remain, said out loud.</strong> <b>The fourth account holds every name bought since it joined, but none of the older book</b>, by design. <b>In the third account one name is still held in a smaller size.</b> A buy of parking units placed by hand in the third account at 12:18 is being confirmed with its owner.</p>

<h3 class="sub" id="pre-scan">What Thursday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>All six scanners were re-run from Thursday&rsquo;s close.</strong> <b>The daily scan produced 47 actionable names from 1,158 scanned. The weekly scan, both fund scans and the reversal scan produced none.</b></p>
<p class="note"><strong>&#9888; Read the actionable count as 47, not the 95 in the masthead.</strong> <b>Two of the six scanners again returned largely the same names</b>, and the masthead adds both runs. <b>Nothing has been changed in the scanner.</b></p>
<p class="note"><strong>&#9888; Names already held, and names already resting as entries, appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>None of the table is to be bought</b>, and with breadth shut none of the rest is either.</p>
<p class="note"><strong>&#9888; The report counts three open trades with no stop recorded.</strong> <b>These are parking-fund rows, which carry no stop by design</b>; every held stock had a live stop at the broker at Thursday&rsquo;s reconciliation.</p>

<h3 class="sub" id="pre-ms">MarketSmith, Thursday 17 December &mdash; read in full</h3>
<p class="note"><strong>&ldquo;Nifty shrugs off early slide as banks and pharma counter IT selloff, ending nearly flat.&rdquo;</strong> <b>Status unchanged: Confirmed Uptrend, one distribution day; a downgrade to Uptrend Under Pressure is possible if distribution days rise or support breaks.</b> The follow-through day behind this uptrend was on 15 October. <b>They credit value buying near 25,450, optimism over the India&ndash;EU trade agreement, continued foreign buying and a rebound in global technology stocks</b>; a weak rupee, firm crude and global tightening worries capped it.</p>
<p class="note"><strong>Leaders and laggards in the Nifty 50.</strong> <b>Trent +2.08%, ITC +1.91%, Max Healthcare +1.85%, Dr Reddy&rsquo;s +1.76%, ICICI Bank +1.60%, Eternal and Coal India +1.33%</b>, against <b>Infosys &minus;2.89%, TCS &minus;2.62%, BSE &minus;2.11%, HCL Tech &minus;1.95%, Shriram Finance &minus;1.84%, Bajaj Auto &minus;1.61%, IndiGo &minus;1.55%</b>.</p>
<p class="note"><strong>Their sector read.</strong> Ten of sixteen sectors rose. <b>Metal, Media and Energy remain in an uptrend under pressure</b>; Bank, Pharma, Financial Services, FMCG, Realty, Auto, Consumer Durables and IT are in confirmed uptrends.</p>
<p class="note"><strong>Their buy watchlist is unchanged:</strong> Rossell Techsys, Marine Electricals, Quality Power, Inox India, Jyoti CNC, Ramkrishna Forgings, BHEL, BSE, Aegis Vopak and Fine Organic. <b>Their model portfolio rose 1.29%</b>, with Indo-MIM +6.61% and Ather +6.09% the best and Shriram Pistons &minus;2.95% the worst; <b>no changes were made.</b> We do not buy from their lists in any case.</p>
<p class="note"><strong>Company news they carried.</strong> Tata Motors&rsquo; passenger-vehicle arm raises prices by up to &#8377;35,000 from January; Jana Small Finance Bank receives &#8377;66.7 crore under credit-guarantee claims. <b>Their new insight piece decodes the India&ndash;EU trade deal clause by clause.</b></p>
"""

PREMARKET_2026_12_21 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Monday 21 December, written off Friday&rsquo;s close. <strong>The Nifty 50 rose 0.27% to 25,728.55, snapping a three-session losing streak: it opened at 25,709.60, fell to 25,543.30 on crude near $90 and rate rises from the Bank of Japan and the ECB, then recovered to a high of 25,819.60 and closed in the upper half of the range.</strong> <b>Thirty-two of the fifty advanced and eighteen declined, on volume 56.34% heavier than Thursday.</b> <b>Fourteen of the seventeen indices on our board closed higher, led by PSU Bank +3.13%; Realty fell 1.83%.</b> <b>India VIX fell 5.44% to 13.39.</b> The index still closes just under its 20-day average.</p>
<p class="sub"><strong>&#9888; Breadth is still shut, for the eighth session running.</strong> <b>41.79% of the scanned universe closes above its own 20-day average, against a five-session mean of 46.63%: 4.84 points under, the narrowest gap of this run.</b> <b>Our trend board for the Nifty reads Confirmed Uptrend</b>, so the trend half is open; <b>one gate shut is enough to keep every new entry off.</b> <b>Our board also puts the Nifty 0.49% under its 20-day average.</b> MarketSmith still reads Confirmed Uptrend with one distribution day. <b>Nothing new is to be armed off Friday&rsquo;s scan.</b> <b>MarketSmith&rsquo;s pre-open mail for Monday arrives between 08:39 and 09:03 and is not in this page</b>; their Friday evening mail is read in full at the foot. <b>Nothing on this page may be read as an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; The masthead and the trend board, read together</h3>
<p class="note"><strong>The masthead again shows MarketSmith&rsquo;s status as UNKNOWN.</strong> <b>That is our reader failing to parse the pre-open mail, not MarketSmith changing its view</b>: their Friday evening mail, read below, says Confirmed Uptrend with one distribution day.</p>
<p class="note"><strong>Our board counts two distribution days to MarketSmith&rsquo;s one</strong>, and dates the last follow-through to 25 November where MarketSmith dates theirs to 15 October. <b>Friday was an up day on heavier volume, so it adds no distribution day to either count.</b></p>
<p class="note"><strong>Participation inside the index is still narrow.</strong> <b>44% of the Nifty 50 members close above their own 20-day average, up from 40% on Thursday but against 98% thirty sessions ago.</b> Thirty-seven of the fifty close above their 50-day. <b>Three members closed at their highs: Apollo Hospitals, Cipla and Sun Pharma.</b> <b>MarketSmith puts the index 0.20% below its 21-day, 4.79% above its 50-day and 2.44% under its 52-week high.</b></p>

<h3 class="sub" id="pre-rotation">What Friday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 18 December. <b>Fourteen closed higher and three lower.</b></p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>18 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>PSU Bank</b></td><td class="pass"><b>+3.13%</b></td><td class="l"><b>the day&rsquo;s leader</b>; State Bank +2.70%, on a reported bill to raise the foreign-holding limit in state-owned banks</td></tr>
<tr><td class="l"><b>Pharma &middot; Healthcare &middot; IT</b></td><td class="pass"><b>+1.48% &middot; +1.43% &middot; +1.35%</b></td><td class="l">Sun Pharma +4.62%, Cipla +4.54%, Tech Mahindra +3.15%; <b>IT reversed two sessions of selling</b></td></tr>
<tr><td class="l">Smallcap 100 &middot; Midcap 150</td><td class="pass">+0.83% &middot; +0.60%</td><td class="l"><b>the broader market again beat the index</b></td></tr>
<tr><td class="l">Financial Services &middot; Bank</td><td class="pass">+0.54% &middot; +0.52%</td><td class="l">BSE +9.21%; ICICI Bank &minus;1.40%, Axis Bank &minus;1.70%</td></tr>
<tr><td class="l">FMCG &middot; Consumer Durables &middot; Metal</td><td class="pass">+0.45% &middot; +0.41% &middot; +0.41%</td><td class="l"></td></tr>
<tr><td class="l">Next 50 &middot; Energy</td><td class="pass">+0.35% &middot; +0.31%</td><td class="l"></td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="pass"><b>+0.27%</b></td><td class="l"><b>25,728.55 on 32 advancing and 18 declining, volume +56.34%</b></td></tr>
<tr><td class="l">Auto &middot; Media</td><td class="bad">&minus;0.14% &middot; &minus;0.46%</td><td class="l">IndiGo &minus;2.24%, Bharti Airtel &minus;1.75%</td></tr>
<tr><td class="l"><b>Realty</b></td><td class="bad"><b>&minus;1.83%</b></td><td class="l"><b>the day&rsquo;s worst</b></td></tr>
<tr><td class="l">India VIX</td><td class="l">13.39, <b>&minus;5.44%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>The cleanest sector trends.</strong> <b>Pharma and Healthcare lead on the day and over twenty sessions, for a third session running.</b> MarketSmith&rsquo;s ethical-drugs group now ranks third, from twenty-third a quarter ago; generic drugs, medical products, diversified medical and computer services are all climbing. <b>They count breadth across the whole market at roughly 1 advance to 1.1 declines</b>, which they call selective rather than broad buying.</p>
<p class="note"><strong>Foreign money kept coming in.</strong> <b>The latest exchange figure, for Thursday, shows foreign institutions net buyers of &#8377;1,473 crore and domestic institutions net buyers of &#8377;1,350 crore</b>; the five-session foreign sum is +&#8377;9,066 crore. Nothing here gates an entry.</p>

<h3 class="sub" id="pre-gates">&#9888; Breadth shut &mdash; no new entries on Monday</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">verdict</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>41.79%</b> above their 20-day average, against a five-session mean of <b>46.63%</b> &mdash; <b>4.84 points below it</b>, the gap narrowing from 8.79 on Thursday&rsquo;s page</td><td class="l bad"><span>SHUT</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>Our computed board reads Confirmed Uptrend</b>, two distribution days, last follow-through 25 November. <b>MarketSmith reads Confirmed Uptrend with one</b></td><td class="l pass"><span>OPEN</span></td></tr>
<tr><td class="l"><b>The Nifty against its 20-day average</b></td><td class="l"><b>0.49% under it</b> on our board; MarketSmith puts it 0.20% under its 21-day</td><td class="l bad"><span>UNDER</span></td></tr>
</tbody></table></div>
<p class="note"><strong>Both gates have to be open before anything new is armed, and on Monday morning one is not.</strong> <b>The resting triggers already at the broker are not affected</b>; cancelling resting entries quietly is its own standing prohibition. <b>Protection does not pause with entries</b>: trailing, exits and reconciliation run as normal.</p>
<p class="note"><strong>The four broad indices.</strong> <b>Nifty 50 and Next 50 Confirmed Uptrend; Midcap 150 Confirmed Uptrend; NIFTY Smallcap 100 Under Pressure</b>, on our board.</p>

<h3 class="sub" id="pre-entries">What Friday did at the broker, and what happens at Monday&rsquo;s open</h3>
<p class="sub">Read from the brokers during and after the session, not from our own records.</p>
<p class="note"><strong>The position that closed below its structural stop on Thursday was sold at Friday&rsquo;s open</strong> in the three accounts that held it, by the close-based exit. <b>The loss was larger than the per-trade budget</b> because Thursday&rsquo;s close had fallen well through the level.</p>
<p class="note"><strong>&#9888; Two names were bought on Friday on the owner&rsquo;s explicit instruction, with breadth still shut.</strong> <b>Both were leaders closing at all-time highs above their 10- and 20-day averages</b>, and both are now held in all four accounts, each with a live stop at the broker. <b>Two accounts were full in the morning and took them at 15:21 with new capital the owner added that day.</b> <b>In one account an automatic cash rescue raced a manual buy and over-filled one of them; the excess was sold back the same afternoon</b> so that the position&rsquo;s risk sits inside its budget.</p>
<p class="note"><strong>New resting entries were placed on Friday, on the owner&rsquo;s instruction</strong>, in two of the four accounts. <b>They rest as triggers and fire only if the price reaches them</b>; they were not placed in the other two accounts and that break is being said out loud.</p>
<p class="note"><strong>New capital.</strong> <b>Fresh funds were added to two accounts on Friday and parked in the parking fund at 15:16</b>; each account&rsquo;s sizing base was raised to match. <b>Idle cash in every account was parked at 15:16.</b></p>
<p class="note"><strong>&#9888; Holdings owned by the account holder.</strong> <b>One of the third account&rsquo;s own holdings, held for the holder and not counted as ours, closed below its placeholder stop; its exit order was refused by the exchange on a price-step error and it is still held.</b> Whether it is sold is the holder&rsquo;s decision and has been put to them.</p>
<p class="note"><strong>&#9888; Known record faults, said out loud.</strong> <b>The parking-fund quantity in our record differs from the broker&rsquo;s in all four accounts</b>, because rescue sales are not yet deducted from the record; the broker&rsquo;s figure is the one used. <b>The automatic evening page build is still failing</b>; this page was built by hand.</p>

<h3 class="sub" id="pre-scan">What Friday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>All six scanners were re-run from Friday&rsquo;s close.</strong> <b>The daily scan produced 48 actionable names. The weekly scan produced one. Both fund scans and the reversal scan produced none.</b></p>
<p class="note"><strong>&#9888; Read the actionable count as 49, not the 97 in the masthead.</strong> <b>Two of the six scanners again returned the same names</b>, and the masthead adds both runs. <b>Nothing has been changed in the scanner.</b></p>
<p class="note"><strong>&#9888; Names already held, and names already resting as entries, appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>None of the table is to be bought</b>, and with breadth shut none of the rest is either.</p>
<p class="note"><strong>&#9888; The report counts three open trades with no stop recorded.</strong> <b>These are parking-fund rows, which carry no stop by design</b>; every held stock had a live stop at the broker at Friday&rsquo;s reconciliation.</p>

<h3 class="sub" id="pre-ms">MarketSmith, Friday 18 December &mdash; read in full</h3>
<p class="note"><strong>&ldquo;Comeback on D-Street: Nifty recovers from crude-led opening drop to close at 25,729.&rdquo;</strong> <b>Status unchanged: Confirmed Uptrend, one distribution day; a downgrade to Uptrend Under Pressure is possible if distribution days rise or the Nifty breaks key support.</b> The follow-through day behind this uptrend was on 15 October. <b>They put the Nifty up about 0.56% and the Sensex about 0.41% on their own measure; the exchange close is +0.27%.</b> Brent near $90 and rate rises from the Bank of Japan and the ECB weighed on the open; PSU banks, pharma, oil and gas and IT lifted it. <b>Midcaps rose about 0.4% and smallcaps about 0.7%.</b></p>
<p class="note"><strong>Leaders and laggards in the Nifty 50.</strong> <b>BSE +9.21%, Sun Pharma +4.62%, Cipla +4.54%, Tech Mahindra +3.15%, State Bank +2.70%</b>, against <b>IndiGo &minus;2.24%, Bharti Airtel &minus;1.75%, Axis Bank &minus;1.70%, ICICI Bank &minus;1.40%, HDFC Life &minus;1.21%</b>.</p>
<p class="note"><strong>Their sector read.</strong> <b>Metal, Media and Energy remain in an uptrend under pressure</b>; Bank, Pharma, Financial Services, FMCG, Realty, Auto, Consumer Durables and IT are in confirmed uptrends. <b>Groups climbing fastest over the quarter</b> include ethical drugs (third, from twenty-third), specialty retail, internet retail, dairy, generic drugs, medical products, lodging, specialty financial services and computer services.</p>
<p class="note"><strong>Their buy watchlist changed:</strong> Aditya Infotech, Shivalik Bimetal, Rossell Techsys, Sedemac Mechatronics, Paras Defence, Aegis Logistics, Centum Electronics, Astra Microwave, Data Patterns, BHEL and Global Health. We do not buy from their lists in any case.</p>
<p class="note"><strong>Their model portfolio rose 0.90% on the week.</strong> <b>They added Vijaya Diagnostic and Torrent Pharma and removed Radico Khaitan</b>, which is not held here. Indo-MIM +11.78% and Ather +8.81% were the best; Titan &minus;3.10% and TVS Motor &minus;2.90% the worst.</p>
<p class="note"><strong>Company news they carried.</strong> PVR Inox partners M3M for eleven premium screens in Noida and Gurugram; Juniper Hotels approves a QIP of up to &#8377;250 crore; Embassy Office Parks REIT approves a demerger of seven entities; Capacite Infraprojects wins a &#8377;981 crore CPWD order; Belrise Industries agrees a &#8377;899 crore Spanish acquisition; Lupin sells its Brazilian arm for $40 million. <b>Net direct-tax collection is up 12.16% year on year at &#8377;19.01 lakh crore.</b></p>
"""

PREMARKET_2026_12_22 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Tuesday 22 December, written off Monday&rsquo;s close. <strong>The Nifty 50 fell 0.65% to 25,562.55, giving back all of Friday&rsquo;s gain: it opened almost flat at 25,730.15, touched 25,761.15 and slid to 25,532.85, closing near the bottom of the range.</strong> <b>Brent back above $90, US bond yields near 5% and a firm dollar set the tone; PSU banks fell about 4% after a cyber-security breach at Bank of Maharashtra.</b> <b>Only one of the seventeen indices on our board closed higher, IT at +0.15%; PSU Bank fell 4.30%.</b> <b>India VIX rose 1.66% to 13.62.</b> <b>Volume was 21.57% lighter than Friday&rsquo;s</b>, so the fall is not a distribution day on MarketSmith&rsquo;s count.</p>
<p class="sub"><strong>Breadth is read, not a gate, from Monday.</strong> <b>39.46% of the scanned universe closes above its own 20-day average, against a five-session mean of 44.50%</b>: the ninth session running below that mean, and the gap widened again after Friday&rsquo;s narrowing. <b>On the owner&rsquo;s decision of 21 December, breadth no longer holds back an entry on its own; whether the market is fit to buy into is the owner&rsquo;s call.</b> <b>Our trend board for the Nifty reads Confirmed Uptrend</b>; <b>it puts the index 0.82% under its 20-day average</b>, and MarketSmith 0.85% under its 21-day. <b>MarketSmith&rsquo;s pre-open mail for Tuesday arrives between 08:39 and 09:03 and is not in this page</b>; their Monday evening mail is read in full at the foot. <b>Nothing on this page may be read as an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; The masthead and the trend board, read together</h3>
<p class="note"><strong>The masthead again shows MarketSmith&rsquo;s status as UNKNOWN.</strong> <b>That is our reader failing to parse the pre-open mail, not MarketSmith changing its view</b>: their Monday evening mail, read below, says Confirmed Uptrend with one distribution day.</p>
<p class="note"><strong>Our board counts two distribution days to MarketSmith&rsquo;s one</strong>, and dates the last follow-through to 25 November where MarketSmith dates theirs to 15 October. <b>Monday was a down day on lighter volume, so neither count rises.</b></p>
<p class="note"><strong>Participation inside the index narrowed again.</strong> <b>36% of the Nifty 50 members close above their own 20-day average, down from 44% on Friday and against 98% thirty sessions ago.</b> Thirty-five of the fifty close above their 50-day. <b>MarketSmith puts the index 3.84% above its 50-day and 3.07% under its 52-week high.</b></p>

<h3 class="sub" id="pre-rotation">What Monday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 21 December. <b>One closed higher and sixteen lower.</b></p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>21 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>IT</b></td><td class="pass"><b>+0.15%</b></td><td class="l"><b>the only index up</b>; Infosys +1.47%</td></tr>
<tr><td class="l">Realty &middot; Media &middot; Auto</td><td class="bad">&minus;0.07% &middot; &minus;0.45% &middot; &minus;0.54%</td><td class="l">Realty barely moved</td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="bad"><b>&minus;0.65%</b></td><td class="l"><b>25,562.55; volume &minus;21.57%</b>. Titan +1.70%, Bharat Electronics +1.66%, Trent +1.22%</td></tr>
<tr><td class="l">Energy &middot; Smallcap 100 &middot; Financial Services</td><td class="bad">&minus;0.70% &middot; &minus;0.91% &middot; &minus;0.93%</td><td class="l">Jio Financial &minus;2.67%</td></tr>
<tr><td class="l">Next 50 &middot; FMCG &middot; Consumer Durables</td><td class="bad">&minus;1.04% &middot; &minus;1.11% &middot; &minus;1.20%</td><td class="l"></td></tr>
<tr><td class="l">Midcap 150 &middot; Healthcare &middot; Pharma</td><td class="bad">&minus;1.29% &middot; &minus;1.37% &middot; &minus;1.47%</td><td class="l"><b>Dr. Reddy&rsquo;s &minus;4.24%, Cipla &minus;4.02%</b>: the leading group sold hardest among the large caps</td></tr>
<tr><td class="l">Bank &middot; Metal</td><td class="bad">&minus;1.57% &middot; &minus;1.61%</td><td class="l">Adani Enterprises &minus;5.03%, UltraTech &minus;2.71%</td></tr>
<tr><td class="l"><b>PSU Bank</b></td><td class="bad"><b>&minus;4.30%</b></td><td class="l"><b>the day&rsquo;s worst</b>, on the Bank of Maharashtra breach; it led Friday&rsquo;s board</td></tr>
<tr><td class="l">India VIX</td><td class="l">13.62, <b>+1.66%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>The cleanest sector trends.</strong> <b>Healthcare is still the strongest index over twenty sessions (+8.91%) despite Monday&rsquo;s fall.</b> By share of members above their 20-day average, <b>aerospace and defence (91%), metal fabrication (89%) and machinery (81%)</b> lead the industry groups. MarketSmith&rsquo;s ethical-drugs group ranks fourth, from twenty-third a quarter ago, and medical supplies twelfth from twenty-sixth.</p>
<p class="note"><strong>Foreign money turned seller.</strong> <b>The exchange figure for Monday shows foreign institutions net sellers of &#8377;9,430 crore and domestic institutions net buyers of &#8377;7,655 crore</b>; the five-session foreign sum swings to &minus;&#8377;778 crore from +&#8377;8,207 crore on Friday. Nothing here gates an entry.</p>

<h3 class="sub" id="pre-gates">What the readings say on Tuesday morning</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">status</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>39.46%</b> above their 20-day average, against a five-session mean of <b>44.50%</b> &mdash; <b>5.04 points below it</b>, wider than Friday&rsquo;s 0.99</td><td class="l bad"><span>WEAK &middot; read only</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>Our computed board reads Confirmed Uptrend</b>, two distribution days, last follow-through 25 November. <b>MarketSmith reads Confirmed Uptrend with one</b></td><td class="l pass"><span>OPEN</span></td></tr>
<tr><td class="l"><b>The Nifty against its 20-day average</b></td><td class="l"><b>0.82% under it</b> on our board; MarketSmith puts it 0.85% under its 21-day</td><td class="l bad"><span>UNDER</span></td></tr>
</tbody></table></div>
<p class="note"><strong>What changed on Monday.</strong> <b>The owner removed breadth as an automatic bar to entry and narrowed which names may be entered at all.</b> The trend half still applies. <b>Resting triggers at the broker that no longer fit the narrower rule were cancelled on the owner&rsquo;s word</b>, not quietly; one or two remain. <b>Protection does not pause</b>: trailing, exits and reconciliation run as normal.</p>
<p class="note"><strong>The four broad indices.</strong> <b>Nifty 50, Next 50 and Midcap 150 Confirmed Uptrend; NIFTY Smallcap 100 in a Rally Attempt</b>, on our board. <b>Metal and PSU Bank read Downtrend; Energy and Media a Rally Attempt; Consumer Durables Under Pressure.</b></p>

<h3 class="sub" id="pre-entries">What Monday did at the broker, and what happens at Tuesday&rsquo;s open</h3>
<p class="sub">Read from the brokers during and after the session, not from our own records.</p>
<p class="note"><strong>&#9888; Eight holdings closed below their structural stops on Monday and are sold at Tuesday&rsquo;s open by the close-based exit</strong>, in every account that holds them. <b>Two of the eight are still in profit on the trade; the other six exit at a loss.</b> The fall was broad, and the pharma names in the book were hit hardest.</p>
<p class="note"><strong>One position was sold during Monday&rsquo;s session, by rule</strong>, after it broke its level intraday. <b>One earlier exit is not to be re-entered</b>, on the owner&rsquo;s word.</p>
<p class="note"><strong>The book&rsquo;s loss is already in its marked value.</strong> <b>Selling at Tuesday&rsquo;s open turns a paper loss into a booked one; it does not add a new one</b>, unless the open gaps lower again. A study of our own past stop-outs, run on Monday evening, found <b>no reliable edge in waiting a session</b> for a broken name to recover, so the exit stands as written.</p>
<p class="note"><strong>Cash.</strong> <b>Idle cash in every account was parked at 15:16.</b></p>

<h3 class="sub" id="pre-scan">What Monday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>All six scanners ran from Monday&rsquo;s close, across 1,189 names.</strong> <b>The daily scan produced 46 actionable names. The weekly scan produced one. Both fund scans and the reversal scan produced none.</b></p>
<p class="note"><strong>&#9888; Read the actionable count as 47, not the 93 in the masthead.</strong> <b>Two of the six scanners again returned the same names</b>, and the masthead adds both runs. <b>Nothing has been changed in the scanner.</b></p>
<p class="note"><strong>&#9888; Names already held, and names about to be sold at the open, appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>None of the table is to be bought</b> without the full per-name audit.</p>
<p class="note"><strong>&#9888; The report counts three open trades with no stop recorded.</strong> <b>These are parking-fund rows, which carry no stop by design</b>; every held stock had a live stop at the broker at Monday&rsquo;s reconciliation.</p>

<h3 class="sub" id="pre-ms">MarketSmith, Monday 21 December &mdash; read in full</h3>
<p class="note"><strong>&ldquo;PSU bank selloff on D-Street: Crude, bond yields and a firm dollar push Nifty down to 25,563.&rdquo;</strong> <b>Status unchanged: Confirmed Uptrend, one distribution day; a downgrade to Uptrend Under Pressure is possible if distribution days rise or the Nifty breaks key support.</b> The follow-through day behind this uptrend was on 15 October. <b>The fall came on lighter volume, so it is not a distribution day.</b> They count 12 advancing and 18 declining among the reported constituents. <b>Midcaps fell 1.29% and smallcaps 0.91%</b>; the Sensex slipped 0.45%.</p>
<p class="note"><strong>Leaders and laggards in the Nifty 50.</strong> <b>Titan +1.70%, Bharat Electronics +1.66%, Infosys +1.47%, Trent +1.22%, Bharti Airtel +0.72%</b>, against <b>Adani Enterprises &minus;5.03%, Dr. Reddy&rsquo;s &minus;4.24%, Cipla &minus;4.02%, UltraTech &minus;2.71%, Jio Financial &minus;2.67%</b>.</p>
<p class="note"><strong>Their sector read.</strong> <b>Bank, Pharma, Financial Services, FMCG, Realty, Auto, Consumer Durables and IT in confirmed uptrends; Media and Energy under pressure; Metal in a downtrend.</b> <b>Groups climbing fastest over the quarter:</b> ethical drugs (fourth, from twenty-third), specialty retail (sixth from twenty-fifth), materials-handling machinery, internet retail (ninth from thirty-fourth), dairy, medical supplies (twelfth from twenty-sixth), generic drugs (thirteenth from sixty-second), specialty financial services, medical products (fifteenth from seventy-second), lodging, computer services, diversified medical, biotech, internet content and money-centre banks (twenty-fourth from 129th).</p>
<p class="note"><strong>Their buy watchlist is unchanged:</strong> Aditya Infotech, Shivalik Bimetal, Rossell Techsys, Sedemac Mechatronics, Paras Defence, Aegis Logistics, Centum Electronics, Astra Microwave, Data Patterns, BHEL and Global Health. We do not buy from their lists in any case.</p>
<p class="note"><strong>Their model portfolio fell 1.08% on the day.</strong> <b>They added Paras Defence.</b> Titan +1.70% and Welspun Corp +1.25% were the best; ACE &minus;4.54% and Navin Fluorine &minus;2.93% the worst.</p>
<p class="note"><strong>Company news they carried.</strong> ABB India wins a &#8377;271 crore railway order for 153 electric locomotives; Shyam Metalics approves &#8377;1,800 crore of capex; PTC Industries receives a HAL order for titanium alloys; Zydus buys Hospira Australia&rsquo;s half of an oncology joint venture; Skipper wins &#8377;1,520 crore of orders; Sterling and Wilson wins two orders over &#8377;2,520 crore; NTPC revives G R Infraprojects&rsquo; battery-storage contract; Garden Reach is lowest bidder for 22 Coast Guard interceptor boats (about &#8377;1,029 crore).</p>
"""

PREMARKET_2026_12_23 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Wednesday 23 December, written off Tuesday&rsquo;s close. <strong>The Nifty 50 fell 0.38% to 25,465.20, its second loss in a row: it opened at 25,570.90, touched 25,609.55, sank to 25,247.85 by mid-session and recovered 217 points into the close.</strong> <b>US ten-year yields above 5%, Brent above $90, a weak rupee and foreign selling set the tone.</b> <b>Five of the seventeen indices on our board closed higher, led by Pharma at +0.75%; Media fell 2.40% and the Smallcap 100 1.15%.</b> <b>India VIX eased 1.74% to 13.38.</b> <b>Volume was 22.97% lighter than Monday&rsquo;s</b>, so the fall is not a distribution day on MarketSmith&rsquo;s count.</p>
<p class="sub"><strong>Breadth is read, not a gate.</strong> <b>32.44% of the scanned universe closes above its own 20-day average, against a five-session mean of 42.98%</b>: the tenth session running below that mean, and the gap is now the widest of the run. <b>Our trend board for the Nifty still reads Confirmed Uptrend</b>; <b>it puts the index 1.27% under its 20-day average</b>, and MarketSmith 1.24% under its 21-day. <b>New entries are paused on the owner&rsquo;s word since Tuesday morning</b>; protection runs as normal. <b>MarketSmith&rsquo;s pre-open mail for Wednesday arrives between 08:39 and 09:03 and is not in this page</b>; their Tuesday evening mail is read in full at the foot. <b>Nothing on this page may be read as an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; The masthead and the trend board, read together</h3>
<p class="note"><strong>The masthead again shows MarketSmith&rsquo;s status as UNKNOWN.</strong> <b>That is our reader failing to parse their mail, not MarketSmith changing its view</b>: their Tuesday evening mail, read below, says Confirmed Uptrend with one distribution day.</p>
<p class="note"><strong>The price-computed reading of the market, taken at Tuesday&rsquo;s close, turned bearish</strong> while the distribution-day board stayed in an uptrend. <b>The two measure different things: one is where the index and the small caps sit against their own averages, the other is the count of heavy-volume down days.</b> Both are on the page as they are; neither has been edited.</p>
<p class="note"><strong>Our board counts two distribution days to MarketSmith&rsquo;s one</strong>, and dates the last follow-through to 25 November where MarketSmith dates theirs to 15 October. <b>Tuesday was a down day on lighter volume, so neither count rises.</b> <b>The Midcap 150 and Next 50 slipped to Under Pressure on our board; the Smallcap 100 stays in a Rally Attempt.</b></p>
<p class="note"><strong>Participation inside the index narrowed again.</strong> <b>28% of the Nifty 50 members close above their own 20-day average, down from 36% on Monday and against 98% thirty sessions ago.</b> Thirty-two of the fifty close above their 50-day. <b>MarketSmith puts the index 3.32% above its 50-day and 3.52% under its 52-week high.</b></p>

<h3 class="sub" id="pre-rotation">What Tuesday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 22 December. <b>Five closed higher and twelve lower.</b></p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>22 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Pharma &middot; Healthcare</b></td><td class="pass"><b>+0.75% &middot; +0.62%</b></td><td class="l"><b>the day&rsquo;s leaders</b>, a day after they sold hardest; Pharma is +11.21% over twenty sessions</td></tr>
<tr><td class="l">Consumer Durables &middot; IT &middot; PSU Bank</td><td class="pass">+0.30% &middot; +0.09% &middot; +0.01%</td><td class="l">Titan +1.22%, TCS +0.77%; PSU Bank steadied after Monday&rsquo;s &minus;4.30%</td></tr>
<tr><td class="l">Bank &middot; Metal</td><td class="bad">&minus;0.27% &middot; &minus;0.28%</td><td class="l">JSW Steel +1.13% inside a falling Metal index</td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="bad"><b>&minus;0.38%</b></td><td class="l"><b>25,465.20; volume &minus;22.97%</b>; 15 members up, 35 down</td></tr>
<tr><td class="l">Auto &middot; Energy &middot; Realty &middot; FMCG</td><td class="bad">&minus;0.46% &middot; &minus;0.49% &middot; &minus;0.50% &middot; &minus;0.55%</td><td class="l">Tata Consumer &minus;1.80%</td></tr>
<tr><td class="l">Midcap 150 &middot; Next 50 &middot; Financial Services</td><td class="bad">&minus;0.62% &middot; &minus;0.63% &middot; &minus;0.66%</td><td class="l">SBI Life &minus;2.42%, Shriram Finance &minus;1.92%, Bajaj Finance &minus;1.59%</td></tr>
<tr><td class="l"><b>Smallcap 100</b></td><td class="bad"><b>&minus;1.15%</b></td><td class="l">small caps fell three times as far as the Nifty</td></tr>
<tr><td class="l"><b>Media</b></td><td class="bad"><b>&minus;2.40%</b></td><td class="l"><b>the day&rsquo;s worst</b></td></tr>
<tr><td class="l">India VIX</td><td class="l">13.38, <b>&minus;1.74%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>The cleanest sector trends.</strong> <b>Pharma is the strongest index over twenty sessions (+11.21%) and led again on Tuesday.</b> By share of members above their 20-day average, <b>aerospace and defence (83%), metal fabrication (78%), diversified medical (73%) and generic drugs (67%)</b> lead the industry groups; <b>money-centre banks sit at 0%</b>. MarketSmith&rsquo;s ethical-drugs group ranks fourth, from twenty-fourth a quarter ago.</p>
<p class="note"><strong>Foreign money sold for a second session.</strong> <b>The exchange figure for Tuesday shows foreign institutions net sellers of &#8377;2,534 crore and domestic institutions net buyers of &#8377;3,331 crore</b>; the five-session foreign sum falls to &minus;&#8377;4,381 crore from &minus;&#8377;778 crore on Monday. Nothing here gates an entry.</p>

<h3 class="sub" id="pre-gates">What the readings say on Wednesday morning</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">status</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>32.44%</b> above their 20-day average, against a five-session mean of <b>42.98%</b> &mdash; <b>10.54 points below it</b>, wider than Monday&rsquo;s 5.04</td><td class="l bad"><span>WEAK &middot; read only</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>Our computed board reads Confirmed Uptrend</b>, two distribution days, last follow-through 25 November. <b>MarketSmith reads Confirmed Uptrend with one</b></td><td class="l pass"><span>OPEN</span></td></tr>
<tr><td class="l"><b>The Nifty against its 20-day average</b></td><td class="l"><b>1.27% under it</b> on our board; MarketSmith puts it 1.24% under its 21-day</td><td class="l bad"><span>UNDER</span></td></tr>
<tr><td class="l"><b>New entries</b></td><td class="l"><b>Paused by the owner on Tuesday morning</b>, until the owner says otherwise</td><td class="l bad"><span>PAUSED</span></td></tr>
</tbody></table></div>
<p class="note"><strong>What changed on Tuesday.</strong> <b>The owner paused new entries mid-morning.</b> <b>The resting buy triggers at the broker were cancelled openly on that word</b>, not quietly, and are re-placed only if the owner resumes entries. <b>Protection does not pause</b>: trailing, exits and reconciliation run as normal. <b>The owner asked whether to liquidate the book; it was not liquidated.</b></p>
<p class="note"><strong>The four broad indices.</strong> <b>Nifty 50 Confirmed Uptrend; Next 50 and Midcap 150 Under Pressure; NIFTY Smallcap 100 in a Rally Attempt</b>, on our board. <b>MarketSmith moved Bank to Under Pressure on Tuesday</b>, beside Media and Energy; Metal stays in a downtrend on theirs.</p>

<h3 class="sub" id="pre-entries">What Tuesday did at the broker, and what happens at Wednesday&rsquo;s open</h3>
<p class="sub">Read from the brokers during and after the session, not from our own records.</p>
<p class="note"><strong>The eight holdings that closed below their structural stops on Monday were sold at Tuesday&rsquo;s open by rule</strong>, in every account that held them. <b>The sell stops those positions had left resting at the broker were then cancelled</b>, so nothing is left behind to fire on a position no longer held.</p>
<p class="note"><strong>No new position was opened on Tuesday.</strong> <b>Entries were paused before any resting trigger fired.</b></p>
<p class="note"><strong>Cash.</strong> <b>Idle cash in every account was parked at 15:15.</b></p>
<p class="note"><strong>Wednesday&rsquo;s open.</strong> <b>Any holding that closed below its structural stop on Tuesday is sold at Wednesday&rsquo;s open by the same close-based exit</b>; every other holding keeps its live stop at the broker.</p>

<h3 class="sub" id="pre-scan">What Tuesday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>All six scanners ran from Tuesday&rsquo;s close, across 1,194 names.</strong> <b>The daily scan produced 30 actionable names, against 46 on Monday. The weekly scan produced none, both fund scans none.</b></p>
<p class="note"><strong>&#9888; Read the actionable count as 30, not the 60 in the masthead.</strong> <b>Two of the six scanners again returned the same names</b>, and the masthead adds both runs. <b>Nothing has been changed in the scanner.</b></p>
<p class="note"><strong>&#9888; Names already held appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>None of the table is to be bought</b>, and with entries paused nothing from it will be placed.</p>
<p class="note"><strong>&#9888; The report counts three open trades with no stop recorded.</strong> <b>These are parking-fund rows, which carry no stop by design.</b></p>

<h3 class="sub" id="pre-ms">MarketSmith, Tuesday 22 December &mdash; read in full</h3>
<p class="note"><strong>&ldquo;Santa Rally Stalls as Rising Yields Weigh, While Pharma Stocks Offer a Defensive Shield.&rdquo;</strong> <b>Status unchanged: Confirmed Uptrend, one distribution day; a downgrade is possible if distribution days rise or the Nifty breaks key support.</b> The follow-through day behind this uptrend was on 15 October. <b>The fall came on lighter volume, so it is not a distribution day.</b> The Nifty closed 217 points off its low. <b>Midcaps fell 0.63% and smallcaps 1.15%.</b></p>
<p class="note"><strong>Leaders and laggards in the Nifty 50.</strong> <b>Titan +1.22%, JSW Steel +1.13%, TCS +0.77%, Power Grid +0.66%, UltraTech +0.46%</b>, against <b>Asian Paints &minus;2.55%, SBI Life &minus;2.42%, Shriram Finance &minus;1.92%, Tata Consumer &minus;1.80%, Bajaj Finance &minus;1.59%</b>.</p>
<p class="note"><strong>Their sector read.</strong> <b>Pharma, Financial Services, FMCG, Realty, Auto, Consumer Durables and IT in confirmed uptrends; Bank, Media and Energy under pressure, Bank downgraded on the day; Metal in a downtrend.</b> <b>Over five sessions</b> the energy groups led: solar, coal, alternative energy, integrated oil and gas. <b>Groups climbing fastest over the quarter:</b> ethical drugs (fourth, from twenty-fourth), materials-handling machinery, specialty retail (seventh from twenty-eighth), internet retail (eighth from thirty-sixth), dairy, specialty financial services (twelfth from 108th), generic drugs, medical products (fourteenth from sixty-sixth), computer services (fifteenth from 150th), biotech, lodging, internet content, diversified medical, aerospace and defence (twenty-third from seventy-seventh) and medical supplies (twenty-fourth from forty-fifth).</p>
<p class="note"><strong>Their buy watchlist is unchanged:</strong> Aditya Infotech, Shivalik Bimetal, Rossell Techsys, Sedemac Mechatronics, Paras Defence, Aegis Logistics, Centum Electronics, Astra Microwave, Data Patterns, BHEL and Global Health. We do not buy from their lists in any case.</p>
<p class="note"><strong>Their model portfolio fell 0.50% on the day, with no changes.</strong> IGIL +3.02% and Paras Defence +1.77% were the best; Indo-MIM &minus;3.17% and Welspun Corp &minus;2.89% the worst.</p>
<p class="note"><strong>Company news they carried.</strong> Vedanta Aluminium announces a &#8377;3,400 crore buyback at &#8377;425 a share; Talbros Automotive is to buy Marelli&rsquo;s 50% of their joint venture for about &#8377;150 crore; Refex Industries wins a &#8377;195 crore order.</p>
"""

PREMARKET_2026_12_24 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Thursday 24 December, written off Wednesday&rsquo;s close. <strong>The Nifty 50 rose 0.24% to 25,526.00, ending a two-session slide: it opened on a gap down at 25,409.60, touched 25,312.40 and closed at the day&rsquo;s high.</strong> <b>Banks and financials turned it in the final hour.</b> <b>Fifteen of the seventeen indices on our board closed higher, led by the Smallcap 100 at +1.22%; IT fell 1.28% and Consumer Durables 0.25%.</b> <b>India VIX eased 2.28% to 13.07.</b> <b>Volume was 10.88% lighter than Tuesday&rsquo;s</b>, so the advance came without much conviction behind it.</p>
<p class="sub"><strong>Breadth is read, not a gate.</strong> <b>34.64% of the scanned universe closes above its own 20-day average, against a five-session mean of 39.96%</b>: up from 32.44% on Tuesday, but the eleventh session running below that mean. <b>Our trend board for the Nifty still reads Confirmed Uptrend</b>; <b>it puts the index 1.23% under its 20-day average</b>, and MarketSmith 0.97% under its 21-day. <b>New entries stay paused on the owner&rsquo;s word, as they have been since Tuesday morning</b>; protection runs as normal. <b>MarketSmith&rsquo;s pre-open mail for Thursday arrives between 08:39 and 09:03 and is not in this page</b>; their Wednesday evening mail is read in full at the foot. <b>Nothing on this page may be read as an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; The masthead and the trend board, read together</h3>
<p class="note"><strong>The masthead again shows MarketSmith&rsquo;s status as UNKNOWN.</strong> <b>That is our reader failing to parse their mail, not MarketSmith changing its view</b>: their Wednesday evening mail, read below, says Confirmed Uptrend with one distribution day.</p>
<p class="note"><strong>The price-computed reading of the market still says bearish</strong> while the distribution-day board stays in an uptrend. <b>The two measure different things: one is where the index and the small caps sit against their own averages, the other is the count of heavy-volume down days.</b> Both are on the page as they are; neither has been edited.</p>
<p class="note"><strong>Our board counts two distribution days to MarketSmith&rsquo;s one</strong>, and dates the last follow-through to 25 November where MarketSmith dates theirs to 15 October. <b>Wednesday was an up day, so neither count rises.</b> <b>The Midcap 150 and Next 50 stay Under Pressure on our board; the Smallcap 100 stays in a Rally Attempt.</b></p>
<p class="note"><strong>Participation inside the index widened a little.</strong> <b>32% of the Nifty 50 members close above their own 20-day average, up from 28% on Tuesday and against 96% thirty sessions ago.</b> Thirty-four of the fifty close above their 50-day. <b>MarketSmith puts the index 3.18% above its 50-day and 3.21% under its 52-week high.</b></p>

<h3 class="sub" id="pre-rotation">What Wednesday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 23 December. <b>Fifteen closed higher and two lower.</b></p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>23 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Smallcap 100</b></td><td class="pass"><b>+1.22%</b></td><td class="l"><b>the day&rsquo;s leader</b>, a day after it fell hardest of the broad indices; five times the Nifty&rsquo;s gain</td></tr>
<tr><td class="l">Realty &middot; Auto &middot; PSU Bank</td><td class="pass">+1.02% &middot; +0.97% &middot; +0.92%</td><td class="l">the three best sectors</td></tr>
<tr><td class="l">Media &middot; FMCG &middot; Pharma</td><td class="pass">+0.84% &middot; +0.62% &middot; +0.60%</td><td class="l">Tata Consumer +2.26%; Cipla +3.38% and Dr Reddy&rsquo;s +1.80%; Pharma is +9.28% over twenty sessions</td></tr>
<tr><td class="l">Next 50 &middot; Financial Services &middot; Bank &middot; Midcap 150</td><td class="pass">+0.59% &middot; +0.45% &middot; +0.40% &middot; +0.36%</td><td class="l">Bajaj Finance +1.81%; the late turn came from the banks</td></tr>
<tr><td class="l">Healthcare</td><td class="pass">+0.31%</td><td class="l">Max Healthcare &minus;1.86% and Apollo Hospitals &minus;1.32% held it back</td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="pass"><b>+0.24%</b></td><td class="l"><b>25,526.00; volume &minus;10.88%</b>; 27 members up, 22 down</td></tr>
<tr><td class="l">Energy &middot; Metal</td><td class="pass">+0.21% &middot; +0.13%</td><td class="l">Coal India &minus;1.53%</td></tr>
<tr><td class="l">Consumer Durables</td><td class="bad">&minus;0.25%</td><td class="l"></td></tr>
<tr><td class="l"><b>IT</b></td><td class="bad"><b>&minus;1.28%</b></td><td class="l"><b>the day&rsquo;s worst</b>: Tech Mahindra &minus;2.80%, TCS &minus;1.30%</td></tr>
<tr><td class="l">India VIX</td><td class="l">13.07, <b>&minus;2.28%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>The cleanest sector trends.</strong> <b>Pharma (+9.28%) and Healthcare (+7.89%) are still the strongest indices over twenty sessions</b>, and the Smallcap 100 is third at +3.14%. <b>Media (&minus;4.52%) and PSU Bank (&minus;3.62%) are the weakest over the month</b>, though PSU Bank is positive over five sessions. <b>IT is now negative over five sessions (&minus;1.81%).</b></p>
<p class="note"><strong>Foreign flows.</strong> <b>Wednesday was close to flat on both sides: foreign institutions net buyers of &#8377;14 crore and domestic institutions of &#8377;160 crore</b>, after Tuesday&rsquo;s &#8377;2,534 crore of foreign selling against &#8377;3,331 crore of domestic buying. <b>The five-session foreign sum is &minus;&#8377;6,351 crore.</b></p>

<h3 class="sub" id="pre-gates">What the readings say on Thursday morning</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">status</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>34.64%</b> above their 20-day average, against a five-session mean of <b>39.96%</b> &mdash; <b>5.32 points below it</b>, narrower than Tuesday&rsquo;s 10.54</td><td class="l bad"><span>WEAK &middot; read only</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>Our computed board reads Confirmed Uptrend</b>, two distribution days, last follow-through 25 November. <b>MarketSmith reads Confirmed Uptrend with one</b></td><td class="l pass"><span>OPEN</span></td></tr>
<tr><td class="l"><b>The Nifty against its 20-day average</b></td><td class="l"><b>1.23% under it</b> on our board; MarketSmith puts it 0.97% under its 21-day</td><td class="l bad"><span>UNDER</span></td></tr>
<tr><td class="l"><b>New entries</b></td><td class="l"><b>Paused by the owner since Tuesday morning</b>, until the owner says otherwise</td><td class="l bad"><span>PAUSED</span></td></tr>
</tbody></table></div>
<p class="note"><strong>Nothing changed on Wednesday.</strong> <b>Entries stayed paused, and no resting buy trigger was re-placed.</b> <b>Protection does not pause</b>: trailing, exits and reconciliation ran as normal.</p>
<p class="note"><strong>The four broad indices.</strong> <b>Nifty 50 Confirmed Uptrend; Next 50 and Midcap 150 Under Pressure; NIFTY Smallcap 100 in a Rally Attempt</b>, on our board. <b>MarketSmith moved IT to Under Pressure on Wednesday</b>, beside Bank and Media; Metal and Energy are in a downtrend on theirs.</p>

<h3 class="sub" id="pre-entries">What Wednesday did at the broker, and what happens at Thursday&rsquo;s open</h3>
<p class="sub">Read from the brokers during and after the session, not from our own records.</p>
<p class="note"><strong>The one holding that closed below its structural stop on Tuesday was sold at Wednesday&rsquo;s open by rule</strong>, in every account that held it.</p>
<p class="note"><strong>No new position was opened on Wednesday.</strong> <b>Entries remain paused.</b></p>
<p class="note"><strong>Cash.</strong> <b>Idle cash in every account was parked at 15:15.</b></p>
<p class="note"><strong>Thursday&rsquo;s open.</strong> <b>Any holding that closed below its structural stop on Wednesday is sold at Thursday&rsquo;s open by the same close-based exit</b>; every other holding keeps its live stop at the broker.</p>

<h3 class="sub" id="pre-scan">What Wednesday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>The daily scan ran from Wednesday&rsquo;s close, across 1,203 names, and produced 38 actionable names</strong>, against 30 on Tuesday.</p>
<p class="note"><strong>&#9888; The other five scanners did not run on Wednesday evening.</strong> <b>The job was stopped partway through when the server ran short of memory</b>, so the weekly, the two fund scans and the remaining two are Tuesday&rsquo;s rows, each marked one day old on the page. <b>Read them as Tuesday&rsquo;s.</b></p>
<p class="note"><strong>&#9888; Read the actionable count as 38, not the 68 in the masthead.</strong> <b>The masthead adds Wednesday&rsquo;s 38 to 30 rows carried over from a second scanner&rsquo;s Tuesday run</b>, which again returned the same kind of names. <b>Nothing has been changed in the scanner.</b></p>
<p class="note"><strong>&#9888; Names already held appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>None of the table is to be bought</b>, and with entries paused nothing from it will be placed.</p>
<p class="note"><strong>&#9888; The report counts three open trades with no stop recorded.</strong> <b>These are parking-fund rows, which carry no stop by design.</b></p>

<h3 class="sub" id="pre-ms">MarketSmith, Wednesday 23 December &mdash; read in full</h3>
<p class="note"><strong>&ldquo;Late Recovery on D-Street: Pharma and PSU Banks Help Nifty End Two-day Slide at 25,526.&rdquo;</strong> <b>Status unchanged: Confirmed Uptrend, one distribution day; a downgrade to Under Pressure is possible if distribution days rise or the Nifty breaks key support.</b> The follow-through day behind this uptrend was on 15 October. <b>The index closed at its high on lighter volume, which they read as limited conviction.</b> <b>Smallcaps rose 1.22% and the Midcap 100 0.30%</b>, and advancers outnumbered decliners.</p>
<p class="note"><strong>Leaders and laggards in the Nifty 50.</strong> <b>Cipla +3.38%, Eternal +3.15%, Tata Consumer +2.26%, Bajaj Finance +1.81%, Dr Reddy&rsquo;s +1.80%</b>, against <b>Tech Mahindra &minus;2.80%, Max Healthcare &minus;1.86%, Coal India &minus;1.53%, Apollo Hospitals &minus;1.32%, TCS &minus;1.30%</b>.</p>
<p class="note"><strong>Their sector read.</strong> <b>Pharma, Financial Services, FMCG, Realty, Auto and Consumer Durables in confirmed uptrends; Bank, Media and IT under pressure, IT downgraded on the day; Metal and Energy in a downtrend.</b> <b>Over five sessions</b> medical systems and equipment led, up 13.89%. <b>Groups climbing fastest over the quarter:</b> ethical drugs (third, from twenty-fourth), specialty retail (seventh from twenty-eighth), internet retail (eighth from thirty-sixth) and aerospace and defence (nineteenth from seventy-seventh), among others.</p>
<p class="note"><strong>Their buy watchlist is unchanged.</strong> We do not buy from their lists in any case.</p>
<p class="note"><strong>Their model portfolio rose 0.83% on the day, with no changes.</strong> Tips Music +4.73% and Indo-MIM +4.55% were the best; Paras Defence &minus;1.22% the worst.</p>
<p class="note"><strong>Company news they carried.</strong> BEL wins a &#8377;1,035 crore defence order; NBCC &#8377;1,867.7 crore of work; Knowledge Marine &#8377;443.4 crore; Capacite &#8377;321 crore; Aeroflex plans a &#8377;201 crore preferential issue; ONGC reports discoveries in Assam; GE Shipping is buying two tankers.</p>
"""

PREMARKET_2026_12_28 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Monday 28 December, written off Thursday&rsquo;s close; Friday 25 December was a market holiday and the weekend followed, so this is the first session since. <strong>The Nifty 50 fell 0.96% to 25,280.40, giving back Wednesday&rsquo;s gain and more: it opened at 25,490.45, made its high at 25,496.25 within minutes and closed near the day&rsquo;s low of 25,253.00.</strong> <b>Every one of the seventeen indices we read closed lower</b>, led down by IT, FMCG and Realty, on thin holiday trade after hot US inflation data revived rate fears.</p>
<p class="sub"><strong>Breadth is read, not a gate.</strong> <b>32.07% of the scanned universe closes above its own 20-day average, against a five-session mean of 38.76%</b>: down from 34.64% on Wednesday, and the twelfth session running below that mean. <b>Our trend board for the Nifty still reads Confirmed Uptrend.</b> <b>New entries stay paused by the owner.</b> MarketSmith&rsquo;s pre-open note for Monday is not in this page. <b>Nothing on this page is an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; The masthead and the trend board, read together</h3>
<p class="note"><strong>MarketSmith still says Confirmed Uptrend</strong>, with one distribution day in Thursday evening&rsquo;s mail. <b>Our own reading is more cautious: Uptrend Under Pressure.</b></p>
<p class="note"><strong>The price-computed reading of the market still says bearish</strong> while the distribution-day board stays in an uptrend. <b>The Nifty is now 1.75% under its 20-day average on our board</b>, against 1.23% on Wednesday.</p>
<p class="note"><strong>Thursday was a down day on lower volume</strong> (&minus;8.42% by MarketSmith&rsquo;s count), <b>so it is not a distribution day on either board</b>: ours stays at two, MarketSmith&rsquo;s at one. <b>The Midcap 150 moved up to a Rally Attempt; the Smallcap 100 slipped to Under Pressure; the Next 50 stays Under Pressure.</b></p>
<p class="note"><strong>Participation inside the index narrowed again.</strong> <b>26% of the Nifty 50 members close above their own 20-day average, down from 32% on Wednesday and against 90% thirty sessions ago.</b> Twenty-nine of the fifty close above their 50-day. <b>Eight members rose and forty-two fell.</b></p>

<h3 class="sub" id="pre-rotation">What Thursday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 24 December. <b>None closed higher.</b></p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>24 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Bank</b></td><td class="bad"><b>&minus;0.02%</b></td><td class="l"><b>the day&rsquo;s best</b>, effectively flat</td></tr>
<tr><td class="l">Metal &middot; PSU Bank &middot; Financial Services</td><td class="bad">&minus;0.20% &middot; &minus;0.22% &middot; &minus;0.37%</td><td class="l">Hindalco +0.20%, one of eight Nifty risers</td></tr>
<tr><td class="l">Energy &middot; Smallcap 100 &middot; Media</td><td class="bad">&minus;0.42% &middot; &minus;0.45% &middot; &minus;0.46%</td><td class="l">the small caps fell less than half as far as the Nifty</td></tr>
<tr><td class="l">Pharma &middot; Healthcare</td><td class="bad">&minus;0.55% &middot; &minus;0.64%</td><td class="l">still the strongest indices over twenty sessions</td></tr>
<tr><td class="l">Next 50 &middot; Midcap 150</td><td class="bad">&minus;0.88% &middot; &minus;0.92%</td><td class="l"></td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="bad"><b>&minus;0.96%</b></td><td class="l"><b>25,280.40; volume &minus;8.42%</b>; 8 members up, 42 down. Adani Enterprises +1.19% and Grasim +0.66% led</td></tr>
<tr><td class="l">Consumer Durables &middot; Auto &middot; Realty</td><td class="bad">&minus;1.17% &middot; &minus;1.63% &middot; &minus;1.94%</td><td class="l"></td></tr>
<tr><td class="l">FMCG</td><td class="bad">&minus;2.09%</td><td class="l">HUL &minus;2.92%, ITC &minus;2.44%</td></tr>
<tr><td class="l"><b>IT</b></td><td class="bad"><b>&minus;2.38%</b></td><td class="l"><b>the day&rsquo;s worst</b>: Tech Mahindra &minus;3.61%, the weakest Nifty member</td></tr>
<tr><td class="l">India VIX</td><td class="l">12.66, <b>&minus;3.19%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>The cleanest sector trends.</strong> <b>Pharma (+8.20%) and Healthcare (+6.98%) are still the strongest indices over twenty sessions</b>, and the only two positive over five, with the Smallcap 100 third over the month at +1.91%. <b>Realty (&minus;5.87%), IT (&minus;5.40%) and Media (&minus;4.64%) are the weakest over the month.</b></p>
<p class="note"><strong>Foreign flows.</strong> <b>Foreign institutions were net sellers of &#8377;1,855 crore on Thursday and domestic institutions net buyers of &#8377;2,211 crore.</b> <b>The five-session foreign sum is &minus;&#8377;9,679 crore.</b></p>

<h3 class="sub" id="pre-gates">What the readings say on Monday morning</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">status</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>32.07%</b> above their 20-day average, against a five-session mean of <b>38.76%</b> &mdash; <b>6.69 points below it</b>, wider than Wednesday&rsquo;s 5.32</td><td class="l bad"><span>WEAK &middot; read only</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>Our computed board reads Confirmed Uptrend</b>, two distribution days, last follow-through 25 November. <b>MarketSmith reads Confirmed Uptrend with one</b></td><td class="l pass"><span>OPEN</span></td></tr>
<tr><td class="l"><b>The Nifty against its 20-day average</b></td><td class="l"><b>1.75% under it</b> on our board; MarketSmith puts it 1.82% under its 21-day and 1.97% above its 50-day</td><td class="l bad"><span>UNDER</span></td></tr>
<tr><td class="l"><b>New entries</b></td><td class="l"><b>Paused by the owner since Tuesday 22 December</b>, until the owner says otherwise</td><td class="l bad"><span>PAUSED</span></td></tr>
</tbody></table></div>
<p class="note"><strong>Nothing changed on Thursday.</strong> <b>Entries stayed paused, and no resting buy trigger was re-placed.</b> <b>Protection does not pause</b>: trailing, exits and reconciliation ran as normal.</p>
<p class="note"><strong>The four broad indices.</strong> <b>Nifty 50 Confirmed Uptrend; Midcap 150 in a Rally Attempt; Next 50 and NIFTY Smallcap 100 Under Pressure</b>, on our board. <b>MarketSmith moved Consumer Durables to Under Pressure on Thursday</b>, beside Bank, Media and IT; Metal is in a downtrend on theirs and Energy in a rally attempt.</p>

<h3 class="sub" id="pre-entries">What Thursday did at the broker, and what happens at Monday&rsquo;s open</h3>
<p class="sub">Read from the brokers during and after the session, not from our own records.</p>
<p class="note"><strong>Nothing was sold at Thursday&rsquo;s open</strong>: no holding had closed below its structural stop on Wednesday.</p>
<p class="note"><strong>No new position was opened on Thursday.</strong> <b>Entries remain paused.</b></p>
<p class="note"><strong>Cash.</strong> <b>Nothing was parked at 15:15</b>: idle cash in every account was below the working buffer kept back.</p>
<p class="note"><strong>Monday&rsquo;s open.</strong> <b>One holding closed below its structural stop on Thursday and is sold at Monday&rsquo;s open by the close-based exit</b>, in every account that holds it. Every other holding keeps its live stop at the broker.</p>

<h3 class="sub" id="pre-scan">What Thursday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>All six scanners ran from Thursday&rsquo;s close.</strong> <b>The daily scan covered 1,209 names and produced 48 actionable names</b>, against 38 on Wednesday; the weekly scan, the two fund scans and the reversal scan produced none.</p>
<p class="note"><strong>&#9888; Actionable means the chart passed, not that the name is ready to buy.</strong> <b>Most of these names have not been audited, and the last column says so.</b> New entries are paused in any case. ANGELONE still passes the chart scan, but it closed under its stop and is an exit, not a buy.</p>
<p class="note"><strong>&#9888; Names already held appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>None of the table is to be bought</b>, and with entries paused nothing from it will be placed.</p>
<p class="note"><strong>&#9888; The report counts three open trades with no stop recorded.</strong> <b>These are parking-fund rows, which carry no stop by design.</b></p>
<p class="note"><strong>No pre-open quote exists since Thursday</strong>: 25 December was a holiday and 26&ndash;27 a weekend, so the pre-open read on the page is blank for that reason.</p>

<h3 class="sub" id="pre-ms">MarketSmith, Thursday 24 December &mdash; read in full</h3>
<p class="note"><strong>&ldquo;Inflation shock on D-Street: Hot US data drags Nifty down nearly 1% to 25,280.&rdquo;</strong> <b>Status unchanged: Confirmed Uptrend, one distribution day; a downgrade is possible if distribution days rise or the Nifty breaks support.</b> The follow-through day behind this uptrend was on 15 October. <b>They put the Nifty 1.82% under its 21-day, 1.97% above its 50-day and 4.14% under its 52-week high.</b> <b>The Midcap 100 fell 0.94% and the Smallcap 100 0.45%</b>; both lost about 1.7% for the week, a second weekly decline.</p>
<p class="note"><strong>Their sector read.</strong> <b>Pharma, Financial Services, FMCG, Realty and Auto in confirmed uptrends; Bank, Media, IT and Consumer Durables under pressure, Consumer Durables newly so; Metal in a downtrend; Energy in a rally attempt.</b> <b>Over five sessions</b> medical systems led, up 10.85%, ahead of oil and gas pipelines (+4.44%) and advertising (+3.98%). <b>Groups climbing fastest:</b> ethical drugs (third, from twenty-fourth), internet retail (sixth from thirty-sixth), specialty retail (eighth from twenty-eighth), generic drugs (ninth from sixty-third) and aerospace and defence (twenty-first from seventy-seventh).</p>
<p class="note"><strong>Their buy watchlist</strong> carries Aditya Infotech, Shivalik Bimetal, Rossell Techsys, Sedemac, Aegis Logistics, Centum, Astra Microwave, Data Patterns, BHEL and Global Health. We do not buy from their lists in any case.</p>
<p class="note"><strong>Their model portfolio fell 0.97% for the week and added Paras Defence.</strong> Tips Music +3.17% and Titan +2.43% were the best; Coforge &minus;6.44% the worst.</p>
<p class="note"><strong>Company news they carried.</strong> Bondada wins a &#8377;5,601 crore BharatNet order; Zaggle a five-year deal with Gujarat Energy; Sudarshan Chemical plans a &#8377;210 crore buyback at up to &#8377;1,250; Puravankara a &#8377;800 crore launch; Pace Digitek a &#8377;367.3 crore battery-storage order; Swan Defence an order from Wilson ASA.</p>
"""

PREMARKET_2026_12_29 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Tuesday 29 December, written off Monday&rsquo;s close. <strong>The Nifty 50 rose 0.44% to 25,390.65 and closed at its high of the day</strong>, after falling as low as 25,163.55. It won back less than half of Thursday&rsquo;s 0.96% loss. <b>Fourteen of the seventeen indices we read closed higher</b>, led by IT and Realty, but volume was lower and small caps fell.</p>
<p class="sub"><strong>Breadth is read, not a gate.</strong> <b>28.66% of the scanned universe closes above its own 20-day average</b>, down from 32.07% on Thursday: <b>the index rose while fewer stocks held their trend.</b> <b>Our trend board for the Nifty still reads Confirmed Uptrend.</b> <b>New entries stay paused by the owner.</b> MarketSmith&rsquo;s pre-open note for Tuesday is not in this page. <b>Nothing on this page is an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; A better index, a weaker market underneath</h3>
<p class="note"><strong>MarketSmith says Confirmed Uptrend</strong>, with one distribution day in Monday evening&rsquo;s mail, unchanged from Thursday. <b>Our price-computed reading of the market still says bearish.</b></p>
<p class="note"><strong>The Nifty is 1.55% under its 20-day average on our board</strong>, against 1.75% on Thursday. Volume fell 2.30% by MarketSmith&rsquo;s count, so the rise did not come with stronger buying.</p>
<p class="note"><strong>Participation did not follow the index.</strong> Thirty-seven of the Nifty fifty rose, eleven fell and two were unchanged, but <b>only 26% of them close above their own 20-day average</b>, the same as Thursday and against 90% thirty sessions ago.</p>

<h3 class="sub" id="pre-rotation">What Monday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 28 December.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>28 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>IT</b></td><td class="pass"><b>+0.92%</b></td><td class="l"><b>the day&rsquo;s best</b>, after being Thursday&rsquo;s worst; Tech Mahindra +1.52%</td></tr>
<tr><td class="l">Realty &middot; Bank</td><td class="pass">+0.91% &middot; +0.66%</td><td class="l">Kotak Mahindra Bank +1.32%; HDFC Bank &minus;0.26%</td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="pass"><b>+0.44%</b></td><td class="l"><b>25,390.65, the high of the day</b>; Max Healthcare +2.30%, Dr. Reddy&rsquo;s +2.18% and Adani Ports +2.14% led</td></tr>
<tr><td class="l">Healthcare &middot; Energy &middot; Financial Services</td><td class="pass">+0.44% &middot; +0.42% &middot; +0.40%</td><td class="l"></td></tr>
<tr><td class="l">PSU Bank &middot; Midcap 150 &middot; FMCG</td><td class="pass">+0.37% &middot; +0.35% &middot; +0.29%</td><td class="l">Tata Consumer &minus;1.33%, the weakest Nifty member</td></tr>
<tr><td class="l">Consumer Durables &middot; Auto &middot; Next 50 &middot; Pharma</td><td class="pass">+0.25% &middot; +0.22% &middot; +0.19% &middot; +0.17%</td><td class="l"></td></tr>
<tr><td class="l">Metal &middot; Smallcap 100</td><td class="bad">&minus;0.22% &middot; &minus;0.38%</td><td class="l">small caps fell on a day the Nifty rose</td></tr>
<tr><td class="l"><b>Media</b></td><td class="bad"><b>&minus;1.37%</b></td><td class="l"><b>the day&rsquo;s worst</b>, and the weakest over twenty sessions</td></tr>
<tr><td class="l">India VIX</td><td class="l">12.95, <b>+2.29%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>The cleanest sector trends.</strong> <b>Pharma (+8.83%) and Healthcare (+7.92%) remain far ahead over twenty sessions</b>; the Smallcap 100 is third at +0.96%. <b>All seventeen are negative over five sessions.</b> Media (&minus;6.44%), Metal (&minus;4.15%) and Realty (&minus;3.64%) are the weakest over the month.</p>
<p class="note"><strong>Institutional flows.</strong> <b>Foreign institutions were net buyers of &#8377;1,298 crore on Monday and domestic institutions net sellers of &#8377;442 crore.</b> <b>The five-session foreign sum is still &minus;&#8377;12,507 crore</b>, most of it from 21 December.</p>
<p class="note"><strong>Overseas.</strong> US index futures were lower at about 17:50 IST on Monday, before the US open: S&amp;P 500 about &minus;0.6%, Nasdaq 100 about &minus;1.1%. <b>The US close is not in this page.</b></p>

<h3 class="sub" id="pre-gates">What the readings say on Tuesday morning</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">status</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>28.66%</b> above their 20-day average, against a prior-five mean of <b>36.63%</b> &mdash; <b>7.97 points below it</b></td><td class="l bad"><span>WEAK &middot; read only</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>Our computed board reads Confirmed Uptrend</b>, two distribution days, last follow-through 25 November. <b>MarketSmith reads Confirmed Uptrend with one</b></td><td class="l pass"><span>OPEN</span></td></tr>
<tr><td class="l"><b>The Nifty against its 20-day average</b></td><td class="l"><b>1.55% under it</b> on our board; MarketSmith puts it 1.46% under its 21-day and 2.22% above its 50-day</td><td class="l bad"><span>UNDER</span></td></tr>
<tr><td class="l"><b>New entries</b></td><td class="l"><b>Paused by the owner since Tuesday 22 December</b>, until the owner says otherwise</td><td class="l bad"><span>PAUSED</span></td></tr>
</tbody></table></div>
<p class="note"><strong>The four broad indices.</strong> <b>Nifty 50 Confirmed Uptrend; Midcap 150 in a Rally Attempt; Next 50 and NIFTY Smallcap 100 Under Pressure</b>, on our board, all unchanged. MarketSmith keeps Bank, Media, IT and Consumer Durables under pressure, Metal in a downtrend and Energy in a rally attempt.</p>

<h3 class="sub" id="pre-entries">What Monday did at the broker, and what happens at Tuesday&rsquo;s open</h3>
<p class="sub">Read from the brokers during and after the session, not from our own records.</p>
<p class="note"><strong>One holding was sold at Monday&rsquo;s open</strong>, in every account that held it, because it had closed below its structural stop on Thursday. Every sell filled.</p>
<p class="note"><strong>No new position was opened on Monday.</strong> <b>Entries remain paused.</b> Idle cash was moved to the parking fund at 15:15.</p>
<p class="note"><strong>Tuesday&rsquo;s open.</strong> <b>Five holdings closed below their structural stops on Monday and are sold at Tuesday&rsquo;s open by the close-based exit</b>, in each account where the stop was broken. Every other holding keeps its live stop at the broker.</p>

<h3 class="sub" id="pre-scan">What Monday evening&rsquo;s scan actually found</h3>
<p class="note"><strong>All six scanners ran from Monday&rsquo;s close.</strong> <b>The daily scan covered 1,213 names and produced 54 actionable names</b>, against 48 on Thursday; the weekly scan, the two fund scans and the reversal scan produced none.</p>
<p class="note"><strong>&#9888; Actionable means the chart passed, not that the name is ready to buy.</strong> <b>Most of these names have not been audited, and the last column says so.</b> More charts passing while breadth falls is not a stronger market.</p>
<p class="note"><strong>&#9888; Names already held appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>None of the table is to be bought</b>, and with entries paused nothing from it will be placed.</p>
<p class="note"><strong>&#9888; The report counts three open trades with no stop recorded.</strong> <b>These are parking-fund rows, which carry no stop by design.</b> The opening quote shown further down is Monday&rsquo;s; Tuesday&rsquo;s arrives before the open.</p>

<h3 class="sub" id="pre-ms">MarketSmith, Monday 28 December &mdash; read in full</h3>
<p class="note"><strong>&ldquo;Nifty Rebounds to Session High as IT and Banks Lead a Cautious Recovery.&rdquo;</strong> <b>Status unchanged: Confirmed Uptrend, one distribution day; a downgrade is possible if distribution days rise or the Nifty breaks support.</b> They say the advance lacked volume, and that a move back above the 21-day average on better volume would strengthen it. The Nifty is 3.88% under its 52-week high. <b>The Midcap 100 rose 0.35% and the Smallcap 100 fell 0.38%.</b></p>
<p class="note"><strong>Their group read.</strong> <b>Over five sessions</b> medical systems led, up 12.74%, ahead of oil and gas pipelines (+6.17%) and computer networking (+3.79%). <b>Groups climbing fastest over the quarter:</b> ethical drugs (first, from twenty-fourth), internet retail (fifth from thirty-sixth), specialty retail (eighth from twenty-eighth), generic drugs (ninth from sixty-third) and medical products (tenth from sixty-sixth).</p>
<p class="note"><strong>Their buy watchlist</strong> carries Aditya Infotech, Shivalik Bimetal, Rossell Techsys, Sedemac, Paras Defence, Aegis Logistics, Centum, Astra Microwave, Data Patterns, BHEL and Global Health. We do not buy from their lists in any case.</p>
<p class="note"><strong>Their model portfolio rose 0.08% and made no changes.</strong> Sona BLW +3.19% and Indian Hotels +2.30% were the best; Paras Defence &minus;4.04% the worst.</p>
<p class="note"><strong>Company news they carried.</strong> Sona BLW approved &#8377;149 crore of new capacity for its driveline business; IRCTC declared an interim dividend of &#8377;6 a share; a Sudeep Pharma arm signed a binding outline deal worth $300&ndash;400 million with a South Korean battery-materials maker; Ceigall India won approval to raise &#8377;1,000 crore; Trident named Sunil Duggal group chief executive.</p>
"""

PREMARKET_2026_12_30 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Wednesday 30 December, written off Tuesday&rsquo;s close. <strong>The Nifty 50 fell 0.46% to 25,274.85 on the year&rsquo;s last monthly expiry, on 15% more volume.</strong> It gave back Monday&rsquo;s gain and MarketSmith counted a second distribution day. <b>Only Pharma and Healthcare closed higher, of the seventeen indices we read.</b></p>
<p class="sub"><strong>Breadth is read, not a gate.</strong> <b>27.62% of the scanned universe closes above its own 20-day average</b>, down from 28.66% on Monday and the lowest of the last ten readings. <b>Our own trend board for the Nifty has moved to Under Pressure; MarketSmith still says Confirmed Uptrend.</b> <b>New entries stay paused by the owner.</b> MarketSmith&rsquo;s pre-open note for Wednesday is not in this page. <b>Nothing on this page is an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; Our board turned before MarketSmith&rsquo;s</h3>
<p class="note"><strong>MarketSmith: Confirmed Uptrend, two distribution days</strong>, one more than on Monday. They repeat that a downgrade is possible if the count rises or the Nifty breaks support.</p>
<p class="note"><strong>Our computed board: Nifty 50 Under Pressure, three distribution days.</strong> It read Confirmed Uptrend on Monday. <b>Pharma and Healthcare are the only two of our seventeen indices still in a confirmed uptrend.</b> Midcap 150, Auto, FMCG, Energy, Metal and Media read Downtrend.</p>
<p class="note"><strong>The Nifty is 1.96% under its 20-day average on our board</strong>, against 1.55% on Monday. <b>26% of its members close above their own 20-day average</b>, the same as Monday and against 86% thirty sessions ago. Fourteen of the fifty rose and thirty-six fell.</p>

<h3 class="sub" id="pre-rotation">What Tuesday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 29 December.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>29 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Pharma</b> &middot; Healthcare</td><td class="pass"><b>+0.54%</b> &middot; +0.38%</td><td class="l"><b>the only two higher</b>; Sun Pharma +0.86%, Cipla &minus;1.68%</td></tr>
<tr><td class="l">Auto &middot; Smallcap 100 &middot; Midcap 150</td><td class="bad">&minus;0.10% &middot; &minus;0.14% &middot; &minus;0.17%</td><td class="l">smaller companies fell less than the Nifty</td></tr>
<tr><td class="l">Consumer Durables &middot; Next 50</td><td class="bad">&minus;0.20% &middot; &minus;0.24%</td><td class="l"></td></tr>
<tr><td class="l">FMCG &middot; IT &middot; Energy &middot; Financial Services</td><td class="bad">&minus;0.35% &middot; &minus;0.37% &middot; &minus;0.41% &middot; &minus;0.41%</td><td class="l">Tata Consumer &minus;2.58%</td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="bad"><b>&minus;0.46%</b></td><td class="l"><b>25,274.85; high 25,428.95, low 25,141.80; volume +15.10%</b>. Trent +1.65% led; Bharat Electronics &minus;3.33% was weakest</td></tr>
<tr><td class="l">Metal &middot; Realty &middot; Bank</td><td class="bad">&minus;0.63% &middot; &minus;0.86% &middot; &minus;0.86%</td><td class="l">State Bank of India &minus;1.52%</td></tr>
<tr><td class="l">Media &middot; <b>PSU Bank</b></td><td class="bad">&minus;1.12% &middot; <b>&minus;1.49%</b></td><td class="l"><b>PSU Bank was the day&rsquo;s worst</b></td></tr>
<tr><td class="l">India VIX</td><td class="l">13.10, <b>+1.18%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>The cleanest sector trends.</strong> <b>Pharma (+6.69%) and Healthcare (+6.17%) are the only indices up over twenty sessions</b>, and the only two up over five. Media (&minus;7.05%), Realty (&minus;7.00%) and PSU Bank (&minus;6.40%) are the weakest over the month.</p>
<p class="note"><strong>Institutional flows.</strong> <b>Foreign institutions were net buyers of &#8377;4,731 crore on Tuesday and domestic institutions net sellers of &#8377;2,094 crore.</b> <b>The five-session foreign sum turned positive at +&#8377;1,654 crore</b>, as 21 December&rsquo;s heavy selling dropped out of the window. The flow chart further down ends on Monday.</p>
<p class="note"><strong>Overseas.</strong> The S&amp;P 500 closed down 0.34% on Tuesday and the Nasdaq Composite down 0.61%; the Dow was flat. Brent crude was near $87 early on Wednesday, India time.</p>

<h3 class="sub" id="pre-gates">What the readings say on Wednesday morning</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">status</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>27.62%</b> above their 20-day average, against a prior-five mean of <b>33.43%</b> &mdash; <b>5.81 points below it</b></td><td class="l bad"><span>WEAK &middot; read only</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>MarketSmith reads Confirmed Uptrend</b> with two distribution days. <b>Our computed board reads Under Pressure</b> with three</td><td class="l bad"><span>SPLIT</span></td></tr>
<tr><td class="l"><b>The Nifty against its averages</b></td><td class="l"><b>1.96% under its 20-day</b> on our board; MarketSmith puts it 1.69% under its 21-day and 1.54% above its 50-day</td><td class="l bad"><span>UNDER</span></td></tr>
<tr><td class="l"><b>New entries</b></td><td class="l"><b>Paused by the owner since Tuesday 22 December</b>, until the owner says otherwise</td><td class="l bad"><span>PAUSED</span></td></tr>
</tbody></table></div>

<h3 class="sub" id="pre-entries">What Tuesday did at the broker, and what happens at Wednesday&rsquo;s open</h3>
<p class="sub">Read from the brokers during and after the session, not from our own records.</p>
<p class="note"><strong>Five holdings were sold at Tuesday&rsquo;s open</strong>, in each account where the stop had been broken on Monday&rsquo;s close. Every sell filled.</p>
<p class="note"><strong>No new position was opened on Tuesday.</strong> <b>Entries remain paused.</b> Idle cash was moved to the parking fund in the afternoon.</p>
<p class="note"><strong>Wednesday&rsquo;s open.</strong> <b>No holding closed below its structural stop on Tuesday, so nothing is due to be sold at the open.</b> Every holding keeps its live stop at the broker.</p>

<h3 class="sub" id="pre-scan">What the scan of Tuesday&rsquo;s close found</h3>
<p class="note"><strong>All six scanners ran on Tuesday&rsquo;s closing prices</strong>, early on Wednesday because Tuesday evening&rsquo;s run was cut short. <b>The daily scan covered 1,219 names and produced 55 actionable names</b>, against 54 on Monday; the weekly scan, the two fund scans and the reversal scan produced none. The 58 in the headline comes from the intraday scan, which is read by hand and not traded here.</p>
<p class="note"><strong>&#9888; Actionable means the chart passed, not that the name is ready to buy.</strong> <b>Most of these names have not been audited, and the last column says so.</b> A steady count while breadth keeps falling is not a stronger market.</p>
<p class="note"><strong>&#9888; Names already held appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>None of the table is to be bought</b>, and with entries paused nothing from it will be placed.</p>
<p class="note"><strong>&#9888; No opening quote is shown on this page</strong>; Wednesday&rsquo;s arrives before the open.</p>

<h3 class="sub" id="pre-ms">MarketSmith, Tuesday 29 December &mdash; read in full</h3>
<p class="note"><strong>&ldquo;Bears Strike on Expiry Day as Crude Spikes and Pharma Stocks Defy the Gloom.&rdquo;</strong> <b>Status unchanged: Confirmed Uptrend, now with two distribution days.</b> They point to Brent above $91, a weaker rupee and rising US yields, with PSU banks, media and realty leading the fall. The Nifty is 4.39% under its 52-week high; further weakness could test the 50-day average, they say.</p>
<p class="note"><strong>Their sector read.</strong> <b>Pharma, Financial Services, FMCG, Realty and Auto in confirmed uptrends; Bank, Media, IT and Consumer Durables under pressure; Energy in a rally attempt; Metal in a downtrend.</b> <b>Over five sessions</b> medical systems led, up 4.98%, ahead of computer networking (+3.12%) and oil and gas pipelines (+2.79%). <b>Groups climbing fastest over the quarter:</b> material handling (second, from eleventh), ethical drugs (third from nineteenth), internet retail (sixth from forty-seventh), specialty retail (eighth from sixteenth) and generic drugs (ninth from fifty-sixth).</p>
<p class="note"><strong>Their buy watchlist</strong> is unchanged: Aditya Infotech, Shivalik Bimetal, Rossell Techsys, Sedemac, Paras Defence, Aegis Logistics, Centum, Astra Microwave, Data Patterns, BHEL and Global Health. We do not buy from their lists in any case.</p>
<p class="note"><strong>Their model portfolio rose 0.36% and made no changes.</strong> Welspun Corp +2.56% and Groww +2.13% were the best; Tips Music &minus;1.80% the worst.</p>
<p class="note"><strong>Company news they carried.</strong> Solar Industries won export defence orders worth &#8377;3,400 crore over five years; Canara HSBC Life re-appointed its chief executive; Blue Dart received a tax show-cause notice proposing &#8377;136 crore of additions.</p>
"""

PREMARKET_2026_12_31 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Thursday 31 December, written off Wednesday&rsquo;s close. <strong>The Nifty 50 fell 0.78% to 25,078.65 after rising almost 0.9% in the morning.</strong> Volume was 63% above Tuesday&rsquo;s and MarketSmith counted a distribution day. <b>Smaller companies fell hardest: the Smallcap 100 lost 1.94%. Of the seventeen indices we read, only Realty finished higher, by 0.04%.</b></p>
<p class="sub"><strong>Breadth is read, not a gate.</strong> <b>23.23% of the scanned universe closes above its own 20-day average</b>, down from 27.62% on Tuesday and the lowest of the last ten readings. <b>Our own trend board reads the Nifty as Under Pressure; MarketSmith still says Confirmed Uptrend.</b> <b>New entries stay paused by the owner.</b> MarketSmith&rsquo;s pre-open note for Thursday is not in this page. <b>Nothing on this page is an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; The Nifty is close to its 50-day average</h3>
<p class="note"><strong>MarketSmith puts the Nifty 0.59% above its 50-day average and 2.26% under its 21-day.</strong> They call holding the 50-day on a closing basis crucial, and say a break on heavier volume could deepen the fall.</p>
<p class="note"><strong>Their status did not change: Confirmed Uptrend, two distribution days.</strong> Wednesday added one, and the one from 23 November expired after twenty-five sessions. <b>Our computed board counts three and reads Under Pressure.</b></p>
<p class="note"><strong>Pharma and Healthcare are still the only two of our seventeen indices in a confirmed uptrend.</strong> Midcap 150, Auto, FMCG, Energy, Metal and Media read Downtrend. <b>24% of the Nifty&rsquo;s members close above their own 20-day average</b>, against 86% thirty sessions ago.</p>

<h3 class="sub" id="pre-rotation">What Wednesday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 30 December.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>30 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Realty</b></td><td class="pass"><b>+0.04%</b></td><td class="l"><b>the only one higher</b></td></tr>
<tr><td class="l">IT &middot; PSU Bank &middot; Pharma</td><td class="bad">&minus;0.01% &middot; &minus;0.07% &middot; &minus;0.25%</td><td class="l">close to flat; Sun Pharma +1.79%</td></tr>
<tr><td class="l">Bank &middot; Healthcare &middot; Media</td><td class="bad">&minus;0.31% &middot; &minus;0.34% &middot; &minus;0.69%</td><td class="l">HDFC Bank &minus;2.23%</td></tr>
<tr><td class="l"><b>Nifty 50</b></td><td class="bad"><b>&minus;0.78%</b></td><td class="l"><b>25,078.65; high 25,496.30, low 25,027.25</b>. Power Grid +2.62% led; BSE &minus;6.30% was weakest</td></tr>
<tr><td class="l">Auto &middot; Midcap 150 &middot; Next 50</td><td class="bad">&minus;0.83% &middot; &minus;0.89% &middot; &minus;0.95%</td><td class="l"></td></tr>
<tr><td class="l">Energy &middot; Financial Services</td><td class="bad">&minus;1.15% &middot; &minus;1.46%</td><td class="l">Shriram Finance &minus;4.06%</td></tr>
<tr><td class="l">Consumer Durables &middot; FMCG</td><td class="bad">&minus;1.81% &middot; &minus;1.81%</td><td class="l">Tata Consumer &minus;3.52%</td></tr>
<tr><td class="l">Smallcap 100 &middot; <b>Metal</b></td><td class="bad">&minus;1.94% &middot; <b>&minus;2.24%</b></td><td class="l"><b>Metal was the day&rsquo;s worst</b></td></tr>
<tr><td class="l">India VIX</td><td class="l">13.39, <b>+2.21%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>The cleanest sector trends.</strong> <b>Pharma (+6.82%) and Healthcare (+6.51%) are the only indices up over twenty sessions</b>, and the only two up over five. Media (&minus;8.34%), Metal (&minus;7.18%) and FMCG (&minus;5.93%) are the weakest over the month.</p>
<p class="note"><strong>Institutional flows.</strong> <b>Foreign institutions were net sellers of &#8377;369 crore on Wednesday and domestic institutions net buyers of &#8377;2,479 crore.</b> The five-session foreign sum is +&#8377;3,819 crore, against +&#8377;1,654 crore on Tuesday.</p>
<p class="note"><strong>Overseas.</strong> US markets were still open when this was written, so Wednesday&rsquo;s US close is not in this page. The minutes of the last US Federal Reserve meeting were due the same evening.</p>

<h3 class="sub" id="pre-gates">What the readings say on Thursday morning</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">status</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>23.23%</b> above their 20-day average, against a prior-five mean of <b>31.08%</b> &mdash; <b>7.85 points below it</b></td><td class="l bad"><span>WEAK &middot; read only</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>MarketSmith reads Confirmed Uptrend</b> with two distribution days. <b>Our computed board reads Under Pressure</b> with three</td><td class="l bad"><span>SPLIT</span></td></tr>
<tr><td class="l"><b>The Nifty against its averages</b></td><td class="l"><b>2.24% under its 20-day</b> on our board; MarketSmith puts it 2.26% under its 21-day and 0.59% above its 50-day</td><td class="l bad"><span>UNDER</span></td></tr>
<tr><td class="l"><b>New entries</b></td><td class="l"><b>Paused by the owner since Tuesday 22 December</b>, until the owner says otherwise</td><td class="l bad"><span>PAUSED</span></td></tr>
</tbody></table></div>

<h3 class="sub" id="pre-entries">What Wednesday did at the broker</h3>
<p class="sub">Read from the brokers during and after the session, not from our own records.</p>
<p class="note"><strong>Ten holdings were sold on Wednesday and every sell filled.</strong> No new position was opened, and <b>entries remain paused</b>.</p>
<p class="note"><strong>SBC Exports was the day&rsquo;s sharpest fall among them.</strong> It dropped about 17% within minutes around 10:04, touched its 20% limit and closed 16.8% lower. No exchange filing explained it.</p>

<h3 class="sub" id="pre-scan">What the scan of Wednesday&rsquo;s close found</h3>
<p class="note"><strong>All six scanners ran on Wednesday&rsquo;s closing prices.</strong> <b>The daily scan covered 1,224 names and produced 43 actionable names</b>, against 55 on Tuesday; the weekly scan, the two fund scans and the reversal scan produced none.</p>
<p class="note"><strong>&#9888; Actionable means the chart passed, not that the name is ready to buy.</strong> <b>Most of these names have not been audited, and the last column says so.</b></p>
<p class="note"><strong>&#9888; Names already held appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>None of the table is to be bought</b>, and with entries paused nothing from it will be placed.</p>
<p class="note"><strong>&#9888; No opening quote is shown on this page</strong>; Thursday&rsquo;s arrives before the open.</p>

<h3 class="sub" id="pre-ms">MarketSmith, Wednesday 30 December &mdash; read in full</h3>
<p class="note"><strong>&ldquo;Bulls Lose Grip After Bright Start as Afternoon Selling Pushes Nifty Close to Support.&rdquo;</strong> They point to caution before the US Federal Reserve minutes, rising US yields and a weaker rupee at 93.65. The Nifty is 4.91% under its 52-week high.</p>
<p class="note"><strong>Their sector read.</strong> <b>Pharma, Financial Services, FMCG, Realty and Auto in confirmed uptrends; Bank, Media, IT and Consumer Durables under pressure; Energy in a rally attempt; Metal in a downtrend.</b> <b>Over five sessions</b> computer networking led, up 5.24%, ahead of security (+4.07%) and medical systems (+3.55%). <b>Groups climbing fastest over the quarter:</b> material handling (second, from eleventh), ethical drugs (fourth from nineteenth), internet retail (sixth from forty-seventh), specialty retail (seventh from sixteenth) and generic drugs (ninth from fifty-sixth).</p>
<p class="note"><strong>Their buy watchlist</strong> is unchanged: Aditya Infotech, Shivalik Bimetal, Rossell Techsys, Sedemac, Paras Defence, Aegis Logistics, Centum, Astra Microwave, Data Patterns, BHEL and Global Health. We do not buy from their lists in any case.</p>
<p class="note"><strong>Their model portfolio slipped 0.02% and made no changes.</strong> Groww +3.49% and Sona BLW +2.38% were the best; IGIL &minus;3.06% the worst.</p>
<p class="note"><strong>Company news they carried.</strong> Yes Bank&rsquo;s board approved a &#8377;53,180 crore capital infusion by SMBC, with an open offer at &#8377;22.1 a share; Surya Roshni won a &#8377;151.8 crore steel pipe order; Paras Healthcare will build a 500-bed hospital in Varanasi for &#8377;475 crore.</p>
"""

PREMARKET_2027_01_01 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Friday 1 January, written off Thursday&rsquo;s close. <strong>The Nifty 50 rose 0.92% to 25,309.90, its high of the day.</strong> It won back Wednesday&rsquo;s fall. <b>Fourteen of the seventeen indices we read finished higher, led by Metal at +2.15%.</b> Volume was 45.5% below Wednesday&rsquo;s, so MarketSmith says the gain lacked strong institutional conviction. <b>Indian markets trade as normal on Friday; US markets are shut for New Year&rsquo;s Day.</b></p>
<p class="sub"><strong>Breadth is read, not a gate.</strong> <b>28.16% of the scanned universe closes above its own 20-day average</b>, up from 23.23% on Wednesday. <b>Our own trend board still reads the Nifty as Under Pressure; MarketSmith says Confirmed Uptrend.</b> <b>New entries stay paused by the owner.</b> MarketSmith&rsquo;s pre-open note for Friday is not in this page. <b>Nothing on this page is an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; A good day on light volume, and still under the 20-day average</h3>
<p class="note"><strong>The Nifty is 1.45% under its 20-day average on our board.</strong> MarketSmith puts it 1.25% under its 21-day and 1.32% above its 50-day. They say a move above the 21-day on higher volume would strengthen the recovery, and a slip back towards the 50-day would keep the trend under pressure.</p>
<p class="note"><strong>Their status did not change: Confirmed Uptrend, two distribution days.</strong> They repeat that they may downgrade if the count rises or key support breaks. <b>Our computed board counts three.</b></p>
<p class="note"><strong>Pharma and Healthcare are still our only two confirmed uptrends, and both fell on Thursday.</strong> Midcap 150, Auto, FMCG, Energy, Metal and Media read Downtrend. <b>30% of the Nifty&rsquo;s members close above their own 20-day average</b>, against 80% thirty sessions ago.</p>

<h3 class="sub" id="pre-rotation">What Thursday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 31 December.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>31 Dec move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Metal</b> &middot; Realty</td><td class="pass"><b>+2.15%</b> &middot; +1.98%</td><td class="l"><b>Metal went from Wednesday&rsquo;s worst to Thursday&rsquo;s best</b>; Hindalco +3.87%</td></tr>
<tr><td class="l">Auto &middot; Financial Services</td><td class="pass">+1.46% &middot; +1.29%</td><td class="l">Bajaj Auto +4.23%, Shriram Finance +2.91%</td></tr>
<tr><td class="l">Energy &middot; FMCG &middot; IT</td><td class="pass">+1.17% &middot; +1.12% &middot; +1.09%</td><td class="l">TCS +3.56%, Tata Consumer +2.45%</td></tr>
<tr><td class="l">Next 50 &middot; <b>Nifty 50</b></td><td class="pass">+0.96% &middot; <b>+0.92%</b></td><td class="l"><b>25,309.90; high 25,309.90, low 25,045.10</b>. BSE +4.64% led; UltraTech &minus;3.38% was weakest</td></tr>
<tr><td class="l">Midcap 150 &middot; Bank &middot; Smallcap 100</td><td class="pass">+0.73% &middot; +0.49% &middot; +0.33%</td><td class="l">smaller companies rose less than large ones</td></tr>
<tr><td class="l">Media &middot; PSU Bank</td><td class="pass">+0.23% &middot; +0.06%</td><td class="l"></td></tr>
<tr><td class="l">Consumer Durables &middot; Healthcare &middot; <b>Pharma</b></td><td class="bad">&minus;0.46% &middot; &minus;0.57% &middot; <b>&minus;1.05%</b></td><td class="l">the only three lower; Sun Pharma &minus;3.18%, Titan &minus;1.55%</td></tr>
<tr><td class="l">India VIX</td><td class="l">13.37, <b>&minus;0.17%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>Institutional flows.</strong> <b>Foreign institutions were net buyers of &#8377;1,493 crore on Thursday and domestic institutions net buyers of &#8377;1,282 crore.</b> The five-session foreign sum is +&#8377;5,297 crore, against +&#8377;3,819 crore on Wednesday.</p>
<p class="note"><strong>Overseas.</strong> US shares fell for a third day on Wednesday: the S&amp;P 500 lost 0.84% to 7,331.44 and the Nasdaq Composite 0.83%, after US Federal Reserve minutes pointed to more rate rises. Thursday&rsquo;s US session was still open when this was written.</p>

<h3 class="sub" id="pre-gates">What the readings say on Friday morning</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">status</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>28.16%</b> above their 20-day average, against a prior-five mean of <b>29.31%</b> &mdash; <b>1.15 points below it</b></td><td class="l bad"><span>WEAK &middot; read only</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>MarketSmith reads Confirmed Uptrend</b> with two distribution days. <b>Our computed board reads Under Pressure</b> with three</td><td class="l bad"><span>SPLIT</span></td></tr>
<tr><td class="l"><b>The Nifty against its averages</b></td><td class="l"><b>1.45% under its 20-day</b> on our board; MarketSmith puts it 1.25% under its 21-day and 1.32% above its 50-day</td><td class="l bad"><span>UNDER</span></td></tr>
<tr><td class="l"><b>New entries</b></td><td class="l"><b>Paused by the owner since Tuesday 22 December</b>, until the owner says otherwise</td><td class="l bad"><span>PAUSED</span></td></tr>
</tbody></table></div>

<h3 class="sub" id="pre-entries">What Thursday did at the broker</h3>
<p class="sub">Read from the brokers during and after the session, not from our own records.</p>
<p class="note"><strong>Five holdings were sold on Thursday and every sell filled.</strong> No new position was opened, and <b>entries remain paused</b>.</p>

<h3 class="sub" id="pre-scan">What the scan of Thursday&rsquo;s close found</h3>
<p class="note"><strong>The daily scan covered 1,228 names and produced 38 actionable names</strong>, against 43 on Wednesday. <b>The weekly scan and the two fund scans produced none.</b></p>
<p class="note"><strong>&#9888; Actionable means the chart passed, not that the name is ready to buy.</strong> <b>Most of these names have not been audited, and the last column says so.</b></p>
<p class="note"><strong>&#9888; Names already held appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>None of the table is to be bought</b>, and with entries paused nothing from it will be placed.</p>
<p class="note"><strong>&#9888; No opening quote is shown on this page</strong>; Friday&rsquo;s arrives before the open.</p>

<h3 class="sub" id="pre-ms">MarketSmith, Thursday 31 December &mdash; read in full</h3>
<p class="note"><strong>&ldquo;Bulls Ring Out the Year as Metals Shine and Nifty Closes at Day&rsquo;s High.&rdquo;</strong> They credit a rally in copper after US tariffs on refined copper imports, and buying in realty, auto and financial shares. 36 of the Nifty&rsquo;s stocks rose and 14 fell. The Nifty is 4.03% under its 52-week high.</p>
<p class="note"><strong>Their sector read.</strong> <b>Pharma, Financial Services, Realty and Auto in confirmed uptrends; Bank, Media, IT and FMCG under pressure; Energy, Metal and Consumer Durables in downtrends.</b> FMCG slipped from a confirmed uptrend, and Consumer Durables and Energy each moved down to a downtrend. <b>Over five sessions</b> computer networking led, up 2.22%, ahead of machine tools (+1.98%) and advertising (+1.96%). <b>Groups climbing fastest over the quarter:</b> material handling (first, from eleventh), ethical drugs (fourth from nineteenth), internet retail (fifth from forty-seventh), specialty retail (sixth from sixteenth) and generic drugs (ninth from fifty-sixth).</p>
<p class="note"><strong>Their buy watchlist</strong> is unchanged: Aditya Infotech, Shivalik Bimetal, Rossell Techsys, Sedemac, Paras Defence, Aegis Logistics, Centum, Astra Microwave, Data Patterns, BHEL and Global Health. We do not buy from their lists in any case.</p>
<p class="note"><strong>Their model portfolio rose 0.31% and they removed Paras Defence</strong>, ten days after adding it, at a loss of about 10%. Vijaya Diagnostic +3.97% and ACE +3.10% were the best; Navin Fluorine &minus;4.05% the worst.</p>
<p class="note"><strong>Company news they carried.</strong> Transrail Lighting won orders worth &#8377;674 crore; Data Patterns won a &#8377;148.17 crore radar order; Enviro Infra won a &#8377;170 crore water project; Rajesh Power signed a &#8377;3,436 crore agreement with the Gujarat government; HDFC Life received a &#8377;143.62 crore GST demand for FY23.</p>
"""

PREMARKET_2027_01_04 = """<h2 id="pre-session-read">Pre-session read</h2>
<p class="lead">Monday 4 January, written off Friday&rsquo;s close. <strong>The Nifty 50 slipped 0.14% to 25,275.50 on the first session of 2027.</strong> It opened 0.41% lower after oil jumped and US shares fell, then won most of that back. <b>Three of the seventeen indices we read finished higher: Auto, FMCG and the Smallcap 100.</b> Volume was 36.5% below Thursday&rsquo;s, so MarketSmith reads a lack of conviction on either side.</p>
<p class="sub"><strong>Breadth is read, not a gate.</strong> <b>32.09% of the scanned universe closes above its own 20-day average</b>, up from 28.16% on Thursday and 23.23% on Wednesday. <b>It is above the mean of its last five readings for the first time in the ten shown.</b> <b>Our own trend board still reads the Nifty as Under Pressure; MarketSmith says Confirmed Uptrend.</b> <b>New entries stay paused by the owner.</b> MarketSmith&rsquo;s pre-open note for Monday is not in this page. <b>Nothing on this page is an instruction to buy.</b></p>

<h3 class="sub" id="pre-divergence">&#9888; More shares are recovering, but the Nifty is still under its 20-day average</h3>
<p class="note"><strong>The Nifty is 0.99% under its 20-day average on our board.</strong> MarketSmith puts it 1.32% under its 21-day and 0.99% above its 50-day. They say a close above the 21-day on higher volume would revive the recovery, and a decisive break below the 50-day would weaken the trend.</p>
<p class="note"><strong>Their status did not change: Confirmed Uptrend, two distribution days.</strong> They repeat that they may downgrade if the count rises or key support breaks. <b>Our computed board counts three.</b></p>
<p class="note"><strong>Pharma and Healthcare are still our only two confirmed uptrends.</strong> Midcap 150, Auto, FMCG, Energy, Metal and Media read Downtrend. <b>30% of the Nifty&rsquo;s members close above their own 20-day average</b>, against 84% thirty sessions ago.</p>

<h3 class="sub" id="pre-rotation">What Friday actually did, across the full board</h3>
<p class="sub">All seventeen indices read from the exchange archive and stamped 1 January.</p>
<div class="scroll"><table><thead><tr><th class="l">index</th><th>1 Jan move</th><th class="l">note</th></tr></thead><tbody>
<tr><td class="l"><b>Auto</b> &middot; FMCG &middot; Smallcap 100</td><td class="pass"><b>+0.51%</b> &middot; +0.40% &middot; +0.07%</td><td class="l"><b>the only three higher</b>; Eicher Motors +4.25%, Nestle India +2.04%</td></tr>
<tr><td class="l">Consumer Durables &middot; <b>Nifty 50</b></td><td class="bad">&minus;0.01% &middot; <b>&minus;0.14%</b></td><td class="l"><b>25,275.50; high 25,339.95, low 25,138.80</b>. SBI Life &minus;2.74% was weakest</td></tr>
<tr><td class="l">Midcap 150 &middot; Financial Services &middot; Bank</td><td class="bad">&minus;0.16% &middot; &minus;0.17% &middot; &minus;0.19%</td><td class="l">Axis Bank +1.53%, State Bank of India &minus;1.20%</td></tr>
<tr><td class="l">Healthcare &middot; Pharma &middot; Next 50</td><td class="bad">&minus;0.23% &middot; &minus;0.25% &middot; &minus;0.26%</td><td class="l">Cipla &minus;1.74%</td></tr>
<tr><td class="l">Media &middot; Energy &middot; IT</td><td class="bad">&minus;0.33% &middot; &minus;0.51% &middot; &minus;0.65%</td><td class="l"></td></tr>
<tr><td class="l">Metal &middot; PSU Bank &middot; <b>Realty</b></td><td class="bad">&minus;0.80% &middot; &minus;0.96% &middot; <b>&minus;0.97%</b></td><td class="l">Metal and Realty had led Thursday&rsquo;s rise</td></tr>
<tr><td class="l">India VIX</td><td class="l">13.28, <b>&minus;0.62%</b></td><td class="l"><b>deliberately kept off the sector chart</b>, it is not a sector</td></tr>
</tbody></table></div>
<p class="note"><strong>The cleanest sector trends.</strong> Over twenty sessions <b>Pharma (+4.42%) and Healthcare (+3.87%) still lead</b>, though Pharma has slipped 0.84% over the last five.</p>
<p class="note"><strong>Institutional flows.</strong> <b>Foreign institutions were net sellers of &#8377;684 crore on Friday and domestic institutions net sellers of &#8377;1,216 crore.</b> The five-session foreign sum is +&#8377;6,469 crore, against +&#8377;5,297 crore on Thursday.</p>
<p class="note"><strong>Overseas.</strong> US markets were shut on Friday for New Year&rsquo;s Day. On Thursday the S&amp;P 500 lost 0.90% to 7,265.61, a fourth straight fall. Brent crude jumped 7.1% to $90.33 on reports of possible new US strikes on Iran, and the US 10-year yield rose to 5.20%. <b>Two days of weekend news sit between this page and the open.</b></p>

<h3 class="sub" id="pre-gates">What the readings say on Monday morning</h3>
<div class="scroll"><table><thead><tr><th class="l">reading</th><th class="l">value</th><th class="l">status</th></tr></thead><tbody>
<tr><td class="l"><b>Market breadth</b>, whole scanned universe</td><td class="l"><b>32.09%</b> above their 20-day average, against a prior-five mean of <b>27.96%</b> &mdash; <b>4.13 points above it</b></td><td class="l"><span>RISING &middot; read only</span></td></tr>
<tr><td class="l"><b>The index trend</b></td><td class="l"><b>MarketSmith reads Confirmed Uptrend</b> with two distribution days. <b>Our computed board reads Under Pressure</b> with three</td><td class="l bad"><span>SPLIT</span></td></tr>
<tr><td class="l"><b>The Nifty against its averages</b></td><td class="l"><b>0.99% under its 20-day</b> on our board; MarketSmith puts it 1.32% under its 21-day and 0.99% above its 50-day</td><td class="l bad"><span>UNDER</span></td></tr>
<tr><td class="l"><b>New entries</b></td><td class="l"><b>Paused by the owner since Tuesday 22 December</b>, until the owner says otherwise</td><td class="l bad"><span>PAUSED</span></td></tr>
</tbody></table></div>

<h3 class="sub" id="pre-entries">What Friday did at the broker</h3>
<p class="note"><strong>No order was placed on Friday.</strong> Nothing was bought or sold, and <b>entries remain paused</b>.</p>

<h3 class="sub" id="pre-scan">What the scan of Friday&rsquo;s close found</h3>
<p class="note"><strong>The daily scan covered 1,232 names and produced 37 actionable names</strong>, against 38 on Thursday. <b>The weekly scan, the two fund scans and the reversal scan produced none.</b></p>
<p class="note"><strong>&#9888; Actionable means the chart passed, not that the name is ready to buy.</strong> <b>Most of these names have not been audited, and the last column says so.</b></p>
<p class="note"><strong>&#9888; Names already held appear in the setup tables</strong> with an entry, a stop and a size as though they were new. <b>None of the table is to be bought</b>, and with entries paused nothing from it will be placed.</p>
<p class="note"><strong>&#9888; No opening quote is shown on this page</strong>; Monday&rsquo;s arrives before the open.</p>

<h3 class="sub" id="pre-ms">MarketSmith, Friday 1 January &mdash; read in full</h3>
<p class="note"><strong>&ldquo;Crude Spike Sours New Year Debut as Nifty Clings to Key Support Zone.&rdquo;</strong> They blame crude above $90 a barrel on renewed tension between the United States and Iran. 21 of the Nifty&rsquo;s stocks rose and 28 fell. The Nifty is 4.16% under its 52-week high.</p>
<p class="note"><strong>Their sector read is unchanged from Thursday.</strong> <b>Pharma, Financial Services, Realty and Auto in confirmed uptrends; Bank, Media, IT and FMCG under pressure; Energy, Metal and Consumer Durables in downtrends.</b> <b>Over five sessions</b> material handling led, up 5.04%, ahead of security (+5.03%) and specialty retail (+3.65%). <b>Groups climbing fastest over the quarter:</b> material handling (second, from eleventh), ethical drugs (third from nineteenth), internet retail (fifth from forty-seventh), specialty retail (seventh from sixteenth) and generic drugs (ninth from fifty-sixth).</p>
<p class="note"><strong>Their buy watchlist</strong> dropped Paras Defence. It now lists Aditya Infotech, Shivalik Bimetal, Rossell Techsys, Sedemac, Aegis Logistics, Centum, Astra Microwave, Data Patterns, BHEL and Global Health. We do not buy from their lists in any case.</p>
<p class="note"><strong>Their model portfolio gained 1.09% over the week</strong>, while the Nifty slipped 0.02%. Trent +6.60% and Sona BLW +5.27% were the best; Navin Fluorine &minus;6.80% the worst. Paras Defence was their only change.</p>
<p class="note"><strong>Company news they carried.</strong> KPI Green won a 500 MW solar contract from NTPC; Alembic Pharmaceuticals got a tentative US approval for its generic of Ibrance; Fischer Medical won an order worth at least $25 million for 50 MRI systems.</p>
"""

BY_DAY: dict[str, str] = {
    "2026-11-12": PREMARKET_2026_11_12,
    "2026-11-16": PREMARKET_2026_11_16,
    "2026-11-17": PREMARKET_2026_11_17,
    "2026-11-18": PREMARKET_2026_11_18,
    "2026-11-19": PREMARKET_2026_11_19,
    "2026-11-20": PREMARKET_2026_11_20,
    "2026-11-23": PREMARKET_2026_11_23,
    # 24 Nov was an NSE holiday; the 25th is built on the 23rd's close.
    "2026-11-25": PREMARKET_2026_11_25,
    "2026-11-26": PREMARKET_2026_11_26,
    "2026-11-27": PREMARKET_2026_11_27,
    "2026-11-30": PREMARKET_2026_11_30,
    "2026-12-01": PREMARKET_2026_12_01,
    "2026-12-02": PREMARKET_2026_12_02,
    "2026-12-03": PREMARKET_2026_12_03,
    "2026-12-04": PREMARKET_2026_12_04,
    "2026-12-07": PREMARKET_2026_12_07,
    "2026-12-08": PREMARKET_2026_12_08,
    # No pre-session read was written for 9 Dec; the 10th is built on the 9th's close.
    "2026-12-10": PREMARKET_2026_12_10,
    "2026-12-11": PREMARKET_2026_12_11,
    "2026-12-14": PREMARKET_2026_12_14,
    "2026-12-15": PREMARKET_2026_12_15,
    "2026-12-16": PREMARKET_2026_12_16,
    "2026-12-17": PREMARKET_2026_12_17,
    "2026-12-18": PREMARKET_2026_12_18,
    "2026-12-21": PREMARKET_2026_12_21,
    "2026-12-22": PREMARKET_2026_12_22,
    "2026-12-23": PREMARKET_2026_12_23,
    "2026-12-24": PREMARKET_2026_12_24,
    # 25 Dec was an NSE holiday and 26-27 a weekend; the 28th is built on the 24th's close.
    "2026-12-28": PREMARKET_2026_12_28,
    "2026-12-29": PREMARKET_2026_12_29,
    "2026-12-30": PREMARKET_2026_12_30,
    "2026-12-31": PREMARKET_2026_12_31,
    "2027-01-01": PREMARKET_2027_01_01,
    # Built on Friday 1 Jan's close; 2-3 Jan a weekend.
    "2027-01-04": PREMARKET_2027_01_04,
}


def main() -> int:
    day = sys.argv[1] if len(sys.argv) > 1 else ""
    if day not in BY_DAY:
        print(f"no pre-session read written for {day!r}; known: {', '.join(sorted(BY_DAY))}")
        return 1
    print(f"{day}: pre-session read")
    write(day, BY_DAY[day])
    return 0


if __name__ == "__main__":
    sys.exit(main())
