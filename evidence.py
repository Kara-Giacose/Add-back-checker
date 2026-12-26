"""For each add-back, find what the rest of the document says about it."""
from __future__ import annotations
import math, re, tomllib
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from .bridge import Row
from .read_pdf import Page, Sentence

GENERIC = set("""a an and the of for to in on at by with from related associated one time onetime non recurring nonrecurring
other cost expense fee charge item adjustment adjusted misc miscellaneous certain various net total above below new company
normalization normalisation add back off offs""".split())


@dataclass
class Evidence:
    page: int
    start: int
    end: int
    quote: str
    signals: list[str]


def load_rules(path=None) -> dict:
    rules = tomllib.loads(Path(path or Path(__file__).with_name("rules.toml")).read_text(encoding="utf-8"))
    rules["same_as"] = rules.get("same_as", {}).get("groups", [])
    for r in (v for v in rules.values() if isinstance(v, dict)):
        r["match"] = [re.compile(p, re.I) for p in r["match"]]
        r["unless"] = [re.compile(p, re.I) for p in r["unless"]]
    return rules


def signals_in(sentence: str, rules: dict) -> list[str]:
    return [name for name, r in rules.items() if isinstance(r, dict)
            and any(p.search(sentence) for p in r["match"]) and not any(p.search(sentence) for p in r["unless"])]


def stems(text: str) -> set[str]:
    out = set()
    for w in re.findall(r"[a-z]+", text.lower()):
        for end in ("ments", "ment", "ations", "ation", "ings", "ing", "ies", "es", "ed", "s", "y", "e"):
            if w.endswith(end) and len(w) - len(end) >= 4:
                w = w[:-len(end)]
                break
        if w not in GENERIC and len(w) > 2:
            out.add(w)
    return out - {"cost", "expens", "charg", "item", "adjust", "relat"}


def with_synonyms(names: set[str], groups: list[list[str]]) -> dict[str, set[str]]:
    """Each word in a label, with the other words that mean the same thing."""
    out = {n: {n} for n in names}
    for group in (stems(" ".join(g)) for g in groups):
        for n in names & group:
            out[n] |= group
    return out


def gather(items: list[Row], pages: list[Page], rules: dict) -> list[list[Evidence]]:
    table = {(r.page, r.start) for r in items}
    prose: list[tuple[Page, Sentence]] = [
        (p, s) for p in pages for s in p.sentences
        if re.search(r"[.?!][\"”')]*$", s.text) and not any(pg == p.number and s.start <= st < s.end for pg, st in table)]
    counts = Counter(t for _, s in prose for t in stems(s.text))
    weight = lambda t: math.log(1 + (len(prose) + 1) / (1 + counts[t]))
    names = [with_synonyms(stems(r.label), rules["same_as"]) for r in items]

    def score(i: int, text: str) -> float:
        total, words = sum(map(weight, names[i])), stems(text)
        return sum(weight(t) for t, same in names[i].items() if same & words) / total if total else 0.0

    found: list[list[Evidence]] = [[] for _ in items]
    owner: dict[tuple[int, int], int | None] = {}
    for page, s in prose:
        key = (page.number, s.paragraph)
        scores = [score(i, s.text) for i in range(len(items))]
        best = max(range(len(items)), key=scores.__getitem__, default=None)
        if key not in owner:            # the opening sentence says what the paragraph is about
            owner[key] = best if best is not None and scores[best] >= 0.6 else None
        pick = best if best is not None and scores[best] >= 0.5 else owner[key]
        signals = signals_in(s.text, rules)
        if pick is not None and (signals or s.end - s.start >= 5):     # skip lead-ins such as "Owner compensation."
            found[pick].append(Evidence(page.number, s.start, s.end, s.text, signals))
    return found
