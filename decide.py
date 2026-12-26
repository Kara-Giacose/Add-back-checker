"""Four questions, asked the same way of every add-back.

    Any question fails          -> it comes off
    Any question is unanswered  -> not proven yet, ask the seller
    All four pass               -> it holds up

This file contains every judgment the tool makes. No AI is involved here, so the same
document always gets the same answer and every answer can be explained.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from .bridge import Row
from .evidence import Evidence

PASS, FAIL, UNKNOWN = "pass", "fail", "unknown"


@dataclass
class Check:
    question: str
    result: str
    note: str


@dataclass
class Verdict:
    label: str
    amounts: list[float]
    verdict: str            # holds | partly | unproven | off
    kept: float
    reason: str
    ask: str
    checks: list[Check]
    evidence: list[Evidence] = field(default_factory=list)
    page: int = 0
    span: tuple[int, int] = (0, 0)

    @property
    def amount(self) -> float:
        return self.amounts[-1]


def dollars(x: float) -> str:
    a, sign = abs(x), "-" if x < 0 else ""
    if a >= 999_500:
        return f"{sign}${round(a / 1e4 + 1e-9) / 100:.2f}M"
    return f"{sign}${a / 1e3:,.0f}K" if a >= 1_000 else f"{sign}${a:,.0f}"


def decide(row: Row, evidence: list[Evidence]) -> Verdict:
    amount, seen = row.values[-1], {s for e in evidence for s in e.signals}
    if amount <= 0:
        return Verdict(row.label, row.values, "holds", amount, "This lowers earnings or is zero this year, so it doesn't inflate the total.",
                       "", [], evidence[:1], row.page, (row.start, row.end))
    checks = [_happened(seen), _over(seen), _every_year(row, seen), _paperwork(seen)]
    results = [c.result for c in checks]
    verdict = "off" if FAIL in results else "unproven" if UNKNOWN in results else "holds"
    kept = amount if verdict == "holds" else 0.0
    main = next((c for c in checks if c.result == (FAIL if verdict == "off" else UNKNOWN)), None)
    reason, ask = (main.note if main else "It happened, it's over, and there is paperwork behind it."), ""

    if verdict == "holds" and "accounting" in seen:
        reason = "This is a write-down or financing loss, not a cost of running the business."
    if not evidence:
        reason = f"{main.note} No explanation was found in the document." if verdict == "off" else "No explanation was found in the document."
    elif verdict == "unproven" and results.count(UNKNOWN) > 1:
        reason = " ".join(c.note for c in checks if c.result == UNKNOWN)
    if verdict == "holds" and (cost := _replacement_cost(evidence)) and cost < amount:
        verdict, kept = "partly", amount - cost
        reason = f"The cost goes away, but a replacement costs {dollars(cost)}. Only the difference counts."
        ask = "Can you share the pay benchmark behind the replacement cost?"
    if verdict in ("off", "unproven"):
        ask = _question(row, checks, bool(evidence))
    ranked = sorted(evidence, key=lambda e: -_usefulness(e, verdict))
    ranked = [e for e in ranked if e.signals][:3] or ranked[:1]
    return Verdict(row.label, row.values, verdict, kept, reason, ask, checks, ranked, row.page, (row.start, row.end))


def _happened(seen) -> Check:
    q = "Has it already happened?"
    if "not_yet" in seen:
        return Check(q, FAIL, "This is a plan, not a result. Nothing has shown up in earnings yet.")
    return Check(q, PASS, "The cost is in past results.")


def _over(seen) -> Check:
    q = "Is it really over?"
    if "continues" in seen:
        extra = " The document also says it ended, so it contradicts itself." if {"ended", "at_close"} & seen else ""
        return Check(q, FAIL, "The document itself says this cost is still going." + extra)
    if "accounting" in seen:
        return Check(q, PASS, "It's an accounting or financing entry, not a running cost.")
    if "at_close" in seen:
        return Check(q, PASS, "It stops when the company is sold.")
    if "ended" in seen:
        return Check(q, PASS, "The document says it is finished.")
    return Check(q, UNKNOWN, "Nothing was found saying this has ended.")


def _every_year(row: Row, seen) -> Check:
    q = "Is it a one-off?"
    years = sum(v > 0 for v in row.values)
    if "accounting" in seen:
        return Check(q, PASS, "It isn't a cost of running the business, even if it repeats.")
    if "at_close" in seen:
        return Check(q, PASS, "It repeats, but only until the sale.")
    if years >= 3:
        return Check(q, FAIL, f"It shows up in all {years} years. That makes it a normal cost of doing business." if years == len(row.values)
                     else f"It shows up in {years} of {len(row.values)} years, so it isn't one-time.")
    if years == 2 and "ended" not in seen:
        return Check(q, UNKNOWN, "It shows up two years running.")
    return Check(q, PASS, "It appears in one year only." if years == 1 else "It ran over two years and then finished.")


def _paperwork(seen) -> Check:
    q = "Is there paperwork?"
    if "undocumented" in seen:
        return Check(q, UNKNOWN, "The amount is management's estimate or isn't backed by records.")
    if "documented" in seen:
        return Check(q, PASS, "The document points to records you can request.")
    return Check(q, UNKNOWN, "No invoice, contract or agreement was found.")


def _replacement_cost(evidence: list[Evidence]) -> float | None:
    for e in evidence:
        if "replacement" in e.signals:
            m = re.search(r"\$\s?([\d,]+(?:\.\d+)?)\s*(thousand|million|k\b|m\b)?", e.quote, re.I)
            if m:
                unit = {"t": 1e3, "k": 1e3, "m": 1e6}.get((m.group(2) or " ")[0].lower(), 1)
                return float(m.group(1).replace(",", "")) * unit
    return None


def _question(row: Row, checks: list[Check], explained: bool) -> str:
    if not explained:
        return f"What makes up the {dollars(row.values[-1])} in “{row.label}”? Please send an itemized list with invoices."
    happened, over, yearly, paper = (c.result for c in checks)
    if happened == FAIL:
        return "Which of these savings already show up in monthly results, and since when?"
    if over == FAIL:
        return "What did this cost in each of the last six months, and what would make it stop?"
    if yearly == FAIL:
        return "Why does this appear every year if it is one-time?"
    parts = []
    if UNKNOWN in (over, yearly):
        parts.append("When did this end, and what have you spent on it since?")
    if paper == UNKNOWN:
        parts.append("Can you send the invoices or contracts behind the amount?")
    return " ".join(parts)


def _usefulness(e: Evidence, verdict: str) -> int:
    bad = {"off": ("continues", "not_yet"), "unproven": ("undocumented",), "partly": ("replacement",)}.get(verdict, ())
    return 10 * any(s in bad for s in e.signals) + len(e.signals)
