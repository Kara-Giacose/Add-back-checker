import io, sys
from pathlib import Path
from types import SimpleNamespace as NS
import pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from addback.ai import read_with_ai
from addback.bridge import YEAR, Row
from addback.check import check
from addback.decide import decide
from addback.evidence import Evidence, load_rules, signals_in
from addback.read_pdf import read_pdf
from addback.report import page, write_batch
from eval.run_eval import run

MAPLE = ROOT / "samples/maple-fork-home-health.pdf"
RULES = load_rules()


def verdict(values, *sentences):
    ev = [Evidence(1, 0, 1, s, signals_in(s, RULES)) for s in sentences]
    return decide(Row("Item", values, 1, 0, 1), ev)


def test_totals_and_part_credit():
    r = check(MAPLE, images=False)
    assert (r["reported"], r["claimed"], r["backed"], r["gap"]) == (6_050_000, 9_950_000, 7_515_000, 0)
    assert next(i for i in r["items"] if i["label"] == "Owner compensation")["kept"] == 550_000


def test_same_document_same_answer():
    assert check(MAPLE, images=False) == check(MAPLE, images=False)


@pytest.mark.parametrize("values, sentence, want", [
    ([0, 0, 5], "The matter was paid in full and invoices are available.", "holds"),
    ([0, 0, 5], "Expected annual savings are $5.", "off"),
    ([5, 5, 5], "The work was completed and invoices are available.", "off"),
    ([5, 5, 5], "The advisory agreement will terminate upon closing.", "holds"),
    ([0, 0, 5], "The project was completed but no invoices were kept.", "unproven"),
    ([0, 0, 5], "The company continues to incur this cost, though the project was completed.", "off"),
])
def test_four_questions(values, sentence, want):
    assert verdict(values, sentence).verdict == want


def test_no_evidence_is_never_accepted():
    assert verdict([0, 0, 5]).verdict == "unproven"


def test_small_amounts_are_not_years():
    assert not YEAR.match("74") and YEAR.match("FY24") and YEAR.match("2025E")


def test_every_quote_is_on_its_page():
    pages = {p.number: p for p in read_pdf(MAPLE)}
    for i in check(MAPLE, images=False)["items"]:
        for e in i["evidence"]:
            assert pages[e["page"]].find(e["quote"]) and e["boxes"]


def test_invented_ai_quotes_are_thrown_away():
    data = {"years": ["2025"], "page": 4, "reported": [6050000], "adjusted": [6690000], "items": [{"label": "Billing dispute settlement", "values": [640000], "evidence": [
        {"page": 5, "quote": "the amount was paid in full", "signals": ["ended"]}, {"page": 5, "quote": "auditors confirmed everything", "signals": ["documented"]}]}]}
    client = NS(messages=NS(create=lambda **_: NS(content=[NS(type="tool_use", input=data)])))
    _, evidence, rejected = read_with_ai(read_pdf(MAPLE), client)
    assert len(evidence[0]) == 1 and rejected == 1


def test_document_text_cannot_become_markup():
    assert "</script><b>" not in page("report.html", {"company": "</script><b>"})


def test_one_bad_file_does_not_stop_the_batch(tmp_path):
    bad = tmp_path / "bad.pdf"; bad.write_bytes(b"not a pdf")
    r = write_batch([bad, MAPLE], tmp_path / "out")
    assert len(r["deals"]) == 1 and len(r["failed"]) == 1 and (tmp_path / "out/results.csv").exists()


def test_web_upload():
    from addback.web import app
    c = app.test_client()
    r = c.post("/", data={"multiple": "8", "files": (io.BytesIO(MAPLE.read_bytes()), "../deal.pdf")}, follow_redirects=True)
    assert r.status_code == 200 and b"Maple Fork" in r.data
    r = c.post("/", data={"files": (io.BytesIO(b"x"), "bad.pdf")})
    assert b"couldn&#39;t be opened" in r.data


def test_accuracy_has_not_slipped():
    score = run()
    assert score["practice"]["right"] == score["practice"]["total"]
    assert sum(s["right"] for s in score.values()) >= 34
    assert all(s["too_generous"] == 0 for s in score.values())


def test_newest_year_first_and_filing_layout(tmp_path):
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(str(tmp_path / "f.pdf"))
    for n, line in enumerate(["(in thousands)", "2025 2024 2023", "EBITDA ........ 100 ( 50 ) 80".replace("( 50 )", "(50 )"), "Litigation expenses .... $ 30 $ 20 $ 10",
                              "Adjusted EBITDA $ 130 $ (30 ) $ 90", "The litigation is ongoing and legal bills arrive every month."]):
        c.drawString(72, 700 - 30 * n, line)
    c.save()
    r = check(tmp_path / "f.pdf", images=False)
    assert r["years"] == ["2023", "2024", "2025"] and r["claimed"] == 130_000 and r["items"][0]["label"] == "Litigation expenses"


def test_real_filing_adds_up():
    from addback.check import check_reading
    r = check_reading(ROOT / "readings/xponential-2025.json")
    assert r["claimed"] == r["stated"] == 111_778_000 and r["gap"] == 0
