[README.md](https://github.com/user-attachments/files/36875711/README.md)
# Add-Back Checker

When a company is for sale, the seller often shows "adjusted" earnings with certain costs added back because they are "one-time." Buyers pay a multiple of earnings, so at 10 times, a bad $1M add-back means overpaying by $10M.

This tool reads the seller's PDF, tests every add-back against the seller's own words, and shows what holds up.

![Xponential Fitness's reported earnings, narrowing as add-backs fail](docs/screenshot.png)

**Real example: Xponential Fitness, 2025.** The company reported $111.8M in adjusted EBITDA. $57.6M passes all four questions. Most of the gap is litigation and employee stock, which show up every year. The source is its public [annual report](https://www.sec.gov/Archives/edgar/data/1802156/000180215626000016/xpof-20251231.htm). Failing a test here doesn't mean the company did anything wrong: public companies may report adjusted earnings, and the filing explains these.

## Try it

Needs Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
addback web                                        # drag and drop PDFs
addback check samples/maple-fork-home-health.pdf   # one deal, then open report/index.html
addback batch samples/                             # a folder of deals, plus results.csv
addback filing readings/xponential-2025.json       # the real example
```

To see a finished report without installing anything, open `docs/index.html` (real filing) or `docs/sample.html` (made-up deal with highlighted source pages). Every company in `samples/` is made up.

## How it decides

Every add-back gets the same four questions.

| Question | It comes off if | It waits for proof if |
|---|---|---|
| Has it already happened? | It's a plan or expected saving | |
| Is it really over? | The document says it's still going | Nothing says it ended |
| Is it a one-off? | It appears in three or more years | It appears two years running |
| Is there paperwork? | | No record is mentioned, or it's an estimate |

Costs that stop when the company is sold, such as the owner's pay, can repeat every year and still count. If the document gives the cost of a replacement, only the difference counts.

```
PDF -> read_pdf.py -> bridge.py -> evidence.py -> decide.py -> report.py
       words and      earnings     sentences      four         the road
       positions      table        per add-back   questions
```

- **Reading and deciding are separate.** All judgment is in `decide.py`, which is plain Python. The same document always gets the same answer.
- **Everything has a source.** Each quote opens the page it came from, highlighted.
- **New wording doesn't need code.** Add phrases to `addback/rules.toml`.
- **One bad file doesn't stop a batch.** It is listed with the reason.

### Real filings

The Xponential example was **not** read automatically. Its table and key passages were picked out of the filing with help from Claude and saved in `readings/xponential-2025.json`, with paraphrased notes and links to each passage. The code in `decide.py` made every decision. Because a person or AI chose the passages, it shows how the rules treat a real company. It is not an accuracy test.

Using a real filing led to two changes: tables that list the newest year first now read correctly, and write-downs and financing losses are treated as accounting entries, not running costs. The second rule was added after the scores below, which didn't change.

## How accurate is it?

Run `python eval/run_eval.py`. The expected answers were written alongside the sample deals, in `eval/answers.json`.

| Test | Right |
|---|---|
| Practice deals, used to write the rules | 16 of 16 |
| Round one: new wording, first try | 7 of 15 |
| Round one, after adding the missed phrases | 14 of 15 |
| **Round two: new wording again, rules unchanged** | **4 of 9** |

**4 of 9 is the number to trust for an unfamiliar document.** In these tests, every mistake was too strict: none gave the seller credit that wasn't earned. The first run of round two also failed because the table reader mistook small amounts for years. That bug was fixed before scoring; the rules were not touched.

### What I learned

Phrase rules are predictable and easy to explain, but sellers can say the same thing endless ways. Adding phrases fixed the last document, not the next one. That is the case for having an AI model do the reading while plain code keeps doing the deciding.

## Optional AI reader

```bash
pip install -e ".[ai]"
export ANTHROPIC_API_KEY=...
addback check deal.pdf --ai
python eval/run_eval.py --ai
```

The model finds the table and copies out sentences. Python then checks that each quote is really on that page and discards it if not. `decide.py` still makes the decision.

This mode has been tested with a stand-in for the model, **not yet with live calls**, so it has no accuracy score. It also sends the document's text to Anthropic, so don't use it on confidential files without permission. The default reader keeps everything on your computer.

## Limits

- The sample deals are small, tidy and fictional, and the same author wrote the deals and the rules. Real seller documents are longer and messier.
- It needs a table that starts at EBITDA, lists adjustments by year, and ends at Adjusted EBITDA. Scans need text recognition first, and two-column pages may read out of order.
- It checks what the document says, not whether it's true. It doesn't match amounts to invoices.
- It is a first pass for a person to review. It isn't investment advice or a substitute for a quality of earnings report.

## Next

1. Score the AI reader on the same deals.
2. Test on public filings, with labels from someone who works in private equity.
3. Match claimed amounts to amounts in the text.

The "one-off" test takes its cue from the SEC's [guidance on adjusted earnings](https://www.sec.gov/divisions/corpfin/non-gaap-financial-measures), questions 100.01 and 102.03. That guidance covers public companies, so it's a yardstick here, not a rule.

Built with help from Claude. MIT license. The Overpass font is included under its own license in `addback/assets/`.
