#!/usr/bin/env python3
"""The hand-written IPO review, as the report's own components.

The analysis is a person's work — sources read, numbers checked, a call made
per issue (`cortex/checklists/ipo_checklist.md`). What this file removes is the
*typing* of the HTML: the data sits in `IPOS` below, and the section is emitted
with the same cards, gate-style badges and bars the scanner sections use, so
the review does not look like a different website.

    python3 ipo_review.py 2026-09-23

writes `extras/<date>_ipo_review.html` (standalone) and splices the section
into `overrides/<date>.html` between the IPO board and the exchange filings —
the override the mirror publishes over the dyno's copy.

GMP is the grey-market premium on the morning of writing; **expected listing is
GMP% minus 2.6 points**, the overstatement `backtest_gmp` measured over 295
listings (r = 0.87). A zero GMP has averaged -6.6%.
"""

from __future__ import annotations

import html
import re
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OVERSTATEMENT = 2.6


@dataclass(frozen=True)
class IPO:
    name: str
    call: str
    tone: str                 # pass / warn / fail
    dates: str
    band: str
    size: str
    split: str                # fresh / OFS
    gmp: str
    gmp_pct: float
    expected: str
    apply_as: str
    horizon: str
    book: str
    stats: tuple[tuple[str, str], ...] = ()
    note: str = ""
    flags: tuple[tuple[str, str], ...] = field(default_factory=tuple)  # (label, tone)


def card(ipo: IPO) -> str:
    """One issue as a panel: the call, the GMP against the board's best, the case."""
    e = html.escape
    fill = max(0, min(100, int(ipo.gmp_pct / 35 * 100)))
    bar = (
        f'<div class="bar"><div class="barhead"><span>expected listing</span>'
        f'<b class="{ipo.tone}">{e(ipo.expected)}</b></div>'
        f'<div class="track"><div class="fill {ipo.tone}" style="width:{fill}%"></div></div>'
        f'<div class="barfoot"><span>GMP {e(ipo.gmp)} · {ipo.gmp_pct:+.1f}% '
        f'· less the {OVERSTATEMENT} pt overstatement</span></div></div>'
    )
    flags = (
        '<div class="dots">'
        + "".join(f'<span class="dot {t}">{e(l)}</span>' for l, t in ipo.flags)
        + "</div>"
        if ipo.flags
        else ""
    )
    stats = (
        '<dl class="stats">'
        + "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in ipo.stats)
        + "</dl>"
        if ipo.stats
        else ""
    )
    return (
        f'<article class="card"><header><h3>{e(ipo.name)}</h3>'
        f'<span class="badge {ipo.tone}">{e(ipo.call)}</span></header>'
        f'<p class="meta">{e(ipo.dates)} · band {e(ipo.band)} · {e(ipo.size)} · {e(ipo.split)}</p>'
        f"{flags}{bar}{stats}"
        f'<p class="cardnote">{ipo.note}</p></article>'
    )


def row(ipo: IPO) -> str:
    e = html.escape
    bar = max(0, min(100, int(ipo.gmp_pct / 35 * 100)))
    return (
        f'<tr><td class="l">{e(ipo.name)}</td>'
        f'<td class="{ipo.tone} l"><span>{e(ipo.call)}</span></td>'
        f"<td>{e(ipo.gmp)}</td>"
        f'<td class="{ipo.tone}"><span class="cellbar" style="--w:{bar}%">'
        f"{ipo.gmp_pct:+.1f}%</span></td>"
        f'<td class="{ipo.tone}">{e(ipo.expected)}</td>'
        f'<td class="l">{e(ipo.apply_as)}</td>'
        f'<td class="l">{e(ipo.horizon)}</td>'
        f'<td class="l">{e(ipo.book)}</td></tr>'
    )


def section(ipos: list[IPO], lead: str, footnote: str, addendum: str = "") -> str:
    head = (
        '<tr><th class="l">IPO</th><th class="l">call</th><th>GMP</th><th>GMP %</th>'
        '<th>expected listing</th><th class="l">apply as</th><th class="l">horizon</th>'
        '<th class="l">book</th></tr>'
    )
    return (
        '<h2 id="ipo-review">IPO review — apply, skip, avoid</h2>'
        f'<p class="lead">{lead}</p>'
        f'<div class="scroll"><table><thead>{head}</thead><tbody>'
        + "".join(row(i) for i in ipos)
        + "</tbody></table></div>"
        f'<p class="sub">{footnote}</p>'
        '<div class="cards">' + "".join(card(i) for i in ipos) + "</div>"
        + addendum
    )


def _anchor(page: str, slug: str) -> int:
    """Where a section with this id begins, whatever element carries it.

    The renderer opens a section with ``<h2 id="...">`` normally and with
    ``<details class="folded" id="...">`` when the section is collapsed. This
    splice looked for the ``<h2>`` form alone, so the day Exchange filings
    became a fold, ``ipo_review.py`` exited 1 and the hand-written review
    silently stopped being published -- behind a green mirror, because the
    splice step is continue-on-error.

    Matched on the id rather than on the element, which is the thing that is
    actually stable: the slug comes from the section's title and the tag around
    it is a presentation decision.
    """
    match = re.search(rf'<(?:h2|details)[^>]*\bid="{re.escape(slug)}"', page)
    return match.start() if match else -1


def _style(day: str) -> str:
    """The report's own stylesheet, so the standalone page is not a different site.

    Taken from the day's override when the report has been mirrored, and from
    the most recent earlier override when it has not — the theme does not
    change between days, and the review is written before the 18:00 build far
    more often than after it.
    """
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

    **Both halves say what they did.** Until 2026-09-25 this wrote neither file
    when the day's override was absent — which is every morning before the
    18:00 build — and printed the same success line as a run that wrote both.
    A review was composed, the command reported thirteen issues written, and
    the directory was empty.
    """
    standalone = ROOT / "extras" / f"{day}_ipo_review.html"
    standalone.write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>IPO review — {day}</title>{_style(day)}</head><body>"
        f'<div class="wrap"><p class="eyebrow">equity-service · cortex · {day}</p>'
        f"{markup}"
        "<footer>Hand-written under <code>cortex/checklists/ipo_checklist.md</code>. "
        f'Also a section of <a href="{day}.html#ipo-review">the day\'s report</a>.'
        "</footer></div></body></html>",
        encoding="utf-8",
    )
    print(f"  wrote extras/{standalone.name}")

    override = ROOT / "overrides" / f"{day}.html"
    if not override.exists():
        print(
            f"  overrides/{day}.html does not exist yet — the report builds at 18:00 IST.\n"
            f"  Re-run this after mirroring to splice the section into it."
        )
        return
    page = override.read_text(encoding="utf-8")
    start = _anchor(page, "ipo-review")
    end = _anchor(page, "exchange-filings")
    if end < 0:
        raise SystemExit(
            "no exchange-filings anchor in the override; the renderer's section "
            "markup has changed and the review has nowhere to go"
        )
    page = (page[:start] if start >= 0 else page[:end]) + markup + page[end:]
    if 'href="#ipo-review"' not in page:
        page = page.replace(
            '<a href="#ipos---mainboard">IPOs — mainboard</a>',
            '<a href="#ipos---mainboard">IPOs — mainboard</a>'
            '<a href="#ipo-review">IPO review</a>',
        )
    override.write_text(page, encoding="utf-8")
    print(f"  spliced the section into overrides/{override.name}")


# ── 23 September 2026 ───────────────────────────────────────────────────────
# Sources: Trendlyne (detail pages + research-report list), Chittorgarh, IPO
# Watch GMP board (07:50), Value Research, anchor circulars, independent
# reviews. Brokerage "Subscribe" notes cover nearly every issue and are not a
# signal; a Neutral or an Avoid from any house is.

IPOS_2026_09_23 = [
    IPO(
        name="Adroit Industries", call="APPLY", tone="pass",
        dates="23–25 Sep", band="₹134", size="₹151 Cr", split="88% fresh / 12% OFS",
        gmp="₹34", gmp_pct=25.4, expected="~+23%",
        apply_as="sHNI ₹2–10L (applied)", horizon="Listing-day sell; hold a tranche if QIB ≥ 5x",
        book="day 1: 1.1x · retail 1.69x · QIB 0",
        flags=(("best of the board", "pass"), ("small issue", "warn"), ("QIB 0 on day 1", "warn")),
        stats=(("P/E post", "23.0x"), ("RoE", "22.5%"), ("D/E", "0.41"),
               ("EBITDA margin", "27.7%"), ("retail slice", "₹53 Cr"), ("odds at 20x", "~5%")),
        note=(
            "Sixty-year driveline maker — propeller shafts, Dewas MP, >90% exports to 32 "
            "countries. FY24→FY26 revenue 125→143 Cr, PAT 14.5→26.2 Cr (+44%), EBITDA margin "
            "23.7→27.7% against 11–16% for GNA Axles, Talbros and Hindustan Hardy; 88% fresh, "
            "into Dewas and Pithampur capex. Anchors ₹45.2 Cr from six domestic AIFs (Abakkus "
            "₹10 Cr, Chhattisgarh Investments ₹10 Cr, Valour ₹7.5 Cr, Cognizant Capital ₹7.5 Cr, "
            "Aarth ₹5.2 Cr, Fortune Hands ₹5 Cr) — no mutual fund, which is adequate rather than "
            "a stamp. Risks: top-10 customers 67% of revenue, top-10 suppliers 92% of purchases, "
            "US concentration, 237-day working capital, borrowings 8→52 Cr in a year. "
            "What flips the call: QIB under 1x at Friday's close with retail above 5x is the "
            "weak-listing pattern — sell the whole allotment at the open."
        ),
    ),
    IPO(
        name="Moneyview", call="APPLY", tone="pass",
        dates="24–28 Sep", band="₹34", size="₹1,092 Cr", split="69% fresh / 31% OFS",
        gmp="₹11", gmp_pct=32.4, expected="~+30%",
        apply_as="Retail 1 lot + sHNI ₹2L", horizon="Sell 70% on listing; hold 30% only on clean Q2 credit costs",
        book="opens 24th · anchor book 23rd",
        flags=(("highest GMP", "pass"), ("RBI/DLG risk", "fail"), ("big retail slice", "pass")),
        stats=(("P/E FY26", "21.5x"), ("P/E annualised", "8.6x"), ("P/B", "2.6"),
               ("managed AUM", "₹21,380 Cr"), ("retail slice", "₹382 Cr"), ("promoters post", "20%")),
        note=(
            "Digital personal-loan platform: 140M registered users, 9.7M monetised, 48 lending "
            "partners. FY26 revenue +43% to 3,404 Cr but PAT +1% to 243 Cr — the margin "
            "compression is the number to understand, and the June quarter (PAT 174 Cr) says it "
            "may have turned; expenses fell 56%→35% of income FY24→FY26. Lead managers Axis, "
            "BofA, IIFL, Kotak. Risks: the default-loss-guarantee model is exactly where RBI has "
            "been tightening; unsecured book; top-10 partners 37% of revenue; no NPA or "
            "credit-cost disclosure in the summaries; 31% OFS; the issue was trimmed to a ~$624M "
            "valuation. As a hold this is a regulatory bet; as a listing trade it is the "
            "strongest here. Read tonight's anchor list — domestic mutual funds would de-risk it."
        ),
    ),
    IPO(
        name="Orient Cables", call="APPLY", tone="pass",
        dates="25–29 Sep", band="₹272", size="₹552 Cr", split="58% fresh / 42% OFS",
        gmp="₹34", gmp_pct=12.5, expected="~+10%",
        apply_as="Retail 1 lot; sHNI if GMP ≥ ₹30 on day 3", horizon="Sell half on listing, hold half",
        book="anchor 24 Sep · retail ₹193 Cr",
        flags=(("sector IMPROVING on our RRG", "pass"), ("PAT flat on +42% revenue", "warn")),
        stats=(("P/E post", "23.6x"), ("RoE", "25.8%"), ("D/E", "0.95"),
               ("market share", "22.9%"), ("peers", "12–16x"), ("promoters post", "82%")),
        note=(
            "#4 in networking cables — broadband, telecom, data centres, e-mobility. FY26 revenue "
            "+42% to 1,182 Cr, PAT flat at 54 Cr as copper pass-through took the margin 6.4→4.6%; "
            "the June-26 quarter recovered to PAT 33 Cr and EBITDA 11.2%, which is the question "
            "answered if it holds. ₹155 Cr of proceeds to debt, ₹92 Cr capex; JM + IIFL. "
            "Electrical/power equipment is IMPROVING on our own RRG at rank 29 — the one issue "
            "here in a sector the scan likes. 42% OFS is the caveat."
        ),
    ),
    IPO(
        name="A-One Steels", call="APPLY, small", tone="pass",
        dates="24–28 Sep", band="₹405", size="₹405 Cr", split="88% fresh / 12% OFS",
        gmp="₹50", gmp_pct=12.3, expected="~+10%",
        apply_as="Retail 1 lot only", horizon="Listing-day sell, no hold",
        book="anchor 23 Sep · no names published",
        flags=(("one-year PAT jump", "warn"), ("OCF −40%", "fail")),
        stats=(("P/E post", "24.6x"), ("RoE", "14.7%"), ("D/E", "1.17"),
               ("capacity", "1.73 MTPA"), ("peers", "17–21x"), ("to debt", "₹250 Cr")),
        note=(
            "Southern integrated steel, six plants in Karnataka and Andhra, green power under "
            "15–25-year PPAs. FY26 revenue 4,202 Cr (+18%), PAT 7.7→127 Cr as EBITDA margin went "
            "4.9→7.3%. Against it: the profit jump is one year old, operating cash flow fell ~40% "
            "to 63 Cr — profit quality unproven — and recent steel listings trade at 17–21x. "
            "PL Capital + Khambatta. One retail lot for the pop; it will trade on steel prices, "
            "not on this IPO."
        ),
    ),
    IPO(
        name="ArMee Infotech", call="SKIP", tone="warn",
        dates="23–25 Sep", band="₹375", size="₹300 Cr", split="fresh-heavy",
        gmp="₹46", gmp_pct=12.3, expected="~+10%",
        apply_as="—", horizon="—",
        book="quota retail 52.5% / NII 22.5% / QIB 25%",
        flags=(("retail-heavy quota", "fail"), ("PAT below FY24", "fail"), ("RoCE 57→24%", "fail")),
        stats=(("P/E", "26.2x"), ("PAT margin", "3.3%"), ("borrowings", "48→174 Cr"),
               ("contingent liab.", "₹129 Cr"), ("bankers' record", "7 of 9 below issue")),
        note=(
            "IT infrastructure and managed services for government and PSU clients, Ahmedabad, "
            "plus a renewable sideline. FY26 revenue 1,410 Cr (+7%), PAT 45 Cr — below FY24's "
            "50 Cr; RoE 71→29% in two years; rising receivables. 26x for a 3%-margin government "
            "contractor. The quota structure is the tell: a 52.5% retail slice against 25% QIB "
            "says the bankers do not expect institutions to fill it, and their last nine issues "
            "saw seven list below price. Ventura says Subscribe; the structure says otherwise."
        ),
    ),
    IPO(
        name="German Green Steel", call="SKIP — watch after listing", tone="warn",
        dates="25–29 Sep", band="₹139", size="₹304 Cr", split="95% fresh / 5% OFS",
        gmp="₹15", gmp_pct=10.8, expected="~+8%",
        apply_as="—", horizon="Buy post-listing only at/below book, if steel holds",
        book="anchor 24 Sep · Systematix, IIFL, CLSA",
        flags=(("cheapest on the board", "pass"), ("commodity, regional", "warn")),
        stats=(("P/E", "13.1x"), ("P/B", "0.67"), ("RoE", "18.9%"),
               ("D/E", "0.79"), ("to capacity", "₹226 Cr")),
        note=(
            "TMT bars, billets and sponge iron, Kutch. FY26 revenue 1,685 Cr (+11%), PAT 80 Cr "
            "(+33%), EBITDA 9.9%; ₹226 Cr into capacity plus a hybrid wind and solar plant. The "
            "only issue here below book value, and the only one whose price does not assume the "
            "cycle continues. But it is a regional commodity steelmaker and an 8% expected "
            "listing gain is not worth the lock-up. If the 24th's anchor list carries real "
            "institutions — CLSA is on the book — a single retail lot becomes reasonable."
        ),
    ),
    IPO(
        name="Swastika Infra", call="SKIP — revisit", tone="warn",
        dates="23–25 Sep", band="₹185", size="₹161 Cr", split="80% fresh / 20% OFS",
        gmp="₹8", gmp_pct=4.3, expected="~+2%",
        apply_as="—", horizon="Post-listing study if the order book converts",
        book="—",
        flags=(("real growth", "pass"), ("contingent liab. 43% of cap", "fail")),
        stats=(("P/E", "15.2x"), ("RoNW", "35.4%"), ("order book", "₹917 Cr"),
               ("book/revenue", "1.8x"), ("contingent liab.", "₹273 Cr"), ("market cap", "₹631 Cr")),
        note=(
            "Power transmission and distribution EPC, Rajasthan-heavy. Revenue 211→506 Cr and "
            "PAT 14→41 Cr in two years is real growth at a fair multiple. But contingent "
            "liabilities of ₹273 Cr against a ₹631 Cr market cap, rising receivables and a 4% "
            "GMP: no listing edge and a balance-sheet question that the order book does not "
            "answer. Worth studying once listed and once a few quarters of conversion are visible."
        ),
    ),
    IPO(
        name="Runwal Enterprises", call="SKIP", tone="warn",
        dates="25–29 Sep", band="₹305", size="₹500 Cr", split="100% fresh",
        gmp="₹18", gmp_pct=5.9, expected="~+3%",
        apply_as="—", horizon="—",
        book="ICICI Sec + Jefferies",
        flags=(("D/E 3.29", "fail"), ("lumpy recognition", "fail"), ("one city", "warn")),
        stats=(("P/E post", "24.3x"), ("P/B", "5.0"), ("D/E", "3.29"),
               ("borrowings", "₹2,909 Cr"), ("FY24→26 income", "2,437→1,051→1,851 Cr")),
        note=(
            "Mumbai developer, #3 by launches and sales, #1 in Kalyan-Dombivli. FY26 income "
            "1,851 Cr and PAT 186 Cr look excellent until the three years are read together — "
            "2,437 / 1,051 / 1,851 Cr — which is revenue recognition, not a run-rate, so the "
            "+234% PAT year prices something that has not been earned twice. One reviewer "
            "computes the post-issue P/E at 95x on a different earnings base; when reviewers "
            "cannot agree on the base, the base is the risk. Only ₹100–325 Cr of proceeds go to "
            "debt against ₹2,909 Cr of borrowings."
        ),
    ),
    IPO(
        name="Varmora Granito", call="AVOID", tone="fail",
        dates="22–24 Sep", band="₹148", size="₹708 Cr", split="45% fresh / 55% OFS",
        gmp="₹5", gmp_pct=3.4, expected="~+1%",
        apply_as="—", horizon="—",
        book="0.15x on day 2 · QIB 0.00x · closes today",
        flags=(("book is voting no", "fail"), ("61x on 6.8% RoE", "fail")),
        stats=(("P/E post", "60.7x"), ("RoE", "6.8%"), ("P/B", "3.74"),
               ("Kajaria P/E", "~40x"), ("revenue 3 yrs", "1,473→1,563 Cr")),
        note=(
            "Morbi tiles. Revenue flat across three years, PAT 55 Cr, RoE 6.8% — and priced at "
            "61x against Kajaria's ~40x with double the return ratios. 55% OFS, with Katsura "
            "exiting, and every rupee of fresh money going to debt repayment rather than the "
            "business. Anand Rathi, Axis, Antique and Ventura said Subscribe; Canara said Avoid; "
            "the book has settled it at 0.15x on day two with QIB at zero."
        ),
    ),
    IPO(
        name="Elevate Campuses", call="AVOID at IPO", tone="fail",
        dates="23–25 Sep", band="₹362", size="₹2,100 Cr", split="100% fresh",
        gmp="₹5", gmp_pct=1.4, expected="~−1%",
        apply_as="—", horizon="Revisit below ~₹270 with verified debt reduction",
        book="anchors ₹945 Cr · retail quota only 10%",
        flags=(("₹1,100 Cr to sponsor's Singapore entities", "fail"), ("D/E 4.98", "fail"),
               ("one-off in PAT", "fail")),
        stats=(("P/E reported", "35.1x"), ("P/E normalised", "~68–89x"), ("D/E", "4.98"),
               ("borrowings", "1,207→4,121 Cr"), ("one-off in PAT", "₹105 Cr"), ("beds", "78,542")),
        note=(
            "Student housing plus K-12 schools — a good business (Value Research: \"good "
            "business, complicated issue\") inside an issue that is not. FY26 PAT of 174 Cr "
            "includes a ₹105 Cr one-time gain, so the real multiple is ~68x rather than 35x; "
            "borrowings went 1,207→4,121 Cr in a single year; and of the ₹2,100 Cr raised, "
            "₹1,100 Cr goes to the sponsor's Singapore entities to buy sixteen private school "
            "companies, with ₹750 Cr to debt. JM, IIFL and Morgan Stanley placed ₹945 Cr with "
            "anchors. Sushil and Ventura say Subscribe. Interesting below ~₹270 once the debt "
            "reduction is real; not at 362."
        ),
    ),
    IPO(
        name="AceVector (Snapdeal)", call="AVOID", tone="fail",
        dates="25–29 Sep", band="₹32", size="₹420 Cr", split="68% fresh / 32% OFS",
        gmp="₹0", gmp_pct=0.0, expected="~−7%",
        apply_as="—", horizon="—",
        book="anchor 24 Sep · SoftBank and Nexus selling",
        flags=(("loss-making", "fail"), ("zero GMP", "fail"), ("negative RoNW", "fail")),
        stats=(("FY26 revenue", "₹510 Cr (+29%)"), ("FY26 loss", "₹46–61 Cr"),
               ("valuation", "₹1,741 Cr"), ("EBITDA", "negative")),
        note=(
            "Snapdeal, Unicommerce and Stellaro Brands under one roof. The loss narrowed — FY25 "
            "126 Cr to FY26 46 Cr on the company's figures — but EBITDA is still negative, RoNW "
            "negative, and SoftBank's Starfish is selling up to 27.6M shares alongside Nexus. "
            "Zero grey-market premium, and our own base rate for a zero-GMP listing is −6.6% "
            "with only 29% of them listing positive. Nothing here to price a listing trade on."
        ),
    ),
]

# ── 24 September ────────────────────────────────────────────────────────────
# A refresh, not a rewrite. Eleven of thirteen were called yesterday; what
# changed overnight is the exchange book on the four issues closing tomorrow
# and the GMP on almost everything. Two names are new.

IPOS_2026_09_24 = [
    IPO(
        name="Adroit Industries", call="APPLIED — SELL ALL", tone="warn",
        dates="23–25 Sep (closes tomorrow)", band="₹134", size="₹151 Cr",
        split="88% fresh / 12% OFS",
        gmp="₹34", gmp_pct=25.4, expected="~+23%",
        apply_as="sHNI ₹2–10L (applied 23 Sep)",
        horizon="Sell the whole allotment at the open",
        book="day 2: 5.18x · retail 7.24x · HNI 7.2x · QIB 0.05x",
        flags=(("the flip condition fired", "fail"), ("QIB 0.05x on day 2", "fail"),
               ("retail 7.24x", "warn")),
        stats=(("QIB", "0.05x"), ("retail", "7.24x"), ("HNI", "7.2x"),
               ("overall", "5.18x"), ("GMP", "unchanged ₹34"), ("closes", "tomorrow")),
        note=(
            "<b>Yesterday's page wrote the condition down and today it is firing.</b> The note "
            "read: <em>QIB under 1x at Friday's close with retail above 5x is the weak-listing "
            "pattern — sell the whole allotment at the open.</em> On day 2 QIB is "
            "<b>0.05x</b> against retail <b>7.24x</b> and HNI <b>7.2x</b>. Institutions are "
            "absent and the book is being filled entirely by individuals, which is the shape "
            "that lists well and then fades. QIB lines do fill on the final day, so the "
            "condition is not formally met until tomorrow's close — but 0.05x with one session "
            "left is not a line that reaches 5x, and the horizon changes now rather than after "
            "the fact. The business case is unchanged and still good: 27.7% EBITDA margin "
            "against 11–16% for the peers, 88% fresh into capex. <b>This is a listing trade, "
            "not a holding.</b> The tranche-hold is off."
        ),
    ),
    IPO(
        name="Moneyview", call="APPLY", tone="pass",
        dates="24–28 Sep (opened today)", band="₹34", size="—",
        split="—",
        gmp="₹14", gmp_pct=41.2, expected="~+39%",
        apply_as="HNI — applied 24 Sep",
        horizon="Sell 70% on listing; hold 30% only on clean Q2 credit costs",
        book="opened today · GMP up from ₹11 (+32.4%) to ₹14",
        flags=(("best of the board", "pass"), ("GMP rising", "pass"),
               ("applied, HNI", "pass")),
        stats=(("GMP", "₹14"), ("was", "₹11 yesterday"), ("GMP %", "+41.2%"),
               ("expected", "~+39%"), ("status", "open today"), ("closes", "28 Sep")),
        note=(
            "<b>Applied 24 September, HNI.</b> The strongest grey market on the board and it "
            "strengthened overnight, ₹11 to ₹14, 32.4% to 41.2% — the only issue here whose "
            "expected listing clears +30% after the overstatement is taken off. Call and "
            "horizon unchanged from yesterday. The hold condition is still the credit-cost "
            "line in Q2 rather than the listing pop: a lender's listing gain tells you nothing "
            "about its book, and 30% of the allotment is the most that should ride on a "
            "quarter nobody has seen yet. "
            "<b>What to watch before Monday's close, and it is the Adroit lesson:</b> the QIB "
            "line. Adroit was applied for on the same reasoning and is closing at 0.05x QIB "
            "against 7.24x retail. If Moneyview's book takes the same shape — retail far "
            "ahead, institutions absent — the 30% hold comes off and the whole allotment is "
            "sold at the open."
        ),
    ),
    IPO(
        name="Orient Cables", call="APPLY", tone="pass",
        dates="25–29 Sep", band="₹272", size="—", split="—",
        gmp="₹45", gmp_pct=16.5, expected="~+14%",
        apply_as="Retail 1 lot; sHNI — the ₹30 condition is met",
        horizon="Sell half on listing, hold half",
        book="anchor 24 Sep · retail ₹193 Cr · GMP up from ₹34",
        flags=(("sHNI condition met", "pass"), ("GMP up 32%", "pass")),
        stats=(("GMP", "₹45"), ("was", "₹34"), ("GMP %", "+16.5%"),
               ("expected", "~+14%"), ("retail slice", "₹193 Cr"), ("opens", "tomorrow")),
        note=(
            "Yesterday's call carried a condition: <em>sHNI if GMP ≥ ₹30 on day 3</em>. It is "
            "₹45, up from ₹34, so the condition is met before the issue has even opened. "
            "Retail slice of ₹193 Cr is large enough that the odds do not collapse at a high "
            "multiple, which is the reason this is a better sHNI candidate than a ₹150 Cr "
            "issue at the same subscription."
        ),
    ),
    IPO(
        name="A-One Steels", call="APPLY, small", tone="pass",
        dates="24–28 Sep (opened today)", band="₹405", size="—", split="—",
        gmp="₹55", gmp_pct=13.6, expected="~+11%",
        apply_as="Retail 1 lot only",
        horizon="Listing-day sell, no hold",
        book="opened today · anchor 23 Sep, no names published",
        flags=(("GMP up", "pass"), ("anchors unnamed", "warn")),
        stats=(("GMP", "₹55"), ("was", "₹50"), ("GMP %", "+13.6%"),
               ("expected", "~+11%"), ("status", "open today"), ("closes", "28 Sep")),
        note=(
            "Unchanged call. GMP firmed from ₹50 to ₹55 but the percentage barely moved, 12.3% "
            "to 13.6%, because the band is high. The anchor book still has no published names, "
            "which is why this stays retail-only and does not get an sHNI cheque."
        ),
    ),
    IPO(
        name="German Green Steel", call="SKIP — watch after listing", tone="warn",
        dates="25–29 Sep", band="₹139", size="—", split="—",
        gmp="₹24", gmp_pct=17.3, expected="~+15%",
        apply_as="—",
        horizon="Buy post-listing only at or below book, if steel holds",
        book="anchor 24 Sep · Systematix, IIFL, CLSA · GMP up from ₹15",
        flags=(("GMP up 60%", "warn"), ("still a skip", "warn")),
        stats=(("GMP", "₹24"), ("was", "₹15"), ("GMP %", "+17.3%"),
               ("expected", "~+15%"), ("anchor", "24 Sep"), ("opens", "tomorrow")),
        note=(
            "The largest overnight GMP move on the board, ₹15 to ₹24, and the call does not "
            "change on that alone. <b>A grey-market quote is not a reason to apply to an issue "
            "skipped on its fundamentals</b> — it is the half of the evidence with no print "
            "behind it. What would change the call is the anchor list published today: domestic "
            "mutual funds rather than a row of small AIFs."
        ),
    ),
    IPO(
        name="ArMee Infotech", call="SKIP", tone="fail",
        dates="23–25 Sep (closes tomorrow)", band="₹375", size="—", split="—",
        gmp="₹55", gmp_pct=14.7, expected="~+12%",
        apply_as="—", horizon="—",
        book="day 2: 0.53x · QIB 0.93x · HNI 0.39x · retail 0.5x",
        flags=(("book under 1x", "fail"), ("GMP rising anyway", "warn"),
               ("retail quota 52.5%", "fail")),
        stats=(("overall", "0.53x"), ("QIB", "0.93x"), ("retail", "0.5x"),
               ("GMP", "₹55 (was ₹46)"), ("GMP %", "+14.7%"), ("closes", "tomorrow")),
        note=(
            "<b>The clearest divergence on the board and the reason the two columns are both "
            "printed.</b> The grey market marked this up from ₹46 to ₹55 overnight while the "
            "exchange book sits at <b>0.53x with one day left</b> — retail itself only 0.5x "
            "against a quota that is 52.5% retail. One of those numbers is an unregulated "
            "quote with no print behind it and the other is the exchange's own record of money "
            "actually bid. The skip stands on the verifiable half."
        ),
    ),
    IPO(
        name="Swastika Infra", call="SKIP — revisit", tone="warn",
        dates="23–25 Sep (closes tomorrow)", band="₹185", size="—", split="—",
        gmp="₹8", gmp_pct=4.3, expected="~+2%",
        apply_as="—", horizon="Post-listing study if the order book converts",
        book="day 2: 0.96x · QIB 0.69x · HNI 1.9x · retail 0.71x",
        flags=(("not yet 1x", "warn"),),
        stats=(("overall", "0.96x"), ("QIB", "0.69x"), ("HNI", "1.9x"),
               ("retail", "0.71x"), ("GMP", "₹8 unchanged"), ("closes", "tomorrow")),
        note=(
            "Unchanged on every number that matters — GMP still ₹8, book still under 1x on the "
            "second day with only the HNI line above water. Expected listing of about +2% does "
            "not pay for the application."
        ),
    ),
    IPO(
        name="Elevate Campuses", call="AVOID at IPO", tone="fail",
        dates="23–25 Sep (closes tomorrow)", band="₹362", size="—", split="—",
        gmp="₹3", gmp_pct=0.8, expected="~−2%",
        apply_as="—",
        horizon="Revisit below ~₹270 with verified debt reduction",
        book="day 2: 0.2x · QIB 0.18x · HNI 0.3x · retail 0.13x",
        flags=(("0.2x on day 2", "fail"), ("GMP collapsing", "fail"),
               ("₹1,100 Cr to sponsor's Singapore entities", "fail")),
        stats=(("overall", "0.2x"), ("QIB", "0.18x"), ("retail", "0.13x"),
               ("GMP", "₹3 (was ₹5)"), ("GMP %", "+0.8%"), ("expected", "~−2%")),
        note=(
            "The avoid is being confirmed by the tape. GMP fell from ₹5 to ₹3 and the book is "
            "<b>0.2x with one day left</b>, retail at 0.13x against a retail quota of only 10%. "
            "At a GMP of 0.8% the expected listing is already negative once the 2.6-point "
            "overstatement is taken off. The structural objection is unchanged and is the real "
            "one: ₹1,100 Cr of proceeds to the sponsor's Singapore entities."
        ),
    ),
    IPO(
        name="Varmora Granito", call="AVOID", tone="fail",
        dates="22–24 Sep (closes today)", band="₹148", size="—", split="—",
        gmp="₹0", gmp_pct=0.0, expected="~−6.6%",
        apply_as="—", horizon="—",
        book="final day: 0.27x · QIB 0.11x · HNI 0.17x · retail 0.4x",
        flags=(("GMP now zero", "fail"), ("0.27x on the final day", "fail")),
        stats=(("overall", "0.27x"), ("QIB", "0.11x"), ("retail", "0.4x"),
               ("GMP", "₹0 (was ₹5)"), ("expected", "~−6.6%"), ("closes", "today")),
        note=(
            "Closes today at <b>0.27x</b> with the grey market at zero, down from ₹5 yesterday. "
            "A zero GMP has averaged <b>−6.6%</b> on listing and listed positive 29% of the "
            "time across the 295 listings behind the lens. An issue that cannot fill its own "
            "book is the cleanest avoid on this page, and the valuation objection — 61x against "
            "Kajaria's 40x on half the RoE — was there before the book confirmed it."
        ),
    ),
    IPO(
        name="Runwal Enterprises", call="SKIP", tone="warn",
        dates="25–29 Sep", band="₹305", size="—", split="—",
        gmp="₹18", gmp_pct=5.9, expected="~+3%",
        apply_as="—", horizon="—",
        book="ICICI Sec + Jefferies · GMP unchanged",
        flags=(("unchanged", "warn"),),
        stats=(("GMP", "₹18"), ("GMP %", "+5.9%"), ("expected", "~+3%"),
               ("band", "₹305"), ("opens", "tomorrow"), ("change", "none")),
        note="Nothing moved overnight. Expected listing of about +3% does not pay for the lock-up.",
    ),
    IPO(
        name="AceVector (Snapdeal)", call="AVOID", tone="fail",
        dates="25–29 Sep", band="₹32", size="—", split="—",
        gmp="₹0", gmp_pct=0.0, expected="~−6.6%",
        apply_as="—", horizon="—",
        book="anchor 24 Sep · SoftBank and Nexus selling",
        flags=(("zero GMP", "fail"), ("sponsors exiting", "fail")),
        stats=(("GMP", "₹0"), ("expected", "~−6.6%"), ("band", "₹32"),
               ("opens", "tomorrow"), ("sellers", "SoftBank, Nexus"), ("change", "none")),
        note=(
            "Still zero in the grey market on the day before it opens. The objection is "
            "unchanged: SoftBank and Nexus are selling, which makes the issue an exit rather "
            "than a raise."
        ),
    ),
    IPO(
        name="SRIT India", call="AVOID", tone="fail",
        dates="28–30 Sep", band="₹123–130", size="₹218 Cr", split="100% fresh / no OFS",
        gmp="₹12", gmp_pct=9.2, expected="~+6.6%",
        apply_as="—",
        horizon="Revisit only after the Blossom transaction is closed and disclosed",
        book="new today · anchor bidding 25 Sep · sole BRLM Choice Capital",
        flags=(("related-party ₹140 Cr", "fail"), ("operating cash flow negative", "fail"),
               ("RoE 38.8% → 16.0%", "fail"), ("100% fresh, no OFS", "pass")),
        stats=(("P/E post", "19.3–24.8x"), ("RoE FY26", "30.2%"), ("RoE H1", "16.0%"),
               ("D/E", "0.23"), ("govt revenue", "~92%"), ("OCF FY25", "−₹58.9 Cr")),
        note=(
            "Bengaluru IT services for government — e-governance, healthcare, telecom; CMMI "
            "Level 5; ₹1,280 Cr order book at 3.3x revenue. The structure is the good part: "
            "<b>100% fresh, no OFS</b>, promoter 84.9% → 62.7%, D/E 0.23. "
            "<b>Three things override it.</b> First, the RHP discloses a conditional binding "
            "term sheet to buy 50% of Blossom Multi Specialty Hospital at an indicative ₹280 Cr "
            "valuation — <b>₹140 Cr for the stake, against a ₹218 Cr raise</b> — plus an "
            "inter-corporate deposit of up to ₹50 Cr, and the seller, Dr Chandan Dash, has been "
            "a non-executive director of SRIT since 10 August 2026 while the relationship is "
            "recorded as “Nil”. Whether IPO money funds it is not stated, and about 35% of "
            "gross proceeds is earmarked for <em>unidentified</em> acquisitions. Second, "
            "<b>profit is not becoming cash</b>: operating cash flow −₹58.9 Cr in FY25 and "
            "−₹17.5 Cr in H1 FY26 while PAT rose to ₹43.3 Cr, with cash down 69% to ₹7.6 Cr. "
            "Third, the headline 30% RoE is backward-looking — H1 FY26 is 16.0% RoE and 16.4% "
            "RoCE, and sub-contracting has gone from 61% of revenue to 73%. At 24.8x trailing "
            "against Mastek's 17.5x with worse margins and worse conversion, a +6.6% expected "
            "listing is not payment for any of that."
        ),
    ),
    IPO(
        name="Shah Investor’s Home", call="AVOID", tone="fail",
        dates="28–30 Sep", band="₹159–167", size="₹90 Cr", split="100% fresh / no OFS",
        gmp="₹10", gmp_pct=6.0, expected="~+3.4%",
        apply_as="—",
        horizon="Revisit only on two quarters of recovering revenue",
        book="new today · anchor 25–26 Sep · sole BRLM Beeline Capital",
        flags=(("PAT −44% into the issue", "fail"), ("27x on a falling base", "fail"),
               ("SME-heavy banker on a mainboard issue", "warn"), ("no OFS", "pass")),
        stats=(("P/E post", "26.9x"), ("revenue FY26", "−23%"), ("PAT FY26", "−44%"),
               ("RoE", "7.6% (was 14.7%)"), ("OCF FY26", "−₹19.7 Cr"), ("D/E", "0.10")),
        note=(
            "Gujarat and Maharashtra retail broker, 1994, eleven branches, ~38,000 active "
            "clients. No OFS, promoters stay at 62.8%, D/E 0.10, and a genuinely thick 30% "
            "EBITDA margin even in a bad year. <b>The problem is the direction of travel.</b> "
            "Revenue fell 23% and PAT fell 44% into the issue — ₹23.4 Cr to ₹13.1 Cr — RoE "
            "halved from 14.7% to 7.6%, and it is priced at <b>26.9x post-issue on that "
            "declining base</b>. Operating cash flow is −₹19.7 Cr against ~₹13 Cr of reported "
            "profit, and borrowings tripled to ₹18.5 Cr while the issue asks for ₹60 Cr of "
            "working capital. The sole banker, Beeline Capital, is predominantly an SME-IPO "
            "house with no retrievable mainboard listing record. A broking cycle turns and this "
            "may well be a trough — but the trough is being sold at a peak multiple, and a GMP "
            "of 6% that was zero yesterday is not conviction."
        ),
    ),
]

LEAD_24 = (
    "Thirteen mainboard issues on the board, read at 10:30 IST on 24 September across "
    "Trendlyne, Chittorgarh, the IPO Watch and InvestorGain GMP boards, and the exchange's own "
    "subscription figures. <strong>This is a refresh: eleven of the thirteen were called "
    "yesterday and the calls are carried forward unless a number moved.</strong> What moved: "
    "the exchange book on the four issues closing tomorrow, and the GMP on almost everything. "
    "<strong>Expected listing is the GMP percentage less 2.6 points</strong> — the "
    "overstatement <code>backtest_gmp</code> measured over 295 listings (r = 0.87); a zero GMP "
    "has averaged −6.6% and listed positive 29% of the time. <em>Applied: Adroit Industries sHNI ₹2L+ on 23 Sep; "
    "Moneyview HNI on 24 Sep. Held: NSE allotment, 120 shares at ₹1,785, listed today at "
    "₹1,862 and being held.</em>"
)

FOOTNOTE_24 = (
    "Two columns are printed for every open issue because they disagree today. The grey market "
    "marked ArMee up 20% overnight while its exchange book sits at 0.53x with a day to go, and "
    "marked German Green Steel up 60% on an issue that has not opened. GMP predicts the listing "
    "well in aggregate and has no print behind any single quote; the subscription figures are "
    "the exchange's own. Where they conflict, the call follows the book. Before tomorrow's "
    "close: Adroit's QIB line, and whether Varmora completes at all."
)

LEAD = (
    "Eleven mainboard issues open or opening, read at 11:45 and deepened at 12:45 IST on "
    "23 September across Trendlyne (detail pages and the brokerage-report list), Chittorgarh, "
    "the IPO Watch GMP board, Value Research, anchor circulars and independent reviews. "
    "<strong>Expected listing is the GMP percentage less 2.6 points</strong> — the "
    "overstatement <code>backtest_gmp</code> measured over 295 listings (r = 0.87); a zero GMP "
    "has averaged −6.6% and listed positive 29% of the time. <strong>Apply as:</strong> retail "
    "is one ₹15k lot by lottery; sHNI is ₹2–10L, one-third of the 15% NII quota, a lottery of "
    "one ₹2L lot; bHNI is above ₹10L and proportionate — and odds scale with the size of the "
    "category's book, so a ₹1,000 Cr issue beats a ₹150 Cr one at the same oversubscription. "
    "None of this touches the ₹60L. <em>Applied 23 Sep: Adroit Industries, HNI ₹2L+.</em>"
)

FOOTNOTE = (
    "Brokerage “Subscribe” notes — Ventura in particular — cover nearly every issue and are not "
    "a signal; a Neutral or an Avoid from any house is. Watch before the books close: Adroit’s "
    "QIB line on Friday, Moneyview’s and Orient’s anchor lists, and whether Varmora reaches 1x."
)



LEAD_25 = (
    "Twelve mainboard issues, read at 01:30 and <b>refreshed at 10:30 IST</b> on 25 September off "
    "the service's own "
    "board — which is working again: ipowatch dropped a column from its table overnight, "
    "every row stopped parsing, and <code>show_ipos</code> reported the board as "
    "<em>missing</em> rather than broken. Six issues were open at the time. The parser was "
    "fixed and deployed before this page was written; the subscription figures below are the "
    "exchange's own, at each issue's most recent close, and they are labelled by which day "
    "that was. Expected listing is the GMP percentage less 2.6 points — the overstatement "
    "<code>backtest_gmp</code> measured over 295 listings (r = 0.87); a zero GMP has averaged "
    "&minus;6.6% and listed positive 29% of the time. Applied: Adroit Industries sHNI on "
    "23 Sep; Moneyview HNI on 24 Sep; <b>Orient Cables on 25 Sep</b>. "
    "Held: NSE, 120 shares at &#8377;1,785."
)

FOOTNOTE_25 = (
    "<b>Three issues close today</b> (Adroit, Swastika, Elevate, ArMee) and four open "
    "(Orient Cables, German Green Steel, Runwal, AceVector). The only decisions that need "
    "making before the open are the four that open; everything closing is already applied "
    "for or already refused. Subscription figures are each issue's latest exchange close, "
    "not intraday — at 01:30 IST there is no day-3 book for anything."
)

IPOS_2026_09_25 = [
    IPO(
        name="Adroit Industries", call="APPLIED — SELL AT OPEN", tone="warn",
        dates="23–25 Sep (closes today)", band="₹134", size="₹151 Cr",
        split="88% fresh / 12% OFS",
        gmp="₹34", gmp_pct=25.4, expected="~+23%",
        apply_as="sHNI ₹2–10L (applied 23 Sep)",
        horizon="Sell the whole allotment at the open",
        book="day 2 close: 18.07x · retail 23.43x · HNI 27.21x · QIB 1.82x",
        flags=(("yesterday's flip condition did NOT fire", "pass"),
               ("QIB came in at day-2 close", "pass"),
               ("27x HNI — expect a token allotment", "warn")),
        stats=(("overall", "18.07x"), ("QIB", "1.82x"), ("HNI", "27.21x"),
               ("retail", "23.43x"), ("GMP", "unchanged ₹34"), ("closes", "today")),
        note=(
            "<b>Yesterday's page was reading an intraday book and drew the wrong conclusion "
            "from it.</b> It saw QIB at 0.05x at 10:30 on day 2, declared the weak-listing "
            "pattern, and called for selling the whole allotment. By the day-2 close QIB was "
            "<b>1.82x</b> — institutions bid late, which is the ordinary shape of a book and "
            "not a surprise. The stated condition was <em>QIB under 1x at Friday's close with "
            "retail above 5x</em>. QIB is already above 1x with a day still to run, so the "
            "condition has not fired and will not unless bids are withdrawn. "
            "<b>The call lands in the same place for a different reason.</b> The original note "
            "said hold a tranche only if QIB clears 5x; at 1.82x it does not, so the whole "
            "allotment is sold at the open. At 27x on the HNI book the allotment will be a "
            "token in any case. What this costs if I am wrong: the upside beyond the first "
            "print on a small position."
        ),
    ),
    IPO(
        name="Moneyview", call="APPLIED — HOLD THE APPLICATION", tone="pass",
        dates="24–28 Sep", band="₹34", size="₹1,092 Cr",
        split="₹750 Cr fresh / ₹342 Cr OFS",
        gmp="₹14", gmp_pct=41.2, expected="~+39%",
        apply_as="HNI — applied 24 Sep",
        horizon="Sell 70% on listing; hold 30% only on clean Q2 credit costs",
        book="day 1 close: 1.44x · retail 1.79x · HNI 2.43x · QIB 0.05x",
        flags=(("best GMP on the board", "pass"), ("QIB 0.05x after day 1", "warn"),
               ("three days still to run", "pass")),
        stats=(("overall", "1.44x"), ("QIB", "0.05x"), ("HNI", "2.43x"),
               ("retail", "1.79x"), ("GMP", "₹14, from ₹5 on 21 Sep"), ("closes", "Mon 28 Sep")),
        note=(
            "GMP has climbed ₹5 → ₹11 → ₹14 across three sessions and is the highest on the "
            "board at +41.2%; the lens puts the listing near +39%. <b>QIB at 0.05x after day 1 "
            "is not the warning it looks like</b> — Adroit's book above is the same story one "
            "day further on, 0.05x intraday to 1.82x at the close. The number that matters is "
            "QIB at Monday's close, not today's. "
            "The application stands. The exit plan is unchanged: 70% at the listing print, and "
            "the remaining 30% held only if Q2 credit costs come in clean — a lender's listing "
            "premium is worth nothing if the book is deteriorating underneath it."
        ),
    ),
    IPO(
        name="Orient Cables", call="APPLIED — SELL HALF ON LISTING", tone="pass",
        dates="25–29 Sep (opens today)", band="₹272", size="₹528 Cr", split="fresh + OFS",
        gmp="₹113", gmp_pct=41.5, expected="~+39%",
        apply_as="applied 25 Sep",
        horizon="Sell half on listing, hold half",
        book="opens today · anchor book taken 24 Sep",
        flags=(("applied", "pass"), ("GMP ₹45 → ₹60 → ₹113 in a day", "pass"),
               ("joint best on the board", "pass")),
        stats=(("GMP 01:30", "₹60 (+22.1%)"), ("GMP 10:30", "₹113 (+41.5%)"),
               ("lot", "55 shares"), ("min retail", "₹14,960"),
               ("listing", "5 Oct"), ("band", "₹258–272")),
        note=(
            "Two decades in networking cable and passive equipment, and the grey market has "
            "<b>doubled into its own opening</b>: ₹45 at yesterday\u2019s read, ₹60 at 01:30 this "
            "morning, <b>₹113 by 10:30</b> — +41.5%, level with Moneyview at the top of the board "
            "and the largest single move on it. "
            "The call was APPLY yesterday on a weaker number and is unchanged, which is the "
            "point: the case was made before the premium moved, so the move is confirmation "
            "rather than the reason. "
            "<b>Applied on 25 September.</b> Half sold at the listing print, half held — the "
            "cable and wire sector has been the one place a listing premium has extended rather "
            "than faded this quarter. "
            "<b>What to watch before the book closes on the 29th:</b> QIB at the final close. "
            "Adroit is this week\u2019s lesson in both directions — QIB read 0.05x intraday on day "
            "2 and closed that same day at 1.82x, and Varmora finished at 3.16x against the 0.27x "
            "an intraday read had shown. An intraday subscription figure is not a book. "
            "<b>What would flip the hold half:</b> QIB under 1x at the 29 September close with "
            "retail above 5x — the weak-listing pattern — in which case the whole allotment goes "
            "at the open."
        ),
    ),
    IPO(
        name="German Green Steel", call="SKIP — watch after listing", tone="warn",
        dates="25–29 Sep (opens today)", band="₹139", size="₹304 Cr",
        split="₹290 Cr fresh / ₹14 Cr OFS",
        gmp="₹28", gmp_pct=20.1, expected="~+17%",
        apply_as="—",
        horizon="Buy post-listing only at or below the issue price, if steel holds",
        book="opens today · Systematix, IIFL, CLSA",
        flags=(("GMP up ₹24 → ₹28", "pass"), ("commodity input risk", "warn"),
               ("TMT bars — a price taker", "warn")),
        stats=(("GMP yesterday", "₹24 (+17.3%)"), ("GMP today", "₹28 (+20.1%)"),
               ("FY26 revenue", "+11%"), ("FY26 PAT", "+33%"),
               ("lot", "107 shares"), ("min retail", "₹14,873")),
        note=(
            "The GMP improved and the call does not, which is the discipline this page is for. "
            "<b>A grey-market quote is not a reason; it is a number the call has to survive.</b> "
            "The refusal was never about the premium — it is a TMT-bar maker in Gujarat, a price "
            "taker on iron ore and coal with FY26 revenue up 11% against PAT up 33%, which is "
            "margin expansion on input costs rather than on volume, and input costs revert. "
            "+20.1% would list well and might. Skipped anyway, and the condition for revisiting "
            "is written down: at or below ₹139 after listing, with steel prices holding."
        ),
    ),
    IPO(
        name="Runwal Enterprises", call="SKIP", tone="warn",
        dates="25–29 Sep (opens today)", band="₹305", size="₹500 Cr", split="100% fresh",
        gmp="₹30", gmp_pct=9.8, expected="~+7%",
        apply_as="—", horizon="—",
        book="opens today · ICICI Sec + Jefferies",
        flags=(("GMP doubled ₹18 → ₹35", "warn"), ("₹325 Cr of ₹500 Cr to debt", "fail")),
        stats=(("GMP 01:30", "₹35 (+11.5%)"), ("GMP 10:30", "₹30 (+9.8%)"),
               ("to debt repayment", "₹325 Cr"), ("to growth", "₹175 Cr"),
               ("lot", "49 shares"), ("listing", "5 Oct")),
        note=(
            "The premium doubled overnight and the case did not change with it. Mumbai real "
            "estate, founded 1978, all-fresh issue — and <b>₹325 Cr of the ₹500 Cr goes to "
            "repaying debt</b>, so under two fifths of what is raised reaches the business. "
            "That is a balance-sheet repair priced as a growth issue. "
            "A GMP that moves from +5.9% to +11.5% the night before an issue opens, with no "
            "news between, is the part of the grey market the 2.6-point haircut exists for. "
            "Skipped."
        ),
    ),
    IPO(
        name="AceVector (Snapdeal)", call="AVOID", tone="fail",
        dates="25–29 Sep (opens today)", band="₹32", size="₹420 Cr",
        split="₹287 Cr fresh / OFS 4.16 Cr shares",
        gmp="₹2", gmp_pct=6.2, expected="~+4%",
        apply_as="—", horizon="—",
        book="opens today · SoftBank and Nexus selling",
        flags=(("trackers disagree: ₹0 to ₹1.5", "fail"), ("negative EBITDA", "fail"),
               ("negative RoNW", "fail")),
        stats=(("GMP, our board", "₹1.5 (+4.7%)"), ("GMP, InvestorGain", "₹0 (0.0%)"),
               ("EBITDA", "negative"), ("RoNW", "negative"),
               ("lot", "468 shares"), ("band", "₹30–32")),
        note=(
            "<b>The two GMP boards disagree, and both readings are bad.</b> Ours has ₹1.5; "
            "InvestorGain had ₹0 on 24 September. A zero GMP has averaged \u22126.6% at "
            "listing across the 295 issues measured and listed positive 29% of the time, and "
            "+4.7% is inside the 2.6-point overstatement — neither number is a case. "
            "Losses are narrowing and revenue is growing, but EBITDA and RoNW are both still "
            "negative and the selling shareholders are SoftBank and Nexus. An OFS by the "
            "people who know the asset best, into a grey market that will not bid, is two "
            "independent opinions pointing the same way. Avoided."
        ),
    ),
    IPO(
        name="A-One Steels", call="SKIP — downgraded from apply", tone="fail",
        dates="24–28 Sep", band="₹405", size="₹650 Cr", split="fresh + OFS",
        gmp="₹49", gmp_pct=12.1, expected="~+10%",
        apply_as="— (was: retail 1 lot)", horizon="—",
        book="day 1 close: 0.58x · retail 0.77x · HNI 0.77x · QIB 0.09x",
        flags=(("GMP fell ₹55 → ₹45", "fail"), ("book under 1x after day 1", "fail"),
               ("every category under 1x", "fail")),
        stats=(("overall", "0.58x"), ("QIB", "0.09x"), ("HNI", "0.77x"),
               ("retail", "0.77x"), ("GMP yesterday", "₹55 (+13.6%)"),
               ("GMP today", "₹45 (+11.1%)")),
        note=(
            "<b>Downgraded.</b> Yesterday's call was apply, one retail lot, on a +13.6% "
            "premium. Two things moved against it overnight and they point the same way: the "
            "GMP fell to +11.1%, and the day-1 book closed at 0.58x with <em>no</em> category "
            "above 1x — retail 0.77x, HNI 0.77x, QIB 0.09x. "
            "An issue nobody has to compete for is an issue where the allotment is certain and "
            "worth having for exactly that reason — which is the trap. Full allotment on a "
            "book that will not fill, in the same steel complex as the issue skipped above, "
            "against a premium that is falling rather than rising. There are two apply-worthy "
            "issues on this board; this is not the third."
        ),
    ),
    IPO(
        name="ArMee Infotech", call="SKIP — GMP collapsed", tone="fail",
        dates="23–25 Sep (closes today)", band="₹375", size="₹235 Cr", split="fresh + OFS",
        gmp="₹20", gmp_pct=5.3, expected="~+3%",
        apply_as="—", horizon="—",
        book="day 2 close: 1.17x · retail 1.35x · HNI 0.86x · QIB 0.94x",
        flags=(("GMP fell ₹55 → ₹20 in a day", "fail"), ("−64% on the premium", "fail")),
        stats=(("GMP yesterday", "₹55 (+14.7%)"), ("GMP today", "₹20 (+5.3%)"),
               ("overall", "1.17x"), ("QIB", "0.94x"), ("HNI", "0.86x"), ("retail", "1.35x")),
        note=(
            "Skipped yesterday at +14.7% and the grey market has since agreed, hard: ₹55 to "
            "₹20, a 64% fall in the premium in a single session, with the book scraping past "
            "1x only on retail. <b>This is what the skip was for.</b> Nothing to do — it is "
            "recorded because a call that is later confirmed by the price is worth as much to "
            "read back as one that is contradicted, and only one of the two gets written down "
            "if the page is only updated when something is bought."
        ),
    ),
    IPO(
        name="Swastika Infra", call="SKIP", tone="warn",
        dates="23–25 Sep (closes today)", band="₹185", size="₹98 Cr", split="fresh",
        gmp="₹8", gmp_pct=4.3, expected="~+2%",
        apply_as="—", horizon="Post-listing study if the order book converts",
        book="day 2 close: 1.64x · retail 1.59x · HNI 2.58x · QIB 1.00x",
        flags=(("book improved 0.96x → 1.64x", "pass"), ("GMP flat at ₹8", "warn")),
        stats=(("overall", "1.64x"), ("QIB", "1.00x"), ("HNI", "2.58x"),
               ("retail", "1.59x"), ("GMP", "unchanged ₹8"), ("closes", "today")),
        note=(
            "The book filled out on day 2 — 0.96x to 1.64x, with QIB reaching exactly 1x — and "
            "the grey market did not move at all. +4.3% is +1.7% after the haircut, which is "
            "inside the noise of a listing print. The skip stands on arithmetic rather than on "
            "any view of the company: there is no premium here to sell into."
        ),
    ),
    IPO(
        name="Elevate Campuses", call="AVOID", tone="fail",
        dates="23–25 Sep (closes today)", band="₹362", size="₹362 Cr", split="fresh + OFS",
        gmp="₹3", gmp_pct=0.8, expected="~−2%",
        apply_as="—", horizon="Revisit below ~₹270 with verified debt reduction",
        book="day 2 close: 0.23x · retail 0.23x · HNI 0.33x · QIB 0.18x",
        flags=(("0.23x on the final eve", "fail"), ("every category under 0.35x", "fail"),
               ("expected listing negative", "fail")),
        stats=(("overall", "0.23x"), ("QIB", "0.18x"), ("HNI", "0.33x"),
               ("retail", "0.23x"), ("GMP", "₹3 (+0.8%)"), ("expected", "−1.8%")),
        note=(
            "Closing today with under a quarter of the book taken and a premium of +0.8%, "
            "which the lens turns negative. An issue this far short of its own book normally "
            "extends or withdraws; if it lists, it lists into no demand. Avoided at the IPO, "
            "and the revisit condition is unchanged — below about ₹270, with debt reduction "
            "that can be verified rather than promised."
        ),
    ),
    IPO(
        name="Varmora Granito", call="CLOSED — no action", tone="warn",
        dates="22–24 Sep (closed)", band="₹148", size="₹300 Cr", split="fresh + OFS",
        gmp="₹0", gmp_pct=0.0, expected="~−6.6%",
        apply_as="—", horizon="—",
        book="final: 1.58x · retail 1.00x · HNI 0.92x · QIB 3.16x",
        flags=(("QIB carried the book", "warn"), ("zero GMP into listing", "fail")),
        stats=(("overall", "1.58x"), ("QIB", "3.16x"), ("HNI", "0.92x"),
               ("retail", "1.00x"), ("GMP", "₹0"), ("base rate at zero GMP", "−6.6%")),
        note=(
            "Closed yesterday and avoided. Worth one line for the record: the <b>final</b> book "
            "was 1.58x on QIB at 3.16x, against the 0.27x this page quoted from an intraday "
            "read on its last morning. Institutions bid at the close — the same lesson Adroit "
            "taught at the top of this page, in the same week. An intraday subscription figure "
            "is not a book. The GMP stayed at zero regardless, which is where the avoid came "
            "from and where it stays: zero has averaged −6.6%."
        ),
    ),
    IPO(
        name="SRIT India", call="AVOID", tone="fail",
        dates="28–30 Sep", band="₹130", size="₹135 Cr", split="fresh + OFS",
        gmp="₹22", gmp_pct=16.9, expected="~+14%",
        apply_as="—", horizon="Revisit only after the Blossom transaction is closed and disclosed",
        book="anchor bidding 25 Sep · sole BRLM Choice Capital",
        flags=(("sole book-runner", "warn"), ("undisclosed related transaction", "fail")),
        stats=(("GMP 01:30", "₹13 (+10.0%)"), ("GMP 10:30", "₹22 (+16.9%)"),
               ("BRLM", "Choice Capital"), ("opens", "Mon 28 Sep")),
        note=(
            "Unchanged from yesterday and not decided today — it opens Monday. A sole "
            "book-runner and a related transaction that is referenced without being closed or "
            "disclosed. The premium went from +10.0% to <b>+16.9%</b> between 01:30 and 10:30 and "
            "the call does not move with it: the revisit condition is the transaction, not the "
            "premium. It opens Monday, so there is time for the disclosure to arrive."
        ),
    ),
    IPO(
        name="Shah Investor's Home", call="AVOID", tone="fail",
        dates="28–30 Sep", band="₹167", size="₹120 Cr", split="fresh + OFS",
        gmp="₹12", gmp_pct=7.2, expected="~+5%",
        apply_as="—", horizon="Revisit only on two quarters of recovering revenue",
        book="anchor 25–26 Sep · sole BRLM Beeline Capital",
        flags=(("sole book-runner", "warn"), ("revenue declining", "fail")),
        stats=(("GMP yesterday", "₹10 (+6.0%)"), ("GMP today", "₹12 (+7.2%)"),
               ("BRLM", "Beeline Capital"), ("opens", "Mon 28 Sep")),
        note=(
            "Unchanged, and opens Monday. A broking house coming to market on declining "
            "revenue with a sole book-runner; the premium has drifted up two rupees and "
            "changes nothing. Revisit on two quarters of recovery, not on a grey-market quote."
        ),
    ),
]



LEAD_26 = (
    "Ten mainboard issues, read on Saturday 26 September off the service's own board, "
    "with the fundamentals taken from each RHP. <strong>Monday is the decision day</strong>: "
    "Moneyview and A-One Steels close, SRIT India and Shah Investor's Home open. "
    "Expected listing is the GMP percentage less 2.6 points &mdash; the overstatement "
    "<code>backtest_gmp</code> measured over 295 listings (r&nbsp;=&nbsp;0.87); a zero GMP has "
    "averaged &minus;6.6% and listed positive 29% of the time. "
    "<strong>Applied so far:</strong> Adroit Industries sHNI on 23 Sep (listed, sold); "
    "Moneyview HNI on 24 Sep; Orient Cables on 25 Sep. "
    "<strong>Held:</strong> NSE, 120 shares at &#8377;1,785 &mdash; still untracked and "
    "still without a stop."
)

FOOTNOTE_26 = (
    "Subscription figures are the exchange's own at Friday's close, so the two issues that "
    "opened on Thursday have had two days and the ones that opened Friday have had one. "
    "<strong>QIB reads low on almost everything and that is normal</strong> &mdash; "
    "institutions bid on the final day, so a QIB number taken before an issue closes says "
    "very little. It is the reason no call below rests on it. "
    "German Green Steel has a grey-market quote and no exchange book matched: the two "
    "sources name companies differently and a name is never guessed at."
)

IPOS_2026_09_26 = [
    IPO(
        name="Moneyview", call="APPLIED — HNI", tone="pass",
        dates="24–28 Sep (closes Monday)", band="₹32–34", size="₹1,092 Cr",
        split="₹750 Cr fresh / ₹342 Cr OFS",
        gmp="₹14", gmp_pct=41.2, expected="~+39%",
        apply_as="HNI (applied 24 Sep)",
        horizon="Sell at the open. The case is the discount, not the franchise.",
        book="Fri close: 6.01x · HNI 15.41x · retail 5.18x · QIB 0.25x",
        flags=(("best GMP on the board", "pass"), ("HNI 15.4x", "pass"),
               ("PAT flat on +43% revenue", "warn"), ("D/E 2.27x", "warn")),
        stats=(("P/E post", "8.61x"), ("RoE", "15.98%"), ("D/E", "2.27x"),
               ("FY26 revenue", "₹3,404 Cr"), ("FY26 PAT", "₹243 Cr"),
               ("retail min", "₹14,994"), ("sHNI min", "₹2.10L"), ("bHNI min", "₹10.05L")),
        note=(
            "The cheapest thing on the board at 8.6x, and the reason is visible in the "
            "accounts: revenue grew 43% to ₹3,404 Cr while profit went from ₹240 Cr to "
            "₹243 Cr. That is a lender buying growth with margin, funded at 2.27x debt to "
            "equity. It is priced for that. Fifteen times on the HNI book with a 41% GMP is "
            "the market agreeing the discount is too wide for a listing pop, and nothing "
            "more &mdash; hold this past the open and you own the margin question."
        ),
    ),
    IPO(
        name="SRIT India", call="APPLY — the pick of the new two", tone="pass",
        dates="28–30 Sep (opens Monday)", band="₹123–130", size="₹218 Cr",
        split="100% fresh, no OFS",
        gmp="₹32", gmp_pct=24.6, expected="~+22%",
        apply_as="Retail, and sHNI if the day-1 book clears 3x",
        horizon="Listing-day sell; a tranche can ride if QIB is 5x or better",
        book="opens Monday · anchors allotted, Abakkus among them",
        flags=(("no OFS — every rupee goes in", "pass"), ("RoE 30.2%", "pass"),
               ("21x post-issue", "pass"), ("₹218 Cr — small", "warn")),
        stats=(("P/E post", "20.97x"), ("RoE", "30.23%"), ("RoCE", "28.79%"),
               ("revenue CAGR", "28.8% FY24→26"), ("PAT CAGR", "22.0%"),
               ("FY26 revenue", "₹450 Cr"), ("FY26 PAT", "₹43.3 Cr"), ("lot", "115 sh")),
        note=(
            "The only issue here with no offer for sale: the whole ₹218 Cr goes into the "
            "company rather than to selling holders, which is the one structural signal in "
            "an IPO that cannot be dressed. Thirty percent return on equity at twenty-one "
            "times, growing revenue at a 29% CAGR and profit at 22% &mdash; profit growing "
            "slower than revenue is worth watching, but from these returns it is a "
            "quibble. Marquee anchors are allotted. Of everything opening this week this is "
            "the one worth the application."
        ),
    ),
    IPO(
        name="Orient Cables", call="APPLIED — hold to listing", tone="pass",
        dates="25–29 Sep (closes Tuesday)", band="₹258–272", size="₹552 Cr",
        split="₹320 Cr fresh / ₹232 Cr OFS",
        gmp="₹80", gmp_pct=29.4, expected="~+27%",
        apply_as="Retail (applied 25 Sep)",
        horizon="Sell at the open unless QIB finishes above 5x",
        book="Fri close: 1.96x · HNI 3.48x · retail 2.43x · QIB 0.01x",
        flags=(("RoE 25.8%", "pass"), ("GMP ₹80", "pass"),
               ("QIB 0.01x with one day left", "warn"), ("23.6x post-issue", "warn")),
        stats=(("P/E post", "23.61x"), ("RoE", "25.84%"), ("RoCE", "23.82%"),
               ("working capital", "~48 days"), ("market cap", "₹3,095 Cr"),
               ("lot", "55 sh"), ("listing", "5 Oct")),
        note=(
            "Good business at a fair-to-full price &mdash; 26% return on equity, a 48-day "
            "working-capital cycle, in cables where the demand story is real. The number to "
            "watch on Monday and Tuesday is QIB at 0.01x. Institutions bid on the last day "
            "so it is not yet a verdict, but if it finishes under 1x on a ₹552 Cr issue the "
            "retail and HNI books carried it alone, and that is a listing to sell into "
            "rather than hold."
        ),
    ),
    IPO(
        name="German Green Steel", call="WATCH — no book to read", tone="warn",
        dates="25–29 Sep (closes Tuesday)", band="₹132–139", size="₹304 Cr",
        split="₹290 Cr fresh / ₹14 Cr OFS",
        gmp="₹28", gmp_pct=20.1, expected="~+18%",
        apply_as="Retail only, and only on a day-3 book above 2x",
        horizon="Listing-day sell",
        book="no exchange book matched — the name differs between sources",
        flags=(("GMP 20%", "pass"), ("no subscription visible", "fail"),
               ("steel, cyclical", "warn")),
        stats=(("issue", "₹304 Cr"), ("fresh", "95%"), ("band", "₹132–139"),
               ("listing", "5 Oct")),
        note=(
            "A 20% grey-market premium and no exchange book this page can verify &mdash; "
            "ipowatch and the NSE name the company differently and the parser will not "
            "guess. That is the whole call: the half of the evidence that can be checked is "
            "missing, and GMP alone has never been enough here. Read the book directly on "
            "Monday before deciding."
        ),
    ),
    IPO(
        name="A-One Steels", call="SKIP", tone="fail",
        dates="24–28 Sep (closes Monday)", band="₹385–405", size="₹405 Cr",
        split="₹355 Cr fresh / ₹50 Cr OFS",
        gmp="₹51", gmp_pct=12.6, expected="~+10%",
        apply_as="—", horizon="—",
        book="Fri close: 1.35x · HNI 2.07x · retail 1.76x · QIB 0.09x",
        flags=(("24.6x for a steel maker", "fail"), ("RoE 14.7%", "warn"),
               ("QIB 0.09x on day 2", "warn")),
        stats=(("P/E post", "24.55x"), ("P/E pre", "21.76x"), ("RoE", "14.70%"),
               ("RoCE", "12.86%"), ("RoNW", "15.43%"), ("lot", "37 sh"),
               ("retail min", "₹14,985")),
        note=(
            "Twenty-four and a half times earnings for a backward-integrated long-products "
            "steel maker returning 14.7% on equity and 12.9% on capital. Steel is a "
            "cyclical that the market pays single digits for through a cycle; this is priced "
            "as though the cycle does not exist. A 12.6% premium is thin compensation for "
            "that, the book is barely covered at 1.35x with a day to run, and 0.09x QIB on "
            "day two of three is not the shape of an issue institutions want."
        ),
    ),
    IPO(
        name="Runwal Enterprises", call="SKIP", tone="fail",
        dates="25–29 Sep (closes Tuesday)", band="₹290–305", size="₹500 Cr",
        split="100% fresh",
        gmp="₹30", gmp_pct=9.8, expected="~+7%",
        apply_as="—", horizon="—",
        book="Fri close: 0.42x · QIB 0.96x · HNI 0.28x · retail 0.18x",
        flags=(("retail 0.18x", "fail"), ("under-subscribed overall", "fail"),
               ("realty at a 10% premium", "warn")),
        stats=(("issue", "₹500 Cr"), ("fresh", "100%"), ("band", "₹290–305"),
               ("lot", "—")),
        note=(
            "Retail has taken 18% of its quota and the issue as a whole is at 0.42x. A "
            "₹500 Cr realty issue that the retail book is ignoring, with a 9.8% grey-market "
            "premium that leaves about seven points after the measured overstatement. QIB "
            "at 0.96x is the only part holding up. There is no version of this worth an "
            "application at ₹305."
        ),
    ),
    IPO(
        name="Acevector", call="AVOID", tone="fail",
        dates="25–29 Sep (closes Tuesday)", band="₹30–32", size="₹420 Cr",
        split="₹287 Cr fresh / ₹133 Cr OFS",
        gmp="₹2", gmp_pct=6.2, expected="~+4%",
        apply_as="—", horizon="—",
        book="Fri close: 0.23x · HNI 0.42x · retail 0.62x · QIB 0x",
        flags=(("QIB literally zero", "fail"), ("0.23x overall", "fail"),
               ("Snapdeal's parent", "warn")),
        stats=(("issue", "₹420 Cr"), ("OFS share", "32%"), ("band", "₹30–32"),
               ("GMP", "₹2")),
        note=(
            "Snapdeal's parent, at 0.23x with two days gone and not one rupee of QIB. A ₹2 "
            "premium on a ₹32 issue is four points after the overstatement, which is inside "
            "the noise of a listing day. Every part of the book that can be read says the "
            "market does not want it at this price."
        ),
    ),
    IPO(
        name="Shah Investor’s Home", call="AVOID", tone="fail",
        dates="28–30 Sep (opens Monday)", band="₹159–167", size="₹90 Cr",
        split="100% fresh",
        gmp="₹12", gmp_pct=7.2, expected="~+5%",
        apply_as="—", horizon="—",
        book="opens Monday",
        flags=(("PAT −44%", "fail"), ("RoE 14.7% → 7.6%", "fail"),
               ("operating cash flow −₹19.7 Cr", "fail"), ("26.9x for all of it", "fail")),
        stats=(("P/E post", "26.94x"), ("P/E pre", "20.07x"), ("RoE", "7.59%"),
               ("RoCE", "10.61%"), ("FY26 income", "₹72.4 Cr, −23%"),
               ("FY26 PAT", "₹13.1 Cr, −44%"), ("op. cash flow", "−₹19.7 Cr"),
               ("lot", "85 sh")),
        note=(
            "Revenue down 23%, profit down 44%, return on equity halved from 14.7% to 7.6%, "
            "return on capital from 20.4% to 10.6%, and operating cash flow negative ₹19.7 "
            "Cr &mdash; and the ask is 26.9 times post-issue earnings, a higher multiple "
            "than the business earned when it was twice as profitable. A broker listing into "
            "a market that entered a Downtrend on Thursday, at the top of its own valuation "
            "range, on shrinking numbers. The 7.2% premium is the market's politeness."
        ),
    ),
    IPO(
        name="Vishal Nirmiti", call="AVOID — zero GMP", tone="fail",
        dates="30 Sep–5 Oct", band="₹220", size="—", split="—",
        gmp="₹0", gmp_pct=0.0, expected="~−7%",
        apply_as="—", horizon="—", book="not open",
        flags=(("zero GMP", "fail"),),
        stats=(("band", "₹220"), ("opens", "30 Sep")),
        note=(
            "No grey-market premium at all. Measured over 295 listings a zero GMP has "
            "averaged &minus;6.6% and listed positive 29% of the time, which is a coin flip "
            "weighted against you for the privilege of locked funds."
        ),
    ),
    IPO(
        name="Nityas Gems", call="AVOID — zero GMP", tone="fail",
        dates="30 Sep–5 Oct", band="₹75", size="—", split="—",
        gmp="₹0", gmp_pct=0.0, expected="~−7%",
        apply_as="—", horizon="—", book="not open",
        flags=(("zero GMP", "fail"),),
        stats=(("band", "₹75"), ("opens", "30 Sep")),
        note="Same as above, and gems and jewellery on top of it.",
    ),
]


LEAD_27 = (
    "Sunday 27 September. <strong>Nothing on the board has moved since Friday's close</strong> "
    "&mdash; the exchange was shut, so every subscription figure below is the same one the "
    "26 September review carried, and the grey-market quotes have not been re-read. The calls "
    "are unchanged and are repeated here rather than left on yesterday's page, because "
    "<strong>tomorrow is the day they are acted on</strong>: Moneyview and A-One Steels close, "
    "SRIT India and Shah Investor's Home open. "
    "Expected listing is the GMP percentage less 2.6 points &mdash; the overstatement "
    "<code>backtest_gmp</code> measured over 295 listings (r&nbsp;=&nbsp;0.87). "
    "<strong>Applied so far:</strong> Adroit Industries sHNI on 23 Sep (listed, sold); "
    "Moneyview HNI on 24 Sep; Orient Cables on 25 Sep. "
    "<strong>Held:</strong> NSE, 120 shares at &#8377;1,785 &mdash; still untracked, still "
    "without a stop, into a market that turned Downtrend on Thursday."
)

FOOTNOTE_27 = (
    "<strong>Read the books again on Monday before applying.</strong> The two issues closing "
    "tomorrow have one day left and the QIB column is where it will show: institutions bid on "
    "the final day, so Moneyview at 0.25x and A-One at 0.09x are not yet verdicts. Orient "
    "Cables at 0.01x with two days left is the one to watch &mdash; on a &#8377;552 Cr issue, a "
    "QIB book that finishes under 1x means retail and HNI carried it alone, and that is a "
    "listing to sell into rather than hold. "
    "German Green Steel still has a grey-market quote and no exchange book matched: the two "
    "sources name the company differently and a name is never guessed at."
)


LEAD_28 = (
    "Monday 28 September, read again at 09:00 after the pre-open mail. "
    "<strong>Overnight the grey market moved and two of the moves matter.</strong> "
    "Runwal Enterprises has halved, &#8377;30 to &#8377;14 &mdash; 9.8% to 4.6%, which after the "
    "2.6-point overstatement is about two points and inside the noise of a listing day; the SKIP "
    "hardens. Orient Cables firmed &#8377;80 to &#8377;90, 29.4% to 33.1%, which is the market "
    "disagreeing with that 0.01x QIB book. SRIT India edged up to 25.4% and Shah Investor's Home "
    "down to 6.0% &mdash; both in the direction the calls already point. Moneyview and A-One are "
    "unchanged. Subscription figures are still Friday's close; the exchange book updates through "
    "the session. "
    "<strong>Today is the day four of these change "
    "status</strong>: SRIT India and Shah Investor's Home open, Moneyview and A-One Steels "
    "close. The subscription figures below are still Friday's close &mdash; the exchange book "
    "updates through the session, so re-read it before applying rather than acting on these. "
    "Expected listing is the GMP percentage less 2.6 points, the overstatement "
    "<code>backtest_gmp</code> measured over 295 listings (r&nbsp;=&nbsp;0.87). "
    "<strong>Applied:</strong> Adroit sHNI 23 Sep (listed, sold); Moneyview HNI 24 Sep; "
    "Orient Cables 25 Sep. <strong>Held:</strong> NSE, 120 at &#8377;1,785, still without a "
    "stop, in a market that has been in a Downtrend since Thursday."
)

FOOTNOTE_28 = (
    "<strong>The one number to read again before applying to SRIT is its day-one book.</strong> "
    "A no-OFS issue at 21x with 30% return on equity is the best structure on this board, and "
    "an opening-day book under 1x would say the market disagrees with that reading. "
    "For the two closing today, QIB is now decisive rather than indicative: institutions bid on "
    "the final day, so Moneyview at 0.25x and A-One at 0.09x are Friday's picture, not the "
    "verdict. Orient Cables closes tomorrow with QIB at 0.01x &mdash; on a &#8377;552 Cr issue a "
    "book that finishes under 1x means retail and HNI carried it alone, and that is a listing "
    "to sell into rather than hold."
)

def _for_28() -> list[IPO]:
    """The 26 September calls, restated for the day they are acted on.

    The research is the same research — nothing moved over a shut weekend — so
    the stats, flags and notes are reused rather than retyped, which is what
    keeps a correction to one of them from living in only one copy. What is
    rewritten is the part that is about *today*: which issues open, which close,
    and what a reader is supposed to do about it this morning.
    """
    today = {
        "Moneyview": ("APPLIED — closes today", "24–28 Sep (CLOSES TODAY)"),
        "A-One Steels": ("SKIP — closes today", "24–28 Sep (CLOSES TODAY)"),
        "SRIT India": ("APPLY — opens today", "28–30 Sep (OPENS TODAY)"),
        "Shah Investor’s Home": ("AVOID — opens today", "28–30 Sep (OPENS TODAY)"),
        "Orient Cables": ("APPLIED — closes tomorrow", "25–29 Sep (closes tomorrow)"),
        "Acevector": ("AVOID", "25–29 Sep (closes tomorrow)"),
        "German Green Steel": ("WATCH — no book to read", "25–29 Sep (closes tomorrow)"),
        "Runwal Enterprises": ("SKIP", "25–29 Sep (closes tomorrow)"),
    }
    out = []
    for ipo in IPOS_2026_09_26:
        if ipo.name in today:
            call, dates = today[ipo.name]
            out.append(replace(ipo, call=call, dates=dates))
        else:
            out.append(ipo)
    return out


IPOS_2026_09_28 = _for_28()

LEAD_29 = (
    "Tuesday 29 September, re-read at 09:15 against the live book. "
    "<strong>Monday was ugly and it matters here.</strong> The Nifty fell 360 points to 22,780, "
    "a six-month low, under 23,000 for the first time since April, decliners beating advancers "
    "about 2.5 to 1 &mdash; Trump rejected Iran&rsquo;s Hormuz offer and crude went to $107. "
    "The Rally Attempt that began on 25 September is dead: yesterday&rsquo;s new low at 22,762 "
    "ended it, and the new condition is holding above 22,762 for three sessions. India is now "
    "one of thirteen countries in a Downtrend, up from ten. "
    "<strong>Four issues close today</strong>: Orient Cables, Acevector, German Green Steel and "
    "Runwal. "
    "<strong>The number of the day is Orient Cables&rsquo; QIB at 0.06x</strong> with hours "
    "left, on an 8.32x book carried by HNI at 17.37x and retail at 9.16x. Moneyview went 0.25x "
    "to 58.68x on its own final day, so this is not yet settled &mdash; but it is the last day "
    "it can move. "
    "<strong>Two corrections to yesterday.</strong> Acevector covered, 0.96x to 1.15x with QIB "
    "at 1.03x, so the under-subscription risk I flagged is gone; the AVOID now rests on the "
    "6.2% GMP alone. And SRIT India cleared 1x on day two with retail at 1.61x, which does not "
    "restore the sHNI leg &mdash; that needed a 3x day-one book and got 0.67x &mdash; but it "
    "does say the retail call was the right half to keep. "
    "Expected listing is the GMP percentage less 2.6 points, the overstatement "
    "<code>backtest_gmp</code> measured over 295 listings (r&nbsp;=&nbsp;0.87). "
    "<strong>Applied:</strong> Adroit sHNI 23 Sep (listed, sold); Moneyview HNI 24 Sep "
    "(closed 44.17x, QIB 58.68x); Orient Cables retail 25 Sep. "
    "<strong>Held:</strong> nothing in equities &mdash; NSE was sold Monday at &#8377;1,767.30 "
    "and the proceeds parked in LIQUIDCASE, which on a day the index lost 1.56% was the "
    "accidental right place to be."
)

FOOTNOTE_29 = (
    "<strong>What today actually decides.</strong> Three of the four closing are already "
    "called and need nothing: Runwal at 0.71x with retail at 0.42x and about two points of "
    "expected listing, Acevector covered but thin, German Green Steel closing without ever "
    "publishing a readable book &mdash; which is the whole reason it stayed a WATCH and never "
    "became a call. The live one is Orient Cables, and the plan is unchanged: sell into the "
    "listing unless QIB finishes above 5x. "
    "<strong>The honest counterweight</strong> is that Moneyview just proved a flat "
    "penultimate-day institutional book means nothing, so 0.06x is not evidence of absence "
    "yet. If it finishes there, an issue carried to 8x by HNI and retail with institutions "
    "out is a supply problem waiting for the first week of trading, and 5 October is the date "
    "to have an exit ready for. "
    "<strong>And the market is the bigger fact.</strong> A six-month low with crude at $107 "
    "is a poor tape to list into, whatever the book says. Nothing on this page is a reason to "
    "hold a listing gain past the open."
)


def _for_29() -> list[IPO]:
    """Monday's closing books and grey-market marks, on Tuesday's calls.

    Unlike ``_for_28``, this does not reuse the prior stats: Monday was a live
    session and the subscription figures moved materially on every open issue —
    Moneyview's QIB alone went 0.25x to 58.68x. Reusing them would restate
    Friday's picture under Tuesday's date, which is the failure the
    ``_for_28`` docstring is guarding against in the other direction.
    """
    # (call, dates, gmp, gmp_pct, expected, book) — None leaves the field alone.
    today: dict[str, dict[str, object]] = {
        "Moneyview": dict(
            call="APPLIED — closed, awaiting allotment",
            dates="24–28 Sep (CLOSED)",
            book="Final: 44.17x · QIB 58.68x · HNI 92.71x · retail 15.31x",
            flags=(("best GMP on the board", "pass"), ("QIB 58.7x — the case made", "pass"),
                   ("PAT flat on +43% revenue", "warn"), ("D/E 2.27x", "warn")),
        ),
        "A-One Steels": dict(
            call="SKIP — closed",
            dates="24–28 Sep (CLOSED)",
            gmp="₹40", gmp_pct=9.9, expected="~+7%",
            book="Final: 7.14x · QIB 0.42x · HNI 16.77x · retail 6.91x",
            flags=(("24.6x for a steel maker", "fail"), ("RoE 14.7%", "warn"),
                   ("QIB finished 0.42x", "fail"), ("GMP faded 13.8% → 9.9%", "warn")),
        ),
        "Orient Cables": dict(
            call="APPLIED — closes today",
            dates="25–29 Sep (CLOSES TODAY)",
            gmp="₹72", gmp_pct=26.5, expected="~+24%",
            book="Tue 09:00: 8.32x · QIB 0.06x · HNI 17.37x · retail 9.16x",
            flags=(("RoE 25.8%", "pass"), ("8.32x overall", "pass"),
                   ("QIB 0.06x with hours left", "fail"), ("GMP ₹90 → ₹80 → ₹72", "warn")),
        ),
        "Acevector": dict(
            call="AVOID — it covered, the call still stands",
            dates="25–29 Sep (CLOSES TODAY)",
            book="Tue 09:00: 1.15x · QIB 1.03x · HNI 1.25x · retail 1.36x",
            flags=(("covered — the under-subscription risk is gone", "pass"),
                   ("1.15x is thin for a ₹420 Cr issue", "warn"),
                   ("GMP 6.2% → ~+4% after overstatement", "warn")),
        ),
        "German Green Steel": dict(
            call="WATCH — closes today, no book to read",
            dates="25–29 Sep (CLOSES TODAY)",
            gmp="₹25", gmp_pct=18.0, expected="~+15%",
            book="No subscription figures published, on its closing day",
        ),
        "Runwal Enterprises": dict(
            call="SKIP — closes today",
            dates="25–29 Sep (CLOSES TODAY)",
            gmp="₹14", gmp_pct=4.6, expected="~+2%",
            book="Tue 09:00: 0.71x · QIB 1.05x · HNI 0.94x · retail 0.42x",
            flags=(("retail 0.42x", "fail"), ("0.71x on the final day", "fail"),
                   ("GMP back to ₹14 — still ~+2% after overstatement", "warn")),
        ),
        "SRIT India": dict(
            call="APPLY, retail only — downgraded on its own test",
            dates="28–30 Sep (closes tomorrow)",
            gmp="₹33", gmp_pct=25.4, expected="~+23%",
            book="Day 2: 1.00x · retail 1.61x · HNI 0.90x · QIB 0x",
            apply_as="Retail only — the sHNI leg needed a 3x day-1 book and got 0.67x",
            flags=(("no OFS — every rupee goes in", "pass"), ("RoE 30.2%", "pass"),
                   ("cleared 1x on day 2", "pass"), ("QIB still absent with a day left", "warn")),
        ),
        "Shah Investor’s Home": dict(
            call="AVOID — confirmed by the book",
            dates="28–30 Sep (closes tomorrow)",
            gmp="₹14", gmp_pct=8.4, expected="~+6%",
            book="Day 2: 0.31x · QIB 0.5x · HNI 0.25x · retail 0.24x",
        ),
        "Nityas Gems": dict(
            call="WATCH — opens tomorrow",
            dates="30 Sep–5 Oct (opens tomorrow)",
            gmp="₹9", gmp_pct=12.0, expected="~+9%",
            flags=(("GMP ₹0 → ₹5 → ₹9 in two sessions", "warn"), ("no book until it opens", "warn")),
        ),
        "Vishal Nirmiti": dict(
            call="AVOID — opens tomorrow at a near-zero GMP",
            dates="30 Sep–5 Oct (opens tomorrow)",
            gmp="₹2", gmp_pct=0.9, expected="~−2%",
        ),
    }
    out = []
    for ipo in IPOS_2026_09_26:
        change = today.get(ipo.name)
        out.append(replace(ipo, **change) if change else ipo)  # type: ignore[arg-type]
    return out


IPOS_2026_09_29 = _for_29()


LEAD_30 = (
    "Wednesday 30 September, read at 10:30 against the live book. "
    "<strong>Tomorrow is the first listing day, and it is the one that matters.</strong> "
    "Moneyview lists 1 October at a grey-market premium of &#8377;13, 38.2% &mdash; about "
    "36% after the 2.6-point overstatement &mdash; having closed at 44.17x with QIB at "
    "58.68x. The plan has not changed since the day it was applied for: <strong>sell at the "
    "open</strong>. The case was the discount, not the franchise, and holding past the open "
    "means owning the margin question on a lender whose profit went nowhere on 43% revenue "
    "growth. A-One Steels lists the same day at 8.6%; we skipped it and that is fine either "
    "way. "
    "<strong>SRIT India closed today at 4.16x &mdash; and repeated the Orient Cables "
    "pattern.</strong> Retail 6.04x, HNI 5.25x, <strong>QIB 0.03x</strong>. That is the "
    "second issue this week carried entirely by retail and high-net-worth money with "
    "institutions absent, and it converts the retail-only call into a listing-day sell "
    "rather than anything to hold. "
    "<strong>Two skips were paid for today.</strong> Runwal&rsquo;s premium collapsed to "
    "&#8377;2, 0.7%, and German Green Steel halved to 9.4% &mdash; both called on structure "
    "rather than on GMP, one for never covering its retail book and one for never publishing "
    "a book at all. "
    "Expected listing is the GMP percentage less 2.6 points, the overstatement "
    "<code>backtest_gmp</code> measured over 295 listings (r&nbsp;=&nbsp;0.87). "
    "<strong>Applied:</strong> Moneyview HNI 24 Sep (lists tomorrow); Orient Cables retail "
    "25 Sep (lists 5 Oct). <strong>Held:</strong> nothing in equities &mdash; the book is "
    "LIQUIDCASE and nothing else, on a day our own breadth reading fell to 36%."
)

FOOTNOTE_30 = (
    "<strong>Orient Cables firmed rather than faded: &#8377;72 to &#8377;85, 31.3%, with "
    "five sessions still to run before it lists.</strong> Its QIB book never arrived &mdash; "
    "0.06x against 8.32x overall &mdash; so the test set on Monday was not met and the plan "
    "stands: sell into the listing. It is worth being clear that the grey market is "
    "disagreeing with that reading, and the grey market has an r of 0.87 with realised "
    "listing gains. What it does not price is the week after, which is where an issue "
    "carried by HNI at 17x with institutions absent has to find real holders. "
    "<strong>Shah Investor&rsquo;s Home covered, at 1.1x with QIB at 1.08x.</strong> The "
    "AVOID was never about coverage &mdash; it was profit down 44% and return on equity "
    "halving from 14.7% to 7.6% &mdash; so the call stands, but the book came in better "
    "than the one-in-four subscription it opened with and that is worth recording rather "
    "than quietly dropping."
)


def _for_30() -> list[IPO]:
    """Tuesday&rsquo;s closes, Wednesday&rsquo;s listings, and two new issues open.

    Six of the ten are now closed and waiting to list, so their subscription
    books are final and are labelled as such. The grey-market marks moved
    materially on four of them overnight, which is the reason this is rebuilt
    rather than pointed at yesterday&rsquo;s list.
    """
    today: dict[str, dict[str, object]] = {
        "Moneyview": dict(
            call="APPLIED — LISTS TOMORROW, sell at the open",
            dates="listed 1 Oct · closed 44.17x",
            gmp="₹13", gmp_pct=38.2, expected="~+36%",
            book="Final: 44.17x · QIB 58.68x · HNI 92.71x · retail 15.31x",
        ),
        "A-One Steels": dict(
            call="SKIPPED — lists tomorrow",
            dates="listed 1 Oct · closed 7.14x",
            gmp="₹35", gmp_pct=8.6, expected="~+6%",
        ),
        "Orient Cables": dict(
            call="APPLIED — sell into the listing",
            dates="lists 5 Oct · closed 8.32x",
            gmp="₹85", gmp_pct=31.3, expected="~+29%",
            book="Final: 8.32x · QIB 0.06x · HNI 17.37x · retail 9.16x",
            flags=(("RoE 25.8%", "pass"), ("GMP firmed ₹72 → ₹85", "pass"),
                   ("QIB finished 0.06x", "fail"), ("HNI and retail carried it alone", "warn")),
        ),
        "Runwal Enterprises": dict(
            call="SKIPPED — and the premium collapsed",
            dates="lists 5 Oct · closed 0.71x",
            gmp="₹2", gmp_pct=0.7, expected="~−2%",
            flags=(("GMP ₹14 → ₹2 in a session", "fail"), ("never covered", "fail")),
        ),
        "German Green Steel": dict(
            call="WATCH — never published a book, premium halved",
            dates="lists 5 Oct",
            gmp="₹13", gmp_pct=9.4, expected="~+7%",
            flags=(("GMP ₹25 → ₹13", "fail"), ("no subscription figures, ever", "fail")),
        ),
        "Acevector": dict(
            call="AVOIDED — covered, listed at a thin premium",
            dates="lists 5 Oct · closed 1.15x",
            gmp="₹2", gmp_pct=6.3, expected="~+4%",
        ),
        "SRIT India": dict(
            call="APPLIED retail — closed today, sell at the open",
            dates="28–30 Sep (CLOSED TODAY)",
            gmp="₹31", gmp_pct=23.8, expected="~+21%",
            book="Final: 4.16x · retail 6.04x · HNI 5.25x · QIB 0.03x",
            apply_as="Retail only — the sHNI leg needed a 3x day-1 book and got 0.67x",
            flags=(("no OFS — every rupee goes in", "pass"), ("RoE 30.2%", "pass"),
                   ("4.16x overall", "pass"), ("QIB 0.03x — the Orient pattern again", "fail")),
        ),
        "Shah Investor’s Home": dict(
            call="AVOID — it covered, the call was never about coverage",
            dates="28–30 Sep (CLOSED TODAY)",
            gmp="₹15", gmp_pct=9.0, expected="~+6%",
            book="Final: 1.10x · QIB 1.08x · HNI 1.59x · retail 0.90x",
            flags=(("covered at 1.1x", "pass"), ("PAT −44%", "fail"),
                   ("RoE 14.7% → 7.6%", "fail"), ("retail stayed under 1x", "warn")),
        ),
        "Vishal Nirmiti": dict(
            call="AVOID — opened today, premium still near nothing",
            dates="30 Sep–5 Oct (OPENS TODAY)",
            gmp="₹6", gmp_pct=2.7, expected="~0%",
            flags=(("GMP ₹0 → ₹2 → ₹6", "warn"), ("still under 3%", "fail")),
        ),
        "Nityas Gems": dict(
            call="WATCH — opened today, no book matched yet",
            dates="30 Sep–5 Oct (OPENS TODAY)",
            gmp="₹5", gmp_pct=6.7, expected="~+4%",
        ),
    }
    out = []
    for ipo in IPOS_2026_09_26:
        change = today.get(ipo.name)
        out.append(replace(ipo, **change) if change else ipo)  # type: ignore[arg-type]
    return out


IPOS_2026_09_30 = _for_30()


LEAD_01 = (
    "Thursday 1 October, written at 08:00 before the bell. "
    "<strong>Two calls were overturned on the final day, both the same way, and that is the "
    "note worth reading.</strong> SRIT India finished with QIB at <strong>91.84x</strong>, "
    "HNI at 312.99x and retail at 63.7x. On Tuesday it sat at 0.03x and this page called it "
    "&ldquo;the Orient Cables pattern again&rdquo; &mdash; an issue carried by retail with "
    "institutions absent. It was nothing of the kind. Shah Investor&rsquo;s Home, carrying an "
    "AVOID, closed at QIB 28.05x and HNI 95.54x from 1.1x the day before. "
    "<strong>That is the second and third time this week the same mistake was made.</strong> "
    "Moneyview went 0.25x to 58.68x on its own last day; the lesson was written down and then "
    "applied as a warning to SRIT anyway. Institutions bid on the final day. A low QIB book "
    "with a day left is <em>not information</em>, and this page should stop treating it as any. "
    "<strong>Moneyview and A-One Steels list today.</strong> Moneyview at a grey-market premium "
    "of &#8377;13, 38.2%, about 36% after the overstatement &mdash; the plan from the day it "
    "was applied for is unchanged: sell at the open. The case was the discount, not the "
    "franchise. "
    "Expected listing is the GMP percentage less 2.6 points, the overstatement "
    "<code>backtest_gmp</code> measured over 295 listings (r&nbsp;=&nbsp;0.87). "
    "<strong>Applied:</strong> Moneyview HNI 24 Sep (lists today); Orient Cables retail 25 Sep "
    "(lists 5 Oct); SRIT India retail 28 Sep (lists 6 Oct). "
    "<strong>Held:</strong> nothing in equities. The Nifty closed September 6% lower at 22,620, "
    "a six-month-low close, on Day 2 of a rally attempt."
)

FOOTNOTE_01 = (
    "<strong>What the three reversals actually teach.</strong> Orient Cables, Moneyview, SRIT "
    "India and Shah Investor&rsquo;s Home all showed a thin or absent QIB book on the "
    "penultimate day. Three of the four finished with institutional books between 28x and 92x. "
    "The exception is Orient, which finished at 0.06x &mdash; so the signal is not useless, it "
    "is simply far weaker than this page has been treating it, and it cannot be read before "
    "the final day closes. The rule going forward: <strong>quote the QIB book, do not forecast "
    "from it.</strong> "
    "<strong>Orient Cables is still the one to watch</strong>, and for the opposite reason to "
    "the one stated on Monday. It is the only issue this week whose institutional book never "
    "arrived, it lists 5 October at a 31% premium, and an issue carried to 8.32x by HNI at "
    "17.37x with QIB at 0.06x has to find real holders in the first week of trading. The plan "
    "is unchanged and now rests on evidence rather than on a pattern that turned out not to "
    "be one."
)


def _for_01() -> list[IPO]:
    """Final books for everything that closed, and two listings today.

    Rebuilt rather than pointed at the 30th because the final-day subscription
    figures landed overnight and reversed two calls. Reusing yesterday's list
    would restate the reading that was wrong.
    """
    today: dict[str, dict[str, object]] = {
        "Moneyview": dict(
            call="APPLIED — LISTS TODAY, sell at the open",
            dates="lists 1 Oct · closed 44.17x",
            gmp="₹13", gmp_pct=38.2, expected="~+36%",
        ),
        "A-One Steels": dict(
            call="SKIPPED — lists today",
            dates="lists 1 Oct · closed 7.14x",
            gmp="₹35", gmp_pct=8.6, expected="~+6%",
        ),
        "SRIT India": dict(
            call="APPLIED retail — the QIB warning was wrong",
            dates="lists 6 Oct · closed with QIB 91.84x",
            book="Final: QIB 91.84x · HNI 312.99x · retail 63.70x",
            flags=(("no OFS — every rupee goes in", "pass"), ("RoE 30.2%", "pass"),
                   ("QIB 0.03x → 91.84x on the last day", "pass"),
                   ("this page called it a retail-only book — wrong", "fail")),
        ),
        "Shah Investor’s Home": dict(
            call="AVOIDED — and the book says the market disagreed",
            dates="lists 6 Oct · closed with QIB 28.05x",
            book="Final: QIB 28.05x · HNI 95.54x · retail 19.26x",
            flags=(("QIB 0.5x → 28.05x on the last day", "pass"),
                   ("PAT −44%", "fail"), ("RoE 14.7% → 7.6%", "fail"),
                   ("avoided on fundamentals, not on the book", "warn")),
        ),
        "Orient Cables": dict(
            call="APPLIED — the only book that never arrived",
            dates="lists 5 Oct · closed 8.32x",
            gmp="₹85", gmp_pct=31.3, expected="~+29%",
        ),
        "Vishal Nirmiti": dict(
            call="AVOID — open, and the book is not there",
            dates="30 Sep–5 Oct (open)",
            book="Day 2: 0.05x · QIB 0.96x · HNI 0.01x · retail 0.06x",
            flags=(("0.05x on day two", "fail"), ("GMP 2.7%", "fail")),
        ),
        "Nityas Gems": dict(
            call="WATCH — open, no book matched yet",
            dates="30 Sep–5 Oct (open)",
            gmp="₹5", gmp_pct=6.7, expected="~+4%",
        ),
    }
    out = []
    for ipo in IPOS_2026_09_26:
        change = today.get(ipo.name)
        out.append(replace(ipo, **change) if change else ipo)  # type: ignore[arg-type]
    return out


IPOS_2026_10_01 = _for_01()


LEAD_05 = (
    "Monday 5 October, written at 10:45. "
    "<strong>Orient Cables finished at 97.28x and lists today.</strong> On the morning of its "
    "final day this page had it at 8.32x with QIB at 0.06x and called that the number of the "
    "day. The grey-market premium has since risen &#8377;85 to &#8377;110, an indicative "
    "listing near &#8377;382 against a &#8377;272 band &mdash; about +40%. "
    "<strong>That is the fourth time the same mistake would have been made</strong>, after "
    "Moneyview (0.25x to 58.68x), SRIT India (0.03x to 91.84x) and Shah Investor&rsquo;s Home "
    "(1.1x to 28.05x). The rule written here on 1 October &mdash; <em>quote the QIB book, do "
    "not forecast from it</em> &mdash; has now been tested four times and held every time. "
    "<strong>Nothing was allotted.</strong> The broker shows no Orient Cables, no Moneyview and "
    "no A-One Steels; the account holds LIQUIDCASE and nothing else. At 97.28x overall and "
    "44.17x for Moneyview, retail and HNI allotment is a lottery and this is the ordinary "
    "outcome, not a failure &mdash; but it should be confirmed against the Console rather than "
    "inferred from an empty holdings list. "
    "<strong>The generated board is unavailable today.</strong> <code>show_ipos</code> reports "
    "that the source has restructured and carries no Mainboard GMP table at all, so the numbers "
    "above are read from the exchange and grey-market pages directly. The parser needs fixing "
    "before that section is trusted again."
)

FOOTNOTE_05 = (
    "<strong>What four reversals in one week actually establish.</strong> Every issue this page "
    "flagged for a thin institutional book &mdash; Moneyview, SRIT, Shah Investor&rsquo;s Home, "
    "Orient Cables &mdash; closed with a heavy one. Not one exception. A QIB figure read before "
    "the final session closes is not weak evidence; on this sample it is anti-evidence, and the "
    "only honest use of it is to report the number and wait. "
    "The sell-into-the-listing plan for Orient rested on QIB finishing under 5x. It finished far "
    "above, so the plan&rsquo;s premise is gone &mdash; which is moot here, since nothing was "
    "allotted, but it would not have been moot at ten lakh. "
    "<strong>The market it lists into is the other half.</strong> The Nifty closed 1 October at "
    "22,421.95, invalidating the second rally attempt in a week, and twenty-seven countries are "
    "now in a MarketSmith Downtrend against nine in a confirmed uptrend. A 40% indicative "
    "premium is a grey-market quote, not a print."
)


def _for_05() -> list[IPO]:
    """Listing day for the 25–29 September cohort.

    The subscription figures here are final and come from the exchange rather
    than from the generated board, which is down.
    """
    today: dict[str, dict[str, object]] = {
        "Orient Cables": dict(
            call="LISTS TODAY — not allotted",
            dates="lists 5 Oct · closed 97.28x",
            gmp="₹110", gmp_pct=40.4, expected="~+38%",
            book="Final: 97.28x overall — from 8.32x on the final morning",
            flags=(("RoE 25.8%", "pass"), ("97.28x final book", "pass"),
                   ("the 0.06x QIB read was wrong, as it was three times before", "fail")),
        ),
        "Moneyview": dict(
            call="LISTED 1 Oct — not allotted",
            dates="listed 1 Oct · closed 44.17x",
        ),
        "A-One Steels": dict(
            call="LISTED 1 Oct — skipped",
            dates="listed 1 Oct · closed 7.14x",
        ),
        "SRIT India": dict(
            call="LISTS 6 Oct — QIB 91.84x",
            dates="lists 6 Oct",
        ),
        "Shah Investor’s Home": dict(
            call="LISTS 6 Oct — avoided, QIB 28.05x",
            dates="lists 6 Oct",
        ),
    }
    out = []
    for ipo in IPOS_2026_09_26:
        change = today.get(ipo.name)
        out.append(replace(ipo, **change) if change else ipo)  # type: ignore[arg-type]
    return out


IPOS_2026_10_05 = _for_05()


LEAD_06 = (
    "Tuesday 6 October, written at 09:45. "
    "<strong>SRIT India and Shah Investor&rsquo;s Home list today, and neither was "
    "allotted.</strong> The broker holds LIQUIDCASE and nothing else; at a 91.84x QIB book "
    "for SRIT, retail allotment was always a lottery. SRIT&rsquo;s grey-market premium has run "
    "from &#8377;31 to <strong>&#8377;62, 47.7%</strong> &mdash; roughly +45% after the "
    "2.6-point overstatement &mdash; which is the fifth time in a fortnight that an issue this "
    "page flagged for a thin institutional book has ended up in demand. "
    "<strong>The whole September cohort is now settled and the scoreboard is one-sided.</strong> "
    "Moneyview 0.25x&rarr;58.68x, SRIT 0.03x&rarr;91.84x, Shah 1.1x&rarr;28.05x, Orient Cables "
    "8.32x&rarr;97.28x. Every single one. The rule written here on 1 October &mdash; "
    "<em>quote the QIB book, do not forecast from it</em> &mdash; has not been wrong once. "
    "<strong>Jio Platform is the next real decision</strong>, 21&ndash;23 October, already "
    "quoted at a &#8377;160 premium with no band published. It is the only name left on the "
    "board and it deserves proper work before it opens, not a GMP read on the morning. "
    "<strong>Held:</strong> nothing in equities."
)

FOOTNOTE_06 = (
    "<strong>Nothing was applied for and nothing was allotted this cycle</strong>, so the four "
    "reversals cost nothing in money. They cost something in method, which is the more useful "
    "loss: a number this page treated as decisive turned out to be noise until the final "
    "session closed, four times out of four, and it took the fourth before the rule was "
    "written down rather than merely noticed. "
    "<strong>The board itself is thinner than it looks.</strong> The four closed issues have "
    "dropped off the source entirely now that they have listed, so the only live row is Jio "
    "Platform in a fortnight. That is a gap worth using: the next decision is a large one and "
    "there is time to do the fundamentals properly instead of reading a grey-market quote at "
    "08:00 on the opening morning."
)


def _for_06() -> list[IPO]:
    """Listing day for SRIT and Shah; the cohort closes out."""
    today: dict[str, dict[str, object]] = {
        "SRIT India": dict(
            call="LISTS TODAY — not allotted",
            dates="lists 6 Oct · closed with QIB 91.84x",
            gmp="₹62", gmp_pct=47.7, expected="~+45%",
        ),
        "Shah Investor’s Home": dict(
            call="LISTS TODAY — avoided, not allotted",
            dates="lists 6 Oct · closed with QIB 28.05x",
            gmp="₹17", gmp_pct=10.2, expected="~+8%",
        ),
        "Orient Cables": dict(call="LISTED 5 Oct — not allotted", dates="listed 5 Oct · 97.28x"),
        "Moneyview": dict(call="LISTED 1 Oct — not allotted", dates="listed 1 Oct · 44.17x"),
        "A-One Steels": dict(call="LISTED 1 Oct — skipped", dates="listed 1 Oct · 7.14x"),
        "Vishal Nirmiti": dict(call="CLOSED — avoided", dates="closed 5 Oct · 0.05x"),
        "Nityas Gems": dict(call="CLOSED — watched, never applied", dates="closed 5 Oct"),
    }
    out = []
    for ipo in IPOS_2026_09_26:
        change = today.get(ipo.name)
        out.append(replace(ipo, **change) if change else ipo)  # type: ignore[arg-type]
    return out


IPOS_2026_10_06 = _for_06()


LEAD_07 = (
    "Wednesday 7 October, written at 09:30. "
    "<strong>Nothing is open for application today and nothing is held.</strong> The September "
    "cohort has listed out and dropped off the source; the board is down to two forward names, "
    "neither of which has a published price band. That is the gap the 6 October footnote asked "
    "for, so this entry spends it on <strong>Jio Platform&rsquo;s accounts rather than its "
    "grey-market quote</strong> &mdash; the largest IPO India has run, open 21&ndash;23 October. "
    "The numbers are now in: <strong>FY26 revenue &#8377;1,46,885 Cr (+14.6%), EBITDA "
    "&#8377;76,255 Cr at a 51.9% margin, PAT &#8377;30,049 Cr (+15.1%)</strong>, 524.4 M "
    "subscribers, ARPU &#8377;214. At the reported &#8377;13 lakh crore equity value that is "
    "<strong>about 43&times; FY26 earnings for 15% profit growth</strong>. "
    "Two structural facts cut opposite ways and both matter: the issue is "
    "<strong>100% fresh with no offer for sale</strong> &mdash; the one signal in an IPO that "
    "cannot be dressed, and the same one that made SRIT the pick last month &mdash; but "
    "<strong>&#8377;27,500 Cr of roughly &#8377;33,000 Cr goes to repaying borrowings</strong>, "
    "so it is a deleveraging, not an expansion. "
    "<strong>Held:</strong> nothing in equities."
)

FOOTNOTE_07 = (
    "<strong>HD Fire Protect&rsquo;s zero GMP is not a signal today and must not be read as "
    "one.</strong> Its band is not published until about 9 October, and a premium is a quote "
    "against a price: with no price there is nothing to quote. Our own calibration &mdash; a "
    "zero GMP has averaged &minus;6.6% over 295 listings &mdash; is drawn from issues whose "
    "band existed and whose grey market declined to bid. This is not that, and treating the two "
    "as the same number is precisely the error this page made four times in September when it "
    "called thin institutional books decisive and was wrong every time. "
    "<strong>The one genuinely new argument for Jio is allotment odds, not price.</strong> On a "
    "&#8377;218 Cr issue a retail application is a lottery &mdash; SRIT closed at 91.84&times; "
    "QIB and nothing came. The retail quota of a &#8377;33,000 Cr issue is larger in absolute "
    "rupees by more than two orders of magnitude, so for the first time this quarter an "
    "application has a real chance of being filled. That changes the arithmetic of applying "
    "far more than a 14% grey-market premium does."
)


def _for_07() -> list[IPO]:
    """Board down to two forward names; the Jio fundamentals, done early."""
    return [
        IPO(
            name="Jio Platform", call="WORK DONE EARLY — decide when the band prints", tone="warn",
            dates="21–23 Oct · allotment 26 Oct · lists 28 Oct",
            band="not published · reported ₹1,150–1,220",
            size="~₹33,000 Cr (reports range to ₹37,800 Cr)",
            split="100% fresh, no OFS — up to 27 Cr shares, FV ₹10",
            gmp="₹167", gmp_pct=13.7, expected="~+11%",
            apply_as="Retail — and this is the first issue this quarter where that is worth doing",
            horizon="Undecided until the band prints. 43× is not a listing-pop multiple.",
            book="opens 21 Oct · DRHP 19 Jun 2026",
            flags=(("no OFS — every rupee goes in", "pass"),
                   ("51.9% EBITDA margin", "pass"),
                   ("retail allotment actually plausible", "pass"),
                   ("~43× FY26 for 15% growth", "warn"),
                   ("₹27,500 Cr of it repays debt", "warn"),
                   ("band unpublished", "warn")),
            stats=(("FY26 revenue", "₹1,46,885 Cr"), ("FY26 EBITDA", "₹76,255 Cr"),
                   ("EBITDA margin", "51.9%"), ("FY26 PAT", "₹30,049 Cr"),
                   ("PAT growth", "+15.1%"), ("revenue growth", "+14.6%"),
                   ("subscribers", "524.4 M"), ("ARPU", "₹214/mo")),
            note=(
                "The quality is not in question &mdash; a 51.9% EBITDA margin on "
                "&#8377;1.47 lakh crore of revenue is a utility with a moat. The price is. "
                "Forty-three times earnings for 15% profit growth is a PEG near 2.9, and the "
                "growth that would justify it has to come from tariffs rather than "
                "subscribers: ARPU moved &#8377;206 to &#8377;214 in a year, under 4%, on a "
                "base of 524 million where there is not much of India left to add. Several "
                "houses expect the listing itself to trigger a tariff cycle, which is a "
                "reasonable thesis and an unproven one. "
                "<strong>Note what the fresh-issue structure does and does not say.</strong> "
                "No promoter is selling, which is genuinely rare at this size and removes the "
                "usual exit-at-the-top read. But 83% of the money repays borrowings. That "
                "lifts earnings by removing interest rather than by building anything, and a "
                "deleveraging is worth paying for at a lower multiple than a growth raise, "
                "not a higher one. "
                "No call today, by design: the band is the whole decision and it is not out."
            ),
        ),
        IPO(
            name="HD Fire Protect", call="WATCH — nothing to judge yet", tone="warn",
            dates="13–15 Oct · allotment 16 Oct · lists 21 Oct",
            band="announced ~9 Oct", size="₹700–750 Cr",
            split="100% OFS — 2.6 Cr shares, no fresh capital",
            gmp="₹0", gmp_pct=0.0, expected="—",
            apply_as="Undecided — no band, no book, no basis",
            horizon="Revisit 9 October when the band prints",
            book="opens 13 Oct",
            flags=(("100% OFS — nothing goes to the company", "fail"),
                   ("band unpublished", "warn"),
                   ("zero GMP is uninformative here, not bearish", "warn"),
                   ("Saudi Aramco among its customers", "pass")),
            stats=(("issue", "₹700–750 Cr"), ("shares offered", "2.6 Cr"),
                   ("fresh capital", "nil"), ("opens", "13 Oct"),
                   ("band due", "~9 Oct"), ("lists", "21 Oct")),
            note=(
                "The exact inverse of Jio on the one structural axis that matters: every "
                "rupee of this goes to selling shareholders and none to the business. That "
                "is not disqualifying &mdash; a clean OFS of a profitable niche manufacturer "
                "is an ordinary way to list &mdash; but it removes the only unfakeable "
                "signal an IPO offers, and it means the sellers chose this price. "
                "Fire-protection equipment with Saudi Aramco on the customer list is a real "
                "business with a real export book. None of that can be priced until 9 "
                "October, so there is no call here and will not be one until there is."
            ),
        ),
    ]


IPOS_2026_10_07 = _for_07()


LEAD_08 = (
    "Thursday 8 October, written at 09:45. "
    "<strong>HD Fire Protect published its band and the picture changed.</strong> "
    "&#8377;258&ndash;271, opening Monday 13 October, and the grey market moved from "
    "nothing to <strong>&#8377;80 &mdash; 29.5%</strong> within a day of the price existing. "
    "Yesterday this page refused to read its zero GMP as bearish, on the grounds that a "
    "premium is a quote against a price and there was no price. That was the right call and "
    "the board has now said so. "
    "<strong>The issue itself is harder than its grey market.</strong> At the top of the band "
    "the company lists at <strong>&#8377;4,749 Cr against FY26 profit of &#8377;116.79 Cr "
    "&mdash; 40.7&times; earnings for 6.4% profit growth</strong>, and every rupee of the "
    "&#8377;712 Cr goes to the promoter couple selling it. "
    "<strong>Jio Platform&rsquo;s premium keeps climbing</strong> &mdash; &#8377;185 now, from "
    "&#8377;167 yesterday and &#8377;160 on Monday &mdash; with the band still unpublished. "
    "<strong>Held:</strong> nothing in equities. Nothing is open for application today."
)

FOOTNOTE_08 = (
    "<strong>Two GMP sources disagree on HD Fire Protect today</strong>, one quoting "
    "&#8377;80 and one still showing zero, and that is worth stating rather than resolving "
    "by picking the one that suits. A grey-market quote has no print behind it; when the "
    "feeds diverge on the first day of a band, the honest reading is that the market has not "
    "settled, not that it has settled at the higher number. "
    "<strong>The structural case is the one this page keeps returning to.</strong> SRIT was "
    "worth applying for because every rupee went into the company. This is the inverse: a "
    "pure secondary sale by two promoters at forty times earnings, where the people who know "
    "the business best are the sellers and the proceeds build nothing. That is not "
    "disqualifying &mdash; a 30.75% EBITDA margin and Saudi Aramco on the customer list are "
    "real &mdash; but it means the entire case rests on the listing pop, and a listing pop is "
    "the one thing this page has been wrong about four times running when it tried to "
    "forecast it from the institutional book. Quote the QIB number on day two; do not "
    "predict it."
)


def _for_08() -> list[IPO]:
    """HD Fire Protect prices; Jio's premium keeps climbing on no band."""
    return [
        IPO(
            name="HD Fire Protect", call="DECIDE MONDAY — the band is out, the case is split",
            tone="warn",
            dates="13–15 Oct · anchors 12 Oct · allotment 16 Oct · lists 21 Oct",
            band="₹258–271", size="₹712 Cr at the top of the band",
            split="100% OFS — 2.62 Cr shares, both sellers are the promoters",
            gmp="₹80", gmp_pct=29.5, expected="~+27%",
            apply_as="Retail if applying at all — ₹14,905 at 55 shares",
            horizon="Listing-day sell. At 40.7× for 6.4% growth there is no hold case.",
            book="opens 13 Oct · anchors 12 Oct",
            flags=(("GMP 29.5% from a standing start", "pass"),
                   ("EBITDA margin 30.75%", "pass"),
                   ("100% OFS — nothing to the company", "fail"),
                   ("40.7× FY26 for 6.4% PAT growth", "fail"),
                   ("PAT growing slower than revenue", "warn"),
                   ("two GMP feeds disagree today", "warn")),
            stats=(("P/E post", "40.7×"), ("market cap", "₹4,749 Cr"),
                   ("FY26 revenue", "₹489.28 Cr"), ("revenue growth", "+13.0%"),
                   ("FY26 PAT", "₹116.79 Cr"), ("PAT growth", "+6.4%"),
                   ("EBITDA margin", "30.75%"), ("retail min", "₹14,905")),
            note=(
                "A good business at a price that needs the grey market to be right. "
                "Revenue grew 13% and profit 6.4%, so margin is compressing even at 30.75% "
                "&mdash; and the market is being asked for forty times earnings on that. "
                "Both sellers are the promoters and the company receives nothing, which is "
                "the exact inverse of the structure that made SRIT worth applying for last "
                "month. "
                "<strong>So the case is entirely the listing pop.</strong> A 29.5% premium "
                "appearing within a day of the band is genuine demand and not nothing; "
                "&#8377;712 Cr is also small enough that retail allotment is a real "
                "possibility rather than the lottery a &#8377;218 Cr issue was. The decision "
                "belongs on Monday with the anchor book in hand, and the QIB number on day "
                "two is the thing to read &mdash; not forecast."
            ),
        ),
        IPO(
            name="Jio Platform", call="WORK DONE — waiting on the band", tone="warn",
            dates="21–23 Oct · allotment 26 Oct · lists 28 Oct",
            band="still unpublished · reported ₹1,150–1,220",
            size="~₹33,000 Cr", split="100% fresh, no OFS — up to 27 Cr shares, FV ₹10",
            gmp="₹185", gmp_pct=15.2, expected="~+13%",
            apply_as="Retail — the one issue this quarter where allotment is plausible",
            horizon="Undecided until the band prints. 43× is not a listing-pop multiple.",
            book="opens 21 Oct · DRHP 19 Jun 2026",
            flags=(("no OFS — every rupee goes in", "pass"),
                   ("51.9% EBITDA margin", "pass"),
                   ("GMP ₹160 → ₹167 → ₹185 in three sessions", "pass"),
                   ("~43× FY26 for 15% growth", "warn"),
                   ("₹27,500 Cr of it repays debt", "warn"),
                   ("band still unpublished", "warn")),
            stats=(("FY26 revenue", "₹1,46,885 Cr"), ("FY26 EBITDA", "₹76,255 Cr"),
                   ("EBITDA margin", "51.9%"), ("FY26 PAT", "₹30,049 Cr"),
                   ("PAT growth", "+15.1%"), ("subscribers", "524.4 M"),
                   ("ARPU", "₹214/mo"), ("GMP", "₹185")),
            note=(
                "Unchanged from yesterday's work except the premium, which has risen for a "
                "third session &mdash; &#8377;160, &#8377;167, &#8377;185 &mdash; against a "
                "band nobody has published. At the reported &#8377;1,220 top that is 15.2%, "
                "so roughly 13% expected after the overstatement. "
                "A rising premium on an unpublished band is sentiment rather than "
                "information, and the thing that will actually decide this is still the "
                "number Reliance prints. Forty-three times earnings for 15% growth needs the "
                "tariff cycle several houses expect; 83% of the raise repays borrowings, "
                "which lifts earnings by removing interest rather than by building anything."
            ),
        ),
    ]


IPOS_2026_10_08 = _for_08()


LEAD_09 = (
    "Friday 9 October, written at 10:00. "
    "<strong>The market reverted to a Downtrend overnight and the grey market "
    "repriced both issues within a session.</strong> HD Fire Protect&rsquo;s premium fell "
    "from &#8377;80 to <strong>&#8377;55 &mdash; 29.5% to 20.3%</strong> &mdash; and Jio "
    "Platform&rsquo;s from &#8377;185 to &#8377;177. "
    "Nifty breached 22,217.30 intraday on Thursday and printed a fresh 52-week low of "
    "22,179.90; MarketSmith moved the status back to Downtrend this morning. "
    "<strong>This matters more for HD Fire than for Jio, because HD Fire opens on "
    "Monday.</strong> Its entire case was the listing pop &mdash; 40.7&times; FY26 earnings "
    "for 6.4% profit growth, 100% offer for sale, the company receives nothing &mdash; and the "
    "pop estimate has just fallen by a third before a single bid is placed. "
    "<strong>Held:</strong> nothing in equities. Nothing is open for application today."
)

FOOTNOTE_09 = (
    "<strong>A premium that moves 9.2 points in one session is telling you how much of it "
    "was sentiment.</strong> Nothing about HD Fire Protect changed yesterday: same band, same "
    "promoters selling, same 30.75% margin, same forty times earnings. What changed was the "
    "market, and a fifth of the expected listing gain went with it. That is worth holding "
    "against the number on the morning it opens, when the grey market will quote something "
    "again and it will feel like information. "
    "<strong>The anchor book on Monday is the first verifiable thing on this issue</strong>, "
    "and it is also where this page has been wrong four times in a row &mdash; flagging thin "
    "institutional demand as decisive and watching the issue run. So: read the anchor "
    "allocation, read the QIB number on day two, quote both, forecast neither."
)


def _for_09() -> list[IPO]:
    """The Downtrend reprices both premiums; HD Fire opens Monday."""
    return [
        IPO(
            name="HD Fire Protect", call="MONDAY — and the case got thinner overnight",
            tone="warn",
            dates="13–15 Oct · anchors 12 Oct · allotment 16 Oct · lists 21 Oct",
            band="₹258–271", size="₹712 Cr at the top of the band",
            split="100% OFS — 2.62 Cr shares, both sellers are the promoters",
            gmp="₹55", gmp_pct=20.3, expected="~+18%",
            apply_as="Retail if at all — ₹14,905 at 55 shares",
            horizon="Listing-day sell. At 40.7× for 6.4% growth there is no hold case.",
            book="anchors Monday 12 Oct · opens 13 Oct",
            flags=(("GMP ₹80 → ₹55 in one session", "fail"),
                   ("opens into a Downtrend", "fail"),
                   ("100% OFS — nothing to the company", "fail"),
                   ("40.7× FY26 for 6.4% PAT growth", "fail"),
                   ("EBITDA margin 30.75%", "pass"),
                   ("anchor book Monday — the first verifiable number", "warn")),
            stats=(("GMP yesterday", "₹80 · 29.5%"), ("GMP today", "₹55 · 20.3%"),
                   ("P/E post", "40.7×"), ("market cap", "₹4,749 Cr"),
                   ("FY26 revenue", "₹489.28 Cr"), ("FY26 PAT", "₹116.79 Cr"),
                   ("PAT growth", "+6.4%"), ("retail min", "₹14,905")),
            note=(
                "Nothing about the company changed yesterday. Same band, same promoters "
                "selling the whole of it, same 30.75% margin, same forty times earnings for "
                "single-digit growth. What changed was the market, and a fifth of the "
                "expected listing gain went with it. "
                "<strong>An issue whose only case is the pop is exactly the issue a "
                "Downtrend damages most.</strong> The valuation argument was already "
                "uncomfortable and it has not improved; what has gone is the compensation "
                "for taking it. "
                "No call until the anchor allocation prints on Monday. If the premium keeps "
                "sliding into the open, the honest answer is to skip it &mdash; this page "
                "does not need to own every issue it has written about."
            ),
        ),
        IPO(
            name="Jio Platform", call="WAITING — band still unpublished, two weeks out",
            tone="warn",
            dates="21–23 Oct · allotment 26 Oct · lists 28 Oct",
            band="still unpublished · reports now conflict: ₹1,150–1,220 or ₹1,350–1,450",
            size="~₹33,000 Cr", split="100% fresh, no OFS — up to 27 Cr shares, FV ₹10",
            gmp="₹177", gmp_pct=14.5, expected="~+12%",
            apply_as="Retail — allotment is plausible at this size",
            horizon="Undecided. The band is the whole decision and it is not out.",
            book="opens 21 Oct · DRHP 19 Jun 2026",
            flags=(("no OFS — every rupee goes in", "pass"),
                   ("51.9% EBITDA margin", "pass"),
                   ("GMP ₹185 → ₹177", "warn"),
                   ("band reports now disagree by 18%", "warn"),
                   ("₹27,500 Cr of it repays debt", "warn")),
            stats=(("FY26 revenue", "₹1,46,885 Cr"), ("FY26 EBITDA", "₹76,255 Cr"),
                   ("EBITDA margin", "51.9%"), ("FY26 PAT", "₹30,049 Cr"),
                   ("PAT growth", "+15.1%"), ("subscribers", "524.4 M"),
                   ("ARPU", "₹214/mo"), ("GMP", "₹177")),
            note=(
                "The premium gave back a little with the market, which is the least "
                "interesting thing about it. The band is the issue. Reports that said "
                "&#8377;1,150&ndash;1,220 on Monday now also say "
                "&#8377;1,350&ndash;1,450 &mdash; an eighteen percent spread between "
                "sources on the single number that decides this, and at the higher end "
                "today&rsquo;s &#8377;177 is 12.6% rather than 14.5%. "
                "Two weeks out, with nothing official, the correct position is to hold the "
                "fundamental work done on 7 October and wait. Reliance fell 2.46% on "
                "Thursday, the heaviest single drag on the index, three weeks before "
                "floating its own subsidiary; that is worth watching without being read as "
                "a signal."
            ),
        ),
    ]


IPOS_2026_10_09 = _for_09()


LEAD_12 = (
    "Monday 12 October, written at 10:15. "
    "<strong>The board went from two names to seven over the weekend, and Jio&rsquo;s band is "
    "finally real.</strong> &#8377;1,065&ndash;1,119, raising about &#8377;30,213 Cr, lot of 13 "
    "shares at &#8377;14,547, anchors 19 October. "
    "<strong>That is below the &#8377;1,150&ndash;1,220 the early reports carried and far below "
    "the &#8377;1,350&ndash;1,450 one source ran last week</strong>, so the valuation is better "
    "than the work on this page assumed on 7 October &mdash; which is the right direction for a "
    "rumour to have been wrong in. "
    "<strong>HD Fire Protect takes anchors today and opens tomorrow</strong>, and its premium "
    "recovered with Friday&rsquo;s market: &#8377;55 back to <strong>&#8377;86, 31.7%</strong>, "
    "above where it was before Thursday&rsquo;s fall. "
    "And five more open together on 15 October &mdash; Bonfiglioli, Tonbo Imaging, Zetwerk, "
    "Sahjanand Medical and Fusion CX &mdash; with bands announced today. "
    "<strong>Held:</strong> nothing in equities."
)

FOOTNOTE_12 = (
    "<strong>Seven mainboard issues in one week, into a market MarketSmith classes as a "
    "Downtrend, is itself the story.</strong> Jio alone takes &#8377;30,213 Cr and Zetwerk "
    "&#8377;5,000 Cr; that money is drawn out of the same pool that has just seen four "
    "consecutive weekly falls in forex reserves and &#8377;12,943 Cr of foreign selling in a "
    "single session. A primary-market rush is not usually what a weak secondary market needs, "
    "and the sequencing matters for us: whatever is decided about HD Fire tomorrow is decided "
    "before any of the five that follow has shown a book. "
    "<strong>What this page does not yet have on those five is their accounts</strong>, and it "
    "will not pretend otherwise. The structures are known and they are the half that cannot be "
    "dressed: Bonfiglioli is <em>100% OFS</em> by its Italian parent, Tonbo is an OFS of up to "
    "1.22 Cr shares, Zetwerk is mixed &mdash; &#8377;2,600 Cr fresh against an OFS of 9.68 Cr "
    "shares. Revenue, profit and the multiples come before any call on them, and that work is "
    "owed by Wednesday morning, not Thursday."
)


def _for_12() -> list[IPO]:
    """Jio prices; HD Fire takes anchors; five more arrive for the 15th."""
    return [
        IPO(
            name="HD Fire Protect", call="ANCHORS TODAY, OPENS TOMORROW — decide on the book",
            tone="warn",
            dates="13–15 Oct · anchors today · allotment 16 Oct · lists 21 Oct",
            band="₹258–271", size="₹712 Cr at the top of the band",
            split="100% OFS — 2.62 Cr shares, both sellers are the promoters",
            gmp="₹86", gmp_pct=31.7, expected="~+29%",
            apply_as="Retail — ₹14,905 at 55 shares",
            horizon="Listing-day sell. At 40.7× for 6.4% growth there is no hold case.",
            book="anchors today · opens 13 Oct",
            flags=(("GMP recovered ₹55 → ₹86", "pass"),
                   ("EBITDA margin 30.75%", "pass"),
                   ("100% OFS — nothing to the company", "fail"),
                   ("40.7× FY26 for 6.4% PAT growth", "fail"),
                   ("opens into a Downtrend", "warn"),
                   ("five more issues open three days later", "warn")),
            stats=(("GMP 9 Oct", "₹55 · 20.3%"), ("GMP today", "₹86 · 31.7%"),
                   ("P/E post", "40.7×"), ("market cap", "₹4,749 Cr"),
                   ("FY26 revenue", "₹489.28 Cr"), ("FY26 PAT", "₹116.79 Cr"),
                   ("PAT growth", "+6.4%"), ("retail min", "₹14,905")),
            note=(
                "The premium has now been &#8377;0, &#8377;80, &#8377;55 and &#8377;86 in four "
                "sessions, tracking the market rather than the company &mdash; which is the "
                "clearest evidence available that it is a sentiment number and not a forecast. "
                "Nothing in the accounts has moved: forty times earnings for 6.4% profit "
                "growth, with both sellers the promoters and the company receiving none of the "
                "&#8377;712 Cr. "
                "<strong>The anchor allocation prints today and it is the first verifiable "
                "number this issue has produced.</strong> Read it, and read the QIB book on day "
                "two. This page called thin institutional demand decisive four times in "
                "September and was wrong four times; the lesson taken was to quote those "
                "numbers rather than forecast from them, and that still holds when the premium "
                "is rising."
            ),
        ),
        IPO(
            name="Jio Platform", call="BAND IS OUT — and it came in below the rumours",
            tone="warn",
            dates="21–23 Oct · anchors 19 Oct · allotment 26 Oct · lists 28 Oct",
            band="₹1,065–1,119", size="~₹30,213 Cr",
            split="100% fresh, no OFS — up to 27 Cr shares, FV ₹10",
            gmp="₹172", gmp_pct=15.4, expected="~+13%",
            apply_as="Retail — 13 shares, ₹14,547. Quota 50% QIB / 35% retail / 15% HNI",
            horizon="Worth deciding properly now that the number exists.",
            book="anchors 19 Oct · opens 21 Oct",
            flags=(("band below the ₹1,150–1,220 reports", "pass"),
                   ("no OFS — every rupee goes in", "pass"),
                   ("51.9% EBITDA margin", "pass"),
                   ("35% retail quota on a ₹30,213 Cr issue", "pass"),
                   ("₹27,500 Cr of it repays debt", "warn"),
                   ("ARPU grew under 4% on 524 M subscribers", "warn")),
            stats=(("band", "₹1,065–1,119"), ("raise", "~₹30,213 Cr"),
                   ("lot", "13 sh · ₹14,547"), ("FY26 revenue", "₹1,46,885 Cr"),
                   ("EBITDA margin", "51.9%"), ("FY26 PAT", "₹30,049 Cr"),
                   ("PAT growth", "+15.1%"), ("GMP", "₹172 · 15.4%")),
            note=(
                "<strong>The band is the thing this page has been waiting on since 7 October "
                "and it is friendlier than expected.</strong> Reports carried "
                "&#8377;1,150&ndash;1,220 and one ran &#8377;1,350&ndash;1,450; it priced at "
                "&#8377;1,065&ndash;1,119. On FY26 profit of &#8377;30,049 Cr that is a "
                "materially lower multiple than the ~43&times; the earlier valuation talk "
                "implied &mdash; the exact figure depends on the final share count, which the "
                "RHP settles, and this page will state it once rather than estimate it twice. "
                "<strong>What has not changed is where the money goes.</strong> The issue is "
                "entirely fresh, which is the one structural signal that cannot be dressed, but "
                "&#8377;27,500 Cr of roughly &#8377;30,213 Cr repays borrowings. That lifts "
                "earnings by removing interest rather than by building anything, and a "
                "deleveraging deserves a lower multiple than a growth raise, not a higher one. "
                "A 35% retail quota on an issue this size makes allotment genuinely plausible "
                "&mdash; still the strongest practical argument for applying."
            ),
        ),
        IPO(
            name="The 15 October five", call="BANDS TODAY — accounts owed by Wednesday",
            tone="warn",
            dates="15–19 Oct · Bonfiglioli · Tonbo · Zetwerk · Sahjanand Medical · Fusion CX",
            band="announced today", size="Zetwerk ~₹5,000 Cr; others to confirm",
            split="Bonfiglioli 100% OFS · Tonbo OFS 1.22 Cr sh · Zetwerk ₹2,600 Cr fresh + 9.68 Cr OFS",
            gmp="see note", gmp_pct=0.0, expected="—",
            apply_as="Undecided — no accounts read yet",
            horizon="Revisit Wednesday with revenue, profit and the multiples",
            book="opens 15 Oct",
            flags=(("Tonbo GMP 38.6% — highest on the board", "pass"),
                   ("Bonfiglioli 100% OFS by its Italian parent", "fail"),
                   ("Zetwerk is the only one with fresh capital", "pass"),
                   ("no accounts read on any of them", "warn"),
                   ("five issues competing on one day", "warn")),
            stats=(("Tonbo", "band 700 · GMP ₹270 · 38.6%"),
                   ("Bonfiglioli", "band 586 · GMP ₹175 · 29.9%"),
                   ("Zetwerk", "band 151 · GMP ₹30 · 19.9%"),
                   ("Sahjanand Medical", "band 344 · GMP ₹40 · 11.6%"),
                   ("Fusion CX", "band 289 · GMP ₹25 · 8.7%")),
            note=(
                "One card rather than five, because five calls cannot honestly be made from "
                "grey-market quotes and a structure. <strong>What is known is the structure, "
                "and it is the half that matters most to this page.</strong> Bonfiglioli is a "
                "pure secondary sale by Bonfiglioli S.p.A. of Italy &mdash; 4.32 Cr shares, the "
                "company receives nothing. Tonbo is an offer for sale of up to 1.22 Cr shares. "
                "Zetwerk is the only one raising real capital: &#8377;2,600 Cr fresh against an "
                "offer for sale of 9.68 Cr shares. "
                "<strong>The premiums already disagree sharply</strong> &mdash; 38.6% on Tonbo "
                "against 8.7% on Fusion CX &mdash; which is a spread worth understanding rather "
                "than following. Revenue, profit, margin and the multiple come before any call, "
                "and that work is owed Wednesday morning, with two clear sessions before the "
                "books open."
            ),
        ),
    ]


IPOS_2026_10_12 = _for_12()


LEAD_13 = (
    "Tuesday 13 October, written at 09:20. "
    "<strong>HD Fire Protect opens this morning, and the anchor book answered the "
    "question this page set yesterday.</strong> It called the anchor allocation &ldquo;the "
    "first verifiable number this issue has produced&rdquo;, and it came in strong: "
    "<strong>&#8377;213.11 Cr from 25 funds, allotted at the top of the band at "
    "&#8377;271</strong>, with Indian mutual funds taking 71.88% of it. That is the full "
    "anchor allocation taken up, by domestic institutions, at the highest price on offer. "
    "<strong>The other half of the board moved the opposite way overnight.</strong> Tonbo "
    "Imaging&rsquo;s premium went from &#8377;270 to <strong>&#8377;427, a 61% expected "
    "listing gain</strong>, while Zetwerk&rsquo;s halved from &#8377;30 to &#8377;16 and "
    "Bonfiglioli, Sahajanand and Fusion CX all softened. One name is being bid and the rest "
    "are being sold. "
    "<strong>Held:</strong> nothing in equities."
)

FOOTNOTE_13 = (
    "<strong>What the anchor book does and does not settle.</strong> It settles that "
    "institutions would pay &#8377;271 for HD Fire in this tape &mdash; 25 of them, mostly "
    "domestic mutual funds, taking the whole allocation at the ceiling rather than the "
    "floor. It does not settle the valuation, which is unchanged: forty times earnings for "
    "6.4% profit growth, margins compressing, a cash conversion cycle stretched to 102 days, "
    "and both sellers the promoters taking the entire &#8377;712 Cr out. "
    "<strong>This page has been wrong about institutional demand before</strong> &mdash; it "
    "called thin QIB books decisive four times in September and was wrong four times &mdash; "
    "and the lesson taken was to quote those numbers rather than forecast from them. So: the "
    "number is strong, it is quoted, and it is a reason to apply rather than a reason to "
    "hold. "
    "<strong>Tonbo is the one to be careful about.</strong> A 61% grey-market premium on an "
    "issue that is <em>entirely</em> an offer for sale, at a &#8377;4,010 Cr valuation, with "
    "no published profit figure this page has yet read, is not a bargain being spotted. It is "
    "a theme being bought &mdash; defence, in the week Goodluck India was named sole supplier "
    "of 155&nbsp;mm shells and Zen Technologies chased a &#8377;6,000 Cr tender. The accounts "
    "are owed tomorrow, before the 15 October books open, and no call belongs on it until "
    "they are read."
)


def _for_13() -> list[IPO]:
    """HD Fire opens on a full anchor book; Tonbo's premium runs away."""
    return [
        IPO(
            name="HD Fire Protect", call="OPEN TODAY — apply retail, sell on listing",
            tone="good",
            dates="13–15 Oct · allotment 16 Oct · lists 21 Oct",
            band="₹258–271", size="₹712.31 Cr, entirely OFS",
            split="100% OFS — 2,62,84,500 shares, both sellers are the promoters",
            gmp="₹86", gmp_pct=31.7, expected="~+29%",
            apply_as="Retail — ₹14,905 at 55 shares. One lot.",
            horizon="Listing-day sell. Nothing here supports a hold at 40×.",
            book="opens today · closes 15 Oct",
            flags=(("anchor book FULL at the top band", "pass"),
                   ("25 funds, 71.88% domestic MFs", "pass"),
                   ("RoE 30.17%, RoCE 40.33%", "pass"),
                   ("EBITDA margin 30.75%", "pass"),
                   ("40.7× FY26 for 6.4% PAT growth", "fail"),
                   ("100% OFS — company receives nothing", "fail"),
                   ("cash conversion cycle out to 102 days", "warn"),
                   ("Middle East export exposure, Brent above $100", "warn")),
            stats=(("anchor raise", "₹213.11 Cr"), ("anchor price", "₹271 — top of band"),
                   ("anchor funds", "25"), ("domestic MF share", "71.88%"),
                   ("GMP", "₹86 · 31.7%"), ("P/E post", "40.7×"),
                   ("FY26 PAT", "₹116.79 Cr"), ("PAT growth", "+6.4%"),
                   ("RoCE", "40.33%"), ("retail min", "₹14,905")),
            note=(
                "<strong>Yesterday this page said the anchor allocation was the first "
                "verifiable number the issue would produce, and to read it rather than "
                "forecast from it. Here it is.</strong> &#8377;213.11 Cr, which is the full "
                "anchor allocation, placed with 25 funds at &#8377;271 &mdash; the top of "
                "the band, not the bottom &mdash; and 71.88% of it went to Indian mutual "
                "funds rather than to foreign money that can leave on Thursday. Bajaj Life "
                "and Allianz Global are named among them. "
                "<strong>That is a genuine institutional vote, and it is the only hard "
                "evidence this issue has.</strong> It does not touch the arithmetic: 40.7 "
                "times earnings for 6.4% profit growth is still a PEG above six, margins "
                "still compressed from 31.89% to 30.75%, working capital still deteriorated "
                "to a 102-day cycle, and the company still receives none of the "
                "&#8377;712 Cr because both sellers are the promoters. "
                "<strong>The business is genuinely good</strong> &mdash; RoE 30%, RoCE 40%, "
                "a 23% net margin in a niche it leads &mdash; which is why it will find "
                "buyers. The price is what is wrong, and a listing pop is the only part of "
                "it worth owning. <strong>One lot, retail, sold on day one.</strong> Do not "
                "scale to sHNI: &#8377;2 L into a forty-times stock with decelerating "
                "earnings, in a market MarketSmith still calls a Downtrend, is a position "
                "rather than a cheap option."
            ),
        ),
        IPO(
            name="Tonbo Imaging India", call="PREMIUM RAN 58% OVERNIGHT — accounts owed before any call",
            tone="warn",
            dates="15–19 Oct", band="₹665–700", size="₹852 Cr",
            split="100% OFS — 1.22 Cr shares, no fresh capital",
            gmp="₹427", gmp_pct=61.0, expected="not forecast — see note",
            apply_as="Undecided. No published profit figure read yet.",
            horizon="Revisit tomorrow with the accounts, before the book opens",
            book="opens 15 Oct",
            flags=(("GMP ₹270 → ₹427 in one session", "warn"),
                   ("highest premium on the board by 29pp", "warn"),
                   ("100% OFS at a ₹4,010 Cr valuation", "fail"),
                   ("no published PAT figure read yet", "fail"),
                   ("defence theme bid hard this week", "warn")),
            stats=(("band", "₹665–700"), ("raise", "₹852 Cr"),
                   ("valuation sought", "₹4,010 Cr"), ("shares offered", "1.22 Cr"),
                   ("GMP 12 Oct", "₹270 · 38.6%"), ("GMP today", "₹427 · 61.0%"),
                   ("fresh capital", "nil")),
            note=(
                "<strong>A premium that moves 58% in one session is information about "
                "sentiment, not about the company</strong>, and the company has not "
                "published anything in that window. Nothing changed at Tonbo overnight; what "
                "changed is that defence became the thing to own, in the same week Goodluck "
                "India&rsquo;s arm was named sole supplier of 155&nbsp;mm M1A4 shells to "
                "Munitions India and Zen Technologies was reported chasing &#8377;6,000 Cr "
                "of a &#8377;20,000 Cr tender. "
                "<strong>The structure is the part that is knowable and it is the "
                "unflattering half.</strong> &#8377;852 Cr, every rupee of it an offer for "
                "sale of 1.22 Cr shares, at a valuation of &#8377;4,010 Cr. The company "
                "raises nothing and builds nothing; existing holders are selling into "
                "enthusiasm. That is not disqualifying on its own &mdash; HD Fire is the "
                "same shape and this page is applying for it &mdash; but HD Fire has "
                "published accounts and an anchor book, and Tonbo has neither here yet. "
                "<strong>No call until the revenue, the profit and the multiple are read.</strong> "
                "That work is owed tomorrow, which leaves one clear session before the book "
                "opens on the 15th. A 61% premium is a reason to hurry it, not a reason to "
                "skip it."
            ),
        ),
        IPO(
            name="The rest of the 15 October book", call="SOFTENING WHILE TONBO RUNS",
            tone="warn",
            dates="15–19 Oct · Bonfiglioli · Zetwerk · Sahajanand · Fusion CX",
            band="see stats", size="Zetwerk ~₹5,000 Cr; others to confirm",
            split="Bonfiglioli 100% OFS · Zetwerk ₹2,600 Cr fresh + 9.68 Cr OFS",
            gmp="all four fell", gmp_pct=0.0, expected="—",
            apply_as="Undecided — accounts owed tomorrow",
            horizon="With Tonbo, tomorrow",
            book="opens 15 Oct",
            flags=(("Zetwerk GMP halved, 30 → 16", "fail"),
                   ("Bonfiglioli 175 → 155", "warn"),
                   ("Sahajanand 40 → 36", "warn"),
                   ("Fusion CX 25 → 20", "warn"),
                   ("Zetwerk is the only one raising real capital", "pass")),
            stats=(("Bonfiglioli", "586 · ₹155 · 26.5%"),
                   ("Zetwerk", "151 · ₹16 · 10.6%"),
                   ("Sahajanand Medical", "344 · ₹36 · 10.5%"),
                   ("Fusion CX", "289 · ₹20 · 6.9%"),
                   ("Tonbo, for contrast", "700 · ₹427 · 61.0%")),
            note=(
                "<strong>Every one of these four fell overnight while Tonbo rose 58%.</strong> "
                "That is the useful observation on the day: this is not a rising tide under "
                "the primary market, it is money concentrating into one name and leaving the "
                "others. Zetwerk is the sharpest &mdash; its premium halved, from &#8377;30 "
                "to &#8377;16 &mdash; and it is the <em>only</em> issue in the whole cluster "
                "raising real capital, &#8377;2,600 Cr of fresh money against an offer for "
                "sale of 9.68 Cr shares. "
                "The grey market is paying up for the pure secondary sale and marking down "
                "the one that funds a business, which is worth noticing even though it "
                "decides nothing. <strong>Accounts on all four are owed tomorrow</strong>, "
                "with Tonbo, before the books open on the 15th."
            ),
        ),
        IPO(
            name="Jio Platform", call="BAND HOLDING — premium firm while the rest soften",
            tone="warn",
            dates="21–23 Oct · anchors 19 Oct · lists 28 Oct",
            band="₹1,065–1,119", size="~₹30,213 Cr",
            split="100% fresh, no OFS",
            gmp="₹182", gmp_pct=16.3, expected="~+14%",
            apply_as="Retail — 13 shares, ₹14,547. 35% retail quota.",
            horizon="Decide at the anchor book on 19 October",
            book="anchors 19 Oct",
            flags=(("GMP firmed 172 → 182 while four others fell", "pass"),
                   ("no OFS — every rupee goes in", "pass"),
                   ("35% retail quota makes allotment plausible", "pass"),
                   ("₹27,500 Cr of it repays debt", "warn"),
                   ("₹30,213 Cr drawn from a thin market", "warn")),
            stats=(("band", "₹1,065–1,119"), ("raise", "~₹30,213 Cr"),
                   ("lot", "13 sh · ₹14,547"), ("GMP 12 Oct", "₹172 · 15.4%"),
                   ("GMP today", "₹182 · 16.3%"), ("anchors", "19 Oct")),
            note=(
                "Quietly the second-best news on the board: <strong>Jio&rsquo;s premium "
                "firmed from &#8377;172 to &#8377;182 on a night when four of the six other "
                "issues fell.</strong> On a &#8377;30,213 Cr issue that is harder to move "
                "than on a small one, so it carries more weight than the percentage suggests. "
                "The case is unchanged from yesterday: entirely fresh capital, which is the "
                "one structural signal that cannot be dressed, but &#8377;27,500 Cr of it "
                "repays borrowings rather than building anything &mdash; a deleveraging "
                "deserves a lower multiple than a growth raise, not a higher one. The 35% "
                "retail quota remains the strongest practical argument for applying. "
                "<strong>Its own anchor book prints on 19 October</strong>, and on the "
                "evidence of HD Fire this morning, that is the number to decide on."
            ),
        ),
    ]


IPOS_2026_10_13 = _for_13()


LEAD_14 = (
    "Wednesday 14 October, written at 10:05. "
    "<strong>Tonbo Imaging&rsquo;s accounts are in, and they are the opposite of what a 69% "
    "grey-market premium implies.</strong> Revenue fell 22.7% in FY26, profit fell 30%, "
    "operating cash flow was negative in both FY25 and FY26 <em>while the company reported "
    "profits</em>, working capital stretched from 152 days to 517, and Q1 FY27 closed with a "
    "&#8377;17.74 Cr loss. At &#8377;700 that is about <strong>79 times earnings that are "
    "going backwards</strong>. This page owed these numbers today and they arrive as a "
    "refusal. "
    "<strong>HD Fire&rsquo;s first real book is also in</strong>, and it is good: "
    "<strong>4.62&times; on day one</strong>, with HNI at 11.38&times; and retail at "
    "3.78&times;. It closes tomorrow. "
    "<strong>Fusion CX opened today</strong> &mdash; its dates moved from 15&ndash;19 to "
    "14&ndash;16 October, so the window is live now rather than next week. "
    "<strong>Held:</strong> nothing in equities."
)

FOOTNOTE_14 = (
    "<strong>The two issues on this page are the same structure and opposite businesses, and "
    "the grey market has them the wrong way round.</strong> Both are 100% offers for sale by "
    "existing holders; neither company receives a rupee. HD Fire earns 30% on equity and 40% "
    "on capital, converts its profit into cash, and asks 40.7&times; for 6.4% growth &mdash; "
    "expensive, which is why this page says sell it on listing rather than hold it. Tonbo "
    "asks roughly 79&times; for earnings that fell 30%, having burned cash in both of the "
    "last two years and with a quarter of losses already on the board. The premium on the "
    "second is more than double the premium on the first. "
    "<strong>That is what a theme does to a price.</strong> Defence has been the thing to own "
    "since Goodluck India was named sole supplier of 155&nbsp;mm shells and Zen Technologies "
    "went after a &#8377;20,000 Cr tender, and Tonbo is the only listed-adjacent way to buy "
    "it this week. None of that is in the accounts. "
    "<strong>Four days ago this page wrote that a premium moving 58% in a session is "
    "information about sentiment and not about the company.</strong> The accounts have now "
    "confirmed which of the two it was."
)


def _for_14() -> list[IPO]:
    """Tonbo's accounts arrive and refuse it; HD Fire's book opens strong."""
    return [
        IPO(
            name="Tonbo Imaging India", call="AVOID — 79× for earnings falling 30%",
            tone="bad",
            dates="15–19 Oct", band="₹665–700", size="₹852.18 Cr",
            split="100% OFS — 1,21,74,046 shares. The company receives nothing.",
            gmp="₹485", gmp_pct=69.3, expected="not a forecast — see note",
            apply_as="Do not apply.",
            horizon="No horizon. The accounts refuse it at any holding period.",
            book="opens 15 Oct",
            flags=(("revenue −22.7% in FY26", "fail"),
                   ("PAT −30% in FY26", "fail"),
                   ("Q1 FY27 a ₹17.74 Cr LOSS", "fail"),
                   ("negative operating cash flow FY25 AND FY26", "fail"),
                   ("working capital 152 → 280 → 517 days", "fail"),
                   ("~79× FY26 earnings", "fail"),
                   ("78.6% of FY26 revenue in H2", "warn"),
                   ("gross margin 51.05%", "pass")),
            stats=(("FY25 revenue", "₹469.08 Cr"), ("FY26 revenue", "₹362.65 Cr"),
                   ("FY25 PAT", "₹72.76 Cr"), ("FY26 PAT", "₹50.88 Cr"),
                   ("FY26 EBITDA", "₹104.62 Cr"), ("EBITDA margin", "28.85%"),
                   ("WC days FY26", "517"), ("Q1 FY27", "−₹17.74 Cr"),
                   ("diluted EPS FY26", "₹8.88"), ("P/E at ₹700", "~79×"),
                   ("GMP", "₹485 · 69.3%")),
            note=(
                "<strong>This page said on 13 October that no call belonged on Tonbo until "
                "the revenue, the profit and the multiple were read, and that a 61% premium "
                "was a reason to hurry that rather than skip it. Here they are, and they are "
                "bad in every line that matters.</strong> "
                "Revenue did not slow, it <em>fell</em>: &#8377;469.08 Cr to &#8377;362.65 Cr, "
                "down 22.7%. Profit fell 30%, from &#8377;72.76 Cr to &#8377;50.88 Cr. "
                "<strong>Q1 FY27 is already a loss of &#8377;17.74 Cr</strong>, so the "
                "decline is continuing into the year being sold. "
                "<strong>The cash tells the sharper story.</strong> Operating cash flow was "
                "negative in <em>both</em> FY25 and FY26 while the company reported profits "
                "in both &mdash; profit that does not become cash &mdash; and working-capital "
                "days went 152, then 280, then 517. A business taking seventeen months to "
                "convert working capital is financing its customers, and 78.6% of FY26 "
                "revenue landing in the second half says the order flow is lumpy as well. "
                "<strong>At &#8377;700 the multiple is about 79 times earnings that are going "
                "backwards</strong>, for a &#8377;4,010 Cr valuation, in an issue where every "
                "rupee of the &#8377;852 Cr goes to existing holders and none to the company. "
                "The grey market is bidding +69%. The accounts and the premium are telling "
                "opposite stories and only one of them is audited."
            ),
        ),
        IPO(
            name="HD Fire Protect", call="BOOK IS STRONG — closes tomorrow, call stands",
            tone="good",
            dates="13–15 Oct · closes tomorrow · lists 21 Oct",
            band="₹258–271", size="₹712.31 Cr, entirely OFS",
            split="100% OFS — 2,62,84,500 shares, both sellers are the promoters",
            gmp="₹91", gmp_pct=33.6, expected="~+31%",
            apply_as="Retail — ₹14,905 at 55 shares. One lot.",
            horizon="Listing-day sell, unchanged.",
            book="day 1: 4.62× · QIB 1.04× · HNI 11.38× · retail 3.78×",
            flags=(("day-1 book 4.62× overall", "pass"),
                   ("HNI 11.38× on day one", "pass"),
                   ("anchor FULL at the top band, 71.88% domestic MFs", "pass"),
                   ("RoE 30.17%, RoCE 40.33%", "pass"),
                   ("40.7× for 6.4% PAT growth", "fail"),
                   ("100% OFS", "fail"),
                   ("QIB only 1.04× so far", "warn")),
            stats=(("subscribed day 1", "4.62×"), ("QIB", "1.04×"),
                   ("HNI", "11.38×"), ("retail", "3.78×"),
                   ("anchor", "₹213.11 Cr at ₹271"), ("GMP", "₹91 · 33.6%"),
                   ("P/E post", "40.7×"), ("closes", "15 Oct")),
            note=(
                "<strong>The exchange book is the half that can be verified, and day one came "
                "in at 4.62&times;.</strong> HNI at 11.38&times; is the number doing the work; "
                "retail at 3.78&times; on the first day of a three-day window is comfortable. "
                "QIB at 1.04&times; looks thin but is not: institutions routinely bid on the "
                "final day, and the anchor book &mdash; &#8377;213.11 Cr placed at the top of "
                "the band, 71.88% of it with domestic mutual funds &mdash; already showed up. "
                "<strong>Nothing changes in the call.</strong> It is still 40.7 times for 6.4% "
                "profit growth, still entirely a promoter exit, and the business underneath "
                "it is still genuinely good: 30% on equity, 40% on capital, and profit that "
                "becomes cash &mdash; which, set beside Tonbo on this same page, is worth "
                "saying out loud. One lot, retail, sold on listing. The window shuts tomorrow."
            ),
        ),
        IPO(
            name="Fusion CX", call="OPENED TODAY — dates moved forward",
            tone="warn",
            dates="14–16 Oct (was 15–19)", band="₹289", size="to confirm",
            split="to confirm", gmp="₹34", gmp_pct=11.8, expected="~+9%",
            apply_as="Undecided — accounts not read",
            horizon="—",
            book="open now",
            flags=(("dates moved 15–19 → 14–16 Oct", "warn"),
                   ("GMP 20 → 34 overnight", "pass"),
                   ("lowest premium on the board", "warn"),
                   ("accounts not read", "fail")),
            stats=(("band", "289"), ("GMP 13 Oct", "₹20 · 6.9%"),
                   ("GMP today", "₹34 · 11.8%"), ("window", "14–16 Oct")),
            note=(
                "<strong>Flagged because the dates moved and this page had it down for next "
                "week.</strong> It opened this morning, not on the 15th, so the window is "
                "live now and shuts on Friday. Its premium rose from &#8377;20 to &#8377;34 "
                "overnight along with everything else on the board, which followed "
                "yesterday&rsquo;s 1.60% move in the Nifty rather than anything "
                "company-specific. <strong>No call: the accounts have not been read</strong>, "
                "and with Tonbo having just demonstrated what a premium can conceal, a number "
                "going up is not a reason to apply."
            ),
        ),
        IPO(
            name="Jio Platform", call="FIRMING — anchors Monday",
            tone="warn",
            dates="21–23 Oct · anchors 19 Oct · lists 28 Oct",
            band="₹1,065–1,119", size="~₹30,213 Cr",
            split="100% fresh, no OFS",
            gmp="₹218", gmp_pct=19.5, expected="~+17%",
            apply_as="Retail — 13 shares, ₹14,547",
            horizon="Decide on the anchor book, 19 October",
            book="anchors 19 Oct",
            flags=(("GMP 172 → 182 → 218 over three sessions", "pass"),
                   ("no OFS — the only one on the board", "pass"),
                   ("35% retail quota", "pass"),
                   ("₹27,500 Cr of it repays debt", "warn")),
            stats=(("band", "₹1,065–1,119"), ("GMP 12 Oct", "₹172 · 15.4%"),
                   ("GMP 13 Oct", "₹182 · 16.3%"), ("GMP today", "₹218 · 19.5%"),
                   ("lot", "13 sh · ₹14,547"), ("anchors", "19 Oct")),
            note=(
                "Three sessions of a rising premium &mdash; &#8377;172, &#8377;182, "
                "&#8377;218 &mdash; on a &#8377;30,213 Cr issue, which takes far more money to "
                "move than any other name here. <strong>It remains the only issue on the "
                "board raising fresh capital rather than paying an existing holder.</strong> "
                "That it also spends &#8377;27,500 Cr of the raise repaying borrowings is the "
                "standing caveat, and a deleveraging earns a lower multiple than a growth "
                "raise, not a higher one. The anchor book prints Monday 19 October, and on "
                "the evidence of HD Fire this week that is the number worth waiting for."
            ),
        ),
    ]


IPOS_2026_10_14 = _for_14()


LEAD_15 = (
    "Thursday 15 October, written at 11:20. "
    "<strong>Four issues opened this morning, HD Fire closes tonight, and with every "
    "prospectus now read the grey market has the cluster ranked almost exactly upside "
    "down.</strong> The highest premium on the board, Tonbo at 71.4%, belongs to the only "
    "company here whose revenue and profit both <em>fell</em>. The best set of accounts "
    "&mdash; Bonfiglioli, growing 29%, debt-free, 34% on capital &mdash; carries 30%. The "
    "loss-making one carries 15%. "
    "<strong>HD Fire is 16.51&times; subscribed with one session left</strong>, NII at "
    "48.71&times; and retail at 11.36&times;, which is a strong book and also means retail "
    "allotment is now roughly a one-in-twelve lottery. "
    "<strong>Held:</strong> nothing in equities."
)

FOOTNOTE_15 = (
    "<strong>Four prospectuses, one pattern.</strong> Ranked by what the accounts say, the "
    "order is Bonfiglioli, then Sahajanand, then Tonbo and Zetwerk nowhere. Ranked by what "
    "the grey market will pay, it is Tonbo, then Bonfiglioli, then Zetwerk, then Sahajanand. "
    "The only name the two orderings agree on is Bonfiglioli, and it is the one with no "
    "story attached &mdash; an Italian parent selling down a gearbox manufacturer. "
    "<strong>Tonbo is the live test of this page&rsquo;s judgement and it is going the wrong "
    "way so far.</strong> The premium was 38.6% when the accounts were still unread, 61% "
    "when this page said no call belonged on it, 69.3% when the accounts arrived and the "
    "call became avoid, and 71.4% this morning. Nothing in the filings has changed: revenue "
    "down 22.7%, profit down 30%, a &#8377;17.74 Cr loss in Q1 FY27, operating cash flow "
    "negative in both of the last two years while profits were reported, and working capital "
    "out to 517 days. The call stands on those numbers and will be wrong if it lists well. "
    "Recording that now, before the print, is the only way the record is worth anything."
)


def _for_15() -> list[IPO]:
    """Four open, HD Fire closes, and the premiums invert the accounts."""
    return [
        IPO(
            name="HD Fire Protect", call="FINAL DAY — book strong, allotment now a lottery",
            tone="good",
            dates="13–15 Oct · CLOSES TODAY · allotment 16 Oct · lists 21 Oct",
            band="₹258–271", size="₹712.31 Cr, entirely OFS",
            split="100% OFS — both sellers are the promoters",
            gmp="₹89", gmp_pct=32.8, expected="~+31%",
            apply_as="Retail — ₹14,905 at 55 shares. One lot, today.",
            horizon="Listing-day sell. Unchanged since the anchor book.",
            book="day 2: 16.51× · QIB 1.49× · NII 48.71× · retail 11.36×",
            flags=(("16.51× with a session still to run", "pass"),
                   ("NII 48.71×", "pass"),
                   ("anchor FULL at the top band, 71.88% domestic MFs", "pass"),
                   ("RoE 30.17%, RoCE 40.33%", "pass"),
                   ("retail 11.36× — allotment ~1 in 12", "warn"),
                   ("QIB only 1.49× going into the last day", "warn"),
                   ("40.7× for 6.4% PAT growth", "fail")),
            stats=(("day 1", "4.62×"), ("day 2", "16.51×"),
                   ("QIB", "1.49×"), ("NII", "48.71×"), ("retail", "11.36×"),
                   ("anchor", "₹213.11 Cr at ₹271"), ("GMP", "₹89 · 32.8%"),
                   ("P/E post", "40.7×")),
            note=(
                "<strong>The book more than tripled on day two</strong>, 4.62&times; to "
                "16.51&times;, with NII doing the lifting at 48.71&times;. Retail at "
                "11.36&times; is the number that changes what applying means: a single lot is "
                "now roughly a one-in-twelve draw, and it will lengthen again today. That is "
                "not a reason to skip &mdash; the expected value of a free option on a 33% "
                "premium is still positive &mdash; but it is a reason not to plan around "
                "receiving shares. "
                "<strong>QIB at 1.49&times; with one session left is the only soft spot</strong>, "
                "and institutions overwhelmingly bid on the final day, so tonight's number is "
                "the one worth reading. The anchor book already answered the question in "
                "advance: &#8377;213.11 Cr placed at the top of the band, 71.88% with domestic "
                "mutual funds. Nothing in the accounts has moved &mdash; 40.7 times for 6.4% "
                "growth, entirely a promoter exit &mdash; so the call is unchanged. One lot, "
                "retail, sold on listing."
            ),
        ),
        IPO(
            name="Bonfiglioli Transmissions", call="THE BEST ACCOUNTS ON THE BOARD",
            tone="good",
            dates="15–19 Oct · opened today",
            band="₹558–586", size="~₹2,534 Cr", split="100% OFS by the Italian parent",
            gmp="₹178", gmp_pct=30.4, expected="~+26%",
            apply_as="Retail — 25 shares, ₹14,650. Retail quota 35%.",
            horizon="Worth a hold case, which nothing else here earns.",
            book="opened today",
            flags=(("PAT +29.2% to ₹148.58 Cr", "pass"),
                   ("revenue +17.9% to ₹1,139.17 Cr", "pass"),
                   ("DEBT-FREE, no borrowings since CY24", "pass"),
                   ("ROCE 24.53% → 34.05%", "pass"),
                   ("H1 FY27 EBITDA ₹223.87 Cr vs ₹176.43 Cr", "pass"),
                   ("~46.3× at the upper band", "warn"),
                   ("100% OFS — the parent is selling", "fail")),
            stats=(("band", "₹558–586"), ("size", "~₹2,534 Cr"),
                   ("market cap", "~₹11,017 Cr"), ("FY26 revenue", "₹1,139.17 Cr"),
                   ("FY26 PAT", "₹148.58 Cr"), ("PAT growth", "+29.2%"),
                   ("ROCE", "34.05%"), ("P/E upper", "~46.3×"),
                   ("GMP", "₹178 · 30.4%"), ("lot", "25 sh · ₹14,650")),
            note=(
                "<strong>Set beside the other three, this is the only one that reads like a "
                "business rather than a theme.</strong> Profit up 29.2%, revenue up 17.9%, "
                "<em>no borrowings at all since CY24</em>, and return on capital employed that "
                "went from 24.53% to 34.05% &mdash; a company earning more on less. H1 FY27 "
                "EBITDA is already &#8377;223.87 Cr against &#8377;176.43 Cr a year earlier, so "
                "the growth is continuing into the year being sold, which is precisely what "
                "Tonbo cannot say. "
                "<strong>It is not cheap and it is still a full exit.</strong> 46.3 times at "
                "the top is a growth multiple, not a bargain, and every rupee of the "
                "&#8377;2,534 Cr goes to Bonfiglioli S.p.A. rather than into the company. "
                "A parent selling a profitable subsidiary at 46&times; is doing something "
                "rational for itself. "
                "But a 29% grower with no debt and 34% on capital is the only name on this "
                "board where holding past the listing is an argument rather than a hope, and "
                "it is carrying less than half Tonbo&rsquo;s premium."
            ),
        ),
        IPO(
            name="Tonbo Imaging India", call="AVOID — the premium is rising, the accounts are not",
            tone="bad",
            dates="15–19 Oct · opened today", band="₹665–700", size="₹852.18 Cr",
            split="100% OFS — the company receives nothing",
            gmp="₹500", gmp_pct=71.4, expected="~+61% implied",
            apply_as="Do not apply.",
            horizon="None.",
            book="opened today",
            flags=(("revenue −22.7% in FY26", "fail"),
                   ("PAT −30% in FY26", "fail"),
                   ("Q1 FY27 a ₹17.74 Cr LOSS", "fail"),
                   ("negative operating cash flow FY25 AND FY26", "fail"),
                   ("working capital 152 → 280 → 517 days", "fail"),
                   ("~79× earnings that are falling", "fail"),
                   ("highest premium on the board", "warn")),
            stats=(("GMP 12 Oct", "38.6%"), ("GMP 13 Oct", "61.0%"),
                   ("GMP 14 Oct", "69.3%"), ("GMP today", "71.4%"),
                   ("FY26 revenue", "₹362.65 Cr (−22.7%)"),
                   ("FY26 PAT", "₹50.88 Cr (−30%)"),
                   ("Q1 FY27", "−₹17.74 Cr"), ("WC days", "517"),
                   ("P/E at ₹700", "~79×")),
            note=(
                "<strong>The premium has gone 38.6%, 61%, 69.3%, 71.4% across four sessions "
                "and not one line of the accounts has changed in that time.</strong> Revenue "
                "fell 22.7%. Profit fell 30%. The first quarter of the year being sold is "
                "already a &#8377;17.74 Cr loss. Operating cash flow was negative in both FY25 "
                "and FY26 while the company reported profits in both, and working capital "
                "stretched from 152 days to 517 &mdash; seventeen months to turn stock and "
                "receivables back into cash. "
                "<strong>What is being bought is the word defence</strong>, in the week "
                "Goodluck India was named sole supplier of 155&nbsp;mm shells and Zen "
                "Technologies went after a &#8377;20,000 Cr tender. Nothing in the filings "
                "participates in that. At &#8377;700 the multiple is roughly 79 times earnings "
                "that are going backwards, for a &#8377;4,010 Cr valuation, in an issue where "
                "every rupee of the &#8377;852 Cr goes to existing holders. "
                "<strong>This call will be wrong if it lists at +60%, and it is recorded "
                "before the print rather than after.</strong>"
            ),
        ),
        IPO(
            name="Zetwerk & Sahajanand", call="ZETWERK LOSS-MAKING · SAHAJANAND EXPENSIVE BUT IMPROVING",
            tone="warn",
            dates="15–19 Oct · both opened today",
            band="Zetwerk ₹151 · Sahajanand ₹344",
            size="Zetwerk ~₹5,000 Cr · Sahajanand to confirm",
            split="Zetwerk ₹2,600 Cr fresh + 9.68 Cr OFS · Sahajanand OFS",
            gmp="₹23 / ₹42", gmp_pct=15.2, expected="~+13% / +12%",
            apply_as="Zetwerk: no. Sahajanand: thin edge at best.",
            horizon="Neither earns a hold.",
            book="opened today",
            flags=(("Zetwerk FY26 LOSS of ₹1,606.17 Cr", "fail"),
                   ("Zetwerk is the only fresh capital on the board", "pass"),
                   ("Zetwerk order book ₹13,062 Cr, 1.39× revenue", "pass"),
                   ("Sahajanand PAT ₹25.15 Cr → ₹69.08 Cr", "pass"),
                   ("Sahajanand ~53× FY26 diluted", "warn"),
                   ("Sahajanand 73.87% of revenue from outside India", "warn")),
            stats=(("Zetwerk FY26 income", "₹16,100.63 Cr"),
                   ("Zetwerk FY26 result", "−₹1,606.17 Cr"),
                   ("Zetwerk order book", "₹13,062.40 Cr"),
                   ("Zetwerk mfg EBITDA margin", "6.56% Q1FY27 vs 4.83%"),
                   ("Sahajanand FY26 revenue", "₹1,210.50 Cr (+18.11%)"),
                   ("Sahajanand FY26 PAT", "₹69.08 Cr (was ₹25.15 Cr)"),
                   ("Sahajanand P/E", "~53×")),
            note=(
                "<strong>Zetwerk is the only issue on this board raising real money and the "
                "only one losing it.</strong> &#8377;16,100.63 Cr of income for a loss of "
                "&#8377;1,606.17 Cr &mdash; a tenth of revenue, burned. The order book at "
                "&#8377;13,062 Cr is genuine and manufacturing EBITDA margin improved to 6.56% "
                "from 4.83%, so the direction is right; the distance is enormous. A business "
                "that must triple its margin to break even is not a listing-day trade and is "
                "not yet an investment. The grey market agrees for once, at 15.2%. "
                "<strong>Sahajanand is the more interesting of the two.</strong> Revenue up "
                "18.11% to &#8377;1,210.50 Cr and profit from &#8377;25.15 Cr to "
                "&#8377;69.08 Cr &mdash; nearly tripled. Cardiac implants sold into 77 "
                "countries, with 73.87% of revenue earned outside India, which is both the "
                "strength and the currency risk. At roughly 53 times it is priced for that "
                "tripling to continue. The 12.2% premium is the lowest on the board, which is "
                "the market saying it does not believe it will."
            ),
        ),
    ]


IPOS_2026_10_15 = _for_15()


LEAD_16 = (
    "Friday 16 October, written at 09:55. "
    "<strong>The grey market marked down every issue on this board overnight except the "
    "one whose revenue and profit are both falling.</strong> Bonfiglioli went 30.4% to "
    "23.9%, Zetwerk 15.2% to 9.9%, Fusion CX 12% to 7.6%, HD Fire 32.8% to 31.4%. Tonbo "
    "held at 71.4%. "
    "<strong>The subscription books say the same thing from the other side.</strong> Tonbo "
    "is 4&times; done with QIB already at 3.92&times;; Bonfiglioli &mdash; debt-free, "
    "growing 29%, 34% on capital &mdash; is 0.48&times; with QIB at <em>0.08&times;</em>. "
    "<strong>HD Fire&rsquo;s final book settled the one doubt this page had about it:</strong> "
    "QIB closed at 256.65&times; against 1.49&times; with a session to run. Allotment is "
    "finalised today and retail at 30.49&times; makes it about a one-in-thirty draw. "
    "<strong>Fusion CX closes tonight at 1.16&times; with QIB at 0.05&times;.</strong> "
    "<strong>Held:</strong> nothing in equities. Entries are blocked on breadth."
)

FOOTNOTE_16 = (
    "<strong>There is a mechanical explanation for the empty books and it opens on "
    "Tuesday.</strong> Jio Platforms takes &#8377;1,065&ndash;1,119 a share for roughly "
    "&#8377;30,000 Cr on 21&ndash;23 October &mdash; comfortably the largest issue this "
    "market has seen. An institution that intends to bid for it does not tie up funds in a "
    "&#8377;2,534 Cr gearbox manufacturer the week before. That fits Bonfiglioli&rsquo;s "
    "QIB at 0.08&times; far better than anything in its accounts does, and it means a weak "
    "book this week is weaker evidence about the company than it would usually be. "
    "<strong>It does not rescue the Tonbo call, and this page is not going to pretend "
    "otherwise.</strong> The same cash shortage should have emptied Tonbo&rsquo;s book too "
    "and did not: QIB 3.92&times;, NII 5.96&times;, retail 3.2&times;, premium unmoved at "
    "71.4% for a company whose revenue fell 22.7%, whose profit fell 30%, which lost "
    "&#8377;17.74 Cr in Q1 FY27 and which has run negative operating cash flow for two "
    "years. Institutions are choosing to be there. The avoid call was made on 13 October at "
    "61% and is recorded again here at 71.4%, unchanged and so far losing. "
    "<strong>Two live scorecards now run on this page</strong> &mdash; Tonbo, where it says "
    "avoid and the market says 71.4%, and Bonfiglioli, where it says the accounts are the "
    "best on the board and the book says 0.48&times;. Both print within a fortnight."
)


def _for_16() -> list[IPO]:
    """HD Fire allots, Fusion CX closes, and Jio is about to drain the room."""
    return [
        IPO(
            name="HD Fire Protect", call="ALLOTMENT TODAY — the QIB doubt resolved emphatically",
            tone="good",
            dates="13\u201315 Oct \u00b7 CLOSED \u00b7 allotment today \u00b7 lists 21 Oct",
            band="\u20b9258\u2013271", size="\u20b9712.31 Cr, entirely OFS",
            split="100% OFS \u2014 both sellers are the promoters",
            gmp="\u20b985", gmp_pct=31.4, expected="~+29%",
            apply_as="Closed. Nothing to do but check allotment.",
            horizon="Listing-day sell on 21 Oct. Unchanged throughout.",
            book="FINAL \u00b7 QIB 256.65\u00d7 \u00b7 NII 203.21\u00d7 \u00b7 retail 30.49\u00d7",
            flags=(("QIB 256.65\u00d7 \u2014 the day-2 worry was wrong", "pass"),
                   ("NII 203.21\u00d7", "pass"),
                   ("anchor FULL at the top band, 71.88% domestic MFs", "pass"),
                   ("RoE 30.17%, RoCE 40.33%", "pass"),
                   ("retail 30.49\u00d7 \u2014 allotment ~1 in 30", "warn"),
                   ("GMP eased \u20b989 \u2192 \u20b985", "warn"),
                   ("40.7\u00d7 for 6.4% PAT growth", "fail")),
            stats=(("day 1", "4.62\u00d7"), ("day 2", "16.51\u00d7"), ("FINAL", "see QIB/NII"),
                   ("QIB", "256.65\u00d7"), ("NII", "203.21\u00d7"), ("retail", "30.49\u00d7"),
                   ("GMP", "\u20b985 \u00b7 31.4%"), ("P/E post", "40.7\u00d7")),
            note=(
                "<strong>Yesterday this page flagged QIB at 1.49&times; as the issue&rsquo;s "
                "only soft spot and said institutions bid on the last day. They closed at "
                "256.65&times;.</strong> That is not a marginal improvement, it is a different "
                "book: NII finished at 203.21&times; and retail at 30.49&times;, against "
                "16.51&times; overall with a session still to run. "
                "<strong>The consequence is arithmetic.</strong> Retail at 30.49&times; makes a "
                "single lot roughly a one-in-thirty draw, so the realistic outcome for most "
                "applicants is no shares at all. That was always the plan&rsquo;s weakness and "
                "it is now its shape: a free option that usually does not pay out. "
                "The premium eased from &#8377;89 to &#8377;85 &mdash; worth noting, not worth "
                "acting on, and on the measured overstatement that still implies about +29%. "
                "Nothing in the accounts moved: 40.7 times for 6.4% growth, every rupee to the "
                "promoters. <strong>If allotted, sell on 21 October.</strong>"
            ),
        ),
        IPO(
            name="Fusion CX", call="SKIP \u2014 closes tonight and QIB never showed up",
            tone="bad",
            dates="14\u201316 Oct \u00b7 CLOSES TODAY \u00b7 lists 22 Oct",
            band="\u20b9275\u2013289", size="\u20b9702 Cr",
            split="\u20b9500 Cr fresh + \u20b9202 Cr OFS (69.90 lakh sh)",
            gmp="\u20b922", gmp_pct=7.6, expected="~+5%",
            apply_as="Do not apply.",
            horizon="None.",
            book="day 3 \u00b7 1.16\u00d7 \u00b7 QIB 0.05\u00d7 \u00b7 NII 1.45\u00d7 \u00b7 retail 3.73\u00d7",
            flags=(("QIB 0.05\u00d7 on the final day", "fail"),
                   ("overall 1.16\u00d7 \u2014 barely covered", "fail"),
                   ("GMP \u20b936.50 \u2192 \u20b922 across three sessions", "fail"),
                   ("~+5% expected after the measured overstatement", "fail"),
                   ("retail 3.73\u00d7 is the only bid here", "warn"),
                   ("\u20b9500 Cr of it is fresh capital", "pass")),
            stats=(("GMP 14 Oct", "\u20b936.50"), ("GMP 15 Oct", "\u20b922"),
                   ("GMP today", "\u20b922 \u00b7 7.6%"),
                   ("overall", "1.16\u00d7"), ("QIB", "0.05\u00d7"),
                   ("NII", "1.45\u00d7"), ("retail", "3.73\u00d7"),
                   ("expected listing", "~+5%")),
            note=(
                "<strong>QIB at 0.05&times; going into the close is as close to a total "
                "institutional refusal as a mainboard book gets.</strong> Five per cent of the "
                "institutional portion, on the last day, when institutions bid late &mdash; HD "
                "Fire went from 1.49&times; to 256.65&times; in that same window, which is what "
                "a final session looks like when the demand exists. "
                "<strong>The premium has been falling the whole way</strong>, &#8377;36.50 on "
                "day one to &#8377;22 now. At 7.6%, after the 2.6-point overstatement this page "
                "applies to every GMP, the expectation is about +5% &mdash; and a 1.16&times; "
                "book has no retail scarcity behind it, so allotment is near-certain for anyone "
                "who applies. <strong>That is the wrong combination:</strong> you get the shares "
                "you asked for, in the issue nobody wanted, for five per cent. The one thing in "
                "its favour is that &#8377;500 Cr of the &#8377;702 Cr is fresh money going into "
                "the business rather than out to sellers. It is not enough tonight."
            ),
        ),
        IPO(
            name="Bonfiglioli Transmissions", call="APPLY \u2014 best accounts here, and the book is empty",
            tone="good",
            dates="15\u201319 Oct \u00b7 day 2 of 5",
            band="\u20b9558\u2013586", size="~\u20b92,534 Cr",
            split="100% OFS by the Italian parent",
            gmp="\u20b9140", gmp_pct=23.9, expected="~+21%",
            apply_as="Retail \u2014 25 shares, \u20b914,650. Three sessions left.",
            horizon="The only name here where holding past listing is an argument.",
            book="day 2 \u00b7 0.48\u00d7 \u00b7 QIB 0.08\u00d7 \u00b7 NII 0.78\u00d7 \u00b7 retail 0.57\u00d7",
            flags=(("PAT +29.2% to \u20b9148.58 Cr", "pass"),
                   ("DEBT-FREE, no borrowings since CY24", "pass"),
                   ("ROCE 24.53% \u2192 34.05%", "pass"),
                   ("H1 FY27 EBITDA \u20b9223.87 Cr vs \u20b9176.43 Cr", "pass"),
                   ("retail 0.57\u00d7 \u2014 allotment near-certain", "pass"),
                   ("QIB 0.08\u00d7 on day 2", "fail"),
                   ("GMP 30.4% \u2192 23.9% overnight", "warn"),
                   ("100% OFS \u2014 the parent is selling", "fail")),
            stats=(("band", "\u20b9558\u2013586"), ("size", "~\u20b92,534 Cr"),
                   ("FY26 PAT", "\u20b9148.58 Cr (+29.2%)"),
                   ("ROCE", "34.05%"), ("P/E upper", "~46.3\u00d7"),
                   ("day 2 book", "0.48\u00d7"), ("QIB", "0.08\u00d7"),
                   ("retail", "0.57\u00d7"),
                   ("GMP 15 Oct", "30.4%"), ("GMP today", "23.9%")),
            note=(
                "<strong>The accounts have not changed and the market&rsquo;s opinion of them "
                "has halved.</strong> Profit up 29.2%, no borrowings at all since CY24, return "
                "on capital employed from 24.53% to 34.05%, H1 FY27 EBITDA already ahead of last "
                "year &mdash; and the book is 0.48&times; on day two with institutions at "
                "0.08&times;, while the premium fell from 30.4% to 23.9% overnight. "
                "<strong>The footnote below argues this is about Jio rather than about "
                "Bonfiglioli</strong>, and the honest position is that it is partly both: a "
                "&#8377;2,534 Cr full exit by a parent, at 46 times, three sessions before the "
                "largest IPO in this market&rsquo;s history, is a hard week to come to market in. "
                "<strong>For a retail applicant the weak book is an advantage, not a warning.</strong> "
                "Retail at 0.57&times; means a lot is near-certain rather than a one-in-thirty "
                "draw &mdash; the exact inverse of HD Fire. That changes what this application is: "
                "not a lottery ticket on a listing pop, but the one name on this board worth "
                "owning after it lists. Apply for the business; do not count on the pop."
            ),
        ),
        IPO(
            name="Tonbo Imaging India", call="AVOID STANDS \u2014 and the call is losing",
            tone="bad",
            dates="15\u201319 Oct \u00b7 day 2 of 5", band="\u20b9665\u2013700",
            size="\u20b9852.18 Cr",
            split="100% OFS \u2014 the company receives nothing",
            gmp="\u20b9500", gmp_pct=71.4, expected="~+69% implied",
            apply_as="Do not apply.",
            horizon="None.",
            book="day 2 \u00b7 4\u00d7 \u00b7 QIB 3.92\u00d7 \u00b7 NII 5.96\u00d7 \u00b7 retail 3.2\u00d7",
            flags=(("QIB 3.92\u00d7 on day 2 \u2014 institutions are bidding", "warn"),
                   ("the ONLY issue whose GMP did not fall", "warn"),
                   ("revenue \u221222.7% in FY26", "fail"),
                   ("PAT \u221230% in FY26", "fail"),
                   ("Q1 FY27 a \u20b917.74 Cr LOSS", "fail"),
                   ("negative operating cash flow FY25 AND FY26", "fail"),
                   ("working capital 152 \u2192 280 \u2192 517 days", "fail"),
                   ("~79\u00d7 earnings that are falling", "fail")),
            stats=(("GMP 12 Oct", "38.6%"), ("GMP 13 Oct", "61.0%"),
                   ("GMP 14 Oct", "69.3%"), ("GMP 15 Oct", "71.4%"),
                   ("GMP today", "71.4%"),
                   ("day 2 book", "4\u00d7"), ("QIB", "3.92\u00d7"),
                   ("NII", "5.96\u00d7"),
                   ("FY26 revenue", "\u20b9362.65 Cr (\u221222.7%)"),
                   ("Q1 FY27", "\u2212\u20b917.74 Cr"), ("WC days", "517")),
            note=(
                "<strong>Every other issue on this board was marked down overnight. This one "
                "was not, and its institutional book is 3.92&times; while Bonfiglioli&rsquo;s "
                "is 0.08&times;.</strong> If the week&rsquo;s weak books were purely about cash "
                "being held back for Jio, this book would be weak too. It is not. Institutions "
                "are actively choosing to be here. "
                "<strong>The accounts are unchanged and they are bad.</strong> Revenue "
                "&minus;22.7%, profit &minus;30%, a &#8377;17.74 Cr loss in the first quarter of "
                "the year being sold, operating cash flow negative in both FY25 and FY26 while "
                "profits were reported in both, working capital out to 517 days, and roughly 79 "
                "times earnings that are going backwards &mdash; for an issue where the company "
                "receives nothing. "
                "<strong>This page said avoid on 13 October at a 61% premium. It is 71.4% now "
                "and the book is strong.</strong> The call is unchanged and it is currently "
                "wrong. It is left standing, and recorded, because a call that is quietly "
                "revised once the market disagrees is not a record of anything."
            ),
        ),
        IPO(
            name="Jio Platforms", call="OPENS TUESDAY \u2014 the issue that is draining this week",
            tone="warn",
            dates="21\u201323 Oct \u00b7 lists 28 Oct",
            band="\u20b91,065\u20131,119", size="~\u20b930,000 Cr (27 Cr fresh shares)",
            split="Fresh issue",
            gmp="\u20b9230", gmp_pct=20.6, expected="~+18%",
            apply_as="Retail \u2014 12 shares, \u20b913,428 at the top band.",
            horizon="Decide before Tuesday; the book will be enormous.",
            book="opens 21 Oct",
            flags=(("the largest IPO this market has listed", "warn"),
                   ("fresh issue \u2014 the money goes into the company", "pass"),
                   ("GMP 20.6% and firm", "pass"),
                   ("size alone makes a big listing pop unlikely", "warn"),
                   ("it is absorbing the liquidity the others wanted", "warn")),
            stats=(("band", "\u20b91,065\u20131,119"), ("size", "~\u20b930,000 Cr"),
                   ("fresh shares", "27 Cr"), ("lot", "12 sh \u00b7 \u20b913,428"),
                   ("GMP", "\u20b9230 \u00b7 20.6%"),
                   ("opens", "21 Oct"), ("lists", "28 Oct")),
            note=(
                "<strong>This is the week&rsquo;s most important issue and it has not opened "
                "yet.</strong> Roughly &#8377;30,000 Cr across 21&ndash;23 October at "
                "&#8377;1,065&ndash;1,119, a fresh issue, listing 28 October. The premium is "
                "&#8377;230 and has been firm, which after the measured overstatement implies "
                "about +18%. "
                "<strong>Two things follow for the rest of this page.</strong> The first is that "
                "a &#8377;30,000 Cr call on the market three sessions out is the most plausible "
                "reason Bonfiglioli&rsquo;s institutional book is at 0.08&times;. The second is "
                "that size cuts both ways here: an issue this large is hard to squeeze, so the "
                "listing-day move is likely to be more orderly than the premium suggests, and "
                "retail allotment on a book this size will be its own lottery. "
                "<strong>No call yet.</strong> The prospectus detail that matters &mdash; what "
                "the fresh capital is for, and the margin trajectory &mdash; gets read before "
                "Tuesday, and the call goes on this page before the book opens rather than after."
            ),
        ),
        IPO(
            name="Paras Healthcare", call="OPENS TUESDAY \u2014 band just set, book not yet open",
            tone="warn",
            dates="21\u201323 Oct",
            band="up to \u20b9693", size="\u20b91,800 Cr",
            split="\u20b9500 Cr fresh + \u20b91,300 Cr OFS",
            gmp="\u20b9100", gmp_pct=14.4, expected="~+12%",
            apply_as="No call yet.",
            horizon="Read the prospectus before Tuesday.",
            book="opens 21 Oct",
            flags=(("\u20b9500 Cr is fresh capital", "pass"),
                   ("\u20b91,300 Cr of \u20b91,800 Cr is a seller exiting", "warn"),
                   ("GMP 14.4%, mid-table", "warn"),
                   ("opens the same day as Jio", "warn")),
            stats=(("band", "up to \u20b9693"), ("size", "\u20b91,800 Cr"),
                   ("fresh", "\u20b9500 Cr"), ("OFS", "\u20b91,300 Cr"),
                   ("GMP", "\u20b9100 \u00b7 14.4%"), ("opens", "21 Oct")),
            note=(
                "<strong>A hospital chain raising &#8377;1,800 Cr, of which &#8377;1,300 Cr is a "
                "shareholder leaving.</strong> The DRHP went in on 5 June and the band has only "
                "just been set, so the accounts get read properly before Tuesday rather than "
                "summarised from a price band here. "
                "<strong>The timing is the first thing to say about it.</strong> It opens on the "
                "same morning as a &#8377;30,000 Cr issue. Whatever its merits, it is competing "
                "for attention and for money with the largest listing this market has run, and "
                "the 14.4% premium is being quoted into that. No call until the prospectus is read."
            ),
        ),
        IPO(
            name="Zetwerk & Sahajanand", call="BOTH MARKED DOWN \u00b7 ZETWERK STILL LOSS-MAKING",
            tone="warn",
            dates="15\u201319 Oct \u00b7 day 2 of 5",
            band="Zetwerk \u20b9151 \u00b7 Sahajanand \u20b9344",
            size="Zetwerk ~\u20b95,000 Cr \u00b7 Sahajanand to confirm",
            split="Zetwerk \u20b92,600 Cr fresh + 9.68 Cr OFS \u00b7 Sahajanand OFS",
            gmp="\u20b915 / \u20b945", gmp_pct=9.9, expected="~+7% / +11%",
            apply_as="Zetwerk: no. Sahajanand: thin edge at best.",
            horizon="Neither earns a hold.",
            book="neither book has matched the exchange feed yet",
            flags=(("Zetwerk GMP 15.2% \u2192 9.9% overnight", "fail"),
                   ("Zetwerk FY26 LOSS of \u20b91,606.17 Cr", "fail"),
                   ("Zetwerk order book \u20b913,062 Cr, 1.39\u00d7 revenue", "pass"),
                   ("Sahajanand GMP held, 12.2% \u2192 13.1%", "pass"),
                   ("Sahajanand PAT \u20b925.15 Cr \u2192 \u20b969.08 Cr", "pass"),
                   ("Sahajanand ~53\u00d7 FY26 diluted", "warn"),
                   ("no exchange book for either \u2014 cannot verify demand", "warn")),
            stats=(("Zetwerk GMP 15 Oct", "15.2%"), ("Zetwerk GMP today", "9.9%"),
                   ("Zetwerk FY26 result", "\u2212\u20b91,606.17 Cr"),
                   ("Zetwerk order book", "\u20b913,062.40 Cr"),
                   ("Sahajanand GMP today", "13.1%"),
                   ("Sahajanand FY26 PAT", "\u20b969.08 Cr (was \u20b925.15 Cr)"),
                   ("Sahajanand P/E", "~53\u00d7")),
            note=(
                "<strong>Zetwerk lost a third of its premium overnight</strong>, 15.2% to 9.9%, "
                "which is the sharpest markdown on the board. Nothing in the filings changed: "
                "&#8377;16,100.63 Cr of income for a &#8377;1,606.17 Cr loss, an order book of "
                "&#8377;13,062 Cr that is real, and a manufacturing EBITDA margin improving to "
                "6.56% from 4.83%. A business that must triple its margin to break even was "
                "never a listing-day trade, and at 9.9% the grey market has stopped pretending "
                "it is one. "
                "<strong>Sahajanand is the only issue besides Tonbo whose premium did not "
                "fall</strong>, edging 12.2% to 13.1% &mdash; profit from &#8377;25.15 Cr to "
                "&#8377;69.08 Cr, cardiac implants into 77 countries, 73.87% of revenue earned "
                "abroad, priced at roughly 53 times for that to continue. "
                "<strong>Neither has matched the exchange&rsquo;s subscription feed yet</strong>, "
                "so for both of these the demand side is unverified and the premium is the only "
                "signal available &mdash; which is exactly the signal this page trusts least."
            ),
        ),
    ]


IPOS_2026_10_16 = _for_16()


LEAD_19 = (
    "Monday 19 October, written Saturday evening and <strong>refreshed at 11:00 Monday "
    "with live grey-market quotes</strong>. The subscription columns are still Friday's "
    "close &mdash; the exchange only aggregates today's bids this evening, and today is "
    "the last session for four of these. "
    "<strong>Four issues close tonight and the inversion this page has tracked all week "
    "got wider, not narrower.</strong> Tonbo &mdash; revenue down 22.7%, profit down 30%, "
    "a &#8377;17.74 Cr loss in Q1 &mdash; is now <strong>7.78&times; subscribed</strong> "
    "with QIB at 3.95&times; and NII at 14.35&times;, and its premium rose again to 73.7%. "
    "Bonfiglioli &mdash; debt-free, growing 29%, 34% on capital &mdash; is "
    "<strong>0.99&times;</strong>, QIB <strong>0.16&times;</strong>, with one session left. "
    "<strong>Zetwerk's premium has collapsed from 15.2% to 4.6% in four sessions</strong>, "
    "which after the measured overstatement is roughly two per cent. "
    "<strong>HD Fire lists Tuesday</strong> on a final book of QIB 256.65&times;. "
    "Jio and Paras open Wednesday. "
    "<strong>Held:</strong> nothing in equities; entries blocked on breadth."
)

FOOTNOTE_19 = (
    "<strong>Is Bonfiglioli&rsquo;s book a verdict or just early? This board already "
    "answered that once.</strong> HD Fire sat at QIB 1.49&times; with one session to run "
    "and this page called it the issue&rsquo;s only soft spot. It closed at "
    "<strong>256.65&times;</strong>. Institutions bid on the last day, so 0.16&times; on a "
    "Friday is not the number to judge an issue by &mdash; tonight&rsquo;s is. What would "
    "make it a verdict is the same figure at the close. "
    "<strong>Two live calls settle this week and both are recorded before the print.</strong> "
    "Tonbo: avoid, made 13 October at a 61% premium, restated at 71.4% and now at 73.7% "
    "against a 7.78&times; book. It is losing and it is not being revised, because a call "
    "quietly rewritten once the market disagrees is not a record. Bonfiglioli: the best "
    "accounts on the board, carrying a third of Tonbo&rsquo;s premium and a book a "
    "fiftieth the size. One of those two readings of the same week is wrong and the "
    "listings will say which. "
    "<strong>The one thing that has gone exactly as written is HD Fire</strong>, where the "
    "day-2 QIB worry was called wrong in public on the 16th and the final book proved it."
)


def _for_19() -> list[IPO]:
    """Final day for four; HD Fire lists Tuesday; Jio opens Wednesday."""
    return [
        IPO(
            name="Bonfiglioli Transmissions", call="FINAL DAY \u2014 best accounts here, and the book is the question",
            tone="good",
            dates="15\u201319 Oct \u00b7 CLOSES TODAY \u00b7 lists ~24 Oct",
            band="\u20b9558\u2013586", size="~\u20b92,534 Cr",
            split="100% OFS by the Italian parent",
            gmp="\u20b9130", gmp_pct=22.2, expected="~+20%",
            apply_as="Retail \u2014 25 shares, \u20b914,650. Today or not at all.",
            horizon="The only name here where holding past listing is an argument.",
            book="day 3 \u00b7 0.99\u00d7 \u00b7 QIB 0.16\u00d7 \u00b7 NII 1.71\u00d7 \u00b7 retail 1.16\u00d7",
            flags=(("PAT +29.2% to \u20b9148.58 Cr", "pass"),
                   ("DEBT-FREE, no borrowings since CY24", "pass"),
                   ("ROCE 24.53% \u2192 34.05%", "pass"),
                   ("H1 FY27 EBITDA \u20b9223.87 Cr vs \u20b9176.43 Cr", "pass"),
                   ("book doubled 0.48\u00d7 \u2192 0.99\u00d7", "pass"),
                   ("retail 1.16\u00d7 \u2014 allotment still near-certain", "pass"),
                   ("QIB 0.16\u00d7 with one session left", "fail"),
                   ("GMP 30.4% \u2192 23.9% \u2192 22.2%", "warn"),
                   ("100% OFS \u2014 the parent is selling", "fail")),
            stats=(("FY26 PAT", "\u20b9148.58 Cr (+29.2%)"), ("ROCE", "34.05%"),
                   ("P/E upper", "~46.3\u00d7"),
                   ("day 1", "0.48\u00d7"), ("day 3", "0.99\u00d7"),
                   ("QIB", "0.16\u00d7"), ("retail", "1.16\u00d7"),
                   ("GMP 15 Oct", "30.4%"), ("GMP today", "22.2%")),
            note=(
                "<strong>The accounts have not moved all week and the book has barely "
                "cleared one times.</strong> Profit up 29.2%, no borrowings since CY24, "
                "return on capital from 24.53% to 34.05%, H1 FY27 EBITDA already ahead of "
                "last year &mdash; and 0.99&times; on day three with institutions at "
                "0.16&times;. "
                "<strong>The footnote argues this is not yet a verdict, and the evidence is "
                "on this same board.</strong> HD Fire was at QIB 1.49&times; with one "
                "session left and closed at 256.65&times;. Institutions bid last. So the "
                "number that matters is tonight&rsquo;s, not Friday&rsquo;s. "
                "<strong>For a retail applicant the weak book remains an advantage.</strong> "
                "Retail at 1.16&times; means a lot is close to certain, the inverse of HD "
                "Fire&rsquo;s one-in-thirty. That is what this application is: not a lottery "
                "ticket on a pop, but the one name on this board worth owning after it "
                "lists. <strong>Apply for the business. Do not count on the pop, and be "
                "willing to be refunded if the book does not close.</strong>"
            ),
        ),
        IPO(
            name="Tonbo Imaging India", call="AVOID STANDS \u2014 final day, and the call is losing badly",
            tone="bad",
            dates="15\u201319 Oct \u00b7 CLOSES TODAY", band="\u20b9665\u2013700",
            size="\u20b9852.18 Cr",
            split="100% OFS \u2014 the company receives nothing",
            gmp="\u20b9520", gmp_pct=74.3, expected="~+72% implied",
            apply_as="Do not apply.",
            horizon="None.",
            book="day 3 \u00b7 7.78\u00d7 \u00b7 QIB 3.95\u00d7 \u00b7 NII 14.35\u00d7 \u00b7 retail 7.13\u00d7",
            flags=(("7.78\u00d7 with a session still to run", "warn"),
                   ("NII 14.35\u00d7 \u2014 more than doubled overnight", "warn"),
                   ("the only premium that has risen all week", "warn"),
                   ("revenue \u221222.7% in FY26", "fail"),
                   ("PAT \u221230% in FY26", "fail"),
                   ("Q1 FY27 a \u20b917.74 Cr LOSS", "fail"),
                   ("negative operating cash flow FY25 AND FY26", "fail"),
                   ("working capital 152 \u2192 280 \u2192 517 days", "fail"),
                   ("~79\u00d7 earnings that are falling", "fail")),
            stats=(("GMP 12 Oct", "38.6%"), ("GMP 15 Oct", "71.4%"),
                   ("GMP today", "74.3%"),
                   ("day 2 book", "4\u00d7"), ("day 3 book", "7.78\u00d7"),
                   ("QIB", "3.95\u00d7"), ("NII", "14.35\u00d7"),
                   ("FY26 revenue", "\u20b9362.65 Cr (\u221222.7%)"),
                   ("Q1 FY27", "\u2212\u20b917.74 Cr"), ("WC days", "517")),
            note=(
                "<strong>The book nearly doubled again and the premium rose for the fifth "
                "session running.</strong> 7.78&times; overall, NII 14.35&times;, QIB "
                "3.95&times; &mdash; on a company whose revenue fell 22.7%, whose profit "
                "fell 30%, which lost &#8377;17.74 Cr in the first quarter of the year being "
                "sold, whose operating cash flow was negative in both FY25 and FY26 while "
                "profits were reported, and whose working capital runs to 517 days. The "
                "company receives none of the &#8377;852 Cr. "
                "<strong>This page said avoid on 13 October at 61%. It is 73.7% now.</strong> "
                "The call is unchanged and it is losing. It is recorded here, before the "
                "print, for the same reason it was recorded then: the only version of this "
                "page worth keeping is one where a wrong call stays wrong on the record."
            ),
        ),
        IPO(
            name="HD Fire Protect", call="LISTS TUESDAY \u2014 sell on listing",
            tone="good",
            dates="13\u201315 Oct \u00b7 allotted \u00b7 LISTS 21 OCT",
            band="\u20b9258\u2013271", size="\u20b9712.31 Cr, entirely OFS",
            split="100% OFS \u2014 both sellers are the promoters",
            gmp="\u20b985", gmp_pct=31.4, expected="~+29%",
            apply_as="Closed and allotted. Nothing to do until Tuesday.",
            horizon="Sell on listing day, 21 October. Unchanged throughout.",
            book="FINAL \u00b7 QIB 256.65\u00d7 \u00b7 NII 203.21\u00d7 \u00b7 retail 30.49\u00d7",
            flags=(("QIB 256.65\u00d7 final", "pass"),
                   ("anchor FULL at the top band, 71.88% domestic MFs", "pass"),
                   ("RoE 30.17%, RoCE 40.33%", "pass"),
                   ("retail 30.49\u00d7 \u2014 most applicants got nothing", "warn"),
                   ("40.7\u00d7 for 6.4% PAT growth", "fail")),
            stats=(("QIB", "256.65\u00d7"), ("NII", "203.21\u00d7"),
                   ("retail", "30.49\u00d7"), ("GMP", "\u20b985 \u00b7 31.4%"),
                   ("P/E post", "40.7\u00d7"), ("lists", "21 Oct")),
            note=(
                "<strong>The one call on this board that has gone exactly as written.</strong> "
                "On 15 October this page flagged QIB at 1.49&times; as the issue&rsquo;s only "
                "soft spot and said institutions bid on the final day; the book closed at "
                "256.65&times;, and the 16th recorded that the worry had been wrong. "
                "Nothing has changed in the accounts &mdash; 40.7 times for 6.4% growth, "
                "every rupee to the promoters &mdash; so the plan is the plan: "
                "<strong>sell into the listing on Tuesday.</strong> A 31.4% premium implies "
                "about +29% after the overstatement this page applies, and a book this size "
                "means most retail applicants are holding nothing to sell."
            ),
        ),
        IPO(
            name="Zetwerk", call="NO \u2014 the premium has collapsed to almost nothing",
            tone="bad",
            dates="15\u201319 Oct \u00b7 CLOSES TODAY", band="\u20b9151",
            size="~\u20b95,000 Cr",
            split="\u20b92,600 Cr fresh + 9.68 Cr OFS",
            gmp="\u20b95", gmp_pct=3.3, expected="~+1%",
            apply_as="Do not apply.",
            horizon="None.",
            book="no exchange book matched",
            flags=(("GMP 15.2% \u2192 9.9% \u2192 4.6% \u2192 3.3%", "fail"),
                   ("under +1% after the measured overstatement", "fail"),
                   ("FY26 LOSS of \u20b91,606.17 Cr", "fail"),
                   ("the only issue raising real money", "pass"),
                   ("order book \u20b913,062 Cr, 1.39\u00d7 revenue", "pass"),
                   ("no exchange book \u2014 demand unverified", "warn")),
            stats=(("GMP 15 Oct", "15.2%"), ("GMP 16 Oct", "9.9%"),
                   ("GMP today", "3.3%"),
                   ("FY26 income", "\u20b916,100.63 Cr"),
                   ("FY26 result", "\u2212\u20b91,606.17 Cr"),
                   ("order book", "\u20b913,062.40 Cr")),
            note=(
                "<strong>Two thirds of the premium is gone in four sessions</strong> &mdash; "
                "15.2% to 9.9% to 4.6% &mdash; and at 4.6%, after the 2.6-point "
                "overstatement this page applies to every GMP, the expectation is about two "
                "per cent. That is not a listing trade; it is a coin toss with costs. "
                "Nothing in the filings changed: &#8377;16,100.63 Cr of income for a "
                "&#8377;1,606.17 Cr loss, a real &#8377;13,062 Cr order book, and a "
                "manufacturing margin improving from 4.83% to 6.56%. A business that must "
                "triple its margin to break even was never a listing-day trade, and the grey "
                "market has now stopped pretending otherwise."
            ),
        ),
        IPO(
            name="Sahajanand Medical", call="THIN \u2014 final day, premium still fading",
            tone="warn",
            dates="15\u201319 Oct \u00b7 CLOSES TODAY", band="\u20b9344",
            size="OFS", split="OFS",
            gmp="\u20b925", gmp_pct=7.3, expected="~+5%",
            apply_as="Thin edge at best.",
            horizon="Does not earn a hold.",
            book="no exchange book matched",
            flags=(("PAT \u20b925.15 Cr \u2192 \u20b969.08 Cr", "pass"),
                   ("revenue +18.11% to \u20b91,210.50 Cr", "pass"),
                   ("GMP 13.1% \u2192 10.2% \u2192 7.3%", "warn"),
                   ("~53\u00d7 FY26 diluted", "warn"),
                   ("73.87% of revenue earned outside India", "warn"),
                   ("no exchange book \u2014 demand unverified", "warn")),
            stats=(("FY26 revenue", "\u20b91,210.50 Cr (+18.11%)"),
                   ("FY26 PAT", "\u20b969.08 Cr (was \u20b925.15 Cr)"),
                   ("P/E", "~53\u00d7"), ("GMP 16 Oct", "13.1%"),
                   ("GMP today", "7.3%")),
            note=(
                "<strong>The better business of the two closing quietly tonight, and the "
                "market is not paying for it.</strong> Profit from &#8377;25.15 Cr to "
                "&#8377;69.08 Cr, revenue up 18.11%, cardiac implants sold into 77 countries "
                "&mdash; priced at roughly 53 times for that near-tripling to continue, with "
                "73.87% of revenue earned abroad carrying the currency with it. "
                "The premium has eased from 13.1% to 10.2% and no exchange book has matched, "
                "so the demand side is unverified and the premium is the only signal "
                "available. It is also the signal this page trusts least. Eight per cent "
                "expected, on an unverified book, is a thin edge."
            ),
        ),
        IPO(
            name="Jio Platforms", call="OPENS WEDNESDAY \u2014 read the prospectus before it does",
            tone="warn",
            dates="21\u201323 Oct \u00b7 lists 28 Oct",
            band="\u20b91,065\u20131,119", size="~\u20b930,000 Cr (27 Cr fresh shares)",
            split="Fresh issue",
            gmp="\u20b9250", gmp_pct=22.3, expected="~+20%",
            apply_as="Retail \u2014 12 shares, \u20b913,428 at the top band.",
            horizon="Decide by Tuesday night.",
            book="opens 21 Oct",
            flags=(("the largest IPO this market has listed", "warn"),
                   ("fresh issue \u2014 the money goes into the company", "pass"),
                   ("GMP firming, 20.6% \u2192 20.1% \u2192 22.3%", "pass"),
                   ("size alone makes a large pop unlikely", "warn")),
            stats=(("band", "\u20b91,065\u20131,119"), ("size", "~\u20b930,000 Cr"),
                   ("lot", "12 sh \u00b7 \u20b913,428"),
                   ("GMP 16 Oct", "20.6%"), ("GMP today", "22.3%"),
                   ("opens", "21 Oct"), ("lists", "28 Oct")),
            note=(
                "<strong>Still no call, and the prospectus gets read before there is "
                "one.</strong> The premium has held near 20% for a week, which after the "
                "measured overstatement implies about +18%, and the issue is fresh capital "
                "rather than an exit &mdash; the only one of the week that can say so "
                "besides Zetwerk. "
                "<strong>Its shadow over this week is the thing to carry forward.</strong> A "
                "&#8377;30,000 Cr call on the market two days out remains the most plausible "
                "reason Bonfiglioli&rsquo;s institutional book sat at 0.16&times; on Friday. "
                "If that is right, tonight&rsquo;s Bonfiglioli close should still be weak and "
                "that will be an argument about liquidity rather than about the company."
            ),
        ),
        IPO(
            name="Paras Healthcare", call="OPENS WEDNESDAY \u2014 no call yet",
            tone="warn",
            dates="21\u201323 Oct",
            band="up to \u20b9693", size="\u20b91,800 Cr",
            split="\u20b9500 Cr fresh + \u20b91,300 Cr OFS",
            gmp="\u20b995", gmp_pct=13.7, expected="~+11%",
            apply_as="No call yet.",
            horizon="Read the prospectus before Wednesday.",
            book="opens 21 Oct",
            flags=(("\u20b9500 Cr is fresh capital", "pass"),
                   ("\u20b91,300 Cr of \u20b91,800 Cr is a seller exiting", "warn"),
                   ("GMP 14.4% \u2192 13.7%", "warn"),
                   ("opens the same morning as Jio", "warn")),
            stats=(("band", "up to \u20b9693"), ("size", "\u20b91,800 Cr"),
                   ("fresh", "\u20b9500 Cr"), ("OFS", "\u20b91,300 Cr"),
                   ("GMP 16 Oct", "14.4%"), ("GMP today", "13.7%")),
            note=(
                "<strong>A hospital chain raising &#8377;1,800 Cr, of which &#8377;1,300 Cr "
                "is a shareholder leaving.</strong> The accounts get read properly before "
                "Wednesday rather than summarised from a price band here. "
                "The timing remains the first thing to say about it: it opens on the same "
                "morning as a &#8377;30,000 Cr issue, and the 13.7% premium &mdash; easing, "
                "not firming &mdash; is being quoted into that."
            ),
        ),
    ]


IPOS_2026_10_19 = _for_19()


LEAD_21 = (
    "Wednesday 21 October, written at 10:15. "
    "<strong>Jio opens today at &#8377;30,213 Cr, the largest issue this market has ever "
    "run, and its premium is the only one that has risen every session this week</strong> "
    "&mdash; 20.6%, 20.1%, 22.3%, now 25.0%. "
    "<strong>The detail that decides how to read it: &#8377;27,500 Cr of the proceeds go to "
    "repaying debt.</strong> It is a fresh issue, so the money does reach the company, but "
    "nine rupees in ten are deleveraging rather than expansion. "
    "<strong>Paras opened beside it and the market marked it down on the day</strong>, "
    "13.7% to 7.2%. "
    "<strong>HD Fire lists today</strong> on a final book of QIB 256.65&times;. The four "
    "that closed Monday price their books tonight. "
    "<strong>Held:</strong> nothing in equities; breadth has collapsed to 22.38% against a "
    "33.93% mean and the gate is shut by a wide margin."
)

FOOTNOTE_21 = (
    "<strong>Two scorecards, one settled and one still open.</strong> HD Fire is the settled "
    "one and it went as written: this page called QIB 1.49&times; the only soft spot on 15 "
    "October, said institutions bid last, recorded on the 16th that the worry had been "
    "wrong when the book closed at 256.65&times;, and the plan has been sell-on-listing "
    "throughout. Today is the listing. "
    "<strong>The open one is Bonfiglioli against Tonbo, and tonight&rsquo;s final books "
    "settle the first half of it.</strong> On Saturday this page staked the Bonfiglioli "
    "read on a falsifiable claim &mdash; that QIB at 0.16&times; on a Friday was not a "
    "verdict, because HD Fire had gone 1.49&times; to 256.65&times; on its own final "
    "session. If Bonfiglioli closed near 1&times; with institutions still absent, that "
    "claim was wrong and the weak book was about the company rather than about Jio draining "
    "the room. Tonbo&rsquo;s avoid, made on 13 October at a 61% premium and restated three "
    "times since at 71.4%, 73.7% and 74.3%, settles on its listing. "
    "<strong>Neither is being revised now that the result is close.</strong>"
)


def _for_21() -> list[IPO]:
    """Jio and Paras open, HD Fire lists, Monday's four price tonight."""
    return [
        IPO(
            name="Jio Platforms", call="APPLY \u2014 one lot, retail, sell on listing",
            tone="good",
            dates="21\u201323 Oct \u00b7 OPENS TODAY \u00b7 allotment 26 Oct \u00b7 lists 28 Oct",
            band="\u20b91,065\u20131,119", size="\u20b930,213 Cr \u2014 the largest ever here",
            split="100% FRESH ISSUE, 27 Cr shares, no OFS",
            gmp="\u20b9280", gmp_pct=25.0, expected="~+22%",
            apply_as="Retail \u2014 12 shares, \u20b913,428 at the top band. One lot.",
            horizon="Listing-day sell on 28 October.",
            book="opens today \u00b7 anchors bid 19 Oct",
            flags=(("100% fresh issue \u2014 nobody is cashing out", "pass"),
                   ("the only premium that rose every session this week", "pass"),
                   ("20.6% \u2192 20.1% \u2192 22.3% \u2192 25.0%", "pass"),
                   ("retail quota on \u20b930,213 Cr is large in absolute terms", "pass"),
                   ("\u20b927,500 Cr of proceeds repays DEBT, not growth", "warn"),
                   ("size makes a violent listing pop unlikely", "warn")),
            stats=(("band", "\u20b91,065\u20131,119"), ("size", "\u20b930,213 Cr"),
                   ("fresh shares", "27 Cr"), ("lot", "12 sh \u00b7 \u20b913,428"),
                   ("for debt repayment", "\u20b927,500 Cr"),
                   ("GMP 16 Oct", "20.6%"), ("GMP 19 Oct", "22.3%"),
                   ("GMP today", "25.0%"), ("lists", "28 Oct")),
            note=(
                "<strong>The call this page owed before the open, and it is apply.</strong> "
                "Three things carry it. It is <em>entirely</em> fresh capital &mdash; alone "
                "on this month&rsquo;s board in that, where Bonfiglioli, Tonbo and HD Fire "
                "were all full or partial exits and the money left the company. The premium "
                "has risen every single session for a week while every other issue on the "
                "board except Tonbo was marked down, which is the one direction that matters "
                "going into an open. And the retail quota of a &#8377;30,213 Cr issue is "
                "enormous in absolute terms, so allotment is a better bet here than on a "
                "small hot issue &mdash; the inverse of HD Fire&rsquo;s one-in-thirty. "
                "<strong>The caveat is what the money does, and it is not small.</strong> "
                "&#8377;27,500 Cr of the &#8377;30,213 Cr repays debt. That is real and it "
                "is good for the company &mdash; interest cost comes down, the balance sheet "
                "improves &mdash; but anyone buying this as a growth issue should know that "
                "nine rupees in ten are retiring borrowings rather than building anything. "
                "<strong>And size cuts the upside.</strong> An issue this large is hard to "
                "squeeze, so the listing is likely to be more orderly than a 25% premium "
                "implies; ~+22% after the overstatement this page applies is the expectation, "
                "not a floor. One lot, retail, sold into the listing on 28 October. "
                "<strong>No hold case is being made</strong> &mdash; that needs the "
                "prospectus financials read properly, and this is a call about an "
                "application closing Friday."
            ),
        ),
        IPO(
            name="Paras Healthcare", call="SKIP \u2014 marked down on its own opening day",
            tone="bad",
            dates="21\u201323 Oct \u00b7 OPENS TODAY",
            band="up to \u20b9693", size="\u20b91,800 Cr",
            split="\u20b9500 Cr fresh + \u20b91,300 Cr OFS",
            gmp="\u20b950", gmp_pct=7.2, expected="~+5%",
            apply_as="Do not apply.",
            horizon="None.",
            book="opens today",
            flags=(("GMP 14.4% \u2192 13.7% \u2192 7.2% \u2014 halved on the open", "fail"),
                   ("~+5% after the measured overstatement", "fail"),
                   ("\u20b91,300 Cr of \u20b91,800 Cr is a seller exiting", "fail"),
                   ("opens against a \u20b930,213 Cr issue", "fail"),
                   ("\u20b9500 Cr is fresh capital", "pass")),
            stats=(("band", "up to \u20b9693"), ("size", "\u20b91,800 Cr"),
                   ("OFS share", "72%"),
                   ("GMP 16 Oct", "14.4%"), ("GMP 19 Oct", "13.7%"),
                   ("GMP today", "7.2%")),
            note=(
                "<strong>The premium halved on the morning it opened</strong>, 13.7% to 7.2%, "
                "which after the 2.6-point overstatement leaves about five per cent. A grey "
                "market that marks an issue down <em>as it opens</em> is saying something "
                "about the book it expects. "
                "<strong>Seventy-two per cent of the raise is a shareholder leaving.</strong> "
                "&#8377;1,300 Cr of &#8377;1,800 Cr goes to the selling holder and "
                "&#8377;500 Cr to the company. Set against the issue opening the same "
                "morning &mdash; wholly fresh capital, premium rising &mdash; this is the "
                "worse of the two in every respect that can be checked before a book exists. "
                "<strong>Skip.</strong> The prospectus work this page promised is moot: the "
                "market answered first and the structure was never attractive."
            ),
        ),
        IPO(
            name="HD Fire Protect", call="LISTS TODAY \u2014 sell into it",
            tone="good",
            dates="13\u201315 Oct \u00b7 LISTING TODAY, 21 Oct",
            band="\u20b9258\u2013271", size="\u20b9712.31 Cr, entirely OFS",
            split="100% OFS \u2014 both sellers are the promoters",
            gmp="\u20b985", gmp_pct=31.4, expected="~+29%",
            apply_as="Allotted or not \u2014 nothing further to apply for.",
            horizon="Sell on the listing. Unchanged since 15 October.",
            book="FINAL \u00b7 QIB 256.65\u00d7 \u00b7 NII 203.21\u00d7 \u00b7 retail 30.49\u00d7",
            flags=(("QIB closed at 256.65\u00d7", "pass"),
                   ("anchor FULL at the top band, 71.88% domestic MFs", "pass"),
                   ("RoE 30.17%, RoCE 40.33%", "pass"),
                   ("retail 30.49\u00d7 \u2014 most applicants hold nothing", "warn"),
                   ("40.7\u00d7 for 6.4% PAT growth", "fail")),
            stats=(("QIB", "256.65\u00d7"), ("NII", "203.21\u00d7"),
                   ("retail", "30.49\u00d7"), ("GMP", "\u20b985 \u00b7 31.4%"),
                   ("P/E post", "40.7\u00d7"), ("lists", "today")),
            note=(
                "<strong>The one call on this month&rsquo;s board that has gone exactly as "
                "written, start to finish.</strong> Apply one lot, retail, sell on listing "
                "&mdash; said on 15 October and unchanged through a day-2 QIB scare this "
                "page called wrong in public on the 16th, before the final book settled it at "
                "256.65&times;. "
                "Nothing in the accounts moved: 40.7 times for 6.4% profit growth, every "
                "rupee of &#8377;712.31 Cr to the promoters. The premium implies about +29%. "
                "<strong>Sell into the listing.</strong> And note what the book means for "
                "most people reading this: retail at 30.49&times; made it roughly a "
                "one-in-thirty draw, so the likeliest position today is no position at all."
            ),
        ),
        IPO(
            name="Bonfiglioli, Tonbo, Zetwerk, Sahajanand", call="CLOSED MONDAY \u2014 final books price tonight",
            tone="warn",
            dates="15\u201319 Oct \u00b7 all four closed",
            band="see each", size="\u20b92,534 / \u20b9852 / ~\u20b95,000 / OFS Cr",
            split="three exits, one fresh (Zetwerk)",
            gmp="last seen 22.2 / 74.3 / 3.3 / 7.3%", gmp_pct=74.3,
            expected="settles on listing",
            apply_as="Closed. Nothing to do.",
            horizon="Tonbo's avoid and Bonfiglioli's apply both settle here.",
            book="final figures not yet published",
            flags=(("Bonfiglioli last seen 0.99\u00d7, QIB 0.16\u00d7", "warn"),
                   ("Tonbo last seen 7.78\u00d7, QIB 3.95\u00d7", "warn"),
                   ("Zetwerk GMP fell 15.2% \u2192 3.3%", "fail"),
                   ("Sahajanand GMP fell 13.1% \u2192 7.3%", "fail"),
                   ("final books not yet in the public record", "warn")),
            stats=(("Bonfiglioli day 2", "0.99\u00d7"), ("its QIB", "0.16\u00d7"),
                   ("Tonbo day 2", "7.78\u00d7"), ("its QIB", "3.95\u00d7"),
                   ("Zetwerk GMP", "3.3%"), ("Sahajanand GMP", "7.3%")),
            note=(
                "<strong>All four closed Monday and the closing books are not in the public "
                "record yet.</strong> This entry exists so the page does not quietly skip the "
                "session its own calls turn on. "
                "<strong>What is being waited for, precisely.</strong> Bonfiglioli&rsquo;s "
                "final QIB: this page argued on Saturday that 0.16&times; on a Friday was not "
                "a verdict, because HD Fire had gone from 1.49&times; to 256.65&times; on its "
                "own last session. If Bonfiglioli closed near 1&times; with institutions still "
                "away, that argument was wrong and the empty book was about the company, not "
                "about Jio taking the room. And Tonbo&rsquo;s listing, which settles an avoid "
                "made at a 61% premium and restated at 71.4%, 73.7% and 74.3% without "
                "revision. "
                "<strong>Both are written down before the answer arrives, which is the only "
                "arrangement under which either is worth anything.</strong>"
            ),
        ),
    ]


IPOS_2026_10_21 = _for_21()


LEAD_22 = (
    "Thursday 22 October, written at 09:30. "
    "<strong>Both calls this page staked last weekend have answers, and they split.</strong> "
    "HD Fire listed at &#8377;335 against a &#8377;271 issue price, <strong>+23.62%</strong>, "
    "on a final book of 131.70&times;. The call was apply one lot and sell into the listing, "
    "made on 15 October and never changed. "
    "<strong>Bonfiglioli closed at 46.04&times; with QIB at 120.78&times;</strong> &mdash; "
    "from 0.16&times; with one session to run. The argument that Friday&rsquo;s empty book "
    "was not a verdict because institutions bid last was right, and the margin was not "
    "close. "
    "<strong>One sub-claim inside it was wrong and is corrected below.</strong> "
    "Tonbo closed at 135.90&times;, QIB 293.56&times;, and lists tomorrow &mdash; the avoid "
    "settles then, and it is not going to settle well. "
    "<strong>Held:</strong> nothing. The regime read bear this morning, breadth 12.05% "
    "against a 31.66% mean, 322 stocks at 52-week lows."
)

FOOTNOTE_22 = (
    "<strong>What the two results actually teach, separately from whether they felt "
    "good.</strong> "
    "<strong>One: the GMP model overstated by three times its historical margin.</strong> "
    "This page applies a 2.6-point haircut to every grey-market premium, measured over 295 "
    "listings. HD Fire quoted 31.4% and listed at 23.62% &mdash; an overstatement of 7.8 "
    "points. The call was still right and the direction was still right, but anyone sizing "
    "on &ldquo;~+29%&rdquo; got three quarters of it. One listing is not a reason to change "
    "the haircut; it is a reason to write the miss down and watch whether it repeats, "
    "because a model that is wrong in the same direction twice is a model with a bias "
    "rather than noise. "
    "<strong>Two: a weak book on day two says almost nothing.</strong> Bonfiglioli went "
    "0.16&times; to 120.78&times; on QIB in one session, which is the second time this month "
    "the same pattern printed &mdash; HD Fire went 1.49&times; to 256.65&times;. Two for two "
    "is not proof, but it is now the base case here, and a page that reads Friday&rsquo;s "
    "institutional number as a verdict will keep being wrong in the same direction. "
    "<strong>And the correction.</strong> The 19 October entry said retail allotment was "
    "&ldquo;near-certain&rdquo; because retail sat at 1.16&times;. It closed at 5.89&times;. "
    "That is roughly one lot in six, not a near-certainty, and the error was treating a "
    "day-two retail figure as settled while arguing in the very same entry that a day-two "
    "QIB figure was not. The argument was right; it simply was not applied to both columns."
)


def _for_22() -> list[IPO]:
    """HD Fire listed, Bonfiglioli's book settled the argument, Tonbo lists tomorrow."""
    return [
        IPO(
            name="HD Fire Protect", call="LISTED +23.62% \u2014 the call went as written",
            tone="good",
            dates="13\u201315 Oct \u00b7 LISTED 21 Oct at \u20b9335",
            band="\u20b9258\u2013271", size="\u20b9712.31 Cr, entirely OFS",
            split="100% OFS \u2014 both sellers are the promoters",
            gmp="was \u20b985", gmp_pct=31.4, expected="predicted ~+29%, got +23.62%",
            apply_as="Done. Sold into the listing.",
            horizon="Closed.",
            book="FINAL 131.70\u00d7 \u00b7 QIB 256.65\u00d7 \u00b7 NII 203.21\u00d7 \u00b7 retail 30.49\u00d7",
            flags=(("listed \u20b9335 vs \u20b9271 \u2014 +23.62%", "pass"),
                   ("call unchanged from 15 Oct", "pass"),
                   ("the day-2 QIB worry was called wrong in public, and was", "pass"),
                   ("GMP implied ~+29%, actual +23.62%", "warn"),
                   ("retail 30.49\u00d7 \u2014 most applicants held nothing", "warn")),
            stats=(("issue price", "\u20b9271"), ("listed at", "\u20b9335"),
                   ("gain", "+23.62%"), ("predicted", "~+29%"),
                   ("miss", "5.4 points"),
                   ("final book", "131.70\u00d7"), ("QIB", "256.65\u00d7"),
                   ("retail", "30.49\u00d7")),
            note=(
                "<strong>Listed at &#8377;335 on the NSE against a &#8377;271 issue price, a "
                "premium of 23.62%.</strong> One lot of 55 shares went from &#8377;14,905 to "
                "&#8377;18,425. The call was made on 15 October &mdash; apply one lot retail, "
                "sell into the listing &mdash; and was never revised, including through a "
                "day-two QIB reading this page flagged as the issue&rsquo;s only soft spot "
                "and then recorded as wrong on the 16th when the book closed at 256.65&times;. "
                "<strong>The part worth keeping is the miss, not the win.</strong> The "
                "premium implied about +29% after this page&rsquo;s standard 2.6-point "
                "haircut. It listed at +23.62%. The haircut was three times too small on this "
                "issue. The direction was right and the trade was right; the number was not, "
                "and the footnote says what that does and does not justify changing."
            ),
        ),
        IPO(
            name="Bonfiglioli Transmissions", call="CLOSED 46.04\u00d7 \u2014 QIB went 0.16\u00d7 to 120.78\u00d7",
            tone="good",
            dates="15\u201319 Oct \u00b7 closed \u00b7 listing shortly",
            band="\u20b9558\u2013586", size="~\u20b92,534 Cr",
            split="100% OFS by the Italian parent",
            gmp="was \u20b9130", gmp_pct=22.2, expected="~+20% at the close",
            apply_as="Applied. Retail closed at 5.89\u00d7 \u2014 about one lot in six.",
            horizon="The hold case stands or falls on the listing.",
            book="FINAL 46.04\u00d7 \u00b7 QIB 120.78\u00d7 \u00b7 NII 40.38\u00d7 \u00b7 retail 5.89\u00d7",
            flags=(("QIB 0.16\u00d7 \u2192 120.78\u00d7 in one session", "pass"),
                   ("46.04\u00d7 overall, from 0.99\u00d7", "pass"),
                   ("the refund risk never materialised", "pass"),
                   ("PAT +29.2%, debt-free, ROCE 34.05%", "pass"),
                   ("retail 5.89\u00d7 \u2014 NOT the near-certainty claimed", "fail"),
                   ("100% OFS \u2014 the parent is selling", "fail")),
            stats=(("day 2", "0.99\u00d7"), ("FINAL", "46.04\u00d7"),
                   ("QIB day 2", "0.16\u00d7"), ("QIB final", "120.78\u00d7"),
                   ("NII", "40.38\u00d7"), ("retail", "5.89\u00d7"),
                   ("bids", "139.43 Cr shares"), ("offered", "3.03 Cr shares")),
            note=(
                "<strong>The book went from 0.99&times; to 46.04&times; on its final session, "
                "and institutions from 0.16&times; to 120.78&times;.</strong> On Saturday this "
                "page argued, against the obvious reading, that an empty Friday book was not a "
                "verdict &mdash; because HD Fire had gone 1.49&times; to 256.65&times; on its "
                "own last day and institutions bid late. That argument was right and it was "
                "not close. The refund risk the entry warned about never arrived. "
                "<strong>The sub-claim was wrong and it is the useful part.</strong> The same "
                "entry said retail allotment was &ldquo;near-certain&rdquo; on the strength of "
                "retail sitting at 1.16&times;. Retail closed at 5.89&times; &mdash; roughly "
                "one lot in six. The mistake was treating a day-two retail figure as settled "
                "in the very paragraph that refused to treat a day-two QIB figure as settled. "
                "The reasoning was sound and was applied to one column only."
            ),
        ),
        IPO(
            name="Tonbo Imaging India", call="AVOID \u2014 settles tomorrow, and settles badly",
            tone="bad",
            dates="15\u201319 Oct \u00b7 closed \u00b7 LISTS 23 OCT",
            band="\u20b9665\u2013700", size="\u20b9852.18 Cr",
            split="100% OFS \u2014 the company receives nothing",
            gmp="was \u20b9520", gmp_pct=74.3, expected="~+72% implied",
            apply_as="Did not apply.",
            horizon="None. The call is on the record and the record is about to judge it.",
            book="FINAL 135.90\u00d7 \u00b7 QIB 293.56\u00d7 \u00b7 NII 170.94\u00d7 \u00b7 retail 31.07\u00d7",
            flags=(("135.90\u00d7 final \u2014 the market wanted it badly", "warn"),
                   ("QIB 293.56\u00d7", "warn"),
                   ("premium held above 70% to the close", "warn"),
                   ("revenue \u221222.7%, PAT \u221230% in FY26", "fail"),
                   ("Q1 FY27 a \u20b917.74 Cr LOSS", "fail"),
                   ("negative operating cash flow FY25 AND FY26", "fail"),
                   ("working capital 517 days", "fail")),
            stats=(("day 2", "7.78\u00d7"), ("FINAL", "135.90\u00d7"),
                   ("QIB", "293.56\u00d7"), ("NII", "170.94\u00d7"),
                   ("retail", "31.07\u00d7"),
                   ("GMP at close", "74.3%"), ("lists", "23 Oct")),
            note=(
                "<strong>135.90&times; subscribed, institutions at 293.56&times;, and it "
                "lists tomorrow.</strong> This page called avoid on 13 October at a 61% "
                "premium and restated it four times without revision &mdash; 71.4%, 73.7%, "
                "74.3% &mdash; against accounts that have not moved: revenue down 22.7%, "
                "profit down 30%, a &#8377;17.74 Cr loss in Q1 FY27, operating cash flow "
                "negative in both FY25 and FY26 while profits were reported, working capital "
                "at 517 days, and the company receiving none of the &#8377;852 Cr. "
                "<strong>A book of 135.90&times; and a 74% premium do not list badly very "
                "often.</strong> The call is almost certainly about to be wrong, it is not "
                "being revised the day before the print, and tomorrow&rsquo;s entry will say "
                "so in whatever terms the result deserves. That was the arrangement when it "
                "was made at 61% and it does not change now that the answer is visible."
            ),
        ),
        IPO(
            name="Jio Platforms", call="APPLY STANDS \u2014 day 2 of 3",
            tone="good",
            dates="21\u201323 Oct \u00b7 day 2 \u00b7 allotment 26 Oct \u00b7 lists 28 Oct",
            band="\u20b91,065\u20131,119", size="\u20b930,213 Cr \u2014 the largest ever here",
            split="100% FRESH ISSUE, 27 Cr shares",
            gmp="\u20b9280", gmp_pct=25.0, expected="~+22%, and see the footnote on that",
            apply_as="Retail \u2014 12 shares, \u20b913,428. Closes tomorrow.",
            horizon="Listing-day sell on 28 October.",
            book="day 2 \u00b7 figures not yet published",
            flags=(("100% fresh issue", "pass"),
                   ("premium rose every session of the week before it opened", "pass"),
                   ("\u20b927,500 Cr of proceeds repays DEBT", "warn"),
                   ("size makes a violent pop unlikely", "warn"),
                   ("the GMP haircut just proved too small on HD Fire", "warn")),
            stats=(("band", "\u20b91,065\u20131,119"), ("size", "\u20b930,213 Cr"),
                   ("lot", "12 sh \u00b7 \u20b913,428"),
                   ("for debt", "\u20b927,500 Cr"),
                   ("GMP today", "25.0%"), ("closes", "23 Oct")),
            note=(
                "<strong>The call is unchanged: one lot, retail, sold into the listing.</strong> "
                "Entirely fresh capital, a premium that rose every session of the week before "
                "it opened, and a retail quota large enough in absolute terms that allotment "
                "is a better bet than on a small hot issue. "
                "<strong>Two caveats carried forward, one of them new.</strong> "
                "&#8377;27,500 Cr of the &#8377;30,213 Cr repays debt rather than building "
                "anything &mdash; stated when the call was made and still the main thing a "
                "buyer should know. And HD Fire listed 7.8 points below what its premium "
                "implied, three times this page&rsquo;s standard haircut, so &ldquo;~+22%&rdquo; "
                "here should be read as the top of a range rather than a target."
            ),
        ),
    ]


IPOS_2026_10_22 = _for_22()


LEAD_23 = (
    "Friday 23 October, written at 11:00. "
    "<strong>Tonbo listed at &#8377;1,162 against a &#8377;700 issue price. A 66% "
    "premium. This page said avoid, four times, and was wrong.</strong> The entry below "
    "says why in the terms the result deserves, because that was the arrangement when the "
    "call was made at 61% and it does not get softened now. "
    "<strong>Jio closes today</strong> at 5.81&times; with QIB 13.31&times; and retail "
    "1.67&times;; the apply stands. "
    "<strong>Paras closes today at 0.34&times; with QIB at 0.06&times;</strong> and a "
    "premium down to 2.2% &mdash; the skip stands and barely needed saying. "
    "<strong>Held:</strong> breadth 10.07% against a 26.81% mean, regime bear, entries "
    "blocked for a fourth week."
)

FOOTNOTE_23 = (
    "<strong>The Tonbo call was not unlucky. It answered the wrong question, and this page "
    "can prove it answered the right one eight days earlier.</strong> "
    "On 15 October it wrote of HD Fire: <em>40.7 times for 6.4% growth, entirely a promoter "
    "exit</em> &mdash; and said apply one lot and sell on listing anyway, because the book "
    "and the premium said it would list well. That was right, +23.62%. "
    "On Tonbo it had the same two signals pointing the same way, harder &mdash; a "
    "135.90&times; book, QIB 293.56&times;, a premium above 70% for five sessions &mdash; "
    "and overrode them with the accounts. Same evidence structure, opposite conclusion, and "
    "the only difference was that Tonbo&rsquo;s accounts were worse. "
    "<strong>For a listing-day trade the accounts are not the evidence.</strong> &ldquo;Is "
    "this a good business at this price&rdquo; and &ldquo;will this open above &#8377;700 on "
    "Friday&rdquo; are different questions, and a 517-day working-capital cycle answers the "
    "first and says almost nothing about the second. The accounts earn their place on a "
    "HOLD, where this page never proposed to be. "
    "<strong>The GMP model had a good day and that is worth recording against "
    "Wednesday&rsquo;s bad one.</strong> It implied 64% and Tonbo listed at 66% &mdash; "
    "understated by two points, where HD Fire was overstated by 7.8. Two misses in opposite "
    "directions in one week is noise around the published 2.6-point haircut, not a bias in "
    "it, and the haircut stays."
)


def _for_23() -> list[IPO]:
    """Tonbo lists at +66% and the avoid was wrong; Jio and Paras close."""
    return [
        IPO(
            name="Tonbo Imaging India", call="LISTED +66% \u2014 THE AVOID WAS WRONG",
            tone="bad",
            dates="15\u201319 Oct \u00b7 LISTED TODAY at \u20b91,162",
            band="\u20b9665\u2013700", size="\u20b9852.18 Cr",
            split="100% OFS \u2014 the company received nothing",
            gmp="was \u20b9520", gmp_pct=74.3, expected="GMP implied +64%, listed +66%",
            apply_as="This page said do not apply. That cost the trade.",
            horizon="Closed, and recorded as a loss for the page rather than the book.",
            book="FINAL 135.90\u00d7 \u00b7 QIB 293.56\u00d7 \u00b7 NII 170.94\u00d7 \u00b7 retail 31.07\u00d7",
            flags=(("listed \u20b91,162 vs \u20b9700 \u2014 +66%", "fail"),
                   ("avoid called 13 Oct at 61%, restated four times", "fail"),
                   ("a 135.90\u00d7 book was the signal and was overridden", "fail"),
                   ("QIB 293.56\u00d7 was the signal and was overridden", "fail"),
                   ("the accounts were accurate and were the wrong question", "warn"),
                   ("retail 31.07\u00d7 \u2014 roughly one lot in thirty either way", "warn")),
            stats=(("issue price", "\u20b9700"), ("listed BSE", "\u20b91,162"),
                   ("listed NSE", "\u20b91,160"), ("premium", "+66%"),
                   ("GMP implied", "+64%"), ("final book", "135.90\u00d7"),
                   ("QIB", "293.56\u00d7"), ("this page said", "AVOID")),
            note=(
                "<strong>&#8377;1,162 against &#8377;700. Sixty-six per cent. The call was "
                "avoid and it was wrong.</strong> It was made on 13 October at a 61% premium "
                "and restated on the 16th, 19th, 21st and 22nd at 71.4%, 73.7%, 74.3% and "
                "again &mdash; every time with the book getting larger and the premium "
                "holding. "
                "<strong>The accounts quoted in support of it were all true and none of them "
                "mattered.</strong> Revenue did fall 22.7%. Profit did fall 30%. Q1 FY27 was "
                "a &#8377;17.74 Cr loss, operating cash flow was negative in FY25 and FY26 "
                "while profits were reported, working capital did run to 517 days, and the "
                "company did receive none of the &#8377;852 Cr. All of that describes a "
                "business. None of it describes what a stock does on its first morning when "
                "135.90&times; of money wants it. "
                "<strong>The footnote sets out the actual error</strong>, which is that this "
                "page applied one standard to HD Fire on 15 October and the opposite to Tonbo "
                "with the same signals in front of it."
            ),
        ),
        IPO(
            name="Jio Platforms", call="APPLY \u2014 closes today, book is strong",
            tone="good",
            dates="21\u201323 Oct \u00b7 CLOSES TODAY \u00b7 allotment 26 Oct \u00b7 lists 28 Oct",
            band="\u20b91,065\u20131,119", size="\u20b930,213 Cr \u2014 the largest ever here",
            split="100% FRESH ISSUE, 27 Cr shares",
            gmp="\u20b9245", gmp_pct=21.9, expected="~+19%, and read it as a range",
            apply_as="Retail \u2014 12 shares, \u20b913,428. Today or not at all.",
            horizon="Listing-day sell on 28 October.",
            book="day 3 \u00b7 5.81\u00d7 \u00b7 QIB 13.31\u00d7 \u00b7 NII 6.72\u00d7 \u00b7 retail 1.67\u00d7",
            flags=(("QIB 13.31\u00d7 and institutions bid last", "pass"),
                   ("100% fresh issue \u2014 nobody is cashing out", "pass"),
                   ("book 3.74\u00d7 \u2192 5.81\u00d7 overnight", "pass"),
                   ("retail 1.67\u00d7 and RISING \u2014 not a near-certainty", "warn"),
                   ("\u20b927,500 Cr of proceeds repays DEBT", "warn"),
                   ("GMP eased 25.0% \u2192 21.9% across two sessions", "warn")),
            stats=(("day 2", "3.74\u00d7"), ("day 3", "5.81\u00d7"),
                   ("QIB", "13.31\u00d7"), ("NII", "6.72\u00d7"),
                   ("retail", "1.67\u00d7"),
                   ("for debt", "\u20b927,500 Cr"),
                   ("GMP today", "21.9%"), ("lists", "28 Oct")),
            note=(
                "<strong>The call is unchanged and today is the last day to act on it.</strong> "
                "Institutions are at 13.31&times; and bid latest of all, the book has gone "
                "3.74&times; to 5.81&times; overnight, and it is the only wholly fresh issue "
                "of the month. "
                "<strong>Retail at 1.67&times; is rising and this page is not calling "
                "allotment likely.</strong> It made exactly that mistake on Bonfiglioli at "
                "1.16&times;, which closed at 5.89&times;. Apply expecting a draw. "
                "<strong>Two caveats carried from the day the call was made.</strong> "
                "&#8377;27,500 Cr of &#8377;30,213 Cr repays debt rather than building "
                "anything, and the premium has eased from 25.0% to 21.9% over two sessions. "
                "Treat ~+19% as the top of a range."
            ),
        ),
        IPO(
            name="Paras Healthcare", call="SKIP \u2014 closes today at 0.34\u00d7",
            tone="bad",
            dates="21\u201323 Oct \u00b7 CLOSES TODAY",
            band="up to \u20b9693", size="\u20b91,800 Cr",
            split="\u20b9500 Cr fresh + \u20b91,300 Cr OFS",
            gmp="\u20b915", gmp_pct=2.2, expected="nothing after the haircut",
            apply_as="Do not apply.",
            horizon="None.",
            book="day 3 \u00b7 0.34\u00d7 \u00b7 QIB 0.06\u00d7 \u00b7 NII 0.25\u00d7 \u00b7 retail 1.31\u00d7",
            flags=(("0.34\u00d7 on the final day", "fail"),
                   ("QIB 0.06\u00d7 \u2014 institutions have not come", "fail"),
                   ("GMP 14.4% \u2192 2.2% in seven sessions", "fail"),
                   ("nothing left after the 2.6-point haircut", "fail"),
                   ("72% of the raise is a seller exiting", "fail")),
            stats=(("day 2", "0.23\u00d7"), ("day 3", "0.34\u00d7"),
                   ("QIB", "0.06\u00d7"), ("retail", "1.31\u00d7"),
                   ("GMP 16 Oct", "14.4%"), ("GMP today", "2.2%")),
            note=(
                "<strong>0.34&times; on its final day with institutions at "
                "0.06&times;.</strong> The premium has fallen 14.4% to 2.2% in seven "
                "sessions, which after the haircut this page applies is nothing at all. "
                "<strong>And the Tonbo lesson cuts the other way here, which is worth being "
                "explicit about.</strong> The argument that a weak book is not a verdict "
                "because institutions bid last is real &mdash; Bonfiglioli went 0.16&times; "
                "to 120.78&times; on its last session. So this book may yet fill. It does not "
                "change the call, because the reason to apply was never the book: it was the "
                "expected gain, and at 2.2% there is none to have even if every institution "
                "in the country arrives this afternoon."
            ),
        ),
    ]


IPOS_2026_10_23 = _for_23()


LEAD_26 = (
    "Monday 26 October, written at 11:45. "
    "<strong>Jio&rsquo;s allotment is finalised today and it lists Wednesday the 28th</strong> "
    "&mdash; the apply call made on the 21st settles then, on a book that closed 5.81&times; "
    "with QIB at 13.31&times;. "
    "<strong>Four new issues arrive this week and the exchange book is unavailable for all "
    "of them</strong>: Trendlyne returned 405 this morning, so the only figure on the board "
    "is the grey-market premium, which is the weaker half of the pair and the half this page "
    "trusts least. "
    "<strong>EAAA India Alternatives opened today at a 3.0% premium.</strong> BLS Polymers "
    "opens tomorrow at 25.3%, the strongest quote of the five. "
    "<strong>Held:</strong> breadth 7.78% against a 21.16% mean, regime bear, 11 of 28 "
    "sectors with not one name above its own 20-day average."
)

FOOTNOTE_26 = (
    "<strong>No call is being made on any of the four new issues today, and the reason is "
    "the missing column rather than caution.</strong> Trendlyne did not answer, so there is "
    "no subscription book for any of them &mdash; and the two lessons this month both came "
    "from that column, not from the premium. Bonfiglioli&rsquo;s QIB went 0.16&times; to "
    "120.78&times; on its final session, which is why an empty early book is not a verdict. "
    "Tonbo closed at 135.90&times; with QIB 293.56&times; and listed +66% against this "
    "page&rsquo;s avoid, which is why the book outranks the accounts for a listing-day trade. "
    "Both of those are facts about subscription, and today there is none. "
    "<strong>A premium alone has been wrong in both directions inside ten days</strong> "
    "&mdash; HD Fire quoted 31.4% and listed at 23.62%, Tonbo quoted 74.3% and listed at 66% "
    "after a page-long argument that it should not have. Quoting a GMP and calling it "
    "analysis would be the same mistake with better manners. "
    "<strong>The calls come when the books open.</strong> BLS at 25.3% is the one worth "
    "reading the prospectus for before tomorrow."
)


def _for_26() -> list[IPO]:
    """Jio allots today; four new issues open with no subscription data."""
    return [
        IPO(
            name="Jio Platforms", call="ALLOTMENT TODAY \u2014 lists Wednesday, sell into it",
            tone="good",
            dates="21\u201323 Oct \u00b7 allotment TODAY \u00b7 LISTS 28 OCT",
            band="\u20b91,065\u20131,119", size="\u20b930,213 Cr \u2014 the largest ever here",
            split="100% FRESH ISSUE, 27 Cr shares",
            gmp="last \u20b9245", gmp_pct=21.9, expected="~+19%, read as the top of a range",
            apply_as="Closed. Check allotment; nothing further to do until Wednesday.",
            horizon="Listing-day sell on 28 October.",
            book="FINAL \u00b7 5.81\u00d7 \u00b7 QIB 13.31\u00d7 \u00b7 NII 6.72\u00d7 \u00b7 retail 1.67\u00d7",
            flags=(("QIB 13.31\u00d7 \u2014 institutions came", "pass"),
                   ("100% fresh issue", "pass"),
                   ("\u20b927,500 Cr of proceeds repays DEBT", "warn"),
                   ("retail 1.67\u00d7 \u2014 a draw, not a delivery", "warn"),
                   ("GMP eased 25.0% \u2192 21.9% over the final two sessions", "warn")),
            stats=(("final book", "5.81\u00d7"), ("QIB", "13.31\u00d7"),
                   ("retail", "1.67\u00d7"), ("for debt", "\u20b927,500 Cr"),
                   ("GMP at close", "21.9%"), ("lists", "28 Oct")),
            note=(
                "<strong>The call settles on Wednesday and it is unchanged: sell into the "
                "listing.</strong> The book finished 5.81&times; with institutions at "
                "13.31&times;, which is the signal this page has learned to weight above "
                "everything else, twice, the hard way. "
                "<strong>Two things to carry into Wednesday.</strong> The premium eased from "
                "25.0% to 21.9% over the last two sessions, which is the wrong direction "
                "going into a listing. And &#8377;27,500 Cr of the &#8377;30,213 Cr repays "
                "debt rather than building anything &mdash; that was stated when the call was "
                "made and it has not stopped being true. After HD Fire listed 7.8 points "
                "below what its premium implied, ~+19% here is the top of a range."
            ),
        ),
        IPO(
            name="EAAA India Alternatives", call="NO CALL \u2014 opened today, 3.0% and no book",
            tone="warn",
            dates="26\u201328 Oct \u00b7 OPENED TODAY",
            band="\u20b91,665", size="to confirm", split="to confirm",
            gmp="\u20b950", gmp_pct=3.0, expected="nothing meaningful after the haircut",
            apply_as="No call.",
            horizon="None yet.",
            book="exchange book unavailable \u2014 Trendlyne returned 405",
            flags=(("3.0% premium \u2014 under the 2.6pt haircut, near zero", "fail"),
                   ("no subscription data at all", "warn"),
                   ("quoted 0.0% as recently as 23 Oct", "warn")),
            stats=(("band", "\u20b91,665"), ("GMP 21 Oct", "0.0%"),
                   ("GMP 23 Oct", "0.0%"), ("GMP today", "3.0%"),
                   ("book", "unavailable")),
            note=(
                "<strong>A 3.0% premium on an issue that quoted zero as recently as "
                "Friday.</strong> After the 2.6-point haircut this page applies to every GMP "
                "there is essentially nothing left, and there is no exchange book to check it "
                "against. "
                "That is not a verdict &mdash; a quiet premium on day one says little, as "
                "Bonfiglioli proved &mdash; but there is no case to make either. The "
                "prospectus gets read if the book shows institutional interest when the "
                "subscription feed returns."
            ),
        ),
        IPO(
            name="BLS Polymers", call="OPENS TOMORROW \u2014 the one worth reading tonight",
            tone="warn",
            dates="27\u201329 Oct", band="\u20b9150", size="to confirm", split="to confirm",
            gmp="\u20b938", gmp_pct=25.3, expected="~+23% implied, unverified",
            apply_as="No call until the prospectus is read.",
            horizon="Decide before tomorrow's open.",
            book="opens 27 Oct",
            flags=(("25.3% \u2014 the strongest quote on the board", "pass"),
                   ("premium FIRMED 20.0% \u2192 25.3% over the weekend", "pass"),
                   ("no subscription data yet", "warn"),
                   ("a small issue: a premium moves easily on little volume", "warn")),
            stats=(("band", "\u20b9150"), ("GMP 21 Oct", "20.0%"),
                   ("GMP 23 Oct", "25.3%"), ("GMP today", "25.3%"),
                   ("opens", "27 Oct")),
            note=(
                "<strong>The only one of the five with a premium worth the reading time, and "
                "it firmed over the weekend</strong> &mdash; 20.0% to 25.3% &mdash; where "
                "every other issue this month has faded into its open. "
                "<strong>The caution is size.</strong> On a &#8377;150 band this is a small "
                "issue, and a grey-market quote on a small issue moves on very little money; "
                "it is a thinner signal than the same number on a &#8377;2,500 Cr book. "
                "The prospectus gets read tonight and the call goes on this page before the "
                "book opens, not after."
            ),
        ),
        IPO(
            name="SFC Environmental, M.K.Sons, Bombay Coated", call="QUEUED \u2014 nothing to decide yet",
            tone="warn",
            dates="SFC 27\u201329 \u00b7 M.K.Sons 28\u201330 \u00b7 Bombay Coated 29\u20132 Nov",
            band="\u20b9330 \u00b7 \u20b9162 \u00b7 \u20b982",
            size="to confirm", split="to confirm",
            gmp="9.7% \u00b7 4.9% \u00b7 9.8%", gmp_pct=9.8,
            expected="~+7% at best on the measured haircut",
            apply_as="No calls.",
            horizon="Read in order of opening.",
            book="none open yet",
            flags=(("SFC eased 9.1% \u2192 6.4% \u2192 9.7%", "warn"),
                   ("M.K.Sons 4.9% \u2014 thin", "warn"),
                   ("Bombay Coated 9.8% on an \u20b982 band", "warn"),
                   ("no subscription data for any of them", "warn")),
            stats=(("SFC GMP", "9.7%"), ("M.K.Sons GMP", "4.9%"),
                   ("Bombay Coated GMP", "9.8%"),
                   ("SFC opens", "27 Oct"), ("M.K.Sons opens", "28 Oct"),
                   ("Bombay Coated opens", "29 Oct")),
            note=(
                "<strong>Three issues in single digits, none open, no books.</strong> At "
                "these premiums the measured 2.6-point haircut leaves about seven per cent at "
                "best, which is not enough to carry an application on its own &mdash; and all "
                "three are small enough that the quote is thin. "
                "They are listed here so the week&rsquo;s calendar is on the page rather than "
                "discovered on the morning each opens. Each gets read before its own open."
            ),
        ),
    ]


IPOS_2026_10_26 = _for_26()


LEAD_27 = (
    "Tuesday 27 October, written at 09:40. "
    "<strong>BLS Polymers opened this morning and this page owed a call before it did. "
    "It is late, and the call is apply.</strong> &#8377;255 Cr, every rupee of it fresh, "
    "&#8377;77.56 Cr of that into plant capacity &mdash; the only issue this month whose "
    "money buys something rather than repaying a lender or paying a seller. "
    "<strong>Jio lists tomorrow</strong> on a final book of 5.81&times;, QIB 13.31&times;; "
    "the apply made on the 21st settles then. "
    "<strong>The exchange book has been unavailable for a second day</strong> &mdash; "
    "Trendlyne returned 405 again &mdash; so every figure below except the terms is a "
    "grey-market quote, and this month has shown a quote alone wrong in both directions. "
    "<strong>Held:</strong> breadth 8.97% against a 16.99% mean. It rose for the first time "
    "in five weeks and the gate is still shut."
)

FOOTNOTE_27 = (
    "<strong>The BLS call is made on structure, not on the premium, and the distinction "
    "matters after this month.</strong> What is checkable: &#8377;255 Cr entirely fresh, "
    "1.70 Cr shares, a stated use of proceeds that puts &#8377;77.56 Cr into plant capacity "
    "and &#8377;89.50 Cr into working capital, and roughly 25 times FY26 diluted earnings of "
    "&#8377;5.99 at the top of the band. Those are facts from the terms. "
    "<strong>What is not checkable, and is said rather than hidden:</strong> no revenue, "
    "profit or margin figures could be read this morning, and there is no subscription book "
    "for a second day. So this is a call on how the issue is built and what the money does, "
    "with two of the three columns missing. "
    "<strong>It is also late.</strong> On the 26th this page wrote that the prospectus would "
    "be read overnight and the call would go up <em>before</em> the book opened. It did not. "
    "The issue runs to Thursday so the application is still live, but the commitment was "
    "missed and saying so is cheaper than pretending the timing was always Tuesday."
)


def _for_27() -> list[IPO]:
    """BLS opens and gets its call; Jio lists tomorrow."""
    return [
        IPO(
            name="BLS Polymers", call="APPLY \u2014 one lot, the only issue whose money builds something",
            tone="good",
            dates="27\u201329 Oct \u00b7 OPEN \u00b7 allotment 30 Oct \u00b7 lists 3 Nov",
            band="\u20b9142\u2013150", size="\u20b9255 Cr",
            split="100% FRESH ISSUE \u2014 1.70 Cr shares, no OFS",
            gmp="\u20b940", gmp_pct=26.7, expected="~+24% implied, unverified",
            apply_as="Retail \u2014 100 shares, \u20b915,000 at the top band. Closes Thursday.",
            horizon="Listing-day sell on 3 November.",
            book="no exchange book \u2014 Trendlyne 405 for a second day",
            flags=(("100% fresh issue, no seller taking money out", "pass"),
                   ("\u20b977.56 Cr into PLANT CAPACITY \u2014 real capex", "pass"),
                   ("~25\u00d7 FY26 diluted EPS of \u20b95.99", "pass"),
                   ("premium FIRMED 20.0% \u2192 25.3% \u2192 26.7% while others faded", "pass"),
                   ("\u20b989.50 Cr is working capital, not growth", "warn"),
                   ("no revenue, profit or margin figures readable", "warn"),
                   ("no subscription book, second day", "warn"),
                   ("\u20b9255 Cr is small \u2014 a quote moves on little money", "warn")),
            stats=(("band", "\u20b9142\u2013150"), ("size", "\u20b9255 Cr"),
                   ("fresh shares", "1.70 Cr"), ("lot", "100 sh \u00b7 \u20b915,000"),
                   ("plant capacity", "\u20b977.56 Cr"),
                   ("working capital", "\u20b989.50 Cr"),
                   ("FY26 diluted EPS", "\u20b95.99"), ("P/E at \u20b9150", "~25\u00d7"),
                   ("GMP today", "26.7%"), ("lists", "3 Nov")),
            note=(
                "<strong>Set against everything else this month, the structure is the "
                "argument.</strong> HD Fire was a full promoter exit. Tonbo was a full exit "
                "where the company received nothing. Bonfiglioli was a full exit by an "
                "Italian parent. Jio is fresh but nine rupees in ten repay debt. This is "
                "&#8377;255 Cr entirely fresh with &#8377;77.56 Cr going into plant capacity "
                "&mdash; the only issue on the month&rsquo;s board where a meaningful share "
                "of the money buys productive assets. "
                "<strong>And it is not expensive.</strong> About 25 times FY26 diluted "
                "earnings of &#8377;5.99 at the top of the band, against Tonbo&rsquo;s 79 "
                "times falling earnings and HD Fire&rsquo;s 40.7 times for 6.4% growth. "
                "<strong>What is missing is said plainly.</strong> No revenue, profit or "
                "margin figures could be read this morning, and there is no subscription "
                "book for a second day &mdash; which is the column this month taught twice "
                "is the one that matters for a listing. &#8377;89.50 Cr of the raise is "
                "working capital, which for a compounder funds inventory and receivables "
                "rather than growth. "
                "<strong>One lot, retail, &#8377;15,000, sold into the 3 November "
                "listing.</strong> If the book appears and institutions are absent at the "
                "close on Thursday, that is a reason to revisit before the money moves."
            ),
        ),
        IPO(
            name="Jio Platforms", call="LISTS TOMORROW \u2014 sell into it",
            tone="good",
            dates="21\u201323 Oct \u00b7 allotted \u00b7 LISTS 28 OCT",
            band="\u20b91,065\u20131,119", size="\u20b930,213 Cr",
            split="100% FRESH ISSUE, 27 Cr shares",
            gmp="last \u20b9245", gmp_pct=21.9, expected="~+19%, the top of a range",
            apply_as="Closed and allotted. Nothing to do until tomorrow.",
            horizon="Listing-day sell, 28 October.",
            book="FINAL \u00b7 5.81\u00d7 \u00b7 QIB 13.31\u00d7 \u00b7 NII 6.72\u00d7 \u00b7 retail 1.67\u00d7",
            flags=(("QIB 13.31\u00d7 \u2014 institutions came", "pass"),
                   ("100% fresh issue", "pass"),
                   ("\u20b927,500 Cr of proceeds repays DEBT", "warn"),
                   ("premium eased 25.0% \u2192 21.9% into the close", "warn"),
                   ("retail 1.67\u00d7 \u2014 a draw", "warn")),
            stats=(("final book", "5.81\u00d7"), ("QIB", "13.31\u00d7"),
                   ("retail", "1.67\u00d7"), ("for debt", "\u20b927,500 Cr"),
                   ("GMP at close", "21.9%"), ("lists", "28 Oct")),
            note=(
                "<strong>The call settles tomorrow and does not change tonight.</strong> "
                "Sell into the listing. The book finished 5.81&times; with institutions at "
                "13.31&times;, which after Tonbo is the number this page weights above the "
                "accounts for a listing-day trade. "
                "<strong>Two things that argue for selling rather than holding.</strong> The "
                "premium eased from 25.0% to 21.9% over the final two sessions, which is the "
                "wrong direction into a listing; and &#8377;27,500 Cr of the &#8377;30,213 Cr "
                "repays debt, so the balance sheet improves but nothing gets built. "
                "After HD Fire listed 7.8 points below what its premium implied, ~+19% is "
                "the top of a range rather than a target."
            ),
        ),
        IPO(
            name="SFC Environmental, EAAA, M.K.Sons, Bombay Coated", call="NO \u2014 premiums too thin to carry an application",
            tone="bad",
            dates="SFC + EAAA open \u00b7 M.K.Sons 28\u201330 \u00b7 Bombay Coated 29\u20132 Nov",
            band="\u20b9330 \u00b7 \u20b91,665 \u00b7 \u20b9162 \u00b7 \u20b982",
            size="to confirm", split="to confirm",
            gmp="6.7% \u00b7 1.2% \u00b7 4.9% \u00b7 11.0%", gmp_pct=11.0,
            expected="~+8% at the very best, mostly nothing",
            apply_as="Do not apply to any of them.",
            horizon="None.",
            book="no exchange book for any \u2014 Trendlyne 405",
            flags=(("EAAA 3.0% \u2192 1.2% on its second day", "fail"),
                   ("SFC 9.7% \u2192 6.7% as it opened", "fail"),
                   ("M.K.Sons 4.9% \u2014 nothing after the haircut", "fail"),
                   ("Bombay Coated 11.0% but does not open until Thursday", "warn"),
                   ("no subscription data for any of the four", "warn")),
            stats=(("SFC GMP 26 Oct", "9.7%"), ("SFC today", "6.7%"),
                   ("EAAA 26 Oct", "3.0%"), ("EAAA today", "1.2%"),
                   ("M.K.Sons", "4.9%"), ("Bombay Coated", "11.0%")),
            note=(
                "<strong>Both issues that opened this week faded as they opened.</strong> "
                "EAAA has gone 3.0% to 1.2% on its second day and SFC 9.7% to 6.7% on its "
                "first. After the 2.6-point haircut this page applies to every quote, EAAA "
                "is negative and SFC is about four per cent. "
                "A premium that falls into its own open is the one pattern this month that "
                "has been reliable &mdash; Paras went 14.4% to 2.2% and closed at "
                "0.34&times; with institutions at 0.06&times;. "
                "<strong>Bombay Coated at 11.0% is the only one of the four worth looking at "
                "again</strong>, and it does not open until Thursday, so there is time to do "
                "it properly rather than from a price band."
            ),
        ),
    ]


IPOS_2026_10_27 = _for_27()


LEAD_OCT_28 = (
    "Wednesday 28 October, written at 09:50. "
    "<strong>Correction first, because it is on the column this page said matters most. "
    "The Jio book printed here yesterday as FINAL was not final.</strong> It read "
    "5.81&times; overall, QIB 13.31&times;, retail 1.67&times;. The exchange&rsquo;s close "
    "on the 23rd was <strong>22.19&times; overall, QIB 70.55&times;, NII 14.00&times;, "
    "retail 2.72&times;</strong> &mdash; and a shareholders&rsquo; quota at 7.60&times;. "
    "An intraday snapshot was published as a close. "
    "<strong>Jio lists at 10:00 today</strong> at &#8377;1,119 with a grey-market quote of "
    "&#8377;247, about 22%. The broker account shows no Jio shares at 09:41, so on the "
    "evidence we have there was no allotment at retail 2.72&times;. "
    "<strong>BLS Polymers finally has a book</strong> and it is good: 9.62&times;, QIB "
    "12.03&times;, retail 6.76&times;, premium firmed to 29.3%. The apply stands. "
    "<strong>Bombay Coated has been read properly</strong>, as this page promised on the "
    "27th, and reading it changed the answer. "
    "<strong>And the gate is open:</strong> breadth 17.81% against a 12.27% mean, the first "
    "time in five weeks."
)

FOOTNOTE_OCT_28 = (
    "<strong>How the Jio number went wrong, since the mechanism matters more than the "
    "apology.</strong> The figures were taken from the subscription tracker during the "
    "evening of the 23rd and written down as the close. They were a 6-ish PM snapshot: "
    "institutions bid in the last hour, which is the exact behaviour this page has argued "
    "twice this month &mdash; Bonfiglioli went 0.16&times; to 120.78&times; on its final day "
    "&mdash; and then failed to allow for in its own record. "
    "<strong>The direction of the error is the uncomfortable part.</strong> After Tonbo, "
    "this page wrote that for a listing-day trade the book is the evidence and the accounts "
    "are not. It then under-recorded that evidence by a factor of five on QIB. The call "
    "&mdash; apply, sell into the listing &mdash; is unchanged and was right; the number "
    "under it was wrong, and a right call on a wrong number is luck. "
    "<strong>The shareholders&rsquo; quota, 7.60&times;, is worth recording too.</strong> "
    "It existed, it was contested, and it is the reason a single Reliance share was worth "
    "holding into the 23rd. That inference was correct."
)


def _for_oct_28() -> list[IPO]:
    """Jio lists, BLS confirms on the book, Bombay Coated gets its real read."""
    return [
        IPO(
            name="Jio Platforms", call="LISTS TODAY — sell into it if allotted",
            tone="good",
            dates="21–23 Oct · allotted 26 Oct · LISTS 10:00 TODAY",
            band="₹1,065–1,119", size="₹30,213 Cr",
            split="100% FRESH ISSUE, 27 Cr shares",
            gmp="₹247", gmp_pct=22.1, expected="~+19% after the 2.6pt haircut",
            apply_as="Closed. No Jio shares in the account at 09:41 — on the evidence, no allotment.",
            horizon="Listing-day sell, today, if the shares are there.",
            book="FINAL (corrected) · 22.19× · QIB 70.55× · NII 14.00× · retail 2.72× · shareholders 7.60×",
            flags=(("QIB 70.55× — institutions came hard", "pass"),
                   ("100% fresh issue", "pass"),
                   ("premium held ₹247 into the listing", "pass"),
                   ("YESTERDAY'S BOOK ON THIS PAGE WAS WRONG — 5.81× was a snapshot", "fail"),
                   ("₹27,500 Cr of proceeds repays DEBT", "warn"),
                   ("retail 2.72× — a draw, and it looks lost", "warn")),
            stats=(("final book", "22.19×"), ("QIB", "70.55×"),
                   ("NII", "14.00×"), ("retail", "2.72×"),
                   ("shareholders", "7.60×"),
                   ("published here", "5.81× — wrong"),
                   ("issue price", "₹1,119"), ("GMP", "22.1%")),
            note=(
                "<strong>The call does not change on listing morning and the plan is "
                "sell.</strong> QIB at 70.55&times; is the strongest institutional book of "
                "the month by a wide margin, which after Tonbo is the figure this page "
                "weights above the accounts for a listing-day trade. The premium held at "
                "&#8377;247 into the open rather than fading, which is the opposite of what "
                "Jio&rsquo;s own quote did over the 22nd&ndash;23rd and the opposite of "
                "what Paras did. "
                "<strong>Why sell rather than hold.</strong> &#8377;27,500 Cr of the "
                "&#8377;30,213 Cr repays debt. The balance sheet improves and nothing gets "
                "built, so the listing pop is the trade and the business is somebody "
                "else&rsquo;s thesis. "
                "<strong>Whether there is anything to sell is not yet settled.</strong> The "
                "broker shows LIQUIDCASE and NIFTYBEES and nothing else at 09:41. Retail was "
                "a 2.72&times; draw, so roughly one application in three. If the shares "
                "appear when the registrar settles, sell into the first hour; if they do not, "
                "the apply cost nothing but the blocked funds."
            ),
        ),
        IPO(
            name="BLS Polymers", call="APPLY — stands, and the book now agrees",
            tone="good",
            dates="27–29 Oct · OPEN, closes tomorrow · allotment 30 Oct · lists 3 Nov",
            band="₹142–150", size="₹255 Cr",
            split="100% FRESH ISSUE — 1.70 Cr shares, no OFS",
            gmp="₹44", gmp_pct=29.3, expected="~+27% after the haircut",
            apply_as="Retail — 100 shares, ₹15,000 at the top band. Last day tomorrow.",
            horizon="Listing-day sell on 3 November.",
            book="DAY 2 · 9.62× · QIB 12.03× · NII 12.99× · retail 6.76×",
            flags=(("the book appeared and institutions are IN at 12.03×", "pass"),
                   ("100% fresh issue, no seller taking money out", "pass"),
                   ("₹77.56 Cr into PLANT CAPACITY — real capex", "pass"),
                   ("~25× FY26 diluted EPS of ₹5.99", "pass"),
                   ("premium 20.0% → 25.3% → 26.7% → 29.3%, still firming", "pass"),
                   ("retail already 6.76× — about one lot in seven", "warn"),
                   ("₹89.50 Cr is working capital, not growth", "warn"),
                   ("revenue, profit and margin still unread", "warn")),
            stats=(("day-2 book", "9.62×"), ("QIB", "12.03×"),
                   ("NII", "12.99×"), ("retail", "6.76×"),
                   ("GMP today", "29.3%"), ("lot", "100 sh · ₹15,000"),
                   ("plant capacity", "₹77.56 Cr"),
                   ("P/E at ₹150", "~25×"), ("lists", "3 Nov")),
            note=(
                "<strong>Yesterday this call was made on structure with two of the three "
                "columns missing, and it said so. The missing column has now arrived and it "
                "agrees.</strong> QIB 12.03&times; on day two is institutions present and "
                "buying, which is the condition this page named yesterday as the thing that "
                "would make it revisit if absent. It is not absent. "
                "<strong>The premium is the other half and it has firmed every single "
                "session</strong> &mdash; 20.0% to 25.3% to 26.7% to 29.3% &mdash; while "
                "EAAA and SFC faded into their own opens. A quote that rises through the "
                "book is a different animal from a quote that is quoted before one exists. "
                "<strong>Retail at 6.76&times; is the cost of being right.</strong> One lot "
                "in roughly seven. That is worse than the 1.16&times; this page once called "
                "near-certain on Bonfiglioli and was wrong about, so it is said as odds "
                "rather than as an expectation. "
                "<strong>One lot, retail, &#8377;15,000, sold into the 3 November "
                "listing.</strong> Tomorrow is the last day."
            ),
        ),
        IPO(
            name="Bombay Coated and Special Steels", call="DECIDE ON THE BOOK — not on day one",
            tone="warn",
            dates="29 Oct–2 Nov · opens tomorrow · allotment 3 Nov · lists 5 Nov",
            band="₹78–82", size="₹183.06 Cr",
            split="100% FRESH ISSUE — but ₹125 Cr of it repays borrowings",
            gmp="₹9", gmp_pct=11.0, expected="~+8.4% after the haircut",
            apply_as="Nothing tomorrow. Read the day-2 book on Friday, then decide.",
            horizon="Listing-day only, 5 November, if it is taken at all.",
            book="none yet — opens tomorrow",
            flags=(("100% fresh, no promoter taking money out", "pass"),
                   ("16.87× FY26 earnings — cheap against this month's board", "pass"),
                   ("three-year average RoNW 30.55%", "pass"),
                   ("₹125 Cr of ₹183 Cr REPAYS DEBT — fresh in form only", "fail"),
                   ("PAT +6.5% on revenue +20% — margins compressing", "fail"),
                   ("net margin 2.4% on ₹1,266.8 Cr of revenue", "fail"),
                   ("debt-equity 2.00 as of 30 June 2026", "warn"),
                   ("the ₹15.77 Cr of capex buys kit it already leases", "warn")),
            stats=(("size", "₹183.06 Cr"), ("band", "₹78–82"),
                   ("lot", "182 sh · ₹14,924"),
                   ("FY26 revenue", "₹1,266.8 Cr"), ("FY26 PAT", "₹30.54 Cr"),
                   ("PAT growth", "+6.5%"), ("net margin", "2.4%"),
                   ("P/E FY26", "16.87×"), ("P/BV", "2.43"),
                   ("debt/equity", "2.00"), ("3yr avg RoNW", "30.55%"),
                   ("to repay debt", "₹125 Cr"), ("GMP", "11.0%")),
            note=(
                "<strong>This page promised on the 27th to read this one properly rather "
                "than off a price band. Reading it moved the answer, and not upward.</strong> "
                "It is called a 100% fresh issue, and it is &mdash; but &#8377;125 Cr of the "
                "&#8377;183.06 Cr repays borrowings against &#8377;302.4 Cr outstanding, and "
                "&#8377;15.77 Cr buys capital equipment the company already operates under "
                "lease from Siemens Financial Services. So roughly nine per cent of the raise "
                "touches productive capacity and none of it adds any. That is the Jio shape, "
                "at one two-hundredth of the size. "
                "<strong>The accounts are the real objection.</strong> Revenue "
                "&#8377;1,266.8 Cr, up about 20%; profit &#8377;30.54 Cr against "
                "&#8377;28.67 Cr, up 6.5%. Twenty per cent more revenue for six per cent more "
                "profit is margin going the wrong way, on a net margin of 2.4% that has no "
                "room to give. Debt-equity 2.00. The 30.55% three-year RoNW is real and is "
                "largely what leverage does to a thin-margin processor. "
                "<strong>What stops this being a flat no is Tonbo.</strong> On Tonbo this "
                "page called avoid four times on exactly this kind of reasoning and the stock "
                "listed 66% up, because the book said something the accounts could not. There "
                "is no book here yet. So the honest position is not <em>no</em>, it is "
                "<em>not yet</em>: nothing goes in tomorrow, and Friday&rsquo;s day-2 numbers "
                "decide it. <strong>The condition is named in advance so it cannot be "
                "rewritten afterwards: QIB above 3&times; by Friday evening with the premium "
                "still at or above 10% makes it one lot; anything less and it is skipped.</strong>"
            ),
        ),
        IPO(
            name="EAAA India Alternatives, SFC Environmental, M.K.Sons", call="NO — and EAAA is now a closed case",
            tone="bad",
            dates="EAAA closes TODAY · SFC 27–29 · M.K.Sons 28–30",
            band="₹1,665 · ₹330 · ₹162",
            size="₹1,200 Cr · ₹668 Cr · to confirm",
            split="EAAA 100% OFS · others to confirm",
            gmp="0.7% · 5.5% · 6.2%", gmp_pct=6.2,
            expected="negative to ~+3.6% after the haircut",
            apply_as="None of them.",
            horizon="None.",
            book="EAAA ~0.14× on its final day · SFC ~0.10× after day 1 · M.K.Sons none",
            flags=(("EAAA at ~0.14× ON ITS LAST DAY — it will struggle to close", "fail"),
                   ("EAAA premium 3.0% → 1.2% → 0.7%, a straight line down", "fail"),
                   ("EAAA is 100% offer for sale — the company gets nothing", "fail"),
                   ("SFC ~0.10× after a full day, premium 9.7% → 5.5%", "fail"),
                   ("M.K.Sons 6.2% is 3.6% after the haircut", "fail"),
                   ("every one of the three is below the Paras line", "fail")),
            stats=(("EAAA book", "~0.14×"), ("EAAA QIB", "~0.08×"),
                   ("EAAA GMP", "0.7%"), ("SFC book", "~0.10×"),
                   ("SFC GMP", "5.5%"), ("M.K.Sons GMP", "6.2%"),
                   ("Paras closed at", "0.34×")),
            note=(
                "<strong>EAAA is the cleanest refusal this page has made and it can now be "
                "closed out.</strong> It is on its final day at roughly 0.14&times; with "
                "institutions at about 0.08&times;, and the premium has walked 3.0% to 1.2% "
                "to 0.7%. That is below where Paras was when it closed at 0.34&times; with "
                "QIB at 0.06%. A &#8377;1,200 Cr issue that is 100% offer for sale and cannot "
                "fill its own book on the last day is not a pricing problem, it is a demand "
                "problem. "
                "<strong>SFC is the same shape one day behind</strong> &mdash; about "
                "0.10&times; after a full session and a premium that went 9.7% to 5.5% as it "
                "opened. The pattern of a quote falling into its own open has been the single "
                "most reliable signal on this board all month. "
                "<strong>M.K.Sons opens today at 6.2%</strong>, which is 3.6% after the "
                "2.6-point haircut this page applies to every quote, and there is no book to "
                "argue against that. Nothing here is worth an application while BLS is open "
                "at 29.3% with institutions at 12.03&times;."
            ),
        ),
    ]


IPOS_2026_10_28 = _for_oct_28()


LEAD_OCT_29 = (
    "Thursday 29 October, written at 09:55. "
    "<strong>BLS Polymers closes today and the book has gone from absent to emphatic:</strong> "
    "11.85&times; overall, QIB 12.04&times;, NII 18.76&times;, retail 8.78&times;, and the "
    "premium has firmed for a fifth straight session to 34.0%. The apply made on Tuesday "
    "stands and the evidence has only moved one way. "
    "<strong>Jio settled, and not the way this page called the day.</strong> It listed at "
    "&#8377;1,358 and <em>closed</em> day one about 27% above the &#8377;1,119 issue price. "
    "The advice given here yesterday morning &mdash; take the listing gain &mdash; was worth "
    "about 21%, and the session paid 27%. That is written up below rather than left out. "
    "<strong>Bombay Coated opened this morning</strong> and the condition set in advance on "
    "the 28th governs it: nothing today, decide on Friday&rsquo;s book. "
    "<strong>Trendlyne has now refused the exchange book for a fourth day</strong>, so every "
    "subscription figure here is read from public trackers rather than our own source. "
    "<strong>Held:</strong> breadth 21.37% against an 11.35% mean, rising for a third session "
    "&mdash; and entries still blocked, because the follow-through gate is the other one."
)

FOOTNOTE_OCT_29 = (
    "<strong>The Jio sell call, and what was actually wrong with it.</strong> It was given at "
    "about 10:30 with the stock at &#8377;1,357, the low of its range at that point, and the "
    "reasoning leaned on exactly that: listed 1,358, high 1,374.5, back at 1,357, supply "
    "meeting the open. The stock then closed around &#8377;1,421. "
    "<strong>The structural half of the argument still holds</strong> &mdash; &#8377;27,500 Cr "
    "of the raise repays debt, a day-one listing has no derivable stop, and our own gate was "
    "shut. Selling a listing pop remains the policy and it is not being rewritten after one "
    "session. <strong>What was wrong was the evidence used to time it:</strong> a "
    "sixty-minute range read as distribution. An hour of tape on a listing day is noise, and "
    "quoting it as though it were a signal dressed a policy decision up as a market read. "
    "The call should have been made on the policy alone, which would have reached the same "
    "answer without claiming to know what the afternoon would do. "
    "<strong>The GMP record, now three listings deep:</strong> HD Fire implied +29% and paid "
    "+23.62%, Tonbo implied +64% and paid +66%, Jio implied +22.1% and paid +21.4% at the "
    "open and +27% at the close. The 2.6-point haircut is a mean correction being used as a "
    "point forecast, and the spread around it is wider than the haircut itself."
)


def _for_oct_29() -> list[IPO]:
    """BLS closes, Bombay Coated opens, Jio is settled and the call is graded."""
    return [
        IPO(
            name="BLS Polymers", call="APPLY — last day, and the book now carries it",
            tone="good",
            dates="27–29 Oct · CLOSES 17:00 TODAY · allotment 30 Oct · lists 3 Nov",
            band="₹142–150", size="₹255 Cr",
            split="100% FRESH ISSUE — 1.70 Cr shares, no OFS",
            gmp="₹51", gmp_pct=34.0, expected="~+31% after the haircut",
            apply_as="Retail — 100 shares, ₹15,000 at the top band. Bids close 17:00.",
            horizon="Listing-day sell on 3 November.",
            book="DAY 2 · 11.85× · QIB 12.04× · NII 18.76× · retail 8.78×",
            flags=(("QIB 12.04× — institutions in, and they bid last", "pass"),
                   ("premium firmed FIVE sessions: 20.0 → 25.3 → 26.7 → 29.3 → 34.0%", "pass"),
                   ("100% fresh issue, no seller taking money out", "pass"),
                   ("₹77.56 Cr into PLANT CAPACITY — real capex", "pass"),
                   ("~25× FY26 diluted EPS of ₹5.99", "pass"),
                   ("retail 8.78× — about one lot in nine", "warn"),
                   ("₹89.50 Cr is working capital, not growth", "warn"),
                   ("revenue, profit and margin never became readable", "warn")),
            stats=(("day-2 book", "11.85×"), ("QIB", "12.04×"),
                   ("NII", "18.76×"), ("retail", "8.78×"),
                   ("GMP today", "34.0%"), ("GMP on the 27th", "26.7%"),
                   ("lot", "100 sh · ₹15,000"),
                   ("plant capacity", "₹77.56 Cr"), ("lists", "3 Nov")),
            note=(
                "<strong>This is the first call this month where the thing that was missing "
                "arrived and agreed.</strong> On Tuesday the apply was made on structure "
                "alone, with no book and no readable accounts, and it said so. The book is "
                "now 11.85&times; with institutions at 12.04&times; and the quote has firmed "
                "every session since. The condition named on Tuesday &mdash; revisit if "
                "institutions are absent at the close &mdash; has resolved the other way. "
                "<strong>The premium behaviour is the tell.</strong> Everything else on this "
                "month&rsquo;s board that faded, faded <em>into</em> its own open: EAAA 3.0 "
                "to 0.7, SFC 9.7 to 3.6, Paras 14.4 to 2.2. BLS has gone the opposite "
                "direction through a live book, which is a quote being marked against real "
                "demand rather than against hope. "
                "<strong>The cost of being right is the allotment.</strong> Retail at "
                "8.78&times; is roughly one lot in nine, said as odds rather than as an "
                "expectation &mdash; the Bonfiglioli lesson, where 1.16&times; was called "
                "near-certain and closed at 5.89&times;. "
                "<strong>One lot, retail, &#8377;15,000, bids in before 17:00 today, sold "
                "into the 3 November listing.</strong>"
            ),
        ),
        IPO(
            name="Jio Platforms", call="SETTLED — listed +21.4%, closed +27%, we held none",
            tone="warn",
            dates="21–23 Oct · allotted 26 Oct · listed 28 Oct",
            band="₹1,065–1,119", size="₹30,213 Cr",
            split="100% FRESH ISSUE, 27 Cr shares",
            gmp="was ₹247", gmp_pct=22.1, expected="implied +22.1%, paid +27% on the close",
            apply_as="Closed. No allotment — the account held no JPL on listing morning.",
            horizon="Done.",
            book="FINAL · 22.19× · QIB 70.55× · NII 14.00× · retail 2.72× · shareholders 7.60×",
            flags=(("the apply was right — +27% on day one", "pass"),
                   ("QIB 70.55× was the correct thing to weight", "pass"),
                   ("retail 2.72× was a draw and we lost it", "warn"),
                   ("the sell-at-the-open timing was argued from one hour of tape", "fail"),
                   ("this page published a wrong book as FINAL on the 27th", "fail")),
            stats=(("issue price", "₹1,119"), ("listed at", "₹1,358"),
                   ("listing gain", "+21.4%"), ("day-one close", "~+27%"),
                   ("GMP implied", "+22.1%"), ("final book", "22.19×"),
                   ("QIB", "70.55×"), ("retail", "2.72×"),
                   ("our allotment", "none")),
            note=(
                "<strong>The apply was right and the account did not get it.</strong> Retail "
                "finished a 2.72&times; draw, roughly one application in three, and ours was "
                "not drawn. One lot was 12 shares at &#8377;1,119; the gain we did not "
                "collect was about &#8377;3,600 on the close. "
                "<strong>Two things went wrong on this page and neither is the call.</strong> "
                "On the 27th the book was printed as FINAL at 5.81&times; with QIB "
                "13.31&times; &mdash; an evening snapshot, against an actual close of "
                "22.19&times; and QIB 70.55&times;. And on the 28th the sell advice was "
                "timed off an hour of listing-day tape. "
                "<strong>The policy is unchanged.</strong> Sell the listing pop: "
                "&#8377;27,500 Cr of the &#8377;30,213 Cr repays debt, there is no derivable "
                "stop on a day-one listing, and this book cannot size undefined risk. A "
                "policy that is right on average will be wrong on individual days, and the "
                "fix is to stop pretending the individual day was forecast."
            ),
        ),
        IPO(
            name="Bombay Coated and Special Steels", call="WAIT — the condition was set on the 28th and it holds",
            tone="warn",
            dates="29 Oct–2 Nov · OPENS TODAY · allotment 3 Nov · lists 5 Nov",
            band="₹78–82", size="₹183.06 Cr",
            split="100% FRESH ISSUE — but ₹125 Cr of it repays borrowings",
            gmp="₹9", gmp_pct=11.0, expected="~+8.4% after the haircut",
            apply_as="Nothing today. Read Friday's book, then decide.",
            horizon="Listing-day only, 5 November, if it is taken at all.",
            book="none yet — day one",
            flags=(("GMP has held ₹9 for four days — steady, not fading", "pass"),
                   ("100% fresh, no promoter taking money out", "pass"),
                   ("16.87× FY26 earnings", "pass"),
                   ("₹125 Cr of ₹183 Cr REPAYS DEBT — fresh in form only", "fail"),
                   ("PAT +6.5% on revenue +20% — margins compressing", "fail"),
                   ("net margin 2.4% on ₹1,266.8 Cr", "fail"),
                   ("debt-equity 2.00 at 30 June 2026", "warn")),
            stats=(("size", "₹183.06 Cr"), ("band", "₹78–82"),
                   ("lot", "182 sh · ₹14,924"),
                   ("FY26 revenue", "₹1,266.8 Cr"), ("FY26 PAT", "₹30.54 Cr"),
                   ("PAT growth", "+6.5%"), ("net margin", "2.4%"),
                   ("P/E FY26", "16.87×"), ("debt/equity", "2.00"),
                   ("to repay debt", "₹125 Cr"), ("GMP", "11.0%")),
            note=(
                "<strong>The condition was written down on the 28th precisely so it could "
                "not be rewritten today, and it is not being rewritten: QIB above 3&times; "
                "by Friday evening with the premium at or above 10% makes it one lot, "
                "anything less and it is skipped.</strong> "
                "Day one has no book, so there is nothing to test it against yet. The one "
                "thing that has moved is that the quote has <em>not</em> moved &mdash; "
                "&#8377;9 for four days running, where SFC and EAAA both bled out over the "
                "same window. Steady is mildly encouraging and is not a book. "
                "<strong>The objections stand and are worth restating.</strong> It is called "
                "fresh and is: &#8377;125 Cr of &#8377;183.06 Cr repays borrowings against "
                "&#8377;302.4 Cr outstanding, and the &#8377;15.77 Cr of capital equipment "
                "is kit already operated under lease. Twenty per cent more revenue produced "
                "six and a half per cent more profit, on a 2.4% net margin with debt-equity "
                "at 2.00. "
                "<strong>Tomorrow decides it.</strong>"
            ),
        ),
        IPO(
            name="SFC Environmental, M.K.Sons Fine Jewels", call="NO — SFC closes today having faded all week",
            tone="bad",
            dates="SFC closes TODAY · M.K.Sons 28–30 Oct",
            band="₹330 · ₹162", size="₹668 Cr · to confirm",
            split="to confirm",
            gmp="3.6% · 9.3%", gmp_pct=9.3,
            expected="~+1.0% and ~+6.7% after the haircut",
            apply_as="Neither.",
            horizon="None.",
            book="no exchange book — Trendlyne 405 for a fourth day",
            flags=(("SFC 9.7 → 6.7 → 5.5 → 3.6% across its own window", "fail"),
                   ("SFC is ~1.0% after the haircut, on its closing day", "fail"),
                   ("M.K.Sons 4.9 → 6.2 → 9.3% — rising, but off a low base", "warn"),
                   ("no subscription book for either", "warn")),
            stats=(("SFC GMP 26 Oct", "9.7%"), ("SFC today", "3.6%"),
                   ("M.K.Sons 27 Oct", "4.9%"), ("M.K.Sons today", "9.3%"),
                   ("EAAA closed at", "~0.14×")),
            note=(
                "<strong>SFC closes today having done the one thing this board has punished "
                "every time.</strong> Its premium fell through its entire subscription window "
                "&mdash; 9.7% to 6.7% to 5.5% to 3.6% &mdash; which after the haircut is "
                "about one per cent. EAAA, the other issue that behaved this way, closed "
                "yesterday at roughly 0.14&times; with institutions at 0.08&times;. "
                "<strong>M.K.Sons is the honest footnote: it is going the other way</strong>, "
                "4.9% to 6.2% to 9.3%, and it closes tomorrow. That is the same shape as BLS "
                "in miniature and it would be dishonest not to say so. It is still refused, "
                "on two grounds: 6.7% after the haircut is thin for a lottery, and there is "
                "no book behind the quote &mdash; which is exactly the gap that made the "
                "Tuesday BLS call a structural one rather than a confident one. With "
                "&#8377;15,000 going into BLS at 34.0% with QIB at 12.04&times;, this does "
                "not compete for the same money."
            ),
        ),
    ]


IPOS_2026_10_29 = _for_oct_29()


# ── 30 October 2026 ─────────────────────────────────────────────────────────
# Sources: dyno IPO board 09:32 (GMP only — Trendlyne 405 for a fifth day),
# IPO Watch GMP board and issue pages (30 Oct), InvestorGain M.K.Sons page
# (7-day GMP history), Kotak Neo / Chola / ScanX / HDFC Sky / Groww
# subscription snapshots for 29 Oct. Every book below is a DAY-END or
# INTRADAY snapshot of a previous session from a public tracker, and the
# trackers disagree with each other; none of them is a final book.
LEAD_OCT_30 = (
    "Friday 30 October, written at 09:45, fifteen minutes into the session. "
    "<strong>Nothing on this page is a final book.</strong> Bombay Coated is in day two of "
    "four and M.K.Sons closes at 17:00 today; every subscription figure below is a "
    "29 October snapshot from a public tracker, the trackers disagree with each other by "
    "as much as 3&times;, and Trendlyne has refused the exchange book for a fifth day. "
    "<strong>Bombay Coated:</strong> the condition written on the 28th &mdash; QIB above "
    "3&times; by Friday evening with the premium at or above 10% &mdash; is provisionally "
    "met on day-one numbers (QIB 6.55&times; on the Kotak Neo 20:15 snapshot, GMP "
    "&#8377;9 = 11.0%), but one tracker shows QIB at only 2.82&times;, which is the wrong "
    "side of the line. The test is tonight&rsquo;s book, as written. "
    "<strong>M.K.Sons:</strong> the one argument for it yesterday was a rising premium. "
    "It peaked at &#8377;15 on the 28th and is &#8377;12&ndash;12.5 today. The refusal stands "
    "and now has nothing against it. "
    "<strong>Held:</strong> breadth 27.37% against a 13.18% mean, OPEN for a fourth "
    "session; entries still BLOCKED by the follow-through gate."
)

FOOTNOTE_OCT_30 = (
    "<strong>The haircut, applied and said.</strong> Expected listing is GMP% minus "
    "2.6 points: Bombay Coated 11.0% &rarr; ~8.4%, M.K.Sons 7.4&ndash;7.7% &rarr; ~4.8&ndash;5.1%. "
    "The three graded listings this month missed their haircut-adjusted figure by "
    "&minus;3, +4.6 and +7.5 points (HD Fire, Tonbo, Jio at the close) &mdash; the spread is "
    "wider than the haircut, so a ~5% expectation is not distinguishable from zero and an "
    "~8% one only barely is. <strong>Two numbers from yesterday&rsquo;s Bombay Coated card "
    "do not reconcile with today&rsquo;s sources:</strong> it printed 16.87&times; FY26 "
    "earnings and debt-equity 2.00 at 30 June; IPO Watch prints basic EPS &#8377;7.64 "
    "(about 10.7&times; at &#8377;82, pre-issue) and debt-equity 2.78 labelled FY2026. "
    "The likeliest reading is post-issue dilution versus pre-issue, and a 30 June versus "
    "31 March balance sheet, but that is not confirmed; neither moves the call. "
    "<strong>BLS Polymers</strong> allots today; whether the one retail lot was drawn is "
    "not known at the time of writing."
)


def _for_oct_30() -> list[IPO]:
    """Bombay Coated against its own pre-set condition; M.K.Sons closes having faded."""
    return [
        IPO(
            name="Bombay Coated and Special Steels",
            call="CONDITIONAL APPLY — one retail lot if tonight's book holds QIB > 3×",
            tone="warn",
            dates="29 Oct–2 Nov · DAY 2 of 4 · allotment 3 Nov · lists 5 Nov",
            band="₹78–82", size="₹183.06 Cr",
            split="100% FRESH ISSUE — but ₹125 Cr of it repays borrowings",
            gmp="₹9", gmp_pct=11.0, expected="~+8.4% after the haircut",
            apply_as="Retail only — 1 lot, 182 sh, ₹14,924. Not sHNI, not bHNI.",
            horizon="Listing-day sell on 5 November.",
            book="DAY-1 SNAPSHOTS, NOT FINAL · 2.20–2.65× · QIB 6.55× (one tracker 2.82×) · "
                 "NII 0.25–0.7× · retail 0.49–1.21×",
            flags=(("GMP ₹9 for a fifth day — steady, not fading", "pass"),
                   ("QIB 6.55× on the 20:15 day-1 snapshot", "pass"),
                   ("but one tracker has QIB 2.82× — under the 3× line", "warn"),
                   ("NII 0.25–0.7× — HNI money is not there", "warn"),
                   ("₹125 Cr of ₹183 Cr REPAYS DEBT", "fail"),
                   ("PAT +6.5% on revenue +20%, net margin 2.4%", "fail"),
                   ("debt-equity 2.00–2.78 depending on source", "fail")),
            stats=(("GMP today", "₹9 · 11.0%"), ("after haircut", "~+8.4%"),
                   ("odds above issue", "about 3 in 4"),
                   ("QIB day 1", "6.55× / 2.82×"), ("retail day 1", "0.49–1.21×"),
                   ("lot", "182 sh · ₹14,924"), ("FY26 PAT", "₹30.54 Cr"),
                   ("to repay debt", "₹125 Cr"), ("lists", "5 Nov")),
            note=(
                "The condition was set on the 28th so it could not be rewritten on the "
                "morning it was tested, and it is not being rewritten now: QIB above 3× by "
                "Friday evening with the premium at or above 10% makes it one retail lot; "
                "anything less and it is skipped. On day-one numbers it is provisionally met "
                "— QIB 6.55× on the Kotak Neo 20:15 snapshot and GMP ₹9, 11.0% — but those "
                "are mid-window figures from a tracker, not the exchange, and another tracker "
                "has QIB at 2.82×. So the decision is tonight's, on tonight's book, and bids "
                "stay open until Monday 2 November. "
                "Odds, said as odds: about 3 in 4 that it lists above ₹82, which is a "
                "judgement from an ~8.4% haircut-adjusted premium and not a measured rate. "
                "The expected gain on one lot is roughly ₹1,250, and the spread around it is "
                "wider than the haircut. "
                "Why retail and not sHNI: NII is barely subscribed, so an sHNI bid of about "
                "₹2.09 L would very likely be allotted in full — about fourteen times the "
                "exposure to a 2.4%-margin, heavily geared steel processor for the same "
                "~8% expectation. That is size this book should not take on a grey-market quote."
            ),
        ),
        IPO(
            name="M.K.Sons Fine Jewels",
            call="NO — closes today, and the premium peaked on the 28th",
            tone="fail",
            dates="28–30 Oct · CLOSES 17:00 TODAY · allotment 2 Nov · lists 4 Nov",
            band="₹153–162", size="₹275.40 Cr",
            split="₹220.32 Cr fresh · ₹55.08 Cr OFS (20%)",
            gmp="₹12–12.5", gmp_pct=7.6, expected="~+5% after the haircut",
            apply_as="None.",
            horizon="None.",
            book="DAY-2 SNAPSHOTS, NOT FINAL · 0.70–1.16× · QIB 0.62–0.99× · "
                 "NII 1.32–2.18× · retail 0.41–0.83×",
            flags=(("GMP ₹7 → 8 → 10 → 15 → 12.5 → 12.5 — peaked and faded", "fail"),
                   ("~5% after the haircut — inside the spread", "fail"),
                   ("QIB under 1× going into the last day", "warn"),
                   ("20% of the issue is promoters selling", "warn"),
                   ("Jewellery sector WEAKENING on our RRG", "warn"),
                   ("FY26 PAT ₹51.8 Cr, +123%; revenue +53%", "pass"),
                   ("~16.1× post-issue earnings", "pass")),
            stats=(("GMP today", "₹12–12.5 · 7.4–7.7%"), ("GMP 28 Oct", "₹15 · 9.3%"),
                   ("after haircut", "~+5%"), ("odds above issue", "about 2 in 3"),
                   ("QIB day 2", "0.62–0.99×"), ("retail day 2", "0.41–0.83×"),
                   ("lot", "91 sh · ₹14,742"), ("P/E post-issue", "16.1×"),
                   ("lists", "4 Nov")),
            note=(
                "Yesterday this was refused with one honest objection against the refusal: "
                "its premium was rising, the BLS shape in miniature. That objection has "
                "gone. InvestorGain's own history runs ₹7, ₹7, ₹8, ₹10, ₹15 on the 28th, "
                "then ₹12.5 and ₹12.5 — a peak and a fade into the closing day, the pattern "
                "SFC, EAAA and Paras all showed on this board this month. "
                "The day-2 book is between 0.70× and 1.16× depending on which tracker and "
                "which hour; every one of them has QIB under 1×. Those are mid-window "
                "numbers and the last day is when institutions usually bid, so the final "
                "book may well look better — but the call cannot wait for it, because the "
                "issue closes at 17:00. "
                "Odds, said as odds: about 2 in 3 that it lists above ₹162, with an "
                "expected gain near 5% that the measured spread cannot tell from zero. "
                "The business is genuinely growing — profit more than doubled in FY26 — and "
                "16× is not dear against listed jewellers at 9.5–27.8×. This is a listing "
                "call, not a verdict on the company."
            ),
        ),
    ]


IPOS_2026_10_30 = _for_oct_30()


# ── 30 October 2026, 10:00 pass ─────────────────────────────────────────────
# Refresh of the 09:45 page above, which is left intact. Sources read 10:00–10:10
# IST: InvestorGain GMP pages (Bombay Coated 09:02, M.K.Sons 09:37) and its live
# subscription table (29 Oct 17:06), IPO Watch (Bombay Coated day 1; M.K.Sons
# day 2 and GMP 09:20), IPOPlatform (Bombay Coated 29 Oct 17:05, with shares
# offered per category), IPOji (M.K.Sons GMP 09:30, book 29 Oct 17:06),
# Chittorgarh (M.K.Sons 29 Oct 17:06), Chola (Bombay Coated, labelled 30 Oct
# 09:48). Chittorgarh's Bombay Coated page 404'd and ipopremium 403'd. The dyno
# board at 10:03 still had no book (Trendlyne 405, a sixth day). No source had
# a figure for today's bidding yet.
LEAD_OCT_30_1000 = (
    "Friday 30 October. <strong>Updated at 10:10 IST</strong>; the 09:45 version said "
    "the Bombay Coated condition was in doubt on QIB, and it is not. "
    "<strong>Nothing on this page is a final book.</strong> Every subscription figure is a "
    "<em>previous-session close</em> (29 Oct, 17:05&ndash;17:06), because no tracker had "
    "printed today&rsquo;s bidding when this was written. Bombay Coated is on day two of "
    "<strong>three</strong>, not four as the 09:45 version said: 29 Oct, 30 Oct and Mon 2 Nov. "
    "M.K.Sons closes at 17:00 today. "
    "<strong>Bombay Coated:</strong> the &ldquo;QIB 2.82&times;&rdquo; that put the QIB leg "
    "in doubt at 09:45 is almost certainly the <em>overall</em> figure. Three trackers that "
    "agree on the day-1 close have overall 2.81&times; and QIB 6.89&times;. QIB is cumulative "
    "and cannot fall, so the QIB-above-3&times; leg of the 28 Oct condition is met. "
    "The condition now turns on GMP alone, and that has almost no headroom. "
    "&#8377;9 is 10.98%, and the 10% line is &#8377;8.20, so a one-rupee slip to &#8377;8 "
    "fails it. The call is unchanged: CONDITIONAL APPLY, one retail lot. "
    "<strong>M.K.Sons:</strong> the call stays NO. A third tracker (IPOji, 09:30) now has GMP "
    "at &#8377;9, under the &#8377;12&ndash;12.5 the other two show. "
    "<strong>New on this version:</strong> allotment odds per category, each against the "
    "capital that category blocks. bHNI is out for both issues on the Rs 5 L deploy cap alone."
)

FOOTNOTE_OCT_30_1000 = (
    "<strong>How the allotment odds are worked.</strong> In an oversubscribed retail or "
    "NII category, every allottee gets the category&rsquo;s minimum application, chosen by "
    "lottery. The odds for one minimum application are therefore no worse than "
    "1 &divide; (subscription multiple). They are better when applicants bid above the "
    "minimum, and no source here prints application counts per category. "
    "An undersubscribed category is filled in full, at whatever size was bid. "
    "Bidding above the minimum in sHNI blocks more capital and does not improve the odds. "
    "All multiples are 29 Oct closes and will rise through today; the odds can only shorten. "
    "<strong>Minimum applications at the cap price:</strong> "
    "Bombay Coated: retail 1 lot &#8377;14,924; sHNI 14 lots &#8377;2,08,936; "
    "bHNI 68 lots &#8377;10,14,832. "
    "M.K.Sons: retail 1 lot &#8377;14,742; sHNI 14 lots &#8377;2,06,388; "
    "bHNI 68 lots &#8377;10,02,456. "
    "Both bHNI minimums are above the &#8377;5,00,000 per-trade deploy cap, so bHNI is "
    "breached before any view on the issue. "
    "Against the &#8377;20,000 flat risk, an sHNI allotment of Bombay Coated uses the whole "
    "budget if it lists about 9.6% below issue (&#8377;20,000 &divide; 2,548 shares = "
    "&#8377;7.85 a share). "
    "<strong>The haircut, applied:</strong> GMP% minus 2.6 points, and the spread around it "
    "is wider than the haircut (&minus;3 to +7.5 points on the last three graded listings). "
    "The 09:45 footnote&rsquo;s P/E and debt-equity reconciliation for Bombay Coated still "
    "stands, unconfirmed. BLS Polymers&rsquo; allotment result was not checked on this pass."
)


def _for_oct_30_1000() -> list[IPO]:
    """The 09:45 cards with the 10:00 book, GMP and per-category allotment odds."""
    bombay, mksons = _for_oct_30()
    bombay = replace(
        bombay,
        call="CONDITIONAL APPLY — one retail lot; QIB leg met, now turns on GMP ≥ ₹8.20 tonight",
        dates="29 Oct–2 Nov · DAY 2 of 3 · allotment 3 Nov · lists 5 Nov",
        gmp="₹9 (InvestorGain 30 Oct 09:02)",
        expected="~+8.4% after the haircut",
        apply_as="Retail only — 1 lot, 182 sh, ₹14,924. Not sHNI. bHNI breaches the ₹5 L cap.",
        book="29 OCT 17:05 CLOSE (day 1), NOT FINAL · 2.81× · QIB 6.89× · "
             "NII 0.76× (sHNI 1.25×, bHNI 0.51×) · retail 1.31× · no day-2 print at 10:10",
        flags=(("QIB 6.89× at the day-1 close on three trackers — the > 3× leg is met", "pass"),
               ("the 09:45 '2.82×' was the overall figure, not QIB", "pass"),
               ("GMP ₹9 = 10.98% — ₹0.80 above the 10% line", "warn"),
               ("NII 0.76× — HNI money is still thin", "warn"),
               ("₹125 Cr of ₹183 Cr REPAYS DEBT", "fail"),
               ("PAT +6.5% on revenue +20%, net margin 2.4%", "fail"),
               ("debt-equity 2.00–2.78 depending on source", "fail")),
        stats=(("GMP 30 Oct 09:02", "₹9 · 10.98%"), ("after haircut", "~+8.4%"),
               ("odds above issue", "about 3 in 4"),
               ("retail odds (₹14,924)", "about 3 in 4 or better"),
               ("sHNI odds (₹2,08,936)", "about 4 in 5 or better"),
               ("bHNI (₹10,14,832)", "breaches ₹5 L cap"),
               ("QIB 29 Oct 17:05", "6.89×"), ("retail 29 Oct 17:05", "1.31×"),
               ("lists", "5 Nov")),
        note=(
            "Updated 10:10 IST. The condition set on the 28th is QIB above 3× by Friday "
            "evening and the premium at or above 10%. At 09:45 the QIB leg was in doubt "
            "because one tracker showed 2.82×. Read again at 10:05, that figure matches the "
            "overall subscription (2.81×), not QIB. IPOPlatform, InvestorGain and IPO Watch "
            "agree on the 29 Oct 17:05–17:06 close: QIB 6.89× on 45.6 lakh shares offered. "
            "Chola, labelled 30 Oct 09:48, prints a lower 6.55×, which looks like an earlier "
            "day-1 snapshot carried forward. QIB bids accumulate, so the QIB leg is met. "
            "The GMP leg is still live and tight. ₹9 has printed for six days (InvestorGain, "
            "last 30 Oct 09:02), and the 10% line on ₹82 is ₹8.20. ₹8 tonight fails it, "
            "₹9 passes it, and the decision is still tonight's. "
            "Allotment odds, each against the capital the category blocks, on the 29 Oct "
            "close. Retail, 1 lot, ₹14,924: about 3 in 4 or better at 1.31× (42,930 "
            "minimum lots on offer). sHNI, 14 lots, ₹2,08,936: about 4 in 5 or better at "
            "1.25× (438 allottees). That is inside the ₹5 L cap but about fourteen times the "
            "retail exposure, and a listing about 9.6% under issue would use the whole "
            "₹20,000 risk. bHNI, 68 lots, ₹10,14,832: breaches the ₹5 L deploy cap "
            "outright, and at 0.51× it would be allotted in full. "
            "These odds can only shorten as today's and Monday's bids arrive. "
            "Odds of listing above ₹82 are unchanged at about 3 in 4, as a judgement and "
            "not a measured rate. The expected gain on one retail lot is about ₹1,250."
        ),
    )
    mksons = replace(
        mksons,
        gmp="₹9–12.5 (30 Oct 09:20–09:37)",
        gmp_pct=7.7,
        expected="~+3–5% after the haircut",
        apply_as="None. bHNI would breach the ₹5 L cap in any case.",
        book="29 OCT 17:06 CLOSE (day 2), NOT FINAL · 1.18× · QIB 0.99× · "
             "NII 2.20× (sHNI 1.56×, bHNI 2.52×) · retail 0.85× · no day-3 print at 10:10",
        flags=(("GMP ₹9 / ₹12 / ₹12.5 on three trackers this morning", "fail"),
               ("~3–5% after the haircut — inside the spread", "fail"),
               ("QIB 0.99× at the day-2 close, going into the last day", "warn"),
               ("20% of the issue is promoters selling", "warn"),
               ("Jewellery sector WEAKENING on our RRG", "warn"),
               ("FY26 PAT ₹51.8 Cr, +123%; revenue +53%", "pass"),
               ("~16.1× post-issue earnings", "pass")),
        stats=(("GMP 30 Oct", "₹12.5 IG 09:37 · ₹12 IPOW 09:20 · ₹9 IPOji 09:30"),
               ("GMP peak", "₹16 · IG 28 Oct 21:02"),
               ("after haircut", "~+3–5%"), ("odds above issue", "about 2 in 3"),
               ("retail odds (₹14,742)", "about 1 in 1 at 0.85×"),
               ("sHNI odds (₹2,06,388)", "about 2 in 3 or better"),
               ("bHNI (₹10,02,456)", "breaches ₹5 L cap"),
               ("QIB 29 Oct 17:06", "0.99×"), ("lists", "4 Nov")),
        note=(
            "Updated 10:10 IST. The call is unchanged and still NO, and nothing read at 10:00 "
            "argues the other way. The day-2 book now agrees across IPOji, IPO Watch and "
            "Chittorgarh at the 29 Oct 17:06 close. It is 1.18× overall, QIB 0.99×, NII "
            "2.20× (bHNI 2.52×, sHNI 1.56×) and retail 0.85×, which replaces the 0.70–1.16× "
            "range at 09:45. It is still not final: day-3 bids run to 17:00 and no tracker "
            "had printed them at 10:10. "
            "GMP this morning is ₹12.5 on InvestorGain (09:37), ₹12 on IPO Watch (09:20) "
            "and ₹9 on IPOji (09:30), which is 5.6–7.7%, or roughly 3–5% after the "
            "haircut. InvestorGain's intraday history peaks at ₹16 on the 28th (21:02), not "
            "₹15 as written at 09:45. The shape is the same either way: a peak, then a fade. "
            "Allotment odds, each against the capital the category blocks, for the record. "
            "Retail, 1 lot, ₹14,742: about 1 in 1 while retail is under 1×. sHNI, 14 "
            "lots, ₹2,06,388: about 2 in 3 or better at 1.56× (667 allottees). bHNI, 68 "
            "lots, ₹10,02,456: about 2 in 5 at 2.52×, but it breaches the ₹5 L deploy cap "
            "outright. Easy allotment is not a reason to apply when the expected gain cannot "
            "be told from zero. "
            "Odds of listing above ₹162: about 2 in 3."
        ),
    )
    return [bombay, mksons]


IPOS_2026_10_30_1000 = _for_oct_30_1000()


# ── Addenda ─────────────────────────────────────────────────────────────────
# Blocks appended to a day's page *after* it was first published: corrections,
# and pre-set conditions read at their deadline. They live here rather than in
# the published HTML because mirror.py regenerates every page in
# stocks/reports/ from this module — a correction hand-edited into the
# published file is reverted the next time the mirror runs, silently. That
# happened on 30 October: the BLS correction below was published at 15:10 and
# gone by 16:20. Anything meant to survive belongs in this file.

ADDENDUM_OCT_29_BLS = (
    '<section class="plate" style="margin-top:26px">'
    '<p class="eyebrow">Correction &middot; added 30 October</p>'
    '<p style="margin:0"><strong>The retail odds on this page are wrong.</strong> '
    '&ldquo;Retail 8.78&times; &mdash; about one lot in nine&rdquo; was an intraday day-two '
    'snapshot published as a book. Day two closed at retail 29.85&times;; the issue closed on '
    '29 October at <strong>overall ~241&times;, QIB 200.25&times;, NII ~558&times;, '
    'retail ~122&ndash;128&times;</strong>. Real retail odds were about <strong>1 in 125</strong>, '
    'not 1 in 9 &mdash; overstated roughly fourteenfold. The apply call stands; the odds '
    'statement does not. Full note on '
    '<a href="2026-10-30_ipo_review.html">the 30 October page</a>.</p>'
    '</section>'
)

ADDENDUM_OCT_30 = (
    '<section class="plate" style="margin-top:26px">'
    '<p class="eyebrow">Correction &middot; 30 October</p>'
    '<h3 style="margin:0 0 8px;font-size:18px;font-weight:800">BLS Polymers &mdash; the retail '
    'odds on the 29 October page were wrong by about fourteen times</h3>'
    '<p style="margin:0 0 10px">Yesterday&rsquo;s page said <em>&ldquo;retail 8.78&times; &mdash; '
    'about one lot in nine&rdquo;</em>. That 8.78&times; was an <strong>intraday snapshot taken '
    'during day two</strong>, published as though it were a book. It was not. Day two <em>closed</em> '
    'at retail 29.85&times;, QIB 12.20&times;, NII 78.81&times;, overall 35.3&times;. The issue then '
    'closed on 29 October at <strong>overall ~241&times;, QIB 200.25&times;, NII ~558&times;, '
    'retail ~122&ndash;128&times;</strong> &mdash; institutions and the NII book did almost all of '
    'it on the final day.</p>'
    '<dl class="stats">'
    '<div><dt>published odds</dt><dd>1 in 9</dd></div>'
    '<div><dt>actual retail book</dt><dd>~125&times;</dd></div>'
    '<div><dt>actual odds</dt><dd>about 1 in 125</dd></div>'
    '<div><dt>overstated by</dt><dd>~14&times;</dd></div>'
    '<div><dt>GMP when written</dt><dd>&#8377;50 &middot; 33%</dd></div>'
    '<div><dt>GMP today</dt><dd>&#8377;68&ndash;74 &middot; 45&ndash;49%</dd></div>'
    '<div><dt>lists</dt><dd>3 Nov</dd></div></dl>'
    '<p style="margin:10px 0 0"><strong>The call is not what was wrong.</strong> One retail lot at '
    '&#8377;15,000 into a 45% premium is still the right side of this. What was wrong is the number '
    'this page exists to state honestly: the chance of getting any of it. <strong>The rule that '
    'follows:</strong> a subscription figure is only usable with the hour it was read, a mid-window '
    'figure is never the basis of an odds statement, and the last day is when institutions bid '
    '&mdash; so any book quoted before the close is a floor, not a measurement.</p>'
    '</section>'
    '<section class="plate" style="margin-top:26px">'
    '<p class="eyebrow">Condition resolved &middot; 30 October, 17:05</p>'
    '<h3 style="margin:0 0 8px;font-size:18px;font-weight:800">Bombay Coated &mdash; the condition '
    'fails on the GMP leg. <span style="color:var(--red)">Skip.</span></h3>'
    '<p style="margin:0 0 10px">The condition written on 28 October was <em>QIB above 3&times; by '
    'Friday <strong>and</strong> GMP at or above 10%</em>. Read at the close, the two legs have gone '
    'opposite ways from where they stood this morning.</p>'
    '<dl class="stats">'
    '<div><dt>QIB leg</dt><dd>6.89&times; &mdash; met</dd></div>'
    '<div><dt>GMP leg</dt><dd>&#8377;7 &middot; 8.5% &mdash; failed</dd></div>'
    '<div><dt>GMP this morning</dt><dd>&#8377;9 &middot; 11.0%</dd></div>'
    '<div><dt>GMP 15:25</dt><dd>&#8377;8.5 &middot; 10.4%</dd></div>'
    '<div><dt>GMP 17:05</dt><dd>&#8377;7 &middot; 8.5%</dd></div>'
    '<div><dt>after haircut</dt><dd>~5.9%</dd></div>'
    '<div><dt>book at 17:05</dt><dd>3.81&times; &middot; NII 1.65&times; &middot; retail 2.95&times;</dd></div>'
    '<div><dt>bids close</dt><dd>Mon 2 Nov 17:00</dd></div></dl>'
    '<p style="margin:10px 0 0">This morning the QIB leg looked like the blocker, at 2.82&times; on one '
    'tracker against 6.55&times; on another. It was never the blocker: the institutional book was always '
    'above 3&times; and the two trackers now agree at 6.89&times;. The leg that failed is the one that had '
    'been flat at &#8377;9 since 26 October and came off today &mdash; &#8377;9 this morning, &#8377;8.5 '
    'at 15:25, &#8377;7 at the close, both trackers agreeing on the last figure. <strong>That is the '
    'fade-into-the-close shape that M.K.Sons, SFC, EAAA and Paras all showed on this board this '
    'month</strong>, and the condition was written in advance precisely so that this reading, not a fresh '
    'opinion, would make the call.</p>'
    '<p style="margin:10px 0 0"><strong>Bids are open until 17:00 on Monday 2 November</strong>, so the '
    'issue is not closed to us; the condition is. It said Friday, it has been read on Friday, and it says '
    'skip. Nothing has been applied for. Re-opening this on Monday would mean writing a new condition '
    'after seeing the answer to the old one, which is the one thing a pre-set condition exists to '
    'prevent.</p>'
    '</section>'
)


LEAD_NOV_02 = (
    "Monday 2 November, written at 09:25 IST, before bidding opens for the day. "
    "<strong>Bombay Coated closes at 17:00 today and the pre-set condition has already "
    "failed, so the call is SKIP.</strong> The condition written on 28 October was QIB "
    "above 3&times; by Friday <em>and</em> GMP at or above 10%. The QIB leg was met and is "
    "not in doubt: 6.89&times; at the 30 October close. The GMP leg failed on Friday at "
    "&#8377;7, 8.5%, read on two trackers at 17:05, and it has not recovered past the line "
    "since &mdash; &#8377;8 this morning is 9.76%, and the 10% line on a &#8377;82 cap is "
    "&#8377;8.20. "
    "<strong>No subscription figure on this page is a final book.</strong> The multiples "
    "below are the 30 October day-2 close; bidding runs again from 10:00 to 17:00 today and "
    "day-3 bidding had not opened when this was written. "
    "<strong>M.K.Sons allots today</strong> and lists 4 November; the NO stands and its "
    "premium has since collapsed from &#8377;12.5 to &#8377;5. "
    "<strong>BLS Polymers lists tomorrow</strong> at a grey-market premium of about 45%, "
    "and its allotment result has still not been checked on any pass. "
    "Expected listing is the GMP percentage less 2.6 points, the overstatement "
    "<code>backtest_gmp</code> measured over 295 listings (r&nbsp;=&nbsp;0.87). "
    "<strong>Applied:</strong> nothing on Bombay Coated and nothing on M.K.Sons. "
    "Whether a BLS application was placed is his own record and is not in this service."
)

FOOTNOTE_NOV_02 = (
    "<strong>Why the condition is not being rewritten.</strong> Bidding opens at 10:00 and "
    "runs to 17:00, so the issue is open and the condition is not. It was set on 28 "
    "October, read at Friday&rsquo;s close, and it said skip. Re-opening it today, after "
    "seeing the answer, would be writing a new condition to get a different one &mdash; "
    "which is the single thing a pre-set condition exists to prevent. If it is to be "
    "re-opened, that is his call made knowingly, not a drift in the paperwork. "
    "<strong>The trackers still disagree, and by more than the decision needs.</strong> At "
    "the 30 October close IPOji reads 3.98&times; overall with QIB 6.89&times;, NII "
    "1.89&times; and retail 3.17&times;; Kotak Neo, stamped 20:15 the same evening, reads "
    "3.74&times; with QIB 6.56&times;, NII 1.75&times; and retail 2.95&times;. Neither "
    "changes the GMP leg, which is the one that failed. "
    "<strong>The haircut, applied:</strong> GMP% minus 2.6 points, and the spread around it "
    "is wider than the haircut &mdash; &minus;3 to +7.5 points on the last three graded "
    "listings. A 9.76% premium is therefore about 7.2% expected, inside the spread. "
    "<strong>A date to hold on to:</strong> the lesson taken from BLS Polymers on 30 October "
    "is that a subscription figure is only usable with the hour it was read, and a book "
    "quoted before the close is a floor, not a measurement. Every multiple on this page "
    "carries its timestamp for that reason."
)


def _for_nov_02() -> list[IPO]:
    """Bombay Coated’s last day, M.K.Sons’ allotment day, BLS’ listing eve."""
    bombay = IPO(
        name="Bombay Coated and Special Steels",
        call="SKIP — the condition failed on GMP; nothing applied for",
        tone="fail",
        dates="29 Oct–2 Nov · DAY 3 of 3, closes 17:00 today · allotment 3 Nov · lists 5 Nov",
        band="₹78–82", size="~₹183 Cr", split="100% fresh issue",
        gmp="₹8 (IPOji, 2 Nov 06:45)",
        gmp_pct=9.8,
        expected="~+7.2% after the haircut",
        apply_as="None. Retail would have been 1 lot, 182 sh, ₹14,924; bHNI breaches the ₹5 L cap at ₹10,14,832.",
        horizon="Not held. Had it been applied for, the horizon was sell on listing day, 5 Nov.",
        book="30 OCT 17:00 CLOSE (day 2), NOT FINAL · 3.98× · QIB 6.89× · "
             "NII 1.89× · retail 3.17× (IPOji) · Kotak Neo 20:15 reads 3.74× / "
             "6.56× / 1.75× / 2.95× · day-3 bidding not yet open at 09:25",
        flags=(("QIB 6.89× — the > 3× leg was met", "pass"),
               ("GMP ₹7 = 8.5% at Friday 17:05 — the ≥ 10% leg FAILED", "fail"),
               ("₹8 today = 9.76%, still under the ₹8.20 line", "fail"),
               ("~7.2% after the haircut, inside the −3 to +7.5 pt spread", "fail"),
               ("₹125 Cr of ₹183 Cr repays debt", "fail"),
               ("PAT +6.5% on revenue +20%, net margin 2.4%", "fail"),
               ("trackers disagree: 3.98× vs 3.74× on the same close", "warn")),
        stats=(("GMP 2 Nov 06:45", "₹8 · 9.76%"),
               ("GMP Fri 30 Oct 17:05", "₹7 · 8.5%"),
               ("the 10% line on ₹82", "₹8.20"),
               ("after haircut", "~+7.2%"),
               ("odds above issue", "about 2 in 3"),
               ("retail odds at 3.17×", "about 1 in 3"),
               ("QIB 30 Oct 17:00", "6.89×"),
               ("condition set 28 Oct", "QIB > 3× AND GMP ≥ 10%"),
               ("lists", "5 Nov")),
        note=(
            "The condition is the whole decision, so it is worth stating plainly. On 28 "
            "October the test was written as: QIB above 3 times by Friday, and GMP at or "
            "above 10 percent. Read at Friday's 17:05 close, QIB was 6.89 times on both "
            "trackers that print a category split, so that leg passed and is not arguable. "
            "GMP was 7 rupees, which on an 82 rupee cap is 8.5 percent, and both trackers "
            "agreed on it. The 10 percent line is 8.20 rupees. The leg failed. "
            "The premium has moved since without clearing the line: 9 rupees through most "
            "of last week, 8.5 at 15:25 on Friday, 7 at 17:05, and 8 this morning at 06:45 "
            "on IPOji, which is 9.76 percent. InvestorGain still displays 9 rupees, but the "
            "page carries a last-updated stamp of 29 October 23:40, so that figure is three "
            "days stale and is not used here. After the 2.6 point haircut, 9.76 percent is "
            "about 7.2 percent expected, which sits inside the spread the haircut itself "
            "carries, so the premium is not distinguishable from a flat listing. "
            "The book is day two and not final. Bidding opens at 10:00 and runs to 17:00 "
            "today, so no day-3 figure exists yet. At the 30 October close IPOji has 3.98 times "
            "overall, QIB 6.89, NII 1.89, retail 3.17. Kotak Neo, stamped 20:15 the same "
            "evening, has 3.74 overall, QIB 6.56, NII 1.75, retail 2.95. Retail at about 3 "
            "times means roughly one application in three gets a lot, which is better odds "
            "than the issue deserves on its merits. "
            "On the merits nothing has improved. 125 crore of the 183 crore raised repays "
            "debt rather than building anything. Profit grew 6.5 percent on revenue up 20 "
            "percent, a net margin of 2.4 percent, and debt to equity reads between 2.00 "
            "and 2.78 depending on the source. The call is SKIP and nothing has been "
            "applied for."
        ),
    )
    mksons = IPO(
        name="M.K.Sons Fine Jewels",
        call="NO — stands; allotment is today, the premium has collapsed",
        tone="fail",
        dates="28–30 Oct · CLOSED · allotment today 2 Nov · lists 4 Nov",
        band="₹154–162", size="to confirm", split="80% fresh / 20% OFS",
        gmp="₹5 (IPO Watch, 2 Nov)",
        gmp_pct=3.1,
        expected="~+0.5% after the haircut — indistinguishable from flat",
        apply_as="None.",
        horizon="Not held.",
        book="FINAL · about 1.06–1.18× depending on tracker · QIB under 1× "
             "on every day-2 and day-3 snapshot read",
        flags=(("GMP ₹12.5 on Friday morning, ₹5 today — a 60% fade", "fail"),
               ("~0.5% after the haircut", "fail"),
               ("QIB never cleared 1×", "fail"),
               ("20% of the issue is promoters selling", "warn"),
               ("jewellery sector WEAKENING on our RRG", "warn"),
               ("FY26 PAT ₹51.8 Cr, +123%; revenue +53%", "pass")),
        stats=(("GMP 2 Nov", "₹5 · 3.1%"),
               ("GMP 30 Oct 09:37", "₹12.5 · 7.7%"),
               ("GMP peak 28 Oct 21:02", "₹16"),
               ("after haircut", "~+0.5%"),
               ("final book", "~1.06–1.18×"),
               ("allotment", "today, 2 Nov"),
               ("lists", "4 Nov")),
        note=(
            "The call was NO on every pass and it is now paid for rather than argued. The "
            "premium peaked at 16 rupees on 28 October, was 12.5 on InvestorGain on Friday "
            "morning, and is 5 rupees today on IPO Watch. On a 162 rupee cap that is 3.1 "
            "percent, or about half a percent after the haircut, which cannot be told from "
            "a flat listing. The final book came in around 1.06 to 1.18 times depending on "
            "which tracker is read, with QIB never clearing 1 time on any snapshot we saw. "
            "An issue that institutions declined and that the grey market has marked down 60 "
            "percent in two sessions is the shape the NO was written for. Allotment is "
            "today and it lists on 4 November; there is nothing for us in either event."
        ),
    )
    bls = IPO(
        name="BLS Polymers",
        call="APPLY was the call — LISTS TOMORROW, 3 Nov; the allotment result is still unchecked",
        tone="warn",
        dates="27–29 Oct · CLOSED · allotment 30 Oct · LISTS 3 NOV",
        band="₹142–150", size="₹255 Cr", split="100% FRESH ISSUE — 1.70 Cr shares, no OFS",
        gmp="₹68–70 (IPO Watch / GMP IPO Watch, 2 Nov)",
        gmp_pct=45.3,
        expected="~+43% after the haircut",
        apply_as="Retail was the call, 1 lot. Whether an application was placed is his own record.",
        horizon="If allotted: the call was sell on listing day. That decision lands tomorrow.",
        book="FINAL 29 Oct · about 241× overall · QIB 200.25× · NII ~558× · "
             "retail ~122–128× (two trackers agree at 237.78–241.22× overall)",
        flags=(("GMP ~45% and firm into the listing", "pass"),
               ("100% fresh issue, no promoter selling", "pass"),
               ("final retail 122–128× — about 1 lot in 125", "warn"),
               ("allotment result NOT CHECKED on any pass since 30 Oct", "fail")),
        stats=(("GMP 2 Nov", "₹68–70 · ~45%"),
               ("after haircut", "~+43%"),
               ("final overall", "~241×"),
               ("final QIB", "200.25×"),
               ("final retail", "~122–128×"),
               ("real retail odds", "about 1 in 125"),
               ("lists", "3 Nov")),
        note=(
            "This card exists because of the correction made on 30 October, and because a "
            "decision lands tomorrow. The 29 October page said retail was 8.78 times and "
            "called it about one lot in nine. That was an intraday day-2 snapshot published "
            "as though it were a book. The real final figures, read on 30 October, are about "
            "241 times overall, QIB 200.25, NII about 558 and retail about 122 to 128 times "
            "— so the true retail odds were about one in 125, not one in nine, and the page "
            "overstated them by roughly fourteen times. That correction is published on the "
            "29 and 30 October pages and is repeated here rather than left behind. "
            "What matters now is forward-looking. The premium is 68 to 70 rupees on a 150 "
            "rupee cap, about 45 percent, and it has held there since allotment, which is "
            "the firmest mark on the board by a wide margin. The call was APPLY for one "
            "retail lot and the horizon was sell on listing day. The allotment result was "
            "flagged as unchecked in the 30 October footnote and is still unchecked: this "
            "service cannot see his demat or his application. If a lot was allotted, the "
            "sell-at-open decision is tomorrow morning and it should not be met cold."
        ),
    )
    return [bombay, mksons, bls]


IPOS_2026_11_02 = _for_nov_02()


LEAD_NOV_03 = (
    "Tuesday 3 November, written between 09:35 and 09:50 IST, <strong>before either of "
    "today&rsquo;s listings has printed a price</strong> &mdash; special pre-open runs to "
    "about 10:00, so every expected-listing figure below is a grey-market mark, not a "
    "result. <strong>No mainboard IPO is open, and none opens this week</strong>: the only "
    "new issue of 2&ndash;6 November is an SME (Vedant Poly Fabs), which this board "
    "excludes. Four mainboard events instead. "
    "<strong>BLS Polymers lists today</strong> at GMP &#8377;63&ndash;70 on a &#8377;150 cap "
    "(42&ndash;46.7%); the allotment result has still not been checked on any pass. "
    "<strong>SFC Environmental also lists today</strong> &mdash; the 2 November page left it "
    "off, and it should not have &mdash; at &#8377;15, 4.5%, falling; the NO stands. "
    "<strong>Bombay Coated allots today</strong> and lists 5 November; the book closed at "
    "about 61&ndash;64&times;, and the call was SKIP. <strong>M.K.Sons lists "
    "tomorrow</strong> at &#8377;5&ndash;7, 3&ndash;4%; the NO stands. "
    "Expected listing is the GMP percentage less 2.6 points, the overstatement "
    "<code>backtest_gmp</code> measured over 295 listings (r&nbsp;=&nbsp;0.87), and it has "
    "been applied on every card. <strong>Applied by this service:</strong> nothing. Whether "
    "a BLS or Bombay Coated application was placed is his own record and is not in this "
    "service."
)

FOOTNOTE_NOV_03 = (
    "<strong>Which subscription figures are final.</strong> Bombay Coated&rsquo;s bidding "
    "closed at 17:00 on 2 November, so the figures on its card are end-of-bidding, not "
    "intraday &mdash; but the two trackers that print them still disagree: IPOji, stamped "
    "02-11 17:00, reads 63.89&times; overall, QIB 37.32&times;, NII 166.44&times;, retail "
    "35.46&times;; ipoguru reads 60.77&times;, QIB 35.5&times;, NII 158.32&times;, retail "
    "33.73&times;. The exchange&rsquo;s consolidated figure, which counts bids not yet "
    "reconciled at 17:00, has not been read on this pass, so neither is called "
    "&ldquo;final&rdquo; here. IPOji&rsquo;s own day series also prints QIB 6.89&times; on "
    "both day 1 and day 2, which cannot both be right, so its history is treated as "
    "suspect. BLS Polymers&rsquo; ~241&times; is the 29 October close, and both trackers "
    "agree on it to within 1.5%. "
    "<strong>The haircut, applied, and its limits:</strong> GMP% minus 2.6 points. The "
    "spread around it is wider than the haircut &mdash; &minus;3 to +7.5 points on the last "
    "three graded listings &mdash; so on the three small premiums today (Bombay Coated, "
    "SFC, M.K.Sons) the expected figure is not distinguishable from a flat listing. On BLS "
    "it is: ~39&ndash;44% expected after the haircut, with even the bottom of the spread "
    "well above zero. "
    "<strong>Grading:</strong> BLS and SFC are graded at their listing close tonight; the "
    "M.K.Sons and Bombay Coated grades follow on 4 and 5 November."
)


def _for_nov_03() -> list[IPO]:
    """BLS and SFC list, Bombay Coated allots, M.K.Sons lists tomorrow; nothing opens."""
    bls = IPO(
        name="BLS Polymers",
        call="APPLY was the call — LISTS TODAY; if allotted, sell on listing day as planned",
        tone="pass",
        dates="27–29 Oct · CLOSED · allotted 30 Oct · LISTS TODAY 3 Nov (BSE, NSE)",
        band="₹142–150", size="₹255 Cr", split="100% fresh issue, no OFS",
        gmp="₹70 (InvestorGain 3 Nov 08:37; IPO Watch) · ₹63 (IPOji 2 Nov 20:15)",
        gmp_pct=46.7,
        expected="~+39% to +44% after the haircut",
        apply_as="Retail, 1 lot, was the call. sHNI and bHNI were never worth it at ~558× NII.",
        horizon="Listing day — today. Sell at or near the open if a lot was allotted; this was the plan, not a new one.",
        book="FINAL 29 Oct close · ~241× overall · QIB 200.25× · NII ~558× · retail ~122–128× "
             "(two trackers, 237.78–241.22× overall)",
        flags=(("GMP ₹63–70 = 42–46.7%, firmest on the board", "pass"),
               ("rose into the listing: ₹66 → ₹70 since 2 Nov noon (InvestorGain)", "pass"),
               ("100% fresh issue, no promoter selling", "pass"),
               ("retail ~125× — about 1 lot in 125", "warn"),
               ("allotment result STILL NOT CHECKED on any pass", "fail"),
               ("trackers differ by ₹7 on the same evening", "warn")),
        stats=(("GMP 3 Nov 08:37", "₹70 · 46.7%"),
               ("GMP 2 Nov 20:15 (IPOji)", "₹63 · 42.0%"),
               ("after haircut", "~+39% to +44%"),
               ("odds of listing above ₹150", "better than 9 in 10"),
               ("retail odds", "about 1 in 125"),
               ("final overall", "~241×"),
               ("lists", "today, 3 Nov")),
        note=(
            "This is the card where a decision lands this morning, so the honest part comes "
            "first: whether a lot was allotted is still unknown to this service. It has been "
            "flagged as unchecked since 30 October and nobody has checked it on any pass "
            "since. At about 1 in 125 retail odds, the likeliest answer is that nothing was "
            "allotted. "
            "If something was, the plan written in advance was to sell on listing day. "
            "Nothing since argues for changing it. The grey market has firmed rather than "
            "faded. InvestorGain reads 70 rupees at 08:37 this morning, up from 66 at "
            "midday yesterday. IPO Watch also reads 70, and IPOji's last print is 63 rupees "
            "at 20:15 last night. On a 150 rupee cap that is 42 to 46.7 percent, or about "
            "39 to 44 percent after the 2.6 point haircut. Even the bottom of the measured "
            "spread is far above zero, so the odds of listing above issue are better than "
            "nine in ten. "
            "This page was written before special pre-open finished, so no listing price "
            "is known here. Tonight's grade will record where it actually listed and closed."
        ),
    )
    sfc = IPO(
        name="SFC Environmental Technologies",
        call="NO — stands; lists today on a fading premium",
        tone="fail",
        dates="27–29 Oct · CLOSED · LISTS TODAY 3 Nov",
        band="₹330 (upper)", size="₹668 Cr", split="to confirm",
        gmp="₹15 (IPO Watch, 3 Nov, trend marked down)",
        gmp_pct=4.5,
        expected="~+2% after the haircut — indistinguishable from flat",
        apply_as="None.",
        horizon="Not held.",
        book="Final book not re-read on this pass; the NO was made on the premium, not the book",
        flags=(("GMP ₹15 = 4.5%, marked falling", "fail"),
               ("~2% after the haircut, inside the −3 to +7.5 pt spread", "fail"),
               ("faded all through its bidding window", "fail"),
               ("missing from the 2 Nov page though it lists today", "warn")),
        stats=(("GMP 3 Nov (IPO Watch)", "₹15 · 4.5%"),
               ("GMP 29 Oct (our page)", "3.6%"),
               ("after haircut", "~+2%"),
               ("odds of listing above ₹330", "roughly a coin toss, a little better"),
               ("lists", "today, 3 Nov")),
        note=(
            "SFC was NO on every pass from 26 to 29 October. Its premium faded through the "
            "whole bidding window and the call was made on that fade. It is here because "
            "it lists today, and yesterday's page should have carried it and did not. "
            "IPO Watch reads 15 rupees this morning, with its trend marked down. On a 330 "
            "rupee cap that is 4.5 percent, or about 2 percent after the haircut, and that "
            "sits inside the spread the haircut carries. It is a listing that could go "
            "either way, and there is nothing in it for us. The final book was not re-read "
            "on this pass and is not quoted, so that no figure appears here without an hour "
            "next to it."
        ),
    )
    bombay = IPO(
        name="Bombay Coated and Special Steels",
        call="SKIP was the call — allotment today; nothing applied for by this service",
        tone="fail",
        dates="29 Oct–2 Nov · CLOSED · allotment TODAY 3 Nov · refunds 4 Nov · lists 5 Nov",
        band="₹78–82", size="~₹183 Cr", split="100% fresh issue",
        gmp="₹7 (IPOji 3 Nov 06:45) · ₹9 (IPO Watch, undated)",
        gmp_pct=8.5,
        expected="~+5.9% to +8.4% after the haircut",
        apply_as="None. Retail would have been 1 lot, 182 sh, ₹14,924; sHNI 14 lots ₹2,08,936; bHNI breaches the ₹5 L cap at ₹10,14,832.",
        horizon="Not held. Had it been applied for, sell on listing day, 5 Nov.",
        book="END OF BIDDING 2 Nov 17:00, exchange consolidation not read · 63.89× · QIB 37.32× · "
             "NII 166.44× · retail 35.46× (IPOji) · ipoguru 60.77× / 35.5× / 158.32× / 33.73×",
        flags=(("pre-set condition failed on GMP on 30 Oct — not rewritten", "fail"),
               ("GMP ₹7 = 8.5% at 06:45, down from ₹8 yesterday morning", "fail"),
               ("~5.9–8.4% after the haircut, inside the spread", "fail"),
               ("QIB 37× on the last day — institutions did come", "pass"),
               ("retail ~34–35× — about 1 lot in 30–35", "warn"),
               ("₹125 Cr of ₹183 Cr repays debt", "fail")),
        stats=(("GMP 3 Nov 06:45 (IPOji)", "₹7 · 8.5%"),
               ("GMP IPO Watch (no hour)", "₹9 · 10.98%"),
               ("after haircut", "~+5.9% to +8.4%"),
               ("odds of listing above ₹82", "about 2 in 3"),
               ("retail odds", "about 1 in 30–35"),
               ("QIB, end of bidding", "35.5–37.3×"),
               ("allotment", "today"),
               ("lists", "5 Nov")),
        note=(
            "The decision was made on 30 October, when the pre-set condition failed on its "
            "GMP leg. It was not reopened, so this card only records what happened next. "
            "The book filled hard on the last day. At the 17:00 close IPOji has 63.89 times "
            "overall, QIB 37.32, NII 166.44 and retail 35.46, and ipoguru has 60.77, 35.5, "
            "158.32 and 33.73. Those are end-of-bidding prints, not the exchange's "
            "consolidated figure, so neither is called final here. "
            "A retail book of about 34 times means roughly one application in 30 to 35 "
            "would have got a lot. "
            "The premium did not follow the book. IPOji went from 8 rupees yesterday "
            "morning to 7 by 10:45 and is still 7 this morning, which is 8.5 percent. IPO "
            "Watch shows 9 rupees with no hour on it. After the haircut that is about 6 to "
            "8 percent expected, inside the spread, so it may list somewhat above issue. "
            "Yesterday's midday pass flagged that GMP briefly read 9 rupees and asked "
            "whether to override the SKIP. If an application was placed on that basis, it "
            "is his record, not this service's, and the allotment is today on KFin."
        ),
    )
    mksons = IPO(
        name="M.K.Sons Fine Jewels",
        call="NO — stands; lists tomorrow, 4 Nov",
        tone="fail",
        dates="28–30 Oct · CLOSED · allotted 2 Nov · LISTS 4 NOV",
        band="₹154–162", size="₹275.40 Cr", split="80% fresh / 20% OFS",
        gmp="₹5 (IPOji 2 Nov 22:00) · ₹7 (IPO Watch, undated)",
        gmp_pct=3.1,
        expected="~+0.5% to +1.7% after the haircut — flat",
        apply_as="None.",
        horizon="Not held.",
        book="FINAL · about 1.06–1.18× depending on tracker · QIB under 1× on every snapshot read",
        flags=(("GMP ₹5–7 = 3.1–4.3%, from a ₹16 peak", "fail"),
               ("~0.5–1.7% after the haircut", "fail"),
               ("QIB never cleared 1×", "fail"),
               ("jewellery sector WEAKENING, breadth 14.3%", "warn")),
        stats=(("GMP 2 Nov 22:00 (IPOji)", "₹5 · 3.1%"),
               ("GMP IPO Watch (no hour)", "₹7 · 4.3%"),
               ("GMP peak 28 Oct", "₹16"),
               ("after haircut", "~+0.5% to +1.7%"),
               ("odds of listing above ₹162", "about a coin toss"),
               ("lists", "4 Nov")),
        note=(
            "Nothing has changed the NO since yesterday. IPOji's last print is 5 rupees at "
            "22:00, and IPO Watch shows 7 with no hour. On a 162 rupee cap that is 3.1 to "
            "4.3 percent, or about half a percent to 1.7 percent after the haircut, which "
            "is a flat listing within the spread. Institutions never took their quota on "
            "any snapshot we read. Today's report puts jewellery at WEAKENING on the RRG, "
            "with 14.3 percent of its names above their 20-day average. It lists tomorrow, "
            "and the grade goes on tomorrow's page."
        ),
    )
    return [bls, sfc, bombay, mksons]


IPOS_2026_11_03 = _for_nov_03()


# ── 4 November 2026 ─────────────────────────────────────────────────────────
# Written 01:30–02:10 IST, hours before the open, on the previous evening's
# marks. Nothing opens; the whole board is listings and one allotment. The
# page's real work today is the two grades the 3 November footnote promised,
# and they are the worst pair of grades this board has produced: BLS and SFC
# BOTH listed far above the haircut, one of them after we had said NO.

LEAD_NOV_04 = (
    "Wednesday 4 November, written at <strong>01:30 IST</strong> &mdash; hours before the "
    "open, on Tuesday evening&rsquo;s grey-market marks. Every forward figure here is a "
    "mark, not a result, and the overnight board can move before 09:15. "
    "<strong>No mainboard IPO is open, and none opens this week</strong>; the only new "
    "issues of 2&ndash;6 November are SMEs, which this board excludes. "
    "<strong>M.K.Sons lists today</strong> at &#8377;5&ndash;7 on a &#8377;162 cap "
    "(3.1&ndash;4.3%); the NO stands, with a caveat the next paragraph is about. "
    "<strong>Bombay Coated allotted yesterday</strong>, credits today and "
    "<strong>lists 5 November</strong> at &#8377;8&ndash;9 (9.8&ndash;11.0%); the call was "
    "SKIP. The other two cards are <strong>grades</strong>, not calls. "
    "<strong>Applied by this service:</strong> nothing. Whether an application was placed "
    "in his own name is his record and is not in this service."
)

FOOTNOTE_NOV_04 = (
    "<strong>The haircut failed twice yesterday, and in the direction it is not supposed "
    "to fail.</strong> The rule is GMP% minus 2.6 points, the overstatement "
    "<code>backtest_gmp</code> measured over 295 listings (r&nbsp;=&nbsp;0.87). On 3 "
    "November both listings came in <em>above</em> their raw GMP, so subtracting made the "
    "estimate worse, not better. BLS Polymers: GMP 46.7%, expected +39 to +44% after the "
    "haircut, <strong>listed +65.33%</strong> &mdash; the estimate was short by 21 to 26 "
    "points. SFC Environmental: GMP 4.5%, expected about +1.9%, <strong>listed "
    "+7.61%</strong> and traded to +29.1% intraday &mdash; short by 5.7 points at the open "
    "and by 27 at the high. Two listings is not a sample and this does not retire the "
    "haircut; the measured spread around it was already &minus;3 to +7.5 points, and "
    "+21 is outside even that. What it does mean is that <strong>today&rsquo;s small "
    "premiums cannot be read as &lsquo;flat listing&rsquo; with any confidence</strong>. "
    "M.K.Sons at 3&ndash;4% and Bombay Coated at 10&ndash;11% are being estimated by a rule "
    "that was just wrong by more than either number. "
    "<strong>Subscription figures.</strong> Bombay Coated&rsquo;s trackers still do not "
    "agree, and the spread has widened rather than settled: 63.89&times;, 32.68&times; and "
    "3.78&times; are all in print for the same closed book. The 63.89&times; figure appears "
    "on more than one page and matches IPOji&rsquo;s 2 November 17:00 stamp, so it is the "
    "one carried on the card &mdash; but a 17&times; disagreement between trackers is "
    "itself the finding, and no exchange consolidated figure has been read on this pass. "
    "M.K.Sons closed at about 5.09&times;, which is the only figure any tracker prints. "
    "<strong>Grading:</strong> BLS and SFC are graded below at their 3 November listing. "
    "M.K.Sons is graded on tomorrow&rsquo;s page, Bombay Coated on 5 November&rsquo;s."
)


def _for_nov_04() -> list[IPO]:
    """M.K.Sons lists; Bombay Coated allots and lists tomorrow; BLS and SFC graded."""
    mksons = IPO(
        name="M.K.Sons Fine Jewels",
        call="NO was the call — LISTS TODAY; the NO stands, but held with less confidence than yesterday",
        tone="fail",
        dates="28–30 Oct · CLOSED · allotted 2 Nov · credited 3 Nov · LISTS TODAY 4 Nov (BSE, NSE)",
        band="₹153–162", size="₹275.40 Cr", split="fresh issue",
        gmp="₹5 (IPOji, latest) · ₹5.5 (2 Nov) · ₹7 (IPO Watch, no hour) · ₹10.25 earlier in the week",
        gmp_pct=4.3,
        expected="~+0.5% to +1.7% after the haircut — but see the footnote; the haircut was short by 21 points yesterday",
        apply_as="Nobody. Retail was never worth a lot at 5.09×, and sHNI/bHNI never had a case.",
        horizon="Listing day — today. Nothing to do; this service applied for none of it.",
        book="FINAL 30 Oct close · ~5.09× overall · the weakest book of the four issues this board has carried",
        flags=(("GMP decayed through the week: ₹10.25 → ₹7 → ₹5.5 → ₹5", "fail"),
               ("5.09× overall — institutions never took their quota on any snapshot read", "fail"),
               ("jewellery sat at WEAKENING on the RRG with 14.3% of names above their 20MA", "fail"),
               ("a decaying GMP is a different signal from a small one, and this is the decaying kind", "fail")),
        note=(
            "The NO stands on its own evidence: a book that never cleared institutional "
            "demand, a premium that halved across four days, and a sector the report put "
            "at WEAKENING. None of that changed overnight. What changed is the confidence "
            "attached to the <em>expected listing</em> figure beside it. Yesterday both "
            "listings beat their GMP outright, so a 3 to 4 percent premium on a 162 rupee "
            "cap should not be read as a guaranteed flat open. It is still a NO — but it "
            "is a NO on the book and the sector, not on the arithmetic, and that "
            "distinction was not drawn clearly enough on yesterday&rsquo;s page."
        ),
    )
    bombay = IPO(
        name="Bombay Coated & Special Steels",
        call="SKIP was the call — ALLOTTED, credits today, lists tomorrow",
        tone="warn",
        dates="29 Oct–2 Nov · CLOSED · allotted 3 Nov · credit/refund 4 Nov · lists 5 Nov (BSE, NSE)",
        band="₹78–82", size="₹183.05 Cr", split="fresh issue · lot 182 shares",
        gmp="₹8.5 (IPOji 3 Nov 21:37) · ₹8 (IPO Watch) · ₹9 (ipopremium)",
        gmp_pct=11.0,
        expected="~+7.2% to +8.4% after the haircut — and the haircut is the thing the footnote distrusts today",
        apply_as="Nobody — it was a SKIP, and bidding is closed. There is no action available on this card.",
        horizon="Lists 5 November. The grade goes on that day's page.",
        book="CLOSED 2 Nov 17:00 · trackers disagree 17-fold: 63.89× / 32.68× (QIB 16.43×, NII 82.31×, retail 20.91×) / 3.78×",
        flags=(("GMP held overnight at ₹8–9 rather than decaying — unlike M.K.Sons", "pass"),
               ("63.89× against 3.78× for the same closed book is a tracker failure, not a range", "fail"),
               ("no exchange consolidated figure read on this pass", "warn"),
               ("SKIP was called on the book, and bidding closed before the call could change", "warn")),
        note=(
            "Nothing here is actionable and the card exists to carry the number forward to "
            "tomorrow&rsquo;s grade. Two things are worth writing down. The premium held "
            "overnight at 8 to 9 rupees instead of decaying, which is the opposite of what "
            "M.K.Sons did and is the more encouraging of the two shapes. And the "
            "subscription figures are not merely imprecise &mdash; 63.89 times and 3.78 "
            "times cannot both describe the same closed book, so one tracker is simply "
            "wrong and we do not know which. That is worth more caution than a disagreement "
            "at the second decimal place."
        ),
    )
    bls = IPO(
        name="BLS Polymers — GRADE",
        call="APPLY was the call — RIGHT, and by a wider margin than we estimated",
        tone="pass",
        dates="27–29 Oct · listed 3 Nov at ₹248 (NSE) and ₹244.10 (BSE) against a ₹150 issue",
        band="₹142–150", size="₹255 Cr", split="100% fresh issue, no OFS",
        gmp="₹63–70 going in (42–46.7%)",
        gmp_pct=46.7,
        expected="we said +39% to +44% · it listed at +65.33%",
        apply_as="Retail, 1 lot, was the call, and it was the right one.",
        horizon="Closed. Sell-on-listing was the stated plan; this service held none of it.",
        book="FINAL 29 Oct · ~241.22× overall · QIB 200.25× · NII ~558× · retail ~122–128×",
        stats=(("call", "APPLY — correct"),
               ("expected after haircut", "+39% to +44%"),
               ("listed (NSE)", "₹248 · +65.33%"),
               ("listed (BSE)", "₹244.10 · +62.73%"),
               ("intraday high", "₹258.60–259 · about +72%"),
               ("estimate error", "short by 21 to 26 points")),
        flags=(("the call was right — this is the board's best outcome to date", "pass"),
               ("the haircut was wrong by 21–26 points, in the understating direction", "fail"),
               ("one tracker reports a fade to ₹236.30 intraday, still about +57.5% on issue", "warn")),
        note=(
            "Graded as promised on yesterday&rsquo;s page. The call was right and the "
            "sizing advice &mdash; retail one lot, never sHNI or bHNI at 558 times on the "
            "NII book &mdash; was right too. The honest part of this grade is the second "
            "line: <strong>the number we published was 21 to 26 points short of what "
            "happened</strong>. A 46.7 percent GMP became a 65.33 percent listing, and our "
            "rule subtracted 2.6 points from it on the way. Being wrong in the direction "
            "that costs nothing is still being wrong, and if the haircut is going to be "
            "quoted to the tenth of a point it has to be answerable for a miss this size. "
            "The closing price for 3 November has not been read from the exchange on this "
            "pass; only one source gives an intraday level and it is unconfirmed."
        ),
    )
    sfc = IPO(
        name="SFC Environmental Technologies — GRADE",
        call="NO was the call — WRONG. It listed +7.61% and traded to +29.1%.",
        tone="fail",
        dates="27–29 Oct · listed 3 Nov at ₹355.10 (NSE) and ₹354.05 (BSE) against a ₹330 issue",
        band="₹313–330", size="₹667.53 Cr", split="fresh issue with OFS",
        gmp="₹15–15.50 going in (4.5–4.7%)",
        gmp_pct=4.7,
        expected="we said about +1.9% and called it indistinguishable from flat · it listed at +7.61%",
        apply_as="We said nobody. On the outcome, retail would have made money.",
        horizon="Closed. Nothing was applied for.",
        book="FINAL 29 Oct · 9.47× overall · strong QIB and NII demand",
        stats=(("call", "NO — wrong"),
               ("expected after haircut", "about +1.9%"),
               ("listed (NSE)", "₹355.10 · +7.61%"),
               ("listed (BSE)", "₹354.05 · +7.29%"),
               ("intraday high", "₹426.10 · +29.12%"),
               ("estimate error", "short by 5.7 points at the open, 27 at the high")),
        flags=(("the call was wrong — a NO on an issue that opened +7.6% and ran +29%", "fail"),
               ("it was also left off the 2 November page entirely, which is its own failure", "fail"),
               ("the 9.47× book was read as weak; it was not weak enough to justify a NO", "fail"),
               ("GMP was 'falling' on our read and the listing beat it anyway", "warn")),
        note=(
            "This is the grade that matters and it is a bad one. We called NO on a 4.5 "
            "percent premium, described it as falling, and said the expected listing was "
            "not distinguishable from flat. It opened 7.61 percent up and touched 29.12 "
            "percent intraday. Three separate things went wrong and they should be named "
            "separately. The issue was <strong>omitted from the 2 November page</strong> "
            "and only restored on the 3rd. Its 9.47 times book was treated as weak demand "
            "when it carried strong QIB and NII participation. And the GMP, which we read "
            "as decaying, understated the open rather than overstating it &mdash; the same "
            "failure as BLS on the same day, which makes two out of two. A rule that is "
            "zero for two on the only day it was tested in public is not a rule to quote "
            "confidently on today&rsquo;s cards, and the footnote says so."
        ),
    )
    return [mksons, bombay, bls, sfc]


IPOS_2026_11_04 = _for_nov_04()


LEAD_NOV_09 = (
    "Monday 9 November, written at <strong>11:55 IST</strong>, mid-session &mdash; and "
    "written late, which is part of the record: <strong>no review was written for 5, 6 or "
    "8 November</strong>, and the two gradings the 4 November page promised &mdash; "
    "M.K.Sons and Bombay Coated &mdash; were owed on 5 November and are delivered here "
    "instead. <strong>The mainboard pipeline is empty.</strong> Nothing is open for "
    "subscription today, nothing has an announced window for 10&ndash;13 November (the "
    "10th is a holiday), and no mainboard issue lists in that span. Five independent live "
    "pages agree, including <strong>Zerodha&rsquo;s own bidding screen, which simply says "
    "&lsquo;No live IPOs available&rsquo;</strong> &mdash; a broker&rsquo;s live book "
    "being the strongest single evidence that there is nothing to apply for. "
    "<strong>Applied by this service:</strong> nothing, and nothing was available to "
    "apply for. The four cards below are <strong>grades</strong>, not calls."
)

FOOTNOTE_NOV_09 = (
    "<strong>The haircut has now been short four listings out of five, and that is no "
    "longer two listings and a shrug.</strong> The rule subtracts 2.6 points from GMP%, "
    "the overstatement <code>backtest_gmp</code> measured across 295 listings "
    "(r&nbsp;=&nbsp;0.87). Against the five mainboard debuts of 2&ndash;5 November it "
    "under-called four and nailed one: BLS Polymers short by 21&ndash;26 points, SFC "
    "Environmental short by 5.7, <strong>Bombay Coated short by 3.8</strong> (GMP 9.8% "
    "&rarr; expected ~7.2%, <strong>listed +10.98%</strong>), <strong>M.K.Sons short by "
    "1.4</strong> (GMP 6.8% &rarr; expected ~4.2%, <strong>listed +5.56%</strong>), and "
    "EAAA exact (GMP 3.2% &rarr; expected ~0.6%, listed +0.63%). Four misses in one "
    "direction across a single fortnight is a regime the calibration does not describe. "
    "It does not retire a 295-listing measurement on five prints &mdash; but any premium "
    "quoted on this board for the next issue should be read as a <em>floor</em> rather "
    "than a ceiling, and <code>backtest_gmp</code> is owed a re-run before the next call. "
    "<strong>The listing gain is not the trade.</strong> M.K.Sons listed +5.56% and now "
    "trades at &#8377;158.08, <strong>2.42% BELOW its &#8377;162 issue price</strong>: the "
    "entire debut pop is gone and then some. SFC went the other way, +7.61% on debut and "
    "+25.20% now. Same fortnight, same board, opposite outcomes after day one &mdash; "
    "which is the whole argument for the horizon field carrying a condition rather than a "
    "date. <strong>GMP publishers still do not agree.</strong> niftytrader and "
    "investorgain print different final premiums on all five names, and on BLS (&#8377;44 "
    "vs &#8377;69) and EAAA (&#8377;11 vs &#8377;54) the gap is large enough to change the "
    "call. Direction agreed in all five cases; the level is soft and should be quoted as a "
    "range. <strong>Freshness, stated plainly:</strong> ipoji, chittorgarh, Zerodha and "
    "niftytrader carry <em>no</em> last-updated stamp; only investorgain stamps per row, "
    "newest 9 Nov 08:02, and every mainboard row there is last-stamped 5 Nov. The NSE "
    "upcoming-issues page timed out at 60s and BSE was not reached, so a band announced in "
    "the last few hours would not necessarily show here. This is what the aggregators and a "
    "live broker book say now, not an exchange confirmation."
)


def _for_nov_09() -> list[IPO]:
    """An empty board, two large names stuck at TBA, and four debuts graded."""
    milestone = IPO(
        name="Milestone Gears",
        call="WATCH — cannot be called; no band, no dates, no GMP",
        tone="warn",
        dates="open TBA · close TBA · allotment TBA · listing TBA · status Upcoming (BSE, NSE)",
        band="To be announced", size="~₹1,100 Cr (page says ‘approx’)", split="not published",
        gmp="none — the page states explicitly that no GMP quote is currently available",
        gmp_pct=0.0,
        expected="not estimable; there is no price to take a premium against",
        apply_as="Nobody yet. Nothing can be sized without a band and a lot.",
        horizon="n/a until dates exist",
        book="not open",
        flags=(("~₹1,100 Cr is a large mainboard issue, not a quiet one", "warn"),
               ("third consecutive session showing Current with TBA-TBA", "warn"),
               ("no GMP quote at all — not a weak premium, an absent one", "warn"),
               ("the page carries no last-updated stamp, so ‘TBA’ is of unknown age", "warn")),
        note=(
            "Carried here only so the board does not report an empty pipeline as an empty "
            "<em>future</em>. The daily report's generated section says ‘No mainboard IPO "
            "is open or upcoming’, and for this name that is wrong in the second half: it "
            "is upcoming, it is large, and it has simply not priced. Worth noting that "
            "<code>show_ipos</code> has been broken for three sessions — ‘the page answered "
            "but carries no Current Mainboard IPO table at all’ — so the service cannot "
            "see this name either way, and an empty parse renders identically to an empty "
            "board. That is the reason this review is hand-read from live pages."
        ),
    )
    mahanadi = IPO(
        name="Mahanadi Coalfields",
        call="WATCH — cannot be called; no band, no dates, no GMP",
        tone="warn",
        dates="open TBA · close TBA · allotment TBA · listing TBA · status Upcoming (BSE, NSE)",
        band="To be announced",
        size="66,18,36,300 shares at ₹2 face value — no rupee size published, because there is no band",
        split="not published · 35% retail portion",
        gmp="none — no recorded quote",
        gmp_pct=0.0,
        expected="not estimable",
        apply_as="Nobody yet.",
        horizon="n/a until dates exist",
        book="not open",
        flags=(("66.18 crore shares — a very large offer by share count", "warn"),
               ("a Coal India subsidiary: state divestment pricing, not market pricing", "warn"),
               ("35% retail portion is published while the band is not", "warn"),
               ("third consecutive session at TBA-TBA", "warn")),
        note=(
            "The share count is published and the price is not, so the issue size cannot "
            "be stated in rupees and no allotment arithmetic is possible — the odds "
            "calculation this board normally does needs a lot size, and there isn't one. "
            "The 35% retail portion is the one structural fact available and it is worth "
            "remembering when the band lands, because it is generous relative to a "
            "standard book."
        ),
    )
    bombay = IPO(
        name="Bombay Coated & Special Steels",
        call="SKIP was the call — GRADED: the call was WRONG, it listed +10.98%",
        tone="fail",
        dates="closed 2 Nov · allotted 3 Nov · LISTED 5 Nov (BSE, NSE) — graded four days late",
        band="₹82 cap", size="₹82 issue price", split="see the 2–4 Nov cards",
        gmp="₹8 final (investorgain) · ₹8–9 range quoted on the 4 Nov card",
        gmp_pct=9.8,
        expected="was ~+7.2% after the haircut — ACTUAL +10.98% on NSE (₹91.00), +12.22% on BSE (₹92.02)",
        apply_as="Retail one lot would have paid. The SKIP cost the gain.",
        horizon="Debut gain has HELD: ₹90.07 now, +9.84% on issue, four sessions later.",
        book="63.89× overall — the figure carried on the 4 Nov card, against trackers printing 32.68× and 3.78×",
        flags=(("the SKIP was wrong and the premium was right", "fail"),
               ("haircut short by 3.8 points — the third miss in the same direction", "fail"),
               ("two different debut prints, ₹91 NSE and ₹92.02 BSE, both correct", "warn"),
               ("the gain held four sessions rather than fading", "pass")),
        note=(
            "This grading was due on 5 November and the 4 November footnote said so in "
            "terms. It is being written on the 9th because no review was written on the "
            "5th, 6th or 8th. The call itself: SKIP against a 9.8% premium on a 63.89× "
            "book, and it listed +10.98% and has held +9.84%. There is no reading of that "
            "which makes the SKIP right, and the honest lesson is that a premium near 10% "
            "on a heavily subscribed small issue was being discounted too hard — the same "
            "error the footnote is now measuring four times over."
        ),
    )
    mksons = IPO(
        name="M.K.Sons Fine Jewels",
        call="NO was the call — GRADED: right on the trade, wrong on the debut",
        tone="pass",
        dates="closed 30 Oct · allotted 2 Nov · LISTED 4 Nov (BSE, NSE) — graded five days late",
        band="₹153–162", size="₹275.40 Cr", split="fresh issue",
        gmp="₹11 final (investorgain) · ₹12.5 (niftytrader) — publishers disagree",
        gmp_pct=6.8,
        expected="was ~+4.2% after the haircut — ACTUAL +5.56% (₹171.00)",
        apply_as="Nobody. That stands.",
        horizon="VINDICATED: ₹158.08 now — 2.42% BELOW the ₹162 issue price. The debut pop is fully gone.",
        book="~5.09× overall — the weakest book of the fortnight",
        flags=(("now trades BELOW issue — the NO was right where it counted", "pass"),
               ("but it did list +5.56%, so a listing-day flip would have paid", "warn"),
               ("GMP decayed ₹10.25 → ₹7 → ₹5.5 → ₹5 before closing at ₹11 on another tracker", "warn"),
               ("5.09× — institutions never took their quota on any snapshot", "pass")),
        note=(
            "The most useful card on this page, because the call and the debut disagree "
            "and the call still won. A decaying premium on a 5.09× book said the demand "
            "was not real; it listed +5.56% anyway, and then gave the whole thing back "
            "and more within three sessions. A grade awarded on listing day would have "
            "recorded this as a miss. The horizon field is what decided it, not the call "
            "field — which is the argument for grading on the position rather than the "
            "print."
        ),
    )
    return [milestone, mahanadi, bombay, mksons]


IPOS_2026_11_09 = _for_nov_09()


LEAD_NOV_10 = (
    "Tuesday 10 November, written at <strong>04:45 IST</strong>, before the open that "
    "will not come: <strong>the exchanges are shut today for Diwali Balipratipada</strong> "
    "and trading resumes Wednesday 11 November at 09:15. A closed session is not a reason "
    "to skip this page &mdash; a holiday is exactly when the next open gets decided "
    "&mdash; and this one earns its place twice over. <strong>The pipeline grew.</strong> "
    "Two mainboard names appear on the board that were not on the 9 November page: "
    "<strong>Avaada Electro at ~&#8377;7,600 Cr</strong>, which is seven times the size of "
    "anything else queued, and Crystal Crop Protection. Both are TBA-TBA, as are Milestone "
    "Gears and Mahanadi Coalfields for a fourth consecutive session. <strong>And the 9 "
    "November Bombay Coated card was wrong.</strong> Its horizon field said the debut gain "
    "had held at &#8377;90.07; &#8377;90.07 was the <em>6 November</em> close, two sessions "
    "stale when it was written. The stock has since fallen about 5% on each of the two "
    "sessions after it and closed 9 November at <strong>&#8377;81.30, below its &#8377;82 "
    "issue price</strong>. That is corrected in its card below. <strong>Nothing is open for "
    "subscription, nothing has an announced window for 11&ndash;21 November, and nothing "
    "lists in that span.</strong> Applied by this service: nothing, and nothing was "
    "available to apply for."
)

FOOTNOTE_NOV_10 = (
    "<strong>The whole fortnight, re-scored on the position rather than the print.</strong> "
    "Five mainboard debuts closed 9 November at: EAAA &#8377;1,695.50 (<strong>+1.83%</strong> "
    "on its &#8377;1,665 issue), BLS Polymers &#8377;237.45 (<strong>+58.3%</strong> on "
    "&#8377;150), SFC Environmental &#8377;409.30 (<strong>+24.0%</strong> on &#8377;330), "
    "M.K.Sons &#8377;154.56 (<strong>&minus;4.59%</strong> on &#8377;162) and Bombay Coated "
    "&#8377;81.30 (<strong>&minus;0.85%</strong> on &#8377;82). Every figure is the 9 "
    "November close, read from four independent quote pages that agree to the paisa; the "
    "lone figure here that is not is Crystal Crop&rsquo;s presence on the board, which one "
    "aggregator carries and three do not. <strong>So the lesson of the 9 November footnote "
    "survives on the print and inverts on the position.</strong> On the listing print the "
    "2.6-point haircut was short four times out of five and that stands unchanged &mdash; "
    "the premium was a floor, not a ceiling. On where the money actually is four to seven "
    "sessions later, <strong>two of the five are under water</strong>, and they are the two "
    "the haircut was blamed for under-calling. Bombay Coated listed +10.98% and is now "
    "&minus;0.85%; M.K.Sons listed +5.56% and is now &minus;4.59%. The 9 November page said "
    "of the Bombay Coated SKIP that &lsquo;there is no reading of that which makes the SKIP "
    "right&rsquo;. There is one, and it took three sessions to arrive: <strong>the position "
    "is below issue</strong>. <strong>The correction is the finding, not the embarrassment."
    "</strong> The card was wrong because a price was quoted as &lsquo;now&rsquo; when it "
    "was two sessions old, and the two sessions it missed were a Muhurat session and a "
    "holiday-shortened week &mdash; precisely the stretch where a quote page goes stale "
    "without looking stale. <strong>Any price written on this board from here carries the "
    "date it is a close for.</strong> <code>backtest_gmp</code> is still owed a re-run, and "
    "it should now be re-run against the five-session mark as well as the debut print, "
    "because those two numbers have disagreed in sign on 40% of this fortnight&rsquo;s "
    "board. <strong><code>show_ipos</code> is broken for a fourth session</strong> &mdash; "
    "&lsquo;the page answered but carries no Current Mainboard IPO table at all&rsquo; "
    "&mdash; so an empty parse and an empty board still render identically and this page is "
    "still hand-read from live sources."
)


def _for_nov_10() -> list[IPO]:
    """A holiday, a pipeline that grew by two large names, and a grade corrected."""
    avaada = IPO(
        name="Avaada Electro",
        call="WATCH — new to this board; no band, no dates, no GMP",
        tone="warn",
        dates="open TBA · close TBA · allotment TBA · listing TBA · UDRHP filed 25 Aug 2026 · SEBI approval 15 Apr 2026, valid 18 months",
        band="To be announced",
        size="~₹7,600 Cr — ₹1,600 Cr fresh + ₹6,000 Cr OFS by promoter Avaada Ventures",
        split="21% fresh / 79% OFS",
        gmp="none — no quote exists, there is no price to quote against",
        gmp_pct=0.0,
        expected="not estimable; no band",
        apply_as="Nobody yet. Nothing can be sized without a band and a lot.",
        horizon="n/a until dates exist",
        book="not open",
        flags=(("NEW — not on the 9 November board", "warn"),
               ("~₹7,600 Cr: seven times the next-largest name queued", "warn"),
               ("79% OFS — most of the money leaves rather than enters", "fail"),
               ("aggregators quote ₹9,000–10,000 Cr against the ₹7,600 Cr filed", "warn")),
        stats=(("FY26 revenue", "₹5,303.52 Cr"), ("FY26 EBITDA", "₹1,258.86 Cr"),
               ("FY26 PAT", "₹888.74 Cr"), ("EBITDA margin", "23.7%"),
               ("net margin", "16.8%"), ("BRLM", "ICICI Securities")),
        note=(
            "The one genuinely new fact on the board today, and the largest name in the "
            "pipeline by a factor of seven. Solar cell and module manufacturing. The "
            "structure is the thing to read before the band lands: <strong>₹6,000 Cr of "
            "₹7,600 Cr is an offer for sale by the promoter</strong>, so only ₹1,600 Cr "
            "reaches the company, and ₹1,200 Cr of that is earmarked to repay SBI "
            "borrowings raised for the plants. On the published intent, roughly ₹400 Cr "
            "of a ₹7,600 Cr issue is new money for the business. That is the opposite of "
            "the SRIT structure this board called out on 26 September, where no OFS meant "
            "every rupee went into the company and could not be dressed up. FY26 numbers "
            "are genuinely strong — ₹5,304 Cr revenue, 23.7% EBITDA margin, ₹889 Cr PAT — "
            "and none of that is in question. The question the band will answer is what "
            "multiple is being asked for a business whose promoter is selling four rupees "
            "for every one it raises. <strong>No call is possible and none is made.</strong> "
            "Carried here so the first time this name needs a decision is not the first "
            "time it has been looked at."
        ),
    )
    crystal = IPO(
        name="Crystal Crop Protection",
        call="WATCH — one source only; treat as unconfirmed",
        tone="warn",
        dates="open TBA · close TBA · allotment TBA · listing TBA · carried as Current on one aggregator",
        band="To be announced",
        size="₹600 Cr fresh + 70 lakh shares OFS — the OFS has no rupee value without a band",
        split="not fully published",
        gmp="none",
        gmp_pct=0.0,
        expected="not estimable",
        apply_as="Nobody yet.",
        horizon="n/a until dates exist",
        book="not open",
        flags=(("NEW — not on the 9 November board", "warn"),
               ("carried by ONE aggregator; three others do not list it", "fail"),
               ("an agrochemical issue has been attempted before and withdrawn", "warn"),
               ("no band, so the OFS share count cannot be priced", "warn")),
        note=(
            "Agrochemicals. Listed as a current mainboard issue by a single aggregator and "
            "absent from the other three read this morning, one of which states flatly that "
            "there are no upcoming mainboard IPOs at all. <strong>One source is not a "
            "board.</strong> It is recorded here because a name that appears and then "
            "vanishes is itself worth having written down, and because this company filed "
            "for roughly ₹1,000 Cr in 2018 and never came to market — a second attempt "
            "would be the story, if it is one. Nothing here is firm enough to act on or "
            "even to research properly; the next session either confirms it on a second "
            "source or it comes off the board."
        ),
    )
    milestone = IPO(
        name="Milestone Gears",
        call="WATCH — fourth session; no band, no dates, no GMP",
        tone="warn",
        dates="open TBA · close TBA · allotment TBA · listing TBA · status Upcoming (BSE, NSE)",
        band="To be announced", size="~₹1,100 Cr (page says ‘approx’)", split="not published",
        gmp="none — no quote available",
        gmp_pct=0.0,
        expected="not estimable; there is no price to take a premium against",
        apply_as="Nobody yet.",
        horizon="n/a until dates exist",
        book="not open",
        flags=(("fourth consecutive session showing Current with TBA-TBA", "warn"),
               ("no longer the largest name queued — Avaada Electro is 7x it", "warn"),
               ("no GMP quote at all — not a weak premium, an absent one", "warn"),
               ("the page carries no last-updated stamp, so ‘TBA’ is of unknown age", "warn")),
        note=(
            "Unchanged from the 9 November card in every particular, which after four "
            "sessions is itself the observation: a ~₹1,100 Cr mainboard issue sitting at "
            "TBA-TBA for four sessions is either close to pricing or stalled, and the page "
            "cannot tell us which because it carries no timestamp. <strong>The one thing "
            "that did change is relative:</strong> it was the large name on this board "
            "yesterday and today it is the second-largest by a wide margin."
        ),
    )
    mahanadi = IPO(
        name="Mahanadi Coalfields",
        call="WATCH — fourth session; no band, no dates, no GMP",
        tone="warn",
        dates="open TBA · close TBA · allotment TBA · listing TBA · status Upcoming (BSE, NSE)",
        band="To be announced",
        size="66,18,36,300 shares at ₹2 face value — no rupee size published, because there is no band",
        split="not published · 35% retail portion",
        gmp="none — no recorded quote",
        gmp_pct=0.0,
        expected="not estimable",
        apply_as="Nobody yet.",
        horizon="n/a until dates exist",
        book="not open",
        flags=(("fourth consecutive session at TBA-TBA", "warn"),
               ("66.18 crore shares — a very large offer by share count", "warn"),
               ("a Coal India subsidiary: state divestment pricing, not market pricing", "warn"),
               ("35% retail portion is published while the band is not", "warn")),
        note=(
            "Unchanged. The share count is published and the price is not, so the issue "
            "size cannot be stated in rupees and no allotment arithmetic is possible — the "
            "odds calculation this board normally does needs a lot size, and there isn't "
            "one. The 35% retail portion remains the single structural fact available and "
            "is generous relative to a standard book; it is the number to re-read the day "
            "a band lands, because a generous retail slice on a state divestment priced to "
            "clear is the one combination on this board that has historically been worth "
            "applying into."
        ),
    )
    bombay = IPO(
        name="Bombay Coated & Special Steels",
        call="SKIP — REGRADED: the call was right after all; it is now BELOW issue",
        tone="pass",
        dates="closed 2 Nov · allotted 3 Nov · LISTED 5 Nov · re-graded 10 Nov on the 9 Nov close",
        band="₹82 cap", size="₹82 issue price · ₹183.06 Cr · lot 182", split="see the 2–4 Nov cards",
        gmp="₹8 final (investorgain, stamped 5 Nov 09:37 and now stale)",
        gmp_pct=9.8,
        expected="was ~+7.2% after the haircut — listed +10.98% NSE (₹91.00) / +12.22% BSE (₹92.02)",
        apply_as="Nobody. A listing-day flip would have paid +10.98%; anyone who held is down.",
        horizon="CORRECTED: ₹81.30 at the 9 Nov close — 0.85% BELOW the ₹82 issue. The pop is gone.",
        book="63.89× overall — the figure carried on the 4 Nov card, against trackers printing 32.68× and 3.78×",
        flags=(("the 9 Nov card said ‘held at ₹90.07’ — that was the 6 Nov close, 2 sessions stale", "fail"),
               ("90.07 (6 Nov) → 85.57 (8 Nov Muhurat) → 81.30 (9 Nov): about −5% on each", "fail"),
               ("9 Nov range was 81.30–81.30 — it opened at the floor and never left it", "fail"),
               ("four independent quote pages agree on ₹81.30 / −4.99%", "pass")),
        stats=(("9 Nov close (NSE)", "₹81.30"), ("9 Nov close (BSE)", "₹81.13"),
               ("vs ₹82 issue", "−0.85%"), ("from the ₹91.00 debut", "−10.7%"),
               ("9 Nov volume", "1,98,115"), ("market cap", "₹511 Cr")),
        note=(
            "<strong>This card replaces yesterday's, which was wrong, and the way it was "
            "wrong is the lesson.</strong> The 9 November page graded the SKIP as a clear "
            "miss and wrote in its horizon field that the debut gain &lsquo;has HELD: "
            "₹90.07 now, +9.84% on issue, four sessions later&rsquo;. ₹90.07 was not now. "
            "It was the 6 November close, and between it and the moment that sentence was "
            "written sat the 8 November Muhurat session (₹85.57) — so the number was two "
            "sessions old and read as current. By that evening the stock closed ₹81.30, a "
            "third consecutive fall of about five percent, with a 9 November range of "
            "₹81.30 to ₹81.30: it opened at the floor and did not trade off it. "
            "<strong>So the SKIP is right where it counts.</strong> Anyone who flipped on "
            "listing day made +10.98%; anyone who held the position is now down on a ₹82 "
            "issue. That is the identical shape to M.K.Sons, and it is now the second of "
            "the fortnight's five debuts to give the whole pop back. The honest statement "
            "of the record: <strong>the haircut under-called the print and the call "
            "out-lived the print</strong>, and yesterday's page conflated the two because "
            "it was reading a stale quote."
        ),
    )
    mksons = IPO(
        name="M.K.Sons Fine Jewels",
        call="NO — stands, and the gap has widened",
        tone="pass",
        dates="closed 30 Oct · allotted 2 Nov · LISTED 4 Nov · re-read 10 Nov on the 9 Nov close",
        band="₹153–162", size="₹275.40 Cr · lot 91", split="fresh issue",
        gmp="₹11 final (investorgain) · ₹12.5 (niftytrader) — publishers disagreed",
        gmp_pct=6.8,
        expected="was ~+4.2% after the haircut — listed +5.56% (₹171.00)",
        apply_as="Nobody. That stands.",
        horizon="₹154.56 at the 9 Nov close — 4.59% BELOW the ₹162 issue, wider than the 2.42% quoted yesterday.",
        book="~5.09× overall — the weakest book of the fortnight",
        flags=(("below issue and still falling: −2.42% yesterday, −4.59% at the 9 Nov close", "pass"),
               ("the listing-day +5.56% is fully gone and then some", "pass"),
               ("5.09× — institutions never took their quota on any snapshot", "pass"),
               ("a listing-day flip would still have paid; the position did not", "warn")),
        stats=(("9 Nov close", "₹154.56"), ("9 Nov change", "−2.13%"),
               ("vs ₹162 issue", "−4.59%"), ("from the ₹171.00 debut", "−9.6%"),
               ("9 Nov range", "₹152.65–₹158.68"), ("book", "5.09×")),
        note=(
            "Carried forward with one number changed and it moved the right way. The "
            "9 November card put it at ₹158.08 and −2.42%; the 9 November <em>close</em> "
            "was ₹154.56 and −4.59%, so the figure on that card was also mid-session rather "
            "than a close. <strong>The reasoning has not changed and did not need to:</strong> "
            "a premium decaying ₹10.25 → ₹7 → ₹5.5 → ₹5 on a 5.09× book said the demand was "
            "not real, and five sessions after listing the price agrees. This is the card "
            "that makes the case for grading on the position: awarded on listing day it was "
            "a miss, and it has been right every session since."
        ),
    )
    return [avaada, crystal, milestone, mahanadi, bombay, mksons]


IPOS_2026_11_10 = _for_nov_10()


LEAD_NOV_11 = (
    "Wednesday 11 November, written at about <strong>10:00 IST</strong>, forty-five minutes "
    "into the first session after the Diwali Balipratipada holiday. <strong>Nothing is open "
    "for subscription, nothing has an announced window, and nothing lists today.</strong> "
    "Every mainboard row on investorgain&rsquo;s live board is an issue that has already "
    "listed; the only live rows are SME (Antala Industries, BSE SME, listing today) and are "
    "out of scope. Chittorgarh&rsquo;s mainboard list fetched as raw HTML reads "
    "&lsquo;Total Records: 0&rsquo; even for the whole of 2026, so it is a page that "
    "renders in the browser, not an empty board, and is not counted as a source this "
    "morning. <strong>One thing moved:</strong> MarketSmith&rsquo;s 11 November pre-market "
    "mail, citing Business Today, says Mahanadi Coalfields is now SEBI-approved and plans "
    "&#8377;8,500&ndash;10,000 Cr, entirely offer for sale. That is the first rupee size this "
    "board has had for it. There is still no band, no dates and no GMP. Applied by this "
    "service: nothing, and nothing was available to apply for."
)

FOOTNOTE_NOV_11 = (
    "<strong>No GMP haircut was applied today, because there is no GMP to apply it to.</strong> "
    "The 2.6-point overstatement is a correction to a quote, and none of the four queued "
    "names has one. A blank field on these cards means nothing is quoted. It does not mean "
    "zero, and the measured &minus;6.6% average for a zero GMP does not apply. "
    "<strong>No debut is re-graded today.</strong> The last prices on this board are the "
    "9 November closes carried on the 10 November page; 10 November had no session, and "
    "today&rsquo;s has not closed. Re-grading Bombay Coated or M.K.Sons on a mid-session "
    "quote is the mistake the 9 November page made, so the grades stand as written until a "
    "close exists. Crystal Crop Protection was not re-checked against a second source this "
    "morning and stays unconfirmed. <code>show_ipos</code> is still broken, so this page "
    "was again read by hand from live sources."
)


def _for_nov_11() -> list[IPO]:
    """First session after the holiday: an empty window, and Mahanadi gets a size."""
    mahanadi = IPO(
        name="Mahanadi Coalfields",
        call="WATCH — now reported SEBI-approved; still no band, no dates, no GMP",
        tone="warn",
        dates="open TBA · close TBA · allotment TBA · listing TBA · Coal India reportedly targeting Nov–Dec",
        band="To be announced",
        size="~₹8,500–10,000 Cr reported (MarketSmith 11 Nov, citing Business Today) · 66,18,36,300 shares OFS, ₹2 FV",
        split="100% OFS — Coal India sells; the company raises nothing",
        gmp="none — no recorded quote",
        gmp_pct=0.0,
        expected="not estimable; no band, no GMP",
        apply_as="Nobody yet. If a band lands, retail is the first slot to look at, because of the 35% retail portion.",
        horizon="n/a until dates exist",
        book="not open",
        flags=(("first rupee size: ₹8,500–10,000 Cr, reported, not from an RHP", "warn"),
               ("entirely OFS — divestment pricing, not a capital raise", "warn"),
               ("35% retail portion published; band still not", "warn"),
               ("fifth session at TBA-TBA", "warn")),
        note=(
            "The one card that changed. Until today the board had a share count and no "
            "price. Now it has a reported range of ₹8,500–10,000 Cr, which puts the implied "
            "price at roughly ₹128–151 a share on the 66.18 crore shares filed. That is my "
            "arithmetic on a reported figure. It is not a band. "
            "<strong>Odds, said as odds:</strong> a state-divestment OFS of this size "
            "usually comes priced to clear. A 35% retail slice on an issue this large "
            "would put retail allotment closer to likely than to lottery, but that cannot "
            "be stated as a number until a lot size exists. No call is made."
        ),
    )
    avaada = IPO(
        name="Avaada Electro",
        call="WATCH — unchanged; no band, no dates, no GMP",
        tone="warn",
        dates="open TBA · close TBA · allotment TBA · listing TBA · UDRHP 25 Aug 2026",
        band="To be announced",
        size="~₹7,600 Cr — ₹1,600 Cr fresh + ₹6,000 Cr OFS",
        split="21% fresh / 79% OFS",
        gmp="none",
        gmp_pct=0.0,
        expected="not estimable",
        apply_as="Nobody yet.",
        horizon="n/a until dates exist",
        book="not open",
        flags=(("unchanged since 10 Nov", "warn"),
               ("79% OFS; about ₹400 Cr is new money for the business", "fail")),
        note=(
            "Nothing new on any source read this morning; every aggregator still shows "
            "the band and dates as to be announced. The 10 November card's reading stands: "
            "the promoter sells about four rupees for every one rupee the company raises."
        ),
    )
    milestone = IPO(
        name="Milestone Gears",
        call="WATCH — fifth session at TBA-TBA",
        tone="warn",
        dates="open TBA · close TBA · allotment TBA · listing TBA",
        band="To be announced", size="~₹1,100 Cr", split="not published",
        gmp="none",
        gmp_pct=0.0,
        expected="not estimable",
        apply_as="Nobody yet.",
        horizon="n/a until dates exist",
        book="not open",
        flags=(("fifth consecutive session with no dates", "warn"),),
        note="Unchanged. Not re-researched beyond confirming it is still not open or dated.",
    )
    return [mahanadi, avaada, milestone]


IPOS_2026_11_11 = _for_nov_11()


LEAD_NOV_16 = (
    "Monday 16 November, written at about <strong>10:00 IST</strong>, forty-five minutes "
    "into the session. <strong>Nothing is open, in allotment or listing today. Two mainboard "
    "issues open this week</strong>: Crystal Crop Protection (18&ndash;20 Nov) and "
    "<strong>Mahanadi Coalfields (19&ndash;23 Nov), which the 15 November checklist note "
    "missed</strong> &mdash; it said the board was empty apart from Crystal Crop. "
    "Investorgain&rsquo;s live board, stamped 16-Nov 08:37, carries Mahanadi with a band, "
    "dates and a quote, and Chittorgarh&rsquo;s detail page agrees on all three. "
    "<strong>Every subscription figure on this page is &lsquo;not open&rsquo;</strong>, so "
    "there is no intraday number to mistake for a final one. Applied by this service: nothing."
)

FOOTNOTE_NOV_16 = (
    "<strong>Haircut applied, and said:</strong> both expected-listing figures are the "
    "quoted GMP% less the 2.6-point overstatement our backtest measured &mdash; Crystal "
    "5.5% &rarr; ~+2.9%, Mahanadi 5.1% &rarr; ~+2.5%. The spread of that error is wider "
    "than the haircut itself, so <strong>both expected figures sit inside the noise</strong> "
    "and neither is evidence of a listing gain. GMPs are investorgain, 16-Nov 08:37 IST, "
    "pre-open quotes on issues that have not opened. <strong>One correction to the record:</strong> "
    "on 15 November the sources disagreed on Crystal Crop&rsquo;s promoters (Chittorgarh: "
    "Watrana family; investorgain: Aggarwal family). Chittorgarh&rsquo;s page now names "
    "Nand Kishore, Ankur and Komal Aggarwal and the Ankur Aggarwal KNK Family Trust, with "
    "Ankur Aggarwal the sole OFS seller (37,02,694 shares, &#8377;100.71 Cr). The two now "
    "agree. The Watrana name is very probably a cross-wire with Watrana Rentals, an NSE SME "
    "issue on the same week&rsquo;s board &mdash; that is an inference, not a confirmed cause. "
    "Avaada Electro and Milestone Gears were not re-researched; neither appears on this "
    "morning&rsquo;s board with dates."
)


def _for_nov_16() -> list[IPO]:
    """Two issues open this week; Mahanadi gets a band and dates, Crystal's GMP holds at 15."""
    crystal = IPO(
        name="Crystal Crop Protection",
        call="AVOID — unchanged from 15 Nov",
        tone="fail",
        dates="open 18 Nov · close 20 Nov · allotment 23 Nov · listing 26 Nov",
        band="₹259–272",
        size="₹455.49 Cr",
        split="₹354.77 Cr fresh (78%) / ₹100.71 Cr OFS (22%)",
        gmp="₹15 (investorgain 16-Nov 08:37; range ₹15–40)",
        gmp_pct=5.5,
        expected="~+2.9%",
        apply_as="None. If he wants the lottery anyway: retail, one lot (55 sh, ₹14,960). Not sHNI (from ₹2,09,440), not bHNI (from ₹10,02,320).",
        horizon="Listing-day exit only, if allotted",
        book="not open",
        flags=(("GMP ₹40 → ₹27 → ₹15 → ₹15: fell 62%, then stopped", "fail"),
               ("8.2x headline P/E is a seasonal quarter ×4; ~30.6x on FY26", "fail"),
               ("litigation ₹341.95 Cr = 16.8% of net worth", "fail"),
               ("promoter discrepancy resolved: Aggarwal family", "pass")),
        stats=(("P/E post, FY26", "~30.6x"), ("peer median", "~19.9x"),
               ("ROE", "7.94%"), ("D/E", "0.41"), ("retail slice", "≥35%"),
               ("employee discount", "₹25")),
        note=(
            "The GMP that fell from ₹40 on 13 Nov to ₹15 on 15 Nov did not fall further "
            "overnight: ₹15 again at 08:37 today, with investorgain’s range showing "
            "₹40 as the high and ₹15 as the low. A stop in the slide is not a recovery. "
            "Nothing else in the 15 November case has changed: priced above the listed-peer median "
            "on real full-year earnings while marketed at 8x, litigation large against net worth, "
            "and ₹270 Cr of the fresh money repaying borrowings that rose from ₹820 Cr to "
            "₹952 Cr in a quarter. Odds, said as odds: retail is at least 35% "
            "of the issue, so a one-lot application has fair allotment odds — better than one "
            "in three unless retail demand runs well past 3x. The question is what the allotment is "
            "worth: at an expected +2.9% after the haircut, a one-lot win is worth about ₹430, "
            "and the error band on that figure is wider than the figure. Roughly even odds of "
            "listing within a few percent of issue either way."
        ),
    )
    mahanadi = IPO(
        name="Mahanadi Coalfields",
        call="SKIP as a trade — retail one lot only if he wants a PSU coal dividend holding",
        tone="warn",
        dates="open 19 Nov · close 23 Nov · allotment 25 Nov · listing 27 Nov",
        band="₹129–136",
        size="₹8,981.12 Cr at the top",
        split="100% OFS — Coal India sells 66,18,36,300 shares; the company raises nothing",
        gmp="₹7 (investorgain 16-Nov 08:37; range ₹7–9.25)",
        gmp_pct=6.6,
        expected="~+4.0%",
        apply_as="Retail one lot (110 sh, ₹14,960) at cut-off if anything. Coal India shareholders on the RHP date also have a ₹2L shareholder quota. Not sHNI, not bHNI.",
        horizon="Listing-day exit for a trade; there is no growth case, only a dividend case",
        book="not open",
        flags=(("PAT down three years running", "fail"),
               ("100% OFS — divestment pricing", "warn"),
               ("debt-free: borrowings ₹2.76 Cr", "pass"),
               ("₹90,010 Cr market cap: will not move like a small issue", "warn")),
        stats=(("P/E pre / post", "8.42x / 9.22x"), ("P/B", "4.21x"),
               ("EBITDA margin H1", "43.6%"), ("RoNW FY26", "53.9%"),
               ("PAT FY24→FY26", "₹11,842 → 10,698 Cr"), ("employee discount", "₹6")),
        note=(
            "The card that changed most since 11 November: it now has a band, dates, a lot and a "
            "quote. India’s largest coal producer by volume, Talcher and Ib Valley in Odisha, "
            "wholly owned by Coal India. The numbers are big and shrinking: PAT ₹11,842 Cr "
            "(FY24) → ₹10,825 Cr (FY25) → ₹10,698 Cr (FY26), and H1 FY27 "
            "₹4,881 Cr annualises to about ₹9,760 Cr, a further ~9% lower. The post-issue "
            "P/E of 9.2x is on that annualised half, so it is the honest one. Margins are excellent "
            "(EBITDA 43.6%) and the balance sheet carries no debt; what is for sale is a cash "
            "machine whose earnings are drifting down, priced by a seller that wants the issue to "
            "clear. Odds, said as odds: the retail slice is at least 35% of the net "
            "offer — on the order of nineteen lakh minimum lots by my arithmetic on the share "
            "count, before reservations are netted out, which is an estimate and not a published "
            "figure. Unless retail applications run far past that, a one-lot application is closer "
            "to likely than to lottery — something like one in two. The expected listing of "
            "+2.5% after the haircut is about ₹375 on a lot and is smaller than the spread "
            "of our own GMP error, so a listing at or below issue is a live outcome: call it one "
            "in three, a judgement, not a measured figure."
        ),
    )
    return [mahanadi, crystal]


IPOS_2026_11_16 = _for_nov_16()



def _for_nov_17() -> list[IPO]:
    """Same two issues, both quoted lower. Derived from 16 Nov rather than copied:
    every static fact — band, dates, split, P/E, litigation — lives in one place,
    and only what actually moved overnight is overridden here."""
    mahanadi_16, crystal_16 = _for_nov_16()
    crystal = replace(
        crystal_16,
        call="AVOID — unchanged, and the premium has halved again",
        dates="anchor 17 Nov · open 18 Nov · close 20 Nov · allotment 23 Nov · listing 26 Nov",
        gmp="₹13 (ipomarket 16-Nov 17:32; was ₹15 at 08:37, high ₹40 on 13 Nov)",
        gmp_pct=4.8,
        expected="~+2.2%",
        flags=(("GMP ₹40 (13 Nov) → ₹15 → ₹13: the slide resumed", "fail"),
               ("8.2x headline P/E is a seasonal quarter ×4; ~30.6x on FY26", "fail"),
               ("litigation ₹341.95 Cr = 16.8% of net worth", "fail"),
               ("anchor book opens 17 Nov — the first honest demand read", "warn")),
        note=(
            "Yesterday the slide had stopped at ₹15; today it resumed, to ₹13 by the "
            "close of 16 November. From ₹40 on 13 November that is a 68% fall in three "
            "sessions, and it now sits at the bottom of its own recorded range. Nothing in "
            "the 15 November case has changed — priced above the listed-peer median on real "
            "full-year earnings while marketed at 8x, litigation large against net worth, and "
            "₹270 Cr of the fresh money repaying borrowings that rose from ₹820 Cr to ₹952 Cr "
            "in a quarter. <strong>The anchor book opens today, 17 November</strong>, and "
            "that is the first demand figure on this deal that is not a grey-market rumour: "
            "worth reading before the retail window opens on the 18th. Odds, said as odds: "
            "retail is at least 35% of the issue, so a one-lot application still has fair "
            "allotment odds. At an expected +2.2% after the haircut a one-lot win is worth "
            "about ₹330, and the error band on that is wider than the figure itself."
        ),
    )
    mahanadi = replace(
        mahanadi_16,
        call="SKIP as a trade — the dividend case is the only case left",
        gmp="₹4.6 (investorgain 16-Nov 18:02; ₹7 at 08:37, ₹5.75 at 15:40, high ₹25 on 13 Nov)",
        gmp_pct=3.4,
        expected="~+0.8%",
        flags=(("GMP ₹25 (13 Nov) → ₹10 → ₹7 → ₹4.6: down 82% in three sessions", "fail"),
               ("PAT down three years running", "fail"),
               ("100% OFS — divestment pricing", "warn"),
               ("debt-free: borrowings ₹2.76 Cr", "pass")),
        note=(
            "The premium collapsed through 16 November — ₹7 at 08:37, ₹5.75 by mid-afternoon, "
            "₹4.6 by 18:02, against ₹25 on 13 November. That is an 82% fall in three sessions "
            "on an issue that has not opened. <strong>At 3.4% quoted, less our measured 2.6-point "
            "overstatement, the expected listing is about +0.8% — roughly ₹120 on a lot, which "
            "is indistinguishable from zero.</strong> The business case is unchanged and was never "
            "the trade: India's largest coal producer by volume, debt-free, EBITDA margin 43.6%, "
            "and PAT drifting down ₹11,842 Cr (FY24) → ₹10,825 Cr → ₹10,698 Cr with H1 FY27 "
            "annualising ~9% lower again. A cash machine with shrinking earnings, sold by a "
            "government seller that wants the book to clear. If he wants it, he wants the "
            "dividend, not the listing."
        ),
    )
    return [mahanadi, crystal]


IPOS_2026_11_17 = _for_nov_17()

LEAD_NOV_17 = (
    "Tuesday 17 November, written the evening before from the 16 November close. "
    "<strong>Nothing is open, in allotment or listing today.</strong> The two mainboard "
    "issues are both still ahead: <strong>Crystal Crop Protection anchors today "
    "(18&ndash;20 Nov for everyone else)</strong> and Mahanadi Coalfields opens 19 November. "
    "<strong>Both grey-market premiums have roughly halved again since Friday</strong> "
    "&mdash; Crystal ₹40 &rarr; ₹13, Mahanadi ₹25 &rarr; ₹4.6 &mdash; which is the same "
    "risk-off the equity tape showed all Monday. Every subscription figure here is "
    "&lsquo;not open&rsquo;. Applied by this service: nothing. "
    "<strong>One tooling note, said plainly:</strong> <code>show_ipos</code> could not read "
    "its source tonight &mdash; the page answered but carried no mainboard table at all &mdash; "
    "so this board was rebuilt by hand from the web and should be treated as such."
)

FOOTNOTE_NOV_17 = (
    "<strong>Haircut applied, and said:</strong> both expected-listing figures are the quoted "
    "GMP% less the 2.6-point overstatement our backtest measured &mdash; Crystal 4.8% &rarr; "
    "~+2.2%, Mahanadi 3.4% &rarr; ~+0.8%. <strong>The spread of that error is wider than either "
    "figure</strong>, so neither is evidence of a listing gain; Mahanadi&rsquo;s in particular is "
    "indistinguishable from zero. <strong>Every quote carries the date and time it was read</strong> "
    "&mdash; Crystal ₹13 from ipomarket at 16-Nov 17:32, Mahanadi ₹4.6 from investorgain at "
    "16-Nov 18:02 &mdash; because a premium without its timestamp is not a number. Sources "
    "disagreed on Mahanadi during the day (ipoji ₹4, ipowatch ₹10 stamped 15 Nov); the figure "
    "used is the latest-stamped one. Static facts &mdash; bands, dates, splits, P/E, litigation "
    "&mdash; are carried from the 16 November cards rather than re-entered, so a correction to "
    "one corrects both."
)



def _for_nov_18() -> list[IPO]:
    """Crystal opens today; Mahanadi tomorrow. Derived from 17 Nov so the static
    facts stay in one place. Two things moved overnight and one was wrong before:
    both premiums ticked at the 18:00 print, and the 13 November Crystal peak is
    45, not the 40 this board has been carrying."""
    mahanadi_17, crystal_17 = _for_nov_17()
    crystal = replace(
        crystal_17,
        call="AVOID on the case — but the anchor book is better than the premium said",
        dates="anchor 17 Nov FILED 18:55 · OPEN TODAY 18 Nov · close 20 Nov · allotment 23 Nov · listing 26 Nov",
        gmp="₹18 after the anchor filing (17-Nov ~20:00); ₹13 held 11:02–16:30, ₹14 at 18:02, re-rated within the hour",
        gmp_pct=6.6,
        expected="~+4.0%",
        flags=(("anchor ₹135.96 Cr from 17 investors at ₹272, top of band — 44.28% domestic MF", "pass"),
               ("no insurer and no pension fund took it — the stickiest money stayed out", "warn"),
               ("8.2x headline P/E is a seasonal quarter ×4; ~30.6x on FY26", "fail"),
               ("litigation ₹341.95 Cr = 16.8% of net worth", "fail")),
        note=(
            "<strong>The anchor book was filed at 18:55 on 17 November, and it argues against the grey "
            "market rather than with it.</strong> ₹135.96 Cr from <b>17 investors at ₹272, the top of "
            "the band</b>, with <b>44.28% taken by domestic mutual funds</b> — Tata, WhiteOak and Groww "
            "— and <b>IFC in for ₹20 Cr</b>. Domestic funds putting up nearly half of an anchor book at "
            "the top of the band is not what a deal in trouble looks like, and the premium agreed: "
            "<strong>it re-rated from ₹14 to ₹18 within an hour of the filing</strong>. Two things keep "
            "the call where it is. <b>No insurer and no pension fund took any of it</b> — the stickiest "
            "money stayed out, and a book carried by mutual funds and one development lender is a "
            "narrower endorsement than the headline number. And nothing in the filing touches the case "
            "itself: priced above the listed-peer median on real full-year earnings while marketed at "
            "8x, litigation of ₹341.95 Cr against net worth, and ₹270 Cr of the fresh money repaying "
            "borrowings that rose from ₹820 Cr to ₹952 Cr in a quarter. <strong>So: a better book than "
            "the ₹45 → ₹13 collapse implied, on a company still priced for more than it has "
            "shown.</strong> Odds, said as odds: retail is at least 35% of the issue, so a one-lot "
            "application has fair allotment odds; at an expected +4.0% after the haircut a one-lot win "
            "is worth about ₹600, and the error band is still wider than the figure."
        ),
    )
    mahanadi = replace(
        mahanadi_17,
        call="SKIP as a trade — the dividend case is the only case left",
        dates="anchor 18 Nov (confirmed in NSE's document set) · open 19 Nov · close 23 Nov · allotment 25 Nov · listing 27 Nov",
        gmp="₹4.00 (ipoguru 17-Nov 18:00 and ipomarket 17-Nov 18:02; investorgain ₹4.00 at 15:02)",
        gmp_pct=2.9,
        expected="~+0.3%",
        flags=(("GMP ₹25 (13 Nov) → ₹4: down 84%, now flat two sessions", "fail"),
               ("anchor 18 Nov — confirmed by NSE's documents, not by an aggregator", "pass"),
               ("PAT down three years running", "fail"),
               ("debt-free: borrowings ₹2.76 Cr", "pass")),
        note=(
            "The premium has stopped moving: ₹4.00 on three sources through 17 November, against a "
            "spread of ₹3.70–₹5.00 earlier the same day that is wider than any move in it. Call it "
            "unchanged at ~3% and note the sources disagree on the 16 November base — our own record "
            "says ₹4.60, ipoguru's says ₹3.50. <strong>At 2.9% quoted, less our measured 2.6-point "
            "overstatement, the expected listing is about +0.3% — roughly ₹45 on a lot, which is "
            "zero.</strong> <strong>The 18 November anchor date is now confirmed</strong> &mdash; not by the "
            "aggregators, which still contradict each other and list the anchor portion as 'not "
            "announced', but by NSE's own document set for the issue. The business case is unchanged and "
            "was never the trade: India's largest coal producer by volume, debt-free, EBITDA margin "
            "43.6%, PAT drifting ₹11,842 Cr → ₹10,825 Cr → ₹10,698 Cr with H1 FY27 annualising ~9% "
            "lower again, sold 100% by a government seller that wants the book to clear. If he wants "
            "it, he wants the dividend, not the listing."
        ),
    )
    return [crystal, mahanadi]


IPOS_2026_11_18 = _for_nov_18()

LEAD_NOV_18 = (
    "Wednesday 18 November, written the evening before from the 17 November close and "
    "updated at 20:30 that night. <strong>Crystal Crop Protection opens today</strong> "
    "(18&ndash;20 Nov) and Mahanadi Coalfields opens tomorrow, anchoring today. "
    "<strong>The fact this board was missing all evening arrived at 18:55: Crystal&rsquo;s "
    "anchor book.</strong> &#8377;135.96 Cr from 17 investors at &#8377;272, the top of the "
    "band, with 44.28% going to domestic mutual funds and IFC in for &#8377;20 Cr &mdash; and "
    "the grey market re-rated from &#8377;14 to &#8377;18 inside the hour. That argues against "
    "the four-session premium collapse rather than with it, and it is the one genuinely new "
    "thing on this page. It does not change the company&rsquo;s own numbers, so the call "
    "stands. Mahanadi&rsquo;s premium is inert at &#8377;4. Applied by this service: nothing. "
    "<strong>One tooling note, repeated:</strong> <code>show_ipos</code> still cannot read its "
    "source, so this board was rebuilt by hand from the web again &mdash; and the "
    "machine-built IPO section higher up the report still claims no mainboard issue is open."
)

FOOTNOTE_NOV_18 = (
    "<strong>A correction to this board&rsquo;s own record.</strong> The 13 November Crystal peak "
    "was <b>&#8377;45, not the &#8377;40</b> carried on the 16 and 17 November cards. Three sources "
    "put it at &#8377;45 &mdash; ipoji&rsquo;s page text stamped 13-Nov 13:15, ipoguru&rsquo;s "
    "history, and ipogyani, which records &#8377;45 as the series high. The &#8377;40 traces to an "
    "undated ipomarket news page and to ipoji&rsquo;s own history table, which contradicts its page "
    "text: it was an earlier tick of the same day, not a competing close. The fall is therefore "
    "&#8377;45 &rarr; &#8377;14, 69%, not the 65% previously stated. "
    "<strong>Haircut applied, and said:</strong> both expected-listing figures are the quoted GMP% "
    "less the 2.6-point overstatement our backtest measured &mdash; Crystal 5.1% &rarr; ~+2.5%, "
    "Mahanadi 2.9% &rarr; ~+0.3%. <strong>The spread of that error is wider than either figure</strong>, "
    "so neither is evidence of a listing gain. <strong>Every quote carries the date and time it was "
    "read</strong> &mdash; both from the 17 November 18:00&ndash;18:02 prints &mdash; because a premium "
    "without its timestamp is not a number. Static facts are carried from the 17 November cards rather "
    "than re-entered, so a correction to one corrects both."
)


def _for_nov_18_0930() -> list[IPO]:
    """The 09:30 open-slot pass over the 20:30 page. Only the premiums moved:
    the 18-Nov 08:37 investorgain print. Static facts and the anchor read stay
    on the 20:30 cards, which this derives from."""
    crystal_18, mahanadi_18 = _for_nov_18()
    crystal = replace(
        crystal_18,
        gmp="₹19 (investorgain 18-Nov 08:37; ₹18 after the anchor filing 17-Nov ~20:00; ₹13 held 11:02–16:30 on 17 Nov)",
        gmp_pct=7.0,
        expected="~+4.4%",
        note=(
            crystal_18.note
            + " 09:30 update: the premium firmed again overnight, ₹18 → ₹19 (7.0% on ₹272) at "
            "investorgain’s 18-Nov 08:37 print, so the expected listing after the 2.6-point haircut "
            "is ~+4.4% — about ₹660 on a one-lot win. The call does not move on ₹1. No subscription "
            "figure exists yet: bidding opens at 10:00 today, and the first number the day produces "
            "will be a mid-session number and must be called that."
        ),
    )
    mahanadi = replace(
        mahanadi_18,
        gmp="₹3.75 (investorgain 18-Nov 08:37; ₹4.00 on three sources 17-Nov 15:02–18:02)",
        gmp_pct=2.8,
        expected="~+0.2%",
        note=(
            mahanadi_18.note
            + " 09:30 update: ₹4.00 → ₹3.75 at investorgain’s 18-Nov 08:37 print, 2.8% on ₹136; "
            "after the haircut ~+0.2%, which is zero. Today is its anchor day; no allocation had "
            "been filed at the time of reading, so none is quoted."
        ),
    )
    return [crystal, mahanadi]


IPOS_2026_11_18_0930 = _for_nov_18_0930()

LEAD_NOV_18_0930 = (
    LEAD_NOV_18
    + " <strong>Re-written at 09:30 on 18 November</strong> with the overnight premiums: "
    "Crystal &#8377;18 &rarr; &#8377;19, Mahanadi &#8377;4.00 &rarr; &#8377;3.75 (investorgain, "
    "18-Nov 08:37). Neither call moves. Crystal&rsquo;s bidding opens at 10:00, so this page "
    "carries no subscription figure at all."
)

FOOTNOTE_NOV_18_0930 = (
    "<strong>A correction to this page&rsquo;s own 20:30 version.</strong> Its footnote still read "
    "&ldquo;Crystal 5.1% &rarr; ~+2.5%&rdquo; &mdash; the 18:02 &#8377;14 figure &mdash; while the "
    "Crystal card above it already said &#8377;18, 6.6% &rarr; ~+4.0%. The card was right and the "
    "footnote was stale; the two contradicted each other on the published page. "
    "<strong>Haircut applied, and said:</strong> both expected-listing figures are the quoted GMP% "
    "less the 2.6-point overstatement our backtest measured &mdash; Crystal 7.0% &rarr; ~+4.4%, "
    "Mahanadi 2.8% &rarr; ~+0.2%. <strong>The spread of that error is wider than either figure</strong>, "
    "so neither is evidence of a listing gain. <strong>Every quote carries the date and time it was "
    "read</strong> &mdash; both from investorgain&rsquo;s 18-Nov 08:37 print, a single source this "
    "morning. The 13 November Crystal peak is &#8377;45, not &#8377;40, as corrected at 20:30; the "
    "fall to today&rsquo;s &#8377;19 is 58%. Static facts are carried from the 17 November cards."
)



def _for_nov_19() -> list[IPO]:
    """Mahanadi opens today; Crystal is in day two of three. Derived from 18 Nov
    so the static facts stay in one place. What moved: Mahanadi is finally live
    and its anchor book is no longer hypothetical, and Crystal has a day of real
    subscription behind it instead of a grey-market rumour."""
    crystal_18, mahanadi_18 = _for_nov_18_0930()
    mahanadi = replace(
        mahanadi_18,
        call="SKIP as a trade — it opens today and the case has not changed",
        dates="anchor 18 Nov · OPEN TODAY 19 Nov · close 23 Nov · allotment 25 Nov · listing 27 Nov",
        flags=(("GMP ₹25 (13 Nov) → ~₹4: down ~84%, flat for three sessions", "fail"),
               ("100% OFS — a government seller that wants the book to clear", "warn"),
               ("PAT down three years running", "fail"),
               ("debt-free: borrowings ₹2.76 Cr; EBITDA margin 43.6%", "pass")),
        note=(
            "<strong>It opens today and nothing in the case has moved.</strong> The premium has been "
            "inert near ₹4 for three sessions — about 3% on a ₹136 band, and less than 1% once our "
            "measured 2.6-point overstatement comes off, which is indistinguishable from zero. "
            "India's largest coal producer by volume, debt-free, EBITDA margin 43.6%, and PAT drifting "
            "₹11,842 Cr → ₹10,825 Cr → ₹10,698 Cr with H1 FY27 annualising ~9% lower again. A cash "
            "machine with shrinking earnings, sold entirely by a government seller. <strong>If he wants "
            "it, he wants the dividend, not the listing</strong> — and that is a portfolio decision "
            "rather than an IPO one. The Coal India shareholder quota of up to 10% of the issue is the "
            "one genuine edge here for anyone already holding the parent."
        ),
    )
    crystal = replace(
        crystal_18,
        call="AVOID on the case — day two of three, and the anchor book remains the only good news",
        dates="anchor 17 Nov filed 18:55 · open 18 Nov · CLOSES TOMORROW 20 Nov · allotment 23 Nov · listing 26 Nov",
        note=(
            "<strong>Day two of three.</strong> The anchor book filed on the 17th is still the only "
            "thing arguing for this deal and it argues well: ₹135.96 Cr from <b>17 investors at ₹272, "
            "the top of the band</b>, with <b>44.28% to domestic mutual funds</b> — Tata, WhiteOak and "
            "Groww — and IFC in for ₹20 Cr. Domestic funds taking nearly half a book at the top of the "
            "band is not what a failing deal looks like, and the premium re-rated ₹14 → ₹18 within the "
            "hour of that filing. <strong>Two things still keep the call where it is.</strong> No "
            "insurer and no pension fund took any of it, so the stickiest money stayed out and the "
            "endorsement is narrower than the headline. And nothing in the filing touches the company: "
            "priced above the listed-peer median on real full-year earnings while marketed at 8x, "
            "litigation of ₹341.95 Cr against net worth, and ₹270 Cr of the fresh money repaying "
            "borrowings that grew ₹820 Cr to ₹952 Cr in a quarter. <strong>A better book than the "
            "₹45 → ₹13 collapse implied, on a company still priced for more than it has shown.</strong>"
        ),
    )
    return [mahanadi, crystal]


IPOS_2026_11_19 = _for_nov_19()

LEAD_NOV_19 = (
    "Thursday 19 November, written the evening before from the 18 November close. "
    "<strong>Mahanadi Coalfields opens today</strong> (19&ndash;23 Nov) and "
    "<strong>Crystal Crop Protection is in day two of three</strong>, closing tomorrow. "
    "Nothing is in allotment or listing. Both premiums are inert &mdash; Crystal at "
    "&#8377;19 on the 18-Nov 08:37 print, barely moved since its anchor filing, and Mahanadi "
    "flat near &#8377;4 for three sessions "
    "&mdash; so neither is pricing a listing gain worth the application risk. "
    "<strong>Crystal&rsquo;s anchor book remains the one genuinely good fact on this "
    "board</strong>: &#8377;135.96 Cr from 17 investors at the top of the band with 44.28% "
    "to domestic mutual funds. Applied by this service: nothing. "
    "<strong>One tooling note, repeated for the fourth night:</strong> <code>show_ipos</code> "
    "still cannot read its source, so this board was rebuilt by hand from the web, and the "
    "machine-built IPO section higher up the report still claims no mainboard issue is open."
)

FOOTNOTE_NOV_19 = (
    "<strong>Haircut applied, and said:</strong> both expected-listing figures are the quoted GMP% "
    "less the 2.6-point overstatement our backtest measured. On Mahanadi that takes ~3% to under 1%, "
    "which is not a trade. <strong>Every quote carries the date and time it was read</strong>, because "
    "a premium without its timestamp is not a number. <strong>Static facts &mdash; bands, dates, "
    "splits, P/E, litigation &mdash; are carried from the 18 November cards rather than re-entered</strong>, "
    "so a correction to one corrects both. The 13 November Crystal peak is &#8377;45, corrected on the "
    "18th from the &#8377;40 this board carried on the 16th and 17th; three sources agree on &#8377;45 "
    "and our &#8377;40 was an earlier tick of the same day."
)


ADDENDA = {
    "2026-10-29": ADDENDUM_OCT_29_BLS,
    "2026-10-30": ADDENDUM_OCT_30,
}


def _for_nov_20() -> list[IPO]:
    """Crystal's final day; Mahanadi day two of three. Derived from 19 Nov so the
    static facts stay in one place. What moved: both now have real subscription
    numbers instead of grey-market rumour, and they say opposite things."""
    mahanadi_19, crystal_19 = _for_nov_19()
    crystal = replace(
        crystal_19,
        call="AVOID on the case — but the book, not the premium, is what closed day two",
        gmp="~₹17–18 (19 Nov close) · ₹19 on the 18th · ₹45 peak 13 Nov",
        gmp_pct=6.4,
        expected="~+3.8%",
        dates="anchor 17 Nov · open 18 Nov · CLOSES TODAY 20 Nov · allotment 23 Nov · listing 26 Nov",
        flags=(("subscribed 3.07x at the close of day two — retail 3.29x, NII 3.57x, QIB 2.23x", "pass"),
               ("GMP ~₹17–18 (19 Nov) vs ₹19 on the 18th and a ₹45 peak on 13 Nov", "warn"),
               ("priced above the listed-peer median on full-year earnings while marketed at 8x", "fail"),
               ("litigation ₹341.95 Cr against net worth", "fail")),
        note=(
            "<strong>Final day, and the demand is real.</strong> The issue closed day two at "
            "<b>3.07x</b> — retail 3.29x, NII 3.57x, QIB 2.23x — which is a genuinely subscribed "
            "book rather than a deal being walked over the line. Sources disagree on the intraday "
            "path (1.27x at 13:32, 1.94x at 11:22, 3.07x at 17:04), so the only figure worth "
            "quoting is the end-of-day one. <strong>The premium did not follow it up.</strong> "
            "₹17–18 against ₹19 on the 18th: a subscribed book that the grey market will not "
            "re-rate. On a ₹272 band that is about 6.4%, and under 4% once our measured "
            "2.6-point overstatement comes off. <strong>The call does not move, because the "
            "subscription was never the objection.</strong> The objection is the company — priced "
            "above the listed-peer median on real full-year earnings while marketed at 8x, "
            "₹341.95 Cr of litigation against net worth, and ₹270 Cr of the fresh money repaying "
            "borrowings that grew ₹820 Cr to ₹952 Cr in a quarter. <b>A well-sold book on a "
            "fully-priced company is still a fully-priced company.</b>"
        ),
    )
    mahanadi = replace(
        mahanadi_19,
        call="SKIP as a trade — day one was the weakest open on this board in a month",
        gmp="~₹2–3 (19 Nov) · ₹9.25 tracker peak 14 Nov · ₹25 on this board 13 Nov",
        gmp_pct=1.8,
        expected="~−0.8%",
        dates="anchor 18 Nov · open 19 Nov · close 23 Nov · allotment 25 Nov · listing 27 Nov",
        flags=(("day one: ~0.37x overall — QIB 1.26x, retail 0.13x", "fail"),
               ("GMP ~₹2–3 (19 Nov), down from a ₹9.25 peak on 14 Nov", "fail"),
               ("100% OFS — a government seller that wants the book to clear", "warn"),
               ("PAT down three years running", "fail"),
               ("debt-free: borrowings ₹2.76 Cr; EBITDA margin 43.6%", "pass")),
        note=(
            "<strong>Day one answered the question.</strong> The issue took about <b>0.37x</b> "
            "across the day — institutions 1.26x, <b>retail 0.13x</b> — on a ₹8,981 Cr book with "
            "two sessions left to run. The premium sits at ₹2–3 against ₹136, under 2%, which is below "
            "our 2.6-point haircut and therefore <b>not a listing gain at all</b>. Note the "
            "premium history is contested: our board has carried ₹25 on 13 November, and the GMP "
            "trackers put the peak at ₹9.25 on the 14th. <strong>Either way the direction is the "
            "same and the level is now immaterial.</strong> India's largest coal producer by "
            "volume, debt-free, 43.6% EBITDA margin, PAT drifting ₹11,842 Cr → ₹10,825 Cr → "
            "₹10,698 Cr with H1 FY27 annualising ~9% lower. <strong>A cash machine with shrinking "
            "earnings, sold entirely by a government seller into retail indifference.</strong> "
            "If he wants it he wants the dividend, and the Coal India shareholder quota of up to "
            "10% is the only real edge — a portfolio decision, not an IPO one."
        ),
    )
    return [mahanadi, crystal]


IPOS_2026_11_20 = _for_nov_20()

LEAD_NOV_20 = (
    "Friday 20 November, written after the 19 November close. "
    "<strong>Crystal Crop Protection closes today</strong> and <strong>Mahanadi Coalfields is in "
    "day two of three</strong>. Nothing is in allotment or listing. "
    "<strong>The two books have now said opposite things.</strong> Crystal closed day two at "
    "<b>3.07x</b> &mdash; retail 3.29x, NII 3.57x, QIB 2.23x &mdash; a properly subscribed issue; "
    "Mahanadi took about <b>0.37x</b> on its first day with retail at <b>0.13x</b>. "
    "<strong>Neither premium followed its book.</strong> Crystal slipped to &#8377;17&ndash;18 from "
    "&#8377;19 despite being three times covered, and Mahanadi sits at &#8377;2&ndash;3 on a "
    "&#8377;136 band &mdash; below the 2.6-point haircut our own backtest says to apply, so it is "
    "not a listing gain in any form. <strong>Both calls are unchanged: AVOID Crystal on the "
    "company, SKIP Mahanadi as a trade.</strong> Applied by this service: nothing. "
    "<strong>One tooling note, repeated for the fifth night:</strong> <code>show_ipos</code> still "
    "cannot read its source, so this board was rebuilt by hand from the web, and the machine-built "
    "IPO section higher up the report still falsely claims no mainboard issue is open."
)

FOOTNOTE_NOV_20 = (
    "<strong>Subscription figures are end-of-day, and said:</strong> intraday prints from different "
    "trackers disagreed badly on Thursday &mdash; Crystal read 1.94x at 11:22, 1.27x at 13:32 and "
    "3.07x at 17:04 &mdash; so only the closing figure is quoted. "
    "<strong>Haircut applied, and said:</strong> expected-listing figures are the quoted GMP% less "
    "the 2.6-point overstatement our backtest measured. On Mahanadi that takes ~0.8% below zero, "
    "which is not a trade; on Crystal it takes ~6.4% to under 4%. "
    "<strong>Every quote carries the date it was read</strong>, because a premium without its date "
    "is not a number. <strong>Static facts &mdash; bands, dates, splits, P/E, litigation &mdash; are "
    "carried from the 19 November cards rather than re-entered</strong>, so a correction to one "
    "corrects both. <strong>One premium history is contested and left contested:</strong> this board "
    "has carried a &#8377;25 Mahanadi GMP on 13 November; the public trackers put the peak at "
    "&#8377;9.25 on the 14th. Both are reported rather than one quietly dropped."
)


def _for_nov_20_0930() -> list[IPO]:
    """The 09:30 open-slot pass over the evening page. Two things moved: the
    overnight premiums (investorgain 20-Nov 06:37) and the board itself, which
    gained Foodlink F&B as an upcoming mainboard issue (26-30 Nov). Static facts
    for Mahanadi and Crystal stay on the evening cards this derives from."""
    mahanadi_20, crystal_20 = _for_nov_20()
    crystal = replace(
        crystal_20,
        gmp="₹17 (investorgain 20-Nov 06:37) · ₹18 on the 18th close · ₹45 peak 13 Nov",
        gmp_pct=6.25,
        expected="~+3.7%",
        note=(
            crystal_20.note
            + " <strong>09:30 update:</strong> investorgain’s 20-Nov 06:37 print has the premium at "
            "₹17 (6.25% on ₹272), so after the 2.6-point haircut ~+3.7% — about ₹550 on a one-lot "
            "win, and the haircut’s own spread is wider than that. The same page carries <b>3.08x</b> "
            "overall: that is the end-of-day-two figure, <b>not final</b>. Today is the last day and "
            "the closing book is the midday pass’s number, not this one."
        ),
    )
    mahanadi = replace(
        mahanadi_20,
        gmp="₹1.8 (investorgain 20-Nov 06:37; range 1.80 low / 9.25 high) · ₹25 on this board 13 Nov",
        gmp_pct=1.32,
        expected="~−1.3%",
        note=(
            mahanadi_20.note
            + " <strong>09:30 update:</strong> ₹1.8 at investorgain’s 20-Nov 06:37 print — 1.32% on "
            "₹136, the low of its own range — so ~−1.3% after the haircut. Overall <b>0.38x</b> on "
            "that page, which is the <b>end-of-day-one</b> figure: day two opens at 10:00 and the "
            "number will move. Not final."
        ),
    )
    foodlink = IPO(
        name="Foodlink F&B Holdings (India)",
        call="NO CALL until the band is set — leaning AVOID on H1 FY27",
        tone="warn",
        dates="open 26 Nov · close 30 Nov · allotment 1 Dec · listing 3 Dec (tentative)",
        band="not announced",
        size="fresh ₹192 Cr + OFS 88.35 lakh shares",
        split="fresh + OFS",
        gmp="₹12 (investorgain 20-Nov 06:37) against no price band",
        gmp_pct=0.0,
        expected="n/a — no band",
        apply_as="none yet — re-read when the band and anchor book are filed",
        horizon="listing only, if at all",
        book="no subscription yet",
        stats=(("H1 FY27 (Sep-26) income / PAT", "₹222.18 Cr / −₹16.15 Cr"),
               ("FY26 income / PAT", "₹572.26 Cr / ₹29.11 Cr"),
               ("FY25 income / PAT", "₹455.40 Cr / ₹14.26 Cr"),
               ("FY26 RoNW · D/E", "17.35% · 0.43"),
               ("promoter pre-IPO", "63.40%")),
        flags=(("H1 FY27 loss of ₹16.15 Cr on ₹222 Cr income", "fail"),
               ("FY26 PAT doubled to ₹29.11 Cr on revenue +26%", "pass"),
               ("no price band, so the ₹12 GMP is not a percentage", "warn"),
               ("SEBI approval dates to Nov 2025 — a year on the shelf", "warn")),
        note=(
            "<strong>New on the board this morning, and not yet a decision.</strong> A Mumbai "
            "luxury-catering and casual-dining operator (China Bistro, India Bistro, Art of Dum) "
            "with a UAE arm. The issue is ₹192 Cr fresh plus an 88.35 lakh-share OFS, opening "
            "26 Nov, and <b>the price band is not set</b>, so the ₹12 grey-market quote is a number "
            "with no denominator — it is not reported as a percentage and no haircut can be applied "
            "to it. FY26 was a good year (PAT ₹14.26 Cr → ₹29.11 Cr, RoNW 17.35%), but "
            "<b>the six months to September lost ₹16.15 Cr</b> with EBITDA margin down from 13.82% "
            "to 7.35%. Wedding catering is seasonal and H1 may simply be the off-season — that is "
            "the question the RHP has to answer before anything else. Re-read when the band and "
            "anchor book are filed."
        ),
    )
    return [mahanadi, crystal, foodlink]


IPOS_2026_11_20_0930 = _for_nov_20_0930()

LEAD_NOV_20_0930 = (
    LEAD_NOV_20
    + " <strong>Re-written at 09:30 on 20 November</strong> with the overnight premiums from "
    "investorgain&rsquo;s 20-Nov 06:37 print: Crystal &#8377;17 (6.25%, ~+3.7% after the haircut), "
    "Mahanadi &#8377;1.8 (1.32%, ~&minus;1.3%). Neither call moves. "
    "<strong>One issue added:</strong> Foodlink F&amp;B Holdings, mainboard, 26&ndash;30 Nov, no "
    "price band yet &mdash; carried as NO CALL rather than given one on a premium with no price "
    "under it."
)

FOOTNOTE_NOV_20_0930 = (
    FOOTNOTE_NOV_20
    + " <strong>09:30 figures are a single source</strong> (investorgain, 20-Nov 06:37). Its "
    "subscription column &mdash; Crystal 3.08x, Mahanadi 0.38x &mdash; is the <b>previous "
    "session&rsquo;s close, not a final book</b>: Crystal closes today and Mahanadi on the 23rd. "
    "Haircut applied: Crystal 6.25% &rarr; ~+3.7%, Mahanadi 1.32% &rarr; ~&minus;1.3%. Foodlink has "
    "no band, so no percentage and no haircut are quoted for it."
)


def _for_nov_23() -> list[IPO]:
    """Monday 23 November, written after the 20 November close. Crystal is shut and
    in allotment; Mahanadi has its final day. Derived from the 20 Nov 09:30 cards so
    the static facts stay in one place. What moved: Crystal's FINAL book, which is
    nothing like the day-two figure, and both premiums, which fell again."""
    mahanadi_20, crystal_20, foodlink_20 = _for_nov_20_0930()
    crystal = replace(
        crystal_20,
        call="AVOID on the company — and the final book is 17.68x, not the 3.07x this page carried on Friday",
        tone="warn",
        dates="opened 18 Nov · CLOSED 20 Nov · allotment TODAY 23 Nov · listing 26 Nov",
        gmp="₹14.5 — 5.33% on ₹272 (investorgain, 20-Nov 23:37) · ₹17 that morning · ₹18 on the 18th · ₹45 peak 13 Nov",
        gmp_pct=5.33,
        expected="~+2.7%",
        apply_as="closed — nothing was applied for by this service",
        horizon="allotment today, listing Thursday 26 Nov",
        book="FINAL 17.68x — QIB 15.81x, NII 39.16x (BHNI 45.19x, SHNI 27.11x), retail 9.71x",
        flags=(("final book 17.68x — BHNI 45.19x, NII 39.16x, retail 9.71x", "pass"),
               ("premium fell to ₹14.5 while the book went from 3.07x to 17.68x", "warn"),
               ("retail 9.71x → roughly a 1-in-10 chance of a single lot", "warn"),
               ("priced above the listed-peer median on full-year earnings while marketed at 8x", "fail"),
               ("litigation ₹341.95 Cr against net worth", "fail")),
        note=(
            "<strong>The last day did almost all of it.</strong> This page carried <b>3.07x</b> on "
            "Friday morning, because that was the close of day two. The final book, stamped "
            "20-Nov 17:55, is <b>17.68x</b> — QIB 15.81x, NII 39.16x with big non-institutional "
            "money at <b>45.19x</b>, retail 9.71x. <strong>That is a different issue from the one "
            "described here twenty-four hours ago</strong>, and it is worth saying plainly rather "
            "than quietly updating a number: a book that goes from three times to nearly eighteen "
            "on its closing day was carried by institutional and HNI money arriving at the bell, "
            "which is the normal shape and not a scandal — but it does mean <b>no reading taken "
            "before the close was worth acting on.</b> "
            "<strong>The premium went the other way.</strong> ₹14.5 at investorgain’s "
            "20-Nov 23:37 print, against ₹17 that morning, ₹18 on the 18th and ₹45 "
            "on the 13th — <b>falling on the day the book quadrupled</b>. On the ₹272 band "
            "that is 5.33%, and ~+2.7% once our measured 2.6-point overstatement comes off: about "
            "₹400 on a one-lot win, inside the error of the haircut itself. "
            "<strong>The call does not move, because the subscription was never the objection</strong> "
            "— the company is: priced above the listed-peer median on real full-year earnings "
            "while marketed at 8x, ₹341.95 Cr of litigation against net worth, and ₹270 Cr "
            "of fresh money repaying borrowings that grew ₹820 Cr to ₹952 Cr in a quarter. "
            "<b>Allotment is today and nothing was applied for, so this is a record, not a decision.</b>"
        ),
    )
    mahanadi = replace(
        mahanadi_20,
        call="SKIP as a trade — final day, and the premium is now 0.55%",
        dates="opened 19 Nov · CLOSES TODAY 23 Nov · allotment 25 Nov · listing 27 Nov",
        gmp="₹0.75 — 0.55% on ₹136 (investorgain, 20-Nov 23:37) · ₹1.8 that morning · range 0.75 low / 9.25 high · ₹25 on this board 13 Nov",
        gmp_pct=0.55,
        expected="~−2.1%",
        apply_as="retail one lot ₹14,960 — or the Coal India shareholder quota, if he holds CIL",
        horizon="closes today, allotment 25 Nov, listing 27 Nov",
        book="0.49x at 20-Nov 17:07 — QIB 1.37x, NII 0.18x, retail 0.25x, with one day left",
        flags=(("0.49x overall after two days — retail 0.25x, NII 0.18x", "fail"),
               ("QIB 1.37x is the only leg covered, and it is the leg that always turns up", "warn"),
               ("GMP ₹0.75 — the low of its own range, and below the haircut", "fail"),
               ("100% OFS — a government seller that wants the book to clear", "warn"),
               ("PAT down three years running", "fail"),
               ("debt-free: borrowings ₹2.76 Cr; EBITDA margin 43.6%", "pass")),
        note=(
            "<strong>Two days gone, one to go, and the book is still under half covered.</strong> "
            "<b>0.49x</b> at the 20-Nov 17:07 print — up from 0.38x, so it moved, but retail is "
            "<b>0.25x</b> and the non-institutional book <b>0.18x</b>. <b>QIB 1.37x is the only "
            "subscribed leg</b>, and on a ₹8,981 Cr government OFS institutional cover on the "
            "last two days is how the deal gets done, not a vote of confidence. "
            "<strong>The premium has now fallen to the bottom of its own range.</strong> ₹0.75 "
            "on a ₹136 band is <b>0.55%</b> — a fifth of our 2.6-point haircut — so "
            "expected listing is <b>about 2% below the issue price</b>. It was ₹1.8 on Friday "
            "morning and ₹25 on this board on the 13th. There is no reading of that series that "
            "makes this a listing trade. "
            "<strong>What it still is:</strong> India’s largest coal producer by volume, "
            "debt-free, 43.6% EBITDA margin, and PAT drifting ₹11,842 Cr → ₹10,825 Cr "
            "→ ₹10,698 Cr with H1 FY27 annualising ~9% lower. <b>A cash machine with "
            "shrinking earnings.</b> If he wants it he wants the dividend and he holds it for years — "
            "and the Coal India shareholder quota of up to 10% is the only real edge in applying. "
            "<strong>That is a portfolio decision and it has to be made today, because the book shuts "
            "this evening.</strong>"
        ),
    )
    foodlink = replace(
        foodlink_20,
        dates="open 26 Nov · close 30 Nov · allotment 1 Dec · listing 3 Dec (tentative)",
        gmp="₹12 (investorgain, 20-Nov 23:37) against no price band — unchanged in three prints",
        note=(
            "<strong>Still not a decision, and the clock is now short.</strong> A Mumbai "
            "luxury-catering and casual-dining operator (China Bistro, India Bistro, Art of Dum) "
            "with a UAE arm, raising ₹192 Cr fresh plus an 88.35 lakh-share OFS and opening "
            "<b>this Thursday</b>. <strong>The price band is still not set</strong>, three days "
            "out, so the ₹12 grey-market quote remains a number with no denominator — it "
            "cannot be expressed as a percentage and the haircut cannot be applied to it. It has "
            "also not moved across three prints, which is what a stale quote looks like rather "
            "than a stable one. <strong>The case has not changed either.</strong> FY26 was a good "
            "year (PAT ₹14.26 Cr → ₹29.11 Cr, RoNW 17.35%, D/E 0.43), but <b>the six "
            "months to September lost ₹16.15 Cr</b> on ₹222.18 Cr of income, with EBITDA "
            "margin down from 13.82% to 7.35%. Wedding catering is seasonal and H1 may simply be "
            "the off-season — that is the question the RHP has to answer before anything else, "
            "and SEBI approval has been in hand since November 2025. <b>Re-read when the band and "
            "the anchor book are filed</b>, which on a 26 Nov open means Tuesday or Wednesday."
        ),
    )
    integris = IPO(
        name="Integris Medtech",
        call="NO CALL — nothing is filed yet beyond the dates",
        tone="warn",
        dates="open 27 Nov · close 1 Dec · allotment 2 Dec · listing 4 Dec (tentative)",
        band="not announced",
        size="not announced",
        split="not disclosed",
        gmp="none quoted (board stamp 20-Nov 14:10)",
        gmp_pct=0.0,
        expected="n/a — no band",
        apply_as="none yet",
        horizon="not yet a decision — re-read when the RHP lands",
        book="not open",
        stats=(("price band", "not announced"),
               ("issue size", "not announced"),
               ("grey market", "nothing quoted")),
        flags=(("new to the board this weekend — mainboard, 27 Nov to 1 Dec", "warn"),
               ("no band, no size, no GMP: there is nothing here to judge", "warn")),
        note=(
            "<strong>New on the board, and listed here only so it is not missed.</strong> A mainboard "
            "issue dated 27 November to 1 December with <b>no price band, no issue size and no "
            "grey-market quote</b> as of the 20-Nov 14:10 stamp. <b>There is nothing to have an "
            "opinion about yet</b>, and an opinion offered on a name and a date would be worth "
            "exactly as much as the data behind it. It appears on this page so that the next review "
            "starts from a board that already knows about it, and it will be judged when the RHP "
            "and the band are out — which has to be this week for a 27 November open."
        ),
    )
    return [mahanadi, crystal, foodlink, integris]


IPOS_2026_11_23 = _for_nov_23()

LEAD_NOV_23 = (
    "Monday 23 November, written after the 20 November close and before the open. "
    "<strong>Mahanadi Coalfields closes today</strong> and <strong>Crystal Crop Protection allots "
    "today</strong>. <strong>The one thing on this board that genuinely changed is Crystal&rsquo;s "
    "final book: 17.68x, not the 3.07x this page carried on Friday morning.</strong> QIB 15.81x, "
    "NII 39.16x, retail 9.71x &mdash; nearly all of it arriving on the closing day, which is normal "
    "and is also why no reading taken before the close was worth acting on. "
    "<strong>Both premiums fell anyway.</strong> Crystal &#8377;14.5 (5.33%, ~+2.7% after the "
    "haircut) against &#8377;17 on Friday morning; Mahanadi &#8377;0.75 (0.55%, "
    "~&minus;2.1%) against &#8377;1.8, the low of its own range, and <b>Mahanadi&rsquo;s book is "
    "still only 0.49x with one day to run</b> &mdash; retail 0.25x. <strong>Neither call moves: "
    "AVOID Crystal on the company, SKIP Mahanadi as a trade.</strong> Applied by this service: "
    "nothing, on either. <strong>Two upcoming issues are carried without a call</strong> &mdash; "
    "Foodlink F&amp;B (26&ndash;30 Nov, band still unannounced) and <b>Integris Medtech</b>, new to "
    "the board this weekend (27 Nov&ndash;1 Dec, nothing filed but the dates). "
    "<strong>One tooling note, repeated for the sixth night:</strong> <code>show_ipos</code> still "
    "cannot read its source, so this board was rebuilt by hand from the web, and the machine-built "
    "IPO section higher up the report still falsely claims no mainboard issue is open."
)

FOOTNOTE_NOV_23 = (
    "<strong>Every figure here is a close, and carries the stamp it was read at.</strong> Premiums "
    "are investorgain&rsquo;s <b>20-Nov 23:37</b> print; Mahanadi&rsquo;s book is the <b>20-Nov "
    "17:07</b> figure with one day still to run, and Crystal&rsquo;s is the <b>20-Nov 17:55</b> "
    "final. <b>No price on this page is a live price</b>, and none should be read as one on Monday "
    "morning. <strong>Friday&rsquo;s correction, stated rather than buried:</strong> this board "
    "carried Crystal at 3.07x and then 3.08x, both of which were end-of-day-two readings; the "
    "issue finished at <b>17.68x</b>. The earlier numbers were not wrong when written and were "
    "labelled not final &mdash; but the gap between them and the close is the reason a part-day "
    "subscription figure is never a reason to apply. "
    "<strong>Haircut applied, and said:</strong> expected-listing figures are the quoted GMP% less "
    "the <b>2.6-point</b> overstatement our own backtest measured &mdash; Crystal 5.33% &rarr; ~+2.7%, "
    "Mahanadi 0.55% &rarr; ~&minus;2.1%. Foodlink and Integris have no band, so no percentage and no "
    "haircut are quoted for either. <strong>Static facts &mdash; bands, dates, splits, P/E, "
    "litigation &mdash; are carried forward from the 20 November cards rather than re-entered</strong>, "
    "so a correction to one corrects every day after it. <strong>One more name is on the board and "
    "is not given a card:</strong> <b>Monomark Engineering</b>, mainboard, with no dates, no price "
    "and no grey-market quote at its 20-Nov 12:10 stamp &mdash; recorded here so that it is tracked, "
    "not judged. <strong>One source only:</strong> investorgain. Chittorgarh returned no IPO data "
    "on this pass, so nothing on this page is cross-checked against a second board."
)


def _for_nov_23_0930() -> list[IPO]:
    """The 09:30 open-slot pass over the overnight page. What moved: the
    overnight premiums (investorgain 23-Nov 07:37), Mahanadi's book cross-checked
    against Chittorgarh, and Monomark Engineering, which now has dates and a
    premium and gets a card. Static facts stay on the cards this derives from."""
    mahanadi_23, crystal_23, foodlink_23, integris_23 = _for_nov_23()
    mahanadi = replace(
        mahanadi_23,
        gmp="₹0.7 — 0.51% on ₹136 (investorgain, 23-Nov 07:37; range 0.70 low / 9.25 high) · ₹0.75 on the 20th close · ₹25 on this board 13 Nov",
        gmp_pct=0.51,
        expected="~−2.1%",
        book="0.49x at 20-Nov 17:06 (Chittorgarh and investorgain agree) — END OF DAY TWO, not final; day three is bidding now",
        note=(
            mahanadi_23.note
            + " <strong>09:30 update:</strong> the premium slipped again, to ₹0.7 at investorgain’s "
            "23-Nov 07:37 print — 0.51% on ₹136, the floor of its own range — so ~−2.1% after the "
            "2.6-point haircut, unchanged in substance. The book figure is now <b>cross-checked</b>: "
            "Chittorgarh’s subscription page also reads <b>0.49x as of 20-Nov 17:06</b>, retail 0.25x. "
            "<b>That is the end-of-day-two number and it is not final</b> — today is the closing session "
            "and the closing book is the midday pass’s number. Crystal went from 3.07x to 17.68x on its "
            "last day, so do not read 0.49x as the answer either way. The call does not move: "
            "<b>SKIP as a trade</b>; the only case for applying is a years-long dividend holding via the "
            "Coal India shareholder quota, and that decision has to be his before the book shuts tonight."
        ),
    )
    crystal = replace(
        crystal_23,
        gmp="₹14.5 — 5.33% on ₹272 (investorgain, 23-Nov 07:37, unchanged from the 20-Nov 23:37 print) · ₹45 peak 13 Nov",
        note=(
            crystal_23.note
            + " <strong>09:30 update:</strong> the premium held at ₹14.5 on the 23-Nov 07:37 print, so "
            "~+2.7% after the haircut. Allotment is today, listing Thursday 26 Nov. Nothing changes."
        ),
    )
    foodlink = replace(
        foodlink_23,
        gmp="₹12 (investorgain, 23-Nov 07:37) against no confirmed band — unchanged in four prints",
        note=(
            foodlink_23.note
            + " <strong>09:30 update:</strong> the band is <b>still not confirmed</b>. One aggregator "
            "(ipomarket, reviewed 19 Nov) reports a <i>tentative</i> ₹180–191 band and gives dates of "
            "25–27 Nov, against investorgain’s and Zerodha’s 26–30 Nov. Two sources disagree on the dates "
            "and only one, unofficial, gives a band, so <b>no percentage is computed</b>: if ₹191 were "
            "right, ₹12 would be about 6.3%, ~+3.7% after the haircut — written here only so the order "
            "of magnitude is on record, not as a figure to act on. Still NO CALL."
        ),
    )
    integris = replace(
        integris_23,
        gmp="none quoted (investorgain stamp 23-Nov 05:55)",
        note=(
            integris_23.note
            + " <strong>09:30 update:</strong> still no band, size or premium at the 23-Nov 05:55 stamp."
        ),
    )
    monomark = IPO(
        name="Monomark Engineering (India)",
        call="NO CALL — dates and a premium, but no price band",
        tone="warn",
        dates="open 2 Dec · close 4 Dec · allotment 7 Dec · listing 9 Dec (investorgain, tentative)",
        band="not announced",
        size="fresh issue of up to 2.70 crore shares (no OFS), ₹10 face value",
        split="fresh only",
        gmp="₹23 (investorgain, 23-Nov 07:37) against no price band",
        gmp_pct=0.0,
        expected="n/a — no band",
        apply_as="none yet — re-read when the RHP and band are filed",
        horizon="not yet a decision",
        book="not open",
        stats=(("issue", "fresh, up to 2.70 crore shares"),
               ("lead manager · registrar", "Holani Consultants · Bigshare Services"),
               ("price band", "not announced")),
        flags=(("now dated 2–4 Dec on investorgain; first seen undated on the 20th", "warn"),
               ("₹23 premium quoted with no band — no denominator", "warn"),
               ("lead manager is a small-issue house; check the RHP before anything", "warn")),
        note=(
            "<strong>Promoted from a footnote to a card</strong> because it now has dates and a "
            "grey-market quote. Investorgain’s 23-Nov 07:37 board shows a mainboard issue opening "
            "<b>2 December</b>, closing 4 December, listing 9 December, with a <b>₹23 premium</b> — and "
            "<b>no price band</b>, so ₹23 is not a percentage and no haircut can be applied. Brokers’ IPO "
            "pages (Kotak Neo, Bajaj Broking, Angel One, Chittorgarh) still show the band and dates as "
            "TBA and describe a fresh issue of up to 2.70 crore shares managed by Holani Consultants. "
            "<b>There is nothing here to have a view on yet</b>; it is carried so the next review starts "
            "from a board that already knows it is coming."
        ),
    )
    return [mahanadi, crystal, foodlink, integris, monomark]


IPOS_2026_11_23_0930 = _for_nov_23_0930()

LEAD_NOV_23_0930 = (
    LEAD_NOV_23
    + " <strong>Re-written at 09:30 on 23 November</strong> with investorgain&rsquo;s 23-Nov 07:37 "
    "print: Mahanadi &#8377;0.7 (0.51%, ~&minus;2.1% after the haircut), Crystal &#8377;14.5 "
    "(5.33%, ~+2.7%, unchanged), Foodlink &#8377;12 against no confirmed band. <strong>No call "
    "moves.</strong> Mahanadi&rsquo;s 0.49x is now confirmed by Chittorgarh as well, and it is "
    "<b>the end-of-day-two figure &mdash; today&rsquo;s closing book is not in yet</b>. "
    "<strong>One issue gets a card:</strong> Monomark Engineering, now dated 2&ndash;4 Dec with a "
    "&#8377;23 premium and still no band &mdash; NO CALL."
)

FOOTNOTE_NOV_23_0930 = (
    FOOTNOTE_NOV_23
    + " <strong>09:30 figures:</strong> premiums are investorgain&rsquo;s <b>23-Nov 07:37</b> print. "
    "Mahanadi&rsquo;s book, <b>0.49x at 20-Nov 17:06</b>, is now read on two boards (investorgain and "
    "Chittorgarh) and is <b>mid-issue, not final</b> &mdash; the closing figure belongs to the 15:40 "
    "pass. Haircut applied: Mahanadi 0.51% &rarr; ~&minus;2.1%, Crystal 5.33% &rarr; ~+2.7%. "
    "Foodlink, Integris and Monomark have no confirmed band, so no percentage and no haircut are "
    "quoted for any of them; a tentative Foodlink band of &#8377;180&ndash;191 from one aggregator is "
    "noted on its card and not used. <strong>The machine-built IPO section above still says no "
    "mainboard issue is open or upcoming. It is wrong:</strong> Mahanadi closes today and three are "
    "dated."
)


def _for_nov_25() -> list[IPO]:
    """Wednesday 25 November, written overnight after the 23 November close —
    Tuesday the 24th was a market holiday, so nothing on the Indian tape moved,
    but the IPO board did. What changed: Mahanadi's FINAL book and a premium that
    has gone to zero, Crystal's premium turning back up the day before it lists,
    and Foodlink finally getting a confirmed price band. Derived from the 23 Nov
    09:30 cards so the static facts stay in one place."""
    mahanadi_23, crystal_23, foodlink_23, integris_23, monomark_23 = _for_nov_23_0930()
    mahanadi = replace(
        mahanadi_23,
        call="SKIP as a trade — the book closed at 1.52x and the premium has gone to zero",
        dates="opened 19 Nov · closed 23 Nov · allotment TODAY 25 Nov · listing 27 Nov",
        gmp="₹0 — 0.00% on ₹136 (investorgain, 24-Nov 20:02; range 0 low / 9.25 high) · ₹0.7 on the 23rd · ₹25 on this board 13 Nov",
        gmp_pct=0.0,
        expected="~−2.6%",
        apply_as="closed — nothing was applied for by this service",
        horizon="allotment today, listing Friday 27 Nov",
        book="FINAL 1.52x (investorgain, post-close) — against 0.49x at the end of day two",
        flags=(("final book 1.52x — it cleared, and only just", "warn"),
               ("GMP ₹0 at the 24-Nov 20:02 print — the floor of its own range", "fail"),
               ("100% OFS — a government seller that wanted the book to clear", "warn"),
               ("PAT down three years running", "fail"),
               ("debt-free: borrowings ₹2.76 Cr; EBITDA margin 43.6%", "pass")),
        note=(
            "<strong>It got done, and barely.</strong> The book finished at <b>1.52x</b> — from "
            "0.49x at the end of day two, so the last day did the work here too, exactly as it did "
            "for Crystal. On a ₹8,981 Cr government offer-for-sale, 1.52x is the arithmetic of a "
            "deal clearing rather than a deal wanted. "
            "<strong>The premium has gone to zero.</strong> ₹0 at investorgain's 24-Nov 20:02 print, "
            "against ₹0.7 on Monday morning, ₹0.75 on Friday and ₹25 on this board on the 13th. "
            "Zero is the bottom of its own quoted range, and after our measured 2.6-point haircut "
            "the expected listing is <b>about 2.6% below the issue price</b>. "
            "<strong>Allotment is today and listing is Friday.</strong> Nothing was applied for by "
            "this service, so this is a record and not a decision — but it is the right record to "
            "keep: a 0.49x mid-issue reading would have been read as a failure, and it was not one; "
            "a ₹25 premium on the 13th would have been read as a listing pop, and that was not one "
            "either. <b>Neither number predicted the other.</b> What has not changed is the company: "
            "India's largest coal producer by volume, debt-free, 43.6% EBITDA margin, and PAT "
            "drifting ₹11,842 Cr → ₹10,825 Cr → ₹10,698 Cr. A cash machine with shrinking earnings, "
            "which is a dividend holding or nothing."
        ),
    )
    crystal = replace(
        crystal_23,
        call="AVOID on the company — it lists TOMORROW and the premium has turned back up",
        dates="opened 18 Nov · closed 20 Nov · allotted 23 Nov · LISTS TOMORROW 26 Nov",
        gmp="₹18 — 6.62% on ₹272 (investorgain, 24-Nov 20:02; ipowatch agrees at +₹18) · ₹14.5 on the 23rd · ₹45 peak 13 Nov",
        gmp_pct=6.62,
        expected="~+4.0%",
        horizon="lists tomorrow, Thursday 26 Nov",
        flags=(("final book 17.68x — BHNI 45.19x, NII 39.16x, retail 9.71x", "pass"),
               ("premium recovered from ₹14.5 to ₹18 across the holiday — two boards agree", "warn"),
               ("priced above the listed-peer median on full-year earnings while marketed at 8x", "fail"),
               ("litigation ₹341.95 Cr against net worth", "fail")),
        note=(
            crystal_23.note
            + " <strong>25 November:</strong> the premium went <b>up</b> over the holiday — ₹18 at "
            "investorgain's 24-Nov 20:02 print, with ipowatch independently showing +₹18, against "
            "₹14.5 on Monday morning. On the ₹272 band that is <b>6.62%</b>, so ~<b>+4.0%</b> once "
            "the 2.6-point haircut comes off. <b>This is the first cross-checked figure this board "
            "has carried on Crystal</b>, and it is the last reading before the fact: it lists "
            "tomorrow. <strong>The call does not move and cannot</strong> — nothing was applied for, "
            "so there is no position to have a view about, and the objection was always the company "
            "and not the book. What tomorrow's open will be worth is a <b>measurement</b> we should "
            "take: a 6.62% premium that we haircut to +4.0% is a live test of the haircut itself, "
            "and the listing print is the answer. <b>It goes on the board on Thursday evening.</b>"
        ),
    )
    foodlink = replace(
        foodlink_23,
        call="LISTING-ONLY at most, one lot — NOT a holding, and HIS call",
        tone="warn",
        dates="opens TOMORROW 26 Nov · closes 30 Nov · allotment 1 Dec · listing 3 Dec",
        band="₹181 – ₹191 (CONFIRMED — the band this board has been waiting three sessions for)",
        size="₹360.76 Cr — ₹192 Cr fresh issue plus an offer-for-sale of 88,35,382 shares (~₹168.76 Cr)",
        split="fresh ₹192 Cr · OFS ₹168.76 Cr",
        gmp="₹17 — 8.90% on ₹191 (investorgain, 24-Nov 20:02; range 12 low / 17 high) · ipowatch reads +₹16 (8.38%)",
        gmp_pct=8.90,
        expected="~+6.3%",
        apply_as="retail one lot = 78 shares ≈ ₹14,898 at the ₹191 cap",
        horizon="anchor book today, opens tomorrow, lists 3 Dec",
        book="not open — anchor allocation is today, 25 Nov",
        stats=(("price band", "₹181 – ₹191"),
               ("lot size", "78 shares ≈ ₹14,898 at the cap"),
               ("issue size", "₹360.76 Cr (fresh ₹192 Cr + OFS ₹168.76 Cr)"),
               ("grey market", "₹17 — 8.90% (investorgain 24-Nov 20:02)")),
        flags=(("band confirmed at ₹181–191 — the denominator finally exists", "pass"),
               ("premium ₹17, the HIGH of its own range, and rising on both boards", "pass"),
               ("H1 FY27 lost ₹16.15 Cr on ₹222.18 Cr of income", "fail"),
               ("EBITDA margin fell 13.82% → 7.35% in those six months", "fail"),
               ("nearly half the raise is an exit for existing holders, not money for the business", "warn")),
        note=(
            "<strong>The band is confirmed, so for the first time this issue can be judged.</strong> "
            "₹181–191, ₹360.76 Cr in total, a lot of 78 shares — about <b>₹14,898</b> at the cap. "
            "The anchor book is allocated today and it opens tomorrow. The grey-market quote is "
            "₹17 at investorgain's 24-Nov 20:02 print, which on ₹191 is <b>8.90%</b>, or ~<b>+6.3%</b> "
            "after our 2.6-point haircut; ipowatch reads ₹16 (8.38%) — close enough that the two "
            "boards agree, and <b>it is the high end of its own range, not a stale quote</b>, which "
            "is the opposite of what this card said three times last week. "
            "<strong>The objection has not been answered and it is a real one.</strong> FY26 was a "
            "good year — PAT ₹14.26 Cr → ₹29.11 Cr, RoNW 17.35%, D/E 0.43 — but <b>the six months to "
            "September lost ₹16.15 Cr</b> on ₹222.18 Cr of income, with the EBITDA margin halving "
            "from 13.82% to 7.35%. Wedding and banquet catering is genuinely seasonal and the "
            "December-to-February half is where the money is made, so that loss may be the off-season "
            "rather than the business. <b>It may equally not be</b>, and nothing published so far "
            "settles it. On top of that, ₹168.76 Cr of the ₹360.76 Cr is selling shareholders taking "
            "money out. "
            "<strong>So: a listing trade, if he wants one, and explicitly not a holding.</strong> "
            "One lot, ₹14,898, against an expected ~+6.3% that is itself a haircut estimate — call it "
            "roughly ₹900 if the premium holds and a real loss if it does not, because there is no "
            "current-year profit underneath to catch it. <b>That is a judgement about ₹15,000, and it "
            "is his to make, not this page's.</b> The book runs to 30 November, so the decision is not "
            "due tonight — but the anchor allocation lands today and will tell us more than any "
            "grey-market quote will."
        ),
    )
    integris = replace(
        integris_23,
        call="NO CALL — it opens on Friday and the band is still not out",
        dates="opens 27 Nov · closes 1 Dec · allotment 2 Dec · listing 4 Dec",
        gmp="none quoted (investorgain stamp 25-Nov 05:55 — the oldest stamp on this board)",
        note=(
            integris_23.note
            + " <strong>25 November:</strong> still <b>no band, no size and no premium</b>, and the "
            "investorgain row carries a <b>24-Nov 05:55</b> stamp — older than every other row on the "
            "board, which usually means nothing has been filed rather than that the board is stale. "
            "<b>It opens in two days.</b> If the RHP and the band are not out by tomorrow evening this "
            "becomes a judgement made on nothing, and the honest answer in that case is to let it go: "
            "an issue that will not show its price until the eve of its own open is not one that has to "
            "be taken."
        ),
    )
    monomark = replace(
        monomark_23,
        gmp="₹23 (investorgain and ipowatch, 24-Nov) against no price band — unchanged for three prints",
        note=(
            monomark_23.note
            + " <strong>25 November:</strong> unchanged — ₹23 on both boards, <b>still no band</b>, "
            "so still no denominator and still nothing to have a view on. Dates hold at 2–4 December, "
            "allotment 7 December, listing 9 December."
        ),
    )
    siddhivinayak = IPO(
        name="Shree Siddhivinayak Greentech Industries",
        call="NO CALL — an SME issue, and this service does not trade SME listings",
        tone="warn",
        dates="opens TODAY 25 Nov · closes 27 Nov · allotment 30 Nov · listing 2 Dec (NSE Emerge)",
        band="₹130 – ₹142",
        size="₹93.66 Cr",
        split="not disclosed on the boards read",
        gmp="the two boards disagree: ipowatch +₹10 (7.04%), investorgain ₹20 (14.08% on ₹142)",
        gmp_pct=0.0,
        expected="not computed — the two sources differ by a factor of two",
        apply_as="SME lot of 1,000 shares ≈ ₹1,42,000 at the cap — an order of magnitude above a mainboard lot",
        horizon="not a decision for this book",
        book="opens today",
        stats=(("exchange", "NSE Emerge (SME)"),
               ("price band", "₹130 – ₹142"),
               ("lot size", "1,000 shares ≈ ₹1,42,000 at the cap"),
               ("issue size", "₹93.66 Cr")),
        flags=(("SME board — outside what this service reviews or applies for", "warn"),
               ("minimum application ≈ ₹1.42 L, against ~₹15,000 on a mainboard lot", "fail"),
               ("GMP quoted at ₹10 on one board and ₹20 on the other — no reliable figure", "fail")),
        note=(
            "<strong>Carried so the board is complete, not because it is a candidate.</strong> It opens "
            "today on <b>NSE Emerge</b>, which is the SME platform, and the mandate this page works to "
            "is mainboard issues. The reason is not snobbery about small companies: an SME lot is "
            "<b>1,000 shares, about ₹1.42 lakh</b> at the ₹142 cap, so a single application is roughly "
            "ten times a mainboard one and sits in the same size bracket as a real equity position — "
            "with a fraction of the disclosure and none of the liquidity. "
            "<strong>And the premium is not even agreed.</strong> ipowatch prints +₹10 (7.04%); "
            "investorgain prints ₹20 (14.08%). <b>When two boards differ by a factor of two the figure "
            "is not usable</b>, and no haircut applied to it would mean anything. "
            "<b>No call, and it will not be applied for.</b>"
        ),
    )
    return [foodlink, crystal, mahanadi, integris, monomark, siddhivinayak]


IPOS_2026_11_25 = _for_nov_25()

LEAD_NOV_25 = (
    "Wednesday 25 November, written overnight. <strong>Tuesday was a market holiday "
    "(Prakash Gurpurb Sri Guru Nanak Dev), so the Indian tape has not moved since Monday&rsquo;s "
    "close &mdash; but this board has.</strong> Three things changed over the holiday. "
    "<strong>Foodlink F&amp;B finally has a price band: &#8377;181&ndash;191</strong>, &#8377;360.76 Cr, "
    "lot of 78 (&asymp;&#8377;14,898), anchor book today and the issue opens <b>tomorrow</b>. Its "
    "premium is &#8377;17 &mdash; <b>8.90%, the high of its own range, and rising on both boards</b> "
    "&mdash; which is ~+6.3% after our 2.6-point haircut. The objection is unchanged and still "
    "unanswered: <b>the six months to September lost &#8377;16.15 Cr</b>. So the call is "
    "<strong>LISTING-ONLY at most, one lot, and explicitly not a holding &mdash; and it is his "
    "decision, not this page&rsquo;s.</strong> "
    "<strong>Crystal Crop Protection lists tomorrow</strong> and its premium turned back <b>up</b> "
    "across the holiday, &#8377;14.5 &rarr; &#8377;18 (6.62%, ~+4.0%), with ipowatch and investorgain "
    "agreeing for the first time. Nothing was applied for; the listing print is a free test of our "
    "own haircut and will be recorded. "
    "<strong>Mahanadi Coalfields closed at 1.52x</strong> &mdash; it cleared, from 0.49x at the end of "
    "day two &mdash; and its premium is now <b>&#8377;0</b>, so ~&minus;2.6% expected. Allotment is "
    "today, listing Friday. SKIP stands. "
    "<strong>Integris Medtech opens on Friday with no band filed</strong> &mdash; NO CALL, and if the "
    "band is not out by tomorrow evening it should simply be let go. <b>Monomark</b> (2&ndash;4 Dec, "
    "&#8377;23, no band) is unchanged, and <b>Shree Siddhivinayak Greentech</b> opens today on NSE "
    "Emerge &mdash; an SME issue with a &#8377;1.42 L lot and two boards quoting premiums that differ "
    "by a factor of two. NO CALL on either."
)

FOOTNOTE_NOV_25 = (
    "<strong>Every premium on this page is the 24 November evening print, and none of them is live.</strong> "
    "The stamps: investorgain <b>24-Nov 20:02</b> for Mahanadi, Crystal, Foodlink, Monomark and "
    "Siddhivinayak, and <b>24-Nov 05:55</b> for Integris, which is the oldest row on the board. "
    "ipowatch&rsquo;s board carries a 24 November date without a time. <b>Markets were shut on the "
    "24th</b>, so these are the freshest figures that exist &mdash; but the grey market itself does "
    "trade through a holiday, which is exactly why Crystal&rsquo;s premium could move from "
    "&#8377;14.5 to &#8377;18 with no session in between. "
    "<strong>Cross-checked where it was possible, and said where it was not:</strong> Crystal "
    "(&#8377;18 on both boards), Foodlink (&#8377;17 against &#8377;16 &mdash; close enough to agree) "
    "and Monomark (&#8377;23 on both) are read on two boards. Mahanadi&rsquo;s final 1.52x is "
    "investorgain only. Siddhivinayak is read on two boards and <b>they disagree by a factor of two</b>, "
    "so no figure is used for it at all. "
    "<strong>Haircut applied, and said:</strong> expected-listing figures are the quoted GMP% less the "
    "<b>2.6-point</b> overstatement our own backtest measured &mdash; Foodlink 8.90% &rarr; ~+6.3%, "
    "Crystal 6.62% &rarr; ~+4.0%, Mahanadi 0.00% &rarr; ~&minus;2.6%. Integris and Monomark have no "
    "band, so no percentage and no haircut are quoted for either. "
    "<strong>Static facts &mdash; splits, P/E, litigation, the H1 numbers &mdash; are carried forward "
    "from the 23 November cards rather than re-entered</strong>, so a correction to one corrects every "
    "day after it. <strong>One tooling note, repeated:</strong> <code>show_ipos</code> still cannot "
    "read its source, so this board was rebuilt by hand from the web, and <b>the machine-built IPO "
    "section higher up the report still falsely claims no mainboard issue is open or upcoming</b> "
    "&mdash; two open this week."
)


def _for_nov_25_0930() -> list[IPO]:
    """25 November, 09:30 open-slot pass over the overnight page. Re-read on
    investorgain's 25-Nov morning stamps and cross-checked on ipowatch. What
    moved: Foodlink's premium went ₹17 → ₹21 the evening before it opens,
    Monomark got a band (₹60–65) and the two boards split on its premium, and
    Matangi Rubber — a dated mainboard issue the overnight page left off — gets
    its first card. Derived from the overnight cards so the static facts stay
    in one place."""
    foodlink_o, crystal_o, mahanadi_o, integris_o, monomark_o, siddhivinayak_o = _for_nov_25()
    foodlink = replace(
        foodlink_o,
        gmp="₹21 — 10.99% on ₹191 (investorgain, 24-Nov 22:02; ipowatch +₹21 agrees) · ₹17 at 20:02 · range 12 low / 21 high",
        gmp_pct=10.99,
        expected="~+8.4%",
        stats=(("price band", "₹181 – ₹191"),
               ("lot size", "78 shares ≈ ₹14,898 at the cap"),
               ("issue size", "₹360.76 Cr (fresh ₹192 Cr + OFS ₹168.76 Cr)"),
               ("grey market", "₹21 — 10.99% (two boards agree)"),
               ("odds above issue", "about 3 in 4 — a judgement, not a measured rate")),
        flags=(("band confirmed at ₹181–191", "pass"),
               ("premium ₹21 — up ₹4 in two hours, the top of its range, two boards agree", "pass"),
               ("H1 FY27 lost ₹16.15 Cr on ₹222.18 Cr of income", "fail"),
               ("EBITDA margin fell 13.82% → 7.35% in those six months", "fail"),
               ("nearly half the raise is an exit for existing holders", "warn")),
        note=(
            foodlink_o.note
            + " <strong>09:30, 25 November:</strong> the premium moved again after the overnight page "
            "was written — <b>₹21</b> at investorgain's 24-Nov 22:02 print, and ipowatch shows the same "
            "+₹21 this morning. On ₹191 that is <b>10.99%</b>, ~<b>+8.4%</b> after the 2.6-point haircut. "
            "<strong>Odds, said as odds: about 3 in 4 that it lists above ₹191</strong> — a judgement from "
            "an ~8% haircut-adjusted premium, not a measured rate, and the spread around it is wider "
            "than the haircut. One retail lot is worth roughly <b>₹1,250</b> if the premium holds. "
            "<strong>Why retail and not sHNI:</strong> an sHNI bid starts near ₹2 L — about fourteen "
            "lots of exposure to a company whose latest half-year lost money, on a grey-market quote. "
            "<b>The call does not move</b>: a rising premium is the crowd's view of the listing, not an "
            "answer to the H1 loss. Still listing-only at most, still his decision, and the book runs "
            "to 30 November."
        ),
    )
    crystal = replace(
        crystal_o,
        gmp="₹19 — 6.99% on ₹272 (investorgain, 24-Nov 22:02; ipowatch +₹19 agrees) · ₹18 at 20:02",
        gmp_pct=6.99,
        expected="~+4.4%",
        note=(
            crystal_o.note
            + " <strong>09:30:</strong> one more rupee overnight — ₹19 on both boards, 6.99%, ~+4.4% "
            "after the haircut. It lists tomorrow; the call stands and the print gets recorded."
        ),
    )
    mahanadi = replace(
        mahanadi_o,
        gmp="₹0 — 0.00% on ₹136 (investorgain 25-Nov morning; ipowatch ₹0 agrees) · range 0 / 9.25",
        note=(
            mahanadi_o.note
            + " <strong>09:30:</strong> unchanged at ₹0 on both boards. Allotment today, listing Friday."
        ),
    )
    monomark = replace(
        monomark_o,
        call="NO CALL — the band is out (₹60–65) but the two boards now disagree on the premium",
        band="₹60 – ₹65 (ipowatch and investorgain; Chittorgarh still blank)",
        size="2,70,00,000 fresh shares ≈ ₹175.5 Cr at ₹65 (our arithmetic, not a published figure)",
        split="fresh issue only, no OFS",
        gmp="the boards split: investorgain ₹17 (25-Nov 08:37, down from ₹23) · ipowatch +₹23",
        gmp_pct=0.0,
        expected="not computed — ₹17 vs ₹23 is 26.2% vs 35.4% on ₹65",
        stats=(("price band", "₹60 – ₹65"),
               ("issue", "2.70 Cr fresh shares, no OFS"),
               ("FY26", "PAT ₹25.90 Cr on ₹564.74 Cr income"),
               ("Q1 FY27", "PAT ₹3.02 Cr on ₹142.82 Cr — a 2.1% margin")),
        flags=(("band finally out, on two boards", "pass"),
               ("premium ₹17 on one board, ₹23 on the other", "fail"),
               ("investorgain cut it ₹23 → ₹17 on the first print after the band", "warn"),
               ("Q1 net margin 2.1%", "warn")),
        note=(
            monomark_o.note
            + " <strong>09:30 on 25 November it was given a band — ₹60–65</strong> on ipowatch, with "
            "investorgain using the same ₹65 cap. Chittorgarh's page still shows it blank. The first "
            "print after the band came out <b>cut the premium from ₹23 to ₹17</b> on investorgain, "
            "while ipowatch still shows +₹23. On ₹65 those are 26.2% and 35.4%, so <b>the haircut "
            "would be applied to a number nobody agrees on</b>, and none is quoted. The business "
            "underneath is thin: FY26 PAT ₹25.90 Cr on ₹564.74 Cr of income, and Q1 FY27 ₹3.02 Cr on "
            "₹142.82 Cr, a 2.1% margin. It opens 2 December. <b>NO CALL until the two boards agree "
            "on the premium</b>; the next pass looks again."
        ),
    )
    matangi = IPO(
        name="Matangi Rubber",
        call="PROVISIONAL — one retail lot for the listing, decided on day 3 against the book",
        tone="warn",
        dates="opens 1 Dec · closes 3 Dec · allotment 4 Dec · listing 8 Dec (BSE, NSE)",
        band="₹163 – ₹172",
        size="₹125.16 Cr — 57,61,831 fresh shares (≈ ₹99.1 Cr) plus OFS of 15,15,150 (≈ ₹26.1 Cr)",
        split="fresh ≈ ₹99.1 Cr · OFS ≈ ₹26.1 Cr",
        gmp="₹21.5 — 12.50% on ₹172 (investorgain, 25-Nov 08:37; ipowatch +₹21 agrees) · flat since 23-Nov 18:37",
        gmp_pct=12.50,
        expected="~+9.9%",
        apply_as="retail one lot = 87 shares ≈ ₹14,964 at the cap",
        horizon="listing only — 8 Dec",
        book="not open — opens 1 Dec",
        stats=(("price band", "₹163 – ₹172"),
               ("lot size", "87 shares ≈ ₹14,964"),
               ("P/E", "17.6 pre · 19.2 post (FY26 / annualised Q1)"),
               ("post-issue m-cap", "≈ ₹492 Cr"),
               ("borrowings", "₹106.98 Cr against net worth ₹134.12 Cr"),
               ("odds above issue", "about 3 in 4 — a judgement, not a measured rate")),
        flags=(("premium 12.50%, two boards agree", "pass"),
               ("FY26 PAT ₹22.33 Cr, +11%, on income +24%; EBITDA margin 27%", "pass"),
               ("PAT jumped ₹4.81 Cr → ₹20.03 Cr in one year (FY24 → FY25)", "warn"),
               ("₹45 Cr of ₹72.49 Cr net proceeds repays debt", "warn"),
               ("debt/equity 0.80; promoters 81.11% pre-issue", "warn")),
        note=(
            "<strong>First card for this issue, and it should have been on the overnight page.</strong> "
            "It has been on investorgain as a dated mainboard issue since the 23rd and was left off. "
            "Matangi makes tyres, tyre flaps, tubes and rubber compounds for two- and three-wheelers "
            "(incorporated 2004). The band is <b>₹163–172</b> and a lot is <b>87 shares, about "
            "₹14,964</b>. The premium is <b>₹21.5 = 12.50%</b> on investorgain and +₹21 on ipowatch, "
            "flat for three prints, so ~<b>+9.9%</b> once our 2.6-point haircut comes off. "
            "<strong>The numbers are reasonable and one of them is odd.</strong> FY26 income ₹132.22 Cr "
            "(+24%), PAT ₹22.33 Cr (+11%), EBITDA margin 27%, and P/E 17.6 pre-issue and 19.2 post — not "
            "rich for that. But PAT went from <b>₹4.81 Cr to ₹20.03 Cr in a single year</b> (FY24 to "
            "FY25), and FY24 is standalone while later years are consolidated, so part of that jump may "
            "be the basis changing rather than the business. Borrowings are ₹106.98 Cr against ₹134.12 Cr "
            "of net worth, and ₹45 Cr of the ₹72.49 Cr net proceeds goes to repay loans. "
            "<strong>Odds, said as odds: about 3 in 4 that it lists above ₹172</strong>. That is a "
            "judgement from a ~10% haircut-adjusted premium, not a measured rate. One lot is worth "
            "roughly ₹1,480 if the premium holds. "
            "<strong>Retail, not sHNI:</strong> a ₹125 Cr issue with a ₹99 Cr fresh slice is small, and "
            "an sHNI bid of about ₹2 L is a real position in a ₹492 Cr tyre-flap maker on a grey-market "
            "quote. <b>Provisional, and decided on day 3</b> (3 Dec) against the closing book: QIB "
            "comfortably subscribed and the premium still at or above 10%, or it is skipped. His call "
            "either way."
        ),
    )
    integris = replace(
        integris_o,
        note=(
            integris_o.note
            + " <strong>09:30:</strong> still nothing — ipowatch lists the band as ₹0 / TBA and "
            "investorgain quotes no premium. Two days to open."
        ),
    )
    siddhivinayak = replace(
        siddhivinayak_o,
        gmp="₹20 — 14.08% on ₹142 on both boards this morning (ipowatch was +₹10 overnight)",
        note=(
            siddhivinayak_o.note
            + " <strong>09:30 on 25 November:</strong> ipowatch printed +₹20 too, so the two boards agreed that "
            "morning. That does not change anything: it is an SME issue and it is not applied for."
        ),
    )
    return [foodlink, matangi, crystal, mahanadi, monomark, integris, siddhivinayak]


IPOS_2026_11_25_0930 = _for_nov_25_0930()

LEAD_NOV_25_0930 = (
    LEAD_NOV_25
    + " <strong>Re-written at 09:30 on 25 November</strong> on investorgain&rsquo;s morning stamps, "
    "cross-checked on ipowatch. <strong>Foodlink&rsquo;s premium rose again, &#8377;17 &rarr; "
    "&#8377;21</strong> (10.99%, ~+8.4%), with both boards agreeing. The call does not move. "
    "<strong>Matangi Rubber gets its first card.</strong> It is a dated mainboard issue (1&ndash;3 Dec, "
    "&#8377;163&ndash;172, &#8377;21.5 = 12.50%, ~+9.9%) that the overnight page missed. The call is "
    "PROVISIONAL, one retail lot, decided on day 3. "
    "<strong>Monomark has a band, &#8377;60&ndash;65, and the boards now split on its premium</strong> "
    "(&#8377;17 against &#8377;23), so it stays NO CALL. Crystal is &#8377;19 the day before it lists. "
    "Mahanadi is still &#8377;0."
)

FOOTNOTE_NOV_25_0930 = (
    FOOTNOTE_NOV_25
    + " <strong>09:30 figures:</strong> investorgain&rsquo;s detail pages carry <b>25-Nov 09:02</b> "
    "page stamps. The underlying prints are <b>24-Nov 22:02</b> for Foodlink and Crystal and "
    "<b>25-Nov 08:37</b> for Matangi and Monomark. ipowatch is dated 25 November without a time. "
    "<b>No subscription figure on this page is live</b>: nothing open here is a mainboard issue, and "
    "the only book figures are Mahanadi&rsquo;s and Crystal&rsquo;s, which are final. "
    "<strong>Haircut applied, and said:</strong> Foodlink 10.99% &rarr; ~+8.4%, Matangi 12.50% "
    "&rarr; ~+9.9%, Crystal 6.99% &rarr; ~+4.4%, Mahanadi 0% &rarr; ~&minus;2.6%. None is applied "
    "to Monomark, where the boards disagree, or to Integris, which has no band. "
    "Matangi&rsquo;s band, lot, split and financials are from Chittorgarh&rsquo;s detail page "
    "(restated consolidated; FY24 standalone). "
    "<strong>The &ldquo;about 3 in 4&rdquo; odds are judgements, not measurements</strong>: the "
    "backtest gives the bias (2.6 pts) and the fit (r = 0.87), not a hit rate at a given premium. "
    "The machine-built IPO section above still says no mainboard issue is open or upcoming. "
    "<b>Five are dated.</b>"
)


def _for_nov_26() -> list[IPO]:
    """Thursday 26 November, written overnight on investorgain's 25-Nov 23:37
    prints and cross-checked on ipowatch. What moved: Foodlink OPENS today and
    the two boards have come apart on it (₹18 against ₹27) the night before it
    does, Matangi's premium jumped ₹21.5 → ₹27 on one board while the other
    stayed at ₹21, Monomark's boards finally agree (₹21 on both) which lifts it
    off NO CALL, Crystal lists today, and Encube Ethicals — a dated mainboard
    issue — gets its first card. Derived from the 25 Nov 09:30 cards so the
    static facts stay in one place."""
    foodlink_o, matangi_o, crystal_o, mahanadi_o, monomark_o, integris_o, siddhivinayak_o = (
        _for_nov_25_0930()
    )
    foodlink = replace(
        foodlink_o,
        call="PROVISIONAL — one retail lot for the listing, decided on day 3 against the book",
        dates="OPENS TODAY 26 Nov · closes 30 Nov · allotment 1 Dec · listing 3 Dec (BSE, NSE)",
        gmp="the boards split: investorgain ₹18 — 9.42% on ₹191 (25-Nov 23:37) · ipowatch +₹27",
        gmp_pct=9.42,
        expected="~+6.8% on investorgain's ₹18 · ~+11.5% on ipowatch's ₹27",
        apply_as="retail one lot = 78 shares ≈ ₹14,898 at the cap",
        horizon="listing only — 3 Dec",
        book="opens today; no subscription figure exists yet",
        stats=(("price band", "₹181 – ₹191"),
               ("lot size", "78 shares ≈ ₹14,898 at the cap"),
               ("issue size", "₹360.76 Cr (fresh ₹192 Cr + OFS ₹168.76 Cr)"),
               ("anchor book", "₹162.34 Cr from 12 investors at ₹191, allotted 25 Nov"),
               ("grey market", "₹18 on one board, ₹27 on the other"),
               ("odds above issue", "about 2 in 3 — a judgement, not a measured rate")),
        flags=(("anchor book filled at the cap — ₹162.34 Cr, 12 investors", "pass"),
               ("premium fell ₹21 → ₹18 on investorgain the night before it opens", "warn"),
               ("the two boards disagree by half the premium — ₹18 against ₹27", "fail"),
               ("H1 FY27 lost ₹16.15 Cr on ₹222.18 Cr of income", "fail"),
               ("nearly half the raise is an exit for existing holders", "warn")),
        note=(
            foodlink_o.note
            + " <strong>Overnight into 26 November — it opens today.</strong> Two things changed. "
            "<b>The anchor book filled at the cap</b>: ₹162.34 Cr from twelve investors at ₹191, "
            "allotted on the 25th, with the two largest taking about 39% of it between them. That is "
            "the one fact on this card that is not a grey-market quote. <b>And the boards came "
            "apart.</b> investorgain's 25-Nov 23:37 print is <b>₹18 = 9.42%</b>, down from the ₹21 "
            "that both boards agreed on yesterday morning; ipowatch is dated the 25th and shows "
            "<b>+₹27</b>, half as much again. After our 2.6-point haircut those are ~<b>+6.8%</b> and "
            "~<b>+11.5%</b> — the lower of the two is the one this page works from. "
            "<strong>Odds, said as odds: about 2 in 3 that it lists above ₹191</strong>, cut from "
            "3 in 4 yesterday because the premium fell and the boards no longer agree. A judgement "
            "from a ~7% haircut-adjusted premium, not a measured rate. One retail lot is worth "
            "roughly ₹1,050 if investorgain's premium holds, ₹1,580 if ipowatch's does. "
            "<strong>Retail, not sHNI:</strong> an sHNI bid starts near ₹2 L of exposure to a company "
            "whose latest half-year lost ₹16.15 Cr, on a quote two boards cannot agree on. "
            "<b>PROVISIONAL, and decided on day 3</b> — Monday 30 November, against the closing book: "
            "QIB comfortably subscribed and a premium still near 10% on both boards, or it is skipped. "
            "His call either way. The first live subscription figure arrives after the market opens "
            "and this page gets it in the morning pass."
        ),
    )
    matangi = replace(
        matangi_o,
        gmp="the boards split: investorgain ₹27 — 15.70% on ₹172 (25-Nov 23:37, up from ₹21.5) · ipowatch +₹21",
        gmp_pct=15.70,
        expected="~+13.1% on investorgain's ₹27 · ~+9.6% on ipowatch's ₹21",
        flags=(("premium up ₹21.5 → ₹27 on investorgain after three flat prints", "pass"),
               ("ipowatch stayed at +₹21 — the boards disagree", "warn"),
               ("FY26 PAT ₹22.33 Cr, +11%, on income +24%; EBITDA margin 27%", "pass"),
               ("PAT jumped ₹4.81 Cr → ₹20.03 Cr in one year (FY24 → FY25)", "warn"),
               ("₹45 Cr of ₹72.49 Cr net proceeds repays debt", "warn")),
        note=(
            matangi_o.note
            + " <strong>Overnight into 26 November:</strong> investorgain's 23:37 print took it "
            "<b>₹21.5 → ₹27</b>, 15.70% on ₹172, after three flat prints; ipowatch is still at "
            "<b>+₹21</b>, 12.21%. After the haircut that is ~<b>+13.1%</b> against ~<b>+9.6%</b>, "
            "and the lower number is the one this page works from. A premium that rises a week "
            "before the issue opens is worth exactly as much as a premium that falls — nothing is "
            "committed until 1 December. <b>The call does not move:</b> provisional, one retail lot, "
            "decided on day 3 (3 Dec) against the closing book."
        ),
    )
    monomark = replace(
        monomark_o,
        call="PROVISIONAL — one retail lot for the listing, decided on day 3 against the book",
        tone="warn",
        dates="opens 2 Dec · closes 4 Dec · listing 9 Dec",
        gmp="₹21 — 32.31% on ₹65 (investorgain 25-Nov 23:37; ipowatch +₹21 agrees) · was ₹23 then ₹17",
        gmp_pct=32.31,
        expected="~+29.7%",
        apply_as="retail one lot = 225 shares ≈ ₹14,625 at the cap",
        horizon="listing only — 9 Dec",
        stats=(("price band", "₹60 – ₹65"),
               ("lot size", "225 shares ≈ ₹14,625 at the cap"),
               ("issue", "2.70 Cr fresh shares ≈ ₹175.5 Cr, no OFS"),
               ("FY26", "PAT ₹25.90 Cr on ₹564.74 Cr income"),
               ("Q1 FY27", "PAT ₹3.02 Cr on ₹142.82 Cr — a 2.1% margin"),
               ("odds above issue", "about 3 in 4 — a judgement, not a measured rate")),
        flags=(("the two boards agree at ₹21 for the first time", "pass"),
               ("a 32% premium on a 2.1% net margin is the crowd, not the business", "warn"),
               ("premium has been ₹23, then ₹17, then ₹21 in three prints", "warn"),
               ("Q1 FY27 net margin 2.1%", "warn"),
               ("fresh issue only — no selling shareholders", "pass")),
        note=(
            monomark_o.note
            + " <strong>Overnight into 26 November: the boards agree.</strong> Both print "
            "<b>₹21</b> — 32.31% on the ₹65 cap, ~<b>+29.7%</b> after the haircut. That removes the "
            "one reason this card said NO CALL, so it moves to <b>PROVISIONAL, one retail lot</b>, "
            "decided on day 3 (4 Dec) against the closing book. "
            "<strong>Read the premium with the margin beside it.</strong> A 32% quote on a company "
            "that earned ₹3.02 Cr on ₹142.82 Cr of Q1 income — a 2.1% net margin — is a statement "
            "about demand for a ₹175 Cr fresh issue, not about the business, and this premium has "
            "already been ₹23, ₹17 and ₹21 across three prints. The size of it is the risk: a 32% "
            "quote has further to fall than a 10% one if the book comes in thin. One lot is "
            "₹14,625 and worth roughly ₹4,725 if the premium holds to listing. "
            "<b>Skipped outright if QIB is not comfortably covered on day 3.</b>"
        ),
    )
    integris = replace(
        integris_o,
        call="NO CALL — it opens tomorrow and still has no published price band",
        dates="opens 27 Nov · closes 1 Dec (ipowatch)",
        note=(
            integris_o.note
            + " <strong>Overnight into 26 November: it opens tomorrow and there is still no band.</strong> "
            "ipowatch lists the dates as 27 November to 1 December and the price as TBA; investorgain "
            "carries no dates, no price and no premium for it at all, on a page stamped 25-Nov 05:55. "
            "A mainboard issue one day from opening with no published band and no quote on either "
            "board cannot be judged, and nothing is applied for on a band that does not exist. "
            "<b>NO CALL.</b> If the band and a premium appear before the open, the morning pass "
            "carries them."
        ),
    )
    encube = IPO(
        name="Encube Ethicals",
        call="NO CALL — first card; dated but priced at nothing, and nine days out",
        tone="warn",
        dates="opens 3 Dec · closes 7 Dec (ipowatch)",
        band="TBA — ipowatch's table shows ₹0, its sidebar shows TBA",
        size="not published",
        split="not published",
        gmp="₹0 — ipowatch, dated 25 Nov, trend flat · investorgain does not list it",
        gmp_pct=0.0,
        expected="not computed — there is no band to apply a premium to",
        apply_as="nothing — no band, no size, no lot",
        horizon="not decided",
        book="not open — opens 3 Dec",
        stats=(("dates", "3 – 7 December"),
               ("price band", "not published"),
               ("grey market", "₹0 on the one board that lists it")),
        flags=(("dated on ipowatch — 3 to 7 December", "pass"),
               ("no band, no issue size, no lot", "fail"),
               ("premium ₹0, and only one board carries it at all", "warn")),
        note=(
            "<strong>First card, and it is here because it is dated, not because it is judgeable.</strong> "
            "Encube Ethicals appears on ipowatch as a mainboard issue opening <b>3 December</b> and "
            "closing <b>7 December</b>, with the price band shown as ₹0 in the table and TBA in the "
            "sidebar, and a grey-market premium of <b>₹0</b> with a flat trend. investorgain does not "
            "carry it at all. "
            "<strong>A zero premium on an unpriced issue is not a bearish signal</strong> — it is the "
            "absence of a market, which is what a nine-day-out issue with no band usually has. The "
            "measured point worth remembering is the other one: across 295 listings a <b>zero</b> "
            "premium that persists to the open has averaged about <b>6.6% below the issue price</b>, "
            "so if this is still at ₹0 with a band published, that is a reason to skip rather than a "
            "reason to wait. "
            "<b>NO CALL until there is a band.</b> It goes on the page now so it is not discovered "
            "late, the way Matangi was. "
            "Two SME issues were also dated overnight and are <b>not applied for</b>: A J Packaging "
            "(1–3 Dec, ₹175–180, +₹24 on both boards) and Airpro Technology (27 Nov – 1 Dec, ₹99, "
            "+₹4 on both)."
        ),
    )
    crystal = replace(
        crystal_o,
        call="LISTS TODAY — nothing was applied for; the print gets recorded",
        dates="opened 18 Nov · closed 20 Nov · LISTS TODAY 26 Nov",
        gmp="₹17 — 6.25% on ₹272 (investorgain, 25-Nov 23:37) · was ₹19 yesterday morning, ₹18 before that",
        gmp_pct=6.25,
        expected="~+3.7%",
        horizon="listing today",
        flags=(("it lists today — the only issue on this page with a print coming", "pass"),
               ("premium slipped ₹19 → ₹17 on the last print before listing", "warn"),
               ("ipowatch has stopped carrying it", "warn")),
        note=(
            crystal_o.note
            + " <strong>Overnight into 26 November: it lists today.</strong> The last print before "
            "the open is <b>₹17 = 6.25%</b> on ₹272 (investorgain, 25-Nov 23:37), down from ₹19 "
            "yesterday morning; ipowatch has stopped carrying it. After the haircut that points to "
            "~<b>+3.7%</b>, which is inside the error of the haircut itself. "
            "<b>Nothing was applied for</b>, so there is no position and no decision here — what "
            "this card is for is the <b>record</b>: the listing print goes on the morning pass, "
            "beside what the premium said, because a haircut measured over 295 listings is only "
            "worth keeping if each new one is written down."
        ),
    )
    mahanadi = replace(
        mahanadi_o,
        dates="opened 19 Nov · closed 23 Nov · allotted 25 Nov · lists TOMORROW 27 Nov",
        gmp="₹0 — 0.00% on ₹136 (investorgain 25-Nov 23:37; ipowatch ₹0 agrees) · range 0 / 9.25",
        horizon="listing tomorrow, 27 Nov",
        note=(
            mahanadi_o.note
            + " <strong>Overnight into 26 November:</strong> still ₹0 on both boards, with its own "
            "quoted range running 0 to 9.25. It was allotted yesterday and lists tomorrow. Nothing "
            "was applied for, and the haircut on a zero premium points ~2.6% below the issue price; "
            "the measured history of persistent-zero premiums is worse than that, about 6.6% below. "
            "Friday's print gets recorded beside Crystal's."
        ),
    )
    siddhivinayak = replace(
        siddhivinayak_o,
        gmp="the boards split: investorgain ₹25 — 17.61% on ₹142 (25-Nov 23:37) · ipowatch +₹20",
        note=(
            siddhivinayak_o.note
            + " <strong>Overnight into 26 November:</strong> the agreement lasted one day — "
            "investorgain prints ₹25 (17.61%) and ipowatch +₹20 (14.08%). It changes nothing: it is "
            "an SME issue and it is not applied for."
        ),
    )
    return [foodlink, matangi, monomark, integris, encube, crystal, mahanadi, siddhivinayak]


IPOS_2026_11_26 = _for_nov_26()

LEAD_NOV_26 = (
    "<strong>Overnight into Thursday 26 November</strong>, written on investorgain&rsquo;s "
    "<b>25-Nov 23:37</b> prints and cross-checked on ipowatch. Two things define the page. "
    "<strong>Foodlink opens today</strong> &mdash; its anchor book filled at the &#8377;191 cap "
    "(&#8377;162.34 Cr, twelve investors), but its premium fell &#8377;21 &rarr; &#8377;18 on "
    "investorgain while ipowatch prints &#8377;27, so <b>the two boards disagree by half the "
    "premium on the night before it opens</b>. The call tightens to one retail lot, decided on day 3. "
    "<strong>Monomark&rsquo;s boards agree for the first time</strong> (&#8377;21 on both, 32.31% on "
    "&#8377;65), which lifts it off NO CALL to the same provisional one-lot treatment &mdash; read "
    "beside a 2.1% Q1 net margin. Matangi jumped &#8377;21.5 &rarr; &#8377;27 on one board and stayed "
    "at &#8377;21 on the other. <strong>Crystal lists today</strong> at a &#8377;17 premium and "
    "<strong>Mahanadi lists tomorrow</strong> at zero; neither was applied for, and both prints get "
    "recorded. <strong>Integris opens tomorrow and still has no published band.</strong> "
    "<strong>Encube Ethicals gets its first card</strong> &mdash; dated 3&ndash;7 December, priced at "
    "nothing, on the page early so it is not found late."
)

FOOTNOTE_NOV_26 = (
    "<strong>Where these figures come from.</strong> investorgain&rsquo;s live GMP board, stamped "
    "<b>25-Nov 23:37</b> on every row but Integris (25-Nov 05:55), cross-checked against "
    "ipowatch&rsquo;s board, which is dated <b>25 November</b> with no time. Chittorgarh&rsquo;s GMP "
    "page returned zero records and is not used. "
    "<strong>Haircut applied, and said:</strong> every premium on this page is cut by the "
    "<b>2.6 points</b> measured over 295 listings (r = 0.87 against the actual listing gain). "
    "Foodlink 9.42% &rarr; ~+6.8%, Matangi 15.70% &rarr; ~+13.1%, Monomark 32.31% &rarr; ~+29.7%, "
    "Crystal 6.25% &rarr; ~+3.7%, Mahanadi 0% &rarr; ~&minus;2.6%. No haircut is applied to Integris "
    "or Encube, which have no band to apply one to. "
    "<strong>Where the two boards disagree the lower number is the one used</strong> &mdash; Foodlink "
    "&#8377;18 not &#8377;27, Matangi &#8377;21 not &#8377;27 &mdash; and both are printed so the "
    "gap is visible rather than averaged away. "
    "<strong>No subscription figure on this page is live.</strong> Foodlink opens today and has no "
    "book yet; Monomark, Matangi, Integris and Encube are not open; Mahanadi&rsquo;s 1.52x and "
    "Crystal&rsquo;s are final. The first live Foodlink figure arrives after the market opens and "
    "lands on this page in the morning pass. "
    "<strong>The &ldquo;about 2 in 3&rdquo; and &ldquo;about 3 in 4&rdquo; odds are judgements, not "
    "measurements</strong>: the backtest gives the bias and the fit, not a hit rate at a given "
    "premium. Encube&rsquo;s dates, Integris&rsquo;s dates and the two SME issues are from "
    "ipowatch alone. <b>Five mainboard issues are dated; one is open.</b>"
)



def _for_nov_26_0930() -> list[IPO]:
    """Thursday 26 November, 09:30 open-slot pass, on investorgain's 26-Nov 07:37
    prints and ipowatch's board dated 26 November. What moved since the
    overnight page: the two boards came back together on both names they split
    on overnight — ipowatch fell ₹27 → ₹18 on Foodlink and rose ₹21 → ₹27 on
    Matangi, so each now agrees with investorgain. Nothing else moved. Derived
    from the overnight cards; those stay above untouched."""
    foodlink_n, matangi_n, monomark_n, integris_n, encube_n, crystal_n, mahanadi_n, siddhivinayak_n = (
        _for_nov_26()
    )
    foodlink = replace(
        foodlink_n,
        gmp="₹18 — 9.42% on ₹191 (investorgain 26-Nov 07:37; ipowatch +₹18 agrees, down from +₹27 overnight)",
        expected="~+6.8%",
        book="opens 10:00 today — no subscription figure existed when this was written",
        stats=(("price band", "₹181 – ₹191"),
               ("lot size", "78 shares ≈ ₹14,898 at the cap"),
               ("issue size", "₹360.76 Cr (fresh ₹192 Cr + OFS ₹168.76 Cr)"),
               ("anchor book", "₹162.34 Cr from 12 investors at ₹191, allotted 25 Nov"),
               ("grey market", "₹18 on both boards"),
               ("odds above issue", "about 2 in 3 — a judgement, not a measured rate")),
        flags=(("anchor book filled at the cap — ₹162.34 Cr, 12 investors", "pass"),
               ("premium ₹21 → ₹18 on investorgain, ₹27 → ₹18 on ipowatch", "warn"),
               ("the boards agree again — but at the lower number", "warn"),
               ("H1 FY27 lost ₹16.15 Cr on ₹222.18 Cr of income", "fail"),
               ("nearly half the raise is an exit for existing holders", "warn")),
        note=(
            foodlink_n.note
            + " <strong>09:30 on the opening morning: the boards agree, at ₹18.</strong> "
            "ipowatch&rsquo;s +₹27 is gone; its board dated 26 November prints <b>+₹18</b> with a "
            "falling arrow, the same as investorgain&rsquo;s <b>26-Nov 07:37</b> print. That settles "
            "the overnight disagreement in the bearish direction: the higher quote came down to the "
            "lower one, not the other way. After the 2.6-point haircut it is ~<b>+6.8%</b>, about "
            "₹1,050 on one retail lot. <b>Odds stay about 2 in 3</b> that it lists above ₹191 — "
            "a judgement, not a measured rate. The bidding window opens at 10:00, after this pass, "
            "so <b>there is no subscription figure on this card</b>; the midday pass carries the "
            "first one and must say it is mid-session. The call does not move: PROVISIONAL, one "
            "retail lot, decided on day 3 (30 Nov) against the closing book. His call."
        ),
    )
    matangi = replace(
        matangi_n,
        gmp="₹27 — 15.70% on ₹172 (investorgain 26-Nov 07:37; ipowatch +₹27 agrees, up from +₹21 overnight)",
        expected="~+13.1%",
        flags=(("premium up ₹21.5 → ₹27; both boards now print ₹27", "pass"),
               ("FY26 PAT ₹22.33 Cr, +11%, on income +24%; EBITDA margin 27%", "pass"),
               ("PAT jumped ₹4.81 Cr → ₹20.03 Cr in one year (FY24 → FY25)", "warn"),
               ("₹45 Cr of ₹72.49 Cr net proceeds repays debt", "warn")),
        note=(
            matangi_n.note
            + " <strong>09:30, 26 November: the boards agree at ₹27.</strong> ipowatch moved "
            "+₹21 → <b>+₹27</b> with a rising arrow, matching investorgain&rsquo;s 07:37 print of "
            "15.70% on ₹172, ~<b>+13.1%</b> after the haircut. It still opens on 1 December and "
            "nothing is committed before then. The call does not move: provisional, one retail "
            "lot, decided on day 3 (3 Dec)."
        ),
    )
    integris = replace(
        integris_n,
        note=(
            integris_n.note
            + " <strong>09:30, 26 November: still no band, one day from opening.</strong> ipowatch "
            "lists it 27 Nov – 1 Dec at <b>₹0</b> with a ₹0 premium; investorgain&rsquo;s row is "
            "still stamped 26-Nov 05:55 with no price, no dates and no premium. A news search found "
            "no announced band; one secondary source (IndMoney) says the fresh issue was cut to "
            "₹600 Cr from the DRHP&rsquo;s ₹925 Cr, which nothing else confirms. <b>NO CALL.</b>"
        ),
    )
    crystal = replace(
        crystal_n,
        gmp="₹17 — 6.25% on ₹272 (investorgain 26-Nov 07:37, unchanged overnight)",
        note=(
            crystal_n.note
            + " <strong>09:30:</strong> the last pre-listing print is unchanged at ₹17. The "
            "listing print comes at 10:00, after this pass; the midday pass records it beside "
            "the ~+3.7% the haircut pointed to."
        ),
    )
    siddhivinayak = replace(
        siddhivinayak_n,
        gmp="₹25 — 17.61% on ₹142 (investorgain 26-Nov 07:37; ipowatch +₹25 now agrees)",
        book="0.41x after day 1 of 3 — not final",
    )
    return [foodlink, matangi, monomark_n, integris, encube_n, crystal, mahanadi_n, siddhivinayak]


IPOS_2026_11_26_0930 = _for_nov_26_0930()

LEAD_NOV_26_0930 = (
    LEAD_NOV_26
    + " <strong>Re-written at 09:30 on 26 November</strong> on investorgain&rsquo;s "
    "<b>26-Nov 07:37</b> prints and ipowatch&rsquo;s board dated 26 November. "
    "<strong>Both overnight disagreements closed.</strong> ipowatch fell &#8377;27 &rarr; "
    "&#8377;18 on Foodlink and rose &#8377;21 &rarr; &#8377;27 on Matangi, so the boards now agree "
    "on every mainboard name they both carry. For Foodlink that is agreement at the lower number, "
    "on the morning it opens. No call moves. Two more mainboard names appeared on ipowatch with no "
    "dates and no band (Hindustan Coca Cola, Milestone Gears) and get no card until they are dated."
)

FOOTNOTE_NOV_26_0930 = (
    FOOTNOTE_NOV_26
    + " <strong>09:30 figures:</strong> investorgain rows stamped <b>26-Nov 07:37</b> (Integris "
    "26-Nov 05:55); ipowatch dated 26 November with no time. <strong>Haircut applied, and "
    "said:</strong> Foodlink 9.42% &rarr; ~+6.8%, Matangi 15.70% &rarr; ~+13.1%, Monomark 32.31% "
    "&rarr; ~+29.7%, Crystal 6.25% &rarr; ~+3.7%, Mahanadi 0% &rarr; ~&minus;2.6%. "
    "<b>No subscription figure on this page is live.</b> Foodlink&rsquo;s window opens at 10:00, "
    "after this pass. Siddhivinayak&rsquo;s 0.41x is its day-1 close, not a final figure, and it is "
    "SME and not applied for. Crystal&rsquo;s listing print is not on this page; it arrives at "
    "10:00. The machine-built IPO section of today&rsquo;s report says no mainboard issue is open or "
    "upcoming. <b>That is wrong: Foodlink is open today and four more are dated.</b>"
)



def _for_nov_27() -> list[IPO]:
    """Friday 27 November, overnight/pre-open pass, on investorgain's 27-Nov 06:37
    prints (Integris and Swara 27-Nov 05:55) and ipowatch's board, which is still
    dated 26 November and is therefore a day stale on every row.

    The page turns on one number. Foodlink's premium went ₹18 → ₹7 overnight and
    its day-1 book closed at 1.1x, so the provisional call is downgraded. Crystal
    listed yesterday and the print is recorded against what the haircut said.
    Mahanadi lists today at a premium of ₹0.70. Monomark rose, Matangi did not
    move, Integris opens today with no band at all, and Swara Baby Products gets
    its first card. Derived from the 26 November 09:30 cards; those stay above."""
    foodlink_p, matangi_p, monomark_p, integris_p, encube_p, crystal_p, mahanadi_p, siddhivinayak_p = (
        _for_nov_26_0930()
    )
    foodlink = replace(
        foodlink_p,
        call="LEAN SKIP — still formally decided on day 3, but the premium has gone ₹21 → ₹18 → ₹7",
        tone="fail",
        dates="opened 26 Nov · closes 30 Nov · allotment 1 Dec · listing 3 Dec (BSE, NSE)",
        gmp="₹7 — 3.66% on ₹191 (investorgain 27-Nov 06:37) · ipowatch +₹12 on a board still dated 26 Nov",
        gmp_pct=3.66,
        expected="~+1.1%",
        book="1.1x after day 1 of 3 — not final",
        stats=(("price band", "₹181 – ₹191"),
               ("lot size", "78 shares ≈ ₹14,898 at the cap"),
               ("issue size", "₹360.76 Cr (fresh ₹192 Cr + OFS ₹168.76 Cr)"),
               ("anchor book", "₹162.34 Cr from 12 investors at ₹191, allotted 25 Nov"),
               ("day 1 book", "1.1x — investorgain, close of the first of three days"),
               ("grey market", "₹7 on investorgain · ₹12 on a stale ipowatch board"),
               ("odds above issue", "about even — a judgement, not a measured rate")),
        flags=(("premium ₹18 → ₹7 in one print — it has now halved twice", "fail"),
               ("day 1 closed at 1.1x — the book is barely covered", "fail"),
               ("after the haircut the expected listing gain is ~+1.1%, inside the error", "fail"),
               ("anchor book filled at the cap — ₹162.34 Cr, 12 investors", "pass"),
               ("H1 FY27 lost ₹16.15 Cr on ₹222.18 Cr of income", "fail"),
               ("nearly half the raise is an exit for existing holders", "warn")),
        note=(
            foodlink_p.note
            + " <strong>Overnight into 27 November: the premium collapsed.</strong> "
            "investorgain's <b>27-Nov 06:37</b> print is <b>₹7 = 3.66%</b> on the ₹191 cap, down "
            "from ₹18 at yesterday's open and ₹21 the morning before. ipowatch prints <b>+₹12</b>, "
            "but its board is still dated <b>26 November</b>, so that is yesterday's number and not "
            "a second opinion on today's. Taking the lower, as this page always does: after the "
            "<b>2.6-point</b> haircut the expected listing gain is ~<b>+1.1%</b> — about ₹160 on a "
            "₹14,898 lot, and inside the error of the haircut itself. "
            "<strong>The book is the other half of it.</strong> Day 1 of 3 closed at <b>1.1x</b>. "
            "An issue that is barely covered on its first day, with a premium that has halved twice "
            "in three prints, is not the issue the anchor book described on the 25th. "
            "<strong>Odds, said as odds: about even</strong> that it lists above ₹191, cut from "
            "about 2 in 3 yesterday. A judgement from a ~1% haircut-adjusted premium, not a "
            "measured rate. "
            "<b>The call moves to LEAN SKIP.</b> It is still formally decided on <b>day 3, Monday "
            "30 November</b>, against the closing book — a premium back near 8–10% with QIB "
            "comfortably covered would put one retail lot back on the table — but on what is on the "
            "boards this morning the answer is no. <b>His call either way.</b>"
        ),
    )
    matangi = replace(
        matangi_p,
        gmp="₹27 — 15.70% on ₹172 (investorgain 27-Nov 06:37, unchanged; ipowatch +₹27 on a board dated 26 Nov)",
        flags=(("premium ₹21.5 → ₹27; both boards read ₹27 at the stamps above", "pass"),
               *matangi_p.flags[1:]),
        note=(
            matangi_p.note
            + " <strong>27 November: unchanged.</strong> investorgain's 06:37 print is still "
            "<b>₹27</b>, 15.70% on ₹172, ~<b>+13.1%</b> after the haircut, and ipowatch's board — "
            "a day stale — also reads +₹27. Its own quoted range is 21.50 to 27, so this sits at the "
            "top of it. It opens <b>1 December</b> and nothing is committed before then. The call "
            "does not move: provisional, one retail lot, decided on day 3 (3 Dec)."
        ),
    )
    monomark = replace(
        monomark_p,
        gmp="₹24 — 36.92% on ₹65 (investorgain 27-Nov 06:37, up from ₹21; ipowatch +₹24 on a board dated 26 Nov)",
        gmp_pct=36.92,
        expected="~+34.3%",
        stats=(("price band", "₹60 – ₹65"),
               ("lot size", "225 shares ≈ ₹14,625 at the cap"),
               ("issue", "2.70 Cr fresh shares ≈ ₹175.5 Cr, no OFS"),
               ("FY26", "PAT ₹25.90 Cr on ₹564.74 Cr income"),
               ("Q1 FY27", "PAT ₹3.02 Cr on ₹142.82 Cr — a 2.1% margin"),
               ("grey market", "₹24, its own range running 21 to 24"),
               ("odds above issue", "about 3 in 4 — a judgement, not a measured rate")),
        flags=(("premium ₹21 → ₹24, the top of its own range", "pass"),
               ("a 37% premium on a 2.1% net margin is the crowd, not the business", "warn"),
               ("premium has been ₹23, ₹17, ₹21 and ₹24 across four prints", "warn"),
               ("Q1 FY27 net margin 2.1%", "warn"),
               ("fresh issue only — no selling shareholders", "pass")),
        note=(
            monomark_p.note
            + " <strong>27 November: it went the other way from Foodlink.</strong> investorgain's "
            "06:37 print is <b>₹24</b> — 36.92% on the ₹65 cap, ~<b>+34.3%</b> after the haircut — "
            "up from ₹21, and at the top of its own 21-to-24 range. That is the fourth different "
            "premium in four prints (₹23, ₹17, ₹21, ₹24), which is the warning that belongs beside "
            "the number: a quote this size on a 2.1% net margin is demand for a ₹175 Cr fresh issue, "
            "and it has already shown it can lose a quarter of itself overnight. It opens "
            "<b>2 December</b>. The call does not move: provisional, one retail lot, decided on "
            "day 3 (4 Dec), and <b>skipped outright if QIB is not comfortably covered</b>."
        ),
    )
    integris = replace(
        integris_p,
        call="NO CALL — ipowatch says it opens today and there is still no band on either board",
        tone="fail",
        dates="ipowatch: opens 27 Nov · closes 1 Dec — investorgain carries no dates at all",
        flags=(("ipowatch dates it as opening today", "warn"),
               ("no price band on either board, on the day it is said to open", "fail"),
               ("investorgain carries no dates, no price and no premium", "fail"),
               ("premium ₹0 — there is no market in it", "fail")),
        note=(
            integris_p.note
            + " <strong>27 November: the day it is said to open, and still no band.</strong> "
            "ipowatch's board — dated 26 November — lists Integris Medtech as 27 November to "
            "1 December with the price at <b>₹0</b> and a ₹0 premium; investorgain's row, stamped "
            "<b>27-Nov 05:55</b>, still carries no dates, no price and no quote. A mainboard issue "
            "cannot be applied for on a band that does not exist, and nothing on either board "
            "suggests one was published overnight. <b>NO CALL, and it stays NO CALL until a band "
            "appears.</b> If one does during the session it goes on the next pass."
        ),
    )
    crystal = replace(
        crystal_p,
        call="LISTED — +2.21%; nothing was applied for, and the print is now on the record",
        tone="warn",
        dates="opened 18 Nov · closed 20 Nov · LISTED 26 Nov",
        gmp="last pre-listing print ₹17 — 6.25% on ₹272 (investorgain 26-Nov 09:37)",
        expected="~+3.7% was expected · it listed at +2.21%",
        horizon="closed — listed 26 Nov",
        book="17.68x, final",
        stats=(("issue price", "₹272"),
               ("listing price", "₹278 (ipowatch)"),
               ("listing gain", "+₹6 = +2.21%"),
               ("last premium", "₹17 = 6.25%"),
               ("haircut said", "~+3.7%"),
               ("overstatement", "4.04 points, against the 2.6 the model applies"),
               ("final book", "17.68x")),
        flags=(("it listed above the issue price", "pass"),
               ("+2.21% against the ~+3.7% the haircut pointed to", "warn"),
               ("the premium overstated the listing by 4.04 points, not 2.6", "warn"),
               ("nothing was applied for — no position, no P&L", "pass")),
        note=(
            crystal_p.note
            + " <strong>It listed on 26 November at ₹278 against a ₹272 issue price — "
            "+₹6, or +2.21%.</strong> This is the record the card existed for. The last "
            "pre-listing premium was <b>₹17 = 6.25%</b>; the <b>2.6-point</b> haircut this page "
            "applies pointed to ~<b>+3.7%</b>; the actual print was <b>+2.21%</b>. So the premium "
            "overstated the listing by <b>4.04 points</b> rather than the 2.6 the model uses — the "
            "direction was right, the size was understated, and the call it supported (positive but "
            "inside the error, not worth an application) was the correct one. "
            "<b>One listing does not move a constant fitted over 295 of them</b>, and this page is "
            "not going to re-fit it on a sample of one; it is written down so the next re-fit has it. "
            "<b>Nothing was applied for, so there is no position and no P&L here.</b>"
        ),
    )
    mahanadi = replace(
        mahanadi_p,
        call="LISTS TODAY — nothing was applied for; the print gets recorded",
        dates="opened 19 Nov · closed 23 Nov · allotted 25 Nov · LISTS TODAY 27 Nov",
        gmp="₹0.70 — 0.51% on ₹136 (investorgain 27-Nov 06:37) · its own range runs 0.70 to 9.25",
        gmp_pct=0.51,
        expected="~−2.1%",
        horizon="listing today",
        book="1.52x, final",
        stats=(("issue price", "₹136"),
               ("issue size", "₹8,981.12 Cr"),
               ("lot size", "110 shares ≈ ₹14,960"),
               ("final book", "1.52x"),
               ("last premium", "₹0.70 = 0.51%"),
               ("haircut points to", "~&minus;2.1%")),
        flags=(("it lists today — the print lands during the session", "pass"),
               ("last premium ₹0.70 on a ₹136 issue — effectively nothing", "fail"),
               ("the haircut points below the issue price", "fail"),
               ("a ₹8,981 Cr issue that closed at 1.52x", "warn"),
               ("nothing was applied for — no position, no P&L", "pass")),
        note=(
            mahanadi_p.note
            + " <strong>27 November: it lists today.</strong> The last print before the open is "
            "<b>₹0.70 = 0.51%</b> on ₹136 (investorgain, 06:37), its own quoted range having run "
            "from 0.70 to 9.25 over the issue. After the <b>2.6-point</b> haircut that points to "
            "~<b>&minus;2.1%</b>, and the measured history of premiums that sit at or near zero into "
            "the open is worse again — about <b>6.6% below</b> the issue price across 295 listings. "
            "A ₹8,981 Cr book that closed at <b>1.52x</b> is consistent with that. "
            "<b>Nothing was applied for</b>, so there is nothing at stake; the print goes on the "
            "next pass beside Crystal's, because a haircut is only worth keeping if every new "
            "listing is written down against it."
        ),
    )
    siddhivinayak = replace(
        siddhivinayak_p,
        gmp="₹2 — 1.41% on ₹142 (investorgain 27-Nov 06:37, down from ₹25) · ipowatch +₹8 on a board dated 26 Nov",
        book="1.27x after day 2 of 3 — closes today",
        note=(
            siddhivinayak_p.note
            + " <strong>27 November: it fell out of bed.</strong> investorgain prints <b>₹2</b> "
            "(1.41% on ₹142), down from <b>₹25</b> yesterday morning — the premium gave up nine "
            "tenths of itself in a day — while ipowatch's stale board still reads +₹8. The book is "
            "<b>1.27x</b> after day 2 of 3 and it closes today. <b>It is an SME issue and it is not "
            "applied for</b>, so this changes nothing; it is on the page because a premium that "
            "moves like that is worth having seen."
        ),
    )
    swara = IPO(
        name="Swara Baby Products",
        call="NO CALL — first card; dated on one board, priced at nothing",
        tone="warn",
        dates="opens 2 Dec · closes 4 Dec (ipowatch)",
        band="TBA — no band on either board",
        size="₹1,000.00 Cr (investorgain)",
        split="not published",
        gmp="₹0 — investorgain row stamped 27-Nov 05:55, no quote · ipowatch ₹0, board dated 26 Nov",
        gmp_pct=0.0,
        expected="not computed — there is no band to apply a premium to",
        apply_as="nothing — no band, no lot",
        horizon="not decided",
        book="not open — opens 2 Dec",
        stats=(("dates", "2 – 4 December (ipowatch)"),
               ("issue size", "₹1,000.00 Cr"),
               ("price band", "not published"),
               ("grey market", "₹0 on both boards")),
        flags=(("a ₹1,000 Cr mainboard issue five days out", "warn"),
               ("no band, no lot, no split between fresh and OFS", "fail"),
               ("premium ₹0 on both boards", "warn")),
        note=(
            "<strong>First card, and it is here because it is dated and large, not because it is "
            "judgeable.</strong> Swara Baby Products appears on investorgain as a mainboard issue of "
            "<b>₹1,000.00 Cr</b> with no band, no dates and no premium, on a row stamped "
            "<b>27-Nov 05:55</b>; ipowatch dates it <b>2 to 4 December</b> at ₹0 with a ₹0 premium. "
            "That puts it in the same week as Monomark (2–4 Dec) and Matangi (1–3 Dec). "
            "<strong>A zero premium on an unpriced issue is the absence of a market, not a bearish "
            "signal</strong> — the same thing Encube's card says. What matters is what it means if "
            "it is <em>still</em> zero once a band is published: across 295 listings a persistent "
            "zero premium has averaged about <b>6.6% below</b> the issue price, which is a reason to "
            "skip rather than a reason to wait. "
            "<b>NO CALL until there is a band.</b> It goes on the page early so it is not discovered "
            "late. Hindustan Coca Cola and Milestone Gears remain on ipowatch's mainboard list with "
            "no dates and no band at all, and get no card until they are dated."
        ),
    )
    return [foodlink, matangi, monomark, integris, encube_p, crystal, mahanadi, siddhivinayak, swara]


IPOS_2026_11_27 = _for_nov_27()

LEAD_NOV_27 = (
    "<strong>Pre-open, Friday 27 November</strong>, written on investorgain&rsquo;s "
    "<b>27-Nov 06:37</b> prints. <strong>ipowatch&rsquo;s board is still dated 26 November</strong>, "
    "so every number on it is yesterday&rsquo;s and it is not a second opinion this morning. "
    "<strong>Foodlink is the page.</strong> Its premium went &#8377;18 &rarr; <b>&#8377;7</b> "
    "overnight &mdash; it has now halved twice in three prints, from &#8377;21 &mdash; and day 1 of "
    "its book closed at <b>1.1x</b>. After the haircut the expected listing gain is ~+1.1%, inside "
    "the error of the haircut itself, so <b>the call is downgraded from PROVISIONAL to LEAN SKIP</b>, "
    "still formally decided on day 3 (Monday 30 Nov) against the closing book. "
    "<strong>Crystal listed yesterday at &#8377;278 against &#8377;272 &mdash; +2.21%</strong>, "
    "against the ~+3.7% the haircut pointed to; the print is recorded. "
    "<strong>Mahanadi lists today</strong> on a &#8377;0.70 premium. <strong>Monomark went the other "
    "way</strong>, &#8377;21 &rarr; &#8377;24 (36.92%), and Matangi did not move at &#8377;27. "
    "<strong>Integris is said to open today and still has no published band on either board.</strong> "
    "<strong>Swara Baby Products gets its first card</strong> &mdash; a &#8377;1,000 Cr mainboard "
    "issue dated 2&ndash;4 December, priced at nothing."
)

FOOTNOTE_NOV_27 = (
    "<strong>Where these figures come from.</strong> investorgain&rsquo;s live GMP board, stamped "
    "<b>27-Nov 06:37</b> on every row but Integris and Swara (<b>27-Nov 05:55</b>) and Crystal "
    "(26-Nov 09:37, its last pre-listing print). ipowatch&rsquo;s board was read at the same time "
    "and is dated <b>26 November</b> with no time &mdash; <b>it is a day stale, and where it is "
    "quoted here that is said.</b> Chittorgarh is not used. "
    "<strong>Haircut applied, and said:</strong> every premium on this page is cut by the "
    "<b>2.6 points</b> measured over 295 listings (r = 0.87 against the actual listing gain). "
    "Foodlink 3.66% &rarr; ~+1.1%, Matangi 15.70% &rarr; ~+13.1%, Monomark 36.92% &rarr; ~+34.3%, "
    "Mahanadi 0.51% &rarr; ~&minus;2.1%. No haircut is applied to Integris, Encube or Swara, which "
    "have no band to apply one to. "
    "<strong>Crystal&rsquo;s listing is the one measured fact added today:</strong> issue &#8377;272, "
    "listed &#8377;278, <b>+2.21%</b>, against a last premium of 6.25% &mdash; an overstatement of "
    "<b>4.04 points</b> rather than the 2.6 the model applies. <b>One listing does not re-fit a "
    "constant measured over 295</b>; it is written down for the next re-fit. "
    "<strong>Subscription figures:</strong> Foodlink <b>1.1x</b> is the close of day 1 of 3 and is "
    "not final. Siddhivinayak <b>1.27x</b> is day 2 of 3 and closes today. Crystal <b>17.68x</b> and "
    "Mahanadi <b>1.52x</b> are final. Matangi, Monomark, Integris, Encube and Swara are not open. "
    "<strong>The odds on this page are judgements, not measurements</strong>: the backtest gives the "
    "bias and the fit, not a hit rate at a given premium. "
    "<b>Six mainboard issues are dated; one is open, one lists today, and one is said to open today "
    "with no band.</b>"
)



def _for_nov_27_0930() -> list[IPO]:
    """Friday 27 November, 09:30 open-slot pass, on investorgain's 27-Nov 09:02
    prints (Swara 08:56, Integris 05:55) and ipowatch's board, now dated
    27 November. What moved since the overnight page: Swara Baby Products got a
    band (₹105 – ₹111, lot 135) and a smaller size (₹799.88 Cr, from ₹1,000 Cr);
    ipowatch took Integris's dates off, so it did not open today; and ipowatch,
    no longer stale, now agrees with investorgain on Foodlink at ₹7. Premiums did
    not move. Derived from the overnight cards; those stay above untouched."""
    foodlink_o, matangi_o, monomark_o, integris_o, encube_o, crystal_o, mahanadi_o, siddhivinayak_o, swara_o = (
        _for_nov_27()
    )
    foodlink = replace(
        foodlink_o,
        gmp="₹7 — 3.66% on ₹191 (investorgain 27-Nov 09:02; ipowatch +₹7, board dated 27 Nov, now agrees)",
        book="1.1x after day 1 of 3 — not final; day 2 opens at 10:00, after this pass",
        stats=(("price band", "₹181 – ₹191"),
               ("lot size", "78 shares ≈ ₹14,898 at the cap"),
               ("issue size", "₹360.76 Cr (fresh ₹192 Cr + OFS ₹168.76 Cr)"),
               ("anchor book", "₹162.34 Cr from 12 investors at ₹191, allotted 25 Nov"),
               ("day 1 book", "1.1x — investorgain, close of the first of three days"),
               ("grey market", "₹7 on both boards, both dated 27 Nov"),
               ("odds above issue", "about even — a judgement, not a measured rate")),
        note=(
            foodlink_o.note
            + " <strong>09:30: the second board caught up, and it caught up downwards.</strong> "
            "ipowatch&rsquo;s board is now dated <b>27 November</b> and prints <b>+₹7</b> with a "
            "falling arrow, the same as investorgain&rsquo;s <b>09:02</b> print. The +₹12 the "
            "overnight card set aside as stale is gone, so on that morning&rsquo;s boards both say ~+1.1% after the "
            "2.6-point haircut. <b>The 1.1x is still day 1&rsquo;s close</b>; day 2 bidding starts at "
            "10:00, after this pass, and the midday pass carries the first day-2 number and must say it "
            "is mid-session. The call stays <b>LEAN SKIP</b>, decided on day 3 (Mon 30 Nov). His call."
        ),
    )
    integris = replace(
        integris_o,
        call="NO CALL — it did not open today; ipowatch has taken its dates off",
        dates="TBA on both boards (ipowatch had 27 Nov – 1 Dec overnight; withdrawn by 09:30)",
        flags=(("ipowatch’s dates of 27 Nov – 1 Dec are gone; both boards now say TBA", "fail"),
               ("no price band on either board", "fail"),
               ("premium ₹0 — there is no market in it", "fail")),
        note=(
            integris_o.note
            + " <strong>09:30: the overnight card&rsquo;s &ldquo;opens today&rdquo; was wrong.</strong> "
            "ipowatch&rsquo;s upcoming list now shows Integris Medtech with <b>TBA</b> dates and a "
            "TBA band, and its GMP row has the date column blank; investorgain&rsquo;s row is still "
            "stamped 27-Nov 05:55 with nothing in it. It is not open today. NO CALL, unchanged."
        ),
    )
    swara = replace(
        swara_o,
        call="NO CALL YET — it has a band now, but no premium; lean SKIP if it stays at zero",
        dates="opens 2 Dec · closes 4 Dec · allotment 7 Dec · listing 9 Dec (investorgain 08:56)",
        band="₹105 – ₹111",
        size="₹799.88 Cr (investorgain) — down from the ₹1,000 Cr in the DRHP",
        split="DRHP: ₹500 Cr fresh + ₹500 Cr OFS (Brainbees/FirstCry ₹300 Cr, Anadya ₹200 Cr); the cut is not yet itemised",
        gmp="₹0 — no quote on investorgain (08:56) · ipowatch ₹0, dated 27 Nov",
        gmp_pct=0.0,
        expected="~−2.6% if the premium is still zero at the close (₹0 less the haircut)",
        apply_as="nothing yet — retail one lot (135 shares ≈ ₹14,985) only if a premium appears",
        horizon="listing only, if anything",
        book="not open — opens 2 Dec",
        stats=(("price band", "₹105 – ₹111"),
               ("lot size", "135 shares ≈ ₹14,985 at the cap"),
               ("issue size", "₹799.88 Cr, from ₹1,000 Cr in the DRHP"),
               ("dates", "2 – 4 Dec · allot 7 Dec · list 9 Dec"),
               ("grey market", "₹0 on both boards"),
               ("odds above issue", "below even while the premium is zero — about 3 in 10, the measured rate for a zero premium")),
        flags=(("a band and a lot are now published", "pass"),
               ("issue size cut ₹1,000 Cr → ₹799.88 Cr", "warn"),
               ("half the DRHP issue was an exit — FirstCry’s parent selling ₹300 Cr", "warn"),
               ("premium ₹0 on both boards with a band now out", "fail")),
        note=(
            swara_o.note
            + " <strong>09:30: it has a band.</strong> investorgain&rsquo;s 08:56 row prints "
            "<b>₹111</b> at the cap, <b>₹799.88 Cr</b>, lot <b>135</b>, open 2 Dec, close 4 Dec, "
            "allotment 7 Dec, listing 9 Dec; ipowatch gives the band as <b>₹105 – ₹111</b>. The size "
            "came down from the ₹1,000 Cr in the DRHP, which also split it ₹500 Cr fresh and ₹500 Cr OFS "
            "(FirstCry&rsquo;s parent Brainbees ₹300 Cr). Neither board has itemised the cut. "
            "<strong>The premium is still ₹0, and now that is a reading, not an absence.</strong> With "
            "a band out, a zero premium is the case the backtest measured: listings averaged about "
            "<b>6.6% below</b> issue and were positive <b>29%</b> of the time. "
            "<b>Odds, said as odds: about 3 in 10</b> that it lists above ₹111 while it stays at zero. "
            "NO CALL until the premium has had the weekend to form; if it is still zero on day 1, the "
            "card becomes SKIP."
        ),
    )
    # The overnight Mahanadi card put "&minus;" in two escaped fields, so it rendered literally;
    # this pass shows the same figures with a Unicode minus.
    mahanadi = replace(
        mahanadi_o,
        expected="~−2.1%",
        stats=tuple((k, v.replace("&minus;", "−")) for k, v in mahanadi_o.stats),
    )
    return [foodlink, matangi_o, monomark_o, integris, encube_o, crystal_o, mahanadi, siddhivinayak_o, swara]


IPOS_2026_11_27_0930 = _for_nov_27_0930()

LEAD_NOV_27_0930 = (
    LEAD_NOV_27
    + " <strong>Re-written at 09:30 on 27 November</strong> on investorgain&rsquo;s <b>27-Nov 09:02</b> "
    "prints and ipowatch&rsquo;s board, now dated 27 November. <strong>No premium moved.</strong> "
    "Three facts did: <b>Swara Baby Products has a band</b>, &#8377;105&ndash;&#8377;111, lot 135, "
    "cut to &#8377;799.88 Cr, with the premium still &#8377;0. <b>Integris did not open today</b>; "
    "ipowatch took its dates off. And ipowatch, no longer stale, <b>agrees with investorgain on "
    "Foodlink at &#8377;7</b>, so the LEAN SKIP rests on both boards now, not one. Mahanadi&rsquo;s "
    "listing print lands at 10:00, after this pass."
)

FOOTNOTE_NOV_27_0930 = (
    FOOTNOTE_NOV_27
    + " <strong>09:30 figures:</strong> investorgain rows stamped <b>27-Nov 09:02</b> (Swara 08:56, "
    "Integris 05:55); ipowatch dated 27 November with no time. <strong>Haircut applied, and "
    "said:</strong> unchanged from the overnight figures, because no premium moved; Swara at &#8377;0 "
    "&rarr; ~&minus;2.6%. <b>No subscription figure on this page is live.</b> Foodlink&rsquo;s 1.1x "
    "is day 1&rsquo;s close; day 2 opens at 10:00. Swara&rsquo;s band, lot and dates are from "
    "investorgain and ipowatch only; a news search found pages that still show them as TBA. The "
    "machine-built IPO section of today&rsquo;s report again says no mainboard issue is open or "
    "upcoming, and again that is wrong: Foodlink is open and Mahanadi lists today."
)



def _for_nov_30() -> list[IPO]:
    """Monday 30 November, written on Friday evening's boards — investorgain's
    27-Nov 17:02 prints (Vishwas 16:58, Integris 05:55) and ipowatch's board,
    dated 27 November with no clock. The two boards agree on every GMP row,
    which means they are one opinion and not two; that is said on the page.
    Chittorgarh's board returned no records at all and is not used.

    Two things decide this page. Foodlink closes on Monday, so its call stops
    being provisional: the premium has gone ₹21 → ₹18 → ₹7 → ₹4 and day 2 of
    the book closed at 1.49x carried almost entirely by retail, so it is a
    SKIP rather than a lean one. And Mahanadi listed on Friday at a discount,
    which is the second measured listing in a week — recorded against what the
    haircut said, as Crystal's was. Crystal's card is retired, having listed on
    Thursday. Derived from the 27 November 09:30 cards; those stay above."""
    foodlink_p, matangi_p, monomark_p, integris_p, encube_p, crystal_p, mahanadi_p, siddhivinayak_p, swara_p = (
        _for_nov_27_0930()
    )
    foodlink = replace(
        foodlink_p,
        call="SKIP — the call is final; it closes today",
        tone="fail",
        dates="opened 26 Nov · closes today, 30 Nov · allotment 1 Dec · listing 3 Dec (BSE, NSE)",
        gmp="₹4 — 2.09% on ₹191 (investorgain 27-Nov 17:02; ipowatch agrees, dated 27 Nov)",
        gmp_pct=2.09,
        expected="~−0.5%",
        apply_as="nothing",
        book="1.49x after day 2 of 3 — retail 4.06x, QIB ex-anchor 1.00x, NII 0.74x",
        stats=(("price band", "₹181 – ₹191"),
               ("lot size", "78 shares ≈ ₹14,898 at the cap"),
               ("issue size", "₹360.76 Cr (fresh ₹192 Cr + OFS ₹168.76 Cr)"),
               ("anchor book", "₹162.34 Cr from 12 investors at ₹191, allotted 25 Nov"),
               ("day 2 book", "1.49x — retail 4.06x · QIB ex-anchor 1.00x · NII 0.74x (HDFC Sky, 16:54 Fri)"),
               ("grey market", "₹4 on both boards, both dated 27 Nov"),
               ("premium, in sequence", "₹21 → ₹18 → ₹7 → ₹4 across four prints"),
               ("odds above issue", "below even — a judgement, not a measured rate")),
        flags=(("premium ₹21 → ₹18 → ₹7 → ₹4 — it has fallen in every print", "fail"),
               ("after the haircut the expected listing is slightly negative", "fail"),
               ("QIB ex-anchor is exactly 1.00x after two of three days", "fail"),
               ("NII 0.74x — the big-ticket book is not covered", "fail"),
               ("the cover is retail: 4.06x against 1.00x and 0.74x", "warn"),
               ("H1 FY27 lost ₹16.15 Cr on ₹222.18 Cr of income", "fail"),
               ("anchor book filled at the cap — ₹162.34 Cr, 12 investors", "pass")),
        note=(
            foodlink_p.note
            + " <strong>30 November, and the call is no longer provisional: it is SKIP.</strong> "
            "The premium fell again on Friday evening, <b>₹7 → ₹4</b>, which is <b>2.09%</b> on the "
            "₹191 cap and <b>~&minus;0.5%</b> once the measured 2.6-point overstatement comes off. "
            "That is a negative expected listing, not a thin positive one. "
            "<strong>The book is the second reason and the better one.</strong> After two of three "
            "days it stands at <b>1.49x</b>, and the shape of that number matters more than its size: "
            "<b>retail 4.06x</b> against <b>QIB ex-anchor 1.00x</b> and <b>NII 0.74x</b> (the NII leg "
            "splits bNII 0.61x and sNII 1.00x). <b>The institutions are at exactly one time and the "
            "high-net-worth book is not covered at all</b>; what has subscribed this issue is the "
            "retail tail. An issue carried by retail into a falling premium is the case this review "
            "has skipped before. <b>It closes today, so there is no further pass</b> — if the final "
            "day brings a QIB surge the arithmetic changes, and that is the only thing that would "
            "change it. His call, as always. "
            "<b>One caveat said plainly:</b> the 1.49x is an intraday snapshot taken at 16:54 on "
            "Friday, not an exchange-confirmed day-2 close, and two other trackers printed 1.42x and "
            "1.46x earlier the same afternoon."
        ),
    )
    matangi = replace(
        matangi_p,
        call="PROVISIONAL BUY — the strongest premium of the three that open this week",
        tone="pass",
        dates="opens 1 Dec · closes 3 Dec · allotment 4 Dec · listing 8 Dec",
        gmp="₹31 — 18.02% on ₹172 (investorgain 27-Nov 17:02; ipowatch agrees)",
        gmp_pct=18.02,
        expected="~+15.4%",
        book="not open — opens tomorrow, 1 Dec",
        stats=(("price band", "₹163 – ₹172"),
               ("lot size", "87 shares ≈ ₹14,964 at the cap"),
               ("issue size", "₹125.16 Cr"),
               ("dates", "1 – 3 Dec · allot 4 Dec · list 8 Dec"),
               ("grey market", "₹31 on both boards, both dated 27 Nov"),
               ("odds above issue", "better than even at this premium — a judgement, not a measured rate")),
        flags=(("premium ₹31, 18.02% — it rose from ₹27 over the weekend prints", "pass"),
               ("a small issue at ₹125 Cr, which is where premiums hold best", "pass"),
               ("not open yet — there is no book to read", "warn"),
               ("one opinion, not two: both boards print the same number", "warn")),
        note=(
            matangi_p.note
            + " <strong>30 November: it moved, and upwards.</strong> The premium went <b>₹27 → ₹31</b> "
            "on Friday evening&rsquo;s print, <b>18.02%</b> on the ₹172 cap, which is <b>~+15.4%</b> "
            "after the haircut. <b>It opens tomorrow</b>, so the first real reading &mdash; the book &mdash; "
            "arrives on Tuesday and the call firms then. Retail one lot is <b>87 shares ≈ ₹14,964</b>. "
            "At ₹125.16 Cr this is a small issue, and small issues are where a premium of this size has "
            "historically held up best; that is a tendency, not a measured rate at this premium."
        ),
    )
    monomark = replace(
        monomark_p,
        call="PROVISIONAL BUY — the highest premium on the board, and still only a premium",
        tone="pass",
        dates="opens 2 Dec · closes 4 Dec · allotment 7 Dec · listing 9 Dec",
        gmp="₹20 — 30.77% on ₹65 (investorgain 27-Nov 17:02; ipowatch agrees)",
        gmp_pct=30.77,
        expected="~+28.2%",
        book="not open — opens 2 Dec",
        stats=(("price band", "₹60 – ₹65"),
               ("lot size", "225 shares ≈ ₹14,625 at the cap"),
               ("issue size", "₹175.50 Cr"),
               ("dates", "2 – 4 Dec · allot 7 Dec · list 9 Dec"),
               ("grey market", "₹20 on both boards, both dated 27 Nov"),
               ("odds above issue", "well above even at this premium — a judgement, not a measured rate")),
        flags=(("premium ₹20, 30.77% — the highest on either board", "pass"),
               ("premium slipped ₹24 → ₹20 since Friday morning", "warn"),
               ("not open yet — there is no book to read", "warn"),
               ("one opinion, not two: both boards print the same number", "warn")),
        note=(
            monomark_p.note
            + " <strong>30 November: still the best premium on the board, and it gave a little back.</strong> "
            "<b>₹24 → ₹20</b> across Friday, which is <b>30.77%</b> on the ₹65 cap and <b>~+28.2%</b> after "
            "the haircut &mdash; comfortably the largest expected listing gain of anything dated this week. "
            "<b>A four-rupee fall on a sixty-five-rupee issue is a 6% move in the premium</b>, so it is "
            "noted rather than waved through; the direction over the week is still up from where it started. "
            "It opens Wednesday. Retail one lot is <b>225 shares ≈ ₹14,625</b>."
        ),
    )
    swara = replace(
        swara_p,
        call="LEAN SKIP — a premium appeared, and it is barely a premium",
        tone="warn",
        dates="opens 2 Dec · closes 4 Dec · allotment 7 Dec · listing 9 Dec",
        gmp="₹3 — 2.70% on ₹111 (investorgain 27-Nov 17:02; ipowatch agrees)",
        gmp_pct=2.70,
        expected="~+0.1%",
        apply_as="nothing on this premium",
        book="not open — opens 2 Dec",
        stats=(("price band", "₹105 – ₹111"),
               ("lot size", "135 shares ≈ ₹14,985 at the cap"),
               ("issue size", "₹799.88 Cr, cut from ₹1,000 Cr in the DRHP"),
               ("dates", "2 – 4 Dec · allot 7 Dec · list 9 Dec"),
               ("grey market", "₹3 on both boards, both dated 27 Nov"),
               ("odds above issue", "about even — a judgement, not a measured rate")),
        flags=(("a premium appeared where there was none: ₹0 → ₹3", "pass"),
               ("₹3 is 2.70%, which the haircut takes to roughly nothing", "fail"),
               ("issue size cut ₹1,000 Cr → ₹799.88 Cr", "warn"),
               ("half the DRHP issue was an exit — FirstCry’s parent selling ₹300 Cr", "warn")),
        note=(
            swara_p.note
            + " <strong>30 November: the zero became a three.</strong> Friday evening&rsquo;s print "
            "puts <b>₹3</b> on it, <b>2.70%</b> of the ₹111 cap, which the 2.6-point haircut takes to "
            "<b>~+0.1%</b> &mdash; arithmetically positive and practically nothing. <b>That is still "
            "better news than it looks</b>, because the card it replaces was priced off a zero premium, "
            "and a zero premium is the case that has averaged <b>6.6% below issue</b> with a positive "
            "outcome only <b>29%</b> of the time. It is out of that bucket and into the one where the "
            "answer is simply that there is no edge. It opens Wednesday. <b>LEAN SKIP</b>, and the call "
            "firms when its book opens."
        ),
    )
    mahanadi = replace(
        mahanadi_p,
        call="LISTED 27 NOV — at a discount, close to what the haircut said",
        tone="fail",
        dates="listed Friday 27 Nov · issue price ₹136",
        gmp="—  listed; the last pre-listing premium was ₹0.70, 0.51%",
        gmp_pct=0.0,
        expected="listed −1.47% on the NSE open; the haircut had said ~−2.1%",
        apply_as="closed",
        horizon="closed",
        book="1.52x final — QIB ex-anchor 4.95x · NII 0.66x · retail 0.46x",
        stats=(("issue price", "₹136"),
               ("NSE open", "₹134.00 — −1.47% (three secondary sources agree; none exchange-direct)"),
               ("BSE open", "₹133.15 — −2.10% (three secondary sources, none read in full)"),
               ("day range", "not confirmed — sources disagree; ₹130.75–₹137.89 on one, ₹132.30–₹137.20 on another"),
               ("last price", "₹132.50 NSE, −2.57% — one source, 15:30, not an exchange close"),
               ("final book", "1.52x — QIB ex-anchor 4.95x · NII 0.66x · retail 0.46x"),
               ("what the haircut said", "~−2.1% against a −1.47% open")),
        flags=(("listed below issue, as the haircut said it would", "fail"),
               ("the open was −1.47%; the haircut pointed to ~−2.1% — a 0.6-point miss, the right way", "pass"),
               ("retail subscribed only 0.46x and NII 0.66x — QIB carried the issue", "fail"),
               ("the close is a single unconfirmed source and is quoted as such", "warn")),
        note=(
            mahanadi_p.note
            + " <strong>It listed on Friday, and the model was close.</strong> The NSE open was "
            "<b>₹134.00 against a ₹136 issue price, −1.47%</b>, and the BSE open <b>₹133.15, −2.10%</b>. "
            "This page had said <b>~−2.1%</b> off a ₹0.70 premium, so <b>the direction was right and the "
            "magnitude was right to within six-tenths of a point on the NSE and almost exactly on the BSE</b>. "
            "That is the second listing in a week measured against the haircut: Crystal came in <b>4.04 "
            "points</b> worse than the model said, Mahanadi within one. <b>Two listings do not re-fit a "
            "constant measured over 295</b>, and they pull in opposite directions anyway; both are written "
            "down for the next re-fit and neither changes the 2.6 today. "
            "<strong>What is not confirmed is said rather than smoothed over:</strong> no exchange-direct "
            "close was found. The ₹132.50 figure is one vendor&rsquo;s 15:30 last price, and the day&rsquo;s "
            "high and low disagree between sources — one of them prints a range identical to the 52-week "
            "range, which looks like a data quirk rather than a reading. <b>The opens are solid; the close "
            "is indicative.</b>"
        ),
    )
    siddhivinayak = replace(
        siddhivinayak_p,
        call="CLOSED 27 NOV — allotment today; it never earned a premium",
        tone="fail",
        dates="closed Friday 27 Nov · allotment today, 30 Nov · listing 2 Dec (NSE SME)",
        gmp="₹1 — 0.70% on ₹142 (investorgain 27-Nov 17:02)",
        gmp_pct=0.70,
        expected="~−1.9%",
        apply_as="closed",
        book="1.69x on the last reading — QIB 4.27x · NII 0.97x · retail 2.35x",
        stats=(("price band", "₹130 – ₹142"),
               ("lot size", "1,000 shares ≈ ₹1.42 lakh at the cap"),
               ("issue size", "₹93.66 Cr"),
               ("dates", "closed 27 Nov · allot 30 Nov · list 2 Dec"),
               ("last book", "1.69x — QIB 4.27x · NII 0.97x · retail 2.35x (Chittorgarh, 17:54 Fri)"),
               ("grey market", "₹1 — it never moved off roughly zero")),
        flags=(("premium ₹1 on a ₹142 issue — effectively none, all the way through", "fail"),
               ("NII under one time at 0.97x", "fail"),
               ("QIB 4.27x is the one strong leg", "pass"),
               ("no confirmed final tally was found; 1.69x is a 17:54 snapshot", "warn")),
        note=(
            siddhivinayak_p.note
            + " <strong>It closed on Friday and allotment is today.</strong> The last reading of the book "
            "was <b>1.69x</b> &mdash; QIB 4.27x, retail 2.35x, <b>NII 0.97x</b> &mdash; taken at 17:54 on "
            "Friday, and no exchange-confirmed final tally was found, so that is a snapshot rather than a "
            "close. The premium never left roughly zero: <b>₹1 on a ₹142 cap</b>, which the haircut takes "
            "to <b>~−1.9%</b>. <b>Nothing was applied for</b> and the card stays only so the listing on "
            "2 December can be recorded against what was said. "
            "<b>One source on this page was discarded rather than averaged in:</b> investorgain&rsquo;s own "
            "subscription page prints 1.69x in one place and 0.41x in another on a 25-Nov data stamp, so it "
            "is internally inconsistent and is not used."
        ),
    )
    return [foodlink, matangi, monomark, swara, integris_p, encube_p, mahanadi, siddhivinayak]


IPOS_2026_11_30 = _for_nov_30()

LEAD_NOV_30 = (
    "<strong>Monday 30 November</strong>, written on <b>Friday evening&rsquo;s</b> boards &mdash; "
    "investorgain&rsquo;s <b>27-Nov 17:02</b> prints and ipowatch&rsquo;s board dated 27 November "
    "with no clock. <strong>The two boards print the same premium on every single row, which means "
    "they are one opinion and not two</strong>; chittorgarh&rsquo;s board returned no records at all "
    "and is not used. Every figure here is Friday&rsquo;s &mdash; <b>none of it has been re-read since "
    "the market shut</b>, and the weekend sits between it and the open. "
    "<strong>Foodlink is the page, and its call is now final: SKIP.</strong> The premium has fallen in "
    "every print &mdash; &#8377;21 &rarr; &#8377;18 &rarr; &#8377;7 &rarr; <b>&#8377;4</b> &mdash; "
    "and day 2 of its book closed at <b>1.49x carried by retail at 4.06x</b>, with QIB ex-anchor at "
    "exactly <b>1.00x</b> and NII at <b>0.74x</b>. <b>It closes today</b>, so there is no later pass. "
    "<strong>Mahanadi listed on Friday at a discount</strong> &mdash; &#8377;134.00 on the NSE against "
    "a &#8377;136 issue, <b>&minus;1.47%</b>, where this page had said ~&minus;2.1%. The model was "
    "right on direction and close on size, and the print is recorded. "
    "<strong>Three issues open this week</strong>: <b>Matangi</b> tomorrow on a premium that rose to "
    "&#8377;31, <b>Monomark</b> on Wednesday at &#8377;20 &mdash; the highest on the board &mdash; and "
    "<b>Swara</b> on Wednesday, whose zero premium finally became a &#8377;3 that the haircut takes "
    "back to nothing. Crystal&rsquo;s card is retired, having listed on Thursday. <strong>How to read a card:</strong> the badge and the first line are <b>today&rsquo;s</b> call, and the body below them is a running diary, <b>oldest entry first</b>, kept so a call can be checked against what was said when it was made. <b>A sentence in the middle of a card is not a current statement</b> &mdash; the last bolded paragraph is. <strong>&#9888; The auto-generated IPO board above this section says no mainboard issue is open or upcoming.</strong> That board is reading an empty table in the service; <b>this section is the one that was checked.</b>"
)

FOOTNOTE_NOV_30 = (
    "<strong>Where these figures come from, and when they were read.</strong> investorgain&rsquo;s live "
    "GMP board, stamped <b>27-Nov 17:02</b> on every row but Vishwas Refoils (16:58) and Integris "
    "(05:55); ipowatch&rsquo;s board, dated <b>27 November</b> with no clock. "
    "<strong>&#9888; The two boards agree on every GMP row to the rupee.</strong> That is normally "
    "reported as confirmation and it should not be: identical numbers across two boards means one "
    "source, not two independent readings. <b>No premium on this page has a second opinion behind it.</b> "
    "Chittorgarh returned &ldquo;Total Records: 0&rdquo; and was not usable at all. "
    "<strong>Everything here is Friday evening&rsquo;s and the weekend has passed over it</strong> &mdash; "
    "the premiums will have moved before the 09:30 pass, which is where these numbers get re-read. "
    "<strong>Haircut applied, and said:</strong> every premium is cut by the <b>2.6 points</b> measured "
    "over 295 listings (r&nbsp;=&nbsp;0.87 against the actual listing gain). Foodlink 2.09% &rarr; "
    "~&minus;0.5%, Matangi 18.02% &rarr; ~+15.4%, Monomark 30.77% &rarr; ~+28.2%, Swara 2.70% &rarr; "
    "~+0.1%, Siddhivinayak 0.70% &rarr; ~&minus;1.9%. "
    "<strong>Two listings were measured this week and they pull opposite ways.</strong> Crystal came in "
    "<b>4.04 points worse</b> than the model said; <b>Mahanadi within 0.6 of a point</b>, &minus;1.47% "
    "on an NSE open against ~&minus;2.1% expected. <b>Two listings do not re-fit a constant measured "
    "over 295</b>; both are written down for the next re-fit and the haircut stays at 2.6. "
    "<strong>Subscription figures, and which are final:</strong> Foodlink <b>1.49x</b> is an intraday "
    "snapshot at 16:54 Friday, day 2 of 3, <b>not an exchange-confirmed close</b> &mdash; two other "
    "trackers printed 1.42x and 1.46x the same afternoon. Siddhivinayak <b>1.69x</b> is a 17:54 snapshot "
    "on its closing day, with no confirmed final tally found. Mahanadi <b>1.52x</b> is final. Matangi, "
    "Monomark, Swara, Encube and Integris are not open. "
    "<strong>Mahanadi&rsquo;s listing-day figures are secondary throughout:</strong> three sources agree "
    "on the &#8377;134.00 NSE open and three on the &#8377;133.15 BSE open, but <b>none is exchange-direct</b>, "
    "the day&rsquo;s high and low disagree between sources, and the &#8377;132.50 close is a single "
    "vendor&rsquo;s 15:30 last price. <b>The opens are solid; the range and the close are indicative and "
    "are labelled so on the card.</b> "
    "<strong>Still without a band:</strong> Encube Ethicals appears on ipowatch alone, dated 3&ndash;7 "
    "December, with no band, no size and no premium, and is on no second board. Integris Medtech is TBA "
    "on both, its ipowatch row still dated <b>26 November</b>. Neither can be judged. "
    "<strong>The SME board, for completeness</strong>, none of it applied for: Airpro Technology (NSE SME, "
    "&#8377;99, lot 1,200, &#8377;35.64 Cr) opened Friday and closes 1 Dec at <b>0.79x</b> on day 1, "
    "premium &#8377;3; A J Packaging (NSE SME, &#8377;175&ndash;180, lot 800 &asymp; &#8377;1.44 lakh) "
    "opens 1 Dec on a &#8377;24 premium; Vishwas Refoils (BSE SME, &#8377;85&ndash;90, lot 1,600) opens "
    "3 Dec on <b>&#8377;0</b>. <b>Every SME lot here is a lakh or more</b>, which is the reason none of "
    "them is a candidate regardless of premium. "
    "<strong>Two mainboard names sit on ipowatch&rsquo;s ticker as TBA with nothing attached</strong> "
    "&mdash; Milestone Gears and Hindustan Coca Cola. Neither is on investorgain and neither can be "
    "placed in this week. "
    "<b>Six mainboard issues are tracked; one closes today, three open this week, two have no band.</b> "
    "<strong>The odds on this page are judgements, not measurements</strong>: the backtest gives the bias "
    "and the fit, not a hit rate at a given premium."
)


def _for_nov_30_0930() -> list[IPO]:
    """30 November, 09:30 open-slot pass over the Friday-evening page. The
    weekend's boards re-read: investorgain stamped 30-Nov 08:37 (Foodlink's own
    page 09:02), ipowatch dated 30 November. The two boards no longer agree to
    the rupee on Foodlink and Swara, so for the first time this week they are two
    readings. Encube now has a band; Integris has dates and still no band.
    Derived from the _for_nov_30 cards, which stay above."""
    foodlink_s, matangi_s, monomark_s, swara_s, integris_s, encube_s, mahanadi_s, siddhivinayak_s = (
        _for_nov_30()
    )
    foodlink = replace(
        foodlink_s,
        gmp="₹3.5 — 1.83% on ₹191 (investorgain 30-Nov 09:02) · ipowatch ₹3, 1.57%, dated 30 Nov",
        gmp_pct=1.83,
        expected="~−0.8%",
        flags=(("premium ₹21 → ₹18 → ₹7 → ₹4 → ₹3.5 — it has fallen in every print", "fail"),
               ("after the haircut the expected listing is negative on both boards", "fail"),
               ("QIB ex-anchor exactly 1.00x after two of three days", "fail"),
               ("NII 0.74x — the big-ticket book is not covered", "fail"),
               ("day 3 bidding had not opened at 09:30 — no third-day number exists yet", "warn"),
               ("anchor book filled at the cap — ₹162.34 Cr, 12 investors", "pass")),
        note=(
            foodlink_s.note
            + " <strong>09:30, closing day: SKIP stands, and the premium fell again over the weekend.</strong> "
            "investorgain&rsquo;s own Foodlink page reads <b>₹3.5</b> at 09:02 today (<b>1.83%</b> of the cap, "
            "<b>~&minus;0.8%</b> after the 2.6-point haircut); ipowatch reads <b>₹3</b> (1.57%, ~&minus;1.0%). "
            "The boards now differ by fifty paise, so this is two readings rather than one, and both are negative "
            "after the haircut. <b>The subscription figure is still Friday&rsquo;s 1.49x</b> &mdash; bidding on the "
            "last day opens at 10:00, so at 09:30 there is no day-3 number to read, and the 1.49x is a day-2 "
            "snapshot, not a final. The midday pass reads the book before the 17:00 close. His call."
        ),
    )
    matangi = replace(
        matangi_s,
        gmp="₹30 — 17.44% on ₹172 (investorgain 30-Nov 08:37; ipowatch ₹30, dated 30 Nov)",
        gmp_pct=17.44,
        expected="~+14.8%",
        flags=(("premium ₹30, 17.44% — one rupee off Friday’s ₹31, still the board’s second-best", "pass"),
               ("a small issue at ₹125 Cr, which is where premiums hold best", "pass"),
               ("opens tomorrow — there is no book to read yet", "warn"),
               ("both boards print ₹30 — one opinion on this row, not two", "warn")),
        note=(
            matangi_s.note
            + " <strong>09:30: essentially unchanged.</strong> <b>₹31 &rarr; ₹30</b> over the weekend on both "
            "boards, <b>17.44%</b> on the cap and <b>~+14.8%</b> after the haircut. It opens tomorrow; "
            "PROVISIONAL BUY, retail one lot (87 shares &asymp; ₹14,964), firms on Tuesday&rsquo;s book. "
            "Odds of listing above issue: <b>better than even, roughly two in three</b> at this premium &mdash; "
            "a judgement, not a measured rate."
        ),
    )
    monomark = replace(
        monomark_s,
        gmp="₹19 — 29.23% on ₹65 (investorgain 30-Nov 08:37; ipowatch ₹19, dated 30 Nov)",
        gmp_pct=29.23,
        expected="~+26.6%",
        flags=(("premium ₹19, 29.23% — still the highest on either board", "pass"),
               ("premium ₹24 → ₹20 → ₹19 — three prints lower in a row", "warn"),
               ("opens 2 Dec — there is no book to read yet", "warn"),
               ("both boards print ₹19 — one opinion on this row, not two", "warn")),
        note=(
            monomark_s.note
            + " <strong>09:30: another rupee off.</strong> <b>₹20 &rarr; ₹19</b> on both boards, <b>29.23%</b> "
            "of the ₹65 cap and <b>~+26.6%</b> after the haircut. Still the best expected listing on the board, "
            "but the premium has now slipped in three prints running (₹24 &rarr; ₹20 &rarr; ₹19), and that is a "
            "direction worth watching rather than a level worth celebrating. PROVISIONAL BUY, retail one lot "
            "(225 shares &asymp; ₹14,625). Odds above issue: <b>well above even, roughly four in five</b> &mdash; "
            "a judgement."
        ),
    )
    swara = replace(
        swara_s,
        gmp="₹1.5 — 1.35% on ₹111 (investorgain 30-Nov 08:37) · ipowatch ₹1, 0.90%, dated 30 Nov",
        gmp_pct=1.35,
        expected="~−1.3%",
        flags=(("the ₹3 premium halved over the weekend: ₹0 → ₹3 → ₹1.5", "fail"),
               ("after the haircut it is negative on both boards", "fail"),
               ("issue size cut ₹1,000 Cr → ₹799.88 Cr", "warn"),
               ("half the DRHP issue was an exit — FirstCry’s parent selling ₹300 Cr", "warn")),
        note=(
            swara_s.note
            + " <strong>09:30: the three did not last.</strong> investorgain reads <b>₹1.5</b> (1.35%, "
            "<b>~&minus;1.3%</b> after the haircut) and ipowatch <b>₹1</b> (0.90%, ~&minus;1.7%). Friday&rsquo;s "
            "point that it had climbed out of the zero-premium bucket no longer holds &mdash; it is back next to "
            "it, where the record is <b>6.6% below issue on average and above issue only about 3 times in 10</b>. "
            "LEAN SKIP, closer to SKIP than it was on Friday. Opens Wednesday."
        ),
    )
    encube = replace(
        encube_s,
        call="LEAN SKIP — now priced, all of it an exit, and no premium yet",
        tone="warn",
        dates="anchor 2 Dec · opens 3 Dec · closes 7 Dec · listing ~10 Dec (BSE, NSE)",
        band="₹625 – ₹657",
        size="₹2,830 Cr",
        split="100% offer for sale — the company receives nothing",
        gmp="₹0 — ipowatch, dated 30 Nov · investorgain does not list it",
        gmp_pct=0.0,
        expected="~−2.6% on a ₹0 premium after the haircut; the zero-premium record averages −6.6%",
        apply_as="nothing on a zero premium; re-read when the book opens",
        horizon="listing only, if anything",
        book="not open — opens 3 Dec",
        stats=(("price band", "₹625 – ₹657 (AIR News, CNBC-TV18 via TheReader, Chanakya Nipothi)"),
               ("lot size", "22 shares ≈ ₹14,454 at the cap"),
               ("issue size", "₹2,830 Cr, all OFS — cut from ₹3,000 Cr in the DRHP"),
               ("valuation", "~₹20,034 Cr post-issue; ~45.9x FY26 earnings on one reviewer’s figure"),
               ("retail quota", "35%"),
               ("grey market", "₹0 on ipowatch; not on investorgain"),
               ("odds above issue", "below even — about 3 in 10 on the zero-premium record")),
        flags=(("priced at last: ₹625–657, lot 22", "pass"),
               ("100% OFS — Quadria Capital and holders selling, no money to the company", "warn"),
               ("~45.9x FY26 earnings — not cheap", "warn"),
               ("premium ₹0 on the one board that lists it", "fail"),
               ("one tracker prints a different band, ₹629–658 — outvoted by three", "warn")),
        note=(
            encube_s.note
            + " <strong>30 November, 09:30: it has a price.</strong> The band is <b>₹625&ndash;657</b>, the issue "
            "<b>₹2,830 Cr and entirely an offer for sale</b>, the lot <b>22 shares &asymp; ₹14,454</b>, opening "
            "3 December with the anchor book on the 2nd. The company (the Soframycin brand, backed by Quadria "
            "Capital) receives none of it. <b>The premium is still ₹0</b> on ipowatch and investorgain does not "
            "carry it, so the haircut puts the expected listing at <b>~&minus;2.6%</b>, and the zero-premium "
            "record says <b>&minus;6.6% on average, positive about 3 times in 10</b>. One tracker prints a band of "
            "₹629&ndash;658 and an unlisted-share price of ₹858; three others agree on ₹625&ndash;657, and the "
            "₹858 is not a grey-market premium and is not used. <b>LEAN SKIP</b> until a premium or a book appears."
        ),
    )
    integris = replace(
        integris_s,
        call="NO CALL — dated now, 4 to 8 December, and still no band",
        dates="opens 4 Dec · closes 8 Dec · allotment 9 Dec · listing 11 Dec (investorgain; ipowatch agrees on 4–8 Dec)",
        flags=(("both boards now date it 4 – 8 December", "pass"),
               ("no price band on either board", "fail"),
               ("premium ₹0 / blank — there is no market in it", "fail")),
        note=(
            integris_s.note
            + " <strong>30 November, 09:30: it has dates.</strong> investorgain gives <b>4 Dec open, 8 Dec close, "
            "9 Dec allotment, 11 Dec listing</b>; ipowatch agrees on 4&ndash;8 Dec. Neither has a band and neither "
            "has a premium, so there is still nothing to judge. NO CALL."
        ),
    )
    return [foodlink, matangi, monomark, swara, encube, integris, mahanadi_s, siddhivinayak_s]


IPOS_2026_11_30_0930 = _for_nov_30_0930()

LEAD_NOV_30_0930 = (
    "<strong>30 November, 09:30 open-slot pass</strong> &mdash; the weekend&rsquo;s boards re-read: "
    "investorgain stamped <b>30-Nov 08:37</b> (Foodlink&rsquo;s own page <b>09:02</b>), ipowatch dated "
    "<b>30 November</b>. <strong>Foodlink closes today and stays SKIP</strong>: the premium fell again, "
    "&#8377;4 &rarr; <b>&#8377;3.5</b> (ipowatch &#8377;3), negative after the haircut on both boards, and "
    "the only book figure is still Friday&rsquo;s day-2 <b>1.49x</b> because last-day bidding opens at 10:00. "
    "<strong>Matangi</strong> (opens tomorrow) &#8377;31 &rarr; <b>&#8377;30</b>, ~+14.8% after the haircut; "
    "<strong>Monomark</strong> &#8377;20 &rarr; <b>&#8377;19</b>, ~+26.6%, its third lower print in a row; "
    "<strong>Swara</strong> &#8377;3 &rarr; <b>&#8377;1.5</b>, back beside the zero bucket. "
    "<strong>Encube Ethicals is now priced</strong> &mdash; &#8377;625&ndash;657, &#8377;2,830 Cr, all OFS, "
    "3&ndash;7 Dec &mdash; on a &#8377;0 premium: LEAN SKIP. <strong>Integris</strong> has dates (4&ndash;8 Dec) "
    "and still no band. The Friday-evening cards&rsquo; bodies are kept; the last bolded paragraph on each card is "
    "today&rsquo;s. <strong>&#9888; The auto-generated board above still says no mainboard issue is open or "
    "upcoming. It is wrong: Foodlink is open today.</strong>"
)

FOOTNOTE_NOV_30_0930 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped <b>30-Nov 08:37</b> "
    "(Integris 05:55); its Foodlink page <b>30-Nov 09:02</b>. ipowatch&rsquo;s board, dated <b>30 November</b>, "
    "no clock. <strong>The boards now differ on two rows</strong> &mdash; Foodlink &#8377;3.5 vs &#8377;3 and "
    "Swara &#8377;1.5 vs &#8377;1 &mdash; and agree on Matangi (&#8377;30) and Monomark (&#8377;19), where they "
    "remain one opinion, not two. Encube&rsquo;s band, size and lot come from AIR News, CNBC-TV18 (via TheReader) "
    "and Chanakya Nipothi, which agree; Chittorgarh, IPOji and IPOIndex still show the band as unannounced and "
    "IPOPremium prints &#8377;629&ndash;658. "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, r&nbsp;=&nbsp;0.87). "
    "Foodlink 1.83% &rarr; ~&minus;0.8%; Matangi 17.44% &rarr; ~+14.8%; Monomark 29.23% &rarr; ~+26.6%; "
    "Swara 1.35% &rarr; ~&minus;1.3%; Encube 0% &rarr; ~&minus;2.6%. The spread around that haircut is wider "
    "than the haircut itself (Crystal missed by 4.04 points, Mahanadi by 0.6), so these are centres, not ranges. "
    "<strong>Subscription, and what is final:</strong> Foodlink <b>1.49x</b> is Friday&rsquo;s day-2 snapshot, "
    "<b>not final</b>; day 3 had not started at 09:30. Siddhivinayak 1.69x is a closing-day snapshot with no "
    "confirmed final. Mahanadi 1.52x is final. Nothing else is open. "
    "<strong>Odds are judgements, not measurements</strong>, except the zero-premium figure (&minus;6.6% average, "
    "positive 29% of the time), which is measured."
)


def _for_dec_01() -> list[IPO]:
    """Tuesday 1 December, written on Monday evening's boards — investorgain
    stamped 30-Nov 18:37 (TMC Transformers 16:10) and ipowatch's board, dated
    30 November with no clock.

    Two rows moved enough to change their calls. **Encube Ethicals went from a
    zero premium at 09:30 to Rs 161 by the evening**, the largest one-day move
    this review has recorded on an unopened issue, and it turns a LEAN SKIP into
    a provisional buy. **Integris Medtech is priced at last** — Rs 450-473,
    Rs 1,112.60 Cr, anchors done, 4 to 8 December — and arrives with a Rs 53
    premium, so it stops being a NO CALL. Foodlink closed at 3.1x with its
    premium down to Rs 1, which grades the SKIP rather than revisiting it, and
    Matangi opens this morning. One new name appeared, TMC Transformers, with
    neither band nor premium. Derived from the 30 November 09:30 cards; those
    stay above."""
    foodlink_m, matangi_m, monomark_m, swara_m, encube_m, integris_m, mahanadi_m, siddhivinayak_m = (
        _for_nov_30_0930()
    )
    foodlink = replace(
        foodlink_m,
        call="CLOSED 30 NOV — the SKIP stands, and the book finished at 3.1x",
        dates="opened 26 Nov · closed 30 Nov · allotment today, 1 Dec · listing 3 Dec",
        gmp="₹1 — 0.52% on ₹191 (investorgain 30-Nov 18:37) · ipowatch ₹1, 0.52%, dated 30 Nov",
        gmp_pct=0.52,
        expected="~−2.1%",
        apply_as="closed",
        book="3.1x overall at the close (investorgain) — no QIB/NII/retail split on either board",
        stats=(
            ("price band", "₹181 – ₹191"),
            ("lot size", "78 shares ≈ ₹14,898 at the cap"),
            ("issue size", "₹360.76 Cr"),
            ("final book", "3.1x overall — investorgain, after the 30 Nov close"),
            ("grey market", "₹1 on both boards, stamped 30 Nov evening"),
            ("premium, in sequence", "₹21 → ₹18 → ₹7 → ₹4 → ₹3.5 → ₹1 across six prints"),
            ("what is still open", "allotment today; the 3 Dec listing is the grading"),
        ),
        flags=(
            ("premium ₹21 → ₹1 — it fell in every one of six prints", "fail"),
            ("0.52% is ~−2.1% once the 2.6-point haircut comes off", "fail"),
            ("the final 3.1x is barely twice the 1.49x it carried after day 2", "warn"),
            ("neither board publishes the QIB/NII/retail split of the final", "warn"),
            ("ipowatch still flags the row Open — its status field is stale", "warn"),
        ),
        note=(
            foodlink_m.note
            + " <strong>1 December: it is closed, and the SKIP is a graded call rather than a live "
            "one.</strong> The book finished at <b>3.1x</b> overall on investorgain&rsquo;s reading "
            "&mdash; roughly double the 1.49x it carried into the last day, which is the ordinary "
            "last-day surge and not a rescue. <b>Neither board publishes the QIB, NII and retail "
            "split of that final</b>, so the thing this review actually objected to &mdash; a book "
            "carried by the retail tail while QIB sat at exactly 1.00x &mdash; cannot be checked "
            "against the close. The premium is the clearer signal: <b>₹3.5 &rarr; ₹1</b> over the "
            "closing day, <b>0.52%</b> of the ₹191 cap, <b>~&minus;2.1%</b> after the haircut, and "
            "both boards agree on it for the first time in three sessions. <b>Allotment is today "
            "and it lists on 3 December</b>, which is when this call gets graded alongside "
            "Mahanadi&rsquo;s and Crystal&rsquo;s. One discrepancy said plainly: ipowatch still "
            "flags the row &ldquo;Open&rdquo; while investorgain marks it closed. The issue closed "
            "on 30 November; ipowatch&rsquo;s status field is stale."
        ),
    )
    matangi = replace(
        matangi_m,
        call="BUY — it opens today, at the best risk-adjusted premium on the board",
        tone="pass",
        dates="opens today, 1 Dec · closes 3 Dec · allotment 4 Dec · listing 8 Dec",
        gmp="₹28 — 16.28% on ₹172 (investorgain 30-Nov 18:37; ipowatch ₹28, 16.28%, 30 Nov)",
        gmp_pct=16.28,
        expected="~+13.7%",
        apply_as="retail one lot = 87 shares ≈ ₹14,964 at the cap",
        book="opens this morning — the first real reading arrives tonight",
        stats=(
            ("price band", "₹163 – ₹172"),
            ("lot size", "87 shares ≈ ₹14,964 at the cap"),
            ("issue size", "₹125.16 Cr"),
            ("dates", "1 – 3 Dec · allot 4 Dec · list 8 Dec"),
            ("grey market", "₹28 on both boards, stamped 30 Nov evening"),
            ("premium, in sequence", "₹27 → ₹31 → ₹30 → ₹28 across four prints"),
            ("odds above issue", "better than even — a judgement, not a measured rate"),
        ),
        flags=(
            ("premium ₹28, 16.28% — ~+13.7% after the measured haircut", "pass"),
            ("a small issue at ₹125 Cr, which is where premiums hold best", "pass"),
            ("both boards print ₹28 to the rupee", "pass"),
            ("premium ₹31 → ₹30 → ₹28 — three prints lower in a row", "warn"),
            ("no book yet — bidding opens this morning", "warn"),
        ),
        note=(
            matangi_m.note
            + " <strong>1 December: it opens today, and the call firms to BUY at one retail "
            "lot.</strong> The premium slipped another two rupees over Monday, <b>₹30 &rarr; "
            "₹28</b>, which is <b>16.28%</b> of the ₹172 cap and <b>~+13.7%</b> once the 2.6-point "
            "haircut comes off. <b>That is still the best risk-adjusted number on this board</b>: "
            "Monomark&rsquo;s and Encube&rsquo;s headline premiums are larger, but Monomark has "
            "fallen in four consecutive prints and Encube&rsquo;s premium is one day old. "
            "<b>The direction is the honest caveat</b> &mdash; ₹31 &rarr; ₹30 &rarr; ₹28 is a "
            "drift down, not a collapse, and at ₹125.16 Cr this is the size of issue where a "
            "premium of this order has historically survived to listing. Retail one lot is "
            "<b>87 shares &asymp; ₹14,964</b>; bidding opens this morning and the first book "
            "reading lands tonight. <b>His call, as always, and one lot is the whole of it.</b>"
        ),
    )
    monomark = replace(
        monomark_m,
        gmp="₹17 — 26.15% on ₹65 (investorgain 30-Nov 18:37; ipowatch ₹17, 26.15%, 30 Nov)",
        gmp_pct=26.15,
        expected="~+23.6%",
        flags=(
            ("premium ₹17, 26.15% — still the highest percentage on the board", "pass"),
            ("premium ₹24 → ₹20 → ₹19 → ₹17 — four prints lower in a row", "fail"),
            ("the board's own range on this row is 17 low / 24 high — it sits at the floor", "warn"),
            ("opens tomorrow, 2 Dec — there is no book to read yet", "warn"),
            ("both boards print ₹17 — one opinion on this row, not two", "warn"),
        ),
        note=(
            monomark_m.note
            + " <strong>1 December: a fourth consecutive fall, and that matters more than the "
            "level.</strong> <b>₹19 &rarr; ₹17</b> on both boards, <b>26.15%</b> of the ₹65 cap "
            "and <b>~+23.6%</b> after the haircut &mdash; still the largest percentage here. But "
            "the sequence is <b>₹24 &rarr; ₹20 &rarr; ₹19 &rarr; ₹17</b>, four prints down with "
            "none up, and investorgain&rsquo;s own range column puts the row at <b>17 low against "
            "a 24 high</b>: it is sitting at the bottom of its own week. <b>A premium that has "
            "given back 29% of itself before the book even opens is one being sold into, not bid "
            "for.</b> The call stays PROVISIONAL BUY at one retail lot (225 shares &asymp; "
            "₹14,625) and is decided on Tuesday&rsquo;s book &mdash; but if the next print is "
            "lower again, the sequence outweighs the level and this becomes a skip."
        ),
    )
    swara = replace(
        swara_m,
        gmp="₹1.5 — 1.35% on ₹111 (investorgain 30-Nov 18:37) · ipowatch ₹1, 0.90%, dated 30 Nov",
        gmp_pct=1.35,
        expected="~−1.3%",
        flags=(
            ("unchanged across a full session: ₹1.5 on one board, ₹1 on the other", "warn"),
            ("negative after the haircut on both boards", "fail"),
            ("₹799.88 Cr is far the largest of the three opening this week", "warn"),
            ("issue size cut ₹1,000 Cr → ₹799.88 Cr", "warn"),
            ("half the DRHP issue was an exit", "warn"),
        ),
        note=(
            swara_m.note
            + " <strong>1 December: it did not move all day.</strong> investorgain still reads "
            "<b>₹1.5</b> (1.35%, <b>~&minus;1.3%</b> after the haircut) and ipowatch still "
            "<b>₹1</b> (0.90%, ~&minus;1.7%) &mdash; the same two numbers as the 08:37 print. "
            "<b>An issue that opens tomorrow and whose premium has not moved in a full session is "
            "one nobody is competing for.</b> At <b>₹799.88 Cr</b> it is more than six times the "
            "size of Matangi and four and a half times Monomark, and size is the enemy of a thin "
            "premium. LEAN SKIP, unchanged, and nearer to SKIP than to anything else on this page."
        ),
    )
    encube = replace(
        encube_m,
        call="PROVISIONAL BUY — the zero premium became ₹161 in a single day",
        tone="pass",
        gmp="₹161 — 24.51% on ₹657 (investorgain 30-Nov 18:37) · ipowatch ₹166, 25.27%, 30 Nov",
        gmp_pct=24.51,
        expected="~+21.9% on investorgain’s ₹161; ~+22.7% on ipowatch’s ₹166",
        apply_as="retail one lot = 22 shares ≈ ₹14,454 at the cap",
        horizon="listing only",
        book="not open — anchor 2 Dec, opens 3 Dec",
        stats=(
            ("price band", "₹625 – ₹657"),
            ("lot size", "22 shares ≈ ₹14,454 at the cap"),
            ("issue size", "₹2,830.79 Cr, all OFS — cut from ₹3,000 Cr in the DRHP"),
            ("dates", "anchor 2 Dec · 3 – 7 Dec · allot 8 Dec · list 10 Dec"),
            ("valuation", "~₹20,034 Cr post-issue; ~45.9x FY26 earnings on one reviewer’s figure"),
            ("retail quota", "35%"),
            ("grey market", "₹161 investorgain · ₹166 ipowatch, both 30 Nov evening"),
            ("premium, in sequence", "₹0 → ₹0 → ₹161 — flat for days, then one jump"),
            ("odds above issue", "better than even at this premium — a judgement, not a measurement"),
        ),
        flags=(
            ("premium ₹0 → ₹161 in one session, 24.51% of the cap", "pass"),
            ("~+21.9% after the haircut — the second-best expected listing on the board", "pass"),
            ("both boards now carry it, within five rupees of each other", "pass"),
            ("one day of premium history — there is no sequence to read", "warn"),
            ("100% offer for sale — the company receives nothing", "warn"),
            ("~45.9x FY26 earnings — not cheap", "warn"),
            ("₹2,830 Cr is the largest issue here by a factor of two and a half", "warn"),
        ),
        note=(
            encube_m.note
            + " <strong>1 December: the largest one-day move this review has recorded on an "
            "unopened issue, and it flips the call.</strong> At 09:30 yesterday Encube had "
            "<b>₹0</b> on the one board that listed it. By 18:37 investorgain printed <b>₹161</b> "
            "&mdash; <b>24.51%</b> of the ₹657 cap, <b>~+21.9%</b> after the 2.6-point haircut "
            "&mdash; and ipowatch <b>₹166</b> (25.27%, ~+22.7%). <b>Two boards, five rupees apart, "
            "which makes this two readings rather than one.</b> The LEAN SKIP written yesterday "
            "rested entirely on the absence of a premium, and that reason is gone; it becomes a "
            "<b>PROVISIONAL BUY at one retail lot (22 shares &asymp; ₹14,454)</b>. "
            "<b>What has not changed, and should be weighed against it:</b> the issue is "
            "<b>100% an offer for sale</b>, so the company receives nothing, the valuation is "
            "around <b>45.9x FY26 earnings</b>, and at <b>₹2,830 Cr</b> it is two and a half times "
            "the next-largest name here &mdash; and big issues are where premiums thin out between "
            "the grey market and the listing. <b>It is also one day old.</b> A premium with no "
            "sequence behind it cannot be read the way Matangi&rsquo;s four prints can. The anchor "
            "book is on 2 December and the issue opens on the 3rd; both will say more than "
            "yesterday&rsquo;s jump does. <b>Provisional is doing real work in that call.</b>"
        ),
    )
    integris = replace(
        integris_m,
        call="PROVISIONAL BUY — priced at last, and it arrives with a premium",
        tone="pass",
        dates="opens 4 Dec · closes 8 Dec · allotment 9 Dec · listing 11 Dec",
        band="₹450 – ₹473",
        size="₹1,112.60 Cr",
        split="not itemised on either board",
        gmp="₹53 — 11.21% on ₹473 (investorgain 30-Nov 18:37) · ipowatch does not carry it",
        gmp_pct=11.21,
        expected="~+8.6%",
        apply_as="retail one lot = 31 shares ≈ ₹14,663 at the cap",
        horizon="listing only",
        book="not open — opens 4 Dec",
        stats=(
            ("price band", "₹450 – ₹473 (investorgain; ipowatch’s sidebar agrees)"),
            ("lot size", "31 shares ≈ ₹14,663 at the cap"),
            ("issue size", "₹1,112.60 Cr"),
            ("dates", "4 – 8 Dec · allot 9 Dec · list 11 Dec"),
            ("anchor book", "marked done on investorgain; no amount or investor count published"),
            ("grey market", "₹53 on investorgain only — ipowatch’s GMP table has no Integris row"),
            ("odds above issue", "a little better than even — a judgement, not a measurement"),
        ),
        flags=(
            ("priced at last: ₹450–473, lot 31, after a fortnight of TBA", "pass"),
            ("premium ₹53, 11.21% — ~+8.6% after the haircut", "pass"),
            ("anchor book marked done", "pass"),
            ("one board only — ipowatch does not carry it, so this is a single opinion", "warn"),
            ("one day of premium history", "warn"),
            ("the fresh/OFS split is not published on either board", "warn"),
        ),
        note=(
            integris_m.note
            + " <strong>1 December: it is priced, and the NO CALL ends.</strong> After a fortnight "
            "in which both boards carried it with TBA dates and a TBA band &mdash; and one of them "
            "briefly withdrew the dates altogether &mdash; investorgain now gives the full row: "
            "band <b>₹450&ndash;473</b>, issue <b>₹1,112.60 Cr</b>, lot <b>31 shares &asymp; "
            "₹14,663</b>, open <b>4 December</b>, close <b>8 December</b>, allotment the 9th, "
            "listing the <b>11th</b>, with the <b>anchor book marked done</b>. The premium arrives "
            "with it at <b>₹53</b>, <b>11.21%</b> of the cap, <b>~+8.6%</b> after the haircut. "
            "<b>The caveat is that this is one board.</b> ipowatch&rsquo;s GMP table has no "
            "Integris row at all; its band and dates appear only in a sidebar with no stamp. So "
            "the premium is a single opinion, one day old, on an issue whose fresh-versus-OFS "
            "split neither board publishes &mdash; and for a ₹1,112 Cr medtech issue, how much of "
            "that goes to the company rather than to exiting holders is not a detail. "
            "<b>PROVISIONAL BUY at one retail lot</b>, to be re-read when the RHP figures and a "
            "second board land. It opens on Friday, so there are three sessions to find out."
        ),
    )
    tmc = IPO(
        name="TMC Transformers",
        call="NO CALL — a date, a size, and nothing else",
        tone="warn",
        dates="opens 4 Dec · closes 8 Dec · allotment 9 Dec · listing 11 Dec (investorgain 30-Nov 16:10)",
        band="not announced on either board",
        size="₹550.00 Cr",
        split="not published",
        gmp="none quoted — investorgain prints “--”, ipowatch prints ₹0",
        gmp_pct=0.0,
        expected="n/a — there is no band to express a premium against",
        apply_as="nothing yet — there is no price",
        horizon="not yet a decision — re-read when the RHP lands",
        book="not open — opens 4 Dec",
        stats=(
            ("price band", "not announced; ipowatch’s ticker says TBA"),
            ("lot size", "not published"),
            ("issue size", "₹550.00 Cr (investorgain)"),
            ("dates", "4 – 8 Dec · allot 9 Dec · list 11 Dec"),
            ("grey market", "no quote on either board"),
        ),
        note=(
            "<strong>New on the board on Monday evening.</strong> TMC Transformers appears on "
            "investorgain with a <b>₹550 Cr</b> size and the same window as Integris &mdash; "
            "<b>4 to 8 December</b>, listing the 11th &mdash; and on ipowatch with those dates and "
            "a band of TBA. <b>There is no price band, no lot size and no premium on either "
            "board</b>, and investorgain&rsquo;s row carries the oldest stamp of the night "
            "(<b>16:10</b> against 18:37 for everything else), which usually means the row was "
            "created and not since touched. <b>Nothing here is judgeable yet.</b> It is listed so "
            "that it is on the board before it opens rather than after &mdash; the failure mode "
            "this review has had before is a mainboard issue opening while the page still says "
            "nothing is upcoming. NO CALL."
        ),
        flags=(
            ("dated 4 – 8 December on both boards", "pass"),
            ("no price band on either board", "fail"),
            ("no premium, no lot size, no fresh/OFS split", "fail"),
            ("investorgain’s row is stamped 16:10 — stale against the 18:37 board", "warn"),
        ),
    )
    siddhivinayak = replace(
        siddhivinayak_m,
        call="CLOSED 27 NOV — allotment was yesterday; it never earned a premium",
        note=(
            siddhivinayak_m.note
            + " <strong>1 December: allotment was yesterday.</strong> Neither board publishes a "
            "final subscription for it, so the 1.69x on the last reading stands as the last figure "
            "this review has, and it is a closing-day snapshot rather than a confirmed final. It "
            "is not a decision for this book."
        ),
    )
    return [foodlink, matangi, monomark, swara, encube, integris, tmc, mahanadi_m, siddhivinayak]


IPOS_2026_12_01 = _for_dec_01()

LEAD_DEC_01 = (
    "<strong>1 December, written on Monday evening&rsquo;s boards</strong> &mdash; investorgain "
    "stamped <b>30-Nov 18:37</b> (TMC Transformers <b>16:10</b>), ipowatch dated "
    "<b>30 November</b>. <strong>Two calls change.</strong> <strong>Encube Ethicals</strong> went "
    "from <b>&#8377;0 at 09:30 to &#8377;161 by the evening</b> &mdash; 24.51% of the &#8377;657 "
    "cap, ~+21.9% after the haircut, with ipowatch at &#8377;166 &mdash; so yesterday&rsquo;s LEAN "
    "SKIP, which rested entirely on the absence of a premium, becomes a <b>PROVISIONAL BUY</b>. "
    "<strong>Integris Medtech is priced at last</strong>: &#8377;450&ndash;473, &#8377;1,112.60 "
    "Cr, lot 31, 4&ndash;8 December, anchors done, and a &#8377;53 premium (11.21%, ~+8.6%) "
    "&mdash; the NO CALL ends, <b>PROVISIONAL BUY</b> on one board&rsquo;s opinion. "
    "<strong>Matangi opens this morning</strong> at &#8377;30 &rarr; <b>&#8377;28</b> (~+13.7%), "
    "the best risk-adjusted number here: <b>BUY, one retail lot</b>. <strong>Monomark</strong> "
    "fell a fourth consecutive print, &#8377;19 &rarr; <b>&#8377;17</b>, and sits at the floor of "
    "its own range. <strong>Swara</strong> did not move all day and stays LEAN SKIP. "
    "<strong>Foodlink closed</strong> at <b>3.1x</b> with the premium down to &#8377;1 &mdash; the "
    "SKIP is graded on 3 December. <strong>One new name:</strong> TMC Transformers, &#8377;550 Cr, "
    "4&ndash;8 December, no band, no premium. The earlier cards&rsquo; bodies are kept; the last "
    "bolded paragraph on each card is the 1 December reading."
)

FOOTNOTE_DEC_01 = (
    "<strong>Sources and times.</strong> investorgain&rsquo;s live GMP board, rows stamped "
    "<b>30-Nov 18:37</b> (TMC Transformers <b>16:10</b>, the only stale row). ipowatch&rsquo;s "
    "board, dated <b>30 November</b>, no clock. "
    "<strong>Where the boards differ:</strong> Encube &#8377;161 against &#8377;166, and Integris, "
    "which ipowatch does not carry in its GMP table at all &mdash; its band and dates there come "
    "from an unstamped sidebar. They agree to the rupee on Foodlink (&#8377;1), Matangi "
    "(&#8377;28) and Monomark (&#8377;17), where they are one opinion and not two, and differ by "
    "fifty paise on Swara. "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Matangi 16.28% &rarr; ~+13.7%; Monomark 26.15% &rarr; ~+23.6%; Encube "
    "24.51% &rarr; ~+21.9%; Integris 11.21% &rarr; ~+8.6%; Swara 1.35% &rarr; ~&minus;1.3%; "
    "Foodlink 0.52% &rarr; ~&minus;2.1%. The spread around that haircut is wider than the haircut "
    "itself (Crystal missed by 4.04 points, Mahanadi by 0.6), so these are centres, not ranges. "
    "<strong>Subscription, and what is final:</strong> Foodlink <b>3.1x</b> is investorgain&rsquo;s "
    "post-close overall figure, with <b>no QIB/NII/retail split published on either board</b>. "
    "Siddhivinayak 1.69x is a closing-day snapshot with no confirmed final. Mahanadi 1.52x is "
    "final. Nothing else has a book open. "
    "<strong>Scope.</strong> This review covers mainboard issues. Four SME issues sit in the same "
    "window and are deliberately not graded here: A J Packaging (NSE SME, 1&ndash;3 Dec, &#8377;20 "
    "/ 11.11%), Vishwas Refoils (BSE SME, 3&ndash;7 Dec, &#8377;3 / 3.33%), Airpro Technology "
    "(NSE SME, closes 1 Dec, &#8377;3 / 3.03%, 1.04x) and Shreyas Fabtech (NSE Emerge, 7&ndash;9 "
    "Dec, no premium quoted). "
    "<strong>Odds are judgements, not measurements</strong>, except the zero-premium figure "
    "(&minus;6.6% average, positive 29% of the time), which is measured."
)


def _for_dec_01_0930() -> list[IPO]:
    """1 December, 09:30 open-slot pass over the Monday-evening page. The
    overnight boards re-read: investorgain rows stamped 1-Dec 07:02 (Shreyas
    05:55), ipowatch dated 1 December with no clock, both read at 09:35 IST.
    Matangi's premium rose for the first time in four prints on the morning it
    opens; Integris fell on its second print; TMC Transformers now carries an
    ₹80 premium with no band to set it against. Derived from the _for_dec_01
    cards, which stay above."""
    foodlink_e, matangi_e, monomark_e, swara_e, encube_e, integris_e, tmc_e, mahanadi_e, siddhivinayak_e = (
        _for_dec_01()
    )
    foodlink = replace(
        foodlink_e,
        gmp="₹1 — 0.52% on ₹191 (investorgain 1-Dec 07:02) · ipowatch ₹1, 0.52%, dated 1 Dec",
        note=(
            foodlink_e.note
            + " <strong>09:30: unchanged overnight.</strong> Both boards still read <b>₹1</b> "
            "(<b>~&minus;2.1%</b> after the haircut) and the book still reads <b>3.1x</b> with no "
            "category split. Allotment is today; the 3 December listing grades the SKIP."
        ),
    )
    matangi = replace(
        matangi_e,
        gmp="₹34 — 19.77% on ₹172 (investorgain 1-Dec 07:02; ipowatch ₹34, 19.77%, dated 1 Dec)",
        gmp_pct=19.77,
        expected="~+17.2%",
        book="opens 10:00 today — at 09:35 there is no subscription figure of any kind",
        flags=(
            ("premium ₹28 → ₹34 overnight — the first rise after three falls", "pass"),
            ("19.77% is ~+17.2% after the 2.6-point haircut — best risk-adjusted on the board", "pass"),
            ("a small issue at ₹125 Cr, which is where premiums hold best", "pass"),
            ("it sits at the top of its own range, 21.5 low / 34 high", "warn"),
            ("both boards print ₹34 to the rupee — one opinion, not two", "warn"),
            ("no book yet — bidding opens at 10:00", "warn"),
        ),
        note=(
            matangi_e.note
            + " <strong>09:30, opening day: the premium turned up, and the BUY stands.</strong> "
            "Overnight the row went <b>₹28 &rarr; ₹34</b> on both boards &mdash; <b>19.77%</b> of the "
            "₹172 cap, <b>~+17.2%</b> after the haircut &mdash; which ends the three-print drift "
            "(₹31 &rarr; ₹30 &rarr; ₹28) that last night&rsquo;s card called the honest caveat. "
            "investorgain&rsquo;s own range column puts it at <b>34, the high of 21.5&ndash;34</b>, so "
            "the move is a fresh bid, not a recovery to an old level. <b>Apply as retail, one lot "
            "(87 shares &asymp; ₹14,964), for the listing.</b> Odds of listing above issue: "
            "<b>roughly three in four</b> at this premium &mdash; a judgement, not a measured rate. "
            "<b>There is no subscription number yet</b>: bidding opens at 10:00 and the first "
            "reading the midday pass takes will be a <b>mid-session day-1 figure</b>, not a final. "
            "Closes 3 December. His call."
        ),
    )
    monomark = replace(
        monomark_e,
        gmp="₹17.5 — 26.92% on ₹65 (investorgain 1-Dec 07:02) · ipowatch ₹17, 26.15%, dated 1 Dec",
        gmp_pct=26.92,
        expected="~+24.3% on investorgain’s ₹17.5; ~+23.6% on ipowatch’s ₹17",
        flags=(
            ("premium ₹17.5, 26.92% — still the highest percentage on the board", "pass"),
            ("the fall stopped: ₹17 → ₹17.5 on one board, flat at ₹17 on the other", "pass"),
            ("₹24 → ₹20 → ₹19 → ₹17 → ₹17.5 — the week is still 27% below its high", "warn"),
            ("opens tomorrow, 2 Dec — there is no book to read yet", "warn"),
        ),
        note=(
            monomark_e.note
            + " <strong>09:30: the condition set last night did not trip.</strong> The card said a "
            "fifth lower print would make this a skip. The overnight print is <b>₹17.5</b> on "
            "investorgain (<b>26.92%</b>, <b>~+24.3%</b> after the haircut) and <b>₹17</b> on ipowatch "
            "(26.15%, ~+23.6%) &mdash; flat-to-up, not lower. So the PROVISIONAL BUY at one retail lot "
            "(225 shares &asymp; ₹14,625) stands for tomorrow&rsquo;s open, with the same rule carried "
            "forward: <b>a lower print before it opens outweighs the level</b>. Odds above issue: "
            "<b>roughly four in five</b> &mdash; a judgement."
        ),
    )
    swara = replace(
        swara_e,
        gmp="₹2 — 1.80% on ₹111 (investorgain 1-Dec 07:02; ipowatch ₹2, 1.8%, dated 1 Dec)",
        gmp_pct=1.80,
        expected="~−0.8%",
        flags=(
            ("₹1.5 → ₹2 overnight, and the boards now agree", "warn"),
            ("still negative after the haircut", "fail"),
            ("₹799.88 Cr is the largest of the three opening this week", "warn"),
            ("half the DRHP issue was an exit", "warn"),
        ),
        note=(
            swara_e.note
            + " <strong>09:30: fifty paise firmer, still below zero once the haircut comes "
            "off.</strong> Both boards read <b>₹2</b> (1.80%, <b>~&minus;0.8%</b>). That is the "
            "zero-premium neighbourhood, where the measured record is <b>&minus;6.6% on average and "
            "above issue about 3 times in 10</b>. LEAN SKIP. Opens tomorrow."
        ),
    )
    encube = replace(
        encube_e,
        gmp="₹166 — 25.27% on ₹657 (investorgain 1-Dec 07:02; ipowatch ₹166, dated 1 Dec)",
        gmp_pct=25.27,
        expected="~+22.7%",
        flags=(
            ("premium ₹0 → ₹161 → ₹166 — held and firmed on its second print", "pass"),
            ("~+22.7% after the haircut", "pass"),
            ("the boards now agree to the rupee — one opinion, not the two of last night", "warn"),
            ("100% offer for sale — the company receives nothing", "warn"),
            ("~45.9x FY26 earnings — not cheap", "warn"),
            ("₹2,830 Cr is the largest issue here by a factor of two and a half", "warn"),
        ),
        note=(
            encube_e.note
            + " <strong>09:30: the jump held.</strong> investorgain moved <b>₹161 &rarr; ₹166</b> and "
            "now matches ipowatch exactly &mdash; <b>25.27%</b> of the cap, <b>~+22.7%</b> after the "
            "haircut. That answers last night&rsquo;s worry that a one-day premium might not survive "
            "its second print. It also means the two boards have converged, so this is <b>one "
            "opinion now, not two</b>. PROVISIONAL BUY at one retail lot (22 shares &asymp; ₹14,454), "
            "listing only; anchor book tomorrow, opens 3 December."
        ),
    )
    integris = replace(
        integris_e,
        call="PROVISIONAL BUY, weakening — the premium fell on its second print",
        gmp="₹45 — 9.51% on ₹473 (investorgain 1-Dec 07:02) · ipowatch does not carry it",
        gmp_pct=9.51,
        expected="~+6.9%",
        stats=integris_e.stats[:5]
        + (("grey market", "₹45 on investorgain only; ₹53 last night"),
           ("odds above issue", "about even to a little better — a judgement, not a measurement")),
        flags=(
            ("priced: ₹450–473, lot 31, anchors done", "pass"),
            ("premium ₹53 → ₹45 overnight — down 15% on its second print", "fail"),
            ("~+6.9% after the haircut, and the spread is wider than that", "warn"),
            ("one board only — ipowatch’s GMP table has no Integris row", "warn"),
            ("₹80 sat on this row at 15:40 yesterday and now sits on TMC’s", "warn"),
        ),
        note=(
            integris_e.note
            + " <strong>09:30: lower, and one detail that needs saying.</strong> investorgain now "
            "reads <b>₹45</b> (<b>9.51%</b>, <b>~+6.9%</b> after the haircut), down from ₹53 last "
            "night. ipowatch still has no Integris row. <b>The midday pass yesterday recorded ₹80 "
            "(16.91%) on this row at 15:40</b>; this morning both boards print <b>₹80 on TMC "
            "Transformers</b>, which has no band. Whether that was a row mix-up on the board or "
            "two premiums that happen to match cannot be told from here, so the ₹80 is not used. "
            "On ₹45 the expected listing is single digits on one board, inside the haircut&rsquo;s "
            "own spread. The call stays <b>PROVISIONAL BUY, retail one lot (31 shares &asymp; "
            "₹14,663)</b>, but weaker, and it turns to LEAN SKIP if Thursday&rsquo;s print is lower "
            "again. Opens Friday."
        ),
    )
    tmc = replace(
        tmc_e,
        gmp="₹80 quoted on both boards (investorgain 1-Dec 07:02; ipowatch dated 1 Dec) — with no band",
        expected="n/a — ₹80 against no price band cannot be read as a percentage",
        flags=(
            ("dated 4 – 8 December on both boards", "pass"),
            ("no price band and no lot size on either board", "fail"),
            ("an ₹80 premium appeared overnight — against nothing", "warn"),
            ("₹80 was the figure on Integris’s row at 15:40 yesterday", "warn"),
        ),
        note=(
            tmc_e.note
            + " <strong>09:30: a premium arrived before a price did.</strong> Both boards now print "
            "<b>₹80</b> on TMC Transformers and both still show the band as blank (investorgain "
            "&ldquo;0&rdquo;, ipowatch TBA). <b>A premium with no band to divide it by is not a "
            "number this review can use</b>, and it is the same ₹80 the midday pass saw on "
            "Integris&rsquo;s row yesterday afternoon. NO CALL until the RHP gives a band."
        ),
    )
    return [foodlink, matangi, monomark, swara, encube, integris, tmc, mahanadi_e, siddhivinayak_e]


IPOS_2026_12_01_0930 = _for_dec_01_0930()

LEAD_DEC_01_0930 = (
    "<strong>1 December, 09:30 open-slot pass</strong> &mdash; the overnight boards re-read at "
    "09:35 IST: investorgain rows stamped <b>1-Dec 07:02</b>, ipowatch dated <b>1 December</b>. "
    "<strong>Matangi opens at 10:00 and the BUY stands, firmer</strong>: &#8377;28 &rarr; "
    "<b>&#8377;34</b> on both boards, 19.77%, <b>~+17.2%</b> after the haircut &mdash; the first "
    "rise after three falls. Retail, one lot, listing only. There is <b>no subscription figure "
    "yet</b>; anything read today is mid-session. <strong>Monomark</strong> (opens tomorrow) "
    "stopped falling, &#8377;17 &rarr; <b>&#8377;17.5</b> / &#8377;17, so last night&rsquo;s "
    "skip condition did not trip. <strong>Encube</strong>&rsquo;s jump held, &#8377;161 &rarr; "
    "<b>&#8377;166</b>, and the boards now agree to the rupee. <strong>Integris</strong> fell "
    "&#8377;53 &rarr; <b>&#8377;45</b> (~+6.9%) on its one board: still a provisional buy, weaker. "
    "<strong>TMC Transformers</strong> now shows &#8377;80 on both boards with no band. That is "
    "the same &#8377;80 the midday pass saw on Integris&rsquo;s row yesterday, so it is not used. "
    "<strong>Swara</strong> &#8377;2, LEAN SKIP. <strong>Foodlink</strong> allots today. "
    "<strong>&#9888; The auto-generated board above still says no mainboard issue is open or "
    "upcoming. It is wrong: Matangi opens today.</strong>"
)

FOOTNOTE_DEC_01_0930 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped "
    "<b>1-Dec 07:02</b>; ipowatch&rsquo;s board dated <b>1 December</b>, no clock; both read at "
    "<b>09:35 IST</b>. The boards agree to the rupee on every row they share except Monomark "
    "(&#8377;17.5 against &#8377;17), so on those rows they are one opinion, not two. ipowatch "
    "still has no Integris row in its GMP table. "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Matangi 19.77% &rarr; ~+17.2%; Monomark 26.92% &rarr; ~+24.3% "
    "(26.15% &rarr; ~+23.6% on ipowatch); Encube 25.27% &rarr; ~+22.7%; Integris 9.51% &rarr; "
    "~+6.9%; Swara 1.80% &rarr; ~&minus;0.8%; Foodlink 0.52% &rarr; ~&minus;2.1%. The spread "
    "around the haircut is wider than the haircut itself (Crystal missed by 4.04 points, Mahanadi "
    "by 0.6), so these are centres, not ranges. "
    "<strong>Subscription, and what is final:</strong> Matangi&rsquo;s book opens at 10:00, so "
    "<b>no figure exists at 09:30</b>; any number taken today is a mid-session snapshot. Foodlink "
    "<b>3.1x</b> is investorgain&rsquo;s post-close overall figure, with no category split. "
    "Mahanadi 1.52x is final. "
    "<strong>Odds are judgements, not measurements</strong>, except the zero-premium figure "
    "(&minus;6.6% average, positive 29% of the time), which is measured."
)


def _for_dec_02() -> list[IPO]:
    """2 December, pre-open pass, written at 00:50 IST off the 1 December
    close. Three things moved and each one is a decision: Matangi closed day 1
    at 9.68x with its premium intact; Monomark printed lower on investorgain
    on the morning it opens, which is exactly the condition last night's card
    said would outweigh the level; and Integris fell a second time, ₹53 → ₹45
    → ₹24, which trips its own stated skip rule a day early. TMC Transformers
    finally has a price band, so its premium becomes a number. Derived from
    the _for_dec_01_0930 cards, which stay above."""
    foodlink_e, matangi_e, monomark_e, swara_e, encube_e, integris_e, tmc_e, mahanadi_e, siddhivinayak_e = (
        _for_dec_01_0930()
    )
    foodlink = replace(
        foodlink_e,
        gmp="₹1.25 — 0.65% on ₹191 (investorgain 1-Dec 20:37) · ipowatch ₹1, 0.52%, dated 1 Dec",
        call="SKIP — ~−2.0% on the higher board, ~−2.1% on the lower, once the 2.6-point haircut comes off",
        note=(
            foodlink_e.note
            + " <strong>2 Dec pre-open: allotted, and it lists tomorrow.</strong> The premium "
            "closed the day at <b>₹1.25</b> on one board and <b>₹1</b> on the other &mdash; "
            "<b>~&minus;2.0%</b> and <b>~&minus;2.1%</b> after the haircut, which is the same "
            "answer twice. <b>The 3 December listing is what "
            "grades this SKIP</b>, and it is the only call on this page that gets a verdict "
            "rather than another opinion."
        ),
    )
    matangi = replace(
        matangi_e,
        call="BUY — retail, one lot, for the listing. Day 2 of 3.",
        gmp="₹34 — 19.77% on ₹172, unchanged through day 1 (investorgain 1-Dec 20:37; ipowatch ₹34, 19.77%, dated 1 Dec)",
        book="day 1 closed 9.68x overall — QIB 10.52x · NII 11.42x · retail 8.47x (investorgain, 1 Dec 17:54)",
        stats=matangi_e.stats[:5]
        + (("day-1 book", "9.68x overall; QIB 10.52x, NII 11.42x, retail 8.47x"),
           ("odds above issue", "roughly three in four — a judgement, not a measured rate")),
        flags=(
            ("day 1 closed 9.68x with every category above 8x — institutions did not sit it out", "pass"),
            ("the premium held ₹34 all day instead of fading into the book", "pass"),
            ("19.77% is ~+17.2% after the 2.6-point haircut — still the best risk-adjusted here", "pass"),
            ("a small issue at ₹125 Cr, which is where premiums hold best", "pass"),
            ("FY24 is standalone, so FY25’s +316% PAT is not a like-for-like jump", "warn"),
            ("the 30 Jun 2026 stub runs at thinner margins than FY26", "warn"),
            ("both boards print ₹34 to the rupee — one opinion, not two", "warn"),
        ),
        note=(
            matangi_e.note
            + " <strong>2 Dec pre-open: day 1 answered the open question, and the answer was "
            "good.</strong> The book closed its first day at <b>9.68x overall</b> &mdash; "
            "<b>QIB 10.52x, NII 11.42x, retail 8.47x</b> &mdash; which is the rare shape where no "
            "category is carrying the others. The premium did <b>not</b> fade against that: both "
            "boards still read <b>₹34</b>, 19.77%, <b>~+17.2%</b> after the haircut, the same "
            "figure that stood before bidding opened. <b>The BUY stands and is firmer than it was "
            "yesterday morning.</b> Retail, one lot (87 shares &asymp; ₹14,964), listing only. "
            "<b>Two things on the numbers that are caveats and not blockers:</b> FY24 is reported "
            "standalone while FY25 and FY26 are consolidated, so the +316% FY25 PAT jump is not "
            "like-for-like &mdash; and the FY24 net worth is printed as 40.20 consolidated against "
            "77.83 standalone, which is the same discontinuity showing up twice. The June-2026 "
            "stub (income 47.93, PAT 6.42) runs at a thinner margin than FY26 did. Closes "
            "tomorrow, 3 December. His call."
        ),
    )
    monomark = replace(
        monomark_e,
        call="SKIP — the stated condition tripped, and the June quarter is worse than the year",
        tone="fail",
        gmp="₹15 — 23.08% on ₹65 (investorgain 1-Dec 20:37) · ipowatch ₹17, 26.15%, dated 1 Dec",
        gmp_pct=23.08,
        expected="~+20.5% on investorgain’s ₹15; ~+23.6% on ipowatch’s ₹17",
        flags=(
            ("₹17.5 → ₹15 on investorgain — the fifth lower print, on the morning it opens", "fail"),
            ("June-2026 quarter ROE 2.56% against 27.27% for FY26", "fail"),
            ("June-2026 PAT margin 2.12% against 4.61%; EBITDA margin 5.41% against 8.67%", "fail"),
            ("no June revenue or PAT figure is published — only the ratios", "fail"),
            ("working capital is ₹120.00 Cr of a ₹175.50 Cr issue — 68%", "warn"),
            ("net worth rose ₹43.48 Cr against PAT of ₹25.90 Cr, unexplained", "warn"),
            ("the boards disagree: one fell, the other is flat at ₹17", "warn"),
            ("₹24 → ₹20 → ₹19 → ₹17 → ₹17.5 → ₹15 — 37.5% below its own high", "fail"),
            ("named clients are real: Vedanta, Adani, Aditya Birla, L&T, Tata, Shree Cement", "pass"),
            ("FY26 income +18.3% and PAT +42.2% on the full year", "pass"),
        ),
        note=(
            monomark_e.note
            + " <strong>2 Dec pre-open: the condition this card set last night has "
            "tripped.</strong> The rule written here yesterday was plain &mdash; <i>a lower print "
            "before it opens outweighs the level</i> &mdash; and investorgain now reads <b>₹15</b> "
            "against ₹17.5, the fifth lower print in six. ipowatch is flat at ₹17, so <b>the "
            "boards disagree and only one of them moved</b>; that is said rather than averaged "
            "away. On the level alone this is still the highest percentage premium on the page "
            "(<b>23.08%</b>, <b>~+20.5%</b> after the haircut), and on the rule it is a skip. "
            "<strong>The accounts argue the same way.</strong> The full year looks strong &mdash; "
            "income ₹564.74 Cr (+18.3%), PAT ₹25.90 Cr (+42.2%), RoNW 22.19% &mdash; but the "
            "<b>quarter ended 30 June 2026 collapses against it</b>: ROE <b>2.56%</b> against "
            "27.27%, PAT margin <b>2.12%</b> against 4.61%, EBITDA margin <b>5.41%</b> against "
            "8.67%, and <b>no June revenue or PAT figure is published at all</b> &mdash; only the "
            "ratios they imply. Two thirds of the issue (₹120.00 Cr of ₹175.50 Cr) is working "
            "capital, and net worth rose ₹43.48 Cr against ₹25.90 Cr of profit without the gap "
            "being explained. <b>SKIP.</b> If the premium turns back up tomorrow this reverts to a "
            "judgement call on the level, but the June quarter does not revert."
        ),
    )
    swara = replace(
        swara_e,
        call="SKIP — a premium at zero, and the earnings behind it have gone sideways for three years",
        tone="fail",
        gmp="₹2 — 1.80% on ₹111 (investorgain 1-Dec 20:37; ipowatch ₹2, 1.8%, dated 1 Dec)",
        flags=(
            ("₹2 is 1.80%, which is ~−0.8% after the haircut", "fail"),
            ("FY25 PAT fell 14.1%; FY26’s +18.5% leaves PAT only 1.7% above FY24", "fail"),
            ("post-issue P/E 48.26x — and it is struck on annualised June-quarter earnings", "fail"),
            ("₹300 Cr of the ₹799.88 Cr issue is promoters selling: Brainbees ₹150 Cr, Anadya ₹150 Cr", "fail"),
            ("stated objects total ₹325.71 Cr against a ₹499.88 Cr fresh issue", "warn"),
            ("borrowing ₹443.06 Cr against net worth ₹553.22 Cr", "warn"),
            ("largest Indian contract manufacturer of disposable hygiene by value, FY2025", "pass"),
            ("income ₹1,212.44 Cr, +26.3% on FY25", "pass"),
        ),
        note=(
            swara_e.note
            + " <strong>2 Dec, opening day: the SKIP is confirmed and the reasons have "
            "multiplied.</strong> The premium is <b>₹2</b> on both boards &mdash; 1.80%, "
            "<b>~&minus;0.8%</b> after the haircut &mdash; which is the zero-premium neighbourhood "
            "where the measured record is <b>&minus;6.6% on average and above issue about 3 times "
            "in 10</b>. That alone is the call. The accounts say the same thing more slowly. "
            "Revenue does grow (₹766.61 &rarr; ₹959.67 &rarr; ₹1,212.44 Cr), but <b>profit does "
            "not</b>: PAT went ₹93.97 &rarr; ₹80.67 &rarr; ₹95.59 Cr, so FY25 <i>fell</i> 14.1% "
            "and FY26&rsquo;s much-quoted +18.5% is measured off that dip &mdash; three years on, "
            "PAT is <b>1.7% above where it started</b>. The June-2026 stub (income ₹334.83 Cr, PAT "
            "₹16.61 Cr) is thinner still, and the <b>post-issue P/E of 48.26x is struck by "
            "annualising it</b>, which is how a 28.4x pre-issue multiple becomes a 48x one. "
            "<b>₹300 Cr of the issue is the promoters taking money out</b> &mdash; Brainbees "
            "Solutions (FirstCry) ₹150 Cr and Anadya Bon Merchari LLP ₹150 Cr &mdash; and of the "
            "₹499.88 Cr fresh half, only ₹325.71 Cr has a stated use (capex ₹198.21 Cr, debt "
            "₹100.00 Cr, subsidiary debt ₹27.50 Cr), with the balance and the &ldquo;unidentified "
            "acquisitions&rdquo; line carrying no amount. <b>SKIP.</b> Closes 4 December."
        ),
    )
    encube = replace(
        encube_e,
        gmp="₹186 — 28.31% on ₹657 (investorgain 1-Dec 20:37) · ipowatch ₹165, 25.11%, dated 1 Dec",
        gmp_pct=28.31,
        expected="~+25.7% on investorgain’s ₹186; ~+22.5% on ipowatch’s ₹165",
        flags=(
            ("₹0 → ₹161 → ₹166 → ₹186 on investorgain — three prints up", "pass"),
            ("~+25.7% after the haircut on the higher board", "pass"),
            ("the boards split again: ₹186 against ₹165, a 12.7% gap", "warn"),
            ("100% offer for sale — the company receives nothing", "warn"),
            ("~45.9x FY26 earnings — not cheap", "warn"),
            ("₹2,830.79 Cr is the largest issue on this page by a factor of three", "warn"),
        ),
        note=(
            encube_e.note
            + " <strong>2 Dec pre-open: higher on one board, and the two have parted "
            "again.</strong> investorgain closed the day at <b>₹186</b> (<b>28.31%</b>, "
            "<b>~+25.7%</b> after the haircut) against ipowatch&rsquo;s <b>₹165</b> (25.11%, "
            "~+22.5%). Yesterday morning they agreed to the rupee and this review said so; today "
            "they are <b>12.7% apart</b>, which is worth more than either figure &mdash; a "
            "disagreement is two opinions, and two opinions beat one. The direction is up on both "
            "against last week&rsquo;s zero. <b>PROVISIONAL BUY stands</b> at one retail lot (22 "
            "shares &asymp; ₹14,454), listing only. Anchor book today; opens 3 December. The "
            "structural objection has not moved: <b>every rupee of ₹2,830.79 Cr goes to selling "
            "shareholders</b>, at ~45.9x FY26."
        ),
    )
    integris = replace(
        integris_e,
        call="LEAN SKIP — the premium has fallen 55% in two prints, which is its own stated rule",
        tone="fail",
        gmp="₹24 — 5.07% on ₹473 (investorgain 1-Dec 20:37) · ipowatch still does not carry it",
        gmp_pct=5.07,
        expected="~+2.5%",
        stats=integris_e.stats[:5]
        + (("grey market", "₹24 on investorgain only; ₹45 yesterday morning, ₹53 the night before"),
           ("odds above issue", "a coin toss at best — a judgement, not a measurement")),
        flags=(
            ("₹53 → ₹45 → ₹24 — down 55% in two prints", "fail"),
            ("~+2.5% after the haircut, which is inside the haircut’s own error", "fail"),
            ("one board only — ipowatch’s GMP table still has no Integris row", "warn"),
            ("₹80 sat on this row at 15:40 on 30 Nov and has never been explained", "warn"),
            ("priced: ₹450–473, lot 31, anchors done", "pass"),
        ),
        note=(
            integris_e.note
            + " <strong>2 Dec pre-open: the skip condition fired a day early.</strong> Yesterday "
            "morning this card said it would turn to LEAN SKIP <i>if Thursday&rsquo;s print is "
            "lower again</i>. It did not wait for Thursday: investorgain closed at <b>₹24</b>, "
            "down from ₹45, which makes the run <b>₹53 &rarr; ₹45 &rarr; ₹24 &mdash; 55% gone in "
            "two prints</b>. At 5.07% the expected listing is <b>~+2.5%</b>, which is smaller than "
            "the error on the haircut that produced it, so the honest reading is <b>not a small "
            "gain but no information</b>. Still one board only. <b>LEAN SKIP.</b> Opens 4 "
            "December; if the premium rebuilds before then this is worth re-reading, but a "
            "two-print collapse this size rarely does."
        ),
    )
    tmc = replace(
        tmc_e,
        call="NO CALL — but it has a price band now, so the premium is finally a number",
        tone="warn",
        gmp="₹56 — 8.72% on a band of ₹611–642 (ipowatch, dated 1 Dec; investorgain ₹56 against a blank band)",
        gmp_pct=8.72,
        expected="~+6.1%",
        band="₹611 – ₹642 (ipowatch; investorgain’s band column is still blank)",
        flags=(
            ("a band appeared: ₹611–642 on ipowatch — the first price this issue has had", "pass"),
            ("₹56 is 8.72% of the cap, ~+6.1% after the haircut", "warn"),
            ("investorgain still prints the band as blank, so the band is one source", "warn"),
            ("the ₹80 that sat here yesterday is gone, and was never explained", "warn"),
            ("dated 4 – 8 December on both boards", "pass"),
        ),
        note=(
            tmc_e.note
            + " <strong>2 Dec pre-open: the price arrived, and the ₹80 did not survive it.</strong> "
            "ipowatch now carries a band of <b>₹611&ndash;642</b> &mdash; the first price this "
            "issue has had on either board &mdash; and against it the premium reads <b>₹56</b>, "
            "<b>8.72%</b>, <b>~+6.1%</b> after the haircut. Yesterday morning both boards showed "
            "<b>₹80 against nothing</b>, and the day before that the same ₹80 sat on "
            "Integris&rsquo;s row; it has now vanished from here without ever being explained, "
            "which is the clearest evidence yet that it was a board error and not a quote. "
            "investorgain&rsquo;s band column is <b>still blank</b>, so the band itself is one "
            "source, not two. <b>NO CALL</b> until the second board prices it. Opens 4 December."
        ),
    )
    return [foodlink, matangi, monomark, swara, encube, integris, tmc, mahanadi_e, siddhivinayak_e]


IPOS_2026_12_02 = _for_dec_02()

LEAD_DEC_02 = (
    "<strong>2 December, pre-open</strong> &mdash; written at <b>00:50 IST</b> off the 1 December "
    "close, so <b>every figure on this page is stamped 1 December</b>: investorgain rows "
    "<b>1-Dec 20:37</b>, ipowatch dated <b>1 December</b>, Matangi&rsquo;s book <b>1 Dec 17:54</b>. "
    "No board had refreshed for the 2nd when this was written. "
    "<strong>Matangi is the one BUY and it got better</strong>: day 1 closed <b>9.68x</b> &mdash; "
    "QIB 10.52x, NII 11.42x, retail 8.47x, no category carrying the others &mdash; and the premium "
    "held <b>&#8377;34</b> (19.77%, <b>~+17.2%</b>) instead of fading into the book. Retail, one "
    "lot, listing only, closes tomorrow. "
    "<strong>Two issues open today and this review takes neither.</strong> "
    "<b>Monomark</b> printed <b>&#8377;17.5 &rarr; &#8377;15</b> on investorgain on the morning it "
    "opens, which is precisely the condition yesterday&rsquo;s card said would outweigh the level "
    "&mdash; and its <b>June-2026 quarter collapses against its own year</b> (ROE 2.56% vs 27.27%, "
    "PAT margin 2.12% vs 4.61%), with no June revenue or PAT published at all. <b>SKIP.</b> "
    "<b>Swara</b> is &#8377;2, 1.80%, <b>~&minus;0.8%</b> after the haircut &mdash; and behind it, "
    "PAT has gone <b>93.97 &rarr; 80.67 &rarr; 95.59</b>, which is 1.7% of growth in three years "
    "against a <b>48.26x post-issue multiple struck on annualised stub earnings</b>, while "
    "promoters take <b>&#8377;300 Cr</b> out through the OFS. <b>SKIP.</b> "
    "<strong>Integris fell a second time</strong>, &#8377;45 &rarr; <b>&#8377;24</b> &mdash; "
    "&#8377;53 &rarr; &#8377;45 &rarr; &#8377;24, 55% gone in two prints &mdash; which fires the "
    "skip rule this page set for Thursday, a day early. <b>LEAN SKIP.</b> "
    "<strong>Encube</strong> rose to <b>&#8377;186</b> on investorgain but ipowatch reads "
    "&#8377;165; after a day of agreeing they are <b>12.7% apart</b>. Provisional buy, opens "
    "tomorrow. <strong>TMC Transformers finally has a band</strong> &mdash; &#8377;611&ndash;642 "
    "&mdash; so its &#8377;56 is <b>8.72%</b>; the unexplained &#8377;80 is gone. "
    "<strong>Foodlink lists tomorrow and grades its own SKIP.</strong> There is <b>no mainboard "
    "listing today</b>."
)

FOOTNOTE_DEC_02 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped "
    "<b>1-Dec 20:37</b>; ipowatch&rsquo;s board, every row&rsquo;s LAST UPDATED reading "
    "<b>1 Dec 2026</b>; Matangi&rsquo;s subscription from investorgain, <b>1 Dec 17:54</b>. All "
    "read at <b>00:45&ndash;00:50 IST on 2 December</b>, which is before either board&rsquo;s "
    "first refresh of the day, so <b>nothing here is a 2 December figure</b> and none of it should "
    "be read as one. "
    "<strong>Where the boards disagree, both are printed:</strong> Monomark &#8377;15 against "
    "&#8377;17, Encube &#8377;186 against &#8377;165, Foodlink &#8377;1.25 against &#8377;1. They "
    "agree to the rupee on Matangi (&#8377;34), Swara (&#8377;2) and TMC (&#8377;56), so on those "
    "three they are <b>one opinion, not two</b>. ipowatch&rsquo;s GMP table carries <b>no row</b> "
    "for Integris Medtech, Travelstack Tech or Gujarat Victory Forgings, and its visible table "
    "shows 10 of 15 tracked issues with a second page that was not read. "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Matangi 19.77% &rarr; ~+17.2%; Monomark 23.08% &rarr; ~+20.5% (26.15% "
    "&rarr; ~+23.6% on ipowatch); Encube 28.31% &rarr; ~+25.7% (25.11% &rarr; ~+22.5%); TMC 8.72% "
    "&rarr; ~+6.1%; Integris 5.07% &rarr; ~+2.5%; Swara 1.80% &rarr; ~&minus;0.8%; Foodlink 0.65% "
    "&rarr; ~&minus;2.0%. The spread around the haircut is wider than the haircut itself (Crystal "
    "missed by 4.04 points, Mahanadi by 0.6), <b>which is why Integris&rsquo;s ~+2.5% is written "
    "here as no information rather than as a small gain</b>. "
    "<strong>What is final and what is not:</strong> Matangi&rsquo;s 9.68x is a <b>day-1 close, "
    "not a final</b> &mdash; the book runs to 3 December and the last day is where retail books "
    "normally arrive. Foodlink&rsquo;s 3.1x is final. Mahanadi&rsquo;s 1.52x is final. "
    "<strong>Odds are judgements, not measurements</strong>, except the zero-premium figure "
    "(&minus;6.6% average, positive 29% of the time), which is measured over 295 listings and is "
    "the whole of the Swara call."
)


def _for_dec_02_0930() -> list[IPO]:
    """2 December, 09:30 open-slot pass over the 00:50 pre-open page. The
    boards refreshed overnight: investorgain rows stamped 2-Dec 06:34–06:37,
    ipowatch dated 2 December, both read at 09:35 IST. The two boards that
    disagreed last night now agree on every row they share. TMC's premium
    more than halved once both boards priced it; Travelstack Tech is new on
    the board at ₹0. Derived from the _for_dec_02 cards, which stay above."""
    foodlink_e, matangi_e, monomark_e, swara_e, encube_e, integris_e, tmc_e, mahanadi_e, siddhivinayak_e = (
        _for_dec_02()
    )
    foodlink = replace(
        foodlink_e,
        gmp="₹1.25 — 0.65% on ₹191 (investorgain 2-Dec 06:37) · ipowatch ₹1, 0.52%, dated 2 Dec",
        note=(
            foodlink_e.note
            + " <strong>09:30: unchanged.</strong> ₹1.25 / ₹1, the same as last night. Lists "
            "tomorrow, 3 December."
        ),
    )
    matangi = replace(
        matangi_e,
        gmp="₹34 — 19.77% on ₹172 (investorgain 2-Dec 06:37; ipowatch ₹34, 19.77%, dated 2 Dec)",
        book="day 1 closed 9.68x overall — QIB 10.52x · NII 11.42x · retail 8.47x (investorgain, 1 Dec 17:54); day 2 bidding opens 10:00",
        note=(
            matangi_e.note
            + " <strong>09:30, day 2: the premium held overnight.</strong> Both boards still read "
            "<b>₹34</b> (19.77%, <b>~+17.2%</b> after the haircut). Day-2 bidding opens at 10:00, so "
            "<b>the 9.68x is still the latest figure and it is a day-1 close, not a final</b>. "
            "BUY stands: retail, one lot (87 shares &asymp; ₹14,964), for the listing. Odds of "
            "listing above issue: <b>roughly three in four</b>, a judgement. Closes tomorrow. His call."
        ),
    )
    monomark = replace(
        monomark_e,
        gmp="₹15 — 23.08% on ₹65 (investorgain 2-Dec 06:37; ipowatch ₹15, 23.08%, dated 2 Dec)",
        expected="~+20.5%",
        flags=tuple(f for f in monomark_e.flags if not f[0].startswith("the boards disagree"))
        + (("ipowatch came down ₹17 → ₹15 overnight — the boards now agree on the lower print", "fail"),),
        note=(
            monomark_e.note
            + " <strong>09:30, opening day: the second board followed the first down.</strong> "
            "ipowatch moved <b>₹17 &rarr; ₹15</b> overnight, so on Wednesday morning both boards printed ₹15 "
            "(23.08%, <b>~+20.5%</b> after the haircut). Last night the drop was on one board and "
            "this card said so. It is on both now. <b>SKIP stands.</b> The level is still the "
            "highest percentage on the page. The June quarter has not changed and the trend is "
            "down. Closes 4 December."
        ),
    )
    swara = replace(
        swara_e,
        gmp="₹1 — 0.90% on ₹111 (investorgain 2-Dec 06:37; ipowatch ₹1, 0.9%, dated 2 Dec)",
        gmp_pct=0.90,
        expected="~−1.7%",
        note=(
            swara_e.note
            + " <strong>09:30, opening day: lower again.</strong> ₹2 &rarr; <b>₹1</b> on both "
            "boards, 0.90%, <b>~&minus;1.7%</b> after the haircut. <b>SKIP.</b>"
        ),
    )
    encube = replace(
        encube_e,
        gmp="₹181 — 27.55% on ₹657 (investorgain 2-Dec 06:37; ipowatch ₹181, 27.55%, dated 2 Dec)",
        gmp_pct=27.55,
        expected="~+25.0%",
        flags=(
            ("₹0 → ₹161 → ₹166 → ₹186 → ₹181 — four prints, one small step back", "pass"),
            ("~+25.0% after the haircut — the highest on the page", "pass"),
            ("the boards agree again at ₹181: ipowatch rose ₹165 → ₹181, investorgain eased ₹186 → ₹181", "warn"),
            ("100% offer for sale — the company receives nothing", "warn"),
            ("~45.9x FY26 earnings — not cheap", "warn"),
            ("₹2,830.79 Cr is the largest issue on this page by a factor of three", "warn"),
        ),
        note=(
            encube_e.note
            + " <strong>09:30: the 12.7% gap closed, at ₹181.</strong> Last night investorgain "
            "printed ₹186 and ipowatch ₹165. This morning both print <b>₹181</b> (27.55%, "
            "<b>~+25.0%</b> after the haircut). The boards met near the top, so this is one "
            "opinion again and it is a strong one. <b>PROVISIONAL BUY stands</b>, one retail lot "
            "(22 shares &asymp; ₹14,454), listing only. Anchor book today. Opens tomorrow, 3 "
            "December. Odds above issue: <b>roughly four in five</b>, a judgement."
        ),
    )
    integris = replace(
        integris_e,
        gmp="₹22 — 4.65% on ₹473 (investorgain 2-Dec 06:37; ipowatch ₹22, 4.65%, dated 2 Dec)",
        gmp_pct=4.65,
        expected="~+2.0%",
        stats=integris_e.stats[:5]
        + (("grey market", "₹22 on both boards; ₹24 last night, ₹45 and ₹53 before that"),
           ("odds above issue", "a coin toss at best — a judgement, not a measurement")),
        flags=(
            ("₹53 → ₹45 → ₹24 → ₹22 — a third lower print", "fail"),
            ("~+2.0% after the haircut — inside the haircut’s own error", "fail"),
            ("ipowatch now carries it, at the same ₹22 — one opinion, not two", "warn"),
            ("priced: ₹450–473, lot 31, anchors done", "pass"),
        ),
        note=(
            integris_e.note
            + " <strong>09:30: a third lower print, and the second board finally carries it.</strong> "
            "Both boards read <b>₹22</b> (4.65%, <b>~+2.0%</b> after the haircut). <b>LEAN SKIP "
            "stands.</b> Opens 4 December."
        ),
    )
    tmc = replace(
        tmc_e,
        call="LEAN SKIP — priced now, and the premium halved the moment it could be measured",
        tone="fail",
        gmp="₹25 — 3.89% on ₹642 (investorgain 2-Dec 06:37) · ipowatch’s first page has no TMC row; its second was not read",
        gmp_pct=3.89,
        expected="~+1.3%",
        band="₹611 – ₹642, lot 23 (investorgain printed ₹642 and lot 23 on Wednesday morning; ipowatch ticker ₹611–642)",
        apply_as="nothing — retail one lot would be 23 shares ≈ ₹14,766 if the premium rebuilds",
        horizon="listing only, and only if the premium recovers before 4 Dec",
        flags=(
            ("₹80 (unexplained) → ₹56 → ₹25 — down 55% overnight", "fail"),
            ("~+1.3% after the haircut — no information, not a small gain", "fail"),
            ("investorgain now prints the band and a lot of 23 — two sources for the price", "pass"),
            ("dated 4 – 8 December on both boards", "pass"),
        ),
        note=(
            tmc_e.note
            + " <strong>09:30: the price is confirmed and the premium halved.</strong> investorgain "
            "now prints the band top <b>₹642</b> and a lot of <b>23</b>, so the price has two "
            "sources. It also prints the premium at <b>₹25</b>, down from ₹56 last night: "
            "<b>3.89%</b>, <b>~+1.3%</b> after the haircut. That is inside the haircut&rsquo;s own "
            "error, so it carries no information either way. <b>LEAN SKIP.</b> Opens 4 December."
        ),
    )
    travelstack = IPO(
        name="Travelstack Tech (FabHotels / TravelPlus / Via)",
        call="LEAN SKIP — zero premium, 70% exit, ~64x FY26 earnings",
        tone="fail",
        dates="opens 4 Dec · closes 8 Dec · anchor 3 Dec · allotment 9 Dec · listing 11 Dec",
        band="₹166 – ₹175, lot 85",
        size="₹662.65 Cr",
        split="fresh ₹200.00 Cr · OFS ₹462.65 Cr (2.64 Cr shares) — 70% is selling shareholders",
        gmp="₹0 — 0% on ₹175 (investorgain 2-Dec 06:34 prints “--”; ipowatch ₹0, dated 2 Dec)",
        gmp_pct=0.0,
        expected="~−2.6%",
        apply_as="nothing — retail one lot would be 85 shares ≈ ₹14,875",
        horizon="none at this premium; re-read after the 3 Dec anchor book",
        book="not open — opens 4 Dec; QIB 75% · NII 15% · retail 10%",
        stats=(
            ("price band", "₹166 – ₹175, lot 85 (₹14,875 at the top)"),
            ("issue size", "₹662.65 Cr: ₹200 Cr fresh, ₹462.65 Cr OFS"),
            ("valuation", "≈ ₹2,755 Cr at the top of the band"),
            ("FY26", "revenue ₹968.1 Cr (+35.1%), PAT ₹43.1 Cr against a ₹6.2 Cr FY25 loss"),
            ("P/E on FY26", "≈ 64x"),
            ("grey market", "₹0 on both boards"),
            ("odds above issue", "about 3 in 10 — the measured zero-premium rate"),
        ),
        flags=(
            ("new on the board this morning", "warn"),
            ("no premium on either board", "fail"),
            ("70% of the issue is an exit (Accel, Goldman, Anupam Mittal among sellers)", "fail"),
            ("one profitable year after a loss, at ≈ 64x it", "warn"),
            ("revenue +35.1% to ₹968.1 Cr", "pass"),
            ("only 10% reserved for retail", "warn"),
        ),
        note=(
            "<strong>New this morning.</strong> Travelstack Tech runs TravelPlus, FabHotels and Via. "
            "It prices <b>₹662.65 Cr</b> at <b>₹166&ndash;175</b>, lot 85. "
            "<b>₹462.65 Cr of that is offer for sale</b>, and the ₹200 Cr fresh portion goes mainly "
            "to working capital and debt. FY26 revenue was ₹968.1 Cr (+35.1%) and PAT ₹43.1 Cr, "
            "against a ₹6.2 Cr loss the year before. At the top of the band (≈ ₹2,755 Cr) that is "
            "<b>about 64x the first profitable year</b>. Both boards quote <b>₹0</b>, which is "
            "<b>~&minus;2.6%</b> after the haircut. That is the zero-premium neighbourhood, where the "
            "measured record is <b>&minus;6.6% on average and above issue about 3 times in 10</b>. "
            "<b>LEAN SKIP.</b> Re-read it after tomorrow&rsquo;s anchor book. "
            "Details from BusinessToday and inc42, 1 Dec; the GMP is from the boards."
        ),
    )
    return [foodlink, matangi, monomark, swara, encube, integris, tmc, travelstack, mahanadi_e, siddhivinayak_e]


IPOS_2026_12_02_0930 = _for_dec_02_0930()

LEAD_DEC_02_0930 = (
    "<strong>2 December, 09:30 open-slot pass</strong> &mdash; the boards refreshed overnight: "
    "investorgain rows <b>2-Dec 06:34&ndash;06:37</b>, ipowatch dated <b>2 December</b>, both read "
    "at <b>09:35 IST</b>. <strong>The boards now agree on every row they share</strong>, so last "
    "night&rsquo;s splits closed. <strong>Matangi is still the one BUY</strong>: &#8377;34 held, "
    "<b>~+17.2%</b> after the haircut. Day 2 bids from 10:00, so the <b>9.68x</b> is still the day-1 "
    "close and not a final. Retail, one lot, closes tomorrow. "
    "<strong>Encube</strong> settled at <b>&#8377;181</b> on both boards (~+25.0%). Provisional buy, "
    "opens tomorrow. "
    "<strong>Monomark</strong>: ipowatch followed investorgain down to &#8377;15. SKIP stands, opens "
    "today. <strong>Swara</strong> &#8377;1, SKIP, opens today. "
    "<strong>TMC Transformers halved</strong> to &#8377;25 (3.89%, ~+1.3%) once both boards priced "
    "it. LEAN SKIP. <strong>Integris</strong> &#8377;22, LEAN SKIP. "
    "<strong>New: Travelstack Tech</strong> (FabHotels), &#8377;662.65 Cr at &#8377;166&ndash;175, "
    "4&ndash;8 Dec, premium <b>&#8377;0</b>, 70% OFS. LEAN SKIP. "
    "<strong>&#9888; The auto-generated board above still says no mainboard issue is open or "
    "upcoming. It is wrong: Matangi, Monomark and Swara are open today.</strong>"
)

FOOTNOTE_DEC_02_0930 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped "
    "<b>2-Dec 06:34&ndash;06:37</b>; ipowatch&rsquo;s board, LAST UPDATED <b>2 Dec 2026</b>, no "
    "clock; both read at <b>09:35 IST</b>. ipowatch&rsquo;s first page carries no TMC row and its "
    "second page was not read, so TMC&rsquo;s &#8377;25 is one board. Travelstack&rsquo;s size, split "
    "and financials are from BusinessToday and inc42 (1 Dec). "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Encube 27.55% &rarr; ~+25.0%; Monomark 23.08% &rarr; ~+20.5%; Matangi "
    "19.77% &rarr; ~+17.2%; Integris 4.65% &rarr; ~+2.0%; TMC 3.89% &rarr; ~+1.3%; Swara 0.90% "
    "&rarr; ~&minus;1.7%; Travelstack 0% &rarr; ~&minus;2.6%; Foodlink 0.65% &rarr; ~&minus;2.0%. "
    "The spread around the haircut is wider than the haircut itself (Crystal missed by 4.04 "
    "points, Mahanadi by 0.6), so these are centres, not ranges. "
    "<strong>What is final:</strong> Matangi 9.68x is a <b>day-1 close</b>. Day-2 bidding opens "
    "at 10:00, so any figure read later today is mid-session. Foodlink 3.1x and Mahanadi 1.52x "
    "are final. <strong>Odds are judgements</strong>, except the zero-premium rate (&minus;6.6% "
    "average, positive 29% of the time), which is measured."
)


def _for_dec_03() -> list[IPO]:
    """3 December, written on the evening of the 2nd off boards stamped
    2-Dec 17:02 (investorgain GMP), 2-Dec 17:55 (subscription) and 2 December
    (ipowatch). Four things moved and three of them are decisions. Matangi's
    book went 9.68x to 31.38x on its second day and the whole jump is NII,
    with QIB barely moving — the BUY stands into its last day but the shape
    changed. Monomark's premium turned back up, which is exactly the
    reversion yesterday's card allowed for, and its day-1 QIB of 0.77x
    replaces the rule it reverted. Swara opened at 0.18x. Integris and TMC
    both halved again. Derived from the _for_dec_02_0930 cards, which stay above."""
    (
        foodlink_e,
        matangi_e,
        monomark_e,
        swara_e,
        encube_e,
        integris_e,
        tmc_e,
        travelstack_e,
        mahanadi_e,
        siddhivinayak_e,
    ) = _for_dec_02_0930()
    foodlink = replace(
        foodlink_e,
        call="SKIP — graded today. ~−2.1% is what the premium implies; the tape decides by noon",
        gmp="₹1 — 0.52% on ₹191 (investorgain 2-Dec 17:02; ipowatch ₹1, 0.52%, dated 2 Dec)",
        gmp_pct=0.52,
        expected="~−2.1%",
        note=(
            foodlink_e.note
            + " <strong>3 Dec: it lists today, and this is the one call on the page that stops "
            "being an opinion.</strong> The premium came off its last rupee and a quarter to a "
            "flat <b>&#8377;1</b> on both boards &mdash; 0.52%, <b>~&minus;2.1%</b> after the "
            "haircut. <b>The SKIP was written on 30 November and has never moved</b>; the final "
            "book was <b>3.1x</b> with retail at 7.31x carrying a QIB of 1.77x, which is the "
            "wrong way round. <b>Whatever it opens at today is the grade, and it will be written "
            "here either way</b> &mdash; a review that only records the calls it got right is "
            "not a record."
        ),
    )
    matangi = replace(
        matangi_e,
        call="BUY stands — retail, one lot, for the listing. Final day, closes today.",
        gmp="₹35 — 20.35% on ₹172, up from ₹34 (investorgain 2-Dec 17:02; ipowatch ₹35, 20.35%, dated 2 Dec)",
        gmp_pct=20.35,
        expected="~+17.8%",
        book="day 2 closed 31.38x overall — QIB 10.61x · bNII 57.58x · sNII 66.23x · retail 30.78x (investorgain, 2 Dec 17:55)",
        stats=matangi_e.stats[:5]
        + (("day-2 book", "31.38x overall; QIB 10.61x, NII 60.46x, retail 30.78x"),
           ("odds above issue", "roughly three in four — a judgement, not a measured rate")),
        flags=(
            ("the book more than tripled on day 2, 9.68x → 31.38x", "pass"),
            ("retail 8.47x → 30.78x and NII 11.42x → 60.46x — real demand, not one category", "pass"),
            ("⚠ QIB went 10.52x → 10.61x — institutions added almost nothing on day 2", "warn"),
            ("the premium rose with the book, ₹34 → ₹35, instead of fading", "pass"),
            ("20.35% is ~+17.8% after the haircut — still the best risk-adjusted here", "pass"),
            ("a small issue at ₹125 Cr, which is where premiums hold best", "pass"),
            ("FY24 is standalone, so FY25’s +316% PAT is not a like-for-like jump", "warn"),
            ("both boards print ₹35 to the rupee — one opinion, not two", "warn"),
        ),
        note=(
            matangi_e.note
            + " <strong>3 Dec, final day: the book tripled and the premium went with it, but the "
            "shape of the demand changed and that is worth saying.</strong> Day 2 closed "
            "<b>31.38x</b> against day 1&rsquo;s 9.68x. <b>Retail went 8.47x &rarr; 30.78x and "
            "NII 11.42x &rarr; 60.46x</b> (sNII 66.23x, bNII 57.58x) &mdash; but <b>QIB moved "
            "10.52x &rarr; 10.61x, which is to say it did not move at all</b>. Yesterday this "
            "card praised the book for having no category carrying the others; today one "
            "category has stopped subscribing while two ran. <b>That is a change in the "
            "evidence and it is recorded rather than smoothed over.</b> It does not reverse the "
            "call: the premium <b>rose</b> into the second day, <b>&#8377;34 &rarr; &#8377;35</b> "
            "(20.35%, <b>~+17.8%</b>), which is the opposite of what a book running out of "
            "genuine demand does, and both boards agree to the rupee. <b>BUY stands</b> &mdash; "
            "retail, one lot (87 shares &asymp; &#8377;14,964), listing only. <b>Today is the "
            "last day to apply; it lists on 8 December.</b> His call."
        ),
    )
    monomark = replace(
        monomark_e,
        call="SKIP — the premium reverted, so the rule is gone; the June quarter and a 0.77x QIB are not",
        gmp="₹18 — 27.69% on ₹65, up from ₹15 (investorgain 2-Dec 17:02; ipowatch ₹18, 27.69%, dated 2 Dec)",
        gmp_pct=27.69,
        expected="~+25.1% — the highest on this page, and still not taken",
        book="day 1 closed 8.12x overall — QIB 0.77x · sNII 17.43x · bNII 10.90x · retail 10.18x (investorgain, 2 Dec 17:55)",
        flags=(
            ("⚠ day-1 QIB 0.77x — the institutional book is not covered", "fail"),
            ("June-2026 quarter ROE 2.56% against 27.27% for FY26", "fail"),
            ("June-2026 PAT margin 2.12% against 4.61%; EBITDA margin 5.41% against 8.67%", "fail"),
            ("no June revenue or PAT figure is published — only the ratios", "fail"),
            ("working capital is ₹120.00 Cr of a ₹175.50 Cr issue — 68%", "warn"),
            ("the premium turned back up, ₹15 → ₹18 — yesterday’s skip rule has reverted", "pass"),
            ("27.69% is ~+25.1%, the highest expected listing on the page", "pass"),
            ("day-1 retail 10.18x and NII 13.08x — the non-institutional book is fine", "pass"),
            ("FY26 income +18.3% and PAT +42.2% on the full year", "pass"),
        ),
        note=(
            monomark_e.note
            + " <strong>3 Dec: the condition that produced yesterday&rsquo;s skip has reverted, "
            "and the skip survives it on different evidence.</strong> Yesterday&rsquo;s card said "
            "plainly: <i>if the premium turns back up tomorrow this reverts to a judgement call "
            "on the level, but the June quarter does not revert.</i> <b>It turned back up</b> "
            "&mdash; <b>&#8377;15 &rarr; &#8377;18</b>, 27.69%, <b>~+25.1%</b> after the haircut, "
            "and on Wednesday evening&rsquo;s boards both agree at &#8377;18 where a day earlier "
            "they disagreed. <b>So the "
            "price rule is gone and is not being quietly re-used.</b> On the level alone this is "
            "the <b>highest expected listing on the page</b> and a buy would be defensible. "
            "<strong>It is still a skip, and day 1 supplied the reason the price rule used to "
            "carry.</strong> The book opened at <b>8.12x</b> &mdash; but <b>QIB came in at "
            "0.77x</b>, which is <b>not covered</b>, against retail 10.18x and NII 13.08x. "
            "<b>Every rupee of that 8.12x is non-institutional.</b> Set that beside a June-2026 "
            "quarter whose ROE is 2.56% against a full-year 27.27%, whose PAT margin is 2.12% "
            "against 4.61%, and for which <b>no revenue or PAT figure is published at all</b>, "
            "and the picture is a grey market enthusiastic about an issue the institutions have "
            "so far declined. <b>SKIP.</b> Two days left; if QIB covers on the final day this is "
            "worth re-reading, and that is said now rather than after the fact."
        ),
    )
    swara = replace(
        swara_e,
        call="SKIP — day 1 closed at 0.18x. Not one category reached half its book.",
        gmp="₹0.50 — 0.45% on ₹111 (investorgain 2-Dec 17:02; ipowatch prints ₹0, dated 2 Dec)",
        gmp_pct=0.45,
        expected="~−2.2% on investorgain’s ₹0.50; the zero-premium record is −6.6%",
        book="day 1 closed 0.18x overall — QIB 0.44x · sNII 0.05x · bNII 0.02x · retail 0.10x (investorgain, 2 Dec 17:55)",
        flags=(
            ("⚠ day 1 closed 0.18x — the issue is 82% unsubscribed after a full day", "fail"),
            ("retail 0.10x and NII 0.02–0.05x — the book has essentially no takers", "fail"),
            ("the premium is ₹0.50 on one board and ₹0 on the other", "fail"),
            ("FY25 PAT fell 14.1%; FY26’s +18.5% leaves PAT only 1.7% above FY24", "fail"),
            ("post-issue P/E 48.26x — struck on annualised June-quarter earnings", "fail"),
            ("₹300 Cr of the ₹799.88 Cr issue is promoters selling", "fail"),
            ("largest Indian contract manufacturer of disposable hygiene by value, FY2025", "pass"),
        ),
        note=(
            swara_e.note
            + " <strong>3 Dec: day 1 settled it.</strong> The book closed its first day at "
            "<b>0.18x</b> &mdash; <b>QIB 0.44x, retail 0.10x, sNII 0.05x, bNII 0.02x</b>. <b>Not "
            "one category reached half of its own allocation</b>, and the issue as a whole is "
            "<b>82% unsubscribed</b> with two days to run. The premium matches: <b>&#8377;0.50 on "
            "investorgain and a flat &#8377;0 on ipowatch</b>, which is <b>~&minus;2.2%</b> and "
            "the zero-premium neighbourhood respectively &mdash; and that neighbourhood is the "
            "one place on this page where the odds are <b>measured and not judged</b>: "
            "<b>&minus;6.6% on average, above issue about 3 times in 10, over 295 listings</b>. "
            "<b>SKIP, and it is now the least arguable call here.</b> A &#8377;799.88 Cr issue at "
            "0.18x on day 1 is also worth watching for its own sake &mdash; an undersubscribed "
            "mainboard book of that size either gets rescued on the last day or it does not go "
            "through, and both outcomes are informative about the window. Closes 4 December."
        ),
    )
    encube = replace(
        encube_e,
        call="PROVISIONAL BUY stands — retail, one lot, listing only. Opens today.",
        gmp="₹170 — 25.88% on ₹657, down from ₹186 (investorgain 2-Dec 17:02) · ipowatch ₹167, 25.42%, dated 2 Dec",
        gmp_pct=25.88,
        expected="~+23.3% on investorgain’s ₹170; ~+22.8% on ipowatch’s ₹167",
        flags=(
            ("the two boards re-converged: ₹170 against ₹167, 1.8% apart", "pass"),
            ("~+23.3% after the haircut, and the two readings agree to half a point", "pass"),
            ("⚠ investorgain came off its high, ₹186 → ₹170", "warn"),
            ("100% offer for sale — the company receives nothing", "warn"),
            ("~45.9x FY26 earnings — not cheap", "warn"),
            ("₹2,830.79 Cr is the largest issue on this page by a factor of three", "warn"),
        ),
        note=(
            encube_e.note
            + " <strong>3 Dec, opening day: the boards came back together, which is the more "
            "useful fact than either number.</strong> Yesterday they were <b>12.7% apart</b> "
            "(&#8377;186 against &#8377;165) and this review said a disagreement is worth more "
            "than one figure. Today investorgain reads <b>&#8377;170</b> and ipowatch "
            "<b>&#8377;167</b> &mdash; <b>1.8% apart</b>, <b>~+23.3%</b> and <b>~+22.8%</b> after "
            "the haircut. <b>Two boards arriving independently within half a point of each other "
            "is the strongest form this page&rsquo;s evidence takes.</b> The honest half of it: "
            "<b>the convergence happened by the higher board falling</b>, &#8377;186 &rarr; "
            "&#8377;170, not by the lower one rising. <b>PROVISIONAL BUY stands</b> at one retail "
            "lot (22 shares &asymp; &#8377;14,454), listing only. <b>Opens today and runs to 7 "
            "December</b>, so the book is readable before the last day. The structural objection "
            "has not moved and is not meant to: <b>every rupee of &#8377;2,830.79 Cr goes to "
            "selling shareholders</b>, at ~45.9x FY26. <b>That is why this is a listing trade "
            "with a lot cap and not a position.</b>"
        ),
    )
    integris = replace(
        integris_e,
        call="SKIP — ₹53 → ₹45 → ₹24 → ₹15. Three prints, 72% gone.",
        gmp="₹15 — 3.17% on ₹473, down from ₹24 (investorgain 2-Dec 17:02; ipowatch still does not carry it)",
        gmp_pct=3.17,
        expected="~+0.6% — which is zero, written honestly",
        stats=integris_e.stats[:5]
        + (("grey market", "₹15 on investorgain only; ₹24 yesterday, ₹45 before that, ₹53 before that"),
           ("odds above issue", "no better than a coin toss — a judgement, not a measurement")),
        flags=(
            ("₹53 → ₹45 → ₹24 → ₹15 — 72% gone in three consecutive prints", "fail"),
            ("~+0.6% after the haircut, which is inside the haircut’s own error", "fail"),
            ("one board only — ipowatch’s GMP table still has no Integris row", "warn"),
            ("₹80 sat on this row at 15:40 on 30 Nov and has never been explained", "warn"),
            ("priced ₹450–473, lot 31, anchors done, opens tomorrow", "pass"),
        ),
        note=(
            integris_e.note
            + " <strong>3 Dec: a third consecutive fall, and the LEAN comes off the skip.</strong> "
            "investorgain read <b>&#8377;15</b> on Wednesday evening, down from &#8377;24 &mdash; the full run is "
            "<b>&#8377;53 &rarr; &#8377;45 &rarr; &#8377;24 &rarr; &#8377;15</b>, <b>72% gone in "
            "three prints</b>, with not one up-print anywhere in it. At 3.17% the expected "
            "listing is <b>~+0.6%</b>, which this page will not dress up as a small gain: the "
            "spread around the 2.6-point haircut is several times that number, so <b>+0.6% "
            "carries no information at all</b>. Still <b>one board</b> &mdash; ipowatch has never "
            "carried an Integris row, so there is no second opinion to check it against. "
            "<b>SKIP.</b> It opens tomorrow at &#8377;450&ndash;473 against a &#8377;1,112.60 Cr "
            "issue; the day-1 book will be worth reading even though the call is made."
        ),
    )
    tmc = replace(
        tmc_e,
        name="TMC Transformers (India)",
        call="SKIP — the premium halved the day after the band arrived",
        tone="fail",
        gmp="₹27.25 — 4.24% on ₹642, down from ₹56 (investorgain 2-Dec 17:02; ipowatch ₹27.25, dated 2 Dec)",
        gmp_pct=4.24,
        expected="~+1.6% — inside the haircut’s own error",
        flags=(
            ("₹56 → ₹27.25 — the premium halved in one print", "fail"),
            ("~+1.6% after the haircut, which is no information", "fail"),
            ("the ₹80 that sat here two days ago is gone and was never explained", "warn"),
            ("both boards carried the band ₹611–642 on Wednesday evening and agree on the premium", "pass"),
            ("dated 4 – 8 December, ₹550.00 Cr, lot 23", "pass"),
        ),
        note=(
            tmc_e.note
            + " <strong>3 Dec: the first full day of having a real price, and the premium halved "
            "against it.</strong> <b>&#8377;56 &rarr; &#8377;27.25</b> &mdash; <b>4.24%</b> of "
            "the &#8377;642 cap, <b>~+1.6%</b> after the haircut. The sequence on this row now "
            "reads <b>&#8377;80 against no band &rarr; &#8377;56 against a band &rarr; "
            "&#8377;27.25</b>, and it is the oldest pattern on this page: <b>a premium quoted "
            "before an issue is priced is not a quote, and it does not survive being measured "
            "against a real number.</b> Yesterday this card said NO CALL until the second board "
            "priced it. <b>On Wednesday evening&rsquo;s boards both carry &#8377;611&ndash;642 and they agree on the "
            "premium, so the call can be made: SKIP.</b> Opens tomorrow, 4 December."
        ),
    )
    travelstack = replace(
        travelstack_e,
        note=(
            travelstack_e.note
            + " <strong>2 Dec evening: still &#8377;0, a second day running.</strong> The board "
            "has carried it at <b>no premium at all</b> since it appeared, and bidding opens "
            "tomorrow, 4 December, on a <b>&#8377;662.65 crore</b> issue. <b>A zero premium is a "
            "measurement here, not an absence of one</b>: across 295 listings a zero-GMP issue "
            "has averaged <b>&minus;6.6%</b> and closed above issue <b>29%</b> of the time. "
            "SKIP, and it would take a premium appearing on both boards to change that."
        ),
    )
    return [
        foodlink,
        matangi,
        monomark,
        swara,
        encube,
        integris,
        tmc,
        travelstack,
        mahanadi_e,
        siddhivinayak_e,
    ]


IPOS_2026_12_03 = _for_dec_03()

LEAD_DEC_03 = (
    "<strong>3 December, pre-open</strong> &mdash; written on the evening of the 2nd off boards "
    "stamped <b>investorgain 2-Dec 17:02</b> (premiums), <b>2-Dec 17:55</b> (subscription) and "
    "<b>ipowatch, 2 December</b>. <b>Every figure here is a 2 December figure</b> and none of it "
    "has been refreshed for this morning. "
    "<strong>Matangi closes today and the BUY stands, but the book changed shape.</strong> Day 2 "
    "took it from <b>9.68x to 31.38x</b> &mdash; retail 8.47x &rarr; <b>30.78x</b>, NII 11.42x "
    "&rarr; <b>60.46x</b> &mdash; while <b>QIB went 10.52x to 10.61x, which is to say it stopped "
    "subscribing</b>. The premium rose with the book, <b>&#8377;34 &rarr; &#8377;35</b> (20.35%, "
    "<b>~+17.8%</b>), which is the opposite of a fading issue. Retail, one lot, listing only, "
    "<b>last day</b>. "
    "<strong>Monomark&rsquo;s premium turned back up and the skip survives it on better "
    "evidence.</strong> <b>&#8377;15 &rarr; &#8377;18</b> (27.69%, <b>~+25.1%</b>, the highest "
    "expected listing on this page) &mdash; so the price rule that produced yesterday&rsquo;s "
    "skip has reverted, and it is not being quietly re-used. <b>Day 1 replaced it: the book "
    "closed 8.12x with QIB at 0.77x</b>, uncovered, against retail 10.18x. Every rupee of that "
    "book is non-institutional, behind a June-2026 quarter with a 2.56% ROE and no published "
    "revenue. <b>SKIP.</b> "
    "<strong>Swara opened at 0.18x.</strong> QIB 0.44x, retail 0.10x, NII 0.02&ndash;0.05x &mdash; "
    "<b>not one category reached half its book</b>, on a &#8377;799.88 Cr issue, with the premium "
    "at <b>&#8377;0.50 on one board and &#8377;0 on the other</b>. <b>SKIP</b>, and it is now the "
    "least arguable call here. "
    "<strong>Encube opens today and the two boards re-converged</strong> &mdash; "
    "&#8377;170 against &#8377;167, <b>1.8% apart</b> after being 12.7% apart yesterday "
    "(<b>~+23.3%</b> and ~+22.8%). <b>Provisional buy stands</b>, one retail lot, listing only; "
    "the convergence came from the higher board falling and that is said rather than glossed. "
    "<strong>Integris fell a third time</strong>, &#8377;24 &rarr; <b>&#8377;15</b> &mdash; "
    "&#8377;53 &rarr; &#8377;45 &rarr; &#8377;24 &rarr; &#8377;15, <b>72% gone in three prints</b>, "
    "no up-print anywhere. <b>SKIP.</b> "
    "<strong>TMC halved</strong>, &#8377;56 &rarr; <b>&#8377;27.25</b> (4.24%, ~+1.6%) &mdash; the "
    "first full day of having a real band, and the premium did not survive it. <b>SKIP.</b> "
    "<strong>Foodlink lists today and grades its own SKIP</strong> at <b>&#8377;1</b>, "
    "<b>~&minus;2.1%</b>; the verdict goes on this page whichever way it falls. "
    "<strong>One new mainboard issue appeared and it is already answered:</strong> "
    "<b>Travelstack Tech</b>, &#8377;166&ndash;175, 4&ndash;8 December, &#8377;662.65 Cr, "
    "<b>premium &#8377;0</b> &mdash; the measured record for a zero premium is <b>&minus;6.6%</b>."
)

FOOTNOTE_DEC_03 = (
    "<strong>Sources and times.</strong> investorgain&rsquo;s live GMP board, rows stamped "
    "<b>2-Dec 17:02</b>; investorgain&rsquo;s subscription board, rows stamped <b>2-Dec 17:55</b>; "
    "ipowatch&rsquo;s GMP board, every row dated <b>2 December 2026</b> with no time given. All "
    "read between <b>19:00 and 20:00 IST on 2 December</b>. <b>Nothing here is a 3 December "
    "figure.</b> "
    "<strong>Where the boards disagree, both are printed:</strong> Encube &#8377;170 against "
    "&#8377;167 and Swara &#8377;0.50 against &#8377;0. They agree to the rupee on Matangi "
    "(&#8377;35), Monomark (&#8377;18), TMC (&#8377;27.25) and Foodlink (&#8377;1), so on those "
    "four they are <b>one opinion, not two</b>. ipowatch&rsquo;s table still carries <b>no row</b> "
    "for Integris Medtech or Travelstack Tech. "
    "<strong>Four names were corrected against our own stored list</strong> and the corrections "
    "are the boards&rsquo;, not ours: it is Matangi <b>Rubber</b>, Integris <b>Medtech</b>, "
    "<b>TMC Transformers (India)</b>, Mahanadi <b>Coalfields</b> and Shree Siddhivinayak "
    "<b>Greentech Industries</b>. "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Monomark 27.69% &rarr; ~+25.1%; Encube 25.88% &rarr; ~+23.3% (25.42% "
    "&rarr; ~+22.8% on ipowatch); Matangi 20.35% &rarr; ~+17.8%; TMC 4.24% &rarr; ~+1.6%; Integris "
    "3.17% &rarr; ~+0.6%; Swara 0.45% &rarr; ~&minus;2.2%; Foodlink 0.52% &rarr; ~&minus;2.1%. "
    "<b>The spread around the haircut is wider than the haircut itself</b>, which is why Integris "
    "at ~+0.6% and TMC at ~+1.6% are written here as <b>no information</b> rather than as small "
    "gains. "
    "<strong>What is final and what is not.</strong> Matangi&rsquo;s <b>31.38x is a day-2 close "
    "and the book runs to today</b>; Monomark&rsquo;s 8.12x and Swara&rsquo;s 0.18x are day-1 "
    "closes with two days left, and <b>a last-day QIB is exactly where both of those could "
    "change</b>. Foodlink&rsquo;s 3.1x is final and Mahanadi&rsquo;s 1.52x is final. "
    "<strong>Beyond the mainboard</strong>, read but not carded: <b>A J Packaging</b> (NSE SME, "
    "&#8377;175&ndash;180, closes today) is <b>8.33x</b> with QIB 11.65x and a &#8377;21 premium "
    "(11.67%, ~+9.1%); <b>Vishwas Refoils</b> (BSE SME, opens today) reads &#8377;3, 3.33%; "
    "<b>Shree Balajee Tapes</b> (NSE SME, 4&ndash;8 December) has no premium quoted. "
    "<b>Airpro Technology</b> closed at 1.80x with a &#8377;0 premium and lists tomorrow. "
    "<b>Shree Siddhivinayak Greentech</b> was dated to list on 2 December by investorgain and "
    "<b>neither board confirms that it did</b>, so it is left open here rather than graded. "
    "<strong>Odds are judgements, not measurements</strong>, except the zero-premium figure "
    "(&minus;6.6% average, above issue 29% of the time over 295 listings), which is measured and "
    "is the whole of the Swara and Travelstack readings."
)


def _for_dec_03_0930() -> list[IPO]:
    """3 December, 09:30 open-slot pass over the overnight page. The boards
    refreshed: investorgain rows stamped 3-Dec 05:55–07:02, ipowatch dated
    3 December (Swara still 2 December), both read at 09:40 IST. Every
    premium on the page moved UP overnight except Monomark's, which held.
    Two new mainboard rows (Gujarat Victory Forging, Mehta Hitech). Derived
    from the _for_dec_03 cards, which stay above."""
    (
        foodlink_e,
        matangi_e,
        monomark_e,
        swara_e,
        encube_e,
        integris_e,
        tmc_e,
        travelstack_e,
        mahanadi_e,
        siddhivinayak_e,
    ) = _for_dec_03()
    foodlink = replace(
        foodlink_e,
        note=(
            foodlink_e.note
            + " <strong>09:30: not graded yet.</strong> Both boards still read <b>&#8377;1</b> "
            "(0.52%). The listing price is set in the 09:00&ndash;10:00 special pre-open and "
            "normal trading starts at 10:00, so at the time of writing there is no listing "
            "price to grade against. The 15:40 pass grades it."
        ),
    )
    matangi = replace(
        matangi_e,
        gmp="₹38 — 22.09% on ₹172, up from ₹35 (investorgain 3-Dec 07:02; ipowatch ₹38, 22.09%, dated 3 Dec)",
        gmp_pct=22.09,
        expected="~+19.5%",
        book="day 2 closed 31.38x overall — QIB 10.61x · bNII 57.58x · sNII 66.23x · retail 30.78x (investorgain, 2 Dec 17:55); day-3 bidding opens 10:00, so any later figure is mid-session",
        note=(
            matangi_e.note
            + " <strong>09:30, last day: the premium rose a third time.</strong> <b>&#8377;35 "
            "&rarr; &#8377;38</b> on both boards (22.09%, <b>~+19.5%</b> after the haircut). "
            "<b>31.38x is still a day-2 close</b>; day-3 bids open at 10:00 and close at 17:00, "
            "and the QIB that stalled on day 2 normally arrives on the last day, which is the "
            "number to read at 15:40. <b>BUY stands</b>: retail, one lot (87 shares &asymp; "
            "&#8377;14,964), listing only. Odds of listing above issue: <b>roughly four in "
            "five</b> &mdash; up from three in four on the higher premium; a judgement. His call, "
            "and <b>today is the last day to apply</b>."
        ),
    )
    monomark = replace(
        monomark_e,
        gmp="₹18 — 27.69% on ₹65, unchanged (investorgain 3-Dec 07:02; ipowatch ₹18, 27.69%, dated 3 Dec)",
        note=(
            monomark_e.note
            + " <strong>09:30: unchanged overnight at &#8377;18</strong> on both boards. The "
            "only row on the page that did not rise. Day 2 opens at 10:00; the board still "
            "shows the <b>day-1 8.12x</b>. <b>SKIP stands</b> on the 0.77x QIB and the June "
            "quarter. If QIB covers by tomorrow&rsquo;s close, re-read. Closes 4 December."
        ),
    )
    swara = replace(
        swara_e,
        gmp="₹0.65 — 0.59% on ₹111 (investorgain 3-Dec 07:02) · ipowatch ₹0, still dated 2 Dec",
        gmp_pct=0.59,
        expected="~−2.0% on investorgain’s ₹0.65; the zero-premium record is −6.6%",
        note=(
            swara_e.note
            + " <strong>09:30: &#8377;0.50 &rarr; &#8377;0.65</strong> on investorgain, "
            "<b>~&minus;2.0%</b>; ipowatch has not updated its row since 2 December and still "
            "prints &#8377;0. Fifteen paise is noise. <b>SKIP.</b>"
        ),
    )
    encube = replace(
        encube_e,
        gmp="₹186 — 28.31% on ₹657, up from ₹170 (investorgain 3-Dec 07:02; ipowatch ₹186, 28.31%, dated 3 Dec)",
        gmp_pct=28.31,
        expected="~+25.7%",
        book="opens today, bidding from 10:00 — no subscription figure exists at 09:30",
        flags=(
            ("₹170/₹167 → ₹186 on both boards overnight — back to its high", "pass"),
            ("~+25.7% after the haircut — the highest on the page", "pass"),
            ("the boards agree to the rupee at ₹186 — one opinion, not two", "warn"),
            ("100% offer for sale — the company receives nothing", "warn"),
            ("~45.9x FY26 earnings — not cheap", "warn"),
            ("₹2,830.79 Cr is the largest issue on this page by a factor of three", "warn"),
        ),
        note=(
            encube_e.note
            + " <strong>09:30, opening day: the premium went back to its high.</strong> Last "
            "night the boards met at &#8377;170 / &#8377;167 because the higher one fell. This "
            "morning <b>both read &#8377;186</b> (28.31%, <b>~+25.7%</b> after the haircut). "
            "Because they agree to the rupee, that is <b>one opinion, not two</b>. <b>PROVISIONAL "
            "BUY stands</b>: retail, one lot (22 shares &asymp; &#8377;14,454), listing only. "
            "There is <b>no book yet</b> &mdash; bidding opens at 10:00. Odds of listing above "
            "issue: <b>roughly four in five</b>, a judgement. Closes 7 December, so the decision "
            "can wait for a day-1 or day-2 book. His call."
        ),
    )
    integris = replace(
        integris_e,
        gmp="₹20 — 4.23% on ₹473, up from ₹15 (investorgain 3-Dec 07:02; ipowatch now carries it at ₹20, dated 3 Dec)",
        gmp_pct=4.23,
        expected="~+1.6% — inside the haircut’s own error",
        note=(
            integris_e.note
            + " <strong>09:30: the first up-print, &#8377;15 &rarr; &#8377;20</strong> "
            "(4.23%, <b>~+1.6%</b>), and ipowatch carries the row for the first time, at the "
            "same &#8377;20. One opinion. ~+1.6% is still no information. <b>SKIP stands.</b> "
            "Opens tomorrow."
        ),
    )
    tmc = replace(
        tmc_e,
        call="SKIP — rebounded to ₹40, still only ~+3.6% after the haircut",
        gmp="₹40 — 6.23% on ₹642, up from ₹27.25 (investorgain 3-Dec 07:02; ipowatch ₹40, 6.23%, dated 3 Dec)",
        gmp_pct=6.23,
        expected="~+3.6%",
        note=(
            tmc_e.note
            + " <strong>09:30: it bounced, &#8377;27.25 &rarr; &#8377;40</strong> on both "
            "boards (6.23%, <b>~+3.6%</b>). This row has read &#8377;80, &#8377;56, &#8377;25, "
            "&#8377;27.25 and now &#8377;40 in four days. A premium that moves 50% overnight in "
            "either direction is not a price to act on. <b>SKIP stands.</b> Opens tomorrow; the "
            "day-1 book is the better read."
        ),
    )
    travelstack = replace(
        travelstack_e,
        gmp="₹2 — 1.14% on ₹175, up from ₹0 (investorgain 3-Dec 07:02; ipowatch ₹2, 1.14%, dated 3 Dec)",
        gmp_pct=1.14,
        expected="~−1.5%",
        note=(
            travelstack_e.note
            + " <strong>09:30: a first print, &#8377;0 &rarr; &#8377;2</strong> on both boards "
            "(1.14%, <b>~&minus;1.5%</b>). Still in the zero-premium neighbourhood. <b>SKIP.</b>"
        ),
    )
    gvf = IPO(
        name="Gujarat Victory Forging",
        call="WATCH — ₹10 premium (~+4.0%), two-thirds OFS; no call before the 4 Dec anchor book",
        tone="warn",
        dates="opens 7 Dec · closes 9 Dec · anchor 4 Dec · allotment 10 Dec · listing 14 Dec",
        band="₹142 – ₹152, lot 98",
        size="₹281.20 Cr",
        split="fresh ₹98.80 Cr · OFS ₹182.40 Cr — 65% is the promoter selling",
        gmp="₹10 — 6.58% on ₹152 (investorgain 3-Dec 07:02; ipowatch lists it with no premium column read)",
        gmp_pct=6.58,
        expected="~+4.0%",
        apply_as="nothing yet — retail one lot would be 98 shares ≈ ₹14,896",
        horizon="listing only, if anything; decide on the day-1/day-2 book",
        book="not open — opens 7 Dec",
        stats=(
            ("price band", "₹142 – ₹152, lot 98 (₹14,896 at the top)"),
            ("issue size", "₹281.20 Cr: ₹98.80 Cr fresh, ₹182.40 Cr OFS"),
            ("valuation", "≈ ₹1,124 Cr at the top of the band"),
            ("P/E", "≈ 22.5x FY26; ≈ 18.5x annualised June quarter (chanakyanipothi)"),
            ("business", "copper cathodes, tubes, busbars, rods, master alloys"),
            ("grey market", "₹10 on investorgain"),
            ("odds above issue", "about three in five — a judgement"),
        ),
        flags=(
            ("new on the board this morning", "warn"),
            ("₹10 is ~+4.0% after the haircut — thin", "warn"),
            ("65% of the issue is an exit by the promoter", "fail"),
            ("≈ 22.5x FY26 — not stretched for the group", "pass"),
            ("copper processor: margins follow the metal price", "warn"),
        ),
        note=(
            "<strong>New this morning.</strong> Gujarat Victory Forging makes copper cathodes and "
            "copper products. <b>&#8377;281.20 Cr at &#8377;142&ndash;152</b>, lot 98, 7&ndash;9 "
            "December. <b>&#8377;182.40 Cr of it is the promoter selling.</b> The fresh "
            "&#8377;98.80 Cr goes to capacity and debt. About <b>22.5x FY26 earnings</b>. The "
            "premium is <b>&#8377;10</b> (6.58%, <b>~+4.0%</b> after the haircut), on one board "
            "read. That is too thin to take ahead of a book. <b>WATCH</b>; re-read after the 4 Dec "
            "anchor. No revenue or profit figure was found this morning, so none is quoted. "
            "Details from Upstox, Angel One and chanakyanipothi, 2 Dec."
        ),
    )
    mehta = IPO(
        name="Mehta Hitech Industries",
        call="NO CALL — a ₹24 premium against a band that is not confirmed",
        tone="warn",
        dates="opens 8 Dec · closes 10 Dec · listing 15 Dec (most sources)",
        band="not confirmed — Chittorgarh prints ₹225 – ₹240, lot 60; IPOGuru and the RHP read say not announced",
        size="₹153.50 Cr per Chittorgarh (63.96 lakh fresh shares, no OFS)",
        split="fresh only — ₹75 Cr Sanand facility, ₹30 Cr working capital",
        gmp="₹24 against no confirmed band (investorgain 3-Dec 07:02)",
        gmp_pct=0.0,
        expected="not computable — no confirmed band",
        apply_as="nothing until the band is confirmed",
        horizon="none yet",
        book="not open — opens 8 Dec",
        stats=(
            ("band", "₹225 – ₹240 on Chittorgarh only"),
            ("issue", "63.96 lakh fresh shares, no OFS"),
            ("business", "laser equipment, CNC routers, digital printers (Ahmedabad)"),
            ("FY26", "revenue rose, PAT fell (multibagg RHP read)"),
        ),
        flags=(
            ("new on the board this morning", "warn"),
            ("₹24 is quoted against no confirmed band", "fail"),
            ("all fresh issue — no one is exiting", "pass"),
            ("FY26 PAT fell while revenue rose", "warn"),
        ),
        note=(
            "<strong>New this morning.</strong> Laser and CNC equipment maker from Ahmedabad, "
            "8&ndash;10 December, all fresh issue. investorgain prints a <b>&#8377;24</b> premium, "
            "but only Chittorgarh gives a band (&#8377;225&ndash;240, lot 60) and two other "
            "sources say none is announced. <b>A premium quoted before a price is set is not a "
            "quote</b> (TMC&rsquo;s &#8377;80 showed that this week), so <b>NO CALL</b>. "
            "<b>InCred Holdings</b> also appeared on the board with no dates, band or premium, so "
            "it gets no card."
        ),
    )
    return [
        foodlink,
        matangi,
        monomark,
        swara,
        encube,
        integris,
        tmc,
        travelstack,
        gvf,
        mehta,
        mahanadi_e,
        siddhivinayak_e,
    ]


IPOS_2026_12_03_0930 = _for_dec_03_0930()

LEAD_DEC_03_0930 = (
    "<strong>3 December, 09:30 open-slot pass</strong> &mdash; the boards refreshed overnight: "
    "investorgain rows <b>3-Dec 05:55&ndash;07:02</b>, ipowatch dated <b>3 December</b> (its Swara "
    "row still 2 December), both read at <b>09:40 IST</b>. <strong>Every premium on the page rose "
    "overnight except Monomark&rsquo;s, which held.</strong> "
    "<strong>Matangi, last day: &#8377;35 &rarr; &#8377;38</strong> (22.09%, <b>~+19.5%</b>). BUY "
    "stands, retail, one lot. The <b>31.38x is still the day-2 close</b>; day-3 bids open at 10:00. "
    "<strong>Encube opens today, back at &#8377;186</strong> on both boards (~+25.7%). Provisional "
    "buy, retail one lot, and there is no book until 10:00. "
    "<strong>TMC bounced</strong> &#8377;27.25 &rarr; &#8377;40 (~+3.6%) and <strong>Integris</strong> "
    "&#8377;15 &rarr; &#8377;20 (~+1.6%). Both are still SKIP. Travelstack got a first print of "
    "&#8377;2. Swara &#8377;0.65, SKIP. Monomark &#8377;18, SKIP. "
    "<strong>New:</strong> Gujarat Victory Forging (&#8377;142&ndash;152, 7&ndash;9 Dec, &#8377;10, "
    "~+4.0%, 65% OFS) is WATCH. Mehta Hitech (&#8377;24 against no confirmed band) is NO CALL. "
    "Foodlink lists today and is graded at 15:40. "
    "<strong>&#9888; The auto-generated board above again says no mainboard issue is open or "
    "upcoming. It is wrong: Matangi, Monomark, Swara and Encube are open today.</strong>"
)

FOOTNOTE_DEC_03_0930 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped <b>3-Dec "
    "05:55&ndash;07:02</b>; ipowatch&rsquo;s GMP table, rows dated <b>3 Dec 2026</b> except Swara "
    "(2 Dec), no clock; both read at <b>09:40 IST</b>. The two agree to the rupee on every shared "
    "row except Swara, so they are <b>one opinion, not two</b>. Gujarat Victory Forging details "
    "are from Upstox, Angel One and chanakyanipothi (2 Dec). Mehta Hitech&rsquo;s band is from "
    "Chittorgarh alone and is contradicted elsewhere. "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Encube 28.31% &rarr; ~+25.7%; Monomark 27.69% &rarr; ~+25.1%; Matangi "
    "22.09% &rarr; ~+19.5%; GVF 6.58% &rarr; ~+4.0%; TMC 6.23% &rarr; ~+3.6%; Integris 4.23% "
    "&rarr; ~+1.6%; Travelstack 1.14% &rarr; ~&minus;1.5%; Swara 0.59% &rarr; ~&minus;2.0%; "
    "Foodlink 0.52% &rarr; ~&minus;2.1%. The spread around the haircut is wider than the haircut "
    "itself, so these are centres, not ranges. "
    "<strong>What is final:</strong> nothing on today&rsquo;s open books. Matangi&rsquo;s 31.38x is "
    "a day-2 close and Monomark&rsquo;s 8.12x and Swara&rsquo;s 0.18x are day-1 closes. Bidding "
    "resumes at 10:00, so <b>any figure read after 10:00 today is mid-session</b>. "
    "<strong>Odds are judgements</strong>, except the zero-premium rate (&minus;6.6% average, "
    "above issue 29% of the time), which is measured."
)


def _for_dec_04() -> list[IPO]:
    """4 December, written on Thursday 3 December's evening boards for Friday.
    investorgain rows 3-Dec 09:37–18:37, ipowatch dated 3 December, both read
    at about 19:00 IST. Neither page is dated 4 December, so every premium
    below is an evening figure carried into the morning, not a morning figure.
    Three mainboard issues open (Integris, Travelstack, TMC), two close
    (Monomark, Swara), and one SME opens that has no card above: Shree Balajee
    Tapes. Derived from the _for_dec_03_0930 cards, which stay above."""
    (
        foodlink_e,
        matangi_e,
        monomark_e,
        swara_e,
        encube_e,
        integris_e,
        tmc_e,
        travelstack_e,
        gvf_e,
        mehta_e,
        mahanadi_e,
        siddhivinayak_e,
    ) = _for_dec_03_0930()
    foodlink = replace(
        foodlink_e,
        call="GRADED — listed ₹192 against a ₹191 issue, +0.52%; our SKIP was right about the direction and wrong about the size",
        tone="warn",
        expected="we said ~−2.1%; it listed +0.52%",
        book="final 3.10x on investorgain (QIB 1.77x · bNII 2.81x · sNII 3.32x · retail 7.31x); Chittorgarh's listing article says 1.71x — the two do not agree",
        note=(
            foodlink_e.note
            + " <strong>Graded, and the grade goes against us.</strong> Foodlink listed at "
            "<b>&#8377;192</b> against a <b>&#8377;191</b> issue price &mdash; <b>+&#8377;1, "
            "+0.52%</b> (investorgain, page header stamped 3 Dec 09:37). We called it "
            "<b>SKIP</b> at an expected <b>~&minus;2.1%</b>. It did not fall. <b>The haircut "
            "over-corrected on this one by the full 2.6 points</b>, and that is worth saying "
            "plainly rather than filing it as a win because nothing was lost. What the call "
            "got right is that there was no money in it either way: a rupee a share is not a "
            "trade, and the SKIP cost nothing. What it got wrong is the sign. One listing does "
            "not move a 295-listing regression, but it is the second zero-premium name this "
            "fortnight to finish flat-to-up rather than down. <b>&#9888; The listing-day close "
            "and the NSE/BSE split were not found</b>, so only the listing print is quoted; "
            "the subscription figure is itself contested (3.10x against 1.71x)."
        ),
    )
    matangi = replace(
        matangi_e,
        call="APPLIED — allotment is today; the final book is contested between the two sources and we do not pick one",
        book=(
            "contested. Chittorgarh, intraday 3-Dec 12:55: 93.86x overall — QIB 13.57x · NII 259.14x · "
            "retail 68.90x. investorgain, 3-Dec 17:55 post-close: 218.26x overall — QIB 166.19x · "
            "bNII 597.39x · sNII 386.69x · retail 115.63x"
        ),
        note=(
            matangi_e.note
            + " <strong>Closed; allotment is today, listing about 8 December.</strong> The "
            "<b>BUY stands as it was made</b> &mdash; retail, one lot, listing only &mdash; and "
            "nothing about the final book changes a decision that is already placed. "
            "<b>&#9888; The two sources do not agree on that book and we are not going to "
            "pretend they do.</b> Chittorgarh&rsquo;s intraday row at 12:55 reads "
            "<b>93.86x</b> overall with <b>QIB at 13.57x</b>; investorgain&rsquo;s post-close "
            "row at 17:55 reads <b>218.26x</b> overall with <b>QIB at 166.19x</b>. A QIB book "
            "moving from 13.57x to 166.19x in the last four hours of the last day is what "
            "normally happens, so both can be true &mdash; but a twelve-fold gap is too large "
            "to average, and neither figure is quoted here as the final one. Shares offered: "
            "QIB 36,38,491 (anchor 21,83,090), NII 10,91,547, retail 25,46,943, total "
            "72,76,981."
        ),
    )
    monomark = replace(
        monomark_e,
        call="SKIP — last day, 31.21x overall, and no source publishes the category split that the re-read was conditioned on",
        gmp="₹18 — 27.69% on ₹65, unchanged for a third day (investorgain 3-Dec 18:37; ipowatch ₹18, 27.69%, dated 3 Dec)",
        book="31.21x overall at the day-2 close (both boards); no QIB/HNI/retail split is published by either source tonight",
        note=(
            monomark_e.note
            + " <strong>Closes today.</strong> The book finished day 2 at <b>31.21x "
            "overall</b>, up from 8.12x, and the premium has now held at <b>&#8377;18</b> "
            "(27.69%, <b>~+25.1%</b>) for three consecutive reads &mdash; the only stable row "
            "on this page. <b>Yesterday&rsquo;s SKIP carried a condition: re-read if QIB "
            "covers.</b> At 31.21x overall it almost certainly has. <b>&#9888; But neither "
            "board publishes the category split tonight</b>, so the condition cannot be "
            "checked, only assumed &mdash; and a buy on an assumed QIB is not the rule that "
            "was written. <b>The SKIP stands by default, not by conviction</b>, and because "
            "today is the last day there is no third read coming. If he wants it on the "
            "overall book and the steady premium, that is a defensible call and it has to be "
            "made before 17:00 today. The June quarter is unchanged and is still the reason "
            "the original SKIP was written."
        ),
    )
    swara = replace(
        swara_e,
        call="SKIP — closes today at 0.23x; the book never arrived",
        gmp="₹0.50 — 0.45% on ₹111, down from ₹0.65 (investorgain 3-Dec 18:37) · ipowatch ₹0",
        gmp_pct=0.45,
        expected="~−2.2%; the zero-premium record is −6.6% average, above issue 29% of the time",
        book="0.23x overall at the day-2 close — the issue is not subscribed",
        note=(
            swara_e.note
            + " <strong>Closes today, and it is not subscribed.</strong> <b>0.23x overall</b> "
            "after two of three days, premium back down to <b>&#8377;0.50</b> (0.45%, "
            "<b>~&minus;2.2%</b>) on one board and <b>&#8377;0</b> on the other. A "
            "&#8377;799.88 Cr mainboard issue that has taken less than a quarter of its book "
            "in two days does not fill on the last day without an anchor-sized rescue. "
            "<b>SKIP, and this one is not close.</b> Watch for a withdrawal or an extension "
            "notice rather than a listing."
        ),
    )
    encube = replace(
        encube_e,
        call="PROVISIONAL BUY stands — but the day-1 book at 0.77x is a long way behind the premium",
        gmp="₹203 — 30.90% on ₹657 (investorgain 3-Dec 18:37) · ipowatch ₹189, 28.77%, dated 3 Dec",
        gmp_pct=30.90,
        expected="~+28.3% on investorgain, ~+26.2% on ipowatch — two boards, two numbers, for the first time on this row",
        book="0.77x overall at the day-1 close; bidding continues today and Monday, closes 7 December",
        flags=(
            ("₹186 → ₹203 / ₹189 — the boards have split for the first time on this row", "warn"),
            ("~+26.2% to ~+28.3% after the haircut — still the highest on the page", "pass"),
            ("day-1 book only 0.77x — the issue is not covered", "fail"),
            ("100% offer for sale — the company receives nothing", "warn"),
            ("~45.9x FY26 earnings — not cheap", "warn"),
            ("₹2,830.79 Cr is the largest issue on this page by a factor of three", "warn"),
        ),
        note=(
            encube_e.note
            + " <strong>Day 1 closed at 0.77x &mdash; the book is behind the premium, and "
            "that gap is the whole story on this name.</strong> The grey market says "
            "<b>~+27%</b>; the actual bidders have not yet covered the issue once. The two "
            "boards have also <b>split for the first time</b> (&#8377;203 against "
            "&#8377;189), which at least means they are no longer one opinion wearing two "
            "names. On a <b>&#8377;2,830.79 Cr, 100%-OFS</b> issue, a soft day 1 is normal "
            "&mdash; the QIB arrives on the last day &mdash; so this is not yet a reason to "
            "drop it. <b>PROVISIONAL BUY stands</b>, retail, one lot (22 shares &asymp; "
            "&#8377;14,454), listing only, and the decision can still wait: it closes "
            "<b>7 December</b>, so Monday&rsquo;s book is the honest read. If the book is "
            "still under 1x on Monday morning, the premium is the only thing holding it up "
            "and the call should be dropped."
        ),
    )
    integris = replace(
        integris_e,
        call="SKIP — opens today; the two boards are 42% apart on the premium",
        gmp="₹34 — 7.19% on ₹473 (investorgain 3-Dec 18:37) · ipowatch ₹24, 5.07%, dated 3 Dec",
        gmp_pct=7.19,
        expected="~+4.6% on investorgain, ~+2.5% on ipowatch",
        book="opens today, bidding from 10:00 — no subscription figure exists",
        flags=(
            ("₹20 → ₹34 / ₹24 — the boards disagree by 42%", "fail"),
            ("~+2.5% to ~+4.6% after the haircut — thin either way", "warn"),
            ("₹1,112.60 Cr, lot 31 (₹14,663 at the top)", "warn"),
            ("no book until this evening", "warn"),
        ),
        note=(
            integris_e.note
            + " <strong>Opens today, and the boards have come apart.</strong> investorgain "
            "reads <b>&#8377;34</b> (7.19%), ipowatch <b>&#8377;24</b> (5.07%) &mdash; "
            "<b>a 42% disagreement on the same row at the same hour</b>. After the haircut "
            "that is <b>~+2.5% to ~+4.6%</b>, a band whose width is larger than most of the "
            "edge in it. Four days ago this row read &#8377;15. <b>SKIP stands</b>, and the "
            "day-1 book this evening is a better input than either premium. Closes "
            "8 December, so there is time."
        ),
    )
    tmc = replace(
        tmc_e,
        call="SKIP — opens today; ₹80 → ₹25 → ₹40 → ₹51 in five days is not a price",
        gmp="₹51 — 7.94% on ₹642 (investorgain 3-Dec 18:37) · ipowatch ₹44, 6.85%, dated 3 Dec",
        gmp_pct=7.94,
        expected="~+5.3% on investorgain, ~+4.3% on ipowatch",
        book="opens today, bidding from 10:00 — no subscription figure exists",
        note=(
            tmc_e.note
            + " <strong>Opens today.</strong> The premium rose again, to <b>&#8377;51</b> on "
            "one board and <b>&#8377;44</b> on the other (<b>~+5.3%</b> / <b>~+4.3%</b>). "
            "This row has now printed <b>&#8377;80, &#8377;56, &#8377;25, &#8377;27.25, "
            "&#8377;40 and &#8377;51</b> in five days, in both directions, and the two "
            "sources are 16% apart tonight. <b>A number that behaves like that is not a "
            "price, it is a rumour with a decimal point.</b> SKIP stands. &#8377;550.00 Cr, "
            "lot 23 (&#8377;14,766 at the top), closes 8 December &mdash; the day-1 book is "
            "the read."
        ),
    )
    travelstack = replace(
        travelstack_e,
        call="SKIP — opens today at a ₹2 premium, which is zero with extra steps",
        gmp="₹2 — 1.14% on ₹175, unchanged (investorgain 3-Dec 18:37; ipowatch ₹2, 1.14%, dated 3 Dec)",
        book="opens today, bidding from 10:00 — no subscription figure exists",
        note=(
            travelstack_e.note
            + " <strong>Opens today, premium unchanged at &#8377;2</strong> on both boards "
            "(1.14%, <b>~&minus;1.5%</b> after the haircut). It is the only one of "
            "today&rsquo;s three openings whose boards agree, and they agree on nothing. "
            "<b>SKIP.</b> &#8377;662.65 Cr, lot 85 (&#8377;14,875 at the top), closes "
            "8 December. The zero-premium population lists <b>&minus;6.6%</b> on average and "
            "finishes above issue <b>29%</b> of the time; that is the measured base rate this "
            "name sits in."
        ),
    )
    gvf = replace(
        gvf_e,
        note=(
            gvf_e.note
            + " <strong>4 December: the anchor book is today</strong> and the issue opens on "
            "Monday 7 December. No premium update was read tonight. <b>WATCH stands</b>; the "
            "anchor list is the next thing worth reading on this name."
        ),
    )
    mehta = replace(
        mehta_e,
        note=(
            mehta_e.note
            + " <strong>4 December: still no confirmed band.</strong> Nothing was found "
            "tonight that settles it, so <b>NO CALL stands</b>. It opens 8 December."
        ),
    )
    balajee = IPO(
        name="Shree Balajee Tapes & Packaging",
        call="SKIP — ₹2.73 lakh minimum, no grey market at all, and a company incorporated in March 2025 showing FY24 accounts",
        tone="fail",
        dates="opens 4 Dec · closes 8 Dec · allotment 9 Dec · listing 11 Dec (NSE Emerge)",
        band="₹114 fixed price, lot 1,200 — retail minimum is TWO lots",
        size="₹16.54 Cr",
        split="fresh only — no OFS; 14,50,800 shares, of which 73,200 are the market maker's",
        gmp="₹0 — the board carries the row and marks it “not started” (investorgain 3-Dec 18:29)",
        gmp_pct=0.0,
        expected="~−2.6% on the haircut; the measured zero-premium record is −6.6% average, above issue 29% of the time",
        apply_as="nothing — the retail minimum alone is ₹2,73,600",
        horizon="none",
        book="opens today — no subscription figure exists",
        stats=(
            ("price", "₹114 fixed, lot 1,200"),
            ("retail minimum", "2 lots = 2,400 shares = ₹2,73,600"),
            ("HNI minimum", "3 lots = 3,600 shares = ₹4,10,400"),
            ("issue", "₹16.54 Cr, 14,50,800 shares, all fresh"),
            ("net to public", "NII 6,86,400 · retail 6,91,200 · market maker 73,200"),
            ("exchange", "NSE SME (Emerge)"),
            ("total income", "FY24 ₹8.29 Cr · FY25 ₹11.62 Cr · FY26 ₹14.17 Cr · 6M to 30-Sep-26 ₹8.24 Cr"),
            ("PAT", "FY24 ₹0.79 Cr · FY25 ₹1.29 Cr · FY26 ₹2.80 Cr · 6M ₹2.01 Cr"),
            ("EBITDA", "FY24 ₹1.35 Cr · FY25 ₹2.40 Cr · FY26 ₹3.92 Cr · 6M ₹2.98 Cr"),
            ("net worth", "FY24 ₹3.29 Cr · FY25 ₹4.02 Cr · FY26 ₹6.82 Cr"),
            ("intermediaries", "Credora Partners (lead) · MAS Services (registrar) · Mansi Share & Stock Broking (market maker)"),
        ),
        flags=(
            ("incorporated 25 March 2025, yet FY24 and FY25 accounts are presented", "fail"),
            ("retail minimum is ₹2,73,600 — two lots, not one", "fail"),
            ("grey market has not started — no premium at all", "warn"),
            ("all fresh issue, no promoter selling", "pass"),
            ("PAT more than doubled FY25 → FY26, and the 6M is already 72% of FY26", "pass"),
            ("top line is labelled “Total Income”, not revenue from operations", "warn"),
            ("FY24 and FY25 are standalone; FY26 is restated consolidated", "warn"),
        ),
        note=(
            "<strong>New, and it opens today.</strong> Shree Balajee Tapes &amp; Packaging, "
            "<b>&#8377;114 fixed price</b>, lot 1,200, <b>&#8377;16.54 Cr</b> on NSE Emerge, "
            "4&ndash;8 December, <b>entirely fresh capital &mdash; nobody is selling out</b>. "
            "The numbers look good on their face: total income <b>&#8377;8.29 &rarr; 11.62 "
            "&rarr; 14.17 Cr</b> across FY24&ndash;FY26 and PAT <b>&#8377;0.79 &rarr; 1.29 "
            "&rarr; 2.80 Cr</b>, with the six months to September already at &#8377;2.01 Cr. "
            "<strong>&#9888; The company was incorporated on 25 March 2025.</strong> It "
            "cannot have earned FY24 or FY25 as itself; those years are a restatement of a "
            "predecessor business, not a track record of this company. That is legal and "
            "common on the SME boards, and it is also exactly the figure a buyer thinks they "
            "are getting and are not. Two further things make it a no: the <b>grey market has "
            "not started</b>, which on an SME issue two hours from opening is itself a "
            "signal, and the <b>retail minimum is two lots &mdash; &#8377;2,73,600</b>, "
            "which is more than our whole per-position risk budget for an unlisted company "
            "with one year of its own accounts. <b>SKIP.</b> Figures from the RHP summary and "
            "the SME boards, 3 December."
        ),
    )
    return [
        foodlink,
        matangi,
        monomark,
        swara,
        encube,
        integris,
        tmc,
        travelstack,
        balajee,
        gvf,
        mehta,
        mahanadi_e,
        siddhivinayak_e,
    ]


IPOS_2026_12_04 = _for_dec_04()

LEAD_DEC_04 = (
    "<strong>4 December, written on Thursday evening&rsquo;s boards</strong> &mdash; "
    "investorgain rows <b>3-Dec 09:37&ndash;18:37</b>, ipowatch dated <b>3 December</b>, both "
    "read at about <b>19:00 IST</b>. <strong>&#9888; Neither page is dated 4 December</strong>, "
    "so every premium below is last night&rsquo;s number carried into this morning. "
    "<strong>Three mainboard issues open today</strong> &mdash; Integris Medtech "
    "(&#8377;450&ndash;473), Travelstack Technologies (&#8377;166&ndash;175) and TMC "
    "Transformers (&#8377;611&ndash;642) &mdash; and <strong>all three are SKIP</strong>. "
    "<strong>Two close today</strong>: Monomark at <b>31.21x</b> and Swara at <b>0.23x</b>. "
    "<strong>Encube&rsquo;s day 1 closed at 0.77x against a ~+27% premium</strong>; the "
    "provisional buy stands, the decision can wait for Monday. "
    "<strong>New: Shree Balajee Tapes &amp; Packaging</strong> opens on NSE Emerge at "
    "&#8377;114 fixed &mdash; <b>SKIP</b>, on a &#8377;2.73 lakh retail minimum, no grey "
    "market at all, and FY24 accounts for a company incorporated in March 2025. "
    "<strong>Matangi allots today</strong> and our BUY stands as made, though the two sources "
    "disagree violently on its final book. "
    "<strong>Foodlink is graded and the grade goes against us:</strong> it listed at "
    "&#8377;192 on a &#8377;191 issue, <b>+0.52%</b>, where we expected <b>~&minus;2.1%</b>. "
    "<strong>Also live, not carded:</strong> Vishwas Refoils &amp; Consumer (BSE SME, "
    "&#8377;85&ndash;90, &#8377;3 premium, <b>2.91x</b>, closes 7 Dec) and Airpro Technology "
    "(NSE SME, &#8377;99 fixed, &#8377;0 premium, 1.80x), which <b>lists today</b> on "
    "investorgain&rsquo;s calendar &mdash; ipowatch does not carry that listing date, so take "
    "it as one source. <strong>Nothing opens or lists on 5 December on either board.</strong>"
)

FOOTNOTE_DEC_04 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped <b>3-Dec "
    "09:37&ndash;18:37</b>; ipowatch&rsquo;s GMP table, rows dated <b>3 December</b>, no "
    "clock; both read at about <b>19:00 IST on 3 December</b>. <b>Neither is a 4 December "
    "page</b>, and no figure here was refreshed this morning. Shree Balajee details are from "
    "the RHP summary and the SME boards, 3 December. Foodlink&rsquo;s listing price is from "
    "investorgain&rsquo;s listing row. "
    "<strong>The two boards no longer agree.</strong> On 3 December they matched to the rupee "
    "on every shared row; tonight they are apart on three &mdash; Integris &#8377;34 against "
    "&#8377;24 (<b>42%</b>), TMC &#8377;51 against &#8377;44 (16%), Encube &#8377;203 against "
    "&#8377;189 (7%). Where they still match (Monomark, Travelstack, Vishwas) they remain "
    "<b>one opinion, not two</b>. "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Encube 30.90%/28.77% &rarr; ~+28.3%/~+26.2%; Monomark 27.69% &rarr; "
    "~+25.1%; TMC 7.94%/6.85% &rarr; ~+5.3%/~+4.3%; Integris 7.19%/5.07% &rarr; "
    "~+4.6%/~+2.5%; Vishwas 3.33% &rarr; ~+0.7%; Travelstack 1.14% &rarr; ~&minus;1.5%; Swara "
    "0.45% &rarr; ~&minus;2.2%; Balajee and Airpro 0% &rarr; ~&minus;2.6%. The spread around "
    "the haircut is wider than the haircut itself, so these are centres, not ranges. "
    "<strong>And the haircut just missed one.</strong> Foodlink was carried at ~&minus;2.1% "
    "and listed at <b>+0.52%</b> &mdash; a 2.6-point miss, in the direction the haircut "
    "itself creates. One listing does not move a 295-listing regression and the constant is "
    "not being changed on it, but it is recorded here rather than quietly dropped. "
    "<strong>What is final and what is not:</strong> Monomark&rsquo;s <b>31.21x</b> and "
    "Swara&rsquo;s <b>0.23x</b> are day-2 closes, not finals &mdash; both close at 17:00 "
    "today. Encube&rsquo;s <b>0.77x</b> is a day-1 close. Matangi&rsquo;s final book is "
    "<b>contested</b>: 93.86x on Chittorgarh at 12:55 intraday against 218.26x on "
    "investorgain at 17:55 post-close, with QIB at 13.57x against 166.19x. <b>Neither is "
    "quoted here as the final figure.</b> No source publishes a category split for "
    "Monomark tonight. "
    "<strong>Odds are judgements</strong>, except the zero-premium rate (&minus;6.6% average, "
    "above issue 29% of the time), which is measured. "
    "<strong>Not reached:</strong> ipocentral.in returned HTTP 403; moneycontrol and the NSE "
    "announcements page were not tried, and they are where Foodlink&rsquo;s exchange-level "
    "close and Matangi&rsquo;s true final book would be settled."
)


def _for_dec_04_0930() -> list[IPO]:
    """4 December, 09:30 open-slot pass over the overnight page. The boards
    refreshed: investorgain rows stamped 4-Dec 05:55–06:37, ipowatch rows
    dated 4 December, both read at about 09:45 IST. The two agree to the
    rupee on every shared row again (Swara aside), so they are one opinion.
    Integris and TMC came down hard overnight, Gujarat Victory Forging nearly
    doubled, Mehta Hitech's band is now confirmed, and Milestone Gears is new.
    Derived from the _for_dec_04 cards, which stay above."""
    (
        foodlink_e,
        matangi_e,
        monomark_e,
        swara_e,
        encube_e,
        integris_e,
        tmc_e,
        travelstack_e,
        balajee_e,
        gvf_e,
        mehta_e,
        mahanadi_e,
        siddhivinayak_e,
    ) = _for_dec_04()
    matangi = replace(
        matangi_e,
        gmp="₹30 — 17.44% on ₹172, down from ₹38 at the open of day 3 and ₹34 at its close (investorgain 4-Dec 06:37; ipowatch ₹30, dated 4 Dec)",
        gmp_pct=17.44,
        expected="~+14.8%",
        note=(
            matangi_e.note
            + " <strong>09:30, allotment day: the premium is sliding into the listing.</strong> "
            "<b>&#8377;38 &rarr; &#8377;34 &rarr; &#8377;30</b> across the last day and the night "
            "(17.44%, <b>~+14.8%</b> after the haircut). Still comfortably positive, so the "
            "<b>BUY as made stands</b> and there is nothing to decide &mdash; the application is in. "
            "Odds of listing above issue: <b>roughly four in five</b>, a judgement, unchanged. "
            "Listing about 8 December. The final book is still contested between the two sources "
            "(93.86x intraday against 218.26x post-close) and is not settled here."
        ),
    )
    monomark = replace(
        monomark_e,
        gmp="₹18 — 27.69% on ₹65, unchanged for a fourth read (investorgain 4-Dec 06:37; ipowatch ₹18, dated 4 Dec)",
        book="31.21x overall at the day-2 close; day-3 bidding opens 10:00, so any figure read today before 17:00 is mid-session",
        note=(
            monomark_e.note
            + " <strong>09:30, last day.</strong> Premium <b>&#8377;18</b> again on both boards "
            "(~+25.1%). The category split is still not published this morning, so the QIB "
            "condition still cannot be checked. <b>SKIP stands by default.</b> If he wants it on "
            "the overall 31.21x and the steadiest premium on the page, it is retail, one lot "
            "(225 shares &asymp; &#8377;14,625), listing only, odds of listing above issue "
            "<b>roughly four in five</b> &mdash; and it must be done <b>before 17:00 today</b>. "
            "His call."
        ),
    )
    swara = replace(
        swara_e,
        gmp="₹0.50 — 0.45% on ₹111 (investorgain 4-Dec 06:37) · ipowatch ₹0, dated 4 Dec",
        note=(
            swara_e.note
            + " <strong>09:30, last day:</strong> &#8377;0.50 on one board, &#8377;0 on the other, "
            "0.23x after two days. <b>SKIP.</b> Odds of listing above issue: about <b>three in "
            "ten</b>, which is the measured zero-premium rate."
        ),
    )
    encube = replace(
        encube_e,
        gmp="₹204 — 31.05% on ₹657 (investorgain 4-Dec 06:37; ipowatch ₹204, 31.05%, dated 4 Dec)",
        gmp_pct=31.05,
        expected="~+28.5%",
        book="0.77x overall at the day-1 close; day-2 bidding opens 10:00, so any figure read today is mid-session; closes 7 December",
        flags=(
            ("₹203 / ₹189 last night → ₹204 on both boards — one opinion again", "warn"),
            ("~+28.5% after the haircut — still the highest on the page", "pass"),
            ("day-1 book only 0.77x — the issue is not covered", "fail"),
            ("100% offer for sale — the company receives nothing", "warn"),
            ("~45.9x FY26 earnings — not cheap", "warn"),
            ("₹2,830.79 Cr is the largest issue on this page by a factor of three", "warn"),
        ),
        note=(
            encube_e.note
            + " <strong>09:30, day 2:</strong> the boards came back together at <b>&#8377;204</b> "
            "(31.05%, <b>~+28.5%</b>). That makes them <b>one opinion again</b>, so last "
            "night&rsquo;s split was ipowatch catching up rather than a second view. The book is still "
            "the <b>day-1 0.77x</b>. <b>PROVISIONAL BUY stands</b>, retail, one lot (22 shares "
            "&asymp; &#8377;14,454), listing only. Odds of listing above issue: <b>roughly four in "
            "five</b>, a judgement. The rule from last night holds: <b>under 1x on Monday morning "
            "and the call is dropped</b>."
        ),
    )
    integris = replace(
        integris_e,
        gmp="₹26 — 5.50% on ₹473, down from ₹34 (investorgain 4-Dec 06:37; ipowatch ₹26, 5.5%, dated 4 Dec)",
        gmp_pct=5.50,
        expected="~+2.9%",
        flags=(
            ("₹34 / ₹24 last night → ₹26 on both boards", "warn"),
            ("~+2.9% after the haircut — inside the haircut’s own error", "fail"),
            ("₹1,112.60 Cr, lot 31 (₹14,663 at the top)", "warn"),
            ("no book until this evening", "warn"),
        ),
        note=(
            integris_e.note
            + " <strong>09:30, opening day: &#8377;34 &rarr; &#8377;26</strong> on investorgain, "
            "and ipowatch moved up to meet it. 5.50%, <b>~+2.9%</b> after the haircut. "
            "<b>SKIP stands.</b> Odds of listing above issue: about <b>three in five</b>, a "
            "judgement. Apply-as: nothing. Closes 8 December; the day-1 book is the next read."
        ),
    )
    tmc = replace(
        tmc_e,
        call="SKIP — opens today; ₹80 → ₹25 → ₹40 → ₹51 → ₹35 in six days is still not a price",
        gmp="₹35 — 5.45% on ₹642, down from ₹51 (investorgain 4-Dec 06:37; ipowatch ₹35, dated 4 Dec)",
        gmp_pct=5.45,
        expected="~+2.9%",
        note=(
            tmc_e.note
            + " <strong>09:30, opening day: &#8377;51 &rarr; &#8377;35</strong> overnight, a "
            "31% fall, on both boards (5.45%, <b>~+2.9%</b>). The sixth print in six days and "
            "the fourth change of direction. <b>SKIP stands.</b> Odds of listing above issue: "
            "about <b>three in five</b>, a judgement. Apply-as: nothing."
        ),
    )
    travelstack = replace(
        travelstack_e,
        gmp="₹2 — 1.14% on ₹175, unchanged (investorgain 4-Dec 06:37; ipowatch ₹2, dated 4 Dec)",
        note=(
            travelstack_e.note
            + " <strong>09:30: unchanged at &#8377;2.</strong> <b>SKIP.</b> Odds of listing above "
            "issue: about <b>three in ten</b>, the measured zero-premium rate."
        ),
    )
    gvf = replace(
        gvf_e,
        call="WATCH — premium nearly doubled overnight to ₹19 (~+9.9%); anchor book today, opens Monday",
        gmp="₹19 — 12.50% on ₹152, up from ₹10 (investorgain 4-Dec 06:37; ipowatch lists it with no premium)",
        gmp_pct=12.50,
        expected="~+9.9%",
        flags=(
            ("₹10 → ₹19 overnight on one board — a 90% jump before any book", "warn"),
            ("~+9.9% after the haircut", "pass"),
            ("65% of the issue is an exit by the promoter", "fail"),
            ("≈ 22.5x FY26 — not stretched for the group", "pass"),
            ("copper processor: margins follow the metal price", "warn"),
        ),
        note=(
            gvf_e.note
            + " <strong>09:30: &#8377;10 &rarr; &#8377;19</strong> on investorgain (12.50%, "
            "<b>~+9.9%</b> after the haircut); ipowatch carries the row but no premium. A "
            "premium that nearly doubles overnight on the anchor day is enthusiasm, not "
            "evidence. <b>WATCH stands.</b> If it opens Monday with the anchor book filled and "
            "the premium holding near &#8377;19, the case is <b>retail, one lot</b> (98 shares "
            "&asymp; &#8377;14,896), listing only. Odds of listing above issue today: "
            "<b>roughly two in three</b>, a judgement."
        ),
    )
    mehta = replace(
        mehta_e,
        call="WATCH — band now confirmed at ₹225–240; ₹28 premium (~+9.1%) on a 45–48x FY26 issue",
        tone="warn",
        band="₹225 – ₹240, lot 60 — now on Chittorgarh, Groww, Upstox, investorgain and ipowatch (from the RHP)",
        size="₹153.50 Cr (63.96 lakh fresh shares, no OFS)",
        gmp="₹28 — 11.67% on ₹240, up from ₹24 (investorgain 4-Dec 06:37)",
        gmp_pct=11.67,
        expected="~+9.1%",
        apply_as="nothing yet — retail one lot would be 60 shares ≈ ₹14,400",
        horizon="listing only, if anything; decide on the day-1/day-2 book",
        stats=(
            ("band", "₹225 – ₹240, lot 60 (₹14,400 at the top)"),
            ("issue", "₹153.50 Cr, 63.96 lakh fresh shares, no OFS"),
            ("market cap at the top", "≈ ₹423.74 Cr"),
            ("P/E", "≈ 45.2–48.2x FY26 (chanakyanipothi)"),
            ("business", "laser equipment, CNC routers, digital printers (Ahmedabad)"),
            ("FY26", "revenue rose, PAT fell (multibagg RHP read)"),
            ("dates", "anchor 7 Dec · 8–10 Dec · allotment 11 Dec · listing 15 Dec"),
        ),
        flags=(
            ("band confirmed by five sources this morning", "pass"),
            ("~+9.1% after the haircut", "warn"),
            ("all fresh issue — no one is exiting", "pass"),
            ("45–48x FY26 for a company whose FY26 PAT fell", "fail"),
        ),
        note=(
            mehta_e.note
            + " <strong>09:30: the band is now settled.</strong> &#8377;225&ndash;240, lot 60, "
            "&#8377;153.50 Cr, all fresh &mdash; Groww, Upstox, Chittorgarh, investorgain and "
            "ipowatch all carry it from the RHP; IPOGuru and multibagg are simply out of date. "
            "So the premium is now a real quote: <b>&#8377;28</b> (11.67%, <b>~+9.1%</b> after the "
            "haircut). Against that, <b>45&ndash;48x FY26 earnings for a year in which profit "
            "fell</b>. NO CALL becomes <b>WATCH</b>. Odds of listing above issue: <b>roughly two "
            "in three</b>, a judgement. Apply-as: nothing yet; the day-1 book decides."
        ),
    )
    milestone = IPO(
        name="Milestone Gears",
        call="LEAN SKIP — ₹20 premium (~+6.4%) on 60–84x FY26 earnings; decide on the book",
        tone="warn",
        dates="anchor 7 Dec · opens 8 Dec · closes 10 Dec · allotment 11 Dec · listing 15 Dec (NSE/BSE)",
        band="₹211 – ₹222, lot 67",
        size="₹975.00 Cr",
        split="fresh ₹800 Cr (3.60 Cr shares) · OFS ₹175 Cr (78.83 lakh shares, promoters included)",
        gmp="₹20 — 9.01% on ₹222 (investorgain 4-Dec 06:37; ipowatch lists it with no premium)",
        gmp_pct=9.01,
        expected="~+6.4%",
        apply_as="nothing yet — retail one lot would be 67 shares ≈ ₹14,874",
        horizon="listing only, if anything",
        book="not open — opens 8 Dec",
        stats=(
            ("price band", "₹211 – ₹222, lot 67 (₹14,874 at the top)"),
            ("issue size", "₹975 Cr: ₹800 Cr fresh, ₹175 Cr OFS"),
            ("post-issue market cap", "≈ ₹2,798 Cr at the top"),
            ("P/E", "≈ 59.7x on pre-issue shares; ≈ 83.5x FY26 post-issue (chanakyanipothi)"),
            ("FY26 PAT", "≈ ₹33.5 Cr (inferred from EPS ₹3.72 × 9 Cr shares — not confirmed)"),
            ("business", "transmission gears for tractors, construction equipment, EVs, locomotives, windmills"),
            ("use of proceeds", "debt repayment and capex; ₹282.19 Cr of a ₹326.42 Cr machinery package not yet contracted"),
        ),
        flags=(
            ("new on the board this morning", "warn"),
            ("~+6.4% after the haircut — thin", "warn"),
            ("≈ 60–84x FY26 earnings — expensive", "fail"),
            ("82% of the issue is fresh money", "pass"),
            ("most of the capex machinery is not yet contracted", "warn"),
        ),
        note=(
            "<strong>New this morning.</strong> Milestone Gears makes transmission gears for "
            "tractors, construction equipment, EVs, locomotives and windmills. <b>&#8377;975 Cr "
            "at &#8377;211&ndash;222</b>, lot 67, 8&ndash;10 December. <b>&#8377;800 Cr is fresh</b> "
            "(debt and capex) and &#8377;175 Cr is OFS. At the top of the band it is about "
            "<b>&#8377;2,798 Cr</b> post-issue, roughly <b>60x pre-issue / 84x post-issue FY26 "
            "earnings</b>. The FY26 profit of about &#8377;33.5 Cr is inferred from the EPS and "
            "not confirmed, and no revenue figure was found this morning, so none is quoted. "
            "The premium is <b>&#8377;20</b> (9.01%, <b>~+6.4%</b> after the haircut), on one "
            "board read. <b>LEAN SKIP</b>: a thin premium on a rich multiple. Odds of listing "
            "above issue: <b>roughly three in five</b>, a judgement. Re-read on the day-1 book. "
            "Details from Chittorgarh, chanakyanipothi, multibagg, IPOGuru and mediabrief, "
            "3&ndash;4 Dec."
        ),
    )
    return [
        foodlink_e,
        matangi,
        monomark,
        swara,
        encube,
        integris,
        tmc,
        travelstack,
        balajee_e,
        gvf,
        mehta,
        milestone,
        mahanadi_e,
        siddhivinayak_e,
    ]


IPOS_2026_12_04_0930 = _for_dec_04_0930()

LEAD_DEC_04_0930 = (
    "<strong>4 December, 09:30 open-slot pass</strong> &mdash; the boards refreshed overnight: "
    "investorgain rows <b>4-Dec 05:55&ndash;06:37</b>, ipowatch rows dated <b>4 December</b>, both "
    "read at about <b>09:45 IST</b>. <strong>They agree to the rupee again on every shared row</strong> "
    "(Swara aside), so last night&rsquo;s disagreements were one board lagging, and this morning they "
    "are <b>one opinion</b>. "
    "<strong>Integris and TMC open today and both premiums fell overnight</strong>: Integris "
    "&#8377;34 &rarr; &#8377;26 (~+2.9%), TMC &#8377;51 &rarr; &#8377;35 (~+2.9%). Both are SKIP, and "
    "so is Travelstack at &#8377;2. "
    "<strong>Monomark and Swara close at 17:00 today.</strong> Monomark holds at &#8377;18 (~+25.1%) "
    "on 31.21x, and the SKIP stands by default because the QIB split is still unpublished. "
    "<b>That is his call to make before 17:00.</b> Swara is SKIP. "
    "<strong>Encube day 2:</strong> &#8377;204 (~+28.5%) on a 0.77x day-1 book. The provisional buy "
    "stands; it is dropped if the book is still under 1x on Monday morning. "
    "<strong>Matangi allots today</strong>, premium sliding &#8377;38 &rarr; &#8377;30 (~+14.8%), "
    "and the BUY stands as made. "
    "<strong>Gujarat Victory Forging &#8377;10 &rarr; &#8377;19</strong> (~+9.9%) on its anchor day. "
    "WATCH. <strong>Mehta Hitech&rsquo;s band is now confirmed</strong> at &#8377;225&ndash;240, "
    "premium &#8377;28 (~+9.1%), WATCH. <strong>New: Milestone Gears</strong> (&#8377;211&ndash;222, "
    "&#8377;975 Cr, 8&ndash;10 Dec), &#8377;20 (~+6.4%) on 60&ndash;84x earnings, LEAN SKIP. "
    "<strong>&#9888; The auto-generated board above again says no mainboard issue is open or "
    "upcoming. It is wrong: Monomark, Swara, Encube, Integris, TMC and Travelstack are open today.</strong>"
)

FOOTNOTE_DEC_04_0930 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped <b>4-Dec "
    "05:55&ndash;06:37</b>; ipowatch&rsquo;s GMP table, rows dated <b>4 Dec 2026</b>, no clock; both "
    "read at about <b>09:45 IST</b>. Milestone Gears details are from Chittorgarh, chanakyanipothi, "
    "multibagg, IPOGuru and mediabrief (3&ndash;4 Dec). The Mehta Hitech band is from Groww, Upstox, "
    "Chittorgarh and investorgain, quoting the RHP. "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Encube 31.05% &rarr; ~+28.5%; Monomark 27.69% &rarr; ~+25.1%; Matangi "
    "17.44% &rarr; ~+14.8%; GVF 12.50% &rarr; ~+9.9%; Mehta 11.67% &rarr; ~+9.1%; Milestone 9.01% "
    "&rarr; ~+6.4%; Integris 5.50% &rarr; ~+2.9%; TMC 5.45% &rarr; ~+2.9%; Travelstack 1.14% &rarr; "
    "~&minus;1.5%; Swara 0.45% &rarr; ~&minus;2.2%. The spread around the haircut is wider than the "
    "haircut itself, so these are centres, not ranges. "
    "<strong>What is final:</strong> nothing on today&rsquo;s open books. Monomark&rsquo;s 31.21x and "
    "Swara&rsquo;s 0.23x are day-2 closes, and Encube&rsquo;s 0.77x is a day-1 close. Bidding resumes "
    "at 10:00, so <b>any figure read after 10:00 today is mid-session</b>, and none is quoted here. "
    "<strong>Odds are judgements</strong>, except the zero-premium rate (&minus;6.6% average, above "
    "issue 29% of the time), which is measured."
)


def _for_dec_07() -> list[IPO]:
    """7 December, built on Sunday evening from Friday's 09:30 cards.

    The boards were NOT re-read: investorgain and ipowatch both quote a grey
    market that has not traded since Friday, so a Sunday read would hand back
    Friday's numbers with a Sunday timestamp on them, which is worse than no
    read at all. Every premium below is therefore Friday 4-Dec 06:37, and says
    so on its own card. What changes here is the calendar -- who opens, who
    closes, who has already closed -- and the decisions those dates force.
    Derived from the _for_dec_04_0930 cards, which stay above."""
    (
        foodlink_e,
        matangi_e,
        monomark_e,
        swara_e,
        encube_e,
        integris_e,
        tmc_e,
        travelstack_e,
        balajee_e,
        gvf_e,
        mehta_e,
        milestone_e,
        mahanadi_e,
        siddhivinayak_e,
    ) = _for_dec_04_0930()
    _stale = (
        " <strong>7 December, written Sunday evening: this premium has not been "
        "re-read.</strong> It is Friday&rsquo;s <b>4-Dec 06:37</b> figure, carried forward "
        "because the grey market does not trade over a weekend and a Sunday read would "
        "only hand Friday&rsquo;s number back with a fresher timestamp on it."
    )
    matangi = replace(
        matangi_e,
        call="BUY as made — allotted, listing about 8 December; nothing left to decide",
        dates="opened 1 Dec · closed 3 Dec · allotted 4 Dec · listing 8 Dec",
        stats=tuple(
            ("grey market", "₹30 on both boards, stamped 4 Dec 06:37 — not re-read since")
            if k == "grey market"
            else ("final book", "contested — 93.86x intraday against 218.26x post-close")
            if k == "day-2 book"
            else (k, v)
            for k, v in matangi_e.stats
        ),
        note=(
            matangi_e.note
            + _stale
            + " <strong>Allotment was Friday and the listing is about 8 December.</strong> "
            "The application is in, the <b>BUY as made stands</b>, and there is no decision "
            "left on this one &mdash; only a listing to read. The contested final book "
            "(93.86x intraday against 218.26x post-close) is still not settled and is not "
            "settled here either."
        ),
    )
    monomark = replace(
        monomark_e,
        call="CLOSED — bidding ended 17:00 on 4 December; the SKIP stood",
        book="31.21x at the day-2 close; the final figure was not read before the book shut",
        note=(
            monomark_e.note
            + " <strong>7 December: the book closed at 17:00 on Friday and the SKIP "
            "stood.</strong> The QIB split was never published in time, so the condition that "
            "would have made this a buy was never checkable &mdash; which is the reason it was "
            "skipped, and it is worth saying that the reason held rather than that the outcome "
            "was lucky. <b>The final subscription figure was not read before the book shut, so "
            "none is quoted.</b> Allotment and listing follow this week and will be graded when "
            "the listing prints."
        ),
    )
    swara = replace(
        swara_e,
        call="CLOSED — bidding ended 4 December at 0.23x; the SKIP stood",
        note=(
            swara_e.note
            + " <strong>7 December: closed on Friday, undersubscribed at the last read.</strong> "
            "<b>0.23x</b> with a premium of &#8377;0.50 on one board and nothing on the other. "
            "The <b>SKIP stood</b>, and an issue that does not fill its own book is the clearest "
            "case on the page for the measured zero-premium rate rather than a judgement."
        ),
    )
    encube = replace(
        encube_e,
        call="DROPPED on the figure in hand — last read book 0.77x, under 1x; revived only by a live read over 1x before bidding shuts at 17:00 today",
        book="0.77x at the day-1 close; the day-2 close was not read, and today is the last day — bidding shuts at 17:00",
        flags=(
            ("premium is Friday’s ₹204 — not re-read over the weekend", "warn"),
            ("~+28.5% after the haircut — still the highest on the page", "pass"),
            ("last read book 0.77x — the issue was not covered after day 1", "fail"),
            ("⚠ the day-2 book was never read — the decision rule needs it", "fail"),
            ("100% offer for sale — the company receives nothing", "warn"),
            ("~45.9x FY26 earnings — not cheap", "warn"),
            ("₹2,830.79 Cr is the largest issue on this page by a factor of three", "warn"),
        ),
        note=(
            encube_e.note
            + _stale
            + " <strong>&#9888; 7 December is the last day, and this is the one live decision "
            "on the page.</strong> The rule written on Thursday night was explicit: <b>under 1x "
            "on Monday morning and the call is dropped</b>. <b>The number that rule needs &mdash; "
            "the day-2 close &mdash; was never read</b>, so the rule cannot be applied from this "
            "page. The last figure in hand is the <b>day-1 0.77x</b>, which is under 1x, and on "
            "the figure in hand <b>the call is dropped</b>. It is only revived by reading the "
            "live book this morning and finding it over 1x &mdash; and bidding shuts at "
            "<b>17:00 today</b>, so that read has to happen before then or the decision makes "
            "itself. If it is revived: retail, one lot (22 shares &asymp; &#8377;14,454), listing "
            "only. <b>The missing read is recorded as a fault, not smoothed over.</b>"
        ),
    )
    integris = replace(
        integris_e,
        call="SKIP — day 2 of 3; ~+2.9% is inside the haircut’s own error",
        book="no figure read — the day-1 book was not pulled",
        note=(
            integris_e.note
            + _stale
            + " <strong>7 December is day 2 of 3; it closes on the 8th.</strong> <b>The day-1 "
            "book was not read</b>, so there is no subscription figure on this card at all and "
            "none is invented. <b>SKIP stands</b> on the premium alone: ~+2.9% after the haircut "
            "is smaller than the spread around the haircut, which means the honest reading is "
            "that this issue has no expected listing gain rather than a small one. Apply-as: "
            "nothing."
        ),
    )
    tmc = replace(
        tmc_e,
        call="SKIP — ₹80 → ₹25 → ₹40 → ₹51 → ₹35 in six days is still not a price",
        book="day 2 of 3 — the day-1 book was not read, and none is invented here",
        horizon="listing only, and nothing on this premium",
        note=(
            tmc_e.note
            + _stale
            + " <strong>7 December: open, and the SKIP stands unchanged.</strong> Nothing has "
            "happened over the weekend that would make a premium which has changed direction "
            "four times in six days into evidence. Apply-as: nothing."
        ),
    )
    travelstack = replace(
        travelstack_e,
        call="SKIP — a ₹2 premium is zero with extra steps; day 2 of 3",
        book="day 2 of 3 — the day-1 book was not read, and none is invented here",
        horizon="none at this premium",
        note=(
            travelstack_e.note
            + _stale
            + " <strong>7 December: SKIP, unchanged.</strong> Odds of listing above issue about "
            "<b>three in ten</b> &mdash; the measured zero-premium rate, which is the one number "
            "on this page that is not a judgement."
        ),
    )
    gvf = replace(
        gvf_e,
        call="WATCH — opens today; decide on the day-1 book, not on the premium",
        book="opens today — the first real figure is this evening's day-1 close",
        note=(
            gvf_e.note
            + _stale
            + " <strong>&#9888; 7 December: it opens today.</strong> The anchor book was placed "
            "on Friday. <b>WATCH stands, and it is deliberately not upgraded on the premium</b> "
            "&mdash; a number that nearly doubled overnight before any book existed is "
            "enthusiasm, and the weekend has added nothing to it. The case to decide on is the "
            "<b>day-1 close this evening</b>: if the book fills and the premium is still near "
            "&#8377;19 when it is next read, this is retail, one lot (98 shares &asymp; "
            "&#8377;14,896), listing only. Against it, unchanged: <b>65% of the issue is the "
            "promoter selling</b>."
        ),
    )
    mehta = replace(
        mehta_e,
        call="WATCH — anchor book today, opens 8 December; 45–48x FY26 on a year when profit fell",
        book="not open — anchor today, bidding 8–10 December",
        note=(
            mehta_e.note
            + _stale
            + " <strong>7 December: the anchor book is placed today and bidding opens "
            "tomorrow.</strong> The band is settled at <b>&#8377;225&ndash;240, lot 60</b> and "
            "nothing about the issue has changed. <b>WATCH stands.</b> The anchor allocation, "
            "when it is published, is the next real piece of evidence &mdash; who took it and at "
            "what size says more than the premium does. Apply-as: nothing yet; the day-1 book "
            "decides."
        ),
    )
    milestone = replace(
        milestone_e,
        call="LEAN SKIP — anchor book today, opens 8 December; ~+6.4% on 60–84x earnings",
        book="not open — anchor today, bidding 8–10 December",
        note=(
            milestone_e.note
            + _stale
            + " <strong>7 December: anchor today, bidding 8&ndash;10 December.</strong> "
            "<b>LEAN SKIP stands</b> &mdash; a thin premium on a rich multiple, and the FY26 "
            "profit behind that multiple is still inferred from the EPS rather than confirmed, "
            "which is stated again rather than quietly dropped. <b>&#8377;282.19 Cr of the "
            "&#8377;326.42 Cr machinery package is still not contracted</b>, so most of what the "
            "fresh money is being raised for has not been committed to anything. Re-read on the "
            "day-1 book."
        ),
    )
    foodlink = replace(
        foodlink_e,
        dates="opened 26 Nov · closed 30 Nov · allotted 1 Dec · listed 3 Dec",
    )
    siddhivinayak = replace(
        siddhivinayak_e,
        dates="closed 27 Nov · allotted 30 Nov · listed 2 Dec (NSE SME)",
    )
    balajee = replace(
        balajee_e,
        book="day 2 of 3 — the day-1 book was not read, and none is invented here",
        note=(
            balajee_e.note
            + " <strong>7 December: day 2 of 3, and the SKIP stands.</strong> There is still "
            "no grey market on either board, the minimum application is still &#8377;2.73 lakh, "
            "and a company incorporated in March 2025 is still showing FY24 accounts. <b>No book "
            "figure was read</b>, and none is invented. Apply-as: nothing."
        ),
    )
    return [
        foodlink,
        matangi,
        monomark,
        swara,
        encube,
        integris,
        tmc,
        travelstack,
        balajee,
        gvf,
        mehta,
        milestone,
        mahanadi_e,
        siddhivinayak,
    ]


IPOS_2026_12_07 = _for_dec_07()

LEAD_DEC_07 = (
    "<strong>7 December &mdash; written on Sunday evening, from Friday&rsquo;s cards.</strong> "
    "<b>&#9888; No premium on this page has been re-read since 4-Dec 06:37.</b> The grey market "
    "does not trade over a weekend, so a Sunday read would hand Friday&rsquo;s numbers back with a "
    "fresher timestamp on them &mdash; which would be worse than no read at all, because it would "
    "look like confirmation. <b>Every figure here is stamped Friday and every card says so.</b> "
    "What has changed is the calendar. "
    "<strong>&#9888; Encube closes today at 17:00, and it is the only live decision on the "
    "page.</strong> The rule set on Thursday was <b>under 1x on Monday morning and the call is "
    "dropped</b>. The day-2 book was never read, so the rule cannot be applied from here; on the "
    "last figure in hand &mdash; the <b>day-1 0.77x</b> &mdash; <b>the call is dropped</b>, and it "
    "is revived only by a live read before 17:00 that shows the book over 1x. "
    "<strong>Gujarat Victory Forging opens today</strong> (WATCH &mdash; decide on this "
    "evening&rsquo;s day-1 close, not on a premium that doubled before any book existed). "
    "<strong>Mehta Hitech and Milestone Gears place their anchor books today</strong> and open on "
    "the 8th: WATCH and LEAN SKIP, both unchanged. <strong>Integris is on day 2 of 3</strong>, "
    "SKIP, with <b>no day-1 book read</b> and none invented. <strong>TMC, Travelstack and Shree Balajee are all on day 2 of 3</strong> &mdash; SKIP "
    "on each, unchanged, and <b>no day-1 book was read for any of them</b>. "
    "<strong>Monomark and Swara closed on Friday and both SKIPs stood</strong> &mdash; Swara "
    "undersubscribed at 0.23x, Monomark on a QIB split that was never published. "
    "<strong>Matangi was allotted on Friday and lists about the 8th</strong>; the BUY stands as "
    "made and there is nothing left to decide on it. "
    "<strong>&#9888; The auto-generated board above says no mainboard issue is open or upcoming. "
    "It is wrong, for the second session running, and for the same reason: its source refused the "
    "request during the build. Encube, Integris, TMC, Travelstack, Shree Balajee and Gujarat "
    "Victory Forging are open or opening today.</strong>"
)

FOOTNOTE_DEC_07 = (
    "<strong>Sources and times &mdash; read this before any figure on the page.</strong> "
    "<b>Nothing here was read on 6 or 7 December.</b> Every premium is investorgain&rsquo;s board "
    "stamped <b>4-Dec 05:55&ndash;06:37</b> and ipowatch&rsquo;s table dated <b>4 Dec 2026</b>, both "
    "read at about <b>09:45 IST on Friday</b> and carried forward unchanged. The dates, the "
    "statuses and the calls are this page&rsquo;s own work; the numbers are Friday&rsquo;s. "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Encube 31.05% &rarr; ~+28.5%; Matangi 17.44% &rarr; ~+14.8%; GVF 12.50% "
    "&rarr; ~+9.9%; Mehta 11.67% &rarr; ~+9.1%; Milestone 9.01% &rarr; ~+6.4%; Integris 5.50% "
    "&rarr; ~+2.9%; TMC 5.45% &rarr; ~+2.9%; Travelstack 1.14% &rarr; ~&minus;1.5%. The spread "
    "around the haircut is wider than the haircut itself, so these are centres, not ranges, and "
    "the two at ~+2.9% are inside that spread &mdash; which is the reason both are SKIP. "
    "<strong>What is not here:</strong> no book figure was pulled for Encube day 2, Integris day 1 "
    "or anything that traded on Friday afternoon. <b>Those gaps are stated rather than filled with "
    "the last number that was available</b>, because a stale figure presented as current is the "
    "one error on a page like this that cannot be caught by reading it. "
    "<strong>Odds are judgements</strong>, except the zero-premium rate (&minus;6.6% average, "
    "above issue 29% of the time), which is measured over 295 listings."
)


def _for_dec_07_0930() -> list[IPO]:
    """7 December, 09:30 open-slot pass over the Sunday-evening page. The boards
    WERE re-read this time: investorgain rows stamped 7-Dec 08:35-08:37 and
    ipowatch rows dated 7 Dec, both read at about 09:45 IST, and investorgain's
    subscription JSON-LD for the Friday closes. The number the Encube rule
    needed -- the day-2 close -- is 2.35x, so the drop is reversed. Milestone
    Gears' premium collapsed from Rs 20 to Rs 4. InCred Holdings, Veritas
    Finance, Lalbaba Engineering and Social Worth are new. Derived from the
    _for_dec_07 cards, which stay above."""
    (
        foodlink_e,
        matangi_e,
        monomark_e,
        swara_e,
        encube_e,
        integris_e,
        tmc_e,
        travelstack_e,
        balajee_e,
        gvf_e,
        mehta_e,
        milestone_e,
        mahanadi_e,
        siddhivinayak_e,
    ) = _for_dec_07()
    _read = (
        " <strong>09:30 Monday, re-read:</strong> investorgain row stamped "
        "<b>7-Dec 08:37</b>, ipowatch row dated <b>7 Dec</b>."
    )
    encube = replace(
        encube_e,
        call="BUY revived — day-2 close 2.35x clears the 1x rule; retail, one lot, before 17:00 TODAY",
        tone="pass",
        gmp="₹220 — 33.49% on ₹657, up from ₹204 (investorgain 7-Dec 08:37; ipowatch ₹220, dated 7 Dec)",
        gmp_pct=33.49,
        expected="~+30.9%",
        apply_as="retail, one lot — 22 shares ≈ ₹14,454 at the top; HIS call, before 17:00 today",
        horizon="listing only",
        book="2.35x overall at the day-2 close (4 Dec 17:10): QIB 1.48x · NII 5.68x (sNII 5.86x, bNII 5.59x) · retail 1.42x — a day-2 close, NOT the final; day-3 bidding opens 10:00 and closes 17:00",
        flags=(
            ("day-2 close 2.35x — the 1x rule is met", "pass"),
            ("QIB 1.48x — covered, but not heavily", "warn"),
            ("₹204 → ₹220 over the weekend, both boards agree", "pass"),
            ("~+30.9% after the haircut — highest on the page", "pass"),
            ("100% offer for sale — the company receives nothing", "warn"),
            ("~45.9x FY26 earnings — not cheap", "warn"),
        ),
        note=(
            encube_e.note
            + _read
            + " <strong>&#9888; The Sunday page dropped this call because the day-2 book had "
            "not been read. It has now been read, and it reverses the drop.</strong> "
            "investorgain&rsquo;s subscription page stamps the <b>day-2 close at 4 Dec 17:10: "
            "2.35x overall</b> &mdash; QIB 1.48x, NII 5.68x (sNII 5.86x, bNII 5.59x), retail "
            "1.42x. That is <b>a day-2 close and not the final</b>: day-3 bidding opens at 10:00 "
            "and any figure after that is mid-session. The rule was <b>under 1x on Monday "
            "morning and the call is dropped</b>; at 2.35x it is not under 1x, so the "
            "<b>provisional BUY is revived</b>. The premium firmed over the weekend, "
            "<b>&#8377;204 &rarr; &#8377;220</b> on both boards (33.49%, <b>~+30.9%</b> after "
            "the 2.6-point haircut). <b>Retail, one lot (22 shares &asymp; &#8377;14,454), "
            "listing only.</b> Odds of listing above issue: <b>roughly four in five</b>, a "
            "judgement. <b>It must be applied before 17:00 today, and applying is his call</b> "
            "&mdash; this run places nothing."
        ),
    )
    matangi = replace(
        matangi_e,
        call="BUY as made — lists 8 December; premium slid ₹30 → ₹12 into the listing",
        tone="warn",
        gmp="₹12 — 6.98% on ₹172, down from ₹30 on Friday (investorgain 7-Dec 08:37; ipowatch ₹12, dated 7 Dec)",
        gmp_pct=6.98,
        expected="~+4.4%",
        book="218.26x final (investorgain); the 93.86x intraday figure is superseded",
        note=(
            matangi_e.note
            + _read
            + " <strong>The premium fell &#8377;30 &rarr; &#8377;12 over the weekend</strong> "
            "(6.98%, <b>~+4.4%</b> after the haircut) &mdash; &#8377;38 at its peak, so it has "
            "lost two-thirds into the listing. The application is in and there is nothing to "
            "decide; the <b>BUY as made stands</b>. Odds of listing above issue, revised down: "
            "<b>roughly two in three</b>, a judgement. Listing tomorrow, 8 December."
        ),
    )
    monomark = replace(
        monomark_e,
        book="139.82x FINAL (4 Dec 17:56): QIB 133.27x · NII 270.71x · retail 87.35x",
        gmp="₹18 — 27.69% on ₹65, unchanged (investorgain 7-Dec 08:37; ipowatch ₹18, dated 7 Dec)",
        note=(
            monomark_e.note
            + _read
            + " <strong>The final book is now read: 139.82x, with QIB 133.27x.</strong> The "
            "condition the SKIP waited on &mdash; QIB comfortably subscribed &mdash; was in "
            "fact met by a wide margin; it was simply not published before the book shut. "
            "<b>That is a miss to grade honestly at listing (about 9 December)</b>: the rule "
            "held, but the rule cost the trade. Premium still &#8377;18 (~+25.1%)."
        ),
    )
    swara = replace(
        swara_e,
        book="0.7x final (investorgain 7-Dec board) — undersubscribed",
        note=(
            swara_e.note
            + _read
            + " Final book <b>0.7x</b>, premium &#8377;1 (0.90%). The SKIP stood."
        ),
    )
    integris = replace(
        integris_e,
        gmp="₹14 — 2.96% on ₹473, down from ₹26 (investorgain 7-Dec 08:37; ipowatch ₹14, dated 7 Dec)",
        gmp_pct=2.96,
        expected="~+0.4%",
        book="0.08x at the day-1 close (4 Dec 17:09): NII 0.07x · retail 0.32x — closes 8 Dec",
        note=(
            integris_e.note
            + _read
            + " Day-1 close <b>0.08x</b> (retail 0.32x, NII 0.07x) and the premium nearly "
            "halved, <b>&#8377;26 &rarr; &#8377;14</b> (~+0.4% after the haircut). <b>SKIP, "
            "firmer.</b> Odds of listing above issue: about <b>one in two</b>, a judgement. "
            "Apply-as: nothing."
        ),
    )
    tmc = replace(
        tmc_e,
        gmp="₹32 — 4.98% on ₹642, down from ₹35 (investorgain 7-Dec 08:37; ipowatch ₹32, dated 7 Dec)",
        gmp_pct=4.98,
        expected="~+2.4%",
        book="0.15x at the day-1 close (4 Dec 17:10): NII 0.11x · retail 0.62x — closes 8 Dec",
        note=(
            tmc_e.note
            + _read
            + " Day-1 close <b>0.15x</b> (retail 0.62x). Premium &#8377;32 (~+2.4%), the "
            "seventh print and inside the haircut&rsquo;s error. <b>SKIP.</b> Odds of listing "
            "above issue: about <b>three in five</b>, a judgement. Apply-as: nothing."
        ),
    )
    travelstack = replace(
        travelstack_e,
        gmp="₹2.5 on investorgain (1.43%) · ₹2 on ipowatch (1.14%) on ₹175 (7-Dec 08:37 / 7 Dec)",
        gmp_pct=1.43,
        expected="~−1.2%",
        book="0.15x at the day-1 close — closes 8 Dec",
        note=(
            travelstack_e.note
            + _read
            + " Day-1 close <b>0.15x</b>; premium &#8377;2&ndash;2.5. <b>SKIP.</b> Odds about "
            "<b>three in ten</b>, the measured zero-premium rate."
        ),
    )
    balajee = replace(
        balajee_e,
        book="0.25x at the day-1 close (investorgain board) — closes 8 Dec",
        note=balajee_e.note + _read + " Day-1 <b>0.25x</b>, no premium on either board. SKIP.",
    )
    gvf = replace(
        gvf_e,
        gmp="₹17 — 11.18% on ₹152, down from ₹19 (investorgain 7-Dec 08:37; ipowatch carries no row)",
        gmp_pct=11.18,
        expected="~+8.6%",
        book="opens 10:00 today — no figure exists yet; anything read before 17:00 is mid-session",
        note=(
            gvf_e.note
            + _read
            + " Premium eased <b>&#8377;19 &rarr; &#8377;17</b> (11.18%, <b>~+8.6%</b>). "
            "<b>WATCH stands</b>; the day-1 close this evening decides. Odds of listing above "
            "issue: <b>roughly two in three</b>, a judgement."
        ),
    )
    mehta = replace(
        mehta_e,
        gmp="₹29 — 12.08% on ₹240, up from ₹28 (investorgain 7-Dec 08:37)",
        gmp_pct=12.08,
        expected="~+9.5%",
        note=(
            mehta_e.note
            + _read
            + " Premium <b>&#8377;29</b> (~+9.5%). WATCH; anchor today, opens tomorrow."
        ),
    )
    milestone = replace(
        milestone_e,
        call="SKIP — premium collapsed ₹20 → ₹4 before the book opened; ~−0.8% after the haircut",
        tone="fail",
        gmp="₹4 — 1.80% on ₹222, down from ₹20 (investorgain 7-Dec 08:37; ipowatch no premium)",
        gmp_pct=1.80,
        expected="~−0.8%",
        horizon="none at this premium",
        note=(
            milestone_e.note
            + _read
            + " <strong>The premium fell 80% over the weekend, &#8377;20 &rarr; &#8377;4</strong> "
            "(1.80%, <b>~&minus;0.8%</b> after the haircut), on the anchor day. No story was "
            "found for the fall. LEAN SKIP becomes <b>SKIP</b>. Odds of listing above issue: "
            "about <b>three in ten</b> &mdash; at a near-zero premium the measured rate applies."
        ),
    )
    incred = IPO(
        name="InCred Holdings",
        call="SKIP for now — ₹2.5 premium (~−0.7%) on a ₹1,494 Cr NBFC with half the issue an exit",
        tone="warn",
        dates="anchor 8 Dec · opens 9 Dec · closes 11 Dec · allotment 14 Dec · listing 16 Dec (NSE/BSE)",
        band="₹123 – ₹130, lot 115",
        size="₹1,494.05 Cr",
        split="fresh ₹750 Cr (5.77 Cr shares) · OFS ₹744.05 Cr (5.72 Cr shares — KKR 4 Cr, Moore Strategic 1.26 Cr)",
        gmp="₹2.5 — 1.92% on ₹130 (investorgain 7-Dec 08:37)",
        gmp_pct=1.92,
        expected="~−0.7%",
        apply_as="nothing — retail one lot would be 115 shares ≈ ₹14,950",
        horizon="none at this premium",
        book="not open — opens 9 Dec",
        stats=(
            ("post-issue market cap", "≈ ₹9,474.81 Cr at the top"),
            ("P/E · P/B", "≈ 20.9x FY26 diluted EPS · 1.82x Sep-2026 pre-issue book"),
            ("H1 FY27", "operating revenue ₹1,607.4 Cr, +33.4% YoY"),
            ("use of fresh money", "Tier-I capital for InCred Financial Services"),
            ("unlisted price", "₹146 on 3 Dec (one tracker, IPOGuru) — not official"),
        ),
        flags=(
            ("new on the board", "warn"),
            ("~−0.7% after the haircut", "fail"),
            ("half the issue is KKR and Moore selling", "warn"),
            ("1.82x book for a retail NBFC — not stretched", "pass"),
        ),
        note=(
            "<strong>New this morning.</strong> Retail-focused NBFC. <b>&#8377;1,494.05 Cr at "
            "&#8377;123&ndash;130</b>, lot 115, 9&ndash;11 December. &#8377;750 Cr fresh (Tier-I "
            "capital for the lending subsidiary), &#8377;744.05 Cr OFS by KKR and Moore Strategic. "
            "About 20.9x FY26 and 1.82x book. The premium is <b>&#8377;2.5</b> (1.92%, "
            "<b>~&minus;0.7%</b> after the haircut) on one board. <b>SKIP for now</b>; re-read on "
            "the day-1 book. Odds of listing above issue: about <b>three in ten</b>, the measured "
            "zero-premium rate. Details from Upstox, BusinessToday, BW Disrupt and Chittorgarh, "
            "4&ndash;7 Dec."
        ),
    )
    veritas = IPO(
        name="Veritas Finance",
        call="SKIP for now — ₹5 premium (~−1.2%); decide on the book",
        tone="warn",
        dates="opens 9 Dec · closes 11 Dec · listing about 16 Dec (NSE/BSE)",
        band="₹333 – ₹351, lot 42",
        size="₹1,183.57 Cr",
        split="fresh ₹900 Cr (2.56 Cr shares) · OFS ₹283.57 Cr (80.79 lakh shares — Lok Capital, BII, Growth Catalyst, Vidya Arulmany)",
        gmp="₹5 — 1.42% on ₹351 (investorgain 7-Dec 08:37)",
        gmp_pct=1.42,
        expected="~−1.2%",
        apply_as="nothing — retail one lot would be 42 shares ≈ ₹14,742",
        horizon="none at this premium",
        book="not open — opens 9 Dec",
        stats=(
            ("market cap at the top", "≈ ₹4,608.08 Cr"),
            ("business", "Chennai non-deposit NBFC, small-business loans"),
            ("use of fresh money", "capital base for onward lending"),
            ("vs the DRHP", "cut from ₹2,800 Cr (₹2,200 Cr OFS) to ₹1,183.57 Cr"),
        ),
        flags=(
            ("new on the board", "warn"),
            ("~−1.2% after the haircut", "fail"),
            ("76% fresh money", "pass"),
            ("issue cut by more than half since the DRHP", "warn"),
        ),
        note=(
            "<strong>New this morning.</strong> Chennai NBFC. <b>&#8377;1,183.57 Cr at "
            "&#8377;333&ndash;351</b>, lot 42, 9&ndash;11 December; &#8377;900 Cr fresh, "
            "&#8377;283.57 Cr OFS. The issue was cut from &#8377;2,800 Cr in the DRHP. Premium "
            "<b>&#8377;5</b> (1.42%, <b>~&minus;1.2%</b>). No financials were confirmed this "
            "morning, so none is quoted. <b>SKIP for now.</b> Odds about <b>three in ten</b>, "
            "the measured zero-premium rate. Details from Upstox, Chittorgarh and multibagg."
        ),
    )
    lalbaba = IPO(
        name="Lalbaba Engineering",
        call="NO CALL — band not published",
        tone="warn",
        dates="10 – 14 Dec (ipowatch); band TBA",
        band="not published",
        size="not published",
        split="not published",
        gmp="none on either board (7 Dec)",
        gmp_pct=0.0,
        expected="—",
        apply_as="nothing",
        horizon="—",
        book="not open",
        note="<strong>New on the board this morning</strong> with dates only. Nothing to judge until a band and a premium exist.",
    )
    socialworth = IPO(
        name="Social Worth Technologies",
        call="NO CALL — band not published",
        tone="warn",
        dates="10 – 14 Dec (ipowatch); band TBA",
        band="not published",
        size="not published",
        split="not published",
        gmp="none on either board (7 Dec)",
        gmp_pct=0.0,
        expected="—",
        apply_as="nothing",
        horizon="—",
        book="not open",
        note="<strong>New on the board this morning</strong> with dates only. Nothing to judge until a band and a premium exist.",
    )
    return [
        encube,
        matangi,
        gvf,
        mehta,
        milestone,
        incred,
        veritas,
        lalbaba,
        socialworth,
        integris,
        tmc,
        travelstack,
        balajee,
        monomark,
        swara,
        foodlink_e,
        mahanadi_e,
        siddhivinayak_e,
    ]


IPOS_2026_12_07_0930 = _for_dec_07_0930()

LEAD_DEC_07_0930 = (
    "<strong>7 December, 09:30 open-slot pass</strong> &mdash; the boards <b>were</b> re-read: "
    "investorgain rows <b>7-Dec 08:35&ndash;08:37</b>, ipowatch rows dated <b>7 December</b>, both "
    "read at about <b>09:45 IST</b>. <strong>&#9888; Encube: the Sunday page&rsquo;s DROP is "
    "reversed.</strong> The day-2 close it lacked is <b>2.35x</b> (4 Dec 17:10; QIB 1.48x, NII "
    "5.68x, retail 1.42x), so the 1x rule is met and the <b>BUY is revived</b>: retail, one lot "
    "(22 shares &asymp; &#8377;14,454), listing only, premium &#8377;204 &rarr; &#8377;220 "
    "(~+30.9%). <b>Bidding closes 17:00 today, and applying is his call.</b> "
    "<strong>Matangi lists tomorrow on a premium that fell &#8377;30 &rarr; &#8377;12</strong> "
    "(~+4.4%); BUY as made, nothing to decide. "
    "<strong>Milestone Gears collapsed &#8377;20 &rarr; &#8377;4</strong> (~&minus;0.8%): LEAN SKIP "
    "becomes SKIP. <strong>Integris day-1 0.08x</strong>, premium &#8377;26 &rarr; &#8377;14 "
    "(~+0.4%): SKIP. TMC 0.15x (~+2.4%), Travelstack 0.15x, Balajee 0.25x: all SKIP, closing "
    "tomorrow. <strong>Gujarat Victory Forging opens today</strong> at &#8377;17 (~+8.6%): WATCH. "
    "Mehta Hitech &#8377;29 (~+9.5%): WATCH. <strong>New: InCred Holdings</strong> "
    "(&#8377;123&ndash;130, &#8377;1,494 Cr, 9&ndash;11 Dec, ~&minus;0.7%) and <strong>Veritas "
    "Finance</strong> (&#8377;333&ndash;351, &#8377;1,184 Cr, 9&ndash;11 Dec, ~&minus;1.2%): both "
    "SKIP for now. Lalbaba Engineering and Social Worth (10&ndash;14 Dec) have no band yet. "
    "<strong>Monomark&rsquo;s final book was 139.82x with QIB 133.27x</strong> &mdash; the condition "
    "its SKIP waited on was met; the split was just published too late. That gets graded at "
    "listing. <strong>&#9888; The auto-generated board above says no mainboard issue is open or "
    "upcoming. It is wrong for the third session running.</strong>"
)

FOOTNOTE_DEC_07_0930 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped <b>7-Dec "
    "08:35&ndash;08:37</b>; ipowatch GMP table, rows dated <b>7 Dec 2026</b>, no clock; both read at "
    "about <b>09:45 IST</b>. Subscription figures are investorgain&rsquo;s /subscription/ JSON-LD: "
    "Encube day-2 close <b>4 Dec 17:10</b>, Integris day-1 close 4 Dec 17:09, TMC day-1 close 4 Dec "
    "17:10, Monomark final 4 Dec 17:56. InCred and Veritas details from Upstox, BusinessToday, BW "
    "Disrupt, Chittorgarh and multibagg (4&ndash;7 Dec). "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Encube 33.49% &rarr; ~+30.9%; Monomark 27.69% &rarr; ~+25.1%; Mehta 12.08% "
    "&rarr; ~+9.5%; GVF 11.18% &rarr; ~+8.6%; Matangi 6.98% &rarr; ~+4.4%; TMC 4.98% &rarr; ~+2.4%; "
    "Integris 2.96% &rarr; ~+0.4%; InCred 1.92% &rarr; ~&minus;0.7%; Milestone 1.80% &rarr; "
    "~&minus;0.8%; Travelstack 1.43% &rarr; ~&minus;1.2%; Veritas 1.42% &rarr; ~&minus;1.2%. The "
    "spread around the haircut is wider than the haircut itself, so these are centres, not ranges. "
    "<strong>What is final and what is not:</strong> Monomark 139.82x, Matangi 218.26x and Swara "
    "0.7x are final. Encube&rsquo;s 2.35x is a <b>day-2 close, not the final</b>; Integris, TMC, "
    "Travelstack and Balajee figures are <b>day-1 closes</b>. Bidding resumes at 10:00, so <b>any "
    "figure read after 10:00 today is mid-session</b>, and none is quoted here. "
    "<strong>Odds are judgements</strong>, except the zero-premium rate (&minus;6.6% average, above "
    "issue 29% of the time), which is measured."
)


def _for_dec_08():
    """8 December, written on Monday 7 December's close.

    The first page in four sessions built on numbers read the same day. The
    whole of the 7 December page was Friday's grey market carried forward,
    because the grey market does not trade over a weekend. Monday it does: the
    investorgain board was read at **7-Dec 16:02** and the live subscription
    board at **7-Dec 16:40**, and both are stamped on every card below.

    The premiums moved, and mostly downward, which is the reason the stale page
    had to be replaced rather than re-dated.
    """
    (
        foodlink,
        matangi_p,
        monomark,
        swara,
        encube_p,
        integris_p,
        tmc_p,
        travelstack_p,
        balajee_p,
        gvf_p,
        mehta_p,
        milestone_p,
        mahanadi,
        siddhivinayak,
    ) = _for_dec_07()

    _read = (
        " <b>Read 7 Dec: premium 16:02, book 16:40.</b>"
    )

    # ---- Encube: closed on the 7th at 85.86x. The call was dropped at 0.77x.
    encube = replace(
        encube_p,
        call="CLOSED 7 December at 85.86x — the DROP was wrong, and it was wrong because a number was never read",
        tone="fail",
        book="final 85.86x — QIB 237.95x · NII 66.10x · retail 8.13x",
        gmp="₹233 (7-Dec 16:02)",
        gmp_pct=35.46,
        expected="~+32.9%",
        horizon="nothing to do — the book is shut and no application was made",
        flags=(
            ("final book 85.86x — the issue was covered 85 times over", "pass"),
            ("QIB 237.95x — institutions took it", "pass"),
            ("⚠ dropped on a day-1 0.77x that was never refreshed", "fail"),
            ("⚠ the day-2 book was never read — that is the whole error", "fail"),
            ("premium ₹233 = 35.46% → ~+32.9% after the haircut", "pass"),
            ("100% offer for sale — the company receives nothing", "warn"),
        ),
        note=(
            "<strong>&#9888; This is the page's own error and it is written here in full "
            "rather than quietly dropped.</strong> The rule set on Thursday was <b>under 1x on "
            "Monday morning and the call is dropped</b>. On Monday the only figure in hand was "
            "the <b>day-1 0.77x</b>, so the call was dropped. The book then closed on 7 December "
            "at <b>85.86x</b> &mdash; QIB <b>237.95x</b>, NII <b>66.10x</b>, retail <b>8.13x</b> "
            "&mdash; with a premium of <b>&#8377;233 (35.46%, ~+32.9% after the haircut)</b>, the "
            "largest on this board by a factor of three. "
            "<strong>The rule was not wrong. The input was missing.</strong> A day-1 book on a "
            "three-day issue is close to meaningless &mdash; retail and institutions both arrive "
            "on the last day, and 0.77x on day 1 is an ordinary day-1 reading, not a failure to "
            "fill. Treating it as the deciding figure because it was the only figure available "
            "is the mistake, and it is a different mistake from applying the rule badly: "
            "<b>the page let a missing read make the decision</b>. "
            "<strong>What changes:</strong> on a multi-day book-built issue the decision is taken "
            "on the <b>last-day book</b>, and if that figure has not been read then the honest "
            "output is <b>&quot;not decided, figure missing&quot;</b> &mdash; never a drop "
            "dressed up as a judgement. Nothing was applied for, so this costs nothing but the "
            "record; the record is the point." + _read
        ),
    )

    # ---- Integris: closes 8 December. QIB effectively absent on the penultimate day.
    integris = replace(
        integris_p,
        call="SKIP — closes today; ~+2.1% before the haircut is below zero after it, and QIB is at 0.01x with one day left",
        tone="fail",
        dates="opened 4 Dec · closes 8 Dec · allotment 9 Dec · listing 11 Dec",
        book="0.22x at 7-Dec 16:40 — QIB 0.01x · NII 0.29x · retail 0.77x",
        gmp="₹10 (7-Dec 16:02)",
        gmp_pct=2.11,
        expected="~−0.5%",
        horizon="none — there is no expected listing gain to hold or sell",
        apply_as="nothing",
        flags=(
            ("⚠ QIB 0.01x on the penultimate day — institutions have not shown up", "fail"),
            ("premium ₹10 = 2.11% → ~−0.5% after the haircut", "fail"),
            ("⚠ normalised P/E ~46.9x against a 17.50x headline", "fail"),
            ("FY26 PAT ₹291.65 Cr includes a ₹239.62 Cr deemed-disposal gain", "fail"),
            ("RoNW 7.47% against peers at 10.57–12.00%", "warn"),
            ("OFS is ~46% of the issue — the company gets none of it", "warn"),
            ("traded goods are 83.5% of FY26 revenue", "warn"),
            ("debt down ₹1,729 Cr → ₹832 Cr; D/E 0.36x", "pass"),
        ),
        note=(
            "<strong>SKIP, and the last day's book is the reason it is now a firm SKIP rather "
            "than a lean one.</strong> At <b>7-Dec 16:40 the issue was 0.22x</b> with <b>QIB at "
            "0.01x</b> &mdash; on the second of three days, the institutional book is empty. "
            "<strong>The valuation is the case against it.</strong> The headline P/E of "
            "<b>17.50x</b> is computed on an FY26 PAT of <b>&#8377;291.65 Cr</b> that contains a "
            "<b>&#8377;239.62 Cr deemed-disposal gain</b> &mdash; a non-cash accounting entry "
            "booked when the Lifeline businesses moved from associates to subsidiaries. Strip it "
            "and adjusted PAT is <b>&#8377;122.15 Cr</b>, which puts the real multiple at "
            "<b>~46.9x</b> against an RHP peer average of <b>43.81x</b>. The business is growing "
            "&mdash; revenue &#8377;1,553 Cr &rarr; &#8377;1,902 Cr &rarr; &#8377;2,579 Cr &mdash; "
            "but <b>83.5% of FY26 revenue is traded goods</b>, which is distribution margin, not "
            "manufacturing margin, and <b>RoNW is 7.47% against peers at 10.57&ndash;12.00%</b>. "
            "<b>&#8377;509.85 Cr &mdash; about 85% of the fresh issue &mdash; repays borrowings</b>, "
            "and a further <b>~46% of the whole issue is Evercure selling down</b>. "
            "<strong>Allotment arithmetic, for completeness:</strong> retail is ~35% of "
            "&#8377;1,112.60 Cr = <b>~&#8377;389 Cr</b>, which at a &#8377;14,663 lot is about "
            "<b>265,600 lots</b>. At the 0.77x retail reading there are fewer applications than "
            "lots, so allotment would be near-certain &mdash; <b>which is exactly the wrong "
            "reason to apply.</b>" + _read
        ),
    )

    # ---- TMC: closes 8 December.
    tmc = replace(
        tmc_p,
        call="SKIP — closes today; ~+1.9% is inside the haircut's own error and QIB is at 0.00x",
        tone="fail",
        dates="opened 4 Dec · closes 8 Dec · allotment 9 Dec · listing 11 Dec",
        book="0.54x at 7-Dec 16:40 — QIB 0.00x · NII 0.67x · retail 1.90x",
        gmp="₹29 (7-Dec 16:02)",
        gmp_pct=4.52,
        expected="~+1.9%",
        horizon="none at this premium",
        apply_as="nothing",
        flags=(
            ("⚠ QIB 0.00x with one day left — not a single institutional bid", "fail"),
            ("premium ₹29 = 4.52% → ~+1.9% after the haircut — inside the error", "fail"),
            ("45.7x FY26 earnings against a 40.21x peer average", "warn"),
            ("order book ₹1,063.77 Cr, 87.87% railway-linked", "warn"),
            ("negative operating cash flow in FY26 and Q1FY27", "fail"),
            ("working capital days 24 → 136", "fail"),
            ("EBITDA margin 9% → 32%; revenue +53.57% in FY26", "pass"),
            ("entirely fresh issue — no promoter selling", "pass"),
        ),
        note=(
            "<strong>SKIP, unchanged, and now with the book to say it with.</strong> At "
            "<b>7-Dec 16:40 the issue was 0.54x with QIB at 0.00x</b> &mdash; on the penultimate "
            "day of a &#8377;550 Cr mainboard issue, <b>not one institutional bid has been "
            "entered</b>. Retail at 1.90x is carrying the book alone. "
            "<strong>The business reads better than the book does</strong>, which is why this is "
            "a SKIP and not an AVOID: revenue grew <b>53.57%</b> in FY26 to "
            "&#8377;417.24 Cr, PAT &#8377;95.71 Cr, EBITDA margin from <b>9% to 32%</b>, average "
            "transformer size 3.78 &rarr; 4.46 &rarr; <b>7.54 MVA</b>, and the order book is "
            "<b>&#8377;1,063.77 Cr &mdash; about 2.55x FY26 revenue</b>. The issue is "
            "<b>entirely fresh</b>; nobody is selling. "
            "<strong>Against it:</strong> <b>87.87% of that order book is railway-linked</b> and "
            "the top ten customers are 74.65% of revenue; working capital days went from "
            "<b>24 to 136</b>; <b>operating cash flow was negative in FY26 and again in "
            "Q1FY27</b>; and the Q1FY27 headline loss, though a one-off &#8377;40.54 Cr non-cash "
            "CCPS charge, sits on a 5.8x capacity expansion still to be executed. At "
            "<b>45.7x FY26 earnings against a 40.21x peer average</b> the growth is already in "
            "the price. <b>Brokerage &quot;subscribe&quot; is not a signal</b>, and Sushil "
            "Finance in any case reads NEUTRAL. "
            "<strong>Arithmetic:</strong> retail ~35% of &#8377;550 Cr = <b>~&#8377;192.5 Cr</b>, "
            "about <b>130,400 lots</b> at &#8377;14,766. Retail at 1.90x implies odds near "
            "<b>one in two</b> &mdash; good odds on a trade with no expected gain is still no "
            "trade." + _read
        ),
    )

    # ---- Travelstack: closes 8 December, zero premium.
    travelstack = replace(
        travelstack_p,
        call="AVOID — closes today with no premium at all, on a profit that is a tax credit",
        tone="fail",
        dates="opened 4 Dec · closes 8 Dec · allotment 9 Dec · listing 11 Dec",
        book="0.26x at 7-Dec 16:40 — QIB 0.39x · NII 0.02x · retail 0.24x",
        gmp="nil (7-Dec 16:02)",
        gmp_pct=0.0,
        expected="~−6.6%",
        horizon="none",
        apply_as="nothing",
        flags=(
            ("premium nil — the measured zero-premium outcome is −6.6%", "fail"),
            ("⚠ FY26 PAT ₹43.16 Cr on PBT of ₹5.61 Cr — a ₹37.54 Cr deferred tax credit", "fail"),
            ("⚠ operating cash flow negative in FY24, FY25, FY26 and Q1FY27", "fail"),
            ("~63.8x reported FY26 PAT; ~129.6x the company's own adjusted PAT", "fail"),
            ("~70% of the issue is offer for sale", "fail"),
            ("retail 0.24x on the penultimate day", "fail"),
            ("the RHP names no comparable listed peer, in India or anywhere", "warn"),
            ("revenue ₹547.77 Cr → ₹716.35 Cr → ₹968.12 Cr; 528 corporate clients", "pass"),
        ),
        note=(
            "<strong>Downgraded from SKIP to AVOID, and the downgrade is on the accounts, not "
            "the premium.</strong> The premium being nil only removes the one reason anyone was "
            "still looking. "
            "<strong>FY26 PAT of &#8377;43.16 Cr is not operating profit.</strong> Profit "
            "<em>before</em> tax was <b>&#8377;5.61 Cr</b>; the rest is a <b>&#8377;37.54 Cr "
            "one-time deferred tax credit</b>. On the reported figure the issue is "
            "<b>~63.8x</b>; on the company's own adjusted PAT it is <b>~129.6x</b>; on FY26 "
            "pre-tax profit it is <b>~491x</b>; on annualised Q1FY27, <b>~233x</b>. "
            "<b>Operating cash flow was negative in FY24, FY25, FY26 and Q1FY27</b> &mdash; every "
            "period disclosed. And the headline revenue is a <b>gross</b> figure under a "
            "principal model: the net take was <b>&#8377;177.5 Cr</b>, about 17% of bookings. "
            "<strong>The business is real</strong> &mdash; TravelPlus bookings doubled from "
            "&#8377;396.5 Cr to &#8377;806.8 Cr, clients spending over &#8377;1 Cr a year went "
            "from 51 to 143, retention runs 141&ndash;201% &mdash; but <b>~70% of the issue is "
            "existing holders selling</b>, the RHP names <b>no comparable listed peer anywhere "
            "in the world</b>, and at <b>7-Dec 16:40 the book was 0.26x with retail at "
            "0.24x</b> on the second of three days. "
            "<strong>Odds, and why they do not help:</strong> retail is only 10% of this issue "
            "(&#8377;66.3 Cr, about <b>44,500 lots</b> at &#8377;14,875) but at 0.24x there are "
            "far fewer applicants than lots, so <b>everyone who applies is allotted</b> &mdash; "
            "into a zero-premium listing whose measured average is <b>&minus;6.6%</b>." + _read
        ),
    )

    # ---- Gujarat Victory Forging: day 2 of 3.
    gvf = replace(
        gvf_p,
        call="APPLY, conditionally — the cheapest issue on the board at ~20.6x, but only if the retail book clears 1x before bidding shuts on the 9th",
        tone="warn",
        dates="opened 7 Dec · closes 9 Dec · allotment 10 Dec · listing 14 Dec",
        book="0.66x at 7-Dec 16:40 — QIB 0.72x · NII 0.99x · retail 0.48x",
        gmp="₹13 (7-Dec 16:02)",
        gmp_pct=8.55,
        expected="~+6.0%",
        apply_as="retail, one lot — 98 shares ≈ ₹14,896; nothing larger",
        horizon="listing-day sell",
        flags=(
            ("~20.6x FY26 diluted EPS — the cheapest multiple on this board", "pass"),
            ("FY26 PAT ₹49.92 Cr, +145%; revenue ₹834.10 Cr, +36%", "pass"),
            ("PAT CAGR 122%, EBITDA CAGR 89.9% over FY24–FY26", "pass"),
            ("QIB 0.72x on day 1 — institutions are at least present", "pass"),
            ("premium ₹13 = 8.55% → ~+6.0% after the haircut", "pass"),
            ("⚠ premium has eased ₹19 → ₹15 → ₹13 in four days", "warn"),
            ("⚠ 65% of the issue is the promoter selling down", "fail"),
            ("⚠ retail only 0.48x after day 1", "warn"),
        ),
        note=(
            "<strong>The one issue on this board where the arithmetic argues for applying.</strong> "
            "FY26 PAT <b>&#8377;49.92 Cr, up 145%</b>, on revenue <b>&#8377;834.10 Cr, up 36%</b>, "
            "priced at <b>~20.6x FY26 diluted EPS of &#8377;7.39</b> (22.6x on post-issue "
            "capital). Every other mainboard name on this page is at 42x or more. Three-year "
            "CAGRs: revenue <b>26.4%</b>, EBITDA <b>89.9%</b>, PAT <b>122%</b>, with operating "
            "margins above its one listed peer. Anchors took <b>&#8377;84.36 Cr</b>, and at "
            "<b>7-Dec 16:40 QIB was 0.72x and NII 0.99x on day 1</b> &mdash; a genuinely "
            "different shape from the three issues closing today, where QIB is at 0.00x and "
            "0.01x. "
            "<strong>The condition, and it is a real one:</strong> <b>retail is only 0.48x</b>, "
            "and the premium has eased every day it has been read &mdash; &#8377;19 on 4 Dec, "
            "&#8377;15, now <b>&#8377;13 (8.55%, ~+6.0% after the haircut)</b>. A premium that "
            "falls while the book fills is the market repricing enthusiasm, so the decision is "
            "taken on <b>the book, on the 9th, not on the premium</b>. <b>If the issue is not "
            "through 1x overall by the close of the 9th, do not apply</b> &mdash; and this time "
            "the figure gets read, which is the whole lesson of the Encube card above. "
            "<strong>Against it, unchanged:</strong> <b>&#8377;182.40 Cr of the &#8377;281.20 Cr "
            "&mdash; 65% &mdash; is the promoter selling down</b>, and only &#8377;98.80 Cr "
            "reaches the company. "
            "<strong>Arithmetic:</strong> retail ~35% of &#8377;281.20 Cr = <b>~&#8377;98.4 Cr</b>, "
            "about <b>66,100 lots</b> at &#8377;14,896. At the day-1 0.48x reading every "
            "applicant is allotted; even at a final 3x, odds are about <b>one in three</b> for a "
            "single lot. <b>One lot, listing-day sell, nothing larger</b> &mdash; a +6% "
            "expectation does not earn an sHNI application." + _read
        ),
    )

    # ---- Mehta Hitech: opens 8 December. The only real premium among the openers.
    mehta = replace(
        mehta_p,
        call="APPLY — opens today; the only issue on the board with a premium that survives the haircut with room to spare",
        tone="pass",
        dates="opens 8 Dec · closes 10 Dec · allotment 11 Dec · listing 15 Dec",
        book="opens today — the first real figure is this evening's day-1 close",
        gmp="₹28.5 (7-Dec 16:02)",
        gmp_pct=11.88,
        expected="~+9.3%",
        apply_as="retail, one lot — 60 shares ≈ ₹14,400",
        horizon="listing-day sell; no case for holding this one",
        flags=(
            ("premium ₹28.5 = 11.88% → ~+9.3% after the haircut — the best on the board", "pass"),
            ("premium rising: ₹24 (2 Dec) → ₹26 (7 Dec morning) → ₹28.5 (7 Dec 16:02)", "pass"),
            ("100% fresh issue — no OFS, the company receives all ₹153.50 Cr", "pass"),
            ("RoNW ~17.4%", "pass"),
            ("⚠ FY26 profit FELL — this is priced at 35–48x a down year", "fail"),
            ("⚠ promoter group drops 95.16% → 69.85%", "warn"),
            ("⚠ small issue, Beeline Capital as lead manager", "warn"),
            ("P/E disputed: ~48.2x on one base, ~34.7x on FY26 EPS ₹6.91", "warn"),
        ),
        note=(
            "<strong>The one APPLY among today's openers, and it is an apply on the premium, "
            "not on the business.</strong> That distinction is the whole card. "
            "<strong>The premium is the case.</strong> <b>&#8377;28.5 = 11.88%, ~+9.3% after the "
            "2.6-point haircut</b> &mdash; comfortably the widest margin on the board, and the "
            "only one on this page where the expected gain is larger than the spread around the "
            "haircut. It has also been <b>rising while every other premium on the board fell</b>: "
            "&#8377;24 on 2 Dec, &#8377;26 on the morning of the 7th, &#8377;28.5 at 16:02. A "
            "premium moving the opposite way to its board is the one grey-market reading worth "
            "paying attention to. "
            "<strong>The structure is clean.</strong> <b>100% fresh &mdash; &#8377;153.50 Cr, no "
            "offer for sale</b>, so every rupee reaches the company; RoNW ~17.4%; "
            "&#8377;14,400 is the smallest minimum application on the page. "
            "<strong>Against it, and this is why the horizon is listing-day and nothing "
            "longer:</strong> <b>FY26 profit fell</b>, and the issue is priced at somewhere "
            "between <b>34.7x and 48.2x</b> that lower figure depending on which base is used "
            "&mdash; the consolidated and restated figures disagree and <b>the page does not "
            "pretend to have resolved it</b>. The promoter group goes from <b>95.16% to "
            "69.85%</b>, a new factory is a use of funds rather than a completed asset, and the "
            "lead manager is <b>Beeline Capital</b>, a small-issue house. "
            "<strong>Arithmetic:</strong> retail ~35% of &#8377;153.50 Cr = <b>~&#8377;53.7 Cr</b>, "
            "about <b>37,300 lots</b> at &#8377;14,400. On a &#8377;153 Cr issue with a visible "
            "premium, retail at 15&ndash;25x is the usual shape, which puts single-lot odds at "
            "roughly <b>one in four to one in six</b>. <b>One lot, retail, sell on listing.</b> "
            "The expected gain is ~&#8377;1,340 on an application of &#8377;14,400, at perhaps "
            "one chance in five of being allotted at all &mdash; which is what an IPO application "
            "actually is, and is the reason it is one lot and not an sHNI ticket." + _read
        ),
    )

    # ---- Milestone Gears: opens 8 December, premium collapsed.
    milestone = replace(
        milestone_p,
        call="SKIP — opens today, and the premium has collapsed from 9.01% to 2.03% in two sessions, which is below zero after the haircut",
        tone="fail",
        dates="opens 8 Dec · closes 10 Dec · allotment 11 Dec · listing 15 Dec",
        book="opens today — anchors were placed 7 December",
        gmp="₹4.5 (7-Dec 16:02)",
        gmp_pct=2.03,
        expected="~−0.6%",
        apply_as="nothing",
        horizon="none",
        flags=(
            ("⚠ premium collapsed ₹20 → ₹10 → ₹4.5 — 9.01% to 2.03% in two sessions", "fail"),
            ("~&minus;0.6% after the haircut — no expected listing gain", "fail"),
            ("⚠ 59.68x pre-issue / 42.13x post-issue earnings at the upper band", "fail"),
            ("⚠ ₹282.19 Cr of a ₹326.42 Cr machinery package is still uncontracted", "fail"),
            ("completion target is June 2028 on equipment not yet ordered", "fail"),
            ("₹175 Cr of the ₹975 Cr is OFS; promoter selling up to ₹70.9 Cr", "warn"),
            ("peers span 48.34x to 198.16x — the comparison proves nothing", "warn"),
            ("fresh ₹800 Cr for debt repayment and capacity", "pass"),
        ),
        note=(
            "<strong>SKIP, upgraded in conviction from Friday's LEAN SKIP, because the premium "
            "has collapsed.</strong> It read &#8377;20 on 4 December (9.01%), &#8377;10 on "
            "Sunday's carried-forward figures, and <b>&#8377;4.5 &mdash; 2.03% &mdash; at 7-Dec "
            "16:02</b>, which is <b>~&minus;0.6% after the haircut</b>. The issue opens today "
            "with no expected listing gain at all. "
            "<strong>And the use of funds has not improved.</strong> Of a "
            "&#8377;326.42 Cr project, <b>&#8377;282.19 Cr of machinery is still not "
            "contracted</b> against a <b>June 2028</b> completion target &mdash; 86% of the "
            "expansion the fresh money is being raised for has not been ordered from anyone. At "
            "the upper band this is <b>59.68x pre-issue and 42.13x post-issue earnings</b>. The "
            "RHP's own peer set runs from <b>Shanthi Gears at 48.34x to Ramkrishna Forgings at "
            "198.16x</b>, a spread so wide it establishes nothing. "
            "<b>&#8377;175 Cr of the &#8377;975 Cr is offer for sale</b>, with the promoter "
            "selling up to &#8377;70.9 Cr. "
            "<strong>Arithmetic, for the record:</strong> retail ~35% of &#8377;975 Cr = "
            "<b>~&#8377;341 Cr</b>, about <b>229,400 lots</b> at &#8377;14,874 &mdash; allotment "
            "would be easy, into a listing with no expected gain. <b>Apply-as: nothing.</b>" + _read
        ),
    )

    # ---- InCred: opens 9 December. Best business, thinnest premium.
    incred = replace(
        milestone_p,
        name="InCred Holdings",
        call="WATCH — opens 9 December; the best business on this board and the thinnest premium on it, which is the whole problem",
        tone="warn",
        dates="opens 9 Dec · closes 11 Dec · allotment 14 Dec · listing 16 Dec",
        band="₹123–130 · lot 115 ≈ ₹14,950",
        size="₹1,494.05 Cr",
        split="fresh ₹750 Cr + OFS ₹744.05 Cr (49.8% OFS)",
        book="not open — bidding 9–11 December",
        gmp="₹2.5 (7-Dec 16:02)",
        gmp_pct=1.92,
        expected="~−0.7%",
        apply_as="nothing yet — the day-2 book decides, and it will be read",
        horizon="if it is taken at all, this is the one name on the board with a hold case",
        stats=(
            ("AUM", "₹18,099 Cr at Sep-26, from ₹15,881 Cr at Mar-26 — 32.55% CAGR FY24–FY26"),
            ("FY26", "revenue ₹2,549.93 Cr · PAT ₹415.73 Cr · net worth ₹4,348.98 Cr"),
            ("H1FY27", "revenue ₹1,607.45 Cr · PAT ₹320.50 Cr, up 65% · ROE 14.2% annualised"),
            ("asset quality", "gross Stage 3 1.93% · net Stage 3 0.64% · CRAR 24% · CRISIL AA−"),
            ("reach", "178 branches in 169 cities · 622,150 active customers"),
            ("grey market", "₹2.5 = 1.92% → ~−0.7% after the haircut (7-Dec 16:02)"),
        ),
        flags=(
            ("AUM ₹18,099 Cr, +31% YoY; NIM ~10%", "pass"),
            ("net Stage 3 just 0.64%, CRAR 24%, CRISIL AA−", "pass"),
            ("second fastest-growing diversified NBFC by PAT and AUM CAGR — CRISIL", "pass"),
            ("⚠ the 14.77x headline is annualised H1FY27 — on FY26 PAT it is ~22.8x", "fail"),
            ("⚠ margin compression: PAT/revenue 24.3% → 19.9% → 16.3%", "warn"),
            ("premium ₹2.5 = 1.92% → ~&minus;0.7% after the haircut", "fail"),
            ("RoNW 10.20% against Bajaj Finance at 18.05%", "warn"),
            ("49.8% of the issue is offer for sale", "warn"),
        ),
        note=(
            "<strong>The best business on this board, and it is the one the grey market wants "
            "least.</strong> AUM <b>&#8377;18,099 Cr</b> at September, up 31% year on year, "
            "growing at a <b>32.55% CAGR</b> since FY24; <b>NIM around 10%</b>; <b>net Stage 3 "
            "of 0.64%</b> and <b>CRAR 24%</b> on a <b>CRISIL AA&minus;</b> rating; 178 branches, "
            "622,150 customers. CRISIL ranks it the <b>second fastest-growing diversified "
            "NBFC</b> by PAT and AUM CAGR over FY24&ndash;FY26. H1FY27 PAT was up <b>65%</b> at "
            "a <b>14.2% annualised ROE</b>. "
            "<strong>&#9888; The quoted P/E needs correcting before anyone uses it.</strong> The "
            "<b>14.77x</b> figure doing the rounds is computed on <b>annualised H1FY27</b> "
            "earnings. On <b>FY26 PAT of &#8377;415.73 Cr</b> against a post-issue market "
            "capitalisation of <b>~&#8377;9,474 Cr</b>, the multiple is <b>~22.8x</b>. Still not "
            "expensive for this asset quality &mdash; but it is not 14.77x, and a page that "
            "repeated 14.77x without saying what it was annualised from would be passing on "
            "someone else's arithmetic. "
            "<strong>Against it:</strong> <b>margin is compressing</b> &mdash; PAT as a share of "
            "revenue went <b>24.3% &rarr; 19.9% &rarr; 16.3%</b> across FY24&ndash;FY26 (back to "
            "19.9% in H1FY27), and ROA on AUM slid <b>4.09% &rarr; 3.45% &rarr; 2.92%</b>. "
            "<b>RoNW is 10.20% against Bajaj Finance at 18.05%</b>, and <b>49.8% of the issue is "
            "existing holders selling</b>. The premium is <b>&#8377;2.5 &mdash; 1.92%, "
            "~&minus;0.7% after the haircut</b>. "
            "<strong>So: WATCH.</strong> A thin premium on a good business is a different animal "
            "from a thin premium on a bad one &mdash; it is the only name on this board where "
            "being allotted and <em>holding</em> is a coherent plan rather than a consolation. "
            "<b>The decision is taken on the day-2 book, on the 10th, and that figure will be "
            "read.</b> "
            "<strong>Arithmetic:</strong> retail is 35% of &#8377;1,494.05 Cr = "
            "<b>~&#8377;523 Cr</b>, about <b>349,800 lots</b> at &#8377;14,950 &mdash; the "
            "largest retail pool on the page by some distance, so allotment will not be the "
            "constraint. The decision is whether to want it." + _read
        ),
    )

    matangi = replace(
        matangi_p,
        call="LISTS TODAY — allotted 4 Dec; the BUY stands as made and there is nothing left to decide",
        gmp="₹13 (7-Dec 16:02)",
        gmp_pct=7.56,
        expected="~+5.0%",
        stats=tuple(
            ("grey market", "₹13 = 7.56% → ~+5.0% after the haircut (7-Dec 16:02), down from ₹30 on 4 Dec")
            if k == "grey market"
            else (k, v)
            for k, v in matangi_p.stats
        ),
        note=(
            "<strong>Lists today. The application is in and the BUY stands as made.</strong> "
            "What has changed since Friday is the premium: <b>&#8377;30 on 4 December is "
            "&#8377;13 at 7-Dec 16:02</b> &mdash; 7.56%, <b>~+5.0% after the haircut</b>, down "
            "from ~+14.8%. That is a material cut in the expected listing and it is stated here "
            "rather than left as Friday's number. <b>The contested final book &mdash; 93.86x "
            "intraday against 218.26x post-close &mdash; is still not settled, and is still not "
            "settled here.</b> Sell on listing as planned; the grade goes on the page once it "
            "prints." + _read
        ),
    )

    balajee = replace(
        balajee_p,
        call="CLOSES TODAY — SKIP stood throughout; no grey market ever appeared",
        book="closes today — no book figure was read on day 1 or day 2, and none is invented",
        note=(
            "<strong>8 December: the book shuts today and the SKIP stood from the first "
            "card.</strong> There was <b>never a grey market on either board</b>, the minimum "
            "application is <b>&#8377;2.73 lakh</b>, and a company incorporated in March 2025 is "
            "still presenting FY24 accounts. <b>No subscription figure was read on any day of "
            "this book, and none is invented here.</b> Apply-as: nothing."
        ),
    )

    return [
        encube,
        mehta,
        gvf,
        incred,
        milestone,
        tmc,
        integris,
        travelstack,
        matangi,
        balajee,
        monomark,
        swara,
        foodlink,
        mahanadi,
        siddhivinayak,
    ]


IPOS_2026_12_08 = _for_dec_08()

LEAD_DEC_08 = (
    "<strong>8 December &mdash; written on Monday 7 December's close, from numbers read that "
    "afternoon.</strong> <b>The premiums were read at 7-Dec 16:02 and the live subscription "
    "board at 7-Dec 16:40.</b> That matters, because every figure on the 7 December page was "
    "Friday's grey market carried over a weekend that does not trade. <b>Monday it traded, and "
    "it mostly went down.</b> "
    "<strong>&#9888; Start with the error. Encube Ethicals closed on 7 December at 85.86x</strong> "
    "&mdash; QIB <b>237.95x</b>, retail 8.13x, premium <b>&#8377;233 (~+32.9% after the "
    "haircut)</b>, the largest on this board by a factor of three. <b>This page dropped it</b>, "
    "on a day-1 book of 0.77x that was never refreshed. The rule was sound; <b>the input was "
    "missing, and the page let a missing read make the decision</b>. Nothing was applied for, so "
    "it cost only the record &mdash; and it is written on the card in full. <b>From today: on a "
    "multi-day book the call is taken on the last-day figure, and if that figure has not been "
    "read the output is &quot;not decided&quot;, never a drop.</b> "
    "<strong>Two issues open today.</strong> <b>Mehta Hitech is the one APPLY</b> &mdash; "
    "&#8377;28.5 = 11.88%, <b>~+9.3% after the haircut</b>, the only premium on the board wider "
    "than the error around the haircut, and the only one that <em>rose</em> while the rest fell. "
    "100% fresh issue, &#8377;14,400 a lot, retail, one lot, listing-day sell &mdash; and priced "
    "at 35&ndash;48x a year in which profit <em>fell</em>, which is why nothing longer. "
    "<b>Milestone Gears is a SKIP</b>: the premium collapsed from 9.01% to <b>2.03%</b> in two "
    "sessions, which is <b>below zero after the haircut</b>, and &#8377;282.19 Cr of a "
    "&#8377;326.42 Cr machinery package is still uncontracted. "
    "<strong>&#9888; Three issues close today, and on all three the institutional book is "
    "effectively empty.</strong> At 16:40 on the penultimate day: <b>TMC Transformers QIB "
    "0.00x</b>, <b>Integris Medtech QIB 0.01x</b>, <b>Travelstack QIB 0.39x</b>. All three are "
    "SKIP or worse. <b>Travelstack is downgraded to AVOID</b> &mdash; nil premium, and an FY26 "
    "&quot;profit&quot; of &#8377;43.16 Cr that is a <b>&#8377;37.54 Cr deferred tax credit</b> "
    "on pre-tax profit of &#8377;5.61 Cr, with operating cash flow negative in every period "
    "disclosed. <b>Integris</b> carries a <b>~46.9x normalised multiple against its 17.50x "
    "headline</b>, the gap being a &#8377;239.62 Cr non-cash deemed-disposal gain. "
    "<strong>Gujarat Victory Forging is the conditional APPLY</strong> &mdash; day 2 of 3, "
    "<b>~20.6x FY26 earnings</b> against 42x-and-up for everything else here, FY26 PAT +145%, "
    "QIB already 0.72x. <b>Condition: the book must be through 1x at the close of the 9th</b>, "
    "and this time that figure gets read. Against it, 65% of the issue is the promoter selling. "
    "<strong>InCred Holdings opens on the 9th</strong> &mdash; WATCH. The best business on the "
    "board (AUM &#8377;18,099 Cr, net Stage 3 0.64%, CRAR 24%) and the thinnest premium on it "
    "(1.92%, <b>~&minus;0.7% after the haircut</b>). <b>&#9888; Its widely-quoted 14.77x P/E is "
    "annualised H1FY27; on FY26 earnings it is ~22.8x.</b> "
    "<strong>Matangi lists today</strong> &mdash; BUY as made, but the premium has fallen from "
    "&#8377;30 to &#8377;13 since Friday and the expected listing is now ~+5.0%, not ~+14.8%. "
    "<strong>&#9888; The auto-generated IPO board above is empty again &mdash; its source has "
    "restructured and the parser now returns no mainboard table at all. Every issue on this "
    "page was researched by hand.</strong>"
)

FOOTNOTE_DEC_08 = (
    "<strong>Sources and times &mdash; read this before any figure on the page.</strong> "
    "Premiums are <a href=\"https://www.investorgain.com/report/live-ipo-gmp/331/\">investorgain's "
    "live GMP board</a>, every row stamped <b>7-Dec 16:02</b>. Subscription figures are "
    "<a href=\"https://www.investorgain.com/report/ipo-subscription-live/333/ipo/\">investorgain's "
    "live subscription board</a> at <b>7-Dec 16:40</b>. Issue structures, bands, lots, anchor "
    "books and financials are from the RHP summaries at "
    "<a href=\"https://www.chittorgarh.com/ipo/milestone-gears-ipo/2799/\">Milestone Gears</a>, "
    "<a href=\"https://www.chittorgarh.com/ipo/mehta-hitech-ipo/2833/\">Mehta Hitech</a>, "
    "<a href=\"https://www.chittorgarh.com/ipo/gujarat-victory-forging-ipo/2975/\">Gujarat Victory "
    "Forging</a>, <a href=\"https://www.chittorgarh.com/ipo/incred-holdings-ipo/2797/\">InCred "
    "Holdings</a> and <a href=\"https://www.chittorgarh.com/ipo/travelstack-tech-ipo/2811/\">"
    "Travelstack Tech</a>, with broker notes from "
    "<a href=\"https://www.sushilfinance.com/blogs/IPO-Note/Integris-Medtech-Limited-IPO\">Sushil "
    "Finance on Integris</a>, "
    "<a href=\"https://www.sushilfinance.com/blogs/IPO-Note/TMC-Transformers-India-Limited-IPO\">"
    "Sushil Finance on TMC</a> and "
    "<a href=\"https://www.sushilfinance.com/blogs/IPO-Note/Travelstack-Tech-Limited-Travelplus-IPO\">"
    "Sushil Finance on Travelstack</a>. "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Encube 35.46% &rarr; ~+32.9%; Mehta 11.88% &rarr; ~+9.3%; GVF 8.55% "
    "&rarr; ~+6.0%; Matangi 7.56% &rarr; ~+5.0%; TMC 4.52% &rarr; ~+1.9%; Integris 2.11% &rarr; "
    "~&minus;0.5%; Milestone 2.03% &rarr; ~&minus;0.6%; InCred 1.92% &rarr; ~&minus;0.7%; "
    "Travelstack nil &rarr; the measured zero-premium outcome, <b>&minus;6.6%</b>. The spread "
    "around the haircut is wider than the haircut itself, so these are centres, not ranges "
    "&mdash; which is why everything between ~&minus;1% and ~+2% is treated as <b>no expected "
    "gain</b> rather than a small one. "
    "<strong>What is not here:</strong> no final close-of-day book was read for the three issues "
    "that shut today &mdash; the 16:40 figures are intraday on the penultimate session, and they "
    "are labelled as such on every card. <b>Shree Balajee has had no subscription figure read on "
    "any day of its book, and none is invented.</b> Mehta Hitech's P/E is disputed between "
    "consolidated and restated bases (~48.2x against ~34.7x) and <b>the page does not pretend to "
    "have resolved it</b>. "
    "<strong>&#9888; The auto-generated board is broken, not empty.</strong> Its source has "
    "restructured; the mainboard table it parses no longer exists, and the command returns no "
    "rows rather than an error. Every issue on this page was researched by hand from the sources "
    "above. "
    "<strong>Odds are judgements</strong>, except the zero-premium rate (&minus;6.6% average, "
    "above issue 29% of the time), which is measured over 295 listings."
)


def _for_dec_08_0930() -> list[IPO]:
    """8 December, 09:30 open-slot pass over the 7-Dec-evening page.

    Boards re-read at about 09:36 IST: investorgain GMP rows stamped 8-Dec
    08:30-08:37, and the live subscription board, whose figures are the 7-Dec
    17:08 close of each issue's latest day (Encube 17:55, final). Bidding
    resumes at 10:00, so there is NO day-3 figure for the three issues that
    close today; none is quoted. Premiums moved again: TMC 29 -> 14, GVF
    13 -> 8, Monomark 20 -> 10. Veritas, Lalbaba, Social Worth, Atomberg and
    OYO are added (Veritas had dropped off the 8 Dec evening page).
    Derived from the _for_dec_08 and _for_dec_07_0930 cards, which stay above."""
    (
        encube_e,
        mehta_e,
        gvf_e,
        incred_e,
        milestone_e,
        tmc_e,
        integris_e,
        travelstack_e,
        matangi_e,
        balajee_e,
        monomark_e,
        swara_e,
        foodlink_e,
        mahanadi_e,
        siddhivinayak_e,
    ) = _for_dec_08()
    veritas_e = _for_dec_07_0930()[6]
    assert veritas_e.name == "Veritas Finance"

    _read = (
        " <b>Read 8 Dec 09:30 (~09:36 IST): premium investorgain 8-Dec 08:37; "
        "book = 7-Dec 17:08 day close, not today.</b>"
    )

    encube = replace(
        encube_e,
        call="CLOSED at 85.96x FINAL — allotment today, lists 10 Dec; the 7 Dec DROP error stands in the record",
        gmp="₹239 (8-Dec 08:37)",
        gmp_pct=36.38,
        expected="~+33.8%",
        book="final 85.96x (7-Dec 17:55) — QIB 237.95x · sNII 43.21x · bNII 77.62x · NII 66.15x · retail 8.31x",
        note=(
            encube_e.note
            + " <strong>8 Dec 09:30 update:</strong> the final book printed at <b>85.96x</b> at "
            "17:55 (QIB 237.95x, NII 66.15x, retail 8.31x); the evening page carried "
            "<b>85.86x</b> from 16:40 and is corrected here, not edited. Premium "
            "<b>&#8377;239 = 36.38%, ~+33.8% after the haircut</b>, up from &#8377;233. "
            "Allotment is today; <b>no application was made</b>." + _read
        ),
    )

    mehta = replace(
        mehta_e,
        gmp="₹28.5 (8-Dec 08:37; range 24–30)",
        book="opens today — bidding starts 10:00; no figure read",
        note=(
            mehta_e.note
            + " <strong>8 Dec 09:30:</strong> premium unchanged at <b>&#8377;28.5 (11.88%)</b>, "
            "board range &#8377;24&ndash;30. Still <b>one lot, retail, listing-day sell</b>; "
            "odds of allotment roughly one in four to one in six, a judgement." + _read
        ),
    )

    gvf = replace(
        gvf_e,
        call="WATCH — downgraded from conditional APPLY: premium ₹19 → ₹15 → ₹13 → ₹8, now inside the haircut's error",
        tone="warn",
        gmp="₹8 (8-Dec 08:37)",
        gmp_pct=5.26,
        expected="~+2.7%",
        book="0.68x at 7-Dec 17:08 (day-1 close) — QIB 0.72x · sNII 0.92x · bNII 1.14x · NII 1.06x · retail 0.49x",
        apply_as="nothing yet — retail one lot only if the book is through 1x AND the premium is back near ₹13",
        flags=(
            ("⚠ premium ₹19 → ₹15 → ₹13 → ₹8 — down 58% in four sessions", "fail"),
            ("premium ₹8 = 5.26% → ~+2.7% after the haircut — inside the error", "warn"),
            ("~20.6x FY26 diluted EPS — still the cheapest multiple on the board", "pass"),
            ("FY26 PAT ₹49.92 Cr, +145%; revenue ₹834.10 Cr, +36%", "pass"),
            ("day-1 book 0.68x; QIB 0.72x; retail 0.49x", "warn"),
            ("⚠ 65% of the issue is the promoter selling down", "fail"),
        ),
        note=(
            gvf_e.note
            + " <strong>8 Dec 09:30: the condition got harder.</strong> The evening page said "
            "apply only if the book clears 1x by the close on the 9th. The premium has since "
            "fallen <b>&#8377;13 &rarr; &#8377;8 (5.26%, ~+2.7%)</b>, which is no longer a gain "
            "the haircut's own spread cannot swallow. <b>The call is cut to WATCH.</b> The "
            "figure that decides it is the last-day book on the 9th; bidding shuts at 17:00, so "
            "any number read before then is mid-session and will be labelled as such. The "
            "0.68x above is the <b>day-1</b> close, not a final." + _read
        ),
    )

    integris = replace(
        integris_e,
        gmp="₹7 (8-Dec 08:37)",
        gmp_pct=1.48,
        expected="~−1.1%",
        book="0.23x at 7-Dec 17:08 (day-2 close) — QIB 0.01x · sNII 0.26x · bNII 0.29x · retail 0.78x; closes today, day-3 not read",
        note=(
            integris_e.note
            + " <strong>8 Dec 09:30:</strong> premium <b>&#8377;7 (1.48%, ~&minus;1.1%)</b>, down "
            "from &#8377;10. The 0.23x is the <b>day-2 close</b>; the issue shuts today at 17:00 "
            "and no day-3 figure exists at 09:30. SKIP stands; apply-as nothing." + _read
        ),
    )

    tmc = replace(
        tmc_e,
        call="SKIP — closes today; premium halved ₹29 → ₹14 overnight, ~−0.4% after the haircut",
        gmp="₹14 (8-Dec 08:37; range 14–80)",
        gmp_pct=2.18,
        expected="~−0.4%",
        book="0.55x at 7-Dec 17:08 (day-2 close) — QIB 0.00x · NII 0.69x · retail 1.94x; closes today, day-3 not read",
        flags=(
            ("⚠ QIB 0.00x with one day left — not a single institutional bid", "fail"),
            ("⚠ premium ₹29 → ₹14 — halved since the 7 Dec page", "fail"),
            ("premium ₹14 = 2.18% → ~−0.4% after the haircut", "fail"),
            ("negative operating cash flow in FY26 and Q1FY27; working capital days 24 → 136", "fail"),
            ("EBITDA margin 9% → 32%; revenue +53.57% in FY26", "pass"),
            ("entirely fresh issue — no promoter selling", "pass"),
        ),
        note=(
            tmc_e.note
            + " <strong>8 Dec 09:30:</strong> the premium <b>halved from &#8377;29 to &#8377;14 "
            "(2.18%, ~&minus;0.4%)</b> while the board range still reads &#8377;14&ndash;80. The "
            "SKIP is now backed by a premium as well as an empty institutional book. 0.55x is the "
            "<b>day-2 close</b>; day-3 is not yet read." + _read
        ),
    )

    travelstack = replace(
        travelstack_e,
        book="0.26x at 7-Dec 17:08 (day-2 close) — QIB 0.39x · NII 0.02x · retail 0.24x; closes today, day-3 not read",
        gmp="nil (8-Dec 08:37; last print ₹2.5)",
        note=(
            travelstack_e.note
            + " <strong>8 Dec 09:30:</strong> premium still <b>nil</b> (the board's last print was "
            "&#8377;2.5). AVOID stands; the measured zero-premium outcome is &minus;6.6%, above "
            "issue about 29% of the time." + _read
        ),
    )

    milestone = replace(
        milestone_e,
        gmp="₹5 (8-Dec 08:37; range 4–20)",
        gmp_pct=2.25,
        expected="~−0.4%",
        book="opens today — bidding starts 10:00; no figure read",
        note=(
            milestone_e.note
            + " <strong>8 Dec 09:30:</strong> premium &#8377;5 (2.25%, ~&minus;0.4%), up from "
            "&#8377;4.5 but still no expected gain. SKIP stands." + _read
        ),
    )

    incred = replace(
        incred_e,
        book="not open — bidding 9–11 Dec; anchor books 8 Dec",
        gmp="₹2.5 (8-Dec 08:37; range 2.5–4)",
        note=(
            incred_e.note
            + " <strong>8 Dec 09:30:</strong> premium unchanged at &#8377;2.5 (1.92%), board range "
            "&#8377;2.5&ndash;4." + _read
        ),
    )

    veritas = replace(
        veritas_e,
        call="SKIP for now — opens tomorrow, ₹5 premium (~−1.2%); decide on the book",
        gmp="₹5 (8-Dec 08:37; range 5–7)",
        gmp_pct=1.42,
        expected="~−1.2%",
        book="not open — opens 9 Dec",
        note=(
            veritas_e.note
            + " <strong>8 Dec 09:30:</strong> restored to this page (it was dropped from the "
            "evening page by oversight). Premium unchanged at &#8377;5 (1.42%)." + _read
        ),
    )

    matangi = replace(
        matangi_e,
        gmp="₹13 (8-Dec 08:37; range 12–38)",
        note=(
            matangi_e.note
            + " <strong>8 Dec 09:30:</strong> premium still &#8377;13 (7.56%, ~+5.0%) on the "
            "morning board; it lists today." + _read
        ),
    )

    monomark = replace(
        monomark_e,
        gmp="₹10 (8-Dec 08:37; range 10–24)",
        gmp_pct=15.38,
        expected="~+12.8%",
        note=(
            monomark_e.note
            + " <strong>8 Dec 09:30:</strong> premium <b>&#8377;10 (15.38%, ~+12.8%)</b>, halved "
            "from &#8377;20 on 4 Dec; final book 139.82x (QIB 133.27x). Lists 9 Dec." + _read
        ),
    )

    swara = replace(
        swara_e,
        gmp="₹1 (8-Dec 08:37; range 0.2–3)",
        gmp_pct=0.90,
        expected="~−1.7%",
        note=(
            swara_e.note
            + " <strong>8 Dec 09:30:</strong> premium &#8377;1 (0.90%, ~&minus;1.7%); final book "
            "0.7x. Lists 9 Dec." + _read
        ),
    )

    lalbaba = IPO(
        name="Lalbaba Engineering",
        call="WATCH — band now out (₹400–422); ~60x earnings for a tube-and-forging maker, premium ~+4.3% after the haircut",
        tone="warn",
        dates="opens 10 Dec · closes 14 Dec · allotment 15 Dec · listing 17 Dec",
        band="₹400–422 · lot 35 ≈ ₹14,770",
        size="₹967 Cr",
        split="fresh ₹680 Cr + OFS ₹287 Cr (promoter and promoter group, ~30% OFS)",
        gmp="₹29 (8-Dec 08:37; range 29)",
        gmp_pct=6.87,
        expected="~+4.3%",
        apply_as="nothing yet — the 10 Dec day-1 book and the premium decide",
        horizon="listing-day sell if taken; no hold case argued",
        book="not open — bidding 10–14 Dec",
        stats=(
            ("business", "seamless tubes, precision forgings, railway components"),
            ("FY26", "revenue ₹1,093.7 Cr (+42%) · PAT ₹71.36 Cr (+68%)"),
            ("Q1FY27", "revenue ₹220.4 Cr · PAT ₹14.69 Cr"),
            ("use of funds", "₹265 Cr Haldia expansion · ₹250 Cr debt repayment · rest general"),
            ("multiple", "~60x FY26 on pre-issue EPS ₹6.97; ~70x on post-issue capital (own arithmetic)"),
        ),
        flags=(
            ("FY26 revenue +42%, PAT +68%", "pass"),
            ("70% fresh — ₹250 Cr of it repays debt", "warn"),
            ("⚠ ~60x pre-issue / ~70x post-issue FY26 earnings", "fail"),
            ("premium ₹29 = 6.87% → ~+4.3% after the haircut", "warn"),
            ("promoter-only OFS of ₹287 Cr", "warn"),
        ),
        note=(
            "<strong>Was a dates-only row on 7 Dec; the band is out.</strong> &#8377;967 Cr at "
            "&#8377;400&ndash;422, lot 35 (&#8377;14,770), 10&ndash;14 December. FY26 revenue "
            "<b>&#8377;1,093.7 Cr, +42%</b>; PAT <b>&#8377;71.36 Cr, +68%</b>; Q1FY27 PAT "
            "&#8377;14.69 Cr. <strong>The price is the argument against.</strong> Pre-issue "
            "shares are 10.24 Cr, so FY26 EPS is about <b>&#8377;6.97 and the upper band is "
            "~60x</b>; on post-issue capital (~11.85 Cr shares, ~&#8377;5,000 Cr) it is "
            "<b>~70x</b>. Those are this page's arithmetic from the RHP figures, not a quoted "
            "multiple. <b>&#8377;250 Cr of the fresh issue repays borrowings</b> and the OFS "
            "(&#8377;287 Cr) is promoters selling. Premium <b>&#8377;29 = 6.87%, ~+4.3%</b> "
            "after the haircut: positive, but inside the spread around it. "
            "<strong>Arithmetic:</strong> retail ~35% of &#8377;967 Cr = ~&#8377;338 Cr, about "
            "<b>229,000 lots</b>; allotment will not be scarce unless the book runs far past "
            "10x. <b>WATCH; the decision is on the book, not the premium.</b> Sources: "
            "Chittorgarh, Groww, multibagg, 8 Dec." + _read
        ),
    )

    socialworth = IPO(
        name="Social Worth Technologies (Fibe)",
        call="WATCH — ~26x FY26 earnings with profit more than doubled, but the premium (~+1.9%) is inside the error",
        tone="warn",
        dates="opens 10 Dec · closes 14 Dec · allotment 15 Dec · listing 17 Dec (anchor 9 Dec)",
        band="₹170–179 · lot 83 ≈ ₹14,857",
        size="₹1,418 Cr",
        split="fresh ₹750.42 Cr + OFS ₹668 Cr (~47% OFS)",
        gmp="₹8 (8-Dec 08:37; range 8)",
        gmp_pct=4.47,
        expected="~+1.9%",
        apply_as="nothing yet — the day-2 book decides",
        horizon="none argued at this premium",
        book="not open — bidding 10–14 Dec",
        stats=(
            ("business", "digital lending platform Fibe"),
            ("FY26", "revenue ₹1,585 Cr (from ₹1,209 Cr) · net profit ₹257 Cr (from ₹114 Cr)"),
            ("post-issue mcap", "≈ ₹6,801 Cr at the upper band → ~26x FY26 profit"),
            ("lead managers", "Kotak, Axis, DAM, JM Financial"),
        ),
        flags=(
            ("net profit ₹114 Cr → ₹257 Cr in FY26", "pass"),
            ("~26x FY26 profit at the upper band", "pass"),
            ("premium ₹8 = 4.47% → ~+1.9% after the haircut", "warn"),
            ("~47% of the issue is offer for sale", "warn"),
            ("⚠ asset quality and borrowing cost not read — unsecured digital lender", "warn"),
        ),
        note=(
            "<strong>Was a dates-only row on 7 Dec; the band is out.</strong> Fibe's parent: "
            "&#8377;1,418 Cr at &#8377;170&ndash;179, lot 83, 10&ndash;14 December, anchor book 9 "
            "December. FY26 revenue <b>&#8377;1,585 Cr (from &#8377;1,209 Cr)</b> and net profit "
            "<b>&#8377;257 Cr (from &#8377;114 Cr)</b>; post-issue market cap ~<b>&#8377;6,801 "
            "Cr</b>, so about <b>26x FY26 profit</b>. That is cheaper than anything else in this "
            "week's mainboard queue except GVF. <strong>What is not read:</strong> gross NPA, "
            "credit cost and funding mix, which decide whether &#8377;257 Cr is durable for an "
            "unsecured digital lender, and which come from the RHP, not from the sources used "
            "here. Premium <b>&#8377;8 (4.47%, ~+1.9%)</b>. <strong>Arithmetic:</strong> retail "
            "~35% of &#8377;1,418 Cr = ~&#8377;496 Cr, about <b>334,000 lots</b>. <b>WATCH; "
            "no apply-as until the asset-quality figures are read and the day-2 book is "
            "in.</b> Sources: BusinessToday, Chittorgarh, multibagg, 7&ndash;8 Dec." + _read
        ),
    )

    atomberg = IPO(
        name="Atomberg Technologies",
        call="NO CALL — no premium on the board yet; 68% of the issue is selling holders and the RHP read is 'growth amid losses'",
        tone="warn",
        dates="opens 11 Dec · closes 15 Dec · allotment 16 Dec · listing 18 Dec (anchor 10 Dec)",
        band="₹120–127 · lot 118 ≈ ₹14,986",
        size="₹1,329.57 Cr",
        split="fresh ₹425 Cr (cut from ₹450 Cr) + OFS ₹904.57 Cr (68% OFS)",
        gmp="none posted (8-Dec 08:30)",
        gmp_pct=0.0,
        expected="—",
        apply_as="nothing",
        horizon="—",
        book="not open — bidding 11–15 Dec",
        stats=(
            ("business", "BLDC ceiling fans and appliances"),
            ("valuation", "up to ₹6,969 Cr (~US$752 M) at the upper band"),
            ("use of fresh money", "₹90 Cr debt · ₹130 Cr marketing · ₹100 Cr R&D"),
            ("OFS sellers", "A91, Temasek-backed V-Sciences, Inflexor, Survam, Steadview"),
        ),
        flags=(
            ("no grey-market premium yet", "warn"),
            ("68% offer for sale — financial investors exiting", "fail"),
            ("RHP analysis headline: growth amid losses", "warn"),
            ("fresh money is ₹130 Cr marketing + ₹90 Cr debt", "warn"),
        ),
        note=(
            "<strong>New on the board.</strong> The fan maker: &#8377;1,329.57 Cr, "
            "&#8377;120&ndash;127, lot 118, 11&ndash;15 December. The fresh issue was trimmed "
            "&#8377;450 Cr &rarr; &#8377;425 Cr and the OFS from 7.65 Cr to 7.12 Cr shares. "
            "<b>&#8377;904.57 Cr &mdash; 68% &mdash; is existing holders selling</b>, and the "
            "fresh money is mostly marketing and debt. A multibagg RHP read is headlined "
            "&quot;growth amid losses&quot;; <b>no profit or loss figure was read here, so none "
            "is quoted</b>. No premium exists to haircut. <b>No call until a premium and the "
            "day-1 book exist.</b> Sources: Upstox, YourStory, multibagg, 8 Dec." + _read
        ),
    )

    oyo = IPO(
        name="OYO (PRISM)",
        call="NO CALL — ₹13 stock at ~US$2.5 bn after the size was halved; premium ₹0.65 (~+2.4%) is a rounding error",
        tone="warn",
        dates="opens 11 Dec · closes 15 Dec · allotment 16 Dec · listing 18 Dec (anchor 10 Dec)",
        band="₹12–13 · lot 1,153 ≈ ₹14,989",
        size="₹3,350 Cr",
        split="100% fresh (cut from ₹6,650 Cr)",
        gmp="₹0.65 (8-Dec 08:30)",
        gmp_pct=5.00,
        expected="~+2.4%",
        apply_as="nothing",
        horizon="—",
        book="not open — bidding 11–15 Dec",
        stats=(
            ("valuation", "≈ ₹22,957 Cr (~US$2.47 bn) at the upper band"),
            ("retail cap", "13 lots ≈ ₹1,94,857"),
            ("earnings", "not read — no multiple is quoted"),
        ),
        flags=(
            ("100% fresh issue", "pass"),
            ("size halved from ₹6,650 Cr — demand was tested before launch", "warn"),
            ("premium ₹0.65 on ₹13 = 5.00% → ~+2.4%; one paisa-level tick moves it", "warn"),
            ("⚠ financials and profitability not read", "warn"),
        ),
        note=(
            "<strong>New on the board.</strong> OYO's parent PRISM: &#8377;3,350 Cr, all fresh, "
            "band <b>&#8377;12&ndash;13</b>, lot 1,153 (&#8377;14,989), 11&ndash;15 December. "
            "The issue was <b>cut from &#8377;6,650 Cr</b> and the valuation to ~<b>&#8377;22,957 "
            "Cr</b>. The premium is <b>&#8377;0.65 on a &#8377;13 stock (5.00%, ~+2.4%)</b> &mdash; "
            "on a price this low a single tick is several percentage points, so the figure is "
            "closer to noise than to a signal. <b>Earnings and the use of funds were not read, "
            "so there is no multiple and no call.</b> Retail arithmetic is not computed: the "
            "retail quota was not confirmed. Sources: Upstox, Kotak Neo, 8 Dec." + _read
        ),
    )

    balajee = replace(
        balajee_e,
        note=(
            balajee_e.note
            + " <strong>8 Dec 09:30:</strong> investorgain lists it as an NSE SME issue "
            "(0.39x, premium nil); the page keeps its earlier SKIP." + _read
        ),
    )

    return [
        encube,
        mehta,
        gvf,
        lalbaba,
        socialworth,
        atomberg,
        oyo,
        incred,
        veritas,
        milestone,
        tmc,
        integris,
        travelstack,
        matangi,
        balajee,
        monomark,
        swara,
        foodlink_e,
        mahanadi_e,
        siddhivinayak_e,
    ]


IPOS_2026_12_08_0930 = _for_dec_08_0930()

LEAD_DEC_08_0930 = (
    "<strong>8 December, 09:30 open-slot pass &mdash; boards re-read at about 09:36 IST.</strong> "
    "Premiums are investorgain rows stamped <b>8-Dec 08:30&ndash;08:37</b>. Subscription "
    "figures are the <b>7-Dec 17:08 close</b> of each issue&rsquo;s latest day; bidding resumes at "
    "10:00, so <b>no day-3 figure exists for the three issues that close today and none is "
    "quoted</b>. "
    "<strong>Premiums fell again overnight.</strong> TMC Transformers <b>&#8377;29 &rarr; "
    "&#8377;14</b> (~&minus;0.4% after the haircut), Gujarat Victory Forging <b>&#8377;13 &rarr; "
    "&#8377;8</b> (~+2.7%), Monomark &#8377;20 &rarr; &#8377;10 (~+12.8%). "
    "<strong>GVF is cut from a conditional APPLY to WATCH</strong>: its premium is down 58% in "
    "four sessions and its day-1 book was 0.68x. <b>Mehta Hitech stays the one APPLY</b> "
    "(&#8377;28.5, ~+9.3%, one retail lot, listing-day sell; opens today). Milestone Gears "
    "(&#8377;5, ~&minus;0.4%) stays SKIP. "
    "<strong>Encube closed at 85.96x final</strong> (QIB 237.95x, retail 8.31x), premium "
    "&#8377;239 (~+33.8%); the evening page's 85.86x is corrected. Allotment today, lists 10 Dec. "
    "<strong>Closing today:</strong> Integris (0.23x, QIB 0.01x), TMC (0.55x, QIB 0.00x) and "
    "Travelstack (0.26x, nil premium): SKIP, SKIP, AVOID. "
    "<strong>Five issues now have bands or dates this week:</strong> InCred and Veritas (9&ndash;11 "
    "Dec; both SKIP for now); <b>Lalbaba Engineering</b> (10&ndash;14 Dec, &#8377;400&ndash;422, "
    "~60x FY26 earnings by this page&rsquo;s arithmetic, WATCH) and <b>Social Worth/Fibe</b> "
    "(10&ndash;14 Dec, &#8377;170&ndash;179, ~26x FY26 profit, asset quality not read, WATCH); "
    "<b>Atomberg</b> and <b>OYO</b> (11&ndash;15 Dec): <b>no call</b>, no premium of substance. "
    "Veritas, dropped from the evening page by oversight, is restored. "
    "<strong>&#9888; The auto-generated board above says no mainboard IPO is open or upcoming. "
    "It is wrong for the fourth session running.</strong>"
)

FOOTNOTE_DEC_08_0930 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped <b>8-Dec "
    "08:30&ndash;08:37</b>, read at about <b>09:36 IST</b>; investorgain live subscription board "
    "(Gujarat Victory 0.68x, Integris 0.23x, Travelstack 0.26x, TMC 0.55x at <b>7-Dec 17:08</b>; "
    "Encube 85.96x final at <b>7-Dec 17:55</b>). Band, lot and structure for Lalbaba, Social "
    "Worth, Atomberg and OYO come from Chittorgarh, Groww, BusinessToday, Upstox, Kotak Neo and "
    "multibagg, 7&ndash;8 Dec; none of their RHPs was read in full. "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Encube 36.38% &rarr; ~+33.8%; Monomark 15.38% &rarr; ~+12.8%; Mehta "
    "11.88% &rarr; ~+9.3%; Matangi 7.56% &rarr; ~+5.0%; Lalbaba 6.87% &rarr; ~+4.3%; GVF 5.26% "
    "&rarr; ~+2.7%; OYO 5.00% &rarr; ~+2.4%; Social Worth 4.47% &rarr; ~+1.9%; Milestone 2.25% "
    "&rarr; ~&minus;0.4%; TMC 2.18% &rarr; ~&minus;0.4%; InCred 1.92% &rarr; ~&minus;0.7%; Integris "
    "1.48% &rarr; ~&minus;1.1%; Veritas 1.42% &rarr; ~&minus;1.2%; Swara 0.90% &rarr; "
    "~&minus;1.7%; Travelstack nil &rarr; the measured zero-premium outcome, <b>&minus;6.6%</b>. "
    "The spread around the haircut is wider than the haircut, so these are centres, not ranges, "
    "and anything between ~&minus;1% and ~+2% is treated as no expected gain. "
    "<strong>What is final and what is not:</strong> Encube 85.96x, Monomark 139.82x, Matangi "
    "218.26x and Swara 0.7x are final. Every other book figure here is a <b>day-1 or day-2 "
    "close, not a final</b>. <strong>Odds are judgements</strong>, except the zero-premium rate "
    "(&minus;6.6% average, above issue 29% of the time), which is measured."
)


def _for_dec_09_0930() -> list[IPO]:
    """9 December, 09:30 open-slot pass over the 8-Dec-09:30 page.

    Boards read before the open: investorgain GMP rows stamped 9-Dec
    05:55-07:37, and the live subscription board, whose figures are the 8-Dec
    17:04-17:56 close of each issue's latest day. Three issues finished far
    better than their day-2 numbers suggested -- Travelstack 0.26x -> 0.96x,
    Integris 0.23x -> 1.97x, TMC 0.55x -> 3.50x -- and the 8 Dec card for TMC
    rested part of its SKIP on an empty institutional book that did not stay
    empty. That is corrected here rather than edited. Atomberg's premium
    appeared from nothing at 20.87%, the largest single change on the board.
    Derived from the _for_dec_08_0930 cards, which stay above."""
    (
        encube_e,
        mehta_e,
        gvf_e,
        lalbaba_e,
        socialworth_e,
        atomberg_e,
        oyo_e,
        incred_e,
        veritas_e,
        milestone_e,
        tmc_e,
        integris_e,
        travelstack_e,
        matangi_e,
        balajee_e,
        monomark_e,
        swara_e,
        foodlink_e,
        mahanadi_e,
        siddhivinayak_e,
    ) = _for_dec_08_0930()

    _read = (
        " <b>Read 9 Dec before the open: premium investorgain 9-Dec "
        "05:55&ndash;07:37; book = 8-Dec 17:04&ndash;17:56 day close, not today.</b>"
    )

    encube = replace(
        encube_e,
        call="CLOSED at 85.96x FINAL — lists tomorrow, 10 Dec; premium ₹239 → ₹224, still the largest on the board",
        gmp="₹224 (9-Dec 06:12; was ₹239)",
        gmp_pct=34.09,
        expected="~+31.5%",
        note=(
            encube_e.note
            + " <strong>9 Dec:</strong> premium eased <b>&#8377;239 &rarr; &#8377;224 (34.09%, "
            "~+31.5%)</b>. <b>It lists tomorrow, 10 December</b>, and is the one issue on this "
            "board where the premium is far outside the haircut's own spread. <b>No application "
            "was made</b>, so the page carries no position in it; the 7 Dec DROP error stands in "
            "the record above." + _read
        ),
    )

    mehta = replace(
        mehta_e,
        call="APPLY — one retail lot, listing-day sell; premium ₹28.5 → ₹24.5 (~+7.6%) and the day-1 book cleared 1x",
        gmp="₹24.5 (9-Dec 06:12; was ₹28.5)",
        gmp_pct=10.21,
        expected="~+7.6%",
        book="1.31x at 8-Dec 17:06 (day-1 close) — QIB 1.52x · NII 1.53x · retail 1.09x; closes 10 Dec",
        note=(
            mehta_e.note
            + " <strong>9 Dec: the day-1 book is in and it cleared.</strong> <b>1.31x</b> overall "
            "with <b>QIB 1.52x, NII 1.53x, retail 1.09x</b> &mdash; every category through 1x on "
            "day one, which is the thing the 8 Dec card said it was waiting for. Against that the "
            "premium slipped <b>&#8377;28.5 &rarr; &#8377;24.5 (10.21%, ~+7.6%)</b>. Both move "
            "the same way they did on GVF a week ago, so the honest reading is: the expected gain "
            "is thinner than yesterday but still clear of the haircut's error band. <b>APPLY "
            "stands &mdash; one retail lot, listing-day sell.</b> It closes tomorrow, so the "
            "day-2 book is the last figure before the decision is spent." + _read
        ),
    )

    gvf = replace(
        gvf_e,
        call="SKIP — closes today; the condition was a premium back near ₹13 and it went ₹8 → ₹5.5 instead",
        gmp="₹5.5 (9-Dec 06:11; was ₹8)",
        gmp_pct=3.62,
        expected="~+1.0%",
        book="1.25x at 8-Dec 17:05 (day-2 close) — QIB 0.74x · NII 2.41x · retail 1.04x; closes today, day-3 not read",
        apply_as="nothing — the condition was not met",
        flags=(
            ("⚠ premium ₹19 → ₹15 → ₹13 → ₹8 → ₹5.5 — down 71% in five sessions", "fail"),
            ("premium ₹5.5 = 3.62% → ~+1.0% after the haircut — inside the error", "fail"),
            ("day-2 book 1.25x overall, but QIB still 0.74x", "warn"),
            ("~20.6x FY26 diluted EPS — still the cheapest multiple on the board", "pass"),
            ("FY26 PAT ₹49.92 Cr, +145%; revenue ₹834.10 Cr, +36%", "pass"),
            ("⚠ 65% of the issue is the promoter selling down", "fail"),
        ),
        note=(
            gvf_e.note
            + " <strong>9 Dec: the condition is closed out as not met.</strong> The 8 Dec card "
            "said one retail lot only if the book cleared 1x <em>and</em> the premium came back "
            "near &#8377;13. The book did clear &mdash; <b>1.25x</b> at the day-2 close, NII "
            "2.41x, retail 1.04x &mdash; but <b>QIB is still 0.74x</b> and the premium went the "
            "other way again, <b>&#8377;8 &rarr; &#8377;5.5 (3.62%, ~+1.0%)</b>. One of two "
            "conditions is not both of them. <b>SKIP, nothing applied.</b> Bidding shuts at "
            "17:00 today; the 1.25x above is the <b>day-2</b> close, not a final." + _read
        ),
    )

    lalbaba = replace(
        lalbaba_e,
        call="WATCH — opens tomorrow; premium ₹29 → ₹50.5 (~+9.4%) overnight, but it is still ~60x FY26 earnings",
        gmp="₹50.5 (9-Dec 07:02; was ₹29)",
        gmp_pct=11.97,
        expected="~+9.4%",
        apply_as="nothing yet — the 10 Dec day-1 book decides",
        flags=(
            ("premium ₹29 → ₹50.5 — up 74% overnight, the second-largest move on the board", "pass"),
            ("premium ₹50.5 = 11.97% → ~+9.4% after the haircut — clear of the error band", "pass"),
            ("FY26 revenue +42%, PAT +68%", "pass"),
            ("70% fresh — ₹250 Cr of it repays debt", "warn"),
            ("⚠ ~60x pre-issue / ~70x post-issue FY26 earnings", "fail"),
            ("promoter-only OFS of ₹287 Cr", "warn"),
        ),
        note=(
            lalbaba_e.note
            + " <strong>9 Dec: the premium nearly doubled overnight.</strong> <b>&#8377;29 &rarr; "
            "&#8377;50.5 (11.97%, ~+9.4%)</b> &mdash; the expected gain is now clear of the "
            "haircut's spread, which it was not yesterday. <b>That changes the apply-as, not the "
            "call.</b> The thing this page held against it was never the premium, it was paying "
            "~60x FY26 earnings for a tube and forging maker, and that has not moved. A premium "
            "that travels 74% in one night on an issue that has not opened is also the least "
            "durable number on the board. <b>WATCH; it opens tomorrow and the day-1 book is what "
            "decides.</b>" + _read
        ),
    )

    socialworth = replace(
        socialworth_e,
        call="WATCH — opens tomorrow, anchor book today; premium ₹8 → ₹7 (~+1.3%), still inside the error",
        gmp="₹7 (9-Dec 07:02; was ₹8)",
        gmp_pct=3.91,
        expected="~+1.3%",
        note=(
            socialworth_e.note
            + " <strong>9 Dec:</strong> premium <b>&#8377;8 &rarr; &#8377;7 (3.91%, ~+1.3%)</b>, "
            "still inside the band this page treats as no expected gain. <b>The anchor book is "
            "today and bidding opens tomorrow.</b> The asset-quality figures named above &mdash; "
            "gross NPA, credit cost, funding mix &mdash; are still unread, so the WATCH is "
            "unchanged and there is still no apply-as." + _read
        ),
    )

    atomberg = replace(
        atomberg_e,
        call="WATCH — the premium appeared from nothing at ₹26.5 (~+18.3%); the 68% OFS and the unread P&L still block an apply-as",
        gmp="₹26.5 (9-Dec 07:37; none posted yesterday)",
        gmp_pct=20.87,
        expected="~+18.3%",
        apply_as="nothing yet — the 11 Dec day-1 book, and a profit figure, decide",
        flags=(
            ("premium appeared from nothing: ₹26.5 = 20.87% → ~+18.3%, the board's second-highest", "pass"),
            ("⚠ 68% offer for sale — financial investors exiting", "fail"),
            ("⚠ RHP analysis headline 'growth amid losses'; no profit or loss figure read here", "fail"),
            ("fresh money is ₹130 Cr marketing + ₹90 Cr debt", "warn"),
        ),
        note=(
            atomberg_e.note
            + " <strong>9 Dec: this is the largest change on the board.</strong> Yesterday there "
            "was <b>no premium posted at all</b>; this morning it is <b>&#8377;26.5 on a "
            "&#8377;127 band &mdash; 20.87%, ~+18.3% after the haircut</b>, second only to "
            "Encube. <b>The NO CALL is lifted to WATCH, and no further.</b> A premium is a price "
            "other people are paying, not a fact about the company, and the two things that kept "
            "this page off it are both unchanged: <b>&#8377;904.57 Cr &mdash; 68% &mdash; is "
            "existing holders selling</b>, and <b>this page has still not read a profit or loss "
            "figure</b>, so it cannot say what the &#8377;6,969 Cr valuation is a multiple of. "
            "An 18% expected gain on an issue whose earnings are unknown to the writer is a bet "
            "on the premium holding for nine days, not an analysis. <b>It opens 11 December; the "
            "anchor book is tomorrow.</b>" + _read
        ),
    )

    oyo = replace(
        oyo_e,
        call="NO CALL — premium ₹0.65 → ₹0.3, now ~−0.3% after the haircut; earnings still not read",
        gmp="₹0.3 (9-Dec 07:37; was ₹0.65)",
        gmp_pct=2.31,
        expected="~−0.3%",
        flags=(
            ("100% fresh issue", "pass"),
            ("size halved from ₹6,650 Cr — demand was tested before launch", "warn"),
            ("⚠ premium ₹0.65 → ₹0.3; 2.31% → ~−0.3%, no expected gain", "fail"),
            ("⚠ financials and profitability not read", "warn"),
        ),
        note=(
            oyo_e.note
            + " <strong>9 Dec:</strong> the premium <b>more than halved, &#8377;0.65 &rarr; "
            "&#8377;0.3 (2.31%, ~&minus;0.3%)</b>. On a &#8377;13 stock that is a move of thirty "
            "five paise, which is exactly the point made yesterday: at this price the premium is "
            "noise, and it has now crossed from a small positive to no expected gain without "
            "anything about the company changing. Earnings are still unread, so there is still "
            "<b>no call</b>." + _read
        ),
    )

    incred = replace(
        incred_e,
        call="SKIP — opens today; premium ₹2.5 → ₹2 (~−1.1%), no expected gain",
        gmp="₹2 (9-Dec 06:12; was ₹2.5)",
        gmp_pct=1.54,
        expected="~−1.1%",
        book="opens today — bidding starts 10:00; no figure read",
        note=(
            incred_e.note
            + " <strong>9 Dec:</strong> <b>bidding opens today</b> and the premium slipped "
            "&#8377;2.5 &rarr; <b>&#8377;2 (1.54%, ~&minus;1.1%)</b>. SKIP; nothing applied." + _read
        ),
    )

    veritas = replace(
        veritas_e,
        call="SKIP — opens today; premium unchanged at ₹5 (~−1.2%), no expected gain",
        gmp="₹5 (9-Dec 06:12; range 5–7)",
        gmp_pct=1.42,
        expected="~−1.2%",
        book="opens today — bidding starts 10:00; no figure read",
        note=(
            veritas_e.note
            + " <strong>9 Dec:</strong> <b>bidding opens today</b>, premium unchanged at "
            "&#8377;5 (1.42%, ~&minus;1.2%). SKIP; nothing applied." + _read
        ),
    )

    milestone = replace(
        milestone_e,
        call="SKIP — day-1 book 0.17x with NII at zero; premium ₹5 (~−0.4%)",
        book="0.17x at 8-Dec 17:06 (day-1 close) — QIB 0.54x · NII 0.00x · retail 0.04x; closes 10 Dec",
        flags=(
            ("⚠ day-1 book 0.17x — NII 0.00x and retail 0.04x", "fail"),
            ("premium ₹5 = 2.25% → ~−0.4% after the haircut", "fail"),
        ),
        note=(
            milestone_e.note
            + " <strong>9 Dec: the day-1 book is the worst on the board.</strong> <b>0.17x</b> "
            "overall &mdash; <b>NII 0.00x, retail 0.04x</b>, with only QIB showing anything at "
            "0.54x. Premium unchanged at &#8377;5 (2.25%, ~&minus;0.4%). <b>SKIP stands and is "
            "now backed by a book as well as a premium.</b> It closes tomorrow." + _read
        ),
    )

    tmc = replace(
        tmc_e,
        call="CLOSED at 3.50x FINAL — the empty QIB book filled on the last day; the 8 Dec card's reasoning is corrected below",
        gmp="₹5 (9-Dec 06:11; was ₹14)",
        gmp_pct=0.78,
        expected="~−1.8%",
        book="final 3.50x (8-Dec 17:54) — QIB 1.98x · NII 5.33x · retail 5.35x",
        flags=(
            ("⚠ the 8 Dec card called QIB 0.00x with one day left — it finished 1.98x", "fail"),
            ("final book 3.50x; NII 5.33x, retail 5.35x", "pass"),
            ("⚠ premium ₹29 → ₹14 → ₹5; 0.78% → ~−1.8% after the haircut", "fail"),
            ("negative operating cash flow in FY26 and Q1FY27; working capital days 24 → 136", "fail"),
            ("EBITDA margin 9% → 32%; revenue +53.57% in FY26", "pass"),
            ("entirely fresh issue — no promoter selling", "pass"),
        ),
        note=(
            tmc_e.note
            + " <strong>9 Dec: a correction, stated rather than edited.</strong> The 8 Dec card "
            "led its SKIP with &quot;QIB 0.00x with one day left &mdash; not a single "
            "institutional bid&quot;. <b>QIB finished at 1.98x and the issue closed at 3.50x</b> "
            "(NII 5.33x, retail 5.35x). Institutional books routinely fill in the last hours, "
            "and reading a day-2 QIB figure as a verdict was wrong; the 0.55x day-2 number quoted "
            "above was also a long way from the final. <b>What the SKIP was right about is the "
            "premium:</b> it has gone <b>&#8377;29 &rarr; &#8377;14 &rarr; &#8377;5 (0.78%, "
            "~&minus;1.8%)</b> while the book was filling, so the expected gain is now negative. "
            "<b>Nothing was applied for; it lists 15 December</b> and the listing will show which "
            "of the two signals was the live one." + _read
        ),
    )

    integris = replace(
        integris_e,
        call="CLOSED at 1.97x FINAL — far above the 0.23x day-2 figure; premium ₹7 → ₹4 (~−1.8%)",
        gmp="₹4 (9-Dec 06:11; was ₹7)",
        gmp_pct=0.85,
        expected="~−1.8%",
        book="final 1.97x (8-Dec 17:54) — QIB 1.52x · NII 2.85x · retail 2.00x",
        note=(
            integris_e.note
            + " <strong>9 Dec:</strong> the final book is <b>1.97x</b> (QIB 1.52x, NII 2.85x, "
            "retail 2.00x) against the <b>0.23x day-2 close</b> this page quoted yesterday &mdash; "
            "the same last-day fill as TMC, and the same warning about reading a mid-bid figure "
            "as a verdict. The premium went the other way, <b>&#8377;7 &rarr; &#8377;4 (0.85%, "
            "~&minus;1.8%)</b>. SKIP stood; nothing applied. <b>Lists 11 December.</b>" + _read
        ),
    )

    travelstack = replace(
        travelstack_e,
        call="CLOSED at 0.96x FINAL — undersubscribed, premium still nil; AVOID stood",
        book="final 0.96x (8-Dec 17:54) — QIB 1.42x · NII 0.12x · retail 0.81x",
        gmp="nil (9-Dec 06:11; last print ₹2.5)",
        note=(
            travelstack_e.note
            + " <strong>9 Dec:</strong> it closed <b>undersubscribed at 0.96x</b> (QIB 1.42x, NII "
            "0.12x, retail 0.81x) &mdash; better than the 0.26x day-2 figure, but the only issue "
            "this week that did not get its book covered. Premium still <b>nil</b>. AVOID stood; "
            "the measured zero-premium outcome is &minus;6.6%, above issue about 29% of the time. "
            "<b>Lists 11 December.</b>" + _read
        ),
    )

    matangi = replace(
        matangi_e,
        call="LISTED 8 Dec — the listing outcome was not read; nothing was applied for",
        gmp="₹13 (8-Dec 09:41 — the board stopped updating it at listing)",
        note=(
            matangi_e.note
            + " <strong>9 Dec:</strong> it listed yesterday. <b>The listing price and the "
            "first-day close were not read, so no outcome is claimed here</b> &mdash; the "
            "premium above is the last board print, stamped 8-Dec 09:41, and is not a traded "
            "price. Nothing was applied for, so the page carries no position either way." + _read
        ),
    )

    balajee = replace(
        balajee_e,
        book="final 2.61x (8-Dec 17:56)",
        note=(
            balajee_e.note
            + " <strong>9 Dec:</strong> closed at a final <b>2.61x</b>, premium nil. SKIP stood. "
            "<b>Lists 11 December.</b>" + _read
        ),
    )

    monomark = replace(
        monomark_e,
        call="LISTS TODAY — premium recovered ₹10 → ₹12.75 (~+17.0%) on a 139.82x book; nothing was applied for",
        gmp="₹12.75 (9-Dec 05:55; was ₹10)",
        gmp_pct=19.62,
        expected="~+17.0%",
        note=(
            monomark_e.note
            + " <strong>9 Dec: it lists today.</strong> The premium recovered <b>&#8377;10 &rarr; "
            "&#8377;12.75 (19.62%, ~+17.0%)</b> overnight, against a final book of <b>139.82x</b> "
            "(QIB 133.27x, NII 270.71x, retail 87.35x). <b>Nothing was applied for</b>, so this "
            "is a record, not a position. At 87x retail the allotment odds were roughly one lot "
            "in eighty-seven &mdash; arithmetic, not a judgement &mdash; which is why the earlier "
            "cards never argued an apply-as." + _read
        ),
    )

    swara = replace(
        swara_e,
        call="LISTS TODAY — final book 0.7x, undersubscribed; premium ₹1.3 (~−1.4%)",
        gmp="₹1.3 (9-Dec 05:55; was ₹1)",
        gmp_pct=1.17,
        expected="~−1.4%",
        note=(
            swara_e.note
            + " <strong>9 Dec: it lists today.</strong> Premium &#8377;1 &rarr; <b>&#8377;1.3 "
            "(1.17%, ~&minus;1.4%)</b> on a final book of <b>0.7x</b> &mdash; QIB 1.69x but NII "
            "0.33x and retail 0.30x, so the issue was <b>undersubscribed overall</b>. The two "
            "mainboard issues listing today could hardly be further apart: 139.82x against 0.7x. "
            "Nothing was applied for in either." + _read
        ),
    )

    return [
        encube,
        monomark,
        swara,
        mehta,
        gvf,
        lalbaba,
        socialworth,
        atomberg,
        oyo,
        incred,
        veritas,
        milestone,
        tmc,
        integris,
        travelstack,
        matangi,
        balajee,
        foodlink_e,
        mahanadi_e,
        siddhivinayak_e,
    ]


IPOS_2026_12_09_0930 = _for_dec_09_0930()

LEAD_DEC_09_0930 = (
    "<strong>9 December, open-slot pass &mdash; boards read before the open.</strong> "
    "Premiums are investorgain rows stamped <b>9-Dec 05:55&ndash;07:37</b>. Subscription "
    "figures are the <b>8-Dec 17:04&ndash;17:56</b> close of each issue&rsquo;s latest day. "
    "<strong>Two mainboard issues list today</strong> and they could hardly be further apart: "
    "<b>Monomark</b> on a final 139.82x book with the premium recovered to &#8377;12.75 "
    "(~+17.0%), and <b>Swara Baby</b> on a final <b>0.7x</b> &mdash; undersubscribed &mdash; at "
    "&#8377;1.3 (~&minus;1.4%). <b>Nothing was applied for in either.</b> "
    "<strong>&#9888; A correction.</strong> Three issues closed far above the day-2 figures this "
    "page quoted yesterday: <b>TMC 0.55x &rarr; 3.50x final</b> (QIB 0.00x &rarr; <b>1.98x</b>), "
    "<b>Integris 0.23x &rarr; 1.97x</b>, <b>Travelstack 0.26x &rarr; 0.96x</b>. The 8 Dec TMC "
    "card led its SKIP with &quot;not a single institutional bid&quot;; that reasoning was wrong "
    "and is corrected on the card rather than edited out. The SKIPs themselves stood on the "
    "premiums, which kept falling. "
    "<strong>The largest change on the board is Atomberg.</strong> Yesterday it had <b>no premium "
    "at all</b>; this morning it is <b>&#8377;26.5 = 20.87% (~+18.3%)</b>, second only to Encube. "
    "<b>NO CALL is lifted to WATCH and no further</b> &mdash; 68% of the issue is investors "
    "selling and this page has still not read a profit figure, so it cannot say what the "
    "&#8377;6,969 Cr valuation is a multiple of. <b>Lalbaba</b> also jumped, &#8377;29 &rarr; "
    "<b>&#8377;50.5 (~+9.4%)</b>, but it is still ~60x FY26 earnings: WATCH, opens tomorrow. "
    "<strong>Mehta Hitech stays the one APPLY</strong> &mdash; the day-1 book cleared 1x in every "
    "category (1.31x; QIB 1.52x, retail 1.09x) even as the premium eased to &#8377;24.5 (~+7.6%). "
    "One retail lot, listing-day sell; it closes tomorrow. "
    "<strong>GVF is closed out as a SKIP.</strong> The condition was a book through 1x "
    "<em>and</em> a premium back near &#8377;13; the book came (1.25x day-2) and the premium went "
    "&#8377;8 &rarr; &#8377;5.5 (~+1.0%). One of two is not both. It shuts at 17:00 today. "
    "<strong>Opening today:</strong> InCred (&#8377;2, ~&minus;1.1%) and Veritas (&#8377;5, "
    "~&minus;1.2%), both SKIP. <b>Milestone Gears</b> printed the worst day-1 book on the board, "
    "<b>0.17x</b> with NII at 0.00x: SKIP. <b>OYO</b>&rsquo;s premium more than halved, "
    "&#8377;0.65 &rarr; &#8377;0.3 (~&minus;0.3%): still no call. <b>Encube</b> lists tomorrow at "
    "&#8377;224 (~+31.5%). "
    "<strong>Not carried as cards:</strong> four SME issues close today (Cloud Interiors 2.42x, "
    "Shreyas Fabtech 2.40x, Yogiraj Powertech 0.41x, all at the 8-Dec close, and Gujarat Victory "
    "above), and <b>Svatantra Microfin</b> appeared on the mainboard list overnight with <b>no "
    "band, no dates and no premium</b> &mdash; there is nothing to write about it yet. "
    "<strong>&#9888; The auto-generated board above says no mainboard IPO is open or upcoming. "
    "It is wrong for the fifth session running</strong>, and on a morning when two issues list "
    "and two more open."
)

FOOTNOTE_DEC_09_0930 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped <b>9-Dec "
    "05:55&ndash;07:37</b>; investorgain live subscription board, read at the <b>8-Dec "
    "17:04&ndash;17:56</b> close (Mehta 1.31x and Milestone 0.17x at 17:06, Gujarat Victory 1.25x "
    "at 17:05, Travelstack 0.96x / Integris 1.97x / TMC 3.50x finals at 17:54, Balajee 2.61x at "
    "17:56). Band, lot and structure for Lalbaba, Social Worth, Atomberg and OYO come from "
    "Chittorgarh, Groww, BusinessToday, Upstox, Kotak Neo and multibagg, 7&ndash;8 Dec; none of "
    "their RHPs was read in full. "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Encube 34.09% &rarr; ~+31.5%; Atomberg 20.87% &rarr; ~+18.3%; Monomark "
    "19.62% &rarr; ~+17.0%; Lalbaba 11.97% &rarr; ~+9.4%; Mehta 10.21% &rarr; ~+7.6%; Social "
    "Worth 3.91% &rarr; ~+1.3%; GVF 3.62% &rarr; ~+1.0%; OYO 2.31% &rarr; ~&minus;0.3%; Milestone "
    "2.25% &rarr; ~&minus;0.4%; InCred 1.54% &rarr; ~&minus;1.1%; Veritas 1.42% &rarr; "
    "~&minus;1.2%; Swara 1.17% &rarr; ~&minus;1.4%; Integris 0.85% &rarr; ~&minus;1.8%; TMC 0.78% "
    "&rarr; ~&minus;1.8%; Travelstack nil &rarr; the measured zero-premium outcome, "
    "<b>&minus;6.6%</b>. The spread around the haircut is wider than the haircut, so these are "
    "centres, not ranges, and anything between ~&minus;1% and ~+2% is treated as no expected "
    "gain. "
    "<strong>What is final and what is not:</strong> Encube 85.96x, Monomark 139.82x, Swara 0.7x, "
    "Travelstack 0.96x, Integris 1.97x, TMC 3.50x and Balajee 2.61x are <b>finals</b>. Mehta "
    "1.31x, Milestone 0.17x and Gujarat Victory 1.25x are <b>day-1 or day-2 closes, not "
    "finals</b> &mdash; and this page got that distinction wrong yesterday on three issues at "
    "once, which is why it is restated here. <strong>Odds are judgements</strong>, except the "
    "zero-premium rate (&minus;6.6% average, above issue 29% of the time), which is measured."
)


def _for_dec_10() -> list[IPO]:
    """10 December, written on 9 December's evening boards.

    The heaviest primary day of the quarter: Encube lists, Mehta and Milestone
    shut, Veritas and InCred run day 2, and Lalbaba and Social Worth open --
    six mainboard issues live in one window. Two of yesterday's listings are
    graded here against what this page expected of them, and so is Matangi,
    which the 8 and 9 December cards declined to call. Premiums are the
    investorgain rows stamped 9-Dec 15:54-16:02; books are the 9-Dec
    17:06-17:41 day close. Derived from the _for_dec_09_0930 cards, which stay
    above."""
    (
        encube_e,
        monomark_e,
        swara_e,
        mehta_e,
        gvf_e,
        lalbaba_e,
        socialworth_e,
        atomberg_e,
        oyo_e,
        incred_e,
        veritas_e,
        milestone_e,
        tmc_e,
        integris_e,
        travelstack_e,
        matangi_e,
        balajee_e,
        foodlink_e,
        mahanadi_e,
        siddhivinayak_e,
    ) = _for_dec_09_0930()

    _read = (
        " <b>Read 9 Dec after the close: premium investorgain 9-Dec "
        "15:54&ndash;16:02; book = 9-Dec 17:06&ndash;17:41 day close.</b>"
    )

    encube = replace(
        encube_e,
        call="LISTS TODAY — final 85.96x with QIB at 237.95x; premium ₹224 → ₹223 (~+31.3%). Nothing was applied for",
        gmp="₹223 (9-Dec 16:02; was ₹224)",
        gmp_pct=33.94,
        expected="~+31.3%",
        book="final 85.96x (7-Dec 17:55) — QIB 237.95x · NII 66.15x · retail 8.31x",
        flags=(
            ("final book 85.96x — the issue was covered 85 times over", "pass"),
            ("QIB 237.95x — institutions took it", "pass"),
            ("⚠ dropped on a day-1 0.77x that was never refreshed", "fail"),
            ("⚠ the day-2 book was never read — that is the whole error", "fail"),
            ("premium ₹223 = 33.94% → ~+31.3% after the haircut", "pass"),
            ("100% offer for sale — the company receives nothing", "warn"),
        ),
        note=(
            encube_e.note
            + " <strong>10 Dec: it lists today.</strong> The premium is steady at <b>&#8377;223 "
            "(33.94%, ~+31.3%)</b>, far outside the haircut&rsquo;s own error band, and the final "
            "book reads <b>85.96x with QIB at 237.95x</b> &mdash; the 9 Dec card quoted QIB at "
            "226.4x from a secondary tracker; the subscription board&rsquo;s own 7-Dec 17:55 close "
            "is 237.95x and is used here. <b>Retail was only 8.31x</b>, which is the figure that "
            "would have mattered had anything been applied for. <b>Nothing was.</b> The listing is "
            "therefore a test of the haircut, not of a position: the page expects ~+31% and will "
            "grade itself on tomorrow&rsquo;s card." + _read
        ),
    )

    monomark = replace(
        monomark_e,
        call="GRADED — listed 9 Dec at +18.5% on NSE and +24.0% on BSE against an expected ~+17.0%. Nothing was applied for",
        tone="pass",
        gmp="₹12.75 (9-Dec 09:37 — the board stopped at listing)",
        book="final 139.82x — QIB 133.27x · NII 270.71x · retail 87.35x",
        flags=(
            ("listed ₹77.00 NSE (+18.46%) and ₹80.60 BSE (+24.0%) against issue ₹65", "pass"),
            ("expected ~+17.0% after the haircut — the call was right to within ~1.5 points", "pass"),
            ("hit the 5% upper band at ₹84.62 on debut (~+30% over issue)", "pass"),
            ("⚠ nothing was applied for — this is a record, not a gain", "warn"),
        ),
        note=(
            monomark_e.note
            + " <strong>10 Dec: graded.</strong> It listed yesterday at <b>&#8377;77.00 on NSE "
            "(+18.46%)</b> and <b>&#8377;80.60 on BSE (+24.0%)</b> against the &#8377;65 issue "
            "price, then ran to the 5% upper band at &#8377;84.62 &mdash; about +30% over issue. "
            "<b>This page expected ~+17.0%</b> after taking 2.6 points off a 19.62% premium. The "
            "NSE open was 1.5 points above that and the BSE open 7 points above it, so the haircut "
            "was right in direction and close in size on the exchange the method is calibrated "
            "against. <b>Nothing was applied for</b>, and at a retail book of 87.35x the odds were "
            "roughly one lot in eighty-seven, which is why no card ever argued an apply-as. The "
            "gain is a measurement, not money." + _read
        ),
    )

    swara = replace(
        swara_e,
        call="GRADED — listed flat on BSE and +0.99% on NSE, then slipped below issue; expected ~−1.4%",
        tone="warn",
        gmp="₹1.3 (9-Dec 09:37 — the board stopped at listing)",
        flags=(
            ("listed ₹111.00 BSE (flat) and ₹112.10 NSE (+0.99%) against issue ₹111", "warn"),
            ("fell below issue the same session — ₹109.52 NSE (−1.33%)", "fail"),
            ("expected ~−1.4% after the haircut — the call was right", "pass"),
            ("final book 0.70x, undersubscribed; issue size already cut ₹800 Cr → ₹631.69 Cr", "fail"),
        ),
        note=(
            swara_e.note
            + " <strong>10 Dec: graded, and the grade is the useful one.</strong> It listed "
            "<b>flat at &#8377;111 on BSE</b> and <b>&#8377;112.10 on NSE (+0.99%)</b>, then "
            "<b>fell through the issue price inside the session to &#8377;109.52 (&minus;1.33%)</b>. "
            "<b>This page expected ~&minus;1.4%</b> from a 1.17% premium after the haircut, and "
            "that is almost exactly where the stock finished relative to issue. The pair listed on "
            "the same morning makes the point better than either alone: <b>139.82x and 0.70x, "
            "+18.5% and &minus;1.3%</b>, both called within a point and a half. Nothing was applied "
            "for in either." + _read
        ),
    )

    mehta = replace(
        mehta_e,
        call="APPLY — closes today; the book went 1.31x → 5.81x with NII at 13.67x, premium ₹24 (~+7.4%)",
        gmp="₹24 (9-Dec 16:02; was ₹24.5)",
        gmp_pct=10.00,
        expected="~+7.4%",
        book="5.81x at 9-Dec 17:06 (day-2 close) — QIB 1.58x · NII 13.67x · retail 5.04x; closes today",
        flags=(
            ("day-2 book 5.81x — NII 13.67x, retail 5.04x, QIB 1.58x", "pass"),
            ("every category through 1x on both days", "pass"),
            ("premium ₹24 = 10.00% → ~+7.4% after the haircut — clear of the error band", "pass"),
            ("entirely fresh issue — ₹153.24 Cr, no promoter selling", "pass"),
            ("⚠ small issue, ~₹577 Cr post-issue market cap", "warn"),
        ),
        note=(
            mehta_e.note
            + " <strong>10 Dec: the day-2 book is the strongest move on the board.</strong> It "
            "went <b>1.31x &rarr; 5.81x</b> &mdash; <b>NII 13.67x, retail 5.04x, QIB 1.58x</b> "
            "&mdash; while the premium held at <b>&#8377;24 (10.00%, ~+7.4%)</b>. That is the "
            "combination the 8 December card said it wanted and the 9 December card said it had "
            "only on day one: a book clearing in every category <em>and</em> an expected gain "
            "clear of the haircut&rsquo;s spread. <b>APPLY stands &mdash; one retail lot, "
            "listing-day sell.</b> <b>Bidding shuts today</b>, so this is the last card that can "
            "change the decision; allotment is 11 December and it lists 15 December. At 5.04x "
            "retail the allotment odds are roughly one lot in five." + _read
        ),
    )

    gvf = replace(
        gvf_e,
        call="CLOSED at 2.98x FINAL — the book cleared in the end; the premium never did, and it ended at ₹1 (~−1.9%)",
        gmp="₹1 (9-Dec 16:02; was ₹5.5)",
        gmp_pct=0.66,
        expected="~−1.9%",
        book="final 2.98x (9-Dec 17:40) — QIB 1.45x · NII 5.90x · retail 2.61x",
        flags=(
            ("final book 2.98x — QIB 1.45x, NII 5.90x, retail 2.61x", "pass"),
            ("⚠ premium ₹19 → ₹15 → ₹13 → ₹8 → ₹5.5 → ₹1 — down 95% in six sessions", "fail"),
            ("premium ₹1 = 0.66% → ~−1.9% after the haircut", "fail"),
            ("~20.6x FY26 diluted EPS — the cheapest multiple on the board", "pass"),
            ("⚠ 65% of the issue is the promoter selling down", "fail"),
        ),
        note=(
            gvf_e.note
            + " <strong>10 Dec: closed, and the two halves of the condition split cleanly.</strong> "
            "The book finished <b>2.98x</b> (QIB 1.45x, NII 5.90x, retail 2.61x) &mdash; the 0.74x "
            "QIB figure this page quoted at the day-2 close filled out on the last day, the third "
            "time in a week that has happened. <b>The premium did the opposite and kept going: "
            "&#8377;5.5 &rarr; &#8377;1 (0.66%, ~&minus;1.9%)</b>, down 95% from the &#8377;19 it "
            "started at. The SKIP was not vindicated by the book and was not meant to be &mdash; "
            "it rested on the premium, and the premium is now negative after the haircut. Nothing "
            "was applied for. <b>The listing will settle which signal was live</b>, and that is "
            "the honest way to leave it." + _read
        ),
    )

    lalbaba = replace(
        lalbaba_e,
        call="WATCH — opens today; premium ₹50.5 → ₹55 (~+10.4%), but it is still ~70x post-issue earnings",
        gmp="₹55 (9-Dec 16:02; was ₹50.5)",
        gmp_pct=13.03,
        expected="~+10.4%",
        book="opens today — bidding starts 10:00; no figure read",
        apply_as="nothing yet — today's day-1 book decides",
        flags=(
            ("premium ₹29 → ₹50.5 → ₹55 in two sessions", "pass"),
            ("premium ₹55 = 13.03% → ~+10.4% after the haircut — clear of the error band", "pass"),
            ("FY26 revenue ₹1,097.95 Cr, PAT ₹71.36 Cr", "pass"),
            ("70% fresh — ₹265.03 Cr Haldia seamless-tube plant, ₹250 Cr debt repayment", "warn"),
            ("⚠ ~70x post-issue FY26 earnings at ₹5,000.63 Cr market cap", "fail"),
            ("promoter-only OFS of ₹287 Cr", "warn"),
        ),
        note=(
            lalbaba_e.note
            + " <strong>10 Dec: it opens today.</strong> The premium went up again, <b>&#8377;50.5 "
            "&rarr; &#8377;55 (13.03%, ~+10.4%)</b> &mdash; the second-highest expected gain on the "
            "board behind Encube. <b>The valuation objection has not moved:</b> &#8377;967.00 Cr "
            "raised at a &#8377;5,000.63 Cr market cap on FY26 PAT of &#8377;71.36 Cr is about "
            "<b>70x post-issue earnings</b>, roughly three times what Gujarat Victory was asking "
            "for a business growing at a similar rate. A premium is other people&rsquo;s price, "
            "not an earnings multiple, and the two disagree here. <b>WATCH &mdash; no apply-as; "
            "today&rsquo;s day-1 book decides whether tomorrow&rsquo;s card can argue one.</b> "
            "Band &#8377;400&ndash;422, lot 35 (&#8377;14,770), closes 14 December, lists 17 "
            "December." + _read
        ),
    )

    socialworth = replace(
        socialworth_e,
        call="WATCH — opens today at ~20x FY26 earnings; premium unchanged at ₹7 (~+1.3%), inside the error band",
        gmp="₹7 (9-Dec 16:02; unchanged)",
        gmp_pct=3.91,
        expected="~+1.3%",
        book="opens today — bidding starts 10:00; no figure read",
        apply_as="nothing yet — today's day-1 book decides",
        flags=(
            ("~19.8–20.8x FY26 basic EPS of ₹8.60 — the cheapest multiple opening today", "pass"),
            ("premium ₹7 = 3.91% → ~+1.3% — inside the band this page treats as no gain", "fail"),
            ("53% fresh — ₹750.42 Cr of ₹1,418.81 Cr", "warn"),
            ("⚠ 47% offer for sale — ₹668.39 Cr of existing holders selling", "warn"),
            ("⚠ asset quality — gross NPA, credit cost and funding mix still unread", "fail"),
        ),
        note=(
            socialworth_e.note
            + " <strong>10 Dec: it opens today</strong>, and the premium has not moved: "
            "<b>&#8377;7 (3.91%, ~+1.3%)</b>, still inside the &plusmn;1&ndash;2 point band this "
            "page treats as no expected gain. The structure, read properly: <b>&#8377;1,418.81 Cr "
            "at &#8377;170&ndash;179, lot 83 (&#8377;14,857)</b>, of which &#8377;750.42 Cr is "
            "fresh and &#8377;668.39 Cr is existing holders selling, for a market cap of about "
            "<b>&#8377;6,800.83 Cr</b> &mdash; roughly <b>20x FY26 basic EPS of &#8377;8.60</b>, "
            "which is the cheapest multiple of the two issues opening today and a long way below "
            "Lalbaba&rsquo;s. <b>What still blocks an apply-as is the lending book</b>, not the "
            "price: gross NPA, credit cost and funding mix remain unread here, and for a consumer "
            "lender those are the business. <b>WATCH.</b> Employee discount &#8377;17; closes 14 "
            "December, lists 17 December." + _read
        ),
    )

    atomberg = replace(
        atomberg_e,
        call="WATCH — premium holds at ₹26 (~+17.9%) through the anchor book; the 68% OFS and the unread P&L still block an apply-as",
        gmp="₹26 (9-Dec 16:02; was ₹26.5)",
        gmp_pct=20.47,
        expected="~+17.9%",
        apply_as="nothing yet — the 11 Dec day-1 book, and a profit figure, decide",
        note=(
            atomberg_e.note
            + " <strong>10 Dec: the premium held.</strong> <b>&#8377;26 (20.47%, ~+17.9%)</b> "
            "after a full session, which is more than yesterday&rsquo;s card could say for it "
            "&mdash; a premium that appears overnight and survives a day is worth more than one "
            "that appears overnight. <b>The anchor book is today and bidding opens tomorrow.</b> "
            "Neither of the two objections has moved: <b>&#8377;904.57 Cr, 68% of the issue, is "
            "existing holders selling</b>, and <b>this page has still not read a profit or loss "
            "figure</b>, so it cannot say what the &#8377;6,969 Cr valuation is a multiple of. "
            "<b>WATCH, no further.</b>" + _read
        ),
    )

    oyo = replace(
        oyo_e,
        call="NO CALL — premium down to ₹0.2 (~−1.1%); earnings still not read",
        gmp="₹0.2 (9-Dec 15:54; was ₹0.3)",
        gmp_pct=1.54,
        expected="~−1.1%",
        note=(
            oyo_e.note
            + " <strong>10 Dec:</strong> the premium slipped again, <b>&#8377;0.3 &rarr; "
            "&#8377;0.2 (1.54%, ~&minus;1.1%)</b> &mdash; twenty paise on a &#8377;13 stock, which "
            "is noise dressed as a signal, and it has now been noise for four sessions running. "
            "Earnings remain unread. <b>Still no call</b>, and the page will not manufacture one "
            "from a premium this size." + _read
        ),
    )

    incred = replace(
        incred_e,
        call="SKIP — day-1 book 0.36x with NII and retail both at 0.05x; premium ₹2 (~−1.1%)",
        gmp="₹2 (9-Dec 16:02; unchanged)",
        gmp_pct=1.54,
        expected="~−1.1%",
        book="0.36x at 9-Dec 17:06 (day-1 close) — QIB 0.67x · NII 0.05x · retail 0.05x; closes 11 Dec",
        flags=(
            ("⚠ day-1 book 0.36x — NII 0.05x and retail 0.05x", "fail"),
            ("premium ₹2 = 1.54% → ~−1.1% after the haircut", "fail"),
            ("50% fresh — ₹750 Cr of ₹1,494.05 Cr", "warn"),
            ("⚠ ₹744.05 Cr offer for sale", "warn"),
        ),
        note=(
            incred_e.note
            + " <strong>10 Dec: the day-1 book is in at 0.36x.</strong> <b>QIB 0.67x, NII 0.05x, "
            "retail 0.05x</b> &mdash; institutions did most of what little there was. The premium "
            "is unchanged at <b>&#8377;2 (1.54%, ~&minus;1.1%)</b>. This page has been wrong three "
            "times in a week about reading a mid-bid book as a verdict, so the figure is reported "
            "as what it is &mdash; a day-1 close with two days left &mdash; and <b>the SKIP rests "
            "on the premium, which has no expected gain in it</b>, not on the book. Day 2 today, "
            "closes 11 December." + _read
        ),
    )

    veritas = replace(
        veritas_e,
        call="SKIP — day-1 book 0.05x, the thinnest on the board; premium ₹5 → ₹3 (~−1.8%)",
        gmp="₹3 (9-Dec 16:02; was ₹5)",
        gmp_pct=0.85,
        expected="~−1.8%",
        book="0.05x at 9-Dec 17:06 (day-1 close) — QIB 0.13x · NII 0.01x · retail 0.03x; closes 11 Dec",
        flags=(
            ("⚠ day-1 book 0.05x — QIB 0.13x, NII 0.01x, retail 0.03x", "fail"),
            ("⚠ premium ₹5 → ₹3; 0.85% → ~−1.8% after the haircut", "fail"),
            ("pre-issue P/E 13.33–14.05x against a 15.54x peer average", "pass"),
            ("76% fresh — ₹900 Cr of ₹1,183.57 Cr", "pass"),
            ("anchor book ₹355.07 Cr placed 8 Dec", "pass"),
        ),
        note=(
            veritas_e.note
            + " <strong>10 Dec: the thinnest day-1 book on the board.</strong> <b>0.05x</b> "
            "overall &mdash; <b>QIB 0.13x, NII 0.01x, retail 0.03x</b> &mdash; and the premium "
            "went <b>&#8377;5 &rarr; &#8377;3 (0.85%, ~&minus;1.8%)</b>. The uncomfortable part is "
            "that <b>the valuation is the most defensible on the board</b>: 13.33&ndash;14.05x "
            "pre-issue against a 15.54x peer average, &#8377;355.07 Cr of anchors already placed, "
            "and three quarters of the money going into the business. <b>Cheap and unwanted is "
            "still unwanted</b>, and this page does not buy an issue the market is refusing on the "
            "argument that it is cheap. <b>SKIP.</b> Day 2 today, closes 11 December; the last-day "
            "fill is the thing to watch, not to pre-judge." + _read
        ),
    )

    milestone = replace(
        milestone_e,
        call="SKIP — closes today at 0.21x; two days of bidding have produced an NII book of 0.03x",
        stats=(
            ("price band", "₹211 – ₹222, lot 67 (₹14,874 at the top)"),
            ("issue size", "₹975 Cr: ₹800 Cr fresh, ₹175 Cr OFS"),
            ("post-issue market cap", "≈ ₹2,798 Cr at the top"),
            (
                "P/E",
                "the two published figures disagree and no RHP was read: 59.68x pre-issue "
                "with 42.13x post-issue (the issue's own disclosure, as reported), against "
                "≈59.7x pre-issue with ≈83.5x post-issue (chanakyanipothi). A post-issue "
                "multiple below the pre-issue one cannot follow from adding fresh shares to "
                "the same earnings, so at least one of the pairs is built on a different "
                "earnings base. Expensive on either reading",
            ),
            ("FY26 PAT", "≈ ₹33.5 Cr (inferred from EPS ₹3.72 × 9 Cr shares — not confirmed)"),
            ("business", "transmission gears for tractors, construction equipment, EVs, locomotives, windmills"),
            ("use of proceeds", "debt repayment and capex; ₹282.19 Cr of a ₹326.42 Cr machinery package not yet contracted"),
        ),
        gmp="₹5 (9-Dec 16:02; unchanged)",
        gmp_pct=2.25,
        expected="~−0.4%",
        book="0.21x at 9-Dec 17:06 (day-2 close) — QIB 0.54x · NII 0.03x · retail 0.10x; closes today",
        flags=(
            ("⚠ day-2 book 0.21x — NII 0.03x and retail 0.10x after two full days", "fail"),
            ("premium ₹5 = 2.25% → ~−0.4% after the haircut", "fail"),
            ("82% fresh — ₹800 Cr of ₹975 Cr", "pass"),
            ("anchor book ₹292.50 Cr", "pass"),
        ),
        note=(
            milestone_e.note
            + " <strong>10 Dec: two days gone and the book has barely moved &mdash; 0.17x &rarr; "
            "<b>0.21x</b>.</strong> <b>NII 0.03x, retail 0.10x</b>, with QIB flat at 0.54x. "
            "Premium unchanged at <b>&#8377;5 (2.25%, ~&minus;0.4%)</b>. <b>It shuts today</b>, so "
            "an entire book has to arrive in one session for the issue to be covered; that does "
            "happen, and this page has said so three times this week, but <b>SKIP does not depend "
            "on the book</b> &mdash; there is no expected gain in the premium. Allotment 11 "
            "December." + _read
        ),
    )

    tmc = replace(
        tmc_e,
        call="CLOSED at 3.50x — premium flat at ₹5 (~−1.8%); lists 15 December",
        gmp="₹5 (9-Dec 16:02; unchanged)",
        note=(
            tmc_e.note
            + " <strong>10 Dec:</strong> premium unchanged at <b>&#8377;5 (0.78%, "
            "~&minus;1.8%)</b>. Nothing applied for; <b>lists 15 December</b>, the same day as "
            "Mehta." + _read
        ),
    )

    integris = replace(
        integris_e,
        call="LISTS TOMORROW — premium ₹4 → ₹3 (~−2.0%) on a final 1.97x book; nothing was applied for",
        gmp="₹3 (9-Dec 16:02; was ₹4)",
        gmp_pct=0.63,
        expected="~−2.0%",
        note=(
            integris_e.note
            + " <strong>10 Dec:</strong> the premium kept falling, <b>&#8377;4 &rarr; &#8377;3 "
            "(0.63%, ~&minus;2.0%)</b>. <b>It lists tomorrow, 11 December</b>, alongside "
            "Travelstack and Balajee &mdash; three issues whose expected gains this page puts at "
            "~&minus;2.0%, &minus;6.6% and nil. Nothing was applied for in any of them, so "
            "tomorrow is three free readings of the haircut at the bottom of its range." + _read
        ),
    )

    travelstack = replace(
        travelstack_e,
        call="LISTS TOMORROW — closed undersubscribed at 0.96x with no premium; the measured zero-premium outcome is −6.6%",
        gmp="nil (9-Dec 16:02; no print)",
        note=(
            travelstack_e.note
            + " <strong>10 Dec:</strong> still <b>no premium printed</b>. <b>It lists tomorrow, "
            "11 December</b>, as the only issue this fortnight that failed to get its book covered "
            "(0.96x). The measured base rate for a zero-premium listing is <b>&minus;6.6% on "
            "average, above issue about 29% of the time</b> &mdash; that is a distribution, not a "
            "forecast, and tomorrow is one draw from it. AVOID stood; nothing was applied for." + _read
        ),
    )

    matangi = replace(
        matangi_e,
        call="GRADED — a 218.26x book listed flat: ₹172 on NSE, ₹173 on BSE (+0.58%), then the 5% upper circuit",
        tone="warn",
        book="final 218.26x — QIB 166.19x · NII 527.15x · retail 115.63x",
        flags=(
            ("listed ₹172.00 NSE (flat) and ₹173.00 BSE (+0.58%) against issue ₹172", "warn"),
            ("hit the 5% upper circuit at ₹180.60 after listing", "pass"),
            ("⚠ a 218.26x book — NII 527.15x — produced a flat open", "fail"),
            ("⚠ the last premium print was ₹13 (7.56% → ~+5.0%); the open was +0.0%", "fail"),
        ),
        note=(
            matangi_e.note
            + " <strong>10 Dec: the outcome is read, two sessions late, and it is the most "
            "useful one on the page.</strong> It listed on 8 December at <b>&#8377;172 on NSE "
            "&mdash; exactly the issue price &mdash; and &#8377;173 on BSE (+0.58%)</b>, then ran "
            "to the 5% upper circuit at &#8377;180.60. <b>The book was 218.26x</b> (NII 527.15x, "
            "retail 115.63x). <b>Subscription predicted nothing.</b> The last premium print was "
            "&#8377;13, which this page would have turned into ~+5.0%, and the open was flat; the "
            "haircut was wrong by about five points in the direction that costs money. That is "
            "worth more than the two it got right yesterday: <b>the method&rsquo;s error band is "
            "real and this is what living in it looks like.</b> Nothing was applied for." + _read
        ),
    )

    balajee = replace(
        balajee_e,
        call="LISTS TOMORROW — final 2.61x, no premium; SKIP stood and nothing was applied for",
        note=(
            balajee_e.note
            + " <strong>10 Dec:</strong> <b>lists tomorrow, 11 December.</b> Premium still nil." + _read
        ),
    )

    return [
        encube,
        mehta,
        lalbaba,
        socialworth,
        milestone,
        veritas,
        incred,
        atomberg,
        oyo,
        gvf,
        monomark,
        swara,
        matangi,
        integris,
        travelstack,
        balajee,
        tmc,
        foodlink_e,
        mahanadi_e,
        siddhivinayak_e,
    ]


IPOS_2026_12_10 = _for_dec_10()

LEAD_DEC_10 = (
    "<strong>10 December &mdash; written on 9 December&rsquo;s evening boards, for a session "
    "with six mainboard issues live at once.</strong> Premiums are investorgain rows stamped "
    "<b>9-Dec 15:54&ndash;16:02</b>; subscription figures are the <b>9-Dec 17:06&ndash;17:41</b> "
    "day close. <strong>Encube lists today</strong> on a final 85.96x book (QIB 237.95x) with the "
    "premium at <b>&#8377;223 = 33.94%, ~+31.3%</b> &mdash; far outside the haircut&rsquo;s own "
    "spread, and nothing was applied for. "
    "<strong>Two listings are graded, and a third that this page ducked twice.</strong> "
    "<b>Monomark</b> opened <b>+18.46% on NSE and +24.0% on BSE</b> against an expected ~+17.0%; "
    "<b>Swara Baby</b> opened <b>flat on BSE, +0.99% on NSE</b> and fell through issue to "
    "&minus;1.33% against an expected ~&minus;1.4%. Both calls were right to within a point and a "
    "half. <strong>&#9888; Matangi is the one that matters.</strong> Its outcome had gone unread "
    "for two sessions; it listed on 8 December <b>flat at &#8377;172 on NSE</b> on a "
    "<b>218.26x</b> book, against a last premium print this page would have read as ~+5.0%. "
    "<b>The haircut was wrong by five points, in the direction that costs money</b>, and a 218x "
    "book predicted nothing at all. "
    "<strong>Mehta Hitech is still the one APPLY, and it is now the strongest card on the "
    "board.</strong> The day-2 book went <b>1.31x &rarr; 5.81x</b> &mdash; NII 13.67x, retail "
    "5.04x, QIB 1.58x &mdash; while the premium held at <b>&#8377;24 (~+7.4%)</b>. One retail lot, "
    "listing-day sell. <b>Bidding shuts today</b>, so this is the last card that can change it. "
    "<strong>Two issues open today, and they split on price.</strong> <b>Lalbaba</b> has the "
    "larger premium, &#8377;50.5 &rarr; <b>&#8377;55 (~+10.4%)</b>, and the harder valuation: "
    "~<b>70x</b> post-issue FY26 earnings. <b>Social Worth</b> is the cheaper issue at ~<b>20x</b> "
    "FY26 EPS but has <b>no expected gain</b> in its premium (&#8377;7, ~+1.3%) and an unread "
    "lending book. <b>Both are WATCH; neither has an apply-as.</b> "
    "<strong>&#9888; Three thin books.</strong> <b>Milestone Gears closes today at 0.21x</b> after "
    "two full days &mdash; NII 0.03x. <b>Veritas</b> printed <b>0.05x</b> on day 1, the thinnest "
    "on the board, despite the most defensible valuation here (13.33&ndash;14.05x against a 15.54x "
    "peer average). <b>InCred</b> printed <b>0.36x</b>. All three are SKIP <em>on the premium</em>, "
    "not on the book &mdash; this page has misread a mid-bid book as a verdict three times in a "
    "week and will not do it a fourth time. "
    "<strong>Gujarat Victory closed at 2.98x</strong>: the book cleared in the end, the premium "
    "collapsed &#8377;5.5 &rarr; <b>&#8377;1</b>, down 95% from &#8377;19. The two halves of the "
    "condition split, and the listing will settle which was live. <b>Atomberg</b> held "
    "&#8377;26 (~+17.9%) through a full session &mdash; anchor book today, opens tomorrow, still "
    "WATCH on a 68% OFS and an unread P&amp;L. <b>OYO</b> slipped to &#8377;0.2: no call. "
    "<strong>Tomorrow, 11 December, three issues list</strong> with expected gains of "
    "~&minus;2.0% (Integris), nil/&minus;6.6% (Travelstack) and nil (Balajee). Nothing was applied "
    "for in any of them. "
    "<strong>Not carried as cards:</strong> <b>Vishwas Refoils</b> (BSE SME) lists today on a final "
    "9.65x; three SME issues closed yesterday &mdash; Cloud Interiors <b>21.14x</b>, Shreyas "
    "Fabtech 7.69x, Yogiraj Powertech 1.75x; three more are bidding (Aditya Creative 0.49x, Mother "
    "Agri 0.63x, Sobo Films 0.00x on day 1). <b>Svatantra Microfin</b> is still on the mainboard "
    "list with <b>no band, no dates and no premium</b>. "
    "<strong>&#9888; The auto-generated board above says no mainboard IPO is open or upcoming. It "
    "is wrong for the sixth session running</strong> &mdash; on a day when one issue lists, two "
    "shut, two open and two run day 2. The upstream source refused twice during this "
    "report&rsquo;s own build, which is why every figure on this card was read by hand."
)

FOOTNOTE_DEC_10 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped <b>9-Dec "
    "15:54&ndash;16:02</b>; investorgain live subscription board, read at the <b>9-Dec "
    "17:06&ndash;17:41</b> close (Mehta 5.81x, Milestone 0.21x, Veritas 0.05x and InCred 0.36x at "
    "17:06; Gujarat Victory 2.98x and Cloud Interiors 21.14x at 17:40; Shreyas Fabtech 7.69x at "
    "17:41). Listing outcomes for Monomark, Swara and Matangi from Business Standard, Upstox, "
    "Outlook Money, Groww and Kotak Neo, 8&ndash;9 Dec. Band, lot, size and structure for Lalbaba, "
    "Social Worth, Veritas, InCred and Milestone from Chittorgarh&rsquo;s per-issue pages and the "
    "issues&rsquo; own filings as reported by zeebiz, ipowatch, ipoji and Equentis; <b>no RHP was "
    "read in full</b>. "
    "<strong>Haircut applied, and said:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Encube 33.94% &rarr; ~+31.3%; Atomberg 20.47% &rarr; ~+17.9%; Lalbaba "
    "13.03% &rarr; ~+10.4%; Mehta 10.00% &rarr; ~+7.4%; Social Worth 3.91% &rarr; ~+1.3%; "
    "Milestone 2.25% &rarr; ~&minus;0.4%; InCred 1.54% &rarr; ~&minus;1.1%; OYO 1.54% &rarr; "
    "~&minus;1.1%; Veritas 0.85% &rarr; ~&minus;1.8%; TMC 0.78% &rarr; ~&minus;1.8%; Gujarat "
    "Victory 0.66% &rarr; ~&minus;1.9%; Integris 0.63% &rarr; ~&minus;2.0%; Travelstack nil &rarr; "
    "the measured zero-premium outcome, <b>&minus;6.6%</b>. Anything between ~&minus;1% and ~+2% "
    "is treated as no expected gain. "
    "<strong>How the method did this week, stated in full.</strong> Three listings can now be "
    "graded against what this page expected. <b>Monomark: expected ~+17.0%, opened +18.46% "
    "(NSE).</b> <b>Swara: expected ~&minus;1.4%, opened +0.99% (NSE) and traded to "
    "&minus;1.33%.</b> <b>Matangi: the last premium implied ~+5.0%, it opened flat.</b> Two close, "
    "one wrong by five points &mdash; and the wrong one had the largest book of the three at "
    "218.26x, which is the clearest evidence this page has that <b>subscription multiples do not "
    "forecast listing gains</b> and that the haircut&rsquo;s error band is wider than the haircut. "
    "<strong>What is final and what is not:</strong> Encube 85.96x, Monomark 139.82x, Swara 0.70x, "
    "Matangi 218.26x, Travelstack 0.96x, Integris 1.97x, TMC 3.50x, Balajee 2.61x and Gujarat "
    "Victory 2.98x are <b>finals</b>. Mehta 5.81x, Milestone 0.21x, Veritas 0.05x and InCred 0.36x "
    "are <b>day-1 or day-2 closes, not finals</b>. <strong>Odds are judgements</strong>, except "
    "the zero-premium rate (&minus;6.6% average, above issue 29% of the time), which is measured."
)


def _for_dec_10_0930() -> list[IPO]:
    """10 December, 09:30 open-slot pass over the 9-Dec-evening cards.

    Premiums re-read from the investorgain board stamped 10-Dec 08:37
    (Svatantra 05:55). Three moved: Lalbaba 55 -> 65, Atomberg 26 -> 29,
    Encube 223 -> 213. No subscription figure is newer than the 9-Dec
    17:06 day close -- bidding on the two openers starts at 10:00 -- so
    the books are carried and said to be carried. Derived with
    dataclasses.replace so no card is rewritten by hand and drifts."""
    from dataclasses import replace

    def upd(ipo, **kw):
        extra = kw.pop("extra", "")
        out = replace(ipo, **kw)
        return replace(out, note=out.note + extra) if extra else out

    out = []
    for i in IPOS_2026_12_10:
        n = i.name
        if n.startswith("Encube"):
            i = upd(
                i,
                call="LISTS TODAY (~10:00) — final 85.96x, QIB 237.95x; premium ₹223 → ₹213 (~+29.8%). Nothing was applied for",
                gmp="₹213 (10-Dec 08:37; was ₹223)",
                gmp_pct=32.42,
                expected="~+29.8%",
                extra=(
                    " <strong>10 Dec 09:30 read.</strong> Premium <b>&#8377;213 = 32.42%, "
                    "~+29.8% after the haircut</b>, down &#8377;10 overnight and ahead of "
                    "the listing print. Not applied for; nothing to do. The listing price "
                    "will be graded on the next page."
                ),
            )
        elif n.startswith("Lalbaba"):
            i = upd(
                i,
                call="WATCH — opens today; premium ₹55 → ₹65 (~+12.8%), but still ~70x post-issue earnings",
                gmp="₹65 (10-Dec 08:37; was ₹55)",
                gmp_pct=15.40,
                expected="~+12.8%",
                book="opens today — bidding starts 10:00; no figure read",
                extra=(
                    " <strong>10 Dec 09:30 read.</strong> The premium rose again, "
                    "<b>&#8377;55 &rarr; &#8377;65 (15.40%, ~+12.8% after the haircut)</b> "
                    "&mdash; &#8377;36 in three sessions from &#8377;29. The thing held "
                    "against it, ~70x post-issue FY26 earnings, has not moved. "
                    "<b>No apply-as until the day-1 book exists</b>; if it is taken at all it is a "
                    "listing-day sell. The premium has risen into the open on every read so far; "
                    "premiums that rise into an opening are also the ones that fall back on it."
                ),
            )
        elif n.startswith("Atomberg"):
            i = upd(
                i,
                gmp="₹29 (10-Dec 08:37; was ₹26)",
                gmp_pct=22.83,
                expected="~+20.2%",
                call="WATCH — anchor book today; premium ₹26 → ₹29 (~+20.2%); the 68% OFS and the unread P&L still block an apply-as",
                extra=(
                    " <strong>10 Dec 09:30 read.</strong> Premium <b>&#8377;29 = 22.83%, "
                    "~+20.2% after the haircut</b>, now the largest on the board with Encube "
                    "listing. Anchor book is today; bidding 11&ndash;15 Dec. Still no profit "
                    "figure read here, so still no apply-as."
                ),
            )
        elif n.startswith("OYO"):
            i = upd(
                i,
                gmp="₹0.6 (10-Dec 08:30; was ₹0.2)",
                gmp_pct=4.62,
                expected="~+2.0% — on a ₹0.6 premium, inside the error band",
                extra=" <strong>10 Dec 09:30 read.</strong> Premium &#8377;0.6 on &#8377;13 (4.62%). Sixty paise is not a signal. Still no call.",
            )
        elif n.startswith("Gujarat"):
            i = upd(i, gmp="₹0.5 (10-Dec 08:37; was ₹1)", gmp_pct=0.33, expected="~−2.3%")
        elif n.startswith("Integris"):
            i = upd(i, gmp="₹4 (10-Dec 08:37; was ₹3)", gmp_pct=0.85, expected="~−1.8%")
        elif n.startswith("TMC"):
            i = upd(i, gmp="₹4 (10-Dec 08:37; was ₹5)", gmp_pct=0.62, expected="~−2.0%")
        elif n.startswith("Mehta"):
            i = upd(
                i,
                gmp="₹24 (10-Dec 08:37; unchanged)",
                extra=(
                    " <strong>10 Dec 09:30 read.</strong> Premium unchanged at <b>&#8377;24 "
                    "(10.00%, ~+7.4%)</b>. The latest book on any board is still the "
                    "<b>9-Dec 17:06 day-2 close, 5.81x</b>, <em>not</em> today&rsquo;s; "
                    "bidding shuts at 17:00 and the final will be read after it. Apply stands: "
                    "one retail lot, sell on listing 15 Dec."
                ),
            )
        elif n.startswith(("Social", "Milestone", "Veritas", "InCred")):
            i = upd(i, gmp=i.gmp.split(" (")[0] + " (10-Dec 08:37; unchanged)")
        out.append(i)
    return out


IPOS_2026_12_10_0930 = _for_dec_10_0930()

LEAD_DEC_10_0930 = (
    "<strong>10 December, 09:30 &mdash; the open-slot read over last night&rsquo;s page.</strong> "
    "Premiums are re-read from the investorgain board stamped <b>10-Dec 08:37</b>; "
    "<b>no subscription figure is newer than the 9-Dec 17:06 day close</b>, because bidding on "
    "today&rsquo;s two openers starts at 10:00. Every book quoted below is a carried "
    "day-close, not an intraday and not a final. "
    "<strong>Three premiums moved.</strong> <b>Lalbaba &#8377;55 &rarr; &#8377;65</b> (15.40%, "
    "~+12.8%): the largest premium among the issues still to open or bid, and still ~70x "
    "post-issue earnings &mdash; WATCH, no apply-as. <b>Atomberg &#8377;26 &rarr; &#8377;29</b> "
    "(22.83%, ~+20.2%), anchor book today, still WATCH on a 68% OFS and an unread P&amp;L. "
    "<b>Encube &#8377;223 &rarr; &#8377;213</b> (32.42%, ~+29.8%) ahead of its listing; nothing "
    "was applied for. "
    "<strong>Mehta Hitech is unchanged and is still the one APPLY:</strong> &#8377;24 "
    "(~+7.4%), one retail lot, listing-day sell, and it closes at 17:00 today &mdash; the "
    "5.81x is yesterday&rsquo;s close. Social Worth (&#8377;7, ~+1.3%), Milestone (&#8377;5), "
    "Veritas (&#8377;3) and InCred (&#8377;2) are unchanged; Milestone closes today at a 0.21x "
    "day-2 book. "
    "<strong>&#9888; The auto-generated board above still says no mainboard IPO is open.</strong> "
    "It is wrong again; every figure on this card was read by hand. The remaining cards are "
    "carried from the 9-Dec-evening page unchanged except where they say otherwise."
)

FOOTNOTE_DEC_10_0930 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped "
    "<b>10-Dec 08:37</b> (OYO 08:30; Svatantra 05:55, no band or premium); investorgain "
    "subscription board, last stamp <b>9-Dec 17:06</b> &mdash; a day close, not intraday, not "
    "final. <strong>Haircut applied:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87), and the spread around it is wider than the haircut. Encube 32.42% "
    "&rarr; ~+29.8%; Atomberg 22.83% &rarr; ~+20.2%; Lalbaba 15.40% &rarr; ~+12.8%; Mehta "
    "10.00% &rarr; ~+7.4%; Social Worth 3.91% &rarr; ~+1.3%. Matangi (218.26x book, flat "
    "listing) stays the standing evidence that subscription multiples do not forecast listing "
    "gains. <strong>Odds are judgements</strong>, except the zero-premium rate (&minus;6.6% "
    "average, above issue 29% of the time), which is measured."
)


def _for_dec_11() -> list[IPO]:
    """11 December, written overnight on the 10-Dec closing boards.

    Premiums from the investorgain board stamped 10-Dec 23:35-23:37;
    books from the 10-Dec 17:06 day close (17:54 for the two that shut).
    Grades Encube's listing against the ~+29.8% this page expected.
    Derived with dataclasses.replace off the 10-Dec 09:30 cards so no card
    is rewritten by hand and drifts."""
    from dataclasses import replace

    def upd(ipo, **kw):
        extra = kw.pop("extra", "")
        out = replace(ipo, **kw)
        return replace(out, note=out.note + extra) if extra else out

    out = []
    for i in IPOS_2026_12_10_0930:
        n = i.name
        if n.startswith("Encube"):
            i = upd(
                i,
                call="GRADED — listed ₹945 on NSE (+43.84%) and ₹950 on BSE (+44.60%) against an expected ~+29.8%. Nothing was applied for",
                tone="pass",
                gmp="₹213 (10-Dec 09:37 — the board stopped at listing)",
                expected="~+29.8% expected · +43.8% actual",
                extra=(
                    " <strong>11 Dec grade.</strong> <b>Listed &#8377;945 on NSE (+43.84%) and "
                    "&#8377;950 on BSE (+44.60%)</b> against a &#8377;657 issue, then traded "
                    "&#8377;908&ndash;&#8377;972 on NSE through the morning. <b>The haircut "
                    "expected ~+29.8%; the listing beat it by about fourteen points</b> &mdash; "
                    "the premium understated this one, the opposite of its usual error. "
                    "A 237.95x QIB book on a pure offer-for-sale is the shape that has "
                    "listed strongest on these pages. Nothing was applied for, so nothing was "
                    "earned; the grade is recorded so the haircut is judged on its misses in "
                    "both directions."
                ),
            )
        elif n.startswith("Mehta"):
            i = upd(
                i,
                call="APPLIED-FOR CALL STOOD — closed at 83.03x FINAL (NII 227.90x); premium ₹24 → ₹21 (~+6.2%); allotment today, listing 15 Dec",
                gmp="₹21 (10-Dec 23:37; was ₹24)",
                gmp_pct=8.75,
                expected="~+6.2%",
                book="FINAL 83.03x — QIB 65.14x · NII 227.90x · retail 35.41x (10-Dec 17:54)",
                extra=(
                    " <strong>11 Dec read.</strong> The book went <b>5.81x &rarr; 83.03x on the "
                    "last day</b>, NII 227.90x, retail 35.41x. At 35x retail one lot is roughly a "
                    "one-in-thirty-five chance of allotment. The premium <i>fell</i> &#8377;3 into "
                    "the close &mdash; a fourteen-fold jump in the book bought no extra premium, "
                    "which is Matangi&rsquo;s lesson again. Allotment is today; if a lot is "
                    "allotted, the plan is a listing-day sell on 15 Dec."
                ),
            )
        elif n.startswith("Milestone"):
            i = upd(
                i,
                call="CLOSED at 1.06x FINAL — cleared by a QIB book of 2.87x; premium ₹5 → ₹1 (~−2.2%). SKIP stood",
                gmp="₹1 (10-Dec 23:37; was ₹5)",
                gmp_pct=0.45,
                expected="~−2.2%",
                book="FINAL 1.06x — QIB 2.87x · NII 0.31x · retail 0.34x (10-Dec 17:54)",
            )
        elif n.startswith("Lalbaba"):
            i = upd(
                i,
                call="WATCH — day-1 book 0.41x, premium ₹65 → ₹83 (~+17.1%); still ~70x post-issue earnings",
                gmp="₹83 (10-Dec 23:37; was ₹65)",
                gmp_pct=19.67,
                expected="~+17.1%",
                book="day 1 0.41x — QIB 0.06x · NII 0.65x · retail 0.51x (10-Dec 17:06)",
                extra=(
                    " <strong>11 Dec read.</strong> Premium up again, <b>&#8377;65 &rarr; "
                    "&#8377;83</b>, &#8377;54 in four sessions, on a day-1 book of 0.41x with "
                    "institutions at 0.06x. <b>The premium is running far ahead of the "
                    "book</b>, and the valuation has not moved. Still WATCH; closes 14 Dec."
                ),
            )
        elif n.startswith("Social"):
            i = upd(
                i,
                call="SKIP — day-1 book 0.32x (NII 0.01x); premium ₹7 → ₹2 (~−1.5%)",
                tone="fail",
                gmp="₹2 (10-Dec 23:37; was ₹7)",
                gmp_pct=1.12,
                expected="~−1.5%",
                book="day 1 0.32x — QIB 1.05x · NII 0.01x · retail 0.04x (10-Dec 17:06)",
            )
        elif n.startswith("Veritas"):
            i = upd(
                i,
                call="SKIP — closes today; day-2 book 0.32x, premium ₹3 (~−1.8%)",
                book="day 2 0.32x — QIB 1.00x · NII 0.04x · retail 0.06x (10-Dec 17:06)",
                gmp="₹3 (10-Dec 23:37; unchanged)",
            )
        elif n.startswith("InCred"):
            i = upd(
                i,
                call="SKIP — closes today; day-2 book 0.71x, premium ₹2 → ₹1.25 (~−1.6%)",
                gmp="₹1.25 (10-Dec 23:37; was ₹2)",
                gmp_pct=0.96,
                expected="~−1.6%",
                book="day 2 0.71x — QIB 2.19x · NII 0.15x · retail 0.13x (10-Dec 17:06)",
            )
        elif n.startswith("Atomberg"):
            i = upd(
                i,
                call="WATCH — opens today; premium ₹29 → ₹40 (~+28.9%); the 68% OFS and the unread P&L still block an apply-as",
                gmp="₹40 (10-Dec 23:37; was ₹29)",
                gmp_pct=31.50,
                expected="~+28.9%",
                book="opens today — no figure read",
                extra=(
                    " <strong>11 Dec read.</strong> Premium <b>&#8377;29 &rarr; &#8377;40 "
                    "(31.50%, ~+28.9%)</b>, the largest on the board. That is not a reason to "
                    "apply without the profit figure, which this page has still not read. "
                    "Bidding 11&ndash;15 Dec."
                ),
            )
        elif n.startswith("OYO"):
            i = upd(i, gmp="₹0.6 (10-Dec 23:35; unchanged)", book="opens today — no figure read")
        elif n.startswith("Integris"):
            i = upd(
                i,
                call="LISTS TODAY — premium ₹4 → ₹12 (~−0.1%) on a final 1.97x book; nothing was applied for",
                gmp="₹12 (10-Dec 23:37; was ₹4)",
                gmp_pct=2.54,
                expected="~−0.1%",
            )
        elif n.startswith("TMC"):
            i = upd(
                i,
                call="LISTS TODAY — premium ₹4 → ₹14 (~−0.4%) on a final 3.50x book; nothing was applied for",
                dates="opened 4 Dec · closed 8 Dec · allotment 9 Dec · listing 11 Dec",
                gmp="₹14 (10-Dec 23:37; was ₹4)",
                gmp_pct=2.18,
                expected="~−0.4%",
                extra=(
                    " <strong>11 Dec correction.</strong> The 10-Dec card said this lists on "
                    "15 December. The board&rsquo;s own listing column reads <b>11 Dec</b>, "
                    "with its two batch-mates, and the earlier date is withdrawn."
                ),
            )
        elif n.startswith("Travelstack"):
            i = upd(i, call="LISTS TODAY — closed undersubscribed at 0.96x with no premium; nothing was applied for")
        elif n.startswith("Shree Balajee"):
            i = upd(i, call="LISTS TODAY (NSE Emerge) — final 2.61x, no premium; SKIP stood")
        elif n.startswith("Gujarat"):
            i = upd(i, gmp="₹0.5 (10-Dec 23:37; unchanged)")
        # Inherited notes put "now" beside a price; each print is dated on its
        # own card, so the word is dropped rather than left to read as live.
        for old, new in (
            ("&#8377;15, now <b>&#8377;13", "&#8377;15, then <b>&#8377;13"),
            ("investorgain now reads <b>₹15</b>", "investorgain read <b>₹15</b>"),
            ("the premium has now held at <b>&#8377;18</b>", "the premium had held at <b>&#8377;18</b>"),
            ("~+20.2% after the haircut</b>, now the largest", "~+20.2% after the haircut</b>, then the largest"),
        ):
            i = replace(i, note=i.note.replace(old, new))
        if i.band:
            i = replace(i, band=i.band.replace(" — now on ", " — on "))
        out.append(i)
    return out


IPOS_2026_12_11 = _for_dec_11()

LEAD_DEC_11 = (
    "<strong>11 December, written overnight on the 10-Dec closing boards.</strong> "
    "Premiums from the investorgain board stamped <b>10-Dec 23:37</b>; books from the "
    "<b>10-Dec 17:06</b> day close, and <b>17:54</b> for the two issues that shut. "
    "<strong>Encube is graded:</strong> it listed <b>&#8377;945 on NSE (+43.84%)</b> and "
    "&#8377;950 on BSE against the ~+29.8% this page expected. The haircut was about fourteen "
    "points too cautious, and nothing was applied for. "
    "<strong>Mehta Hitech closed at 83.03x</strong> (NII 227.90x, retail 35.41x), up from 5.81x "
    "the day before, while its premium <i>fell</i> &#8377;24 &rarr; &#8377;21 (~+6.2%). "
    "Allotment is today and listing is 15 Dec. "
    "<strong>Four issues list today</strong>: three on the main board, Integris (&#8377;12, "
    "~&minus;0.1%), TMC Transformers (&#8377;14, ~&minus;0.4%) and Travelstack (no premium, "
    "0.96x), and Shree Balajee on NSE Emerge. Nothing was applied for in any of them. The 10-Dec card dated TMC&rsquo;s listing to 15 Dec, and that "
    "date is corrected here. "
    "<strong>Two issues open today</strong>: Atomberg, whose premium went &#8377;29 &rarr; "
    "&#8377;40 (~+28.9%), stays WATCH on an unread P&amp;L, and OYO stays at &#8377;0.6 with "
    "no call. Lalbaba&rsquo;s premium rose to &#8377;83 on a day-1 book of 0.41x, which is "
    "WATCH. Social Worth&rsquo;s premium fell to &#8377;2 and the call moves to SKIP. Veritas "
    "(0.32x) and InCred (0.71x) close today as SKIPs. "
    "<strong>&#9888; The auto-generated board above still says no mainboard IPO is "
    "open.</strong> It is wrong for a seventh session. Every figure on these cards was read "
    "by hand."
)

FOOTNOTE_DEC_11 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped "
    "<b>10-Dec 23:35&ndash;23:37</b>; investorgain subscription board, <b>10-Dec 17:06</b> "
    "(Mehta and Milestone finals 17:54). Encube&rsquo;s listing prices are from the exchange "
    "debut reports of 10 Dec (NSE &#8377;945, BSE &#8377;950). "
    "<strong>Haircut applied:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87). Atomberg 31.50% &rarr; ~+28.9%; Lalbaba 19.67% &rarr; ~+17.1%; "
    "Mehta 8.75% &rarr; ~+6.2%. Encube is the latest miss: it was expected at ~+29.8% and "
    "listed at +43.8%. The spread around the haircut is wider than the haircut itself. "
    "<strong>The odds are judgements</strong>, except the zero-premium rate, which is measured "
    "(&minus;6.6% average, above issue 29% of the time)."
)


def _for_dec_11_0930() -> list[IPO]:
    """11 December, 09:30 open-slot pass over the overnight cards.

    Premiums re-read from the investorgain board stamped 11-Dec 08:37:
    every one is unchanged from 10-Dec 23:37. Books are the 10-Dec 17:06
    day close -- bidding starts 10:00 -- so they are carried and said to
    be carried. What is new is reading: Atomberg's P&L and OYO's earnings,
    both open today, are now read, and Svatantra Microfin has a band.
    Derived with dataclasses.replace so no card is rewritten by hand."""
    from dataclasses import replace

    def upd(ipo, **kw):
        extra = kw.pop("extra", "")
        out = replace(ipo, **kw)
        return replace(out, note=out.note + extra) if extra else out

    out = []
    for i in IPOS_2026_12_11:
        n = i.name
        if n.startswith("Atomberg"):
            i = upd(
                i,
                call="LISTING-ONLY CANDIDATE — opens today; P&L now read: FY26 loss ₹148.88 Cr. Premium ₹40 (~+28.9%). Decide on the day-2 book",
                gmp="₹40 (11-Dec 08:37; unchanged)",
                apply_as="if taken: retail, 1 lot (118 sh ≈ ₹14,986) — decide 14 Dec on the day-2 book",
                horizon="listing day only (18 Dec) — sell on listing",
                book="opens today — bidding starts 10:00; no figure read",
                stats=i.stats + (
                    ("FY26 (restated)", "revenue ₹1,293.8 Cr (+34.8%) · net loss ₹148.88 Cr (FY25 −₹117.41 Cr) · EBITDA −₹33 Cr"),
                    ("H1 FY27", "revenue ₹963.61 Cr (+47.8%) · profit ₹15.9 Cr only after ₹93 Cr exceptional income"),
                    ("valuation", "≈5.4x FY26 revenue; loss-making every year since 2012"),
                    ("odds (judgement)", "about 4 in 5 that it lists above issue; about 1 in 2 that it clears +20%"),
                ),
                extra=(
                    " <strong>11 Dec 09:30 read.</strong> The P&amp;L the overnight page could not "
                    "quote is now read: <b>FY26 revenue &#8377;1,293.8 Cr (+34.8%), net loss "
                    "&#8377;148.88 Cr, wider than FY25&rsquo;s &#8377;117.41 Cr</b>; the H1 FY27 "
                    "profit of &#8377;15.9 Cr exists only because of &#8377;93 Cr of exceptional "
                    "income. Accumulated losses &#8377;688.93 Cr; two e-commerce customers are ~26% "
                    "of revenue. This is not a business to hold. It can still be a listing trade: "
                    "the premium is <b>&#8377;40 = 31.50%, ~+28.9% after the 2.6-point haircut</b>, "
                    "unchanged overnight and the largest on the board. <b>Odds, as judgement: about "
                    "4 in 5 that it lists above issue, about 1 in 2 that it clears +20%.</b> "
                    "<b>No apply-as is given today</b>: the day-2 book (14 Dec) and whether the "
                    "premium survives this morning&rsquo;s gap-down decide it. If taken: one retail "
                    "lot, sold on listing. Sources: multibagg, finology, univest, 11 Dec."
                ),
            )
        elif n.startswith("OYO"):
            i = upd(
                i,
                call="LEAN SKIP — opens today; ₹0.6 premium (~+2.0%) is noise; 23x FY26 profit but ~73x without a ₹678 Cr tax credit",
                tone="warn",
                gmp="₹0.6 (11-Dec 08:31; unchanged)",
                apply_as="nothing",
                horizon="—",
                book="opens today — bidding starts 10:00; anchor ₹1,507 Cr from 32 (LIC, GIC, Khazanah) on 10 Dec",
                stats=(
                    ("valuation", "≈ ₹22,957 Cr (~US$2.5 bn) at the upper band"),
                    ("FY26 (restated)", "revenue ₹9,358 Cr (+49.7%) · profit ₹994.18 Cr incl. ₹677.64 Cr deferred-tax credit · PBT ₹398.93 Cr"),
                    ("multiple", "23.1x reported profit · ~72.6x without the tax credit"),
                    ("quota", "75% QIB · 15% NII · 10% retail"),
                    ("odds (judgement)", "about 1 in 2 that it lists above issue"),
                ),
                extra=(
                    " <strong>11 Dec 09:30 read.</strong> Earnings now read: FY26 profit "
                    "&#8377;994.18 Cr, of which &#8377;677.64 Cr is a deferred-tax credit; "
                    "<b>~72.6x the profit that remains</b>. Debt ~&#8377;8,476 Cr and a Zostel claim "
                    "to up to 7% of the equity. The anchor book was &#8377;1,507 Cr from 32 "
                    "investors led by LIC, GIC and Khazanah. Premium <b>&#8377;0.6 on &#8377;13 "
                    "(4.62%, ~+2.0% after the haircut)</b> &mdash; inside the error band, and close "
                    "to the zero-premium base rate (&minus;6.6% average, above issue 29% of the "
                    "time). <b>Odds, as judgement: about 1 in 2 above issue. LEAN SKIP.</b> "
                    "Sources: Business Standard, theterminal, univest, 7&ndash;10 Dec."
                ),
            )
        elif n.startswith("Lalbaba"):
            i = upd(
                i,
                gmp="₹83 (11-Dec 08:37; unchanged)",
                book="day 1 0.41x — QIB 0.06x · NII 0.65x · retail 0.51x (10-Dec 17:06; day 2 bidding from 10:00, not read)",
                extra=" <strong>11 Dec 09:30 read.</strong> Premium unchanged at &#8377;83 (~+17.1%). No new book figure before 10:00. Still WATCH, no apply-as; closes 14 Dec.",
            )
        elif n.startswith("Mehta"):
            i = upd(
                i,
                gmp="₹21 (11-Dec 08:37; unchanged)",
                extra=" <strong>11 Dec 09:30 read.</strong> Premium unchanged at &#8377;21 (~+6.2%). Allotment is today; check the registrar after it posts. If allotted: sell on listing, 15 Dec.",
            )
        elif n.startswith(("Veritas", "InCred", "Social", "Integris", "TMC", "Gujarat", "Milestone")):
            i = upd(i, gmp=i.gmp.split(" (")[0] + " (11-Dec 08:37; unchanged)")
        out.append(i)

    out.append(
        IPO(
            name="Svatantra Microfin",
            call="NO CALL YET — band set ₹104–110; no premium on the board (₹0); an MFI lender in a stressed cycle at ~12x earnings",
            tone="warn",
            dates="anchor 15 Dec · opens 16 Dec · closes 18 Dec · listing 23 Dec",
            band="₹104–110 · lot 136 ≈ ₹14,960",
            size="₹2,115 Cr",
            split="fresh ₹1,365 Cr (cut from ₹1,500 Cr) + OFS ₹750 Cr (Multiples, Violicina)",
            gmp="₹0 (11-Dec 08:36; none ever posted)",
            gmp_pct=0.0,
            expected="~−6.6% (zero-premium base rate)",
            apply_as="nothing",
            horizon="—",
            book="not open — bidding 16–18 Dec",
            stats=(
                ("valuation", "≈ ₹10,200 Cr post-issue (~US$1.1 bn) · ~0.45x AUM"),
                ("AUM", "≈ ₹22,850 Cr (30 Sep, per DRHP reporting)"),
                ("multiple", "EPS ₹9.13 → ~12x · P/B ~1.87x · RoNW ~15.6% (one review, unverified)"),
                ("use of fresh money", "Tier-1 capital"),
                ("odds (measured base rate)", "a zero premium has listed above issue 29% of the time"),
            ),
            flags=(
                ("no grey-market premium", "warn"),
                ("35% offer for sale", "warn"),
                ("microfinance asset quality not read", "warn"),
            ),
            note=(
                "<strong>New card, 11 Dec 09:30.</strong> Ananya Birla&rsquo;s microfinance lender "
                "set its band overnight: <b>&#8377;104&ndash;110, lot 136, &#8377;2,115 Cr</b> "
                "(&#8377;1,365 Cr fresh for Tier-1 capital, &#8377;750 Cr OFS), 16&ndash;18 Dec, "
                "listing 23 Dec. One review puts it at ~12x earnings against a 14.5x peer average. "
                "<b>The premium is &#8377;0 and has never been anything else</b>; the measured "
                "zero-premium record is &minus;6.6% on average, above issue 29% of the time. "
                "Asset quality (GNPA, write-offs) has not been read here, and in this lending "
                "cycle that is the number that decides it. <b>No call until a premium and the "
                "asset-quality figures exist.</b> Sources: Business Standard, chanakyanipothi, "
                "investorgain, 11 Dec."
            ),
        )
    )
    return out


IPOS_2026_12_11_0930 = _for_dec_11_0930()

LEAD_DEC_11_0930 = (
    "<strong>11 December, 09:30 &mdash; the open-slot read over last night&rsquo;s page.</strong> "
    "Premiums re-read from the investorgain board stamped <b>11-Dec 08:37</b>: <b>none moved</b> "
    "overnight. <b>No subscription figure is newer than the 10-Dec 17:06 day close</b>; bidding "
    "starts at 10:00, so every book below is carried, not intraday and not final. The market opens "
    "into a ~1.4% GIFT Nifty gap-down, and premiums have not yet re-priced for it. "
    "<strong>Atomberg opens today and its P&amp;L is now read:</strong> FY26 net loss "
    "&#8377;148.88 Cr on &#8377;1,293.8 Cr revenue, and H1 FY27 profit only after &#8377;93 Cr of "
    "exceptional income. Premium <b>&#8377;40 (31.50%, ~+28.9%)</b>. It is a LISTING-ONLY "
    "CANDIDATE: about 4 in 5 to list above issue, decided on the 14-Dec day-2 book. If taken, one "
    "retail lot, sold on listing 18 Dec. "
    "<strong>OYO opens today: LEAN SKIP.</strong> Its earnings are 23x reported but ~73x without a "
    "&#8377;678 Cr tax credit, and its &#8377;0.6 premium (~+2.0%) is noise, about 1 in 2. "
    "<strong>Svatantra Microfin is new</strong> (&#8377;104&ndash;110, 16&ndash;18 Dec). Its premium "
    "is zero, so NO CALL. "
    "Lalbaba stays WATCH (&#8377;83, day-1 0.41x). Mehta Hitech&rsquo;s allotment is today. "
    "Veritas and InCred close today as SKIPs. Integris, TMC and Travelstack list today, and "
    "nothing was applied for. "
    "<strong>&#9888; The auto-generated board above still says no mainboard IPO is open.</strong> "
    "That is wrong for an eighth session, so every figure here was read by hand."
)

FOOTNOTE_DEC_11_0930 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped "
    "<b>11-Dec 08:31&ndash;08:37</b>; investorgain subscription board, last stamp <b>10-Dec "
    "17:06</b>, a day close that is neither intraday nor final. Atomberg financials from multibagg, "
    "finology and univest; OYO from Business Standard, theterminal and univest; Svatantra from "
    "Business Standard and chanakyanipothi. <strong>Haircut applied:</strong> 2.6 points off every "
    "premium (295 listings, r&nbsp;=&nbsp;0.87): Atomberg 31.50% &rarr; ~+28.9%; Lalbaba 19.67% "
    "&rarr; ~+17.1%; Mehta 8.75% &rarr; ~+6.2%; OYO 4.62% &rarr; ~+2.0%. The spread around the "
    "haircut is wider than the haircut itself, and Encube beat it by fourteen points yesterday. "
    "<strong>Odds are judgements</strong>, except the zero-premium rate (&minus;6.6% average, above "
    "issue 29% of the time), which is measured."
)

def _for_dec_14() -> list[IPO]:
    """14 December, written on Friday 11 Dec's closing boards for Monday.

    Premiums from the investorgain board stamped 11-Dec 17:28-17:37; books
    from the 11-Dec 17:08 day close (17:50 for the two that shut). Grades
    the three 11-Dec listings against what this page expected, and adds
    the three issues that set terms on Friday. Derived with
    dataclasses.replace off the 11-Dec 09:30 cards so nothing drifts."""
    from dataclasses import replace

    def upd(ipo, **kw):
        extra = kw.pop("extra", "")
        out = replace(ipo, **kw)
        return replace(out, note=out.note + extra) if extra else out

    out = []
    for i in IPOS_2026_12_11_0930:
        n = i.name
        if n.startswith("Atomberg"):
            i = upd(
                i,
                call="LISTING-ONLY CANDIDATE — day-1 book 2.42x (retail 4.94x); premium ₹40 → ₹49 (~+36.0%). Decide today on the day-2 book",
                gmp="₹49 (11-Dec 17:37)",
                gmp_pct=38.58,
                expected="~+36.0%",
                apply_as="if taken: retail, 1 lot (118 sh ≈ ₹14,986) — decide 14 Dec on the day-2 book",
                book="day 1 2.42x — QIB 0.97x · NII 2.74x · retail 4.94x (11-Dec 17:08)",
                extra=(
                    " <strong>14 Dec read.</strong> Day one closed at <b>2.42x: retail 4.94x, "
                    "NII 2.74x, QIB 0.97x</b>. The premium <b>rose from &#8377;40 to &#8377;49 "
                    "(38.58%, ~+36.0% after the haircut)</b> through a session that opened on a "
                    "gap down, the largest on the board. The business case is unchanged: loss-making "
                    "every year, not one to hold. <b>As a listing trade it has strengthened.</b> "
                    "The decision is still taken on the day-2 book today: if the institutional book "
                    "clears and the premium holds, one retail lot, sold on listing 18 Dec. Closes 15 Dec."
                ),
            )
        elif n.startswith("OYO"):
            i = upd(
                i,
                call="SKIP — day-1 book 0.44x (NII 0.15x); premium ₹0.6 → ₹0.4 (~+0.5%), inside the error band",
                tone="fail",
                gmp="₹0.4 (11-Dec 17:30)",
                gmp_pct=3.08,
                expected="~+0.5%",
                book="day 1 0.44x — QIB 0.55x · NII 0.15x · retail 0.52x (11-Dec 17:08)",
                extra=(
                    " <strong>14 Dec read.</strong> Day one closed at <b>0.44x</b>, the "
                    "high-net-worth book at 0.15x. The premium slipped to <b>&#8377;0.4 "
                    "(3.08%, ~+0.5%)</b>. Nothing on Friday argues for the issue. <b>LEAN SKIP "
                    "becomes SKIP.</b> Closes 15 Dec."
                ),
            )
        elif n.startswith("Lalbaba"):
            i = upd(
                i,
                call="WATCH — closes today; day-2 book 1.59x (NII 2.83x, QIB 0.07x); premium ₹85 (~+17.5%), still ~70x earnings",
                gmp="₹85 (11-Dec 17:37)",
                gmp_pct=20.14,
                expected="~+17.5%",
                book="day 2 1.59x — QIB 0.07x · NII 2.83x · retail 1.97x (11-Dec 17:08; closes today)",
                extra=(
                    " <strong>14 Dec read.</strong> Day two closed at <b>1.59x: NII 2.83x, retail "
                    "1.97x, but QIB 0.07x</b>. The premium edged up to <b>&#8377;85 (20.14%, "
                    "~+17.5%)</b>. An institutional book that has barely started on the last day "
                    "is the reason this stays WATCH with no apply-as. <b>It closes today</b>; if the "
                    "QIB book does not fill by the afternoon, the call ends as a SKIP."
                ),
            )
        elif n.startswith("Social"):
            i = upd(
                i,
                call="SKIP — closes today; day-2 book 0.39x (NII 0.05x); premium ₹2 (~−1.5%)",
                gmp="₹2 (11-Dec 17:37)",
                gmp_pct=1.12,
                book="day 2 0.39x — QIB 1.20x · NII 0.05x · retail 0.07x (11-Dec 17:08; closes today)",
                extra=" <strong>14 Dec read.</strong> Day two closed at 0.39x; the premium is &#8377;2 (~&minus;1.5%). SKIP stands; it closes today.",
            )
        elif n.startswith("Veritas"):
            i = upd(
                i,
                call="CLOSED at 1.1x FINAL — cleared by a 3.13x QIB book; premium gone to ₹0. SKIP stood",
                tone="fail",
                gmp="₹0 (11-Dec 17:37)",
                gmp_pct=0.0,
                expected="~−6.6% (zero-premium base rate)",
                book="FINAL 1.1x — QIB 3.13x · NII 0.55x · retail 0.17x (11-Dec 17:50)",
                extra=" <strong>14 Dec read.</strong> Closed at <b>1.1x</b>, carried by the QIB book; retail 0.17x. The premium is now zero. SKIP stood; listing 16 Dec.",
            )
        elif n.startswith("InCred"):
            i = upd(
                i,
                call="CLOSED at 4.5x FINAL — QIB 13.05x; premium ₹1.25 → ₹0.85 (~−2.0%). SKIP stood",
                tone="fail",
                gmp="₹0.85 (11-Dec 17:37)",
                gmp_pct=0.65,
                expected="~−2.0%",
                book="FINAL 4.5x — QIB 13.05x · NII 1.82x · retail 0.91x (11-Dec 17:50)",
                extra=" <strong>14 Dec read.</strong> Closed at <b>4.5x</b> on a 13.05x QIB book; retail did not fill (0.91x). Premium &#8377;0.85 (~&minus;2.0%). SKIP stood; allotment today, listing 16 Dec.",
            )
        elif n.startswith("Mehta"):
            i = upd(
                i,
                gmp="₹21 (11-Dec 17:37; unchanged)",
                extra=" <strong>14 Dec read.</strong> Premium unchanged at &#8377;21 (~+6.2%). Allotment was on 11 Dec; <b>lists tomorrow, 15 Dec</b>. If allotted: sell on listing.",
            )
        elif n.startswith("Milestone"):
            i = upd(i, gmp="₹1 (11-Dec 17:37; unchanged)",
                    extra=" <strong>14 Dec read.</strong> Unchanged at &#8377;1 (~&minus;2.2%); lists 15 Dec. Nothing applied for.")
        elif n.startswith("Gujarat"):
            i = upd(i, call="LISTS TODAY — final 2.98x; premium ₹0.5 (~−2.3%). Nothing was applied for",
                    gmp="₹0.5 (11-Dec 17:37; unchanged)",
                    extra=" <strong>14 Dec read.</strong> Lists today on a &#8377;0.5 premium (~&minus;2.3%). Nothing was applied for.")
        elif n.startswith("TMC"):
            i = upd(
                i,
                call="GRADED — listed ₹700 on NSE (+9.03%) and ₹685 on BSE (+6.71%) against an expected ~−0.4%. Nothing was applied for",
                tone="warn",
                expected="~−0.4% expected · +9.0% actual",
                extra=(
                    " <strong>14 Dec grade.</strong> <b>Listed &#8377;700 on NSE (+9.03%) and "
                    "&#8377;685 on BSE (+6.71%)</b> against a &#8377;642 issue, and rose further in "
                    "early trade. <b>The haircut expected about &minus;0.4%; it missed by nine "
                    "points, the wrong way for a SKIP.</b> A 2.18% premium on a 3.50x book said "
                    "nothing worth having, and it was wrong. Recorded, not explained away. "
                    "Sources: Business Today, Zee Business, 11 Dec."
                ),
            )
        elif n.startswith("Integris"):
            i = upd(
                i,
                call="GRADED — listed ₹480 on NSE (+1.48%) and ₹475 on BSE (+0.42%) against an expected ~−0.1%. Nothing was applied for",
                tone="warn",
                expected="~−0.1% expected · +1.5% actual",
                extra=(
                    " <strong>14 Dec grade.</strong> <b>Listed &#8377;480 on NSE (+1.48%) and "
                    "&#8377;475 on BSE</b> against &#8377;473, then traded above &#8377;500 during "
                    "the day. <b>The listing itself landed within two points of the haircut</b>; "
                    "the day&rsquo;s run afterwards is not something a listing-day call is graded on. "
                    "Sources: Business Today, miscw, Groww, 11 Dec."
                ),
            )
        elif n.startswith("Travelstack"):
            i = upd(
                i,
                call="GRADED — opened ₹173.90 against ₹175 (−0.63%), a flat listing that sold off; no premium had been posted",
                expected="~−6.6% base rate · −0.6% actual",
                extra=(
                    " <strong>14 Dec grade.</strong> <b>Opened at &#8377;173.90 against a "
                    "&#8377;175 issue (&minus;0.63%)</b>, flat on both exchanges, then sold off. "
                    "A zero premium and a 0.96x book pointed below issue, and it went there. "
                    "Nothing was applied for. Sources: Zee Business, univest, 11 Dec."
                ),
            )
        elif n.startswith("Shree Balajee"):
            i = upd(i, call="LISTED 11 DEC (NSE Emerge) — final 2.61x, no premium; SKIP stood; not graded (an SME)")
        out.append(i)

    out.append(
        IPO(
            name="Sillverton Industries",
            call="NO CALL YET — band ₹68–72; no premium on the board; a speciality-paper maker, 40% offer for sale",
            tone="warn",
            dates="anchor 15 Dec · opens 16 Dec · closes 18 Dec · allotment 21 Dec · listing 23 Dec",
            band="₹68–72 · lot 208 ≈ ₹14,976",
            size="₹425 Cr",
            split="fresh ₹255.8 Cr + OFS ₹169.2 Cr (promoters)",
            gmp="none posted (11-Dec 17:34)",
            gmp_pct=0.0,
            expected="~−6.6% (zero-premium base rate)",
            apply_as="nothing",
            horizon="—",
            book="not open — bidding 16–18 Dec",
            stats=(
                ("valuation", "≈ ₹2,023 Cr at the upper band"),
                ("business", "speciality paper, Uttar Pradesh"),
                ("lead manager", "Pantomath Capital Advisors (sole)"),
                ("odds (measured base rate)", "a zero premium has listed above issue 29% of the time"),
            ),
            flags=(
                ("no grey-market premium", "warn"),
                ("40% offer for sale by promoters", "warn"),
                ("financials not read", "warn"),
            ),
            note=(
                "<strong>New card, 14 Dec.</strong> Set terms on Friday: <b>&#8377;68&ndash;72, "
                "lot 208, &#8377;425 Cr</b> (&#8377;255.8 Cr fresh, &#8377;169.2 Cr sold by the "
                "promoters), 16&ndash;18 Dec, listing 23 Dec, about &#8377;2,023 Cr at the top of "
                "the band. <b>No premium has been posted.</b> The financials have not been read "
                "here. <b>No call until a premium and the P&amp;L exist.</b> Sources: Business "
                "Today, chittorgarh, 11 Dec."
            ),
        )
    )
    out.append(
        IPO(
            name="APPL Containers",
            call="NO CALL YET — band ₹774–819 on one source only; no premium; nothing read",
            tone="warn",
            dates="opens 17 Dec · closes 21 Dec · listing 24 Dec (investorgain)",
            band="₹774–819 (one source)",
            size="₹306.72 Cr",
            split="not read",
            gmp="none posted (11-Dec 17:28)",
            gmp_pct=0.0,
            expected="~−6.6% (zero-premium base rate)",
            apply_as="nothing",
            horizon="—",
            book="not open — bidding 17–21 Dec",
            flags=(("terms from a single source", "warn"), ("no grey-market premium", "warn")),
            note=(
                "<strong>New card, 14 Dec.</strong> On the board for 17&ndash;21 Dec at "
                "<b>&#8377;819, &#8377;306.72 Cr</b>; the &#8377;774&ndash;819 band is from one "
                "source only, and the offer structure and financials have not been read. "
                "<b>No call.</b> Sources: investorgain, ipomarket, 11 Dec."
            ),
        )
    )
    out.append(
        IPO(
            name="Anjali LabTech",
            call="NO CALL YET — dated 18–22 Dec on the board, ₹1,225 Cr; no band set",
            tone="warn",
            dates="opens 18 Dec · closes 22 Dec · listing 28 Dec (investorgain; unconfirmed)",
            band="not set",
            size="₹1,225 Cr",
            split="not read",
            gmp="none (11-Dec 11:20)",
            gmp_pct=0.0,
            expected="—",
            apply_as="nothing",
            horizon="—",
            book="not open",
            flags=(("no price band", "warn"),),
            note=(
                "<strong>New card, 14 Dec.</strong> A Surat maker of lab-grown diamonds; the "
                "board dates it 18&ndash;22 Dec at &#8377;1,225 Cr, but <b>no band has been "
                "announced</b> and no other source confirms the dates. <b>No call.</b> Source: "
                "investorgain, 11 Dec."
            ),
        )
    )
    return out


IPOS_2026_12_14 = _for_dec_14()

LEAD_DEC_14 = (
    "<strong>14 December &mdash; written on Friday&rsquo;s closing boards for Monday.</strong> "
    "Premiums from the investorgain board stamped <b>11-Dec 17:28&ndash;17:37</b>; books from the "
    "<b>11-Dec 17:08</b> day close, and 17:50 for the two that shut. Nothing below is intraday. "
    "<strong>Atomberg strengthened:</strong> day one 2.42x (retail 4.94x) and the premium up from "
    "&#8377;40 to <b>&#8377;49 (~+36.0%)</b>. It stays a LISTING-ONLY CANDIDATE, decided on today&rsquo;s "
    "day-2 book; if taken, one retail lot, sold on listing 18 Dec. "
    "<strong>Lalbaba closes today: WATCH</strong> on a 1.59x book whose QIB part is 0.07x; premium "
    "&#8377;85 (~+17.5%). "
    "<strong>OYO is now a SKIP</strong> (0.44x, &#8377;0.4). Social Worth stays SKIP and closes today. "
    "Veritas (1.1x) and InCred (4.5x) closed as SKIPs. Gujarat Victory lists today; Mehta Hitech "
    "and Milestone list tomorrow. "
    "<strong>Graded: TMC listed +9.0% against an expected ~&minus;0.4%, a miss the wrong way for a "
    "SKIP.</strong> Integris listed +1.5% against ~&minus;0.1%; Travelstack opened &minus;0.6%. "
    "<strong>New: Sillverton (&#8377;68&ndash;72, 16&ndash;18 Dec), APPL Containers (17&ndash;21 "
    "Dec) and Anjali LabTech (18&ndash;22 Dec, no band)</strong>, plus Svatantra (16&ndash;18 Dec). "
    "None has a premium, so none has a call. "
    "<strong>&#9888; The auto-generated board above still says no mainboard IPO is open.</strong> "
    "That is wrong, so every figure here was read by hand."
)

FOOTNOTE_DEC_14 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped "
    "<b>11-Dec 17:28&ndash;17:37</b>; investorgain subscription board, <b>11-Dec 17:08</b> for open "
    "issues and <b>17:50</b> for Veritas and InCred&rsquo;s finals. Listings from Business Today, "
    "Zee Business, miscw, univest and Groww, 11 Dec. Sillverton from Business Today and "
    "chittorgarh; APPL Containers from investorgain and ipomarket only. <strong>Haircut "
    "applied:</strong> 2.6 points off every premium (295 listings, r&nbsp;=&nbsp;0.87): Atomberg "
    "38.58% &rarr; ~+36.0%; Lalbaba 20.14% &rarr; ~+17.5%; Mehta 8.75% &rarr; ~+6.2%; OYO 3.08% "
    "&rarr; ~+0.5%. The spread around the haircut is wider than the haircut itself, and TMC beat "
    "it by nine points on Friday. <strong>Odds are judgements</strong>, except the zero-premium "
    "rate (&minus;6.6% average, above issue 29% of the time), which is measured."
)


def _for_dec_15() -> list[IPO]:
    """15 December, written on Monday 14 Dec's closing boards for Tuesday.

    Premiums from the investorgain board stamped 14-Dec 17:59-18:02; books
    from the 14-Dec 17:54-17:56 close. Grades Gujarat Victory's 14-Dec
    listing, carries the two that shut, and adds the three issues that set
    terms on Monday (Carlsberg India, Ujin Pharma, Hotel Polo Towers).
    Derived with dataclasses.replace off the 14-Dec cards."""
    from dataclasses import replace

    def upd(ipo, **kw):
        extra = kw.pop("extra", "")
        out = replace(ipo, **kw)
        return replace(out, note=out.note + extra) if extra else out

    out = []
    for i in IPOS_2026_12_14:
        n = i.name
        if n.startswith("Atomberg"):
            i = upd(
                i,
                call="LISTING-ONLY APPLY — day-2 book 15.74x (QIB 1.08x, retail 30.67x); premium ₹49 → ₹58 (~+43.1%). One retail lot, sell on listing 18 Dec. Closes today",
                tone="pass",
                gmp="₹58 (14-Dec 18:02)",
                gmp_pct=45.67,
                expected="~+43.1%",
                apply_as="retail, 1 lot (118 sh ≈ ₹14,986) — sell on listing 18 Dec",
                horizon="listing day only",
                book="day 2 15.74x — QIB 1.08x · NII 35.30x · retail 30.67x (14-Dec 17:55; closes today)",
                extra=(
                    " <strong>15 Dec read.</strong> Day two closed at <b>15.74x: retail 30.67x, "
                    "NII 35.30x, and the QIB book cleared at 1.08x</b>, which was the test this card "
                    "set on Monday. The premium rose again, <b>&#8377;49 &rarr; &#8377;58 (45.67%, "
                    "~+43.1% after the haircut)</b>. <b>The condition is met: one retail lot, as a "
                    "listing trade only</b>, sold on 18 Dec. The business case has not changed "
                    "(loss-making every year), so nothing here argues for holding past listing. "
                    "<b>Bidding closes today, 15 Dec.</b>"
                ),
            )
        elif n.startswith("OYO"):
            i = upd(
                i,
                call="SKIP — day-2 book 0.87x (NII 0.44x); premium ₹0.25 (~−0.7%). Closes today",
                gmp="₹0.25 (14-Dec 17:59)",
                gmp_pct=1.92,
                expected="~−0.7%",
                book="day 2 0.87x — QIB 0.89x · NII 0.44x · retail 1.46x (14-Dec 17:54; closes today)",
                extra=" <strong>15 Dec read.</strong> Day two closed at <b>0.87x</b>, still short of full on the last morning; premium &#8377;0.25 (~&minus;0.7%). SKIP stands; closes today.",
            )
        elif n.startswith("Lalbaba"):
            i = upd(
                i,
                call="CLOSED at 66.16x FINAL — the QIB book filled on the last day (148.87x); premium ₹88 (~+18.3%). The page carried no apply-as",
                tone="warn",
                gmp="₹88 (14-Dec 18:02)",
                gmp_pct=20.85,
                expected="~+18.3%",
                book="FINAL 66.16x — QIB 148.87x · NII 70.77x · retail 16.92x (14-Dec 17:54)",
                extra=(
                    " <strong>15 Dec read.</strong> The institutional book that stood at 0.07x on "
                    "Friday <b>finished at 148.87x</b>; the issue closed at <b>66.16x</b>. The premium "
                    "is <b>&#8377;88 (20.85%, ~+18.3%)</b>. The card&rsquo;s condition was met only in "
                    "the last hours, and it carried no apply-as, so nothing was taken. Recorded as a "
                    "WATCH that cleared late. Allotment 15 Dec, listing 17 Dec."
                ),
            )
        elif n.startswith("Social"):
            i = upd(
                i,
                call="CLOSED at 2.85x FINAL — QIB 7.30x, retail 0.61x; premium ₹1.8 (~−1.6%). SKIP stood",
                gmp="₹1.8 (14-Dec 18:02)",
                gmp_pct=1.01,
                expected="~−1.6%",
                book="FINAL 2.85x — QIB 7.30x · NII 2.15x · retail 0.61x (14-Dec 17:56)",
                extra=" <strong>15 Dec read.</strong> Closed at <b>2.85x</b> on the QIB book; retail did not fill (0.61x). Premium &#8377;1.8 (~&minus;1.6%). SKIP stood; listing 17 Dec.",
            )
        elif n.startswith("Veritas"):
            i = upd(i, gmp="₹0 (14-Dec 18:02; unchanged)",
                    extra=" <strong>15 Dec read.</strong> Premium still zero. Lists tomorrow, 16 Dec. Nothing applied for.")
        elif n.startswith("InCred"):
            i = upd(i, gmp="₹0.5 (14-Dec 18:02)", gmp_pct=0.38, expected="~−2.2%",
                    extra=" <strong>15 Dec read.</strong> Premium &#8377;0.85 &rarr; &#8377;0.5 (~&minus;2.2%). Lists tomorrow, 16 Dec. Nothing applied for.")
        elif n.startswith("Mehta"):
            i = upd(
                i,
                call="LISTS TODAY — final 83.03x; premium ₹21 → ₹25 (~+7.8%). If allotted: sell on listing",
                gmp="₹25 (14-Dec 18:02)",
                gmp_pct=10.42,
                expected="~+7.8%",
                extra=" <strong>15 Dec read.</strong> The premium rose to <b>&#8377;25 (10.42%, ~+7.8%)</b>. <b>Lists today.</b> If allotted: sell on listing, as the card has said since it closed.",
            )
        elif n.startswith("Milestone"):
            i = upd(i, call="LISTS TODAY — final 1.06x; premium ₹8 (~+1.0%). Nothing was applied for",
                    gmp="₹8 (14-Dec 18:02)", gmp_pct=3.60, expected="~+1.0%",
                    extra=" <strong>15 Dec read.</strong> The premium moved from &#8377;1 to &#8377;8 (3.60%, ~+1.0%) on the eve of listing. Lists today. Nothing applied for.")
        elif n.startswith("Gujarat"):
            i = upd(
                i,
                call="GRADED — listed ₹152 on NSE (0.0%) and ₹151.05 on BSE (−0.63%) against an expected ~−2.3%. Nothing was applied for",
                expected="~−2.3% expected · 0.0% actual",
                extra=(
                    " <strong>15 Dec grade.</strong> <b>Opened at &#8377;152 on NSE, the issue "
                    "price, and &#8377;151.05 on BSE (&minus;0.63%)</b>. The haircut expected about "
                    "&minus;2.3%; <b>it landed about two points better, inside the error band.</b> "
                    "A flat premium said flat, and it was flat. Sources: Business Today, Zee "
                    "Business, Free Press Journal, 14 Dec."
                ),
            )
        elif n.startswith("Sillverton"):
            i = upd(
                i,
                call="NO CALL YET — first premium ₹8 (~+8.5%); anchor book today; financials still not read",
                gmp="₹8 (14-Dec 18:02; first print)",
                gmp_pct=11.11,
                expected="~+8.5%",
                flags=(("40% offer for sale by promoters", "warn"), ("financials not read", "warn")),
                extra=" <strong>15 Dec read.</strong> A premium has appeared: <b>&#8377;8 (11.11%, ~+8.5%)</b>. The P&amp;L is still unread, so still no call. Anchor book today; bidding opens 16 Dec.",
            )
        elif n.startswith("Svatantra"):
            i = upd(
                i,
                call="NO CALL YET — first premium ₹9 (~+5.6%); asset quality still not read; opens 16 Dec",
                gmp="₹9 (14-Dec 18:02; first print)",
                gmp_pct=8.18,
                expected="~+5.6%",
                flags=(("35% offer for sale", "warn"), ("microfinance asset quality not read", "warn")),
                extra=" <strong>15 Dec read.</strong> The first premium ever posted: <b>&#8377;9 (8.18%, ~+5.6%)</b>. The asset-quality figures this card waits on are still unread. Anchor book today; bidding 16&ndash;18 Dec.",
            )
        elif n.startswith("APPL"):
            i = upd(i, call="NO CALL YET — ₹819 issue; first premium ₹18 (~−0.4%); structure and financials not read",
                    gmp="₹18 (14-Dec 18:02; first print)", gmp_pct=2.20, expected="~−0.4%",
                    extra=" <strong>15 Dec read.</strong> First premium &#8377;18 (2.20%, ~&minus;0.4% after the haircut). Still nothing read. Opens 17 Dec.")
        elif n.startswith("Anjali"):
            i = upd(i, gmp="₹203 posted against no price (14-Dec 18:02) — unusable",
                    extra=" <strong>15 Dec read.</strong> The board shows a &#8377;203 premium against a price of zero. With no band announced that figure measures nothing. No call.")
        out.append(i)

    out.append(
        IPO(
            name="Carlsberg India",
            call="NO CALL YET — ₹404–425, ₹3,672.8 Cr, all offer for sale; premium ₹125 (~+26.8%); financials not read",
            tone="warn",
            dates="anchor 16 Dec · opens 17 Dec · closes 21 Dec · allotment 22 Dec · listing 24 Dec",
            band="₹404–425 · lot 35 ≈ ₹14,875",
            size="₹3,672.8 Cr",
            split="OFS only, 8.64 Cr shares by the promoter (South Asian Breweries); no fresh money",
            gmp="₹125 (14-Dec 18:02)",
            gmp_pct=29.41,
            expected="~+26.8%",
            apply_as="nothing yet",
            horizon="—",
            book="not open — bidding 17–21 Dec",
            stats=(
                ("valuation", "≈ ₹24,485 Cr post-issue at the upper band"),
                ("business", "beer; Indian arm of Carlsberg"),
                ("reservation", "QIB 50% · NII 15% · retail 35%"),
                ("lead managers", "Kotak, Citigroup, JPMorgan"),
            ),
            flags=(
                ("100% offer for sale, the company raises nothing", "warn"),
                ("financials not read", "warn"),
            ),
            note=(
                "<strong>New card, 15 Dec.</strong> Set terms on Monday: <b>&#8377;404&ndash;425, "
                "lot 35, &#8377;3,672.8 Cr</b>, entirely sold by the promoter, about &#8377;24,485 Cr "
                "at the top of the band. 17&ndash;21 Dec, listing 24 Dec. <b>The premium is already "
                "&#8377;125 (29.41%, ~+26.8%)</b>, the second-largest on the board. A pure offer for "
                "sale is the parent cashing out; that is not a verdict, but it is the first thing "
                "to weigh. <b>No call until the financials and the day-1 book are read.</b> "
                "Sources: Business Today, Upstox, Kotak Neo, investorgain, 14 Dec."
            ),
        )
    )
    out.append(
        IPO(
            name="Ujin Pharma",
            call="NO CALL YET — ₹145–153, ₹293 Cr; premium ₹5 (~+0.7%), inside the error band",
            tone="warn",
            dates="opens 17 Dec · closes 21 Dec · listing 24 Dec",
            band="₹145–153 · lot 90 ≈ ₹13,770",
            size="₹293.02 Cr",
            split="fresh ₹181.60 Cr + OFS ₹111.42 Cr",
            gmp="₹5 (14-Dec 18:02)",
            gmp_pct=3.27,
            expected="~+0.7%",
            apply_as="nothing",
            horizon="—",
            book="not open — bidding 17–21 Dec",
            stats=(("valuation", "₹1,023–1,172 Cr post-issue (sources disagree)"),
                   ("lead managers", "SMC Capitals, Marwadi Chandarana")),
            flags=(("valuation figures disagree between sources", "warn"), ("financials not read", "warn")),
            note=(
                "<strong>New card, 15 Dec.</strong> <b>&#8377;145&ndash;153, lot 90, &#8377;293 Cr</b> "
                "(&#8377;181.6 Cr fresh, &#8377;111.4 Cr OFS), 17&ndash;21 Dec. Premium &#8377;5 "
                "(3.27%, ~+0.7%), inside the band of noise. <b>No call.</b> Sources: Groww, "
                "chittorgarh, Free Press Journal, 14 Dec."
            ),
        )
    )
    out.append(
        IPO(
            name="Hotel Polo Towers",
            call="NO CALL YET — ₹255–268, ₹418 Cr; no premium on the board",
            tone="warn",
            dates="opens 17 Dec · closes 21 Dec · allotment 22 Dec · listing 24 Dec",
            band="₹255–268 · lot 55 ≈ ₹14,740",
            size="≈ ₹418 Cr",
            split="fresh ₹250 Cr + OFS 62.68 lakh shares",
            gmp="none posted (14-Dec 18:00)",
            gmp_pct=0.0,
            expected="~−6.6% (zero-premium base rate)",
            apply_as="nothing",
            horizon="—",
            book="not open — bidding 17–21 Dec",
            stats=(("valuation", "≈ ₹1,801 Cr at the upper band (one source says ₹1,551 Cr)"),
                   ("business", "hotels, Polo and Max brands, north-east and north India"),
                   ("odds (measured base rate)", "a zero premium has listed above issue 29% of the time")),
            flags=(("no grey-market premium", "warn"), ("financials not read", "warn")),
            note=(
                "<strong>New card, 15 Dec.</strong> <b>&#8377;255&ndash;268, lot 55, about "
                "&#8377;418 Cr</b> (&#8377;250 Cr fresh plus an offer for sale), 17&ndash;21 Dec. "
                "<b>No premium posted.</b> No call. Sources: Business Standard, Business Today, "
                "Kotak Neo, 14 Dec."
            ),
        )
    )
    return out


IPOS_2026_12_15 = _for_dec_15()

LEAD_DEC_15 = (
    "<strong>15 December &mdash; written on Monday&rsquo;s closing boards for Tuesday.</strong> "
    "Premiums from the investorgain board stamped <b>14-Dec 17:59&ndash;18:02</b>; books from the "
    "<b>14-Dec 17:54&ndash;17:56</b> close. Nothing below is intraday. "
    "<strong>Atomberg met its condition:</strong> day two 15.74x with the QIB book cleared at 1.08x, "
    "and the premium up again to <b>&#8377;58 (~+43.1%)</b>. <b>LISTING-ONLY APPLY: one retail lot, "
    "sold on listing 18 Dec. Bidding closes today.</b> "
    "<strong>Lalbaba closed at 66.16x</strong> after its QIB book went from 0.07x to 148.87x on the "
    "last day; premium &#8377;88 (~+18.3%). The card had no apply-as, so nothing was taken. "
    "OYO stays SKIP (0.87x) and closes today; Social Worth closed at 2.85x, SKIP stood. "
    "<strong>Mehta Hitech (&#8377;25, ~+7.8%) and Milestone list today</strong>; Veritas and InCred "
    "tomorrow. "
    "<strong>Graded: Gujarat Victory opened flat on NSE (&#8377;152) and &minus;0.6% on BSE against an "
    "expected ~&minus;2.3%,</strong> inside the band. "
    "<strong>New: Carlsberg India</strong> (&#8377;404&ndash;425, &#8377;3,673 Cr, all offer for sale, "
    "premium &#8377;125, ~+26.8%), Ujin Pharma and Hotel Polo Towers, all 17&ndash;21 Dec. Sillverton "
    "(&#8377;8) and Svatantra (&#8377;9) printed first premiums; both open tomorrow. None of the new "
    "issues has a call yet."
)

FOOTNOTE_DEC_15 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped "
    "<b>14-Dec 17:59&ndash;18:02</b>; investorgain subscription board, <b>14-Dec 17:54&ndash;17:56</b>. "
    "Gujarat Victory&rsquo;s listing from Business Today, Zee Business and Free Press Journal, 14 Dec. "
    "Carlsberg from Business Today, Upstox and Kotak Neo; Ujin from Groww, chittorgarh and Free Press "
    "Journal; Hotel Polo from Business Standard, Business Today and Kotak Neo, all 14 Dec. "
    "<strong>Haircut applied:</strong> 2.6 points off every premium (295 listings, r&nbsp;=&nbsp;0.87): "
    "Atomberg 45.67% &rarr; ~+43.1%; Carlsberg 29.41% &rarr; ~+26.8%; Lalbaba 20.85% &rarr; ~+18.3%; "
    "Sillverton 11.11% &rarr; ~+8.5%; Mehta 10.42% &rarr; ~+7.8%; Svatantra 8.18% &rarr; ~+5.6%. "
    "<strong>Odds are judgements</strong>, except the zero-premium rate (&minus;6.6% average, above "
    "issue 29% of the time), which is measured."
)


def _for_dec_16() -> list[IPO]:
    """16 December, written on Tuesday 15 Dec's closing boards for Wednesday.

    Premiums from the investorgain board stamped 15-Dec 16:53-17:02; books
    from the 15-Dec 17:40 subscription board. Grades the two 15-Dec listings
    (Mehta Hitech, Milestone Gears), drops Gujarat Victory (graded 15 Dec),
    closes Atomberg and OYO, and sets Anjali LabTech's card now its band is
    out. Derived with dataclasses.replace off the 15-Dec cards."""
    from dataclasses import replace

    def upd(ipo, **kw):
        extra = kw.pop("extra", "")
        out = replace(ipo, **kw)
        return replace(out, note=out.note + extra) if extra else out

    out = []
    for i in IPOS_2026_12_15:
        n = i.name
        if n.startswith("Gujarat"):
            continue
        if n.startswith("Atomberg"):
            i = upd(
                i,
                call="CLOSED at 132.64x — QIB 143.64x, retail 82.54x; premium ₹58 → ₹48 (~+35.2%). Allotment today; if allotted, sell on listing 18 Dec",
                gmp="₹48 (15-Dec 17:02)",
                gmp_pct=37.80,
                expected="~+35.2%",
                apply_as="retail, 1 lot (118 sh ≈ ₹14,986) — allotment 16 Dec; sell on listing 18 Dec",
                book="FINAL 132.64x — QIB 143.64x · NII 146.42x · retail 82.54x (15-Dec 17:40)",
                extra=(
                    " <strong>16 Dec read.</strong> The last day filled every book: <b>132.64x "
                    "overall, QIB 143.64x, NII 146.42x, retail 82.54x</b> (ipoguru 132.55x agrees; "
                    "one aggregator&rsquo;s 44.47x is an intraday figure and is not used). At "
                    "82x retail, one lot is roughly a one-in-eighty draw. The premium eased "
                    "<b>&#8377;58 &rarr; &#8377;48 (37.80%, ~+35.2%)</b>. <b>Allotment today, 16 "
                    "Dec.</b> If allotted: sell on listing, 18 Dec, as the card has said."
                ),
            )
        elif n.startswith("OYO"):
            i = upd(
                i,
                call="CLOSED at 1.89x — QIB 1.71x, NII 1.58x, retail 2.88x; premium ₹0.05 (~−2.2%). SKIP stood",
                gmp="₹0.05 (15-Dec 16:53)",
                gmp_pct=0.38,
                expected="~−2.2%",
                book="FINAL 1.89x — QIB 1.71x · NII 1.58x · retail 2.88x (15-Dec 17:40)",
                extra=" <strong>16 Dec read.</strong> Closed at <b>1.89x</b>; every leg filled on the last day, none by much. Premium &#8377;0.05 (~&minus;2.2%). SKIP stood. Allotment 16 Dec, listing 18 Dec.",
            )
        elif n.startswith("Lalbaba"):
            i = upd(i, gmp="₹90 (15-Dec 17:02)", gmp_pct=21.33, expected="~+18.7%",
                    extra=" <strong>16 Dec read.</strong> Premium &#8377;88 &rarr; &#8377;90 (21.33%, ~+18.7%). Lists tomorrow, 17 Dec. Nothing applied for.")
        elif n.startswith("Social"):
            i = upd(i, gmp="₹2.25 (15-Dec 17:02)", gmp_pct=1.26, expected="~−1.3%",
                    extra=" <strong>16 Dec read.</strong> Premium &#8377;2.25 (~&minus;1.3%). Lists tomorrow, 17 Dec. Nothing applied for.")
        elif n.startswith("Veritas"):
            i = upd(i, call="LISTS TODAY — final 1.1x; no premium. Expected: the zero-premium base rate (−6.6%). Nothing applied for",
                    gmp="₹0 (15-Dec 17:02)",
                    extra=" <strong>16 Dec read.</strong> Premium still zero. <b>Lists today.</b> The measured record for a zero premium is &minus;6.6% on average, above issue 29% of the time. Nothing applied for.")
        elif n.startswith("InCred"):
            i = upd(i, call="LISTS TODAY — final 4.5x; premium ₹0.5 → ₹0. Expected: the zero-premium base rate (−6.6%). Nothing applied for",
                    gmp="₹0 (15-Dec 17:02; was ₹0.5)", gmp_pct=0.0, expected="~−6.6% (zero-premium base rate)",
                    extra=" <strong>16 Dec read.</strong> The last half-rupee of premium is gone. <b>Lists today.</b> Expected: the zero-premium base rate, &minus;6.6% on average. Nothing applied for.")
        elif n.startswith("Mehta"):
            i = upd(
                i,
                call="GRADED — opened ₹270 on NSE and BSE (+12.5%) against an expected ~+7.8%. About 4.7 points better than the haircut said",
                tone="pass",
                expected="~+7.8% expected · +12.5% actual (open)",
                extra=(
                    " <strong>16 Dec grade.</strong> <b>Opened at &#8377;270 on both exchanges, "
                    "+12.5% over the &#8377;240 issue.</b> The haircut said about +7.8%; it opened "
                    "<b>about 4.7 points better</b>, outside the usual band on the upside. The "
                    "closing price was not found, so this grades the open only. Source: Business "
                    "Standard, 15 Dec."
                ),
            )
        elif n.startswith("Milestone"):
            i = upd(
                i,
                call="GRADED — opened ₹227 on NSE (+2.25%; BSE +2.27%) against an expected ~+1.0%. Inside the band. Nothing was applied for",
                expected="~+1.0% expected · +2.3% actual (open)",
                extra=(
                    " <strong>16 Dec grade.</strong> <b>Opened at &#8377;227 on NSE (+2.25%) and "
                    "+2.27% on BSE</b> over the &#8377;222 issue (one outlet printed the issue as "
                    "&#8377;220; that is wrong). The haircut said about +1.0%; <b>it landed inside "
                    "the band.</b> Close not found; this grades the open. Sources: Business "
                    "Standard, Zee Business, 15 Dec."
                ),
            )
        elif n.startswith("Sillverton"):
            i = upd(
                i,
                call="NO CALL YET — opens today; premium ₹8.5 (~+9.2%); ~20x FY26 profit. The day-1 book decides",
                gmp="₹8.5 (15-Dec 17:02)",
                gmp_pct=11.81,
                expected="~+9.2%",
                book="opens today — bidding 16–18 Dec",
                stats=i.stats + (("FY26", "revenue ₹1,036.21 Cr · PAT ₹101.57 Cr (FY24–25 not read)"),
                                 ("multiple", "≈ 19.9x FY26 PAT at the upper band (own arithmetic)")),
                flags=(("40% offer for sale by promoters", "warn"), ("only one year of financials read", "warn")),
                extra=(
                    " <strong>16 Dec read.</strong> Premium &#8377;8 &rarr; &#8377;8.5 (11.81%, "
                    "~+9.2%). FY26: <b>revenue &#8377;1,036 Cr, profit &#8377;101.6 Cr</b>, about "
                    "20x at the top of the band; the earlier years are still unread. Anchor book "
                    "done 15 Dec, details not found. <b>Opens today.</b> No call until the day-1 "
                    "book is read."
                ),
            )
        elif n.startswith("Svatantra"):
            i = upd(
                i,
                call="SKIP at this premium — ₹9 → ₹3 (~+0.1%), inside the error band; 35% OFS. Opens today",
                tone="fail",
                gmp="₹3 (15-Dec 17:02; was ₹9)",
                gmp_pct=2.73,
                expected="~+0.1%",
                book="opens today — bidding 16–18 Dec",
                stats=i.stats + (("PAT", "₹345.1 Cr → ₹445.4 Cr → ₹649.4 Cr to FY26 (one source)"),
                                 ("GNPA", "1.12% (undated, one source)")),
                flags=(("35% offer for sale", "warn"), ("premium fell two-thirds before opening", "fail"),
                       ("asset-quality figures from one source only", "warn")),
                extra=(
                    " <strong>16 Dec read.</strong> The premium fell from &#8377;9 to <b>&#8377;3 "
                    "(2.73%, ~+0.1%)</b> before bidding opened. Profit has grown every year "
                    "(&#8377;649 Cr in FY26, one source) and gross NPA is reported at 1.12%, but at "
                    "this premium <b>there is no expected listing gain to take</b>. SKIP unless the "
                    "premium recovers. Opens today; anchor of about &#8377;650 Cr reported, "
                    "unconfirmed."
                ),
            )
        elif n.startswith("APPL"):
            i = upd(i, gmp="₹24 (15-Dec 17:02)", gmp_pct=2.93, expected="~+0.3%",
                    extra=" <strong>16 Dec read.</strong> Premium &#8377;18 &rarr; &#8377;24 (2.93%, ~+0.3%), still inside the band. Opens 17 Dec. No call.")
        elif n.startswith("Carlsberg"):
            i = upd(
                i,
                call="NO CALL YET — premium ₹125 → ₹97 (~+20.2%); ~46x FY26 profit, all offer for sale. Anchor today, opens 17 Dec",
                gmp="₹97 (15-Dec 17:02; was ₹125)",
                gmp_pct=22.82,
                expected="~+20.2%",
                stats=i.stats + (("revenue", "₹7,942 Cr → ₹8,907 Cr → ₹8,709 Cr (FY24–26)"),
                                 ("PAT", "₹321 Cr → ₹438 Cr → ₹535 Cr (FY24–26)"),
                                 ("multiple", "≈ 46x FY26 PAT at the upper band")),
                flags=(("100% offer for sale, the company raises nothing", "warn"),
                       ("FY26 revenue fell 2% while profit rose 22%", "warn"),
                       ("profit up every year", "pass")),
                extra=(
                    " <strong>16 Dec read.</strong> Financials now read: <b>revenue &#8377;8,709 "
                    "Cr in FY26, down from &#8377;8,907 Cr; profit &#8377;535 Cr, up from &#8377;438 "
                    "Cr</b>. At &#8377;24,485 Cr that is about <b>46x FY26 profit</b>. The premium "
                    "fell <b>&#8377;125 &rarr; &#8377;97 (22.82%, ~+20.2%)</b>. Anchor book today. "
                    "No call until the day-1 book."
                ),
            )
        elif n.startswith("Ujin"):
            i = upd(i, gmp="₹5 (15-Dec 17:02; unchanged)",
                    extra=" <strong>16 Dec read.</strong> Premium unchanged at &#8377;5 (~+0.7%). Opens 17 Dec. No call.")
        elif n.startswith("Hotel Polo"):
            i = upd(i, gmp="none posted (15-Dec 16:54)",
                    extra=" <strong>16 Dec read.</strong> Still no premium posted. Opens 17 Dec. No call.")
        elif n.startswith("Anjali"):
            i = upd(
                i,
                call="NO CALL YET — band set at ₹512–539, ₹1,100 Cr; premium ₹252 (~+44.2%), the largest on the board; financials not read",
                tone="warn",
                dates="anchor 17 Dec · opens 18 Dec · closes 22 Dec · allotment 23 Dec · listing 28 Dec",
                band="₹512–539 · lot 27 ≈ ₹14,553",
                size="₹1,100 Cr",
                split="fresh ₹925 Cr + OFS up to ₹175 Cr",
                gmp="₹252 (15-Dec 17:02)",
                gmp_pct=46.75,
                expected="~+44.2%",
                book="not open — bidding 18–22 Dec",
                stats=(("market cap at the top", "≈ ₹9,010 Cr"),
                       ("business", "MPCVD machines for growing lab-made diamonds")),
                flags=(("mostly fresh money (84%)", "pass"), ("financials not read", "warn")),
                extra=(
                    " <strong>16 Dec read.</strong> The band is out: <b>&#8377;512&ndash;539, lot "
                    "27, &#8377;1,100 Cr</b> (&#8377;925 Cr fresh, up to &#8377;175 Cr OFS), about "
                    "&#8377;9,010 Cr at the top. The premium now measures something: <b>&#8377;252 "
                    "(46.75%, ~+44.2%)</b>, the largest on the board. The financials are unread. "
                    "Anchor 17 Dec, bidding 18&ndash;22 Dec. No call yet."
                ),
            )
        out.append(i)
    return out


IPOS_2026_12_16 = _for_dec_16()

LEAD_DEC_16 = (
    "<strong>16 December &mdash; written on Tuesday&rsquo;s closing boards for Wednesday.</strong> "
    "Premiums from the investorgain board stamped <b>15-Dec 16:53&ndash;17:02</b>; books from the "
    "<b>15-Dec 17:40</b> board. Nothing below is intraday. "
    "<strong>Atomberg closed at 132.64x</strong> (QIB 143.64x, retail 82.54x); premium &#8377;48 "
    "(~+35.2%). <b>Allotment today; if allotted, sell on listing 18 Dec.</b> OYO closed at 1.89x; "
    "SKIP stood. "
    "<strong>Veritas and InCred list today, both at zero premium</strong>: the measured expectation "
    "is &minus;6.6%. Lalbaba (&#8377;90, ~+18.7%) and Social Worth list tomorrow. "
    "<strong>Graded: Mehta Hitech opened +12.5% against ~+7.8%</strong>, about 4.7 points better; "
    "<strong>Milestone opened +2.3% against ~+1.0%</strong>, inside the band. "
    "<strong>Opening today: Sillverton</strong> (&#8377;8.5, ~+9.2%, no call until the day-1 book) "
    "and <strong>Svatantra, SKIP</strong> after its premium fell from &#8377;9 to &#8377;3. "
    "<strong>Carlsberg&rsquo;s premium fell to &#8377;97 (~+20.2%)</strong>; at about 46x profit and "
    "all offer for sale it has no call yet. <strong>Anjali LabTech set its band at "
    "&#8377;512&ndash;539</strong>; its &#8377;252 premium (~+44.2%) is the largest on the board."
)

FOOTNOTE_DEC_16 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped "
    "<b>15-Dec 16:53&ndash;17:02</b>; investorgain subscription board, <b>15-Dec 17:40</b>; Atomberg "
    "cross-checked on ipoguru. Mehta Hitech&rsquo;s listing from Business Standard; Milestone&rsquo;s "
    "from Business Standard and Zee Business, 15 Dec. Svatantra financials from Univest (one source); "
    "Carlsberg, Sillverton and Anjali terms from chittorgarh and investorgain, 15 Dec. "
    "<strong>Haircut applied:</strong> 2.6 points off every premium (295 listings, r&nbsp;=&nbsp;0.87): "
    "Anjali 46.75% &rarr; ~+44.2%; Atomberg 37.80% &rarr; ~+35.2%; Carlsberg 22.82% &rarr; ~+20.2%; "
    "Lalbaba 21.33% &rarr; ~+18.7%; Sillverton 11.81% &rarr; ~+9.2%; Svatantra 2.73% &rarr; ~+0.1%. "
    "<strong>Odds are judgements</strong>, except the zero-premium rate (&minus;6.6% average, above "
    "issue 29% of the time), which is measured. NDR InvIT (&#8377;145, 18&ndash;22 Dec) is an "
    "infrastructure trust, not an equity issue, and has no card."
)


def _for_dec_17() -> list[IPO]:
    """17 December, written on Wednesday 16 Dec's closing boards for Thursday.

    Premiums from the investorgain board (latest row stamp 16-Dec 17:37);
    books from the 16-Dec 17:40 subscription board. Grades the two 16-Dec
    listings (Veritas, InCred), drops Mehta and Milestone (graded 16 Dec),
    reads Sillverton's and Svatantra's day-1 books. Derived with
    dataclasses.replace off the 16-Dec cards."""
    from dataclasses import replace

    def upd(ipo, **kw):
        extra = kw.pop("extra", "")
        out = replace(ipo, **kw)
        return replace(out, note=out.note + extra) if extra else out

    out = []
    for i in IPOS_2026_12_16:
        n = i.name
        if n.startswith(("Mehta", "Milestone")):
            continue
        if n.startswith("Atomberg"):
            i = upd(
                i,
                call="ALLOTMENT DECIDED 16 Dec — premium ₹47 (~+34.4%). Shares credit 17 Dec; if allotted, sell on listing 18 Dec",
                gmp="₹47 (16-Dec)",
                gmp_pct=37.01,
                expected="~+34.4%",
                extra=(
                    " <strong>17 Dec read.</strong> The basis of allotment was set yesterday; the "
                    "registrar&rsquo;s status page normally fills by this morning and shares credit "
                    "to demat today. Premium <b>&#8377;48 &rarr; &#8377;47 (37.01%, ~+34.4%)</b>. "
                    "<b>If allotted: sell on listing, 18 Dec.</b>"
                ),
            )
        elif n.startswith("OYO"):
            i = upd(i, gmp="none posted (16-Dec)",
                    extra=" <strong>17 Dec read.</strong> No premium posted. Lists 18 Dec. SKIP stood; nothing applied for.")
        elif n.startswith("Lalbaba"):
            i = upd(i, call="LISTS TODAY — final 66.16x; premium ₹108 (~+23.0%). Nothing applied for",
                    gmp="₹108 (16-Dec)", gmp_pct=25.59, expected="~+23.0%",
                    extra=" <strong>17 Dec read.</strong> Premium &#8377;90 &rarr; &#8377;108 (25.59%, ~+23.0%). <b>Lists today.</b> Nothing applied for; graded tomorrow.")
        elif n.startswith("Social"):
            i = upd(i, call="LISTS TODAY — final 2.85x; premium ₹2 (~−1.5%). Nothing applied for",
                    gmp="₹2 (16-Dec)", gmp_pct=1.12, expected="~−1.5%",
                    extra=" <strong>17 Dec read.</strong> Premium &#8377;2 (~&minus;1.5%). <b>Lists today.</b> Nothing applied for; graded tomorrow.")
        elif n.startswith("Veritas"):
            i = upd(
                i,
                call="GRADED — opened ₹325 on NSE and BSE (−7.4%) against the zero-premium base rate (−6.6%). Inside the band",
                tone="fail",
                expected="~−6.6% expected · −7.4% actual (open)",
                extra=(
                    " <strong>17 Dec grade.</strong> <b>Opened at &#8377;325 on both exchanges, "
                    "&minus;7.41% under the &#8377;351 issue.</b> The zero-premium record said "
                    "&minus;6.6%; <b>it landed inside the band.</b> It recovered to about "
                    "&#8377;343 by mid-morning, still under issue. Grades the open. Sources: Zee "
                    "Business, Free Press Journal, 16 Dec."
                ),
            )
        elif n.startswith("InCred"):
            i = upd(
                i,
                call="GRADED — opened ₹129.80 on NSE (−0.15%; BSE ₹129, −0.8%) against the zero-premium base rate (−6.6%). About 6.4 points better",
                tone="pass",
                expected="~−6.6% expected · −0.2% actual (open)",
                extra=(
                    " <strong>17 Dec grade.</strong> <b>Opened at &#8377;129.80 on NSE (&minus;0.15%) "
                    "and &#8377;129 on BSE (&minus;0.77%)</b> against the &#8377;130 issue. The "
                    "zero-premium record said &minus;6.6%; it opened <b>about 6.4 points "
                    "better</b>, flat rather than down. Grades the open. Sources: BusinessLine, "
                    "Upstox, 16 Dec."
                ),
            )
        elif n.startswith("Sillverton"):
            i = upd(
                i,
                call="LEAN SKIP — day 1 only 1.09x (retail 0.65x, QIB 0.75x); premium ₹8.5 → ₹6 (~+5.7%). The day-2 book decides",
                tone="warn",
                gmp="₹6 (16-Dec; was ₹8.5)",
                gmp_pct=8.33,
                expected="~+5.7%",
                book="day 1: 1.09x — QIB 0.75x · NII 2.56x · retail 0.65x (16-Dec 17:40)",
                extra=(
                    " <strong>17 Dec read.</strong> Day 1 filled only <b>1.09x</b>: NII 2.56x, "
                    "<b>retail 0.65x, QIB 0.75x</b>. The premium slipped <b>&#8377;8.5 &rarr; "
                    "&#8377;6 (8.33%, ~+5.7%)</b>. A thin book and a falling premium; "
                    "<b>leaning SKIP</b> unless the institutions arrive on day 2. Closes 18 Dec."
                ),
            )
        elif n.startswith("Svatantra"):
            i = upd(
                i,
                call="SKIP stands — day 1 only 0.4x; premium ₹3 → ₹1 (~−1.7%)",
                gmp="₹1 (16-Dec; was ₹3)",
                gmp_pct=0.91,
                expected="~−1.7%",
                book="day 1: 0.4x — QIB 1.13x · NII 0.05x · retail 0.12x (16-Dec 17:40)",
                extra=(
                    " <strong>17 Dec read.</strong> Day 1: <b>0.4x</b> (QIB 1.13x, NII 0.05x, "
                    "retail 0.12x). Premium <b>&#8377;3 &rarr; &#8377;1 (~&minus;1.7%)</b>. SKIP "
                    "stands. Closes 18 Dec."
                ),
            )
        elif n.startswith("APPL"):
            i = upd(i, gmp="₹26 (16-Dec)", gmp_pct=3.17, expected="~+0.6%",
                    book="opens today — bidding 17–21 Dec",
                    extra=" <strong>17 Dec read.</strong> Premium &#8377;24 &rarr; &#8377;26 (3.17%, ~+0.6%), inside the band. <b>Opens today.</b> No call until the day-1 book.")
        elif n.startswith("Carlsberg"):
            i = upd(
                i,
                call="NO CALL YET — premium ₹97 → ₹90 (~+18.6%); ~46x FY26 profit, all offer for sale. Opens today",
                gmp="₹90 (16-Dec; was ₹97)",
                gmp_pct=21.18,
                expected="~+18.6%",
                book="opens today — bidding 17–21 Dec",
                extra=(
                    " <strong>17 Dec read.</strong> Anchor book done yesterday (allocation not "
                    "read). Premium eased again, <b>&#8377;97 &rarr; &#8377;90 (21.18%, "
                    "~+18.6%)</b>, the second fall in two days. <b>Opens today.</b> No call until "
                    "the day-1 book."
                ),
            )
        elif n.startswith("Ujin"):
            i = upd(i, gmp="₹5 (16-Dec; unchanged)", gmp_pct=3.27, expected="~+0.7%",
                    book="opens today — bidding 17–21 Dec",
                    extra=" <strong>17 Dec read.</strong> Premium unchanged at &#8377;5 (~+0.7%). <b>Opens today.</b> No call.")
        elif n.startswith("Hotel Polo"):
            i = upd(i, gmp="none posted (16-Dec)",
                    book="opens today — bidding 17–21 Dec",
                    extra=" <strong>17 Dec read.</strong> Still no premium posted. <b>Opens today.</b> No call.")
        elif n.startswith("Anjali"):
            i = upd(
                i,
                call="NO CALL YET — premium ₹252 → ₹303 (~+53.6%), the largest on the board; anchor today, opens 18 Dec; financials not read",
                gmp="₹303 (16-Dec; was ₹252)",
                gmp_pct=56.22,
                expected="~+53.6%",
                extra=(
                    " <strong>17 Dec read.</strong> Premium up again, <b>&#8377;252 &rarr; "
                    "&#8377;303 (56.22%, ~+53.6%)</b>. Anchor book today; bidding 18&ndash;22 Dec. "
                    "The financials are still unread; no call until they are and the day-1 book "
                    "is in."
                ),
            )
        out.append(i)
    return out


IPOS_2026_12_17 = _for_dec_17()

LEAD_DEC_17 = (
    "<strong>17 December &mdash; written on Wednesday&rsquo;s closing boards for Thursday.</strong> "
    "Premiums from the investorgain board (latest row 16-Dec 17:37); books from the <b>16-Dec "
    "17:40</b> board. Nothing below is intraday. "
    "<strong>Atomberg&rsquo;s allotment was decided yesterday</strong>; shares credit today. "
    "Premium &#8377;47 (~+34.4%). <b>If allotted, sell on listing 18 Dec.</b> "
    "<strong>Graded: Veritas opened &minus;7.4%</strong> against the zero-premium &minus;6.6%, inside "
    "the band; <strong>InCred opened &minus;0.2%</strong>, about 6.4 points better. "
    "<strong>Lalbaba (&#8377;108, ~+23.0%) and Social Worth (~&minus;1.5%) list today.</strong> "
    "<strong>Sillverton&rsquo;s day 1 was thin</strong>: 1.09x, retail 0.65x, premium down to "
    "&#8377;6 (~+5.7%); leaning SKIP. <strong>Svatantra 0.4x, SKIP stands.</strong> "
    "<strong>Opening today: Carlsberg</strong> (&#8377;90, ~+18.6%, down from &#8377;125 two days "
    "ago), APPL Containers, Ujin and Hotel Polo; no calls until their day-1 books. "
    "<strong>Anjali LabTech&rsquo;s premium rose to &#8377;303 (~+53.6%)</strong>; anchor today, "
    "opens tomorrow. New on the board for 22&ndash;24 Dec: Supreet Chemicals and Krishna "
    "Buildspace (terms not out)."
)

FOOTNOTE_DEC_17 = (
    "<strong>Sources and times.</strong> investorgain live GMP board, rows stamped up to "
    "<b>16-Dec 17:37</b>; investorgain subscription board, <b>16-Dec 17:40</b>. Veritas&rsquo;s "
    "listing from Zee Business and Free Press Journal; InCred&rsquo;s from BusinessLine and Upstox, "
    "16 Dec. Atomberg&rsquo;s allotment timing from chittorgarh, 16 Dec. "
    "<strong>Haircut applied:</strong> 2.6 points off every premium (295 listings, r&nbsp;=&nbsp;0.87): "
    "Anjali 56.22% &rarr; ~+53.6%; Atomberg 37.01% &rarr; ~+34.4%; Lalbaba 25.59% &rarr; ~+23.0%; "
    "Carlsberg 21.18% &rarr; ~+18.6%; Sillverton 8.33% &rarr; ~+5.7%; Svatantra 0.91% &rarr; "
    "~&minus;1.7%. <strong>Odds are judgements</strong>, except the zero-premium rate (&minus;6.6% "
    "average, above issue 29% of the time), which is measured. NDR InvIT (&#8377;145, 18&ndash;22 "
    "Dec) is an infrastructure trust, not an equity issue, and has no card."
)



def _for_dec_18() -> list[IPO]:
    """18 December, written on Thursday 17 Dec's closing boards for Friday.

    Premiums from the ipomarket board (17-Dec 16:32); books from the 17-Dec
    16:30 board. Grades the two 17-Dec listings (Lalbaba, Social Worth), drops
    Veritas and InCred (graded 17 Dec), reads Sillverton's and Svatantra's
    day-2 books and the day-1 books of the four that opened on the 17th.
    Derived with dataclasses.replace off the 17-Dec cards."""
    from dataclasses import replace

    def upd(ipo, **kw):
        extra = kw.pop("extra", "")
        out = replace(ipo, **kw)
        return replace(out, note=out.note + extra) if extra else out

    out = []
    for i in IPOS_2026_12_17:
        n = i.name
        if n.startswith(("Veritas", "InCred")):
            continue
        if n.startswith("Atomberg"):
            i = upd(
                i,
                call="LISTS TODAY — premium ₹49 (~+36.0%). If allotted, sell on listing",
                gmp="₹49 (17-Dec; was ₹47)",
                gmp_pct=38.58,
                expected="~+36.0%",
                extra=(
                    " <strong>18 Dec read.</strong> Final book <b>132.64x</b> (QIB 143.64x, NII "
                    "146.42x, retail 82.54x). Premium <b>&#8377;47 &rarr; &#8377;49 (38.58%, "
                    "~+36.0%)</b> on a &#8377;127 issue; the peak was &#8377;62.5 on 13 Dec. "
                    "<b>Lists today. If allotted, sell on listing.</b>"
                ),
            )
        elif n.startswith("OYO"):
            i = upd(
                i,
                call="LISTS TODAY — final 1.74x; premium ₹0 (zero-premium base rate −6.6%). Nothing applied for",
                gmp="₹0 (17-Dec)",
                gmp_pct=0.0,
                expected="~−6.6% (zero-premium base rate)",
                extra=(
                    " <strong>18 Dec read.</strong> Final book <b>1.74x</b> (QIB 1.58x, NII 1.46x, "
                    "retail 2.64x). No premium. <b>Lists today.</b> Nothing applied for; graded "
                    "on Monday."
                ),
            )
        elif n.startswith("Lalbaba"):
            i = upd(
                i,
                call="GRADED — opened ₹530.05 on NSE (+25.6%; BSE ₹530.50, +25.7%) against ~+23.0% expected. About 2.6 points better",
                tone="pass",
                expected="~+23.0% expected · +25.6% actual (open)",
                extra=(
                    " <strong>18 Dec grade.</strong> <b>Opened at &#8377;530.05 on NSE (+25.60%) "
                    "and &#8377;530.50 on BSE (+25.71%)</b> against the &#8377;422 issue. The "
                    "premium said ~+23.0%; it opened <b>about 2.6 points better</b>. Grades the "
                    "open. Sources: Upstox, Groww, 17 Dec."
                ),
            )
        elif n.startswith("Social"):
            i = upd(
                i,
                call="GRADED — opened ₹177.95 on NSE (−0.6%; BSE ₹175.10, −2.2%) against ~−1.5% expected. Inside the band",
                tone="pass",
                expected="~−1.5% expected · −0.6% actual (open)",
                extra=(
                    " <strong>18 Dec grade.</strong> <b>Opened at &#8377;177.95 on NSE "
                    "(&minus;0.59%) and &#8377;175.10 on BSE (&minus;2.18%)</b> against the "
                    "&#8377;179 issue. The premium said ~&minus;1.5%; <b>it landed inside the "
                    "band.</b> Grades the open. Sources: Upstox, BusinessToday, 17 Dec."
                ),
            )
        elif n.startswith("Sillverton"):
            i = upd(
                i,
                call="SKIP — day 2 only 1.47x (QIB 0.93x, retail 1.05x); premium ₹6 (~+5.7%). Closes today",
                tone="warn",
                gmp="₹6 (17-Dec; unchanged)",
                gmp_pct=8.33,
                expected="~+5.7%",
                book="day 2: 1.47x — QIB 0.93x · sNII 1.76x · bNII 3.85x · retail 1.05x (17-Dec 16:30)",
                extra=(
                    " <strong>18 Dec read.</strong> Day 2 reached only <b>1.47x</b>; the "
                    "institutions did not arrive (QIB 0.93x). Premium flat at &#8377;6 "
                    "(~+5.7%). <b>SKIP.</b> Closes today. Retail figures differ between boards."
                ),
            )
        elif n.startswith("Svatantra"):
            i = upd(
                i,
                call="SKIP stands — day 2 only 0.18x; premium ₹1 (~−1.7%). Closes today",
                gmp="₹1 (17-Dec; unchanged)",
                gmp_pct=0.91,
                expected="~−1.7%",
                book="day 2: 0.18x — QIB 0.29x · sNII 0.16x · bNII 0.09x · retail 0.15x (17-Dec 16:30)",
                extra=(
                    " <strong>18 Dec read.</strong> Day 2: <b>0.18x</b> on the 16:30 board "
                    "(&#9888; an earlier board read 0.42x; the two disagree). Premium &#8377;1 "
                    "(~&minus;1.7%). SKIP stands. Closes today."
                ),
            )
        elif n.startswith("APPL"):
            i = upd(
                i,
                gmp="₹26 (17-Dec; unchanged)", gmp_pct=3.17, expected="~+0.6%",
                book="day 1: 3.25x — QIB 10.71x · retail 0.29x (17-Dec 16:30; boards disagree)",
                extra=(
                    " <strong>18 Dec read.</strong> Day 1: <b>3.25x</b>, nearly all of it QIB "
                    "(10.71x); retail 0.29x. &#9888; Other boards showed 1.08x. Premium "
                    "&#8377;26 (~+0.6%). No call; closes 21 Dec."
                ),
            )
        elif n.startswith("Carlsberg"):
            i = upd(
                i,
                call="LEAN SKIP — day 1 only 0.54x (QIB 0.17x, retail 0.52x); premium ₹90 (~+18.6%); ~46x profit, all offer for sale",
                tone="warn",
                gmp="₹90 (17-Dec; unchanged)",
                gmp_pct=21.18,
                expected="~+18.6%",
                book="day 1: 0.54x — QIB 0.17x · sNII 1.31x · bNII 0.96x · retail 0.52x (17-Dec 16:30)",
                extra=(
                    " <strong>18 Dec read.</strong> Day 1 filled only <b>0.54x</b>: QIB 0.17x, "
                    "retail 0.52x. Premium held at &#8377;90 (~+18.6%). A large, all-sale issue "
                    "at a rich multiple with a slow first day; <b>leaning SKIP</b> unless the "
                    "institutions arrive. Closes 21 Dec."
                ),
            )
        elif n.startswith("Ujin"):
            i = upd(
                i,
                gmp="₹5 (17-Dec; unchanged)", gmp_pct=3.27, expected="~+0.7%",
                book="day 1: 0.24x — QIB 0.00x · sNII 0.12x · bNII 1.27x · retail 0.11x (17-Dec 16:30)",
                extra=" <strong>18 Dec read.</strong> Day 1: <b>0.24x</b>, no QIB bids. Premium &#8377;5 (~+0.7%). No call; closes 21 Dec.",
            )
        elif n.startswith("Hotel Polo"):
            i = upd(
                i,
                gmp="₹0 (17-Dec)",
                book="day 1: 0.04x — QIB 0.00x · retail 0.02x (17-Dec 16:30)",
                extra=" <strong>18 Dec read.</strong> Day 1: <b>0.04x</b>. No premium. No call; closes 21 Dec.",
            )
        elif n.startswith("Anjali"):
            i = upd(
                i,
                call="NO CALL YET — premium ₹303 (~+53.6%); PAT +37% to ₹200.92 Cr, 29–40x earnings; opens today",
                gmp="₹303 (17-Dec; unchanged)",
                gmp_pct=56.22,
                expected="~+53.6%",
                book="opens today — bidding 18–22 Dec",
                extra=(
                    " <strong>18 Dec read.</strong> Premium held at <b>&#8377;303 (56.22%, "
                    "~+53.6%)</b> on a &#8377;512&ndash;539 band. Financials now read: <b>profit "
                    "&#8377;146.79 Cr &rarr; &#8377;200.92 Cr (+37%)</b>, income +30%; "
                    "29x post-issue or 40x pre-issue earnings. Lab-grown diamonds, Surat; "
                    "<b>&#9888; top ten customers are 65% of revenue and US tariffs are a named "
                    "risk.</b> Anchor result not read. <b>Opens today</b>; no call until the "
                    "day-1 book."
                ),
            )
        out.append(i)
    return out


IPOS_2026_12_18 = _for_dec_18()

LEAD_DEC_18 = (
    "<strong>18 December &mdash; written on Thursday&rsquo;s closing boards for Friday.</strong> "
    "Premiums from the ipomarket board (17-Dec 16:32); books from the <b>17-Dec 16:30</b> board. "
    "Nothing below is intraday. "
    "<strong>Atomberg lists today</strong>: 132.64x, premium &#8377;49 (~+36.0%). <b>If "
    "allotted, sell on listing.</b> <strong>OYO also lists</strong>, at no premium. "
    "<strong>Graded: Lalbaba opened +25.6%</strong> against ~+23.0%, about 2.6 points better; "
    "<strong>Social Worth opened &minus;0.6%</strong> against ~&minus;1.5%, inside the band. "
    "<strong>Sillverton (1.47x) and Svatantra (0.18x) close today; both SKIP.</strong> "
    "<strong>Carlsberg&rsquo;s day 1 was slow</strong>: 0.54x, QIB 0.17x; leaning SKIP. APPL "
    "3.25x on institutions alone; Ujin 0.24x; Hotel Polo 0.04x. "
    "<strong>Anjali LabTech opens today</strong> at &#8377;303 (~+53.6%); profit +37%, but "
    "customer concentration is high. New on the board for 21&ndash;24 Dec: Transline "
    "(&#8377;265&ndash;280, ~+2.5%), Sagar Defence (&#8377;92&ndash;98, ~+27.6%), Supreet "
    "Chemicals and Krishna Buildspace (no premium)."
)

FOOTNOTE_DEC_18 = (
    "<strong>Sources and times.</strong> ipomarket premium and subscription boards, "
    "<b>17-Dec 16:30&ndash;16:32</b>; chittorgarh for Atomberg&rsquo;s final book; PTI for OYO&rsquo;s. "
    "Lalbaba&rsquo;s listing from Upstox and Groww; Social Worth&rsquo;s from Upstox and "
    "BusinessToday, 17 Dec. Anjali&rsquo;s financials from investorgain and ipomarket, which "
    "differ on revenue and on the earnings base. &#9888; <b>Boards disagree on several day-1 and "
    "day-2 books</b> (APPL, Svatantra); the later reading is used and the gap is flagged on the "
    "card. <strong>Haircut applied:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87): Anjali 56.22% &rarr; ~+53.6%; Atomberg 38.58% &rarr; ~+36.0%; "
    "Carlsberg 21.18% &rarr; ~+18.6%; Sillverton 8.33% &rarr; ~+5.7%; Svatantra 0.91% &rarr; "
    "~&minus;1.7%. <strong>Odds are judgements</strong>, except the zero-premium rate "
    "(&minus;6.6% average, above issue 29% of the time), which is measured. NDR InvIT is an "
    "infrastructure trust, not an equity issue, and has no card."
)

def _for_dec_21() -> list[IPO]:
    """21 December, written on Friday 18 Dec's closing boards for Monday.

    Premiums and day-1/day-2 books from the ipomarket pages stamped 18-Dec
    17:00-17:02; Sillverton and Svatantra's last-day books are the 15:40 NSE
    reads (the final close was not published on any page read). Grades Atomberg
    and OYO (both listed 18 Dec), drops Lalbaba and Social Worth (graded 18 Dec),
    and adds Sagar Defence, Supreet Chemicals, Krishna Buildspace and Transline.
    Derived with dataclasses.replace off the 18-Dec cards."""
    from dataclasses import replace

    def upd(ipo, **kw):
        extra = kw.pop("extra", "")
        out = replace(ipo, **kw)
        return replace(out, note=out.note + extra) if extra else out

    out = []
    for i in IPOS_2026_12_18:
        n = i.name
        if n.startswith(("Lalbaba", "Social")):
            continue
        if n.startswith("Atomberg"):
            i = upd(
                i,
                call="GRADED — listed ₹166.00 on NSE (+30.71%; BSE ₹164.90, +29.84%) against ~+36.0% expected; closed ₹176.30 on NSE on 18 Dec. About 5.3 points below the premium",
                tone="pass",
                gmp="₹49 (17-Dec); listed 18 Dec",
                expected="~+36.0% expected · +30.7% actual (open)",
                apply_as="nothing to do — listed 18 Dec; the listing-day sell was the plan",
                horizon="listing day only — done",
                extra=(
                    " <strong>21 Dec grade.</strong> <b>Listed at &#8377;166.00 on NSE (+30.71%) "
                    "and &#8377;164.90 on BSE (+29.84%)</b> against the &#8377;127 issue, about "
                    "<b>5.3 points below</b> the ~+36.0% the premium implied. NSE high "
                    "&#8377;189.30 (Upstox, 12:50 update); <b>NSE close &#8377;176.30 on 18 Dec</b> "
                    "(+6.20% on the listing price, +38.8% on the issue). A lot of 118 shares was "
                    "worth &#8377;19,588 at the listing price against &#8377;14,986 paid. "
                    "BSE close not found. Another early report put the high at &#8377;176.95, so "
                    "the intraday high is not settled. Grades the open. Sources: Upstox live "
                    "blog, India TV, 18 Dec."
                ),
            )
        elif n.startswith("OYO"):
            i = upd(
                i,
                call="GRADED — listed ₹13.50 on NSE and BSE (+3.85%) against the −6.6% zero-premium base rate; closed ₹14.47 on 18 Dec. About 10.5 points better. Nothing was applied for",
                tone="pass",
                gmp="₹0 (17-Dec); listed 18 Dec",
                expected="~−6.6% (zero-premium base rate) · +3.85% actual (open)",
                extra=(
                    " <strong>21 Dec grade.</strong> <b>Listed at &#8377;13.50 on both NSE and "
                    "BSE (+3.85%)</b> against the &#8377;13 issue; the zero-premium base rate said "
                    "~&minus;6.6%, so it opened <b>about 10.5 points better</b>. Intraday high "
                    "&#8377;15.48 (+19.1% on the issue); <b>closed &#8377;14.47 on 18 Dec</b> "
                    "(+7.19% on the listing price, about +11.3% on the issue). Final book 1.74x "
                    "(QIB 1.58x, NII 1.46x, retail 2.64x, employees 13.11x) per PTI as carried by "
                    "Upstox; an earlier board read 1.89x. A miss for the zero-premium rule on "
                    "this one; nothing was applied for. Sources: Upstox, Inc42, 18 Dec."
                ),
            )
        elif n.startswith("Sillverton"):
            i = upd(
                i,
                call="SKIP — closed 18 Dec; last-day read 6.70x at 15:41 but QIB only 2.43x; premium ₹2 (~+0.2%). Allotment today, lists 23 Dec",
                tone="warn",
                gmp="₹2 (18-Dec 17:02; was ₹6)",
                gmp_pct=2.8,
                expected="~+0.2%",
                book="day 3 (last): 6.70x at 15:41 — QIB 2.43x · NII 15.57x · retail 5.26x (NSE data via Upstox; final close not found)",
                extra=(
                    " <strong>21 Dec read.</strong> The last day lifted the book from 1.47x to "
                    "<b>6.70x</b> at 15:41, almost all of it from NII (15.57x); QIB 2.43x, retail "
                    "5.26x. Chittorgarh at 14:58 read 5.57x (QIB 1.70x, bNII 13.33x, sNII 10.47x, "
                    "retail 4.87x), and ipomarket's 17:00 page 5.31x; <b>no page read gives a "
                    "confirmed final close</b>, so the figure is a range of 5.3x&ndash;6.7x. "
                    "Premium fell to <b>&#8377;2 (~+0.2% after the haircut)</b> from &#8377;6. "
                    "<b>SKIP.</b> Allotment expected 21 Dec, listing 23 Dec."
                ),
            )
        elif n.startswith("Svatantra"):
            i = upd(
                i,
                call="SKIP stands — closed 18 Dec at about 1.9x (QIB 4.44x, retail 0.68x) at 15:41; premium ₹2 (~−1.2%). Allotment today, lists 23 Dec",
                gmp="₹2 (18-Dec 17:02; was ₹1)",
                gmp_pct=1.4,
                expected="~−1.2%",
                book="day 3 (last): 1.92x at 15:41 — QIB 4.44x · NII 1.46x · retail 0.68x (NSE data via Upstox; final close not found)",
                extra=(
                    " <strong>21 Dec read.</strong> The last day took the book from 0.18x to about "
                    "<b>1.9x</b> at 15:41 (Chittorgarh 15:18: 1.83x, QIB 4.25x, NII 1.36x, retail "
                    "0.67x); the lift is institutional and the retail book stayed under one time. "
                    "&#9888; ipomarket's page shows 1.00x and a Chittorgarh news line says 0.50x; "
                    "those look like earlier snapshots. <b>No confirmed final close found.</b> "
                    "Premium &#8377;2 (~&minus;1.2%). SKIP stands. Allotment expected 21 Dec, "
                    "listing 23 Dec."
                ),
            )
        elif n.startswith("APPL"):
            i = upd(
                i,
                call="NO CALL — day 2 at 3.73x, all institutional (QIB 10.71x, retail 1.03x); premium ₹24 (~+0.3%); revenue fell 64% in FY26. Closes today",
                gmp="₹24 (18-Dec 17:02; was ₹26)",
                gmp_pct=2.93,
                expected="~+0.3%",
                book="day 2: 3.73x — QIB 10.71x · retail 1.03x (18-Dec 17:00; sNII/bNII not shown)",
                extra=(
                    " <strong>21 Dec read.</strong> Day 2: <b>3.73x</b> at 17:00; QIB still "
                    "10.71x, retail up from 0.29x to 1.03x. Premium &#8377;24 (2.93%, ~+0.3%). "
                    "Financials from ipomarket's offer-document table: <b>revenue &#8377;325.82 "
                    "Cr &rarr; &#8377;117.56 Cr and profit &#8377;51.92 Cr &rarr; &#8377;15.74 "
                    "Cr from FY25 to FY26</b>; one source only, not cross-checked. No call. "
                    "Closes today; allotment 22 Dec, listing 24 Dec."
                ),
            )
        elif n.startswith("Carlsberg"):
            i = upd(
                i,
                call="LEAN SKIP — day 2 at 1.68x but QIB only 0.18x; premium ₹99 (~+20.7%); ~46x profit, all offer for sale. Closes today",
                tone="warn",
                gmp="₹99 (18-Dec 17:02; was ₹90)",
                gmp_pct=23.29,
                expected="~+20.7%",
                book="day 2: 1.68x — QIB 0.18x · sNII 4.54x · bNII 4.27x · retail 1.38x (18-Dec 17:00)",
                extra=(
                    " <strong>21 Dec read.</strong> Day 2 closed at <b>1.68x</b> (ipomarket "
                    "17:00): retail 1.38x and the NII books 4.3x&ndash;4.5x, but <b>QIB 0.18x</b>. "
                    "Kotak Neo at 15:30 had 1.42x; the boards differ. Premium rose to "
                    "<b>&#8377;99 (23.29%, ~+20.7%)</b> from &#8377;90 (one tracker had &#8377;100 "
                    "on 17 Dec). A large all-sale issue at a rich multiple, still without "
                    "institutional demand; <b>leaning SKIP</b>, and the QIB book on the last day "
                    "decides it. Closes today; allotment 22 Dec, listing 24 Dec."
                ),
            )
        elif n.startswith("Ujin"):
            i = upd(
                i,
                gmp="₹6 (18-Dec 17:02; was ₹5)", gmp_pct=3.59, expected="~+1.0%",
                book="day 2: 1.15x — QIB 2.58x · sNII 0.48x · bNII 1.70x · retail 0.27x (18-Dec 17:00)",
                extra=(
                    " <strong>21 Dec read.</strong> Day 2: <b>1.15x</b> at 17:00 (QIB 2.58x, "
                    "retail 0.27x). Another board read 1.10x at 15:30 and 1.38x elsewhere. "
                    "Premium &#8377;6 (3.59%, ~+1.0%). No call. Closes today; allotment 22 Dec, "
                    "listing 24 Dec."
                ),
            )
        elif n.startswith("Hotel Polo"):
            i = upd(
                i,
                gmp="₹0 (18-Dec 17:02)",
                book="day 2: 0.06x — QIB 0.00x · sNII 0.02x · bNII 0.33x · retail 0.03x (18-Dec 17:00)",
                extra=(
                    " <strong>21 Dec read.</strong> Day 2: <b>0.06x</b> at 17:00, no QIB bids "
                    "(IPO Index showed 0.09x earlier). No premium. No call. Closes today; "
                    "allotment 22 Dec, listing 24 Dec."
                ),
            )
        elif n.startswith("Anjali"):
            i = upd(
                i,
                call="NO CALL YET — day 1 at 1.92x with QIB 0.01x; premium ₹275 (~+48.4%); 40x earnings at the top of the band; closes 22 Dec",
                gmp="₹275 (18-Dec 17:02; was ₹303)",
                gmp_pct=51.02,
                expected="~+48.4%",
                book="day 1: 1.92x — QIB 0.01x · sNII 6.60x · bNII 3.81x · retail 1.80x (18-Dec 17:00)",
                extra=(
                    " <strong>21 Dec read.</strong> Day 1: <b>1.92x</b> at 17:00; retail 1.80x, "
                    "NII 3.8x&ndash;6.6x, <b>QIB 0.01x</b> as usual on a first day. Premium eased "
                    "to <b>&#8377;275 (51.02%, ~+48.4%)</b> from &#8377;303 (another tracker "
                    "still showed &#8377;303 at 15:30). <b>Anchor book:</b> &#8377;330 Cr, "
                    "61,22,447 shares at &#8377;539 from 35 investors including Blackstone and "
                    "Abu Dhabi Investment Authority (Univest; single source). Profit FY26 "
                    "&#8377;200.92 Cr on revenue &#8377;615.51 Cr; issue P/E 40.2x at the upper "
                    "band (ipomarket). No call until the QIB book. Closes 22 Dec; allotment "
                    "23 Dec, listing 28 Dec."
                ),
            )
        for old, new in (
            ("now dated 27 November", "dated 27 November"),
            ("The boards now differ", "The boards differed"),
            ("has now slipped", "had slipped"),
            ("is now negative", "was then negative"),
            ("The premium now measures something", "The premium then measured something"),
            ("could not quote is now read:", "could not quote was read:"),
            ("Earnings now read:", "Earnings read:"),
            ("Financials now read:", "Financials read:"),
            ("is still ₹0, and now that is a reading", "was still ₹0, and that was a reading"),
            ("it is now the least arguable", "it was the least arguable"),
            ("The SKIP is now backed", "The SKIP was backed"),
            ("board is now dated", "board was dated"),
        ):
            i = replace(i, note=i.note.replace(old, new))
        out.append(i)

    out.append(
        IPO(
            name="Sagar Defence Engineering",
            call="NO CALL YET — ₹93–98, ₹3,409 Cr; premium ₹17 (~+14.8%); issue P/E 232x on FY26 profit of ₹87.9 Cr; opens 22 Dec",
            tone="warn",
            dates="opens 22 Dec · closes 24 Dec · allotment 28 Dec · listing 30 Dec (NSE, BSE)",
            band="₹93–98 · lot 153 ≈ ₹14,994 (lot from Chittorgarh via search; ipomarket says TBA)",
            size="₹3,409 Cr (Chittorgarh ₹3,409.29 Cr; ipomarket ₹3,412 Cr)",
            split="fresh ₹1,200 Cr + OFS ~₹2,209 Cr",
            gmp="₹17 (18-Dec 17:02)",
            gmp_pct=17.35,
            expected="~+14.8%",
            apply_as="nothing",
            horizon="—",
            book="opens 22 Dec — bidding 22–24 Dec",
            stats=(("profit (ipomarket)", "FY24 −₹6.26 Cr · FY25 ₹30.86 Cr · FY26 ₹87.9 Cr"),
                   ("valuation", "issue P/E 232.4x per ipomarket (its EPS cell conflicts with the table)"),
                   ("premium sources disagree", "₹17 (ipomarket 18-Dec) · ₹22 (ipopremium) · ₹27 (ipoguru 17-Dec)")),
            flags=(("rich multiple", "warn"), ("two-thirds offer for sale", "warn")),
            note=(
                "<strong>New card, 21 Dec.</strong> A defence-shipbuilding issue of about "
                "<b>&#8377;3,409 Cr</b> (&#8377;1,200 Cr fresh, the rest an offer for sale), "
                "&#8377;93&ndash;98, 22&ndash;24 Dec. The premium was <b>&#8377;17 (17.35%, "
                "~+14.8%)</b> on the 18 Dec 17:02 reading, below the &#8377;22&ndash;27 other "
                "trackers carried. Profit has risen from a loss in FY24 to &#8377;87.9 Cr, "
                "which at the top of the band is a very high multiple. <b>No call.</b> "
                "Sources: ipomarket, Chittorgarh, Value Research, ipoguru, 17&ndash;18 Dec."
            ),
        )
    )
    out.append(
        IPO(
            name="Supreet Chemicals",
            call="NO CALL YET — ₹134–142, ₹400 Cr all fresh; premium ₹6 (~+1.6%); opens 22 Dec",
            tone="warn",
            dates="anchor 21 Dec · opens 22 Dec · closes 24 Dec · allotment 28 Dec · listing 30 Dec (NSE, BSE)",
            band="₹134–142 · lot 105 ≈ ₹14,910 (one source)",
            size="₹400 Cr",
            split="100% fresh — no offer for sale",
            gmp="₹6 (18-Dec 17:02)",
            gmp_pct=4.23,
            expected="~+1.6%",
            apply_as="nothing",
            horizon="—",
            book="opens 22 Dec — bidding 22–24 Dec",
            stats=(("valuation", "about 17x trailing FY26 earnings at the top of the band (one source); market cap about ₹1,401 Cr"),
                   ("premium", "₹6 on ₹142 — inside the error band")),
            flags=(("financials not read", "warn"),),
            note=(
                "<strong>New card, 21 Dec.</strong> A &#8377;400 Cr issue, all fresh, "
                "&#8377;134&ndash;142, 22&ndash;24 Dec; anchor day 21 Dec. Premium <b>&#8377;6 "
                "(4.23%, ~+1.6%)</b>, inside the band of noise. Financials not read beyond the "
                "one P/E figure. <b>No call.</b> Sources: ipomarket (18 Dec 17:02), Value "
                "Research, IPO360."
            ),
        )
    )
    out.append(
        IPO(
            name="Krishna Buildspace",
            call="NO CALL YET — ₹129–136, ₹134.64 Cr; no premium; opens 22 Dec",
            tone="warn",
            dates="opens 22 Dec · closes 24 Dec · allotment 28 Dec · listing 30 Dec (NSE, BSE)",
            band="₹129–136 · lot 110 ≈ ₹14,960",
            size="₹134.64 Cr",
            split="fresh ₹122.40 Cr + OFS ₹12.24 Cr",
            gmp="₹0 (18-Dec 17:02)",
            gmp_pct=0.0,
            expected="~−6.6% (zero-premium base rate)",
            apply_as="nothing",
            horizon="—",
            book="opens 22 Dec — bidding 22–24 Dec",
            stats=(("valuation", "about 16.5x trailing FY26 and 19x annualised H1 FY27 earnings at the top of the band (Groww)"),
                   ("business", "Ahmedabad EPC contractor"),
                   ("odds (measured base rate)", "a zero premium has listed above issue 29% of the time")),
            flags=(("no grey-market premium", "warn"), ("financials not read", "warn")),
            note=(
                "<strong>New card, 21 Dec.</strong> A small <b>&#8377;134.64 Cr</b> issue, "
                "&#8377;129&ndash;136, 22&ndash;24 Dec, mostly fresh. <b>No premium posted</b> "
                "(&#8377;0 at 18 Dec 17:02). No call. Sources: ipomarket, Groww, Chittorgarh."
            ),
        )
    )
    out.append(
        IPO(
            name="Transline Technologies",
            call="NO CALL — dates disputed (21 Dec or 28–30 Dec); ₹265–280 band from one source; all offer for sale",
            tone="warn",
            dates="Chittorgarh: opens 28 Dec · closes 30 Dec · listing ~4 Jan 2027. Other sites: 21–23 Dec (marked tentative)",
            band="₹265–280 (ipowatch; Chittorgarh still ‘to be declared’) · lot 53 ≈ ₹14,840",
            size="1,61,91,500 shares (~₹453 Cr at ₹280, a third-party figure)",
            split="100% OFS — the company receives nothing",
            gmp="not confirmed (₹15 on one site, ₹0 on another)",
            gmp_pct=0.0,
            expected="—",
            apply_as="nothing",
            horizon="—",
            book="not open on the Chittorgarh dates",
            stats=(("dates", "the 21 Dec opening carried on the 18 Dec page is not supported by Chittorgarh"),),
            flags=(("dates unconfirmed", "warn"), ("band unconfirmed", "warn")),
            note=(
                "<strong>Moved, 21 Dec.</strong> The 18 Dec page listed this as opening "
                "21&ndash;24 Dec at ~+2.5%. <b>That is not confirmed:</b> Chittorgarh and "
                "ipowatch&rsquo;s premium page date it <b>28&ndash;30 Dec</b>, while other sites "
                "keep 21&ndash;23 Dec as tentative. The premium is not settled either. "
                "<b>No call</b> until the exchange notice. Sources: Chittorgarh, ipowatch, "
                "Paisakaudi, 18 Dec."
            ),
        )
    )
    return out


IPOS_2026_12_21 = _for_dec_21()

LEAD_DEC_21 = (
    "<strong>21 December &mdash; written on Friday&rsquo;s closing boards for Monday.</strong> "
    "Premiums and day-1/day-2 books from the ipomarket pages stamped <b>18-Dec 17:00&ndash;17:02</b>; "
    "the last-day books for Sillverton and Svatantra are 15:40 NSE reads, as no page read "
    "gave a final close. "
    "<strong>Graded: Atomberg listed +30.7%</strong> (&#8377;166.00 on NSE) against the ~+36.0% its "
    "premium implied, about 5.3 points short, and <b>closed &#8377;176.30 on 18 Dec</b>. "
    "<strong>OYO listed +3.85%</strong> (&#8377;13.50) against the &minus;6.6% base rate for a zero "
    "premium, about 10.5 points better, and closed &#8377;14.47. "
    "<strong>Sillverton (about 5.3x&ndash;6.7x) and Svatantra (about 1.9x) closed Friday</strong>; "
    "allotment today, listing 23 Dec; SKIPs stand, premiums &#8377;2 each. "
    "<strong>Four issues close today:</strong> Carlsberg 1.68x on day 2 with QIB 0.18x, premium "
    "&#8377;99 (~+20.7%), leaning SKIP; APPL 3.73x on institutions, revenue down 64% in FY26; Ujin "
    "1.15x; Hotel Polo 0.06x. "
    "<strong>Anjali LabTech day 1: 1.92x</strong>, QIB 0.01x, premium eased to &#8377;275 (~+48.4%); "
    "closes 22 Dec. "
    "<strong>New this week:</strong> Sagar Defence (&#8377;93&ndash;98, &#8377;3,409 Cr, ~+14.8%), "
    "Supreet Chemicals (&#8377;134&ndash;142, ~+1.6%) and Krishna Buildspace (&#8377;129&ndash;136, no "
    "premium), all 22&ndash;24 Dec. <b>Transline&rsquo;s dates are disputed</b> (Chittorgarh: "
    "28&ndash;30 Dec). Trackers also list SME issues opening this week (Ecofuel Systems, Neptune "
    "Holidays, Maharaja Polyfab); not read and no cards."
)

FOOTNOTE_DEC_21 = (
    "<strong>Sources and times.</strong> ipomarket premium and subscription pages, "
    "<b>18-Dec 17:00&ndash;17:02</b>; Upstox NSE reads at 15:40&ndash;15:41 for Sillverton and "
    "Svatantra; Chittorgarh at 14:58&ndash;15:18. Atomberg&rsquo;s listing from the Upstox live blog "
    "and India TV; OYO&rsquo;s from Upstox and Inc42, 18 Dec. &#9888; <b>No final subscription close was "
    "found for Sillverton or Svatantra</b>, and boards disagree on several figures (Carlsberg, "
    "Ujin, Hotel Polo, Svatantra); the post-17:00 ipomarket reading is used where it is "
    "consistent, and the gap is flagged on the card. Atomberg&rsquo;s BSE close and a settled "
    "intraday high were not found. SME issues were not read. "
    "<strong>Haircut applied:</strong> 2.6 points off every premium (295 listings, "
    "r&nbsp;=&nbsp;0.87): Anjali 51.02% &rarr; ~+48.4%; Carlsberg 23.29% &rarr; ~+20.7%; Sagar "
    "Defence 17.35% &rarr; ~+14.8%; Supreet 4.23% &rarr; ~+1.6%; Ujin 3.59% &rarr; ~+1.0%; APPL "
    "2.93% &rarr; ~+0.3%; Sillverton 2.8% &rarr; ~+0.2%; Svatantra 1.4% &rarr; ~&minus;1.2%. "
    "<strong>Odds are judgements</strong>, except the zero-premium rate (&minus;6.6% average, above "
    "issue 29% of the time), which is measured. NDR InvIT (closes 22 Dec) is an infrastructure "
    "trust, not an equity issue, and has no card."
)

BY_DAY = {
    "2026-09-23": (IPOS_2026_09_23, LEAD, FOOTNOTE),
    "2026-09-24": (IPOS_2026_09_24, LEAD_24, FOOTNOTE_24),
    "2026-09-25": (IPOS_2026_09_25, LEAD_25, FOOTNOTE_25),
    "2026-09-26": (IPOS_2026_09_26, LEAD_26, FOOTNOTE_26),
    # Same ten issues, unchanged because the market was shut. Pointed at the
    # same list rather than copied: a duplicate would drift the moment one
    # number was corrected in only one of them.
    "2026-09-27": (IPOS_2026_09_26, LEAD_27, FOOTNOTE_27),
    "2026-09-28": (IPOS_2026_09_28, LEAD_28, FOOTNOTE_28),
    "2026-09-29": (IPOS_2026_09_29, LEAD_29, FOOTNOTE_29),
    "2026-09-30": (IPOS_2026_09_30, LEAD_30, FOOTNOTE_30),
    "2026-10-01": (IPOS_2026_10_01, LEAD_01, FOOTNOTE_01),
    "2026-10-05": (IPOS_2026_10_05, LEAD_05, FOOTNOTE_05),
    "2026-10-06": (IPOS_2026_10_06, LEAD_06, FOOTNOTE_06),
    "2026-10-07": (IPOS_2026_10_07, LEAD_07, FOOTNOTE_07),
    "2026-10-08": (IPOS_2026_10_08, LEAD_08, FOOTNOTE_08),
    "2026-10-09": (IPOS_2026_10_09, LEAD_09, FOOTNOTE_09),
    "2026-10-12": (IPOS_2026_10_12, LEAD_12, FOOTNOTE_12),
    "2026-10-13": (IPOS_2026_10_13, LEAD_13, FOOTNOTE_13),
    "2026-10-14": (IPOS_2026_10_14, LEAD_14, FOOTNOTE_14),
    "2026-10-15": (IPOS_2026_10_15, LEAD_15, FOOTNOTE_15),
    "2026-10-16": (IPOS_2026_10_16, LEAD_16, FOOTNOTE_16),
    "2026-10-19": (IPOS_2026_10_19, LEAD_19, FOOTNOTE_19),
    "2026-10-21": (IPOS_2026_10_21, LEAD_21, FOOTNOTE_21),
    "2026-10-22": (IPOS_2026_10_22, LEAD_22, FOOTNOTE_22),
    "2026-10-23": (IPOS_2026_10_23, LEAD_23, FOOTNOTE_23),
    "2026-10-26": (IPOS_2026_10_26, LEAD_26, FOOTNOTE_26),
    "2026-10-27": (IPOS_2026_10_27, LEAD_27, FOOTNOTE_27),
    "2026-10-28": (IPOS_2026_10_28, LEAD_OCT_28, FOOTNOTE_OCT_28),    "2026-10-29": (IPOS_2026_10_29, LEAD_OCT_29, FOOTNOTE_OCT_29),
    # 10:00 pass supersedes the 09:45 page; IPOS_2026_10_30 / LEAD_OCT_30 stay above.
    "2026-10-30": (IPOS_2026_10_30_1000, LEAD_OCT_30_1000, FOOTNOTE_OCT_30_1000),
    "2026-11-02": (IPOS_2026_11_02, LEAD_NOV_02, FOOTNOTE_NOV_02),
    "2026-11-03": (IPOS_2026_11_03, LEAD_NOV_03, FOOTNOTE_NOV_03),
    "2026-11-04": (IPOS_2026_11_04, LEAD_NOV_04, FOOTNOTE_NOV_04),
    # 5, 6 and 8 November carry no review -- the board was empty on all three and
    # nothing was written. Rather than invent three retrospective pages, the two
    # gradings those days owed are delivered on the 9th and the gap is stated in
    # its lead. A page dated as though written at the time would be a lie about
    # when the work happened.
    "2026-11-09": (IPOS_2026_11_09, LEAD_NOV_09, FOOTNOTE_NOV_09),
    # A trading holiday (Diwali Balipratipada). The page is written anyway:
    # two new names appeared on the board overnight, and the 9 November
    # Bombay Coated card quoted a two-session-old price as current and is
    # corrected here rather than edited, so the error stays in the record.
    "2026-11-10": (IPOS_2026_11_10, LEAD_NOV_10, FOOTNOTE_NOV_10),
    # First session after the holiday. Empty window; Mahanadi gets a reported size.
    "2026-11-11": (IPOS_2026_11_11, LEAD_NOV_11, FOOTNOTE_NOV_11),
    # Two issues open this week. Mahanadi was missed by the 15 Nov checklist note.
    "2026-11-16": (IPOS_2026_11_16, LEAD_NOV_16, FOOTNOTE_NOV_16),
    "2026-11-17": (IPOS_2026_11_17, LEAD_NOV_17, FOOTNOTE_NOV_17),
    # 09:30 open-slot pass supersedes the 20:30 page; IPOS_2026_11_18 / LEAD_NOV_18 stay above.
    "2026-11-18": (IPOS_2026_11_18_0930, LEAD_NOV_18_0930, FOOTNOTE_NOV_18_0930),
    "2026-11-19": (IPOS_2026_11_19, LEAD_NOV_19, FOOTNOTE_NOV_19),
    # 09:30 open-slot pass supersedes the evening page; IPOS_2026_11_20 / LEAD_NOV_20 stay above.
    "2026-11-20": (IPOS_2026_11_20_0930, LEAD_NOV_20_0930, FOOTNOTE_NOV_20_0930),
    # 09:30 open-slot pass supersedes the overnight page; IPOS_2026_11_23 / LEAD_NOV_23 stay above.
    "2026-11-23": (IPOS_2026_11_23_0930, LEAD_NOV_23_0930, FOOTNOTE_NOV_23_0930),
    # 24 Nov was an NSE holiday, so there is no page for it; the board moved anyway.
    # 09:30 open-slot pass supersedes the overnight page; IPOS_2026_11_25 / LEAD_NOV_25 stay above.
    "2026-11-25": (IPOS_2026_11_25_0930, LEAD_NOV_25_0930, FOOTNOTE_NOV_25_0930),
    # 09:30 open-slot pass supersedes the overnight page; IPOS_2026_11_26 / LEAD_NOV_26 stay above.
    "2026-11-26": (IPOS_2026_11_26_0930, LEAD_NOV_26_0930, FOOTNOTE_NOV_26_0930),
    # 09:30 open-slot pass supersedes the overnight page; IPOS_2026_11_27 / LEAD_NOV_27 stay above.
    "2026-11-27": (IPOS_2026_11_27_0930, LEAD_NOV_27_0930, FOOTNOTE_NOV_27_0930),
    # 09:30 open-slot pass supersedes the Friday-evening page; IPOS_2026_11_30 / LEAD_NOV_30 stay above.
    "2026-11-30": (IPOS_2026_11_30_0930, LEAD_NOV_30_0930, FOOTNOTE_NOV_30_0930),
    # Written on Monday 30 November's evening boards, for Tuesday 1 December.
    # 09:30 open-slot pass supersedes it; IPOS_2026_12_01 / LEAD_DEC_01 stay above.
    "2026-12-01": (IPOS_2026_12_01_0930, LEAD_DEC_01_0930, FOOTNOTE_DEC_01_0930),
    # 09:30 open-slot pass supersedes the 00:50 pre-open page; IPOS_2026_12_02 / LEAD_DEC_02 stay above.
    "2026-12-02": (IPOS_2026_12_02_0930, LEAD_DEC_02_0930, FOOTNOTE_DEC_02_0930),    # Written on Wednesday 2 December's evening boards, for Thursday 3 December.
    # 09:30 open-slot pass supersedes the overnight page; IPOS_2026_12_03 / LEAD_DEC_03 stay above.
    "2026-12-03": (IPOS_2026_12_03_0930, LEAD_DEC_03_0930, FOOTNOTE_DEC_03_0930),
    # Written on Thursday 3 December's evening boards, for Friday 4 December.
    # 09:30 open-slot pass supersedes the overnight page; IPOS_2026_12_04 / LEAD_DEC_04 stay above.
    "2026-12-04": (IPOS_2026_12_04_0930, LEAD_DEC_04_0930, FOOTNOTE_DEC_04_0930),
    # 09:30 open-slot pass supersedes the Sunday-evening page; IPOS_2026_12_07 / LEAD_DEC_07 stay above.
    "2026-12-07": (IPOS_2026_12_07_0930, LEAD_DEC_07_0930, FOOTNOTE_DEC_07_0930),
    # 09:30 open-slot pass supersedes the 7-Dec-evening page; IPOS_2026_12_08 / LEAD_DEC_08 stay above.
    "2026-12-08": (IPOS_2026_12_08_0930, LEAD_DEC_08_0930, FOOTNOTE_DEC_08_0930),
    # Open-slot pass supersedes the 8-Dec-09:30 page; IPOS_2026_12_08_0930 / LEAD_DEC_08_0930
    # stay above. This one also corrects three day-2 book figures that page read as verdicts.
    "2026-12-09": (IPOS_2026_12_09_0930, LEAD_DEC_09_0930, FOOTNOTE_DEC_09_0930),
    # Written on 9 Dec's closing boards for the 10 Dec session. Grades Monomark,
    # Swara and -- two sessions late -- Matangi against what this page expected
    # of them, and corrects Encube's QIB figure to the board's own 237.95x.
    # 09:30 open-slot pass supersedes the 9-Dec-evening page; IPOS_2026_12_10 / LEAD_DEC_10 stay above.
    "2026-12-10": (IPOS_2026_12_10_0930, LEAD_DEC_10_0930, FOOTNOTE_DEC_10_0930),
    # Written on 10 Dec's closing boards for the 11 Dec session; grades Encube.
    # 09:30 open-slot pass supersedes the overnight page; IPOS_2026_12_11 / LEAD_DEC_11 stay above.
    "2026-12-11": (IPOS_2026_12_11_0930, LEAD_DEC_11_0930, FOOTNOTE_DEC_11_0930),
    # Written on 11 Dec's closing boards for the 14 Dec session; grades TMC,
    # Integris and Travelstack, and adds Sillverton, APPL Containers and Anjali LabTech.
    "2026-12-14": (IPOS_2026_12_14, LEAD_DEC_14, FOOTNOTE_DEC_14),
    # Written on 14 Dec's closing boards for the 15 Dec session; grades Gujarat Victory
    # and adds Carlsberg India, Ujin Pharma and Hotel Polo Towers.
    "2026-12-15": (IPOS_2026_12_15, LEAD_DEC_15, FOOTNOTE_DEC_15),
    "2026-12-16": (IPOS_2026_12_16, LEAD_DEC_16, FOOTNOTE_DEC_16),
    "2026-12-17": (IPOS_2026_12_17, LEAD_DEC_17, FOOTNOTE_DEC_17),
    "2026-12-18": (IPOS_2026_12_18, LEAD_DEC_18, FOOTNOTE_DEC_18),
    # Written on Friday 18 Dec's closing boards for Monday 21 Dec; grades Atomberg and OYO.
    "2026-12-21": (IPOS_2026_12_21, LEAD_DEC_21, FOOTNOTE_DEC_21),
}


def main() -> int:
    day = sys.argv[1] if len(sys.argv) > 1 else "2026-09-24"
    if day not in BY_DAY:
        print(f"no review written for {day}; known: {', '.join(sorted(BY_DAY))}")
        return 1
    issues, lead, footnote = BY_DAY[day]
    print(f"{day}: {len(issues)} issues")
    write(day, section(issues, lead, footnote, ADDENDA.get(day, "")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
