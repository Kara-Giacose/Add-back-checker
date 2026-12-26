"""The whole pipeline: read -> find the table -> gather evidence -> decide -> one plain result."""
from __future__ import annotations
import json
from pathlib import Path
from urllib.parse import quote
from .bridge import Row, find_bridge
from .decide import decide
from .evidence import Evidence, gather, load_rules
from .read_pdf import page_images, read_pdf

ORDER = {"off": 0, "unproven": 1, "partly": 2, "holds": 3}


def check(path, multiple: float = 10.0, name: str | None = None, rules=None, ai: bool = False, images: bool = True) -> dict:
    pages, rules, rejected = read_pdf(path), load_rules(rules), 0
    if ai:
        from .ai import read_with_ai
        bridge, evidence, rejected = read_with_ai(pages)
    else:
        bridge = find_bridge(pages)
        evidence = gather(bridge.items, pages, rules)
    verdicts = [decide(r, e) for r, e in zip(bridge.items, evidence)]
    verdicts.sort(key=lambda v: (ORDER[v.verdict], -v.amount))
    by_number = {p.number: p for p in pages}

    def cite(page, a, b, **extra):
        return {"page": page, "boxes": by_number[page].boxes(a, b), **extra}

    items = [{
        "label": v.label, "amounts": v.amounts, "amount": v.amount, "kept": v.kept, "verdict": v.verdict,
        "reason": v.reason, "ask": v.ask, "checks": [vars(c) for c in v.checks],
        "row": cite(v.page, *v.span, quote=by_number[v.page].text(*v.span)),
        "evidence": [cite(e.page, e.start, e.end, quote=e.quote, meaning=[rules[s]["meaning"] for s in e.signals]) for e in v.evidence],
    } for v in verdicts]
    result = {
        "company": name or pages[0].line_texts()[0], "file": Path(path).name, "years": bridge.years, "multiple": multiple,
        "reported": bridge.reported.values[-1], "claimed": bridge.reported.values[-1] + sum(v.amount for v in verdicts),
        "stated": bridge.adjusted.values[-1], "gap": round(bridge.gap, 2),
        "backed": bridge.reported.values[-1] + sum(v.kept for v in verdicts),
        "items": items, "page_count": len(pages), "ai": ai, "rejected_quotes": rejected,
    }
    if images:
        cited = {i["row"]["page"] for i in items} | {e["page"] for i in items for e in i["evidence"]}
        result["pages"] = page_images(path, cited)
    return result


def check_reading(path) -> dict:
    """Check a web filing from a "reading": a file listing the table, the passages that matter and where they are.

    A person or an AI fills in the reading. The same four questions in decide.py make the decision.
    """
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    link = lambda find: d["url"] + "#:~:text=" + quote(find, safe="").replace("-", "%2D")
    items = []
    for it in d["items"]:
        row = Row(it["label"], [v * d["unit"] for v in it["values"]], 0, 0, 0)
        v = decide(row, [Evidence(0, n, 0, p["says"], p["signals"]) for n, p in enumerate(it["passages"])])
        items.append({"label": v.label, "amounts": v.amounts, "amount": v.amount, "kept": v.kept, "verdict": v.verdict, "reason": v.reason,
                      "ask": v.ask, "checks": [vars(c) for c in v.checks], "row": {"url": link(d["table_find"])},
                      "evidence": [{"says": p["says"], "where": p["where"], "url": link(p["find"])} for p in it["passages"]]})
    items.sort(key=lambda i: (ORDER[i["verdict"]], -i["amount"]))
    reported, stated = d["reported"][-1] * d["unit"], d["adjusted"][-1] * d["unit"]
    claimed = reported + sum(i["amount"] for i in items)
    return {"company": d["company"], "filing": d["document"], "url": d["url"], "years": d["years"], "multiple": 10, "reported": reported,
            "claimed": claimed, "stated": stated, "gap": stated - claimed, "backed": reported + sum(i["kept"] for i in items), "items": items}
