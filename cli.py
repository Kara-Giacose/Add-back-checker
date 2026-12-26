"""addback check deal.pdf | addback batch folder/ | addback web"""
from __future__ import annotations
import argparse, sys
from pathlib import Path
from .decide import dollars


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="addback", description="Test a seller's add-backs against its own document.")
    sub = p.add_subparsers(dest="command", required=True)
    for name, target, text in (("check", "pdf", "check one PDF"), ("batch", "folder", "check every PDF in a folder")):
        c = sub.add_parser(name, help=text)
        c.add_argument(target, type=Path)
        c.add_argument("-m", "--multiple", type=float, default=10.0, help="price as a multiple of earnings (default 10)")
        c.add_argument("-o", "--out", type=Path, default=Path("report"), help="where to write the report")
        c.add_argument("--ai", action="store_true", help="read with an AI model (sends the document's text to Anthropic)")
        c.add_argument("--rules", type=Path, help="use your own rules.toml")
    c = sub.add_parser("filing", help="check a web filing from a file in readings/")
    c.add_argument("reading", type=Path)
    c.add_argument("-o", "--out", type=Path, default=Path("report"))
    w = sub.add_parser("web", help="open the drag-and-drop page")
    w.add_argument("--port", type=int, default=5050)
    a = p.parse_args(argv)
    if a.command == "web":
        from .web import app
        print(f"Open http://127.0.0.1:{a.port}")
        app.run("127.0.0.1", a.port)
        return 0
    from .report import write_batch, write_reading, write_report
    if a.command == "filing":
        r = write_reading(a.reading, a.out)
        print(f"{r['company']}: reports {dollars(r['claimed'])}, {dollars(r['backed'])} passes every check. Open {a.out / 'index.html'}")
        return 0
    if a.command == "batch":
        pdfs = sorted(a.folder.glob("*.pdf"))
        if not pdfs:
            print(f"No PDFs found in {a.folder}", file=sys.stderr); return 1
        r = write_batch(pdfs, a.out, a.multiple, ai=a.ai, rules=a.rules)
        print(f"Checked {len(r['deals'])} deals, {len(r['failed'])} couldn't be read. Open {a.out / 'index.html'}")
        return 0
    try:
        r = write_report(a.pdf, a.out, a.multiple, ai=a.ai, rules=a.rules)
    except Exception as e:
        print(f"Couldn't check {a.pdf}: {e}", file=sys.stderr); return 1
    print(f"{r['company']}: seller claims {dollars(r['claimed'])}, document backs up {dollars(r['backed'])}")
    for i in r["items"]:
        print(f"  {i['verdict']:<9} {dollars(i['amount']):>8}  {i['label']}: {i['reason']}")
    print(f"Open {a.out / 'index.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
