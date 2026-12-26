"""Turn a PDF into pages, lines and sentences, remembering where every word sits.

Keeping the word positions is what lets the report highlight the exact sentence on the page.
"""
from __future__ import annotations
import base64, io, re
from dataclasses import dataclass, field
import pdfplumber

ABBREVIATIONS = {"inc.", "co.", "corp.", "ltd.", "no.", "mr.", "ms.", "mrs.", "dr.", "u.s.", "vs.", "approx.", "st.", "e.g.", "i.e."}


class UnreadablePDF(Exception):
    """The PDF has no text we can read (usually a scan)."""


@dataclass
class Word:
    text: str
    x0: float
    x1: float
    top: float
    bottom: float


@dataclass
class Sentence:
    page: int
    start: int          # first word, as an index into Page.words
    end: int            # one past the last word
    paragraph: int
    text: str


@dataclass
class Page:
    number: int
    width: float
    height: float
    words: list[Word]
    lines: list[tuple[int, int]] = field(default_factory=list)
    sentences: list[Sentence] = field(default_factory=list)

    def text(self, start: int, end: int) -> str:
        return " ".join(w.text for w in self.words[start:end])

    def line_texts(self) -> list[str]:
        return [self.text(a, b) for a, b in self.lines]

    def boxes(self, start: int, end: int) -> list[list[float]]:
        """One highlight rectangle per printed line, as percentages of the page."""
        out = []
        for a, b in self.lines:
            chunk = self.words[max(a, start):min(b, end)] if max(a, start) < min(b, end) else []
            if chunk:
                x0, x1 = min(w.x0 for w in chunk), max(w.x1 for w in chunk)
                top, bottom = min(w.top for w in chunk), max(w.bottom for w in chunk)
                out.append([round(100 * v, 2) for v in (x0 / self.width, top / self.height,
                                                        (x1 - x0) / self.width, (bottom - top) / self.height)])
        return out

    def find(self, quote: str) -> tuple[int, int] | None:
        """Locate a quote word for word. Returns None if the page doesn't contain it."""
        want = [_plain(t) for t in quote.split() if _plain(t)]
        have = [(i, _plain(w.text)) for i, w in enumerate(self.words) if _plain(w.text)]
        for i in range(len(have) - len(want) + 1):
            if want and all(have[i + k][1] == want[k] for k in range(len(want))):
                return have[i][0], have[i + len(want) - 1][0] + 1
        return None


def _plain(token: str) -> str:
    return re.sub(r"[^a-z0-9$%.]", "", token.lower()).strip(".")


def read_pdf(path) -> list[Page]:
    pages = []
    with pdfplumber.open(path) as pdf:
        for n, p in enumerate(pdf.pages, 1):
            raw = sorted(p.extract_words(use_text_flow=False), key=lambda w: (w["top"], w["x0"]))
            page = Page(n, float(p.width), float(p.height), [])
            _group_lines(page, raw)
            _split_sentences(page)
            pages.append(page)
            p.close()
    if sum(len(p.words) for p in pages) < 20:
        raise UnreadablePDF("This PDF has no readable text. It is probably a scan: run it through OCR first.")
    return pages


def _group_lines(page: Page, raw: list[dict]) -> None:
    rows: list[list[dict]] = []
    for w in raw:
        if rows and abs(w["top"] - rows[-1][0]["top"]) < 3:
            rows[-1].append(w)
        else:
            rows.append([w])
    for row in rows:
        start = len(page.words)
        for w in sorted(row, key=lambda w: w["x0"]):
            page.words.append(Word(w["text"], w["x0"], w["x1"], w["top"], w["bottom"]))
        page.lines.append((start, len(page.words)))


def _split_sentences(page: Page) -> None:
    paragraph, blocks, previous = 0, [], None
    for a, b in page.lines:
        top, bottom = page.words[a].top, max(w.bottom for w in page.words[a:b])
        new = previous is None or top - previous > 0.6 * (bottom - top)
        if new:
            blocks.append([a, b])
        else:
            blocks[-1][1] = b
        previous = bottom
    for a, b in blocks:
        start = a
        for i in range(a, b):
            word = page.words[i].text
            nxt = page.words[i + 1].text if i + 1 < b else ""
            ends = re.search(r"[.?!][\"”')]*$", word) and word.lower() not in ABBREVIATIONS
            if i == b - 1 or (ends and re.match(r"[A-Z$\d“\"(]", nxt)):
                page.sentences.append(Sentence(page.number, start, i + 1, paragraph, page.text(start, i + 1)))
                start = i + 1
        paragraph += 1


def page_images(path, numbers, dpi: int = 100) -> dict[int, str]:
    """Pictures of the cited pages only, so a 150-page document still makes a small report."""
    out = {}
    with pdfplumber.open(path) as pdf:
        for n in sorted(set(numbers)):
            buf = io.BytesIO()
            pdf.pages[n - 1].to_image(resolution=dpi).original.convert("RGB").save(buf, "JPEG", quality=72)
            out[n] = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    return out
