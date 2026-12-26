"""Write results as self-contained web pages."""
from __future__ import annotations
import base64, csv, html, json, shutil
from pathlib import Path
from .bridge import BridgeNotFound
from .check import check, check_reading
from .read_pdf import UnreadablePDF

HERE = Path(__file__).parent


def page(name: str, data: dict | None = None, title: str = "") -> str:
    font = base64.b64encode((HERE / "assets/overpass.woff2").read_bytes()).decode()
    css = (HERE / "templates/base.css").read_text(encoding="utf-8").replace("/*FONT*/", font)
    out = (HERE / "templates" / name).read_text(encoding="utf-8").replace("/*BASE*/", css).replace("/*TITLE*/", html.escape(title))
    # "<" is escaped so text inside a PDF can never become markup on the page
    return out.replace("/*DATA*/", json.dumps(data or {}, ensure_ascii=False).replace("<", "\\u003c"))


def write_report(pdf, folder, multiple=10.0, link_pdf=True, note="", **options) -> dict:
    pdf, folder = Path(pdf), Path(folder)
    result = check(pdf, multiple, **options)
    folder.mkdir(parents=True, exist_ok=True)
    if link_pdf:
        shutil.copyfile(pdf, folder / "source.pdf")
        result["pdf"] = "source.pdf"
    result["note"] = note
    (folder / "index.html").write_text(page("report.html", result, result["company"] + " add-back check"), encoding="utf-8")
    (folder / "result.json").write_text(json.dumps({k: v for k, v in result.items() if k != "pages"}, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def write_reading(path, folder, **extra) -> dict:
    result = {**check_reading(path), "note": "", **extra}
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(page("report.html", result, result["company"] + " add-back check"), encoding="utf-8")
    return result


def write_batch(pdfs, folder, multiple=10.0, **options) -> dict:
    """Check many deals. One bad file never stops the rest."""
    folder, deals, failed, rows = Path(folder), [], [], []
    for n, pdf in enumerate(map(Path, pdfs), 1):
        spot = f"{n:03d}"
        try:
            r = write_report(pdf, folder / spot, multiple, **options)
        except (BridgeNotFound, UnreadablePDF) as e:
            failed.append({"file": pdf.name, "reason": str(e)}); continue
        except Exception as e:  # damaged or locked PDFs raise many different errors
            failed.append({"file": pdf.name, "reason": f"The file couldn't be opened ({type(e).__name__})."}); continue
        deals.append({"company": r["company"], "claimed": r["claimed"], "backed": r["backed"], "href": f"{spot}/index.html",
                      "losses": [{"amount": i["amount"] - i["kept"], "verdict": i["verdict"]} for i in r["items"] if i["amount"] > i["kept"]]})
        rows += [[r["company"], pdf.name, i["label"], i["amount"], i["kept"], i["verdict"], i["reason"],
                  "; ".join(str(e["page"]) for e in i["evidence"]) or i["row"]["page"]] for i in r["items"]]
    deals.sort(key=lambda d: d["backed"] / d["claimed"] if d["claimed"] else 1)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(page("batch.html", {"deals": deals, "failed": failed}), encoding="utf-8")
    with open(folder / "results.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["company", "file", "add-back", "claimed", "backed up", "verdict", "reason", "pages"])
        w.writerows([["'" + c if isinstance(c, str) and c[:1] in "=+-@" else c for c in r] for r in rows])
    return {"deals": deals, "failed": failed}
