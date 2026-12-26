"""Find the "EBITDA bridge": the table that walks from reported to adjusted earnings."""
from __future__ import annotations
import re
from dataclasses import dataclass
from .read_pdf import Page

NUMBER = re.compile(r"^\(?-?\$?\(?[\d,]*\.?\d+\)?$")
DASH = {"-", "–", "—", "$-", "$–", "$—"}
YEAR = re.compile(r"^(?:(?:FY|CY|LTM|TTM)?['’]?(20\d\d)|(?:FY|CY|['’])['’]?(\d\d))([AEPF]?)$")   # a bare "74" is an amount, not a year


class BridgeNotFound(Exception):
    pass


@dataclass
class Row:
    label: str
    values: list[float]     # one per year, oldest first, in dollars
    page: int
    start: int
    end: int


@dataclass
class Bridge:
    years: list[str]
    reported: Row
    adjusted: Row
    items: list[Row]

    @property
    def gap(self) -> float:
        """Stated adjusted earnings minus what the rows add up to. Should be zero."""
        return self.adjusted.values[-1] - self.reported.values[-1] - sum(r.values[-1] for r in self.items)


def _value(token: str) -> float | None:
    if token in DASH:
        return 0.0
    if not NUMBER.match(token):
        return None
    number = float(re.sub(r"[^\d.]", "", token))
    return -number if token.startswith(("(", "-", "$(")) else number


def _unit(text: str) -> float:
    t = text.lower()
    if re.search(r"in thousands|\$\s?000s?\b|\(000s?\)|\$ ?in ?k\b", t):
        return 1_000
    if re.search(r"in millions|\$ ?mm\b", t):
        return 1_000_000
    return 1


def _row(page: Page, a: int, b: int, columns: int) -> Row | None:
    values, i = [], b - 1
    while i >= a and len(values) < columns:
        token = page.words[i].text
        if token not in ("$", ")", "%") and token.strip("."):   # skip symbols and dot leaders
            v = _value(token)
            if v is None:
                return None
            values.append(v)
        i -= 1
    while i >= a and (page.words[i].text == "$" or not page.words[i].text.strip(".")):
        i -= 1
    label = re.sub(r"\s*(\(\w\)|\[\w\]|[¹²³⁴⁵⁶⁷⁸⁹*†]+)$", "", page.text(a, i + 1)).strip(" :")
    if len(values) < columns or not re.search("[A-Za-z]", label):
        return None
    return Row(label, values[::-1], page.number, a, b)


def find_bridge(pages: list[Page]) -> Bridge:
    for page in pages:
        text = " ".join(page.line_texts())
        if "ebitda" not in text.lower():
            continue
        years, first, items = [], None, []
        for a, b in page.lines:
            found = [w.text for w in page.words[a:b] if YEAR.match(w.text)]
            if len(found) >= 2 and len(found) >= (b - a) - 5:
                years, first, items = found, None, []
                continue
            row = _row(page, a, b, len(years)) if years else None
            if not row:
                continue
            name = row.label.lower()
            if "ebitda" in name and "adjusted" not in name and "margin" not in name:
                first, items = row, []
            elif first and "adjusted" in name and "ebitda" in name:
                if items:
                    return _scaled(Bridge(years, first, row, items), _unit(text))
            elif first and not re.match(r"(sub)?total|.*(margin|growth|% of)", name):
                items.append(row)
    raise BridgeNotFound("No earnings table found. The checker looks for a table that starts at EBITDA, "
                         "lists adjustments by year, and ends at Adjusted EBITDA. Try --ai for unusual layouts.")


def _scaled(b: Bridge, unit: float) -> Bridge:
    """Convert to dollars and drop forecast years: a forecast can't support a past cost."""
    order = sorted(range(len(b.years)), key=lambda i: int((YEAR.match(b.years[i]).group(1) or YEAR.match(b.years[i]).group(2))[-2:]))
    b.years = [b.years[i] for i in order]                       # public filings list the newest year first
    for r in (b.reported, b.adjusted, *b.items):
        r.values = [r.values[i] for i in order]
    keep = [i for i, y in enumerate(b.years) if YEAR.match(y).group(3) not in ("E", "P", "F")] or list(range(len(b.years)))
    b.years = [b.years[i] for i in keep]
    for r in (b.reported, b.adjusted, *b.items):
        r.values = [r.values[i] * unit for i in keep]
    return b
