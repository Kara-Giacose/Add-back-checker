"""Builds the fictional sample deals. Every company, person and number here is made up."""
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

HERE = Path(__file__).parent
body = ParagraphStyle("b", fontName="Helvetica", fontSize=10.5, leading=15, spaceAfter=11)
head = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=15, leading=19, spaceBefore=8, spaceAfter=10)
title = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=26, leading=32, spaceBefore=190, spaceAfter=12)


def build(filename, company, tagline, pages, years, unit, rows):
    def footer(c, d):
        c.setFont("Helvetica", 8); c.setFillColor(colors.grey)
        c.drawString(72, 40, "Fictional sample for software testing. Not a real company or offer.")
        c.drawRightString(540, 40, str(d.page))
    flow = [Paragraph(company, title), Paragraph(tagline, body), Paragraph("Confidential information memorandum", body)]
    for heading, content in pages:
        flow += [PageBreak(), Paragraph(heading, head)]
        for c in content:
            if c == "BRIDGE":
                fmt = lambda v: "–" if v == 0 else f"({-v:,})" if v < 0 else f"{v:,}"
                t = Table([[unit, *years]] + [[r[0], *map(fmt, r[1:])] for r in rows], colWidths=[255] + [70] * len(years), rowHeights=24)
                t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 10), ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                    ("FONT", (0, 0), (-1, 1), "Helvetica-Bold", 10), ("FONT", (0, -1), (-1, -1), "Helvetica-Bold", 10),
                    ("LINEBELOW", (0, 0), (-1, 0), .8, colors.black), ("LINEABOVE", (0, -1), (-1, -1), .8, colors.black)]))
                flow += [t, Spacer(1, 16)]
            else:
                flow.append(Paragraph(c, body))
    SimpleDocTemplate(str(HERE / filename), pagesize=letter, leftMargin=72, rightMargin=72, title=company, invariant=1).build(
        flow, onFirstPage=footer, onLaterPages=footer)


def total(rows):
    return rows + [("Adjusted EBITDA", *[sum(r[i] for r in rows) for i in range(1, len(rows[0]))])]


def maple_fork():
    rows = total([("Reported EBITDA", 5120, 5480, 6050), ("Owner compensation", 900, 920, 950), ("Billing dispute settlement", 0, 0, 640),
        ("Temporary agency nurses", 480, 610, 730), ("Route consolidation savings", 0, 0, 520), ("Recruiting and sign-on bonuses", 210, 260, 310),
        ("Health records software conversion", 0, 180, 290), ("Sale process legal fees", 0, 0, 275), ("Other one-time items", 0, 0, 185)])
    build("maple-fork-home-health.pdf", "Maple Fork Home Health", "Skilled nursing and therapy at home, across eleven counties", [
        ("Business overview", ["Maple Fork Home Health provides skilled nursing, physical therapy and personal care to about 2,900 patients at home. The company was founded in 2006 and operates from seven branches.",
            "Referrals come from 140 hospitals, clinics and physician groups. The largest referral source accounts for 11% of admissions.",
            "Medicare and Medicare Advantage plans pay for 71% of visits. Commercial insurers and private payers make up the rest."]),
        ("Growth plan", ["Management has identified four counties next to the current footprint with an aging population and few competitors.",
            "Management plans to consolidate nine nurse routes into six during 2026. The expected annual savings from route consolidation are $520,000, calculated as if the new routes had been in place for the full year.",
            "The company also sees room to add wound care and infusion services in existing branches."]),
        ("Adjusted earnings", ["The table below walks from reported to adjusted EBITDA. Adjusted EBITDA removes costs that management considers one-time or unrelated to the business after a sale.", "BRIDGE"]),
        ("Notes to adjusted earnings", [
            "Owner compensation. The founder will step down at closing under a signed transition agreement. A replacement chief executive is expected to cost $400,000 a year, based on a third-party pay survey.",
            "Billing dispute settlement. In March 2025 the company settled a dispute with a former billing vendor. The settlement agreement was executed by both parties and the amount was paid in full, with a full release of claims.",
            "Temporary agency nurses. The company used agency nurses to cover open shifts. Management views these costs as temporary.",
            "Recruiting and sign-on bonuses. These costs relate to hiring nurses in a tight labor market.",
            "Health records software conversion. The company moved to a new health records system beginning in 2024. The amount is management's estimate of staff time spent on the conversion and has not been itemized.",
            "Sale process legal fees. These fees were incurred solely in connection with the proposed sale, under engagement letters with two law firms."]),
        ("People and staffing", ["The company employs 412 people, including 188 registered nurses and 64 therapists.",
            "Nurse turnover was 34% in 2025, compared with 31% in 2024. The company continues to rely on agency nurses in four of its seven branches and expects similar use in 2026.",
            "The leadership team has an average of twelve years in home health."]),
        ("Quality and compliance", ["The company holds a 4.5-star quality rating at five of seven branches. There were no condition-level survey findings in the past three years.",
            "All branches are licensed by the state and certified by Medicare."])],
        ["FY2023", "FY2024", "FY2025"], "$ in thousands", rows)


def dunmore():
    rows = total([("Reported EBITDA", 7400, 8150, 8900), ("Shareholder management fee", 600, 600, 600), ("Warehouse fire cleanup", 0, 0, 410),
        ("Bad debt write-offs", 220, 305, 340), ("Technician overtime", 0, 390, 460), ("ERP implementation", 0, 350, 275),
        ("Procurement synergies", 0, 0, 800), ("Severance for closed branch", 0, 0, 190), ("Gain on vehicle sales", 0, 0, -120)])
    build("dunmore-mechanical.pdf", "Dunmore Mechanical Services", "Commercial heating, cooling and refrigeration service", [
        ("Business overview", ["Dunmore Mechanical Services maintains heating, cooling and refrigeration equipment for 1,850 commercial sites, mostly grocery stores, schools and light industrial buildings.",
            "Recurring maintenance contracts produce 58% of revenue. The average customer has been with the company for nine years."]),
        ("Operations", ["The company runs 210 trucks from six locations. Dispatch is handled centrally.",
            "Technician overtime rises every season as heating and cooling demand peaks, and the company expects similar levels next year.",
            "Customers generally pay within 47 days. Bad debt is reviewed monthly and written off in the ordinary course."]),
        ("Adjusted EBITDA", ["Management presents the following adjustments to EBITDA.", "BRIDGE"]),
        ("Explanation of adjustments", [
            "The shareholder management fee is paid to the current owner's holding company. The management services agreement will terminate upon closing.",
            "The warehouse fire cleanup followed an electrical fire in February 2025. The work was completed in May 2025, contractor invoices are in the data room, and no further costs are expected.",
            "The ERP implementation went live in September 2025. The project has been completed and vendor invoices support the full amount.",
            "Procurement synergies reflect volume pricing that a larger buyer would achieve. The projected savings assume the buyer's supplier terms and have not been implemented.",
            "Severance for the closed branch was paid to eleven employees when the Easton branch closed. Separation agreements were signed by all eleven, and the branch has been closed since April 2025.",
            "The gain on vehicle sales is removed because it does not reflect operations."])],
        ["2023A", "2024A", "2025A"], "($ in thousands)", rows)


if __name__ == "__main__":
    maple_fork(); dunmore()
    try:
        from held_out import build_all
        build_all(build, total)
    except ImportError:
        pass
