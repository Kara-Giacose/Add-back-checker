"""Two more fictional deals, written after the rules were frozen, in deliberately different wording.
They measure how the checker does on documents it wasn't built around."""


def copperline(build, total):
    rows = total([("EBITDA", 2310450, 2688200, 3105900), ("Founder salary and benefits", 410000, 425000, 440000), ("Grand opening marketing", 95000, 140000, 162000),
        ("COVID-era rent true-up", 88000, 0, 0), ("Lawsuit with former franchisee", 0, 215000, 305000), ("New studio ramp-up losses", 0, 260000, 385000),
        ("Point-of-sale system replacement", 0, 0, 118500), ("Consulting – pricing study", 0, 0, 75000), ("Family members on payroll", 132000, 136000, 141000)])
    build("copperline-studios.pdf", "Copperline Studios", "Boutique cycling and strength studios, owned and franchised", [
        ("Who we are", ["Copperline operates 14 owned studios and supports 31 franchised locations across five states. Members pay a monthly fee and visit 2.3 times a week on average.",
            "Membership dues make up four fifths of owned-studio revenue. The rest comes from class packs, retail and franchise royalties."]),
        ("Studio expansion", ["We opened three owned studios in 2024 and four in 2025. A typical studio loses money for its first seven months. Five further openings are on the calendar for next year, and ramp-up losses should follow the same pattern.",
            "Each launch is supported by a grand opening campaign of roughly $40,000. We budget for this with every new location."]),
        ("Earnings summary", ["Amounts are shown in U.S. dollars.", "BRIDGE"]),
        ("About these adjustments", [
            "Founder salary and benefits: Dana Whitlow plans to retire when the business is sold and will be paid nothing afterwards. Day-to-day duties already sit with the chief operating officer. Payroll reports are available.",
            "Lawsuit with former franchisee: The case went to arbitration in October 2025 and a ruling is still awaited. Outside counsel bills monthly.",
            "Point-of-sale system replacement: Every studio moved to the new system by June 2025. The vendor's final bill was received and paid, and the old system has been retired.",
            "Pricing study: A consulting firm reviewed membership pricing. The study wrapped up in the spring under a fixed-fee contract.",
            "Family members on payroll: Two relatives of the founder draw salaries but hold no role in the business. Both will come off the payroll the day the deal closes, as set out in the letter of intent."])],
        ["2023", "2024", "2025"], "", rows)


def bright_harbor(build, total):
    rows = total([("Net EBITDA", 11.2, 12.6, 13.9), ("Private jet and club dues", 0.5, 0.6, 0.6), ("Hurricane repairs", 0.0, 0.0, 1.1),
        ("Restructuring", 0.7, 0.9, 0.8), ("Lab relocation", 0.0, 0.4, 0.6), ("Annualized price increase", 0.0, 0.0, 1.3), ("Inventory write-down", 0.0, 0.0, 0.4), ("Stock compensation", 0.3, 0.3, 0.4)])
    rows[-1] = (rows[-1][0], *[round(v, 1) for v in rows[-1][1:]])
    build("bright-harbor-labs.pdf", "Bright Harbor Labs", "Water and environmental testing for utilities and industry", [
        ("Overview", ["Bright Harbor tests water, soil and air samples for 600 utilities and industrial customers. Eighty percent of volume is required by regulation.",
            "Four laboratories process about 1.4 million samples a year."]),
        ("Pricing", ["A 6% price increase took effect on November 1, 2025. Had it applied since January, EBITDA would have been $1.3 million higher. Two of the ten largest customers have not yet agreed to the new rates."]),
        ("Facilities", ["The Tampa lab moved to a larger building between October 2024 and August 2025. The move is finished, the old lease has expired, and mover and contractor invoices total $1.0 million.",
            "In September 2025 a hurricane damaged the roof of the Mobile lab. Repairs are under way. The insurer has not decided how much it will reimburse."]),
        ("EBITDA schedule", ["BRIDGE"]),
        ("Management commentary", [
            "Restructuring reflects severance and reorganization. The company has reorganized a different department in each of the last three years.",
            "Private jet and club dues are personal costs of the owner. They stop at closing. Card statements and flight logs have been provided.",
            "The inventory write-down relates to expired reagents. No count sheets were kept.",
            "Stock compensation is a non-cash charge under the employee equity plan. New grants are made each January."])],
        ["FY23", "FY24", "FY25"], "$ in millions", rows)


def tallgrass(build, total):
    """Round two: written after the rules had been widened using the two deals above."""
    rows = total([("Reported EBITDA", 3820, 4015, 4460), ("Owner's vehicle and travel", 74, 81, 88), ("Uninsured theft of equipment", 0, 0, 132),
        ("Seasonal labor premium", 190, 244, 268), ("Website and rebrand", 0, 0, 96), ("PPP loan consultant", 0, 41, 0), ("Above-market rent to owner's LLC", 120, 120, 120),
        ("Acquired crew – full-year effect", 0, 0, 350), ("Outside CFO", 0, 60, 145), ("Customer refund program", 0, 0, 210)])
    build("tallgrass-grounds.pdf", "Tallgrass Grounds Care", "Commercial landscaping and snow removal", [
        ("The company", ["Tallgrass maintains grounds for 740 offices, hospitals and housing associations. Snow removal adds about a quarter of revenue.",
            "Labor is the largest cost. Pay rates climb each spring when crews are short, and the premium has been needed in every season since 2021."]),
        ("Property and equipment", ["Headquarters is leased from an LLC owned by the seller at $25,000 a month. The parties have signed a new lease at $15,000 a month that starts when the sale closes.",
            "Thieves took four mowers and a trailer in July 2025. A police report and replacement receipts are on file. The yard now has cameras and a locked gate."]),
        ("Earnings bridge", ["BRIDGE"]),
        ("Notes", [
            "Owner's vehicle and travel. Personal trucks and trips run through the business. The buyer will not take on these costs, and credit card statements are available.",
            "Website and rebrand. A new name and site launched in April 2025. The agency's contract has ended and its invoices match the amount shown.",
            "Acquired crew. In August 2025 the company bought a two-crew competitor. The adjustment adds the profit the crews would have earned from January through July.",
            "Outside CFO. A fractional finance chief was brought in to prepare for a sale. The company will need a permanent finance lead going forward.",
            "Customer refund program. Refunds were issued after a fertilizer mix-up burned several lawns. Management considers the matter behind it."])],
        ["2023", "2024", "2025"], "$000s", rows)


def build_all(build, total):
    copperline(build, total); bright_harbor(build, total); tallgrass(build, total)
